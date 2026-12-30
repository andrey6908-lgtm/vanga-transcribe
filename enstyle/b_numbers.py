#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СТИЛЬ B — «ВСЁ ИЗ ЦИФР». В кадре нет ни одной сплошной формы: любой предмет набран
из цифр и знаков валют. Буханка — из цифр своей цены, монета — кольцо из котировок,
толпа — из столбиков. Когда цена растёт, предмет распухает самими цифрами.
Данные и изображение — одно вещество."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import lib as L
from lib import W, H, S, font, text, seg, clamp, ease_out, ease_io

DUR = 30.0
INK = (10, 14, 16)
LIME = (190, 255, 70)
AMBER = (255, 176, 46)
RED = (255, 86, 86)
WHITE = (228, 236, 232)
DIM = (92, 110, 104)
STEP = 21          # шаг сетки символов, пиксели экрана


def bg(t):
    base = np.zeros((H, W, 3), dtype=np.float32) + np.array(INK, dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    g = (0.10 + 0.22 * (1 - y)) ** 1.5
    base += g[..., None] * np.array([22, 36, 28], dtype=np.float32)[None, None, :]
    return base


def mask_points(draw_fn, pad=0):
    """Рисуем форму в маску и возвращаем точки сетки внутри неё."""
    m = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(m))
    a = np.asarray(m, dtype=np.uint8)
    ys, xs = np.mgrid[STEP // 2:H:STEP, STEP // 2:W:STEP]
    inside = a[ys, xs] > 100
    return np.stack([xs[inside], ys[inside]], axis=1)


_cache = {}


def shape_points(key, draw_fn):
    if key not in _cache:
        _cache[key] = mask_points(draw_fn)
    return _cache[key]


DIGITS = "0123456789"


def glyphs(d, pts, t, size, color, seedbase=0, scatter=0.0, alpha=255, chars=None):
    f = font(size, 700, "mono")
    rng = np.random.default_rng(1)
    for i, (x, y) in enumerate(pts):
        ph = (t * 6.0 + i * 0.37) % 1.0
        ch = (chars[i % len(chars)] if chars else DIGITS[int((t * 9 + i * 3.1)) % 10])
        dx = dy = 0.0
        if scatter:
            ang = (i * 2.399) + t * 0.6
            dx = math.cos(ang) * scatter
            dy = math.sin(ang) * scatter
        a = int(alpha * (0.80 + 0.20 * math.sin(i * 0.7 + t * 3.0)))
        text(d, (x + dx, y + dy), ch, f, color + (max(0, min(255, a)),))


def loaf_mask(d, cx, cy, s):
    d.ellipse([(cx - 430 * s), (cy - 170 * s), (cx + 430 * s), (cy + 215 * s)], fill=255)
    d.ellipse([(cx - 430 * s), (cy - 230 * s), (cx + 430 * s), (cy + 160 * s)], fill=255)
    for i in range(4):   # надрезы на корке — читаемость силуэта
        x = cx + (i - 1.5) * 160 * s
        d.line([x, cy - 150 * s, x + 60 * s, cy + 30 * s], fill=0, width=int(26 * s))


def ring_mask(d, cx, cy, r, w):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    d.ellipse([cx - r + w, cy - r + w, cx + r - w, cy + r - w], fill=0)


def bars_mask(d, cx, cy, n, p):
    for i in range(n):
        h = (70 + i * 62) * p
        x = cx - (n * 92) / 2 + i * 92
        d.rectangle([x, cy - h, x + 70, cy], fill=255)


def frame(t):
    arr = bg(t)
    im, d = L.layer()

    # 0–7 c: буханка, набранная из цифр своей цены
    if t < 9.0:
        a = int(255 * min(seg(t, 0.3, 1.6), 1 - seg(t, 8.0, 9.0)))
        grow = ease_io(seg(t, 2.0, 7.0))
        s = 0.62 + 0.55 * grow
        pts = shape_points(("loaf", round(s, 2)), lambda dd: loaf_mask(dd, W / 2, H / 2 - 30, s))
        glyphs(d, pts, t, 22, AMBER, scatter=1.2 * grow, alpha=a)
        price = int(250e6 * (800 ** grow))
        text(d, (W / 2, H / 2 + 230), "{:,}".format(price), font(int(46 + 22 * grow), 800, "mono"), LIME + (a,))
        text(d, (W / 2, H / 2 + 285), "MARKS  ·  ONE LOAF  ·  GERMANY 1923", font(19, 600, "mono"), DIM + (a,))

    # 8–17 c: та же масса цифр собирается в монету-кольцо, кольцо худеет
    if 7.5 < t < 19.0:
        a = int(255 * min(seg(t, 7.5, 9.0), 1 - seg(t, 18.0, 19.0)))
        shrink = ease_io(seg(t, 11.0, 17.0))
        r = 300 - 70 * shrink
        wdt = 110 - 74 * shrink
        pts = shape_points(("ring", int(r), int(wdt)), lambda dd: ring_mask(dd, W / 2, H / 2 - 20, r, wdt))
        glyphs(d, pts, t, 21, AMBER if shrink < 0.5 else RED, alpha=a)
        text(d, (W / 2, H / 2 - 20), "%d%%" % int(100 - 88 * shrink), font(74, 800, "mono"), WHITE + (a,))
        text(d, (W / 2, H / 2 + 58), "of what it could buy", font(20, 600, "mono"), DIM + (a,))
        if shrink > 0.25:
            aa = int(a * seg(shrink, 0.25, 0.6))
            text(d, (W / 2, H - 150), "THE GOODS DID NOT CHANGE", font(40, 800, "mono"), WHITE + (aa,))
            text(d, (W / 2, H - 100), "THE MONEY DID", font(40, 800, "mono"), RED + (aa,))

    # 18–30 c: цифры осыпаются в столбики — цена как график
    if t > 17.5:
        a = int(255 * seg(t, 17.5, 19.0))
        p = ease_out(seg(t, 19.0, 27.0))
        pts = shape_points(("bars", round(p, 2)), lambda dd: bars_mask(dd, W / 2, H - 150, 9, max(0.03, p)))
        glyphs(d, pts, t, 21, LIME, alpha=a)
        text(d, (W / 2, 180), "PRICE OF ONE LOAF", font(44, 800, "mono"), WHITE + (a,))
        text(d, (W / 2, 240), "1914  →  1923", font(22, 600, "mono"), DIM + (a,))
        if p > 0.8:
            aa = int(255 * seg(p, 0.8, 1.0))
            text(d, (W / 2, 330), "×  800 000 000", font(58, 800, "mono"), AMBER + (aa,))

    # постоянный знак канала: строка данных в углу
    f = font(16, 600, "mono")
    text(d, (46, 44), "PLAIN WORDS", f, LIME + (210,), anchor="lm")
    text(d, (46, 70), "INFLATION / 01", f, DIM + (190,), anchor="lm")
    text(d, (W - 46, 44), "%05.2f" % t, f, DIM + (190,), anchor="rm")

    out = L.finish(L.vignette(arr, 0.38), im)
    return L.grain(out.astype(np.float32), 3.0, int(t * 30)).clip(0, 255).astype(np.uint8)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "out/B.mp4"
    w = L.Writer(out)
    n = int(DUR * L.FPS)
    for i in range(n):
        w.add(frame(i / L.FPS))
        if i % 90 == 0:
            print("B: %d/%d" % (i, n), flush=True)
    w.close()
    print("B готов:", out)


if __name__ == "__main__":
    main()
