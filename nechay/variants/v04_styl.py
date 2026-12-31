#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v04 «ЛЕНТА ВРЕМЕНИ» (БРИФ-10-ВАРИАНТОВ.md, макет v04)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

BRASS = (210, 170, 90)
BRASS_DARK = (140, 112, 56)
WHITE = (236, 236, 240)

RIBBON_Y = 820
# круг 2 (его слово 31.12): год лежал ПОВЕРХ видео — кадр сдвинут влево, год встал в освободившийся
# промежуток справа (между правым краем кадра и правым краем экрана, y~700-790)
MAIN_BOX = (200, 90, 1440, 790)      # 1240x700, низ на y=790, сдвинут влево (было 340..1580)
YEAR_X = (MAIN_BOX[2] + W) / 2.0     # центр промежутка справа от кадра
LEFT_BOX = (-600, 195, 200, 645)     # 800x450, примыкает к новому левому краю кадра — предыдущий план
RIGHT_BOX = (1440, 195, 2240, 645)   # 800x450, примыкает к новому правому краю кадра — следующий план

DECLARED_PX = {"T1": 200, "T2": 64, "T3": 160}
TEXT_BOX_T2 = (280, 875, 1640, 985)   # круг 2: подложка сдвинута под новую позицию строки (RIBBON_Y+130)
TEXT_COLOR_T2 = WHITE


def _bg_gradient():
    top = np.array((12, 22, 48), np.float32)
    bot = np.array((4, 8, 20), np.float32)
    k = np.linspace(0, 1, H)[:, None]
    row = top[None, :] * (1 - k) + bot[None, :] * k
    arr = np.repeat(row[:, None, :], W, axis=1)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def _ribbon(canvas):
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, RIBBON_Y, W, RIBBON_Y + 14], fill=BRASS)
    d.rectangle([0, RIBBON_Y, W, RIBBON_Y + 3], fill=(255, 230, 180))
    for x in range(80, W, 160):
        d.rectangle([x, RIBBON_Y - 10, x + 4, RIBBON_Y + 24], fill=BRASS_DARK)
    return canvas


def _year_marks(canvas, alpha=1.0, active=None):
    """круг 2 (его слово 31.12): (а) строка годов гасится до alpha при активной цитате — не стоит
    текстом на тексте под бегущей строкой; (б) активный год ярче/крупнее + точка-маркер под кадром."""
    years = [2005, 2008, 2011, 2015, 2020, 2026]
    canvas = canvas.convert("RGBA")
    for i, x in enumerate(range(80, W, 160)):
        if i >= len(years):
            continue
        is_active = years[i] == active
        px = 56 if is_active else 40
        col = (255, 235, 190) if is_active else BRASS
        a = 1.0 if is_active else alpha
        lay = S.text_layer_px(str(years[i]), "head_l" if not is_active else "head", px, col, x + 2,
                               RIBBON_Y + 70, anchor="ms", track=0.02, a=a)
        canvas = Image.alpha_composite(canvas, lay)
        if is_active:
            d = ImageDraw.Draw(canvas)
            d.ellipse([x - 9, RIBBON_Y - 24, x + 11, RIBBON_Y - 4], fill=(255, 235, 190, 255))
    return canvas.convert("RGB")


def _place_main(canvas, content):
    x0, y0, x1, y1 = MAIN_BOX
    w, h = x1 - x0, y1 - y0
    im = content.resize((w, h), Image.LANCZOS).convert("RGBA")
    sh, pad = C.shadow_box((w, h), blur=24, a=170)
    canvas.paste(sh, (x0 - pad, y0 - pad + 20), sh)
    canvas.paste(im, (x0, y0), im)
    return canvas


def _safe_cx(text, kind, px, box_cx, track=0.0, margin=96):
    """круг 2 (найдено при проверке, не координатором): боковые кадры половиной за краем (LEFT_BOX/
    RIGHT_BOX), подпись/год по центру НОМИНАЛЬНОГО бокса уезжала вместе с ним за кадр и резалась —
    центр подписи теперь зажат так, чтобы САМА СТРОКА целиком помещалась в безопасную зону."""
    f = C.font(kind, px)
    dmy = ImageDraw.Draw(Image.new("L", (4, 4)))
    tw = dmy.textlength(text, font=f, ) if track == 0 else sum(dmy.textlength(ch, font=f) + track * px for ch in text)
    half = tw / 2
    return max(margin + half, min(W - margin - half, box_cx))


def _place_side(canvas, box, content, label=None, year=None):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    im = content.resize((w, h), Image.LANCZOS).convert("RGBA")
    canvas.paste(im, (x0, y0), im)
    box_cx = (x0 + x1) / 2
    if year:
        cx = _safe_cx(str(year), "head", 64, box_cx, track=0.02)
        lay = S.text_layer_px(str(year), "head", 64, BRASS, cx, max(60, y0 + 60), anchor="ms", track=0.02)
        canvas = Image.alpha_composite(canvas.convert("RGBA"), lay).convert("RGBA")
    if label:
        cx = _safe_cx(label, "head_r", 36, box_cx, track=0.1)
        lay2 = S.text_layer_px(label, "head_r", 36, WHITE, cx, min(H - 40, y1 + 40), anchor="ms", track=0.1)
        canvas = Image.alpha_composite(canvas.convert("RGBA"), lay2).convert("RGBA")
    return canvas.convert("RGB")


