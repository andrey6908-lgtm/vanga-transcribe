#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v06 «КАРТА-ПУТЬ» (БРИФ-10-ВАРИАНТОВ.md, макет v06).
Упрощение: «рельеф Карпат» — зелёно-коричневая карта областей (геометрия kino._ua1_polys()) с
виньеткой/градиентом вместо настоящей отмывки высот (в архиве нет DEM) — полигональная база та же,
что у остальных «карта Украины» вариантов, иначе распадается «не досье» (БРИФ раздел 0)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

CREAM = (232, 220, 190)
INK = (40, 30, 20)
ORANGE = (230, 120, 40)
CARD_BOX = (410, 250, 1510, 870)   # 1100x620 центр (960,560)

DECLARED_PX = {"T1": 60, "T2": 72, "T3": 200}


def _relief_map():
    base = S.ua_map(size=(W, H), west_fill=(94, 118, 68), west_outline=(54, 70, 40),
                     other_fill=(118, 142, 86), other_outline=(70, 90, 50), sea_fill=(58, 96, 118))
    a = np.asarray(base, np.float32)
    k = np.linspace(0.55, 1.08, H)[:, None, None]
    a = np.clip(a * k, 0, 255)
    return S.vignette_rgb(Image.fromarray(a.astype(np.uint8), "RGB"), 0.3)


def _card(content):
    x0, y0, x1, y1 = CARD_BOX
    w, h = x1 - x0, y1 - y0
    return content.resize((w, h), Image.LANCZOS)


def _tablet(text_lines, box, px=60):
    x0, y0, x1, y1 = box
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0 * S.SS, y0 * S.SS, x1 * S.SS, y1 * S.SS], radius=18 * S.SS, fill=CREAM + (235,))
    out = C.done(lay)
    for i, ln in enumerate(text_lines):
        t = S.text_layer_px(ln, "head_r", px, INK, (x0 + x1) / 2, y0 + px * 1.3 * (i + 1), anchor="ms", track=0.02)
        out = C.over(out.convert("RGBA"), t).convert("RGB")
    return out


def frame_T1():
    canvas = _relief_map().convert("RGBA")
    cx, cy = (CARD_BOX[0] + CARD_BOX[2]) / 2, (CARD_BOX[1] + CARD_BOX[3]) / 2
    canvas = S.paste_rotated(canvas, _card(S.frame_src(S.PUTIN_B, size=(CARD_BOX[2] - CARD_BOX[0], CARD_BOX[3] - CARD_BOX[1]))).convert("RGBA"),
                              (cx, cy), angle=-4.0)
    canvas = canvas.convert("RGB")
    tablet = _tablet(["конец июля 2026"], (cx - 320, CARD_BOX[3] + 30, cx + 320, CARD_BOX[3] + 130), px=60)
    canvas.paste(tablet, (int(cx - 320), int(CARD_BOX[3] + 30)))
    return canvas


def frame_T2():
    canvas = _relief_map().convert("RGBA")
    cx, cy = (CARD_BOX[0] + CARD_BOX[2]) / 2 - 200, (CARD_BOX[1] + CARD_BOX[3]) / 2
    card_sz = (CARD_BOX[2] - CARD_BOX[0], CARD_BOX[3] - CARD_BOX[1])
    canvas = S.paste_rotated(canvas, _card(S.frame_src(S.MOLFAR_A, size=card_sz, vzoom=0.2, cy=0.35)).convert("RGBA"),
                              (cx, cy), angle=-4.0)
    canvas = canvas.convert("RGB")
    d = ImageDraw.Draw(canvas)
    d.ellipse([1540 - 10, 300 - 10, 1540 + 10, 300 + 10], fill=ORANGE)
    lbl = S.text_layer_px("Верхний Ясенов", "head_r", 34, (250, 230, 210), 1560, 300, anchor="ls", track=0.02)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), lbl).convert("RGB")
    tablet = _tablet(["…сети под именем", "карпатского мольфара…"], (1560, 420, 1900, 620), px=36)
    canvas.paste(tablet, (1560, 420))
    return canvas


def frame_T3():
    base = S.ua_map(size=(W, H), west_fill=(96, 62, 24), west_outline=ORANGE,
                     other_fill=(118, 142, 86), other_outline=(70, 90, 50), sea_fill=(58, 96, 118))
    a = np.asarray(base, np.float32)
    k = np.linspace(0.55, 1.08, H)[:, None, None]
    canvas = Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8), "RGB")
    canvas = S.vignette_rgb(canvas, 0.3).convert("RGBA")
    # горящая полоса по границе западных областей — свечение по контуру
    border_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_glow)
    for g, pts in S.Kn._ua1_polys():
        if g in S.WEST_GROUPS:
            bd.polygon(pts, outline=ORANGE + (255,), width=10)
    border_glow = border_glow.filter(ImageFilter.GaussianBlur(14))
    sp = S.sparks(90, seed=5, color=ORANGE, color2=(255, 220, 160), ymin=200, ymax=900)
    canvas = Image.alpha_composite(canvas, border_glow)
    canvas = Image.alpha_composite(canvas, sp)
    word_glow = S.text_layer_px(S.WORD_T3, "head", 200, ORANGE, W / 2, H * 0.5, anchor="ms", track=0.02)
    word_glow = word_glow.filter(ImageFilter.GaussianBlur(16))
    word = S.text_layer_px(S.WORD_T3, "head", 200, (40, 26, 16), W / 2, H * 0.5, anchor="ms", track=0.02)
    out = Image.alpha_composite(canvas, word_glow)
    out = Image.alpha_composite(out, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v06", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
