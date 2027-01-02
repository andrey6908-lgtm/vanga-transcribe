#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 — проба модуля tablo.py, ВЕРСИЯ 5 (правки режиссёра 02.01.2027: камера A и S38 — наклон
вверх +10° (верх табло 8-12% от верха кадра, низ не ниже 55% — проверено расчётом), камера E —
наклон +6°). Запуск из f013/ в GitHub Actions (НИКОГДА локально):
  python3 tablo_proba.py
Собирает out/tablo_proba_v5.jpg — лист S1, S23, S38 (середина)."""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tablo as T

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

TILE_W, TILE_H = 480, 270
GREY_BG = (120, 120, 122)

V5_SET = ["S1", "S23", "S38"]


def _label(img, text):
    im = img.copy()
    d = ImageDraw.Draw(im)
    f = T._font(20, bold=True)
    d.rectangle([0, im.height - 26, im.width, im.height], fill=(0, 0, 0, 160))
    d.text((6, im.height - 24), text, font=f, fill=(255, 230, 40))
    return im


def _tile_for_state(name):
    st = T.STATES[name]
    t_mid = st.get("dur", 3.0) / 2.0
    frame = T.tablo_frame(st, t_mid, st["cam"], T.W, T.H).convert("RGB")
    tile = frame.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "%s — %s" % (name, st.get("desc", "")[:46]))


def build_sheet():
    tiles = [_tile_for_state(n) for n in V5_SET]
    cols = len(tiles)
    sheet = Image.new("RGB", (cols * TILE_W, TILE_H), (10, 10, 12))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (i * TILE_W, 0))
    path = os.path.join(OUT, "tablo_proba_v5.jpg")
    sheet.save(path, quality=90)
    print("лист:", path, "— плиток:", len(tiles))
    return path


if __name__ == "__main__":
    build_sheet()
