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
TEXT_BOX_T2 = (1119, 420, 1841, 636)
TEXT_COLOR_T2 = (40, 30, 20)


def _hillshade(im, seed=31, strength=0.3, blur_radius=28):
    """круг 3 (его слово 31.12 — «рельеф крупными пиксельными квадратами»): шум C.noise() — грубая
    сетка, увеличенная BILINEAR (кусочно-линейно, без сглаживания) — на np.gradient() это читалось
    гранями/квадратами. Шум теперь размывается GaussianBlur(28) ДО вычисления градиента — тени
    становятся непрерывными мягкими пятнами, не плитками."""
    n_img = Image.fromarray((S.perlin_bands(seed=seed, scale=34.0) * 255).astype(np.uint8), "L")
    n_img = n_img.filter(ImageFilter.GaussianBlur(blur_radius))
    n = np.asarray(n_img, np.float32) / 255.0
    gy, gx = np.gradient(n)
    shade = np.clip(0.5 - (gx + gy) * 7.0, 0.0, 1.0)
    a = np.asarray(im, np.float32)
    mul = (1.0 - strength) + 2 * strength * shade
    return Image.fromarray(np.clip(a * mul[:, :, None], 0, 255).astype(np.uint8), "RGB")


def _horizon_haze(im, height=170, color=(188, 198, 208), k_max=0.42):
    a = np.asarray(im.convert("RGB"), np.float32)
    h = a.shape[0]
    k = np.clip(1.0 - np.arange(h) / height, 0, 1)[:, None, None] * k_max
    haze = np.array(color, np.float32)
    out = a * (1 - k) + haze * k
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _relief_treat(im, perspective=True):
    """круг 2 (его слово 31.12 — «карта плоская»): hillshade + дымка горизонта на любой базовой карте;
    perspective=False для T3 — там поверх базовой карты рисуется ГРАНИЦА по сырым координатам полигонов
    (_ua1_polys()), геометрическая трапеция сдвинула бы пиксели карты и рассинхронила их с границей."""
    im = _hillshade(im)
    if perspective:
        im = S.trapezoid(im.convert("RGBA"), top_scale=0.93, bottom_scale=1.0).convert("RGB")
    im = _horizon_haze(im)
    return S.vignette_rgb(im, 0.3)


def _relief_map():
    base = S.ua_map(size=(W, H), west_fill=(94, 118, 68), west_outline=(54, 70, 40),
                     other_fill=(118, 142, 86), other_outline=(70, 90, 50), sea_fill=(58, 96, 118))
    a = np.asarray(base, np.float32)
    k = np.linspace(0.55, 1.08, H)[:, None, None]
    a = np.clip(a * k, 0, 255)
    im = Image.fromarray(a.astype(np.uint8), "RGB")
    return _relief_treat(im, perspective=True)


def _card(content):
    x0, y0, x1, y1 = CARD_BOX
    w, h = x1 - x0, y1 - y0
    return content.resize((w, h), Image.LANCZOS)


def _pin_stake(canvas, cx, bottom_y, length=70):
    """круг 2 (его слово 31.12 — «карточка как щит на булавке»): штырь-булавка под нижним краем."""
    d = ImageDraw.Draw(canvas)
    d.line([(cx, bottom_y), (cx, bottom_y + length)], fill=(50, 38, 20, 255), width=8)
    d.ellipse([cx - 14, bottom_y - 14, cx + 14, bottom_y + 14], fill=(180, 150, 70, 255), outline=(60, 44, 20, 255), width=3)
    d.ellipse([cx - 5, bottom_y + length - 5, cx + 5, bottom_y + length + 5], fill=(30, 22, 12, 255))
    return canvas


def _tablet(text_lines, px, cx, top_y):
    """кремовая табличка под строки: ширина подбирается ПО САМОЙ ДЛИННОЙ СТРОКЕ на заявленном кегле
    (круг 2, его слово 31.12: ранее табличка резалась/текст вылезал за фиксированный бокс на 72px —
    теперь бокс считается от реального текста, кегль не занижается). Возвращает (плашка, тексты, box)."""
    f = C.font("head_r", px)
    dmy = ImageDraw.Draw(Image.new("L", (4, 4)))
    tw = max(dmy.textlength(ln, font=f) for ln in text_lines)
    pad_x, pad_y = 40, 18
    line_h = px * 1.25
    w = tw + 2 * pad_x
    h = line_h * len(text_lines) + 2 * pad_y
    x0, y0, x1, y1 = cx - w / 2, top_y, cx + w / 2, top_y + h
    lay = C.layer()
    ImageDraw.Draw(lay).rounded_rectangle([x0 * S.SS, y0 * S.SS, x1 * S.SS, y1 * S.SS], radius=18 * S.SS, fill=CREAM + (235,))
    plate = C.done(lay)
    texts = [S.text_layer_px(ln, "head_r", px, INK, cx, y0 + pad_y + line_h * (i + 1) - line_h * 0.3, anchor="ms", track=0.02)
             for i, ln in enumerate(text_lines)]
    return plate, texts, (x0, y0, x1, y1)


