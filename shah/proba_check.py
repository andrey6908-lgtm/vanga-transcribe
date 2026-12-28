#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: ПРОВЕРКА УДАРЕНИЯ «ладья» без ушей (его упрёк 28.12 «а ты сам проверить не мог?»).
Whisper (word_timestamps) находит слово в каждом клипе, слово вырезается; по огибающей RMS считаем, где лежит
центр громкости и доля энергии в хвосте слова (ударный последний слог = энергия смещена к концу). Эталоны: proba_1 (лАдья,
неверно) и proba_3 (ладьЯ, верно). Выход: voice/proba/check.txt + вырезки слов word_<клип>_<k>.wav (пауза вокруг 0,15 с)."""
import os, re, sys, glob, json, subprocess, numpy as np, whisper
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); OUT = os.path.join(V, "proba"); SR = 16000
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def feats(a):
    w = int(0.01 * SR); n = len(a) // w
    env = np.array([np.sqrt(np.mean(a[i * w:(i + 1) * w] ** 2)) for i in range(max(1, n))]); e = env ** 2; c = np.cumsum(e) / max(e.sum(), 1e-9)
    cent = float(np.searchsorted(c, 0.5)) / max(1, len(e)); tail = float(e[int(len(e) * 0.55):].sum() / max(e.sum(), 1e-9))
    return dict(dur=len(a) / SR, cent=round(cent, 3), tail=round(tail, 3), peak_pos=round(float(np.argmax(env)) / max(1, len(env)), 3))
def main():
    model = whisper.load_model("medium"); rows = []; refs = {}
    files = sorted(glob.glob(os.path.join(OUT, "proba_1.mp3")) + glob.glob(os.path.join(OUT, "proba_3.mp3")) + [os.path.join(V, "clips", "seg_%03d.mp3" % n) for n in (3, 9, 13, 14, 15, 16, 17)])
    for p in files:
        a = load(p); r = model.transcribe(p, language="ru", word_timestamps=True, fp16=False)
        k = 0
        for seg in r["segments"]:
            for wd in seg.get("words", []):
                t = re.sub(r"[^а-яё]", "", wd["word"].lower())
                if not t.startswith("лад"): continue
                k += 1; s, e = max(0, wd["start"] - 0.02), wd["end"] + 0.02; cut = a[int(s * SR):int(e * SR)]; f = feats(cut)
                name = os.path.basename(p).replace(".mp3", "") + "_%d" % k; f.update(clip=name, word=t); rows.append(f)
                pad = np.zeros(int(0.15 * SR), np.float32); snd = np.concatenate([pad, cut, pad])
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", os.path.join(OUT, "word_%s.wav" % name)], input=snd.tobytes(), check=True)
                if name.startswith("proba_1"): refs["wrong"] = f
                if name.startswith("proba_3"): refs["right"] = f
    lines = ["эталоны: неверно(лАдья)=%s  верно(ладьЯ)=%s" % (refs.get("wrong"), refs.get("right")), ""]
    for f in rows:
        verdict = "?"
        if "wrong" in refs and "right" in refs:
            dw = abs(f["tail"] - refs["wrong"]["tail"]) + abs(f["cent"] - refs["wrong"]["cent"]); dr = abs(f["tail"] - refs["right"]["tail"]) + abs(f["cent"] - refs["right"]["cent"])
            verdict = "ПОХОЖЕ НА ВЕРНО" if dr < dw else "ПОХОЖЕ НА НЕВЕРНО"
        lines.append("%-12s %-8s dur=%.2f cent=%.2f tail=%.2f peak=%.2f  %s" % (f["clip"], f["word"], f["dur"], f["cent"], f["tail"], f["peak_pos"], verdict))
    open(os.path.join(OUT, "check.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))
if __name__ == "__main__": main()
