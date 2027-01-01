#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП-объяснялка: движок рисования. Всё кодом (numpy + PIL), ни стока, ни нейросетей.

УСТРОЙСТВО. Кадр рисуется в двойном разрешении (3840x2160) и уменьшается до 1080p
с LANCZOS — так PIL-фигуры получают сглаживание, которого у ImageDraw нет. Фон
считается в numpy (градиент + свечение + перспективная сетка), контент — слоями
RGBA поверх, в конце — зерно, виньетка и лёгкая хроматика на ударах.

ЦВЕТ. Тёмно-синяя база, три акцента: электрик-циан (нейтральный факт),
золото (деньги и главное слово), алый (запрет, «не считается»), мята (рост).
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
S = 2                      # супер-сэмплинг
WS, HS = W * S, H * S
FPS = 30

INK = (8, 13, 28)
INK2 = (16, 26, 52)
CYAN = (45, 226, 255)
GOLD = (255, 197, 61)
RED = (255, 77, 109)
MINT = (61, 220, 151)
VIOLET = (154, 125, 255)
WHITE = (240, 246, 255)
GREY = (120, 136, 170)

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
_fc = {}


def font(size, weight=800, narrow=False):
    """Montserrat/Oswald (variable) с подстановкой веса; запасной — DejaVu."""
    key = (size, weight, narrow)
    if key in _fc:
        return _fc[key]
    cands = ([os.path.join(FONTS, "Oswald.ttf")] if narrow else []) + [
        os.path.join(FONTS, "Montserrat.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    f = None
    for p in cands:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, int(size * S))
                try:
                    f.set_variation_by_axes([float(weight)])
                except Exception:
                    pass
                break
            except Exception:
                continue
    if f is None:
        f = ImageFont.load_default()
    _fc[key] = f
    return f


# ─────────────────────────── плавности ───────────────────────────
def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def ease_out(t, p=3):
    return 1 - (1 - clamp(t)) ** p


def ease_in(t, p=3):
    return clamp(t) ** p


def ease_io(t):
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def ease_back(t, s=1.7):
    t = clamp(t)
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def spring(t, freq=3.0, damp=5.0):
    """0→1 с упругим перелётом; на t>=1 строго 1."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    return 1 - math.exp(-damp * t) * math.cos(freq * math.pi * t)


def seg(t, a, b):
    """локальная фаза 0..1 внутри окна [a,b]"""
    return clamp((t - a) / max(1e-6, b - a))


def pulse(t, period=1.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / period)


# ─────────────────────────── фон ───────────────────────────
_bg_cache = {}


def _gradient():
    if "g" in _bg_cache:
        return _bg_cache["g"]
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    top = np.array(INK2, dtype=np.float32)
    bot = np.array(INK, dtype=np.float32)
    g = bot[None, None, :] * y[..., None] + top[None, None, :] * (1 - y[..., None])
    r = np.sqrt((x - 0.5) ** 2 * 1.4 + (y - 0.42) ** 2)
    halo = np.clip(1 - r / 0.75, 0, 1) ** 2.2
    g = g + halo[..., None] * np.array([18, 34, 70], dtype=np.float32)
    _bg_cache["g"] = g
    return g


def _rays():
    """Статичные лучи перспективы — считаются один раз на процесс, а не на каждый кадр."""
    if "rays" in _bg_cache:
        return _bg_cache["rays"]
    hor = int(H * 0.62)
    gy = np.zeros((H, W), dtype=np.float32)
    for i in range(-11, 12):
        x0 = W // 2 + i * 26
        x1 = W // 2 + i * 300
        for yy in range(hor, H, 3):
            k = (yy - hor) / float(H - hor)
            xx = int(x0 + (x1 - x0) * k)
            if 1 < xx < W - 2:
                gy[yy:yy + 3, xx - 1:xx + 2] = 0.06 + 0.3 * k
    _bg_cache["rays"] = gy
    return gy


def background(t, tone=None, energy=1.0):
    """Живой фон: градиент + свечение + уезжающая перспективная сетка."""
    g = _gradient().copy()
    hor = int(H * 0.62)
    gy = _rays().copy()
    phase = (t * 0.22) % 1.0
    for i in range(14):
        k = (i + phase) / 14.0
        yy = hor + int((H - hor) * (k ** 2.4))
        if hor < yy < H - 1:
            w = 1 + int(2.6 * k)
            gy[yy:yy + w, :] = 0.10 + 0.55 * k
    g += (gy * energy)[..., None] * np.array([18, 52, 92], dtype=np.float32)
    if tone is not None:
        g += np.array(tone, dtype=np.float32) * 0.055
    return g


def finish(arr, img=None, t=0.0, shake=0.0, chroma=0.0, flash=0.0, grain=7.0):
    """Свести слой контента на фон, добавить зерно/виньетку/хроматику/вспышку."""
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    if img is not None:
        small = img.resize((W, H), Image.LANCZOS)
        base = Image.alpha_composite(base.convert("RGBA"), small).convert("RGB")
    if chroma > 0.01:
        a = np.asarray(base).astype(np.float32)
        d = max(1, int(chroma * 7))
        r = np.roll(a[:, :, 0], d, axis=1)
        b = np.roll(a[:, :, 2], -d, axis=1)
        a[:, :, 0] = r
        a[:, :, 2] = b
        base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    if shake > 0.01:
        dx = int(math.sin(t * 61.0) * 14 * shake)
        dy = int(math.cos(t * 47.0) * 11 * shake)
        base = base.transform((W, H), Image.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.BILINEAR)
    a = np.asarray(base).astype(np.float32)
    # виньетка
    if "v" not in _bg_cache:
        yy = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
        xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
        _bg_cache["v"] = np.clip(1.06 - 0.42 * (xx ** 2 + yy ** 2) ** 1.25, 0, 1.06)
    a *= _bg_cache["v"][..., None]
    if grain > 0:
        rng = np.random.default_rng(int(t * 1000) % 99991)
        a += rng.normal(0, grain, (H, W, 1)).astype(np.float32)
    if flash > 0.01:
        a += 255.0 * flash
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def layer():
    im = Image.new("RGBA", (WS, HS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def blur_glow(im, radius=26, strength=1.0):
    """Свечение: размытие считается на уменьшенной вчетверо копии и растягивается обратно.
    Прямой GaussianBlur по кадру 3840x2160 — самая дорогая операция рендера (секунды на кадр),
    а на глаз разницы нет: свечение и так мягкое."""
    q = 4
    small = im.resize((WS // q, HS // q), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(1, radius * S / q)))
    g = small.resize((WS, HS), Image.BILINEAR)
    if strength != 1.0:
        a = np.asarray(g).astype(np.float32)
        a[:, :, 3] *= strength
        g = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    return Image.alpha_composite(g, im)


# ─────────────────────────── текст ───────────────────────────
def tsize(d, txt, f):
    b = d.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1], b


def text(d, xy, txt, f, fill, anchor="mm", shadow=0, alpha=255, track=0):
    col = fill if len(fill) == 4 else fill + (int(alpha),)
    if shadow:
        d.text((xy[0] * S + shadow * S, xy[1] * S + shadow * S), txt, font=f, anchor=anchor,
               fill=(0, 0, 0, int(alpha * 0.55)))
    if track:
        # разрядка: рисуем по буквам
        wtot = sum(d.textlength(c, font=f) for c in txt) + track * S * (len(txt) - 1)
        x = xy[0] * S - wtot / 2 if anchor[0] == "m" else xy[0] * S
        for c in txt:
            d.text((x, xy[1] * S), c, font=f, anchor="l" + anchor[1], fill=col)
            x += d.textlength(c, font=f) + track * S
        return
    d.text((xy[0] * S, xy[1] * S), txt, font=f, anchor=anchor, fill=col)


def fit_font(d, txt, maxw, size, weight=800, narrow=False):
    f = font(size, weight, narrow)
    while d.textlength(txt, font=f) > maxw * S and size > 14:
        size -= 2
        f = font(size, weight, narrow)
    return f


def wrap(d, txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        probe = (cur + " " + w).strip()
        if d.textlength(probe, font=f) <= maxw * S or not cur:
            cur = probe
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def kinetic(d, cx, cy, words, t, size=74, weight=800, hl=(), gap=0.14, narrow=False):
    """Слова вылетают по очереди; подсвеченные — золотом с маркером."""
    f = font(size, weight, narrow)
    widths = [d.textlength(w + " ", font=f) for w in words]
    total = sum(widths)
    x = cx * S - total / 2
    for i, w in enumerate(words):
        p = spring(seg(t, i * gap, i * gap + 0.42))
        if p <= 0.001:
            x += widths[i]
            continue
        dy = (1 - p) * 70 * S
        al = int(255 * clamp(p * 1.4))
        col = GOLD if i in hl else WHITE
        if i in hl and p > 0.45:
            pad = 10 * S
            d.rounded_rectangle([x - pad * 0.3, cy * S - size * 0.62 * S, x + widths[i] - 6 * S, cy * S + size * 0.55 * S],
                                radius=8 * S, fill=(255, 197, 61, 36))
        d.text((x, cy * S + dy), w, font=f, anchor="ls", fill=col + (al,))
        x += widths[i]


def title_block(d, cy, head, sub=None, t=1.0, size=86, hl=(), color=WHITE):
    """Заголовок с линией-подчёркиванием, собирается слева направо."""
    f = font(size, 800)
    w = d.textlength(head, font=f)
    p = ease_out(seg(t, 0, 0.5), 3)
    d.text((W / 2 * S, cy * S), head, font=f, anchor="mm", fill=color + (int(255 * p),))
    lw = w * p
    d.rounded_rectangle([W / 2 * S - lw / 2, (cy + size * 0.62) * S, W / 2 * S + lw / 2, (cy + size * 0.62) * S + 5 * S],
                        radius=3 * S, fill=GOLD + (int(230 * p),))
    if sub:
        fs = font(34, 600)
        d.text((W / 2 * S, (cy + size * 0.62 + 46) * S), sub, font=fs, anchor="mm",
               fill=GREY + (int(255 * ease_out(seg(t, 0.25, 0.75))),))


def lower_third(d, t, txt, y=980, color=CYAN):
    """Нижняя плашка: въезжает слева, уезжает в конце."""
    p = ease_out(seg(t, 0, 0.45)) * (1 - ease_in(seg(t, 0.88, 1.0)))
    if p <= 0.01:
        return
    f = font(32, 700)
    w = d.textlength(txt, font=f) + 54 * S
    x0 = 120 * S - (1 - p) * 200 * S
    d.rounded_rectangle([x0, (y - 26) * S, x0 + w * p, (y + 26) * S], radius=26 * S, fill=(10, 18, 38, int(225 * p)))
    d.rounded_rectangle([x0, (y - 26) * S, x0 + 7 * S, (y + 26) * S], radius=4 * S, fill=color + (255,))
    if p > 0.55:
        d.text((x0 + 28 * S, y * S), txt, font=f, anchor="lm", fill=WHITE + (int(255 * seg(p, 0.55, 1)),))


# ─────────────────────────── фигуры ───────────────────────────
def rr(d, box, r, fill=None, outline=None, width=3):
    d.rounded_rectangle([box[0] * S, box[1] * S, box[2] * S, box[3] * S], radius=r * S,
                        fill=fill, outline=outline, width=int(width * S))


def circle(d, cx, cy, r, fill=None, outline=None, width=3):
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=fill, outline=outline, width=int(width * S))


def line(d, p0, p1, fill, width=4):
    d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S], fill=fill, width=int(width * S))


def poly(d, pts, fill=None, outline=None, width=3):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=outline, width=int(width * S))


def arrow(d, p0, p1, color, width=7, head=26, p=1.0):
    """Стрелка, растущая от p0 к p1 (p — доля)."""
    x0, y0 = p0
    x1 = x0 + (p1[0] - x0) * p
    y1 = y0 + (p1[1] - y0) * p
    line(d, (x0, y0), (x1, y1), color + (255,), width)
    if p > 0.08:
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            b = a + s * 2.5
            line(d, (x1, y1), (x1 + math.cos(b) * head, y1 + math.sin(b) * head), color + (255,), width)


def money(n):
    s = "%d" % int(round(n))
    out, c = "", 0
    for ch in reversed(s):
        out = ch + out
        c += 1
        if c % 3 == 0 and c < len(s):
            out = " " + out
    return out


def counter(d, cx, cy, value, size=150, color=GOLD, suffix="", prefix="", narrow=True, alpha=255):
    f = font(size, 800, narrow)
    txt = prefix + money(value) + suffix
    d.text((cx * S, cy * S), txt, font=f, anchor="mm", fill=color + (alpha,))
    return d.textlength(txt, font=f) / S


def coin(d, cx, cy, r=22, a=255, face="$"):
    circle(d, cx, cy, r, fill=(255, 197, 61, a))
    circle(d, cx, cy, r * 0.74, outline=(140, 96, 10, a), width=max(1, r * 0.08))
    f = font(int(r * 1.05), 800)
    d.text((cx * S, (cy + r * 0.04) * S), face, font=f, anchor="mm", fill=(120, 80, 6, a))


def human(d, x, y, h=170, color=WHITE, a=255, arm=0.0, step=0.0, head_r=None):
    """Силуэт человека из простых форм. y — уровень пола."""
    hr = head_r or h * 0.115
    col = color + (a,)
    circle(d, x, y - h + hr, hr, fill=col)
    poly(d, [(x - h * 0.105, y - h + hr * 2.1), (x + h * 0.105, y - h + hr * 2.1),
             (x + h * 0.085, y - h * 0.42), (x - h * 0.085, y - h * 0.42)], fill=col)
    sw = h * 0.045
    for s, ph in ((-1, step), (1, -step)):
        d.line([(x + s * h * 0.03) * S, (y - h * 0.44) * S,
                (x + s * h * 0.075 + ph * h * 0.12) * S, y * S], fill=col, width=int(sw * S))
    for s in (-1, 1):
        ax = x + s * h * 0.105
        d.line([ax * S, (y - h * 0.78) * S,
                (ax + s * h * 0.10) * S, (y - h * 0.46 + arm * h * 0.3) * S], fill=col, width=int(sw * 0.85 * S))


def house(d, x, y, w=220, color=(60, 86, 140), a=255, windows=True, lit=GOLD):
    hh = w * 0.62
    rr(d, (x - w / 2, y - hh, x + w / 2, y), 6, fill=color + (a,))
    poly(d, [(x - w / 2 - 14, y - hh), (x, y - hh - w * 0.33), (x + w / 2 + 14, y - hh)], fill=(84, 112, 174, a))
    if windows:
        for i in (-1, 1):
            for j in (0, 1):
                rr(d, (x + i * w * 0.22 - w * 0.08, y - hh * (0.78 - j * 0.38), x + i * w * 0.22 + w * 0.08,
                       y - hh * (0.56 - j * 0.38)), 3, fill=lit + (int(a * 0.9),))


def factory(d, x, y, w=260, color=(54, 78, 128), a=255):
    rr(d, (x - w / 2, y - w * 0.42, x + w / 2, y), 4, fill=color + (a,))
    for i in range(3):
        cx = x - w * 0.3 + i * w * 0.3
        rr(d, (cx - w * 0.055, y - w * 0.72, cx + w * 0.055, y - w * 0.42), 3, fill=(70, 98, 156, a))


def crane(d, x, y, h=320, a=255, color=(96, 124, 190)):
    line(d, (x, y), (x, y - h), color + (a,), 9)
    line(d, (x - h * 0.42, y - h * 0.92), (x + h * 0.2, y - h * 0.92), color + (a,), 8)
    line(d, (x - h * 0.3, y - h * 0.92), (x - h * 0.3, y - h * 0.62), (150, 170, 220, a), 3)
    rr(d, (x - h * 0.35, y - h * 0.62, x - h * 0.25, y - h * 0.54), 2, fill=GOLD + (a,))


def ticker(d, t, items, y=58, speed=150):
    """Бегущая строка вверху — создаёт «эфирность»."""
    f = font(26, 600)
    rr(d, (0, y - 26, W, y + 26), 0, fill=(6, 11, 24, 210))
    txt = "     •     ".join(items) + "     •     "
    wtxt = d.textlength(txt, font=f)
    off = (t * speed * S) % wtxt
    x = -off
    while x < W * S:
        d.text((x, y * S), txt, font=f, anchor="lm", fill=(150, 170, 205, 235))
        x += wtxt
    rr(d, (0, y + 26, W, y + 29), 0, fill=CYAN + (120,))


def badge(d, x, y, txt, color=RED, t=1.0):
    p = spring(t)
    if p < 0.02:
        return
    f = font(30, 800)
    w = d.textlength(txt, font=f) / S + 40
    rr(d, (x - w / 2, y - 24, x + w / 2, y + 24), 24, fill=color + (int(235 * clamp(p)),))
    d.text((x * S, y * S), txt, font=f, anchor="mm", fill=(10, 14, 26, 255))


def cross(d, cx, cy, r, color=RED, p=1.0, width=14):
    a = ease_out(seg(p, 0, 0.5))
    b = ease_out(seg(p, 0.3, 0.9))
    if a > 0:
        line(d, (cx - r, cy - r), (cx - r + 2 * r * a, cy - r + 2 * r * a), color + (255,), width)
    if b > 0:
        line(d, (cx + r, cy - r), (cx + r - 2 * r * b, cy - r + 2 * r * b), color + (255,), width)


def check(d, cx, cy, r, color=MINT, p=1.0, width=14):
    a = ease_out(seg(p, 0, 0.45))
    b = ease_out(seg(p, 0.35, 1.0))
    if a > 0:
        line(d, (cx - r * 0.9, cy), (cx - r * 0.9 + r * 0.75 * a, cy + r * 0.7 * a), color + (255,), width)
    if b > 0:
        line(d, (cx - r * 0.15, cy + r * 0.7), (cx - r * 0.15 + r * 1.2 * b, cy + r * 0.7 - r * 1.5 * b), color + (255,), width)


class Particles:
    """Дрейфующие точки/монеты — дёшево и сильно оживляет кадр."""

    def __init__(self, n=90, seed=7, kind="dust", spread=(0, W, 0, H)):
        rng = random.Random(seed)
        self.kind = kind
        self.p = [(rng.uniform(spread[0], spread[1]), rng.uniform(spread[2], spread[3]),
                   rng.uniform(1.6, 5.2), rng.uniform(0.15, 0.9), rng.uniform(0, 6.28)) for _ in range(n)]

    def draw(self, d, t, alpha=1.0, color=(130, 190, 255)):
        # обёртка для vvp/sloi.py (БРИФ-СЛОИ-CAPCUT.md): частицы — «под всем» → слой 01 fon.
        # Вне режима расслоения (обычный render.py) — ничего не меняет, sloi.forced() — пустой стек.
        import sloi
        with sloi.forced("fon"):
            for x, y, r, sp, ph in self.p:
                yy = (y - t * sp * 26) % (H + 80) - 40
                xx = x + math.sin(t * 0.6 + ph) * 22
                a = int(170 * alpha * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 1.7 + ph))))
                if self.kind == "dust":
                    circle(d, xx, yy, r, fill=color + (a,))
                else:
                    coin(d, xx, yy, r * 3.2, a)


# ═════════════════════ ТРАССИРОВКА НАДПИСЕЙ (его гейт «налезание») ═════════════════════
# Реестр bbox текста/плашек на кадр — для vvp/nalezanie.py. По умолчанию ВЫКЛЮЧЕНА (install_trace()
# никто не зовёт в обычном render.py/sound.py) — на рендер и скорость не влияет ни байтом.
# Ловит ВСЕ вызовы d.text()/d.rounded_rectangle() разом (через ImageDraw, не через каждый вызов в
# scenes.py по отдельности — их сотни) — поэтому не требует правок в scenes.py/realnoe.py.
TRACE = {"on": False, "scene": None, "items": []}


def trace_reset():
    TRACE["items"] = []


def install_trace():
    """Включить запись. Координаты в реестре — в логических 1080p (bbox ImageDraw делится на S),
    как у cx,cy,w,h в realnoe.okno() — окна и текст сразу сравнимы без пересчёта."""
    if TRACE["on"]:
        return
    TRACE["on"] = True
    orig_text = ImageDraw.ImageDraw.text
    orig_rr = ImageDraw.ImageDraw.rounded_rectangle

    def traced_text(self, xy, text, fill=None, font=None, anchor=None, *a, **kw):
        r = orig_text(self, xy, text, fill=fill, font=font, anchor=anchor, *a, **kw)
        try:
            if text and text.strip():
                al = fill[3] if (isinstance(fill, (tuple, list)) and len(fill) > 3) else 255
                if al / 255.0 >= 0.05:
                    bb = self.textbbox(xy, text, font=font, anchor=anchor)
                    TRACE["items"].append({"kind": "text", "scene": TRACE["scene"],
                                           "bbox": [c / S for c in bb], "text": text[:40],
                                           "alpha": al / 255.0})
        except Exception:
            pass
        return r

    def traced_rr(self, xy, radius=0, fill=None, outline=None, width=1, *a, **kw):
        r = orig_rr(self, xy, radius=radius, fill=fill, outline=outline, width=width, *a, **kw)
        try:
            al = 255
            for c in (fill, outline):
                if isinstance(c, (tuple, list)) and len(c) > 3:
                    al = c[3]
                    break
            if al / 255.0 >= 0.05:
                TRACE["items"].append({"kind": "plashka", "scene": TRACE["scene"],
                                       "bbox": [xy[0] / S, xy[1] / S, xy[2] / S, xy[3] / S],
                                       "alpha": al / 255.0})
        except Exception:
            pass
        return r

    ImageDraw.ImageDraw.text = traced_text
    ImageDraw.ImageDraw.rounded_rectangle = traced_rr
