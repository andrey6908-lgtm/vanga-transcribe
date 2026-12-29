#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов», этап Б: voice/src/tekst_planeta.txt (строки "id\\tтекст", id = planeta_001..planeta_170,
один голос ПЛАНЕТА) -> voice/src/segments.json [{id, type, text}]. Текст диктора не меняется ни на букву
(эта копия и есть источник правды для всех остальных шагов). Реплика planeta_035 (номер 40 сценария,
«Эта съёмка потом попадёт в Гаагский трибунал…») решением А2 НЕ кладётся в дорожку (f006/voice_build6.py
её пропускает по ПЛАН-ДОРОЖКИ.tsv, skip=1) — но клип озвучить можно (дешевле, чем думать), поэтому здесь
остаётся в общем списке 170."""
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
    if len(planeta) != 170:
        sys.exit("ОЖИДАЛОСЬ 170 реплик ПЛАНЕТА, НАЙДЕНО %d — остановка" % len(planeta))
    segs = planeta
    json.dump(segs, open(os.path.join(SRC, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("реплик ПЛАНЕТА: %d, знаков: %d" % (len(planeta), sum(len(s["text"]) for s in planeta)))


if __name__ == "__main__":
    main()
