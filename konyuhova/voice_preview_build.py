#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА: ЧЕРНОВАЯ дорожка только из 100 реплик планеты -- нужна исключительно для
обратной расшифровки (Б5) ДО того, как придут точки реза врезок подлинного голоса. Это
НЕ итоговая дорожка (ту соберёт voice_build.py, когда появится vrezki.json на все 120
номеров). Просто склеивает клипы seg_NNN.mp3 по возрастанию номера с паузой LEAD+GAP
между ними, без врезок и без спец-пауз 73/120.
Выход: konyuhova/voice/voice_preview.mp3 + konyuhova/voice/timing_preview.json."""
import json, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); SR = 48000
LEAD = 0.30; GAP = 0.45; TAIL = 0.05
MIN_DUR = 0.3; MIN_RMS_DB = -55.0

def load(p):
    cmd = ["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def trim(a, thr=0.004):
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(TAIL * SR)); e = min(len(a), idx[-1] + int(0.12 * SR)); return a[s:e]

def rms_db(a):
    if a.size == 0: return -90.0
    return 20 * np.log10(np.sqrt(np.mean(np.square(a)) + 1e-12) + 1e-12)

def main():
    segs = [s for s in json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
            if s["type"] == "planeta"]
    segs.sort(key=lambda s: s["n"])
    out = []; t = 0.0; tl = []; bad = []
    for s in segs:
        clip = os.path.join(V, "clips", "seg_%03d.mp3" % s["n"])
        if not os.path.exists(clip):
            bad.append((s["n"], "нет файла")); continue
        a = trim(load(clip))
        dur = len(a) / SR; r = rms_db(a)
        if dur < MIN_DUR or r < MIN_RMS_DB:
            bad.append((s["n"], "короткий/тихий (%.2fс, %.1fдБ)" % (dur, r))); continue
        pre = LEAD + (GAP if out else 0.0)
        out.append(np.zeros(int(pre * SR), np.float32)); t += pre
        st = t; out.append(a); t += dur
        tl.append({"n": s["n"], "text": s["text"], "start": round(st, 3), "end": round(t, 3), "dur": round(dur, 3)})
    a = np.concatenate(out) if out else np.zeros(1, np.float32)
    peak = float(np.abs(a).max()); a = a / peak * 0.89 if peak > 0 else a
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(V, "voice_preview.mp3")],
                    input=a.astype(np.float32).tobytes(), check=True)
    json.dump(tl, open(os.path.join(V, "timing_preview.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("черновая дорожка: %.1f с, реплик %d, брак: %d" % (t, len(tl), len(bad)))
    for n, msg in bad:
        print("  seg %3d -- %s" % (n, msg))

if __name__ == "__main__":
    main()
