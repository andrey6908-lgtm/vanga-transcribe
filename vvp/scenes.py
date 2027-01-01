#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП-объяснялка: 23 сцены, по одной на реплику диктора.
Каждая сцена — функция (d, t, D) → словарь эффектов кадра {tone, energy, shake, chroma, flash}.
d — ImageDraw по слою 2x, t — секунды от начала сцены, D — длительность сцены.
Правило динамики: внутри сцены картинка меняется каждые 1,5–2,5 с, статики нет."""
import math
from engine import (W, H, S, CYAN, GOLD, RED, MINT, VIOLET, WHITE, GREY, font, clamp, ease_out, ease_in,
                    ease_io, ease_back, spring, seg, pulse, text, fit_font, wrap, kinetic, title_block,
                    lower_third, rr, circle, line, poly, arrow, money, counter, coin, human, house,
                    factory, crane, ticker, badge, cross, check, Particles, tsize)
import realnoe  # КОМБИ: реальные вставки (vvp/realnoe.py) — только в перечисленных брифом точках

DUST = Particles(70, 11, "dust")
COINS = Particles(14, 23, "coin")


# ───────────────────────── общие детали ─────────────────────────
def trl(v, dec=0):
    """ВВП мира — сотни ТРИЛЛИОНОВ долларов. Показываем 110, а не 110 000 000."""
    return (("%%.%df" % dec) % v).replace(".", ",") + " ТРЛН $"


def panel(d, box, t=1.0, fill=(14, 23, 46, 232), edge=CYAN, r=18, ew=3):
    """Карточка с въездом снизу и светящейся кромкой слева."""
    p = spring(t)
    if p < 0.02:
        return 0.0
    x0, y0, x1, y1 = box
    dy = (1 - p) * 60
    rr(d, (x0, y0 + dy, x1, y1 + dy), r, fill=fill[:3] + (int(fill[3] * clamp(p)),))
    rr(d, (x0, y0 + dy, x0 + 6, y1 + dy), 3, fill=edge + (int(240 * clamp(p)),))
    return dy


def icon(d, kind, x, y, r=54, color=CYAN, a=255):
    """Простые узнаваемые пиктограммы — рисуются формами, без шрифтовых эмодзи."""
    c = color + (a,)
    if kind == "bread":
        poly(d, [(x - r, y + r * 0.35), (x - r * 0.8, y - r * 0.35), (x + r * 0.8, y - r * 0.5),
                 (x + r, y + r * 0.3), (x + r * 0.5, y + r * 0.55), (x - r * 0.6, y + r * 0.55)], fill=c)
        for i in (-1, 0, 1):
            line(d, (x + i * r * 0.36 - r * 0.1, y - r * 0.28), (x + i * r * 0.36 + r * 0.06, y + r * 0.2), (20, 26, 44, a), 4)
    elif kind == "scissors":
        line(d, (x - r * 0.7, y - r * 0.7), (x + r * 0.55, y + r * 0.5), c, 7)
        line(d, (x + r * 0.55, y - r * 0.7), (x - r * 0.7, y + r * 0.5), c, 7)
        circle(d, x - r * 0.6, y + r * 0.62, r * 0.26, outline=c, width=6)
        circle(d, x + r * 0.6, y + r * 0.62, r * 0.26, outline=c, width=6)
    elif kind == "med":
        rr(d, (x - r * 0.22, y - r * 0.8, x + r * 0.22, y + r * 0.8), r * 0.1, fill=c)
        rr(d, (x - r * 0.8, y - r * 0.22, x + r * 0.8, y + r * 0.22), r * 0.1, fill=c)
    elif kind == "code":
        f = font(int(r * 1.5), 800)
        d.text((x * S, y * S), "</>", font=f, anchor="mm", fill=c)
    elif kind == "steel":
        factory(d, x, y + r * 0.7, r * 2.0, color, a)
    elif kind == "truck":
        rr(d, (x - r, y - r * 0.4, x + r * 0.25, y + r * 0.35), r * 0.12, fill=c)
        poly(d, [(x + r * 0.25, y - r * 0.1), (x + r * 0.75, y - r * 0.1), (x + r, y + r * 0.35), (x + r * 0.25, y + r * 0.35)], fill=c)
        circle(d, x - r * 0.55, y + r * 0.5, r * 0.2, fill=(60, 78, 120, a))
        circle(d, x + r * 0.6, y + r * 0.5, r * 0.2, fill=(60, 78, 120, a))
    elif kind == "house":
        house(d, x, y + r * 0.7, r * 1.7, (58, 84, 138), a)
    elif kind == "cart":
        line(d, (x - r * 0.9, y - r * 0.6), (x - r * 0.55, y - r * 0.6), c, 6)
        poly(d, [(x - r * 0.55, y - r * 0.6), (x + r * 0.9, y - r * 0.45), (x + r * 0.6, y + r * 0.2), (x - r * 0.25, y + r * 0.2)], outline=c, width=6)
        circle(d, x - r * 0.15, y + r * 0.55, r * 0.17, fill=c)
        circle(d, x + r * 0.5, y + r * 0.55, r * 0.17, fill=c)
    elif kind == "book":
        rr(d, (x - r * 0.75, y - r * 0.6, x + r * 0.75, y + r * 0.6), r * 0.08, outline=c, width=6)
        line(d, (x, y - r * 0.6), (x, y + r * 0.6), c, 5)
    elif kind == "wheat":
        line(d, (x, y + r * 0.8), (x, y - r * 0.5), c, 6)
        for i in range(4):
            yy = y - r * 0.5 + i * r * 0.3
            line(d, (x, yy), (x - r * 0.45, yy - r * 0.18), c, 5)
            line(d, (x, yy), (x + r * 0.45, yy - r * 0.18), c, 5)
    elif kind == "chip":
        rr(d, (x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), r * 0.12, outline=c, width=6)
        for i in (-1, 0, 1):
            line(d, (x + i * r * 0.35, y - r * 0.6), (x + i * r * 0.35, y - r * 0.9), c, 5)
            line(d, (x + i * r * 0.35, y + r * 0.6), (x + i * r * 0.35, y + r * 0.9), c, 5)
    elif kind == "plane":
        poly(d, [(x - r * 0.9, y), (x + r * 0.3, y - r * 0.3), (x + r * 0.9, y - r * 0.05),
                 (x + r * 0.3, y + r * 0.2), (x - r * 0.9, y + r * 0.15)], fill=c)
    elif kind == "oil":
        rr(d, (x - r * 0.45, y - r * 0.5, x + r * 0.45, y + r * 0.7), r * 0.1, fill=c)
        for i in (0, 1, 2):
            line(d, (x - r * 0.45, y - r * 0.2 + i * r * 0.3), (x + r * 0.45, y - r * 0.2 + i * r * 0.3), (20, 26, 44, a), 4)
    elif kind == "cup":
        poly(d, [(x - r * 0.5, y - r * 0.5), (x + r * 0.5, y - r * 0.5), (x + r * 0.3, y + r * 0.5), (x - r * 0.3, y + r * 0.5)], fill=c)
        line(d, (x + r * 0.5, y - r * 0.3), (x + r * 0.85, y), c, 6)
    else:
        circle(d, x, y, r * 0.6, fill=c)


def stat_card(d, x, y, w, h, t, label, value, color=CYAN, ikon=None, sub=None):
    panel(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), t, edge=color)
    p = clamp(spring(t))
    if p < 0.3:
        return
    a = int(255 * seg(t, 0.2, 0.6))
    if ikon:
        icon(d, ikon, x - w * 0.3, y, min(h * 0.3, 54), color, a)
    f = font(30, 700)
    d.text(((x - w * 0.12) * S, (y - h * 0.16) * S), label, font=f, anchor="lm", fill=GREY + (a,))
    # его правка (KONF_013/014): значение -12% (52->46) и подпись ниже (0.37h->0.40h) — касались
    fv = font(46, 800)
    d.text(((x - w * 0.12) * S, (y + h * 0.16) * S), value, font=fv, anchor="lm", fill=color + (a,))
    if sub:
        d.text(((x - w * 0.12) * S, (y + h * 0.40) * S), sub, font=font(24, 600), anchor="lm", fill=GREY + (a,))


def bars(d, x0, y0, w, h, data, t, maxv=None, title=None, fmt=lambda v: money(v)):
    """Столбики: (имя, значение, цвет). Растут по очереди."""
    maxv = maxv or max(v for _, v, _ in data) * 1.15
    n = len(data)
    bw = w / (n * 1.7)
    line(d, (x0, y0), (x0 + w, y0), (90, 110, 150, 200), 3)
    if title:
        d.text(((x0 + w / 2) * S, (y0 - h - 54) * S), title, font=font(34, 700), anchor="mm", fill=GREY + (255,))
    for i, (name, v, col) in enumerate(data):
        p = ease_out(seg(t, 0.15 + i * 0.22, 0.95 + i * 0.22), 2.4)
        bx = x0 + w / n * (i + 0.5)
        bh = h * (v / maxv) * p
        if bh > 2:
            rr(d, (bx - bw / 2, y0 - bh, bx + bw / 2, y0), 8, fill=col + (235,))
            rr(d, (bx - bw / 2, y0 - bh, bx + bw / 2, y0 - bh + 7), 4, fill=WHITE + (200,))
        if p > 0.35:
            a = int(255 * seg(p, 0.35, 0.8))
            d.text((bx * S, (y0 - bh - 34) * S), fmt(v * p), font=font(34, 800), anchor="mm", fill=col + (a,))
            d.text((bx * S, (y0 + 34) * S), name, font=font(28, 700), anchor="mm", fill=WHITE + (a,))


def graph(d, x0, y0, w, h, pts, t, color=MINT, label=None, fill_under=True):
    """Линейный график: рисуется слева направо, с точкой-головой и свечением."""
    p = ease_io(clamp(t))
    n = max(2, int(len(pts) * p))
    sc = [(x0 + w * px, y0 - h * py) for px, py in pts[:n]]
    if len(sc) > 1:
        if fill_under:
            poly(d, sc + [(sc[-1][0], y0), (x0, y0)], fill=color + (38,))
        d.line([(a * S, b * S) for a, b in sc], fill=color + (255,), width=int(6 * S), joint="curve")
        circle(d, sc[-1][0], sc[-1][1], 11, fill=WHITE + (255,))
        circle(d, sc[-1][0], sc[-1][1], 20, outline=color + (160,), width=4)
    line(d, (x0, y0), (x0 + w, y0), (90, 110, 150, 180), 3)
    line(d, (x0, y0), (x0, y0 - h), (90, 110, 150, 180), 3)
    if label and p > 0.2:
        d.text(((x0 + w) * S, (y0 - h - 20) * S), label, font=font(30, 700), anchor="rm", fill=color + (int(255 * p),))


def big_number(d, cy, value, t, size=190, color=GOLD, suffix="", label=None, grow=True):
    """Главная цифра кадра: вылетает с перелётом, тикает до значения."""
    p = spring(seg(t, 0, 0.5))
    v = value * ease_out(seg(t, 0.05, 0.75), 2.2) if grow else value
    sz = size * (0.72 + 0.28 * p)
    f = font(int(sz), 800, True)
    txt = money(v) + suffix
    d.text((W / 2 * S, cy * S), txt, font=f, anchor="mm", fill=color + (int(255 * clamp(p * 1.3)),))
    if label:
        d.text((W / 2 * S, (cy + sz * 0.70) * S), label, font=font(36, 700), anchor="mm",
               fill=GREY + (int(255 * seg(t, 0.3, 0.7)),))


def gdp_meter(d, x, y, value, maxv, t, w=520, label="СЧЁТЧИК ВВП"):
    """Горизонтальный индикатор страны — сквозной мотив ролика."""
    rr(d, (x - w / 2, y - 26, x + w / 2, y + 26), 26, fill=(10, 17, 36, 230))
    fillw = (w - 10) * clamp(value / maxv)
    if fillw > 4:
        rr(d, (x - w / 2 + 5, y - 21, x - w / 2 + 5 + fillw, y + 21), 21, fill=GOLD + (230,))
    d.text(((x - w / 2) * S, (y - 46) * S), label, font=font(24, 700), anchor="lm", fill=GREY + (255,))
    d.text(((x + w / 2) * S, (y - 46) * S), money(value) + " $", font=font(26, 800), anchor="rm", fill=GOLD + (255,))


# ═════════════════════════ СЦЕНЫ ═════════════════════════
HEADLINES = ["ВВП ВЫРОС НА ТРИ ДЕСЯТЫХ ПРОЦЕНТА", "РОСТ ЭКОНОМИКИ ЗАМЕДЛИЛСЯ",
             "ВВП НА ДУШУ НАСЕЛЕНИЯ", "ПРОГНОЗ ПЕРЕСМОТРЕН", "ВАЛОВОЙ ВНУТРЕННИЙ ПРОДУКТ"]


CITIES01 = ["hronika_nyu_york", "foto_shanhay", "foto_dubay", "hronika_berlin", "foto_san_paulu"]


def s01(d, t, D):
    """«Вот цифра, которую повторяют в каждых новостях» — эфир, цифра, непонимание."""
    fx = {"tone": (6, 10, 26), "energy": 0.8}
    # КОМБИ: города мира за цифрой — приглушённый фон, смена города каждые ~1,2 с. Фон — ПЕРЕД
    # частицами (частицы поверх фона, как в v1 поверх градиента), а текст/окна — после обоих
    # (его правка «частицы под текстом/окнами»; полнокадровый фон — это не текст и не окно, его
    # не трогаем, иначе частицы совсем пропадают под непрозрачным кадром).
    city = CITIES01[min(len(CITIES01) - 1, int(t / 1.2))]
    realnoe.fon(d, city, t % 1.2, 1.2, dim=0.45, tone=(20, 60, 120))
    DUST.draw(d, t, 0.55)
    ticker(d, t, HEADLINES, 58)
    # пачка заголовков-плашек влетает и гаснет
    for i, (txt, yy) in enumerate([("ВВП ВЫРОС", 250), ("ВВП УПАЛ", 330), ("РОСТ ВВП ЗАМЕДЛИЛСЯ", 410)]):
        a0 = 0.05 + i * 0.16
        p = spring(seg(t, a0, a0 + 0.3)) * (1 - ease_in(seg(t, 1.55 + i * 0.1, 2.0)))
        if p > 0.02:
            x = 300 + i * 120
            f = font(44, 800)
            w = d.textlength(txt, font=f) / S + 44
            rr(d, (x - w / 2, yy - 32, x + w / 2, yy + 32), 10, fill=(28, 46, 88, int(240 * p)))
            rr(d, (x - w / 2, yy - 32, x - w / 2 + 6, yy + 32), 3, fill=CYAN + (int(255 * p),))
            d.text((x * S, yy * S), txt, font=f, anchor="mm", fill=WHITE + (int(255 * p),))
    # цифра
    if t > 1.9:
        tt = t - 1.9
        big_number(d, 470, 110, tt, 210, GOLD, " ТРЛН $", "ВСЁ, ЧТО МИР ПРОИЗВЁЛ ЗА ГОД")
        if tt > 1.2:
            d.text((W / 2 * S, 300 * S), "ВВП МИРА", font=font(40, 700), anchor="mm",
                   fill=CYAN + (int(255 * seg(tt, 1.2, 1.6)),))
    # зрители с вопросами
    if t > 3.5:
        tt = seg(t, 3.5, 4.4)
        for i, x in enumerate((420, 700, 980, 1260, 1540)):
            p = spring(seg(t, 3.5 + i * 0.1, 4.0 + i * 0.1))
            if p < 0.02:
                continue
            human(d, x, 1010, 150 * p, (70, 92, 140), int(255 * p))
            if t > 4.3 + i * 0.12:
                q = spring(seg(t, 4.3 + i * 0.12, 4.8 + i * 0.12))
                d.text((x * S, (880 - 14 * q) * S), "?", font=font(int(70 * q), 800), anchor="mm", fill=RED + (235,))
        fx["flash"] = 0.0
    if t > 5.0:
        lower_third(d, seg(t, 5.0, D), "и почти никто не понимает, что она значит", 985, RED)
    fx["chroma"] = 0.5 * max(0.0, 1 - abs(t - 1.95) / 0.25)
    return fx


def s02(d, t, D):
    """Расшифровка: три буквы → три слова → «чек страны за год»."""
    fx = {"tone": (8, 14, 34), "energy": 1.0}
    DUST.draw(d, t, 0.4)
    words = [("В", "Валовой", "всё целиком, без вычетов"),
             ("В", "Внутренний", "только внутри страны"),
             ("П", "Продукт", "товары и услуги")]
    for i, (L, word, sub) in enumerate(words):
        a0 = 0.1 + i * 0.42
        p = spring(seg(t, a0, a0 + 0.45))
        if p < 0.02:
            continue
        y = 300 + i * 150
        x = 430 - (1 - p) * 120
        d.text((x * S, y * S), L, font=font(118, 800), anchor="mm", fill=GOLD + (int(255 * p),))
        pw = ease_out(seg(t, a0 + 0.25, a0 + 0.75))
        if pw > 0.02:
            d.text((520 * S, (y - 18) * S), word, font=font(76, 800), anchor="lm", fill=WHITE + (int(255 * pw),))
            d.text((524 * S, (y + 40) * S), sub, font=font(31, 600), anchor="lm", fill=GREY + (int(255 * pw),))
            line(d, (520, y + 66), (520 + 320 * pw, y + 66), CYAN + (120,), 3)
    # чек страны
    if t > 3.3:
        tt = t - 3.3
        p = spring(seg(tt, 0, 0.5))
        x0, y0 = 1330, 230
        wq, hq = 400, 560
        dy = (1 - p) * 70
        rr(d, (x0 - wq / 2, y0 + dy, x0 + wq / 2, y0 + hq + dy), 12, fill=(238, 243, 252, int(248 * p)))
        if p > 0.4:
            a = int(255 * seg(tt, 0.3, 0.7))
            d.text((x0 * S, (y0 + 62 + dy) * S), "ЧЕК СТРАНЫ", font=font(42, 800), anchor="mm", fill=(14, 22, 44, a))
            d.text((x0 * S, (y0 + 108 + dy) * S), "за один год", font=font(28, 600), anchor="mm", fill=(90, 104, 134, a))
            line(d, (x0 - wq / 2 + 30, y0 + 142 + dy), (x0 + wq / 2 - 30, y0 + 142 + dy), (150, 162, 190, a), 2)
            rows = [("хлеб и сталь", "товары"), ("стрижка, врач", "услуги"),
                    ("дороги, школы", "бюджет"), ("всё, что продано", "за год")]
            for j, (a1, a2) in enumerate(rows):
                pr = seg(tt, 0.55 + j * 0.16, 0.95 + j * 0.16)
                if pr > 0.02:
                    yy = y0 + 196 + j * 62 + dy
                    d.text(((x0 - wq / 2 + 30) * S, yy * S), a1, font=font(25, 600), anchor="lm", fill=(40, 52, 80, int(255 * pr)))
                    d.text(((x0 + wq / 2 - 30) * S, yy * S), a2, font=font(23, 700), anchor="rm", fill=(150, 120, 20, int(255 * pr)))
            if tt > 1.9:
                pt = seg(tt, 1.9, 2.4)
                line(d, (x0 - wq / 2 + 30, y0 + 452 + dy), (x0 + wq / 2 - 30, y0 + 452 + dy), (150, 162, 190, 255), 2)
                d.text(((x0 - wq / 2 + 32) * S, (y0 + 500 + dy) * S), "ИТОГО", font=font(32, 800), anchor="lm", fill=(14, 22, 44, int(255 * pt)))
                d.text(((x0 + wq / 2 - 32) * S, (y0 + 500 + dy) * S), "= ВВП", font=font(38, 800), anchor="rm", fill=(190, 140, 10, int(255 * pt)))
    if t > 5.2:
        lower_third(d, seg(t, 5.2, D), "ВВП = всё, что страна произвела за год", 985, GOLD)
    return fx


def s03(d, t, D):
    """Пекарь: хлеб за сто долларов — первая запись в чеке страны."""
    fx = {"tone": (16, 12, 6), "energy": 0.7}
    COINS.draw(d, t * 0.4, 0.35)
    floor = 880
    # КОМБИ: окно над кассой (1290-1890,110-450) — его зона круга 3, свободна от «ЗАПИСИ В ЧЕКЕ
    # СТРАНЫ»/«+100$ В ВВП» (gate ниже). ПЕКАРНЯ до слова «продал» (2,76 с — из таймкода слова
    # в timing.json релиза vvp2-voice, 17.75-15.13+VOICE_IN), дальше РЫНОК до конца реплики —
    # один стык без внешнего гашения (edge_in/out=False), без провала альфы на самих 2,76 с.
    S03_OCC = [(650, 126, 1270, 266), (560, 330, 980, 594)]
    if t < 2.76:
        realnoe.okno(d, "hronika_pekarnya", 1590, 280, 600, 340, t, 2.76, edge_out=False,
                    scene="s03", occupied=S03_OCC)
    else:
        realnoe.okno(d, "hronika_rynok_london", 1590, 280, 600, 340, t - 2.76, max(0.1, D - 2.76),
                    edge_in=False, scene="s03", occupied=S03_OCC)
    # прилавок
    p0 = ease_out(seg(t, 0, 0.32))
    if p0 > 0.02:
        rr(d, (520, floor - 10, 1400, floor + 26), 8, fill=(44, 60, 100, int(255 * p0)))
        rr(d, (560, floor + 26, 1360, 1010), 4, fill=(26, 38, 70, int(255 * p0)))
        d.text((960 * S, (floor + 70) * S), "ПЕКАРНЯ", font=font(34, 800), anchor="mm", fill=GREY + (int(220 * p0),))
        # вывеска и полка с хлебом на заднем плане
        pv = spring(seg(t, 0.25, 0.8))
        if pv > 0.02:
            rr(d, (760 - 180 * pv, 330, 760 + 180 * pv, 406), 12, fill=(32, 48, 88, int(240 * pv)))
            if pv > 0.5:
                d.text((760 * S, 368 * S), "СВЕЖИЙ ХЛЕБ", font=font(34, 800), anchor="mm", fill=GOLD + (255,))
        ps = spring(seg(t, 0.45, 1.0))
        if ps > 0.02:
            for row in (0, 1):
                rr(d, (560, 470 + row * 120, 980, 478 + row * 120), 4, fill=(50, 68, 112, int(255 * ps)))
                for i in range(4):
                    icon(d, "bread", 620 + i * 108, 440 + row * 120, 34 * ps, (196, 150, 70), int(230 * ps))
    human(d, 700, floor - 10, 230, (120, 150, 210), 255, arm=0.35 * pulse(t, 1.4), step=0)
    # печь
    rr(d, (1120, floor - 230, 1360, floor - 10), 10, fill=(40, 54, 92, 255))
    glow = 0.4 + 0.6 * pulse(t, 0.8)
    rr(d, (1150, floor - 196, 1330, floor - 60), 8, fill=(int(60 + 150 * glow), int(40 + 70 * glow), 20, 255))
    # хлеб выезжает
    pb = spring(seg(t, 1.0, 1.9))
    if pb > 0.02:
        bx = 1180 - 240 * pb
        icon(d, "bread", bx, floor - 70, 56, GOLD, 255)
    # ценник
    if t > 2.0:
        pp = spring(seg(t, 2.0, 2.6))
        rr(d, (860 - 90 * pp, floor - 330, 860 + 90 * pp, floor - 250), 10, fill=(240, 246, 255, int(245 * pp)))
        if pp > 0.5:
            d.text((860 * S, (floor - 290) * S), "100 $", font=font(44, 800), anchor="mm", fill=(18, 26, 48, 255))
    # монета летит к счётчику
    if t > 2.9:
        pc = ease_out(seg(t, 2.9, 3.9), 2)
        cx = 860 + (960 - 860) * pc
        cy = (floor - 290) - 420 * pc - 120 * math.sin(math.pi * pc)
        coin(d, cx, cy, 30, 255)
    # счётчик страны
    if t > 3.6:
        v = 100 * ease_out(seg(t, 3.7, 4.4), 2)
        gdp_meter(d, 960, 240, v, 2600, t, 620, "ЗАПИСЬ В ЧЕКЕ СТРАНЫ")
        if t > 4.2:
            badge(d, 960, 150, "+ 100 $ В ВВП", MINT, seg(t, 4.2, 4.7))
    if t > 5.1:
        lower_third(d, seg(t, 5.1, D), "произвёл и продал → попало в ВВП", 1000, MINT)
    return fx


ASSETS04 = ["hronika_parikmakher", "foto_vrach_stetoskop", "hronika_programmist", "hronika_zavod"]


def s04(d, t, D):
    """Четыре профессии подряд — по карточке на каждое существительное диктора."""
    fx = {"tone": (8, 16, 34), "energy": 1.1}
    items = [("ПАРИКМАХЕР", "подстриг клиента", "scissors", CYAN, "+ 800 $"),
             ("ВРАЧ", "принял пациента", "med", MINT, "+ 2 000 $"),
             ("ПРОГРАММИСТ", "написал код", "code", VIOLET, "+ 90 000 $"),
             ("ЗАВОД", "выпустил сталь", "steel", GOLD, "+ 12 000 000 $")]
    step = D / 4.0
    # КОМБИ: окно текущей профессии — в правом поле, свободном от карточки и точек-индикаторов
    ai = max(0, min(3, int(t / step)))
    S04_OCC = [(540, 300, 1380, 700), (610, 169, 1310, 261), (751, 831, 1168, 849)]
    realnoe.okno(d, ASSETS04[ai], 1650, 450, 420, 300, t - ai * step, step, scene="s04", occupied=S04_OCC)
    total = 0
    for i, (name, what, ik, col, plus) in enumerate(items):
        t0 = i * step
        lt = t - t0
        if lt < -0.05:
            break
        p_in = spring(seg(lt, 0, 0.42))
        p_out = ease_in(seg(lt, step - 0.3, step + 0.1), 2) if i < 3 else 0.0
        a = clamp(p_in - p_out)
        if a < 0.02:
            continue
        cx = 960 + (1 - p_in) * 260 - p_out * 320
        box = (cx - 420, 300, cx + 420, 700)
        rr(d, box, 22, fill=(14, 24, 48, int(238 * a)))
        rr(d, (box[0], box[1], box[0] + 8, box[3]), 4, fill=col + (int(255 * a),))
        icon(d, ik, cx - 250, 500, 92, col, int(255 * a))
        d.text(((cx - 110) * S, 440 * S), name, font=font(56, 800), anchor="lm", fill=WHITE + (int(255 * a),))
        d.text(((cx - 110) * S, 500 * S), what, font=font(34, 600), anchor="lm", fill=GREY + (int(255 * a),))
        if lt > 0.45:
            d.text(((cx - 110) * S, 580 * S), plus, font=font(46, 800), anchor="lm",
                   fill=col + (int(255 * a * seg(lt, 0.45, 0.8)),))
    for i in range(4):
        done = t >= i * step + 0.5
        circle(d, 760 + i * 133, 840, 9, fill=(GOLD if done else (60, 78, 116)) + (255,))
    v = sum(x * (1 if t >= i * step + 0.55 else 0) for i, x in enumerate((800, 2000, 90000, 12000000)))
    gdp_meter(d, 960, 215, v, 13_000_000, t, 700, "ВСЁ ЭТО — ТОЖЕ ВВП")
    fx["chroma"] = 0.45 if (t % step) < 0.09 else 0.0
    return fx


def s05(d, t, D):
    """Сложение всей страны: сетка дел → одна цифра."""
    fx = {"tone": (10, 18, 40), "energy": 1.2}
    DUST.draw(d, t, 0.5)
    kinds = ["bread", "scissors", "med", "code", "steel", "truck", "house", "cart", "book", "wheat", "chip", "plane", "oil", "cup"]
    cols = [GOLD, CYAN, MINT, VIOLET, CYAN, GOLD, MINT, CYAN, VIOLET, GOLD, CYAN, MINT, GOLD, VIOLET]
    nx, ny = 12, 5
    gx0, gy0, gw, gh = 300, 300, 1320, 420
    # его правка (KONF_005/006): сетка должна полностью свернуться ДО счётчика (t>5.6) — было 6.2
    shrink = ease_in(seg(t, 5.0, 5.6), 2)
    for j in range(ny):
        for i in range(nx):
            k = j * nx + i
            p = spring(seg(t, 0.05 + (i + j) * 0.055, 0.45 + (i + j) * 0.055))
            if p < 0.02:
                continue
            x = gx0 + gw / nx * (i + 0.5)
            y = gy0 + gh / ny * (j + 0.5)
            x += (960 - x) * shrink
            y += (560 - y) * shrink
            a = int(255 * p * (1 - shrink))
            if a > 3:
                icon(d, kinds[k % 14], x, y, 34 * p * (1 - shrink * 0.6), cols[k % 14], a)
    if t > 5.6:
        tt = t - 5.6
        big_number(d, 520, 110, tt, 230, GOLD, " ТРЛН $", "РАБОТА СТРАНЫ, ПРЕВРАЩЁННАЯ В ОДНУ ЦИФРУ")
        if tt > 1.4:
            # его правка (KONF_007/008): бейджи ниже на 16 px — касались заголовка
            badge(d, 660, 716, "ЭТО НЕ ДЕНЬГИ В БАНКЕ", RED, seg(tt, 1.4, 1.9))
            badge(d, 1270, 716, "ЭТО СДЕЛАННАЯ РАБОТА", MINT, seg(tt, 1.7, 2.2))
    else:
        d.text((960 * S, 190 * S), "СЛОЖИ ВСЁ, ЧТО СТРАНА СДЕЛАЛА ЗА ГОД", font=font(44, 800), anchor="mm",
               fill=WHITE + (int(235 * ease_out(seg(t, 0.2, 0.8))),))
    fx["flash"] = 0.22 * max(0.0, 1 - abs(t - 5.75) / 0.14)
    return fx


def s06(d, t, D):
    """Три ловушки — три створки, за которыми ошибки понимания."""
    fx = {"tone": (26, 10, 18), "energy": 0.6}
    title_block(d, 210, "ТРИ ЛОВУШКИ", "из-за них эту цифру понимают неправильно", min(1.0, t / 1.2), 88)
    names = [("ТОЛЬКО НОВОЕ", "перепродажа не считается", RED),
             ("ТОЛЬКО ПРОДАННОЕ", "дома́шний труд не считается", GOLD),
             ("ОБОРОТЫ, А НЕ ПОЛЬЗА", "беда тоже даёт рост", VIOLET)]
    for i, (name, sub, col) in enumerate(names):
        a0 = 0.9 + i * 0.5
        p = spring(seg(t, a0, a0 + 0.55))
        if p < 0.02:
            continue
        cx = 400 + i * 560
        hgt = 360 * p
        rr(d, (cx - 230, 760 - hgt, cx + 230, 760), 18, fill=(16, 26, 50, int(240 * p)))
        rr(d, (cx - 230, 760 - hgt, cx + 230, 760 - hgt + 8), 4, fill=col + (int(255 * p),))
        if p > 0.5:
            a = int(255 * seg(p, 0.5, 1.0))
            d.text((cx * S, (760 - hgt + 86) * S), "%d" % (i + 1), font=font(84, 800, True), anchor="mm", fill=col + (a,))
            f = fit_font(d, name, 420, 40, 800)
            d.text((cx * S, (760 - hgt + 186) * S), name, font=f, anchor="mm", fill=WHITE + (a,))
            for li, ln in enumerate(wrap(d, sub, font(28, 600), 400)):
                d.text((cx * S, (760 - hgt + 246 + li * 38) * S), ln, font=font(28, 600), anchor="mm", fill=GREY + (a,))
    fx["chroma"] = 0.4 * max(0.0, 1 - abs(t - 0.95) / 0.2)
    return fx


def s07(d, t, D):
    """Ловушка 1: перепродажа велосипеда."""
    fx = {"tone": (24, 12, 20), "energy": 0.7}
    badge(d, 250, 140, "ЛОВУШКА ПЕРВАЯ", RED, seg(t, 0.05, 0.5))
    if t > 0.5:
        d.text((960 * S, 240 * S), "СЧИТАЕТСЯ ТОЛЬКО НОВОЕ", font=font(62, 800), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 0.5, 1.0))),))
    # КОМБИ: окно между соседом и тобой — фото винтажного велосипеда. Чуть дольше 2 с (до 3,1) —
    # иначе контрольный кадр самопроверки (35% от D=6,94с) попадает в хвост после закрытия окна.
    S07_OCC = [(460, 205, 1460, 260), (90, 110, 410, 170), (610, 542, 910, 578), (1090, 542, 1390, 578)]
    if 0.3 <= t < 3.1:
        realnoe.okno(d, "foto_staryy_velosiped", 960, 400, 576, 260, t - 0.3, 2.8, scene="s07", occupied=S07_OCC)
    floor = 860
    pn = spring(seg(t, 0.5, 1.1))
    if pn > 0.02:
        human(d, 430, floor, 220 * pn, (110, 140, 200), int(255 * pn))
        d.text((430 * S, (floor + 54) * S), "СОСЕД", font=font(32, 800), anchor="mm", fill=GREY + (int(255 * pn),))
    pm = spring(seg(t, 0.8, 1.4))
    if pm > 0.02:
        human(d, 1490, floor, 220 * pm, (120, 170, 230), int(255 * pm))
        d.text((1490 * S, (floor + 54) * S), "ТЫ", font=font(32, 800), anchor="mm", fill=GREY + (int(255 * pm),))
    # велосипед едет от соседа к тебе
    pb = ease_io(seg(t, 2.0, 3.4))
    bx = 640 + (1180 - 640) * pb
    if t > 1.5:
        a = int(255 * spring(seg(t, 1.5, 2.0)))
        for s in (-1, 1):
            circle(d, bx + s * 62, floor - 60, 58, outline=CYAN + (a,), width=8)
        line(d, (bx - 62, floor - 60), (bx + 10, floor - 150), CYAN + (a,), 7)
        line(d, (bx + 62, floor - 60), (bx + 10, floor - 150), CYAN + (a,), 7)
        line(d, (bx - 62, floor - 60), (bx + 62, floor - 60), CYAN + (a,), 6)
        line(d, (bx - 20, floor - 150), (bx + 54, floor - 162), CYAN + (a,), 7)
        rr(d, (bx - 34, floor - 166, bx + 6, floor - 152), 6, fill=CYAN + (a,))
    if t > 2.4:
        arrow(d, (560, floor - 250), (1340, floor - 250), GOLD, 7, 28, ease_out(seg(t, 2.2, 3.1)))
        if t > 3.0:
            p1 = seg(t, 3.0, 3.4)
            d.text((760 * S, (floor - 300) * S), "купил за 5 000 $", font=font(36, 700), anchor="mm", fill=GOLD + (int(255 * p1),))
        if t > 4.0:
            p2 = seg(t, 4.0, 4.4)
            d.text((1240 * S, (floor - 300) * S), "продал за 8 000 $", font=font(36, 700), anchor="mm", fill=GOLD + (int(255 * p2),))
    if t > 5.0:
        badge(d, 960, 1000, "ВЕЛОСИПЕД СТАРЫЙ. ОН УЖЕ БЫЛ", GOLD, seg(t, 5.0, 5.5))
    return fx


def s08(d, t, D):
    """Счётчик не шелохнулся: оборот был, нового продукта нет."""
    fx = {"tone": (28, 10, 16), "energy": 0.5}
    # деньги туда, вещь сюда
    y = 360
    pa = ease_out(seg(t, 0.1, 1.2))
    arrow(d, (1380, y), (640, y), MINT, 7, 28, pa)
    d.text((1010 * S, (y - 46) * S), "деньги", font=font(34, 700), anchor="mm", fill=MINT + (int(255 * pa),))
    pb = ease_out(seg(t, 0.8, 1.9))
    arrow(d, (640, y + 120), (1380, y + 120), CYAN, 7, 28, pb)
    d.text((1010 * S, (y + 74) * S), "велосипед", font=font(34, 700), anchor="mm", fill=CYAN + (int(255 * pb),))
    # счётчик дрожит, но стоит
    jitter = math.sin(t * 22) * 3 * max(0.0, 1 - seg(t, 3.4, 4.0))
    f = font(150, 800, True)
    d.text((960 * S, (640 + jitter) * S), trl(110), font=f, anchor="mm", fill=GOLD + (255,))
    # его правка (KONF_009): подпись ниже на 16 px — задевала цифру (геометрия v1 была тесной)
    d.text((960 * S, 746 * S), "ВВП СТРАНЫ", font=font(32, 700), anchor="mm", fill=GREY + (255,))
    if t > 2.6:
        p = seg(t, 2.6, 3.3)
        d.text((960 * S, 470 * S), "БЫЛО 110 ТРЛН   →   СТАЛО 110 ТРЛН", font=font(42, 700), anchor="mm",
               fill=WHITE + (int(220 * p),))
    if t > 3.6:
        cross(d, 960, 640, 150, RED, seg(t, 3.6, 4.5), 16)
    if t > 4.6:
        badge(d, 960, 900, "НОВОГО НЕ ПОЯВИЛОСЬ НИЧЕГО", RED, seg(t, 4.6, 5.1))
    if t > 5.6:
        lower_third(d, seg(t, 5.6, D), "ВВП считает производство, а не переход денег из кармана в карман", 1000, RED)
    fx["shake"] = 0.5 * max(0.0, 1 - abs(t - 3.75) / 0.2)
    fx["chroma"] = 0.6 * max(0.0, 1 - abs(t - 3.75) / 0.25)
    return fx


def s09(d, t, D):
    """Ловушка 2: бабушкины пирожки внукам — для ВВП их нет."""
    fx = {"tone": (22, 16, 6), "energy": 0.6}
    badge(d, 270, 140, "ЛОВУШКА ВТОРАЯ", GOLD, seg(t, 0.05, 0.5))
    if t > 0.4:
        d.text((960 * S, 236 * S), "СЧИТАЕТСЯ ТОЛЬКО ПРОДАННОЕ", font=font(58, 800), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 0.4, 0.95))),))
    # КОМБИ: окно (1410-1900,290-566) — его зона круга 3, правее плашки «В ВВП ЗАПИСАНО», ниже
    # заголовка, выше хлебов (gate ниже). Кухня 1952 -> рынок, один стык без гашения, держится
    # до конца сцены.
    S09_OCC = [(260, 190, 1660, 282), (980, 300, 1380, 450), (1100, 640, 1650, 780)]
    if 0.6 <= t < 2.6:
        realnoe.okno(d, "foto_kuhnya_1952", 1655, 428, 490, 276, t - 0.6, 2.0, edge_out=False,
                    scene="s09", occupied=S09_OCC)
    elif t >= 2.6:
        realnoe.okno(d, "hronika_rynok_london", 1655, 428, 490, 276, t - 2.6, max(0.1, D - 2.6),
                    edge_in=False, scene="s09", occupied=S09_OCC)
    floor = 870
    p = spring(seg(t, 0.5, 1.2))
    if p > 0.02:
        a = int(255 * p)
        house(d, 700, floor + 30, 520 * p, (40, 58, 98), a, True, (255, 197, 61))
        human(d, 560, floor, 190 * p, (150, 170, 220), a, arm=0.2 + 0.2 * pulse(t, 1.1))
        for i, x in enumerate((790, 860)):
            human(d, x, floor, 120 * p, (120, 150, 210), a, step=0.2 * math.sin(t * 4 + i))
    # пирожки
    for i in range(5):
        pp = spring(seg(t, 1.5 + i * 0.16, 1.95 + i * 0.16))
        if pp > 0.02:
            icon(d, "bread", 1230 + (i % 3) * 140, 640 + (i // 3) * 140, 56 * pp, GOLD, int(255 * pp))
    if t > 3.2:
        pz = spring(seg(t, 3.2, 3.8))
        rr(d, (1180 - 200 * pz, 300, 1180 + 200 * pz, 450), 16, fill=(14, 24, 48, int(240 * pz)))
        if pz > 0.5:
            d.text((1180 * S, 350 * S), "В ВВП ЗАПИСАНО", font=font(28, 700), anchor="mm", fill=GREY + (255,))
            d.text((1180 * S, 410 * S), "0 $", font=font(64, 800, True), anchor="mm", fill=RED + (255,))
    if t > 4.6:
        badge(d, 960, 1000, "БЕСПЛАТНО ДЛЯ СВОИХ — ЭКОНОМИКА ЭТОГО НЕ ВИДИТ", RED, seg(t, 4.6, 5.1))
    if t > 6.3:
        d.text((960 * S, 170 * S), "а теперь — то же самое, но на рынок", font=font(34, 600), anchor="mm",
               fill=CYAN + (int(230 * seg(t, 6.3, 6.8)),))
    return fx


def s10(d, t, D):
    """Те же пирожки на рынке — и это уже экономика страны."""
    fx = {"tone": (10, 22, 30), "energy": 1.0}
    COINS.draw(d, t * 0.5, 0.4)
    floor = 870
    p = spring(seg(t, 0.0, 0.6))
    a = int(255 * p)
    # прилавок рынка
    rr(d, (560, floor - 40, 1360, floor + 10), 8, fill=(46, 64, 108, a))
    for i in range(6):
        pp = spring(seg(t, 0.3 + i * 0.1, 0.75 + i * 0.1))
        if pp > 0.02:
            icon(d, "bread", 640 + i * 136, floor - 100, 54 * pp, GOLD, int(255 * pp))
    human(d, 500, floor + 10, 190 * p, (150, 170, 220), a, arm=0.25 * pulse(t, 1.0))
    for i, x in enumerate((1460, 1600)):
        pc = spring(seg(t, 0.8 + i * 0.2, 1.3 + i * 0.2))
        if pc > 0.02:
            human(d, x, floor + 10, 190 * pc, (110, 150, 215), int(255 * pc), step=0.3 * math.sin(t * 5 + i))
    # ценник
    if t > 1.2:
        pz = spring(seg(t, 1.2, 1.7))
        rr(d, (960 - 110 * pz, floor - 230, 960 + 110 * pz, floor - 150), 10, fill=(240, 246, 255, int(245 * pz)))
        if pz > 0.5:
            d.text((960 * S, (floor - 190) * S), "40 $ / шт", font=font(40, 800), anchor="mm", fill=(18, 26, 48, 255))
    # монеты летят в счётчик
    if t > 1.9:
        for i in range(4):
            pc = ease_out(seg(t, 1.9 + i * 0.18, 2.7 + i * 0.18), 2)
            if 0 < pc < 1:
                cx = 960 + (i - 1.5) * 40 + (0 - (i - 1.5) * 40) * pc
                cy = (floor - 190) - 480 * pc - 90 * math.sin(math.pi * pc)
                coin(d, cx, cy, 26, 255)
    if t > 2.2:
        v = 2400 * ease_out(seg(t, 2.2, 3.4), 2)
        gdp_meter(d, 960, 250, v, 2600, t, 620, "ЧЕК СТРАНЫ ЗА ГОД")
    if t > 3.4:
        check(d, 760, 340, 60, MINT, seg(t, 3.4, 4.0), 13)
        badge(d, 1120, 345, "ТЕПЕРЬ ЭТО ВВП", MINT, seg(t, 3.5, 4.0))
    if t > 4.2:
        lower_third(d, seg(t, 4.2, D), "те же пирожки, та же бабушка — но появился рынок", 1000, MINT)
    return fx


def s11(d, t, D):
    """Шутка экономистов: женился на домработнице — ВВП упал."""
    fx = {"tone": (18, 14, 32), "energy": 0.8}
    if t < 0.9:
        d.text((960 * S, 520 * S), "СТАРАЯ ШУТКА ЭКОНОМИСТОВ", font=font(60, 800), anchor="mm",
               fill=WHITE + (int(255 * spring(seg(t, 0.05, 0.6))),))
        line(d, (760, 580), (760 + 400 * ease_out(seg(t, 0.3, 0.9)), 580), GOLD + (220,), 4)
        return fx
    tt = t - 0.9
    floor = 760
    # было: платит зарплату
    pa = spring(seg(tt, 0, 0.5))
    if pa > 0.02:
        a = int(255 * pa)
        human(d, 620, floor, 220 * pa, (120, 160, 220), a)
        human(d, 980, floor, 215 * pa, (190, 170, 230), a, arm=0.2)
        d.text((620 * S, (floor + 52) * S), "ОН", font=font(30, 800), anchor="mm", fill=GREY + (a,))
        d.text((980 * S, (floor + 52) * S), "ДОМРАБОТНИЦА", font=font(28, 800), anchor="mm", fill=GREY + (a,))
    if tt > 0.7:
        arrow(d, (700, floor - 180), (900, floor - 180), GOLD, 6, 22, ease_out(seg(tt, 0.7, 1.2)))
        d.text((800 * S, (floor - 226) * S), "зарплата", font=font(30, 700), anchor="mm",
               fill=GOLD + (int(255 * seg(tt, 0.9, 1.3)),))
        if tt > 1.3:
            badge(d, 1180, floor - 180, "ЭТО ВВП", MINT, seg(tt, 1.3, 1.8))
    # свадьба: стрелка исчезает
    if tt > 2.6:
        pw = spring(seg(tt, 2.6, 3.2))
        for sgn in (-1, 1):
            circle(d, 800 + sgn * 26, floor - 390, 34 * pw, outline=GOLD + (int(255 * pw),), width=7)
        if tt > 3.2:
            d.text((800 * S, (floor - 460) * S), "СВАДЬБА", font=font(36, 800), anchor="mm",
                   fill=GOLD + (int(255 * seg(tt, 3.2, 3.6)),))
    if tt > 3.9:
        pf = seg(tt, 3.9, 4.5)
        rr(d, (690, floor - 206, 910, floor - 154), 8, fill=(10, 16, 34, int(240 * pf)))
        cross(d, 800, floor - 180, 40, RED, seg(tt, 4.0, 4.6), 10)
        d.text((800 * S, (floor - 250) * S), "платить больше не надо", font=font(28, 600), anchor="mm",
               fill=RED + (int(255 * pf),))
    # график вниз
    if tt > 5.0:
        graph(d, 1240, 700, 520, 300, [(i / 10.0, 0.9 - 0.75 * max(0.0, (i - 5) / 5.0) ** 1.4) for i in range(11)],
              seg(tt, 5.0, 7.0), RED, "ВВП СТРАНЫ", True)
        if tt > 6.4:
            badge(d, 1500, 790, "ЦИФРА УПАЛА", RED, seg(tt, 6.4, 6.9))
    if tt > 7.4:
        d.text((960 * S, 1000 * S), "работа осталась та же — изменилась только цифра", font=font(40, 700), anchor="mm",
               fill=WHITE + (int(255 * seg(tt, 7.4, 7.9)),))
    return fx


def s12(d, t, D):
    """Ловушка 3: ураган. Тёмный, тревожный кадр."""
    fx = {"tone": (40, 8, 14), "energy": 0.3}
    badge(d, 290, 140, "ЛОВУШКА ТРЕТЬЯ", VIOLET, seg(t, 0.05, 0.5))
    if t > 0.4:
        d.text((960 * S, 240 * S), "САМАЯ ЖЕСТОКАЯ", font=font(62, 800), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 0.4, 0.9))),))
    floor = 900
    # КОМБИ: полный кадр хроники ВМЕСТО серого прямоугольника с «дождём» v1 (единственная
    # замена элемента v1, разрешённая брифом) — крыша под ветром, потом затопление. Стык — НЕ
    # ровно на середине сцены (там же берётся кадр для самопроверки — иначе в него попадал бы
    # нулевой момент альфа-перетока 0,4 с, см. доклад).
    if t < 2.3:
        realnoe.fon_polny(d, "hronika_uragan_krysha", t, 2.3)
    else:
        realnoe.fon_polny(d, "hronika_uragan_navodnenie", t - 2.3, max(0.1, D - 2.3))
    if t > 3.4:
        d.text((960 * S, 1010 * S), "ЛЮДИ В БЕДЕ", font=font(56, 800), anchor="mm",
               fill=RED + (int(255 * spring(seg(t, 3.4, 3.9))),))
    fx["shake"] = 0.35 + 0.5 * clamp(seg(t, 2.0, 2.4) - seg(t, 3.0, 3.6))
    fx["chroma"] = 0.5 * clamp(seg(t, 2.0, 2.3))
    return fx


def s13(d, t, D):
    """…а ВВП при этом растёт: стройка, краны, зелёный график."""
    fx = {"tone": (10, 26, 22), "energy": 1.1}
    floor = 900
    # КОМБИ: первые 4 с — полный кадр хроники (таймлапс стройки → рабочие), потом возврат в v1
    if t < 4.0:
        if t < 2.0:
            realnoe.fon_polny(d, "hronika_stroyka_krany", t, 2.0)
        else:
            realnoe.fon_polny(d, "hronika_tysyachi_rabochih", t - 2.0, 2.0)
        return fx
    words = [("БЕТОН", 2.0), ("КРАНЫ", 2.75), ("РАБОЧИЕ", 3.5), ("НОВЫЕ ДОМА", 4.25)]
    # краны и дома растут
    for i, x in enumerate((430, 1500)):
        p = spring(seg(t, 1.0 + i * 0.2, 1.7 + i * 0.2))
        if p > 0.02:
            crane(d, x, floor, 430 * p, int(255 * p), (140, 172, 240))
    for i, (x, w) in enumerate(((700, 230), (960, 250), (1230, 240))):
        p = ease_out(seg(t, 2.2 + i * 0.35, 3.3 + i * 0.35), 2)
        if p > 0.02:
            hh = w * 0.62 * p
            rr(d, (x - w / 2, floor - hh, x + w / 2, floor), 6, fill=(52, 74, 122, 255))
            if p > 0.6:
                for j in (0, 1):
                    for k in (-1, 1):
                        rr(d, (x + k * w * 0.2 - w * 0.07, floor - hh * (0.75 - j * 0.35),
                               x + k * w * 0.2 + w * 0.07, floor - hh * (0.55 - j * 0.35)), 3, fill=MINT + (200,))
    for i, x in enumerate((600, 1120, 1390)):
        p = spring(seg(t, 2.6 + i * 0.2, 3.1 + i * 0.2))
        if p > 0.02:
            human(d, x, floor, 130 * p, (120, 200, 170), int(230 * p), arm=0.3 * pulse(t * 1.4, 0.7))
    for w, t0 in words:
        p = spring(seg(t, t0, t0 + 0.3)) * (1 - ease_in(seg(t, t0 + 0.48, t0 + 0.72)))
        if p > 0.02:
            d.text((960 * S, 300 * S), w, font=font(int(70 * (0.7 + 0.3 * p)), 800), anchor="mm",
                   fill=MINT + (int(235 * clamp(p)),))
    if t > 4.6:
        graph(d, 1150, 760, 620, 330, [(i / 12.0, 0.15 + 0.78 * (i / 12.0) ** 1.5) for i in range(13)],
              seg(t, 4.6, 6.6), MINT, "ВВП", True)
        v = 110.0 + 9.4 * ease_out(seg(t, 4.8, 6.6), 2)
        d.text((400 * S, 420 * S), trl(v, 1), font=font(74, 800, True), anchor="mm", fill=GOLD + (255,))
        d.text((400 * S, 480 * S), "ВВП СТРАНЫ", font=font(28, 700), anchor="mm", fill=GREY + (255,))
        if t > 6.0:
            arrow(d, (400, 560), (400, 650), MINT, 8, 26, ease_out(seg(t, 6.0, 6.5)))
            badge(d, 400, 700, "РАСТЁТ", MINT, seg(t, 6.2, 6.7))
    if t > 7.4:
        d.text((960 * S, 1020 * S), "стройка после беды — это тоже «рост экономики»", font=font(38, 700), anchor="mm",
               fill=WHITE + (int(255 * seg(t, 7.4, 7.9)),))
    return fx


def s14(d, t, D):
    """Весы: созидание и беда дают одну и ту же цифру."""
    fx = {"tone": (16, 14, 30), "energy": 0.7}
    DUST.draw(d, t, 0.4)
    title_block(d, 180, "ВВП НЕ ОТЛИЧАЕТ ОДНО ОТ ДРУГОГО", None, min(1.0, t / 1.0), 54)
    cy = 620
    p = spring(seg(t, 0.4, 1.1))
    if p > 0.02:
        line(d, (960, cy + 180), (960, cy - 110), (110, 130, 175, int(255 * p)), 8)
        tilt = 0.0
        line(d, (960 - 420 * p, cy - 110 + tilt), (960 + 420 * p, cy - 110 - tilt), (150, 170, 215, int(255 * p)), 8)
        for s in (-1, 1):
            line(d, (960 + s * 420 * p, cy - 110), (960 + s * 420 * p, cy - 40), (110, 130, 175, int(200 * p)), 4)
            rr(d, (960 + s * 420 * p - 160, cy - 40, 960 + s * 420 * p + 160, cy - 22), 8, fill=(60, 82, 132, int(255 * p)))
    if t > 1.2:
        pl = spring(seg(t, 1.2, 1.8))
        house(d, 540, cy - 40, 220 * pl, (60, 100, 160), int(255 * pl), True, MINT)
        d.text((540 * S, (cy + 60) * S), "СОЗИДАНИЕ", font=font(32, 800), anchor="mm", fill=MINT + (int(255 * pl),))
    if t > 1.7:
        pr = spring(seg(t, 1.7, 2.3))
        for i, (x, hh) in enumerate(((1310, 80), (1380, 130), (1450, 60))):
            poly(d, [(x - 44, cy - 40), (x + 44, cy - 40), (x + 20, cy - 40 - hh * pr), (x - 30, cy - 40 - hh * pr * 0.6)],
                 fill=(92, 72, 92, int(255 * pr)))
        d.text((1380 * S, (cy + 60) * S), "БЕДА И РЕМОНТ", font=font(32, 800), anchor="mm", fill=RED + (int(255 * pr),))
    if t > 2.6:
        pe = spring(seg(t, 2.6, 3.2))
        for s in (-1, 1):
            d.text(((960 + s * 420) * S, (cy + 170) * S), "+ 1 000 000 $", font=font(int(40 * pe), 800), anchor="mm",
                   fill=GOLD + (int(255 * pe),))
        d.text((960 * S, (cy + 170) * S), "=", font=font(int(54 * pe), 800), anchor="mm", fill=WHITE + (int(255 * pe),))
    if t > 3.6:
        badge(d, 960, 930, "ОН ПРОСТО СЧИТАЕТ ОБОРОТЫ", VIOLET, seg(t, 3.6, 4.1))
    return fx


def s15(d, t, D):
    """Формула: ВВП делят на число людей."""
    fx = {"tone": (10, 18, 38), "energy": 1.0}
    big = trl(110)
    p = spring(seg(t, 0.05, 0.55))
    d.text((960 * S, 320 * S), big, font=font(int(118 * (0.75 + 0.25 * p)), 800, True), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    # его правка (KONF_011): подпись ниже на 16 px — задевала цифру
    d.text((960 * S, 411 * S), "ВВП ВСЕЙ СТРАНЫ", font=font(30, 700), anchor="mm", fill=GREY + (int(255 * p),))
    if t > 0.9:
        pl = ease_out(seg(t, 0.9, 1.3))
        line(d, (640, 470), (640 + 640 * pl, 470), WHITE + (230,), 6)
        d.text((960 * S, 470 * S), " ", font=font(20, 700), anchor="mm", fill=WHITE + (0,))
    # ряды людей
    if t > 1.3:
        for j in range(3):
            for i in range(22):
                pp = spring(seg(t, 1.3 + (i + j * 3) * 0.022, 1.6 + (i + j * 3) * 0.022))
                if pp > 0.02:
                    human(d, 420 + i * 52, 560 + j * 78, 62 * pp, (110, 150, 215), int(230 * pp), head_r=8 * pp)
        if t > 2.3:
            d.text((960 * S, 830 * S), "ЧИСЛО ЛЮДЕЙ", font=font(30, 700), anchor="mm",
                   fill=CYAN + (int(255 * seg(t, 2.3, 2.7)),))
    if t > 3.0:
        badge(d, 960, 950, "ВВП НА ДУШУ НАСЕЛЕНИЯ", CYAN, seg(t, 3.0, 3.5))
    return fx


def s16(d, t, D):
    """Пирог на всех: кусок становится ниткой."""
    fx = {"tone": (22, 16, 8), "energy": 0.8}
    # КОМБИ: окно ≈45% ширины в свободной верхней полосе (над диаграммой и счётчиком), наезд до 1,10
    S16_OCC = [(450, 330, 950, 830), (1250, 400, 1590, 820)]
    realnoe.okno(d, "generation_pirog", 450, 200, 840, 260, t, D, k1=1.10, scene="s16", occupied=S16_OCC)
    cx, cy, r = 700, 580, 250
    p = spring(seg(t, 0.05, 0.6))
    if p > 0.02:
        circle(d, cx, cy + 16, r * p, fill=(120, 86, 30, int(235 * p)))
        circle(d, cx, cy, r * p, fill=(214, 156, 58, int(250 * p)))
        circle(d, cx, cy, r * 0.74 * p, fill=(236, 186, 92, int(250 * p)))
        d.text((cx * S, cy * S), "ВВП", font=font(int(64 * p), 800), anchor="mm", fill=(90, 58, 12, int(255 * p)))
    # режем на всё большее число кусков
    stages = [(1.0, 8), (2.2, 36), (3.4, 90), (4.4, 150)]
    nn = 1
    for t0, n in stages:
        if t >= t0:
            nn = n
    if t > 1.0:
        for i in range(min(nn, 150)):
            ang = 2 * math.pi * i / nn + t * 0.05
            line(d, (cx, cy), (cx + math.cos(ang) * r, cy + math.sin(ang) * r), (110, 72, 16, 190), 2 if nn > 36 else 5)
        d.text((cx * S, cy * S), "ВВП", font=font(62, 800), anchor="mm", fill=(70, 44, 8, 255))
    # счётчик едоков
    if t > 1.0:
        v = 0
        for t0, n in stages:
            if t >= t0:
                v = {8: 8, 36: 1200, 90: 140_000_000, 150: 1_400_000_000}[n]
        d.text((1420 * S, 430 * S), money(v), font=font(84, 800, True), anchor="mm", fill=CYAN + (255,))
        d.text((1420 * S, 500 * S), "ЕДОКОВ ЗА СТОЛОМ", font=font(30, 700), anchor="mm", fill=GREY + (255,))
        if t > 4.6:
            pz = spring(seg(t, 4.6, 5.1))
            rr(d, (1250, 610, 1250 + 340 * pz, 660), 10, fill=(14, 24, 48, int(240 * pz)))
            if pz > 0.5:
                d.text((1420 * S, 635 * S), "кусок каждому:", font=font(28, 700), anchor="mm", fill=GREY + (255,))
                rr(d, (1416, 700, 1424, 760), 2, fill=GOLD + (255,))
                d.text((1420 * S, 800 * S), "вот столько", font=font(30, 700), anchor="mm", fill=GOLD + (255,))
    if t > 5.8:
        lower_third(d, seg(t, 5.8, D), "пирог огромный — а кусок тонкий", 1010, GOLD)
    return fx


def s17(d, t, D):
    """Китай и Люксембург: два разных рейтинга из одной цифры."""
    fx = {"tone": (12, 18, 36), "energy": 1.0}
    DUST.draw(d, t, 0.35)
    title_block(d, 150, "ОДНА ЦИФРА — ДВА РАЗНЫХ ОТВЕТА", None, min(1.0, t / 0.9), 50)
    # КОМБИ: окно над каждым графиком — улица того же города/страны, пока растут его столбики
    S17_OCC = [(210, 110, 1710, 182), (180, 320, 880, 372), (1040, 320, 1740, 372)]
    if 0.3 <= t < 2.8:
        realnoe.okno(d, "foto_shanhay_ulica", 530, 235, 480, 100, t - 0.3, 2.5, scene="s17", occupied=S17_OCC)
    elif 3.6 <= t < 6.1:
        realnoe.okno(d, "foto_lyuksemburg_ulica", 1390, 235, 480, 100, t - 3.6, 2.5, scene="s17", occupied=S17_OCC)
    if t > 0.3:
        bars(d, 180, 820, 700, 420,
             [("КИТАЙ", 18.0, RED), ("ЛЮКСЕМБУРГ", 0.09, CYAN)], seg(t, 0.3, 3.0),
             maxv=20.0, title="ВВП ВСЕЙ СТРАНЫ, ТРЛН $", fmt=lambda v: ("%.1f" % v).replace(".", ","))
    if t > 3.6:
        bars(d, 1040, 820, 700, 420,
             [("КИТАЙ", 13, GOLD), ("ЛЮКСЕМБУРГ", 128, MINT)], seg(t, 3.6, 6.4),
             maxv=140, title="НА ОДНОГО ЧЕЛОВЕКА, ТЫС. $", fmt=lambda v: money(v))
    if t > 6.6:
        badge(d, 960, 960, "БОЛЬШАЯ ЭКОНОМИКА ≠ БОГАТЫЕ ЛЮДИ", GOLD, seg(t, 6.6, 7.1))
    if t > 7.6:
        lower_third(d, seg(t, 7.6, D), "поэтому всегда смотри, какой именно ВВП называют", 1030, CYAN)
    return fx


def s18(d, t, D):
    """Цены выросли, а произвели столько же."""
    fx = {"tone": (26, 14, 10), "energy": 0.8}
    if t < 1.0:
        d.text((960 * S, 500 * S), "И САМОЕ ПОСЛЕДНЕЕ", font=font(64, 800), anchor="mm",
               fill=WHITE + (int(255 * spring(seg(t, 0.05, 0.55))),))
        return fx
    tt = t - 1.0
    # КОМБИ: приглушённый фон — полки магазина, под рядом товаров и ценниками
    realnoe.fon(d, "foto_polki_magazina", tt, D - 1.0, dim=0.45, tone=(20, 60, 120))
    # ряд товаров — не меняется
    for i in range(6):
        p = spring(seg(tt, 0.1 + i * 0.07, 0.5 + i * 0.07))
        if p > 0.02:
            icon(d, ["bread", "cup", "chip", "truck", "wheat", "oil"][i], 420 + i * 220, 470, 56 * p,
                 CYAN, int(255 * p))
    if tt > 0.9:
        d.text((960 * S, 580 * S), "ТОВАРОВ СТОЛЬКО ЖЕ", font=font(38, 800), anchor="mm",
               fill=CYAN + (int(255 * seg(tt, 0.9, 1.3)),))
    # ценники растут
    for i in range(6):
        t0 = 1.6 + i * 0.12
        p = ease_out(seg(tt, t0, t0 + 0.6), 2)
        if p > 0.02:
            x = 420 + i * 220
            old = [60, 180, 900, 2400, 40, 5000][i]
            new = old * 1.3
            yy = 720 - 60 * p
            rr(d, (x - 92, yy - 30, x + 92, yy + 30), 8, fill=(240, 246, 255, int(245 * p)))
            d.text((x * S, yy * S), money(old + (new - old) * p) + " $", font=font(28, 800), anchor="mm",
                   fill=(180, 40, 60, 255))
            arrow(d, (x, 760), (x, 700), RED, 5, 16, p)
    if tt > 2.8:
        d.text((960 * S, 850 * S), "ЦЕНЫ ВЫРОСЛИ", font=font(46, 800), anchor="mm",
               fill=RED + (int(255 * spring(seg(tt, 2.8, 3.3))),))
    if tt > 3.8:
        badge(d, 960, 960, "ЧТО СТАНЕТ С ЦИФРОЙ ВВП?", GOLD, seg(tt, 3.8, 4.3))
    return fx


def s19(d, t, D):
    """Надутый воздух: шар «ВВП в деньгах» прокалывают, остаётся реальный рост."""
    fx = {"tone": (14, 20, 34), "energy": 0.9}
    cx, cy = 700, 520
    # шар надувается
    grow = ease_out(seg(t, 0.1, 2.2), 2)
    r = 110 + 160 * grow
    if grow > 0.02:
        pop = seg(t, 4.0, 4.25)
        if pop < 1.0:
            rr0 = r * (1 + 0.1 * pop)
            circle(d, cx, cy, rr0, fill=(255, 77, 109, int(70 + 60 * grow)))
            circle(d, cx, cy, rr0, outline=RED + (255,), width=6)
            circle(d, cx - rr0 * 0.3, cy - rr0 * 0.34, rr0 * 0.16, fill=(255, 255, 255, 90))
            poly(d, [(cx - 16, cy + rr0), (cx + 16, cy + rr0), (cx, cy + rr0 + 34)], fill=RED + (255,))
            d.text((cx * S, cy * S), "+ 10 %", font=font(int(72 * (0.6 + 0.4 * grow)), 800), anchor="mm", fill=WHITE + (255,))
            d.text((cx * S, (cy + 64) * S), "ВВП В ДЕНЬГАХ", font=font(28, 700), anchor="mm", fill=WHITE + (220,))
        else:
            # осколки
            for i in range(22):
                ang = 2 * math.pi * i / 22
                k = ease_out(seg(t, 4.25, 5.0), 2)
                rad = r + 420 * k
                a = int(220 * (1 - k))
                circle(d, cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, 9, fill=RED + (a,))
    # игла
    if 3.0 < t < 4.3:
        p = ease_in(seg(t, 3.0, 4.0), 2)
        nx = 1500 - (1500 - (cx + r + 10)) * p
        line(d, (nx, cy - 150), (nx + 120, cy - 230), (210, 220, 240, 255), 6)
        poly(d, [(nx, cy - 150), (nx + 26, cy - 166), (nx + 8, cy - 128)], fill=(240, 246, 255, 255))
        if t > 3.7:
            d.text(((nx + 180) * S, (cy - 250) * S), "ИНФЛЯЦИЯ", font=font(32, 800), anchor="lm", fill=CYAN + (255,))
    if t > 4.4:
        pa = spring(seg(t, 4.4, 5.0))
        circle(d, cx, cy, 120 * pa, fill=(61, 220, 151, int(60 * pa)))
        circle(d, cx, cy, 120 * pa, outline=MINT + (int(255 * pa),), width=6)
        d.text((cx * S, cy * S), "+ 2 %", font=font(int(58 * pa), 800), anchor="mm", fill=MINT + (int(255 * pa),))
        d.text((cx * S, (cy + 160) * S), "РЕАЛЬНЫЙ РОСТ", font=font(30, 700), anchor="mm", fill=MINT + (int(255 * pa),))
    # правая колонка: номинальный vs реальный
    if t > 1.2:
        stat_card(d, 1420, 400, 620, 150, seg(t, 1.2, 1.9), "НОМИНАЛЬНЫЙ ВВП", "просто в деньгах", RED, "oil",
                  "растёт вместе с ценами")
    if t > 5.2:
        stat_card(d, 1420, 620, 620, 150, seg(t, 5.2, 5.9), "РЕАЛЬНЫЙ ВВП", "очищен от цен", MINT, "wheat",
                  "показывает настоящую работу")
    if t > 6.4:
        lower_third(d, seg(t, 6.4, D), "в новостях говорят о реальном ВВП — он честнее", 1010, MINT)
    fx["shake"] = 0.6 * max(0.0, 1 - abs(t - 4.28) / 0.12)
    fx["flash"] = 0.35 * max(0.0, 1 - abs(t - 4.26) / 0.1)
    fx["chroma"] = 0.7 * max(0.0, 1 - abs(t - 4.3) / 0.2)
    return fx


def s20(d, t, D):
    """Спидометр страны."""
    fx = {"tone": (10, 20, 40), "energy": 1.1}
    DUST.draw(d, t, 0.4)
    cx, cy, r = 960, 640, 300
    p = spring(seg(t, 0.05, 0.6))
    if p > 0.02:
        circle(d, cx, cy, r * p, fill=(10, 18, 38, int(235 * p)))
        circle(d, cx, cy, r * p, outline=(60, 84, 130, int(255 * p)), width=5)
        for i in range(31):
            a = math.radians(200 + i * (140 / 30.0))
            r0 = r * 0.82 * p
            r1 = r * (0.95 if i % 5 == 0 else 0.90) * p
            col = CYAN if i < 20 else (RED if i > 26 else GOLD)
            line(d, (cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                 (cx + math.cos(a) * r1, cy + math.sin(a) * r1), col + (int(255 * p),), 5 if i % 5 == 0 else 3)
    if p > 0.5:
        circle(d, cx - r * 0.3, cy - r * 0.42, r * 0.5, fill=(255, 255, 255, 8))
    # стрелка разгоняется
    if t > 0.7:
        sp = ease_out(seg(t, 0.7, 2.6), 2) * (0.72 + 0.06 * math.sin(t * 7))
        a = math.radians(200 + 140 * clamp(sp))
        line(d, (cx, cy), (cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78), GOLD + (255,), 9)
        circle(d, cx, cy, 22, fill=GOLD + (255,))
        circle(d, cx, cy, 11, fill=(10, 18, 38, 255))
        d.text((cx * S, (cy + 110) * S), "+ 2,1 %", font=font(68, 800, True), anchor="mm", fill=WHITE + (255,))
        d.text((cx * S, (cy + 168) * S), "СКОРОСТЬ ЭКОНОМИКИ", font=font(28, 700), anchor="mm", fill=GREY + (255,))
    if t > 1.0:
        d.text((960 * S, 215 * S), "ВВП — ЭТО СПИДОМЕТР СТРАНЫ", font=font(56, 800), anchor="mm",
               fill=WHITE + (int(255 * ease_out(seg(t, 1.0, 1.5))),))
    if t > 3.0:
        badge(d, 960, 1010, "СКОРОСТЬ ОН ПОКАЗЫВАЕТ ЧЕСТНО", MINT, seg(t, 3.0, 3.5))
    return fx


def s21(d, t, D):
    """Но куда вы едете, кто за рулём и чем платите."""
    fx = {"tone": (14, 14, 34), "energy": 0.9}
    DUST.draw(d, t, 0.3)
    # дорога в перспективе
    hor = 560
    p = ease_out(seg(t, 0, 0.8))
    poly(d, [(960 - 90 * p, hor), (960 + 90 * p, hor), (1700 * p + 960 * (1 - p), 1080), (220 * p + 960 * (1 - p), 1080)],
         fill=(26, 36, 64, int(240 * p)))
    for i in range(9):
        k = ((t * 0.5 + i / 9.0) % 1.0)
        yy = hor + (1080 - hor) * (k ** 2.2)
        wdt = 4 + 26 * k
        hgt = 10 + 60 * k
        rr(d, (960 - wdt / 2, yy, 960 + wdt / 2, yy + hgt), 3, fill=(230, 236, 250, int(200 * p)))
    qs = [("КУДА ВЫ ЕДЕТЕ?", 1.1, CYAN), ("КТО ЗА РУЛЁМ?", 2.4, GOLD), ("ЧЕМ ВЫ ПЛАТИТЕ ЗА СКОРОСТЬ?", 3.7, RED)]
    for i, (q, t0, col) in enumerate(qs):
        pp = spring(seg(t, t0, t0 + 0.45))
        if pp < 0.02:
            continue
        yy = 250 + i * 110
        f = font(52, 800)
        w = d.textlength(q, font=f) / S + 56
        x = 960 + (1 - pp) * (120 if i % 2 == 0 else -120)
        rr(d, (x - w / 2, yy - 38, x + w / 2, yy + 38), 12, fill=(10, 18, 38, int(225 * pp)))
        rr(d, (x - w / 2, yy - 38, x - w / 2 + 7, yy + 38), 3, fill=col + (int(255 * pp),))
        d.text((x * S, yy * S), q, font=f, anchor="mm", fill=WHITE + (int(255 * pp),))
    if t > 5.0:
        d.text((960 * S, 1020 * S), "об этом ВВП не говорит ничего", font=font(40, 700), anchor="mm",
               fill=GREY + (int(255 * seg(t, 5.0, 5.5)),))
    return fx


def s22(d, t, D):
    """Возврат в студию новостей — но теперь цифра расшифрована."""
    fx = {"tone": (8, 14, 32), "energy": 1.0}
    # КОМБИ: фон — ПЕРЕД частицами (иначе частицы пропадают под непрозрачным кадром, см. s01)
    realnoe.fon(d, "foto_gorod_zakat", t, D, dim=0.45, tone=(20, 60, 120))
    DUST.draw(d, t, 0.45)
    ticker(d, t, HEADLINES, 58)
    p = spring(seg(t, 0.05, 0.6))
    d.text((960 * S, 290 * S), money(110) + " ТРЛН $", font=font(int(158 * (0.8 + 0.2 * p)), 800, True), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    labels = [("всё произведённое за год", 1.0, -520, 430, CYAN),
              ("только новое", 1.5, 520, 430, MINT),
              ("только проданное", 2.0, -520, 520, GOLD),
              ("очищено от цен", 2.5, 520, 520, VIOLET),
              ("делить на людей", 3.0, 0, 610, RED)]
    for txt, t0, dx, yy, col in labels:
        pp = spring(seg(t, t0, t0 + 0.4))
        if pp < 0.02:
            continue
        f = font(32, 700)
        w = d.textlength(txt, font=f) / S + 42
        x = 960 + dx
        rr(d, (x - w / 2, yy - 26, x + w / 2, yy + 26), 26, fill=(14, 24, 48, int(235 * pp)))
        d.text((x * S, yy * S), txt, font=f, anchor="mm", fill=col + (int(255 * pp),))
        if pp > 0.6:
            line(d, (x, yy - 26), (960 + dx * 0.25, 350), col + (90,), 2)
    if t > 3.8:
        pv = spring(seg(t, 3.8, 4.4))
        human(d, 960, 1000, 230 * pv, (140, 180, 240), int(255 * pv))
        check(d, 1180, 860, 56, MINT, seg(t, 4.3, 4.9), 12)
    if t > 5.0:
        d.text((960 * S, 760 * S), "ТЕПЕРЬ ТЫ ПОНИМАЕШЬ, ЧТО ЗА НЕЙ СТОИТ", font=font(46, 800), anchor="mm",
               fill=WHITE + (int(255 * spring(seg(t, 5.0, 5.5))),))
    return fx


def s23(d, t, D):
    """Финал: подписка — до титров, как требует правило."""
    fx = {"tone": (12, 22, 44), "energy": 1.2}
    COINS.draw(d, t * 0.6, 0.5)
    DUST.draw(d, t, 0.5)
    DUST.draw(d, t, 0.6)
    p = spring(seg(t, 0.05, 0.55))
    d.text((960 * S, 400 * S), "ПОДПИШИСЬ", font=font(int(110 * (0.8 + 0.2 * p)), 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p)),))
    pb = spring(seg(t, 0.5, 1.1))
    if pb > 0.02:
        w = 520 * pb
        rr(d, (960 - w / 2, 500, 960 + w / 2, 596), 16, fill=RED + (int(245 * pb),))
        if pb > 0.6:
            d.text((960 * S, 548 * S), "СЛЕДУЮЩАЯ ТЕМА — ИНФЛЯЦИЯ", font=font(36, 800), anchor="mm",
                   fill=(255, 255, 255, 255))
    if t > 1.4:
        pc = seg(t, 1.4, 1.9)
        d.text((960 * S, 690 * S), "так же просто, за три минуты", font=font(38, 600), anchor="mm",
               fill=GREY + (int(255 * pc),))
    for i in range(3):
        pp = spring(seg(t, 1.9 + i * 0.18, 2.4 + i * 0.18))
        if pp > 0.02:
            icon(d, ["bread", "chip", "cart"][i], 700 + i * 260, 850, 46 * pp, [GOLD, CYAN, MINT][i], int(220 * pp))
    if t > 2.4:
        d.text((960 * S, 960 * S), "БЫЛО ПОНЯТНО? ПОСТАВЬ ЛАЙК — ЗНАЧИТ, ДЕЛАЕМ ДАЛЬШЕ", font=font(32, 700),
               anchor="mm", fill=GREY + (int(255 * seg(t, 2.4, 2.9)),))
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19, s20, s21, s22, s23]


def intro(d, t, D):
    """Холодный старт до первого слова: вспышка-титр, задающая вопрос."""
    fx = {"tone": (10, 16, 36), "energy": 1.3}
    p = spring(seg(t, 0.05, 0.6))
    d.text((960 * S, 470 * S), "ЧТО ТАКОЕ ВВП?", font=font(int(128 * (0.75 + 0.25 * p)), 800), anchor="mm",
           fill=WHITE + (int(255 * clamp(p)),))
    pl = ease_out(seg(t, 0.35, 0.95))
    rr(d, (960 - 300 * pl, 556, 960 + 300 * pl, 564), 4, fill=GOLD + (240,))
    if t > 0.8:
        d.text((960 * S, 630 * S), "ПРОСТЫМИ СЛОВАМИ. С ПРИМЕРАМИ.", font=font(40, 700), anchor="mm",
               fill=CYAN + (int(255 * seg(t, 0.8, 1.2)),))
    fx["flash"] = 0.5 * max(0.0, 1 - t / 0.22)
    fx["chroma"] = 0.6 * max(0.0, 1 - abs(t - 0.08) / 0.2)
    return fx
