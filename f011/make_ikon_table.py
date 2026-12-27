#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Контактный лист ВСЕХ иконок f011/ikon.py с именами — проверить толщину контура/читаемость разом
(его команда 27.12, п.3). Запуск только в облаке (f011_gates.yml / отдельный шаг), не на ПК."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "engine"))
from PIL import Image, ImageDraw
import core as C
import ikon as I

names = sorted(I.ICONS.keys())
cols = 8
tile = 220
rows = -(-len(names) // cols)
sheet = Image.new("RGB", (cols * tile, rows * tile), (18, 18, 20))
for i, name in enumerate(names):
    cx, cy = (i % cols) * tile + tile // 2, (i // cols) * tile + tile // 2 - 14
    sp = I.sprite(name, size=140, color=C.WHITE, accent=C.RED)
    sheet.paste(sp, (cx - sp.size[0] // 2, cy - sp.size[1] // 2), sp)
    d = ImageDraw.Draw(sheet)
    d.text((i % cols * tile + 6, (i // cols) * tile + tile - 26), name, fill=(255, 230, 40))
out = os.path.join(HERE, "out", "ikon_table.jpg")
os.makedirs(os.path.dirname(out), exist_ok=True)
sheet.save(out, quality=90)
print("иконок:", len(names), "->", out)
