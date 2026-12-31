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
TEXT_BOX_T2 = (50, 780, 900, 985)
TEXT_COLOR_T2 = WHITE


def _sepia(im, amount=0.85):
    g = im.convert("L")
    warm = ImageOps.colorize(g, black=(22, 14, 8), white=(232, 200, 150))
    out = Image.blend(im.convert("RGB"), warm, amount)
    return S.grain_rgb(out, 0.4, 0.045)


def _molfar_face_left():
    """круг 3 (его слово 31.12, точный рецепт): ТОТ ЖЕ кадр, что слева в v05_T1 (полный, без vzoom-
    кропа — там лицо видно у правого края), кроп по x от 52% до 100% ширины исходника, y 0-100%,
    высота уже 1080 (без масштабирования), центрируется в левой половине (958 px)."""
    full = _sepia(S.frame_src(S.MOLFAR_A))   # тот же вызов, что в frame_T1
    w, h = full.size
    x0 = int(round(0.52 * w))
    crop = full.crop((x0, 0, w, h))
    canvas = Image.new("RGB", (958, H), (0, 0, 0))
    cw, ch = crop.size
    canvas.paste(crop, ((958 - cw) // 2, (H - ch) // 2))
    return canvas


def _cold(im):
    a = np.asarray(im.convert("RGB"), np.float32)
    a[:, :, 2] = np.clip(a[:, :, 2] * 1.08, 0, 255)
    a[:, :, 0] = np.clip(a[:, :, 0] * 0.95, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


def _diptych(left_im, right_im, cx_left=0.5, cx_right=0.5):
    # круг 2 (его слово 31.12): (а) C.cover() по умолчанию берёт ЦЕНТР картинки — для карты это
    # вырезало западные области (они левее центра), поэтому «не залиты»: добавлен cx_left для
    # левого кадра; (б) линия света была в коде и раньше, но, похоже, терялась на светлом фоне —
    # усилена (глубже альфа, уже и резче блюр).
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    left = C.cover(left_im, (958, H), cx=cx_left)
    right = C.cover(right_im, (958, H), cx=cx_right)
    canvas.paste(left, (0, 0))
    canvas.paste(right, (962, 0))
    canvas = canvas.convert("RGBA")
    # круг 3 (его слово 31.12 — «линию усилить до видимой: белая 4px + свечение 30px, альфа 0.8»)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([SPLIT_X - 15, 0, SPLIT_X + 15, H], fill=(255, 255, 255, 204))
    glow = glow.filter(ImageFilter.GaussianBlur(16))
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
    # круг 3 (его слово 31.12): точный рецепт кропа лица — см. _molfar_face_left()
    left = _molfar_face_left()
    right = S.frame_src(S.YASENOV)
    canvas = _diptych(left, right)
    canvas = _headers(canvas)
    canvas = canvas.convert("RGBA")
    # круг 2 (его слово 31.12: «не два слова, 5+ слов в 2 строки 96px»): полная фраза (8 слов) не
    # влезает в половину экрана ни при каком кегле ±10% (проверено числами) — взят связный отрезок
    # ровно в 5 слов, начало цитаты, обе строки умещаются на 96px без обрезки.
    lines = ["…сети под именем", "совсем другого"]
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.5, pad=30)   # гейт контраста (его слово 31.12)
    lays = [S.text_layer_px(ln.upper(), "head", 96, WHITE, 479, 860 + i * 110, anchor="ms", track=0.01)
            for i, ln in enumerate(lines)]
    out = C.over(canvas, backing, *lays)
    return out.convert("RGB")


def frame_T3():
    left_map = S.ua_map(size=(W, H), west_fill=(150, 108, 56), west_outline=(70, 46, 20),
                         other_fill=(70, 56, 38), other_outline=(140, 120, 90), sea_fill=(48, 40, 30))
    # круг 2 (его слово 31.12: «кружка на стене, слабый план» — заменено на чёткий план хроники)
    right = S.frame_src(S.PUTIN_A)
    canvas = _diptych(left_map, right, cx_left=0.05)   # круг 2: cx=0.5 (по умолчанию) резал западные области — теперь видны
    canvas = _headers(canvas)
    canvas = canvas.convert("RGBA")
    l1 = S.text_layer_px("РАЗ", "head", 220, AMBER, 479, H * 0.5 + 70, anchor="ms", track=0.02)
    l2 = S.text_layer_px("ДЕЛ", "head", 220, TURQ, 1441, H * 0.5 + 70, anchor="ms", track=0.02)
    out = C.over(canvas, l1, l2)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v05", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
