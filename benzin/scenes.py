#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Почему дорожает бензин простыми словами» — 26 сцен, по одной на реплику.
Надписи — в texts.py. Сцена: функция (d, t, D) → словарь эффектов кадра.

ЗАМЫСЕЛ: главный кадр ролика — литр, вскрытый на слои. Нефть внизу занимает меньше трети,
больше половины — налоги. Дальше лестница акцизов, которая едет только вверх, демпфер,
и эффект ракеты и пера: вверх цена летит, вниз опускается перышком."""
import math, random
from engine import (W, H, S, CYAN, GOLD, RED, MINT, VIOLET, WHITE, GREY, font, clamp, ease_out, ease_in,
                    ease_io, ease_back, spring, seg, pulse, text, fit_font, wrap, kinetic, title_block,
                    lower_third, rr, circle, line, poly, arrow, money, counter, coin, human, house,
                    factory, crane, ticker, badge, cross, check, Particles, tsize)
from texts import T
import realnoe  # КОМБИ (БРИФ-КОМБИ.md): реальные вставки — только в перечисленных брифом точках

DUST = Particles(60, 5, "dust")

# слои литра: (ключ надписи, доля, цвет)
LAYERS = [("l_oil", 0.29, (70, 110, 190)),
          ("l_tax", 0.55, (230, 170, 60)),
          ("l_refine", 0.09, (120, 190, 150)),
          ("l_transport", 0.04, (150, 140, 220)),
          ("l_station", 0.03, (230, 110, 140))]


def plate(d, cx, cy, txt, w=460, h=104, col=(16, 26, 54), accent=CYAN, a=255, size=40, sub=None):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 16, fill=col + (a,))
    rr(d, (cx - w / 2, cy - h / 2, cx - w / 2 + 8, cy + h / 2), 4, fill=accent + (a,))
    d.text((cx * S, (cy - (12 if sub else 0)) * S), txt, font=fit_font(d, txt, w - 60, size, 800),
           anchor="mm", fill=WHITE + (a,))
    if sub:
        d.text((cx * S, (cy + 26) * S), sub, font=fit_font(d, sub, w - 60, 26, 700), anchor="mm",
               fill=GREY + (a,))


def glass(d, cx, cy, w, h, fill_to=1.0, a=255, liquid=(90, 140, 220)):
    """Мерный стакан с топливом."""
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 18, outline=(170, 200, 240, a), width=6)
    lvl = h * clamp(fill_to)
    if lvl > 14:
        top = cy + h / 2 - lvl
        rr(d, (cx - w / 2 + 8, top, cx + w / 2 - 8, cy + h / 2 - 8), 14, fill=liquid + (int(a * 0.85),))
    for i in range(1, 5):
        y = cy + h / 2 - h * i / 5.0
        line(d, (cx + w / 2 - 34, y), (cx + w / 2 - 8, y), (170, 200, 240, int(a * 0.8)), 3)


def layered_litre(d, cx, cy, w, h, t, show=5, a=255, hl=None, labels=True):
    """Литр, разложенный на слои снизу вверх."""
    rr(d, (cx - w / 2 - 8, cy - h / 2 - 8, cx + w / 2 + 8, cy + h / 2 + 8), 20,
       outline=(170, 200, 240, a), width=6)
    y = cy + h / 2
    prev_label_y = None
    for i, (key, share, col) in enumerate(LAYERS):
        if i >= show:
            break
        p = ease_out(seg(t, i * 0.32, i * 0.32 + 0.6))
        hh = h * share * p
        if hh < 2:
            continue
        bright = 1.0 if (hl is None or hl == i) else 0.42
        c = tuple(int(v * bright + 20 * (1 - bright)) for v in col)
        rr(d, (cx - w / 2, y - hh, cx + w / 2, y), 10, fill=c + (a,))
        if labels and p > 0.55:
            lab = T[key]
            # гейт «налезание» (run 53318913529) поймал v1↔v1: две самые тонкие доли
            # (перевозка 4%, заправка 3%) стоят впритык — их подписи (высота шрифта
            # ~40px) шире самих долей и наезжали друг на друга при show=5 (s03, s12).
            # Минимальная правка — не менее 40px между центрами соседних подписей;
            # толщину самих долей (rr выше) не трогаем.
            label_y = y - hh / 2
            if prev_label_y is not None and prev_label_y - label_y < 40:
                label_y = prev_label_y - 40
            prev_label_y = label_y
            d.text(((cx + w / 2 + 30) * S, label_y * S), lab, font=font(34, 800), anchor="lm",
                   fill=(WHITE if (hl is None or hl == i) else GREY) + (int(a * p),))
            d.text(((cx - w / 2 - 30) * S, label_y * S), "%d %%" % round(share * 100),
                   font=font(32, 800, True), anchor="rm", fill=(GOLD if (hl is None or hl == i) else GREY) + (int(a * p),))
        y -= hh
    return y


def nozzle(d, cx, cy, s_=1.0, a=255, flow=0.0):
    """Заправочный пистолет."""
    rr(d, (cx - 26 * s_, cy - 90 * s_, cx + 26 * s_, cy + 30 * s_), 12 * s_, fill=(70, 100, 160, a))
    rr(d, (cx - 14 * s_, cy + 20 * s_, cx + 14 * s_, cy + 96 * s_), 8 * s_, fill=(110, 140, 200, a))
    rr(d, (cx + 18 * s_, cy - 56 * s_, cx + 74 * s_, cy - 30 * s_), 8 * s_, fill=(90, 120, 180, a))
    if flow > 0.01:
        for i in range(8):
            u = ((flow * 2.2) + i / 8.0) % 1.0
            circle(d, cx + random.Random(i).uniform(-6, 6), cy + 100 * s_ + u * 150 * s_, 8 * s_,
                   fill=(120, 170, 240, int(a * 0.9)))


def tank_truck(d, cx, cy, s_=1.0, a=255):
    """Бензовоз."""
    rr(d, (cx - 190 * s_, cy - 70 * s_, cx + 90 * s_, cy), 34 * s_, fill=(90, 130, 200, a))
    rr(d, (cx + 90 * s_, cy - 60 * s_, cx + 190 * s_, cy), 10 * s_, fill=(60, 96, 160, a))
    rr(d, (cx + 110 * s_, cy - 52 * s_, cx + 170 * s_, cy - 20 * s_), 6 * s_, fill=(150, 190, 240, a))
    for x in (cx - 140 * s_, cx - 60 * s_, cx + 140 * s_):
        circle(d, x, cy + 18 * s_, 26 * s_, fill=(40, 52, 80, a))
        circle(d, x, cy + 18 * s_, 11 * s_, fill=(120, 140, 180, a))


def steps_up(d, x0, y0, w, h, n, t, a=255, col=(90, 140, 220), label_year=True):
    """Лестница налогов: ступени, растущие вверх; последняя подпрыгивает."""
    sw = w / n
    for i in range(n):
        p = ease_out(seg(t, i * 0.22, i * 0.22 + 0.5))
        if p <= 0.02:
            continue
        hh = h * (i + 1) / n * p
        jump = 0
        if i == n - 1:
            jump = -14 * abs(math.sin(t * 3.0)) * clamp(seg(t, n * 0.22, n * 0.22 + 1.6))
        rr(d, (x0 + i * sw, y0 - hh + jump, x0 + (i + 1) * sw - 8, y0), 6, fill=col + (int(a * 0.95),))
        if label_year and p > 0.6:
            d.text(((x0 + i * sw + sw / 2) * S, (y0 + 34) * S), "%d" % (i + 1), font=font(26, 700, True),
                   anchor="mm", fill=GREY + (int(a * p),))


def price_board(d, cx, cy, value, a=255, w=420, label="АИ-95"):
    """Табло заправки."""
    rr(d, (cx - w / 2, cy - 90, cx + w / 2, cy + 90), 16, fill=(10, 18, 38, a))
    rr(d, (cx - w / 2, cy - 90, cx + w / 2, cy + 90), 16, outline=(90, 130, 200, a), width=4)
    d.text((cx * S, (cy - 48) * S), label, font=font(30, 800), anchor="mm", fill=GREY + (a,))
    d.text((cx * S, (cy + 22) * S), "%.2f" % value, font=font(74, 800, True), anchor="mm", fill=GOLD + (a,))


def feather(d, cx, cy, a=255, ang=0.0, s_=1.0):
    """Перо: стержень с бородками."""
    pts = []
    for i in range(18):
        u = i / 17.0
        x = cx + math.sin(u * 2.4 + ang) * 40 * s_ - u * 14 * s_
        y = cy - 150 * s_ + u * 300 * s_
        pts.append((x, y))
    prev = None
    for p_ in pts:
        if prev:
            line(d, prev, p_, (225, 235, 255, a), 7 * s_)
        prev = p_
    for i in range(16):
        u = i / 15.0
        x = cx + math.sin(u * 2.4 + ang) * 40 * s_ - u * 14 * s_
        y = cy - 144 * s_ + u * 288 * s_
        wdt = (1 - abs(u - 0.45) * 1.5) * 64 * s_
        if wdt < 6:
            continue
        line(d, (x, y), (x - wdt, y - 22 * s_), (195, 215, 250, int(a * 0.85)), 4 * s_)
        line(d, (x, y), (x + wdt, y - 22 * s_), (195, 215, 250, int(a * 0.85)), 4 * s_)


def rocket(d, cx, cy, s_=1.0, a=255, col=RED, flame=1.0):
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


def line_chart(d, x0, y0, w, h, pts, p=1.0, a=255, col=CYAN, width=5):
    prev = None
    for (u, v) in pts:
        if u > p:
            break
        x = x0 + w * u
        y = y0 + h - h * v
        if prev:
            line(d, prev, (x, y), col + (a,), width)
        prev = (x, y)
    return prev


# ───────────────────────── сцены ─────────────────────────
def s01(d, t, D):
    """Нефть вниз, заправка вверх."""
    fx = {"tone": (14, 22, 48)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 1): заправка — пистолет в баке, счётчик колонки крутится,
    # на полный кадр 2,5 с, приглушено/тонировано, надписи v1 рисуются дальше поверх как были.
    # Его замечание (лист целого, run 53323324653): серое поле на листе — это НЕ пропажа
    # материала, а статичная проба ловила кадр РОВНО в середине перехода 0,4 с (картинка на
    # полпути между «не нарисовано» и «100%» выглядит плоским серым пятном). Тайминг подобран
    # так, чтобы ни один целый кадр 1 кадр/с не попадал в переход (0,96 с в сторону от начала
    # сцены) — на любой целой секунде вставка либо полностью открыта, либо полностью закрыта.
    if 0.96 <= t < 3.39:
        realnoe.fon(d, 1, 0, t - 0.96, 2.43, dim=0.45, tone=(20, 60, 120))
    d.text((520 * S, 180 * S), T["oil_down"], font=font(50, 800), anchor="mm",
           fill=CYAN + (int(255 * ease_out(seg(t, 0.0, 0.36))),))
    pts = [(0.0, 0.8), (0.2, 0.74), (0.4, 0.6), (0.6, 0.45), (0.8, 0.34), (1.0, 0.26)]
    line_chart(d, 240, 260, 560, 300, pts, seg(t, 0.2, 1.4), 255, CYAN)
    if t > 1.0:
        p = ease_out(seg(t, 1.0, 1.5))
        arrow(d, (760, 420), (820, 540), CYAN, 7, 24, p)
    # заправка
    if t > 1.3:
        pb = spring(seg(t, 1.3, 1.9))
        price_board(d, 1420, 340, 52.9 + 2.4 * ease_out(seg(t, 2.0, 3.2)), int(255 * pb))
        arrow(d, (1420, 520), (1420, 440), RED, 8, 26, ease_out(seg(t, 2.0, 2.6)))
        d.text((1420 * S, 600 * S), T["pump_up"], font=fit_font(d, T["pump_up"], 620, 46, 800),
               anchor="mm", fill=RED + (int(255 * seg(t, 2.1, 2.6)),))
    if t > 0.6:
        nozzle(d, 980, 760, 1.5, int(255 * seg(t, 0.6, 1.1)), (t - 0.6) * 0.5)
    DUST.draw(d, t, 0.4)
    return fx


def s02(d, t, D):
    """Это не ошибка: нефти в литре мало."""
    fx = {"tone": (16, 24, 52)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 2): качалка в поле либо морская платформа — окно увеличено
    # до ≈33% ширины (его замечание «окна слишком мелкие»), в стороне от заголовка (y115-220)
    # и стакана (x810-1110). Тайминг подобран так, чтобы переходы 0,6 с не попадали ни на одну
    # целую секунду (его замечание про серые поля на листе целого — это переход, пойманный
    # статичным кадром, а не пропавший материал).
    if 0.44 <= t < 2.43:
        realnoe.okno(d, 2, 0, 1600, 480, 630, 340, t - 0.44, 1.99, scene="s02")
    d.text((960 * S, 180 * S), T["not_error"], font=font(56, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.4))),))
    glass(d, 960, 620, 300, 460, 0.92, int(255 * ease_out(seg(t, 0.3, 0.9))))
    if t > 1.1:
        p = ease_out(seg(t, 1.1, 1.7))
        d.text((960 * S, 620 * S), "?", font=font(int(150 * p), 800), anchor="mm", fill=GOLD + (int(255 * p),))
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        d.text((960 * S, 930 * S), T["less_oil"], font=fit_font(d, T["less_oil"], 1600, 46, 800),
               anchor="mm", fill=WHITE + (int(255 * pp),))
    return fx


def s03(d, t, D):
    """Разольём литр на слои."""
    fx = {"tone": (18, 26, 56), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 170 * S), T["will_split"], font=font(int(62 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    layered_litre(d, 820, 640, 320, 520, max(0.0, t - 0.5), 5, int(255 * ease_out(seg(t, 0.4, 0.9))))
    return fx


def s04(d, t, D):
    """Обещание."""
    fx = {"tone": (16, 26, 58), "energy": 1.15}
    for i, ln in enumerate(T["promise"].split("\n")):
        p = ease_out(seg(t, 0.0 + i * 0.3, 0.6 + i * 0.3))
        d.text((960 * S, (330 + i * 86) * S), ln, font=fit_font(d, ln, 1700, 52, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    pl = ease_out(seg(t, 0.35, 1.2))
    rr(d, (960 - 440 * pl, 460, 960 + 440 * pl, 468), 4, fill=GOLD + (235,))
    if t > 1.4:
        badge(d, 960, 630, T["promise_badge"], CYAN, spring(seg(t, 1.4, 2.1)))
    if t > 1.9:
        p = seg(t, 1.9, 2.4)
        rr(d, (560, 800, 1360, 826), 13, fill=(16, 26, 54, int(220 * p)))
        rr(d, (560, 800, 760, 826), 13, fill=CYAN + (int(235 * p),))
        for i, lab in enumerate(("СЛОИ ЛИТРА", "ЛЕСТНИЦА", "ДЕМПФЕР", "РАКЕТА И ПЕРО")):
            x = 640 + i * 240
            pi = seg(t, 2.2 + i * 0.26, 2.5 + i * 0.26)
            circle(d, x, 813, 9 + 5 * pi * (1 - clamp(seg(t, 2.5 + i * 0.26, 2.9 + i * 0.26))),
                   fill=(GOLD if pi > 0.4 else GREY) + (int(235 * p),))
            d.text((x * S, 868 * S), lab, font=font(24, 700), anchor="mm",
                   fill=(WHITE if pi > 0.5 else GREY) + (int(220 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s05(d, t, D):
    """Берём один литр."""
    fx = {"tone": (16, 24, 50)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 4): пистолет колонки крупно, окно увеличено до ≈33%
    # ширины (его замечание «окна слишком мелкие») — верхний правый угол, в стороне от
    # заголовка/подзаголовка и пистолета/стакана v1. Тайминг подобран так, чтобы переходы
    # 0,6 с не попадали ни на одну целую секунду (серые поля на листе целого — пойманный
    # переход, а не пропавший материал).
    if 0.08 <= t < 2.35:
        realnoe.okno(d, 4, 0, 1600, 230, 630, 340, t - 0.08, 2.27, scene="s05")
    d.text((960 * S, 170 * S), T["one_litre"], font=font(66, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    d.text((960 * S, 250 * S), T["usual"], font=font(32, 700), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.3, 0.8))),))
    nozzle(d, 640, 420, 1.6, 255, t * 0.6)
    glass(d, 960, 700, 320, 480, clamp(seg(t, 0.5, 2.2)), 255)
    if t / D > 0.72:
        percent_p = ease_out(seg(t / D, 0.72, 0.95))
        d.text((1420 * S, 700 * S), "1 Л", font=font(96, 800, True), anchor="mm",
               fill=GOLD + (int(255 * percent_p),))
    return fx


def s06(d, t, D):
    """Нефть — меньше трети."""
    fx = {"tone": (16, 26, 54)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 5): сырая нефть — бочки, чёрная жидкость, окно увеличено
    # до ≈36% ширины (его замечание «окна слишком мелкие») — верхняя свободная полоса
    # безопасна при любой ширине (плашка начинается только с y440, литр — с y370).
    if 0.3 <= t < 1.8:
        realnoe.okno(d, 5, 0, 1480, 230, 700, 380, t - 0.3, 1.5, scene="s06")
    layered_litre(d, 760, 620, 330, 540, 10.0, 1, 255, 0)
    p = spring(seg(t, 0.3, 1.0))
    plate(d, 1480, 500, T["l_oil"], 560, 120, (22, 40, 80), CYAN, int(245 * p), 52, T["under_third"])
    if t / D > 0.56:
        pp = ease_out(seg(t / D, 0.56, 0.86))
        d.text((1480 * S, 700 * S), "ВСЁ ОСТАЛЬНОЕ — УЖЕ НЕ НЕФТЬ", font=fit_font(d, "ВСЁ ОСТАЛЬНОЕ — УЖЕ НЕ НЕФТЬ", 700, 40, 800),
               anchor="mm", fill=WHITE + (int(255 * pp),))
    return fx


def s07(d, t, D):
    """Налоги — больше половины."""
    fx = {"tone": (26, 24, 50), "energy": 1.1}
    layered_litre(d, 760, 620, 330, 540, 10.0, 2, 255, 1)
    p = spring(seg(t, 0.2, 0.8))
    plate(d, 1480, 380, T["l_tax"], 560, 120, (54, 42, 16), GOLD, int(245 * p), 52, T["over_half"])
    for i, k in enumerate(("tax1", "tax2", "tax3")):
        pp = spring(seg(t, 0.9 + i * 0.4, 1.5 + i * 0.4))
        if pp <= 0.01:
            continue
        plate(d, 1480, 560 + i * 120 - 30 * (1 - pp), T[k], 560, 96, (16, 26, 54), GOLD, int(240 * pp), 38)
    return fx


def s08(d, t, D):
    """Заправляешь не машину, а бюджет."""
    fx = {"tone": (28, 26, 54), "energy": 1.15}
    d.text((960 * S, 180 * S), T["fill_budget"], font=font(54, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.4))),))
    nozzle(d, 560, 500, 1.6, 255, t * 0.7)
    # здание казны с куполом
    p = spring(seg(t, 0.4, 1.0))
    if p > 0.01:
        cx, cy = 1320, 820
        rr(d, (cx - 230, cy - 300, cx + 230, cy), 10, fill=(44, 70, 128, int(245 * p)))
        poly(d, [(cx - 250, cy - 300), (cx, cy - 400), (cx + 250, cy - 300)], fill=(62, 94, 164, int(245 * p)))
        circle(d, cx, cy - 400, 44, fill=GOLD + (int(245 * p),))
        for i in range(6):
            x = cx - 190 + i * 76
            rr(d, (x - 14, cy - 250, x + 14, cy - 30), 4, fill=(96, 132, 206, int(245 * p)))
    # монеты летят в казну
    if t > 0.9:
        for i in range(8):
            u = ((t - 0.9) * 0.5 + i / 8.0) % 1.0
            x = 660 + (1250 - 660) * u
            y = 640 - math.sin(u * math.pi) * 220
            coin(d, x, y, 24, 235)
    if t / D > 0.62:
        pp = spring(seg(t / D, 0.62, 0.88))
        d.text((960 * S, 970 * S), T["fill_budget2"], font=fit_font(d, T["fill_budget2"], 1500, 56, 800),
               anchor="mm", fill=GOLD + (int(255 * pp),))
    return fx


def s09(d, t, D):
    """Переработка."""
    fx = {"tone": (16, 24, 52)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 7): нефтеперерабатывающий завод — НА ПОЛНЫЙ КАДР, два
    # файла по очереди (особенности материала: на позицию 7 два файла, один кадр дважды не
    # повторять) — без приглушения, ставим npz_kolonny_01 полным кадром (его слово: «очень
    # хороший кадр, ставь его полным»). Тайминг подобран так, чтобы переходы 0,4 с не
    # попадали ни на одну целую секунду (серые поля на листе целого — пойманный переход).
    if 1.58 <= t < 2.57:
        realnoe.fon_polny(d, 7, 0, t - 1.58, 0.99)
    elif 2.57 <= t < 3.57:
        realnoe.fon_polny(d, 7, 1, t - 2.57, 1.0)
    layered_litre(d, 520, 620, 280, 500, 10.0, 3, 255, 2, False)
    plate(d, 1300, 340, T["l_refine"], 700, 120, (20, 46, 38), MINT,
          int(245 * spring(seg(t, 0.1, 0.7))), 50, T["refine_sub"])
    p = ease_out(seg(t, 0.6, 1.3))
    if p > 0.01:
        factory(d, 1300, 820, 420, (54, 78, 128), int(245 * p))
        for i in range(3):
            for j in range(4):
                u = ((t * 0.6) + j / 4.0) % 1.0
                x = 1300 - 126 + i * 126
                circle(d, x, 560 - u * 120, 14 * (1 - u) + 4, fill=(150, 170, 210, int(120 * (1 - u) * p)))
    return fx


def s10(d, t, D):
    """Перевозка."""
    fx = {"tone": (16, 26, 54)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 8). Его замечание 02.01 по контактному листу (run
    # 53318679748): cisterny_zhd_01 (позиция 8, idx 0) — не состав, а две ржавые ёмкости
    # в траве среди мусора, похоже на свалку — НЕ СТАВИТЬ вовсе, на позиции 8 остаются
    # только idx 1 (трубопровод) и idx 2 (бензовоз), два окна вместо трёх — «цистерна,
    # труба, бензовоз» диктор договаривает голосом. Окна увеличены до ≈36% ширины (его
    # замечание «окна слишком мелкие») — середина свободной полосы между плашкой (y240-390)
    # и дорогой/бензовозом v1 (y690-804), там безопасно при любой ширине. Тайминг подобран
    # так, чтобы переходы 0,6 с не попадали ни на одну целую секунду (серые поля на листе
    # целого — пойманный переход, а не пропавший материал).
    if t < 2.26:
        realnoe.okno(d, 8, 1, 1550, 520, 700, 220, t - 0.3, 1.96, edge_out=False, scene="s10")
    elif t < 4.06:
        realnoe.okno(d, 8, 2, 1550, 520, 700, 220, t - 2.26, 1.8, edge_in=False, scene="s10")
    layered_litre(d, 520, 620, 280, 500, 10.0, 4, 255, 3, False)
    plate(d, 1320, 300, T["l_transport"], 700, 120, (28, 26, 60), VIOLET,
          int(245 * spring(seg(t, 0.1, 0.7))), 50, T["transport_sub"])
    # дорога и бензовоз
    p = ease_out(seg(t, 0.5, 1.1))
    if p > 0.01:
        rr(d, (860, 780, 1860, 800), 6, fill=(70, 90, 130, int(235 * p)))
        for i in range(9):
            x = 880 + ((i * 120 + t * 160) % 980)
            rr(d, (x, 786, x + 54, 794), 4, fill=(150, 175, 215, int(200 * p)))
        tank_truck(d, 900 + ((t * 150) % 900), 760, 1.0, int(245 * p))
    return fx


def s11(d, t, D):
    """Заправка зарабатывает копейки."""
    fx = {"tone": (18, 24, 50)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 9): общий план АЗС без вывесок, окно увеличено до ≈39%
    # ширины (его замечание «окна слишком мелкие») — нижняя полоса ниже литра (литр до
    # y870, окно с запасом от y925). Тайминг подобран так, чтобы переходы 0,6 с не попадали
    # ни на одну целую секунду.
    if 0.46 <= t < 2.45:
        realnoe.okno(d, 9, 0, 960, 1000, 750, 150, t - 0.46, 1.99, scene="s11")
    layered_litre(d, 520, 620, 280, 500, 10.0, 5, 255, 4, False)
    plate(d, 1320, 300, T["l_station"], 700, 120, (52, 20, 36), RED,
          int(245 * spring(seg(t, 0.1, 0.7))), 50, T["station_kop"])
    p = spring(seg(t, 0.7, 1.3))
    if p > 0.01:
        coin(d, 1140, 680, 44, int(245 * p))
        d.text((1320 * S, 680 * S), "≈ 2–3 КОП.", font=font(56, 800, True), anchor="mm", fill=GOLD + (int(255 * p),))
        d.text((1320 * S, 760 * S), "С ЛИТРА", font=font(30, 700), anchor="mm", fill=GREY + (int(235 * p),))
    if t / D > 0.72:
        nozzle(d, 1700, 700, 1.1, int(220 * seg(t / D, 0.72, 0.95)), 0.0)
    return fx


def s12(d, t, D):
    """Падает только малая часть."""
    fx = {"tone": (16, 26, 56), "energy": 1.1}
    d.text((960 * S, 150 * S), T["why_no_fall"], font=fit_font(d, T["why_no_fall"], 1600, 54, 800),
           anchor="mm", fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    layered_litre(d, 760, 640, 330, 520, 10.0, 5, 255, 0)
    # стрелка вниз только у нефтяного слоя
    if t > 0.9:
        p = ease_out(seg(t, 0.9, 1.6))
        arrow(d, (1240, 830), (1240, 900), CYAN, 8, 26, p)
        d.text((1420 * S, 880 * S), T["falls_only"], font=fit_font(d, T["falls_only"], 560, 38, 800),
               anchor="mm", fill=CYAN + (int(255 * p),))
    return fx


def s13(d, t, D):
    """Налоги прописаны в рублях заранее."""
    fx = {"tone": (24, 24, 52)}
    d.text((960 * S, 200 * S), T["tax_fixed"], font=fit_font(d, T["tax_fixed"], 1600, 56, 800),
           anchor="mm", fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    # лист закона
    p = spring(seg(t, 0.4, 1.0))
    if p > 0.01:
        rr(d, (700, 330 - 30 * (1 - p), 1220, 820 - 30 * (1 - p)), 14, fill=(226, 232, 244, int(245 * p)))
        for i in range(9):
            y = 400 + i * 46 - 30 * (1 - p)
            rr(d, (740, y, 1180 - (140 if i % 3 == 2 else 0), y + 10), 4, fill=(120, 136, 170, int(220 * p)))
        d.text((960 * S, (370 - 30 * (1 - p)) * S), "АКЦИЗ, ₽ ЗА ТОННУ", font=font(34, 800), anchor="mm",
               fill=(26, 38, 70, int(255 * p)))
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        d.text((1540 * S, 560 * S), T["tax_grow"], font=fit_font(d, T["tax_grow"], 560, 44, 800),
               anchor="mm", fill=GOLD + (int(255 * pp),))
        arrow(d, (1540, 700), (1540, 600), GOLD, 7, 24, pp)
    return fx


def s14(d, t, D):
    """Лестница, которая едет только вверх."""
    fx = {"tone": (20, 26, 56), "energy": 1.15}
    # КОМБИ (БРИФ-КОМБИ.md, строка 10): реальная лестница/ступени крупно, окно увеличено до
    # ≈36% ширины (его замечание «окна слишком мелкие»). Его замечание по гейту (run
    # 53318913529): steps_up() подписывает номер ступени под ступенями (y≈894-907) —
    # окно ниже (y935-1075), номера ступеней не трогаю. Тайминг подобран так, чтобы
    # переходы 0,6 с не попадали ни на одну целую секунду (серые поля на листе целого —
    # пойманный переход, а не пропавший материал).
    if 1.26 <= t < 2.90:
        realnoe.okno(d, 10, 0, 960, 1005, 700, 140, t - 1.26, 1.64, scene="s14")
    d.text((960 * S, 150 * S), T["ladder"], font=fit_font(d, T["ladder"], 1500, 54, 800), anchor="mm",
           fill=GOLD + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    steps_up(d, 420, 860, 1100, 520, 7, max(0.0, t - 0.3), 255, (90, 140, 220))
    if t / D > 0.66:
        p = ease_out(seg(t / D, 0.66, 0.92))
        d.text((1660 * S, 500 * S), "ВНИЗ\nНЕ ЕЗДИТ", font=font(44, 800), anchor="mm", fill=RED + (int(255 * p),))
        cross(d, 1660, 700, 60, RED, seg(t / D, 0.7, 0.95), 10)
    return fx


def s15(d, t, D):
    """Нефть продают за доллары."""
    fx = {"tone": (16, 26, 54)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 11): табло курсов валют либо пачка долларов, окно
    # увеличено до ≈39% ширины (его замечание «окна слишком мелкие») — нижняя полоса,
    # свободная от бочки/стрелки/монеты и подписи v1 (всё выше y790). Тайминг подобран так,
    # чтобы переходы 0,6 с не попадали ни на одну целую секунду.
    if 0.3 <= t < 2.04:
        realnoe.okno(d, 11, 0, 960, 970, 750, 190, t - 0.3, 1.74, scene="s15")
    d.text((960 * S, 180 * S), T["dollars"], font=font(58, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    p = spring(seg(t, 0.3, 0.9))
    if p > 0.01:
        # бочка
        cx, cy = 620, 640
        rr(d, (cx - 110, cy - 150, cx + 110, cy + 150), 40, fill=(60, 96, 160, int(245 * p)))
        for i in range(3):
            rr(d, (cx - 110, cy - 90 + i * 80, cx + 110, cy - 72 + i * 80), 6, fill=(100, 140, 210, int(245 * p)))
        arrow(d, (760, 640), (900, 640), GOLD, 8, 26, ease_out(seg(t, 0.8, 1.4)))
        coin(d, 1060, 640, 72, int(245 * spring(seg(t, 1.0, 1.6))), "$")
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        d.text((1480 * S, 640 * S), "ВЫРУЧКА — В ДОЛЛАРАХ", font=fit_font(d, "ВЫРУЧКА — В ДОЛЛАРАХ", 620, 42, 800),
               anchor="mm", fill=GOLD + (int(255 * pp),))
    return fx


def s16(d, t, D):
    """Слабый рубль — экспорт выгоднее."""
    fx = {"tone": (26, 24, 52), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 12): танкер у терминала, погрузка топлива. Его слово
    # (разбор листа целого): tanker_terminal_01 — один из самых сильных кадров архива,
    # перевожу из маленького окна в полный кадр (приглушён/тонирован, надписи v1 поверх,
    # как s01/s09/s25). Тайминг подобран так, чтобы переход 0,4 с не попадал ни на одну
    # целую секунду.
    if 1.5 <= t < 3.39:
        realnoe.fon(d, 12, 0, t - 1.5, 1.89, dim=0.45, tone=(20, 60, 120))
    d.text((960 * S, 150 * S), T["weak_ruble"], font=font(58, 800), anchor="mm",
           fill=RED + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    pts = [(0.0, 0.8), (0.25, 0.7), (0.5, 0.52), (0.75, 0.38), (1.0, 0.24)]
    line_chart(d, 300, 280, 620, 320, pts, seg(t, 0.2, 1.4), 255, RED)
    if t > 1.2:
        p = spring(seg(t, 1.2, 1.9))
        plate(d, 1380, 420, T["export_better"], 760, 140, (16, 26, 54), GOLD, int(245 * p), 42)
        arrow(d, (1000, 640), (1180, 640), GOLD, 8, 26, ease_out(seg(t, 1.6, 2.2)))
    if t / D > 0.68:
        pp = ease_out(seg(t / D, 0.68, 0.94))
        tank_truck(d, 1400, 860, 1.0, int(235 * pp))
        arrow(d, (1620, 820), (1800, 820), GOLD, 7, 24, pp)
    return fx


def s17(d, t, D):
    """Демпфер."""
    fx = {"tone": (18, 28, 58), "energy": 1.1}
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 160 * S), T["damper"], font=font(int(76 * (0.86 + 0.14 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    d.text((960 * S, 250 * S), T["damper_sub"], font=fit_font(d, T["damper_sub"], 1500, 32, 700),
           anchor="mm", fill=GREY + (int(235 * ease_out(seg(t, 0.4, 0.9))),))
    # казна → завод
    p = ease_out(seg(t, 0.6, 1.2))
    if p > 0.01:
        cx = 520
        rr(d, (cx - 180, 560, cx + 180, 800), 10, fill=(44, 70, 128, int(245 * p)))
        poly(d, [(cx - 200, 560), (cx, 470), (cx + 200, 560)], fill=(62, 94, 164, int(245 * p)))
        circle(d, cx, 470, 34, fill=GOLD + (int(245 * p),))
        factory(d, 1400, 800, 380, (54, 78, 128), int(245 * p))
        for i in range(6):
            u = ((t - 0.6) * 0.5 + i / 6.0) % 1.0
            x = 720 + (1200 - 720) * u
            coin(d, x, 660 - math.sin(u * math.pi) * 90, 26, int(235 * p))
    if t / D > 0.74:
        pp = ease_out(seg(t / D, 0.74, 0.96))
        d.text((960 * S, 950 * S), "ЧТОБЫ ТОПЛИВО ОСТАЛОСЬ В СТРАНЕ", font=font(42, 800), anchor="mm",
               fill=WHITE + (int(255 * pp),))
    return fx


def s18(d, t, D):
    """Парадокс: сдерживают твоими же налогами."""
    fx = {"tone": (28, 24, 56), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 180 * S), T["paradox"], font=font(int(70 * (0.88 + 0.12 * p0)), 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p0)),))
    # круг: ты → налоги → бюджет → завод → цена → ты
    cx, cy, r = 960, 620, 230
    steps = ("ТЫ", "НАЛОГИ", "БЮДЖЕТ", "ЗАВОД", "ЦЕНА")
    for i, lab in enumerate(steps):
        ang = -math.pi / 2 + i * 2 * math.pi / len(steps)
        x = cx + math.cos(ang) * r
        y = cy + math.sin(ang) * r
        p = spring(seg(t, 0.4 + i * 0.3, 1.0 + i * 0.3))
        if p <= 0.01:
            continue
        circle(d, x, y, 76 * p, fill=(20, 34, 70, int(245 * p)))
        circle(d, x, y, 76 * p, outline=GOLD + (int(220 * p),), width=3)
        d.text((x * S, y * S), lab, font=fit_font(d, lab, 130, 30, 800), anchor="mm", fill=WHITE + (int(255 * p),))
        if i:
            a0 = -math.pi / 2 + (i - 1) * 2 * math.pi / len(steps)
            pa = ease_out(seg(t, 0.7 + (i - 1) * 0.3, 1.1 + (i - 1) * 0.3))
            for k in range(10):
                u = k / 9.0 * pa
                aa = a0 + (ang - a0) * u
                circle(d, cx + math.cos(aa) * r, cy + math.sin(aa) * r, 4, fill=GOLD + (170,))
    if t / D > 0.78:
        pp = ease_out(seg(t / D, 0.78, 0.97))
        d.text((960 * S, 960 * S), T["paradox_sub"], font=fit_font(d, T["paradox_sub"], 1600, 40, 800),
               anchor="mm", fill=GOLD + (int(255 * pp),))
    return fx


def s19(d, t, D):
    """Цена почти никогда не идёт вниз."""
    fx = {"tone": (24, 22, 50)}
    d.text((960 * S, 160 * S), T["never_down"], font=fit_font(d, T["never_down"], 1600, 56, 800),
           anchor="mm", fill=RED + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    # ступенчатая цена: вверх резко, вниз почти никак
    pts = [(0.0, 0.3), (0.1, 0.3), (0.12, 0.52), (0.3, 0.5), (0.32, 0.68), (0.5, 0.66),
           (0.52, 0.82), (0.72, 0.8), (0.74, 0.92), (1.0, 0.9)]
    line_chart(d, 300, 300, 1320, 480, pts, seg(t, 0.3, D * 0.85), 255, GOLD, 6)
    if t / D > 0.72:
        p = ease_out(seg(t / D, 0.72, 0.95))
        price_board(d, 1500, 880, 55.3, int(245 * p))
    return fx


def s20(d, t, D):
    """Ракета и перо."""
    fx = {"tone": (20, 26, 56), "energy": 1.25}
    pr = seg(t, 0.1, 0.9)
    y = 880 - 520 * ease_out(pr, 2)
    rocket(d, 620, y, 1.2, 255, RED, 1.0)
    d.text((520 * S, 220 * S), T["rocket"], font=fit_font(d, T["rocket"], 620, 46, 800), anchor="mm",
           fill=RED + (int(255 * ease_out(seg(t, 0.5, 1.0))),))
    if t > 1.2:
        pf = seg(t, 1.2, D * 0.92)
        fy = 300 + 520 * ease_io(pf)
        feather(d, 1400, fy, 255, math.sin(t * 1.6) * 0.6, 1.25)
        d.text((1400 * S, 220 * S), T["feather"], font=fit_font(d, T["feather"], 760, 46, 800), anchor="mm",
               fill=CYAN + (int(255 * ease_out(seg(t, 1.4, 1.9))),))
    return fx


def s21(d, t, D):
    """Название эффекта."""
    fx = {"tone": (18, 26, 56), "energy": 1.1}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 430 * S), T["effect_name"], font=fit_font(d, T["effect_name"], 1600, int(84 * (0.86 + 0.14 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.4, 1.1))
    rr(d, (960 - 470 * pl, 500, 960 + 470 * pl, 508), 4, fill=RED + (235,))
    if t > 0.8:
        rocket(d, 480, 700, 0.9, int(235 * seg(t, 0.8, 1.2)), RED, 1.0)
        feather(d, 1440, 700, int(235 * seg(t, 1.0, 1.4)), math.sin(t * 1.4) * 0.5, 1.2)
    if t / D > 0.66:
        pp = ease_out(seg(t / D, 0.66, 0.92))
        d.text((960 * S, 900 * S), "ПОДНИМАЮТ СРАЗУ. ОПУСКАЮТ МЕДЛЕННО.", font=fit_font(d, "ПОДНИМАЮТ СРАЗУ. ОПУСКАЮТ МЕДЛЕННО.", 1500, 44, 800),
               anchor="mm", fill=WHITE + (int(255 * pp),))
    return fx


def s22(d, t, D):
    """Что ещё двигает ценник."""
    fx = {"tone": (16, 24, 52)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 14): рабочие на установке завода (окно), поток машин на
    # трассе летом (ПОЛНЫЙ КАДР — его слово: trassa_leto_01 в тройку сильнейших кадров
    # архива), комбайн в поле (окно) — верхняя полоса над тремя карточками v1 (они
    # начинаются с y370). Окна увеличены до ≈35% ширины (его замечание «окна слишком
    # мелкие»). Тайминги подобраны так, чтобы переходы не попадали ни на одну целую секунду
    # (серые поля на листе целого — пойманный переход, а не пропавший материал).
    if 0.62 <= t < 2.26:
        realnoe.okno(d, 14, 0, 960, 195, 680, 280, t - 0.62, 1.64, scene="s22")
    elif 2.19 <= t < 4.05:
        realnoe.fon(d, 14, 1, t - 2.19, 1.86, dim=0.45, tone=(20, 60, 120))
    elif 4.63 <= t < 6.26:
        realnoe.okno(d, 14, 2, 960, 195, 680, 280, t - 4.63, 1.63, scene="s22")
    for i, k in enumerate(("plus1", "plus2", "plus3")):
        p = spring(seg(t, 0.1 + i * 0.5, 0.75 + i * 0.5))
        if p <= 0.01:
            continue
        x = 440 + i * 520
        y = 520 - 40 * (1 - p)
        rr(d, (x - 230, y - 150, x + 230, y + 150), 20, fill=(16, 26, 54, int(245 * p)))
        if i == 0:
            factory(d, x, y + 90, 240, (54, 78, 128), int(240 * p))
            cross(d, x, y + 10, 60, RED, seg(t, 0.6, 1.1), 8)
        elif i == 1:
            house(d, x, y + 110, 200, (58, 84, 140), int(240 * p))
            circle(d, x + 80, y - 60, 40, fill=GOLD + (int(220 * p),))
        else:
            for j in range(5):
                rr(d, (x - 120 + j * 56, y + 20, x - 94 + j * 56, y + 110), 8, fill=(200, 170, 70, int(235 * p)))
        d.text((x * S, (y + 190) * S), T[k], font=fit_font(d, T[k], 440, 34, 800), anchor="mm",
               fill=WHITE + (int(245 * p),))
    if t / D > 0.78:
        pp = ease_out(seg(t / D, 0.78, 0.96))
        d.text((960 * S, 900 * S), "И ВСЁ ЭТО — НЕ ПРО МИРОВУЮ НЕФТЬ", font=font(44, 800), anchor="mm",
               fill=GREY + (int(235 * pp),))
    return fx


def s23(d, t, D):
    """Ценник живёт своей жизнью."""
    fx = {"tone": (18, 26, 54), "energy": 1.1}
    d.text((960 * S, 200 * S), T["own_life"], font=fit_font(d, T["own_life"], 1500, 62, 800),
           anchor="mm", fill=GOLD + (int(255 * ease_out(seg(t, 0.0, 0.45))),))
    price_board(d, 960, 560, 54.9 + 0.1 * math.floor(t * 2), 255, 560)
    if t / D > 0.5:
        p = ease_out(seg(t / D, 0.5, 0.8))
        pts = [(0.0, 0.5), (0.3, 0.55), (0.6, 0.45), (1.0, 0.4)]
        line_chart(d, 300, 760, 520, 180, pts, 1.0, int(200 * p), GREY, 4)
        d.text((560 * S, 980 * S), "МИРОВАЯ НЕФТЬ", font=font(28, 700), anchor="mm", fill=GREY + (int(200 * p),))
        pts2 = [(0.0, 0.3), (0.3, 0.5), (0.6, 0.62), (1.0, 0.8)]
        line_chart(d, 1100, 760, 520, 180, pts2, 1.0, int(235 * p), GOLD, 5)
        d.text((1360 * S, 980 * S), "ТВОЯ ЗАПРАВКА", font=font(28, 700), anchor="mm", fill=GOLD + (int(235 * p),))
    return fx


def s24(d, t, D):
    """На что смотреть."""
    fx = {"tone": (16, 26, 56)}
    for i, k in enumerate(("watch1", "watch2")):
        p = spring(seg(t, 0.1 + i * 0.5, 0.8 + i * 0.5))
        if p <= 0.01:
            continue
        plate(d, 960, 350 + i * 180 - 40 * (1 - p), T[k], 980, 130, (16, 26, 54),
              (CYAN if i == 0 else GOLD), int(245 * p), 52)
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        d.text((960 * S, 700 * S), T["watch_sub"], font=fit_font(d, T["watch_sub"], 1500, 36, 700),
               anchor="mm", fill=GREY + (int(235 * pp),))
    if t / D > 0.74:
        p2 = ease_out(seg(t / D, 0.74, 0.96))
        nozzle(d, 760, 880, 1.0, int(220 * p2), 0.0)
        coin(d, 1160, 880, 40, int(220 * p2), "$")
    return fx


def s25(d, t, D):
    """Финал: покупаешь бюджет."""
    fx = {"tone": (20, 30, 62), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 15): заправка на рассвете, уезжающая машина — приглушённый
    # фон 45% за финальной надписью v1 на всю сцену. По докладу сборщика позиция 15 пустая
    # (файла нет) — realnoe.fon() тогда ничего не рисует и логирует «ВСТАВКА ПРОПУЩЕНА:
    # позиция 15», сцена v1 работает сама, рендер не падает.
    realnoe.fon(d, 15, 0, t, D, dim=0.45, tone=(20, 60, 120))
    d.text((960 * S, 230 * S), T["final1"], font=font(60, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.45))),))
    p = spring(seg(t, 0.6, 1.3))
    d.text((960 * S, 360 * S), T["final2"], font=fit_font(d, T["final2"], 1700, 62, 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    if t > 1.2:
        pp = ease_out(seg(t, 1.2, 1.9))
        # машина, в багажнике которой здание казны
        cx = 820
        rr(d, (cx - 230, 700, cx + 230, 800), 26, fill=(70, 100, 160, int(245 * pp)))
        rr(d, (cx - 140, 630, cx + 90, 710), 18, fill=(90, 130, 200, int(245 * pp)))
        circle(d, cx - 140, 810, 42, fill=(40, 52, 80, int(245 * pp)))
        circle(d, cx + 140, 810, 42, fill=(40, 52, 80, int(245 * pp)))
        cx2 = 1340
        rr(d, (cx2 - 110, 640, cx2 + 110, 800), 8, fill=(44, 70, 128, int(245 * pp)))
        poly(d, [(cx2 - 125, 640), (cx2, 580), (cx2 + 125, 640)], fill=(62, 94, 164, int(245 * pp)))
        circle(d, cx2, 580, 22, fill=GOLD + (int(245 * pp),))
        arrow(d, (cx + 250, 740), (cx2 - 140, 740), GOLD, 6, 22, ease_out(seg(t, 1.8, 2.4)))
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
        d.text((960 * S, 580 * S), T["next_topic"], font=fit_font(d, T["next_topic"], 1600, 44, 800),
               anchor="mm", fill=GOLD + (int(255 * pp),))
        d.text((960 * S, 650 * S), T["next_sub"], font=font(32, 700), anchor="mm", fill=GREY + (int(255 * pp),))
    if t / D > 0.6:
        nozzle(d, 500, 830, 1.0, int(220 * seg(t / D, 0.6, 0.9)), 0.0)
        coin(d, 1460, 840, 46, int(220 * seg(t / D, 0.6, 0.9)))
    DUST.draw(d, t, 0.6)
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18,
          s19, s20, s21, s22, s23, s24, s25, s26]


def intro(d, t, D):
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
