#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""БЕНЗИН КОМБИ — проба (БРИФ-КОМБИ.md п.4.5 / раздел 4): лист всего ролика раз в секунду
(плитка 6 в ряд) + PNG-кадры на 35% и 70% длительности каждой из 12 сцен со вставками (12
строк раздела 1 таблицы брифа дают вставку — строки 3/6/13 идут без вставки)."""
import os

from PIL import Image, ImageDraw

from render import frame
from timeline import build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# индексы сцен (0-based = n-1) со вставками, по таблице БРИФ-КОМБИ.md раздел 1:
# s01(1), s02(2), s05(5), s06(6), s09(9), s10(10), s11(11), s14(14), s15(15), s16(16),
# s22(22), s25(25)
SCENES_S = [0, 1, 4, 5, 8, 9, 10, 13, 14, 15, 21, 24]


def main():
    os.makedirs(OUT, exist_ok=True)
    tl, total = build()
    n = int(total) + 1
    cols = 6
    rows = (n + cols - 1) // cols
    cw, ch = 320, 180
    sheet = Image.new("RGB", (cw * cols, ch * rows), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for i in range(n):
        t = min(total - 0.05, float(i))
        im = frame(t, tl, total).resize((cw, ch), Image.LANCZOS)
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(im, (x, y))
        d.text((x + 6, y + 4), "%ds" % i, fill=(255, 220, 90))
        if i % 20 == 0:
            print("лист: %d/%d" % (i, n), flush=True)
    sheet.save(os.path.join(OUT, "LIST_CELOGO.jpg"), quality=86)
    print("лист готов: %d кадров, %.1f с видео" % (n, total))
    # круг 2 п.5: не середина (совпадает со стыками) — 35% и 70% длительности сцены, по 2 PNG
    for si in SCENES_S:
        b = tl[si]
        for frac, tag in ((0.35, "35"), (0.70, "70")):
            tt = b["start"] + b["dur"] * frac
            frame(tt, tl, total).save(os.path.join(OUT, "KADR_s%02d_%s.png" % (si + 1, tag)))
            print("кадр сцены %d @%s%%: t=%.2f с" % (si + 1, tag, tt), flush=True)


if __name__ == "__main__":
    main()
