#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — разовый генератор «крест и хлеб на столе» для реплики 112/114 (К10): foto:krest_hleb не
нашёл ни одного годного фото — рисуем сами. Правки координатора 26.12 (лист К10 показал пустой на 70%
кадр с мелкими иконками): стол — тёмная текстура (engine/core.paper, тон дерева) ПОВЕРХ затемнённого
архивного фото ochered_hleb_1940_01 (глубина, не пустой чёрный); иконки крупные (~40% высоты кадра);
обе — ВЫШЕ средней линии кадра (cy≈0.25 от 1080), чтобы не пересекаться с titled-текстом sh_title (его
typed-строка идёт у H*0.5); холст сразу 1920×1080 (под канву движка, без непредсказуемого cover-кропа).
Луч fx.lampa — уже встроен в sh_foto (light=True по умолчанию), здесь только база, не рендер видео."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
from PIL import Image, ImageDraw, ImageFilter
import core as C

W, H = 1920, 1080
OUT = os.path.join(HERE, "archiv", "foto", "krest_hleb_risunok_01.jpg")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# ── стол: тёмная текстура дерева/бумаги — основа ВСЕГО кадра (чтобы предметы стояли на столе, а не
# на чужой сцене); архивное фото очереди 1940-х вплетено ОЧЕНЬ тихо, ровным слоем (как память, не
# как вторая картинка позади) — его слово 26.12: было пусто на 70%, стало только чёрным/без глубины
# при первой правке (фото узнавалось слишком хорошо прямо за иконками) — теперь ровный слабый след.
table = C.paper(W, H, seed=52, tone=(46, 35, 25), dark=0.10).convert("RGB")
SRC_PHOTO = os.path.join(HERE, "archiv", "foto", "ochered_hleb_1940_01.jpg")
photo = C.cover(Image.open(SRC_PHOTO).convert("L"), (W, H)).filter(ImageFilter.GaussianBlur(55)).convert("RGB")
im = Image.blend(table, photo, 0.14).convert("RGBA")
draw = ImageDraw.Draw(im, "RGBA")

LINE = (224, 214, 196, 235)
SHADOW = (0, 0, 0, 120)
W_STROKE = 9

# тень-опора под обоими предметами (его правило: фигура стоит на опоре)
tsh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d2 = ImageDraw.Draw(tsh)
d2.ellipse([W * 0.5 - 560, H * 0.52, W * 0.5 + 560, H * 0.64], fill=(0, 0, 0, 110))
tsh = tsh.filter(ImageFilter.GaussianBlur(44))
im = Image.alpha_composite(im, tsh)
draw = ImageDraw.Draw(im, "RGBA")


def cross(d, cx, cy, s):
    bw, bh = s * 0.30, s * 1.55
    aw, ah = s * 1.05, s * 0.26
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
    ds.line(pts + [pts[0]], fill=SHADOW, width=W_STROKE + 8, joint="curve")
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    d.line(pts + [pts[0]], fill=LINE, width=W_STROKE, joint="curve")


def hleb(d, cx, cy, s):
    bbox = [cx - s * 0.95, cy - s * 0.42, cx + s * 0.95, cy + s * 0.42]
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.ellipse(bbox, outline=SHADOW, width=W_STROKE + 8)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    d.ellipse(bbox, outline=LINE, width=W_STROKE)
    for k in (-0.45, 0.0, 0.45):
        x0 = cx + s * k - s * 0.16; y0 = cy - s * 0.30
        x1 = cx + s * k + s * 0.16; y1 = cy + s * 0.06
        d.line([(x0, y0), (x1, y1)], fill=LINE, width=W_STROKE - 2)


CY = H * 0.25   # выше середины кадра — titled-текст реплики 114 идёт на H*0.5, не пересекаются
cross(draw, W * 0.33, CY, 270)   # высота ~420 пикс. ~39% кадра
hleb(draw, W * 0.67, CY + 10, 500)   # высота ~420 пикс. ~39% кадра

im = im.convert("RGB")
im.save(OUT, quality=92)
print("ok ->", OUT, im.size)
