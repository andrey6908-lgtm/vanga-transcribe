#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГЛИФИЗАЦИЯ КАДРА — ядро стиля «всё из цифр».
Любой нарисованный слой превращается в поле символов: берём сетку, в каждой ячейке
смотрим цвет и плотность исходного слоя и ставим там цифру этим же цветом.
Так весь существующий код сцен (остров, кухня, весы) становится цифровым без переписывания.

Надписи глифизировать нельзя — они должны читаться; их слой идёт поверх как есть."""
import numpy as np
from PIL import Image, ImageDraw

DIGITS = "0123456789"
CURRENCY = "$€£¥"


def glyphize(shapes_rgba, size_px, step=22, jitter=0.0, t=0.0, mix_currency=0.06,
             min_alpha=60, font_for=None, draw=None, scale=1):
    """shapes_rgba — слой форм (RGBA, уже в рабочем разрешении).
    Рисует символы прямо в переданный ImageDraw (draw) шрифтом font_for(size)."""
    a = np.asarray(shapes_rgba, dtype=np.uint8)
    H, W = a.shape[:2]
    s = step * scale
    half = s // 2
    ys = np.arange(half, H, s)
    xs = np.arange(half, W, s)
    if len(ys) == 0 or len(xs) == 0:
        return
    grid = a[np.ix_(ys, xs)]
    alpha = grid[..., 3].astype(np.int32)
    # плотность в окне: если рядом есть форма — ячейка «живая»
    mask = alpha > min_alpha
    if not mask.any():
        return
    f = font_for(size_px)
    yy, xx = np.nonzero(mask)
    rng = np.random.default_rng(17)
    jit = rng.uniform(-1, 1, (len(yy), 2)) * jitter * scale
    for k in range(len(yy)):
        iy, ix = yy[k], xx[k]
        col = tuple(int(v) for v in grid[iy, ix, :3])
        al = int(alpha[iy, ix])
        n = (int(t * 7) + ix * 3 + iy * 5)
        ch = CURRENCY[n % len(CURRENCY)] if (rng_hash(ix, iy) < mix_currency) else DIGITS[n % 10]
        draw.text((float(xs[ix] + jit[k][0]), float(ys[iy] + jit[k][1])), ch,
                  font=f, anchor="mm", fill=col + (al,))


def rng_hash(x, y):
    """Детерминированный шум 0..1 по координате ячейки — чтобы знаки валют не прыгали."""
    v = (x * 73856093) ^ (y * 19349663)
    return ((v % 1000) / 1000.0)
