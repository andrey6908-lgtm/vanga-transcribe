#!/usr/bin/env python3
"""Пост-обработка варианта H для второго (английского) канала:
окно с лицом в маске внизу слева + английские фразы (VoiceGen/ElevenLabs, голос английского канала).
Вход: out/H_mozaika.mp4, fc/*.mov (из релиза facecam.tar). Выход: out/H2_face_en.mp4 + лист."""
import json, os, subprocess, sys, time, urllib.request

URL = os.environ.get("VOICEGEN_API_URL", "https://api.qw1voicegencore.pro").rstrip("/")
KEY = os.environ.get("VOICEGEN_API_KEY", "")
EL_VOICE = "UHtKhv2fcg9KFkCkqRi1"   # голос английского канала (как в vvpen)
SPEED = 115.0   # короткие реплики под шортс — быстрее, чем у объяснялки (105)
W, H = 1080, 1920
# окно с лицом: 4:3, внизу слева, над игровой панелью
FW, FH, FX, FY, BORDER = 450, 300, 36, 1350, 4   # окно 3:2

# конфиг по имени варианта: окна с лицом (начало, конец, файл, смещение в куске) и фразы (начало, текст)
PROJECTS = {
 "H_mozaika": dict(out="out/H2_face_en.mp4",
  FACE=[(0.00, 3.33, "fc/calm.mov", 1.0), (3.33, 7.08, "fc/point.mov", 0.5),
        (7.08, 9.58, "fc/no.mov", 1.0), (9.58, 99.0, "fc/fists.mov", 1.0)],
  VOICE=[(0.15, "Watch this."), (5.00, "He gave me a rare egg. For free."),
         (7.40, "Two hours? Nope."), (9.75, "Epic fox! 387 a second!")],
  # английские мем-звуки из его папки ROBLOX\ЗВУКИ: (время, файл, громкость)
  SOUNDS=[(3.40, "snd/omg.mp3", 1.0), (5.50, "snd/letsgo.mp3", 0.9), (7.10, "snd/shock.mp3", 0.8), (9.60, "snd/gta.mp3", 0.7)]),
 "J_huevos": dict(out="out/J2_face_en.mp4",
  # новый тайминг: 0–1 старт, 1–1.83 покупка, 1.83–2.83 персонаж, 3.33–3.9 панель 3x, 3.9–5.7 Boom/Bam, 5.95–6.62 поле, 6.62–8.12 Гаргулья, 8.12–10.76 Бронто
  FACE=[(0.00, 1.83, "fc/calm.mov", 1.0), (1.83, 3.90, "fc/point.mov", 0.5),
        (3.90, 6.62, "fc/calm.mov", 3.2), (6.62, 99.0, "fc/fists.mov", 1.0)],
  VOICE=[(0.15, "Two eggs."), (1.90, "Let's open them."),
         (6.70, "Secret gargoyle! 206 million a second!"), (9.90, "And a Bronto.")],
  SOUNDS=[(1.00, "snd/ding.mp3", 0.8), (3.90, "snd/letsgo.mp3", 0.9), (6.62, "snd/shock.mp3", 0.8), (6.90, "snd/omg.mp3", 1.0), (8.20, "snd/gta.mp3", 0.7)]),
}
NAME = sys.argv[1] if len(sys.argv) > 1 else "H_mozaika"
SRC = f"out/{NAME}_en.mp4"      # английская версия: английские надписи, без оригинальной дорожки
OUT = PROJECTS[NAME]["out"]; FACE = PROJECTS[NAME]["FACE"]; VOICE = list(PROJECTS[NAME]["VOICE"])
SOUNDS = PROJECTS[NAME].get("SOUNDS", []); MUSIC = "snd/music.mp3"

def run(cmd):
    print(" ".join(cmd[:8]), "...", flush=True)
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=sys.stderr)

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", p]).decode().strip())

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

def voice(n, text):
    mp3 = f"voice/v{n}.mp3"
    if os.path.exists(mp3[:-4] + ".wav"):
        return mp3[:-4] + ".wav"
    body = {"text": text, "include_timestamps": False, "auto_start": True,
            "elevenlabs_voice_id": EL_VOICE, "voice_engine": "elevenlabs",
            "voice_engine_settings": {"speed": SPEED}}
    ans = req("POST", "/api/v1/client/tasks", body)
    task = ans.get("task") or {}
    tid = task.get("task_id") or task.get("id")
    if not tid:
        raise RuntimeError("нет номера задачи: %s" % str(ans)[:200])
    deadline = time.time() + 600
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
    # срезаем тишину в начале и в конце клипа, иначе фразы «длиннее», чем звучат
    wav = mp3[:-4] + ".wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af",
         "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
         "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse", "-ar", "48000", wav])
    print("voice", n, "%.1f КБ, %.2f с" % (len(audio) / 1024, dur(wav)), flush=True)
    return wav

