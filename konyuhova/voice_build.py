#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА: итоговая дорожка голоса (этап Б4+Б6). По образцу nechay/voice_build.py.
ТРЕБУЕТ konyuhova/voice/src/segments.json ПОЛНЫМ -- все 120 номеров (100 планеты +
20 врезок подлинного голоса из vrezki.json). Пока vrezki.json не прислан/не полон --
этот скрипт НЕ запускать (make_segments.py напечатает, каких номеров не хватает; см.
voice_preview_build.py для чернового прогона только по 100 репликам планеты, для Б5).

Порядок на дорожке строго 1..120: 0.5 с тишины в начале, затем реплики/врезки по номерам
(пауз РОВНО ЧЕТЫРЕ: 0.5 перед 1, 0.5 перед 73, 0.3 перед 58, 2.5 после 119 -- уже заложены
в segments[].pre через make_segments.py; для всех остальных номеров запас перед первым
словом -- LEAD, 27.12 поднят до 0.5 с). Реплика 120 -- голосом ПЛАНЕТА (призыв), дальше
без звука (титры). Два голоса одновременно НЕ звучат -- дорожка одноканальная
последовательная, но на всякий случай intervals проверяются явно (assert_no_overlap)
и сборка падает при пересечении.

Выход: konyuhova/voice/voice.mp3 (48кГц) + konyuhova/voice/timing.json
[{n,type,text,file,src_start,src_end,start,end,dur}] -- пословный тайминг добавляется
отдельно words.py (whisper) поверх готовой дорожки.
"""
import json, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); SR = 48000
RAW = os.path.join(V, "raw")
LEAD = 0.5; TAIL = 0.05; END_SILENCE = 0.2  # его слово 27.12: запас 0.5с перед словом, хвост <=0.2с, пауз больше нет
PAD = 0.15; FADE = 0.03  # запас и фейды для врезок подлинного голоса
MIN_DUR = 0.3; MIN_RMS_DB = -55.0  # его правило: короче/тише -- клип не озвучился, в --redo

def load(p, ss=None, to=None):
    cmd = ["ffmpeg", "-v", "error"]
    if ss is not None: cmd += ["-ss", "%.3f" % ss]
    cmd += ["-i", p]
    if to is not None: cmd += ["-t", "%.3f" % to]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def trim(a, thr=0.004):
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(TAIL * SR)); e = min(len(a), idx[-1] + int(0.12 * SR)); return a[s:e]

def hms_to_s(hms):
    parts = hms.split(":")
    h, m, s = (parts if len(parts) == 3 else (0, *parts))
    return int(h) * 3600 + int(m) * 60 + float(s)

def rms_db(a):
    if a.size == 0: return -90.0
    r = np.sqrt(np.mean(np.square(a)) + 1e-12)
    return 20 * np.log10(r + 1e-12)

def check_clip(n, a):
    dur = len(a) / SR
    if dur < MIN_DUR:
        raise RuntimeError("seg %d: клип диктора короче %.2fс (%.3fс) -- пустой/битый, в --redo" % (n, MIN_DUR, dur))
    r = rms_db(a)
    if r < MIN_RMS_DB:
        raise RuntimeError("seg %d: клип диктора -- тишина (RMS %.1f дБ) -- не озвучился, в --redo" % (n, r))

def fade_edges(a, sr, fade_s=FADE):
    n = int(fade_s * sr)
    if a.size < 2 * n or n <= 0: return a
    a = a.copy(); ramp = np.linspace(0, 1, n, dtype=np.float32)
    a[:n] *= ramp; a[-n:] *= ramp[::-1]
    return a

def cut_vrezka(seg, cache, planeta_rms):
    key = (seg["file"], seg["start"], seg["end"])
    if key in cache: return cache[key]
    path = os.path.join(RAW, seg["file"])
    st = hms_to_s(seg["start"]); en = hms_to_s(seg["end"]); dur = max(0.2, en - st)
    a = load(path, ss=max(0.0, st - PAD), to=dur + 2 * PAD)
    a = fade_edges(a, SR)
    if planeta_rms:
        diff_db = max(-1.0, min(1.0, np.mean(planeta_rms) - rms_db(a)))
        a = a * (10 ** (diff_db / 20.0))
    cache[key] = a
    return a

def assert_no_overlap(tl):
    prev_end = -1.0
    for s in sorted(tl, key=lambda x: x["start"]):
        if s["start"] < prev_end - 1e-6:
            raise RuntimeError("ПЕРЕКРЫТИЕ голосов: seg %s начинается на %.3f, предыдущий кончается на %.3f" %
                                 (s["n"], s["start"], prev_end))
        prev_end = max(prev_end, s["end"])

def main():
    segs = json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
    if len(segs) != 120:
        raise SystemExit("segments.json неполный (%d/120) -- нужен vrezki.json со всеми 20 врезками, не запускаю финальную сборку" % len(segs))
    out = []; t = 0.0; tl = []
    vrezka_cache = {}; planeta_rms = []
    for s in segs:
        pre = s.get("pre") or LEAD  # спец-пауза (0.5/0.5/0.3/2.5) или стандартный запас 0.5с
        out.append(np.zeros(int(pre * SR), np.float32)); t += pre
        src_start = src_end = afile = ""
        if s["type"] == "planeta":
            a = trim(load(os.path.join(V, "clips", "seg_%03d.mp3" % s["n"])))
            check_clip(s["n"], a); planeta_rms.append(rms_db(a)); planeta_rms[:] = planeta_rms[-6:]
        elif s["type"] == "vrezka":
            a = cut_vrezka(s, vrezka_cache, planeta_rms)
            src_start, src_end, afile = s["start"], s["end"], s["file"]
        else:
            a = np.zeros(int(float(s.get("dur", 0.8)) * SR), np.float32)
        st = t; out.append(a); t += len(a) / SR
        tl.append({"n": s["n"], "type": s["type"], "text": s["text"], "file": afile,
                    "src_start": src_start, "src_end": src_end,
                    "start": round(st, 3), "end": round(t, 3), "dur": round(len(a) / SR, 3)})
    out.append(np.zeros(int(END_SILENCE * SR), np.float32))
    assert_no_overlap(tl)
    a = np.concatenate(out); peak = float(np.abs(a).max()); a = a / peak * 0.89 if peak > 0 else a
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(V, "voice.mp3")],
                    input=a.astype(np.float32).tobytes(), check=True)
    json.dump(tl, open(os.path.join(V, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("дорожка: %.1f с, сегментов %d (планета %d, врезок %d, пауз %d)" % (
        t, len(tl), sum(1 for x in tl if x["type"] == "planeta"),
        sum(1 for x in tl if x["type"] == "vrezka"), sum(1 for x in tl if x["type"] == "pause")))

if __name__ == "__main__":
    main()
