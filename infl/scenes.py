#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Что такое инфляция простыми словами» — 26 сцен, по одной на реплику диктора.
Все надписи берутся из texts.py (словарь T) — так ролик переводится на другой язык
без правки кода сцен. Сцена: функция (d, t, D) → словарь эффектов кадра."""
import math
from engine import (W, H, S, CYAN, GOLD, RED, MINT, VIOLET, WHITE, GREY, font, clamp, ease_out, ease_in,
                    ease_io, ease_back, spring, seg, pulse, text, fit_font, wrap, kinetic, title_block,
                    lower_third, rr, circle, line, poly, arrow, money, counter, coin, human, house,
                    factory, crane, ticker, badge, cross, check, Particles, tsize)
from texts import T
import realnoe  # КОМБИ (БРИФ-КОМБИ.md): реальные вставки — только в перечисленных брифом точках

DUST = Particles(60, 5, "dust")
COINS = Particles(12, 19, "coin")
SEPIA = (70, 48, 22)


# ───────────────────────── детали этого ролика ─────────────────────────
def banknote(d, cx, cy, w=240, h=120, a=255, col=(206, 188, 142), face="", small=False, rot=0.0):
    """Купюра: прямоугольник с рамкой, овалом портрета и номиналом."""
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x = cx + dx * math.cos(rot) - dy * math.sin(rot)
        y = cy + dx * math.sin(rot) + dy * math.cos(rot)
        pts.append((x, y))
    poly(d, pts, fill=col + (a,))
    if not small:
        d.ellipse([(cx - w * 0.18) * S, (cy - h * 0.28) * S, (cx + w * 0.02) * S, (cy + h * 0.28) * S],
                  outline=(120, 100, 60, a), width=int(3 * S))
        if face:
            f = fit_font(d, face, w * 0.42, int(h * 0.3), 800, True)
            d.text(((cx + w * 0.26) * S, cy * S), face, font=f, anchor="mm", fill=(90, 70, 34, a))


def wallet(d, cx, cy, w=330, a=255, open_=0.0):
    rr(d, (cx - w / 2, cy - w * 0.3, cx + w / 2, cy + w * 0.3), 18, fill=(92, 58, 38, a))
    rr(d, (cx - w / 2 + 10, cy - w * 0.3 + 10, cx + w / 2 - 10, cy - w * 0.04), 10, fill=(118, 76, 48, a))
    rr(d, (cx + w * 0.16, cy - w * 0.06, cx + w * 0.42, cy + w * 0.08), 6, fill=(60, 38, 24, a))


def pack(d, cx, cy, w=200, h=250, a=255, label="", sub="", col=(70, 130, 200), shrink=0.0):
    """Пачка товара: упаковка с этикеткой. shrink — насколько «похудела»."""
    ww = w * (1 - 0.18 * shrink)
    hh = h * (1 - 0.14 * shrink)
    rr(d, (cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2), 10, fill=col + (a,))
    rr(d, (cx - ww / 2 + 8, cy - hh * 0.12, cx + ww / 2 - 8, cy + hh * 0.3), 6, fill=(240, 245, 255, int(a * 0.92)))
    if label:
        f = fit_font(d, label, ww * 0.8, 34, 800)
        d.text((cx * S, (cy + hh * 0.09) * S), label, font=f, anchor="mm", fill=(20, 30, 54, a))
    if sub:
        f2 = fit_font(d, sub, ww * 0.8, 22, 700)
        d.text((cx * S, (cy + hh * 0.22) * S), sub, font=f2, anchor="mm", fill=(90, 104, 134, a))
    for i in range(3):
        rr(d, (cx - ww * 0.3 + i * ww * 0.22, cy - hh * 0.36, cx - ww * 0.22 + i * ww * 0.22, cy - hh * 0.2),
           3, fill=(255, 255, 255, int(a * 0.45)))


def pricetag(d, cx, cy, txt, w=180, a=255, col=(240, 246, 255), ink=(18, 26, 48), size=40):
    rr(d, (cx - w / 2, cy - 34, cx + w / 2, cy + 34), 10, fill=col + (a,))
    f = fit_font(d, txt, w * 0.86, size, 800)
    d.text((cx * S, cy * S), txt, font=f, anchor="mm", fill=ink + (a,))


def fish(d, cx, cy, r=34, a=255, col=(110, 190, 230)):
    poly(d, [(cx - r, cy), (cx - r * 0.2, cy - r * 0.55), (cx + r * 0.55, cy - r * 0.45),
             (cx + r, cy), (cx + r * 0.55, cy + r * 0.45), (cx - r * 0.2, cy + r * 0.55)], fill=col + (a,))
    poly(d, [(cx - r, cy), (cx - r * 1.5, cy - r * 0.45), (cx - r * 1.5, cy + r * 0.45)], fill=col + (a,))
    circle(d, cx + r * 0.45, cy - r * 0.12, r * 0.1, fill=(20, 32, 56, a))


def magnifier(d, cx, cy, r=120, a=255):
    circle(d, cx, cy, r, fill=(170, 220, 255, int(a * 0.12)))
    circle(d, cx, cy, r, outline=(210, 230, 255, a), width=8)
    line(d, (cx + r * 0.72, cy + r * 0.72), (cx + r * 1.5, cy + r * 1.5), (210, 230, 255, a), 16)


def stamp(d, cx, cy, txt, a=255, col=RED, rot=-0.18, w=440):
    """Косая печать поверх кадра."""
    f = font(58, 800)
    pts = []
    for dx, dy in ((-w / 2, -58), (w / 2, -58), (w / 2, 58), (-w / 2, 58)):
        x = cx + dx * math.cos(rot) - dy * math.sin(rot)
        y = cy + dx * math.sin(rot) + dy * math.cos(rot)
        pts.append((x, y))
    poly(d, pts, outline=col + (a,), width=7)
    d.text((cx * S, cy * S), txt, font=f, anchor="mm", fill=col + (a,))


def valve(d, cx, cy, r=90, a=255, angle=0.0, col=(150, 175, 220)):
    circle(d, cx, cy, r, outline=col + (a,), width=12)
    for i in range(4):
        ang = angle + i * math.pi / 2
        line(d, (cx + math.cos(ang) * r * 0.2, cy + math.sin(ang) * r * 0.2),
             (cx + math.cos(ang) * r, cy + math.sin(ang) * r), col + (a,), 12)
    circle(d, cx, cy, r * 0.22, fill=col + (a,))


def scale_bar(d, x0, y0, w, h, value, t, zones, label=None):
    """Горизонтальная шкала с цветными зонами и бегунком."""
    rr(d, (x0, y0 - h / 2, x0 + w, y0 + h / 2), h / 2, fill=(12, 20, 42, 235))
    pos = 0.0
    for frac, col in zones:
        rr(d, (x0 + w * pos + 3, y0 - h / 2 + 3, x0 + w * (pos + frac) - 3, y0 + h / 2 - 3), h / 2 - 3,
           fill=col + (190,))
        pos += frac
    p = ease_out(clamp(t))
    x = x0 + w * value * p
    circle(d, x, y0, h * 0.78, fill=WHITE + (255,))
    circle(d, x, y0, h * 0.52, fill=GOLD + (255,))
    if label:
        d.text((x * S, (y0 - h * 1.5) * S), label, font=font(36, 800), anchor="mm", fill=GOLD + (int(255 * p),))


def big_line(d, cy, txt, t, size=76, color=WHITE, hl=None, sub=None, sub_color=None):
    """Крупная строка с въездом и подчёркиванием ключевого слова."""
    p = spring(seg(t, 0, 0.45))
    if p < 0.02:
        return
    f = fit_font(d, txt, 1600, size, 800)
    d.text((W / 2 * S, cy * S), txt, font=f, anchor="mm", fill=color + (int(255 * clamp(p)),))
    if hl:
        pl = ease_out(seg(t, 0.25, 0.8))
        wl = d.textlength(txt, font=f) / S * 0.5 * pl
        rr(d, (W / 2 - wl, cy + size * 0.52, W / 2 + wl, cy + size * 0.52 + 6), 3, fill=(hl + (235,)))
    if sub:
        ps = seg(t, 0.35, 0.8)
        d.text((W / 2 * S, (cy + size * 0.9) * S), sub, font=font(34, 600), anchor="mm",
               fill=(sub_color or GREY) + (int(255 * ps),))


def compare(d, t, left, right, y=600, lab_l="", lab_r="", draw_l=None, draw_r=None, col_l=CYAN, col_r=RED):
    """Два столбца «было / стало» с разделителем посередине."""
    pl = spring(seg(t, 0, 0.5))
    pr = spring(seg(t, 0.35, 0.9))
    if pl > 0.02:
        d.text((560 * S, (y - 220) * S), left, font=font(34, 800), anchor="mm", fill=col_l + (int(255 * pl),))
        if draw_l:
            draw_l(560, y, pl)
        if lab_l:
            d.text((560 * S, (y + 210) * S), lab_l, font=font(30, 700), anchor="mm", fill=GREY + (int(255 * pl),))
    if pr > 0.02:
        d.text((1360 * S, (y - 220) * S), right, font=font(34, 800), anchor="mm", fill=col_r + (int(255 * pr),))
        if draw_r:
            draw_r(1360, y, pr)
        if lab_r:
            d.text((1360 * S, (y + 210) * S), lab_r, font=font(30, 700), anchor="mm", fill=GREY + (int(255 * pr),))
    if pl > 0.5:
        line(d, (960, y - 180), (960, y + 180), (70, 90, 130, int(200 * pl)), 3)


# ═════════════════════════ СЦЕНЫ ═════════════════════════
ASSETS01 = [(1, 0), (1, 1), (2, 0), (2, 1), (2, 2)]  # КОМБИ: кипы банкнот + очередь в булочную


def s01(d, t, D):
    """Германия 1923: буханка за двести миллиардов, утренняя и вечерняя цена."""
    fx = {"tone": (34, 22, 6), "energy": 0.45}
    # КОМБИ (БРИФ-КОМБИ.md, строка 1): архив 1923 на полный кадр, приглушён/тонирован,
    # смена кадра каждые D/5 с — надписи v1 рисуются дальше поверх как были.
    step01 = D / len(ASSETS01)
    i01 = min(len(ASSETS01) - 1, int(t / max(0.01, step01)))
    pos01, idx01 = ASSETS01[i01]
    realnoe.fon(d, pos01, idx01, t - i01 * step01, step01, dim=0.45, tone=(20, 60, 120))
    p = spring(seg(t, 0.02, 0.5))
    d.text((960 * S, 190 * S), T["hook_country"] + " · " + T["hook_year"], font=font(52, 800),
           anchor="mm", fill=(220, 180, 110, int(255 * p)), track=6)
    # буханка
    pb = spring(seg(t, 0.4, 1.0))
    if pb > 0.02:
        cx, cy = 640, 560
        w, h = 230 * pb, 115 * pb
        d.ellipse([(cx - w) * S, (cy - h) * S, (cx + w) * S, (cy + h) * S], fill=(196, 146, 76, int(255 * pb)))
        d.ellipse([(cx - w) * S, (cy - h) * S, (cx + w) * S, (cy + h * 0.45) * S], fill=(224, 180, 104, int(255 * pb)))
        d.ellipse([(cx - w * 0.82) * S, (cy - h * 0.86) * S, (cx + w * 0.82) * S, (cy + h * 0.1) * S],
                  fill=(238, 200, 130, int(255 * pb)))
        for i in (-2, -1, 0, 1, 2):
            x0 = cx + i * w * 0.3
            line(d, (x0 - 22 * pb, cy - h * 0.5), (x0 + 16 * pb, cy + h * 0.12), (158, 110, 48, int(230 * pb)), 8)
        d.text((cx * S, (cy + 160) * S), T["hook_bread"], font=font(34, 800), anchor="mm",
               fill=GREY + (int(255 * pb),))
    # два ценника: утро и вечер
    if t > 1.5:
        pm = spring(seg(t, 1.5, 2.0))
        d.text((1380 * S, 400 * S), T["hook_morning"], font=font(32, 700), anchor="mm", fill=CYAN + (int(255 * pm),))
        v = 250_000_000 * ease_out(seg(t, 1.6, 2.4), 2)
        pricetag(d, 1380, 470, money(v), 460, int(255 * pm), size=48)
    if t > 3.0:
        pe = spring(seg(t, 3.0, 3.5))
        d.text((1380 * S, 650 * S), T["hook_evening"], font=font(32, 700), anchor="mm", fill=RED + (int(255 * pe),))
        v2 = 200_000_000_000 * ease_out(seg(t, 3.1, 4.6), 2)
        pricetag(d, 1380, 720, money(v2), 560, int(255 * pe), size=44)
        d.text((1380 * S, 790 * S), T["hook_marks"], font=font(30, 700), anchor="mm",
               fill=(200, 170, 110, int(255 * pe)))
    if t > 4.8:
        badge(d, 1380, 880, "ОДИН И ТОТ ЖЕ ДЕНЬ", GOLD, seg(t, 4.8, 5.3))
    fx["chroma"] = 0.45 * max(0.0, 1 - abs(t - 3.05) / 0.2)
    DUST.draw(d, t, 0.3, (200, 170, 120))
    return fx


def s02(d, t, D):
    """Деньгами топили печь, оклеивали стены, давали детям играть."""
    fx = {"tone": (40, 20, 6), "energy": 0.4}
    # КОМБИ (БРИФ-КОМБИ.md, раздел 7): «печь» (позиция 3) — кадра в свободном доступе нет,
    # режиссёр решил вставку не делать — тут остаётся только рисунок v1. «Стена» (позиция 4,
    # 540×783, nizkoe=True) и «дети» (позиция 5, 1137 px, nizkoe=True) — только окном,
    # позиция 4 не шире 26 % кадра (его прямое ограничение).
    floor = 880
    # печь
    pf = spring(seg(t, 0.05, 0.55))
    if pf > 0.02:
        a = int(255 * pf)
        rr(d, (260, floor - 430 * pf, 700, floor), 16, fill=(62, 56, 68, a))
        rr(d, (260, floor - 430 * pf, 700, floor - 400 * pf), 8, fill=(84, 76, 92, a))
        glow = 0.5 + 0.5 * pulse(t, 0.5)
        rr(d, (310, floor - 330, 650, floor - 70), 12, fill=(int(110 + 145 * glow), int(56 + 80 * glow), 18, a))
        for i in range(9):
            ph = ((t * 0.75 + i * 0.22) % 1.0)
            fh = 90 + 70 * glow
            poly(d, [(350 + i * 36, floor - 90), (364 + i * 36, floor - 90 - fh * (0.5 + 0.5 * ph)),
                     (378 + i * 36, floor - 90)], fill=(255, int(150 + 80 * ph), 40, int(190 * (1 - ph * 0.5))))
        for i in range(6):
            ph = ((t * 0.8 + i * 0.33) % 1.0)
            banknote(d, 420 + i * 42 - ph * 70, floor - 180 - ph * 240, 110 * (1 - ph * 0.35), 56,
                     int(235 * (1 - ph)), (230, 200, 140), small=True, rot=ph * 1.8)
        d.text((480 * S, (floor + 56) * S), T["burn"], font=font(32, 800), anchor="mm", fill=GOLD + (a,))
    # стена из купюр (позиция 4 — окно ≤26 % кадра, брифа раздел 7)
    if 1.7 <= t < 3.2:
        realnoe.okno(d, 4, 0, 1150, 220, 480, 280, t - 1.7, 1.5, scene="s02")
    if t > 1.6:
        pw = seg(t, 1.6, 2.6)
        for j in range(4):
            for i in range(5):
                k = (j * 5 + i) / 20.0
                if pw > k:
                    banknote(d, 860 + i * 92, 420 + j * 60, 86, 54, 230, (198, 180, 136), small=True)
        if pw > 0.5:
            d.text((1046 * S, 700 * S), T["walls"], font=font(30, 800), anchor="mm",
                   fill=GOLD + (int(255 * seg(pw, 0.5, 0.9)),))
    # ребёнок с пачками
    if t > 3.2:
        pc = spring(seg(t, 3.2, 3.8))
        realnoe.okno(d, 5, 0, 1630, 230, 560, 300, t - 3.2, max(0.1, D - 3.2), scene="s02")
        human(d, 1470, floor, 260 * pc, (150, 170, 220), int(255 * pc), arm=0.45 * pulse(t * 1.3, 0.8))
        for i in range(6):
            banknote(d, 1610 + (i % 2) * 96, floor - 30 - (i // 2) * 58, 120, 62, int(245 * pc),
                     (214, 194, 146), small=True, rot=(i - 2.5) * 0.18)
        d.text((1560 * S, (floor + 56) * S), T["toys"], font=font(30, 800), anchor="mm",
               fill=GOLD + (int(255 * pc),))
    return fx


def s03(d, t, D):
    """Это инфляция — и она прямо сейчас с твоими деньгами."""
    fx = {"tone": (16, 18, 40), "energy": 0.9}
    if t < 1.5:
        big_line(d, 470, T["this_is"], t, 108, WHITE, GOLD)
        if t > 0.7:
            d.text((960 * S, 600 * S), T["your_money"], font=font(44, 700), anchor="mm",
                   fill=CYAN + (int(255 * seg(t, 0.7, 1.2)),))
        return fx
    tt = t - 1.5
    # КОМБИ (БРИФ-КОМБИ.md, строка 3): современная касса супермаркета окном в свободной
    # верхней зоне (кошелёк и усыхающая купюра v1 ниже, друг друга не касаются), ≈38% ширины.
    if tt < 2.0:
        realnoe.okno(d, 9, 0, 960, 210, 730, 330, tt, 2.0, scene="s03")
    pw = spring(seg(tt, 0, 0.5))
    if pw > 0.02:
        wallet(d, 660, 640, 520 * pw, int(255 * pw))
        d.text((660 * S, 840 * S), "ТВОЙ КОШЕЛЁК", font=font(36, 800), anchor="mm",
               fill=GREY + (int(255 * pw),))
        for i in range(3):
            banknote(d, 660, 560 - i * 26, 300 * pw, 130 * pw, int(230 * pw), (206, 188, 142),
                     "$" if i == 0 else "", small=i > 0)
    # купюра усыхает
    if tt > 0.6:
        k = ease_io(seg(tt, 0.8, 3.2))
        banknote(d, 1300, 560, 330 * (1 - 0.42 * k), 170 * (1 - 0.42 * k), 255, (206, 188, 142), "$")
        d.text((1300 * S, 760 * S), T["power_label"], font=font(30, 700), anchor="mm", fill=GREY + (235,))
        w = 420
        rr(d, (1300 - w / 2, 800, 1300 + w / 2, 836), 18, fill=(12, 20, 42, 235))
        rr(d, (1300 - w / 2 + 4, 804, 1300 - w / 2 + 4 + (w - 8) * (1 - 0.45 * k), 832), 14, fill=RED + (230,))
        d.text((1300 * S, 880 * S), "−%d %%" % int(45 * k), font=font(40, 800, True), anchor="mm", fill=RED + (255,))
    COINS.draw(d, t * 0.4, 0.25)
    return fx


def s04(d, t, D):
    """Обещание зрителю: через две минуты поймёшь лучше девяти из десяти + тизер фокуса."""
    fx = {"tone": (12, 22, 46), "energy": 1.1}
    lines = T["promise"].split("\n")
    for i, ln in enumerate(lines):
        p = spring(seg(t, 0.05 + i * 0.3, 0.55 + i * 0.3))
        if p > 0.02:
            f = fit_font(d, ln, 1560, 58, 800)
            d.text((960 * S, (330 + i * 78) * S), ln, font=f, anchor="mm", fill=WHITE + (int(255 * clamp(p)),))
    # десять человечков, девять подсвечены
    if t > 1.5:
        for i in range(10):
            p = spring(seg(t, 1.5 + i * 0.06, 1.9 + i * 0.06))
            if p < 0.02:
                continue
            col = MINT if i < 9 else (70, 88, 126)
            human(d, 620 + i * 80, 660, 110 * p, col, int(255 * p))
        if t > 2.4:
            badge(d, 960, 720, "9 ИЗ 10 НЕ ПОНИМАЮТ", RED, seg(t, 2.4, 2.9))
    if t > 3.4:
        pp = spring(seg(t, 3.4, 4.0))
        magnifier(d, 1560, 900, 80 * pp, int(255 * pp))
        d.text((960 * S, 840 * S), T["promise_small"], font=font(32, 600), anchor="mm",
               fill=GREY + (int(255 * seg(t, 3.6, 4.1)),))
        badge(d, 960, 960, T["promise_badge"], GOLD, seg(t, 4.0, 4.5))
    DUST.draw(d, t, 0.45)
    return fx


def s05(d, t, D):
    """Не товар дорожает — деньги дешевеют."""
    fx = {"tone": (14, 20, 42), "energy": 0.9}
    p0 = ease_in(seg(t, 1.6, 2.2))
    if t < 2.2:
        big_line(d, 300, T["not_expensive"], t, 56, GREY)
        if t > 1.0:
            cross(d, 960, 300, 300, RED, seg(t, 1.0, 1.7), 10)
    if t > 2.0:
        big_line(d, 470, T["money_cheap"], t - 2.0, 104, WHITE, GOLD)
    # КОМБИ (БРИФ-КОМБИ.md, строка 5): макро монет/купюры в руке, окно ≈30% ширины, 2 с,
    # верхний правый угол — свободен от заголовка и товара/монеты ниже.
    if 2.3 <= t < 4.3:
        realnoe.okno(d, 14, 0, 1600, 230, 540, 300, t - 2.3, 2.0, scene="s05")
    # товар постоянный, монета усыхает
    if t > 3.0:
        tt = t - 3.0
        k = ease_io(seg(tt, 0.4, 2.6))
        pack(d, 620, 760, 180, 230, 255, "ТОВАР", "", (62, 110, 180))
        d.text((620 * S, 920 * S), T["goods_same"], font=font(32, 800), anchor="mm", fill=CYAN + (255,))
        coin(d, 1300, 760, 110 * (1 - 0.48 * k), 255)
        d.text((1300 * S, 920 * S), T["coin_lighter"], font=font(32, 800), anchor="mm", fill=GOLD + (255,))
        if tt > 1.4:
            arrow(d, (820, 760), (1150, 760), GREY, 5, 20, ease_out(seg(tt, 1.4, 2.0)))
    return fx


def s06(d, t, D):
    """Остров: десять человек, десять монет, десять рыб."""
    fx = {"tone": (10, 26, 44), "energy": 0.8}
    # вода и песок
    p = ease_out(seg(t, 0, 0.5))
    if p > 0.02:
        rr(d, (0, 700, W, H), 0, fill=(26, 74, 112, int(240 * p)))
        for i in range(6):
            yy = 720 + i * 60
            off = math.sin(t * 1.2 + i) * 30
            line(d, (0, yy), (W, yy + 6), (60, 120, 170, int(120 * p)), 4)
        poly(d, [(430, 760), (960, 560), (1490, 760)], fill=(206, 178, 118, int(250 * p)))
        d.text((960 * S, 200 * S), T["island"], font=font(54, 800), anchor="mm",
               fill=(230, 200, 140, int(255 * p)), track=8)
    rows = [(T["ten_people"], 2, 0.5), (T["ten_coins"], 3, 1.5), (T["ten_fish"], 4, 2.5)]
    for name, kind, t0 in rows:
        pr = seg(t, t0, t0 + 0.9)
        if pr <= 0.02:
            continue
        for i in range(10):
            pp = spring(seg(t, t0 + i * 0.05, t0 + 0.35 + i * 0.05))
            if pp < 0.02:
                continue
            x = 540 + i * 94
            if kind == 2:
                human(d, x, 700, 84 * pp, (150, 180, 230), int(255 * pp))
            elif kind == 3:
                coin(d, x, 820, 24 * pp, int(255 * pp))
            else:
                fish(d, x, 900, 26 * pp, int(255 * pp))
        lab_x = 400
        d.text((lab_x * S, (700 if kind == 2 else (820 if kind == 3 else 900)) * S), name,
               font=font(26, 800), anchor="rm", fill=GREY + (int(255 * pr),))
    # КОМБИ (БРИФ-КОМБИ.md, строка 6): рыбак с уловом окном рядом с рыбами v1, ≈28% ширины,
    # 1,5 с — метафора острова остаётся главной, окно справа в стороне от рядов фигур/рыб.
    if 2.5 <= t < 4.0:
        realnoe.okno(d, 15, 0, 1650, 480, 500, 310, t - 2.5, 1.5, scene="s06")
    if t > 4.2:
        badge(d, 960, 300, T["price_one"], MINT, seg(t, 4.2, 4.7))
    return fx


def s07(d, t, D):
    """Ночью монет стало вдвое больше, рыбы — столько же."""
    fx = {"tone": (12, 14, 46), "energy": 0.6}
    d.text((960 * S, 170 * S), T["night"], font=font(44, 800), anchor="mm",
           fill=WHITE + (int(255 * spring(seg(t, 0.05, 0.5))),))
    # падающие монеты
    for i in range(10):
        p = ease_out(seg(t, 0.5 + i * 0.07, 1.4 + i * 0.07), 2)
        if p > 0.02:
            x = 540 + i * 94
            y = -60 + (820 + 60) * p
            coin(d, x, y, 24, 255)
    # счётчики
    if t > 1.6:
        n = int(10 + 10 * ease_out(seg(t, 1.6, 2.6), 2))
        d.text((640 * S, 480 * S), T["coins_now"], font=font(32, 700), anchor="mm", fill=GREY + (255,))
        d.text((640 * S, 560 * S), "%d" % n, font=font(104, 800, True), anchor="mm", fill=GOLD + (255,))
        if t > 2.0:
            badge(d, 640, 650, "×2", GOLD, seg(t, 2.0, 2.4))
    if t > 2.8:
        d.text((1280 * S, 480 * S), T["fish_now"], font=font(32, 700), anchor="mm",
               fill=GREY + (int(255 * seg(t, 2.8, 3.1)),))
        d.text((1280 * S, 560 * S), "10", font=font(104, 800, True), anchor="mm",
               fill=CYAN + (int(255 * seg(t, 2.8, 3.1)),))
        if t > 3.2:
            badge(d, 1280, 650, "БЕЗ ИЗМЕНЕНИЙ", CYAN, seg(t, 3.2, 3.6))
    for i in range(10):
        fish(d, 540 + i * 94, 880, 26, 230)
    return fx


def s08(d, t, D):
    """Утром за ту же рыбу просят две монеты."""
    fx = {"tone": (24, 20, 10), "energy": 0.9}
    floor = 760
    p0 = ease_out(seg(t, 0, 0.35))
    if p0 > 0.02:
        rr(d, (420, floor, 1500, floor + 38), 8, fill=(48, 66, 108, int(255 * p0)))
        rr(d, (470, floor + 38, 1450, 980), 4, fill=(28, 42, 76, int(255 * p0)))
        human(d, 480, floor, 250 * p0, (150, 180, 230), int(255 * p0), arm=0.25 * pulse(t, 1.2))
    fish(d, 760, floor - 120, 130 * spring(seg(t, 0.05, 0.5)), 255)
    # КОМБИ (БРИФ-КОМБИ.md, строка 6): прилавок с рыбой окном в верхней свободной зоне,
    # ≈28% ширины, 1,5 с — прилавок v1 (floor=760 и ниже) не задет.
    if 0.6 <= t < 2.1:
        realnoe.okno(d, 15, 1, 960, 220, 520, 300, t - 0.6, 1.5, scene="s08")
    if t > 0.6:
        pt = spring(seg(t, 0.6, 1.1))
        was = 1 + 1 * ease_out(seg(t, 1.6, 2.4), 2)
        pricetag(d, 1180, floor - 120, "%d" % round(was), 260, int(255 * pt), size=84)
        for i in range(int(round(was))):
            coin(d, 1400 + i * 86, floor - 120, 40, int(255 * pt))
    if t > 2.6:
        big_line(d, 760, T["nobody_richer"], t - 2.6, 64, WHITE, RED)
    if t > 3.6:
        k = ease_io(seg(t, 3.6, 5.0))
        coin(d, 700, 1000, 60 * (1 - 0.5 * k), 255)
        d.text((800 * S, 1000 * S), "монета стала легче вдвое", font=font(32, 700), anchor="lm",
               fill=GOLD + (int(255 * seg(t, 3.8, 4.3)),))
    fx["shake"] = 0.3 * max(0.0, 1 - abs(t - 1.7) / 0.15)
    return fx


def s09(d, t, D):
    """Формула: денег больше + товаров столько же = цены вверх."""
    fx = {"tone": (12, 22, 46), "energy": 1.1}
    items = [(T["formula_more"], GOLD, 0.05, "coins"), (T["formula_same"], CYAN, 0.9, "goods"),
             (T["formula_up"], RED, 1.8, "up")]
    for i, (txt, col, t0, kind) in enumerate(items):
        p = spring(seg(t, t0, t0 + 0.5))
        if p < 0.02:
            continue
        x = 400 + i * 560
        rr(d, (x - 230, 380, x + 230, 700), 18, fill=(14, 24, 48, int(238 * p)))
        rr(d, (x - 230, 380, x + 230, 388), 4, fill=col + (int(255 * p),))
        if kind == "coins":
            for j in range(6):
                coin(d, x - 110 + (j % 3) * 110, 470 + (j // 3) * 60, 28, int(255 * p))
        elif kind == "goods":
            for j in range(3):
                pack(d, x - 120 + j * 120, 500, 80, 110, int(255 * p), "", "", (62, 110, 180))
        else:
            arrow(d, (x, 580), (x, 440), RED, 10, 32, ease_out(seg(t, t0 + 0.3, t0 + 0.9)))
        f = fit_font(d, txt, 420, 36, 800)
        d.text((x * S, 640 * S), txt, font=f, anchor="mm", fill=WHITE + (int(255 * p),))
        if i < 2 and p > 0.6:
            d.text(((x + 280) * S, 540 * S), "+" if i == 0 else "=", font=font(64, 800), anchor="mm",
                   fill=GREY + (int(255 * p),))
    if t > 3.0:
        big_line(d, 840, T["formula_this"], t - 3.0, 72, GOLD)
    fx["flash"] = 0.18 * max(0.0, 1 - abs(t - 3.05) / 0.12)
    DUST.draw(d, t, 0.4)
    return fx


def s10(d, t, D):
    """Фокус: иди на кухню и посмотри на пачку, которая была килограммовой."""
    fx = {"tone": (22, 20, 10), "energy": 0.8}
    badge(d, 300, 150, "ОБЕЩАННЫЙ ФОКУС", GOLD, seg(t, 0.05, 0.5))
    if t > 0.4:
        big_line(d, 270, T["kitchen"], t - 0.4, 70, WHITE)
    # кухонная полка
    p = spring(seg(t, 0.8, 1.4))
    if p > 0.02:
        rr(d, (420, 760, 1500, 790), 6, fill=(64, 82, 124, int(255 * p)))
        pack(d, 700, 640, 190, 240, int(255 * p), "МУКА", T["was_kilo"], (62, 110, 180))
        pack(d, 960, 650, 160, 220, int(255 * p), "КРУПА", "", (180, 110, 70))
        pack(d, 1210, 645, 170, 230, int(255 * p), "САХАР", "", (90, 150, 120))
    # КОМБИ (БРИФ-КОМБИ.md, строка 8): реальные полки магазина — два окна по очереди справа
    # от пачек v1, по 2 с, без внешнего гашения на стыке (один слот, смена содержимого).
    if t < 2.8:
        realnoe.okno(d, 10, 0, 1650, 350, 480, 260, t - 0.8, 2.0, edge_out=False, scene="s10")
    elif t < 4.8:
        realnoe.okno(d, 10, 1, 1650, 350, 480, 260, t - 2.8, 2.0, edge_in=False, scene="s10")
    if t > 2.4:
        pm = ease_out(seg(t, 2.4, 3.2), 2)
        magnifier(d, 700 + (1 - pm) * 500, 640 - (1 - pm) * 180, 150, 255)
    if t > 3.6:
        badge(d, 960, 950, "ПОСМОТРИ НА ВЕС, А НЕ НА ЦЕНУ", CYAN, seg(t, 3.6, 4.1))
    return fx


def s11(d, t, D):
    """Девятьсот граммов, тонкая шоколадка, девять яиц."""
    fx = {"tone": (24, 16, 12), "energy": 1.0}
    step = D / 3.0
    blocks = [
        (T["was_kilo"], T["now_900"], lambda x, y, p: pack(d, x, y, 200, 250, int(255 * p), "МУКА", "1 КГ", (62, 110, 180)),
         lambda x, y, p: pack(d, x, y, 200, 250, int(255 * p), "МУКА", "900 Г", (62, 110, 180), shrink=1.0)),
        (T["choco_was"], T["choco_now"],
         lambda x, y, p: rr(d, (x - 150, y - 50 * p, x + 150, y + 50 * p), 10, fill=(118, 72, 40, int(255 * p))),
         lambda x, y, p: rr(d, (x - 150, y - 24 * p, x + 150, y + 24 * p), 8, fill=(118, 72, 40, int(255 * p)))),
        (T["eggs_was"], T["eggs_now"],
         lambda x, y, p: [circle(d, x - 130 + (i % 5) * 65, y - 40 + (i // 5) * 80, 26 * p, fill=(238, 226, 196, int(255 * p))) for i in range(10)],
         lambda x, y, p: [circle(d, x - 130 + (i % 5) * 65, y - 40 + (i // 5) * 80, 26 * p, fill=(238, 226, 196, int(255 * p))) for i in range(9)]),
    ]
    for i, (lw, ln, dl, dr) in enumerate(blocks):
        lt = t - i * step
        if lt < -0.05:
            break
        # гейт «налезание» (БРИФ-КОМБИ.md п.4.3) поймал v1↔v1: старая подпись ("БЫЛО: 1 КГ")
        # ещё не гасла, когда на том же месте (560,340) уже рисовалась подпись следующего блока
        # ("БЫЛА ТОЛЩЕ") — окно затухания кончалось ПОСЛЕ стыка блоков. Минимальная правка —
        # сдвинуть окно затухания так, чтобы оно заканчивалось ДО стыка (было step-0.3..step+0.05).
        a_out = ease_in(seg(lt, step - 0.35, step - 0.05), 2) if i < 2 else 0.0
        if 1 - a_out < 0.02:
            continue
        compare(d, lt, lw, ln, 560, "", T["price_same"] if i == 0 else "", dl, dr, CYAN, RED)
        if lt > 0.9:
            badge(d, 1360, 800, T["price_same"], GOLD, seg(lt, 0.9, 1.3))
    for i in range(3):
        done = t >= i * step + 0.4
        circle(d, 860 + i * 100, 960, 9, fill=(GOLD if done else (60, 78, 116)) + (255,))
    # КОМБИ (БРИФ-КОМБИ.md, строка 8): на «не десять, а девять» — окно с лотком яиц, 2 с,
    # нижний правый угол — свободен от сравнения «было/стало» (x960-1620) и точек-индикаторов.
    egg_lt = t - 2 * step
    if 0.3 <= egg_lt < 2.3:
        realnoe.okno(d, 12, 0, 1700, 860, 380, 220, egg_lt - 0.3, 2.0, scene="s11")
    fx["chroma"] = 0.4 if (t % step) < 0.09 else 0.0
    return fx


def s12(d, t, D):
    """Шринкфляция: цена не выросла, товара стало меньше."""
    fx = {"tone": (28, 14, 14), "energy": 0.9}
    p = spring(seg(t, 0.05, 0.6))
    f = font(116, 800)
    d.text((960 * S, 330 * S), T["shrink"], font=f, anchor="mm", fill=RED + (int(255 * clamp(p)),))
    pl = ease_out(seg(t, 0.3, 0.9))
    rr(d, (960 - 420 * pl, 400, 960 + 420 * pl, 408), 4, fill=GOLD + (235,))
    if t > 1.0:
        d.text((960 * S, 470 * S), T["shrink_sub"], font=font(36, 600), anchor="mm",
               fill=GREY + (int(255 * seg(t, 1.0, 1.5)),))
    # КОМБИ (БРИФ-КОМБИ.md, строка 9): макро этикетки (вес мелким шрифтом) окном ≈22% ширины,
    # правый край — НИЖЕ подзаголовка T["shrink_sub"] (y≈470) целиком и правее ценника/пачки
    # (его замечание 02.01: окно наезжало на «...твоих глаз» — сдвинуто вниз и вправо, уменьшено).
    if 2.0 <= t < 4.0:
        realnoe.okno(d, 13, 0, 1620, 680, 420, 280, t - 2.0, 2.0, scene="s12")
    if t > 1.8:
        k = ease_io(seg(t, 1.8, 3.6))
        pack(d, 700, 720, 230, 280, 255, "ТОВАР", "", (62, 110, 180), shrink=k)
        pricetag(d, 1250, 720, "199 $", 260, 255, size=56)
        d.text((1250 * S, 820 * S), T["price_same"], font=font(30, 800), anchor="mm", fill=GOLD + (255,))
        if t > 3.0:
            arrow(d, (820, 640), (1080, 640), RED, 6, 22, ease_out(seg(t, 3.0, 3.5)))
            d.text((950 * S, 600 * S), "−10 %", font=font(34, 800), anchor="mm",
                   fill=RED + (int(255 * seg(t, 3.2, 3.6)),))
    if t > 4.4:
        badge(d, 960, 960, "ИНФЛЯЦИЯ ЕСТЬ. ПРОСТО ЕЁ НЕ ВИДНО", RED, seg(t, 4.4, 4.9))
    fx["shake"] = 0.25 * max(0.0, 1 - abs(t - 0.1) / 0.12)
    return fx


def s13(d, t, D):
    """Ценник ты замечаешь, вес мелким шрифтом — нет."""
    fx = {"tone": (18, 18, 38), "energy": 0.8}
    # КОМБИ (БРИФ-КОМБИ.md, строка 10): общий план магазина (решение режиссёра 02.01 — овощная
    # полка сюда, а не в сцену 8) над глазом v1, и ценник на полке крупно — окно ≈30% ширины, 2 с.
    if t < 1.6:
        realnoe.okno(d, 12, 2, 960, 95, 480, 140, t, 1.6, scene="s13")
    # его замечание 02.01 (KADR_s13_70): окно висело ровно 2,0 с и на 70% длительности сцены
    # успевало погаснуть до 28% альфы (почти невидимо — «пустая золотая рамка») при 1,5 с
    # до конца сцены ещё не занятых ничем. Держим окно до конца сцены — гаснет вместе с ней.
    if t >= 2.2:
        realnoe.okno(d, 11, 0, 960, 950, 560, 250, t - 2.2, max(0.1, D - 2.2), scene="s13")
    # глаз
    pe = spring(seg(t, 0.05, 0.6))
    if pe > 0.02:
        cx, cy = 960, 330
        poly(d, [(cx - 150 * pe, cy), (cx, cy - 80 * pe), (cx + 150 * pe, cy), (cx, cy + 80 * pe)],
             fill=(235, 242, 255, int(240 * pe)))
        circle(d, cx + math.sin(t * 1.4) * 26, cy, 46 * pe, fill=(40, 80, 140, int(255 * pe)))
        circle(d, cx + math.sin(t * 1.4) * 26, cy, 20 * pe, fill=(10, 16, 32, int(255 * pe)))
    if t > 0.9:
        pricetag(d, 620, 640, "199 $", 300, int(255 * spring(seg(t, 0.9, 1.4))), size=72)
        d.text((620 * S, 740 * S), T["why_hide"], font=font(32, 800), anchor="mm",
               fill=CYAN + (int(255 * seg(t, 1.2, 1.6)),))
        check(d, 620, 820, 40, MINT, seg(t, 1.4, 1.9), 9)
    if t > 2.2:
        pw = spring(seg(t, 2.2, 2.7))
        rr(d, (1120, 600, 1680, 690), 10, fill=(236, 240, 250, int(245 * pw)))
        d.text((1400 * S, 645 * S), "масса нетто 900 г", font=font(22, 600), anchor="mm",
               fill=(120, 130, 155, int(255 * pw)))
        d.text((1400 * S, 740 * S), T["why_hide2"], font=font(32, 800), anchor="mm",
               fill=RED + (int(255 * seg(t, 2.5, 3.0)),))
        cross(d, 1400, 820, 40, RED, seg(t, 2.7, 3.2), 9)
    return fx


def s14(d, t, D):
    """Инфляция — налог, который никто не объявлял."""
    fx = {"tone": (30, 12, 14), "energy": 0.6}
    # лист документа
    p = spring(seg(t, 0.05, 0.6))
    if p > 0.02:
        rr(d, (660, 260, 1260, 900), 14, fill=(238, 243, 252, int(248 * p)))
        for i in range(7):
            pr = seg(t, 0.4 + i * 0.09, 0.7 + i * 0.09)
            if pr > 0.02:
                w = [420, 380, 440, 300, 400, 350, 260][i]
                rr(d, (710, 340 + i * 56, 710 + w * pr, 356 + i * 56), 6, fill=(190, 200, 220, 255))
    if t > 1.8:
        stamp(d, 960, 600, T["tax"].split(",")[0], int(255 * spring(seg(t, 1.8, 2.3))), RED, -0.2, 420)
    if t > 2.6:
        big_line(d, 170, T["tax"], t - 2.6, 54, WHITE, RED)
    if t > 3.4:
        d.text((1500 * S, 420 * S), T["no_signature"], font=font(34, 800), anchor="mm",
               fill=GREY + (int(255 * seg(t, 3.4, 3.8)),))
        cross(d, 1500, 500, 44, RED, seg(t, 3.6, 4.1), 10)
        d.text((1500 * S, 620 * S), T["no_letter"], font=font(34, 800), anchor="mm",
               fill=GREY + (int(255 * seg(t, 3.9, 4.3)),))
        cross(d, 1500, 700, 44, RED, seg(t, 4.1, 4.6), 10)
    fx["chroma"] = 0.5 * max(0.0, 1 - abs(t - 1.95) / 0.18)
    return fx


def s15(d, t, D):
    """Деньги лежали в тумбочке и тихо похудели."""
    fx = {"tone": (20, 16, 34), "energy": 0.5}
    # КОМБИ (БРИФ-КОМБИ.md, строка 11): тумбочка/кошелёк с купюрами — окно ≈32% ширины, 2 с.
    # Позиции в каталоге infl-archiv пока нет (28 файлов добора её не закрыли) — резерв
    # под будущий добор, позиция 19; до появления файла okno() просто ничего не рисует
    # (лог «ВСТАВКА ПРОПУЩЕНА: позиция 19»), сцена v1 работает сама.
    if 1.5 <= t < 3.5:
        realnoe.okno(d, 19, 0, 960, 200, 610, 340, t - 1.5, 2.0, scene="s15")
    floor = 860
    p = spring(seg(t, 0.05, 0.6))
    if p > 0.02:
        a = int(255 * p)
        rr(d, (620, floor - 320, 1120, floor), 14, fill=(76, 58, 44, a))
        rr(d, (640, floor - 300, 1100, floor - 180), 8, fill=(104, 78, 56, a))
        rr(d, (640, floor - 160, 1100, floor - 40), 8, fill=(104, 78, 56, a))
        rr(d, (830, floor - 250, 910, floor - 232), 8, fill=(190, 170, 130, a))
        d.text((870 * S, (floor + 56) * S), T["drawer"], font=font(32, 800), anchor="mm", fill=GREY + (a,))
    if t > 1.2:
        k = ease_io(seg(t, 1.4, 4.2))
        sc = 1 - 0.42 * k
        for i in range(5):
            banknote(d, 1420, 520 + i * 54 * sc, 420 * sc, 190 * sc, 255, (206, 188, 142),
                     "$" if i == 0 else "", small=i > 0, rot=(i - 2) * 0.035)
        d.text((1420 * S, 790 * S), T["and_shrank"], font=font(40, 800), anchor="mm",
               fill=RED + (int(255 * seg(t, 2.4, 2.9)),))
        if t > 3.0:
            w = 460
            rr(d, (1420 - w / 2, 850, 1420 + w / 2, 892), 21, fill=(12, 20, 42, 235))
            rr(d, (1420 - w / 2 + 5, 855, 1420 - w / 2 + 5 + (w - 10) * (1 - 0.38 * k), 887), 16, fill=RED + (230,))
            d.text((1420 * S, 950 * S), "−%d %% покупательной способности" % int(38 * k),
                   font=font(34, 800), anchor="mm", fill=RED + (255,))
    return fx


def s16(d, t, D):
    """Но есть и вторая сторона — переворот кадра."""
    fx = {"tone": (14, 24, 40), "energy": 1.0}
    k = ease_io(seg(t, 0.1, 1.1))
    # монета переворачивается
    r = 190
    wdt = abs(math.cos(math.pi * k)) * r
    cx, cy = 960, 520
    col = GOLD if k < 0.5 else MINT
    d.ellipse([(cx - wdt) * S, (cy - r) * S, (cx + wdt) * S, (cy + r) * S], fill=col + (255,))
    d.ellipse([(cx - wdt * 0.76) * S, (cy - r * 0.76) * S, (cx + wdt * 0.76) * S, (cy + r * 0.76) * S],
              outline=(90, 62, 12, 180) if k < 0.5 else (14, 80, 56, 180), width=int(max(2, 8 * wdt / r) * S))
    if wdt > 50:
        f = font(int(96 * (wdt / r)), 800)
        d.text((cx * S, cy * S), "−" if k < 0.5 else "+", font=f, anchor="mm",
               fill=((90, 60, 10) if k < 0.5 else (12, 70, 48)) + (255,))
    if k < 0.45:
        d.text((cx * S, (cy + 260) * S), "ТЫ ТЕРЯЕШЬ", font=font(40, 800), anchor="mm",
               fill=RED + (int(235 * (1 - k * 2)),))
    if k > 0.6:
        d.text((cx * S, (cy + 260) * S), "ТЫ ВЫИГРЫВАЕШЬ", font=font(40, 800), anchor="mm",
               fill=MINT + (int(235 * seg(k, 0.6, 0.85)),))
    if t > 1.2:
        big_line(d, 840, T["other_side"], t - 1.2, 72, WHITE, MINT)
    DUST.draw(d, t, 0.4)
    fx["flash"] = 0.2 * max(0.0, 1 - abs(t - 0.6) / 0.1)
    return fx


def s17(d, t, D):
    """Кредит: долг прежний, деньги подешевели."""
    fx = {"tone": (10, 26, 26), "energy": 0.9}
    badge(d, 260, 150, T["credit"], MINT, seg(t, 0.05, 0.5))
    # КОМБИ (БРИФ-КОМБИ.md, строка 12): подписание договора в банке окном (решение режиссёра
    # 02.01 — «ключей от квартиры» не нашли, остаётся одно окно вместо двух), 2 с.
    if 2.0 <= t < 4.0:
        realnoe.okno(d, 18, 0, 1600, 200, 520, 260, t - 2.0, 2.0, scene="s17")
    # гиря долга
    p = spring(seg(t, 0.4, 1.0))
    if p > 0.02:
        cx, cy = 660, 580
        poly(d, [(cx - 150 * p, cy + 130), (cx - 110 * p, cy - 90), (cx + 110 * p, cy - 90), (cx + 150 * p, cy + 130)],
             fill=(90, 110, 150, int(255 * p)))
        d.ellipse([(cx - 60 * p) * S, (cy - 160 * p) * S, (cx + 60 * p) * S, (cy - 60 * p) * S],
                  outline=(90, 110, 150, int(255 * p)), width=int(16 * S))
        d.text((cx * S, (cy + 40) * S), "ДОЛГ", font=font(44, 800), anchor="mm", fill=WHITE + (int(255 * p),))
        d.text((cx * S, (cy + 200) * S), T["debt_same"], font=font(32, 800), anchor="mm",
               fill=CYAN + (int(255 * p),))
    # деньги усыхают
    if t > 1.6:
        k = ease_io(seg(t, 1.8, 4.0))
        for i in range(4):
            banknote(d, 1300, 420 + i * 60, 300 * (1 - 0.4 * k), 130 * (1 - 0.4 * k), 255,
                     (206, 188, 142), "$" if i == 0 else "", small=i > 0)
        d.text((1300 * S, 780 * S), T["money_cheaper"], font=font(32, 800), anchor="mm",
               fill=GOLD + (int(255 * seg(t, 2.2, 2.7)),))
    if t > 4.2:
        badge(d, 960, 950, T["works_for_you"], MINT, seg(t, 4.2, 4.7))
    return fx


def s18(d, t, D):
    """Кто копит наличными — теряет; кто должен — выигрывает."""
    fx = {"tone": (16, 20, 38), "energy": 0.9}
    def left(x, y, p):
        human(d, x, y + 210, 300 * p, (150, 170, 220), int(255 * p))
        for i in range(3):
            banknote(d, x, y - 120 + i * 52, 260 * p, 112 * p, int(240 * p), (206, 188, 142),
                     "$" if i == 0 else "", small=i > 0)
        arrow(d, (x + 250, y - 90), (x + 250, y + 60), RED, 8, 26, ease_out(seg(p, 0.5, 1.0)))

    def right(x, y, p):
        human(d, x, y + 210, 300 * p, (140, 210, 180), int(255 * p))
        rr(d, (x - 150 * p, y - 160, x + 150 * p, y - 40), 12, fill=(90, 110, 150, int(255 * p)))
        d.ellipse([(x - 40 * p) * S, (y - 210 * p) * S, (x + 40 * p) * S, (y - 140 * p) * S],
                  outline=(90, 110, 150, int(255 * p)), width=int(12 * S))
        d.text((x * S, (y - 100) * S), "ДОЛГ", font=font(40, 800), anchor="mm", fill=WHITE + (int(255 * p),))
        arrow(d, (x + 250, y + 60), (x + 250, y - 90), MINT, 8, 26, ease_out(seg(p, 0.5, 1.0)))

    compare(d, t, T["saver"], T["debtor"], 520, T["saver_sub"], T["debtor_sub"], left, right, RED, MINT)
    if t > 2.6:
        badge(d, 960, 960, "ОДНА И ТА ЖЕ ИНФЛЯЦИЯ — ДВА РАЗНЫХ ИТОГА", GOLD, seg(t, 2.6, 3.1))
    return fx


def s19(d, t, D):
    """А сделать инфляцию нулевой? Это ловушка."""
    fx = {"tone": (22, 18, 34), "energy": 0.8}
    if t < 1.6:
        big_line(d, 420, T["zero_q"], t, 66, WHITE)
        if t > 0.8:
            d.text((960 * S, 560 * S), "0 %", font=font(int(140 * spring(seg(t, 0.8, 1.3))), 800, True),
                   anchor="mm", fill=MINT + (255,))
            d.text((960 * S, 680 * S), T["sounds_good"], font=font(38, 700), anchor="mm",
                   fill=GREY + (int(255 * seg(t, 1.1, 1.5)),))
        return fx
    tt = t - 1.6
    # мышеловка
    p = spring(seg(tt, 0, 0.55))
    if p > 0.02:
        cx, cy = 960, 700
        rr(d, (cx - 340 * p, cy, cx + 340 * p, cy + 90 * p), 12, fill=(124, 84, 50, int(255 * p)))
        rr(d, (cx - 340 * p, cy, cx + 340 * p, cy + 14 * p), 6, fill=(150, 104, 62, int(255 * p)))
        # скоба: дуга от левого края, падает к правому
        k = ease_in(seg(tt, 0.9, 1.25), 3)
        steps = 16
        R = 300 * p
        arc = []
        for i in range(steps + 1):
            ang = math.pi - (math.pi * (i / steps)) * 1.0
            x = cx - 340 * p + R * (1 - math.cos(ang)) * 1.13
            y = cy - R * math.sin(ang) * (1 - k)
            arc.append((x * S, y * S))
        d.line(arc, fill=(198, 208, 228, int(255 * p)), width=int(14 * S), joint="curve")
        circle(d, cx - 340 * p, cy, 18 * p, fill=(150, 165, 195, int(255 * p)))
        circle(d, cx + 150 * p, cy - 16, 44 * p, fill=MINT + (int(255 * p),))
        d.text(((cx + 150) * S, (cy - 16) * S), "0 %", font=font(int(40 * p), 800), anchor="mm",
               fill=(10, 30, 24, int(255 * p)))
    if tt > 1.3:
        big_line(d, 320, T["trap"], tt - 1.3, 96, RED)
    fx["shake"] = 0.5 * max(0.0, 1 - abs(tt - 1.26) / 0.1)
    fx["chroma"] = 0.5 * max(0.0, 1 - abs(tt - 1.26) / 0.18)
    return fx


def s20(d, t, D):
    """Цены падают → покупку откладывают → заводы встают."""
    fx = {"tone": (14, 16, 34), "energy": 0.6}
    # КОМБИ (БРИФ-КОМБИ.md, строка 13 / раздел 7): Великая депрессия на полный кадр, 2+2 с,
    # приглушено и тонировано — плашки v1 рисуются поверх как обычно. Очередь безработных
    # (позиция 7, второй файл — depressiya_zavod_zakryt), затем закрытая витрина (позиция 8).
    if t < 2.0:
        realnoe.fon(d, 7, 1, t, 2.0, dim=0.45, tone=(20, 60, 120))
    elif t < 4.0:
        realnoe.fon(d, 8, 0, t - 2.0, 2.0, dim=0.45, tone=(20, 60, 120))
    # ценник ползёт вниз
    pz = spring(seg(t, 0.05, 0.5))
    if pz > 0.02:
        k = ease_io(seg(t, 0.4, 2.6))
        v = 1000 - 240 * k
        pricetag(d, 560, 380 + 120 * k, money(v) + " $", 300, int(255 * pz), size=56)
        arrow(d, (560, 330), (560, 300 + 140 * k), MINT, 6, 20, 1.0)
    if t > 1.0:
        human(d, 1150, 760, 230 * spring(seg(t, 1.0, 1.5)), (150, 170, 220), 255)
        if t > 1.6:
            badge(d, 1150, 460, T["wait"], CYAN, seg(t, 1.6, 2.1))
    if t > 2.6:
        for i in range(4):
            pp = spring(seg(t, 2.6 + i * 0.12, 3.0 + i * 0.12))
            if pp > 0.02:
                human(d, 1340 + i * 120, 760, 190 * pp, (110, 130, 180), int(230 * pp))
        d.text((1500 * S, 870 * S), T["all_wait"], font=font(34, 800), anchor="mm",
               fill=GREY + (int(255 * seg(t, 3.2, 3.6)),))
    if t > 3.8:
        pf = spring(seg(t, 3.8, 4.3))
        factory(d, 560, 820, 300 * pf, (54, 66, 100), int(255 * pf))
        d.text((560 * S, 880 * S), T["factory_stops"], font=font(32, 800), anchor="mm",
               fill=RED + (int(255 * seg(t, 4.1, 4.5)),))
        if t > 4.6:
            badge(d, 560, 950, T["layoffs"], RED, seg(t, 4.6, 5.0))
    return fx


def s21(d, t, D):
    """Дефляция — спираль вниз."""
    fx = {"tone": (28, 10, 24), "energy": 0.4}
    # КОМБИ (БРИФ-КОМБИ.md, строка 14 / раздел 7): фермер на фоне разрухи — окно ≈40 % ширины,
    # 2,5 с, нижняя свободная полоса (спираль и заголовок её не достают).
    if 1.0 <= t < 3.5:
        realnoe.okno(d, 7, 0, 960, 950, 760, 180, t - 1.0, 2.5, scene="s21")
    p = spring(seg(t, 0.05, 0.5))
    d.text((960 * S, 240 * S), T["deflation"], font=font(110, 800), anchor="mm",
           fill=RED + (int(255 * clamp(p)),), track=4)
    # спираль
    if t > 0.5:
        k = ease_io(seg(t, 0.5, 3.0))
        pts = []
        n = int(260 * k)
        for i in range(max(2, n)):
            a = i * 0.14
            r = 300 - i * 1.02
            if r < 10:
                break
            pts.append(((1340 + math.cos(a) * r) * S, (660 + math.sin(a) * r * 0.62) * S))
        if len(pts) > 2:
            d.line(pts, fill=RED + (235,), width=int(6 * S), joint="curve")
            circle(d, pts[-1][0] / S, pts[-1][1] / S, 13, fill=WHITE + (255,))
    for i, (txt, t0) in enumerate(((T["wait"], 1.0), (T["factory_stops"], 1.8), (T["layoffs"], 2.6))):
        pp = spring(seg(t, t0, t0 + 0.4)) * (1 - ease_in(seg(t, t0 + 1.4, t0 + 1.8)))
        if pp > 0.02:
            f = fit_font(d, txt, 640, 36, 800)
            d.text((560 * S, (520 + i * 96) * S), txt, font=f, anchor="mm",
                   fill=(GREY if i < 2 else RED) + (int(235 * clamp(pp)),))
            arrow(d, (560, 560 + i * 96), (560, 596 + i * 96), RED, 4, 14, clamp(pp))
    if t > 4.0:
        d.text((960 * S, 1000 * S), T["deflation_sub"], font=font(36, 700), anchor="mm",
               fill=WHITE + (int(255 * seg(t, 4.0, 4.5)),))
    return fx


def s22(d, t, D):
    """Цель — около четырёх процентов в год."""
    fx = {"tone": (10, 24, 40), "energy": 1.0}
    big_line(d, 230, T["target"], t, 56, WHITE, GOLD, T["target_sub"])
    if t > 0.8:
        zones = [(0.18, RED), (0.34, MINT), (0.48, (190, 120, 60))]
        scale_bar(d, 310, 620, 1300, 60, 0.30, seg(t, 0.8, 2.2), zones, "4 %")
        labs = [(T["deflation_zone"], 0.09, RED), (T["ok_zone"], 0.35, MINT), (T["danger_zone"], 0.76, (210, 150, 80))]
        for txt, k, col in labs:
            pp = seg(t, 1.6, 2.1)
            if pp > 0.02:
                d.text(((310 + 1300 * k) * S, 730 * S), txt, font=font(30, 800), anchor="mm",
                       fill=col + (int(255 * pp),))
    if t > 2.8:
        badge(d, 960, 880, "ЭТО НЕ ОШИБКА — ЭТО ЗАМЫСЕЛ", GOLD, seg(t, 2.8, 3.3))
    DUST.draw(d, t, 0.35)
    return fx


def s23(d, t, D):
    """Ключевая ставка: кран, который перекрывает поток денег."""
    fx = {"tone": (12, 22, 44), "energy": 1.0}
    badge(d, 280, 150, T["key_rate"], CYAN, seg(t, 0.05, 0.5))
    # КОМБИ (БРИФ-КОМБИ.md, строка 16): здание Банка России на Неглинной — окно ≈36 % ширины,
    # 2,5 с, нижняя полоса под карточками шагов (карточки гаснут к этому моменту).
    if 4.5 <= t < 7.0:
        realnoe.okno(d, 16, 0, 1560, 975, 680, 150, t - 4.5, 2.5, scene="s23")
    p = spring(seg(t, 0.3, 0.9))
    if p > 0.02:
        # труба и вентиль
        rr(d, (260, 500, 1660, 660), 16, fill=(44, 58, 94, int(255 * p)))
        rr(d, (260, 500, 1660, 512), 6, fill=(66, 86, 134, int(255 * p)))
        valve(d, 820, 400, 120 * p, int(255 * p), angle=ease_out(seg(t, 1.4, 2.6)) * 2.2)
        rr(d, (786, 470, 854, 510), 8, fill=(150, 175, 220, int(255 * p)))
    # поток монет сужается
    k = ease_out(seg(t, 1.6, 3.2), 2)
    for i in range(14):
        ph = ((t * 0.55 + i * 0.12) % 1.0)
        x = 320 + ph * 1280
        if x > 820 and ph > 0.35:
            scale = 1 - 0.75 * k
        else:
            scale = 1.0
        if scale > 0.3:
            coin(d, x, 580 + math.sin(ph * 6 + i) * 14, 34 * scale, 240)
    steps = [(T["rate_up"], 1.2), (T["credit_dear"], 2.2), (T["money_less"], 3.0), (T["prices_brake"], 3.9)]
    for i, (txt, t0) in enumerate(steps):
        pp = spring(seg(t, t0, t0 + 0.4))
        if pp < 0.02:
            continue
        x = 300 + i * 440
        rr(d, (x - 190, 760, x + 190, 850), 14, fill=(14, 24, 48, int(238 * pp)))
        rr(d, (x - 190, 760, x - 182, 850), 4, fill=(CYAN if i < 3 else MINT) + (int(255 * pp),))
        f = fit_font(d, txt, 350, 32, 800)
        d.text((x * S, 805 * S), txt, font=f, anchor="mm", fill=WHITE + (int(255 * pp),))
        if i < 3 and pp > 0.7:
            arrow(d, (x + 200, 805), (x + 240, 805), GREY, 4, 14, 1.0)
    if t > 5.0:
        graph(d, 1240, 330, 380, 190,
              [(i / 10.0, 0.12 + 0.78 * min(1.0, (i / 10.0) * 1.7) - 0.40 * max(0.0, (i - 6) / 4.0)) for i in range(11)],
              seg(t, 5.0, 6.4), MINT, None, False)
        d.text((1430 * S, 150 * S), T["prices_brake"], font=font(30, 800), anchor="mm",
               fill=MINT + (int(255 * seg(t, 5.4, 5.9)),))
    return fx


def graph(d, x0, y0, w, h, pts, t, color=MINT, label=None, fill_under=True):
    p = ease_io(clamp(t))
    n = max(2, int(len(pts) * p))
    sc = [(x0 + w * px, y0 - h * py) for px, py in pts[:n]]
    if len(sc) > 1:
        if fill_under:
            poly(d, sc + [(sc[-1][0], y0), (x0, y0)], fill=color + (38,))
        d.line([(a * S, b * S) for a, b in sc], fill=color + (255,), width=int(6 * S), joint="curve")
        circle(d, sc[-1][0], sc[-1][1], 10, fill=WHITE + (255,))
    line(d, (x0, y0), (x0 + w, y0), (90, 110, 150, 180), 3)


def s24(d, t, D):
    """Деньги — это договорённость."""
    fx = {"tone": (14, 20, 42), "energy": 0.9}
    if t < 2.0:
        big_line(d, 420, T["money_not_value"], t, 70, GREY)
        if t > 0.9:
            cross(d, 960, 420, 330, RED, seg(t, 0.9, 1.6), 9)
        return fx
    tt = t - 2.0
    # КОМБИ (БРИФ-КОМБИ.md, строка 17): печать банкнот — приглушённый фон (45 %, тон v1) за
    # финальной надписью, смена кадра серии на середине.
    half = max(0.1, D - 2.0) / 2.0
    if tt < half:
        realnoe.fon(d, 17, 0, tt, half, dim=0.45, tone=(20, 60, 120))
    else:
        realnoe.fon(d, 17, 1, tt - half, half, dim=0.45, tone=(20, 60, 120))
    big_line(d, 300, T["money_agreement"], tt, 92, WHITE, GOLD, T["agreement_sub"])
    if tt > 0.9:
        p = spring(seg(tt, 0.9, 1.5))
        banknote(d, 960, 650, 520 * p, 260 * p, 255, (206, 188, 142), "$")
        if tt > 1.5:
            pa = seg(tt, 1.5, 2.0)
            for sgn, lab in ((-1, "ТЫ СОГЛАСЕН"), (1, "ВСЕ СОГЛАСНЫ")):
                x = 960 + sgn * 300
                rr(d, (x - 150, 760, x + 150, 816), 28, fill=(14, 24, 48, int(235 * pa)))
                d.text((x * S, 788 * S), lab, font=font(28, 800), anchor="mm", fill=CYAN + (int(255 * pa),))
                line(d, (x, 760), (960 + sgn * 120, 700), (90, 120, 170, int(160 * pa)), 2)
            d.text((960 * S, 880 * S), "бумага и доверие — больше ничего",
                   font=font(34, 700), anchor="mm", fill=GREY + (int(255 * pa),))
    DUST.draw(d, t, 0.4)
    return fx


def s25(d, t, D):
    """Инфляция не крадёт — ты отдаёшь сам."""
    fx = {"tone": (24, 14, 30), "energy": 0.8}
    big_line(d, 260, T["not_steal"], t, 58, GREY)
    if t > 1.2:
        big_line(d, 420, T["you_give"], t - 1.2, 92, WHITE, RED, T["unnoticed"])
    if t > 2.2:
        wallet(d, 700, 760, 340, 255)
        k = ease_out(seg(t, 2.4, 5.0), 1.6)
        for i in range(9):
            ph = ((k * 1.4 + i * 0.11) % 1.0)
            if ph < 0.02:
                continue
            x = 760 + ph * 620
            y = 700 + math.sin(ph * 3.0) * 60 + ph * 120
            coin(d, x, y, 26 * (1 - ph * 0.45), int(245 * (1 - ph * 0.8)))
        if t > 3.4:
            d.text((1420 * S, 900 * S), "каждый день, понемногу", font=font(32, 700), anchor="mm",
                   fill=GREY + (int(255 * seg(t, 3.4, 3.9)),))
    return fx


def s26(d, t, D):
    """Финал: подписка и следующая тема."""
    fx = {"tone": (12, 24, 46), "energy": 1.2}
    p = spring(seg(t, 0.05, 0.55))
    d.text((960 * S, 400 * S), T["subscribe"], font=font(int(112 * (0.8 + 0.2 * p)), 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p)),))
    pb = spring(seg(t, 0.5, 1.1))
    if pb > 0.02:
        w = 620 * pb
        rr(d, (960 - w / 2, 500, 960 + w / 2, 596), 16, fill=RED + (int(245 * pb),))
        if pb > 0.6:
            f = fit_font(d, T["next_topic"], 560, 36, 800)
            d.text((960 * S, 548 * S), T["next_topic"], font=f, anchor="mm", fill=(255, 255, 255, 255))
    if t > 1.4:
        d.text((960 * S, 690 * S), T["next_sub"], font=font(38, 600), anchor="mm",
               fill=GREY + (int(255 * seg(t, 1.4, 1.9)),))
    for i in range(3):
        pp = spring(seg(t, 1.9 + i * 0.18, 2.4 + i * 0.18))
        if pp > 0.02:
            x = 740 + i * 220
            if i == 0:
                coin(d, x, 850, 40 * pp, int(230 * pp))
            elif i == 1:
                banknote(d, x, 850, 140 * pp, 72 * pp, int(230 * pp), (206, 188, 142), small=True)
            else:
                valve(d, x, 850, 44 * pp, int(230 * pp))
    if t > 2.4:
        d.text((960 * S, 960 * S), T["like"], font=font(32, 700), anchor="mm",
               fill=GREY + (int(255 * seg(t, 2.4, 2.9)),))
    COINS.draw(d, t * 0.6, 0.4)
    DUST.draw(d, t, 0.5)
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18,
          s19, s20, s21, s22, s23, s24, s25, s26]


def intro(d, t, D):
    """Холодный старт: название темы вспышкой, сразу в крючок."""
    fx = {"tone": (12, 18, 40), "energy": 1.3}
    p = spring(seg(t, 0.02, 0.5))
    d.text((960 * S, 470 * S), T["intro_title"], font=font(int(120 * (0.78 + 0.22 * p)), 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p)),))
    pl = ease_out(seg(t, 0.3, 0.9))
    rr(d, (960 - 320 * pl, 556, 960 + 320 * pl, 564), 4, fill=GOLD + (240,))
    if t > 0.7:
        d.text((960 * S, 630 * S), T["intro_sub"], font=font(40, 700), anchor="mm",
               fill=CYAN + (int(255 * seg(t, 0.7, 1.1)),))
    DUST.draw(d, t, 0.6)
    fx["flash"] = 0.5 * max(0.0, 1 - t / 0.2)
    fx["chroma"] = 0.6 * max(0.0, 1 - abs(t - 0.06) / 0.18)
    return fx
