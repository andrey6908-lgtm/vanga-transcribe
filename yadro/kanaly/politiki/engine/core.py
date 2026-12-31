#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Стиль канала политиков: палитра, шрифты, бумага, зерно, подписи.

Мир фильма: графит · бумага · белый; красный ТОЛЬКО для линии и чисел.
Кадр 1920×1080, 30 к/с. Всё рисуется numpy + PIL, клипы считаются в облаке.
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
from yadro.risunok import *   # noqa — общие приёмы рисования

# ── палитра
BG = (18, 18, 21)            # графит, фон карт и залов архива
BG2 = (28, 28, 32)
PAPER = (231, 223, 206)      # бумага
PAPER2 = (214, 204, 184)
INK = (30, 28, 26)           # чернила на бумаге
WHITE = (240, 238, 234)
GREY = (150, 150, 154)
GREY2 = (96, 96, 100)
GREY3 = (62, 62, 66)
RED = (204, 34, 30)          # линия и числа — больше ничего
RED2 = (150, 26, 24)

FONTS = os.path.join(HERE, "fonts")

_fc = {}


def font(kind, size):
    """kind: head (Oswald Bold) · head_r (Oswald Regular) · head_l (Light) ·
    serif · serif_b · serif_i · sans_b · black"""
    size = max(4, int(round(size)))
    k = (kind, size)
    if k in _fc:
        return _fc[k]
    if kind in ("head", "head_r", "head_l", "head_m"):
        f = ImageFont.truetype(os.path.join(FONTS, "Oswald-VF.ttf"), size)
        try:
            f.set_variation_by_name({"head": "Bold", "head_r": "Regular",
                                     "head_l": "Light", "head_m": "Medium"}[kind])
        except Exception:
            pass
    else:
        name = {"serif": "PTSerif-Regular.ttf", "serif_b": "PTSerif-Bold.ttf",
                "serif_i": "PTSerif-Italic.ttf", "sans_b": "Arimo-Bold.ttf",
                "black": "ArialBlack.ttf"}[kind]
        f = ImageFont.truetype(os.path.join(FONTS, name), size)
    _fc[k] = f
    return f


SAFE_X_EDGE = 96
def fit_lines(lines, kind, px, x, anchor="ls", track=0.0, min_scale=0.72):
    """ГЕЙТ ПОЛЕЙ (его слово 23.12.2026: надписи не вылезают за экран): кегль уменьшается до min_scale, дальше — перенос строк"""
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    if anchor[0] == "m":
        avail = 2 * min(x - SAFE_X_EDGE, W - SAFE_X_EDGE - x)
    elif anchor[0] == "r":
        avail = x - SAFE_X_EDGE
    else:
        avail = W - SAFE_X_EDGE - x
    avail = max(60, avail)
    widest = max((text_w(d, ln, font(kind, px * SS), track) / SS for ln in lines if ln), default=0)
    if widest <= avail:
        return lines, px
    scale = avail / widest
    if scale >= min_scale:
        return lines, max(8, int(px * scale))
    px2 = max(8, int(px * min_scale))
    out = []
    for ln in lines:
        out.extend(wrap(ln, kind, px2, avail, track) if ln else [ln])
    return out, px2


def text_layer(lines, kind, px, color, x, y, anchor="ls", track=0.0, lead=1.2, a=1.0):
    """строки текста слоем кадра; x,y в пикселях кадра; a — прозрачность; строки не выходят за поля (fit_lines)"""
    lines, px = fit_lines(list(lines), kind, px, x, anchor, track)
    im = layer()
    d = ImageDraw.Draw(im)
    f = font(kind, px * SS)
    col = tuple(color) + (int(255 * clamp(a)),)
    yy = y * SS
    for ln in lines:
        tracked(d, x * SS, yy, ln, f, col, track, anchor)
        yy += px * lead * SS
    return done(im)


