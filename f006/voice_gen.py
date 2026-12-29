#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов», этап Б: озвучка КАЖДОЙ реплики диктора ОТДЕЛЬНЫМ запросом в облаке (его правило).
Один голос: planeta -> шаблон ПЛАНЕТА (как в f001/f009 voice_gen.py, тот же шаблон).
Вход voice/src/segments.json [{id, type, text}], выход voice/clips/<id>.mp3 (+ .srt) — сырой клип сервиса,
без обрезки тишины (обрезку и запас 0,30 с перед первым словом делает voice_trim.py). Текст в segments.json
не меняется; в сам запрос уходит текст, пропущенный через voice/udareniya.json (apply_pronounce) — только
написание ударений для движка, сам текст реплики нигде не правится.
Реплики, целиком состоящие из цитаты в «…» (CITATION_IDS) — по брифу должны читаться чуть медленнее
(~0,95); проверенного параметра скорости в этом API нет (не используется больше нигде в репозитории,
гадать не стали) — отмечены в voice/src/citation_ids.txt для отчёта режиссёру, запрос уходит обычным.
Повторный запуск докачивает недостающее. --redo planeta_005,planeta_040 — перезаписать именно эти реплики."""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")
CLIPS = os.path.join(HERE, "voice", "clips")
URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/")
KEY = os.environ.get("VOICEGEN_API_KEY", "")
TEMPLATE = {"planeta": "ПЛАНЕТА"}

PRONOUNCE = {k: v for k, v in json.load(open(os.path.join(HERE, "voice", "udareniya.json"), encoding="utf-8")).items() if not k.startswith("_")}
_WORD_RE = re.compile(r"[А-Яа-яЁё]+")


def apply_pronounce(text):
    def repl(m):
        w = m.group(0)
        rep = PRONOUNCE.get(w.lower())
        if not rep:
            return w
        if w[0].isupper():
            rep = rep[0].upper() + rep[1:]
        return rep
    return _WORD_RE.sub(repl, text)


def req(method, path, body=None, raw=False, timeout=180):
    url = path if path.startswith("http") else URL + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("X-API-Key", KEY)
    if data is not None:
        r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        b = resp.read()
    return b if raw else json.loads(b.decode("utf-8"))


def one(sid, text, tpl_id, force=False):
    mp3 = os.path.join(CLIPS, "%s.mp3" % sid)
    if not force and os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
        return sid, "есть"
    speak_text = apply_pronounce(text)
    err = ""
    for attempt in range(3):
        try:
            ans = req("POST", "/api/v1/client/tasks", {"text": speak_text, "template_id": tpl_id, "include_timestamps": True,
                                                       "timestamps_granularity": "phrase", "auto_start": True})
            task = ans.get("task") or {}
            tid = task.get("task_id") or task.get("id")
            if not tid:
                raise RuntimeError("нет номера задачи: %s" % str(ans)[:200])
            deadline = time.time() + 900
            while time.time() < deadline:
                st = req("GET", "/api/v1/client/tasks/%s/state" % tid)
                s = (st.get("status") or "").lower()
                if s in ("completed", "done", "finished", "success"):
                    break
                if s in ("failed", "error", "cancelled", "canceled"):
                    raise RuntimeError("озвучка не удалась: %s" % (st.get("error_message") or s))
                time.sleep(3)
            else:
                raise RuntimeError("таймаут задачи %s" % tid)
            audio = req("GET", st.get("result_download_url") or "/api/v1/client/tasks/%s/download" % tid, raw=True)
            subs = req("GET", st.get("timestamps_url") or "/downloads/tasks/%s/timestamps" % tid, raw=True)
            open(mp3, "wb").write(audio)
            open(mp3[:-4] + ".srt", "w", encoding="utf-8").write(subs.decode("utf-8", "replace"))
            return sid, "ok %.1f КБ" % (len(audio) / 1024)
        except Exception as e:  # noqa
            err = str(e)
            time.sleep(5 + 10 * attempt)
    return sid, "ОШИБКА " + err


def main():
    if not KEY:
        sys.exit("нет VOICEGEN_API_KEY")
    os.makedirs(CLIPS, exist_ok=True)
    redo = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[1] == "--redo" else set()
    segs = json.load(open(os.path.join(SRC, "segments.json"), encoding="utf-8"))
    citation_ids = [s["id"] for s in segs if re.match(r"^«.*»\.?$", s["text"].strip())]
    open(os.path.join(SRC, "citation_ids.txt"), "w", encoding="utf-8").write(",".join(citation_ids))
    print("реплик-цитат целиком в «…» (скорость ~0,95 по брифу, параметр API не подтверждён): %d -> %s" % (
        len(citation_ids), ",".join(citation_ids)))
    tpls = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}
    print("шаблоны:", sorted(tpls))
    jobs = [(s["id"], s["text"], tpls[TEMPLATE[s["type"]]], s["id"] in redo) for s in segs if (not redo or s["id"] in redo)]
    print("реплик: %d, знаков: %d" % (len(jobs), sum(len(j[1]) for j in jobs)))
    bad = 0
    with ThreadPoolExecutor(3) as ex:
        for sid, msg in ex.map(lambda j: one(*j), jobs):
            print("%s %s" % (sid, msg), flush=True)
            bad += msg.startswith("ОШИБКА")
    try:
        print("баланс:", req("GET", "/api/v1/client/balance").get("available"))
    except Exception:
        pass
    if bad:
        sys.exit("не озвучено реплик: %d" % bad)


if __name__ == "__main__":
    main()
