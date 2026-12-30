#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СТИЛЬ A — «ОДИН КАДР». Тридцать секунд без единой склейки: камера летит сквозь мир,
сцены стоят вдоль маршрута и связаны физически. Мир задан в своих координатах,
камера задаёт окно обзора — всё, что попадает в окно, рисуется.
Кусок: Германия 1923, буханка за двести миллиардов."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import lib as L
from lib import W, H, S, font, text, rr, line, circle, seg, clamp, ease_io, ease_out

DUR = 30.0
INK = (12, 11, 14)
PAPER = (232, 222, 200)
GOLD = (214, 168, 74)
RED = (198, 58, 48)
WHITE = (242, 240, 236)
DIM = (120, 112, 104)


class Cam:
    """Окно обзора в координатах мира: центр и ширина захвата."""

    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.w = 1920.0

    def set(self, x, y, w):
        self.x, self.y, self.w = x, y, w

    def to_screen(self, X, Y):
        k = W / self.w
        return (X - self.x) * k + W / 2, (Y - self.y) * k + H / 2

    @property
    def k(self):
        return W / self.w


CAM = Cam()


def path(t):
    """Маршрут камеры: из нутра монеты — наружу — вдоль прилавка — в печь — на стену."""
    if t < 6.0:            # отъезд из монеты
        p = ease_io(t / 6.0)
        return (0, 0, 90 + (1500 - 90) * p)
    if t < 12.0:           # проезд вправо к прилавку и ценнику
        p = ease_io((t - 6.0) / 6.0)
        return (0 + 2300 * p, 0 + 120 * p, 1500 + 330 * p)
    if t < 20.0:           # к печи
        p = ease_io((t - 12.0) / 8.0)
        return (2300 + 2600 * p, 120 + 60 * p, 1830 - 480 * p)
    p = ease_io((t - 20.0) / 10.0)   # вверх, на стену из купюр
    return (4900 + 2400 * p, 180 - 900 * p, 1350 + 700 * p)


def bg(t):
    """Тёплая тьма с медленным дыханием света; никакой сетки — только воздух."""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    base = np.array(INK, dtype=np.float32)[None, None, :] + np.zeros((H, W, 1), dtype=np.float32)
    cx, cy = 0.5 + 0.06 * math.sin(t * 0.22), 0.46
    r = np.sqrt((x - cx) ** 2 * 1.5 + (y - cy) ** 2)
    halo = np.clip(1 - r / 0.78, 0, 1) ** 2.1
    return base + halo[..., None] * np.array([70, 52, 30], dtype=np.float32)


def coin_world(d, t):
    """Монета — точка отсчёта мира, лежит в начале координат."""
    sx, sy = CAM.to_screen(0, 0)
    R = 230 * CAM.k
    if R < 2 or sx < -600 or sx > W + 600:
        return
    circle(d, sx, sy, R, fill=(176, 140, 64, 255))
    circle(d, sx, sy, R * 0.92, outline=(236, 206, 140, 255), width=max(1, 3 * CAM.k))
    if R > 26:
        f = font(int(R * 0.52), 800, "serif")
        text(d, (sx, sy), "20", f, (62, 46, 18, 255))
        if R > 90:
            text(d, (sx, sy + R * 0.42), "MARK", font(int(R * 0.14), 700), (84, 62, 26, 255))


