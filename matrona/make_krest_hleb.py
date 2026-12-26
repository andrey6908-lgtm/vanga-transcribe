#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — разовый генератор своего рисунка «крест и хлеб на столе» для реплики 112/114 (К10):
foto:krest_hleb не нашёл ни одного годного фото (foto_otbor.tsv — все «нет»), по его слову рисуем
сами: тёмный стол (текстура engine/core.paper, тон дерева), два предмета контурными иконками в
стиле карточек движка (badge_layer/_badge_icon), fx.lampa применится автоматически в sh_foto (light=True
по умолчанию) поверх уже готового кадра — здесь только база. Не рендер видео, один кадр PIL, без ffmpeg."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
from PIL import Image, ImageDraw, ImageFilter
import core as C

W, H = 1920, 1200
OUT = os.path.join(HERE, "archiv", "foto", "krest_hleb_risunok_01.jpg")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

base = C.paper(W, H, seed=41, tone=(52, 39, 27), dark=0.30)   # тёмный стол (деревянный тон той же текстуры)
im = base.convert("RGBA")
draw = ImageDraw.Draw(im, "RGBA")

LINE = (224, 214, 196, 235)   # контур — тёплый светлый, как подписи карточек
SHADOW = (0, 0, 0, 110)
W_STROKE = 7

# лёгкая общая тень по центру стола (чтобы предметы «стояли» на опоре — его правило: фигура на опоре)
tsh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d2 = ImageDraw.Draw(tsh)
d2.ellipse([W * 0.5 - 520, H * 0.62, W * 0.5 + 520, H * 0.78], fill=(0, 0, 0, 90))
tsh = tsh.filter(ImageFilter.GaussianBlur(40))
im = Image.alpha_composite(im, tsh)
draw = ImageDraw.Draw(im, "RGBA")


def cross(d, cx, cy, s):
    """контур креста — один замкнутый контур (восьмиугольный силуэт), без заливки"""
    bw, bh = s * 0.30, s * 1.55   # вертикальная перекладина
    aw, ah = s * 1.05, s * 0.26   # горизонтальная перекладина (выше середины — как на куполах/карточках)
    ay = cy - s * 0.18
    pts = [
        (cx - bw / 2, cy - bh / 2), (cx + bw / 2, cy - bh / 2),
        (cx + bw / 2, ay - ah / 2), (cx + aw / 2, ay - ah / 2),
        (cx + aw / 2, ay + ah / 2), (cx + bw / 2, ay + ah / 2),
        (cx + bw / 2, cy + bh / 2), (cx - bw / 2, cy + bh / 2),
        (cx - bw / 2, ay + ah / 2), (cx - aw / 2, ay + ah / 2),
        (cx - aw / 2, ay - ah / 2), (cx - bw / 2, ay - ah / 2),
    ]
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.line(pts + [pts[0]], fill=SHADOW, width=W_STROKE + 6, joint="curve")
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(sh)
    d.line(pts + [pts[0]], fill=LINE, width=W_STROKE, joint="curve")


def hleb(d, cx, cy, s):
    """контур каравая — овальный силуэт + короткие насечки сверху (приём «надрезы» буханки)"""
    bbox = [cx - s * 0.95, cy - s * 0.42, cx + s * 0.95, cy + s * 0.42]
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.ellipse(bbox, outline=SHADOW, width=W_STROKE + 6)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(sh)
    d.ellipse(bbox, outline=LINE, width=W_STROKE)
    for k in (-0.45, 0.0, 0.45):
        x0 = cx + s * k - s * 0.16; y0 = cy - s * 0.30
        x1 = cx + s * k + s * 0.16; y1 = cy + s * 0.06
        d.line([(x0, y0), (x1, y1)], fill=LINE, width=W_STROKE - 2)


cross(draw, W * 0.33, H * 0.46, 210)
hleb(draw, W * 0.67, H * 0.52, 185)

im = im.convert("RGB")
im.save(OUT, quality=92)
print("ok ->", OUT, im.size)