def wrap(text, kind, px, maxw, track=0.0):
    """разбить текст по ширине (пиксели кадра); track — разрядка, как при рисовании (иначе строка выйдет за поле)"""
    f = font(kind, px * SS)
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    out, cur = [], ""
    for w in text.split():
        probe = (cur + " " + w).strip()
        if text_w(d, probe, f, track) / SS <= maxw or not cur:
            cur = probe
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def paper(w=W, h=H, seed=2, tone=PAPER, dark=0.0):
    """лист бумаги: зерно волокон, лёгкие пятна, виньетка по краям"""
    base = Image.new("RGB", (w, h), tone)
    fib = noise(w, h, seed, 1.0).filter(ImageFilter.GaussianBlur(0.6))
    spots = noise(w, h, seed + 7, 90.0).filter(ImageFilter.GaussianBlur(40))
    a = np.asarray(base, np.float32)
    f = (np.asarray(fib, np.float32) / 255.0 - 0.5) * 14
    s = (np.asarray(spots, np.float32) / 255.0 - 0.5) * 22
    a += (f + s)[:, :, None]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    v = 1.0 - 0.22 * np.clip(r - 0.55, 0, 1) ** 1.5 - dark
    a *= v[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


_grain_cache = {}
ZERNO_FPS = 30               # смен зерна в секунду: своя величина, от частоты кадров фильма не зависит


def grain(img, t, amount=0.045, seed_mod=97):
    """плёночное зерно: меняется каждый кадр"""
    key = int(t * ZERNO_FPS) % seed_mod
    if key not in _grain_cache:
        rng = np.random.default_rng(1000 + key)
        _grain_cache[key] = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = _grain_cache[key]
    g = np.kron(g, np.ones((2, 2), np.float32))[:H, :W]
    a = np.asarray(img.convert("RGB"), np.float32)
    a += g[:, :, None] * amount * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


_vig = {}


def vignette(img, k=0.55):
    w, h = img.size
    if (w, h) not in _vig:
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        _vig[(w, h)] = np.clip(r - 0.45, 0, 1.2) ** 1.6
    a = np.asarray(img.convert("RGB"), np.float32)
    a *= (1.0 - k * _vig[(w, h)])[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def film_look(img, t, k=1.0, scratches=True, seed=5):
    """под хронику: зерно, виньетка, царапины, лёгкое мерцание, тёплый тон"""
    a = np.asarray(img.convert("RGB"), np.float32)
    # цвет плёнки: чуть сепия, приглушённые тени
    lum = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.35 * k) + lum * 0.35 * k
    a[:, :, 0] += 9 * k
    a[:, :, 2] -= 11 * k
    # мерцание
    fl = 1.0 + 0.035 * k * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0)
    a *= fl
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    img = grain(img, t, 0.07 * k)
    img = vignette(img, 0.7 * k)
    if scratches and k > 0:
        rng = np.random.default_rng(seed + int(t * 3))
        d = ImageDraw.Draw(img)
        for _ in range(rng.integers(0, 3)):
            x = int(rng.uniform(0, W))
            y0 = int(rng.uniform(0, H * 0.6))
            y1 = y0 + int(rng.uniform(60, 500))
            d.line([(x, y0), (x + int(rng.uniform(-3, 3)), y1)],
                   fill=(220, 214, 200), width=1)
        # пыль
        for _ in range(rng.integers(0, 6)):
            x, y = int(rng.uniform(0, W)), int(rng.uniform(0, H))
            d.ellipse([x, y, x + 2, y + 2], fill=(30, 28, 26))
    return img


# ── подпись документального кадра (место · дата · источник) — сдержанная
def caption(place, date=None, source=None, k=1.0, y=H - 92, x=96):
    """Тонкая красная черта слева, место крупнее, дата и источник серым.
    Это не плашка новостей: без подложки, без рамки, кегль маленький."""
    if k <= 0:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    a = int(255 * smoother(k))
    f1 = font("head_r", 30 * SS)
    f2 = font("head_l", 23 * SS)
    # черта растёт сверху вниз
    hh = int(46 * SS * smoother(k))
    d.rectangle([x * SS, (y - 36) * SS, (x + 3) * SS, (y - 36) * SS + hh],
                fill=RED + (a,))
    pl, p1 = fit_lines([place.upper()], "head_r", 30, x + 22, "ls", 0.12)
    tracked(d, (x + 22) * SS, (y - 4) * SS, pl[0], font("head_r", p1 * SS), WHITE + (a,), 0.12)
    sub = " · ".join(v for v in (date, source) if v)
    if sub:
        sl, p2 = fit_lines([sub.upper()], "head_l", 23, x + 22, "ls", 0.14)
        for i, ln in enumerate(sl[:2]):
            tracked(d, (x + 22) * SS, (y + 26 + i * 26) * SS, ln, font("head_l", p2 * SS), GREY + (a,), 0.14)
    return done(im)


