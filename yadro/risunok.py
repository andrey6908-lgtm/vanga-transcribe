# -*- coding: utf-8 -*-
"""Общие приёмы рисования для всех каналов: плавности, слои, текст с разрядкой, вписывание кадра.
Цвета, шрифты, бумага, зерно и плашки сюда НЕ кладутся — это стиль канала (yadro/kanaly/<канал>/)."""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H = 1920, 1080
SS = 2                                   # суперсэмплинг текстовых слоёв


# ── ход движения
def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


ease = smoother


def out_expo(t):
    t = clamp(t)
    return 1.0 if t >= 1 else 1 - pow(2, -10 * t)


def out_back(t, s=1.4):
    t = clamp(t)
    return 1 + (s + 1) * pow(t - 1, 3) + s * pow(t - 1, 2)


def out_cubic(t):
    t = clamp(t)
    return 1 - pow(1 - t, 3)


def in_out(t):
    t = clamp(t)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def seg(t, a, b):
    """0…1 на отрезке времени a…b"""
    return clamp((t - a) / max(1e-6, b - a))


def mix(c1, c2, t):
    return tuple(int(round(lerp(c1[i], c2[i], clamp(t)))) for i in range(3))


# ── слои и текст
def layer(w=W, h=H):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def done(im, w=W, h=H):
    return im.resize((w, h), Image.LANCZOS)


def over(base, *layers):
    out = base.convert("RGBA") if base.mode != "RGBA" else base
    for l in layers:
        if l is None:
            continue
        if l.size != out.size:
            l = l.resize(out.size, Image.LANCZOS)
        out = Image.alpha_composite(out, l)
    return out


def alpha(im, a):
    """умножить альфу слоя на a (0…1)"""
    a = clamp(a)
    if a >= 1.0:
        return im
    r, g, b, al = im.split()
    al = al.point(lambda v: int(v * a))
    return Image.merge("RGBA", (r, g, b, al))


def text_w(d, text, fnt, track=0.0):
    return sum(d.textlength(ch, font=fnt) for ch in text) + \
        track * fnt.size * max(0, len(text) - 1)


def tracked(d, x, y, text, fnt, fill, track=0.0, anchor="ls", stroke_width=0, stroke_fill=None):
    """текст с разрядкой; anchor: ls / ms / rs (низ строки); stroke_width/stroke_fill — обводка
    (читаемые подписи карты поверх разного фона, его слово 29.12, 6-й круг)."""
    tw = text_w(d, text, fnt, track)
    if anchor[0] == "m":
        x -= tw / 2
    elif anchor[0] == "r":
        x -= tw
    for ch in text:
        # пробел не рисуем: у него нулевая высота, и при y чуть больше целого отрицательного (строка титров
        # уходит за верх кадра) Pillow округляет её до −1 и падает «bad image size»
        if not ch.isspace():
            d.text((x, y), ch, font=fnt, fill=fill, anchor="ls", stroke_width=stroke_width, stroke_fill=stroke_fill)
        x += d.textlength(ch, font=fnt) + track * fnt.size
    return tw


# ── фактуры
def noise(w, h, seed=1, scale=1.0):
    rng = np.random.default_rng(seed)
    sw, sh = max(2, int(w / scale)), max(2, int(h / scale))
    n = rng.random((sh, sw)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8), "L")
    if scale != 1.0:
        im = im.resize((w, h), Image.BILINEAR)
    return im


def fade(img, k):
    """k=1 — кадр как есть, k=0 — чёрное"""
    k = clamp(k)
    if k >= 1:
        return img
    a = np.asarray(img.convert("RGB"), np.float32) * k
    return Image.fromarray(a.astype(np.uint8), "RGB")


def brighten(img, factor=1.0):
    """подлинная тёмная ночная съёмка (напр. спуск флага 25.12.1991) — гейт «почти чёрный кадр» падает
    даже без доп. dim; factor>1 поднимает яркость линейно (без клиппинга верхов, т.к. в таких кадрах их
    нет) вместо попытки убрать затемнение, которого и так не было (его слово 27/28.12)."""
    if factor == 1.0:
        return img
    a = np.asarray(img.convert("RGB"), np.float32) * factor
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def in_out_fade(img, t, dur, fi=0.6, fo=0.8):
    k = 1.0
    if fi > 0:
        k = min(k, seg(t, 0, fi))
    if fo > 0:
        k = min(k, 1 - seg(t, dur - fo, dur))
    return fade(img, smoother(k))


def kb(im, t, zoom=0.06, cx=0.5, cy=0.5, size=(W, H)):
    """медленный наезд: кадр заполняет окно size, центр интереса cx,cy"""
    w, h = size
    iw, ih = im.size
    if iw <= 0 or ih <= 0: return Image.new("RGB", (max(1, w), max(1, h)), (5, 5, 6))   # decode edge
    # case (кадр источника нулевого размера) — не падать, отдать заглушку (нашёл на полном рендере
    # блока 1, крупная проба по одному кадру на план такое не ловит, 6-й круг)
    s = max(w / iw, h / ih) * max(0.01, 1.0 + zoom * t)   # множитель времени не уходит в ноль/минус
    nw, nh = max(1, int(iw * s) + 1), max(1, int(ih * s) + 1)
    big = im.resize((nw, nh), Image.LANCZOS)
    x0 = int((nw - w) * cx)
    y0 = int((nh - h) * cy)
    x0 = max(0, min(nw - w, x0))
    y0 = max(0, min(nh - h, y0))
    return big.crop((x0, y0, x0 + w, y0 + h))


def cover(im, size=(W, H), cx=0.5, cy=0.5):
    return kb(im, 0.0, 0.0, cx, cy, size)


def shadow_box(size, blur=30, a=160):
    """мягкая тень под карточку"""
    w, h = size
    pad = blur * 3
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle([pad, pad, pad + w, pad + h], fill=(0, 0, 0, a))
    return im.filter(ImageFilter.GaussianBlur(blur)), pad


def ffmpeg():
    for p in (os.path.expanduser("~/.local/bin/ffmpeg"), "/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if os.path.exists(p):
            return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"
