# -*- coding: utf-8 -*-
"""Склеивает 25 PNG пробы (proba_00..proba_24.png) в один лист 5x5.
Запуск: python3 _montage.py <папка_с_proba_*.png> <выходной.png>
"""
import glob
import os
import sys

from PIL import Image

COLS = 5
ROWS = 5
THUMB_W = 480


def main():
    src_dir, out_path = sys.argv[1], sys.argv[2]
    files = sorted(glob.glob(os.path.join(src_dir, "proba_*.png")))
    if not files:
        raise SystemExit("нет proba_*.png в %s" % src_dir)
    files = files[: COLS * ROWS]
    first = Image.open(files[0])
    ratio = first.height / first.width
    thumb_h = int(THUMB_W * ratio)
    sheet = Image.new("RGB", (THUMB_W * COLS, thumb_h * ROWS), (10, 10, 10))
    for i, f in enumerate(files):
        img = Image.open(f).convert("RGB").resize((THUMB_W, thumb_h))
        x = (i % COLS) * THUMB_W
        y = (i // COLS) * thumb_h
        sheet.paste(img, (x, y))
    sheet.save(out_path)
    print("сохранено:", out_path, "кадров:", len(files))


if __name__ == "__main__":
    main()
