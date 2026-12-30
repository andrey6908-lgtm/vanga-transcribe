#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inflation explainer (English): voice-over by replicas, same PLANETA voice.
Вход  vvp/voice/src/SCENARIO.md (строки «N. текст»).
Выход vvp/voice/clips/seg_NNN.mp3 (+ .srt) и vvp/voice/replicas.json с длительностями.
Повторный запуск докачивает недостающее; --redo 5,17 перезаписывает указанные номера."""
import json, os, re, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice"); CLIPS = os.path.join(SRC, "clips")
URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/")
KEY = os.environ.get("VOICEGEN_API_KEY", "")
TEMPLATE = "ПЛАНЕТА"            # русская линия; английская озвучивается голосом ниже
SPEED = 105.0                   # скорость речи английского канала, проценты (его слово 30.12)
EL_VOICE = "UHtKhv2fcg9KFkCkqRi1"  # голос английского канала (ElevenLabs), закреплён 29.12.2026

# Аббревиатура читается по буквам, иначе сервис произносит «вып».
def apply_pronounce(text):
    return re.sub(r"\bВВП\b", "вэ-вэ-пэ", text)


def replicas():
    out = []
    for line in open(os.path.join(SRC, "src", "SCENARIO.md"), encoding="utf-8"):
        m = re.match(r"^(\d+)\.\s+(.*\S)\s*$", line)
        if m:
            out.append({"n": int(m.group(1)), "text": m.group(2)})
    return out


def req(method, path, body=None, raw=False, timeout=240):
    url = path if path.startswith("http") else URL + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("X-API-Key", KEY)
    if data is not None:
        r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        b = resp.read()
    return b if raw else json.loads(b.decode("utf-8"))


def one(n, text, tpl_id, force=False):
    mp3 = os.path.join(CLIPS, "seg_%03d.mp3" % n)
    if not force and os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
        return n, "есть"
    err = ""
    for attempt in range(3):
        try:
            body = {"text": apply_pronounce(text), "include_timestamps": True,
                    "timestamps_granularity": "phrase", "auto_start": True}
            if EL_VOICE:
                body["elevenlabs_voice_id"] = EL_VOICE
                body["voice_engine"] = "elevenlabs"
                body["voice_engine_settings"] = {"speed": SPEED}
            else:
                body["template_id"] = tpl_id
            ans = req("POST", "/api/v1/client/tasks", body)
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
            try:
                audio = req("GET", "/api/v1/client/tasks/%s/download" % tid, raw=True)
            except Exception:
                audio = req("GET", st.get("result_download_url"), raw=True)
            open(mp3, "wb").write(audio)
            try:
                subs = req("GET", st.get("timestamps_url") or "/downloads/tasks/%s/timestamps" % tid, raw=True)
                open(mp3[:-4] + ".srt", "w", encoding="utf-8").write(subs.decode("utf-8", "replace"))
            except Exception:
                pass
            return n, "ok %.1f КБ" % (len(audio) / 1024)
        except Exception as e:  # noqa
            err = str(e); time.sleep(5 + 10 * attempt)
    return n, "ОШИБКА " + err


def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return round(float(out), 3) if out else 0.0


def main():
    if not KEY:
        sys.exit("нет VOICEGEN_API_KEY")
    os.makedirs(CLIPS, exist_ok=True)
    redo = set(int(x) for x in sys.argv[2].split(",") if x) if len(sys.argv) > 2 and sys.argv[1] == "--redo" else set()
    segs = replicas()
    print("реплик: %d, знаков: %d" % (len(segs), sum(len(s["text"]) for s in segs)))
    tpls = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}
    print("шаблоны:", sorted(tpls))
    tid = tpls.get(TEMPLATE)
    jobs = [(s["n"], s["text"], tid, s["n"] in redo) for s in segs if not redo or s["n"] in redo]
    bad = 0
    with ThreadPoolExecutor(3) as ex:
        for n, msg in ex.map(lambda j: one(*j), jobs):
            print("seg %3d %s" % (n, msg), flush=True)
            bad += msg.startswith("ОШИБКА")
    for s in segs:
        p = os.path.join(CLIPS, "seg_%03d.mp3" % s["n"])
        s["dur"] = dur(p) if os.path.exists(p) else 0.0
        if s["dur"] < 0.8:
            bad += 1
            print("ПУСТО/КОРОТКО seg %d: %.2f с" % (s["n"], s["dur"]))
    json.dump(segs, open(os.path.join(SRC, "replicas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("сумма голоса: %.1f с" % sum(s["dur"] for s in segs))
    try:
        print("баланс:", req("GET", "/api/v1/client/balance").get("available"))
    except Exception:
        pass
    if bad:
        sys.exit("проблемных реплик: %d" % bad)


if __name__ == "__main__":
    main()
