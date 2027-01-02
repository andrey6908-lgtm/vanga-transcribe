"""ПЕТУХ ДЛЯ БОРИСА: свои звуки керамического стола через VoiceGen /media/sfx (+ тихий музыкальный фон /media/music).
Очередь сервиса ≤5 задач, при «перегружен» — повтор. Выход: zvuk/<имя>.mp3"""
import json, os, sys, time, urllib.request, urllib.error
URL = (os.environ.get("VOICEGEN_API_URL") or "https://api.qw1voicegencore.pro").rstrip("/"); KEY = os.environ["VOICEGEN_API_KEY"]
OUT = "zvuk"; os.makedirs(OUT, exist_ok=True)
SFX = [
 ("stuk_keramiki", "a small glazed ceramic figurine set down gently on a ceramic table, single soft clink, close, dry, no reverb", 1.2),
 ("stuk_plitki", "a heavy glazed ceramic tile placed flat on a stone table, single dull clack, close, dry, no reverb", 1.2),
 ("hrust_glazuri", "a fine crack spreading through glazed porcelain, short dry crackle, close up, no reverb", 1.5),
 ("zvon_tonkiy", "a single light tap on a porcelain cup, thin clear ring, short, quiet", 1.5),
 ("shelest_bumagi", "a single sheet of paper slid across a smooth ceramic table, soft rustle, close, dry", 1.5),
 ("mazok_kisti", "one short wet paintbrush stroke on a ceramic plate, soft swish, close, dry", 1.0),
 ("stuk_dereva", "a small wooden crate set down on a table, dull wooden thud, close, dry", 1.2),
 ("poezd_daleko", "a train rolling at steady speed heard from inside a carriage, soft wheel clatter, muffled, no voices", 4.0),
 ("vydoh", "a quiet human exhale close to the microphone, soft, short", 1.5),
 ("karandash", "a pencil writing quickly on paper, short, close, dry", 1.5),
 ("dva_stuka", "two small ceramic tiles set down on a table one after another, two soft clacks, close, dry", 1.5),
]
MUSIC = ("fon_struny", "very quiet sustained low cello and viola drone, slow, no melody, no rhythm, no percussion, minimal, calm, cinematic, soft", 60)

def req(method, path, body=None, raw=False):
    r = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None, method=method)
    r.add_header("X-API-Key", KEY)
    if body is not None: r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=180) as resp: b = resp.read()
    return b if raw else json.loads(b.decode())

def zakaz(kind, name, text, dur):
    body = {"text": text, "duration_seconds": dur, "prompt_influence": 0.6} if kind == "sfx" else {"prompt": text, "duration_seconds": dur}
    for i in range(12):
        try:
            ans = req("POST", "/api/v1/client/media/" + kind, body); tid = (ans.get("task") or ans).get("task_id") or (ans.get("task") or ans).get("id")
            print(name, "задача", tid, str(ans)[:160]); return tid
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:200]; print(name, "HTTP", e.code, msg); time.sleep(20 if e.code in (409, 429, 503) else 5)
    return None

def zhdat(name, tid):
    for _ in range(90):
        st = req("GET", "/api/v1/client/media/tasks/%s" % tid); s = (st.get("status") or "").lower()
        if s in ("done", "completed", "finished", "success"):
            b = req("GET", "/api/v1/client/media/tasks/%s/files/0" % tid, raw=True); open(os.path.join(OUT, name + ".mp3"), "wb").write(b)
            print(name, "готов, %.1f КБ" % (len(b) / 1024)); return True
        if s in ("failed", "error", "cancelled"): print(name, "ОШИБКА", str(st)[:300]); return False
        time.sleep(4)
    print(name, "ТАЙМАУТ"); return False

todo = [("sfx",) + s for s in SFX] + [("music",) + MUSIC]
active = []
while todo or active:
    while todo and len(active) < 4:
        kind, name, text, dur = todo.pop(0); tid = zakaz(kind, name, text, dur)
        if tid: active.append((name, tid))
    if active:
        name, tid = active.pop(0); zhdat(name, tid)
print("итог:", sorted(os.listdir(OUT)))
