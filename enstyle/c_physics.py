#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СТИЛЬ C — «ДЕНЬГИ КАК ВЕЩЕСТВО». Настоящая симуляция: монеты сыплются как песок
и накапливаются, деньги заливают кадр как жидкость, а товар остаётся прежним.
Инфляцию зритель видит не подписью, а уровнем, который поднимается на его глазах."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import lib as L
from lib import W, H, S, font, text, rr, line, circle, seg, clamp, ease_out, ease_io

DUR = 30.0
INK = (10, 12, 18)
GOLD = (226, 178, 72)
GOLD2 = (255, 214, 120)
TEAL = (64, 212, 198)
RED = (255, 96, 96)
WHITE = (238, 242, 248)
DIM = (112, 124, 140)

FLOOR = H - 120
JAR = (W / 2 - 330, 250, W / 2 + 330, FLOOR)     # сосуд


class Sand:
    """Монеты как частицы: падают, отскакивают, слёживаются в кучу."""

    def __init__(self, n=2600, seed=7):
        rng = np.random.default_rng(seed)
        self.x = rng.uniform(JAR[0] + 40, JAR[2] - 40, n)
        self.y = rng.uniform(-2400, -60, n)
        self.vx = rng.normal(0, 8, n)
        self.vy = rng.uniform(40, 150, n)
        self.r = rng.uniform(6, 11, n)
        self.born = np.sort(rng.uniform(0.2, 21.0, n))
        self.rest = np.zeros(n)
        self.just = np.zeros(n, dtype=bool)

    def step(self, t, dt, level_fn):
        live = t >= self.born
        g = 1500.0
        self.vy[live] += g * dt
        self.x[live] += self.vx[live] * dt
        self.y[live] += self.vy[live] * dt
        # стенки сосуда
        left = self.x < JAR[0] + self.r
        right = self.x > JAR[2] - self.r
        self.x[left] = JAR[0] + self.r[left]
        self.x[right] = JAR[2] - self.r[right]
        self.vx[left | right] *= -0.45
        # поверхность кучи
        top = level_fn(self.x)
        hit = (self.y + self.r > top) & live
        self.y[hit] = top[hit] - self.r[hit]
        self.vy[hit] *= -0.18
        self.vx[hit] *= 0.72
        slow = hit & (np.abs(self.vy) < 60) & (self.rest < 0.01)
        self.vy[slow] = 0
        self.vx[slow] *= 0.5
        self.rest[slow] = 1.0
        self.just = slow            # осели именно в этом кадре


SAND = Sand()
HEAP = np.full(W, float(FLOOR))


def level_fn(xs):
    idx = np.clip(xs.astype(int), 0, W - 1)
    return HEAP[idx]


def update_heap():
    """Куча оседает: высота в столбце тянется к высоте соседей (простое осыпание)."""
    global HEAP
    inside = np.zeros(W, dtype=bool)
    inside[int(JAR[0]):int(JAR[2])] = True
    k = np.ones(9) / 9.0
    sm = np.convolve(HEAP, k, mode="same")
    HEAP = np.where(inside, np.maximum(np.minimum(HEAP, sm + 1.2), JAR[1] + 40), HEAP)


def settle(x, r):
    """Осевшая монета поднимает поверхность ровно на свой объём — один раз."""
    a, b = int(max(0, x - r)), int(min(W - 1, x + r))
    if b <= a:
        return
    HEAP[a:b] -= (math.pi * r * r * 0.52) / max(1.0, (b - a))


