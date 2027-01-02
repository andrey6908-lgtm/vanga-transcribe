#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КЛЮЧЕВАЯ СТАВКА КОМБИ — проба (БРИФ-КОМБИ.md п.4): лист всего ролика раз в секунду
(плитка 6 в ряд) + PNG-кадры на 35% и 70% длительности каждой из сцен со вставками (15
строк таблицы раздела 1 — три из них по разметке занимают по две сцены: строка 5 —
s06/s07, строка 17 — s23/s24; строка 7 — без вставки, позиции нет в каталоге)."""
import os

from PIL import Image, ImageDraw

from render import frame
from timeline import build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# индексы сцен (0-based = n-1) со вставками:
# s01,s02,s05,s06,s07,s08,s11,s12,s13,s15,s16,s19,s21,s23,s24,s25
SCENES_S = [0, 1, 4, 5, 6, 7, 10, 11, 12, 14, 15, 18, 20, 22, 23, 24]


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
    # 35% и 70% длительности сцены (не середина — совпадает со стыками), по 2 PNG на сцену
    for si in SCENES_S:
        b = tl[si]
        for frac, tag in ((0.35, "35"), (0.70, "70")):
            tt = b["start"] + b["dur"] * frac
            frame(tt, tl, total).save(os.path.join(OUT, "KADR_s%02d_%s.png" % (si + 1, tag)))
            print("кадр сцены %d @%s%%: t=%.2f с" % (si + 1, tag, tt), flush=True)


if __name__ == "__main__":
    main()
