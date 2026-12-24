#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР: реплики из stage1/kadry.tsv → irl/voice/src/segments.json [{n, blok, type, text, pre}] и текст «ИРЛЬМАЙЕР — ОЗВУЧКА».
pre — тишина перед репликой из пометок сценария: [ПАУЗА N с] / [ТИШИНА N с] суммируются; перед репликой ОЛЬГИ (окно оригинала) +1,2 с на показ немецкой строки.
Текст реплик не меняется ни на букву (его запрет)."""
import csv, json, re, sys, os
src = sys.argv[1]; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
segs = []; lines = []
for r in csv.DictReader(open(src, encoding="utf-8"), delimiter="\t"):
    pre = 0.0
    for m in re.finditer(r"(?:ПАУЗА|ТИШИНА)\s*([\d,\.]+)\s*с", r["pometka"] or ""):
        pre += float(m.group(1).replace(",", "."))
    typ = "olga" if r["golos"].strip().upper().startswith("ОЛЬГА") else "planeta"
    if typ == "olga": pre += 1.2
    n = int(r["n"]); text = r["tekst"].strip()
    if re.search(r"\d", text): print("ЦИФРА В ТЕКСТЕ (сервис склоняет неверно):", n, text[:60])
    segs.append({"n": n, "blok": r["blok"], "type": typ, "text": text, "pre": round(pre, 2)})
    lines.append("%d. [%s] %s" % (n, "ОЛЬГА" if typ == "olga" else "ПЛАНЕТА", text))
json.dump(segs, open(os.path.join(out, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(out, "ozvuchka.txt"), "w", encoding="utf-8").write("ИРЛЬМАЙЕР — ОЗВУЧКА (реплики по порядку; голос в скобках; всё остальное из сценария в озвучку не идёт)\n\n" + "\n".join(lines) + "\n")
print("реплик:", len(segs), "знаков:", sum(len(s["text"]) for s in segs), "пауз всего, с:", round(sum(s["pre"] for s in segs), 1))