def bg(t):
    base = np.zeros((H, W, 3), dtype=np.float32) + np.array(INK, dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    r = np.sqrt((x - 0.5) ** 2 * 1.4 + (y - 0.3) ** 2)
    halo = np.clip(1 - r / 0.9, 0, 1) ** 2.0
    return base + halo[..., None] * np.array([26, 34, 54], dtype=np.float32)


def draw_jar(d, t):
    rr(d, (JAR[0] - 10, JAR[1], JAR[0], JAR[3] + 10), 4, fill=(54, 64, 84, 220))
    rr(d, (JAR[2], JAR[1], JAR[2] + 10, JAR[3] + 10), 4, fill=(54, 64, 84, 220))
    rr(d, (JAR[0] - 10, JAR[3], JAR[2] + 10, JAR[3] + 10), 4, fill=(54, 64, 84, 220))


def draw_heap(d):
    pts = [(JAR[0] * S, (FLOOR + 6) * S)]
    for x in range(int(JAR[0]), int(JAR[2]), 8):
        pts.append((x * S, HEAP[x] * S))
    pts.append((JAR[2] * S, (FLOOR + 6) * S))
    d.polygon(pts, fill=(150, 116, 46, 255))
    for x in range(int(JAR[0]), int(JAR[2]) - 8, 8):
        d.line([x * S, HEAP[x] * S, (x + 8) * S, HEAP[x + 8] * S], fill=(222, 178, 86, 255), width=int(3 * S))


def draw_coins(d, t):
    live = (t >= SAND.born)
    for x, y, r in zip(SAND.x[live], SAND.y[live], SAND.r[live]):
        if -40 < y < H + 40:
            circle(d, x, y, r, fill=GOLD + (255,))
            circle(d, x - r * 0.25, y - r * 0.25, r * 0.4, fill=GOLD2 + (190,))


def draw_goods(d, t):
    """Товар рядом с сосудом: он НЕ меняется, сколько бы монет ни насыпали."""
    x0 = JAR[2] + 190
    for i in range(3):
        y = 430 + i * 150
        rr(d, (x0, y, x0 + 150, y + 110), 8, fill=(48, 58, 78, 255), outline=(92, 108, 136, 255), width=2)
        rr(d, (x0 + 18, y + 24, x0 + 132, y + 86), 4, fill=(70, 84, 112, 255))
    text(d, (x0 + 75, 395), "GOODS", font(24, 800, "mono"), DIM + (255,))
    text(d, (x0 + 75, 790), "SAME AMOUNT", font(19, 600, "mono"), DIM + (230,))


def frame(t, dt):
    SAND.step(t, dt, level_fn)
    for x, r in zip(SAND.x[SAND.just], SAND.r[SAND.just]):
        settle(x, r)
    SAND.just[:] = False
    update_heap()

    arr = bg(t)
    im, d = L.layer()
    draw_jar(d, t)
    draw_heap(d)
    draw_coins(d, t)
    draw_goods(d, t)

    # уровень денег — живая линия с подписью
    lvl = float(np.min(HEAP[int(JAR[0]) + 20:int(JAR[2]) - 20]))
    if t > 2.0:
        a = int(255 * seg(t, 2.0, 3.2))
        line(d, (JAR[0] - 90, lvl), (JAR[2] + 90, lvl), TEAL + (a,), 2)
        text(d, (JAR[0] - 100, lvl), "MONEY", font(22, 800, "mono"), TEAL + (a,), anchor="rm")
        grew = int(100 * (FLOOR - lvl) / 560)
        text(d, (JAR[2] + 100, lvl), "+%d%%" % grew, font(22, 800, "mono"), TEAL + (a,), anchor="lm")

    if 6.0 < t < 15.0:
        a = int(255 * min(seg(t, 6.0, 7.2), 1 - seg(t, 14.0, 15.0)))
        text(d, (W / 2, 150), "MORE MONEY", font(52, 800, "mono"), WHITE + (a,))
        text(d, (W / 2, 206), "same goods", font(24, 600, "mono"), DIM + (a,))

    if t > 16.0:
        a = int(255 * seg(t, 16.0, 17.4))
        text(d, (W / 2, 140), "SO EVERY COIN", font(50, 800, "mono"), WHITE + (a,))
        text(d, (W / 2, 196), "WEIGHS LESS", font(50, 800, "mono"), RED + (a,))
        if t > 20.0:
            p = seg(t, 20.0, 27.0)
            aa = int(255 * seg(t, 20.0, 21.2))
            text(d, (W / 2, H - 70), "price of one loaf  ×  %s" % "{:,}".format(int(1 + 799999999 * p)),
                 font(26, 700, "mono"), GOLD2 + (aa,))

    f = font(16, 600, "mono")
    text(d, (46, 44), "PLAIN WORDS", f, TEAL + (205,), anchor="lm")
    text(d, (W - 46, 44), "INFLATION", f, DIM + (190,), anchor="rm")

    out = L.finish(L.vignette(arr, 0.42), im)
    return L.grain(out.astype(np.float32), 3.5, int(t * 30)).clip(0, 255).astype(np.uint8)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "out/C.mp4"
    w = L.Writer(out)
    n = int(DUR * L.FPS)
    dt = 1.0 / L.FPS
    for i in range(n):
        w.add(frame(i / L.FPS, dt))
        if i % 90 == 0:
            print("C: %d/%d" % (i, n), flush=True)
    w.close()
    print("C готов:", out)


if __name__ == "__main__":
    main()
