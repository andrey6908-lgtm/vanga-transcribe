#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Как работает искусственный интеллект простыми словами» — 26 сцен, по одной на реплику.
Все надписи берутся из texts.py (словарь T) — ролик переводится без правки кода сцен.
Сцена: функция (d, t, D) → словарь эффектов кадра.

ЗАМЫСЕЛ КАРТИНКИ. Показываем не «роботов и нолики», а настоящий механизм: фразу режут
на кусочки, кусочки превращаются в адреса, сеть выдаёт столбики вероятностей, внимание
связывает слова дугами, ошибка катится по склону вниз. Каждый кадр — один механизм."""
import math, random
from engine import (W, H, S, CYAN, GOLD, RED, MINT, VIOLET, WHITE, GREY, font, clamp, ease_out, ease_in,
                    ease_io, ease_back, spring, seg, pulse, text, fit_font, wrap, kinetic, title_block,
                    lower_third, rr, circle, line, poly, arrow, money, counter, coin, human, house,
                    factory, crane, ticker, badge, cross, check, Particles, tsize)
from texts import T
import realnoe  # КОМБИ (БРИФ-КОМБИ.md): реальные вставки — только в перечисленных брифом точках

DUST = Particles(60, 5, "dust")
DEEP = (10, 16, 36)


# ───────────────────────── детали этого ролика ─────────────────────────
def chatbox(d, cx, cy, w=900, h=150, a=255, col=(18, 28, 56), accent=CYAN):
    """Окно переписки: тёмная плашка с цветной полосой слева."""
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 18, fill=col + (a,))
    rr(d, (cx - w / 2, cy - h / 2, cx - w / 2 + 8, cy + h / 2), 4, fill=accent + (a,))


def typeline(d, cx, cy, txt, p, size=54, color=WHITE, anchor="mm", weight=800, cursor=True):
    """Строка, которая печатается: p — доля набранных букв."""
    n = int(len(txt) * clamp(p) + 0.001)
    shown = txt[:n]
    f = font(size, weight)
    d.text((cx * S, cy * S), shown, font=f, anchor=anchor, fill=color + (255,))
    if cursor and p < 1.0:
        wl = d.textlength(shown, font=f)
        x = cx * S + (wl / 2 if anchor[0] == "m" else wl)
        d.rectangle([x + 6 * S, (cy - size * 0.45) * S, x + 6 * S + 5 * S, (cy + size * 0.42) * S],
                    fill=GOLD + (220,))


def tile(d, cx, cy, txt, num=None, w=None, h=96, a=255, col=(32, 52, 104), ink=WHITE, size=40, glow=0.0):
    """Плитка токена: кусочек слова и его номер в словаре."""
    f = font(size, 800)
    tw = d.textlength(txt, font=f) / S
    w = w or (tw + 56)
    if glow > 0.01:
        rr(d, (cx - w / 2 - 8 * glow, cy - h / 2 - 8 * glow, cx + w / 2 + 8 * glow, cy + h / 2 + 8 * glow),
           16, fill=GOLD + (int(70 * glow),))
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 14, fill=col + (a,))
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 14, outline=(120, 170, 255, int(a * 0.8)), width=3)
    d.text((cx * S, (cy - (10 if num is not None else 0)) * S), txt, font=f, anchor="mm", fill=ink + (a,))
    if num is not None:
        fn = font(24, 700, True)
        d.text((cx * S, (cy + 28) * S), "№ " + num, font=fn, anchor="mm", fill=CYAN + (int(a * 0.95),))
    return w


def vector_col(d, cx, cy, vals, p=1.0, h=360, a=255, size=26, color=MINT):
    """Столбец чисел — «адрес» кусочка в пространстве смыслов."""
    n = len(vals)
    step = h / n
    f = font(size, 700, True)
    rr(d, (cx - 92, cy - h / 2 - 16, cx + 92, cy + h / 2 + 16), 12, fill=(14, 22, 48, int(a * 0.92)))
    rr(d, (cx - 92, cy - h / 2 - 16, cx + 92, cy + h / 2 + 16), 12, outline=color + (int(a * 0.5),), width=2)
    k = int(n * clamp(p) + 0.001)
    for i, v in enumerate(vals[:k]):
        y = cy - h / 2 + step * (i + 0.5)
        col = color if v >= 0 else (255, 140, 170)
        d.text((cx * S, y * S), ("%+.2f" % v), font=f, anchor="mm", fill=col + (a,))
    return 184


def net(d, x0, y0, x1, y1, t=0.0, layers=(4, 6, 6, 4), a=255, flow=1.0, dim=0.5):
    """Слои нейронов и связи между ними; по связям бежит волна активности."""
    nl = len(layers)
    xs = [x0 + (x1 - x0) * i / (nl - 1) for i in range(nl)]
    pts = []
    for li, cnt in enumerate(layers):
        col = []
        for j in range(cnt):
            y = y0 + (y1 - y0) * (j + 0.5) / cnt
            col.append((xs[li], y))
        pts.append(col)
    # связи
    for li in range(nl - 1):
        for (ax, ay) in pts[li]:
            for (bx, by) in pts[li + 1]:
                phase = (li + 0.5) / max(1, nl - 1)
                w = (t * 0.55 * flow) % 1.6
                act = clamp(1 - abs(w - phase) * 3.2)
                al = int(a * (0.07 * dim + 0.55 * act))
                line(d, (ax, ay), (bx, by), (90, 150, 240, al), 1.6 + 2.2 * act)
    # узлы
    for li, col in enumerate(pts):
        phase = li / max(1, nl - 1)
        w = (t * 0.55 * flow) % 1.6
        act = clamp(1 - abs(w - phase) * 3.0)
        for (x, y) in col:
            r = 9 + 5 * act
            circle(d, x, y, r + 6 * act, fill=(70, 200, 255, int(a * 0.18 * act)))
            circle(d, x, y, r, fill=(150 + int(90 * act), 210 + int(40 * act), 255, a))
    return pts


def prob_bars(d, cx, y0, items, p=1.0, w=640, bh=52, gap=16, hl=0, a=255, show_val=True):
    """Столбики вероятностей следующего слова: подпись слева, доля — длиной полосы."""
    f = font(31, 800)
    fv = font(30, 800, True)
    mx = max(v for _, v in items) or 1.0
    for i, (name, v) in enumerate(items):
        y = y0 + i * (bh + gap)
        pi = ease_out(seg(p, i * 0.08, i * 0.08 + 0.5))
        if pi <= 0.01:
            continue
        col = GOLD if i == hl else (72, 132, 220)
        ink = (10, 16, 34) if i == hl else WHITE
        rr(d, (cx - w / 2, y - bh / 2, cx + w / 2, y + bh / 2), bh / 2, fill=(14, 22, 46, int(a * 0.85)))
        bw = w * (v / mx) * pi
        rr(d, (cx - w / 2, y - bh / 2, cx - w / 2 + max(bh, bw), y + bh / 2), bh / 2, fill=col + (a,))
        d.text(((cx - w / 2 + 26) * S, y * S), name, font=f, anchor="lm", fill=ink + (a,))
        if show_val:
            d.text(((cx + w / 2 + 26) * S, y * S), "%g %%" % round(v, 1), font=fv, anchor="lm",
                   fill=(GOLD if i == hl else GREY) + (int(a * pi),))


def cloud_pts(seed=11, n=120):
    rng = random.Random(seed)
    return [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.4, 1.0)) for _ in range(n)]


CLOUD = cloud_pts()


def space_cloud(d, cx, cy, rx, ry, t, a=255, alpha_mul=1.0):
    """Облако точек-смыслов с лёгким вращением."""
    for i, (x, y, z) in enumerate(CLOUD):
        ang = t * 0.12 + i * 0.03
        xx = cx + (x * math.cos(ang) - y * math.sin(ang) * 0.35) * rx
        yy = cy + (y * 0.55 + math.sin(t * 0.5 + i) * 0.015) * ry
        r = 2.2 + 3.4 * z
        circle(d, xx, yy, r, fill=(110, 170, 255, int(a * 0.5 * z * alpha_mul)))


def dot_label(d, x, y, txt, color=CYAN, a=255, size=34, up=True, r=13):
    """Точка в пространстве смыслов с подписью."""
    circle(d, x, y, r + 7, fill=color + (int(a * 0.22),))
    circle(d, x, y, r, fill=color + (a,))
    f = font(size, 800)
    d.text((x * S, (y + (-34 if up else 38)) * S), txt, font=f, anchor="mm", fill=WHITE + (a,))


def grid_attn(d, cx, cy, words, weights, t, cell=118, a=255):
    """Матрица внимания: строка на слово, клетка тем ярче, чем сильнее связь."""
    n = len(words)
    x0 = cx - n * cell / 2
    y0 = cy - n * cell / 2
    f = font(30, 800)
    for i in range(n):
        for j in range(n):
            p = ease_out(seg(t, (i + j) * 0.05, (i + j) * 0.05 + 0.4))
            v = weights[i][j] * p
            x, y = x0 + j * cell, y0 + i * cell
            rr(d, (x + 5, y + 5, x + cell - 5, y + cell - 5), 10,
               fill=(30 + int(225 * v), 60 + int(160 * v), 110 + int(145 * v), int(a * (0.22 + 0.78 * v))))
            if v > 0.6:
                d.text(((x + cell / 2) * S, (y + cell / 2) * S), "%d" % int(v * 100), font=font(26, 800, True),
                       anchor="mm", fill=(8, 14, 30, int(a * 0.9)))
    for i, wd in enumerate(words):
        d.text(((x0 - 22) * S, (y0 + i * cell + cell / 2) * S), wd, font=f, anchor="rm", fill=WHITE + (a,))
        d.text(((x0 + i * cell + cell / 2) * S, (y0 - 26) * S), wd, font=f, anchor="mm", fill=GREY + (a,))


def arcs(d, words, cy, t, pairs, size=46, a=255, base=GREY, hlcol=GOLD):
    """Фраза в строку и дуги влияния между словами."""
    f = font(size, 800)
    widths = [d.textlength(w + " ", font=f) / S for w in words]
    total = sum(widths)
    x = W / 2 - total / 2
    pos = []
    for i, wd in enumerate(words):
        cxw = x + widths[i] / 2 - 8
        pos.append(cxw)
        hl = any(i in pr[:2] for pr in pairs)
        d.text((cxw * S, cy * S), wd, font=f, anchor="mm", fill=(WHITE if hl else base) + (a,))
        x += widths[i]
    for (i, j, strength) in pairs:
        p = ease_out(seg(t, 0.15, 0.85))
        if p <= 0.02:
            continue
        x1, x2 = pos[i], pos[j]
        xm = (x1 + x2) / 2
        lift = 40 + abs(x2 - x1) * 0.28
        steps = 26
        prev = None
        for s_ in range(steps + 1):
            u = s_ / steps * p
            px = (1 - u) ** 2 * x1 + 2 * (1 - u) * u * xm + u ** 2 * x2
            py = (1 - u) ** 2 * cy + 2 * (1 - u) * u * (cy - lift) + u ** 2 * cy
            if prev:
                line(d, prev, (px, py), hlcol + (int(a * (0.45 + 0.55 * strength)),), 2 + 5 * strength)
            prev = (px, py)
    return pos


def knob(d, cx, cy, r, ang, a=255, col=(120, 160, 230), hot=0.0):
    """Крутилка-настройка: кружок с риской."""
    if hot > 0.01:
        circle(d, cx, cy, r + 5, fill=GOLD + (int(90 * hot),))
    circle(d, cx, cy, r, outline=col + (a,), width=max(1, r * 0.16))
    line(d, (cx, cy), (cx + math.cos(ang) * r * 0.78, cy + math.sin(ang) * r * 0.78),
         (GOLD if hot > 0.3 else col) + (a,), max(1, r * 0.2))


def valley_curve(x):
    """Склон ошибки: широкая долина с минимумом в середине."""
    return (x ** 2) * 0.9 + 0.12 * math.sin(x * 5.0) * (1 - abs(x) * 0.3)


def valley(d, cx, cy, wid, hei, t, ball_p=1.0, a=255):
    """Долина ошибок и шарик, который катится вниз ступенями."""
    pts = []
    for i in range(121):
        u = -1 + 2 * i / 120.0
        pts.append((cx + u * wid / 2, cy - valley_curve(u) * hei + hei * 0.42))
    prev = None
    for p_ in pts:
        if prev:
            line(d, prev, p_, (90, 140, 220, int(a * 0.95)), 5)
        prev = p_
    # заливка под кривой
    poly(d, pts + [(cx + wid / 2, cy + hei * 0.6), (cx - wid / 2, cy + hei * 0.6)],
         fill=(24, 46, 96, int(a * 0.35)))
    # шарик: движется от края к минимуму ступенями
    steps = 7
    k = clamp(ball_p)
    si = min(steps - 1, int(k * steps))
    frac = clamp(k * steps - si)
    u0 = -0.92 + 0.92 * (si / float(steps - 1))
    u1 = -0.92 + 0.92 * ((si + 1) / float(steps - 1))
    u = u0 + (u1 - u0) * ease_io(frac)
    bx = cx + u * wid / 2
    by = cy - valley_curve(u) * hei + hei * 0.42 - 20
    circle(d, bx, by, 30, fill=GOLD + (int(a * 0.25),))
    circle(d, bx, by, 20, fill=GOLD + (a,))
    return bx, by, u


# ───────────────────────── сцены ─────────────────────────
def s01(d, t, D):
    """Вопрос в чате и мгновенный ответ «4»."""
    fx = {"tone": (10, 16, 40), "energy": 0.9}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 1): реальный экран переписки в свободной верхней
    # полосе — ни одна из v1 плашек чата сюда не заходит (они начинаются с y≈285).
    realnoe.okno(d, 1, 0, 960, 150, 700, 210, t, 2.0, scene="s01")
    k = t / D
    chatbox(d, 960, 360, 1000, 150, 255)
    typeline(d, 960, 360, T["ask"], seg(t, 0.25, 1.5), 56)
    if t > 1.75:
        p = spring(seg(t, 1.75, 2.35))
        chatbox(d, 960, 580, 1000, 190, int(255 * clamp(p)), (22, 38, 78), GOLD)
        d.text((960 * S, 580 * S), T["answer"], font=font(int(120 * (0.7 + 0.3 * p)), 800),
               anchor="mm", fill=GOLD + (int(255 * clamp(p)),))
        fx["flash"] = 0.22 * max(0.0, 1 - (t - 1.75) / 0.25)
    if t > 2.5:
        d.text((960 * S, 712 * S), T["answer_label"], font=font(32, 700), anchor="mm",
               fill=GREY + (int(255 * seg(t, 2.5, 2.9)),))
    if k > 0.72:
        p = spring(seg(k, 0.72, 0.95))
        f = font(64, 800)
        rot = -0.09
        d.text((960 * S, 880 * S), T["not_counted"], font=f, anchor="mm", fill=RED + (int(255 * p),))
        rr(d, (960 - 330 * p, 826, 960 + 330 * p, 932), 14, outline=RED + (int(220 * p),), width=6)
        fx["shake"] = 0.25 * max(0.0, 1 - (k - 0.72) / 0.08)
    DUST.draw(d, t, 0.45)
    return fx


def s02(d, t, D):
    """Она угадала: столбики вероятностей после «два плюс два равно»."""
    fx = {"tone": (12, 20, 46)}
    d.text((960 * S, 180 * S), T["guessed"], font=font(74, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.38))),))
    d.text((960 * S, 286 * S), T["ctx_two"], font=font(44, 700, True), anchor="mm",
           fill=CYAN + (int(255 * ease_out(seg(t, 0.35, 0.8))),))
    items = [("ЧЕТЫРЕ", 97.0), ("4", 1.6), ("ПЯТЬ", 0.7), ("ВОСЕМЬ", 0.4)]
    prob_bars(d, 900, 450, items, seg(t, 0.6, 2.6), 680, 58, 20, hl=0)
    if t > 2.4:
        p = seg(t, 2.4, 2.9)
        arrow(d, (1440, 450), (1300, 450), GOLD, 8, 26, ease_out(p))
        d.text((1560 * S, 450 * S), T["placed"], font=font(34, 800), anchor="mm", fill=GOLD + (int(255 * p),))
    DUST.draw(d, t, 0.4)
    return fx


def s03(d, t, D):
    """Внутри нет формулы — есть машина угадывания."""
    fx = {"tone": (14, 22, 52), "energy": 1.15}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 2): дата-центр на полный кадр, приглушён и тонирован
    # в палитре ролика (DEEP) — v1 надписи и сеть рисуются поверх как обычно. БРАК СНЯТ
    # (его слово 02.01, контактный лист ai-kontakt): datacentr_stoyki_02 (поз.2 idx1) — на
    # дверцах мелкая надпись «ChilledDoor», на полный кадр не годится; datacentr_stoyki_01
    # (idx0) уйдёт в s18 (его явное указание — «реплика 18 → datacentr_stoyki_01»), поэтому
    # здесь — server_zal_noch_02 (поз.11 idx1, чистый, без брендов и текста), растянут на
    # всю раннюю часть сцены.
    realnoe.fon(d, 11, 1, t, 5.5, dim=0.45, tone=DEEP)
    net(d, 420, 300, 1500, 760, t, (4, 7, 7, 5), 255, 1.0, 0.55)
    p0 = ease_out(seg(t, 0.1, 0.6))
    d.text((960 * S, 170 * S), T["no_formula"], font=font(52, 800), anchor="mm", fill=WHITE + (int(255 * p0),))
    if t > 0.9:
        f = font(66, 800)
        d.text((960 * S, 248 * S), "2 + 2", font=f, anchor="mm", fill=GREY + (int(190 * seg(t, 0.9, 1.3)),))
        cross(d, 960, 246, 72, RED, seg(t, 1.2, 1.9), 12)
    if t / D > 0.52:
        p = ease_out(seg(t / D, 0.52, 0.8))
        rr(d, (520, 860, 1400, 976), 22, fill=(14, 24, 52, int(230 * p)))
        d.text((960 * S, 896 * S), T["only_one"], font=font(30, 700), anchor="mm", fill=GREY + (int(255 * p),))
        d.text((960 * S, 944 * S), T["only_one2"], font=font(42, 800), anchor="mm", fill=GOLD + (int(255 * p),))
    return fx


def s04(d, t, D):
    """Обещание: что ты поймёшь через две минуты."""
    fx = {"tone": (16, 26, 58), "energy": 1.2}
    lines = T["promise"].split("\n")
    for i, ln in enumerate(lines):
        p = ease_out(seg(t, 0.1 + i * 0.3, 0.7 + i * 0.3))
        d.text((960 * S, (330 + i * 86) * S), ln, font=font(54, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    pl = ease_out(seg(t, 0.4, 1.3))
    rr(d, (960 - 430 * pl, 460, 960 + 430 * pl, 468), 4, fill=GOLD + (235,))
    if t > 1.5:
        badge(d, 960, 630, T["promise_badge"], CYAN, spring(seg(t, 1.5, 2.2)))
    # шкала прохождения ролика
    if t > 2.0:
        p = seg(t, 2.0, 2.5)
        rr(d, (560, 800, 1360, 826), 13, fill=(16, 26, 54, int(220 * p)))
        rr(d, (560, 800, 560 + 160, 826), 13, fill=CYAN + (int(235 * p),))
        for i, lab in enumerate(("ТОКЕНЫ", "СМЫСЛ", "ВЫБОР", "ОБУЧЕНИЕ", "БОЛЕЗНЬ")):
            x = 600 + i * 190
            pi = seg(t, 2.3 + i * 0.26, 2.6 + i * 0.26)
            r = 9 + 5 * pi * (1 - clamp(seg(t, 2.6 + i * 0.26, 3.0 + i * 0.26)))
            circle(d, x, 813, r, fill=(GOLD if pi > 0.4 else GREY) + (int(235 * p),))
            d.text((x * S, 868 * S), lab, font=font(24, 700), anchor="mm",
                   fill=(WHITE if pi > 0.5 else GREY) + (int(220 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s05(d, t, D):
    """Слов она не видит: фразу режут лезвием на кусочки."""
    fx = {"tone": (12, 18, 44)}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 4, «в реплике 5»): экран с кодом/текстом в свободной
    # полосе между подзаголовком (y≈288) и самой фразой (y≈515-605).
    realnoe.okno(d, 4, 0, 960, 395, 820, 150, t, 2.0, scene="s05")
    d.text((960 * S, 190 * S), T["no_words"], font=font(70, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.34))),))
    d.text((960 * S, 288 * S), T["cuts"], font=font(38, 700), anchor="mm",
           fill=GREY + (int(255 * ease_out(seg(t, 0.5, 0.95))),))
    phrase = T["demo_phrase"]
    f = font(78, 800)
    tw = d.textlength(phrase, font=f) / S
    x0 = 960 - tw / 2
    cut = seg(t, 1.0, 2.3)
    d.text((960 * S, 560 * S), phrase, font=f, anchor="mm", fill=WHITE + (255,))
    # лезвие идёт по фразе, оставляя разрезы
    if cut > 0.02:
        bx = x0 + tw * cut
        line(d, (bx, 470), (bx, 650), GOLD + (235,), 5)
        circle(d, bx, 455, 10, fill=GOLD + (255,))
        marks = [0.22, 0.42, 0.58, 0.78]
        for m in marks:
            if cut > m:
                mx = x0 + tw * m
                line(d, (mx, 486), (mx, 634), (255, 120, 150, 210), 4)
    if t / D > 0.68:
        p = spring(seg(t / D, 0.68, 0.95))
        for i, tk in enumerate(T["demo_tokens"].split("|")):
            x = 420 + i * 190
            dy = (1 - p) * 60 * (1 if i % 2 else -1)
            tile(d, x, 790 + dy, tk, None, None, 78, int(255 * p), (32, 52, 104), WHITE, 34)
    return fx


def s06(d, t, D):
    """«Искусственный» — три обломка со своими номерами."""
    fx = {"tone": (14, 22, 50)}
    # КОМБИ (правка режиссёра, «богаче»): кристалл микросхемы — абстрактный узор
    # проводников ложится на «обломки и номера». run 53309512745: заголовок «ИСКУССТВЕННЫЙ»
    # (size96) шире, чем казалось — дотягивается до x≈1450; окно поднял НАД строкой
    # заголовка (y<172), а не сбоку от неё, ширину можно не ужимать.
    realnoe.okno(d, 21, 0, 960, 85, 900, 140, t - 0.3, 2.0, scene="s06")
    p0 = ease_out(seg(t, 0.0, 0.38))
    d.text((960 * S, 230 * S), T["word_demo"], font=font(96, 800), anchor="mm",
           fill=WHITE + (int(255 * p0),))
    if t > 0.8:
        pc = seg(t, 0.8, 1.4)
        for xm in (0.33, 0.66):
            f = font(96, 800)
            tw = d.textlength(T["word_demo"], font=f) / S
            x = 960 - tw / 2 + tw * xm
            line(d, (x, 180), (x, 282), (255, 120, 150, int(230 * pc)), 5)
    keys = (("tok1", "48215"), ("tok2", "9043"), ("tok3", "712"))
    for i, (kk, num) in enumerate(keys):
        p = spring(seg(t, 1.3 + i * 0.28, 1.95 + i * 0.28))
        if p <= 0.01:
            continue
        x = 520 + i * 440
        y = 520 - (1 - p) * 120
        hot = clamp(1 - abs(((t - 2.4) * 0.9) - i * 0.33) * 3.2) if t > 2.4 else 0.0
        tile(d, x, y, T[kk], num, 380, 132, int(255 * clamp(p)), (32, 52, 104), WHITE, 54, glow=hot)
    if t / D > 0.66:
        p = ease_out(seg(t / D, 0.66, 0.92))
        d.text((960 * S, 760 * S), T["tokens"], font=font(76, 800), anchor="mm", fill=GOLD + (int(255 * p),))
        d.text((960 * S, 840 * S), T["tokens_sub"], font=font(34, 700), anchor="mm", fill=GREY + (int(255 * p),))
    if t / D > 0.84:
        d.text((960 * S, 906 * S), T["dict_size"], font=font(32, 700, True), anchor="mm",
               fill=CYAN + (int(230 * seg(t / D, 0.84, 1.0)),))
    return fx


def s07(d, t, D):
    """Номер превращается в ряд чисел — адрес в пространстве смыслов."""
    fx = {"tone": (16, 26, 56)}
    # КОМБИ (правка режиссёра, «богаче»): кремниевая пластина с переливами — два кадра
    # по очереди. run 53309512745: заголовок «НОМЕР ПРЕВРАЩАЕТСЯ В РЯД ЧИСЕЛ» (size50)
    # широкий (x≈435-1485) — окно спустил ниже строки заголовка и в сторону от tile()
    # (x:255-585) и vector_col (x:868-1052); таймкод — с запасом до dims/address (t>2,3).
    realnoe.okno(d, 20, 0, 1550, 500, 700, 300, t - 0.3, 0.9, scene="s07")
    realnoe.okno(d, 20, 1, 1550, 500, 700, 300, t - 1.3, 0.8, scene="s07")
    d.text((960 * S, 150 * S), T["to_numbers"], font=font(50, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.38))),))
    tile(d, 420, 460, T["tok1"], "48215", 330, 128, 255, (32, 52, 104), WHITE, 50)
    p = seg(t, 0.7, 1.5)
    arrow(d, (610, 460), (800, 460), CYAN, 8, 26, ease_out(p))
    vals = [0.42, -1.17, 0.08, 0.95, -0.33, 1.44, -0.76, 0.21, 0.63, -0.12]
    if t > 1.0:
        vector_col(d, 960, 460, vals, seg(t, 1.0, 2.4), 420, 255, 28, MINT)
        d.text((960 * S, 700 * S), "…", font=font(44, 800), anchor="mm",
               fill=MINT + (int(220 * seg(t, 2.2, 2.6)),))
    if t > 2.3:
        pp = ease_out(seg(t, 2.3, 2.9))
        d.text((1420 * S, 400 * S), T["dims"], font=font(38, 800), anchor="mm", fill=GOLD + (int(255 * pp),))
        d.text((1420 * S, 470 * S), T["address"], font=font(30, 700), anchor="mm", fill=GREY + (int(255 * pp),))
    if t / D > 0.8:
        lower_third(d, seg(t / D, 0.8, 1.0), T["address"], 960, CYAN)
    return fx


def s08(d, t, D):
    """Близкий смысл — близкий адрес: облако точек."""
    fx = {"tone": (14, 24, 54), "energy": 1.1}
    space_cloud(d, 960, 560, 760, 430, t, 255, ease_out(seg(t, 0.0, 0.8)))
    d.text((960 * S, 140 * S), T["near"], font=font(56, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.38))),))
    pk = spring(seg(t, 0.7, 1.3))
    if pk > 0.01:
        dot_label(d, 760, 470, T["king"], GOLD, int(255 * pk))
        dot_label(d, 905, 520, T["queen"], GOLD, int(255 * pk), 34, False)
        line(d, (760, 470), (905, 520), GOLD + (int(200 * pk),), 3)
        d.text((1030 * S, 452 * S), T["close"], font=font(28, 700), anchor="mm", fill=GOLD + (int(220 * pk),))
    ps = spring(seg(t, 1.6, 2.2))
    if ps > 0.01:
        dot_label(d, 1480, 820, T["stool"], (120, 150, 200), int(255 * ps))
        for i in range(18):
            u = i / 17.0
            if u > seg(t, 1.9, 2.6):
                break
            x = 905 + (1480 - 905) * u
            y = 520 + (820 - 520) * u
            circle(d, x, y, 3, fill=(170, 190, 230, 150))
        d.text((1180 * S, 620 * S), T["far"], font=font(28, 700), anchor="mm",
               fill=(170, 190, 230) + (int(220 * seg(t, 2.2, 2.6)),))
    return fx


def s09(d, t, D):
    """Король − мужчина + женщина = королева."""
    fx = {"tone": (18, 28, 62), "energy": 1.2}
    space_cloud(d, 960, 580, 740, 400, t, 190, 0.7)
    d.text((960 * S, 130 * S), T["arith"], font=font(56, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.34))),))
    K = (640, 420)
    M = (640, 700)
    Wm = (1080, 700)
    Q = (1080, 420)
    pk = spring(seg(t, 0.5, 1.0))
    dot_label(d, K[0], K[1], T["king"], GOLD, int(255 * pk))
    if t > 0.9:
        dot_label(d, M[0], M[1], T["man"], CYAN, int(255 * spring(seg(t, 0.9, 1.4))), 32, False)
        arrow(d, K, M, (255, 120, 150), 6, 22, ease_out(seg(t, 1.0, 1.6)))
    if t > 1.6:
        dot_label(d, Wm[0], Wm[1], T["woman"], VIOLET, int(255 * spring(seg(t, 1.6, 2.1))), 32, False)
        arrow(d, M, Wm, MINT, 6, 22, ease_out(seg(t, 1.7, 2.3)))
    if t > 2.3:
        pq = ease_out(seg(t, 2.3, 2.9))
        arrow(d, Wm, Q, GOLD, 7, 24, pq)
        pqq = spring(seg(t, 2.55, 3.05))
        if pqq > 0.02:
            dot_label(d, Q[0], Q[1], T["queen"], GOLD, int(255 * pqq), 36)
            circle(d, Q[0], Q[1], (30 + 14 * pqq) + 14 * pulse(t, 0.8) * pqq,
                   outline=GOLD + (int(150 * pqq),), width=4)
    if t / D > 0.62:
        p = ease_out(seg(t / D, 0.62, 0.85))
        d.text((1540 * S, 500 * S), T["equation"], font=fit_font(d, T["equation"], 640, 36, 800),
               anchor="mm", fill=WHITE + (int(255 * p),))
        d.text((1540 * S, 566 * S), T["equals"], font=font(46, 800), anchor="mm", fill=GOLD + (int(255 * p),))
    if t / D > 0.84:
        badge(d, 960, 980, T["measured"], MINT, spring(seg(t / D, 0.84, 1.0)))
    return fx


def s10(d, t, D):
    """Главное: сеть выдаёт список вероятностей для следующего слова."""
    fx = {"tone": (16, 26, 58), "energy": 1.25}
    p0 = spring(seg(t, 0.0, 0.36))
    d.text((960 * S, 150 * S), T["main_thing"], font=font(int(78 * (0.85 + 0.15 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    if t > 0.7:
        d.text((960 * S, 250 * S), T["takes_all"], font=font(38, 700), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 0.7, 1.2))),))
    if t > 1.2:
        net(d, 300, 380, 980, 760, t, (5, 7, 5), int(255 * seg(t, 1.2, 1.8)), 1.3, 0.5)
    if t > 1.9:
        p = seg(t, 1.9, 2.4)
        arrow(d, (1010, 570), (1150, 570), CYAN, 8, 26, ease_out(p))
        d.text((960 * S, 880 * S), T["gives_list"], font=font(40, 800), anchor="mm",
               fill=CYAN + (int(255 * p),))
    if t > 2.2:
        items = [("…", 41.0), ("…", 22.0), ("…", 9.0), ("…", 4.0)]
        prob_bars(d, 1480, 440, items, seg(t, 2.2, 3.4), 520, 46, 14, hl=0, show_val=False)
    return fx


def s11(d, t, D):
    """«Кот сидел на…» — настоящие вероятности."""
    fx = {"tone": (14, 22, 52)}
    d.text((960 * S, 140 * S), T["ctx_cat"], font=font(66, 800, True), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.32))),))
    items = [(T["w1"], 41.0), (T["w2"], 22.0), (T["w3"], 9.0), (T["w4"], 4.0), (T["w5"], 2.0)]
    prob_bars(d, 880, 320, items, seg(t, 0.35, 3.0), 700, 62, 22, hl=0)
    if t / D > 0.62:
        p = ease_out(seg(t / D, 0.62, 0.9))
        d.text((960 * S, 760 * S), T["tail"], font=fit_font(d, T["tail"], 1500, 34, 700), anchor="mm",
               fill=GREY + (int(255 * p),))
        # хвост мелких столбиков
        for i in range(34):
            x = 300 + i * 40
            hgt = max(3, 26 * (0.35 ** (i / 6.0)))
            pp = seg(t / D, 0.66 + i * 0.004, 0.76 + i * 0.004)
            rr(d, (x, 880 - hgt * pp, x + 24, 880), 4, fill=(60, 110, 190, int(220 * pp)))
    return fx


def s12(d, t, D):
    """Выбирает, приписывает, считает заново — слово за словом."""
    fx = {"tone": (16, 24, 56), "energy": 1.1}
    steps = ((T["picks"], GOLD), (T["appends"], CYAN), (T["again"], MINT))
    for i, (txt, col) in enumerate(steps):
        p = spring(seg(t, 0.1 + i * 0.5, 0.7 + i * 0.5))
        if p <= 0.01:
            continue
        x = 400 + i * 560
        rr(d, (x - 230, 250 - 60 * (1 - p), x + 230, 360 - 60 * (1 - p)), 18,
           fill=(16, 26, 54, int(235 * clamp(p))))
        rr(d, (x - 230, 250 - 60 * (1 - p), x - 222, 360 - 60 * (1 - p)), 4, fill=col + (int(255 * p),))
        d.text((x * S, (305 - 60 * (1 - p)) * S), txt, font=fit_font(d, txt, 420, 38, 800), anchor="mm",
               fill=WHITE + (int(255 * clamp(p)),))
        if i < 2 and p > 0.8:
            arrow(d, (x + 240, 305), (x + 320, 305), GREY, 5, 18, 1.0)
    # кольцевая стрелка возврата
    if t > 1.9:
        p = ease_out(seg(t, 1.9, 2.5))
        prev = None
        for i in range(31):
            u = i / 30.0 * p
            # дуга идёт справа налево: от «считает заново» обратно ко «выбирает»
            px = 1520 - 1120 * u
            py = 400 + math.sin(math.pi * u) * 150
            if prev:
                line(d, prev, (px, py), VIOLET + (210,), 4)
            prev = (px, py)
        if p > 0.85:
            arrow(d, (430, 452), (400, 372), VIOLET, 6, 20, 1.0)
            d.text((960 * S, 572 * S), T["and_again"], font=font(32, 700), anchor="mm",
                   fill=VIOLET + (int(230 * seg(p, 0.85, 1.0)),))
    # растущая фраза
    if t / D > 0.5:
        pg = seg(t / D, 0.5, 0.95)
        words = T["grown"].split()
        f = font(50, 800)
        shown = words[:max(1, int(len(words) * pg + 0.001))]
        txt = " ".join(shown)
        d.text((960 * S, 700 * S), txt, font=fit_font(d, txt, 1600, 50, 800), anchor="mm", fill=WHITE + (255,))
        if len(shown) < len(words):
            wl = d.textlength(txt, font=f) / S
            rr(d, (960 + wl / 2 + 12, 672, 960 + wl / 2 + 20, 728), 3, fill=GOLD + (230,))
    if t / D > 0.78:
        d.text((960 * S, 850 * S), T["word_by_word"], font=font(54, 800), anchor="mm",
               fill=GOLD + (int(255 * ease_out(seg(t / D, 0.78, 0.98))),))
    return fx


def s13(d, t, D):
    """Внимание: какое слово сейчас важнее."""
    fx = {"tone": (18, 28, 60), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.36))
    d.text((960 * S, 140 * S), T["attention"], font=font(int(84 * (0.85 + 0.15 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    d.text((960 * S, 228 * S), T["attention_sub"], font=font(34, 700), anchor="mm",
           fill=GREY + (int(255 * ease_out(seg(t, 0.5, 1.0))),))
    words = ["КОТ", "СИДЕЛ", "НА", "КОВРИКЕ"]
    wts = [[0.15, 0.25, 0.1, 0.85],
           [0.3, 0.2, 0.25, 0.55],
           [0.1, 0.35, 0.15, 0.25],
           [0.8, 0.45, 0.2, 0.2]]
    if t > 0.9:
        grid_attn(d, 960, 640, words, wts, t - 0.9, 152, int(255 * seg(t, 0.9, 1.4)))
    if t / D > 0.76:
        lower_third(d, seg(t / D, 0.76, 1.0), T["weighs"], 980, CYAN)
    return fx


def gauge(d, cx, cy, r, value, t, label="", a=255, color=GOLD):
    """Полукруглая шкала уверенности со стрелкой."""
    steps = 48
    for i in range(steps):
        u = i / (steps - 1.0)
        ang = math.pi * (1 - u)
        x1 = cx + math.cos(ang) * r
        y1 = cy - math.sin(ang) * r
        x2 = cx + math.cos(ang) * (r - 26)
        y2 = cy - math.sin(ang) * (r - 26)
        on = u <= value * clamp(t)
        col = color if on else (50, 70, 110)
        line(d, (x1, y1), (x2, y2), col + (int(a * (0.95 if on else 0.5)),), 7)
    ang = math.pi * (1 - value * clamp(t))
    line(d, (cx, cy), (cx + math.cos(ang) * (r - 40), cy - math.sin(ang) * (r - 40)), WHITE + (a,), 8)
    circle(d, cx, cy, 16, fill=WHITE + (a,))
    f = font(64, 800, True)
    d.text((cx * S, (cy + 86) * S), "%d %%" % int(round(value * clamp(t) * 100)), font=f, anchor="mm",
           fill=color + (a,))
    if label:
        d.text((cx * S, (cy + 150) * S), label, font=font(32, 700), anchor="mm", fill=GREY + (a,))


def scales(d, cx, cy, tilt, left, right, t, a=255):
    """Весы с двумя надписями: tilt −1…+1 — перекос."""
    ang = tilt * 0.17
    line(d, (cx, cy + 180), (cx, cy - 40), (130, 160, 210, a), 10)
    x1 = cx - 330 * math.cos(ang)
    y1 = cy - 40 + 330 * math.sin(ang)
    x2 = cx + 330 * math.cos(ang)
    y2 = cy - 40 - 330 * math.sin(ang)
    line(d, (x1, y1), (x2, y2), (150, 180, 230, a), 9)
    for (x, y, txt, col) in ((x1, y1, left, RED), (x2, y2, right, MINT)):
        line(d, (x, y), (x, y + 70), (110, 140, 190, a), 4)
        rr(d, (x - 210, y + 70, x + 210, y + 162), 16, fill=(16, 26, 54, int(a * 0.95)))
        rr(d, (x - 210, y + 70, x - 202, y + 162), 4, fill=col + (a,))
        d.text((x * S, (y + 116) * S), txt, font=fit_font(d, txt, 380, 38, 800), anchor="mm", fill=WHITE + (a,))
    rr(d, (cx - 120, cy + 180, cx + 120, cy + 200), 10, fill=(110, 140, 190, a))


def s14(d, t, D):
    """Одно слово — два смысла: внимание смотрит на соседей."""
    fx = {"tone": (16, 24, 54)}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 7, «ключ»): одно окно вместо двух (его слово 02.01:
    # rodnik_klyuch_01 — зелёная лужайка, «ключ, забивший из-под земли» не прочитывается —
    # снят; порядок реплик не ломается, второй смысл диктор договаривает голосом). Окно —
    # ключ в замке, левая свободная полоса (x<470, run 53303768225), растянуто почти на всю
    # сцену.
    realnoe.okno(d, 7, 0, 270, 230, 400, 230, t - 0.1, 3.0, scene="s14")
    p1 = ease_out(seg(t, 0.0, 0.38))
    if p1 > 0.01:
        # гейт «налезание» (run 53303768225) поймал v1↔v1: призрачная полная фраза (тусклая,
        # fill-альфа ~120) и подсвеченные arcs()-слова сидели на одном месте (y=230) —
        # минимальная правка: сдвинул призрачную фразу на 90 px выше arcs()-строки, сама
        # строка слов (и её позиция у arcs()) не тронута.
        d.text((960 * S, 140 * S), T["key1"], font=font(58, 800), anchor="mm", fill=GREY + (int(120 * p1),))
        arcs(d, T["key1"].split(), 230, seg(t, 0.3, 1.4), [(0, 2, 0.9)], 58, int(255 * p1), GREY, GOLD)
        # дверь
        if t > 1.1:
            pp = spring(seg(t, 1.1, 1.6))
            dy = 20 * (1 - pp)
            rr(d, (1500, 120 - dy, 1680, 390 - dy), 10,
               fill=(52, 80, 140, int(240 * pp)), outline=(140, 180, 240, int(240 * pp)), width=4)
            rr(d, (1520, 145 - dy, 1660, 300 - dy), 6, fill=(38, 62, 112, int(220 * pp)))
            circle(d, 1648, 260 - dy, 11, fill=GOLD + (int(255 * pp),))
            d.text((1590 * S, (430 - dy) * S), T["lock"], font=font(26, 700), anchor="mm",
                   fill=GREY + (int(230 * pp),))
    if t > 1.7:
        p2 = ease_out(seg(t, 1.7, 2.2))
        # тот же минимальный сдвиг, что и у key1 — призрачная фраза на 90 px выше arcs().
        d.text((960 * S, 470 * S), T["key2"], font=font(58, 800), anchor="mm", fill=GREY + (int(120 * p2),))
        arcs(d, T["key2"].split(), 560, seg(t, 1.9, 3.0), [(0, 3, 0.9)], 58, int(255 * p2), GREY, CYAN)
        # родник
        if t > 2.6:
            pp = seg(t, 2.6, 3.1)
            for i in range(14):
                u = i / 13.0
                circle(d, 1590 + math.sin(u * 6 + t * 3) * 26, 700 - u * 220 * pp, 9 + 8 * (1 - u),
                       fill=CYAN + (int(215 * pp * (1 - u * 0.5)),))
            for i in range(3):
                rr(d, (1500 + i * 8, 706 + i * 16, 1680 - i * 8, 712 + i * 16), 3,
                   fill=CYAN + (int(150 * pp),))
            d.text((1590 * S, 790 * S), T["spring_w"], font=font(26, 700), anchor="mm", fill=GREY + (int(230 * pp),))
    if t / D > 0.72:
        p = ease_out(seg(t / D, 0.72, 0.95))
        d.text((640 * S, 830 * S), T["same_word"], font=font(44, 800), anchor="mm", fill=WHITE + (int(255 * p),))
        d.text((1280 * S, 830 * S), T["diff_sense"], font=font(44, 800), anchor="mm", fill=GOLD + (int(255 * p),))
        rr(d, (900, 806, 1020, 854), 24, fill=(255, 120, 150, int(200 * p)))
        d.text((960 * S, 830 * S), "≠", font=font(40, 800), anchor="mm", fill=(10, 16, 34, int(255 * p)))
    return fx


def s15(d, t, D):
    """Правил грамматики ей не писал никто."""
    fx = {"tone": (14, 20, 46)}
    d.text((960 * S, 150 * S), T["where_from"], font=font(56, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.38))),))
    # стопка листов «правила грамматики»
    p = spring(seg(t, 0.25, 0.85))
    if p > 0.01:
        for i in range(5):
            off = i * 12
            rr(d, (760 - off, 330 + off - 40 * (1 - p), 1160 - off, 740 + off - 40 * (1 - p)), 10,
               fill=(226, 232, 244, int(245 * p)) if i == 4 else (150, 164, 192, int(220 * p)))
        lines = T["rules_book"].split("\n")
        for i, ln in enumerate(lines):
            d.text(((960 - 48) * S, (430 + i * 56) * S), ln, font=font(44, 800), anchor="mm",
                   fill=(26, 38, 70, int(255 * p)))
        for i in range(7):
            rr(d, (790 - 48, 560 + i * 26, 1110 - 48, 568 + i * 26), 4, fill=(120, 136, 170, int(200 * p)))
    if t > 1.6:
        cross(d, 912, 530, 230, RED, seg(t, 1.6, 2.4), 16)
    if t / D > 0.64:
        pp = ease_out(seg(t / D, 0.64, 0.9))
        d.text((1500 * S, 470 * S), T["nobody_wrote"], font=fit_font(d, T["nobody_wrote"], 620, 46, 800),
               anchor="mm", fill=WHITE + (int(255 * pp),))
        d.text((1500 * S, 560 * S), T["not_one"], font=font(40, 800), anchor="mm", fill=RED + (int(255 * pp),))
    return fx


def s16(d, t, D):
    """Ей закрывали слово и заставляли угадать."""
    fx = {"tone": (16, 24, 54)}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 9, «обучение»): gpu_plata_01 (поз.9 idx0) снят
    # навсегда (бренды GEFORCE RTX/ROG/be quiet! во весь кадр). Его слово 02.01: gpu_ohlazhdenie_01
    # (idx2) — мелкая надпись ChilledDoor в окне 36% нечитаема, это допустимо — окно,
    # правая полоса, свободная между guess_it (y≈490) и плиткой (y≈880).
    realnoe.okno(d, 9, 2, 1550, 675, 700, 280, t - 0.3, 2.6, scene="s16")
    d.text((960 * S, 160 * S), T["hide_word"], font=font(54, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.34))),))
    f = font(54, 800)
    src = T["train_src"]
    tw = d.textlength(src + " ", font=f) / S
    x0 = 960 - (tw + 230) / 2
    d.text((x0 * S, 380 * S), src, font=f, anchor="lm", fill=WHITE + (255,))
    # закрытое слово
    ph = spring(seg(t, 0.5, 1.0))
    if ph > 0.01:
        rr(d, (x0 + tw, 340, x0 + tw + 230, 420), 10, fill=(50, 62, 96, int(245 * ph)))
        for i in range(7):
            rr(d, (x0 + tw + 14 + i * 30, 364, x0 + tw + 36 + i * 30, 396), 4, fill=(140, 156, 190, int(235 * ph)))
    if t > 1.2:
        d.text((960 * S, 490 * S), T["guess_it"], font=font(40, 700), anchor="mm",
               fill=CYAN + (int(255 * ease_out(seg(t, 1.2, 1.7))),))
        net(d, 620, 560, 1300, 800, t - 1.2, (4, 6, 4), int(255 * seg(t, 1.3, 1.9)), 1.4, 0.5)
    if t / D > 0.62:
        p = spring(seg(t / D, 0.62, 0.88))
        tile(d, 960, 880, T["train_guess"], None, 340, 100, int(255 * p), (32, 64, 120), GOLD, 52, glow=p)
    if t / D > 0.84:
        d.text((960 * S, 980 * S), T["train_truth"], font=font(34, 700), anchor="mm",
               fill=MINT + (int(255 * seg(t / D, 0.84, 1.0)),))
        check(d, 1300, 880, 34, MINT, seg(t / D, 0.86, 1.0), 10)
    return fx


def s17(d, t, D):
    """Ошибка — число; её разворачивают назад по всем настройкам."""
    fx = {"tone": (20, 26, 56), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 9): первое окно по очереди — gpu_stoyka_uskoriteli_01
    # (поз.9 idx1). Его слово 02.01: надпись ChilledDoor в окне 36% нечитаема — допустимо
    # (полный кадр с этим файлом запрещён навсегда). Следом, в ту же полосу — окно (реплика
    # 17, правка режиссёра «богаче») optovolokno_01 (поз.22 idx0, светящийся конец
    # оптоволокна; optovolokno_02 снят его словом — не читается как оптоволокно).
    realnoe.okno(d, 9, 1, 1550, 610, 700, 300, t - 0.3, 1.4, scene="s17")
    realnoe.okno(d, 22, 0, 1550, 610, 700, 300, t - 1.8, 1.6, scene="s17")
    d.text((960 * S, 140 * S), T["error_is"], font=font(52, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.32))),))
    pe = spring(seg(t, 0.0, 0.5))
    if pe > 0.01:
        rr(d, (780, 210, 1140, 330), 18, fill=(44, 18, 34, int(240 * pe)))
        d.text((960 * S, 270 * S), "0,84", font=font(74, 800, True), anchor="mm", fill=RED + (int(255 * pe),))
    # сеть и волна, идущая НАЗАД (справа налево)
    if t > 0.3:
        pts = net(d, 460, 420, 1460, 760, -t * 1.6, (4, 6, 6, 4), 255, 1.0, 0.4)
        if t > 0.9:
            wv = ((t - 0.9) * 0.8) % 1.0
            x = 1460 - (1460 - 460) * wv
            for i in range(9):
                yy = 420 + (760 - 420) * (i + 0.5) / 9
                circle(d, x, yy, 7, fill=(255, 150, 180, 200))
            d.text((x * S, 392 * S), "←", font=font(44, 800), anchor="mm", fill=(255, 150, 180, 220))
    if t > 1.8:
        p = ease_out(seg(t, 1.8, 2.4))
        d.text((960 * S, 830 * S), T["back"], font=font(46, 800), anchor="mm", fill=GOLD + (int(255 * p),))
        d.text((960 * S, 900 * S), T["back_sub"], font=font(31, 700), anchor="mm", fill=GREY + (int(255 * p),))
    # крутилки подкручиваются
    if t / D > 0.6:
        for i in range(14):
            x = 420 + i * 86
            hot = clamp(1 - abs(((t * 0.7) % 1.0) - i / 13.0) * 4)
            knob(d, x, 980, 26, t * (1.2 + i * 0.1), int(235 * seg(t / D, 0.6, 0.8)), (120, 160, 230), hot)
    return fx


def s18(d, t, D):
    """Сотни миллиардов настроек и триллионы попыток."""
    fx = {"tone": (18, 28, 62), "energy": 1.3}
    # КОМБИ (правка режиссёра — реплика 18 «сотни миллиардов настроек»: вместо мелкого
    # окна — дата-центр НА ПОЛНЫЙ КАДР, приглушён/тонирован, поле крутилок и надписи v1
    # рисуются поверх как обычно). superkompyuter_zal_01/02 (поз.25) сняты навсегда (люди на
    # экскурсии; лого IBM/«Summit») — его прямое указание 02.01: «ставь datacentr_stoyki_01»
    # (поз.2 idx0, чистый кадр без надписей; idx1 с ChilledDoor ушёл в s03 на server_zal_noch_02,
    # не дублирует ничего). Длительность с запасом, чтобы контрольные кадры 35%/70% не
    # попадали в фазу затухания.
    realnoe.fon(d, 2, 0, t, 4.6, dim=0.45, tone=DEEP)
    # поле крутилок на весь кадр
    rows, cols = 5, 16
    for r_ in range(rows):
        for c_ in range(cols):
            x = 180 + c_ * 108
            y = 300 + r_ * 108
            pp = seg(t, 0.05 + (r_ * cols + c_) * 0.004, 0.3 + (r_ * cols + c_) * 0.004)
            if pp <= 0.02:
                continue
            hot = clamp(1 - abs(((t * 0.5) % 1.0) - (c_ / float(cols))) * 5)
            knob(d, x, y, 34, t * 0.9 + c_ * 0.4 + r_, int(220 * pp), (110, 150, 220), hot * 0.8)
    d.text((960 * S, 150 * S), T["knobs_label"], font=font(44, 700), anchor="mm",
           fill=GREY + (int(255 * ease_out(seg(t, 0.1, 0.5))),))
    if t > 0.7:
        p = seg(t, 0.7, 2.0)
        val = int(400000000000 * ease_out(p, 2))
        f = font(96, 800, True)
        txt = money(val)
        rr(d, (300, 820, 1620, 960), 20, fill=(10, 18, 40, 235))
        d.text((960 * S, 890 * S), txt, font=f, anchor="mm", fill=GOLD + (255,))
    if t / D > 0.66:
        p = spring(seg(t / D, 0.66, 0.92))
        rr(d, (560, 980 - 40 * (1 - p), 1360, 1060 - 40 * (1 - p)), 18, fill=(18, 30, 64, int(240 * p)))
        d.text((760 * S, (1020 - 40 * (1 - p)) * S), T["tries_label"], font=font(32, 700), anchor="mm",
               fill=GREY + (int(255 * p),))
        d.text((1150 * S, (1020 - 40 * (1 - p)) * S), T["tries_count"], font=font(46, 800), anchor="mm",
               fill=CYAN + (int(255 * p),))
    return fx


def s19(d, t, D):
    """Шарик катится в самую низкую точку — это и есть обучение."""
    fx = {"tone": (16, 26, 58), "energy": 1.15}
    d.text((960 * S, 140 * S), T["ball"], font=font(48, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.34))),))
    bp = seg(t, 0.6, D * 0.82)
    bx, by, u = valley(d, 900, 640, 1180, 420, t, bp, 255)
    # падающее число ошибки рядом с шариком
    err = 0.84 * (1 - 0.92 * clamp(bp))
    d.text((bx * S, (by - 56) * S), "%.2f" % err, font=font(40, 800, True), anchor="mm", fill=GOLD + (240,))
    d.text((1660 * S, 300 * S), T["loss"], font=font(32, 700), anchor="mm", fill=GREY + (220,))
    # ось ошибки
    line(d, (1620, 330), (1620, 860), (80, 110, 160, 200), 4)
    for i in range(6):
        y = 330 + i * 106
        line(d, (1606, y), (1634, y), (80, 110, 160, 200), 3)
    circle(d, 1620, 330 + 530 * (1 - err / 0.84), 12, fill=GOLD + (240,))
    if t / D > 0.58:
        p = ease_out(seg(t / D, 0.58, 0.82))
        d.text((430 * S, 952 * S), T["step_by_step"], font=font(40, 800), anchor="mm", fill=CYAN + (int(255 * p),))
    if t / D > 0.78:
        p = ease_out(seg(t / D, 0.78, 0.98))
        d.text((1230 * S, 952 * S), T["lowest"], font=fit_font(d, T["lowest"], 640, 36, 800), anchor="mm",
               fill=GOLD + (int(255 * p),))
    return fx


def s20(d, t, D):
    """Вот и всё устройство: ни знаний, ни правил, ни понимания."""
    fx = {"tone": (14, 22, 50)}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 11, «только числа»). БРАК СНЯТ ДВАЖДЫ (его слово
    # 02.01, run 53312040139 + собственная проверка по контактному листу ai-kontakt):
    # chistiy_zal_01 (поз.23 idx1) — хозяйственный тамбур, 360°-панорама с посторонними
    # надписями; robot_liniya_01 (поз.23 idx0) — тоже брак: толпа людей на экскурсии и
    # видимые бренды «PROMAG»/«COMAU»/«SICK». Обоих нет, заменены ОДНИМ проверенным кадром
    # server_zal_noch_01 (поз.11 idx0), растянутым на освободившееся время.
    realnoe.fon(d, 11, 0, t, 4.2, dim=0.45, tone=DEEP)
    p0 = spring(seg(t, 0.0, 0.36))
    d.text((960 * S, 160 * S), T["all_device"], font=font(int(72 * (0.86 + 0.14 * p0)), 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p0)),))
    items = (T["no_knowledge"], T["no_rules"], T["no_understanding"])
    for i, it in enumerate(items):
        p = spring(seg(t, 0.6 + i * 0.42, 1.1 + i * 0.42))
        if p <= 0.01:
            continue
        y = 330 + i * 130
        d.text((760 * S, y * S), it, font=font(58, 800), anchor="mm", fill=GREY + (int(220 * p),))
        if p > 0.5:
            f = font(58, 800)
            wd = d.textlength(it, font=f) / S
            line(d, (760 - wd / 2 - 20, y), (760 - wd / 2 - 20 + (wd + 40) * seg(p, 0.5, 1.0), y),
                 RED + (235,), 7)
    if t / D > 0.6:
        p = spring(seg(t / D, 0.6, 0.9))
        rr(d, (1120, 380 - 40 * (1 - p), 1800, 540 - 40 * (1 - p)), 22, fill=(18, 32, 70, int(245 * p)))
        d.text((1460 * S, (436 - 40 * (1 - p)) * S), T["only_numbers"], font=font(62, 800), anchor="mm",
               fill=GOLD + (int(255 * p),))
        d.text((1460 * S, (500 - 40 * (1 - p)) * S), T["only_numbers_sub"],
               font=fit_font(d, T["only_numbers_sub"], 620, 28, 700), anchor="mm", fill=GREY + (int(255 * p),))
        # поток цифр снизу
        for i in range(40):
            x = 1140 + (i % 10) * 70
            y = 600 + (i // 10) * 60
            pp = seg(t / D, 0.66 + i * 0.006, 0.8 + i * 0.006)
            if pp <= 0.02:
                continue
            v = ((i * 37) % 19 - 9) / 10.0
            d.text((x * S, y * S), "%+.1f" % v, font=font(26, 700, True), anchor="mm",
                   fill=MINT + (int(170 * pp),))
    return fx


def s21(d, t, D):
    """Она не знает, чего она не знает."""
    fx = {"tone": (26, 20, 48), "energy": 1.1}
    # КОМБИ — ВСТАВКА СНЯТА (его правило 02.01): inzhener_serverna_01 (поз.24) на контактном
    # листе (ai-kontakt) оказался архивным фото NASA с собственным лого, кодом «C-2006-1850»
    # и подписью «National Aeronautics and Space Administration...» прямо в кадре — это
    # посторонние надписи; сцена возвращена к чистой v1-графике без вставки.
    p0 = spring(seg(t, 0.0, 0.36))
    d.text((960 * S, 160 * S), T["illness"], font=font(54, 800), anchor="mm",
           fill=RED + (int(255 * clamp(p0)),))
    if t > 0.6:
        d.text((960 * S, 270 * S), T["doesnt_know"], font=font(66, 800), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 0.6, 1.1))),))
    if t > 1.2:
        gauge(d, 660, 700, 230, 0.98, seg(t, 1.2, 2.4), T["confidence"], 255, GOLD)
    if t > 1.8:
        p = ease_out(seg(t, 1.8, 2.4))
        # пустая полка фактов
        rr(d, (1120, 480, 1760, 800), 16, outline=(120, 150, 200, int(220 * p)), width=4)
        for i in range(3):
            line(d, (1120, 480 + (i + 1) * 80), (1760, 480 + (i + 1) * 80), (90, 120, 170, int(200 * p)), 3)
        d.text((1440 * S, 860 * S), T["facts_empty"], font=font(40, 800), anchor="mm",
               fill=(255, 140, 170) + (int(255 * p),))
        if p > 0.7:
            cross(d, 1440, 640, 90, RED, seg(p, 0.7, 1.0), 10)
    return fx


def s22(d, t, D):
    """Достроит гладко, уверенно и неправду."""
    fx = {"tone": (28, 20, 46)}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 12, «в реплике 22»): человек у экрана — правая
    # полоса, свободная по высоте между чат-окном (y<505) и тремя плашками (y≈570-690),
    # и ниже них, до финальной надписи (y≈820). Правка режиссёра «крупнее» — 700 px (36%);
    # длительность чуть укорочена (2,3 вместо 2,5), чтобы не зацепить плашку «untrue»
    # (x:1250-1550, появляется с t≈2,8).
    realnoe.okno(d, 12, 0, 1540, 750, 700, 320, t - 0.2, 2.3, scene="s22")
    d.text((960 * S, 150 * S), T["will_build"], font=font(50, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.34))),))
    chatbox(d, 960, 400, 1340, 210, int(235 * ease_out(seg(t, 0.0, 0.3))), (20, 30, 58), GOLD)
    typeline(d, 300, 370, T["halluc_l1"], seg(t, 0.25, 1.6), 40, WHITE, "lm")
    typeline(d, 300, 440, T["halluc_l2"], seg(t, 1.3, 2.6), 40, WHITE, "lm")
    labels = ((T["smooth"], MINT, 520), (T["confident"], CYAN, 960), (T["untrue"], RED, 1400))
    for i, (txt, col, x) in enumerate(labels):
        p = spring(seg(t, 2.1 + i * 0.35, 2.6 + i * 0.35))
        if p <= 0.01:
            continue
        rr(d, (x - 190, 600 - 30 * (1 - p), x + 190, 690 - 30 * (1 - p)), 18, fill=(14, 22, 48, int(240 * p)))
        d.text((x * S, (645 - 30 * (1 - p)) * S), txt, font=fit_font(d, txt, 330, 44, 800), anchor="mm",
               fill=col + (int(255 * p),))
    if t / D > 0.74:
        p = seg(t / D, 0.74, 1.0)
        # «профессор» рассыпается на точки
        rng = random.Random(4)
        for i in range(90):
            bx = 320 + rng.uniform(0, 760)
            by = 350 + rng.uniform(0, 40)
            circle(d, bx + rng.uniform(-60, 60) * p, by + p * rng.uniform(40, 420), 3.2,
                   fill=(255, 150, 180, int(200 * (1 - p))))
        d.text((960 * S, 820 * S), T["halluc"], font=font(76, 800), anchor="mm", fill=RED + (int(255 * p),))
    return fx


def s23(d, t, D):
    """Она не лжёт — она продолжает узор."""
    fx = {"tone": (16, 24, 54), "energy": 1.1}
    d.text((960 * S, 170 * S), T["not_lying"], font=font(64, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.36))),))
    # узор, который достраивается дальше
    base = 560
    for i in range(26):
        pp = seg(t, 0.4 + i * 0.075, 0.75 + i * 0.075)
        if pp <= 0.02:
            continue
        x = 220 + i * 60
        y = base + math.sin(i * 0.8) * 90
        col = CYAN if i < 14 else GOLD
        circle(d, x, y, 16 * pp, fill=col + (int(235 * pp),))
        if i:
            px = 220 + (i - 1) * 60
            py = base + math.sin((i - 1) * 0.8) * 90
            line(d, (px, py), (px + (x - px) * pp, py + (y - py) * pp), col + (int(180 * pp),), 3)
    if t > 1.4:
        p = ease_out(seg(t, 1.4, 1.9))
        line(d, (1060, 380), (1060, 760), (255, 197, 61, int(150 * p)), 3)
        d.text((1060 * S, 350 * S), T["facts_over"], font=font(28, 700), anchor="mm",
               fill=GOLD + (int(230 * p),))
    if t / D > 0.66:
        p = ease_out(seg(t / D, 0.66, 0.9))
        d.text((960 * S, 860 * S), T["pattern"], font=font(60, 800), anchor="mm", fill=GOLD + (int(255 * p),))
        d.text((960 * S, 930 * S), T["as_always"], font=font(32, 700), anchor="mm", fill=GREY + (int(255 * p),))
    return fx


def s24(d, t, D):
    """Парадокс: понимания нет, а задачи решаются."""
    fx = {"tone": (18, 28, 60), "energy": 1.15}
    d.text((960 * S, 150 * S), T["paradox"], font=fit_font(d, T["paradox"], 1500, 46, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.34))),))
    tilt = math.sin(min(t, 2.6) * 1.8) * (1 - clamp(seg(t, 1.6, 3.0))) * 0.8
    scales(d, 960, 520, tilt, T["no_sense"], T["tasks_solved"], t, int(255 * ease_out(seg(t, 0.05, 0.5))))
    if t / D > 0.72:
        p = ease_out(seg(t / D, 0.72, 0.95))
        d.text((960 * S, 960 * S), T["both_true"], font=font(44, 800), anchor="mm",
               fill=GOLD + (int(255 * p),))
    DUST.draw(d, t, 0.4)
    return fx


def s25(d, t, D):
    """Финал-переворот: неотличимо от мысли."""
    fx = {"tone": (20, 30, 66), "energy": 1.25}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 14, «финал»): человек за монитором в темноте,
    # приглушённый фон за финальной надписью v1.
    realnoe.fon(d, 14, 0, t, 2.5, dim=0.45, tone=DEEP)
    p0 = ease_out(seg(t, 0.0, 0.36))
    d.text((960 * S, 150 * S), T["not_like_human"], font=font(58, 800), anchor="mm",
           fill=WHITE + (int(255 * p0),))
    # человек слева, сеть справа
    human(d, 520, 760, 300, WHITE, int(255 * ease_out(seg(t, 0.3, 0.9))), math.sin(t * 1.2) * 0.1)
    if t > 0.8:
        net(d, 1120, 520, 1700, 760, t, (3, 5, 3), int(255 * seg(t, 0.8, 1.4)), 1.2, 0.5)
    if t > 1.5:
        p = spring(seg(t, 1.5, 2.1))
        d.text((900 * S, 620 * S), "≈", font=font(int(140 * (0.7 + 0.3 * p)), 800), anchor="mm",
               fill=GOLD + (int(255 * clamp(p)),))
    if t > 2.0:
        p = ease_out(seg(t, 2.0, 2.6))
        d.text((960 * S, 880 * S), T["guess_next"], font=font(40, 700), anchor="mm", fill=CYAN + (int(255 * p),))
    if t / D > 0.72:
        p = spring(seg(t / D, 0.72, 0.96))
        rr(d, (420, 940 - 30 * (1 - p), 1500, 1040 - 30 * (1 - p)), 22, fill=(18, 32, 70, int(245 * p)))
        d.text((960 * S, (990 - 30 * (1 - p)) * S), T["indistinguishable"], font=font(58, 800), anchor="mm",
               fill=GOLD + (int(255 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s26(d, t, D):
    """Титр: этот сценарий написала нейросеть. Подписка и следующая тема."""
    fx = {"tone": (16, 26, 58), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md п.2 строка 14, «финал»): дата-центр с высоты — та же позиция 14,
    # второй кадр; приглушённый фон за финальной надписью v1.
    realnoe.fon(d, 14, 1, t, 2.5, dim=0.45, tone=DEEP)
    p0 = spring(seg(t, 0.05, 0.7))
    d.text((960 * S, 250 * S), T["written_by"], font=fit_font(d, T["written_by"], 1560, 62, 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p0)),))
    if t > 0.9:
        d.text((960 * S, 340 * S), T["itself"], font=font(38, 700), anchor="mm",
               fill=CYAN + (int(255 * ease_out(seg(t, 0.9, 1.4))),))
    if t > 0.75:
        net(d, 700, 400, 1220, 560, t, (3, 4, 3), int(190 * seg(t, 1.3, 1.9)), 1.0, 0.4)
    # подписка — ДО титров
    if t > 1.8:
        p = spring(seg(t, 1.8, 2.4))
        rr(d, (660, 620 - 30 * (1 - p), 1260, 740 - 30 * (1 - p)), 26, fill=RED + (int(240 * p),))
        d.text((960 * S, (680 - 30 * (1 - p)) * S), T["subscribe"], font=font(58, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    if t / D > 0.62:
        p = ease_out(seg(t / D, 0.62, 0.86))
        d.text((960 * S, 820 * S), T["next_topic"], font=font(44, 800), anchor="mm", fill=GOLD + (int(255 * p),))
        d.text((960 * S, 886 * S), T["next_sub"], font=font(32, 700), anchor="mm", fill=GREY + (int(255 * p),))
    DUST.draw(d, t, 0.6)
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18,
          s19, s20, s21, s22, s23, s24, s25, s26]


def intro(d, t, D):
    """Холодный старт: название темы вспышкой, сразу в крючок."""
    fx = {"tone": (12, 18, 40), "energy": 1.3}
    p = spring(seg(t, 0.02, 0.5))
    lines = T["intro_title"].split("\n")
    for i, ln in enumerate(lines):
        f = fit_font(d, ln, 1700, int((78 if i else 62) * (0.8 + 0.2 * p)), 800)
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