def frame_T1():
    canvas = _bg_gradient()
    canvas = _place_main(canvas, S.frame_src(S.PUTIN_B, size=(MAIN_BOX[2] - MAIN_BOX[0], MAIN_BOX[3] - MAIN_BOX[1])))
    # круг 2 (его слово 31.12): соседние кадры 800x450 слева/справа, уходящие за край — дают движение ленты
    canvas = _place_side(canvas, LEFT_BOX, S.frame_src(S.UZHHOROD, size=(LEFT_BOX[2] - LEFT_BOX[0], LEFT_BOX[3] - LEFT_BOX[1])))
    canvas = _place_side(canvas, RIGHT_BOX, S.frame_src(S.LVIV, size=(RIGHT_BOX[2] - RIGHT_BOX[0], RIGHT_BOX[3] - RIGHT_BOX[1])))
    canvas = _ribbon(canvas)
    canvas = _year_marks(canvas, active=2026)
    # круг 2: год ПОВЕРХ видео — перенесён в промежуток справа от кадра (между x=1440 и правым краем)
    year = S.text_layer_px("2026", "head", 200, BRASS, YEAR_X - 28, 760, anchor="ms", track=0.02)
    out = C.over(canvas.convert("RGBA"), year)
    return out.convert("RGB")


def frame_T2():
    canvas = _bg_gradient()
    canvas = _place_main(canvas, S.frame_src(S.MOLFAR_A, size=(MAIN_BOX[2] - MAIN_BOX[0], MAIN_BOX[3] - MAIN_BOX[1]),
                                              vzoom=0.2, cy=0.35))
    canvas = _place_side(canvas, LEFT_BOX, S.frame_src(S.MOLFAR_B, size=(LEFT_BOX[2] - LEFT_BOX[0], LEFT_BOX[3] - LEFT_BOX[1])))
    canvas = _place_side(canvas, RIGHT_BOX, S.frame_src(S.YASENOV, size=(RIGHT_BOX[2] - RIGHT_BOX[0], RIGHT_BOX[3] - RIGHT_BOX[1])))
    canvas = _ribbon(canvas)
    # круг 2: строка годов гасится до 0.22, пока идёт бегущая цитата (была текст-на-тексте, гейт 5)
    canvas = _year_marks(canvas, alpha=0.22, active=2008)
    year = S.text_layer_px("2008", "head", 200, BRASS, YEAR_X - 28, 760, anchor="ms", track=0.02)
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.6, pad=24)   # гейт контраста (его слово 31.12)
    ticker = S.text_layer_px("…СЕТИ ПОД ИМЕНЕМ СОВСЕМ ДРУГОГО ЧЕЛОВЕКА…", "head_r", 64, WHITE,
                              W / 2, RIBBON_Y + 130, anchor="ms", track=0.03)
    out = C.over(canvas.convert("RGBA"), backing, ticker, year)
    return out.convert("RGB")


def frame_T3():
    canvas = _bg_gradient()
    main = S.ua_map(size=(MAIN_BOX[2] - MAIN_BOX[0], MAIN_BOX[3] - MAIN_BOX[1]), west_fill=(150, 60, 40),
                     west_outline=BRASS, other_fill=(26, 34, 58), other_outline=BRASS, sea_fill=(10, 16, 34))
    canvas = _place_main(canvas, main)
    canvas = _ribbon(canvas)
    canvas = _year_marks(canvas)
    canvas = canvas.convert("RGBA")
    sp = S.sparks(60, seed=9, color=BRASS, color2=(255, 230, 190), ymin=RIBBON_Y - 20, ymax=RIBBON_Y + 20)
    canvas = Image.alpha_composite(canvas, sp)
    canvas = canvas.convert("RGB")
    canvas = _place_side(canvas, LEFT_BOX, S.frame_src(S.MOLFAR_B, size=(LEFT_BOX[2] - LEFT_BOX[0], LEFT_BOX[3] - LEFT_BOX[1])),
                          label="СКАЗАНО", year=2008)
    # круг 2 (его слово: «сбылось» — розовое размытие — заменить на чистый план хроники)
    canvas = _place_side(canvas, RIGHT_BOX, S.frame_src(S.PUTIN_A, size=(RIGHT_BOX[2] - RIGHT_BOX[0], RIGHT_BOX[3] - RIGHT_BOX[1])),
                          label="СБЫЛОСЬ", year=2026)
    word = S.text_layer_px(S.WORD_T3, "head", 160, WHITE, W / 2, 250, anchor="ms", track=0.02)  # круг 2: запас от верхней безопасной зоны
    out = C.over(canvas.convert("RGBA"), word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v04", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
