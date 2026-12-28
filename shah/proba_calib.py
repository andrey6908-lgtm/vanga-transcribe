#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: КАЛИБРОВКА детектора ударения на размеченных его ухом образцах (28.12).
Метки: proba_1..6 — верно только 3; proba_ladyu_1..6 — верно только 6; v2 voice.mp3 по timeline: seg 3,13,14 — неверно, 9,15,16 — верно.
Слово режем Whisper'ом (word_timestamps), для каждого слова считаем набор признаков (parselmouth): позиция максимума тона и громкости,
средний тон/громкость/озвонченность по третям, длительность. Печатаем таблицу — по ней выбираем признак и порог."""
import os, re, sys, json, subprocess, numpy as np, whisper, parselmouth
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); P = os.path.join(V, "proba"); SR = 16000
def load(p, s=None, e=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(s)] if s is not None else []) + ["-i", p] + (["-t", str(e - s)] if e is not None else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
def feats(a):
    snd = parselmouth.Sound(a.astype(np.float64), SR); pt = snd.to_pitch(time_step=0.004, pitch_floor=70, pitch_ceiling=350)
    f0 = pt.selected_array["frequency"]; f0[f0 == 0] = np.nan; it = snd.to_intensity(time_step=0.004, minimum_pitch=70).values[0]
    n = len(f0); m = len(it); env = np.abs(a); w = int(0.01 * SR); rms = np.array([np.sqrt(np.mean(a[i*w:(i+1)*w]**2)) for i in range(max(1, len(a)//w))])
    def third(x, k): L = len(x); return x[int(L*k/3):int(L*(k+1)/3)]
    f = [np.nanmean(third(f0, k)) if np.sum(~np.isnan(third(f0, k))) else 0 for k in range(3)]
    i = [np.mean(third(it, k)) if len(third(it, k)) else 0 for k in range(3)]
    v = [int(np.sum(~np.isnan(third(f0, k)))) for k in range(3)]
    fmax = float(np.nanargmax(f0) / n) if np.sum(~np.isnan(f0)) else -1; imax = float(np.argmax(it) / m) if m else -1; rmax = float(np.argmax(rms) / len(rms))
    return dict(dur=round(len(a)/SR, 2), fmax=round(fmax, 2), imax=round(imax, 2), rmax=round(rmax, 2), f=[int(x) for x in f], i=[int(x) for x in i], v=v)
def word_cut(wm, path, a=None, s0=0.0):
    r = wm.transcribe(path, language="ru", word_timestamps=True, fp16=False)
    ws = [(w["start"], w["end"], w["word"]) for sg in r["segments"] for w in sg.get("words", []) if "лад" in w["word"].lower()]
    if not ws: return None, "?"
    s, e, t = ws[0]; aa = a if a is not None else load(path); return aa[int(max(0, s-0.02)*SR):int((e+0.02)*SR)], t.strip()
def main():
    wm = whisper.load_model("medium"); rows = []
    items = []
    for k in range(1, 7): items.append(("proba_%d" % k, os.path.join(P, "proba_%d.mp3" % k), k == 3))
    for k in range(1, 7): items.append(("ladyu_%d" % k, os.path.join(P, "proba_ladyu_%d.mp3" % k), k == 6))
    tl = {s["n"]: s for s in json.load(open(os.path.join(V, "timeline.json"), encoding="utf-8"))}
    for n, ok in ((3, False), (13, False), (14, False), (9, True), (15, True), (16, True)):
        seg = tl[n]; tmp = os.path.join(P, "v2_seg%d.wav" % n)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(seg["start"]), "-i", os.path.join(P, "voice.mp3"), "-t", str(seg["end"] - seg["start"]), "-ac", "1", "-ar", str(SR), tmp], check=True)
        items.append(("v2_seg%d" % n, tmp, ok))
    for name, path, ok in items:
        if not os.path.exists(path): rows.append("%-10s нет файла" % name); continue
        cut, t = word_cut(wm, path)
        if cut is None: rows.append("%-10s слово не найдено" % name); continue
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", os.path.join(P, "cal_%s.wav" % name)], input=np.concatenate([np.zeros(1600, np.float32), cut, np.zeros(1600, np.float32)]).tobytes())
        rows.append("%-10s %-7s %-8s %s" % (name, "ВЕРНО" if ok else "неверно", t, feats(cut)))
    open(os.path.join(P, "calib.txt"), "w", encoding="utf-8").write("\n".join(rows) + "\n"); print("\n".join(rows))
    print("--- SRT seg_003 (пословные метки движка?) ---"); p = os.path.join(V, "clips", "seg_003.srt"); print(open(p, encoding="utf-8", errors="replace").read()[:400] if os.path.exists(p) else "нет")
if __name__ == "__main__": main()