def main():
    os.makedirs("voice", exist_ok=True)
    total = dur(SRC)
    clips = [voice(i, t) for i, (_, t) in enumerate(VOICE)]
    vd = [dur(c) for c in clips]
    # фразы не наезжают друг на друга: следующая начинается не раньше конца предыдущей + 0.15 с
    starts, prev_end = [], 0.0
    for (t0, _), d in zip(VOICE, vd):
        t0 = max(t0, prev_end + 0.15); starts.append(t0); prev_end = t0 + d
    VOICE[:] = [(t0, txt) for t0, (_, txt) in zip(starts, VOICE)]
    # последняя фраза не должна тянуть ролик больше чем на 0.8 с: если не влезает — ускоряем её (до 1.35x)
    t_last, _ = VOICE[-1]; avail = total + 0.8 - 0.35 - t_last
    if vd[-1] > avail and avail > 0.5:
        f = min(1.35, vd[-1] / avail)
        fast = clips[-1][:-4] + "_fast.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", clips[-1], "-af", f"atempo={f:.3f}", fast])
        clips[-1] = fast; vd[-1] = dur(fast)
        print("последняя фраза ускорена в %.2f раза -> %.2f с" % (f, vd[-1]), flush=True)
    for (t0, txt), d in zip(VOICE, vd):
        print("фраза %.2f–%.2f  %s" % (t0, t0 + d, txt), flush=True)
    # если голос всё равно длиннее ролика — последний кадр держится, пока фраза не договорится
    need = max(t0 + d for (t0, _), d in zip(VOICE, vd)) + 0.35
    ext = max(0.0, need - total)
    total = total + ext

    inputs = ["-i", SRC]
    fc, k = [], 1
    # --- видео: окна с лицом ---
    fc.append(f"[0:v]tpad=stop_mode=clone:stop_duration={ext:.3f}[v0base]")
    last = "[v0base]"
    for i, (t0, t1, f, off) in enumerate(FACE):
        inputs += ["-i", f]
        if i == len(FACE) - 1: t1 = total
        d = min(t1, total) - t0
        fc.append(f"[{k}:v]trim=start={off:.3f}:duration={d:.3f},setpts=PTS-STARTPTS+{t0:.3f}/TB,"
                  f"fps=60,crop=ih*0.9*{FW}/{FH}:ih*0.9:(iw-ih*0.9*{FW}/{FH})/2:0,scale={FW}:{FH},"
                  f"pad={FW+2*BORDER}:{FH+2*BORDER}:{BORDER}:{BORDER}:white[f{i}]")
        fc.append(f"{last}[f{i}]overlay={FX}:{FY}:eof_action=pass:enable='between(t,{t0:.3f},{min(t1,total):.3f})'[v{i}]")
        last = f"[v{i}]"; k += 1
    # --- звук: приглушаем дорожку под фразы, подмешиваем голос ---
    cond = "+".join(f"between(t,{t0-0.1:.2f},{t0+d+0.1:.2f})" for (t0, _), d in zip(VOICE, vd))
    # [0:a] — только наши удары (оригинальной дорожки нет); музыка своя, под голосом тише
    fc.append(f"[0:a]apad=pad_dur={ext:.3f}[hits]")
    inputs += ["-i", MUSIC]
    fc.append(f"[{k}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={total-0.8:.3f}:d=0.8,"
              f"volume='if({cond},0.10,0.22)':eval=frame[music]"); k += 1
    labels = ["[hits]", "[music]"]
    for t0, f, vol in SOUNDS:
        inputs += ["-i", f]
        ms = int(t0 * 1000)
        fc.append(f"[{k}:a]aresample=48000,volume={vol},adelay={ms}|{ms}[m{k}]"); labels.append(f"[m{k}]"); k += 1
    for (t0, _), c in zip(VOICE, clips):
        inputs += ["-i", c]
        ms = int(t0 * 1000)
        fc.append(f"[{k}:a]aresample=48000,volume=1.6,adelay={ms}|{ms}[s{k}]"); labels.append(f"[s{k}]"); k += 1
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first,"
              "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    run(["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", ";".join(fc),
         "-map", last, "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-c:a", "aac", "-b:a", "192k", "-r", "60", "-t", f"{total:.3f}", OUT])
    run(["ffmpeg", "-y", "-v", "error", "-i", OUT, "-vf", "fps=2,scale=180:-1,tile=8x5:padding=2:margin=2",
         "-frames:v", "1", OUT[:-4] + "_list.jpg"])
    print("OK", OUT, flush=True)

if __name__ == "__main__":
    main()
