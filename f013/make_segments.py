#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «Табло», этап Б (копия f009/make_segments.py, пути адаптированы): voice/src/tekst_planeta.txt +
tekst_olga.txt (строки "id\\tтекст", id = P001..P102 + вставка P043Q / O1..O4) -> voice/src/segments.json
[{id, type, text}]. Текст диктора не меняется ни на букву (эта копия и есть источник правды для всех
остальных шагов). P043Q — добавленная по Б1 реплика (цитата, идёт между P041 и P042 по тексту, не по
числу в id — см. ДОКЛАД по брифу-05)."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")


def load(path, kind):
    segs = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        sid, text = line.split("\t", 1)
        segs.append({"id": sid, "type": kind, "text": text})
    return segs


def main():
    planeta = load(os.path.join(SRC, "tekst_planeta.txt"), "planeta")
    olga = load(os.path.join(SRC, "tekst_olga.txt"), "olga")
    if len(planeta) != 103:
        sys.exit("ОЖИДАЛОСЬ 103 реплики ПЛАНЕТА (102 + P043Q), НАЙДЕНО %d — остановка" % len(planeta))
    if len(olga) != 4:
        sys.exit("ОЖИДАЛОСЬ 4 реплики ОЛЬГА, НАЙДЕНО %d — остановка" % len(olga))
    segs = planeta + olga
    json.dump(segs, open(os.path.join(SRC, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("реплик ПЛАНЕТА: %d, ОЛЬГА: %d, знаков ПЛАНЕТА: %d, знаков ОЛЬГА: %d" % (
        len(planeta), len(olga), sum(len(s["text"]) for s in planeta), sum(len(s["text"]) for s in olga)))


if __name__ == "__main__":
    main()
