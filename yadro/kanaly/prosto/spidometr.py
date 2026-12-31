# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» — 3D-СПИДОМЕТР СВОИМ РЕНДЕРОМ (решение режиссёра п.1, круг 2: путь Б —
без Blender). Объём считается по полярным координатам через numpy (векторно, не по пикселю в
Python): направленный блик на ободе, Френель (яркая кромка на грани обзора), зеркальная полоса на
стекле циферблата. Статика (циферблат) кэшируется; стрелка и подпись рисуются поверх каждый кадр."""
import math

import numpy as np
from PIL import Image, ImageDraw

_CACHE = {}


def _mesh(size):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    X, Y = (x - c) / c, (y - c) / c
    return X, Y, np.sqrt(X * X + Y * Y), np.arctan2(Y, X)


def dial(size=560, light_angle=-2.1, rim=(40, 46, 58), face=(14, 18, 28), accent=(86, 206, 255)):
    key = (size, rim, face, accent)
    if key in _CACHE:
        return _CACHE[key].copy()
    X, Y, R, TH = _mesh(size)
    rgb = np.zeros((size, size, 3), np.float32)
    a = np.zeros((size, size), np.float32)
    a[R <= 1.0] = 255.0
    rim_band = (R >= 0.80) & (R <= 1.0)
    base_rim = np.array(rim, np.float32)
    spec = np.clip(np.cos(TH - light_angle), 0, 1) ** 6          # направленный блик (объём)
    fresnel = np.clip((R - 0.80) / 0.20, 0, 1) ** 2.2             # ярче у самой кромки (Френель)
    white = np.array([255.0, 255.0, 255.0])
    rim_col = base_rim[None, None, :] * (0.5 + 0.3 * fresnel[..., None]) + white[None, None, :] * (0.55 * spec[..., None])
    rgb[rim_band] = rim_col[rim_band]
    face_band = R < 0.80
    base_face = np.array(face, np.float32)
    diag = X * math.cos(0.9) + Y * math.sin(0.9)
    mirror = np.exp(-((diag - 0.15) ** 2) / (2 * 0.10 ** 2)) * 95.0   # зеркальная полоса стекла
    vinyet = (1.0 - 0.35 * np.clip(R / 0.80, 0, 1) ** 3)
    rgb_face = (base_face[None, None, :] + mirror[..., None]) * vinyet[..., None]
    rgb[face_band] = rgb_face[face_band]
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    _CACHE[key] = im
    return im.copy()


def render(value, maxv=5.0, size=560, accent=(86, 206, 255), needle=(255, 99, 99)):
    """циферблат + деления + стрелка на value/maxv (угол -125°..+125°)."""
    base = dial(size, accent=accent)
    d = ImageDraw.Draw(base)
    cx = cy = size / 2.0
    r1, r2, r3 = size * 0.62, size * 0.70, size * 0.78
    a0, a1 = math.radians(-125), math.radians(125)
    n = 6
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        ca, sa = math.cos(a), math.sin(a)
        d.line([cx + r1 * ca, cy + r1 * sa, cx + r3 * ca, cy + r3 * sa], fill=accent + (230,), width=5)
    frac = max(0.0, min(1.0, value / max(1e-6, maxv)))
    ang = a0 + (a1 - a0) * frac
    nx, ny = cx + math.cos(ang) * size * 0.34, cy + math.sin(ang) * size * 0.34
    d.line([cx + 5, cy + 7, nx + 5, ny + 7], fill=(0, 0, 0, 130), width=11)   # тень стрелки — объём
    d.line([cx, cy, nx, ny], fill=needle + (255,), width=9)
    d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], fill=(228, 234, 248, 255))
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=accent + (255,))
    return base
