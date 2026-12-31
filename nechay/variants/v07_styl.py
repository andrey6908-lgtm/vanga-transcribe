#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v07 «НОЧНОЙ ОГОНЬ» (БРИФ-10-ВАРИАНТОВ.md, макет v07)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

ORANGE = (240, 120, 30)
CORE = (255, 230, 190)
NIGHT = (4, 4, 10)

DECLARED_PX = {"T1": 72, "T2": 110, "T3": 220}
TEXT_BOX_T2 = (320, 620, 1600, 760)
TEXT_COLOR_T2 = ORANGE


def _light_from_below(im):
    a = np.asarray(im.convert("RGB"), np.float32)
    yy = np.linspace(0, 1, H)[:, None, None]
    dark = np.clip(1.0 - yy * 1.35, 0.06, 1.0)         # верхние 30% почти чёрные
    warm = np.array([1.12, 0.98, 0.82], np.float32)
    a = a * dark * (1.0 + (1 - yy) * 0.0 + yy * 0.0)
    a = a * (0.65 + 0.35 * warm[None, None, :])
    a = (a - 128) * 1.4 + 128                           # контраст +40%
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _fire_glow():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    yy = np.linspace(0, 1, H - 760)
    grad = np.clip(yy, 0, 1) ** 0.7
    arr = np.zeros((H, W, 4), np.uint8)
    arr[760:, :, 0] = ORANGE[0]
    arr[760:, :, 1] = ORANGE[1]
    arr[760:, :, 2] = ORANGE[2]
    arr[760:, :, 3] = (grad[:, None] * 160).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").filter(ImageFilter.GaussianBlur(40))


def _smoke():
    n = S.perlin_bands(seed=41, scale=60.0)
    arr = np.zeros((H, W, 4), np.uint8)
    arr[:, :, 0] = 120; arr[:, :, 1] = 120; arr[:, :, 2] = 126
    arr[:, :, 3] = (n * 255 * 0.25).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _finish(im):
    im = _light_from_below(im).convert("RGBA")
    im = Image.alpha_composite(im, _smoke())
    im = Image.alpha_composite(im, _fire_glow())
    im = Image.alpha_composite(im, S.sparks(150, seed=17, color=ORANGE, color2=CORE, ymin=0, ymax=H))
    return im.convert("RGB")


def _smolder_text(text, px, x, y, anchor="ms"):
    glow = S.text_layer_px(text, "head", px, ORANGE, x, y, anchor=anchor, track=0.02).filter(ImageFilter.GaussianBlur(10))
    sharp = S.text_layer_px(text, "head", px, (250, 200, 150), x, y, anchor=anchor, track=0.02)
    return glow, sharp


def _dotted_text(text, px, x, y, step=7, dot_r=2.6, seed=7):
    f = S.C.font("head", px)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((x, y), text, font=f, fill=255, anchor="ms")
    marr = np.asarray(mask)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    rng = np.random.default_rng(seed)
    for py in range(0, H, step):
        for px_ in range(0, W, step):
            if marr[py, px_] > 140:
                r = dot_r + rng.random() * 1.6
                col = CORE if rng.random() < 0.22 else ORANGE
                dd.ellipse([(px_ - r) * S.SS, (py - r) * S.SS, (px_ + r) * S.SS, (py + r) * S.SS], fill=col + (255,))
    return C.done(lay)


def frame_T1():
    bg = S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)
    canvas = _finish(bg).convert("RGBA")
    glow, sharp = _smolder_text("конец июля 2026", 72, W / 2, 900)
    out = C.over(canvas, glow, sharp)
    return out.convert("RGB")


def frame_T2():
    bg = S.frame_src(S.MOLFAR_A, tt=1.0, d=3.0, vzoom=0.25, cy=0.32)
    canvas = _finish(bg).convert("RGBA")
    # гейт контраста (его слово 31.12): точки огонь-на-огне могли теряться — тёмная подложка под зоной текста
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.55, pad=20)
    dots = _dotted_text("КАРПАТСКОГО МОЛЬФАРА", 110, W / 2, H * 0.68)
    out = C.over(canvas, backing, dots)
    return out.convert("RGB")


def frame_T3():
    base = S.ua_map(size=(W, H), west_fill=(18, 12, 8), west_outline=ORANGE,
                     other_fill=(10, 10, 10), other_outline=(70, 36, 20), sea_fill=(6, 6, 8))
    canvas = Image.alpha_composite(base.convert("RGBA"), S.sparks(90, seed=21, color=ORANGE, color2=CORE, ymin=200, ymax=900))
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    for g, pts in S.Kn._ua1_polys():
        if g in S.WEST_GROUPS:
            bd.polygon(pts, outline=ORANGE + (255,), width=8)
    canvas = Image.alpha_composite(canvas, border.filter(ImageFilter.GaussianBlur(10)))
    glow, sharp = _smolder_text(S.WORD_T3, 220, W / 2, H * 0.5)
    out = Image.alpha_composite(canvas, glow)
    out = Image.alpha_composite(out, sharp)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v07", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
