#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА: озвучка ПО РЕПЛИКАМ, только голос ПЛАНЕТА (диктор). Копия nechay/voice_gen.py один в один
(движок тот же, менять нечего) -- сегменты type vrezka/pause здесь не озвучиваются, для них аудио
берётся из подлинной записи отдельно в voice_build.py.
Вход konyuhova/voice/src/segments.json, выход konyuhova/voice/clips/seg_NNN.mp3 (+ .srt).
Повторный запуск докачивает недостающие. --redo 5,17 перезаписывает указанные номера (не больше
3 попыток на реплику по правилу -- redo считает сам оператор/отчёт, не этот скрипт).

TTS_OVERRIDE -- точечная подсказка движку озвучки ТОЛЬКО для отправки в TTS (на слог/с
дефисом-паузой), когда обычный текст движок читает плохо (проверено обратной расшифровкой,
см. words.py): text.json и seg["text"] в segments.json/timing.json (титры, сверка) НЕ
меняются ни одной буквой -- подменяется только то, что уходит в API запрос на синтез."""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "voice", "src"); CLIPS = os.path.join(HERE, "voice", "clips")
URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/"); KEY = os.environ.get("VOICEGEN_API_KEY", "")
TEMPLATE = {"planeta": "ПЛАНЕТА"}
TTS_OVERRIDE = {
    # 43: Пильшичи уже читается верно с дефисной подсказкой (round 2); осталось "который" ->
    # слышалось "которую" -- добавлено явное ударение (его слово 27.12, "слово не менять").
    43: "Она уезжает. В Пиль-ши-чи, к колодцу, кото́рый сама выкопала в сорок пятом.",
    93: "Восемнадцатилетняя Федора вернулась на пепелище. В сорок пятом вместе с матерью она нашла здесь род-ник и выкопала колодец.",
    66: "Собака с глазами чернее чёрного. Федора решила: быть беде.",
}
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
    err = ""
    for attempt in range(3):
        try:
            ans = req("POST", "/api/v1/client/tasks", {"text": text, "template_id": tpl_id, "include_timestamps": True, "timestamps_granularity": "phrase", "auto_start": True})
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
    jobs = [(s["n"], TTS_OVERRIDE.get(s["n"], s["text"]), tpls[TEMPLATE[s["type"]]], s["n"] in redo) for s in segs if s["type"] in TEMPLATE and (not redo or s["n"] in redo)]
    print("реплик: %d, знаков: %d" % (len(jobs), sum(len(j[1]) for j in jobs)))
    bad = 0
    with ThreadPoolExecutor(3) as ex:
        for i, msg in ex.map(lambda j: one(*j), jobs):
            print("seg %3d %s" % (i, msg), flush=True); bad += msg.startswith("ОШИБКА")
    try: print("баланс:", req("GET", "/api/v1/client/balance").get("available"))
    except Exception: pass
    if bad: sys.exit("не озвучено реплик: %d" % bad)
if __name__ == "__main__": main()
