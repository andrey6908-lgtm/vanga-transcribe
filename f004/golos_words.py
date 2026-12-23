#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004: пословный тайминг озвучки — Whisper по каждой реплике rep_NNN.mp3 (после сборки — в абсолютные секунды по timing.json).
Выход: voice/words.json [{n, word, start, end, p}] абсолютные секунды дорожки voice.mp3; voice/words_check.tsv — реплики, где распознанный текст расходится с написанным (проглоченные слоги)."""
import json, os, re, difflib, whisper, subprocess
import numpy as np
V = "voice"; SRC = os.path.join(V, "src")
timing = json.load(open(os.path.join(V, "timing.json"), encoding="utf-8"))
model = whisper.load_model(os.environ.get("MODEL", "medium"), device="cpu")
def norm(s): return re.sub(r"[^а-яa-z0-9 ]", "", s.lower().replace("ё", "е"))
words = []; check = ["n\tдлина\tсходство\tнаписано\tуслышано"]
for e in timing:
    if e["kind"] != "planeta": continue
    p = os.path.join(SRC, "rep_%03d.mp3" % e["n"])
    # та же обрезка, что в voice_build: найти первый звук, чтобы совпали нули
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32); idx = np.where(np.abs(a) > 0.004)[0]; s0 = max(0, idx[0] - int(0.02 * 48000)) / 48000 if len(idx) else 0.0
    # БЕЗ текста реплики в initial_prompt: Whisper считал его уже сказанным и выбрасывал начало реплики (24.12: реплики 17, 34, 81, 85, 112 — услышан только хвост)
    NAMES = "Собчак, Путин, Макаров, Кравчук, Ельцин, Крым, Севастополь, Донецк, Харьков, Одесса."
    best = None
    for kw in (dict(initial_prompt=NAMES), dict(), dict(temperature=0.2)):
        r = whisper.transcribe(model, p, language="ru", word_timestamps=True, condition_on_previous_text=False, **kw)
        heard = " ".join(s["text"].strip() for s in r["segments"])
        ratio = difflib.SequenceMatcher(None, norm(e["text"]), norm(heard)).ratio()
        if best is None or ratio > best[0]: best = (ratio, r, heard)
        if ratio >= 0.9: break
    ratio, r, heard = best
    for s in r["segments"]:
        for w in s.get("words", []):
            words.append(dict(n=e["n"], word=w["word"].strip(), start=round(e["start"] + 0.30 + (w["start"] - s0), 3), end=round(e["start"] + 0.30 + (w["end"] - s0), 3), p=round(w.get("probability", 0), 2)))
    check.append("%d\t%.2f\t%.2f\t%s\t%s" % (e["n"], e["end"] - e["start"], ratio, e["text"][:90], heard[:90]))
json.dump(words, open(os.path.join(V, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
open(os.path.join(V, "words_check.tsv"), "w", encoding="utf-8").write("\n".join(check))
bad = [c for c in check[1:] if float(c.split("\t")[2]) < 0.9]
print(len(words), "слов;", len(bad), "реплик со сходством < 0.9:"); print("\n".join(bad))
