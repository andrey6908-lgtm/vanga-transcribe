#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП КОМБИ — проба (брифа п.4.3): лист всего ролика раз в секунду (плитка 6 в ряд) +
полноразмерные PNG-кадры середины каждой из 11 сцен со вставками (см. БРИФ.md раздел 2)."""
import os

from PIL import Image, ImageDraw

from render import frame
from timeline import build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# индексы сцен (0-based = n-1) со вставками: s01,s03,s04,s07,s09,s12,s13,s16,s17,s18,s22
SCENES_S = [0, 2, 3, 6, 8, 11, 12, 15, 16, 17, 21]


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
