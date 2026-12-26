#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ: дорожка голоса. По образцу avel/voice_build.py + врезки голосом Нечая (type=nechay, вырезаны
из исходных записей по секундам) и паузы-титры (type=pause, тишина вместо грязной/ненайденной цитаты).
LEAD/GAP/GAP_BLOCK как у Авеля. Громкость врезки подгоняется под соседние реплики диктора по RMS (+-1 дБ).
Источники аудио для врезок (src=="av") уже должны лежать в nechay/voice/raw/<file>; для src=="film2" --
nechay/voice/raw/<file> (видео, аудио достаётся ffmpeg -vn напрямую по времени).
Выход: nechay/voice/voice.mp3 (48кГц), nechay/voice/timeline.json [{n,type,text,file,src_start,src_end,start,end,dur,blok}]."""
import json, os, re, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); SR = 48000
RAW = os.path.join(V, "raw")
LEAD = 0.30; GAP = 0.45; GAP_BLOCK = 0.60; TAIL = 0.05; END_SILENCE = 1.0
PAD = 0.15; FADE = 0.03  # запас и фейды для врезок голосом (его правило А2)

def load(p, ss=None, to=None):
    cmd = ["ffmpeg", "-v", "error"]
    if ss is not None:
        cmd += ["-ss", "%.3f" % ss]
    cmd += ["-i", p]
    if to is not None:
        cmd += ["-t", "%.3f" % to]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def trim(a, thr=0.004):
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(TAIL * SR)); e = min(len(a), idx[-1] + int(0.12 * SR)); return a[s:e]

def hms_to_s(hms):
    parts = hms.split(":")
    if len(parts) == 3:
        h, m, s = parts
    else:
        h = 0; m, s = parts
    return int(h) * 3600 + int(m) * 60 + float(s)

def rms_db(a):
    if a.size == 0: return -90.0
    r = np.sqrt(np.mean(np.square(a)) + 1e-12)
    return 20 * np.log10(r + 1e-12)

MIN_DUR = 0.3  # с, его правило: клип диктора короче -- брак (пустой/обрезанный)
MIN_RMS_DB = -55.0  # ниже -- тишина, значит клип не озвучился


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
    a = a.copy()
    ramp = np.linspace(0, 1, n, dtype=np.float32)
    a[:n] *= ramp
    a[-n:] *= ramp[::-1]
    return a

def cut_nechay(seg, cache):
    key = (seg["file"], seg["start"], seg["end"])
    if key in cache: return cache[key]
    path = os.path.join(RAW, seg["file"])
    st = hms_to_s(seg["start"]); en = hms_to_s(seg["end"])
    dur = max(0.2, en - st)
    ss = max(0.0, st - PAD); to = dur + 2 * PAD
    a = load(path, ss=ss, to=to)
    a = fade_edges(a, SR)
    cache[key] = a
    return a

def main():
    segs = json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
    out = []; t = 0.0; tl = []; prev_blok = None; nechay_cache = {}
    planeta_rms = []  # rolling buffer of recent diktor RMS for loudness matching
    for idx, s in enumerate(segs):
        gap = 0.0
        if out:
            gap = GAP_BLOCK if s.get("blok") != prev_blok else GAP
        pre = float(s.get("pre", 0.0)) + gap + LEAD
        out.append(np.zeros(int(pre * SR), np.float32)); t += pre
        src_start = src_end = ""; afile = ""
        if s["type"] == "planeta":
            a = trim(load(os.path.join(V, "clips", "seg_%03d.mp3" % s["n"])))
            check_clip(s["n"], a)
            planeta_rms.append(rms_db(a))
            planeta_rms[:] = planeta_rms[-6:]
        elif s["type"] == "nechay":
            a = cut_nechay(s, nechay_cache)
            target = np.mean(planeta_rms) if planeta_rms else rms_db(a)
            cur = rms_db(a)
            diff_db = target - cur
            diff_db = max(-1.0, min(1.0, diff_db))  # его правило: +-1 дБ от соседних реплик
            a = a * (10 ** (diff_db / 20.0))
            src_start, src_end, afile = s["start"], s["end"], s["file"]
        else:  # pause
            a = np.zeros(int(float(s.get("dur", 0.8)) * SR), np.float32)
        st = t; out.append(a); t += len(a) / SR
        tl.append({"n": s["n"], "type": s["type"], "text": s["text"], "file": afile,
                    "src_start": src_start, "src_end": src_end,
                    "start": round(st, 3), "end": round(t, 3), "dur": round(len(a) / SR, 3),
                    "blok": s.get("blok", "")})
        prev_blok = s.get("blok")
    out.append(np.zeros(int(END_SILENCE * SR), np.float32))
    a = np.concatenate(out); peak = float(np.abs(a).max()); a = a / peak * 0.89 if peak > 0 else a
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(V, "voice.mp3")],
                    input=a.astype(np.float32).tobytes(), check=True)
    json.dump(tl, open(os.path.join(V, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("дорожка: %.1f с, реплик всего %d (планета %d, врезок %d, пауз %d)" % (
        t, len(tl), sum(1 for x in tl if x["type"] == "planeta"),
        sum(1 for x in tl if x["type"] == "nechay"), sum(1 for x in tl if x["type"] == "pause")))

if __name__ == "__main__":
    main()
