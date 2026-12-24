#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010: f010_segments.json из voice/src/planeta.txt — реплики ПЛАНЕТЫ, паузы между блоками (0,9 с), 0,5 с перед врезками и перед «Снова»,
слоты подлинных записей и реплики ОЛЬГИ (задание 24.12, п. 5.5). Секунды врезок — из voice/originals.json (после пословной разметки)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
lines = [l.strip() for l in open(os.path.join(HERE, "voice/src/planeta.txt"), encoding="utf-8") if l.strip()]
O = json.load(open(os.path.join(HERE, "voice/originals.json"), encoding="utf-8"))   # clip → {file, src_start, clip_dur, quote, who}
BLOCK = ["Начнём с речи", "Семнадцатое июня", "Отматываем", "Двадцать второе сентября", "Одиннадцатое августа", "Ноябрь тридцать девятого", "Совсем другое",
         "Шестое ноября", "Апрель сорок пятого", "Пятое октября", "Февраль сорок пятого, Ялта", "Теперь ответ на наш вопрос"]
AFTER = {"Его голос страна услышит": 1, "А теперь Кремль": 2, "И вот главное для нашей истории": 3, "В октябре пятьдесят второго": 4, "Февраль сорок пятого, Ялта": 5}
segs = []
def orig(n):
    o = O[str(n)]; segs.append({"type": "pause", "seconds": 0.5})
    segs.append({"type": "original", "clip": n, "file": o["file"], "src_start": o.get("src_start", 0.0), "clip_dur": o["clip_dur"], "seconds": round(0.25 + o["clip_dur"] + 0.35, 3), "quote": o["quote"], "who": o["who"]})
for i, ln in enumerate(lines):
    if any(ln.startswith(b) for b in BLOCK) and i > 0: segs.append({"type": "pause", "seconds": 0.9})
    if ln.startswith("Снова."): segs.append({"type": "pause", "seconds": 0.5})
    segs.append({"type": "planeta", "text": ln})
    for k, n in AFTER.items():
        if ln.startswith(k): orig(n)
json.dump(segs, open(os.path.join(HERE, "voice/f010_segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("реплик:", sum(1 for s in segs if s["type"] == "planeta"), "пауз:", sum(1 for s in segs if s["type"] == "pause"), "врезок:", sum(1 for s in segs if s["type"] == "original"))
