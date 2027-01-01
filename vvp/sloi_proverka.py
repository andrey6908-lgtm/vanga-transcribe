#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Шаг 1 брифа-слоёв (раздел 3, п.1): проба расслоения на 12 равноотстоящих кадрах ВСЕГО
ролика (без полного рендера) — проверка, что «сумма слоёв» = основной рендер, и подсчёт доли
альфы в слоях 02-04. Бриф не уточняет, 12 кадров одного куска или всего ролика — тут простое
прочтение: 12 кадров по всей длительности (как у render.py --sheet, но на весь ролик, а не
один кусок K), чтобы проверка зацепила разные типы сцен (рисунок/окна/текст/частицы) за раз.

Выход: out/PROVERKA_SLOI.jpg (12 пар «сумма слоёв | основной», подписаны t и разницей),
       out/sloi_proverka.json (по каждому кадру: mean abs diff, доля альфы 02/03/04)."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

from timeline import build
from sloi_render import layer_frame
from sloi import alpha_fraction
from render import frame as original_frame

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
N = 12


def main():
    os.makedirs(OUT, exist_ok=True)
    tl, total = build()
    report = []
    cw, ch = 480, 270
    sheet = Image.new("RGB", (cw * 2, ch * N), (0, 0, 0))
    for i in range(N):
        t = total * (i + 0.5) / N
        layers, sum_img = layer_frame(t, tl, total)
        orig = original_frame(t, tl, total)
        a_sum = np.asarray(sum_img).astype(np.float32)
        a_orig = np.asarray(orig).astype(np.float32)
        diff = float(np.abs(a_sum - a_orig).mean())
        rec = {"i": i, "t": round(t, 2), "diff_mean_abs_255": round(diff, 3),
               "alpha_02_risunok": round(alpha_fraction(layers["02_risunok"]), 4),
               "alpha_03_okna": round(alpha_fraction(layers["03_okna"]), 4),
               "alpha_04_tekst": round(alpha_fraction(layers["04_tekst"]), 4)}
        report.append(rec)
        print("t=%6.2f с  diff=%.3f/255  alpha02=%.3f%% alpha03=%.3f%% alpha04=%.3f%%" %
              (t, diff, rec["alpha_02_risunok"] * 100, rec["alpha_03_okna"] * 100, rec["alpha_04_tekst"] * 100),
              flush=True)
        sheet.paste(sum_img.resize((cw, ch), Image.LANCZOS), (0, ch * i))
        sheet.paste(orig.resize((cw, ch), Image.LANCZOS), (cw, ch * i))
        dd = ImageDraw.Draw(sheet)
        dd.text((6, ch * i + 4), "сумма слоёв  t=%.1fс" % t, fill=(255, 220, 90))
        dd.text((cw + 6, ch * i + 4), "основной  diff=%.2f/255" % diff, fill=(255, 220, 90))
    sheet.save(os.path.join(OUT, "PROVERKA_SLOI.jpg"), quality=90)
    json.dump(report, open(os.path.join(OUT, "sloi_proverka.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    worst = max(report, key=lambda r: r["diff_mean_abs_255"])
    print("лист готов: %d кадров, худшая разница %.3f/255 на t=%.2f" %
          (N, worst["diff_mean_abs_255"], worst["t"]))


if __name__ == "__main__":
    main()
