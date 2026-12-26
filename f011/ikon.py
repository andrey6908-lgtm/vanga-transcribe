#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Иконки по сюжету (его слово 23.12.2026: «вертолётик, спецназ, солдатики… иконки, которые иллюстрировали бы сюжет»).
Рисуются кодом, в палитре (белый силуэт, красные акценты, мягкая тень и свечение), с движением: прилёт по дуге, посадка, колонна, пульс.
API: ikon(name, k, x, y, size=64, color=WHITE, ang=0) → слой W×H; fly(name, k, (x0,y0), (x1,y1), size, arc) → иконка по дуге; column(name, k, p0, p1, n)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C
from core import W, H, SS

# силуэты в единичном квадрате (x вправо, y вниз), списки многоугольников/кругов/линий
def _heli():
    return [("poly", [(0.1, 0.55), (0.3, 0.45), (0.75, 0.45), (0.9, 0.55), (0.85, 0.7), (0.3, 0.7), (0.12, 0.62)]), ("poly", [(0.75, 0.47), (0.98, 0.35), (0.98, 0.4), (0.78, 0.55)]),
            ("line", [(0.0, 0.3), (1.0, 0.3)], 0.045), ("line", [(0.5, 0.3), (0.5, 0.45)], 0.04), ("line", [(0.3, 0.8), (0.75, 0.8)], 0.035), ("line", [(0.38, 0.7), (0.38, 0.8)], 0.03), ("line", [(0.66, 0.7), (0.66, 0.8)], 0.03)]
def _soldier():
    return [("circle", (0.5, 0.17), 0.1), ("poly", [(0.35, 0.3), (0.65, 0.3), (0.7, 0.62), (0.3, 0.62)]), ("poly", [(0.33, 0.62), (0.46, 0.62), (0.44, 0.95), (0.33, 0.95)]),
            ("poly", [(0.54, 0.62), (0.67, 0.62), (0.67, 0.95), (0.56, 0.95)]), ("line", [(0.2, 0.75), (0.8, 0.33)], 0.05)]
def _tank():
    return [("poly", [(0.05, 0.62), (0.95, 0.62), (0.88, 0.82), (0.12, 0.82)]), ("poly", [(0.3, 0.45), (0.68, 0.45), (0.72, 0.62), (0.26, 0.62)]), ("line", [(0.6, 0.5), (1.0, 0.42)], 0.05)] + \
           [("circle", (0.18 + i * 0.16, 0.76), 0.06) for i in range(5)]
def _ship():
    return [("poly", [(0.02, 0.6), (0.98, 0.6), (0.85, 0.82), (0.12, 0.82)]), ("poly", [(0.3, 0.42), (0.7, 0.42), (0.7, 0.6), (0.3, 0.6)]), ("poly", [(0.42, 0.25), (0.58, 0.25), (0.58, 0.42), (0.42, 0.42)]),
            ("line", [(0.5, 0.05), (0.5, 0.25)], 0.03), ("line", [(0.62, 0.3), (0.95, 0.3)], 0.025), ("line", [(0.05, 0.9), (0.95, 0.9)], 0.02)]
def _envelope():
    return [("poly", [(0.05, 0.25), (0.95, 0.25), (0.95, 0.78), (0.05, 0.78)]), ("lineR", [(0.05, 0.25), (0.5, 0.58), (0.95, 0.25)], 0.04)]
def _newspaper():
    return [("poly", [(0.08, 0.15), (0.92, 0.15), (0.92, 0.88), (0.08, 0.88)]), ("lineR", [(0.18, 0.3), (0.82, 0.3)], 0.07)] + [("lineD", [(0.18, 0.45 + i * 0.1), (0.82, 0.45 + i * 0.1)], 0.03) for i in range(4)]
def _parliament():
    return [("poly", [(0.05, 0.35), (0.95, 0.35), (0.5, 0.1)]), ("poly", [(0.08, 0.85), (0.92, 0.85), (0.92, 0.95), (0.08, 0.95)])] + [("poly", [(0.14 + i * 0.16, 0.4), (0.22 + i * 0.16, 0.4), (0.22 + i * 0.16, 0.85), (0.14 + i * 0.16, 0.85)]) for i in range(5)]
