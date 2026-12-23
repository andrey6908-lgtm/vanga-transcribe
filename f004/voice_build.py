#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004: сборка дорожки голоса из реплик rep_NNN.mp3 (облако). Каждая реплика — запас 0,30 с тишины перед первым словом (его слово п.19),
хвост 0,25 с; между репликами пауза 0,35 с; реплики «тишина» — по сценарию; слоты под подлинные куски = 0,25 + длина куска + 0,35 с.
Выход: voice/voice.mp3, voice/timing.json (абсолютные секунды), voice/voice_K1.mp3 + timing_K1.json (первая минута = реплики 1–18)."""
import json, os, sys, subprocess
import numpy as np
V = sys.argv[1] if len(sys.argv) > 1 else "voice"; SRC = os.path.join(V, "src"); SR = 48000
LEAD, TAIL, GAP = 0.30, 0.25, 0.35
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def save(a, p):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", "-c:a", "libmp3lame", "-b:a", "192k", p], input=a.astype(np.float32).tobytes(), check=True)
def trim(a, thr=0.004):
    """обрезать тишину по краям, оставив ровно LEAD перед первым звуком и TAIL после последнего"""
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(0.02 * SR)); e = min(len(a), idx[-1] + int(0.05 * SR)); core = a[s:e]
    f = int(0.01 * SR)
    if len(core) > 2 * f: core[:f] *= np.linspace(0, 1, f, dtype=np.float32); core[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return np.concatenate([np.zeros(int(LEAD * SR), np.float32), core, np.zeros(int(TAIL * SR), np.float32)])
reps = json.load(open(os.path.join(V, "voice_reps.json"), encoding="utf-8"))
quotes = {q["rep"]: q for q in json.load(open(os.path.join(V, "quotes.json"), encoding="utf-8"))}
out = []; timing = []; t = 0.0; prev = None
for r in reps:
    n = r["n"]
    if r["kind"] == "planeta":
        if prev == "planeta": out.append(np.zeros(int(GAP * SR), np.float32)); t += GAP
        a = trim(load(os.path.join(SRC, "rep_%03d.mp3" % n))); d = len(a) / SR
        timing.append(dict(n=n, kind="planeta", start=round(t, 3), end=round(t + d, 3), text=r["text"])); out.append(a); t += d
    elif r["kind"] == "original":
        q = quotes.get(n); cd = min(5.0, q["dur"]) if q else 4.0
        if n == 93: cd = 5.0
        slot = 0.25 + cd + 0.35; out.append(np.zeros(int(slot * SR), np.float32))
        timing.append(dict(n=n, kind="original", start=round(t, 3), end=round(t + slot, 3), clip_start=round(t + 0.25, 3), clip_dur=round(cd, 3), text=r["text"], src=q["src"] if q else None, src_start=q["start"] if q else None, src_end=q["end"] if q else None)); t += slot
    else:
        d = float(r.get("dur") or 1.0); out.append(np.zeros(int(d * SR), np.float32))
        timing.append(dict(n=n, kind="silence", start=round(t, 3), end=round(t + d, 3), text=r.get("text", ""))); t += d
    prev = r["kind"]
track = np.concatenate(out); save(track, os.path.join(V, "voice.mp3"))
json.dump(timing, open(os.path.join(V, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("voice.mp3: %.1f с = %d:%04.1f" % (t, t // 60, t % 60))
# куски: К1 = реплики 1–18 (первая минута, блоки 1–2), дальше по блокам сценария
BLOCKS = [(1, 18), (19, 37), (38, 50), (51, 57), (58, 70), (71, 83), (84, 89), (90, 108), (109, 116), (117, 126)]
for k, (a, b) in enumerate(BLOCKS, 1):
    sel = [e for e in timing if a <= e["n"] <= b]
    if not sel: continue
    s, e = sel[0]["start"], sel[-1]["end"]
    save(track[int(s * SR):int(e * SR)], os.path.join(V, "voice_K%d.mp3" % k))
    json.dump(sel, open(os.path.join(V, "timing_K%d.json" % k), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("К%d: реплики %d–%d, %.2f–%.2f (%.1f с)" % (k, a, b, s, e, e - s))