def counter_world(d, t):
    """Прилавок с буханкой и ценником, который растёт на глазах."""
    X0, Y0 = 2300, 150
    sx, sy = CAM.to_screen(X0, Y0)
    k = CAM.k
    if sx < -1400 or sx > W + 1400:
        return
    # прилавок
    rr(d, (sx - 520 * k, sy + 120 * k, sx + 520 * k, sy + 190 * k), 6 * k, fill=(58, 46, 36, 255))
    rr(d, (sx - 470 * k, sy + 190 * k, sx + 470 * k, sy + 430 * k), 4 * k, fill=(40, 32, 25, 255))
    # буханка
    br = 150 * k
    d.ellipse([(sx - br * 1.5) * S, (sy - br * 0.55) * S, (sx + br * 1.5) * S, (sy + br * 0.75) * S],
              fill=(206, 176, 124, 255))
    d.ellipse([(sx - br * 1.5) * S, (sy - br * 0.75) * S, (sx + br * 1.5) * S, (sy + br * 0.55) * S],
              fill=(228, 200, 148, 255))
    for i in range(4):
        xx = sx - br * 0.9 + i * br * 0.6
        line(d, (xx, sy - br * 0.5), (xx + br * 0.22, sy + br * 0.1), (176, 142, 96, 220), max(1, 3 * k))
    # ценник: цифра набирается и распухает
    p = seg(t, 7.5, 11.5)
    val = int(250e6 * (800 ** p))
    s = "{:,}".format(val)
    size = int((34 + 26 * p) * k)
    if size > 5:
        f = font(size, 800, "narrow")
        tw = d.textlength(s, font=f) / S
        rr(d, (sx - tw / 2 - 16 * k, sy - br * 1.55, sx + tw / 2 + 16 * k, sy - br * 1.55 + size * 1.5), 4 * k,
           fill=(240, 236, 228, 255))
        text(d, (sx, sy - br * 1.55 + size * 0.75), s, f, (28, 24, 22, 255))
        if k > 0.35:
            text(d, (sx, sy - br * 1.55 + size * 2.1), "MARKS · ONE LOAF", font(int(17 * k), 700), DIM + (255,))


def stove_world(d, t):
    """Печь: купюры летят в огонь — объяснение без единой надписи."""
    X0, Y0 = 4900, 180
    sx, sy = CAM.to_screen(X0, Y0)
    k = CAM.k
    if sx < -1500 or sx > W + 1500:
        return
    rr(d, (sx - 230 * k, sy - 210 * k, sx + 230 * k, sy + 250 * k), 10 * k, fill=(44, 38, 34, 255))
    rr(d, (sx - 175 * k, sy - 150 * k, sx + 175 * k, sy + 120 * k), 6 * k, fill=(20, 16, 14, 255))
    # огонь
    for i in range(22):
        ph = (t * 1.5 + i * 0.37) % 1.0
        fx = sx - 150 * k + (i * 14) * k
        fh = (60 + 70 * math.sin(i * 1.3 + t * 3)) * k * (0.5 + 0.5 * ph)
        col = (248, 168 - int(70 * ph), 48, int(220 * (1 - ph * 0.6)))
        d.polygon([((fx - 7 * k) * S, (sy + 110 * k) * S), ((fx + 7 * k) * S, (sy + 110 * k) * S),
                   (fx * S, (sy + 110 * k - fh) * S)], fill=col)
    # купюры в полёте
    for i in range(9):
        ph = ((t * 0.5 + i * 0.11) % 1.0)
        bx = sx + (420 - 560 * ph) * k
        by = sy - (300 - 300 * ph ** 1.7) * k
        rot = ph * 2.4 + i
        bw, bh = 86 * k, 44 * k
        pts = []
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px = bx + (dx * bw / 2) * math.cos(rot) - (dy * bh / 2) * math.sin(rot)
            py = by + (dx * bw / 2) * math.sin(rot) + (dy * bh / 2) * math.cos(rot)
            pts.append((px * S, py * S))
        a = int(235 * (1 - ph ** 3))
        d.polygon(pts, fill=(206, 190, 150, a))


