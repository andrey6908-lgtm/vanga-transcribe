#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР: пословный тайминг озвучки — Whisper medium с word_timestamps по каждому клипу seg_NNN.mp3, сдвиг на start из timeline.json.
Выход irl/voice/words.json [{n, word, start, end, p}] и irl/voice/words_check.txt (расшифровка против текста реплики — ловить проглоченные слоги/срезанные слова)."""
import json, os, re, difflib, whisper
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice")
tl = json.load(open(os.path.join(V, "timeline.json"), encoding="utf-8"))
m = whisper.load_model("medium", device="cpu")
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))
words = []; check = []
for s in tl:
    r = whisper.transcribe(m, os.path.join(V, "clips", "seg_%03d.mp3" % s["n"]), language="ru", word_timestamps=True, condition_on_previous_text=False, initial_prompt="Алоис Ирльмайер, Фрайлассинг, Лауфен, Розенхайм, Адльмайер, Берндт, Вестентаннер, Бернадот, Бендер, Ахен, Бакмунд, Доблер, Штефан.")
    heard = " ".join(seg["text"].strip() for seg in r["segments"])
    off = s["start"] - (r["segments"][0]["start"] if r["segments"] else 0.0)
    for seg in r["segments"]:
        for w in seg.get("words", []):
            words.append({"n": s["n"], "word": w["word"].strip(), "start": round(s["start"] + w["start"], 2), "end": round(s["start"] + w["end"], 2), "p": round(w.get("probability", 0), 2)})
    ratio = difflib.SequenceMatcher(None, norm(heard), norm(s["text"])).ratio()
    flag = "" if ratio > 0.9 else "  <-- ПРОВЕРИТЬ"
    check.append("%3d %s %.2f%s\n    текст:   %s\n    слышно:  %s" % (s["n"], s["type"], ratio, flag, s["text"], heard))
json.dump(words, open(os.path.join(V, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
open(os.path.join(V, "words_check.txt"), "w", encoding="utf-8").write("\n".join(check))
print("слов:", len(words)); print("\n".join(c for c in check if "ПРОВЕРИТЬ" in c))
