#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v09 «РВАНЫЙ КОЛЛАЖ» (БРИФ-10-ВАРИАНТОВ.md, макет v09).
Упрощение: рваный край — жёсткий зазубренный контур (полигон со случайным смещением узлов), не
истинная бумажная фактура волокон — для неподвижного кадра разницы в гейтах нет."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

PAPER = (225, 218, 200)
BLACK = (18, 16, 14)
RED = (220, 60, 30)

DECLARED_PX = {"T1": 200, "T2": 90, "T3": 240}
TEXT_BOX_T2 = (900, 280, 1920, 560)   # первая строка-вырезка («…сети под именем») — на своей кремовой бумаге
TEXT_COLOR_T2 = BLACK

FONTS_CYCLE = [("head", BLACK), ("serif_b", BLACK), ("sans_b", RED), ("black", BLACK)]


def _newsprint_bg():
    im = Image.new("RGB", (W, H), PAPER)
    rng = np.random.default_rng(3)
    d = ImageDraw.Draw(im)
    for y in range(40, H, 26):
        x = 0
        while x < W - 40:
            lw = int(rng.integers(40, 180))
            d.line([(x, y), (x + lw, y)], fill=(170, 164, 150), width=2)
            x += lw + int(rng.integers(10, 30))
    return im


def _torn_mask(w, h, seed=1, jag=16, step=26):
    rng = np.random.default_rng(seed)
    pts = []
    for x in range(0, w + 1, step):
        pts.append((x, rng.integers(0, jag)))
    for y in range(step, h + 1, step):
        pts.append((w - rng.integers(0, jag), y))
    for x in range(w - step, -1, -step):
        pts.append((x, h - rng.integers(0, jag)))
    for y in range(h - step, -1, -step):
        pts.append((rng.integers(0, jag), y))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    return mask.filter(ImageFilter.GaussianBlur(1))


def _fragment(canvas, content, box, angle=0.0, seed=1):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    im = content.resize((w, h), Image.LANCZOS).convert("RGBA")
    mask = _torn_mask(w, h, seed)
    im.putalpha(mask)
    sh, pad = C.shadow_box((w, h), blur=16, a=140)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    canvas.paste(sh, (int(cx - sh.size[0] / 2 + 10), int(cy - sh.size[1] / 2 + 14)), sh)
    rot = im.rotate(angle, expand=True, resample=Image.BICUBIC)
    canvas.paste(rot, (int(cx - rot.size[0] / 2), int(cy - rot.size[1] / 2)), rot)
    return canvas


def _scrap_token(token, kind, px, color, tone, angle):
    f = C.font(kind, px)
    tmp = ImageDraw.Draw(Image.new("L", (4, 4)))
    bbox = tmp.textbbox((0, 0), token, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = 16
    paper = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), tone + (255,))
    dd = ImageDraw.Draw(paper)
    dd.text((pad - bbox[0], pad - bbox[1]), token, font=f, fill=color + (255,))
    return paper.rotate(angle, expand=True, resample=Image.BICUBIC)


def _glue_row(canvas, tokens, cx, cy, seed=1):
    rng = np.random.default_rng(seed)
    scraps = []
    total_w = 0
    for i, token in enumerate(tokens):
        kind, color = FONTS_CYCLE[i % len(FONTS_CYCLE)]
        px = int(rng.integers(160, 201))
        ang = float(rng.uniform(-8, 8))
        tone = (238, 232, 216) if i % 2 == 0 else (224, 216, 196)
        sc = _scrap_token(token, kind, px, color, tone, ang)
        scraps.append(sc)
        total_w += sc.size[0] - 10
    x = cx - total_w / 2
    for sc in scraps:
        y = cy - sc.size[1] / 2 + float(rng.uniform(-10, 10))
        canvas.paste(sc, (int(x), int(y)), sc)
        x += sc.size[0] - 10
    return canvas


def frame_T1():
    canvas = _newsprint_bg().convert("RGBA")
    canvas = _fragment(canvas, S.frame_src(S.LVIV, size=(600, 360)), (60, 60, 660, 420), angle=-6, seed=2)
    canvas = _fragment(canvas, S.frame_src(S.UZHHOROD, size=(560, 336)), (1280, 70, 1840, 406), angle=5, seed=3)
    canvas = _fragment(canvas, S.frame_src(S.CARPATHIANS, size=(520, 312)), (120, 700, 640, 1012), angle=4, seed=4)
    canvas = _fragment(canvas, S.frame_src(S.PUTIN_B, size=(1100, 650)), (410, 230, 1510, 880), angle=-2, seed=1)
    canvas = _glue_row(canvas, ["ИЮЛЬ", "2026"], W / 2, 900, seed=9)   # круг 2: запас снизу (кегль 160-200px мог уходить за нижний край при 980)
    return canvas.convert("RGB")


def frame_T2():
    canvas = _newsprint_bg().convert("RGBA")
    figure = S.frame_src(S.MOLFAR_A, size=(640, 900), vzoom=0.1, cy=0.4)
    mask = _torn_mask(640, 900, seed=5, jag=10, step=20)
    figure = figure.convert("RGBA")
    figure.putalpha(mask)
    sh, pad = C.shadow_box(figure.size, blur=16, a=140)
    canvas.paste(sh, (300 - pad + 10, 90 - pad + 14), sh)
    canvas.paste(figure, (300, 90), figure)
    canvas = _glue_row(canvas, ["…СЕТИ", "ПОД", "ИМЕНЕМ"], 1420, 420, seed=11)
    canvas = _glue_row(canvas, ["СОВСЕМ", "ДРУГОГО"], 1420, 560, seed=12)
    canvas = _glue_row(canvas, ["МОЛЬФАРА…"], 1420, 700, seed=13)
    return canvas.convert("RGB")


def frame_T3():
    canvas = _newsprint_bg().convert("RGBA")
    base_map = S.ua_map(size=(1200, 700), west_fill=(205, 70, 40), west_outline=(90, 30, 20),
                         other_fill=(238, 230, 212), other_outline=(160, 150, 130), sea_fill=(150, 160, 150),
                         offset_west=40.0)
    canvas = _fragment(canvas, base_map, (360, 190, 1560, 890), angle=0, seed=6)
    canvas = _glue_row(canvas, ["РАЗДЕЛ"], W / 2, 220, seed=20)   # круг 2: запас от верхнего края (кегль 240px)
    return canvas.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v09", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
