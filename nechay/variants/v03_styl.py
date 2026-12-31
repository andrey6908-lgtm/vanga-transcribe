#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v03 «ЖИВОПИСЬ И ИКОНА» (БРИФ-10-ВАРИАНТОВ.md, макет v03).
Упрощение: «мазки» — медианный фильтр + постеризация (не полная имитация кисти), кракелюр — тонкая
сетка шума по градиенту (не рисованные трещины), «рукописный курсив» — PT Serif Italic (serif_i,
уже в engine/fonts — макет сам допускает «обычный серифный болд» для устава на T3, курсив для T2
читается ближайшим штатным начертанием без докачки отдельного прописного шрифта)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

GOLD = (205, 160, 60)
GOLD_DARK = (150, 112, 36)
BROWN = (58, 40, 24)
BORDER = 110

DECLARED_PX = {"T1": 44, "T2": 110, "T3": 170}
# круг 2 (найдено при гейте-проверке готового кадра, не координатором): полная фраза на 110px курсивом
# в ОДНУ строку (как в макете) — 2220px шириной, вдвое шире холста (1920) — буквально не влезает ни
# при каком разумном запасе полей; реальный гейт «текст целиком, без обрезки» важнее дословного «одна
# строка» — разбито на две строки ТЕМ ЖЕ кеглем 110px (макет по px выполнен буквально).
TEXT_BOX_T2 = (310, 395, 1610, 650)
TEXT_COLOR_T2 = (18, 14, 10)


def _oil_paint(im):
    im = im.filter(ImageFilter.MedianFilter(7))
    im = ImageOps.posterize(im.convert("RGB"), 3)
    return im


def _canvas_texture(im, alpha=0.18):
    n = S.perlin_bands(seed=11, scale=1.0)   # мелкая сетка ~1px — текстура холста
    a = np.asarray(im, np.float32)
    mul = 1.0 + (n - 0.5) * 2 * alpha
    a = np.clip(a * mul[:, :, None], 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


def _craquelure(im, alpha=0.12):
    n = S.perlin_bands(seed=23, scale=3.0)
    gy, gx = np.gradient(n)
    edge = np.clip((np.abs(gx) + np.abs(gy)) * 40.0, 0, 1)
    a = np.asarray(im, np.float32)
    a *= (1.0 - edge * alpha)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _gold_frame(im, width=BORDER):
    w, h = im.size
    out = im.copy()
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([0, 0, w, h], fill=GOLD + (255,))
    d.rectangle([width, width, w - width, h - width], fill=(0, 0, 0, 0))
    # тиснёный орнамент — чередующиеся тонкие полосы внутри рамки
    for i in range(0, width, 14):
        shade = GOLD if (i // 14) % 2 == 0 else GOLD_DARK
        d.rectangle([i, i, w - i, h - i], outline=shade + (160,), width=3)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rectangle([0, 0, w, h], fill=255)
    md.rectangle([width, width, w - width, h - width], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(6))
    out.paste(lay.convert("RGB"), (0, 0), mask)
    return out


def _finish(im):
    im = _oil_paint(im)
    im = _canvas_texture(im, 0.18)
    im = _craquelure(im, 0.12)
    im = _gold_frame(im)
    return im


def frame_T1():
    bg = S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)
    canvas = _finish(bg).convert("RGBA")
    cap = S.text_layer_px("конец июля 2026", "head_r", 44, BROWN, W / 2, H - BORDER - 36, anchor="ms", track=0.05)
    out = C.over(canvas, cap)
    return out.convert("RGB")


def frame_T2():
    bg = S.frame_src(S.MOLFAR_A, tt=1.0, d=3.0, vzoom=0.2, cy=0.35)
    canvas = _finish(bg).convert("RGBA")
    lines = ["…сети под именем", "карпатского мольфара…"]
    # гейт контраста (его слово 31.12 — обязателен для T2): чёрная тушь на непредсказуемо светлом/
    # тёмном видео-полотне — подложка-пергамент светлым тоном ПОД строками гарантирует контраст в обе стороны
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.6, pad=30, color=(228, 214, 180))
    t1 = S.text_layer_px(lines[0], "serif_i", 110, (18, 14, 10), W / 2, 485, anchor="ms", track=0.0)
    t2 = S.text_layer_px(lines[1], "serif_i", 110, (18, 14, 10), W / 2, 625, anchor="ms", track=0.0)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.line([(W * 0.22) * S.SS, 655 * S.SS, (W * 0.78) * S.SS, 655 * S.SS], fill=GOLD + (230,), width=3 * S.SS)
    out = C.over(canvas, backing, t1, t2, C.done(lay))
    return out.convert("RGB")


def frame_T3():
    fresco = S.ua_map(size=(W, H), west_fill=(176, 120, 54), west_outline=(60, 38, 18),
                       other_fill=(214, 198, 160), other_outline=(60, 38, 18), sea_fill=(188, 176, 142))
    canvas = _finish(fresco).convert("RGBA")
    word = S.text_layer_px("Раздел", "serif_b", 170, GOLD, W / 2, H * 0.5, anchor="ms", track=0.01)
    out = C.over(canvas, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v03", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
