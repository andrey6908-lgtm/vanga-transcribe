#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 — проба модуля tablo.py, ВЕРСИЯ 4 (правки режиссёра 02.01.2027: камера A (0;1,6;14)→fov 45°
горизонтальный≈60% ширины табло, наезд z 14→15,5; 7 рядов скамей z=16..28; камера E (0;1,7;−2);
глиф букв поднят до ~84-85% высоты ячейки, выше порога 70%). Запуск из f013/ в GitHub Actions
(НИКОГДА локально):
  python3 tablo_proba.py
Собирает out/tablo_proba_v4.jpg — лист 2×3: S1, S23, S38 (середина), S39 + stroka_plastin("НЕ
ПРИБЫЛ") 7% + плашка «кто·где·когда» 4,5%."""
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

V4_SET = ["S1", "S23", "S38", "S39"]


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


def _tile_stroka_plastin():
    bg = Image.new("RGB", (T.W, T.H), GREY_BG)
    h = int(T.H * 0.07)   # 7% кадра / 76px
    strip = T.stroka_plastin("НЕ ПРИБЫЛ", 0, 0, h, t=2.0, t0=0.0)
    bg.paste(strip, (T.W // 2 - strip.width // 2, T.H // 2 - strip.height // 2), strip)
    tile = bg.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "stroka_plastin(\"НЕ ПРИБЫЛ\") 7%")


def _tile_plashka():
    bg = T.zal("B", 0.0, lyudi=0.0).convert("RGB")
    h = int(T.H * 0.045)   # плашка — 4,5% кадра / 48px
    strip = T.stroka_plastin("ПУТИН·МОСКВА·2025", 0, 0, h, t=2.0, t0=0.0)
    x, y = T.SAFE_X, T.H - T.SAFE_Y - 140 - strip.height
    bg.paste(strip, (x, y), strip)
    tile = bg.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "плашка «кто·где·когда» 4,5%")


def build_sheet():
    tiles = [_tile_for_state(n) for n in V4_SET]
    tiles.append(_tile_stroka_plastin())
    tiles.append(_tile_plashka())
    cols = 2
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * TILE_W, rows * TILE_H), (10, 10, 12))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % cols) * TILE_W, (i // cols) * TILE_H))
    path = os.path.join(OUT, "tablo_proba_v4.jpg")
    sheet.save(path, quality=90)
    print("лист:", path, "— плиток:", len(tiles))
    return path


if __name__ == "__main__":
    build_sheet()
