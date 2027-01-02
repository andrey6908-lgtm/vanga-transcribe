#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Что такое ключевая ставка простыми словами» — 26 сцен, по одной на реплику.
Надписи — в texts.py. Сцена: функция (d, t, D) → словарь эффектов кадра.

ЗАМЫСЕЛ: ставка показана как кран на трубе с деньгами и как термостат страны.
Сначала труба ЦБ → банк → ты, потом тормоз против инфляции, потом цена этого тормоза,
потом обратный ход, и в финале весы: должник против вкладчика."""
import math, random
from engine import (W, H, S, CYAN, GOLD, RED, MINT, VIOLET, WHITE, GREY, font, clamp, ease_out, ease_in,
                    ease_io, ease_back, spring, seg, pulse, text, fit_font, wrap, kinetic, title_block,
                    lower_third, rr, circle, line, poly, arrow, money, counter, coin, human, house,
                    factory, crane, ticker, badge, cross, check, Particles, tsize)
from texts import T
import realnoe  # КОМБИ (БРИФ-КОМБИ.md): реальные вставки — только в перечисленных брифом точках
# Длительности окон местами увеличены против таблицы брифа (его замечание 02.01 после
# инфляции/ИИ): контрольный кадр proba_komb.py на 35%/70% длительности СЦЕНЫ не должен
# попадать в фазу затухания окна (видна рамка почти без картинки — читается как брак).
# Окно либо держится достаточно долго, чтобы оба контрольных кадра попали в его плато
# полной видимости, либо полностью гаснет заметно раньше первого контрольного кадра.

DUST = Particles(60, 5, "dust")
COINS = Particles(10, 19, "coin")


# ───────────────────────── детали этого ролика ─────────────────────────
def plate(d, cx, cy, txt, w=460, h=104, col=(16, 26, 54), accent=CYAN, a=255, size=40, sub=None):
    """Плашка с цветной полосой слева."""
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 16, fill=col + (a,))
    rr(d, (cx - w / 2, cy - h / 2, cx - w / 2 + 8, cy + h / 2), 4, fill=accent + (a,))
    d.text((cx * S, (cy - (18 if sub else 0)) * S), txt, font=fit_font(d, txt, w - 60, size, 800),
           anchor="mm", fill=WHITE + (a,))
    if sub:
        # гейт «налезание» (stavkak_proba, прогон 53309298830): «КРЕДИТ»/«НАКИДЫВАЕТ СВОЙ
        # ПРОЦЕНТ» в s07 задевали друг друга на 3,5% площади меньшего bbox — единственный
        # вызов plate(..., sub=...) во всём файле, правка зазора локальна и больше нигде не
        # применяется. Было cy-12/cy+26 (зазор 38px), стало cy-18/cy+34 (зазор 52px).
        d.text((cx * S, (cy + 34) * S), sub, font=fit_font(d, sub, w - 60, 26, 700), anchor="mm",
               fill=GREY + (a,))


def building(d, cx, cy, w=240, h=260, a=255, col=(44, 70, 128), label="", cols=5, dome=False):
    """Здание: банк или центральный банк (с колоннами, по желанию с куполом)."""
    rr(d, (cx - w / 2, cy - h, cx + w / 2, cy), 8, fill=col + (a,))
    poly(d, [(cx - w / 2 - 18, cy - h), (cx, cy - h - w * 0.28), (cx + w / 2 + 18, cy - h)],
         fill=(62, 94, 164, a))
    for i in range(cols):
        x = cx - w / 2 + w * (i + 0.5) / cols
        rr(d, (x - w * 0.045, cy - h * 0.78, x + w * 0.045, cy - h * 0.08), 4, fill=(96, 132, 206, a))
    if dome:
        circle(d, cx, cy - h - w * 0.28, w * 0.16, fill=GOLD + (a,))
    if label:
        f = fit_font(d, label, w + 80, 30, 800)
        d.text((cx * S, (cy + 36) * S), label, font=f, anchor="mm", fill=WHITE + (a,))


def pipe(d, x0, y, x1, t, a=255, flow=1.0, r=26, col=(60, 96, 170)):
    """Труба с деньгами: по ней бегут монеты слева направо (или наоборот)."""
    rr(d, (min(x0, x1), y - r, max(x0, x1), y + r), r, fill=col + (int(a * 0.55),))
    rr(d, (min(x0, x1), y - r, max(x0, x1), y + r), r, outline=(110, 150, 220, a), width=3)
    n = max(2, int(abs(x1 - x0) / 120))
    for i in range(n):
        u = ((t * 0.45 * flow) + i / float(n)) % 1.0
        x = x0 + (x1 - x0) * u
        coin(d, x, y, r * 0.62, int(a * 0.95))


def valve(d, cx, cy, r, ang, a=255, col=(150, 180, 230), hot=0.0):
    """Вентиль на трубе: четыре спицы, поворачивается."""
    if hot > 0.01:
        circle(d, cx, cy, r + 14, outline=GOLD + (int(150 * hot),), width=6)
    circle(d, cx, cy, r, outline=(col if hot < 0.3 else GOLD) + (a,), width=11)
    for i in range(4):
        b = ang + i * math.pi / 2
        line(d, (cx + math.cos(b) * r * 0.18, cy + math.sin(b) * r * 0.18),
             (cx + math.cos(b) * r, cy + math.sin(b) * r), col + (a,), 11)
    circle(d, cx, cy, r * 0.2, fill=(GOLD if hot > 0.3 else col) + (a,))


def percent_tag(d, cx, cy, txt, a=255, col=GOLD, size=52, w=None):
    f = font(size, 800, True)
    ww = w or (d.textlength(txt, font=f) / S + 50)
    rr(d, (cx - ww / 2, cy - size * 0.72, cx + ww / 2, cy + size * 0.72), 14, fill=(10, 18, 40, int(a * 0.95)))
    rr(d, (cx - ww / 2, cy - size * 0.72, cx + ww / 2, cy + size * 0.72), 14, outline=col + (a,), width=3)
    d.text((cx * S, cy * S), txt, font=f, anchor="mm", fill=col + (a,))


def thermo(d, cx, cy, h, value, t, a=255):
    """Термостат: вертикальная шкала с подсветкой зон и бегунком."""
    w = 86
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), w / 2, fill=(12, 20, 44, a))
    seg_n = 26
    for i in range(seg_n):
        u = i / (seg_n - 1.0)
        y = cy + h / 2 - h * u
        col = (90, 150, 240) if u < 0.4 else (MINT if u < 0.72 else (255, 110, 110))
        on = u <= value
        line(d, (cx - w * 0.3, y), (cx + w * 0.3, y), col + (int(a * (0.95 if on else 0.28)),), 7)
    y = cy + h / 2 - h * value
    rr(d, (cx - w * 0.62, y - 16, cx + w * 0.62, y + 16), 10, fill=WHITE + (a,))
    circle(d, cx, y, 9, fill=(10, 18, 40, a))


def rocket(d, cx, cy, s_=1.0, a=255, col=RED, flame=1.0):
    """Ракета цен."""
    poly(d, [(cx, cy - 92 * s_), (cx + 34 * s_, cy + 10 * s_), (cx - 34 * s_, cy + 10 * s_)], fill=col + (a,))
    rr(d, (cx - 34 * s_, cy + 10 * s_, cx + 34 * s_, cy + 54 * s_), 8 * s_, fill=col + (a,))
    poly(d, [(cx - 34 * s_, cy + 20 * s_), (cx - 66 * s_, cy + 64 * s_), (cx - 34 * s_, cy + 54 * s_)], fill=(200, 60, 90, a))
    poly(d, [(cx + 34 * s_, cy + 20 * s_), (cx + 66 * s_, cy + 64 * s_), (cx + 34 * s_, cy + 54 * s_)], fill=(200, 60, 90, a))
    circle(d, cx, cy - 34 * s_, 15 * s_, fill=(12, 22, 48, a))
    if flame > 0.01:
        for i in range(3):
            k = 1 - i * 0.26
            poly(d, [(cx - 22 * s_ * k, cy + 54 * s_), (cx, cy + (96 + 46 * flame) * s_ * k), (cx + 22 * s_ * k, cy + 54 * s_)],
                 fill=((255, 200, 70) if i else (255, 240, 180)) + (int(a * 0.9),))


def brake(d, cx, cy, r, press, a=255):
    """Тормозной диск с колодкой."""
    circle(d, cx, cy, r, outline=(120, 150, 200, a), width=12)
    circle(d, cx, cy, r * 0.3, fill=(120, 150, 200, a))
    for i in range(10):
        b = i * math.pi / 5
        circle(d, cx + math.cos(b) * r * 0.66, cy + math.sin(b) * r * 0.66, 7, fill=(70, 100, 150, a))
    px = cx + r + 30 - 40 * press
    rr(d, (px, cy - r * 0.5, px + 44, cy + r * 0.5), 10, fill=(RED if press > 0.4 else (100, 130, 180)) + (a,))
    if press > 0.5:
        for i in range(7):
            ang = -0.6 + i * 0.2
            line(d, (cx + math.cos(ang) * r, cy + math.sin(ang) * r),
                 (cx + math.cos(ang) * (r + 26 * press), cy + math.sin(ang) * (r + 26 * press)),
                 GOLD + (int(a * 0.8),), 4)


def chart(d, x0, y0, w, h, pts, t, a=255, col=CYAN, marks=()):
    """График ставки по годам: ломаная с пиками."""
    line(d, (x0, y0 + h), (x0 + w, y0 + h), (80, 110, 160, a), 4)
    line(d, (x0, y0), (x0, y0 + h), (80, 110, 160, a), 4)
    p = ease_out(seg(t, 0.1, 1.0))
    prev = None
    for i, (u, v) in enumerate(pts):
        if u > p:
            break
        x = x0 + w * u
        y = y0 + h - h * v
        if prev:
            line(d, prev, (x, y), col + (a,), 5)
        prev = (x, y)
    for (u, v, lab) in marks:
        if p > u:
            x = x0 + w * u
            y = y0 + h - h * v
            circle(d, x, y, 12, fill=RED + (a,))
            d.text((x * S, (y - 42) * S), lab, font=font(36, 800, True), anchor="mm", fill=GOLD + (a,))


def scales(d, cx, cy, tilt, left, right, t, a=255):
    """Весы: кто платит. На одной чаше — долг, на другой — монеты."""
    ang = tilt * 0.15
    poly(d, [(cx - 90, cy + 250), (cx + 90, cy + 250), (cx + 34, cy - 40), (cx - 34, cy - 40)],
         fill=(60, 86, 140, a))
    line(d, (cx, cy + 240), (cx, cy - 60), (150, 180, 230, a), 14)
    x1 = cx - 420 * math.cos(ang); y1 = cy - 60 + 420 * math.sin(ang)
    x2 = cx + 420 * math.cos(ang); y2 = cy - 60 - 420 * math.sin(ang)
    line(d, (x1, y1), (x2, y2), (170, 200, 240, a), 12)
    circle(d, cx, cy - 60, 20, fill=(200, 220, 250, a))
    for side, (x, y, txt, col) in enumerate(((x1, y1, left, RED), (x2, y2, right, MINT))):
        for s_ in (-1, 1):
            line(d, (x, y), (x + s_ * 120, y + 120), (120, 150, 200, a), 4)
        poly(d, [(x - 150, y + 120), (x + 150, y + 120), (x + 110, y + 190), (x - 110, y + 190)],
             fill=(40, 60, 104, a))
        if side == 0:
            rr(d, (x - 86, y + 60, x + 86, y + 118), 10, fill=(206, 188, 142, a))
            d.text((x * S, (y + 89) * S), "ДОЛГ", font=font(32, 800), anchor="mm", fill=(80, 60, 20, a))
        else:
            for i in range(4):
                coin(d, x - 66 + i * 44, y + 92, 24, a)
        rr(d, (x - 230, y + 212, x + 230, y + 300), 16, fill=(16, 26, 54, int(a * 0.95)))
        rr(d, (x - 230, y + 212, x - 222, y + 300), 5, fill=col + (a,))
        d.text((x * S, (y + 256) * S), txt, font=fit_font(d, txt, 420, 44, 800), anchor="mm", fill=WHITE + (a,))


# ───────────────────────── сцены ─────────────────────────
def s01(d, t, D):
    """Комната, где называют число."""
    fx = {"tone": (12, 20, 46)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 1): заседание ФРС/пресс-конференция на полный кадр,
    # приглушено и тонировано — надписи и стол v1 рисуются дальше поверх как были.
    if t < 3.0:
        realnoe.fon(d, 1, 0, t, 3.0)
    d.text((960 * S, 130 * S), T["room"], font=font(62, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.36))),))
    d.text((960 * S, 210 * S), T["room_sub"], font=font(34, 700), anchor="mm",
           fill=GREY + (int(255 * ease_out(seg(t, 0.25, 0.7))),))
    # стол и фигуры
    p = ease_out(seg(t, 0.3, 1.0))
    if p > 0.01:
        for i in range(6):
            x = 620 + i * 148
            human(d, x, 806, 170, (190, 205, 235), int(235 * p))
        rr(d, (520, 790, 1400, 870), 24, fill=(40, 60, 108, int(240 * p)))
        rr(d, (520, 790, 1400, 804), 10, fill=(66, 92, 150, int(240 * p)))
    # табло с числом
    if t > 1.6:
        ps = spring(seg(t, 1.6, 2.3))
        rr(d, (700, 300 - 30 * (1 - ps), 1220, 470 - 30 * (1 - ps)), 20, fill=(10, 18, 40, int(245 * ps)))
        rr(d, (700, 300 - 30 * (1 - ps), 1220, 470 - 30 * (1 - ps)), 20, outline=GOLD + (int(235 * ps),), width=4)
        d.text((960 * S, (388 - 30 * (1 - ps)) * S), T["the_number"], font=font(96, 800, True),
               anchor="mm", fill=GOLD + (int(255 * ps),))
        fx["flash"] = 0.2 * max(0.0, 1 - (t - 1.6) / 0.25)
    DUST.draw(d, t, 0.4)
    return fx


def s02(d, t, D):
    """Что меняется после этого числа."""
    fx = {"tone": (14, 22, 50), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 2): новостройка окном в верхней свободной зоне (карточки
    # и фигуры v1 ниже, друг друга не касаются). В каталоге на позицию 2 только один файл —
    # упрощение: одно окно на всю сцену вместо двух «по очереди» из таблицы брифа.
    if 0.2 <= t < 3.4:
        realnoe.okno(d, 2, 0, 960, 130, 640, 190, t - 0.2, 3.2, scene="s02")
    items = ((T["after1"], "+", RED, 440), (T["after2"], "+", MINT, 960), (T["after3"], "+", GOLD, 1480))
    for i, (txt, sign, col, x) in enumerate(items):
        p = spring(seg(t, 0.1 + i * 0.42, 0.75 + i * 0.42))
        if p <= 0.01:
            continue
        y = 420 - 50 * (1 - p)
        rr(d, (x - 190, y - 120, x + 190, y + 120), 20, fill=(16, 26, 54, int(240 * p)))
        d.text((x * S, (y - 40) * S), txt, font=fit_font(d, txt, 320, 46, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
        arrow(d, (x, y + 90), (x, y + 10), col, 9, 28, ease_out(seg(t, 0.5 + i * 0.42, 1.1 + i * 0.42)))
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        d.text((960 * S, 760 * S), T["after_all"], font=font(52, 800), anchor="mm",
               fill=GOLD + (int(255 * pp),))
        for i in range(14):
            px = 300 + i * 104
            human(d, px, 960, 110, (160, 180, 220), int(200 * pp))
    return fx


def s03(d, t, D):
    """Название: одно число двигает страну."""
    fx = {"tone": (16, 26, 58), "energy": 1.2}
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 300 * S), T["title_rate"], font=font(int(104 * (0.84 + 0.16 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.3, 0.9))
    rr(d, (960 - 420 * pl, 372, 960 + 420 * pl, 380), 4, fill=CYAN + (235,))
    if t > 0.8:
        d.text((960 * S, 460 * S), T["one_number"], font=font(44, 700), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 0.8, 1.3))),))
    # карта-страна из точек, по ней расходится волна
    if t > 0.5:
        rng = random.Random(3)
        wave = ((t - 0.5) * 0.5) % 1.2
        for i in range(150):
            x = 300 + rng.uniform(0, 1320)
            y = 600 + rng.uniform(0, 330)
            dist = math.hypot((x - 960) / 660.0, (y - 760) / 330.0)
            act = clamp(1 - abs(wave - dist) * 3.0)
            r = 3 + 5 * act
            circle(d, x, y, r, fill=(90 + int(165 * act), 150 + int(80 * act), 255, int(170 + 85 * act)))
    return fx


def s04(d, t, D):
    """Обещание."""
    fx = {"tone": (16, 26, 58), "energy": 1.15}
    for i, ln in enumerate(T["promise"].split("\n")):
        p = ease_out(seg(t, 0.0 + i * 0.3, 0.6 + i * 0.3))
        d.text((960 * S, (330 + i * 86) * S), ln, font=font(54, 800), anchor="mm", fill=WHITE + (int(255 * p),))
    pl = ease_out(seg(t, 0.35, 1.2))
    rr(d, (960 - 430 * pl, 460, 960 + 430 * pl, 468), 4, fill=GOLD + (235,))
    if t > 1.4:
        badge(d, 960, 630, T["promise_badge"], CYAN, spring(seg(t, 1.4, 2.1)))
    if t > 1.9:
        p = seg(t, 1.9, 2.4)
        rr(d, (560, 800, 1360, 826), 13, fill=(16, 26, 54, int(220 * p)))
        rr(d, (560, 800, 720, 826), 13, fill=CYAN + (int(235 * p),))
        for i, lab in enumerate(("ЦЕНА ДЕНЕГ", "ТОРМОЗ", "ЦЕНА ТОРМОЗА", "ТЕРМОСТАТ")):
            x = 640 + i * 240
            pi = seg(t, 2.2 + i * 0.26, 2.5 + i * 0.26)
            circle(d, x, 813, 9 + 5 * pi * (1 - clamp(seg(t, 2.5 + i * 0.26, 2.9 + i * 0.26))),
                   fill=(GOLD if pi > 0.4 else GREY) + (int(235 * p),))
            d.text((x * S, 868 * S), lab, font=font(24, 700), anchor="mm",
                   fill=(WHITE if pi > 0.5 else GREY) + (int(220 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s05(d, t, D):
    """Ставка — это цена денег."""
    fx = {"tone": (16, 24, 54)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 4): слитки/пачки банкнот окном слева (заголовок, пачка
    # денег v1 справа и нижняя плашка друг друга не касаются), ≈32% ширины кадра.
    if 0.3 <= t < 2.3:
        realnoe.okno(d, 4, 0, 330, 560, 614, 350, t - 0.3, 2.0, scene="s05")
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 200 * S), T["price_of_money"], font=font(int(70 * (0.86 + 0.14 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    # пачка денег с ценником
    if t > 0.5:
        p = spring(seg(t, 0.5, 1.1))
        for i in range(5):
            rr(d, (760, 500 + i * 18 - 40 * (1 - p), 1160, 580 + i * 18 - 40 * (1 - p)), 10,
               fill=(206, 188, 142, int(245 * p)) if i == 4 else (170, 152, 110, int(230 * p)))
        coin(d, 960, 520 - 40 * (1 - p), 34, int(255 * p))
    if t > 1.3:
        pt = spring(seg(t, 1.3, 1.9))
        percent_tag(d, 1380, 540, T["the_number"], int(255 * pt), GOLD, 62)
        arrow(d, (1190, 540), (1280, 540), GOLD, 7, 24, ease_out(seg(t, 1.5, 2.0)))
    if t / D > 0.72:
        lower_third(d, seg(t / D, 0.72, 1.0), T["wholesale_sub"], 960, CYAN)
    COINS.draw(d, t * 0.5, 0.35)
    return fx


def s06(d, t, D):
    """Центральный банк отдаёт деньги банку под ставку."""
    fx = {"tone": (16, 26, 56), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 5): здание ЦБ (ФРС/ЕЦБ) окном в верхней свободной зоне,
    # ≈36% ширины — трубопровод и вентиль v1 ниже не задеты.
    if 0.3 <= t < 3.3:
        realnoe.okno(d, 5, 0, 960, 150, 691, 220, t - 0.3, 3.0, scene="s06")
    building(d, 420, 700, 300, 300, int(255 * ease_out(seg(t, 0.0, 0.5))), (40, 64, 120), T["cb"], 6, True)
    building(d, 1480, 700, 250, 240, int(255 * ease_out(seg(t, 0.4, 0.9))), (50, 78, 136), T["bank"], 4)
    if t > 0.8:
        pipe(d, 580, 560, 1350, t, int(255 * seg(t, 0.8, 1.3)), 1.0)
    if t > 1.4:
        pv = spring(seg(t, 1.4, 2.0))
        valve(d, 965, 560, 62, 0.4 + t * 0.3, int(255 * pv), (150, 180, 230), 0.0)
        percent_tag(d, 965, 400, T["the_number"], int(255 * pv), GOLD, 46)
    if t / D > 0.66:
        p = ease_out(seg(t / D, 0.66, 0.92))
        d.text((960 * S, 920 * S), T["takes_at"], font=font(44, 800), anchor="mm", fill=CYAN + (int(255 * p),))
    return fx


def s07(d, t, D):
    """Банк накидывает свой процент и отдаёт тебе."""
    fx = {"tone": (16, 24, 52)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 5, второе окно): здание ЦБ другим ракурсом — та же
    # верхняя свободная зона, до появления процентных плашек v1 (они ниже, с t>1.1).
    if 0.3 <= t < 2.7:
        realnoe.okno(d, 5, 1, 960, 150, 691, 200, t - 0.3, 2.4, scene="s07")
    building(d, 420, 700, 250, 240, 255, (50, 78, 136), T["bank"], 4)
    human(d, 1520, 700, 250, WHITE, int(255 * ease_out(seg(t, 0.0, 0.5))), math.sin(t * 1.4) * 0.12)
    d.text((1520 * S, 760 * S), T["you"], font=font(32, 800), anchor="mm",
           fill=WHITE + (int(235 * ease_out(seg(t, 0.2, 0.6))),))
    if t > 0.5:
        pipe(d, 560, 520, 1400, t, int(255 * seg(t, 0.5, 1.0)), 1.2)
    if t > 1.1:
        pp = spring(seg(t, 1.1, 1.7))
        percent_tag(d, 700, 350, T["the_number"], int(255 * pp), GREY, 40)
        d.text((960 * S, 350 * S), "+", font=font(60, 800), anchor="mm", fill=WHITE + (int(255 * pp),))
        percent_tag(d, 1220, 350, "+ 6 %", int(255 * pp), MINT, 40)
    if t > 1.9:
        pc = spring(seg(t, 1.9, 2.5))
        plate(d, 960, 900, T["credit"], 520, 110, (26, 44, 88), GOLD, int(245 * pc), 50, T["adds"])
    return fx


def s08(d, t, D):
    """Оптовая цена денег."""
    fx = {"tone": (16, 26, 56), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 6): хранилище общим планом — приглушённый фон на всю
    # сцену, надписи и склады v1 рисуются поверх как были.
    realnoe.fon(d, 6, 0, t, D)
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 180 * S), T["wholesale"], font=font(int(64 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    d.text((960 * S, 266 * S), T["wholesale_sub"], font=font(34, 700), anchor="mm",
           fill=GREY + (int(255 * ease_out(seg(t, 0.4, 0.9))),))
    # склад денег → розница
    for i in range(3):
        p = spring(seg(t, 0.6 + i * 0.34, 1.2 + i * 0.34))
        if p <= 0.01:
            continue
        x = 480 + i * 480
        rr(d, (x - 170, 480 - 40 * (1 - p), x + 170, 740 - 40 * (1 - p)), 14, fill=(30, 50, 100, int(240 * p)))
        for j in range(6):
            coin(d, x - 110 + (j % 3) * 110, (540 + (j // 3) * 100) - 40 * (1 - p), 32, int(255 * p))
        if i < 2 and p > 0.8:
            arrow(d, (x + 190, 610), (x + 290, 610), CYAN, 7, 24, 1.0)
    if t / D > 0.7:
        p = ease_out(seg(t / D, 0.7, 0.95))
        for i, lab in enumerate(("ЦЕНТРАЛЬНЫЙ БАНК", "БАНКИ", "ТЫ И БИЗНЕС")):
            d.text(((480 + i * 480) * S, 800 * S), lab, font=fit_font(d, lab, 380, 30, 800), anchor="mm",
                   fill=WHITE + (int(255 * p),))
    return fx


def s09(d, t, D):
    """Цену поднимают специально."""
    fx = {"tone": (26, 24, 56), "energy": 1.25}
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 170 * S), T["raise_on_purpose"], font=font(int(60 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    pv = seg(t, 0.4, 2.0)
    valve(d, 960, 580, 170, 0.2 + pv * 3.4, 255, (150, 180, 230), pv)
    # поднимающееся число
    val = 7 + 9 * ease_out(pv, 2)
    percent_tag(d, 960, 860, "%.2f %%" % val, 255, GOLD, 76)
    if t / D > 0.62:
        p = spring(seg(t / D, 0.62, 0.88))
        d.text((960 * S, 300 * S), T["to_make_dearer"], font=font(48, 800), anchor="mm",
               fill=RED + (int(255 * p),))
    fx["shake"] = 0.12 * clamp(seg(t, 1.6, 2.0))
    return fx


def s10(d, t, D):
    """Кредит неподъёмный — покупку откладывают."""
    fx = {"tone": (22, 22, 52)}
    plate(d, 480, 180, T["rate_up"], 520, 100, (30, 46, 92), GOLD, int(255 * ease_out(seg(t, 0.0, 0.4))), 46)
    # гиря на человеке
    p = spring(seg(t, 0.4, 1.1))
    if p > 0.01:
        human(d, 700, 760, 280, WHITE, int(255 * p), 0.5)
        rr(d, (600, 380 - 60 * (1 - p), 800, 500 - 60 * (1 - p)), 14, fill=(70, 86, 128, int(245 * p)))
        d.text((700 * S, (440 - 60 * (1 - p)) * S), T["credit"], font=font(40, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    if t > 1.3:
        pc = spring(seg(t, 1.3, 1.9))
        house(d, 1420, 760, 380, (60, 86, 140), int(245 * pc))
        cross(d, 1420, 620, 150, RED, seg(t, 1.7, 2.4), 14)
    if t / D > 0.68:
        pp = ease_out(seg(t / D, 0.68, 0.92))
        d.text((700 * S, 900 * S), T["credit_heavy"], font=font(40, 800), anchor="mm", fill=RED + (int(255 * pp),))
        d.text((1420 * S, 900 * S), T["postpone"], font=font(40, 800), anchor="mm", fill=GOLD + (int(255 * pp),))
    return fx


def s11(d, t, D):
    """Вклад становится вкусным."""
    fx = {"tone": (16, 28, 56), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 8): касса приёма денег окном в правой верхней зоне, вне
    # пути летящих монет и плашки «ВКЛАД 15 %» (она ниже и левее), ≈30% ширины.
    if 0.3 <= t < 2.7:
        # прогон 53311924068: окно задевало заголовок «ВКЛАД СТАНОВИТСЯ ВКУСНЫМ» (1,6% —
        # ловится только порогом AREA_MIN_OKNO). Сдвинуто правее и ниже его bbox (x427..1494,
        # y136..189) и выше процентной плашки (появляется поздно, x1281..1558,y~410..470).
        realnoe.okno(d, 8, 0, 1720, 300, 380, 180, t - 0.3, 2.4, scene="s11")
    d.text((960 * S, 160 * S), T["deposit_tasty"], font=font(58, 800), anchor="mm",
           fill=MINT + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    building(d, 1420, 760, 300, 280, int(255 * ease_out(seg(t, 0.2, 0.7))), (44, 76, 132), T["bank"], 5)
    human(d, 480, 760, 260, WHITE, int(255 * ease_out(seg(t, 0.1, 0.6))), 0.1)
    # монеты летят в банк
    if t > 0.7:
        for i in range(9):
            u = ((t - 0.7) * 0.55 + i / 9.0) % 1.0
            x = 560 + (1300 - 560) * u
            y = 600 - math.sin(u * math.pi) * 180
            coin(d, x, y, 26, int(235 * min(1.0, (t - 0.7) * 2)))
    if t / D > 0.6:
        p = spring(seg(t / D, 0.6, 0.86))
        percent_tag(d, 1420, 440, "ВКЛАД 15 %", int(255 * p), MINT, 42)
        d.text((960 * S, 930 * S), T["to_bank"], font=font(44, 800), anchor="mm", fill=WHITE + (int(255 * p),))
    return fx


def s12(d, t, D):
    """Меньше денег в магазинах — цены тормозят."""
    fx = {"tone": (16, 24, 52)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 9): полупустой торговый зал окном в верхней свободной
    # зоне, выше плашек-ступеней и ценника v1, ≈36% ширины.
    if 0.2 <= t < 3.2:
        realnoe.okno(d, 9, 0, 960, 120, 700, 170, t - 0.2, 3.0, scene="s12")
    steps = ((T["less_money"], CYAN), (T["demand_down"], VIOLET), (T["prices_brake"], MINT))
    for i, (txt, col) in enumerate(steps):
        p = spring(seg(t, 0.05 + i * 0.5, 0.65 + i * 0.5))
        if p <= 0.01:
            continue
        y = 300 + i * 180 - 40 * (1 - p)
        plate(d, 760, y, txt, 820, 120, (16, 26, 54), col, int(245 * clamp(p)), 46)
        if i < 2 and p > 0.8:
            arrow(d, (760, y + 70), (760, y + 112), GREY, 5, 18, 1.0)
    # ценник, который перестаёт расти
    if t > 1.0:
        pr = seg(t, 1.0, D * 0.9)
        x = 1520
        h = 380 * (1 - 0.55 * ease_out(pr))
        rr(d, (x - 90, 760 - h, x + 90, 760), 12, fill=(60, 110, 190, 235))
        d.text((x * S, (740 - h) * S), "ЦЕНЫ", font=font(32, 800), anchor="mm", fill=WHITE + (235,))
        if pr > 0.6:
            brake(d, x, 500, 120, clamp((pr - 0.6) * 3), int(255 * seg(pr, 0.6, 0.8)))
    return fx


def s13(d, t, D):
    """Это не жадность, это ручной тормоз."""
    fx = {"tone": (18, 26, 58), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 10): рычаг ручного тормоза окном слева, ровно на слове
    # «ручной тормоз» (t 0,6–2,1 с) — ниже заголовков v1, левее ракеты и значка тормоза.
    if 0.6 <= t < 2.1:
        realnoe.okno(d, 10, 0, 330, 560, 538, 320, t - 0.6, 1.5, scene="s13")
    p0 = spring(seg(t, 0.0, 0.45))
    d.text((960 * S, 170 * S), T["not_greed"], font=font(56, 800), anchor="mm",
           fill=GREY + (int(235 * clamp(p0)),))
    if t > 0.6:
        pr = ease_out(seg(t, 0.6, 1.3))
        d.text((960 * S, 270 * S), T["handbrake"], font=fit_font(d, T["handbrake"], 1500, 56, 800),
               anchor="mm", fill=GOLD + (int(255 * pr),))
    # ракета цен тормозит
    pr2 = seg(t, 0.8, D * 0.92)
    y = 820 - 320 * (1 - ease_out(pr2, 2))
    rocket(d, 1340, y, 1.25, 255, RED, max(0.0, 1 - pr2 * 1.6))
    if t > 1.4:
        brake(d, 700, 640, 180, clamp((t - 1.4) * 0.8), 255)
    if t / D > 0.78:
        p = ease_out(seg(t / D, 0.78, 1.0))
        d.text((700 * S, 900 * S), T["prices_brake"], font=font(44, 800), anchor="mm", fill=MINT + (int(255 * p),))
    return fx


def s14(d, t, D):
    """Но у тормоза есть цена."""
    fx = {"tone": (28, 22, 50), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 420 * S), T["brake_costs"], font=font(int(76 * (0.84 + 0.16 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.4, 1.1))
    rr(d, (960 - 460 * pl, 490, 960 + 460 * pl, 498), 4, fill=RED + (235,))
    if t > 0.7:
        p = ease_out(seg(t, 0.7, 1.3))
        d.text((960 * S, 600 * S), "И ПЛАТЯТ ЕЁ НЕ ТЕ, КТО ПРИДУМАЛ", font=font(44, 700), anchor="mm",
               fill=GREY + (int(255 * p),))
    # раскалённый тормоз с искрами
    if t > 0.3:
        pb = ease_out(seg(t, 0.3, 0.9))
        brake(d, 520, 780, 150, 1.0, int(245 * pb))
        rng = random.Random(21)
        for i in range(18):
            u = ((t * 1.4) + i / 18.0) % 1.0
            ang = -2.2 + rng.uniform(0, 2.4)
            r0 = 150 + u * 150
            circle(d, 520 + math.cos(ang) * r0, 780 + math.sin(ang) * r0 * 0.7,
                   5 * (1 - u) + 2, fill=(255, 190 - int(90 * u), 80, int(220 * (1 - u) * pb)))
        factory(d, 1420, 820, 300, (44, 62, 104), int(200 * pb))
        cross(d, 1420, 720, 92, RED, seg(t, 1.1, 1.8), 10)
    DUST.draw(d, t, 0.5)
    return fx


def s15(d, t, D):
    """Завод, стройка, бизнес — всё встало."""
    fx = {"tone": (20, 24, 50)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 11): замороженная стройка — на полный кадр, приглушено
    # и тонировано, иконки и надписи v1 рисуются дальше поверх. Его слово 02.01 по контактному
    # листу: pustoy_tseh_01/02 (поз.11, idx1/2) — не цех (эстакада среди зелени; заброшенная
    # территория с легковой машиной), второго плана не ставим — одно точное окно лучше
    # приблизительного. idx0 (краны над бетонным каркасом) — единственный, кто ложится.
    if t < 4.0:
        realnoe.fon(d, 11, 0, t, 4.0)
    items = ((T["no_shop"], 420), (T["no_build"], 960), (T["no_business"], 1500))
    for i, (txt, x) in enumerate(items):
        p = spring(seg(t, 0.05 + i * 0.52, 0.7 + i * 0.52))
        if p <= 0.01:
            continue
        a = int(245 * clamp(p))
        if i == 0:
            factory(d, x, 700, 300, (54, 78, 128), a)
        elif i == 1:
            crane(d, x, 700, 330, a)
            house(d, x + 130, 700, 200, (52, 74, 126), a, True, (90, 110, 150))
        else:
            rr(d, (x - 165, 500, x + 165, 700), 12, fill=(56, 80, 134, a))
            rr(d, (x - 165, 500, x + 165, 552), 8, fill=(86, 118, 186, a))
            d.text((x * S, 526 * S), "МАГАЗИН", font=font(26, 800), anchor="mm", fill=WHITE + (a,))
            rr(d, (x - 120, 576, x - 10, 700), 6, fill=(26, 40, 78, a))
            rr(d, (x + 10, 576, x + 120, 700), 6, fill=(26, 40, 78, a))
            rr(d, (x - 34, 614, x + 34, 672), 10, fill=(190, 160, 70, a))
            circle(d, x, 614, 22, outline=(190, 160, 70, a), width=8)
        if p > 0.6:
            cross(d, x, 610, 110, RED, seg(p, 0.6, 1.0), 12)
        d.text((x * S, 800 * S), txt, font=fit_font(d, txt, 420, 36, 800), anchor="mm",
               fill=WHITE + (int(235 * clamp(p)),))
    return fx


def s16(d, t, D):
    """Работа, которой не появилось."""
    fx = {"tone": (18, 22, 48)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 12): объявление HELP WANTED окном справа, вне двери и
    # фигуры v1 (они левее центра) и вне нижней надписи, ≈34% ширины.
    if 0.3 <= t < 3.1:
        realnoe.okno(d, 12, 0, 1550, 500, 653, 380, t - 0.3, 2.8, scene="s16")
    d.text((960 * S, 180 * S), T["no_job"], font=fit_font(d, T["no_job"], 1500, 58, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.45))),))
    # дверь, которой нет
    p = spring(seg(t, 0.4, 1.1))
    if p > 0.01:
        rr(d, (820, 420, 1100, 820), 12, outline=(110, 140, 200, int(220 * p)), width=5)
        for i in range(9):
            y = 420 + i * 45
            line(d, (820, y), (1100, y), (70, 95, 150, int(120 * p)), 2)
        human(d, 640, 820, 260, (190, 205, 235), int(235 * p), -0.2)
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        d.text((960 * S, 930 * S), "ЭКОНОМИКА ПЕРЕСТАЁТ РАЗГОНЯТЬСЯ", font=font(42, 800), anchor="mm",
               fill=GREY + (int(255 * pp),))
    return fx


def s17(d, t, D):
    """Парадокс: спасают деньги и тормозят доход."""
    fx = {"tone": (20, 28, 60), "energy": 1.2}
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 160 * S), T["paradox"], font=font(int(66 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    for i, (txt, col, x) in enumerate(((T["save_money"], MINT, 560), (T["brake_income"], RED, 1360))):
        p = spring(seg(t, 0.5 + i * 0.5, 1.2 + i * 0.5))
        if p <= 0.01:
            continue
        rr(d, (x - 340, 420 - 40 * (1 - p), x + 340, 620 - 40 * (1 - p)), 22, fill=(16, 26, 54, int(245 * p)))
        rr(d, (x - 340, 420 - 40 * (1 - p), x - 332, 620 - 40 * (1 - p)), 5, fill=col + (int(255 * p),))
        d.text((x * S, (520 - 40 * (1 - p)) * S), txt, font=fit_font(d, txt, 600, 46, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    if t > 1.7:
        pp = spring(seg(t, 1.7, 2.3))
        d.text((960 * S, 520 * S), "И", font=font(int(70 * pp), 800), anchor="mm", fill=GOLD + (int(255 * pp),))
    if t / D > 0.74:
        p = ease_out(seg(t / D, 0.74, 0.96))
        d.text((960 * S, 800 * S), "ОДНИМ И ТЕМ ЖЕ ДВИЖЕНИЕМ", font=font(44, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    return fx


def s18(d, t, D):
    """А если опустить ставку в пол?"""
    fx = {"tone": (16, 26, 56), "energy": 1.15}
    d.text((960 * S, 180 * S), T["what_if"], font=fit_font(d, T["what_if"], 1500, 60, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    pv = seg(t, 0.4, D * 0.8)
    valve(d, 700, 600, 150, 3.6 - pv * 3.2, 255, (150, 180, 230), 0.0)
    val = 16 - 14 * ease_out(pv, 2)
    percent_tag(d, 700, 850, "%.2f %%" % val, 255, MINT, 64)
    if t / D > 0.5:
        p = spring(seg(t / D, 0.5, 0.8))
        plate(d, 1420, 600, T["cheap_credit"], 600, 130, (20, 44, 80), MINT, int(245 * p), 50)
    return fx


def s19(d, t, D):
    """Деньги хлынули, товаров столько же."""
    fx = {"tone": (18, 26, 56), "energy": 1.25}
    # КОМБИ (БРИФ-КОМБИ.md, строка 14): плотный поток покупателей окном справа, вне
    # заголовка и нижних надписей v1 (они в центре), ≈38% ширины.
    if 0.3 <= t < 3.1:
        realnoe.okno(d, 14, 0, 1650, 550, 530, 500, t - 0.3, 2.8, scene="s19")
    d.text((960 * S, 150 * S), T["money_flood"], font=font(54, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    # поток монет сверху
    rng = random.Random(8)
    nmon = int(60 * clamp(seg(t, 0.2, 1.4)))
    for i in range(nmon):
        ph = rng.uniform(0, 1)
        u = ((t * 0.55) + ph) % 1.0
        x = 260 + rng.uniform(0, 1400)
        y = 220 + u * 560
        coin(d, x, y, 22, 200)
    if t > 1.2:
        p = ease_out(seg(t, 1.2, 1.8))
        d.text((960 * S, 850 * S), T["all_buy"], font=font(48, 800), anchor="mm", fill=GOLD + (int(255 * p),))
    if t / D > 0.66:
        pp = spring(seg(t / D, 0.66, 0.9))
        plate(d, 960, 960, T["goods_same"], 900, 110, (54, 26, 40), RED, int(245 * pp), 46)
    return fx


def s20(d, t, D):
    """Цены взлетают."""
    fx = {"tone": (34, 20, 44), "energy": 1.3}
    pr = seg(t, 0.1, D * 0.8)
    y = 900 - 640 * ease_out(pr, 2)
    rocket(d, 760, y, 1.35, 255, RED, 1.0)
    for i in range(7):
        yy = y + 180 + i * 70
        if yy < 1100:
            circle(d, 760 + math.sin(i + t * 3) * 26, yy, 26 - i * 3, fill=(255, 190, 90, int(150 - i * 18)))
    d.text((1420 * S, 320 * S), T["prices_fly"], font=font(62, 800), anchor="mm",
           fill=RED + (int(255 * ease_out(seg(t, 0.4, 1.0))),))
    if t / D > 0.62:
        p = spring(seg(t / D, 0.62, 0.9))
        plate(d, 1360, 700, T["low_rate_trap"], 900, 150, (16, 26, 54), GOLD, int(245 * p), 40)
    fx["shake"] = 0.2 * clamp(seg(t, 0.2, 0.6)) * (1 - clamp(seg(t, D * 0.7, D)))
    return fx


def s21(d, t, D):
    """Термостат."""
    fx = {"tone": (16, 26, 56), "energy": 1.15}
    # КОМБИ (БРИФ-КОМБИ.md, строка 15): реальный термостат окном в нижней левой зоне, вне
    # заголовка и подписей «слишком жарко/холодно» v1, ≈26% ширины.
    if 0.3 <= t < 2.3:
        realnoe.okno(d, 15, 0, 500, 950, 480, 260, t - 0.3, 2.0, scene="s21")
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 150 * S), T["thermostat"], font=font(int(62 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    val = 0.5 + 0.34 * math.sin(t * 1.5)
    thermo(d, 960, 600, 540, clamp(val), t, int(255 * ease_out(seg(t, 0.2, 0.8))))
    if t > 0.9:
        p = ease_out(seg(t, 0.9, 1.5))
        d.text((470 * S, 400 * S), T["too_hot"], font=fit_font(d, T["too_hot"], 520, 42, 800),
               anchor="mm", fill=RED + (int(255 * p),))
        arrow(d, (470, 460), (830, 400), RED, 6, 22, p)
    if t > 1.6:
        p = ease_out(seg(t, 1.6, 2.2))
        d.text((1470 * S, 820 * S), T["too_cold"], font=fit_font(d, T["too_cold"], 520, 42, 800),
               anchor="mm", fill=CYAN + (int(255 * p),))
        arrow(d, (1470, 760), (1100, 820), CYAN, 6, 22, p)
    return fx


def s22(d, t, D):
    """Исторические пики ставки."""
    fx = {"tone": (18, 24, 52)}
    d.text((960 * S, 150 * S), T["peaks"], font=font(56, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    pts = [(0.0, 0.18), (0.08, 0.2), (0.16, 0.62), (0.22, 0.3), (0.34, 0.26), (0.42, 0.24),
           (0.52, 0.76), (0.58, 0.36), (0.68, 0.3), (0.78, 0.84), (0.86, 0.62), (1.0, 0.5)]
    marks = [(0.16, 0.62, T["p1"]), (0.52, 0.76, T["p2"]), (0.78, 0.84, T["p3"])]
    chart(d, 300, 300, 1320, 480, pts, t, 255, CYAN, marks)
    if t / D > 0.74:
        p = ease_out(seg(t / D, 0.74, 0.96))
        d.text((960 * S, 900 * S), "КАЖДЫЙ РАЗ — ЭКСТРЕННАЯ ОСТАНОВКА", font=font(44, 800), anchor="mm",
               fill=GOLD + (int(255 * p),))
    return fx


def s23(d, t, D):
    """Ставка вверх — три следствия."""
    fx = {"tone": (16, 24, 54)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 17): экран с котировками окном справа — вне заголовка и
    # колонки плашек v1 (они в центре x510..1410), ≈36% ширины. В каталоге на позицию 17
    # только один файл — тот же кадр повторится и в s24 (та же строка брифа, 2 окна по 2 с).
    if 0.3 <= t < 2.3:
        realnoe.okno(d, 17, 0, 1670, 550, 480, 700, t - 0.3, 2.0, scene="s23")
    d.text((960 * S, 140 * S), T["how_to_read"], font=font(50, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.4))),))
    plate(d, 960, 270, T["rate_up"], 560, 110, (36, 52, 100), GOLD, int(255 * ease_out(seg(t, 0.2, 0.6))), 50)
    arrow(d, (960, 340), (960, 420), GOLD, 7, 24, ease_out(seg(t, 0.6, 1.0)))
    for i, txt in enumerate((T["up1"], T["up2"], T["up3"])):
        p = spring(seg(t, 0.8 + i * 0.44, 1.4 + i * 0.44))
        if p <= 0.01:
            continue
        plate(d, 960, 520 + i * 150 - 40 * (1 - p), txt, 900, 120, (16, 26, 54), CYAN, int(245 * clamp(p)), 46)
    return fx


def s24(d, t, D):
    """Ставка вниз — три следствия."""
    fx = {"tone": (18, 26, 58)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 17, второе окно): тот же экран котировок справа, вне
    # колонки плашек v1 — см. примечание в s23 про единственный файл позиции 17.
    if 0.3 <= t < 3.3:
        realnoe.okno(d, 17, 0, 1670, 500, 480, 650, t - 0.3, 3.0, scene="s24")
    plate(d, 960, 230, "СТАВКА ВНИЗ", 560, 110, (26, 48, 86), MINT, int(255 * ease_out(seg(t, 0.0, 0.4))), 50)
    arrow(d, (960, 300), (960, 380), MINT, 7, 24, ease_out(seg(t, 0.4, 0.8)))
    for i, txt in enumerate((T["down1"], T["down2"], T["down3"])):
        p = spring(seg(t, 0.6 + i * 0.44, 1.2 + i * 0.44))
        if p <= 0.01:
            continue
        col = MINT if i < 2 else RED
        plate(d, 960, 480 + i * 150 - 40 * (1 - p), txt, 900, 120, (16, 26, 54), col, int(245 * clamp(p)), 46)
    if t / D > 0.82:
        rocket(d, 1640, 820, 0.7, int(235 * seg(t / D, 0.82, 1.0)), RED, 1.0)
    return fx


def s25(d, t, D):
    """Финал: кто платит."""
    fx = {"tone": (20, 30, 64), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 18): деловой квартал на рассвете — приглушённый фон на
    # всю финальную сцену, весы и надписи v1 рисуются поверх как были.
    realnoe.fon(d, 18, 0, t, D)
    d.text((960 * S, 140 * S), T["not_poorer"], font=fit_font(d, T["not_poorer"], 1600, 48, 800),
           anchor="mm", fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.42))),))
    d.text((960 * S, 230 * S), T["who_pays"], font=font(56, 800), anchor="mm",
           fill=GOLD + (int(255 * ease_out(seg(t, 0.3, 0.8))),))
    tilt = math.sin(min(t, 3.0) * 1.7) * (1 - clamp(seg(t, 1.8, 3.2))) * 0.9
    scales(d, 960, 470, tilt, T["debtor"], T["saver"], t, int(255 * ease_out(seg(t, 0.3, 0.8))))
    if t / D > 0.76:
        p = ease_out(seg(t / D, 0.76, 0.97))
        d.text((960 * S, 1010 * S), "ОДИН ВЫИГРЫВАЕТ РОВНО СТОЛЬКО, СКОЛЬКО ТЕРЯЕТ ДРУГОЙ",
               font=fit_font(d, "ОДИН ВЫИГРЫВАЕТ РОВНО СТОЛЬКО, СКОЛЬКО ТЕРЯЕТ ДРУГОЙ", 1600, 40, 800),
               anchor="mm", fill=WHITE + (int(255 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s26(d, t, D):
    """Подписка и следующая тема."""
    fx = {"tone": (16, 26, 58), "energy": 1.2}
    p = spring(seg(t, 0.1, 0.7))
    rr(d, (660, 330 - 30 * (1 - p), 1260, 450 - 30 * (1 - p)), 26, fill=RED + (int(240 * p),))
    d.text((960 * S, (390 - 30 * (1 - p)) * S), T["subscribe"], font=font(58, 800), anchor="mm",
           fill=WHITE + (int(255 * p),))
    if t / D > 0.38:
        pp = ease_out(seg(t / D, 0.38, 0.7))
        d.text((960 * S, 580 * S), T["next_topic"], font=fit_font(d, T["next_topic"], 1500, 46, 800),
               anchor="mm", fill=GOLD + (int(255 * pp),))
        d.text((960 * S, 650 * S), T["next_sub"], font=font(32, 700), anchor="mm", fill=GREY + (int(255 * pp),))
    if t / D > 0.55:
        pz = seg(t / D, 0.55, 0.85)
        rocket(d, 1560, 830, 1.0, int(220 * pz), RED, 0.8)
        for i in range(5):
            coin(d, 320 + i * 70, 840, 40, int(230 * pz))
        thermo(d, 960, 840, 210, 0.55 + 0.2 * math.sin(t * 1.6), t, int(220 * pz))
    DUST.draw(d, t, 0.6)
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18,
          s19, s20, s21, s22, s23, s24, s25, s26]


def intro(d, t, D):
    """Холодный старт: название темы вспышкой."""
    fx = {"tone": (12, 18, 40), "energy": 1.3}
    p = spring(seg(t, 0.02, 0.5))
    for i, ln in enumerate(T["intro_title"].split("\n")):
        f = fit_font(d, ln, 1700, int((74 if i else 62) * (0.8 + 0.2 * p)), 800)
        d.text((960 * S, (400 + i * 96) * S), ln, font=f, anchor="mm", fill=WHITE + (int(255 * clamp(p)),))
    pl = ease_out(seg(t, 0.3, 0.9))
    rr(d, (960 - 340 * pl, 556, 960 + 340 * pl, 564), 4, fill=GOLD + (240,))
    if t > 0.7:
        d.text((960 * S, 630 * S), T["intro_sub"], font=font(40, 700), anchor="mm",
               fill=CYAN + (int(255 * seg(t, 0.7, 1.1)),))
    DUST.draw(d, t, 0.6)
    fx["flash"] = 0.5 * max(0.0, 1 - t / 0.2)
    fx["chroma"] = 0.6 * max(0.0, 1 - abs(t - 0.06) / 0.18)
    return fx