def frame_T1():
    canvas = _relief_map().convert("RGBA")
    cx, cy = (CARD_BOX[0] + CARD_BOX[2]) / 2, (CARD_BOX[1] + CARD_BOX[3]) / 2
    card_h = CARD_BOX[3] - CARD_BOX[1]
    canvas = S.paste_rotated(canvas, _card(S.frame_src(S.PUTIN_B, size=(CARD_BOX[2] - CARD_BOX[0], card_h))).convert("RGBA"),
                              (cx, cy), angle=-2.0, shadow_offset=(24, 24))
    canvas = _pin_stake(canvas, cx, cy + card_h / 2 - 6)
    canvas = canvas.convert("RGBA")
    plate, texts, _ = _tablet(["конец июля 2026"], 60, cx, 860)   # круг 2: запас от нижней безопасной зоны (896+карточка)
    out = C.over(canvas, plate, *texts)
    return out.convert("RGB")


def frame_T2():
    # круг 2 (его слово 31.12): табличка 72px по макету не влезала в фиксированный узкий бокс справа —
    # карточка мольфара уменьшена и сдвинута левее, табличка теперь САМА считает свою ширину под текст.
    canvas = _relief_map().convert("RGBA")
    card_w, card_h = 760, 430
    cx, cy = 480, (CARD_BOX[1] + CARD_BOX[3]) / 2
    canvas = S.paste_rotated(canvas, _card(S.frame_src(S.MOLFAR_A, size=(card_w, card_h), vzoom=0.2, cy=0.35)).convert("RGBA"),
                              (cx, cy), angle=-2.0, shadow_offset=(24, 24))
    canvas = _pin_stake(canvas, cx, cy + card_h / 2 - 6)
    canvas = canvas.convert("RGB")
    d = ImageDraw.Draw(canvas)
    d.ellipse([1180 - 10, 300 - 10, 1180 + 10, 300 + 10], fill=ORANGE)
    lbl = S.text_layer_px("Верхний Ясенов", "head_r", 34, (250, 230, 210), 1200, 300, anchor="ls", track=0.02)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), lbl)
    plate, texts, _ = _tablet(["…сети под именем", "карпатского мольфара…"], 72, 1480, 420)
    out = C.over(canvas, plate, *texts)
    return out.convert("RGB")


def frame_T3():
    base = S.ua_map(size=(W, H), west_fill=(96, 62, 24), west_outline=ORANGE,
                     other_fill=(118, 142, 86), other_outline=(70, 90, 50), sea_fill=(58, 96, 118))
    a = np.asarray(base, np.float32)
    k = np.linspace(0.55, 1.08, H)[:, None, None]
    canvas = Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8), "RGB")
    # круг 2: рельеф (без перспективы — граница рисуется по сырым координатам полигонов ниже, см. _relief_treat)
    canvas = _relief_treat(canvas, perspective=False).convert("RGBA")
    # круг 2 (его слово 31.12): граница горит ШИРОКОЙ полосой 40-60px с дымом, не тонкой линией
    border_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_glow)
    for g, pts in S.Kn._ua1_polys():
        if g in S.WEST_GROUPS:
            bd.polygon(pts, outline=ORANGE + (255,), width=50)
    border_glow = border_glow.filter(ImageFilter.GaussianBlur(20))
    smoke = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sn = S.perlin_bands(seed=61, scale=70.0)
    smoke_arr = np.zeros((H, W, 4), np.uint8)
    smoke_arr[:, :, 0] = 140; smoke_arr[:, :, 1] = 140; smoke_arr[:, :, 2] = 138
    smoke_arr[:, :, 3] = (sn * 255 * 0.30).astype(np.uint8)
    smoke = Image.fromarray(smoke_arr, "RGBA")
    sp = S.sparks(90, seed=5, color=ORANGE, color2=(255, 220, 160), ymin=200, ymax=900)
    canvas = Image.alpha_composite(canvas, border_glow)
    canvas = Image.alpha_composite(canvas, smoke)
    canvas = Image.alpha_composite(canvas, sp)
    word_glow = S.text_layer_px(S.WORD_T3, "head", 200, ORANGE, W / 2, H * 0.5, anchor="ms", track=0.02)
    word_glow = word_glow.filter(ImageFilter.GaussianBlur(16))
    word = S.text_layer_px(S.WORD_T3, "head", 200, (40, 26, 16), W / 2, H * 0.5, anchor="ms", track=0.02)
    out = Image.alpha_composite(canvas, word_glow)
    out = Image.alpha_composite(out, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v06", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