# ── титр акта: номер контуром, название, чёрное до и после
def act_title(num, name, t, dur):
    img = Image.new("RGB", (W, H), (6, 6, 7))
    # подложка-документ в тумане
    k = smoother(seg(t, 0.2, 1.6)) * (1 - smoother(seg(t, dur - 1.0, dur)))
    doc = paper(W, H, seed=11, tone=(70, 66, 60), dark=0.0)
    doc = doc.filter(ImageFilter.GaussianBlur(5))
    doc = fade(doc, 0.22 * k)
    img = Image.blend(img, doc, 1.0)
    lay = layer()
    d = ImageDraw.Draw(lay)
    a = int(255 * k)
    fn = font("head", 300 * SS)
    tracked(d, W / 2 * SS, (H / 2 + 20) * SS, num, fn, (0, 0, 0, 0), 0.0, "ms")
    # контур номера
    tw = text_w(d, num, fn)
    x0 = W / 2 * SS - tw / 2
    d.text((x0, (H / 2 + 20) * SS), num, font=fn, fill=(0, 0, 0, 0),
           stroke_width=3 * SS, stroke_fill=GREY + (a,), anchor="ls")
    f2 = font("head_l", 54 * SS)
    tracked(d, W / 2 * SS, (H / 2 + 110) * SS, name.upper(), f2, WHITE + (a,), 0.32, "ms")
    d.rectangle([(W / 2 - 40) * SS, (H / 2 + 150) * SS, (W / 2 + 40) * SS, (H / 2 + 153) * SS],
                fill=RED + (a,))
    img = over(img, lay).convert("RGB")
    return grain(img, t, 0.03)


# ── число крупно: красное, с бегущим счётчиком и кольцами в такт добеганию
def big_number(value, label_top=None, label_bottom=None, k=1.0, cx=W / 2, cy=H / 2,
               px=260, color=RED, rings=True, count_from=0):
    """value — строка вида «54 МЕСЯЦА»; цифровая часть добегает от count_from."""
    im = layer()
    d = ImageDraw.Draw(im)
    kk = smoother(k)
    a = int(255 * clamp(k * 3))
    # разложить на число и слово
    parts = value.split(" ", 1)
    num, word = parts[0], (parts[1] if len(parts) > 1 else "")
    try:
        target = int(num.replace(" ", ""))
        cur = int(round(lerp(count_from, target, out_expo(k))))
        shown = str(cur)
    except ValueError:
        shown = num
    fn = font("head", px * SS)
    fw = font("head_l", px * 0.42 * SS)
    nw = text_w(d, shown, fn, 0.02)
    ww = text_w(d, word, fw, 0.18) if word else 0
    gap = px * 0.18 * SS if word else 0
    total = nw + gap + ww
    x = cx * SS - total / 2
    y = cy * SS + px * 0.36 * SS
    tracked(d, x, y, shown, fn, color + (a,), 0.02)
    if word:
        tracked(d, x + nw + gap, y, word, fw, WHITE + (a,), 0.18)
    if label_top:
        f = font("head_r", px * 0.17 * SS)
        tracked(d, cx * SS, (cy - px * 0.62) * SS, label_top.upper(), f, GREY + (a,), 0.36, "ms")
    if label_bottom:
        f = font("serif_i", px * 0.16 * SS)
        tracked(d, cx * SS, (cy + px * 0.78) * SS, label_bottom, f, GREY + (a,), 0.0, "ms")
    if rings and 0.0 < k < 1.0:
        for j in range(3):
            r = (px * 0.9 + (1 - kk) * 0.0 + j * px * 0.35) * SS * (0.6 + 0.8 * kk)
            ra = int(90 * (1 - kk) * (1 - j * 0.3))
            if ra > 0:
                d.ellipse([cx * SS - r, cy * SS - r, cx * SS + r, cy * SS + r],
                          outline=color + (ra,), width=2 * SS)
    return done(im)


# ── накладной список 01–04 поверх кадра: строки по одной, старые гаснут до 60%
def overlay_list(items, t, start=0.0, step=1.2, x=120, y=200, px=40, hold=None):
    im = layer()
    d = ImageDraw.Draw(im)
    fn = font("head_l", px * 0.7 * SS)
    ft = font("head_r", px * SS)
    for i, text in enumerate(items):
        t0 = start + i * step
        k = seg(t, t0, t0 + 0.45)
        if k <= 0:
            continue
        later = (t - t0 - 0.45) / step if t > t0 + 0.45 else 0
        is_last = (i == len(items) - 1) or t < start + (i + 1) * step
        a = 1.0 if is_last else 0.6
        a = int(255 * a * smoother(k))
        dx = (1 - out_cubic(k)) * 40
        yy = (y + i * px * 1.55) * SS
        tracked(d, (x + dx) * SS, yy, "%02d" % (i + 1), fn, RED + (a,), 0.1)
        tracked(d, (x + 64 + dx) * SS, yy, text, ft, WHITE + (a,), 0.06)
    return done(im)


def finish(img, t, dur, fi=0.5, fo=0.6, grain_k=0.035, vig=0.0):
    """финальная обработка кадра сцены"""
    img = img.convert("RGB")
    if vig > 0:
        img = vignette(img, vig)
    if grain_k > 0:
        img = grain(img, t, grain_k)
    return in_out_fade(img, t, dur, fi, fo)