def _kremlin():
    return [("poly", [(0.3, 0.95), (0.7, 0.95), (0.66, 0.45), (0.34, 0.45)]), ("poly", [(0.34, 0.45), (0.66, 0.45), (0.5, 0.12)]), ("star", (0.5, 0.1), 0.07), ("poly", [(0.05, 0.75), (0.3, 0.75), (0.3, 0.95), (0.05, 0.95)]), ("poly", [(0.7, 0.75), (0.95, 0.75), (0.95, 0.95), (0.7, 0.95)])]
def _tv():
    return [("poly", [(0.08, 0.2), (0.92, 0.2), (0.92, 0.78), (0.08, 0.78)]), ("polyD", [(0.15, 0.27), (0.85, 0.27), (0.85, 0.71), (0.15, 0.71)]), ("line", [(0.3, 0.2), (0.2, 0.05)], 0.03), ("line", [(0.7, 0.2), (0.8, 0.05)], 0.03), ("line", [(0.3, 0.9), (0.7, 0.9)], 0.04)]
def _reel():
    return [("circle", (0.3, 0.5), 0.26), ("circle", (0.7, 0.5), 0.26), ("circleD", (0.3, 0.5), 0.08), ("circleD", (0.7, 0.5), 0.08), ("line", [(0.3, 0.76), (0.7, 0.76)], 0.03)]
def _ballot():
    return [("poly", [(0.12, 0.45), (0.88, 0.45), (0.88, 0.92), (0.12, 0.92)]), ("lineR", [(0.3, 0.45), (0.7, 0.45)], 0.05), ("poly", [(0.4, 0.1), (0.68, 0.18), (0.6, 0.45), (0.32, 0.37)])]
def _epaulet():
    return [("poly", [(0.1, 0.3), (0.9, 0.3), (0.9, 0.7), (0.1, 0.7)]), ("starR", (0.3, 0.5), 0.1), ("starR", (0.55, 0.5), 0.1), ("line", [(0.78, 0.3), (0.78, 0.7)], 0.04)]
def _seal():
    return [("poly", [(0.15, 0.08), (0.85, 0.08), (0.85, 0.92), (0.15, 0.92)])] + [("lineD", [(0.25, 0.25 + i * 0.1), (0.75, 0.25 + i * 0.1)], 0.03) for i in range(4)] + [("circleR", (0.65, 0.78), 0.12)]
def _plane():
    return [("poly", [(0.05, 0.5), (0.3, 0.44), (0.95, 0.47), (0.95, 0.53), (0.3, 0.56)]), ("poly", [(0.4, 0.47), (0.55, 0.1), (0.62, 0.1), (0.52, 0.47)]), ("poly", [(0.4, 0.53), (0.55, 0.9), (0.62, 0.9), (0.52, 0.53)]), ("poly", [(0.05, 0.5), (0.12, 0.3), (0.18, 0.3), (0.15, 0.5)])]
def _flag():
    return [("line", [(0.2, 0.05), (0.2, 0.95)], 0.05), ("polyR", [(0.22, 0.1), (0.85, 0.2), (0.85, 0.5), (0.22, 0.55)])]
def _calendar():
    return [("poly", [(0.1, 0.2), (0.9, 0.2), (0.9, 0.9), (0.1, 0.9)]), ("polyR", [(0.1, 0.2), (0.9, 0.2), (0.9, 0.35), (0.1, 0.35)]), ("line", [(0.3, 0.1), (0.3, 0.27)], 0.04), ("line", [(0.7, 0.1), (0.7, 0.27)], 0.04)] + [("circleD", (0.25 + i * 0.17, 0.55), 0.04) for i in range(4)] + [("circleD", (0.25 + i * 0.17, 0.72), 0.04) for i in range(3)]
def _chain():
    return [("ring", (0.25, 0.5), 0.16, 0.05), ("ring", (0.5, 0.5), 0.16, 0.05), ("ring", (0.75, 0.5), 0.16, 0.05)]
def _mic():
    return [("poly", [(0.4, 0.1), (0.6, 0.1), (0.6, 0.5), (0.4, 0.5)]), ("ring", (0.5, 0.5), 0.2, 0.04), ("line", [(0.5, 0.7), (0.5, 0.9)], 0.04), ("line", [(0.35, 0.9), (0.65, 0.9)], 0.04)]
def _phone():
    return [("poly", [(0.15, 0.3), (0.85, 0.3), (0.95, 0.5), (0.8, 0.6), (0.65, 0.45), (0.35, 0.45), (0.2, 0.6), (0.05, 0.5)]), ("poly", [(0.3, 0.6), (0.7, 0.6), (0.75, 0.85), (0.25, 0.85)])]
