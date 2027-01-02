#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Почему зарплата не успевает за ценами» — 26 сцен, по одной на реплику.
Надписи — в texts.py. Сцена: функция (d, t, D) → словарь эффектов кадра.

ЗАМЫСЕЛ: главный образ — эскалатор, который едет вниз, и человек, шагающий вверх раз в год
на одну ступеньку. Дальше две линии (цены плавно, зарплата ступенями), корзина с едой,
средняя температура по больнице и правило про бедных."""
import math, random
from engine import (W, H, S, CYAN, GOLD, RED, MINT, VIOLET, WHITE, GREY, font, clamp, ease_out, ease_in,
                    ease_io, ease_back, spring, seg, pulse, text, fit_font, wrap, kinetic, title_block,
                    lower_third, rr, circle, line, poly, arrow, money, counter, coin, human, house,
                    factory, crane, ticker, badge, cross, check, Particles, tsize)
from texts import T
import realnoe  # КОМБИ (БРИФ-КОМБИ.md): реальные вставки — только в перечисленных брифом точках

DUST = Particles(60, 5, "dust")


def plate(d, cx, cy, txt, w=460, h=104, col=(16, 26, 54), accent=CYAN, a=255, size=40, sub=None):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 16, fill=col + (a,))
    rr(d, (cx - w / 2, cy - h / 2, cx - w / 2 + 8, cy + h / 2), 4, fill=accent + (a,))
    d.text((cx * S, (cy - (12 if sub else 0)) * S), txt, font=fit_font(d, txt, w - 60, size, 800),
           anchor="mm", fill=WHITE + (a,))
    if sub:
        d.text((cx * S, (cy + 26) * S), sub, font=fit_font(d, sub, w - 60, 26, 700), anchor="mm",
               fill=GREY + (a,))


def escalator(d, x0, y0, x1, y1, t, a=255, n=11, col=(70, 100, 165)):
    """Эскалатор, едущий вниз: ступени ползут из правого верхнего угла в левый нижний."""
    dx, dy = x1 - x0, y1 - y0
    for i in range(n):
        u = ((t * 0.16) + i / float(n)) % 1.0
        x = x1 - dx * u
        y = y1 - dy * u
        w = 150
        h = 26
        rr(d, (x - w / 2, y - h, x + w / 2, y), 6, fill=col + (a,))
        rr(d, (x - w / 2, y - h, x + w / 2, y - h + 5), 3, fill=(120, 155, 220, a))
    line(d, (x0 - 120, y0 + 20), (x1 + 120, y1 + 20), (46, 66, 110, a), 10)


def steps_fig(d, x0, y0, w, h, n, t, a=255, col=(90, 140, 220)):
    """Ступени зарплаты: ровные площадки с редкими подъёмами."""
    sw = w / n
    for i in range(n):
        p = ease_out(seg(t, i * 0.3, i * 0.3 + 0.5))
        if p <= 0.02:
            continue
        hh = h * (i + 1) / n * p
        rr(d, (x0 + i * sw, y0 - hh, x0 + (i + 1) * sw - 6, y0), 6, fill=col + (int(a * 0.95),))


def smooth_line(d, x0, y0, w, h, t, a=255, col=RED, width=6, k=1.0):
    """Плавно ползущая вверх линия цен."""
    prev = None
    p = clamp(t)
    for i in range(61):
        u = i / 60.0
        if u > p:
            break
        x = x0 + w * u
        y = y0 - h * (u ** 1.08) * k - math.sin(u * 9) * 6
        if prev:
            line(d, prev, (x, y), col + (a,), width)
        prev = (x, y)
    return prev


def basket(d, cx, cy, s_=1.0, a=255, items=5, food_share=0.5):
    """Корзина покупок: часть ячеек — еда (подсвечена)."""
    poly(d, [(cx - 150 * s_, cy - 90 * s_), (cx + 150 * s_, cy - 90 * s_),
             (cx + 110 * s_, cy + 90 * s_), (cx - 110 * s_, cy + 90 * s_)],
         fill=(44, 66, 116, a), outline=(110, 150, 210, a), width=4)
    for i in range(items):
        x = cx - 110 * s_ + (220 * s_) * (i + 0.5) / items
        food = i < max(1, int(items * food_share))
        col = (230, 170, 60) if food else (110, 140, 190)
        rr(d, (x - 18 * s_, cy - 60 * s_, x + 18 * s_, cy + 50 * s_), 8 * s_, fill=col + (a,))
    rr(d, (cx - 150 * s_, cy - 104 * s_, cx + 150 * s_, cy - 90 * s_), 7 * s_, fill=(120, 160, 220, a))


def thermometer(d, cx, cy, h, value, a=255):
    """Градусник — для средней температуры по больнице."""
    w = 44
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 - 40), w / 2, fill=(20, 32, 64, a))
    circle(d, cx, cy + h / 2 - 20, 46, fill=(200, 70, 90, a))
    hh = (h - 80) * clamp(value)
    rr(d, (cx - w / 2 + 10, cy + h / 2 - 60 - hh, cx + w / 2 - 10, cy + h / 2 - 30), w / 2, fill=(220, 80, 100, a))


def bar_group(d, cx, cy, vals, labels, t, a=255, w=120, gap=60, hmax=320, cols=None):
    """Группа столбиков с подписями."""
    n = len(vals)
    total = n * w + (n - 1) * gap
    x = cx - total / 2
    for i, v in enumerate(vals):
        p = ease_out(seg(t, i * 0.22, i * 0.22 + 0.6))
        hh = hmax * v * p
        col = (cols[i] if cols else (90, 140, 220))
        rr(d, (x, cy - hh, x + w, cy), 10, fill=col + (a,))
        if p > 0.5:
            d.text(((x + w / 2) * S, (cy + 40) * S), labels[i], font=fit_font(d, labels[i], w + gap, 28, 800),
                   anchor="mm", fill=WHITE + (int(a * p),))
        x += w + gap


# ───────────────────────── сцены ─────────────────────────
def s01(d, t, D):
    """Прибавка 10 % — и через полгода хуже."""
    fx = {"tone": (14, 24, 52)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 1): расчётный лист на полный кадр первые 2 с (позиция 1,
    # idx1 — современный расчётный лист без имён/названия фирмы), потом окно с кассой
    # (idx0), верхний правый угол — свободен от группы «через полгода» (появляется с t>1.6
    # у x=1400, окно в x=1235..1885 её не задевает, т.к. по высоте они не пересекаются).
    realnoe.fon_polny(d, 1, 1, t, 2.0, scene="s01")
    if 2.2 <= t < 4.2:
        realnoe.okno(d, 1, 0, 1560, 190, 650, 300, t - 2.2, 2.0, scene="s01")
    p = spring(seg(t, 0.0, 0.6))
    rr(d, (660, 240 - 40 * (1 - p), 1260, 400 - 40 * (1 - p)), 22, fill=(20, 48, 40, int(245 * p)))
    d.text((960 * S, (320 - 40 * (1 - p)) * S), T["raise10"], font=font(int(96 * (0.8 + 0.2 * p)), 800, True),
           anchor="mm", fill=MINT + (int(255 * p),))
    d.text((960 * S, (430) * S), T["raise_label"], font=font(34, 700), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.4, 0.9))),))
    human(d, 500, 820, 280, WHITE, int(255 * ease_out(seg(t, 0.2, 0.7))), 0.6 * math.sin(t * 2))
    if t > 1.6:
        pp = spring(seg(t, 1.6, 2.3))
        d.text((1400 * S, 620 * S), T["half_year"], font=font(44, 800), anchor="mm", fill=GREY + (int(235 * pp),))
        plate(d, 1400, 740, T["less_enough"], 620, 130, (54, 22, 36), RED, int(245 * pp), 48)
        human(d, 500, 820, 280, (210, 190, 190), int(255 * pp), -0.3)
    DUST.draw(d, t, 0.4)
    return fx


def s02(d, t, D):
    """Получаешь больше — а беднее."""
    fx = {"tone": (20, 24, 50), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 2): кошелёк с мелочью, потом мелочь на ладони — одно и то
    # же окно-слот по очереди (верхний свободный band, ниже ничего не рисуется до t>1.4).
    if 0.6 <= t < 1.6:
        realnoe.okno(d, 2, 0, 960, 160, 650, 280, t - 0.6, 1.0, edge_out=False, scene="s02")
    elif 1.6 <= t < 2.6:
        realnoe.okno(d, 2, 1, 960, 160, 650, 280, t - 1.6, 1.0, edge_in=False, scene="s02")
    for i, (txt, col, x) in enumerate(((T["got_more"], MINT, 560), (T["but_poorer"], RED, 1360))):
        p = spring(seg(t, 0.1 + i * 0.6, 0.8 + i * 0.6))
        if p <= 0.01:
            continue
        plate(d, x, 420 - 40 * (1 - p), txt, 640, 150, (16, 26, 54), col, int(245 * p), 54)
    if t > 1.4:
        pa = ease_out(seg(t, 1.4, 2.0))
        arrow(d, (880, 420), (1040, 420), GREY, 6, 22, pa)
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        bar_group(d, 960, 860, (0.55, 0.92), ("БЫЛО", "СТАЛО"), seg(t / D, 0.6, 1.0), int(245 * pp),
                  150, 120, 300, [(90, 140, 220), (90, 200, 160)])
        d.text((960 * S, 980 * S), "В ДЕНЬГАХ — БОЛЬШЕ", font=font(34, 700), anchor="mm",
               fill=GREY + (int(235 * pp),))
    return fx


def s03(d, t, D):
    """Почему так устроено."""
    fx = {"tone": (16, 26, 56), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 320 * S), T["why_so"], font=font(int(84 * (0.86 + 0.14 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.3, 0.9))
    rr(d, (960 - 380 * pl, 390, 960 + 380 * pl, 398), 4, fill=CYAN + (235,))
    # фон: толпа людей
    if t > 0.5:
        p = ease_out(seg(t, 0.5, 1.4))
        for i in range(16):
            x = 220 + i * 100
            human(d, x, 900 - (i % 3) * 20, 150 + (i % 3) * 14, (140, 165, 210), int(190 * p))
        d.text((960 * S, 560 * S), "ЭТО ПРОИСХОДИТ ПОЧТИ СО ВСЕМИ", font=font(44, 800), anchor="mm",
               fill=WHITE + (int(255 * seg(t, 0.9, 1.5)),))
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
        for i, lab in enumerate(("ЭСКАЛАТОР", "БУМАГА", "СРЕДНЯЯ", "ТВОЯ КОРЗИНА")):
            x = 640 + i * 240
            pi = seg(t, 2.2 + i * 0.26, 2.5 + i * 0.26)
            circle(d, x, 813, 9 + 5 * pi * (1 - clamp(seg(t, 2.5 + i * 0.26, 2.9 + i * 0.26))),
                   fill=(GOLD if pi > 0.4 else GREY) + (int(235 * p),))
            d.text((x * S, 868 * S), lab, font=font(24, 700), anchor="mm",
                   fill=(WHITE if pi > 0.5 else GREY) + (int(220 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s05(d, t, D):
    """Двигаются по-разному."""
    fx = {"tone": (16, 24, 54)}
    d.text((960 * S, 170 * S), T["move_differently"], font=fit_font(d, T["move_differently"], 1600, 58, 800),
           anchor="mm", fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    smooth_line(d, 300, 820, 620, 420, seg(t, 0.4, 1.6), 255, RED, 6)
    steps_fig(d, 1080, 820, 560, 420, 5, max(0.0, t - 0.6), 255, (90, 160, 230))
    if t / D > 0.62:
        p = ease_out(seg(t / D, 0.62, 0.9))
        d.text((610 * S, 900 * S), "ЦЕНЫ", font=font(42, 800), anchor="mm", fill=RED + (int(255 * p),))
        d.text((1360 * S, 900 * S), "ЗАРПЛАТА", font=font(42, 800), anchor="mm", fill=CYAN + (int(255 * p),))
    return fx


def s06(d, t, D):
    """Цены едут непрерывно."""
    fx = {"tone": (24, 22, 48)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 4): ценники на полке, окно ≈36% ширины, 2 с — нижняя
    # свободная полоса, ниже бегущих ценников (те гаснут к y=630).
    if 1.5 <= t < 3.5:
        realnoe.okno(d, 4, 0, 960, 850, 690, 300, t - 1.5, 2.0, scene="s06")
    plate(d, 960, 190, T["prices_flow"], 1000, 140, (54, 24, 36), RED,
          int(245 * ease_out(seg(t, 0.0, 0.45))), 54, T["prices_flow_sub"])
    smooth_line(d, 260, 880, 1400, 520, seg(t, 0.3, D * 0.95), 255, RED, 7)
    # ценники, которые тикают
    for i in range(4):
        p = spring(seg(t, 0.8 + i * 0.4, 1.3 + i * 0.4))
        if p <= 0.01:
            continue
        x = 420 + i * 380
        v = 100 + i * 37 + int(t * 3) % 7
        rr(d, (x - 90, 560 - 40 * (1 - p), x + 90, 630 - 40 * (1 - p)), 10, fill=(240, 245, 255, int(245 * p)))
        d.text((x * S, (595 - 40 * (1 - p)) * S), "$%d" % v, font=font(36, 800, True), anchor="mm",
               fill=(20, 32, 60, int(255 * p)))
    return fx


def s07(d, t, D):
    """Зарплата прыгает раз в год."""
    fx = {"tone": (16, 26, 56)}
    plate(d, 960, 190, T["salary_steps"], 1000, 140, (20, 40, 78), CYAN,
          int(245 * ease_out(seg(t, 0.0, 0.45))), 54, T["salary_steps_sub"])
    steps_fig(d, 420, 880, 1100, 480, 4, max(0.0, t - 0.3), 255, (90, 160, 230))
    for i in range(4):
        p = seg(t, 0.3 + i * 0.3, 0.8 + i * 0.3)
        if p > 0.4:
            x = 420 + 1100 * (i + 0.5) / 4
            d.text((x * S, 930 * S), "ГОД %d" % (i + 1), font=font(28, 700, True), anchor="mm",
                   fill=GREY + (int(220 * p),))
    return fx


def s08(d, t, D):
    """Эскалатор вниз."""
    fx = {"tone": (20, 26, 56), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 5, КЛЮЧЕВОЙ кадр ролика): реальный эскалатор сверху —
    # НА ПОЛНЫЙ КАДР 2 с, ровно то, что называет диктор; метафора v1 (escalator()+человек)
    # остаётся поверх, рисуется дальше как обычно. Позиция 5, idx2 — третий вариант
    # (eskalator_vniz_03.jpg), он самый ясный по перспективе (решение режиссёра).
    if 0.8 <= t < 2.8:
        realnoe.fon_polny(d, 5, 2, t - 0.8, 2.0, scene="s08")
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 150 * S), T["escalator"], font=fit_font(d, T["escalator"], 1500, int(60 * (0.9 + 0.1 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    escalator(d, 420, 900, 1560, 330, t, int(255 * ease_out(seg(t, 0.2, 0.8))))
    # человек шагает вверх, но его сносит
    if t > 0.6:
        u = 0.5 + 0.1 * math.sin(t * 0.8)
        x = 420 + (1560 - 420) * u
        y = 900 - (900 - 330) * u
        human(d, x, y - 18, 190, WHITE, 255, 0.4 * math.sin(t * 3), 0.3 * math.sin(t * 3))
    if t / D > 0.6:
        p = ease_out(seg(t / D, 0.6, 0.9))
        d.text((960 * S, 1000 * S), T["step_once"], font=font(44, 800), anchor="mm", fill=CYAN + (int(255 * p),))
    return fx


def s09(d, t, D):
    """Съезжаешь и оказываешься ниже."""
    fx = {"tone": (22, 24, 50)}
    escalator(d, 420, 900, 1560, 330, t, 200)
    d.text((960 * S, 160 * S), T["slide_down"], font=fit_font(d, T["slide_down"], 1500, 54, 800),
           anchor="mm", fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    # человек съезжает вниз
    u = clamp(0.72 - seg(t, 0.4, D * 0.9) * 0.45)
    x = 420 + (1560 - 420) * u
    y = 900 - (900 - 330) * u
    human(d, x, y - 18, 190, (220, 200, 200), 255, -0.35)
    if t / D > 0.62:
        p = spring(seg(t / D, 0.62, 0.9))
        plate(d, 1400, 820, T["lower_than"], 700, 140, (54, 22, 36), RED, int(245 * p), 42)
    return fx


def s10(d, t, D):
    """Прибавка опаздывает."""
    fx = {"tone": (18, 24, 52)}
    p0 = spring(seg(t, 0.0, 0.5))
    d.text((960 * S, 170 * S), T["late_always"], font=font(int(62 * (0.9 + 0.1 * p0)), 800), anchor="mm",
           fill=RED + (int(255 * clamp(p0)),))
    # цены ушли вперёд, зарплата догоняет
    smooth_line(d, 300, 800, 1320, 400, seg(t, 0.3, 1.5), 255, RED, 6)
    if t > 0.9:
        steps_fig(d, 300, 800, 980, 290, 3, max(0.0, t - 0.9), 255, (90, 160, 230))
    if t > 1.6:
        p = ease_out(seg(t, 1.6, 2.2))
        arrow(d, (1320, 560), (1500, 470), RED, 7, 24, p)
        d.text((1560 * S, 420 * S), "ЦЕНЫ", font=font(36, 800), anchor="mm", fill=RED + (int(255 * p),))
        d.text((1360 * S, 760 * S), "ЗАРПЛАТА", font=font(36, 800), anchor="mm", fill=CYAN + (int(255 * p),))
    if t / D > 0.72:
        pp = ease_out(seg(t / D, 0.72, 0.95))
        d.text((960 * S, 960 * S), T["counted_by"], font=fit_font(d, T["counted_by"], 1500, 40, 800),
               anchor="mm", fill=GREY + (int(255 * pp),))
    return fx


def s11(d, t, D):
    """Зарплата на бумаге и в продуктах."""
    fx = {"tone": (16, 26, 54)}
    for i, (txt, col, x) in enumerate(((T["on_paper"], CYAN, 540), (T["in_goods"], GOLD, 1380))):
        p = spring(seg(t, 0.1 + i * 0.5, 0.8 + i * 0.5))
        if p <= 0.01:
            continue
        plate(d, x, 240 - 30 * (1 - p), txt, 680, 130, (16, 26, 54), col, int(245 * p), 48)
    if t > 1.0:
        p = ease_out(seg(t, 1.0, 1.6))
        rr(d, (380, 420, 700, 860), 12, fill=(226, 232, 244, int(245 * p)))
        for i in range(7):
            rr(d, (420, 470 + i * 52, 660 - (90 if i % 3 == 2 else 0), 482 + i * 52), 4,
               fill=(120, 136, 170, int(220 * p)))
        d.text((540 * S, 920 * S), "+ 10 %", font=font(52, 800, True), anchor="mm", fill=MINT + (int(255 * p),))
    if t > 1.6:
        p2 = ease_out(seg(t, 1.6, 2.2))
        basket(d, 1380, 640, 1.5, int(245 * p2), 5, 0.6)
        d.text((1380 * S, 920 * S), "0 %", font=font(52, 800, True), anchor="mm", fill=RED + (int(255 * p2),))
    return fx


def s12(d, t, D):
    """На бумаге больше, в продуктах столько же."""
    fx = {"tone": (20, 24, 52), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 6): чек длинной лентой, потом счёт за коммунальные услуги
    # — по очереди, по 1,5 с, в центральной свободной полосе между двумя столбчатыми
    # диаграммами (свободно x≈905..1215 — узко уже само по себе, здесь гейт по тексту не
    # запрещает шире, но карточка вплотную к столбцам выглядит плохо, поэтому сознательно
    # уже их суженная область, с запасом по 35 px на сторону). «Корзина с продуктами» из
    # брифа в материал не попала (совпадающего кадра не нашлось, только эти два —
    # упрощение, отмечено в докладе).
    if 0.5 <= t < 2.0:
        realnoe.okno(d, 6, 0, 1060, 600, 230, 340, t - 0.5, 1.5, edge_out=False, scene="s12")
    elif 2.0 <= t < 3.5:
        realnoe.okno(d, 6, 1, 1060, 600, 230, 340, t - 2.0, 1.5, edge_in=False, scene="s12")
    bar_group(d, 700, 760, (0.55, 0.92), ("БЫЛО", "СТАЛО"), seg(t, 0.1, 1.2), 255,
              150, 110, 380, [(90, 140, 220), (90, 200, 160)])
    d.text((700 * S, 240 * S), T["paper_more"], font=font(50, 800), anchor="mm",
           fill=MINT + (int(255 * ease_out(seg(t, 0.0, 0.45))),))
    if t > 1.2:
        p = ease_out(seg(t, 1.2, 1.9))
        bar_group(d, 1420, 760, (0.6, 0.6), ("БЫЛО", "СТАЛО"), seg(t, 1.2, 2.2), int(255 * p),
                  150, 110, 380, [(200, 160, 70), (200, 160, 70)])
        d.text((1420 * S, 240 * S), T["goods_same"], font=font(50, 800), anchor="mm", fill=GOLD + (int(255 * p),))
    if t / D > 0.78:
        pp = ease_out(seg(t / D, 0.78, 0.96))
        d.text((960 * S, 980 * S), "ДЕНЕГ БОЛЬШЕ — ПРОДУКТОВ СТОЛЬКО ЖЕ", font=fit_font(d, "ДЕНЕГ БОЛЬШЕ — ПРОДУКТОВ СТОЛЬКО ЖЕ", 1500, 42, 800),
               anchor="mm", fill=WHITE + (int(255 * pp),))
    return fx


def s13(d, t, D):
    """Номинальная и реальная."""
    fx = {"tone": (16, 26, 56)}
    for i, (txt, col, x) in enumerate(((T["nominal"], CYAN, 560), (T["real"], GOLD, 1360))):
        p = spring(seg(t, 0.1 + i * 0.5, 0.8 + i * 0.5))
        if p <= 0.01:
            continue
        rr(d, (x - 330, 340 - 40 * (1 - p), x + 330, 560 - 40 * (1 - p)), 24, fill=(16, 26, 54, int(245 * p)))
        rr(d, (x - 330, 340 - 40 * (1 - p), x - 322, 560 - 40 * (1 - p)), 6, fill=col + (int(255 * p),))
        d.text((x * S, (450 - 40 * (1 - p)) * S), txt, font=fit_font(d, txt, 560, 62, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    if t / D > 0.55:
        p = spring(seg(t / D, 0.55, 0.85))
        plate(d, 960, 760, T["you_live_on"], 900, 140, (44, 36, 12), GOLD, int(245 * p), 52)
        arrow(d, (960, 640), (1200, 700), GOLD, 7, 24, ease_out(seg(t / D, 0.6, 0.9)))
    return fx


def s14(d, t, D):
    """Миф про среднюю зарплату."""
    fx = {"tone": (18, 26, 58)}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 400 * S), T["avg_myth"], font=fit_font(d, T["avg_myth"], 1700, int(58 * (0.9 + 0.1 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    if t > 0.9:
        p = ease_out(seg(t, 0.9, 1.5))
        d.text((960 * S, 520 * S), "ЗВУЧИТ УБЕДИТЕЛЬНО", font=font(42, 700), anchor="mm",
               fill=GREY + (int(235 * p),))
    if t / D > 0.56:
        pp = spring(seg(t / D, 0.56, 0.86))
        d.text((960 * S, 700 * S), "НО ЕСТЬ НЮАНС", font=font(int(64 * pp), 800), anchor="mm",
               fill=GOLD + (int(255 * pp),))
    DUST.draw(d, t, 0.5)
    return fx


def s15(d, t, D):
    """Средняя температура по больнице."""
    fx = {"tone": (20, 26, 54), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 8): поток прохожих на улице, окно ≈38% ширины, 2,5 с —
    # свободная полоса между заголовком (кончается к y≈180) и градусниками (начинаются с
    # y≈440). Позиция 8 — флаг режиссёру: на кадре читается табло станции и шапка газеты,
    # крупный план ещё не смотрели (каталог это уже отметил).
    if 1.0 <= t < 3.5:
        realnoe.okno(d, 8, 0, 960, 310, 730, 220, t - 1.0, 2.5, scene="s15")
    d.text((960 * S, 150 * S), T["avg_hospital"], font=fit_font(d, T["avg_hospital"], 1600, 56, 800),
           anchor="mm", fill=GOLD + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    vals = (0.95, 0.2, 0.3, 0.25, 0.85)
    cols = [(220, 80, 100), (90, 140, 220), (90, 140, 220), (90, 140, 220), (220, 80, 100)]
    for i, v in enumerate(vals):
        p = ease_out(seg(t, 0.3 + i * 0.2, 0.9 + i * 0.2))
        if p <= 0.02:
            continue
        x = 440 + i * 270
        thermometer(d, x, 620, 360, v * p, int(245 * p))
    if t / D > 0.66:
        pp = ease_out(seg(t / D, 0.66, 0.92))
        d.text((960 * S, 900 * S), T["avg_sub"], font=font(38, 700), anchor="mm", fill=GREY + (int(235 * pp),))
        line(d, (360, 780), (1560, 780), GOLD + (int(220 * pp),), 5)
        d.text((1660 * S, 780 * S), "СРЕДНЯЯ", font=font(32, 800), anchor="mm", fill=GOLD + (int(235 * pp),))
    return fx


def s16(d, t, D):
    """У одних выросло, у тебя ноль, средняя поднялась."""
    fx = {"tone": (18, 24, 52)}
    bar_group(d, 960, 780, (0.95, 0.9, 0.25, 0.3, 0.28), ("", "", "ТЫ", "", ""), seg(t, 0.1, 1.4), 255,
              130, 70, 290, [(90, 200, 160), (90, 200, 160), (220, 80, 100), (90, 140, 220), (90, 140, 220)])
    if t > 0.6:
        p = ease_out(seg(t, 0.6, 1.2))
        d.text((640 * S, 240 * S), T["others_up"], font=fit_font(d, T["others_up"], 560, 44, 800),
               anchor="mm", fill=MINT + (int(255 * p),))
    if t > 1.3:
        p = ease_out(seg(t, 1.3, 1.9))
        d.text((1300 * S, 240 * S), T["you_zero"], font=fit_font(d, T["you_zero"], 560, 44, 800),
               anchor="mm", fill=RED + (int(255 * p),))
    if t / D > 0.66:
        pp = ease_out(seg(t / D, 0.66, 0.92))
        line(d, (380, 468), (1540, 468), GOLD + (int(235 * pp),), 6)
        d.text((960 * S, 400 * S), T["avg_up"], font=font(46, 800), anchor="mm", fill=GOLD + (int(255 * pp),))
    return fx


def s17(d, t, D):
    """Личная инфляция."""
    fx = {"tone": (18, 28, 58), "energy": 1.15}
    # КОМБИ (БРИФ-КОМБИ.md, строка 9): полка с хлебом, окно ≈34% ширины, 2 с — свободная
    # полоса между подчёркиванием заголовка (y≈408) и процентами под корзинами (y≈800).
    if 1.5 <= t < 3.5:
        realnoe.okno(d, 9, 0, 960, 590, 650, 300, t - 1.5, 2.0, scene="s17")
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 330 * S), T["personal_infl"], font=fit_font(d, T["personal_infl"], 1700, int(66 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.3, 1.0))
    rr(d, (960 - 460 * pl, 400, 960 + 460 * pl, 408), 4, fill=CYAN + (235,))
    if t > 0.7:
        p = ease_out(seg(t, 0.7, 1.4))
        for i in range(5):
            x = 440 + i * 270
            basket(d, x, 680, 0.8, int(220 * p), 5, (i + 1) / 6.0)
            d.text((x * S, 820 * S), "%d %%" % (6 + i * 3), font=font(36, 800, True), anchor="mm",
                   fill=(GOLD if i > 2 else GREY) + (int(235 * p),))
    return fx


def s18(d, t, D):
    """Официальная корзина против твоей."""
    fx = {"tone": (16, 26, 54)}
    p = spring(seg(t, 0.0, 0.6))
    plate(d, 540, 220, T["basket_off"], 680, 140, (16, 26, 54), CYAN, int(245 * p), 46, T["basket_off_sub"])
    if t > 0.6:
        pp = ease_out(seg(t, 0.6, 1.3))
        for i in range(24):
            x = 300 + (i % 6) * 96
            y = 420 + (i // 6) * 96
            rr(d, (x - 34, y - 34, x + 34, y + 34), 8, fill=(70, 100, 160, int(220 * pp)))
    if t > 1.4:
        p2 = spring(seg(t, 1.4, 2.0))
        plate(d, 1400, 220, T["basket_you"], 680, 140, (44, 36, 12), GOLD, int(245 * p2), 46, T["basket_you_sub"])
        basket(d, 1400, 600, 1.8, int(245 * p2), 5, 0.6)
    return fx


def s19(d, t, D):
    """Половина денег на еду."""
    fx = {"tone": (24, 24, 50), "energy": 1.1}
    # КОМБИ (БРИФ-КОМБИ.md, строка 10): продуктовый прилавок с весами, окно ≈34% ширины,
    # 2 с — правая нижняя зона, ниже и правее «food_fast» (y≈420) и вне круговой доли (x<860).
    if 2.0 <= t < 4.5:
        realnoe.okno(d, 10, 0, 1400, 700, 653, 350, t - 2.0, 2.0, scene="s19")
    d.text((960 * S, 150 * S), T["food_half"], font=fit_font(d, T["food_half"], 1600, 52, 800),
           anchor="mm", fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    # круговая доля расходов
    cx, cy, r = 660, 600, 200
    p = ease_out(seg(t, 0.3, 1.2))
    d.pieslice([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], -90, -90 + int(180 * p),
               fill=(230, 170, 60, 245))
    d.pieslice([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], -90 + int(180 * p), 270,
               fill=(60, 90, 150, 235))
    d.text((cx * S, (cy + r + 60) * S), "ЕДА — ПОЛОВИНА РАСХОДОВ", font=fit_font(d, "ЕДА — ПОЛОВИНА РАСХОДОВ", 560, 34, 800),
           anchor="mm", fill=GOLD + (int(235 * p),))
    if t > 1.3:
        p2 = ease_out(seg(t, 1.3, 2.0))
        d.text((1400 * S, 420 * S), T["food_fast"], font=fit_font(d, T["food_fast"], 620, 44, 800),
               anchor="mm", fill=RED + (int(255 * p2),))
        smooth_line(d, 1120, 820, 560, 300, seg(t, 1.5, 2.5), 255, RED, 6, 1.3)
    if t / D > 0.78:
        pp = spring(seg(t / D, 0.78, 0.96))
        plate(d, 960, 1000, T["yours_higher"], 1000, 120, (54, 22, 36), RED, int(245 * pp), 48)
    return fx


def s20(d, t, D):
    """Правило про бедных."""
    fx = {"tone": (26, 22, 48), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 11): скромная продуктовая корзина, окно ≈35% ширины, 2 с
    # — верхняя свободная полоса, выше заголовка (тот появляется ниже, ближе к y=400).
    if 1.0 <= t < 3.0:
        realnoe.okno(d, 11, 0, 960, 200, 680, 260, t - 1.0, 2.0, scene="s20")
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 400 * S), T["rule"], font=fit_font(d, T["rule"], 1750, int(58 * (0.9 + 0.1 * p0)), 800),
           anchor="mm", fill=RED + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.4, 1.1))
    rr(d, (960 - 500 * pl, 470, 960 + 500 * pl, 478), 4, fill=GOLD + (235,))
    if t > 1.0:
        p = ease_out(seg(t, 1.0, 1.7))
        for i, (h, col, lab) in enumerate(((0.35, (220, 80, 100), "МАЛЕНЬКИЙ"), (0.85, (90, 200, 160), "БОЛЬШОЙ"))):
            x = 640 + i * 640
            rr(d, (x - 110, 860 - 300 * h * p, x + 110, 860), 12, fill=col + (int(245 * p),))
            d.text((x * S, 910 * S), lab, font=font(32, 800), anchor="mm", fill=WHITE + (int(235 * p),))
            if p > 0.6:
                sp = 2.2 - 1.4 * h
                for j in range(5):
                    u = ((t * sp * 0.4) + j / 5.0) % 1.0
                    coin(d, x, 860 - 300 * h * p + u * 300 * h * p, 20, int(200 * (1 - u) * p))
    return fx


def s21(d, t, D):
    """Почему так."""
    fx = {"tone": (20, 24, 50)}
    d.text((960 * S, 220 * S), T["rule_why"], font=fit_font(d, T["rule_why"], 1700, 52, 800),
           anchor="mm", fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.45))),))
    if t > 0.5:
        p = ease_out(seg(t, 0.5, 1.2))
        basket(d, 620, 640, 1.6, int(245 * p), 5, 0.9)
        d.text((620 * S, 840 * S), "У КОГО МАЛО", font=font(38, 800), anchor="mm", fill=RED + (int(235 * p),))
    if t > 1.2:
        p2 = ease_out(seg(t, 1.2, 1.9))
        basket(d, 1340, 640, 1.6, int(245 * p2), 5, 0.3)
        d.text((1340 * S, 840 * S), "У КОГО БОЛЬШЕ", font=font(38, 800), anchor="mm", fill=MINT + (int(235 * p2),))
    if t / D > 0.74:
        pp = ease_out(seg(t / D, 0.74, 0.96))
        d.text((960 * S, 960 * S), "ЖЁЛТОЕ — ЕДА", font=font(34, 700), anchor="mm", fill=GOLD + (int(235 * pp),))
    return fx


def s22(d, t, D):
    """Считать прибавку в продуктах."""
    fx = {"tone": (16, 26, 56)}
    plate(d, 960, 240, T["do1"], 1400, 150, (16, 26, 54), CYAN, int(245 * spring(seg(t, 0.0, 0.6))), 50)
    if t > 0.7:
        p = ease_out(seg(t, 0.7, 1.4))
        d.text((640 * S, 520 * S), "+ 10 %", font=font(70, 800, True), anchor="mm", fill=MINT + (int(255 * p),))
        arrow(d, (820, 520), (980, 520), GREY, 6, 22, p)
        basket(d, 1240, 540, 1.4, int(245 * p), 5, 0.6)
        d.text((1240 * S, 700 * S), "+ 2 ПАКЕТА", font=font(42, 800), anchor="mm", fill=GOLD + (int(245 * p),))
    if t / D > 0.72:
        pp = ease_out(seg(t / D, 0.72, 0.95))
        d.text((960 * S, 880 * S), "ТАК ВИДНО, ЧТО РЕАЛЬНО ИЗМЕНИЛОСЬ", font=font(40, 800), anchor="mm",
               fill=WHITE + (int(255 * pp),))
    return fx


def s23(d, t, D):
    """Привязывать повышение к инфляции."""
    fx = {"tone": (18, 26, 56)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 12): разговор двух людей за столом в офисе, окно ≈34%
    # ширины, 2 с — нижняя зона, гаснет до 3,6 с, финальная подпись v1 появляется только
    # после 0,62·D (≈3,7 с) — не пересекаются по времени.
    if 1.6 <= t < 3.6:
        realnoe.okno(d, 12, 0, 960, 900, 653, 300, t - 1.6, 2.0, scene="s23")
    plate(d, 960, 240, T["do2"], 1400, 150, (16, 26, 54), GOLD, int(245 * spring(seg(t, 0.0, 0.6))), 50)
    if t > 0.7:
        steps_fig(d, 360, 820, 1200, 300, 4, max(0.0, t - 0.7), 235, (90, 160, 230))
    smooth_line(d, 360, 820, 1200, 430, seg(t, 0.3, 1.6), 255, RED, 8)
    if t > 1.4:
        pl = ease_out(seg(t, 1.4, 1.9))
        d.text((1620 * S, 430 * S), "ЦЕНЫ", font=font(36, 800), anchor="mm", fill=RED + (int(235 * pl),))
        d.text((1620 * S, 640 * S), "ЗАРПЛАТА", font=font(36, 800), anchor="mm", fill=CYAN + (int(235 * pl),))
    if t / D > 0.62:
        p = ease_out(seg(t / D, 0.62, 0.9))
        d.text((960 * S, 930 * S), "ЗАРПЛАТА ИДЁТ СЛЕДОМ ЗА ЦЕНАМИ, А НЕ ПОЗАДИ",
               font=fit_font(d, "ЗАРПЛАТА ИДЁТ СЛЕДОМ ЗА ЦЕНАМИ, А НЕ ПОЗАДИ", 1500, 40, 800),
               anchor="mm", fill=MINT + (int(255 * p),))
    return fx


def s24(d, t, D):
    """Деньги, которые лежат, худеют."""
    fx = {"tone": (22, 24, 50)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 13): купюры в ящике стола, окно ≈34% ширины, 2 с —
    # нижняя полоса, ниже «ЧЕРЕЗ ГОД» (y≈860); по x шире диаграммы (x 1180..1620), но по y
    # (920..1080) с ней не пересекается. «Сейф дома» из брифа в материал не попал
    # (единственный кадр забракован режиссёром, водяной знак) — упрощение, отмечено в докладе.
    if 1.0 <= t < 3.0:
        realnoe.okno(d, 13, 0, 960, 1000, 660, 160, t - 1.0, 2.0, scene="s24")
    plate(d, 960, 220, T["do3"], 1400, 150, (54, 32, 20), RED, int(245 * spring(seg(t, 0.0, 0.6))), 50)
    # монета, которая тает
    p = seg(t, 0.4, D * 0.9)
    r = 150 * (1 - 0.45 * ease_out(p))
    coin(d, 760, 640, r, 255)
    d.text((760 * S, 860 * S), "ЧЕРЕЗ ГОД", font=font(34, 700), anchor="mm", fill=GREY + (235,))
    if t > 1.2:
        pp = ease_out(seg(t, 1.2, 2.0))
        bar_group(d, 1400, 800, (1.0, 0.86), ("СЕГОДНЯ", "ЧЕРЕЗ ГОД"), seg(t, 1.2, 2.2), int(245 * pp),
                  160, 120, 320, [(90, 200, 160), (220, 80, 100)])
    return fx


def s25(d, t, D):
    """Финал."""
    fx = {"tone": (20, 30, 62), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 14): общий план магазина — приглушённый фон (45%, тон
    # v1) за финальной надписью на всю сцену; fon() не гейтится по тексту (полный кадр
    # всегда позади рисованных элементов v1).
    realnoe.fon(d, 14, 0, t, D, dim=0.45, tone=(20, 60, 120), scene="s25")
    d.text((960 * S, 260 * S), T["final1"], font=fit_font(d, T["final1"], 1700, 54, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.45))),))
    p = spring(seg(t, 0.6, 1.3))
    d.text((960 * S, 400 * S), T["final2"], font=fit_font(d, T["final2"], 1750, 62, 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    if t > 1.2:
        pp = ease_out(seg(t, 1.2, 2.0))
        escalator(d, 500, 940, 1480, 560, t, int(220 * pp))
        human(d, 980, 740, 200, WHITE, int(245 * pp), 0.35 * math.sin(t * 2.6))
    DUST.draw(d, t, 0.5)
    return fx


def s26(d, t, D):
    """Подписка."""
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
        basket(d, 480, 840, 1.2, int(220 * pz), 5, 0.6)
        for i in range(4):
            coin(d, 1360 + i * 80, 840, 36, int(220 * pz))
    DUST.draw(d, t, 0.6)
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18,
          s19, s20, s21, s22, s23, s24, s25, s26]


def intro(d, t, D):
    fx = {"tone": (12, 18, 40), "energy": 1.3}
    p = spring(seg(t, 0.02, 0.5))
    for i, ln in enumerate(T["intro_title"].split("\n")):
        f = fit_font(d, ln, 1700, int((70 if i else 62) * (0.8 + 0.2 * p)), 800)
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
