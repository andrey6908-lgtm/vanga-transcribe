"""ПЕТУХ ДЛЯ БОРИСА: озвучка через VoiceGen одним куском.
python3 golos.py <файл текста> <имя выхода без расширения> <движок>
движок: planeta  — шаблон ПЛАНЕТА сервиса (Cartesia), текст с метками как есть
        eleven:<voice_id>[:<model_id>] — ElevenLabs напрямую, модель по умолчанию eleven_v4
Метки эмоций [в скобках] НЕ удаляются: их должен понять движок."""
import json, os, sys, time, urllib.request, urllib.error
URL = (os.environ.get("VOICEGEN_API_URL") or "https://api.qw1voicegencore.pro").rstrip("/"); KEY = os.environ["VOICEGEN_API_KEY"]

def req(method, path, body=None, raw=False):
    r = urllib.request.Request(path if path.startswith("http") else URL + path,
                               data=json.dumps(body).encode() if body is not None else None, method=method)
    r.add_header("X-API-Key", KEY)
    if body is not None: r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=180) as resp: b = resp.read()
    return b if raw else json.loads(b.decode())

src, out, engine = sys.argv[1], sys.argv[2], sys.argv[3]
text = open(src, encoding="utf-8").read().strip()
print("текст: %d знаков" % len(text))
if engine == "planeta":
    tpl = {t["name"]: t["id"] for t in req("GET", "/api/v1/client/templates")}["ПЛАНЕТА"]
    body = {"text": text, "template_id": tpl, "include_timestamps": True, "timestamps_granularity": "phrase", "auto_start": True}
else:
    parts = engine.split(":"); vid = parts[1]; model = parts[2] if len(parts) > 2 else "eleven_v4"
    body = {"text": text, "elevenlabs_voice_id": vid, "voice_engine": "elevenlabs", "model_id": model,
            "include_timestamps": True, "timestamps_granularity": "phrase", "auto_start": True}
try:
    ans = req("POST", "/api/v1/client/tasks", body)
except urllib.error.HTTPError as e:
    msg = e.read().decode("utf-8", "replace")[:500]; print("ОТКАЗ HTTP %s: %s" % (e.code, msg))
    if "model" in msg.lower() and engine != "planeta":
        body.pop("model_id"); print("повтор без model_id"); ans = req("POST", "/api/v1/client/tasks", body)
    else: raise
task = ans.get("task") or ans; tid = task.get("task_id") or task.get("id"); print("задача", tid)
print("ответ на создание:", json.dumps({k: v for k, v in task.items() if k not in ("text",)}, ensure_ascii=False)[:1500])
for _ in range(240):
    st = req("GET", "/api/v1/client/tasks/%s/state" % tid); s = (st.get("status") or "").lower()
    if s in ("completed", "done", "finished", "success"): break
    if s in ("failed", "error", "cancelled", "canceled"): raise SystemExit("задача не удалась: %s" % json.dumps(st, ensure_ascii=False)[:800])
    time.sleep(5)
print("состояние:", json.dumps({k: v for k, v in st.items() if k not in ("text",)}, ensure_ascii=False)[:2000])
audio = req("GET", st.get("result_download_url") or "/api/v1/client/tasks/%s/download" % tid, raw=True)
open(out + ".mp3", "wb").write(audio); print("mp3: %.1f КБ" % (len(audio) / 1024))
try:
    subs = req("GET", st.get("timestamps_url") or "/downloads/tasks/%s/timestamps" % tid, raw=True)
    open(out + ".srt", "wb").write(subs); print("srt: %d байт" % len(subs))
except Exception as e: print("srt не дали:", str(e)[:120])
print("баланс:", json.dumps(req("GET", "/api/v1/client/balance"), ensure_ascii=False)[:400])
