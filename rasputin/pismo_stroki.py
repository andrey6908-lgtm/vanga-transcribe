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
    ("01_grozna_tucha", 480, 770, 2900, 1020),
    ("02_a_krovi", 1950, 1230, 3400, 1560),
    ("03_ty_car_otec_naroda", 150, 2580, 3100, 2900),
    ("04_germaniyu_pobedyat_a_raseya", 230, 3150, 2900, 3460),
    ("05_vsya_tonet_v_krovi", 150, 3820, 2400, 4030),
    ("06_bes_konca_pechal", 230, 4010, 1900, 4220),
    ("07_podpis", 1650, 4280, 2450, 4500),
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
