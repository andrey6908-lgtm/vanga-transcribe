#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Режет скан письма на тайлы полного разрешения с нахлёстом 50px
(3 колонки x 5 строк), имя файла несёт пиксельные координаты верхнего
левого угла — координатор потом сам находит нужные строки по тайлам."""
import os
from PIL import Image

SRC_DIR = os.environ.get("KUSKI_SRC_DIR", ".")
PISMO = os.path.join(SRC_DIR, "pismo_1914_yale_full.jpg")
OUT = "pismo_tiles"
COLS, ROWS, OVERLAP = 3, 5, 50


def main():
    if not os.path.exists(PISMO):
        print(f"{PISMO} not found — skip")
        return
    img = Image.open(PISMO)
    width, height = img.size
    print(f"Image size: {width}x{height}")
    base_w, base_h = width // COLS, height // ROWS
    os.makedirs(OUT, exist_ok=True)
    for r in range(ROWS):
        for c in range(COLS):
            x0, y0 = c * base_w, r * base_h
            w = base_w + OVERLAP if c < COLS - 1 else base_w
            h = base_h + OVERLAP if r < ROWS - 1 else base_h
            x1, y1 = min(x0 + w, width), min(y0 + h, height)
            tile = img.crop((x0, y0, x1, y1))
            name = f"pismo_tile_x{x0:05d}_y{y0:05d}.jpg"
            tile.save(os.path.join(OUT, name), quality=95)
            print(f"Created {name}")
    print("Done!")


if __name__ == "__main__":
    main()
