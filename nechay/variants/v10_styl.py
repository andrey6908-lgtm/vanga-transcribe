#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v10 «ТУМАН КАРПАТ» (БРИФ-10-ВАРИАНТОВ.md, макет v10)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

FOG = (170, 185, 200)
WHITE = (240, 244, 248)
WINDOW_BOX = (80, 60, 1840, 1020)   # эллипс 1760x960, центр (960,540); круг 2 (гейт «главный
# элемент» 37%): эллипс вписан в прямоугольник => площадь ~ pi/4 от box'а — прежний 1200x700 давал
# лишь ~34% кадра, меньше порога 60% НИКАКИМ контрастом внутри не докрыть; окно увеличено так, чтобы
# самого эллипса хватало на >=60% (макет не называл точный px, см. отчёт координатору)

DECLARED_PX = {"T1": 56, "T2": 100, "T3": 200}
TEXT_BOX_T2 = (300, 130, 1620, 420)   # круг 3: строки разнесены на 190px (были 90, наложение)
TEXT_COLOR_T2 = WHITE


def _tint(im, color, amount, warm=False):
    out = Image.blend(im.convert("RGB"), Image.new("RGB", im.size, color), amount)
    if warm:
        a = np.asarray(out, np.float32)
        a[:, :, 0] = np.clip(a[:, :, 0] * 1.06, 0, 255)
        a[:, :, 2] = np.clip(a[:, :, 2] * 0.94, 0, 255)
        out = Image.fromarray(a.astype(np.uint8), "RGB")
    else:
        a = np.asarray(out, np.float32)
        a[:, :, 2] = np.clip(a[:, :, 2] * 1.07, 0, 255)
        out = Image.fromarray(a.astype(np.uint8), "RGB")
    return out


def _window_mask():
    cx, cy = (WINDOW_BOX[0] + WINDOW_BOX[2]) / 2, (WINDOW_BOX[1] + WINDOW_BOX[3]) / 2
    rx, ry = (WINDOW_BOX[2] - WINDOW_BOX[0]) / 2, (WINDOW_BOX[3] - WINDOW_BOX[1]) / 2
    ell = Image.new("L", (W, H), 0)
    ImageDraw.Draw(ell).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    ell = ell.filter(ImageFilter.GaussianBlur(36))
    noise = S.perlin_bands(seed=50, scale=50.0)
    arr = np.clip(np.asarray(ell, np.float32) / 255.0 + (noise - 0.5) * 0.35, 0, 1)
    return Image.fromarray((arr * 255).astype(np.uint8), "L")


def _through_fog(im):
    """круг 2 (гейты поймали T1/T2 на грани, T3 — главный элемент 37% вместо 60%): три слоя тумана
    раньше ложились НА ВЕСЬ кадр поверх уже смешанного окна — внутри окна контраст «чистое/тёплое
    против холодного снаружи» (макет) смывался тем же туманом, что и снаружи, и гейт «главный
    элемент» не находил связной не-фоновой области нужного размера. Теперь слои тумана маскируются
    (1-mask) — копятся СНАРУЖИ окна (как и задумано макетом), внутри окна кадр остаётся чистым."""
    foggy = _tint(im, FOG, 0.70)
    clear = _tint(im, FOG, 0.04, warm=True)
    mask = _window_mask()
    out = Image.composite(clear, foggy, mask).convert("RGBA")
    mask_arr = np.asarray(mask, np.float32) / 255.0
    for seed, scale, alpha in ((1, 220.0, 0.32), (2, 90.0, 0.24), (3, 40.0, 0.18)):
        lay = S.fog_layer(seed, scale, alpha, FOG)
        lay_arr = np.asarray(lay).copy()
        lay_arr[:, :, 3] = (lay_arr[:, :, 3].astype(np.float32) * (1.0 - mask_arr)).astype(np.uint8)
        out = Image.alpha_composite(out, Image.fromarray(lay_arr, "RGBA"))
    return out.convert("RGB")


def _dissolve_bottom(layer, y_start_frac=0.5):
    arr = np.asarray(layer).copy()
    h = arr.shape[0]
    y0 = int(h * y_start_frac)
    k = np.clip(np.linspace(1.0, 0.0, h - y0), 0, 1)
    arr[y0:, :, 3] = (arr[y0:, :, 3] * k[:, None]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def frame_T1():
    canvas = _through_fog(S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)).convert("RGBA")
    cap = S.text_layer_px("конец июля 2026", "head_r", 56, WHITE, W - 120, H - 150, anchor="rs", track=0.06)
    out = C.over(canvas, cap)
    return out.convert("RGB")


def frame_T2():
    canvas = _through_fog(S.frame_src(S.MOLFAR_A, tt=1.0, d=3.0, vzoom=0.2, cy=0.35)).convert("RGBA")
    lines = ["…сети под именем совсем другого", "человека. карпатского мольфара…"]
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.4, pad=30, blur=30)   # гейт контраста (его слово 31.12): туман не всегда тёмный
    # круг 3 (на рендере видно наложение строк — 90px между базовыми линиями при кегле 100px мало):
    # разнесены на 190px, верхняя строка опущена ниже безопасной зоны (96px)
    glow1, sharp1 = S.glow_pair(lines[0].upper(), "head_l", 100, WHITE, W / 2, 185, anchor="ms", track=0.01, radius=20)
    glow2, sharp2 = S.glow_pair(lines[1].upper(), "head_l", 100, WHITE, W / 2, 375, anchor="ms", track=0.01, radius=20)
    out = C.over(canvas, backing, glow1, glow2, sharp1, sharp2)
    return out.convert("RGB")


def frame_T3():
    relief = S.ua_map(size=(W, H), west_fill=(150, 120, 60), west_outline=(90, 70, 30),
                       other_fill=(70, 110, 70), other_outline=(40, 70, 40), sea_fill=(50, 90, 110))
    canvas = _through_fog(relief).convert("RGBA")
    word = S.text_layer_px(S.WORD_T3, "head", 200, WHITE, W / 2, H * 0.5, anchor="ms", track=0.02)
    word = _dissolve_bottom(word, 0.46)   # середина букв: базовая линия y=540, кегль 200px -> верх ~380
    out = C.over(canvas, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v10", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
