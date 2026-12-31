#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГОЛОС ФИЛЬМА: реплики по одной → обрезка → сверка на слух → единая дорожка с привязкой к словам.
Единственный вход — voice/sequence.json, записи по порядку:
  диктор   {"n", "type": "<голос из golosa_shablony>", "file": "planeta_001.mp3", "text", "gap_before"}
           "vstyk": true — без запаса тишины перед первым словом
  врезка   {"n", "type": "golos", "who", "text", "src_asset", "src_start", "src_end", "lang", "gap_before",
            "overlay": {"file", "type", "text"}}      overlay — перевод голосом поверх приглушённого оригинала
  пауза    {"n", "type": "pause", "dur_hint"}
Поля proekt.json: golosa_shablony {голос: шаблон сервиса}, osobye_slova [слова, которые обязаны быть услышаны],
podskazka (имена для распознавания). Ударения для сервиса — voice/udareniya.json {слово: написание}.
  python3 -m yadro.golos ozvuchit [--tolko id,id] [--zanovo]    python3 -m yadro.golos obrezat
  python3 -m yadro.golos sverit [--tolko id,id] [--popytok 3]   python3 -m yadro.golos dorozhka"""
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from yadro import media, risunok as C
from yadro.proekt import P

SR = 48000
ZAPAS, HVOST = 0.30, 0.15       # тишина перед первым словом и после последнего звука, с
TIHO = 0.004                    # ниже — тишина
GROMKO = -16.0                  # каждая реплика и врезка, LUFS
POROG = 0.9                     # совпадение услышанного с текстом
PEREVOD_S, PEREVOD_FON = 1.5, 0.4     # оригинал чисто 1,5 с, дальше под переводом ×0,4

V = P.path("voice"); CLIPS, REP, SLOVA = (os.path.join(V, d) for d in ("clips", "rep", "slova"))


def chitat(p, inache=None):
    if not os.path.exists(p): return inache
    return json.load(open(p, encoding="utf-8"))


def pisat(d, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def perevod(el):
    ov = el.get("overlay")
    return dict(ov, file=ov.get("file") or ov["olga_file"]) if ov else None


def poryadok(): return chitat(P.path(P.get("sequence", "voice/sequence.json")))


def repliki(tolko=None):
    """[{id, golos, text, lang}] — всё, что говорит сервис: диктор и переводы поверх врезок."""
    out = []
    for el in poryadok():
        if el["type"] == "pause": continue
        ov = perevod(el)
        if el["type"] != "golos": out.append({"id": os.path.splitext(el["file"])[0], "golos": el["type"], "text": el["text"], "lang": "ru"})
        elif ov: out.append({"id": os.path.splitext(ov["file"])[0], "golos": ov.get("type", "olga"), "text": ov["text"], "lang": "ru"})
    return [r for r in out if not tolko or r["id"] in tolko]


# ───────────────────────────────────────── звук
def zvuk(path, start=None, dur=None, af=None):
    cmd = [C.ffmpeg(), "-nostdin", "-v", "error"] + (["-ss", "%.3f" % start] if start is not None else []) + ["-i", path]
    cmd += (["-t", "%.3f" % dur] if dur is not None else []) + ["-vn"] + (["-af", af] if af else [])
    r = subprocess.run(cmd + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
    if r.returncode: raise RuntimeError("ГОЛОС: не читается %s — %s" % (path, r.stderr.decode("utf-8", "replace")[-200:]))
    return np.frombuffer(r.stdout, np.float32).copy()


def zapisat(a, path, *kodek):
    subprocess.run([C.ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", *kodek, path],
                   input=a.astype(np.float32).tobytes(), check=True)


def rovno(a):
    """одна постоянная прибавка до GROMKO и предел на пиках: подвижная нормировка на коротких репликах «дышит»."""
    izm = subprocess.run([C.ffmpeg(), "-v", "info", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", "-af", "loudnorm=print_format=json",
                          "-f", "null", "-"], input=a.tobytes(), capture_output=True).stderr.decode("utf-8", "replace")
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', izm)
    if not m or float(m.group(1)) < -60: return a
    r = subprocess.run([C.ffmpeg(), "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", "-af",
                        "volume=%.2fdB,alimiter=limit=0.84:level=false" % (GROMKO - float(m.group(1))),
                        "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], input=a.tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def granicy(a):
    idx = np.where(np.abs(a) > TIHO)[0]
    return (idx[0], idx[-1]) if len(idx) else (0, len(a) - 1)


# ───────────────────────────────────────── сервис озвучки
def _zapros(metod, put, telo=None, bayty=False):
    url = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/")
    r = urllib.request.Request(put if put.startswith("http") else url + put, method=metod,
                               data=json.dumps(telo).encode("utf-8") if telo is not None else None)
    r.add_header("X-API-Key", os.environ["VOICEGEN_API_KEY"])
    if telo is not None: r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=180) as o: b = o.read()
    return b if bayty else json.loads(b.decode("utf-8"))


def s_udareniyami(text):
    ud = {k.lower(): v for k, v in (chitat(os.path.join(V, "udareniya.json"), {})).items() if not k.startswith("_")}
    def zam(m):
        w = m.group(0); z = ud.get(w.lower())
        return w if not z else z[0].upper() + z[1:] if w[0].isupper() else z
    return re.sub(r"[А-Яа-яЁё]+", zam, text)


def _odna(r, shablon):
    err = ""
    for i in range(3):
        try:
            o = _zapros("POST", "/api/v1/client/tasks", {"text": s_udareniyami(r["text"]), "template_id": shablon, "auto_start": True})
            z = o.get("task") or {}; tid = z.get("task_id") or z.get("id")
            if not tid: raise RuntimeError("нет номера задачи: %s" % str(o)[:200])
            srok = time.time() + 900
            while True:
                st = _zapros("GET", "/api/v1/client/tasks/%s/state" % tid); s = (st.get("status") or "").lower()
                if s in ("completed", "done", "finished", "success"): break
                if s in ("failed", "error", "cancelled", "canceled"): raise RuntimeError(st.get("error_message") or s)
                if time.time() > srok: raise RuntimeError("задача %s не готова за 15 минут" % tid)
                time.sleep(3)
            b = _zapros("GET", st.get("result_download_url") or "/api/v1/client/tasks/%s/download" % tid, bayty=True)
            open(os.path.join(CLIPS, r["id"] + ".mp3"), "wb").write(b)
            return None
        except Exception as e:      # сеть и сервис: повтор, причина — в отчёт
            err = str(e); time.sleep(5 + 10 * i)
    return "%s: %s" % (r["id"], err)


def ozvuchit(tolko=None, zanovo=False):
    os.makedirs(CLIPS, exist_ok=True)
    nado = [r for r in repliki(tolko) if zanovo or not os.path.exists(os.path.join(CLIPS, r["id"] + ".mp3"))]
    print("ОЗВУЧКА: реплик %d, знаков %d" % (len(nado), sum(len(r["text"]) for r in nado)))
    if not nado: return
    imena = P.get("golosa_shablony") or sys.exit("ГОЛОС: в proekt.json нет golosa_shablony — у канала свой голос, по умолчанию не берётся")
    est = {t["name"]: t["id"] for t in _zapros("GET", "/api/v1/client/templates")}
    net = sorted({r["golos"] for r in nado if imena.get(r["golos"]) not in est})
    if net: sys.exit("ГОЛОС: нет шаблона для %s; в сервисе есть %s" % (net, sorted(est)))
    with ThreadPoolExecutor(3) as ex:
        bad = [e for e in ex.map(lambda r: _odna(r, est[imena[r["golos"]]]), nado) if e]
    if bad: sys.exit("ОЗВУЧКА: не вышло %d:\n%s" % (len(bad), "\n".join(bad)))


def obrezat(tolko=None):
    """clips → rep: запас перед первым словом, короткий хвост. Возвращает оборванные сервисом."""
    os.makedirs(REP, exist_ok=True); oborvany = []
    for r in repliki(tolko):
        a = zvuk(os.path.join(CLIPS, r["id"] + ".mp3")); i0, i1 = granicy(a)
        if len(a) - i1 < 0.01 * SR: oborvany.append(r["id"])
        yadro = a[i0:i1 + int(HVOST * SR)]; n0, n1 = min(len(yadro), SR // 100), min(len(yadro), 3 * SR // 100)
        yadro[:n0] *= np.linspace(0, 1, n0, dtype=np.float32); yadro[-n1:] *= np.linspace(1, 0, n1, dtype=np.float32)
        zapisat(np.concatenate([np.zeros(int(ZAPAS * SR), np.float32), yadro]), os.path.join(REP, r["id"] + ".mp3"), "-c:a", "libmp3lame", "-b:a", "192k")
    if oborvany: print("ОБРЕЗКА: звук идёт до самого конца файла — %s" % ", ".join(oborvany))
    return oborvany


# ───────────────────────────────────────── сверка на слух и время каждого слова
def norm(s): return re.sub(r"\s+", " ", re.sub(r"[^а-яa-z0-9 ]", " ", s.lower().replace("ё", "е"))).strip()


def _model():
    import whisper
    m = whisper.load_model(os.environ.get("KINO_WHISPER", "medium"), device="cpu")
    def slushat(path, lang):
        r = whisper.transcribe(m, path, language=lang, word_timestamps=True, condition_on_previous_text=False, fp16=False,
                               initial_prompt=P.get("podskazka") if lang == "ru" else None)
        return " ".join(s["text"].strip() for s in r["segments"]), \
            [{"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)} for s in r["segments"] for w in s.get("words", [])]
    return slushat


def sverit(tolko=None, popytok=3):
    slushat = _model(); osobye = [norm(x).replace(" ", "") for x in P.get("osobye_slova", [])]
    p_itog = os.path.join(V, "sverka.json"); itog = chitat(p_itog, {}); nado = repliki(tolko)
    for n in range(1, popytok + 1):
        zanovo = []
        for r in nado:
            slyshno, slova = slushat(os.path.join(REP, r["id"] + ".mp3"), r["lang"])
            t, h = norm(r["text"]), norm(slyshno); sovp = difflib.SequenceMatcher(None, h, t, autojunk=False).ratio()
            net = [k for k in osobye if k in t.replace(" ", "") and k not in h.replace(" ", "")]
            ball = round(sovp - len(net), 3); byl = itog.get(r["id"]) if n > 1 else None
            zapas = os.path.join(CLIPS, r["id"] + ".luchshaya.mp3")
            if byl and byl["ball"] >= ball:     # новая попытка не лучше — остаётся прежняя
                shutil.copy(zapas, os.path.join(CLIPS, r["id"] + ".mp3")); obrezat({r["id"]}); byl["popytok"] = n
            else:
                itog[r["id"]] = {"ball": ball, "sovpalo": round(sovp, 3), "ne_uslyshano": net, "popytok": n, "tekst": r["text"], "slyshno": slyshno}
                pisat(slova, os.path.join(SLOVA, r["id"] + ".json"))
                shutil.copy(os.path.join(CLIPS, r["id"] + ".mp3"), zapas)
            if itog[r["id"]]["ball"] < POROG: zanovo.append(r["id"])
        pisat(itog, p_itog)
        print("СВЕРКА: попытка %d, реплик %d, плохих %d %s" % (n, len(nado), len(zanovo), zanovo))
        if not zanovo or n == popytok: break
        ozvuchit(set(zanovo), zanovo=True); obrezat(set(zanovo)); nado = [r for r in nado if r["id"] in zanovo]
    for f in os.listdir(CLIPS):
        if f.endswith(".luchshaya.mp3"): os.remove(os.path.join(CLIPS, f))
    if not tolko:
        for el in poryadok():
            if el["type"] == "golos": pisat(slushat(_vrezka_wav(el), el.get("lang", "ru"))[1], os.path.join(SLOVA, "golos_%s.json" % el["n"]))
    return zanovo


# ───────────────────────────────────────── дорожка
def vrezka(el):
    p = media.resolve_asset(el["src_asset"])
    if not p: sys.exit("ГОЛОС: нет исходника врезки %s — %s" % (el["n"], el["src_asset"]))
    return zvuk(p, float(el["src_start"]), float(el["src_end"]) - float(el["src_start"]))


def _vrezka_wav(el):
    p = os.path.join(REP, "golos_%s.wav" % el["n"]); zapisat(vrezka(el), p, "-c:a", "pcm_s16le"); return p


def _slova(imya, sdvig, t0, t1):
    w = chitat(os.path.join(SLOVA, imya + ".json"))
    return w and [{"word": x["word"], "start": round(min(max(t0, x["start"] + sdvig), t1), 3), "end": round(min(t1, x["end"] + sdvig), 3)} for x in w]


def dorozhka():
    kuski = []; metki = []; n = 0
    def rep(fayl, vstyk):
        """(звук, сколько срезано спереди)"""
        p = os.path.join(REP, fayl)
        if not os.path.exists(p): sys.exit("ГОЛОС: нет реплики %s" % fayl)
        a = zvuk(p); i0, i1 = granicy(a)
        if i1 - i0 < 0.05 * SR: sys.exit("ГОЛОС: пустая реплика %s" % fayl)
        s = max(0, i0 - int(0.03 * SR)) if vstyk else 0
        return rovno(a)[s:], s / SR
    for el in poryadok():
        pauza = np.zeros(int(round(float(el.get("gap_before") or 0) * SR)), np.float32); kuski.append(pauza); n += len(pauza)
        t0 = n / SR; m = {"kind": el["type"], "n": el.get("n")}
        if el["type"] == "pause":
            a = np.zeros(int(round(float(el["dur_hint"]) * SR)), np.float32)
        elif el["type"] == "golos":
            a = rovno(vrezka(el)); ov = perevod(el); m.update({k: el.get(k) for k in ("who", "text", "src_asset", "src_start", "src_end")})
            m["words"] = _slova("golos_%s" % el["n"], t0, t0, t0 + len(a) / SR)
            if ov:
                b, srez = rep(ov["file"], True); k = int(PEREVOD_S * SR); orig = a.copy(); orig[k:] *= PEREVOD_FON
                a = np.zeros(max(len(orig), k + len(b)), np.float32); a[:len(orig)] += orig; a[k:k + len(b)] += b
                konec = t0 + PEREVOD_S + len(b) / SR
                m["overlay"] = {"text": ov["text"], "start": round(t0 + PEREVOD_S, 3), "end": round(konec, 3),
                                "words": _slova(os.path.splitext(ov["file"])[0], t0 + PEREVOD_S - srez, t0 + PEREVOD_S, konec)}
        else:
            vstyk = el.get("vstyk") or any("trim" in x for x in el.get("flags") or [])
            a, srez = rep(el["file"], vstyk)
            m.update(text=el["text"], src_file=el["file"], words=_slova(os.path.splitext(el["file"])[0], t0 - srez, t0, t0 + len(a) / SR))
        kuski.append(a); n += len(a); m.update(start=round(t0, 3), end=round(n / SR, 3)); metki.append(m)
    t = np.concatenate(kuski); pik = float(np.abs(t).max())
    if pik > 0.98: t *= 0.98 / pik
    zapisat(t, P.golos, "-c:a", "pcm_s16le"); pisat(metki, P.timing)
    bez = sum(1 for m in metki if m["kind"] != "pause" and not m.get("words"))
    print("ДОРОЖКА: %.1f с, записей %d, без времени слов %d" % (len(t) / SR, len(metki), bez))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("chto", choices=["ozvuchit", "obrezat", "sverit", "dorozhka"])
    ap.add_argument("--tolko", default=""); ap.add_argument("--zanovo", action="store_true"); ap.add_argument("--popytok", type=int, default=3)
    a = ap.parse_args(); tolko = set(filter(None, a.tolko.split(",")))
    if a.chto == "ozvuchit": ozvuchit(tolko, a.zanovo)
    elif a.chto == "obrezat": obrezat(tolko)
    elif a.chto == "sverit": sverit(tolko, a.popytok)
    else: dorozhka()