def _handshake():
    return [("poly", [(0.05, 0.45), (0.4, 0.35), (0.55, 0.5), (0.4, 0.7), (0.05, 0.6)]), ("poly", [(0.95, 0.45), (0.6, 0.35), (0.45, 0.5), (0.6, 0.7), (0.95, 0.6)]), ("lineR", [(0.4, 0.5), (0.6, 0.5)], 0.05)]
def _gavel():
    return [("poly", [(0.1, 0.25), (0.45, 0.1), (0.6, 0.4), (0.25, 0.55)]), ("line", [(0.42, 0.33), (0.9, 0.8)], 0.07), ("line", [(0.55, 0.9), (0.95, 0.9)], 0.05)]
def _pin():
    return [("circle", (0.5, 0.35), 0.28), ("poly", [(0.28, 0.5), (0.72, 0.5), (0.5, 0.95)]), ("circleD", (0.5, 0.35), 0.11)]
def _column():  # колонна фигурок
    return [("circle", (0.2 + i * 0.3, 0.25), 0.08) for i in range(3)] + [("poly", [(0.1 + i * 0.3, 0.38), (0.3 + i * 0.3, 0.38), (0.32 + i * 0.3, 0.9), (0.08 + i * 0.3, 0.9)]) for i in range(3)]
def _book():
    return [("poly", [(0.12, 0.1), (0.88, 0.1), (0.88, 0.9), (0.12, 0.9)]), ("polyR", [(0.12, 0.1), (0.24, 0.1), (0.24, 0.9), (0.12, 0.9)]), ("lineD", [(0.35, 0.3), (0.75, 0.3)], 0.05), ("lineD", [(0.35, 0.42), (0.75, 0.42)], 0.03)]
def _rocket():
    return [("poly", [(0.5, 0.05), (0.65, 0.35), (0.65, 0.75), (0.35, 0.75), (0.35, 0.35)]), ("poly", [(0.35, 0.6), (0.2, 0.85), (0.35, 0.85)]), ("poly", [(0.65, 0.6), (0.8, 0.85), (0.65, 0.85)]), ("polyR", [(0.42, 0.75), (0.58, 0.75), (0.5, 0.97)])]
def _tower():  # телебашня
    return [("poly", [(0.42, 0.95), (0.58, 0.95), (0.53, 0.35), (0.47, 0.35)]), ("poly", [(0.3, 0.6), (0.7, 0.6), (0.62, 0.7), (0.38, 0.7)]), ("line", [(0.5, 0.05), (0.5, 0.35)], 0.03), ("ring", (0.5, 0.2), 0.12, 0.025)]
# ── добавлено для F011 «Три генсека» (26.12.2026): флаги СССР/США, папка, бокалы, телетайп, занавес, песочные
# часы, штык, перо, сейф, глаз, шифровка, закладка, градусник, шахматы, лупа, ластик, спутник, комментарий,
# колокольчик, ценник, лампа тревоги, секундная стрелка, корабль с ящиками, кнопка (как отдельная иконка)
def _flag_ussr():
    return [("line", [(0.2, 0.05), (0.2, 0.95)], 0.05), ("polyR", [(0.22, 0.1), (0.85, 0.18), (0.85, 0.5), (0.22, 0.55)]), ("star", (0.35, 0.28), 0.07)]
def _flag_usa():
    return [("line", [(0.2, 0.05), (0.2, 0.95)], 0.05), ("poly", [(0.22, 0.1), (0.85, 0.16), (0.85, 0.5), (0.22, 0.55)])] + \
           [("lineR", [(0.22, 0.14 + i * 0.07), (0.85, 0.165 + i * 0.07)], 0.025) for i in range(0, 6, 2)] + [("polyD", [(0.22, 0.1), (0.5, 0.13), (0.5, 0.3), (0.22, 0.3)])]
def _button():
    return [("circleD", (0.5, 0.55), 0.42), ("circleR", (0.5, 0.5), 0.3)]
def _folder():
    return [("poly", [(0.08, 0.3), (0.4, 0.3), (0.46, 0.38), (0.92, 0.38), (0.92, 0.85), (0.08, 0.85)]), ("lineD", [(0.08, 0.38), (0.92, 0.38)], 0.02)]
