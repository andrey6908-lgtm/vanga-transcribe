#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Вырезает 8 строк письма по пиксельным координатам (определены координатором
визуально по полноразмерным тайлам и общему виду скана, с запасом по краям)."""
import os
from PIL import Image

SRC = "pismo_1914_yale_full.jpg"
OUT = "pismo_stroki"

# (имя, x0, y0, x1, y1) — в пикселях оригинала (3577x5650)
BOXES = [
    ("01_grozna_tucha", 480, 800, 2900, 1010),
    ("02_a_krovi", 2350, 1140, 3350, 1360),
    ("03_ty_car_otec_naroda", 500, 1930, 2870, 2130),
    ("04_germaniyu_pobedyat_a_raseya", 230, 2190, 2900, 2480),
    ("05_vsya_tonet_v_krovi", 230, 2490, 2900, 2680),
    ("06_bes_konca_pechal", 230, 2560, 2000, 2740),
    ("07_podpis", 1350, 2700, 2600, 2880),
    ("08_krest", 1500, 340, 1900, 520),
]


def main():
    img = Image.open(SRC)
    w, h = img.size
    print(f"Исходник: {w}x{h}")
    os.makedirs(OUT, exist_ok=True)
    for name, x0, y0, x1, y1 in BOXES:
        x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        crop = img.crop((x0c, y0c, x1c, y1c))
        path = os.path.join(OUT, f"{name}.jpg")
        crop.save(path, quality=95)
        print(f"{name}: ({x0c},{y0c})-({x1c},{y1c}) -> {crop.size} -> {path}")


if __name__ == "__main__":
    main()
