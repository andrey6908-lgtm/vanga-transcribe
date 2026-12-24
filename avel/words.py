#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ: пословный тайминг озвучки — Whisper medium с word_timestamps по каждому клипу seg_NNN.mp3, сдвиг на start из timeline.json.
Выход avel/voice/words.json [{n, word, start, end, p}] и avel/voice/words_check.txt (расшифровка против текста реплики — ловить
проглоченные слоги/срезанные слова)."""
import json, os, re, difflib, whisper
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice")
tl = json.load(open(os.path.join(V, "timeline.json"), encoding="utf-8"))
m = whisper.load_model("medium", device="cpu")
PROMPT = ("Авель, Лешевич-Бородулич, Шабельский-Борк, Кирибей, Герингер, Нилус, Энгельгардт, Ермолов, Самойлов, Макаров, "
          "Потёмкина, Мотовилова, Урусова, Олсуфьев, Кузнецов, Шлиссельбург, Таганрог, Гатчина, Дивеевский, Спасо-Евфимиев, "
          "равелин, Земщина, Харбин, Коломна, Валаам, Соловки, Милюков, Набоков.")
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))
words = []; check = []
for s in tl:
    r = whisper.transcribe(m, os.path.join(V, "clips", "seg_%03d.mp3" % s["n"]), language="ru", word_timestamps=True, condition_on_previous_text=False, initial_prompt=PROMPT)
    heard = " ".join(seg["text"].strip() for seg in r["segments"])
    for seg in r["segments"]:
        for w in seg.get("words", []):
            words.append({"n": s["n"], "word": w["word"].strip(), "start": round(s["start"] + w["start"], 2), "end": round(s["start"] + w["end"], 2), "p": round(w.get("probability", 0), 2)})
    ratio = difflib.SequenceMatcher(None, norm(heard), norm(s["text"])).ratio()
    flag = "" if ratio > 0.9 else "  <-- ПРОВЕРИТЬ"
    check.append("%3d %s %.2f%s\n    текст:   %s\n    слышно:  %s" % (s["n"], s["type"], ratio, flag, s["text"], heard))
json.dump(words, open(os.path.join(V, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
open(os.path.join(V, "words_check.txt"), "w", encoding="utf-8").write("\n".join(check))
print("слов:", len(words)); print("\n".join(c for c in check if "ПРОВЕРИТЬ" in c))