def _glasses():
    return [("poly", [(0.22, 0.95), (0.3, 0.3), (0.38, 0.3), (0.34, 0.95)]), ("poly", [(0.62, 0.95), (0.66, 0.3), (0.74, 0.3), (0.78, 0.95)]),
            ("lineR", [(0.26, 0.3), (0.34, 0.3)], 0.1), ("lineR", [(0.66, 0.3), (0.74, 0.3)], 0.1)]
def _teletype():
    return [("poly", [(0.08, 0.5), (0.92, 0.5), (0.92, 0.88), (0.08, 0.88)]), ("polyD", [(0.15, 0.56), (0.85, 0.56), (0.85, 0.7), (0.15, 0.7)])] + \
           [("line", [(0.0, 0.3), (0.3, 0.5)], 0.03), ("line", [(1.0, 0.3), (0.7, 0.5)], 0.03), ("lineR", [(0.3, 0.76), (0.7, 0.76)], 0.03)]
def _curtain():
    return [("poly", [(0.05, 0.05), (0.35, 0.08), (0.3, 0.9), (0.05, 0.95)]), ("poly", [(0.95, 0.05), (0.65, 0.08), (0.7, 0.9), (0.95, 0.95)]), ("lineR", [(0.05, 0.05), (0.95, 0.05)], 0.04)]
def _hourglass():
    return [("poly", [(0.2, 0.08), (0.8, 0.08), (0.52, 0.5), (0.8, 0.92), (0.2, 0.92), (0.48, 0.5)]), ("lineD", [(0.2, 0.08), (0.8, 0.08)], 0.04), ("lineD", [(0.2, 0.92), (0.8, 0.92)], 0.04), ("circleR", (0.5, 0.42), 0.05)]
def _bayonet():
    return [("line", [(0.15, 0.85), (0.85, 0.15)], 0.06), ("lineR", [(0.65, 0.2), (0.9, 0.08)], 0.045), ("line", [(0.1, 0.78), (0.26, 0.94)], 0.08)]
def _pen():
    return [("poly", [(0.75, 0.05), (0.95, 0.25), (0.35, 0.85), (0.2, 0.9), (0.25, 0.75)]), ("polyR", [(0.7, 0.1), (0.9, 0.3), (0.8, 0.4), (0.6, 0.2)])]
def _safe():
    return [("poly", [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]), ("circleD", (0.5, 0.5), 0.22), ("circleR", (0.5, 0.5), 0.06), ("lineD", [(0.72, 0.5), (0.86, 0.5)], 0.04)]
def _eye():
    return [("poly", [(0.05, 0.5), (0.5, 0.2), (0.95, 0.5), (0.5, 0.8)]), ("circleR", (0.5, 0.5), 0.16), ("circleD", (0.5, 0.5), 0.07)]
