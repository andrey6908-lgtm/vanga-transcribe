#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v08 «ВИДЕОСТЕНА» (БРИФ-10-ВАРИАНТОВ.md, макет v08)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

GREEN = (90, 255, 120)
WHITE = (240, 240, 244)
COLS, ROWS = 4, 3
CW, CH, GAP = 470, 350, 10
GX0 = (W - (COLS * CW + (COLS - 1) * GAP)) // 2
GY0 = (H - (ROWS * CH + (ROWS - 1) * GAP)) // 2

DECLARED_PX = {"T1": 22, "T2": 84, "T3": 200}
TEXT_BOX_T2 = (100, 590, 1330, 960)   # правка координатора 31.12: фраза >=5 слов вместо 2 слов
TEXT_COLOR_T2 = GREEN

SOURCES_12 = [S.PUTIN_A, S.MOLFAR_A, S.MOLFAR_B, S.MOLFAR_C, S.LVIV, S.PUTIN_B,
              S.UZHHOROD, S.YASENOV, S.MAIDAN, S.WARTECH, S.DEATH, S.CARPATHIANS]


def cell_box(r, c):
    x0 = GX0 + c * (CW + GAP)
    y0 = GY0 + r * (CH + GAP)
    return (x0, y0, x0 + CW, y0 + CH)


def _scanlines(size):
    w, h = size
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for y in range(0, h, 4):
        d.line([(0, y), (w, y)], fill=(0, 0, 0, 31))
    return lay


def _grid(canvas, sources=SOURCES_12, skip=None):
    for i, src in enumerate(sources):
        r, c = divmod(i, COLS)
        if skip and (r, c) in skip:
            continue
        box = cell_box(r, c)
        w, h = box[2] - box[0], box[3] - box[1]
        im = S.frame_src(src, size=(w, h)).convert("RGBA")
        im = Image.alpha_composite(im, _scanlines((w, h)))
        canvas.paste(im, (box[0], box[1]), im)
        d = ImageDraw.Draw(canvas)
        d.rectangle(box, outline=(14, 14, 16), width=3)
        tc = S.mono_layer("00:%02d:%02d" % (i, (i * 7) % 60), 22, GREEN, box[0] + 10, box[3] - 8, anchor="ls")
        canvas = Image.alpha_composite(canvas.convert("RGBA"), tc).convert("RGB")
    return canvas


def frame_T1():
    canvas = Image.new("RGB", (W, H), (10, 12, 16))
    canvas = _grid(canvas)
    return canvas


def frame_T2():
    canvas = Image.new("RGB", (W, H), (10, 12, 16))
    canvas = _grid(canvas)
    big = S.frame_src(S.MOLFAR_A, size=(W - 120, H - 120), vzoom=0.15, cy=0.35)
    canvas.paste(big, (60, 60))
    canvas = canvas.convert("RGBA")
    # гейт контраста (его слово 31.12) + сама терминальная эстетика: тёмная консольная плашка под строкой
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.65, pad=4, radius=6)
    # правка координатора (круг доп.): фраза диктора целиком (>=5 слов), не 2 слова. Строка
    # «…сети под именем совсем другого человека.» на 84px mono НЕ влезает в кадр одной строкой
    # (замер шрифта: 2067px против 1728px безопасной ширины) — перенесена на ДВЕ визуальные строки,
    # «карпатского мольфара_» — третья, с курсор-блоком в конце (как просил координатор).
    l1 = S.mono_layer("…СЕТИ ПОД ИМЕНЕМ", 84, GREEN, 120, H - 380, anchor="ls", bold=True)
    l2 = S.mono_layer("СОВСЕМ ДРУГОГО ЧЕЛОВЕКА.", 84, GREEN, 120, H - 270, anchor="ls", bold=True)
    l3 = S.mono_layer("КАРПАТСКОГО МОЛЬФАРА_", 84, GREEN, 120, H - 160, anchor="ls", bold=True)
    out = Image.alpha_composite(canvas, backing)
    for lay in (l1, l2, l3):
        out = Image.alpha_composite(out, lay)
    return out.convert("RGB")


def frame_T3():
    merged_box = (cell_box(1, 0)[0], cell_box(1, 0)[1], cell_box(1, 1)[2], cell_box(1, 1)[3])
    canvas = Image.new("RGB", (W, H), (10, 12, 16))
    canvas = _grid(canvas, skip={(1, 0), (1, 1)})
    mw, mh = merged_box[2] - merged_box[0], merged_box[3] - merged_box[1]
    hologram = S.ua_map(size=(mw, mh), west_fill=(0, 90, 95), west_outline=(0, 220, 230),
                         other_fill=(6, 6, 8), other_outline=(0, 220, 230), sea_fill=(2, 2, 4))
    canvas.paste(hologram, (merged_box[0], merged_box[1]))
    d = ImageDraw.Draw(canvas)
    d.rectangle(merged_box, outline=(14, 14, 16), width=3)
    canvas = canvas.convert("RGBA")
    word = S.text_layer_px(S.WORD_T3, "head", 200, WHITE, W / 2, H / 2 + 60, anchor="ms", track=0.02)
    out = Image.alpha_composite(canvas, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v08", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
