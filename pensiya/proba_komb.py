#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПЕНСИЯ КОМБИ — проба (БРИФ-КОМБИ.md п.5, перенос infl/proba_komb.py): лист всего ролика
раз в секунду (плитка 6 в ряд) + PNG-кадры на 35% и 70% длительности каждой сцены со
вставкой.

По брифу заявлено 13 сцен со вставками (раздел 1, строки 1-15 минус строки 3 и 10 без
вставки). По факту — 11, после двух волн проверки по контактному листу pensiya-kontakt
(сначала координатором кода, затем им самим 02.01): строка 4 (s06, реплики 6-7) осталась
БЕЗ вставки вовсе — оба файла сняты (vyplata_kassa_01.jpg — три бренда сразу, Coca-Cola/
«kiosk»/«10 items or less»; rabota_deystvuyushaya_01.jpg — дубль кадра позиции 1, тот же
человек в наушниках, оставлен только там); строка 12 (s21) осталась без вставки — на
pozhiloy_rabota_rul_01.jpg виден логотип Mercedes, человек не за рулём. Позиция 7 (s11)
использует вторую половину материала (skameyka_para_01.jpg, «пожилая пара» — принята им),
первая (ploshadka_pustaya_01.jpg) снята — на кадре деталь игрового комплекса, не площадка.
Подробности — шапки pensiya/scenes.py и pensiya/realnoe.py."""
import os

from PIL import Image, ImageDraw

from render import frame
from timeline import build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# индексы сцен (0-based = n-1) со вставками:
# s01,s02,s08,s10,s11,s12,s14,s20,s22,s23,s25
SCENES_S = [0, 1, 7, 9, 10, 11, 13, 19, 21, 22, 24]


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