def wall_world(d, t):
    """Стена, оклеенная деньгами, — и она же становится графиком."""
    X0, Y0 = 7300, -720
    sx, sy = CAM.to_screen(X0, Y0)
    k = CAM.k
    if sy > H + 1200:
        return
    cols, rows = 9, 6
    bw, bh = 150 * k, 78 * k
    p = seg(t, 24.0, 29.5)
    for r in range(rows):
        for c in range(cols):
            x = sx + (c - cols / 2 + 0.5) * bw * 1.04
            y = sy + (r - rows / 2 + 0.5) * bh * 1.08
            # к концу купюры «оседают» в столбики графика
            gy = sy + (rows / 2) * bh * 1.08 - (c + 1) * bh * 0.38 * (r + 1) / rows
            yy = y * (1 - p) + gy * p
            hh = bh * (1 - p) + bh * (0.34 + 0.1 * c) * p
            rr(d, (x - bw / 2, yy - hh / 2, x + bw / 2, yy + hh / 2), 2 * k,
               fill=(198, 182, 142, 255) if p < 0.5 else (int(198 + 16 * p), int(170 - 10 * p), int(120 - 40 * p), 255))
    if p > 0.55 and k > 0.2:
        a = int(255 * seg(p, 0.55, 0.9))
        text(d, (W / 2, H - 150), "PRICES, 1923", font(44, 800, "narrow"), WHITE + (a,))
        line(d, (W / 2 - 150, H - 118), (W / 2 + 150, H - 118), GOLD + (a,), 3)


def dust(d, t):
    """Пыль в луче: даёт воздуху объём и не даёт кадру казаться пустым."""
    rng = np.random.default_rng(3)
    for i in range(90):
        bx, by, sp, rr_ = rng.random(4)
        x = (bx * 2400 - 240 + math.sin(t * 0.35 + i) * 50 - CAM.x * 0.12) % 2200 - 140
        y = (by * 1300 - 110 + t * (6 + sp * 16)) % 1260 - 90
        a = int(60 + 110 * sp)
        circle(d, x, y, 1.0 + rr_ * 2.2, fill=(236, 214, 170, a))


def haze(d, t):
    """Дальний план: силуэты домов, чтобы в кадре была глубина."""
    k = CAM.k
    base = H * 0.62
    for i in range(14):
        X = i * 760 - 1200
        sx, sy = CAM.to_screen(X, 520)
        hgt = (160 + (i % 5) * 95) * k
        wdt = 190 * k
        if -500 < sx < W + 500 and hgt > 2:
            rr(d, (sx - wdt / 2, sy - hgt, sx + wdt / 2, sy + 400 * k), 2,
               fill=(26, 23, 24, 210))
            if hgt > 40:
                for r_ in range(int(hgt / (42 * k)) if k > 0 else 0):
                    yy = sy - hgt + 24 * k + r_ * 42 * k
                    rr(d, (sx - wdt * 0.26, yy, sx - wdt * 0.1, yy + 16 * k), 1, fill=(92, 72, 40, 190))


def frame(t):
    CAM.set(*path(t))
    arr = bg(t)
    im, d = L.layer()
    haze(d, t)
    coin_world(d, t)
    counter_world(d, t)
    stove_world(d, t)
    wall_world(d, t)
    dust(d, t)
    # титр входит и уходит, не разрывая кадр
    if t < 5.5:
        a = int(255 * min(seg(t, 0.4, 1.4), 1 - seg(t, 4.3, 5.4)))
        if a > 2:
            text(d, (W / 2, H - 190), "GERMANY · 1923", font(52, 800, "narrow"), WHITE + (a,))
            text(d, (W / 2, H - 140), "one loaf of bread", font(26, 600), DIM + (a,))
    arr = L.vignette(arr, 0.4)
    out = L.finish(arr, im)
    return L.grain(out.astype(np.float32), 4.0, int(t * 30)).clip(0, 255).astype(np.uint8)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "out/A.mp4"
    w = L.Writer(out)
    n = int(DUR * L.FPS)
    for i in range(n):
        w.add(frame(i / L.FPS))
        if i % 90 == 0:
            print("A: %d/%d" % (i, n), flush=True)
    w.close()
    print("A готов:", out)


if __name__ == "__main__":
    main()