def _cipher():
    return [("poly", [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)])] + [("circleD", (0.25 + (i % 3) * 0.25, 0.3 + (i // 3) * 0.22), 0.045) for i in range(9)]
def _bookmark():
    return [("poly", [(0.25, 0.05), (0.75, 0.05), (0.75, 0.95), (0.5, 0.78), (0.25, 0.95)])]
def _thermometer():
    return [("line", [(0.5, 0.1), (0.5, 0.7)], 0.1), ("circle", (0.5, 0.82), 0.14), ("lineR", [(0.5, 0.2), (0.5, 0.74)], 0.045)]
def _chess():
    return [("poly", [(0.35, 0.9), (0.65, 0.9), (0.6, 0.6), (0.4, 0.6)]), ("poly", [(0.42, 0.6), (0.58, 0.6), (0.5, 0.1)]), ("star", (0.5, 0.08), 0.06)]
def _magnifier():
    return [("ring", (0.42, 0.42), 0.3, 0.07), ("line", [(0.64, 0.64), (0.92, 0.92)], 0.1)]
def _eraser():
    return [("poly", [(0.15, 0.55), (0.6, 0.15), (0.92, 0.47), (0.5, 0.88)]), ("lineD", [(0.3, 0.68), (0.62, 0.36)], 0.04)]
def _satellite():
    return [("poly", [(0.4, 0.35), (0.6, 0.35), (0.6, 0.65), (0.4, 0.65)]), ("polyR", [(0.0, 0.3), (0.35, 0.4), (0.35, 0.6), (0.0, 0.7)]), ("polyR", [(1.0, 0.3), (0.65, 0.4), (0.65, 0.6), (1.0, 0.7)]), ("line", [(0.55, 0.35), (0.75, 0.1)], 0.03)]
def _comment():
    return [("poly", [(0.08, 0.15), (0.92, 0.15), (0.92, 0.7), (0.45, 0.7), (0.28, 0.92), (0.32, 0.7), (0.08, 0.7)])]
def _bell():
    return [("poly", [(0.25, 0.75), (0.75, 0.75), (0.68, 0.25), (0.32, 0.25)]), ("circleR", (0.5, 0.18), 0.06), ("lineD", [(0.4, 0.82), (0.6, 0.82)], 0.05)]
def _price():
    return [("poly", [(0.1, 0.4), (0.55, 0.1), (0.9, 0.45), (0.5, 0.9)]), ("circleD", (0.3, 0.35), 0.06)]
def _alarm():
    return [("poly", [(0.3, 0.9), (0.7, 0.9), (0.6, 0.55), (0.4, 0.55)]), ("ring", (0.5, 0.35), 0.28, 0.06), ("starR", (0.5, 0.35), 0.1)]
def _stopwatch():
    return [("ring", (0.5, 0.55), 0.32, 0.05), ("lineR", [(0.5, 0.55), (0.5, 0.3)], 0.04), ("lineR", [(0.5, 0.55), (0.68, 0.55)], 0.035), ("lineD", [(0.4, 0.14), (0.6, 0.14)], 0.05)]
def _ship_crates():
    return _ship() + [("polyR", [(0.38, 0.3), (0.5, 0.3), (0.5, 0.42), (0.38, 0.42)]), ("polyR", [(0.52, 0.3), (0.64, 0.3), (0.64, 0.42), (0.52, 0.42)])]
ICONS = {"heli": _heli, "soldier": _soldier, "tank": _tank, "ship": _ship, "envelope": _envelope, "newspaper": _newspaper, "parliament": _parliament, "kremlin": _kremlin, "tv": _tv,
         "reel": _reel, "ballot": _ballot, "epaulet": _epaulet, "seal": _seal, "plane": _plane, "flag": _flag, "calendar": _calendar, "chain": _chain, "mic": _mic, "phone": _phone,
         "handshake": _handshake, "gavel": _gavel, "pin": _pin, "column": _column, "book": _book, "rocket": _rocket, "tower": _tower,
         "flag_ussr": _flag_ussr, "flag_usa": _flag_usa, "button": _button, "folder": _folder, "glasses": _glasses, "teletype": _teletype, "curtain": _curtain, "hourglass": _hourglass,
         "bayonet": _bayonet, "pen": _pen, "safe": _safe, "eye": _eye, "cipher": _cipher, "bookmark": _bookmark, "thermometer": _thermometer, "chess": _chess, "magnifier": _magnifier,
         "eraser": _eraser, "satellite": _satellite, "comment": _comment, "bell": _bell, "price": _price, "alarm": _alarm, "stopwatch": _stopwatch, "ship_crates": _ship_crates}

def _star(cx, cy, r, s):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45; a = -math.pi / 2 + i * math.pi / 5
        pts.append(((cx + rr * math.cos(a)) * s, (cy + rr * math.sin(a)) * s))
    return pts
_cache = {}
def sprite(name, size=64, color=C.WHITE, accent=C.RED, ang=0.0):
    """спрайт иконки: силуэт + тень + свечение, кэш; ang — поворот (градусы)"""
    key = (name, size, color, accent, round(ang, 1))
    if key in _cache: return _cache[key]
    s = SS; pad = int(size * 0.35); box = (size + 2 * pad) * s
    im = Image.new("RGBA", (box, box), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def P(x, y): return ((pad + x * size) * s, (pad + y * size) * s)
    for item in ICONS[name]():
        kind = item[0]; col = accent if kind.endswith("R") else ((60, 60, 66) if kind.endswith("D") else color); base = kind.rstrip("RD")
        if base == "poly": d.polygon([P(*p) for p in item[1]], fill=col + (255,))
        elif base == "circle": cx, cy = P(*item[1]); r = item[2] * size * s; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
        elif base == "ring": cx, cy = P(*item[1]); r = item[2] * size * s; d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col + (255,), width=max(1, int(item[3] * size * s)))
        elif base == "line": d.line([P(*p) for p in item[1]], fill=col + (255,), width=max(1, int(item[2] * size * s)), joint="curve")
        elif base == "star": cx, cy = item[1]; d.polygon(_star(pad + cx * size, pad + cy * size, item[2] * size, s), fill=col + (255,))
    if abs(ang) > 90:   # курс влево: зеркалим, потом доворачиваем — башня/рубка всегда сверху (его слово 23.12: «танчики едут башнями вниз»)
        im = im.transpose(Image.FLIP_LEFT_RIGHT); ang = ang - 180 if ang > 0 else ang + 180
    if abs(ang) > 0.1: im = im.rotate(ang, Image.BICUBIC)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 160), (0, 0, im.size[0], im.size[1]), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(4 * s))
    gl = im.filter(ImageFilter.GaussianBlur(6 * s)); gl = C.alpha(gl, 0.55)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (3 * s, 5 * s)); out.alpha_composite(gl); out.alpha_composite(im)
    out = out.resize((out.size[0] // s, out.size[1] // s), Image.LANCZOS); _cache[key] = out; return out

def ikon(name, k, x, y, size=64, color=C.WHITE, accent=C.RED, ang=0.0, pulse=0.0, t=0.0, drop=60.0):
    """иконка в точке (x, y): появляется с падением/перелётом (k 0→1), потом дышит (pulse)"""
    if k <= 0: return None
    kk = C.out_back(C.clamp(k)); sz = int(size * (0.6 + 0.4 * kk) * (1 + pulse * 0.06 * math.sin(t * 5)))
    sp = sprite(name, sz, color, accent, ang); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(sp, (int(x - sp.size[0] / 2), int(y - sp.size[1] / 2 - drop * (1 - kk))))
    return C.alpha(lay, C.clamp(k * 3))
def fly(name, k, p0, p1, size=64, arc=0.25, color=C.WHITE, accent=C.RED, tilt=True, trail=False):
    """иконка летит из p0 в p1 по дуге (k — доля пути), нос по ходу; trail — пунктирный след"""
    if k <= 0: return None
    kk = C.smoother(C.clamp(k)); x0, y0 = p0; x1, y1 = p1; L = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / max(1, L), (x1 - x0) / max(1, L)
    if ny > 0: nx, ny = -nx, -ny
    bul = arc * L * 4 * kk * (1 - kk); x = x0 + (x1 - x0) * kk + nx * bul; y = y0 + (y1 - y0) * kk + ny * bul
    ang = -math.degrees(math.atan2(y1 - y0, x1 - x0)) if tilt else 0.0
    if x1 < x0 and tilt: ang += 180
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if trail:
        d = ImageDraw.Draw(lay); n = int(24 * kk)
        for i in range(n):
            u = i / 24; bu = arc * L * 4 * u * (1 - u); px, py = x0 + (x1 - x0) * u + nx * bu, y0 + (y1 - y0) * u + ny * bu
            if i % 2 == 0: d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=accent + (200,))
    sp = sprite(name, size, color, accent, ang); lay.alpha_composite(sp, (int(x - sp.size[0] / 2), int(y - sp.size[1] / 2)))
    return lay
def column(name, k, p0, p1, n=5, size=48, gap=0.12, color=C.WHITE, accent=C.RED):
    """колонна из n иконок идёт из p0 в p1 (k — доля пути головной), остальные с отставанием gap"""
    if k <= 0: return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x0, y0 = p0; x1, y1 = p1
    ang = -math.degrees(math.atan2(y1 - y0, x1 - x0)) if name in ("tank", "plane", "heli", "ship") else 0.0
    for i in range(n):
        u = C.clamp(k - i * gap)
        if u <= 0: continue
        sp = sprite(name, size, color, accent, ang); x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u + 6 * math.sin(u * 20 + i)
        lay.alpha_composite(sp, (int(x - sp.size[0] / 2), int(y - sp.size[1] / 2)))
    return lay
def land(name, k, x, y, n=4, size=40, spread=90, color=C.WHITE, accent=C.RED):
    """высадка: n фигурок разбегаются из точки (x, y) веером"""
    if k <= 0: return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); kk = C.out_cubic(C.clamp(k))
    for i in range(n):
        a = math.pi * (0.15 + 0.7 * i / max(1, n - 1)); px = x + math.cos(a) * spread * kk; py = y + 20 + math.sin(a) * spread * 0.5 * kk
        sp = sprite(name, size, color, accent); lay.alpha_composite(sp, (int(px - sp.size[0] / 2), int(py - sp.size[1] / 2)))
    return C.alpha(lay, C.clamp(k * 3))
