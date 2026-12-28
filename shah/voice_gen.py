#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: озвучка ПО РЕПЛИКАМ (его правило 23.12). Только голос ПЛАНЕТА — диктор фильма; врезки подлинных
голосов озвучиваются не здесь, а вырезаются из записи в golos_cut.py. Вход shah/voice/src/segments.json
[{n, type: planeta|golos, text, pre}], выход shah/voice/clips/seg_NNN.mp3 (+ .srt) для реплик типа planeta.
Повторный запуск докачивает недостающие. Режим --redo 5,17 — перезаписать указанные реплики (его правило:
проглочен слог — реплику перезаписать)."""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "voice", "src"); CLIPS = os.path.join(HERE, "voice", "clips")
URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/"); KEY = os.environ.get("VOICEGEN_API_KEY", "")
TEMPLATE = {"planeta": "ПЛАНЕТА"}
# Подсказка произношения голосу (его слово 25.12, расхождения из ozvuchka_rashozhdeniya.md): применяется
# ТОЛЬКО к тексту, который уходит в озвучку, — в segments.json/timeline.json текст остаётся исходным.
PRONOUNCE = {"приставляли": "пристав ляли", "колоколен": "колоколе\u0301н"}
# КОНСТАНТА КАНАЛА: shah/udareniya.json (его слово 28.12.2026) — читается всегда, ключи с «_» — комментарии
PRONOUNCE.update({k: v for k, v in json.load(open(os.path.join(HERE, "udareniya.json"), encoding="utf-8")).items() if not k.startswith("_")})
_WORD_RE = re.compile(r"[А-Яа-яЁё]+")
def apply_pronounce(text):
    def repl(m):
        w = m.group(0); rep = PRONOUNCE.get(w.lower())
        if not rep: return w
        if w[0].isupper(): rep = rep[0].upper() + rep[1:]
        return rep
    return _WORD_RE.sub(repl, text)
def req(method, path, body=None, raw=False, timeout=180):
    url = path if path.startswith("http") else URL + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method); r.add_header("X-API-Key", KEY)
    if data is not None: r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=timeout) as resp: b = resp.read()
    return b if raw else json.loads(b.decode("utf-8"))
def one(i, text, tpl_id, force=False):
    mp3 = os.path.join(CLIPS, "seg_%03d.mp3" % i)
    if not force and os.path.exists(mp3) and os.path.getsize(mp3) > 1000: return i, "есть"
    speak_text = apply_pronounce(text)
    err = ""
    for attempt in range(3):
        try:
            ans = req("POST", "/api/v1/client/tasks", {"text": speak_text, "template_id": tpl_id, "include_timestamps": True, "timestamps_granularity": os.environ.get("VG_GRAN", "phrase"), "auto_start": True})
            task = ans.get("task") or {}; tid = task.get("task_id") or task.get("id")
            if not tid: raise RuntimeError("нет номера задачи: %s" % str(ans)[:200])
            deadline = time.time() + 900
            while time.time() < deadline:
                st = req("GET", "/api/v1/client/tasks/%s/state" % tid); s = (st.get("status") or "").lower()
                if s in ("completed", "done", "finished", "success"): break
                if s in ("failed", "error", "cancelled", "canceled"): raise RuntimeError("озвучка не удалась: %s" % (st.get("error_message") or s))
                time.sleep(3)
            else: raise RuntimeError("таймаут задачи %s" % tid)
            audio = req("GET", st.get("result_download_url") or "/api/v1/client/tasks/%s/download" % tid, raw=True)
            subs = req("GET", st.get("timestamps_url") or "/downloads/tasks/%s/timestamps" % tid, raw=True)
            open(mp3, "wb").write(audio); open(mp3[:-4] + ".srt", "w", encoding="utf-8").write(subs.decode("utf-8", "replace"))
            return i, "ok %.1f КБ" % (len(audio) / 1024)
        except Exception as e:  # noqa
            err = str(e); time.sleep(5 + 10 * attempt)
    return i, "ОШИБКА " + err
def main():
    if not KEY: sys.exit("нет VOICEGEN_API_KEY")
    os.makedirs(CLIPS, exist_ok=True)
    redo = set(int(x) for x in sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[1] == "--redo" else set()
    segs = json.load(open(os.path.join(SRC, "segments.json"), encoding="utf-8"))
    tpls = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}
    print("шаблоны:", sorted(tpls))
    jobs = [(s["n"], s["text"], tpls[TEMPLATE[s["type"]]], s["n"] in redo) for s in segs if s["type"] in TEMPLATE and (not redo or s["n"] in redo)]
    print("реплик: %d, знаков: %d" % (len(jobs), sum(len(j[1]) for j in jobs)))
    bad = 0
    with ThreadPoolExecutor(3) as ex:
        for i, msg in ex.map(lambda j: one(*j), jobs):
            print("seg %3d %s" % (i, msg), flush=True); bad += msg.startswith("ОШИБКА")
    try: print("баланс:", req("GET", "/api/v1/client/balance").get("available"))
    except Exception: pass
    if bad: sys.exit("не озвучено реплик: %d" % bad)
if __name__ == "__main__": main()
