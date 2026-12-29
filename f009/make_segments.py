#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт», этап Б: voice/src/tekst_planeta.txt + tekst_olga.txt (строки "id\\tтекст",
id = planeta_001..planeta_128 / olga_01..olga_13) -> voice/src/segments.json [{id, type, text}].
Текст диктора не меняется ни на букву (эта копия и есть источник правды для всех остальных шагов)."""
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
    if len(planeta) != 128:
        sys.exit("ОЖИДАЛОСЬ 128 реплик ПЛАНЕТА, НАЙДЕНО %d — остановка" % len(planeta))
    if len(olga) != 13:
        sys.exit("ОЖИДАЛОСЬ 13 реплик ОЛЬГА, НАЙДЕНО %d — остановка" % len(olga))
    segs = planeta + olga
    json.dump(segs, open(os.path.join(SRC, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("реплик ПЛАНЕТА: %d, ОЛЬГА: %d, знаков ПЛАНЕТА: %d, знаков ОЛЬГА: %d" % (
        len(planeta), len(olga), sum(len(s["text"]) for s in planeta), sum(len(s["text"]) for s in olga)))


if __name__ == "__main__":
    main()
