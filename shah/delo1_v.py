#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД — Дело 1, КОНЦЕПЦИЯ В «МУЛЬТФИЛЬМ ФИГУР».
Плоский мультфильм с толстым контуром: фигуры-персонажи (пешка бежит, ладья кувыркается, ферзь в кулаке, судья-конь в парике
с молотком), пузыри реплик, звёзды удара, аркадный счётчик Эло. Всё numpy + PIL, 1920×1080, 30 к/с. Тайминг — по репликам."""
import argparse, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import core as C
from core import W, H, FPS, SS

OUT = (34, 26, 30); IVORY = (255, 247, 226); DARK = (52, 46, 60); YEL = (250, 212, 86); MINT = (118, 206, 188); CORAL = (236, 112, 98)
SKY = (142, 196, 236); LIGHT = (249, 226, 170); BROWN = (190, 126, 70); REDV = (226, 54, 48); GREENV = (56, 176, 104); WHITE = (255, 255, 255)
GLYPH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def ease(k): return C.smoother(C.clamp(k))
def bounce(k):
    k = C.clamp(k); return 1 - abs(math.cos(k * math.pi * 1.5)) * (1 - k) if k < 1 else 1.0

# ───────────────────────── фон
_bg = {}
def bg(color, seed=1):
    key = (color, seed)
    if key not in _bg:
        im = Image.new("RGB", (W, H), color); d = ImageDraw.Draw(im)
        dot = tuple(max(0, c - 18) for c in color)
        for y in range(0, H, 46):
            for x in range(0, W, 46):
                xx = x + (23 if (y // 46) % 2 else 0); d.ellipse([xx - 4, y - 4, xx + 4, y + 4], fill=dot)
        a = np.asarray(im, np.float32); yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2); a *= (1 - 0.22 * np.clip(r - 0.5, 0, 1))[:, :, None]
        _bg[key] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return _bg[key].copy()

def tile(w, h): return Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))

def paste(base, t, x, y, anchor="mb", rot=0.0, scale=1.0, squash=1.0):
    """вставить тайл: anchor mb — середина низа; rot — градусы; squash — сжатие по вертикали (растяжение по ширине)"""
    if scale != 1.0 or squash != 1.0:
        t = t.resize((max(1, int(t.width * scale * (2 - squash) ** 0.5)), max(1, int(t.height * scale * squash))), Image.LANCZOS)
    if rot: t = t.rotate(rot, resample=Image.BICUBIC, expand=True)
    if anchor == "mb": px, py = int(x - t.width / 2), int(y - t.height)
    elif anchor == "mm": px, py = int(x - t.width / 2), int(y - t.height / 2)
    else: px, py = int(x), int(y)
    base.alpha_composite(t, (px, py)) if base.mode == "RGBA" else base.paste(t, (px, py), t)

# ───────────────────────── персонажи (тайлы, низ по центру)
def eyes(d, cx, cy, s, look=(0, 0), wide=1.0, dizzy=False, closed=False, brow=0.0):
    r = 0.11 * s * wide
    for sx in (-1, 1):
        ex = cx + sx * 0.14 * s; ey = cy
        if closed:
            d.line([ex - r, ey, ex + r, ey], fill=OUT, width=int(0.035 * s) + 2); continue
        d.ellipse([ex - r, ey - r * 1.15, ex + r, ey + r * 1.15], fill=WHITE, outline=OUT, width=int(0.03 * s) + 2)
        if dizzy:
            d.line([ex - r * 0.6, ey - r * 0.6, ex + r * 0.6, ey + r * 0.6], fill=OUT, width=int(0.03 * s) + 2); d.line([ex + r * 0.6, ey - r * 0.6, ex - r * 0.6, ey + r * 0.6], fill=OUT, width=int(0.03 * s) + 2)
        else:
            pr = r * 0.48; px = ex + look[0] * r * 0.45; py = ey + look[1] * r * 0.5
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=OUT); d.ellipse([px - pr * 0.35 + pr * 0.3, py - pr * 0.55, px + pr * 0.35 + pr * 0.3, py - pr * 0.1], fill=WHITE)
        if brow:
            by = ey - r * 1.7; d.line([ex - r, by + sx * brow * r * 0.6, ex + r, by - sx * brow * r * 0.6], fill=OUT, width=int(0.04 * s) + 2)

def mouth(d, cx, cy, s, kind="smile"):
    w = int(0.04 * s) + 2
    if kind == "smile": d.arc([cx - 0.12 * s, cy - 0.08 * s, cx + 0.12 * s, cy + 0.08 * s], 15, 165, fill=OUT, width=w)
    elif kind == "o": d.ellipse([cx - 0.07 * s, cy - 0.08 * s, cx + 0.07 * s, cy + 0.08 * s], fill=OUT)
    elif kind == "shout": d.ellipse([cx - 0.13 * s, cy - 0.12 * s, cx + 0.13 * s, cy + 0.14 * s], fill=OUT); d.ellipse([cx - 0.08 * s, cy + 0.02 * s, cx + 0.08 * s, cy + 0.12 * s], fill=(230, 90, 90))
    elif kind == "sad": d.arc([cx - 0.12 * s, cy, cx + 0.12 * s, cy + 0.16 * s], 195, 345, fill=OUT, width=w)
    elif kind == "flat": d.line([cx - 0.1 * s, cy, cx + 0.1 * s, cy], fill=OUT, width=w)

def pawn(s=300, color=IVORY, look=(0, 0), m="smile", legs=0.0, sweat=False, brow=0.0, wide=1.0):
    """пешка: s — высота"""
    t = tile(s * 1.1, s * 1.1); d = ImageDraw.Draw(t); cx = s * 0.55; ow = int(0.05 * s) + 3; base = s * 1.02
    if legs:
        for i, sx in enumerate((-1, 1)):
            ph = math.sin(legs * math.pi * 2 + i * math.pi); lx = cx + sx * 0.14 * s; ly = base - 0.02 * s - max(0, ph) * 0.08 * s
            d.rounded_rectangle([lx - 0.07 * s, ly - 0.1 * s, lx + 0.07 * s + ph * 0.04 * s, ly], radius=int(0.05 * s), fill=color, outline=OUT, width=ow)
        base -= 0.08 * s
    d.ellipse([cx - 0.36 * s, base - 0.2 * s, cx + 0.36 * s, base], fill=color, outline=OUT, width=ow)
    d.polygon([(cx - 0.2 * s, base - 0.12 * s), (cx + 0.2 * s, base - 0.12 * s), (cx + 0.13 * s, base - 0.58 * s), (cx - 0.13 * s, base - 0.58 * s)], fill=color, outline=OUT, width=ow)
    d.ellipse([cx - 0.22 * s, base - 0.66 * s, cx + 0.22 * s, base - 0.5 * s], fill=color, outline=OUT, width=ow)
    d.ellipse([cx - 0.2 * s, base - 0.98 * s, cx + 0.2 * s, base - 0.58 * s], fill=color, outline=OUT, width=ow)
    hy = base - 0.78 * s; eyes(d, cx, hy - 0.02 * s, s * 0.9, look, wide, brow=brow); mouth(d, cx, hy + 0.1 * s, s * 0.8, m)
    if sweat:
        d.polygon([(cx + 0.26 * s, hy - 0.16 * s), (cx + 0.32 * s, hy - 0.02 * s), (cx + 0.2 * s, hy - 0.02 * s)], fill=SKY, outline=OUT, width=max(2, ow // 2))
        d.ellipse([cx + 0.2 * s, hy - 0.06 * s, cx + 0.32 * s, hy + 0.04 * s], fill=SKY, outline=OUT, width=max(2, ow // 2))
    return t

def rook(s=300, color=IVORY, look=(0, 0), m="smile", dizzy=False, wide=1.0):
    t = tile(s * 1.1, s * 1.1); d = ImageDraw.Draw(t); cx = s * 0.55; ow = int(0.05 * s) + 3; base = s * 1.02
    d.ellipse([cx - 0.36 * s, base - 0.18 * s, cx + 0.36 * s, base], fill=color, outline=OUT, width=ow)
    d.rounded_rectangle([cx - 0.24 * s, base - 0.8 * s, cx + 0.24 * s, base - 0.1 * s], radius=int(0.04 * s), fill=color, outline=OUT, width=ow)
    d.rectangle([cx - 0.3 * s, base - 0.98 * s, cx + 0.3 * s, base - 0.78 * s], fill=color, outline=OUT, width=ow)
    for i in range(2):
        x = cx - 0.3 * s + 0.18 * s + i * 0.24 * s; d.rectangle([x, base - 1.0 * s, x + 0.08 * s, base - 0.88 * s], fill=(0, 0, 0, 0))
    d.rectangle([cx - 0.3 * s, base - 0.98 * s, cx + 0.3 * s, base - 0.78 * s], outline=OUT, width=ow)
    hy = base - 0.5 * s; eyes(d, cx, hy, s * 0.9, look, wide, dizzy); mouth(d, cx, hy + 0.14 * s, s * 0.8, m)
    return t

def queen(s=300, color=DARK, look=(0, 0), m="smile"):
    t = tile(s * 1.1, s * 1.15); d = ImageDraw.Draw(t); cx = s * 0.55; ow = int(0.05 * s) + 3; base = s * 1.1
    d.ellipse([cx - 0.36 * s, base - 0.18 * s, cx + 0.36 * s, base], fill=color, outline=OUT, width=ow)
    d.polygon([(cx - 0.22 * s, base - 0.12 * s), (cx + 0.22 * s, base - 0.12 * s), (cx + 0.14 * s, base - 0.62 * s), (cx - 0.14 * s, base - 0.62 * s)], fill=color, outline=OUT, width=ow)
    d.ellipse([cx - 0.24 * s, base - 1.0 * s, cx + 0.24 * s, base - 0.56 * s], fill=color, outline=OUT, width=ow)
    pts = [(cx - 0.26 * s, base - 0.86 * s)]
    for i in range(5): pts += [(cx - 0.26 * s + i * 0.13 * s, base - 0.86 * s), (cx - 0.195 * s + i * 0.13 * s, base - 1.08 * s)]
    pts += [(cx + 0.26 * s, base - 0.86 * s), (cx + 0.26 * s, base - 0.98 * s), (cx - 0.26 * s, base - 0.98 * s)]
    d.polygon(pts, fill=YEL, outline=OUT, width=max(2, ow - 1))
    hy = base - 0.78 * s; eyes(d, cx, hy, s * 0.9, look); mouth(d, cx, hy + 0.12 * s, s * 0.8, m)
    return t

def king(s=300, color=IVORY, look=(0, 0), m="smile"):
    t = tile(s * 1.1, s * 1.2); d = ImageDraw.Draw(t); cx = s * 0.55; ow = int(0.05 * s) + 3; base = s * 1.15
    d.ellipse([cx - 0.36 * s, base - 0.18 * s, cx + 0.36 * s, base], fill=color, outline=OUT, width=ow)
    d.polygon([(cx - 0.22 * s, base - 0.12 * s), (cx + 0.22 * s, base - 0.12 * s), (cx + 0.14 * s, base - 0.62 * s), (cx - 0.14 * s, base - 0.62 * s)], fill=color, outline=OUT, width=ow)
    d.ellipse([cx - 0.24 * s, base - 1.0 * s, cx + 0.24 * s, base - 0.56 * s], fill=color, outline=OUT, width=ow)
    d.rectangle([cx - 0.04 * s, base - 1.16 * s, cx + 0.04 * s, base - 0.96 * s], fill=YEL, outline=OUT, width=2); d.rectangle([cx - 0.11 * s, base - 1.1 * s, cx + 0.11 * s, base - 1.03 * s], fill=YEL, outline=OUT, width=2)
    hy = base - 0.78 * s; eyes(d, cx, hy, s * 0.9, look); mouth(d, cx, hy + 0.12 * s, s * 0.8, m)
    return t

def judge(s=520, look=(0, 0), m="flat", brow=0.0, gavel=0.0, wide=1.0):
    """судья-конь: голова коня в белом парике с буклями, воротник-жабо, молоток (gavel 0…1 — замах→удар)"""
    t = tile(s * 1.5, s * 1.25); d = ImageDraw.Draw(t); cx = s * 0.7; ow = int(0.05 * s) + 3; base = s * 1.2
    # мантия
    d.polygon([(cx - 0.55 * s, base), (cx + 0.55 * s, base), (cx + 0.3 * s, base - 0.42 * s), (cx - 0.3 * s, base - 0.42 * s)], fill=(60, 48, 70), outline=OUT, width=ow)
    # голова коня (силуэт)
    P = [(0.0, -0.42), (0.22, -0.55), (0.34, -0.9), (0.28, -1.0), (0.1, -0.96), (0.0, -1.04), (-0.1, -0.96), (-0.34, -0.74), (-0.5, -0.66), (-0.56, -0.56), (-0.46, -0.48), (-0.36, -0.5), (-0.3, -0.42)]
    d.polygon([(cx + x * s, base + y * s) for x, y in P], fill=IVORY, outline=OUT, width=ow)
    # жабо
    d.polygon([(cx - 0.16 * s, base - 0.42 * s), (cx + 0.16 * s, base - 0.42 * s), (cx + 0.08 * s, base - 0.18 * s), (cx - 0.08 * s, base - 0.18 * s)], fill=WHITE, outline=OUT, width=max(2, ow - 1))
    d.line([cx - 0.08 * s, base - 0.3 * s, cx + 0.08 * s, base - 0.3 * s], fill=OUT, width=max(2, ow - 1))
    # парик: букли
    for i in range(5):
        for sx in (-1, 1):
            x = cx + sx * (0.2 + 0.06 * i) * s; y = base - (0.98 - i * 0.11) * s
            if sx == 1 and i < 2: continue
            d.ellipse([x - 0.09 * s, y - 0.09 * s, x + 0.09 * s, y + 0.09 * s], fill=WHITE, outline=OUT, width=max(2, ow - 1))
    d.ellipse([cx - 0.3 * s, base - 1.14 * s, cx + 0.2 * s, base - 0.9 * s], fill=WHITE, outline=OUT, width=max(2, ow - 1))
    # глаз (один, профиль-три-четверти) и ноздря, рот
    eyes(d, cx - 0.02 * s, base - 0.78 * s, s * 0.8, look, wide, brow=brow)
    d.ellipse([cx + 0.22 * s, base - 0.66 * s, cx + 0.28 * s, base - 0.6 * s], fill=OUT); mouth(d, cx + 0.14 * s, base - 0.52 * s, s * 0.6, m)
    # молоток: замах вверх, удар вниз (gavel 0 — поднят, 1 — ударил)
    ang = -70 + 95 * ease(gavel); gx, gy = cx + 0.62 * s, base - 0.5 * s; L = 0.5 * s
    hx, hy = gx + L * math.cos(math.radians(ang)), gy - L * math.sin(math.radians(ang))
    d.line([gx, gy, hx, hy], fill=BROWN, width=int(0.07 * s)); d.line([gx, gy, hx, hy], fill=OUT, width=int(0.07 * s) + 4)
    d.line([gx, gy, hx, hy], fill=BROWN, width=int(0.07 * s) - 2)
    hw, hh = 0.26 * s, 0.14 * s; ca, sa = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
    pts = [(hx + ca * hw / 2 - sa * hh / 2, hy - sa * hw / 2 - ca * hh / 2), (hx - ca * hw / 2 - sa * hh / 2, hy + sa * hw / 2 - ca * hh / 2), (hx - ca * hw / 2 + sa * hh / 2, hy + sa * hw / 2 + ca * hh / 2), (hx + ca * hw / 2 + sa * hh / 2, hy - sa * hw / 2 + ca * hh / 2)]
    d.polygon(pts, fill=BROWN, outline=OUT, width=ow)
    return t

def fist(s=360, color=DARK, hold=True):
    """кулак соперника; из кулака торчит корона ферзя"""
    t = tile(s * 1.2, s * 1.2); d = ImageDraw.Draw(t); cx = s * 0.6; ow = int(0.05 * s) + 3; base = s * 1.1
    if hold:
        q = queen(int(s * 0.7), DARK, (0, 1), "o"); t.alpha_composite(q, (int(cx - q.width / 2), int(base - 0.62 * s - q.height)))
    d.rounded_rectangle([cx - 0.42 * s, base - 0.7 * s, cx + 0.42 * s, base - 0.05 * s], radius=int(0.16 * s), fill=color, outline=OUT, width=ow)
    for i in range(4):
        x = cx - 0.33 * s + i * 0.22 * s; d.ellipse([x - 0.1 * s, base - 0.78 * s, x + 0.1 * s, base - 0.58 * s], fill=color, outline=OUT, width=ow)
    d.rounded_rectangle([cx - 0.44 * s, base - 0.52 * s, cx - 0.12 * s, base - 0.3 * s], radius=int(0.1 * s), fill=color, outline=OUT, width=ow)
    return t

def clock(s=420, left="0:31", right="0:06", pressed=0.0, shake=0.0):
    w, h = s * 1.5, s * 0.72; t = tile(w + 40, h + 60); d = ImageDraw.Draw(t); ow = int(0.03 * s) + 3; x0, y0 = 20, 50
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=int(0.08 * s), fill=(246, 236, 210), outline=OUT, width=ow)
    for i, (txt, col) in enumerate(((left, (60, 60, 70)), (right, REDV))):
        xx = x0 + w * (0.07 + 0.49 * i); d.rounded_rectangle([xx, y0 + h * 0.2, xx + w * 0.37, y0 + h * 0.8], radius=int(0.04 * s), fill=(40, 38, 46), outline=OUT, width=ow)
        d.text((xx + w * 0.185, y0 + h * 0.5), txt, font=C.font("head", int(h * 0.42)), fill=col if i else (230, 230, 230), anchor="mm")
    for i in range(2):
        bx = x0 + w * (0.26 + 0.48 * i); by = y0 - 30 + (22 * pressed if i == 1 else 0)
        d.rounded_rectangle([bx - 0.12 * s, by, bx + 0.12 * s, y0 + 6], radius=10, fill=(90, 84, 100), outline=OUT, width=ow)
    return t

def bubble(text, px=72, w=None, tail="l", fill=WHITE):
    """пузырь реплики с хвостиком; текст жирный"""
    f = C.font("head", px); d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = int(d0.textlength(text, font=f)); bw = (w or tw + 90); bh = int(px * 1.7)
    t = tile(bw + 20, bh + 70); d = ImageDraw.Draw(t)
    d.rounded_rectangle([10, 10, 10 + bw, 10 + bh], radius=int(px * 0.5), fill=fill, outline=OUT, width=7)
    tx = 10 + bw * (0.25 if tail == "l" else 0.75); d.polygon([(tx - 30, 10 + bh - 4), (tx + 30, 10 + bh - 4), (tx + (-10 if tail == "l" else 10), 10 + bh + 56)], fill=fill, outline=OUT, width=7)
    d.rectangle([tx - 25, 10 + bh - 10, tx + 25, 10 + bh + 2], fill=fill)
    d.text((10 + bw / 2, 10 + bh / 2), text, font=f, fill=OUT, anchor="mm")
    return t

def burst(r=300, color=YEL, n=14, k=1.0):
    t = tile(r * 2.2, r * 2.2); d = ImageDraw.Draw(t); cx = cy = r * 1.1; pts = []
    for i in range(n * 2):
        a = i / (n * 2) * 2 * math.pi; rr = r * (1.0 if i % 2 == 0 else 0.68) * C.out_back(C.clamp(k)); pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color, outline=OUT, width=9); return t

def impact_lines(cx, cy, k, n=10, r1=90, r2=260, color=OUT):
    im = C.layer(); d = ImageDraw.Draw(im)
    for i in range(n):
        a = i / n * 2 * math.pi + 0.3; e = C.clamp(k); ra = r1 + (r2 - r1) * e * 0.4; rb = r1 + (r2 - r1) * e
        d.line([(cx + ra * math.cos(a)) * SS, (cy + ra * math.sin(a)) * SS, (cx + rb * math.cos(a)) * SS, (cy + rb * math.sin(a)) * SS], fill=color + (int(255 * (1 - e * 0.7)),), width=int(10 * SS * (1 - e * 0.5)) + 2)
    return C.done(im)

def big_text(text, px=150, cx=W / 2, cy=H / 2, color=OUT, k=1.0, stroke=WHITE, kind="head", rot=0.0):
    lines, px2 = C.fit_lines([text], kind, px, int(cx), "ms"); f = C.font(kind, int(px2 * SS * (0.7 + 0.3 * C.out_back(C.clamp(k)))))
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = int(d0.textlength(lines[0], font=f)) + 60 * SS; th = int(px2 * 1.6 * SS)
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(t); d.text((tw / 2, th / 2), lines[0], font=f, fill=color + (255,), anchor="mm", stroke_width=int(px2 * 0.08 * SS), stroke_fill=stroke + (255,))
    if rot: t = t.rotate(rot, resample=Image.BICUBIC, expand=True)
    lay = C.layer(); lay.alpha_composite(t, (int(cx * SS - t.width / 2), int(cy * SS - t.height / 2))); return C.alpha(C.done(lay), min(1, k * 4))

def board(cols=8, rows=8, sq=120, pieces=None, hl=(), ox=None, oy=None, mark=None):
    """плоская доска толстым контуром: pieces {sq: tile} (тайлы персонажей, низ по центру клетки)"""
    bw, bh = cols * sq, rows * sq; t = tile(bw + 60, bh + 60 + sq); d = ImageDraw.Draw(t); x0, y0 = 30, 30 + sq
    for r in range(rows):
        for c in range(cols):
            col = LIGHT if (r + c) % 2 == 0 else BROWN; x, y = x0 + c * sq, y0 + r * sq; d.rectangle([x, y, x + sq, y + sq], fill=col)
    for s_ in hl:
        c = "abcdefgh".index(s_[0]); r = 8 - int(s_[1]); x, y = x0 + c * sq, y0 + r * sq; d.rectangle([x + 6, y + 6, x + sq - 6, y + sq - 6], outline=REDV, width=10)
    d.rectangle([x0 - 8, y0 - 8, x0 + bw + 8, y0 + bh + 8], outline=OUT, width=12)
    if pieces:
        for s_, (pt, sc) in sorted(pieces.items(), key=lambda kv: -int(kv[0][1])):
            c = "abcdefgh".index(s_[0]); r = 8 - int(s_[1]); paste(t, pt, x0 + c * sq + sq / 2, y0 + r * sq + sq * 0.92, "mb", scale=sc)
    return t

def board_xy(sq, c, r, cols=8, rows=8):
    """координаты центра клетки на тайле board() (x0=30, y0=30+sq)"""
    return 30 + c * sq + sq / 2, 30 + sq + r * sq + sq * 0.92

# ───────────────────────── HUD
def elo_hud(value, pop=0.0):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = (W - 96 - 360) * SS, 54 * SS
    d.rounded_rectangle([x0, y0, x0 + 360 * SS, y0 + 100 * SS], radius=22 * SS, fill=DARK + (245,), outline=OUT + (255,), width=5 * SS)
    d.text((x0 + 22 * SS, y0 + 16 * SS), "ЭЛО ЗНАНИЙ", font=C.font("head_r", 24 * SS), fill=YEL + (255,))
    d.text((x0 + 336 * SS, y0 + 88 * SS), "%04d" % value, font=C.font("head", 54 * SS), fill=WHITE + (255,), anchor="rs")
    if pop > 0:
        e = C.out_back(min(1.0, pop)); a = int(255 * (1 - max(0.0, pop - 0.7) / 0.3))
        d.text((x0 + 180 * SS, y0 - (6 + 60 * e) * SS), "+100", font=C.font("head", int(64 * SS * (0.6 + 0.4 * e))), fill=GREENV + (max(0, a),), anchor="ms", stroke_width=4 * SS, stroke_fill=OUT + (max(0, a),))
    return C.done(im)

def tab_hud(text="ДЕЛО 1 / 8"):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = 96 * SS, 54 * SS
    d.rounded_rectangle([x0, y0, x0 + 270 * SS, y0 + 70 * SS], radius=20 * SS, fill=YEL + (250,), outline=OUT + (255,), width=5 * SS)
    d.text((x0 + 135 * SS, y0 + 36 * SS), text, font=C.font("head", 34 * SS), fill=OUT + (255,), anchor="mm"); return C.done(im)

def timer_ring(k, cx=W * 0.5, cy=H * 0.6, r=130):
    im = C.layer(); d = ImageDraw.Draw(im); kk = C.clamp(k)
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=WHITE + (255,), outline=OUT + (255,), width=10 * SS)
    d.pieslice([(cx - r + 18) * SS, (cy - r + 18) * SS, (cx + r - 18) * SS, (cy + r - 18) * SS], -90, -90 + 360 * (1 - kk), fill=CORAL + (255,))
    d.ellipse([(cx - r * 0.55) * SS, (cy - r * 0.55) * SS, (cx + r * 0.55) * SS, (cy + r * 0.55) * SS], fill=WHITE + (255,), outline=OUT + (255,), width=6 * SS)
    n = max(1, int(math.ceil(3 * (1 - kk) - 1e-6))); d.text((cx * SS, (cy + 4) * SS), str(n), font=C.font("head", 110 * SS), fill=OUT + (255,), anchor="mm"); return C.done(im)

def buttons(k_mark=0.0, mark=None, y=H * 0.82):
    im = C.layer(); d = ImageDraw.Draw(im)
    for txt, dx, col in (("ЗАКОННО", -520, GREENV), ("НЕЗАКОННО", 40, REDV)):
        x = (W / 2 + dx) * SS; press = 6 * SS if (mark == txt and k_mark > 0) else 0
        d.rounded_rectangle([x, (y + 14) * SS, x + 480 * SS, (y + 104) * SS], radius=30 * SS, fill=OUT + (255,))
        d.rounded_rectangle([x, y * SS + press, x + 480 * SS, (y + 90) * SS + press], radius=30 * SS, fill=col + (255,), outline=OUT + (255,), width=6 * SS)
        d.text((x + 240 * SS, (y + 45) * SS + press), txt, font=C.font("head", 50 * SS), fill=WHITE + (255,), anchor="mm")
        if mark == txt and k_mark > 0: d.rounded_rectangle([x - 10 * SS, (y - 10) * SS, x + 490 * SS, (y + 100) * SS], radius=34 * SS, outline=YEL + (255,), width=int(8 * SS * C.clamp(k_mark)))
    return C.done(im)

# ───────────────────────── планы
def shake(t, amp=10): return (amp * math.sin(t * 61), amp * math.cos(t * 47))

def S_open(tl, dur, ta):
    """доска сверху, пешка на d2 потеет, часы трясутся"""
    im = bg(MINT, 1).convert("RGBA"); sq = 92; pcs = {"d2": (pawn(220, IVORY, (0, 1), "o", 0, True, 0.4), 0.5), "e1": (king(220, IVORY, (-1, 0), "flat"), 0.5), "e8": (king(220, DARK, (0, 1), "smile"), 0.5), "a8": (rook(220, DARK), 0.5), "c6": (pawn(220, DARK, (1, 0)), 0.5)}
    b = board(8, 8, sq, pcs, ["d1"]); paste(im, b, W * 0.33, H * 0.5 + 40 - (1 - ease(tl / 0.5)) * 60, "mm")
    sx, sy = shake(ta, 6 * (1 if tl > 0.3 else 0)); paste(im, clock(300, "0:31", "0:06"), W * 0.78 + sx, H * 0.58 + sy, "mm")
    im.alpha_composite(big_text("МОНРЕАЛЬ · 2017", 64, W * 0.78, H * 0.22, OUT, min(1, tl / 0.5), WHITE)); return im

def S_clock_close(tl, dur, ta, seq=("0:06", "0:05", "0:04"), press_at=None, text=None):
    im = bg(CORAL, 2).convert("RGBA"); i = min(len(seq) - 1, int(tl / max(0.35, dur / len(seq)))); pr = 1.0 if (press_at is not None and tl > press_at) else 0.0
    sx, sy = shake(ta, 8); paste(im, clock(520, "0:31", seq[i], pr), W * 0.5 + sx, H * 0.56 + sy, "mm", scale=1 + 0.05 * math.sin(tl * 12))
    if pr and tl - press_at < 0.5: im.alpha_composite(impact_lines(W * 0.5 + 290, H * 0.2, (tl - press_at) / 0.5)); paste(im, burst(150, YEL, 10, (tl - press_at) / 0.3), W * 0.5 + 290, H * 0.2, "mm"); im.alpha_composite(big_text("ХЛОП!", 80, W * 0.5 + 290, H * 0.2, OUT, 1, WHITE, rot=-8))
    if text: im.alpha_composite(big_text(text, 70, W * 0.5, H * 0.16, WHITE, min(1, tl / 0.5), OUT))
    return im

def S_run(tl, dur, ta):
    """пешка бежит по вертикали d: d2 → d1 с прыжками по клеткам"""
    im = bg(MINT, 1).convert("RGBA"); sq = 150; k = ease(tl / max(0.1, dur * 0.8)); legs = ta * 6
    b = board(3, 3, sq); bx, by = W * 0.5, H * 0.55; paste(im, b, bx, by, "mm")
    x0 = bx - b.width / 2 + 30 + 1 * sq + sq / 2; ystart = by - b.height / 2 + 30 + sq + 2 * sq + sq * 0.92; yend = ystart - 2 * sq
    y = ystart + (yend - ystart) * k - abs(math.sin(k * math.pi * 2)) * 60; sqz = 1 - 0.15 * abs(math.sin(k * math.pi * 2 + 1))
    paste(im, pawn(330, IVORY, (0, -1), "o", legs if k < 1 else 0, True, 0.3), x0, y, "mb", squash=sqz)
    for i in range(3):
        pk = C.clamp((tl - 0.2 - i * 0.25) / 0.6)
        if 0 < pk < 1: r = 24 * (1 - pk) + 6; d = ImageDraw.Draw(im); px, py = x0 - 60 - i * 40, ystart - 10 - pk * 40; d.ellipse([px - r, py - r, px + r, py + r], fill=WHITE, outline=OUT, width=4)
    im.alpha_composite(big_text("ПОСЛЕДНЯЯ ЛИНИЯ", 70, W * 0.5, H * 0.12, OUT, min(1, tl / 0.5), WHITE)); return im

def S_box(tl, dur, ta, text="ФЕРЗЯ НЕТ"):
    im = bg(YEL, 3).convert("RGBA"); d = ImageDraw.Draw(im); x0, y0, w, h = W * 0.5 - 520, H * 0.3, 1040, 420
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=30, fill=(150, 98, 60), outline=OUT, width=12); d.rounded_rectangle([x0 + 24, y0 + 24, x0 + w - 24, y0 + h - 24], radius=20, fill=(112, 70, 42))
    cw = (w - 80) / 6; kinds = [("k", king), ("q", None), ("r", rook), ("r", rook), ("p", pawn), ("p", pawn)]
    for i, (nm, fn) in enumerate(kinds):
        cx = x0 + 40 + i * cw + cw / 2; d.rounded_rectangle([cx - cw / 2 + 12, y0 + 60, cx + cw / 2 - 12, y0 + h - 60], radius=16, fill=(70, 44, 26))
        if fn: paste(im, fn(200, DARK, (0, 0), "flat"), cx, y0 + h - 80, "mb")
        else:
            e = C.clamp((tl - 0.4) / 0.4); d.line([cx - 60 * e, y0 + 120, cx + 60 * e, y0 + 300], fill=REDV, width=16); d.line([cx + 60 * e, y0 + 120, cx - 60 * e, y0 + 300], fill=REDV, width=16)
            if tl > 0.8: im.alpha_composite(big_text("?", 180, cx, y0 - 110, REDV, (tl - 0.8) / 0.4, WHITE))
    paste(im, pawn(300, IVORY, (0.6, 0.8), "o", 0, True, 0.3), W * 0.12, H * 0.9, "mb")
    im.alpha_composite(big_text(text, 90, W * 0.5, H * 0.86, OUT, min(1, (tl - 0.5) / 0.5), WHITE)); return im

def S_fist(tl, dur, ta, text="ФЕРЗЬ — В КУЛАКЕ СОПЕРНИКА"):
    im = bg(CORAL, 4).convert("RGBA"); e = C.out_back(min(1, tl / 0.5))
    paste(im, fist(560, DARK), W * 0.62, H * 0.55 + (1 - e) * 300, "mm"); paste(im, pawn(300, IVORY, (1, -0.4), "o", 0, True, 0.4), W * 0.2, H * 0.9, "mb")
    im.alpha_composite(big_text(text, 72, W * 0.5, H * 0.14, WHITE, min(1, (tl - 0.3) / 0.5), OUT)); return im

def S_flip(tl, dur, ta):
    """ладья взлетает, кувыркается и приземляется вверх ногами на d1"""
    im = bg(MINT, 1).convert("RGBA"); sq = 150; b = board(3, 3, sq); bx, by = W * 0.5, H * 0.55; paste(im, b, bx, by, "mm")
    cx = bx - b.width / 2 + 30 + sq + sq / 2; ground = by - b.height / 2 + 30 + sq + sq * 0.92
    k = C.clamp(tl / 1.0); rot = 180 * ease(k); lift = math.sin(k * math.pi) * 320
    paste(im, rook(330, IVORY, (0, 0), "o" if k < 1 else "shout", dizzy=k >= 1), cx, ground - lift + (0 if k < 1 else 0), "mb" if k < 1 else "mb", rot=rot if k < 1 else 180)
    if k >= 1:
        kk = C.clamp((tl - 1.0) / 0.4); im.alpha_composite(impact_lines(cx, ground - 150, kk)); paste(im, bubble("ФЕРЗЬ!", 120, None, "l"), cx + 300, ground - 330, "mb", scale=0.8 + 0.2 * C.out_back(kk))
    im.alpha_composite(big_text("СНЯТАЯ ЛАДЬЯ — ВВЕРХ НОГАМИ", 62, W * 0.5, H * 0.1, OUT, min(1, tl / 0.5), WHITE)); return im

def S_shout(tl, dur, ta):
    im = bg(YEL, 5).convert("RGBA"); sx, sy = shake(ta, 14); paste(im, burst(520, WHITE, 16, min(1, tl / 0.3)), W * 0.5 + sx, H * 0.5 + sy, "mm")
    im.alpha_composite(big_text("«ФЕРЗЬ!»", 260, W * 0.5 + sx, H * 0.48 + sy, REDV, min(1, tl / 0.3), OUT, rot=-6)); paste(im, rook(260, IVORY, (0, 0), "shout", True), W * 0.5, H * 0.98, "mb", rot=180); return im

def S_arbiter(tl, dur, ta):
    im = bg(SKY, 6).convert("RGBA"); e = C.out_back(min(1, tl / 0.4))
    paste(im, pawn(420, DARK, (-1, -0.6), "shout", 0, False, -0.4), W * 0.68, H * 0.95, "mb"); d = ImageDraw.Draw(im)
    ax, ay = W * 0.68 - 120, H * 0.95 - 330; d.line([ax, ay, ax - 90 * e, ay - 170 * e], fill=DARK, width=36); d.line([ax, ay, ax - 90 * e, ay - 170 * e], fill=OUT, width=44); d.line([ax, ay, ax - 90 * e, ay - 170 * e], fill=DARK, width=30)
    d.ellipse([ax - 90 * e - 36, ay - 170 * e - 36, ax - 90 * e + 36, ay - 170 * e + 36], fill=DARK, outline=OUT, width=7)
    paste(im, bubble("АРБИТР!", 110, None, "r"), W * 0.4, H * 0.42, "mb", scale=e); paste(im, rook(260, IVORY, (1, 0), "flat", True), W * 0.2, H * 0.95, "mb", rot=180); return im

def S_hook_text(tl, dur, ta, lines=("И ВОТ ЗДЕСЬ —", "САМОЕ ИНТЕРЕСНОЕ"), color=CORAL):
    im = bg(color, 7).convert("RGBA"); e = C.out_back(min(1, tl / 0.4))
    paste(im, judge(560, (-0.6, 0.3), "smile", 0.4, 0.0), W * 0.78, H * 1.02 + (1 - e) * 400, "mb")
    for i, ln in enumerate(lines): im.alpha_composite(big_text(ln, 110, W * 0.4, H * 0.4 + i * 150, WHITE, (tl - 0.2 - i * 0.3) / 0.4, OUT))
    return im

def S_title(tl, dur, ta):
    im = bg(YEL, 8).convert("RGBA"); g = C.clamp(tl / 0.35); paste(im, judge(620, (0, 0), "flat" if g < 1 else "smile", 0.6, g), W * 0.5, H * 1.05, "mb")
    if tl > 0.3:
        k = (tl - 0.3) / 0.4; paste(im, burst(620, WHITE, 18, k), W * 0.5, H * 0.3, "mm"); im.alpha_composite(big_text("ШАХМАТНЫЙ СУД", 170, W * 0.5, H * 0.3, REDV, k, OUT, rot=-4))
        im.alpha_composite(impact_lines(W * 0.5 + 330, H * 0.62, C.clamp((tl - 0.3) / 0.4)))
    if tl > 1.2:
        for i in range(8):
            kk = C.clamp((tl - 1.2 - i * 0.12) / 0.3)
            if kk <= 0: break
            x = 200 + i * 200; y = H * 0.86 + (1 - C.out_back(kk)) * 200; t = tile(176, 90); d = ImageDraw.Draw(t)
            d.rounded_rectangle([4, 4, 172, 86], radius=20, fill=WHITE, outline=OUT, width=6); d.text((88, 45), "ДЕЛО %d" % (i + 1), font=C.font("head", 34), fill=OUT, anchor="mm"); paste(im, t, x, y, "mm", rot=(-6, 5, -3, 4, -5, 3, -4, 6)[i])
    return im

def S_demo_stop(tl, dur, ta):
    im = bg(MINT, 9).convert("RGBA"); im.alpha_composite(big_text("ПЕРЕД ВЕРДИКТОМ — СТОП", 90, W * 0.5, H * 0.14, OUT, min(1, tl / 0.5), WHITE))
    im.alpha_composite(timer_ring((tl % 3.0) / 3.0, W * 0.5, H * 0.5, 150)); im.alpha_composite(buttons(0)); paste(im, judge(360, (0.8, 0.4), "smile", 0.3, 0.2), W * 0.12, H * 0.98, "mb"); return im

def S_demo_elo(tl, dur, ta):
    im = bg(SKY, 10).convert("RGBA"); val = 0 if tl < 0.9 else 100; pop = (tl - 0.6) / 1.0 if 0.6 < tl < 1.6 else 0.0
    im.alpha_composite(big_text("УГАДАЛИ — ПЛЮС СТО", 120, W * 0.45, H * 0.4, WHITE, min(1, tl / 0.5), OUT)); im.alpha_composite(elo_hud(val, pop))
    if tl > 1.4:
        d = ImageDraw.Draw(im); k = C.clamp((tl - 1.4) / 0.5); x1, y1, x2, y2 = W * 0.62, H * 0.5, W - 96 - 370, 170; d.line([x1, y1, x1 + (x2 - x1) * k, y1 + (y2 - y1) * k], fill=OUT, width=14)
        im.alpha_composite(big_text("СЧЁТ — В УГЛУ", 60, W * 0.62, H * 0.6, OUT, (tl - 1.6) / 0.4, WHITE))
    if tl > 2.6: im.alpha_composite(big_text("В КОНЦЕ ПОСМОТРИМ, КТО ВЫ", 64, W * 0.45, H * 0.78, WHITE, (tl - 2.6) / 0.5, OUT))
    paste(im, pawn(320, IVORY, (1, -1), "smile"), W * 0.15, H * 0.98, "mb"); return im

def S_rise(tl, dur, ta):
    """«Встать. Суд идёт.» — пешки подпрыгивают по очереди, судья бьёт молотком"""
    im = bg(CORAL, 11).convert("RGBA"); g = (math.sin(ta * 9) + 1) / 2 if tl < dur - 0.6 else 1.0
    paste(im, judge(600, (0, 0.3), "flat", 0.6, g), W * 0.5, H * 0.95, "mb")
    for i in range(6):
        kk = C.clamp((tl - 0.2 - i * 0.1) / 0.3); jump = math.sin(kk * math.pi) * 90; x = 150 + i * 150 if i < 3 else W - 150 - (i - 3) * 150
        paste(im, pawn(200, IVORY if i % 2 == 0 else DARK, (0, -1), "o"), x, H * 0.98 - jump, "mb")
    im.alpha_composite(big_text("ВСТАТЬ. СУД ИДЁТ.", 130, W * 0.5, H * 0.2, WHITE, min(1, tl / 0.4), OUT)); return im

def S_case(tl, dur, ta):
    im = bg(YEL, 12).convert("RGBA"); e = C.out_back(min(1, tl / 0.5)); t = tile(1300, 520); d = ImageDraw.Draw(t)
    d.rounded_rectangle([6, 6, 1294, 514], radius=40, fill=WHITE, outline=OUT, width=12); d.text((650, 130), "ДЕЛО № 1", font=C.font("head", 90), fill=REDV, anchor="mm"); d.text((650, 330), "ПЕРЕВЁРНУТАЯ", font=C.font("head", 120), fill=OUT, anchor="mm"); d.text((650, 440), "ЛАДЬЯ", font=C.font("head", 120), fill=OUT, anchor="mm")
    paste(im, t, W * 0.42, H * 0.48 + (1 - e) * 500, "mm", rot=-3); paste(im, rook(380, IVORY, (0, 0), "flat", True), W * 0.85, H * 0.9, "mb", rot=180 * ease((tl - 0.5) / 0.6)); return im

def S_versus(tl, dur, ta):
    im = bg(SKY, 13).convert("RGBA"); e = C.out_back(min(1, tl / 0.5))
    paste(im, king(420, IVORY, (1, 0), "flat"), W * 0.25 - (1 - e) * 500, H * 0.86, "mb"); paste(im, king(420, DARK, (-1, 0), "smile"), W * 0.75 + (1 - e) * 500, H * 0.86, "mb")
    im.alpha_composite(big_text("НОРИЦЫН", 64, W * 0.25, H * 0.92, OUT, 1, WHITE)); im.alpha_composite(big_text("САМБУЕВ", 64, W * 0.75, H * 0.92, OUT, 1, WHITE))
    if tl > 0.5: paste(im, burst(220, YEL, 12, (tl - 0.5) / 0.3), W * 0.5, H * 0.5, "mm"); im.alpha_composite(big_text("VS", 150, W * 0.5, H * 0.5, REDV, (tl - 0.5) / 0.3, OUT))
    if tl > 1.0: im.alpha_composite(big_text("НА КОНУ — ТИТУЛ ЧЕМПИОНА КАНАДЫ", 64, W * 0.5, H * 0.14, WHITE, (tl - 1.0) / 0.4, OUT))
    return im

def S_promo(tl, dur, ta, queen_only=False):
    """пешка на краю, над ней четыре варианта: ферзь, ладья, слон, конь (конь — глифом); ферзь сияет"""
    im = bg(MINT, 14).convert("RGBA"); sq = 150; b = board(3, 2, sq); bx, by = W * 0.5, H * 0.66; paste(im, b, bx, by, "mm")
    cx = bx - b.width / 2 + 30 + sq + sq / 2; ground = by - b.height / 2 + 30 + sq + sq * 0.92 - sq
    paste(im, pawn(300, IVORY, (0, -1), "smile" if not queen_only else "o"), cx, ground, "mb")
    opts = [("Q", queen(220, IVORY)), ("R", rook(220, IVORY)), ("B", None), ("N", None)]; fp = ImageFont.truetype(GLYPH, 170)
    for i, (nm, t) in enumerate(opts):
        kk = C.clamp((tl - 0.3 - i * 0.15) / 0.3); x = W * 0.5 - 450 + i * 300; y = H * 0.26 + (1 - C.out_back(kk)) * 80
        if kk <= 0: continue
        if nm == "Q" and queen_only: paste(im, burst(200, YEL, 12, 1), x, y - 60, "mm")
        if t: paste(im, t, x, y + 60, "mb")
        else:
            d = ImageDraw.Draw(im); d.text((x, y - 20), {"B": "♗", "N": "♘"}[nm], font=fp, fill=IVORY, anchor="mm", stroke_width=8, stroke_fill=OUT)
    im.alpha_composite(big_text("ОБЫЧНО — ФЕРЗЬ" if queen_only else "ДОШЛА ДО КРАЯ — ЛЮБАЯ ФИГУРА", 64, W * 0.5, H * 0.06 + 30, OUT, min(1, tl / 0.5), WHITE)); return im

def S_yard(tl, dur, ta):
    im = bg(YEL, 15).convert("RGBA"); tags = ["ДВОР", "КЛУБ", "ТУРНИР"]; cols = [MINT, SKY, CORAL]
    for i in range(3):
        kk = C.clamp((tl - i * 0.6) / 0.4)
        if kk <= 0: break
        x = 330 + i * 630; t = tile(560, 620); d = ImageDraw.Draw(t); d.rounded_rectangle([6, 6, 554, 614], radius=34, fill=cols[i], outline=OUT, width=10)
        d.rectangle([60, 400, 500, 520], fill=LIGHT, outline=OUT, width=8)
        for c in range(4): d.rectangle([60 + c * 110, 400, 60 + c * 110 + 55, 520], fill=BROWN)
        paste(t, rook(230, IVORY if i != 1 else DARK, (0, 0), "smile"), 280, 410, "mb", rot=180); d.text((280, 570), tags[i], font=C.font("head", 60), fill=OUT, anchor="mm")
        paste(im, t, x, H * 0.52 + (1 - C.out_back(kk)) * 300, "mm", rot=(-4, 3, -3)[i])
    if tl > 2.0: im.alpha_composite(big_text("ВСЕ ПОНИМАЮТ: ЭТО ФЕРЗЬ", 84, W * 0.5, H * 0.1, OUT, (tl - 2.0) / 0.4, WHITE))
    return im

def S_question(tl, dur, ta, timer_from=None):
    im = bg(DARK, 16).convert("RGBA"); im.alpha_composite(big_text("ВОПРОС ПРИСЯЖНЫМ", 50, W * 0.5, H * 0.1, YEL, min(1, tl / 0.4), OUT))
    im.alpha_composite(big_text("ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", 90, W * 0.5, H * 0.24, WHITE, (tl - 0.2) / 0.5, OUT))
    im.alpha_composite(big_text("ЗАКОННО ИЛИ НЕТ?", 130, W * 0.5, H * 0.42, CORAL, (tl - 0.9) / 0.5, OUT))
    if timer_from is not None and tl >= timer_from: im.alpha_composite(timer_ring((tl - timer_from) / 3.0, W * 0.5, H * 0.63, 120))
    else: paste(im, rook(260, IVORY, (0, 0), "o", False), W * 0.5, H * 0.75, "mb", rot=180)
    im.alpha_composite(buttons(0)); paste(im, judge(380, (0, 0.5), "flat", 0.0, 0.1), W * 0.1, H * 1.0, "mb"); return im

def S_verdict(tl, dur, ta):
    im = bg(DARK, 16).convert("RGBA"); g = C.clamp(tl / 0.3); im.alpha_composite(big_text("ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", 70, W * 0.5, H * 0.12, WHITE, 1, OUT))
    paste(im, judge(560, (0, 0.6), "flat", 0.8, g), W * 0.2, H * 1.02, "mb")
    if g >= 1: im.alpha_composite(impact_lines(W * 0.2 + 300, H * 0.55, C.clamp((tl - 0.3) / 0.4)))
    k = (tl - 0.25) / 0.35
    if k > 0: paste(im, burst(500, WHITE, 16, k), W * 0.6, H * 0.46, "mm"); im.alpha_composite(big_text("НЕЗАКОННО", 170, W * 0.6, H * 0.46, REDV, k, OUT, rot=-6))
    im.alpha_composite(buttons((tl - 0.3) / 0.4, "НЕЗАКОННО")); paste(im, rook(240, IVORY, (0, 1), "sad", False), W * 0.9, H * 0.72, "mb", rot=180)
    im.alpha_composite(elo_hud(100 if tl > 0.7 else 0, (tl - 0.7) / 1.0 if 0.7 < tl < 1.7 else 0.0)); return im

def S_rule(tl, dur, ta):
    im = bg(LIGHT, 17).convert("RGBA"); t = tile(1240, 700); d = ImageDraw.Draw(t); d.rounded_rectangle([6, 6, 1234, 694], radius=30, fill=WHITE, outline=OUT, width=10)
    lines = ["ПРАВИЛА ШАХМАТ ФИДЕ · ст. 4.4(d)", "Поставили фигуру на поле превращения —", "выбор сделан.", "«Перевёрнутой ладьи» в правилах нет.", "Какую поставили — той и ходите."]
    for i, ln in enumerate(lines):
        kk = C.clamp((tl - 0.3 - i * 0.7) / 0.5); n = int(len(ln) * kk)
        if n: d.text((60, 70 + i * 120), ln[:n], font=C.font("head" if i == 0 else "serif", 52 if i == 0 else 56), fill=REDV if i == 0 else OUT)
    if tl > 3.4: d.rounded_rectangle([50, 70 + 4 * 120 - 10, 50 + 900 * C.clamp((tl - 3.4) / 0.5), 70 + 4 * 120 + 70], radius=10, fill=YEL + (120,))
    paste(im, t, W * 0.4, H * 0.5, "mm", rot=-2); paste(im, judge(520, (-0.8, 0.2), "smile", 0.2, 0.0), W * 0.85, H * 1.02, "mb")
    im.alpha_composite(elo_hud(100)); im.alpha_composite(tab_hud()); return im

def S_result(tl, dur, ta):
    im = bg(SKY, 18).convert("RGBA"); e = C.out_back(min(1, tl / 0.5))
    paste(im, king(420, DARK, (0, -1), "smile"), W * 0.68, H * 0.9, "mb"); d = ImageDraw.Draw(im)
    cx, cy = W * 0.68, H * 0.9 - 520 + (1 - e) * 300; d.polygon([(cx - 90, cy - 90), (cx + 90, cy - 90), (cx + 60, cy + 40), (cx - 60, cy + 40)], fill=YEL, outline=OUT, width=8); d.rectangle([cx - 60, cy + 40, cx + 60, cy + 90], fill=YEL, outline=OUT, width=8)
    paste(im, rook(300, IVORY, (0, 1), "sad", False), W * 0.25, H * 0.88, "mb", rot=180)
    rows = [("НОРИЦЫН — САМБУЕВ  0 : 1", 0.2), ("ТИТУЛ — САМБУЕВ", 1.1), ("АПЕЛЛЯЦИЯ ОТКЛОНЕНА", 2.0)]
    for i, (txt, t0) in enumerate(rows): im.alpha_composite(big_text(txt, 72, W * 0.5, H * 0.14 + i * 100, WHITE if i < 2 else REDV, (tl - t0) / 0.4, OUT))
    im.alpha_composite(elo_hud(100)); im.alpha_composite(tab_hud()); return im

def S_memo(tl, dur, ta):
    im = bg(MINT, 19).convert("RGBA"); items = [("ОСТАНОВИТЬ ЧАСЫ", True), ("ПОТРЕБОВАТЬ ФЕРЗЯ", True), ("ПЕРЕВОРАЧИВАТЬ", False)]
    for i, (txt, ok) in enumerate(items):
        kk = C.clamp((tl - 0.3 - i * 1.0) / 0.4)
        if kk <= 0: break
        x = 330 + i * 630; t = tile(560, 640); d = ImageDraw.Draw(t); d.rounded_rectangle([6, 6, 554, 634], radius=34, fill=WHITE, outline=OUT, width=10)
        if i == 0: paste(t, clock(220, "0:31", "0:04", 1.0), 280, 300, "mm"); paste(t, pawn(170, IVORY, (0, -1), "smile"), 150, 420, "mb")
        elif i == 1: paste(t, pawn(190, IVORY, (1, -0.5), "o"), 170, 420, "mb"); paste(t, queen(200, IVORY, (-1, 0), "smile"), 400, 420, "mb")
        else: paste(t, rook(220, IVORY, (0, 0), "sad", True), 280, 420, "mb", rot=180)
        d.text((280, 520), txt, font=C.font("head", 44), fill=OUT, anchor="mm")
        d.ellipse([440, 30, 540, 130], fill=GREENV if ok else REDV, outline=OUT, width=8); d.text((490, 80), "✓" if ok else "✗", font=ImageFont.truetype(GLYPH, 70), fill=WHITE, anchor="mm")
        paste(im, t, x, H * 0.5 + (1 - C.out_back(kk)) * 300, "mm", rot=(-3, 2, -2)[i])
    if tl > dur - 1.0: paste(im, burst(300, YEL, 12, (tl - (dur - 1.0)) / 0.3), W * 0.5, H * 0.5, "mm"); im.alpha_composite(big_text("ДЕЛО № 1 ЗАКРЫТО", 110, W * 0.5, H * 0.5, OUT, (tl - (dur - 1.0)) / 0.3, WHITE, rot=-5))
    im.alpha_composite(elo_hud(100)); im.alpha_composite(tab_hud()); return im

def S_text(tl, dur, ta, lines=("",), color=CORAL):
    return S_hook_text(tl, dur, ta, tuple(lines), color)

def plan():
    P = {}
    P[1] = [(0.55, S_open, {}), (0.45, S_clock_close, dict(seq=("0:07", "0:06"), text="У НОРИЦЫНА — СЕКУНДЫ"))]
    P[2] = [(0.4, S_run, {}), (0.3, S_box, {}), (0.3, S_fist, {})]
    P[3] = [(0.6, S_flip, {}), (0.4, S_shout, {})]
    P[4] = [(0.34, S_clock_close, dict(seq=("0:05", "0:04"), press_at=0.15, text="ЧАСЫ НАЖАТЫ")), (0.33, S_arbiter, {}), (0.33, S_hook_text, {})]
    P[5] = [(1.0, S_title, {})]; P[6] = [(1.0, S_demo_stop, {})]; P[7] = [(1.0, S_demo_elo, {})]; P[8] = [(1.0, S_rise, {})]
    P[9] = [(1.0, S_case, {})]; P[10] = [(1.0, S_versus, {})]
    P[11] = [(0.55, S_promo, {}), (0.45, S_promo, dict(queen_only=True))]
    P[12] = [(0.45, S_box, dict(text="ВТОРОГО ФЕРЗЯ НЕТ")), (0.55, S_clock_close, dict(seq=("0:06", "0:05", "0:04", "0:03"), text="ОСТАНОВИТЬ ЧАСЫ = ПОТЕРЯТЬ СЕКУНДЫ"))]
    P[13] = [(1.0, S_yard, {})]; P[14] = [(1.0, S_question, dict(timer_from=None))]; P[15] = [(1.0, S_verdict, {})]
    P[16] = [(1.0, S_rule, {})]; P[17] = [(1.0, S_result, {})]; P[18] = [(1.0, S_memo, {})]
    return P

SFX = {S_open: "swoosh.mp3", S_clock_close: "tick.mp3", S_run: "whoosh.mp3", S_box: "thud.mp3", S_fist: "swoosh.mp3", S_flip: "whoosh.mp3", S_shout: "thud.mp3",
       S_arbiter: "click.mp3", S_hook_text: "swoosh.mp3", S_title: "thud.mp3", S_demo_stop: "tick.mp3", S_demo_elo: "click.mp3", S_rise: "thud.mp3", S_case: "swoosh.mp3",
       S_versus: "thud.mp3", S_promo: "click.mp3", S_yard: "click.mp3", S_question: "tick.mp3", S_verdict: "thud.mp3", S_rule: "scribble.mp3", S_result: "click.mp3", S_memo: "click.mp3", S_text: "swoosh.mp3"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out_v"); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args()
    import sudlib as L
    tl = L.load_timeline(); shots = L.build_shots(tl, plan(), S_question, dict(timer_from=0.0), S_text)
    if a.smoke: L.smoke(shots, a.out, "smoke_v.jpg"); return
    L.encode(shots, a.out, "ДЕЛО-1 — концепция В МУЛЬТФИЛЬМ.mp4", SFX, "calm.mp3", 0.14, "sheet_v.jpg")

if __name__ == "__main__":
    main()
