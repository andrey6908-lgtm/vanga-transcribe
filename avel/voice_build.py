#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ: дорожка голоса из клипов по порядку. Перед каждой репликой запас LEAD=0,30 с тишины (его правило 19), между репликами
внутри блока — GAP=0,45 с (итого 0,75 с), на границе блоков — GAP_BLOCK=0,60 с (итого 0,90 с); перед репликой — её pre
(паузы сценария [ПАУЗА N с] / [ТИШИНА N с]). Тишина в начале и конце клипа срезается до 0,05 с.
Выход: avel/voice/voice.mp3 и avel/voice/timeline.json [{n, type, text, start, end, dur, blok}] — по нему тайминг и раскадровка.
Текст реплик нигде не меняется."""
import json, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); SR = 48000
LEAD = 0.30; GAP = 0.45; GAP_BLOCK = 0.60; TAIL = 0.05; END_SILENCE = 1.0
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def trim(a, thr=0.004):
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(TAIL * SR)); e = min(len(a), idx[-1] + int(0.12 * SR)); return a[s:e]
segs = json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
out = []; t = 0.0; tl = []; prev_blok = None
for s in segs:
    a = trim(load(os.path.join(V, "clips", "seg_%03d.mp3" % s["n"])))
    if out:
        gap = GAP_BLOCK if s.get("blok") != prev_blok else GAP
    else:
        gap = 0.0
    pre = float(s.get("pre", 0.0)) + gap + LEAD
    out.append(np.zeros(int(pre * SR), np.float32)); t += pre
    st = t; out.append(a); t += len(a) / SR
    tl.append({"n": s["n"], "type": s["type"], "text": s["text"], "start": round(st, 3), "end": round(t, 3), "dur": round(len(a) / SR, 3), "blok": s.get("blok", "")})
    prev_blok = s.get("blok")
out.append(np.zeros(int(END_SILENCE * SR), np.float32))
a = np.concatenate(out); peak = float(np.abs(a).max()); a = a / peak * 0.89 if peak > 0 else a
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(V, "voice.mp3")], input=a.astype(np.float32).tobytes(), check=True)
json.dump(tl, open(os.path.join(V, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("дорожка: %.1f с, реплик %d" % (t, len(tl)))
