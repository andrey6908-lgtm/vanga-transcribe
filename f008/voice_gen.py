#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов»: озвучка ПО РЕПЛИКАМ, голос ПЛАНЕТА (диктор; «Ольги» в этом фильме нет — задание Б1).
Вход f008/voice/replicas.json [{n, type: planeta|golos, text, ...}] — синтезируются только type=="planeta"
(подлинные голоса Немцова и Горбачёва берутся из записи, не синтезируются — задание «ПРАВИЛА» п.6).
Выход f008/voice/clips/seg_NNN.mp3 (+ .srt), NNN = номер реплики в сценарии. Повторный запуск докачивает
недостающее; --redo 5,17 перезаписывает указанные номера (слог проглочен/ударение не то — переозвучить)."""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "voice"); CLIPS = os.path.join(HERE, "voice", "clips")
URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/"); KEY = os.environ.get("VOICEGEN_API_KEY", "")
TEMPLATE = {"planeta": "ПЛАНЕТА"}

# Ударения (раздел сценария «Ударения для озвучки», 26.12.2026) — U+0301 после ударной гласной.
# Текст в replicas.json/timing.json остаётся исходным: ударение применяется только к строке, уходящей в синтез.
_ACCENT = {
    "немцов": "немц́ов", "немцова": "немц́ова", "немцову": "немц́ову", "немцовым": "немц́овым", "немцове": "немц́ове",
    "горбачёв": "горбач́ёв", "горбачёва": "горбач́ёва", "горбачёву": "горбач́ёву", "горбачёвым": "горбач́ёвым", "горбачёве": "горбач́ёве",
    "дудаев": "дуда́ев", "дудаева": "дуда́ева",
    "мухудинов": "мухуд́инов", "мухудинова": "мухуд́инова",
    "венедиктов": "венед́иктов", "венедиктова": "венед́иктова", "венедиктовым": "венед́иктовым",
    "новоазовск": "новоаз́овск",
    "мариуполь": "мари́уполь", "мариуполе": "мари́уполе",
    "херсон": "херс́он", "херсона": "херс́она", "херсоне": "херс́оне",
    "запорожье": "запор́ожье", "запорожьем": "запор́ожьем",
    "донбасс": "донб́асс", "донбасса": "донб́асса",
    "шпигель": "шп́игель",
    "беловежская": "белов́ежская", "беловежской": "белов́ежской", "пуща": "п́уща", "пуще": "п́уще",
    "гаага": "га́ага", "гааге": "га́аге", "гаагская": "га́агская",
    "милан": "мил́ан", "милане": "мил́ане",
    "москворецкий": "москвор́ецкий", "москворецкому": "москвор́ецкому",
    "керченский": "ќерченский", "керченском": "ќерченском", "керченского": "ќерченского",
    "обнулились": "обнул́ились",
    "вполуха": "вполух́а",
}
_WORD_RE = re.compile(r"[А-Яа-яЁё]+")


def apply_pronounce(text):
    # ВТО читать «вэ-тэ-о», не «вто» (раздел «Ударения»)
    text = re.sub(r"\bВТО\b", "вэ-тэ-о", text)

    def repl(m):
        w = m.group(0); rep = _ACCENT.get(w.lower())
        if not rep:
            return w
        if w[0].isupper():
            rep = rep[0].upper() + rep[1:]
        return rep
    return _WORD_RE.sub(repl, text)


def req(method, path, body=None, raw=False, timeout=180):
    url = path if path.startswith("http") else URL + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method); r.add_header("X-API-Key", KEY)
    if data is not None: r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=timeout) as resp: b = resp.read()
    return b if raw else json.loads(b.decode("utf-8"))


def one(n, text, tpl_id, force=False):
    mp3 = os.path.join(CLIPS, "seg_%03d.mp3" % n)
    if not force and os.path.exists(mp3) and os.path.getsize(mp3) > 1000: return n, "есть"
    speak_text = apply_pronounce(text)
    err = ""
    for attempt in range(3):
        try:
            ans = req("POST", "/api/v1/client/tasks", {"text": speak_text, "template_id": tpl_id, "include_timestamps": True, "timestamps_granularity": "phrase", "auto_start": True})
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
            return n, "ok %.1f КБ" % (len(audio) / 1024)
        except Exception as e:  # noqa
            err = str(e); time.sleep(5 + 10 * attempt)
    return n, "ОШИБКА " + err


def main():
    if not KEY: sys.exit("нет VOICEGEN_API_KEY")
    os.makedirs(CLIPS, exist_ok=True)
    redo = set(int(x) for x in sys.argv[2].split(",") if x) if len(sys.argv) > 2 and sys.argv[1] == "--redo" else set()
    segs = json.load(open(os.path.join(SRC, "replicas.json"), encoding="utf-8"))
    tpls = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}
    print("шаблоны:", sorted(tpls))
    jobs = [(s["n"], s["text"], tpls[TEMPLATE[s["type"]]], s["n"] in redo) for s in segs if s["type"] in TEMPLATE and (not redo or s["n"] in redo)]
    print("реплик: %d, знаков: %d" % (len(jobs), sum(len(j[1]) for j in jobs)))
    bad = 0
    with ThreadPoolExecutor(3) as ex:
        for n, msg in ex.map(lambda j: one(*j), jobs):
            print("seg %3d %s" % (n, msg), flush=True); bad += msg.startswith("ОШИБКА")
    try: print("баланс:", req("GET", "/api/v1/client/balance").get("available"))
    except Exception: pass
    if bad: sys.exit("не озвучено реплик: %d" % bad)


if __name__ == "__main__":
    main()
