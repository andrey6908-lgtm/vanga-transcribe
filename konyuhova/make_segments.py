#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (этап Б, озвучка): konyuhova/text.json (+ konyuhova/vrezki.json, когда появится)
-> konyuhova/voice/src/segments.json [{n, type: planeta|vrezka|pause, text, pre}].

По образцу nechay/make_segments.py, под другой формат входа (нет tekst.txt с разметкой --
номера реплик уже даны словарём text.json, 100 штук, остальные 20 номеров 1..120 это врезки
подлинного голоса, которые готовит отдельный агент и присылает в vrezki.json).

Текст диктора (text.json) НЕ меняется ни одной буквой -- этот скрипт его только читает.

Пока vrezki.json нет/неполный: выводит ТОЛЬКО 100 реплик планеты (это ожидаемо на шаге Б1-Б3,
чтобы озвучить диктора не дожидаясь точек реза) и печатает, каких номеров 1..120 не хватает.

Паузы РОВНО ЧЕТЫРЕ (его слово 27.12, другой пауз нет -- стандартный запас перед каждой
репликой/врезкой задаёт LEAD в voice_build.py, сейчас 0.5 с, см. там):
  - 0.5 с тишины в начале (перед сегментом 1);
  - 0.5 с перед врезкой 73;
  - 0.3 с перед репликой 58 (после штампа «ВИДЕНИЕ» -- меньше обычного запаса);
  - 2.5 с тишины ПОСЛЕ врезки 119, перед репликой 120 (финальный призыв).
Значение в seg["pre"] -- это ПОЛНЫЙ желаемый отступ для данного номера (не добавка к LEAD);
для всех остальных номеров поле "pre" не выставляется, и voice_build.py берёт свой LEAD.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")
TOTAL_N = 120
SPECIAL_PRE = {1: 1.0, 58: 0.3, 73: 0.5, 120: 0.9}  # его слово 28.12: воздух перед первой фразой; пауза перед 120 ужата, т.к. врезка 119 удлинена до целой фразы  # n -> полный отступ ПЕРЕД этим номером


def main():
    text_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "text.json")
    vre_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "vrezki.json")
    out_dir = sys.argv[3] if len(sys.argv) > 3 else SRC
    os.makedirs(out_dir, exist_ok=True)

    text = json.load(open(text_path, encoding="utf-8"))
    text = {int(k): v for k, v in text.items()}
    vre = {}
    if os.path.exists(vre_path):
        raw = json.load(open(vre_path, encoding="utf-8"))
        vre = {int(k): v for k, v in raw.items()}

    segs = []
    missing = []
    for n in range(1, TOTAL_N + 1):
        pre = SPECIAL_PRE.get(n)  # None -> voice_build.py подставит свой LEAD по умолчанию
        if n in text:
            seg = {"n": n, "type": "planeta", "text": text[n]}
            if pre is not None:
                seg["pre"] = pre
            segs.append(seg)
        elif n in vre:
            v = vre[n]
            seg = {"n": n, "type": v["type"], "text": v.get("titr", "")}
            if pre is not None:
                seg["pre"] = pre
            if v["type"] == "vrezka":
                seg.update({"src": v.get("src", ""), "file": v["file"], "start": v["start"], "end": v["end"]})
            else:  # pause
                seg["dur"] = v.get("dur", 0.8)
            segs.append(seg)
        else:
            missing.append(n)

    json.dump(segs, open(os.path.join(out_dir, "segments.json"), "w", encoding="utf-8"),
               ensure_ascii=False, indent=1)
    planeta = [s for s in segs if s["type"] == "planeta"]
    vrezki = [s for s in segs if s["type"] == "vrezka"]
    pauses = [s for s in segs if s["type"] == "pause"]
    print("сегментов собрано: %d | планета: %d | врезок: %d | пауз: %d | знаков (планета): %d" %
          (len(segs), len(planeta), len(vrezki), len(pauses), sum(len(s["text"]) for s in planeta)))
    if missing:
        print("НЕ ХВАТАЕТ номеров (ждём vrezki.json): %s (%d шт.)" % (missing, len(missing)))


if __name__ == "__main__":
    main()
