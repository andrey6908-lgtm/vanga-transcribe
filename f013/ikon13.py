#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «СССР вернётся» — библиотека иконок (плоские, белые силуэты с красным акцентом, PIL, кодом,
без стока). Framework идентичен f005/f011 ikon.py (силуэты в единичном квадрате, sprite()/ikon()/fly()/
column()). Не менее 24 разных иконок (их 39 — задание п.2)."""
import math
from PIL import Image, ImageDraw, ImageFilter
import core as C
from core import W, H, SS

STYLE = "outline"   # "outline" — тонкий контур без заливки (его слово 30.12); "fill" — прежние силуэты
FILLED = {"flag_rf", "flag_usa", "flags_row", "nato_star"}   # флаги и знак НАТО — всегда заливкой

# ── силуэты в единичном квадрате (x вправо, y вниз): ("poly"|"circle"|"ring"|"line"|"star", pts, …)
# суффикс R — красный акцент, D — тёмная деталь (контраст), без суффикса — основной белый цвет
def _flag_rf():
    """триколор (бело-сине-красный), не серо-белый (его слово 29.12, 6-й круг); полотнище крупнее
    (было 45% высоты — «мелкие флажки»)."""
    x0, x1, y0, y1 = 0.22, 0.92, 0.08, 0.62; h3 = (y1 - y0) / 3
    return [("line", [(0.2, 0.05), (0.2, 0.95)], 0.045),
            ("poly", [(x0, y0), (x1, y0), (x1, y0 + h3), (x0, y0 + h3)]),
            ("polyF1", [(x0, y0 + h3), (x1, y0 + h3), (x1, y0 + 2 * h3), (x0, y0 + 2 * h3)]),
            ("polyF0", [(x0, y0 + 2 * h3), (x1, y0 + 2 * h3), (x1, y1), (x0, y1)])]
def _flag_usa():
    """полосы + кантон (приближённо), крупнее, не серо-белый."""
    x0, x1, y0, y1 = 0.22, 0.92, 0.08, 0.62; stripes = 7
    shapes = [("line", [(0.2, 0.05), (0.2, 0.95)], 0.045), ("poly", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])]
    for i in range(stripes):
        if i % 2 == 1:
            yy0 = y0 + (y1 - y0) * i / stripes; yy1 = y0 + (y1 - y0) * (i + 1) / stripes
            shapes.append(("polyF0", [(x0, yy0), (x1, yy0), (x1, yy1), (x0, yy1)]))
    cx1 = x0 + (x1 - x0) * 0.4; cy1 = y0 + (y1 - y0) * 0.55
    shapes.append(("polyF1", [(x0, y0), (cx1, y0), (cx1, cy1), (x0, cy1)]))
    return shapes
def _arrow_hand():
    return [("line", [(0.04, 0.5), (0.55, 0.5)], 0.08), ("polyR", [(0.4, 0.3), (0.72, 0.5), (0.4, 0.7)]),
            ("poly", [(0.7, 0.3), (0.98, 0.42), (0.98, 0.58), (0.7, 0.7), (0.62, 0.5)])]
def _clock_midnight():
    return [("ring", (0.5, 0.5), 0.4, 0.06), ("lineR", [(0.5, 0.5), (0.5, 0.2)], 0.05), ("lineR", [(0.5, 0.5), (0.68, 0.5)], 0.045)] + \
           [("circleD", (0.5 + 0.34 * math.cos(a), 0.5 + 0.34 * math.sin(a)), 0.02) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]
def _glass_whole():
    return [("poly", [(0.3, 0.08), (0.7, 0.08), (0.6, 0.55), (0.58, 0.85), (0.42, 0.85), (0.4, 0.55)]),
            ("polyR", [(0.32, 0.9), (0.68, 0.9), (0.68, 0.98), (0.32, 0.98)]), ("lineD", [(0.34, 0.14), (0.66, 0.14)], 0.05)]
def _glass_cracked():
    return _glass_whole() + [("lineD", [(0.5, 0.2), (0.44, 0.4)], 0.025), ("lineD", [(0.44, 0.4), (0.56, 0.5)], 0.025),
                              ("lineD", [(0.56, 0.5), (0.46, 0.65)], 0.025)]
def _stamp_forbidden():
    return [("ring", (0.5, 0.5), 0.38, 0.07)] + [("lineR", [(0.26, 0.26), (0.74, 0.74)], 0.07)]
def _scales():
    return [("line", [(0.5, 0.1), (0.5, 0.8)], 0.04), ("lineR", [(0.15, 0.25), (0.85, 0.25)], 0.035)] + \
           [("ring", (0.17, 0.5), 0.17, 0.03), ("ring", (0.83, 0.5), 0.17, 0.03),
            ("line", [(0.15, 0.25), (0.0, 0.5)], 0.025), ("line", [(0.15, 0.25), (0.3, 0.5)], 0.025),
            ("line", [(0.85, 0.25), (0.7, 0.5)], 0.025), ("line", [(0.85, 0.25), (1.0, 0.5)], 0.025),
            ("poly", [(0.3, 0.85), (0.7, 0.85), (0.7, 0.95), (0.3, 0.95)])]
def _ballot_box():
    return [("poly", [(0.1, 0.4), (0.9, 0.4), (0.9, 0.9), (0.1, 0.9)]), ("polyD", [(0.15, 0.4), (0.85, 0.4), (0.78, 0.25), (0.22, 0.25)]),
            ("lineR", [(0.4, 0.2), (0.6, 0.2)], 0.04), ("polyR", [(0.46, 0.0), (0.54, 0.0), (0.54, 0.22), (0.46, 0.22)])]
def _folder():
    return [("poly", [(0.08, 0.3), (0.4, 0.3), (0.46, 0.38), (0.92, 0.38), (0.92, 0.85), (0.08, 0.85)]), ("lineD", [(0.08, 0.38), (0.92, 0.38)], 0.02)]
def _gavel():
    return [("poly", [(0.1, 0.25), (0.45, 0.1), (0.6, 0.4), (0.25, 0.55)]), ("line", [(0.42, 0.33), (0.9, 0.8)], 0.07), ("line", [(0.55, 0.9), (0.95, 0.9)], 0.05)]
NATO_BLUE = (24, 46, 108)


def _nato_star():
    """белая роза (4 длинных + 4 коротких луча) на синем круге — как на двери (его слово 29.12, 4-й
    круг: была красная звезда). Синий круг — через accent, подмена в sprite() ниже."""
    shapes = [("circleR", (0.5, 0.5), 0.46)]
    for i in range(8):
        long_ = (i % 2 == 0); ang = i * math.pi / 4
        L = 0.40 if long_ else 0.20; w = 0.07 if long_ else 0.045
        bx, by = 0.5 + L * math.cos(ang), 0.5 + L * math.sin(ang)
        px, py = -math.sin(ang) * w, math.cos(ang) * w
        shapes.append(("poly", [(0.5, 0.5), (bx + px, by + py), (bx, by), (bx - px, by - py)]))
    shapes.append(("ring", (0.5, 0.5), 0.46, 0.02))
    return shapes
def _pen_sign():
    return [("poly", [(0.75, 0.05), (0.95, 0.25), (0.45, 0.75), (0.3, 0.8), (0.35, 0.65)])] + \
           [("lineR", [(0.05, 0.9), (0.2, 0.84)], 0.03), ("lineR", [(0.2, 0.84), (0.35, 0.94)], 0.03), ("lineR", [(0.35, 0.94), (0.55, 0.82)], 0.03)]
def _inkwell():
    return [("poly", [(0.25, 0.5), (0.75, 0.5), (0.68, 0.9), (0.32, 0.9)]), ("ring", (0.5, 0.45), 0.28, 0.04),
            ("lineR", [(0.6, 0.35), (0.92, 0.1)], 0.035)]
def _two_chairs():
    def chair(cx):
        return [("poly", [(cx - 0.12, 0.2), (cx + 0.12, 0.2), (cx + 0.12, 0.5), (cx - 0.12, 0.5)]),
                ("poly", [(cx - 0.14, 0.5), (cx + 0.14, 0.5), (cx + 0.14, 0.62), (cx - 0.14, 0.62)]),
                ("line", [(cx - 0.1, 0.62), (cx - 0.1, 0.92)], 0.03), ("line", [(cx + 0.1, 0.62), (cx + 0.1, 0.92)], 0.03)]
    return chair(0.25) + chair(0.75)
def _handshake():
    """два рукава с манжетами и два кулака (кружки), сомкнутые по центру — читаемое рукопожатие
    (его слово 29.12, 4-й круг: прежние версии не читались — бабочка/лента)."""
    return [("poly", [(0.0, 0.40), (0.42, 0.40), (0.42, 0.60), (0.0, 0.60)]),      # левый рукав
            ("poly", [(1.0, 0.40), (0.58, 0.40), (0.58, 0.60), (1.0, 0.60)]),      # правый рукав
            ("lineR", [(0.30, 0.40), (0.30, 0.60)], 0.03),                         # манжета слева (красная полоса)
            ("lineR", [(0.70, 0.40), (0.70, 0.60)], 0.03),                         # манжета справа
            ("circle", (0.40, 0.50), 0.16),                                       # левый кулак
            ("circle", (0.60, 0.50), 0.16),                                       # правый кулак (внахлёст по центру)
            ("lineD", [(0.5, 0.36), (0.5, 0.64)], 0.015)]                          # стык по центру
def _plane():
    return [("poly", [(0.05, 0.5), (0.3, 0.44), (0.95, 0.47), (0.95, 0.53), (0.3, 0.56)]),
            ("poly", [(0.4, 0.47), (0.55, 0.1), (0.62, 0.1), (0.52, 0.47)]), ("poly", [(0.4, 0.53), (0.55, 0.9), (0.62, 0.9), (0.52, 0.53)])]
def _border_post():
    return [("poly", [(0.4, 0.1), (0.6, 0.1), (0.6, 0.9), (0.4, 0.9)])] + \
           [("polyR", [(0.4, 0.14 + i * 0.16), (0.6, 0.14 + i * 0.16), (0.6, 0.22 + i * 0.16), (0.4, 0.22 + i * 0.16)]) for i in range(3)]
def _barrier():
    return [("poly", [(0.05, 0.3), (0.95, 0.42), (0.95, 0.52), (0.05, 0.4)])] + \
           [("polyR", [0.1 + i * 0.3, 0.3 + i * 0.038]) for i in []] + \
           [("circle", (0.08, 0.55), 0.07), ("line", [(0.08, 0.55), (0.08, 0.95)], 0.05)]
def _film_reel():
    return [("circle", (0.32, 0.5), 0.32), ("circle", (0.68, 0.5), 0.32), ("circleD", (0.32, 0.5), 0.1), ("circleD", (0.68, 0.5), 0.1), ("line", [(0.32, 0.82), (0.68, 0.82)], 0.035)]
def _paper_sheet():
    return [("poly", [(0.15, 0.08), (0.85, 0.08), (0.85, 0.92), (0.15, 0.92)])] + [("lineD", [(0.26, 0.26 + i * 0.14), (0.74, 0.26 + i * 0.14)], 0.03) for i in range(4)]
def _question_mark():
    # «?» — крюк ломаной линией + точка (был пустым пятном на листе иконок, 29.12, 3-й круг)
    return [("line", [(0.3, 0.3), (0.34, 0.14), (0.56, 0.08), (0.74, 0.2), (0.76, 0.4), (0.58, 0.54), (0.52, 0.64)], 0.1),
            ("circleR", (0.5, 0.84), 0.07)]
def _chessboard():
    cells = []
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0: cells.append(("poly", [(0.1 + c * 0.2, 0.1 + r * 0.2), (0.3 + c * 0.2, 0.1 + r * 0.2), (0.3 + c * 0.2, 0.3 + r * 0.2), (0.1 + c * 0.2, 0.3 + r * 0.2)]))
    return cells + [("polyR", [(0.42, 0.42), (0.58, 0.42), (0.6, 0.58), (0.4, 0.58)])]
FLAG_PALETTE = [(204, 34, 30), (40, 92, 200), (230, 190, 40), (46, 140, 70), (230, 120, 30), (180, 180, 186)]
def _flags_row():
    """ряд из 6 вымпелов разных цветов на флагштоках (решение режиссёра 29.12, 6-й круг, п.1)."""
    shapes = []
    for i in range(6):
        cx = 0.05 + i * 0.173
        shapes.append(("line", [(cx, 0.08), (cx, 0.92)], 0.02))
        shapes.append(("polyF%d" % i, [(cx, 0.12), (cx + 0.13, 0.26), (cx, 0.4)]))
    return shapes
def _people_row():
    """4 силуэта в костюмах в ряд (решение режиссёра 29.12, 6-й круг, п.1)."""
    shapes = []
    for i in range(4):
        cx = 0.15 + i * 0.233
        shapes.append(("circle", (cx, 0.2), 0.085))
        shapes.append(("poly", [(cx - 0.09, 0.32), (cx + 0.09, 0.32), (cx + 0.12, 0.88), (cx - 0.12, 0.88)]))
        shapes.append(("lineR", [(cx, 0.32), (cx, 0.5)], 0.018))
    return shapes
def _archive_box():
    return [("poly", [(0.1, 0.35), (0.9, 0.35), (0.9, 0.9), (0.1, 0.9)]), ("polyD", [(0.04, 0.2), (0.96, 0.2), (0.9, 0.35), (0.1, 0.35)]),
            ("lineR", [(0.42, 0.55), (0.58, 0.55)], 0.05)]
def _magnifier():
    return [("ring", (0.42, 0.42), 0.3, 0.07), ("line", [(0.64, 0.64), (0.92, 0.92)], 0.1)]
def _typewriter():
    return [("poly", [(0.08, 0.5), (0.92, 0.5), (0.92, 0.8), (0.08, 0.8)]), ("polyD", [(0.15, 0.3), (0.85, 0.3), (0.92, 0.5), (0.08, 0.5)])] + \
           [("circleR", (0.2 + i * 0.12, 0.65), 0.035) for i in range(6)]
def _book():
    return [("poly", [(0.12, 0.1), (0.88, 0.1), (0.88, 0.9), (0.12, 0.9)]), ("polyR", [(0.12, 0.1), (0.27, 0.1), (0.27, 0.9), (0.12, 0.9)]),
            ("lineD", [(0.37, 0.32), (0.78, 0.32)], 0.07), ("lineD", [(0.37, 0.48), (0.78, 0.48)], 0.055)]
def _calendar():
    return [("poly", [(0.1, 0.2), (0.9, 0.2), (0.9, 0.9), (0.1, 0.9)]), ("polyR", [(0.1, 0.2), (0.9, 0.2), (0.9, 0.35), (0.1, 0.35)])] + \
           [("circleD", (0.25 + i * 0.17, 0.55), 0.04) for i in range(4)]
def _mic():
    return [("poly", [(0.4, 0.1), (0.6, 0.1), (0.6, 0.5), (0.4, 0.5)]), ("ring", (0.5, 0.5), 0.2, 0.04), ("line", [(0.5, 0.7), (0.5, 0.9)], 0.04)]
def _dial_face():
    return [("ring", (0.5, 0.5), 0.4, 0.05)] + [("line", [(0.5 + 0.32 * math.cos(a), 0.5 + 0.32 * math.sin(a)), (0.5 + 0.4 * math.cos(a), 0.5 + 0.4 * math.sin(a))], 0.025) for a in (i * math.pi / 6 for i in range(12))] + \
           [("lineR", [(0.5, 0.5), (0.5, 0.24)], 0.035)]
def _weapons_crate():
    """деревянный ящик: доски (горизонтальные планки), диагональные укрепления по углам, тёмный
    трафарет-маркировка — было похоже на конверт с красной печатью (B11_116_2/B12_123_2, 6-й круг)."""
    shapes = [("poly", [(0.06, 0.28), (0.94, 0.28), (0.94, 0.92), (0.06, 0.92)])]
    for i in range(1, 4):
        yy = 0.28 + (0.92 - 0.28) * i / 4
        shapes.append(("lineD", [(0.06, yy), (0.94, yy)], 0.018))
    shapes.append(("lineD", [(0.06, 0.28), (0.3, 0.92)], 0.02))
    shapes.append(("lineD", [(0.94, 0.28), (0.7, 0.92)], 0.02))
    shapes.append(("polyD", [(0.34, 0.46), (0.66, 0.46), (0.66, 0.58), (0.34, 0.58)]))
    return shapes
def _wall():
    """кирпичная стена с проёмом справа (была «три белых бруска» — рисунок кирпичей терялся,
    B12_129_1, 6-й круг)."""
    bricks = []; rows, cols, open_from = 4, 5, 3
    for r in range(rows):
        off = 0.0 if r % 2 == 0 else 0.1
        for c in range(cols):
            if c >= open_from: continue   # проём справа
            x0 = off + c * 0.2 - 0.02; x1 = off + c * 0.2 + 0.18
            if x1 <= 0.02 or x0 >= 0.98: continue
            bricks.append(("poly", [(max(0.02, x0), 0.1 + r * 0.2), (min(0.98, x1), 0.1 + r * 0.2),
                                     (min(0.98, x1), 0.28 + r * 0.2), (max(0.02, x0), 0.28 + r * 0.2)]))
    return bricks
def _vote_against():
    return [("ring", (0.3, 0.5), 0.2, 0.05), ("ring", (0.7, 0.5), 0.2, 0.05), ("lineR", [(0.2, 0.4), (0.4, 0.6)], 0.04), ("lineR", [(0.4, 0.4), (0.2, 0.6)], 0.04)]
def _newspaper_line():
    return [("poly", [(0.08, 0.4), (0.92, 0.4), (0.92, 0.6), (0.08, 0.6)]), ("lineD", [(0.14, 0.5), (0.86, 0.5)], 0.06)]
def _weights():
    """две гири разного размера: круглое тело с плоским низом, дужка сверху (его слово 29.12,
    4-й круг — прежние два шара на палках не читались как гири)."""
    def giryu(cx, r):
        return [("poly", [(cx - r * 0.95, 0.58), (cx + r * 0.95, 0.58), (cx + r * 0.75, 0.94), (cx - r * 0.75, 0.94)]),
                ("circleD", (cx, 0.56), r * 0.8),
                ("ring", (cx, 0.40), r * 0.42, 0.045)]
    return giryu(0.28, 0.26) + giryu(0.70, 0.17)
def _head_silhouette():
    return [("circle", (0.5, 0.35), 0.24), ("poly", [(0.26, 0.6), (0.74, 0.6), (0.82, 0.95), (0.18, 0.95)])]
def _person_rising():
    return [("circle", (0.5, 0.18), 0.1), ("poly", [(0.36, 0.3), (0.64, 0.3), (0.6, 0.6), (0.4, 0.6)]), ("lineR", [(0.4, 0.6), (0.3, 0.9)], 0.05), ("lineR", [(0.6, 0.6), (0.7, 0.9)], 0.05)]
def _nameplate_empty():
    return [("poly", [(0.08, 0.35), (0.92, 0.35), (0.92, 0.65), (0.08, 0.65)]), ("lineD", [(0.2, 0.5), (0.8, 0.5)], 0.03)]
def _lock():
    return [("ring", (0.5, 0.35), 0.18, 0.06), ("poly", [(0.25, 0.42), (0.75, 0.42), (0.75, 0.9), (0.25, 0.9)]), ("circleR", (0.5, 0.62), 0.07)]
def _bell():
    return [("poly", [(0.25, 0.75), (0.75, 0.75), (0.68, 0.25), (0.32, 0.25)]), ("circleR", (0.5, 0.18), 0.06), ("lineD", [(0.4, 0.82), (0.6, 0.82)], 0.05)]
def _comment_bubble():
    return [("poly", [(0.08, 0.15), (0.92, 0.15), (0.92, 0.7), (0.45, 0.7), (0.28, 0.92), (0.32, 0.7), (0.08, 0.7)])]
# ПРАВКИ-1 разд. Б/IKON: 4 новых простых иконки по описанию (question_mark как общая заглушка
# запрещён — эти рисуются отдельно, не "ближайшая из набора").
def _price_tag():
    return [("poly", [(0.12, 0.45), (0.5, 0.12), (0.88, 0.45), (0.88, 0.88), (0.12, 0.88)]),
            ("circleR", (0.5, 0.3), 0.05),
            ("line", [(0.72, 0.6), (0.72, 0.25)], 0.06), ("line", [(0.6, 0.38), (0.72, 0.22), (0.84, 0.38)], 0.06)]
def _crane():
    return [("line", [(0.2, 0.92), (0.2, 0.15)], 0.045), ("line", [(0.2, 0.92), (0.4, 0.92)], 0.045),
            ("line", [(0.2, 0.2), (0.85, 0.35)], 0.045), ("line", [(0.2, 0.3), (0.55, 0.42)], 0.03),
            ("lineD", [(0.78, 0.37), (0.78, 0.6)], 0.03), ("circleD", (0.78, 0.64), 0.04)]
def _trowel():
    return [("poly", [(0.25, 0.15), (0.85, 0.5), (0.25, 0.55)]), ("line", [(0.25, 0.35), (0.06, 0.9)], 0.06)]
def _scaffolding():
    shapes = [("line", [(0.12, 0.1), (0.12, 0.9)], 0.04), ("line", [(0.5, 0.1), (0.5, 0.9)], 0.04),
              ("line", [(0.88, 0.1), (0.88, 0.9)], 0.04)]
    for i in range(4):
        yy = 0.18 + i * 0.22
        shapes.append(("lineD", [(0.12, yy), (0.88, yy)], 0.03))
    shapes.append(("lineD", [(0.12, 0.1), (0.5, 0.9)], 0.02))
    shapes.append(("lineD", [(0.5, 0.1), (0.88, 0.9)], 0.02))
    return shapes


ICONS = {"flag_rf": _flag_rf, "flag_usa": _flag_usa, "arrow_hand": _arrow_hand, "clock_midnight": _clock_midnight,
         "glass_whole": _glass_whole, "glass_cracked": _glass_cracked, "stamp_forbidden": _stamp_forbidden,
         "scales": _scales, "ballot_box": _ballot_box, "folder": _folder, "gavel": _gavel, "nato_star": _nato_star,
         "pen_sign": _pen_sign, "inkwell": _inkwell, "two_chairs": _two_chairs, "handshake": _handshake, "plane": _plane,
         "border_post": _border_post, "barrier": _barrier, "film_reel": _film_reel, "paper_sheet": _paper_sheet,
         "question_mark": _question_mark, "chessboard": _chessboard, "archive_box": _archive_box, "magnifier": _magnifier,
         "typewriter": _typewriter, "book": _book, "calendar": _calendar, "mic": _mic, "dial_face": _dial_face,
         "weapons_crate": _weapons_crate, "wall": _wall, "vote_against": _vote_against, "newspaper_line": _newspaper_line,
         "weights": _weights, "head_silhouette": _head_silhouette, "person_rising": _person_rising,
         "nameplate_empty": _nameplate_empty, "lock": _lock, "bell": _bell, "comment_bubble": _comment_bubble,
         "flags_row": _flags_row, "people_row": _people_row,
         "price_tag": _price_tag, "crane": _crane, "trowel": _trowel, "scaffolding": _scaffolding}


def _star(cx, cy, r, s):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(((cx + rr * math.cos(a)) * s, (cy + rr * math.sin(a)) * s))
    return pts


_cache = {}
def sprite(name, size=64, color=C.WHITE, accent=C.RED, ang=0.0):
    """спрайт иконки: силуэт + тень + свечение, кэш; ang — поворот (градусы)"""
    if name == "nato_star" and accent == C.RED: accent = NATO_BLUE   # круг синий, не красный (29.12, 4-й круг)
    key = (name, size, color, accent, round(ang, 1))
    if key in _cache: return _cache[key]
    if name not in ICONS: raise SystemExit("IKON9: нет такой иконки %r (см. ICONS в ikon13.py)" % name)
    s = SS; pad = int(size * 0.35); box = (size + 2 * pad) * s
    im = Image.new("RGBA", (box, box), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    outline = (STYLE == "outline" and name not in FILLED); lw = max(2, int(size * 0.055 * s))
    def P(x, y): return ((pad + x * size) * s, (pad + y * size) * s)
    for item in ICONS[name]():
        if len(item) < 2 or not item[1]: continue
        kind = item[0]
        if len(kind) >= 2 and kind[-2] == "F" and kind[-1].isdigit():   # F0..F5 — палитра flags_row (п.1, 6-й круг)
            col = FLAG_PALETTE[int(kind[-1]) % len(FLAG_PALETTE)]; base = kind[:-2]
        else:
            col = accent if kind.endswith("R") else ((60, 60, 66) if kind.endswith("D") else color); base = kind.rstrip("RD")
        if outline and kind.endswith("D") and not (len(kind) >= 2 and kind[-2] == "F" and kind[-1].isdigit()):
            continue   # тёмные детали-контрасты (поверх заливки) в режиме контур пропускаем — тёмная линия на тёмном фоне не видна
        if base == "poly":
            if outline: pts = [P(*pp) for pp in item[1]]; d.line(pts + [pts[0]], fill=col + (255,), width=lw, joint="curve")
            else: d.polygon([P(*pp) for pp in item[1]], fill=col + (255,))
        elif base == "circle":
            cx, cy = P(*item[1]); r = item[2] * size * s
            if outline: d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col + (255,), width=lw)
            else: d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
        elif base == "ring":
            cx, cy = P(*item[1]); r = item[2] * size * s
            w_ring = max(lw, int(item[3] * size * s)) if outline else max(1, int(item[3] * size * s))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col + (255,), width=w_ring)
        elif base == "line":
            w_line = max(lw, int(item[2] * size * s)) if outline else max(1, int(item[2] * size * s))
            d.line([P(*p) for p in item[1]], fill=col + (255,), width=w_line, joint="curve")
        elif base == "star":
            cx, cy = item[1]; pts = _star(pad + cx * size, pad + cy * size, item[2] * size, s)
            if outline: d.line(pts + [pts[0]], fill=col + (255,), width=lw, joint="curve")
            else: d.polygon(pts, fill=col + (255,))
    bbox = im.getbbox()   # многие силуэты рисуются не на весь квадрат (флаги/папка/весы/гиря и
    # т.п. занимали по факту 45-65% высоты «size») — иконка выглядела мельче заявленного size на
    # пробах (жалоба повторялась 4 круга подряд — предыдущая версия этого фикса сама была с багом:
    # увеличенное содержимое composite'илось НАЗАД на канву СТАРОГО размера и обрезалось по её
    # границе, так что видимый размер фактически не менялся). Теперь масштабируем ВЕСЬ холст
    # целиком (im.resize) — отступы вокруг силуэта растут вместе с ним, обрезки нет, итоговый
    # спрайт (после финального /s) получается физически крупнее.
    if bbox:
        bw_ink = bbox[2] - bbox[0]; bh_ink = bbox[3] - bbox[1]
        target = size * s * 0.88
        fit_scale = min(2.6, target / max(bw_ink, bh_ink, 1))
        # измерено по факту (таблица bbox, 6-й круг): после изотропного масштаба БОЛЬШАЯ сторона
        # верно выходит на ~200px, но у вытянутых силуэтов (рукопожатие, микрофон, погранстолб,
        # весы-табличка) МЕНЬШАЯ сторона остаётся тонкой по рисунку — требование «обе стороны
        # ≥180px» для них одним изотропным масштабом не выполнить; доращиваем меньшую сторону
        # отдельно (лёгкое неизотропное растяжение, не больше чем до пола 0.82*size).
        floor = size * s * 0.91
        sx = fit_scale if bw_ink * fit_scale >= floor else floor / max(bw_ink, 1)
        sy = fit_scale if bh_ink * fit_scale >= floor else floor / max(bh_ink, 1)
        if abs(sx - 1.0) > 0.04 or abs(sy - 1.0) > 0.04:
            new_w = max(1, int(im.size[0] * sx)); new_h = max(1, int(im.size[1] * sy))
            im = im.resize((new_w, new_h), Image.LANCZOS)
    if abs(ang) > 90:
        im = im.transpose(Image.FLIP_LEFT_RIGHT); ang = ang - 180 if ang > 0 else ang + 180
    if abs(ang) > 0.1: im = im.rotate(ang, Image.BICUBIC)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 160), (0, 0, im.size[0], im.size[1]), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(4 * s))
    gl = im.filter(ImageFilter.GaussianBlur(6 * s)); gl = C.alpha(gl, 0.55)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (3 * s, 5 * s)); out.alpha_composite(gl); out.alpha_composite(im)
    out = out.resize((out.size[0] // s, out.size[1] // s), Image.LANCZOS); _cache[key] = out; return out


def _chessboard_regroup(x, y, size, t, k):
    """фигуры двух цветов за 1с переставляются на одну сторону доски (решение режиссёра 29.12,
    6-й круг, п.10) — не кэшируемый спрайт (живая покадровая перестановка), своя отрисовка."""
    s = SS; box = max(8, int(size))
    im = Image.new("RGBA", (box * s, box * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cell = box * s / 4.0
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0: d.rectangle([c * cell, r * cell, (c + 1) * cell, (r + 1) * cell], fill=(60, 60, 66, 255))
    frac = C.out_cubic(C.clamp(t / 1.0))
    whites = [(0, 0), (0, 2), (1, 1), (1, 3)]; blacks = [(2, 0), (2, 2), (3, 1), (3, 3)]
    for group, col, outl in ((whites, (240, 238, 234, 255), (20, 20, 22, 255)), (blacks, (30, 28, 26, 255), C.RED + (255,))):
        side_c = 0 if group is whites else 3
        for i, (r0, c0) in enumerate(group):
            rr = r0 + (i - r0) * frac; cc = c0 + (side_c - c0) * frac
            cx, cy = (cc + 0.5) * cell, (rr + 0.5) * cell
            d.ellipse([cx - cell * 0.32, cy - cell * 0.32, cx + cell * 0.32, cy + cell * 0.32], fill=col, outline=outl, width=max(1, int(2 * s)))
    im = im.resize((box, box), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(C.alpha(im, k), (int(x - box / 2), int(y - box / 2)))
    return lay


# ── движение: duga (дуга-перелёт на месте), posadka (посадка/приземление), puls (пульс), pryzhok
# (подскок), padenie (падение сверху) — п.1 задания; плюс arc/march/land, как у f005/f011 (перелёт
# между точками карты, колонна, высадка)
def ikon(name, k, x, y, size=120, color=C.WHITE, accent=C.RED, ang=0.0, anim="puls", t=0.0):
    """иконка в точке (x, y), k — появление 0→1. anim определяет движение В КАЖДОМ кадре (п.1: «с движением»)."""
    if k <= 0: return None
    if name == "chessboard" and anim == "regroup":
        return _chessboard_regroup(x, y, size, t, C.clamp(k))
    kk = C.out_back(C.clamp(k))
    if anim == "duga":
        dy = -40 * math.sin(t * 2.3)
    elif anim == "posadka":
        dy = max(0.0, (1 - kk)) * -260
    elif anim == "pryzhok":
        dy = -abs(math.sin(t * 3.2)) * 26
    elif anim == "padenie":
        dy = max(0.0, (1 - kk)) * -320
    else:  # puls — иконка стоит, дышит масштабом
        dy = 0.0
    sc = (0.6 + 0.4 * kk) * (1 + (0.07 * math.sin(t * 5) if anim == "puls" else 0.0))
    sz = max(8, int(size * sc))
    sp = sprite(name, sz, color, accent, ang)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(sp, (int(x - sp.size[0] / 2), int(y - sp.size[1] / 2 + dy)))
    return C.alpha(lay, C.clamp(k * 3))


def fly(name, k, p0, p1, size=96, arc=0.25, color=C.WHITE, accent=C.RED, tilt=True, trail=False):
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


def column(name, k, p0, p1, n=5, size=64, gap=0.12, color=C.WHITE, accent=C.RED):
    if k <= 0: return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x0, y0 = p0; x1, y1 = p1
    for i in range(n):
        u = C.clamp(k - i * gap)
        if u <= 0: continue
        sp = sprite(name, size, color, accent); x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
        lay.alpha_composite(sp, (int(x - sp.size[0] / 2), int(y - sp.size[1] / 2)))
    return lay


if __name__ == "__main__":
    print("иконок:", len(ICONS), sorted(ICONS))
