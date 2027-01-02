#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «СССР вернётся» — dvumernoe.py (ПРАВКИ-1, раздел Б). Настоящие 2D-рисунки вместо
текстовых заглушек («РУКА ОБВОДИТ НА ЛИСТ», «СЧЁТЧИК ДНЕЙ» и т.п. — технический текст в
кадре, брак). Стиль канала: белые линии 3px, графитовые плашки #1c1e22 альфа 0,85, красный
#c8102e только акцентом, шрифт — тот же, что у строки пластин (tablo._font, Oswald).

Каждая функция — args, t (0..1 прогресс плана) -> RGBA PIL.Image на холсте CANVAS_W×CANVAS_H,
который caller (shot13.ov_2d) масштабирует в окно ≤55% кадра и кладёт в поля 96/54, в зоне,
противоположной PLASHKA/CAP.
"""
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tablo as TB

CANVAS_W, CANVAS_H = 860, 520
GRAPHITE = (0x1c, 0x1e, 0x22)
GRAPHITE2 = (0x26, 0x29, 0x2e)
RED = (0xc8, 0x10, 0x2e)
WHITE = (236, 236, 240)
LINE_W = 3


def _font(size):
    return TB._font(max(4, int(size)))


def _canvas():
    return Image.new('RGBA', (CANVAS_W, CANVAS_H), (0, 0, 0, 0))


def _plate(d, box, alpha=0.85, fill=GRAPHITE):
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0, x1, y1], fill=fill + (int(255 * alpha),))


def _text(d, xy, text, size, color=WHITE, anchor='la'):
    d.text(xy, text, font=_font(size), fill=color + (255,), anchor=anchor)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def out_cubic(k):
    k = clamp(k)
    return 1 - (1 - k) ** 3


# ───────────────────────────────────────── 1. отрывной календарь
def kalendar_list(t, n_top, n_under):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h = 340, int(CANVAS_H * 0.5)
    x0, y0 = (CANVAS_W - w) // 2, (CANVAS_H - h) // 2
    _plate(d, (x0, y0, x0 + w, y0 + h))
    d.rectangle([x0, y0, x0 + w, y0 + 56], fill=RED + (255,))
    k = out_cubic(clamp(t / 0.7))
    ang = -80 * k
    leaf = Image.new('RGBA', (w, h // 2 + 56), (0, 0, 0, 0))
    ld = ImageDraw.Draw(leaf)
    ld.rectangle([0, 0, w, 56], fill=RED + (255,))
    ld.rectangle([0, 56, w, h // 2 + 56], fill=GRAPHITE2 + (255,))
    ImageDraw.Draw(leaf).text((w // 2, 56 + (h // 2) // 2), str(n_top), font=_font(96),
                               fill=WHITE + (255,), anchor='mm')
    if k < 0.98:
        leaf2 = leaf.rotate(ang, center=(w // 2, 0), expand=False, resample=Image.BICUBIC)
        leaf2 = leaf2.copy(); a = leaf2.split()[3].point(lambda v: int(v * (1 - k)))
        leaf2.putalpha(a)
        im.alpha_composite(leaf2, (x0, y0))
    _text(d, (x0 + w // 2, y0 + 56 + (h // 2) // 2), str(n_under), 96, anchor='mm')
    return im


# ───────────────────────────────────────── 2. обводка документа
def ruka_obvodit(t, doc_img=None, ellipse=(0.3, 0.3, 0.7, 0.6)):
    im = _canvas()
    if doc_img is not None:
        dd = doc_img.convert('RGBA').resize((CANVAS_W, CANVAS_H))
        im.alpha_composite(dd)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = (ellipse[0] * CANVAS_W, ellipse[1] * CANVAS_H,
                      ellipse[2] * CANVAS_W, ellipse[3] * CANVAS_H)
    k = clamp(t / 0.6)
    steps = max(2, int(120 * k))
    for i in range(steps):
        a0 = -90 + 360 * (i / 120.0)
        a1 = -90 + 360 * ((i + 1) / 120.0)
        d.arc([x0, y0, x1, y1], a0, a1, fill=RED + (255,), width=6)
    return im


# ───────────────────────────────────────── 3. счётчик дней
def schetchik_dney(t, nums=(4, 100, 1000), stop=None):
    im = _canvas(); d = ImageDraw.Draw(im)
    target = stop if stop is not None else nums[-1]
    kk = clamp(t / 0.85)
    eased = kk * kk * (3 - 2 * kk)
    cur = int(1 + eased * (target - 1))
    label = "ДЕНЬ %d" % cur
    strip = TB.stroka_plastin(label.upper(), 0, 0, int(CANVAS_H * 0.3), t, max_cells=10)
    im.alpha_composite(strip, ((CANVAS_W - strip.width) // 2, (CANVAS_H - strip.height) // 2))
    return im


# ───────────────────────────────────────── 4. таблица сверки
def tablica_sverki(t, rows=None, filled=False):
    rows = rows or [("ВЕСНОЙ", "политик без власти"), ("2024", "противник"),
                     ("2025", "листок"), ("2037", "строитель")]
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h = 760, 420
    x0, y0 = (CANVAS_W - w) // 2, (CANVAS_H - h) // 2
    _plate(d, (x0, y0, x0 + w, y0 + h))
    col_w = w // 2
    _text(d, (x0 + col_w * 0.5, y0 + 20), "СРОК", 34, anchor='ma')
    _text(d, (x0 + col_w * 1.5, y0 + 20), "КТО НАЗВАЛ", 34, anchor='ma')
    d.line([(x0 + col_w, y0 + 10), (x0 + col_w, y0 + h - 10)], fill=WHITE + (180,), width=2)
    row_h = (h - 70) / 4
    for i, (a, b) in enumerate(rows):
        ry = y0 + 70 + i * row_h
        d.line([(x0 + 10, ry), (x0 + w - 10, ry)], fill=WHITE + (90,), width=1)
        show = filled and (t > (i + 1) * 0.2)
        if show:
            _text(d, (x0 + col_w * 0.5, ry + row_h / 2), a, 30, anchor='mm')
            _text(d, (x0 + col_w * 1.5, ry + row_h / 2), b, 26, anchor='mm')
        else:
            pulse = 0.5 + 0.5 * math.sin(t * 8 + i)
            col = tuple(int(c) for c in WHITE)
            _text(d, (x0 + w / 2, ry + row_h / 2), "?", int(30 + 6 * pulse),
                  color=col if not filled else GRAPHITE2, anchor='mm')
    return im


# ───────────────────────────────────────── 5. список печатной машинкой
def spisok_pechat(t, items):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h = 760, 80 + 60 * len(items)
    x0, y0 = (CANVAS_W - w) // 2, (CANVAS_H - h) // 2
    _plate(d, (x0, y0, x0 + w, y0 + h))
    total_chars = sum(len(s) for s in items)
    chars_shown = int(t * 30 * max(0.6, 1.0))
    shown = 0
    for i, line in enumerate(items):
        remain = max(0, chars_shown - shown)
        seg = line[:remain]
        cursor = "_" if remain < len(line) and (int(t * 4) % 2 == 0) else ""
        _text(d, (x0 + 30, y0 + 30 + i * 60), seg + cursor, 32)
        shown += len(line)
    return im


# ───────────────────────────────────────── 6. две графы
def dve_grafy(t, a, b, va, vb):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h = 700, 260
    x0, y0 = (CANVAS_W - w) // 2, (CANVAS_H - h) // 2
    k = out_cubic(clamp(t / 0.4)); scale = 1.3 - 0.3 * k
    for i, (title, val) in enumerate(((a, va), (b, vb))):
        cx = x0 + w * (0.25 + 0.5 * i)
        _plate(d, (cx - 150, y0, cx + 150, y0 + h))
        _text(d, (cx, y0 + 40), title, 30, anchor='ma')
        ok = bool(val)
        sym = "✓" if ok else "—"
        col = WHITE if ok else RED
        _text(d, (cx, y0 + h * 0.65), sym, int(90 * scale), color=col, anchor='mm')
    return im


# ───────────────────────────────────────── 7. весы
def vesy(t, left, right):
    im = _canvas(); d = ImageDraw.Draw(im)
    cx, cy = CANVAS_W // 2, int(CANVAS_H * 0.35)
    ang = 12 * math.sin(t * 2 * math.pi * 0.4)
    d.line([(cx, cy - 120), (cx, cy)], fill=WHITE + (255,), width=LINE_W)
    L = 220
    lx = cx - L * math.cos(math.radians(ang)); ly = cy - L * math.sin(math.radians(ang))
    rx = cx + L * math.cos(math.radians(ang)); ry = cy + L * math.sin(math.radians(ang))
    d.line([(lx, ly), (rx, ry)], fill=WHITE + (255,), width=LINE_W)
    for (px, py, label) in ((lx, ly, left), (rx, ry, right)):
        d.arc([px - 50, py + 10, px + 50, py + 90], 0, 180, fill=WHITE + (255,), width=LINE_W)
        _text(d, (px, py + 110), label, 28, anchor='ma')
    return im


# ───────────────────────────────────────── 8. шкала 0-100
def shkala(t, marks, active=None):
    im = _canvas(); d = ImageDraw.Draw(im)
    x0, x1 = 80, CANVAS_W - 80
    y = CANVAS_H * 0.55
    d.line([(x0, y), (x1, y)], fill=WHITE + (255,), width=LINE_W)
    for i in range(11):
        xx = x0 + (x1 - x0) * i / 10
        d.line([(xx, y - 10), (xx, y + 10)], fill=WHITE + (200,), width=2)
        _text(d, (xx, y + 16), str(i * 10), 18, anchor='ma')
    for i, (val, label) in enumerate(marks):
        xx = x0 + (x1 - x0) * clamp(val / 100.0)
        above = i % 2 == 0
        pulse = active == label
        r = 12 + (4 if pulse else 0) * abs(math.sin(t * 6))
        d.ellipse([xx - r, y - r, xx + r, y + r], fill=RED + (255,))
        ty = y - 34 if above else y + 34
        _text(d, (xx, ty), label, 22, anchor='mm')
    return im


# ───────────────────────────────────────── 9. секундомер
def sekundomer(t, sec):
    im = _canvas(); d = ImageDraw.Draw(im)
    cx, cy, r = CANVAS_W // 2, int(CANVAS_H * 0.40), 140
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=WHITE + (255,), width=LINE_W)
    for i in range(12):
        a = math.radians(i * 30)
        d.line([(cx + (r - 14) * math.sin(a), cy - (r - 14) * math.cos(a)),
                (cx + r * math.sin(a), cy - r * math.cos(a))], fill=WHITE + (200,), width=2)
    cur = clamp(t) * sec
    a = math.radians((cur % 60) / 60 * 360)
    d.line([(cx, cy), (cx + (r - 20) * math.sin(a), cy - (r - 20) * math.cos(a))],
           fill=RED + (255,), width=5)
    strip = TB.stroka_plastin("%.1f" % cur, 0, 0, int(CANVAS_H * 0.16), t, max_cells=6)
    im.alpha_composite(strip, ((CANVAS_W - strip.width) // 2, cy + r + 20))
    return im


# ───────────────────────────────────────── 10. сложение столбиком
def slozhenie(t, a, b, s):
    im = _canvas(); d = ImageDraw.Draw(im)
    x0 = CANVAS_W // 2 - 140
    y0 = CANVAS_H // 2 - 140
    lines = ["%d" % a, "+ %d" % b]
    for i, ln in enumerate(lines):
        if t > i * 0.3:
            _text(d, (x0 + 260, y0 + i * 80), ln, 56, anchor='ra')
    if t > 0.6:
        d.line([(x0, y0 + 160), (x0 + 260, y0 + 160)], fill=WHITE + (255,), width=LINE_W)
    if t > 0.75:
        _text(d, (x0 + 260, y0 + 180), "%d" % s, 64, color=RED, anchor='ra')
    return im


# ───────────────────────────────────────── 11. две карточки
def dve_kartochki(t, texts):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h, gap = 320, 220, 40
    total = w * 2 + gap
    x0 = (CANVAS_W - total) // 2
    y0 = (CANVAS_H - h) // 2
    for i, txt in enumerate(texts[:2]):
        kk = out_cubic(clamp((t - i * 0.2) / 0.4))
        if kk <= 0:
            continue
        cx = x0 + i * (w + gap)
        cy = y0 + (1 - kk) * 200
        _plate(d, (cx, cy, cx + w, cy + h))
        mark = "?" if i == 1 else ""
        _text(d, (cx + w / 2, cy + h * 0.35), txt, 28, anchor='mm')
        if mark:
            _text(d, (cx + w / 2, cy + h * 0.72), mark, 48, color=RED, anchor='mm')
    return im


# ───────────────────────────────────────── 12. стена экранов
def stena_ekranov(t, n=12):
    import numpy as np
    im = _canvas(); d = ImageDraw.Draw(im)
    cols, rows = 4, 3
    pad = 14
    cw = (CANVAS_W - pad * (cols + 1)) / cols
    ch = (CANVAS_H - pad * (rows + 1)) / rows
    rng = TB.np.random if hasattr(TB, 'np') else None
    for i in range(min(n, cols * rows)):
        r, c = divmod(i, cols)
        x0 = pad + c * (cw + pad); y0 = pad + r * (ch + pad)
        noise = (np.random.rand(int(ch), int(cw), 3) * 255).astype('uint8')
        tile = Image.fromarray(noise, 'RGB').filter(__import__('PIL.ImageFilter', fromlist=['GaussianBlur']).GaussianBlur(20))
        im.alpha_composite(tile.convert('RGBA'), (int(x0), int(y0)))
        strip = TB.stroka_plastin("2026", 0, 0, int(ch * 0.25), t, max_cells=4)
        im.alpha_composite(strip, (int(x0 + cw / 2 - strip.width / 2), int(y0 + ch / 2 - strip.height / 2)))
    return im


# ───────────────────────────────────────── 13. телетайп
def teletayp(t, text):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h = 700, 140
    x0 = (CANVAS_W - w) // 2
    rise = out_cubic(clamp(t / 0.3)) * h
    y0 = CANVAS_H - rise
    _plate(d, (x0, y0, x0 + w, y0 + h))
    n_chars = int(clamp((t - 0.1) / 0.8) * len(text))
    _text(d, (x0 + 24, y0 + h / 2), text[:n_chars], 28, anchor='lm')
    return im


# ───────────────────────────────────────── 14. лента годов
def lenta_let(t, y0, y1):
    im = _canvas(); d = ImageDraw.Draw(im)
    y = CANVAS_H * 0.5
    n = 8
    span = y1 - y0
    off = t * 420
    x = -off
    i = 0
    while x < CANVAS_W + 140:
        yr = int(y0 + (span * ((x + off) / 420)) % max(1, span))
        _text(d, (x, y), str(yr), 48, anchor='mm')
        x += 140; i += 1
    d.line([(40, y + 50), (CANVAS_W - 40, y + 50)], fill=WHITE + (150,), width=2)
    return im


# ───────────────────────────────────────── 15. флажки
def flazhki(t, n=4, gasnut=True):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, gap = 90, 30
    total = n * w + (n - 1) * gap
    x0 = (CANVAS_W - total) // 2
    y0 = CANVAS_H // 2 - 60
    off_count = int(clamp(t) * n) if gasnut else 0
    for i in range(n):
        x = x0 + i * (w + gap)
        on = i >= off_count if gasnut else True
        col = RED if on else GRAPHITE2
        d.rectangle([x, y0, x + w, y0 + 120], fill=col + (255,), outline=WHITE + (180,), width=2)
    return im


# ───────────────────────────────────────── 16. бюллетень
def byulleten(t):
    im = _canvas(); d = ImageDraw.Draw(im)
    w, h = 560, 400
    x0, y0 = (CANVAS_W - w) // 2, (CANVAS_H - h) // 2
    _plate(d, (x0, y0, x0 + w, y0 + h), fill=(225, 219, 203))
    for i in range(4):
        ry = y0 + 60 + i * 80
        d.rectangle([x0 + 40, ry, x0 + 70, ry + 30], outline=GRAPHITE + (255,), width=3)
        d.line([(x0 + 90, ry + 22), (x0 + w - 40, ry + 22)], fill=GRAPHITE + (180,), width=2)
    return im


# ───────────────────────────────────────── 17. стрелки лучше/хуже
def strelki_luchshe_huzhe(t):
    im = _canvas(); d = ImageDraw.Draw(im)
    cx = CANVAS_W // 2
    k = out_cubic(clamp(t / 0.5))
    x1, x2 = cx - 180, cx + 180
    d.line([(x1, CANVAS_H * 0.6), (x1, CANVAS_H * 0.6 - 140 * k)], fill=WHITE + (255,), width=6)
    d.polygon([(x1 - 20, CANVAS_H * 0.6 - 140 * k), (x1 + 20, CANVAS_H * 0.6 - 140 * k), (x1, CANVAS_H * 0.6 - 180 * k)], fill=WHITE + (255,))
    _text(d, (x1, CANVAS_H * 0.6 + 20), "ЛУЧШЕ", 28, anchor='ma')
    d.line([(x2, CANVAS_H * 0.4), (x2, CANVAS_H * 0.4 + 140 * k)], fill=RED + (255,), width=6)
    d.polygon([(x2 - 20, CANVAS_H * 0.4 + 140 * k), (x2 + 20, CANVAS_H * 0.4 + 140 * k), (x2, CANVAS_H * 0.4 + 180 * k)], fill=RED + (255,))
    chair_h = 80 * k
    d.rectangle([x2 - 30, CANVAS_H * 0.78 - chair_h, x2 + 30, CANVAS_H * 0.78], fill=GRAPHITE2 + (255,))
    _text(d, (x2, CANVAS_H * 0.4 - 20), "ХУЖЕ", 28, anchor='ms')
    return im


# ───────────────────────────────────────── 18. линия времени / маятник
def liniya_vremeni(t, points, labels, center=None):
    im = _canvas(); d = ImageDraw.Draw(im)
    x0, x1 = 80, CANVAS_W - 80
    y = CANVAS_H * 0.5
    d.line([(x0, y), (x1, y)], fill=WHITE + (255,), width=LINE_W)
    n = len(points)
    for i, (val, lbl) in enumerate(zip(points, labels)):
        xx = x0 + (x1 - x0) * i / max(1, n - 1)
        d.ellipse([xx - 8, y - 8, xx + 8, y + 8], fill=RED + (255,))
        _text(d, (xx, y - 24), str(val), 26, anchor='ms')
        _text(d, (xx, y + 24), lbl, 22, anchor='mt')
    if center is not None:
        ang = 20 * math.sin(t * 2 * math.pi * 0.5)
        cx = x0 + (x1 - x0) * 0.5
        L = 100
        ex = cx + L * math.sin(math.radians(ang))
        ey = y - 60 + L * math.cos(math.radians(ang))
        d.line([(cx, y - 60), (ex, ey)], fill=WHITE + (255,), width=4)
    return im


# ───────────────────────────────────────── 19. линейка возраста
def lineyka_vozrasta(t):
    return liniya_vremeni(t, [1991, 2037], ["родился", "45 лет"], center=None)


# ───────────────────────────────────────── 20. 20 листков календаря
def listki_kalendarya20(t):
    n_shown = int(clamp(t) * 20)
    return kalendar_list(t % 1.0, 24 - n_shown % 20, 25 - n_shown % 20)


# ───────────────────────────────────────── 21. два флага
def dva_flaga(t):
    im = _canvas(); d = ImageDraw.Draw(im)
    k = out_cubic(clamp(t / 0.4))
    cx = CANVAS_W // 2
    # один большой по центру
    d.line([(cx, CANVAS_H * 0.85), (cx, CANVAS_H * 0.2)], fill=WHITE + (255,), width=6)
    d.rectangle([cx, CANVAS_H * 0.2, cx + 140, CANVAS_H * 0.2 + 90], fill=RED + (int(255 * k),))
    for side in (-1, 1):
        px = cx + side * 260
        d.line([(px, CANVAS_H * 0.85), (px, CANVAS_H * 0.35)], fill=WHITE + (255,), width=4)
        fx0, fx1 = sorted((px, px + side * 90))
        d.rectangle([fx0, CANVAS_H * 0.35, fx1, CANVAS_H * 0.35 + 60], fill=GRAPHITE2 + (int(255 * k),))
    return im


# ───────────────────────────────────────── диспетчер по ближайшему смыслу (БРИФ ПРАВКИ-1, п.Б)
FUNCTIONS = {
    'kalendar_list': kalendar_list, 'ruka_obvodit': ruka_obvodit, 'schetchik_dney': schetchik_dney,
    'tablica_sverki': tablica_sverki, 'spisok_pechat': spisok_pechat, 'dve_grafy': dve_grafy,
    'vesy': vesy, 'shkala': shkala, 'sekundomer': sekundomer, 'slozhenie': slozhenie,
    'dve_kartochki': dve_kartochki, 'stena_ekranov': stena_ekranov, 'teletayp': teletayp,
    'lenta_let': lenta_let, 'flazhki': flazhki, 'byulleten': byulleten,
    'strelki_luchshe_huzhe': strelki_luchshe_huzhe, 'liniya_vremeni': liniya_vremeni,
    'lineyka_vozrasta': lineyka_vozrasta, 'listki_kalendarya20': listki_kalendarya20,
    'dva_flaga': dva_flaga,
}
