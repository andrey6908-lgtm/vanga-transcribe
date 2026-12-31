#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v05 «СКАЗАНО / СБЫЛОСЬ — ДИПТИХ» (БРИФ-10-ВАРИАНТОВ.md, макет v05)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

AMBER = (224, 168, 74)
TURQ = (70, 210, 220)
WHITE = (240, 240, 244)
SPLIT_X = 960

DECLARED_PX = {"T1": 54, "T2": 96, "T3": 220}
TEXT_BOX_T2 = (150, 780, 850, 985)
TEXT_COLOR_T2 = WHITE


def _sepia(im, amount=0.85):
    g = im.convert("L")
    warm = ImageOps.colorize(g, black=(22, 14, 8), white=(232, 200, 150))
    out = Image.blend(im.convert("RGB"), warm, amount)
    return S.grain_rgb(out, 0.4, 0.045)


def _cold(im):
    a = np.asarray(im.convert("RGB"), np.float32)
    a[:, :, 2] = np.clip(a[:, :, 2] * 1.08, 0, 255)
    a[:, :, 0] = np.clip(a[:, :, 0] * 0.95, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


def _diptych(left_im, right_im):
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    left = C.cover(left_im, (958, H))
    right = C.cover(right_im, (958, H))
    canvas.paste(left, (0, 0))
    canvas.paste(right, (962, 0))
    canvas = canvas.convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([SPLIT_X - 15, 0, SPLIT_X + 15, H], fill=(255, 255, 255, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(20))
    line = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(line).rectangle([SPLIT_X - 2, 0, SPLIT_X + 2, H], fill=(255, 255, 255, 255))
    out = C.over(canvas, glow, line)
    return out.convert("RGB")


def _headers(canvas):
    canvas = canvas.convert("RGBA")
    l1 = S.text_layer_px("СКАЗАНО · ДО 2008", "head_r", 54, AMBER, 96, 140, anchor="ls", track=0.06)  # круг 2: baseline 96 резал верх букв над безопасной зоной
    l2 = S.text_layer_px("СБЫЛОСЬ · 2026", "head_r", 54, TURQ, W - 96, 140, anchor="rs", track=0.06)
    out = C.over(canvas, l1, l2)
    return out.convert("RGB")


def frame_T1():
    left = _sepia(S.frame_src(S.MOLFAR_A))
    right = S.frame_src(S.PUTIN_B)
    canvas = _diptych(left, right)
    return _headers(canvas)


def frame_T2():
    left = _sepia(S.frame_src(S.MOLFAR_A, vzoom=0.2, cy=0.35))
    right = S.frame_src(S.YASENOV)
    canvas = _diptych(left, right)
    canvas = _headers(canvas)
    canvas = canvas.convert("RGBA")
    # круг 2 (найдено при проверке, не координатором): полная фраза в 2 строки по 96px НЕ влезает в
    # половину экрана (958px) — ширина строк 1582-1611px при бюджете «половина минус поля» ~800px;
    # оставлена ключевая часть цитаты (называет мольфара — то, ради чего кадр), без обрезки по буквам.
    lines = ["карпатского", "мольфара…"]
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.5, pad=30)   # гейт контраста (его слово 31.12)
    lays = [S.text_layer_px(ln.upper(), "head", 96, WHITE, 479, 860 + i * 110, anchor="ms", track=0.01)
            for i, ln in enumerate(lines)]
    out = C.over(canvas, backing, *lays)
    return out.convert("RGB")


def frame_T3():
    left_map = S.ua_map(size=(W, H), west_fill=(150, 108, 56), west_outline=(70, 46, 20),
                         other_fill=(70, 56, 38), other_outline=(140, 120, 90), sea_fill=(48, 40, 30))
    right = S.frame_src(S.DEATH)
    canvas = _diptych(left_map, right)
    canvas = _headers(canvas)
    canvas = canvas.convert("RGBA")
    l1 = S.text_layer_px("РАЗ", "head", 220, AMBER, 479, H * 0.5 + 70, anchor="ms", track=0.02)
    l2 = S.text_layer_px("ДЕЛ", "head", 220, TURQ, 1441, H * 0.5 + 70, anchor="ms", track=0.02)
    out = C.over(canvas, l1, l2)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v05", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
