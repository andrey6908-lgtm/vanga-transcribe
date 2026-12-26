#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — разовый генератор «обложка-титр» для реплики 125 (К11): foto:kniga_1993 уже дважды
показано (К5/49, К6/61) — лимит исчерпан, по раскадровке вместо фото нужен «титр: название книги
на бумажной подложке, не стилизация под старину» (общее правило 12 задания: поддельных документов
не рисуем). Один кадр PIL поверх core.paper(), без ffmpeg."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
from PIL import Image, ImageDraw
import core as C

W, H = 1920, 1200
OUT = os.path.join(HERE, "archiv", "foto", "kniga1993_oblozhka_titr.jpg")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

im = C.paper(W, H, seed=77, tone=C.PAPER, dark=0.04).convert("RGB")
d = ImageDraw.Draw(im)

lines = C.wrap("«СКАЗАНИЕ О ЖИТИИ БЛАЖЕННОЙ СТАРИЦЫ МАТРОНЫ»", "head_r", 64, W - 300, track=0.04)
f = C.font("head_r", 64)
y = H * 0.40
for ln in lines:
    w = C.text_w(d, ln, f, 0.04)
    C.tracked(d, (W - w) / 2, y, ln, f, C.INK, 0.04, "ls")
    y += 80

f2 = C.font("head_l", 40)
sub = "СВЯТО-ТРОИЦКИЙ НОВО-ГОЛУТВИН МОНАСТЫРЬ"
w2 = C.text_w(d, sub, f2, 0.10)
C.tracked(d, (W - w2) / 2, y + 30, sub, f2, C.GREY2, 0.10, "ls")

f3 = C.font("head", 140)
w3 = C.text_w(d, "1993", f3, 0.02)
C.tracked(d, (W - w3) / 2, H * 0.66, "1993", f3, C.RED, 0.02, "ls")

im.save(OUT, quality=92)
print("ok ->", OUT, im.size)
