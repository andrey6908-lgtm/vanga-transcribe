#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА: разовая проба -- как голос ПЛАНЕТА читает сокращения «эн-тэ-вэ»/«ка-гэ-бэ»
(расписаны в text.json) против варианта буквами «НТВ»/«КГБ». НЕ меняет text.json и НЕ
трогает основные сегменты -- просто кладёт 4 пробных клипа рядом, решение по звучанию
принимается отдельно (на слух или по сверке Whisper -- какой вариант даёт чистое, не
искажённое распознавание), см. words.py --probe."""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "voice", "probe")
URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/"); KEY = os.environ.get("VOICEGEN_API_KEY", "")

CASES = {
    "ntv_spelled": "Съёмка эн-тэ-вэ, осень две тысячи двадцать третьего.",
    "ntv_letters": "Съёмка НТВ, осень две тысячи двадцать третьего.",
    "kgb_spelled": "И всё это, по его словам, под контролем ка-гэ-бэ.",
    "kgb_letters": "И всё это, по его словам, под контролем КГБ.",
}

def req(method, path, body=None, raw=False, timeout=180):
    url = path if path.startswith("http") else URL + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method); r.add_header("X-API-Key", KEY)
    if data is not None: r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=timeout) as resp: b = resp.read()
    return b if raw else json.loads(b.decode("utf-8"))

def one(name, text, tpl_id):
    mp3 = os.path.join(OUT, name + ".mp3")
    ans = req("POST", "/api/v1/client/tasks", {"text": text, "template_id": tpl_id, "include_timestamps": True, "timestamps_granularity": "phrase", "auto_start": True})
    tid = (ans.get("task") or {}).get("task_id") or (ans.get("task") or {}).get("id")
    deadline = time.time() + 300
    while time.time() < deadline:
        st = req("GET", "/api/v1/client/tasks/%s/state" % tid); s = (st.get("status") or "").lower()
        if s in ("completed", "done", "finished", "success"): break
        if s in ("failed", "error", "cancelled", "canceled"): raise RuntimeError(st.get("error_message") or s)
        time.sleep(3)
    audio = req("GET", st.get("result_download_url") or "/api/v1/client/tasks/%s/download" % tid, raw=True)
    open(mp3, "wb").write(audio)
    print(name, "ok", len(audio), "байт")

def main():
    if not KEY: sys.exit("нет VOICEGEN_API_KEY")
    os.makedirs(OUT, exist_ok=True)
    tpls = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}
    tpl_id = tpls["ПЛАНЕТА"]
    for name, text in CASES.items():
        one(name, text, tpl_id)

if __name__ == "__main__":
    main()
