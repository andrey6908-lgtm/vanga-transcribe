#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«Почему пенсия всегда будет маленькой» — 26 сцен, по одной на реплику.
Надписи — в texts.py. Сцена: функция (d, t, D) → словарь эффектов кадра.

ЗАМЫСЕЛ: главный образ — стол, за который раньше скидывались впятером, а теперь вдвоём.
Дальше доля от зарплаты вместо рублей, потолок взносов и три способа «починить»,
каждый из которых упирается. Говорим про устройство, без политики.

КОМБИ (БРИФ-КОМБИ.md, ролик «ПЕНСИЯ», перенос схемы infl/scenes.py): реальные вставки —
только в перечисленных брифом точках (13 строк раздела 1), материал — по номеру позиции
из pensiya-archiv/katalog.json через realnoe.okno()/fon()/fon_polny(). Прошло две волны
проверки по контактному листу pensiya-kontakt глазами — сначала координатором кода, затем
им самим 02.01 (его правки встроены, решают спор с первой волной там, где расходятся):
  · позиция 1 (три возраста): idx 0 (молодой на стройке) и idx 2 (пожилой на ферме, «отличный
    достойный кадр, ставь его заметно» — его слово, ему больше времени в цикле) — приняты;
    idx 1 (rabota_sredniy_01.jpg, человек в наушниках с бумагами) — тоже по его слову оставлен
    именно здесь, а не в позиции 4 (один и тот же кадр дважды запрещён).
  · позиция 4 — вставки нет вовсе: vyplata_kassa_01.jpg снят (холодильник Coca-Cola, вывеска
    «kiosk», табличка «10 items or less» — три бренда сразу), rabota_deystvuyushaya_01.jpg —
    дубль кадра позиции 1, оставлен только там. Сцена s06 идёт чистым рисунком v1.
  · позиция 7: idx 1 (skameyka_para_01.jpg, пожилая пара) принята его словом и используется;
    idx 0 (ploshadka_pustaya_01.jpg) снят — на кадре крупный план синего круглого элемента
    игрового комплекса, пустой площадки в кадре нет.
  · позиция 8 (zastolie_stol_01.jpg): это скорее портрет двух людей, накрытого стола почти
    нет — окно маленькое и короткое, основную нагрузку несёт рисунок v1 (его слово).
  · позиция 12 (pozhiloy_rabota_rul_01.jpg) — без вставки вовсе: машина на улице, водителя
    почти не видно, марка на решётке читается, реплику «поднять возраст выхода» не несёт.
  · позиция 13 (pechat_banknot_01.jpg) — полным кадром (fon), не окном, как цех позиции 6.
  · позиция 14 (ulitsa_lyudi_01.jpg) — MANUAL_CROP (realnoe.py): на витринах читались
    названия магазинов, включая «MANGO»; кроп оставляет мостовую и поток людей.
Позиция 2 (yacheika_pustaya_01.jpg) проверена отдельно: предупреждение сборщика о гравировке
банка «Länderbank» не подтвердилось на полном кадре 6000×4000 — читаются только номера ячеек
и немецкие бумажные бирки, банковского названия нет; MANUAL_CROP в realnoe.py не заведён."""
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


def elder(d, x, y, h=170, a=255, col=(210, 220, 240)):
    """Пожилой человек: фигура с тростью и сединой."""
    human(d, x, y, h, col, a, -0.15)
    line(d, (x + h * 0.18, y - h * 0.45), (x + h * 0.22, y), col + (int(a * 0.9),), max(2, int(h * 0.03)))
    circle(d, x, y - h + h * 0.115, h * 0.125, fill=(235, 240, 250, a))


def table_scene(d, cx, cy, payers, eaters, t, a=255):
    """Стол: слева те, кто скидывается, справа те, кто ест."""
    rr(d, (cx - 520, cy, cx + 520, cy + 60), 18, fill=(60, 86, 142, a))
    rr(d, (cx - 520, cy, cx + 520, cy + 14), 8, fill=(96, 128, 194, a))
    for i in range(payers):
        x = cx - 460 + i * (920.0 / max(1, payers * 2))
        human(d, x, cy + 10, 160, (170, 195, 235), a, 0.1 * math.sin(t * 2 + i))
    for i in range(eaters):
        x = cx + 180 + i * 150
        elder(d, x, cy + 10, 160, a)
    # тарелки на столе
    for i in range(5):
        circle(d, cx - 360 + i * 180, cy + 26, 34, fill=(220, 230, 245, int(a * 0.9)))


def ratio_group(d, cx, cy, n, t, a=255, label="", col=(150, 180, 225)):
    """Работающие в ряд, перед ними — пенсионер, которого они содержат."""
    step = 120
    x0 = cx - (n - 1) * step / 2
    for i in range(n):
        p = ease_out(seg(t, i * 0.2, i * 0.2 + 0.5))
        if p <= 0.02:
            continue
        human(d, x0 + i * step, cy - 40, 180, col, int(a * p), 0.12 * math.sin(t * 2 + i))
    pe = ease_out(seg(t, 0.15, 0.7))
    elder(d, cx, cy + 180, 250, int(a * pe), (240, 206, 130))
    d.text((cx * S, (cy + 230) * S), "ПЕНСИОНЕР", font=font(30, 800), anchor="mm",
           fill=GOLD + (int(a * pe),))
    for i in range(n):
        p = ease_out(seg(t, 0.4 + i * 0.16, 0.9 + i * 0.16))
        if p > 0.1:
            u = ((t * 0.6) + i / max(1, n)) % 1.0
            sx = x0 + i * step
            coin(d, sx + (cx - sx) * u, (cy - 70) + (cy + 60 - (cy - 70)) * u, 22, int(a * 0.9))
    if label:
        rr(d, (cx - 110, cy - 300, cx + 110, cy - 230), 16, fill=(16, 26, 54, a))
        d.text((cx * S, (cy - 265) * S), label, font=font(42, 800, True), anchor="mm", fill=WHITE + (a,))


def bars(d, cx, cy, vals, labels, t, a=255, w=150, gap=90, hmax=340, cols=None):
    n = len(vals)
    total = n * w + (n - 1) * gap
    x = cx - total / 2
    for i, v in enumerate(vals):
        p = ease_out(seg(t, i * 0.24, i * 0.24 + 0.6))
        hh = hmax * v * p
        col = (cols[i] if cols else (90, 140, 220))
        rr(d, (x, cy - hh, x + w, cy), 10, fill=col + (a,))
        if p > 0.5:
            d.text(((x + w / 2) * S, (cy - hh - 36) * S), "%d %%" % round(v * 100), font=font(34, 800, True),
                   anchor="mm", fill=col + (int(a * p),))
            d.text(((x + w / 2) * S, (cy + 40) * S), labels[i], font=fit_font(d, labels[i], w + gap, 28, 800),
                   anchor="mm", fill=WHITE + (int(a * p),))
        x += w + gap


def door(d, cx, cy, w, h, a=255, col=(60, 90, 150), label="", locked=False, icon=None, t=0.0):
    rr(d, (cx - w / 2, cy - h, cx + w / 2, cy), 10, fill=col + (a,), outline=(130, 170, 230, a), width=4)
    circle(d, cx + w * 0.3, cy - h * 0.5, 11, fill=GOLD + (a,))
    iy = cy - h * 0.62
    if icon == "coin":
        for i in range(3):
            coin(d, cx - 40 + i * 40, iy, 26, a)
    elif icon == "clock":
        circle(d, cx, iy, 46, outline=(220, 230, 250, a), width=7)
        line(d, (cx, iy), (cx, iy - 28), (220, 230, 250, a), 6)
        line(d, (cx, iy), (cx + 22, iy + 12), (220, 230, 250, a), 6)
    elif icon == "press":
        rr(d, (cx - 56, iy - 20, cx + 56, iy + 26), 8, fill=(190, 200, 230, a))
        rr(d, (cx - 34, iy + 26, cx + 34, iy + 52), 6, fill=(150, 165, 205, a))
        for i in range(3):
            rr(d, (cx - 44 + i * 34, iy - 46, cx - 18 + i * 34, iy - 24), 4, fill=(206, 188, 142, a))
    if locked:
        rr(d, (cx - 40, cy - h * 0.58, cx + 40, cy - h * 0.38), 8, fill=(190, 160, 70, a))
        circle(d, cx, cy - h * 0.58, 22, outline=(190, 160, 70, a), width=8)
    if label:
        d.text((cx * S, (cy + 44) * S), label, font=fit_font(d, label, w + 80, 32, 800), anchor="mm",
               fill=WHITE + (a,))


# ───────────────────────── сцены ─────────────────────────
# КОМБИ (БРИФ-КОМБИ.md, строка 1; правка координатора 02.01 после просмотра листа
# pensiya-kontakt — «оставь один, второй не ставь» по дублю поз.1/поз.4 решена в пользу
# поз.1): рабочие руки/человек за работой на полный кадр 2 с, три возраста подряд —
# молодой на стройке, средний в офисе, пожилой на ферме. Пожилой — «отличный достойный
# кадр, ставь его заметно» (его слово) — получает больше времени, чем остальные два.
ASSETS01 = [(1, 0), (1, 1), (1, 2)]
DUR01 = [0.55, 0.55, 0.90]


def s01(d, t, D):
    """Сорок лет отдаёшь часть зарплаты."""
    fx = {"tone": (14, 22, 50)}
    TOTAL01 = sum(DUR01)
    if t < TOTAL01:
        acc = 0.0
        for i01, dur01 in enumerate(DUR01):
            if t < acc + dur01 or i01 == len(DUR01) - 1:
                pos01, idx01 = ASSETS01[i01]
                realnoe.fon_polny(d, pos01, idx01, t - acc, dur01)
                break
            acc += dur01
    d.text((960 * S, 160 * S), T["forty_years"], font=font(76, 800), anchor="mm",
           fill=GOLD + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
    d.text((960 * S, 250 * S), T["part_of_salary"], font=font(40, 700), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.25, 0.7))),))
    human(d, 480, 800, 300, WHITE, int(255 * ease_out(seg(t, 0.2, 0.7))), 0.2)
    # монеты улетают от человека
    if t > 0.6:
        for i in range(10):
            u = ((t - 0.6) * 0.4 + i / 10.0) % 1.0
            x = 600 + (1500 - 600) * u
            y = 640 - math.sin(u * math.pi) * 160
            coin(d, x, y, 28, int(235 * min(1.0, (t - 0.6))))
    if t / D > 0.64:
        p = spring(seg(t / D, 0.64, 0.9))
        plate(d, 1480, 760, T["unpleasant"], 640, 130, (54, 22, 36), RED, int(245 * p), 46)
    DUST.draw(d, t, 0.4)
    return fx


def s02(d, t, D):
    """Этих денег нет."""
    fx = {"tone": (26, 20, 46), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 300 * S), T["no_account"], font=fit_font(d, T["no_account"], 1700, int(64 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=RED + (int(255 * clamp(p0)),))
    # пустой счёт
    if t > 0.5:
        p = ease_out(seg(t, 0.5, 1.1))
        rr(d, (620, 420, 1300, 760), 18, fill=(16, 26, 54, int(245 * p)), outline=(90, 120, 180, int(235 * p)), width=4)
        d.text((960 * S, 500 * S), "ТВОЙ ПЕНСИОННЫЙ СЧЁТ", font=font(34, 800), anchor="mm",
               fill=GREY + (int(235 * p),))
        # валюта нейтральная (БРИФ-КОМБИ.md «Валюта»): ₽ допустим только в сцене реплики 14,
        # здесь реплика 2 — знак нейтральный, как и везде по ролику.
        d.text((960 * S, 620 * S), "0 $", font=font(110, 800, True), anchor="mm", fill=RED + (int(255 * p),))
    # КОМБИ (БРИФ-КОМБИ.md, строка 2): пустая банковская ячейка окном ≈30% ширины, 2 с,
    # правый верхний угол — свободен от счёта v1 (x620-1300) и от поздней подписи (y900).
    if 0.7 <= t < 2.5:
        realnoe.okno(d, 2, 0, 1590, 560, 500, 280, t - 0.7, 1.8, scene="s02")
    if t / D > 0.62:
        pp = ease_out(seg(t / D, 0.62, 0.9))
        d.text((960 * S, 900 * S), T["spent"], font=fit_font(d, T["spent"], 1500, 48, 800), anchor="mm",
               fill=WHITE + (int(255 * pp),))
    return fx


def s03(d, t, D):
    """Это не воровство, так устроена система."""
    fx = {"tone": (16, 26, 54)}
    d.text((960 * S, 330 * S), T["not_theft"], font=font(68, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.45))),))
    p = spring(seg(t, 0.5, 1.1))
    d.text((960 * S, 450 * S), T["system"], font=fit_font(d, T["system"], 1600, int(64 * (0.9 + 0.1 * p)), 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p)),))
    if t > 1.0:
        pp = ease_out(seg(t, 1.0, 1.8))
        # шестерёнки системы
        for i, (x, r) in enumerate(((700, 110), (960, 80), (1220, 110))):
            ang = t * (0.8 if i % 2 == 0 else -1.1)
            circle(d, x, 740, r, outline=(110, 150, 215, int(235 * pp)), width=12)
            for j in range(8):
                b = ang + j * math.pi / 4
                line(d, (x + math.cos(b) * r * 0.85, 740 + math.sin(b) * r * 0.85),
                     (x + math.cos(b) * (r + 22), 740 + math.sin(b) * (r + 22)),
                     (110, 150, 215, int(235 * pp)), 10)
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
        badge(d, 960, 640, T["promise_badge"], CYAN, spring(seg(t, 1.4, 2.1)))
    if t > 1.9:
        p = seg(t, 1.9, 2.4)
        rr(d, (560, 800, 1360, 826), 13, fill=(16, 26, 54, int(220 * p)))
        rr(d, (560, 800, 760, 826), 13, fill=CYAN + (int(235 * p),))
        for i, lab in enumerate(("СТОЛ", "ДОЛЯ", "ПОТОЛОК", "ТРИ СПОСОБА")):
            x = 640 + i * 240
            pi = seg(t, 2.2 + i * 0.26, 2.5 + i * 0.26)
            circle(d, x, 813, 9 + 5 * pi * (1 - clamp(seg(t, 2.5 + i * 0.26, 2.9 + i * 0.26))),
                   fill=(GOLD if pi > 0.4 else GREY) + (int(235 * p),))
            d.text((x * S, 868 * S), lab, font=font(24, 700), anchor="mm",
                   fill=(WHITE if pi > 0.5 else GREY) + (int(220 * p),))
    DUST.draw(d, t, 0.5)
    return fx


def s05(d, t, D):
    """Главное заблуждение."""
    fx = {"tone": (18, 24, 52)}
    d.text((960 * S, 180 * S), T["myth_label"], font=font(44, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.4))),))
    for i, ln in enumerate(T["myth"].split("\n")):
        p = ease_out(seg(t, 0.3 + i * 0.4, 0.9 + i * 0.4))
        d.text((960 * S, (380 + i * 90) * S), ln, font=fit_font(d, ln, 1650, 58, 800), anchor="mm",
               fill=WHITE + (int(255 * p),))
    if t / D > 0.6:
        pp = ease_out(seg(t / D, 0.6, 0.9))
        # сейф с крестом
        rr(d, (760, 600, 1160, 900), 16, fill=(44, 64, 110, int(245 * pp)))
        circle(d, 960, 740, 70, outline=(150, 180, 230, int(245 * pp)), width=12)
        circle(d, 960, 740, 18, fill=(150, 180, 230, int(245 * pp)))
        cross(d, 960, 750, 130, RED, seg(t / D, 0.72, 0.96), 14)
    return fx


def s06(d, t, D):
    """Взносы уходят сегодняшним пенсионерам."""
    fx = {"tone": (16, 26, 56), "energy": 1.1}
    d.text((960 * S, 150 * S), T["to_whom"], font=fit_font(d, T["to_whom"], 1700, 50, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    human(d, 420, 820, 280, WHITE, int(255 * ease_out(seg(t, 0.1, 0.6))), 0.15)
    elder(d, 1500, 820, 280, int(255 * ease_out(seg(t, 0.3, 0.8))))
    # КОМБИ (БРИФ-КОМБИ.md, строка 4): вставки нет вовсе (правка координатора 02.01) — оба
    # файла позиции 4 сняты: vyplata_kassa_01.jpg (холодильник Coca-Cola + вывеска «kiosk» +
    # табличка «10 items or less», три бренда сразу), rabota_deystvuyushaya_01.jpg (дубль
    # кадра позиции 1 — тот же человек в наушниках с бумагами, повтор запрещён, оставлен
    # только в позиции 1). Сцена идёт чистым рисунком v1.
    if t > 0.7:
        for i in range(8):
            u = ((t - 0.7) * 0.5 + i / 8.0) % 1.0
            x = 560 + (1360 - 560) * u
            y = 640 - math.sin(u * math.pi) * 150
            coin(d, x, y, 28, 235)
    if t / D > 0.66:
        p = ease_out(seg(t / D, 0.66, 0.92))
        d.text((420 * S, 920 * S), "ТЫ", font=font(36, 800), anchor="mm", fill=WHITE + (int(235 * p),))
        d.text((1500 * S, 920 * S), "ПЕНСИОНЕР СЕГОДНЯ", font=fit_font(d, "ПЕНСИОНЕР СЕГОДНЯ", 460, 34, 800),
               anchor="mm", fill=GOLD + (int(235 * p),))
    return fx


def s07(d, t, D):
    """Солидарная система."""
    fx = {"tone": (18, 28, 58), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 170 * S), T["solidary"], font=font(int(72 * (0.88 + 0.12 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    d.text((960 * S, 260 * S), T["solidary_sub"], font=fit_font(d, T["solidary_sub"], 1500, 34, 700),
           anchor="mm", fill=GREY + (int(235 * ease_out(seg(t, 0.4, 0.9))),))
    table_scene(d, 960, 700, 4, 2, t, int(255 * ease_out(seg(t, 0.3, 0.9))))
    return fx


def s08(d, t, D):
    """Это не сбережение, это обещание."""
    fx = {"tone": (20, 26, 54)}
    d.text((960 * S, 260 * S), T["not_saving"], font=fit_font(d, T["not_saving"], 1700, 58, 800),
           anchor="mm", fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.45))),))
    p = spring(seg(t, 0.5, 1.1))
    d.text((960 * S, 400 * S), T["promise_word"], font=font(int(86 * (0.86 + 0.14 * p)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    # КОМБИ (БРИФ-КОМБИ.md, строка 5): рукопожатие над договором окном ≈28% ширины, 1,5 с,
    # верхний правый угол — правее листа с подписью v1 (x660-1260) и ниже заголовков.
    if 0.3 <= t < 1.8:
        realnoe.okno(d, 5, 0, 1600, 620, 540, 300, t - 0.3, 1.5, scene="s08")
    if t > 1.0:
        pp = ease_out(seg(t, 1.0, 1.7))
        # рукопожатие поколений: лист с подписью
        rr(d, (660, 520, 1260, 850), 14, fill=(226, 232, 244, int(245 * pp)))
        for i in range(5):
            rr(d, (710, 580 + i * 50, 1210 - (120 if i % 2 else 0), 592 + i * 50), 4,
               fill=(120, 136, 170, int(220 * pp)))
        d.text((960 * S, 810 * S), "ОБЕЩАНИЕ", font=font(38, 800), anchor="mm", fill=(26, 38, 70, int(255 * pp)))
    if t / D > 0.72:
        p2 = ease_out(seg(t / D, 0.72, 0.95))
        d.text((960 * S, 960 * S), T["promise_word_sub"], font=fit_font(d, T["promise_word_sub"], 1500, 40, 700),
               anchor="mm", fill=WHITE + (int(255 * p2),))
    return fx


def s09(d, t, D):
    """Арифметика, из-за которой всё ломается."""
    fx = {"tone": (24, 24, 54), "energy": 1.2}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 420 * S), T["arithmetic"], font=fit_font(d, T["arithmetic"], 1750, int(62 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=RED + (int(255 * clamp(p0)),))
    pl = ease_out(seg(t, 0.4, 1.1))
    rr(d, (960 - 520 * pl, 490, 960 + 520 * pl, 498), 4, fill=GOLD + (235,))
    if t > 0.8:
        p = ease_out(seg(t, 0.8, 1.5))
        for i in range(5):
            x = 560 + i * 200
            human(d, x, 800, 150, (150, 180, 225), int(200 * p))
        elder(d, 1560, 800, 170, int(220 * p))
    DUST.draw(d, t, 0.5)
    return fx


def s10(d, t, D):
    """Раньше: четыре-пять работающих."""
    fx = {"tone": (16, 26, 56)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 6): архивное фото завода/смены на полный кадр 2 с,
    # приглушено и тонировано в палитру v1 — плашки и фигуры v1 рисуются поверх как обычно.
    if t < 2.0:
        realnoe.fon(d, 6, 0, t, 2.0, dim=0.45, tone=(20, 60, 120))
    plate(d, 960, 180, T["was"], 420, 110, (20, 44, 80), CYAN, int(255 * ease_out(seg(t, 0.0, 0.4))), 50)
    ratio_group(d, 960, 680, 5, max(0.0, t - 0.3), 255, "5 : 1")
    if t / D > 0.68:
        p = ease_out(seg(t / D, 0.68, 0.94))
        d.text((960 * S, 950 * S), T["per_one"], font=fit_font(d, T["per_one"], 1500, 40, 800), anchor="mm",
               fill=GREY + (int(235 * p),))
    return fx


def s11(d, t, D):
    """Сегодня двое, дальше меньше."""
    fx = {"tone": (24, 22, 50), "energy": 1.1}
    plate(d, 560, 180, T["now"], 380, 110, (44, 36, 12), GOLD, int(255 * ease_out(seg(t, 0.0, 0.4))), 50)
    ratio_group(d, 560, 640, 2, max(0.0, t - 0.2), 255, "2 : 1")
    # КОМБИ (БРИФ-КОМБИ.md, строка 7; правка координатора 02.01): пожилая пара на скамейке
    # (idx 1) окном в зазоре между двумя группами v1 (x740-1260), одним окном на всю
    # длительность вместо двух — idx 0 (ploshadka_pustaya_01.jpg) снят: на кадре крупный
    # план синего круглого элемента (динамик/деталь комплекса), пустой площадки в кадре нет.
    if 0.3 <= t < 3.3:
        realnoe.okno(d, 7, 1, 960, 520, 380, 260, t - 0.3, 3.0, scene="s11")
    if t > 1.2:
        p = ease_out(seg(t, 1.2, 1.9))
        plate(d, 1400, 180, T["will_be"], 380, 110, (54, 22, 36), RED, int(255 * p), 50)
        ratio_group(d, 1400, 640, 1, max(0.0, t - 1.4), int(255 * p), "1,5 : 1")
    if t / D > 0.76:
        pp = ease_out(seg(t / D, 0.76, 0.96))
        d.text((960 * S, 960 * S), "ДЕТЕЙ МЕНЬШЕ, ЖИВУТ ДОЛЬШЕ", font=font(42, 800), anchor="mm",
               fill=WHITE + (int(255 * pp),))
    return fx


def s12(d, t, D):
    """Застолье: было впятером, стало вдвоём."""
    fx = {"tone": (18, 26, 54)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 8; правка координатора 02.01 — «это скорее портрет двух
    # людей, накрытого стола в кадре почти нет»): окно небольшое и короткое, основную
    # нагрузку несёт рисунок v1 — верхняя полоса между заголовком (y170) и фигурами
    # table_scene() (верх ~y550).
    if 0.3 <= t < 1.6:
        realnoe.okno(d, 8, 0, 960, 330, 380, 220, t - 0.3, 1.3, scene="s12")
    if t < D * 0.5:
        d.text((960 * S, 170 * S), T["table"], font=fit_font(d, T["table"], 1500, 52, 800), anchor="mm",
               fill=CYAN + (int(255 * ease_out(seg(t, 0.0, 0.4))),))
        table_scene(d, 960, 700, 5, 1, t, int(255 * ease_out(seg(t, 0.2, 0.7))))
    else:
        k = seg(t, D * 0.5, D * 0.62)
        d.text((960 * S, 170 * S), T["table2"], font=fit_font(d, T["table2"], 1500, 52, 800), anchor="mm",
               fill=RED + (int(255 * k),))
        table_scene(d, 960, 700, 2, 1, t, int(255 * k))
    if t / D > 0.78:
        p = spring(seg(t / D, 0.78, 0.96))
        plate(d, 960, 960, T["same_table"], 600, 120, (54, 22, 36), GOLD, int(245 * p), 48)
    return fx


def s13(d, t, D):
    """Вот почему пенсия не растёт."""
    fx = {"tone": (22, 24, 52), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 380 * S), T["why_no_growth"], font=fit_font(d, T["why_no_growth"], 1700, int(66 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    p = spring(seg(t, 0.7, 1.4))
    d.text((960 * S, 500 * S), T["nothing_to_grow"], font=fit_font(d, T["nothing_to_grow"], 1600, 56, 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p)),))
    if t > 1.2:
        pp = ease_out(seg(t, 1.2, 2.0))
        # пустая кастрюля
        rr(d, (780, 660, 1140, 880), 24, fill=(60, 86, 142, int(245 * pp)))
        rr(d, (740, 700, 780, 740), 8, fill=(60, 86, 142, int(245 * pp)))
        rr(d, (1140, 700, 1180, 740), 8, fill=(60, 86, 142, int(245 * pp)))
        d.text((960 * S, 790 * S), "ПУСТО", font=font(44, 800), anchor="mm", fill=GREY + (int(235 * pp),))
    return fx


def s14(d, t, D):
    """Мерить в долях, а не в рублях."""
    fx = {"tone": (16, 26, 56)}
    d.text((960 * S, 220 * S), T["measure"], font=fit_font(d, T["measure"], 1650, 54, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.42))),))
    p = spring(seg(t, 0.5, 1.2))
    d.text((960 * S, 330 * S), T["measure2"], font=fit_font(d, T["measure2"], 1700, 54, 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    # КОМБИ (БРИФ-КОМБИ.md, строка 9): только калькулятор (ведомости в кадре нет — материал
    # собран именно так), окно небольшое по его указанию, правый край — за баром (bars()
    # заканчивается на x≈1250).
    if 0.3 <= t < 2.3:
        realnoe.okno(d, 9, 0, 1620, 820, 420, 240, t - 0.3, 2.0, scene="s14")
    if t > 1.0:
        pp = ease_out(seg(t, 1.0, 1.8))
        bars(d, 960, 820, (1.0, 0.33), (T["got100"], T["get40"]), seg(t, 1.0, 2.2), int(245 * pp),
             180, 220, 340, [(90, 160, 230), (230, 170, 60)])
    return fx


def s15(d, t, D):
    """Сорок процентов — достойно."""
    fx = {"tone": (18, 28, 58), "energy": 1.1}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 300 * S), T["decent"], font=fit_font(d, T["decent"], 1700, int(60 * (0.9 + 0.1 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    # шкала с отметкой 40 %
    if t > 0.5:
        p = ease_out(seg(t, 0.5, 1.4))
        x0, x1, y = 360, 1560, 620
        rr(d, (x0, y - 26, x1, y + 26), 26, fill=(16, 26, 54, int(240 * p)))
        rr(d, (x0, y - 26, x0 + (x1 - x0) * 0.4 * p, y + 26), 26, fill=GOLD + (int(245 * p),))
        xm = x0 + (x1 - x0) * 0.4
        line(d, (xm, y - 80), (xm, y + 80), WHITE + (int(235 * p),), 5)
        d.text((xm * S, (y - 120) * S), "40 %", font=font(52, 800, True), anchor="mm", fill=GOLD + (int(255 * p),))
        d.text((x0 * S, (y + 90) * S), "0", font=font(30, 700, True), anchor="lm", fill=GREY + (int(220 * p),))
        d.text((x1 * S, (y + 90) * S), "100 % ЗАРПЛАТЫ", font=font(30, 700, True), anchor="rm",
               fill=GREY + (int(220 * p),))
    if t / D > 0.72:
        pp = ease_out(seg(t / D, 0.72, 0.95))
        d.text((960 * S, 860 * S), "ТАК СЧИТАЮТ ВО ВСЁМ МИРЕ", font=font(40, 800), anchor="mm",
               fill=GREY + (int(235 * pp),))
    return fx


def s16(d, t, D):
    """Чем выше зарплата, тем меньше доля."""
    fx = {"tone": (24, 24, 52), "energy": 1.1}
    d.text((960 * S, 150 * S), T["higher_less"], font=fit_font(d, T["higher_less"], 1750, 46, 800),
           anchor="mm", fill=RED + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    bars(d, 960, 820, (0.6, 0.45, 0.3, 0.18), ("30 ТЫС", "60 ТЫС", "120 ТЫС", "300 ТЫС"),
         seg(t, 0.3, 2.0), 255, 150, 90, 400,
         [(90, 200, 160), (140, 190, 140), (200, 170, 90), (220, 80, 100)])
    if t / D > 0.76:
        p = ease_out(seg(t / D, 0.76, 0.96))
        d.text((960 * S, 950 * S), "ДОЛЯ ЗАРПЛАТЫ, КОТОРУЮ ЗАМЕНИТ ПЕНСИЯ", font=font(36, 700), anchor="mm",
               fill=GREY + (int(235 * p),))
    return fx


def s17(d, t, D):
    """Потолок взносов."""
    fx = {"tone": (20, 26, 54)}
    p0 = spring(seg(t, 0.0, 0.55))
    d.text((960 * S, 170 * S), T["ceiling"], font=font(int(70 * (0.88 + 0.12 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    # столб зарплаты упирается в потолок
    if t > 0.4:
        p = ease_out(seg(t, 0.4, 1.6))
        y0 = 880
        hh = 520 * p
        rr(d, (820, y0 - hh, 1100, y0), 14, fill=(90, 160, 230, 245))
        line(d, (620, 420), (1300, 420), GOLD + (245,), 10)
        d.text((1420 * S, 420 * S), T["ceiling"], font=font(36, 800), anchor="mm", fill=GOLD + (235,))
        if hh > 460:
            over = hh - 460
            rr(d, (820, y0 - hh, 1100, y0 - 460), 14, fill=(80, 100, 140, 180))
            d.text((960 * S, (y0 - hh - 40) * S), "НЕ УЧИТЫВАЕТСЯ", font=font(34, 800), anchor="mm",
                   fill=GREY + (235,))
    if t / D > 0.7:
        pp = ease_out(seg(t / D, 0.7, 0.95))
        d.text((960 * S, 960 * S), T["ceiling_sub"], font=fit_font(d, T["ceiling_sub"], 1500, 38, 700),
               anchor="mm", fill=WHITE + (int(255 * pp),))
    return fx


def s18(d, t, D):
    """Система выравнивает вниз."""
    fx = {"tone": (22, 22, 48), "energy": 1.15}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 300 * S), T["levels_down"], font=fit_font(d, T["levels_down"], 1750, int(62 * (0.88 + 0.12 * p0)), 800),
           anchor="mm", fill=WHITE + (int(255 * clamp(p0)),))
    # все столбики сходятся к одной низкой высоте
    if t > 0.5:
        p = ease_out(seg(t, 0.5, 2.0))
        start = (0.95, 0.72, 0.5, 0.3)
        for i, v0 in enumerate(start):
            v = v0 + (0.26 - v0) * p
            x = 520 + i * 300
            rr(d, (x - 90, 880 - 420 * v, x + 90, 880), 12, fill=(90 + i * 30, 150, 220, 245))
        line(d, (420, 880 - 420 * 0.26), (1620, 880 - 420 * 0.26), GOLD + (int(235 * p),), 5)
    if t / D > 0.76:
        pp = ease_out(seg(t / D, 0.76, 0.96))
        d.text((960 * S, 960 * S), "БОГАТЫМ НЕ ПОЛОЖАТ МНОГО, БЕДНЫМ НЕ ХВАТИТ",
               font=fit_font(d, "БОГАТЫМ НЕ ПОЛОЖАТ МНОГО, БЕДНЫМ НЕ ХВАТИТ", 1600, 42, 800),
               anchor="mm", fill=GREY + (int(235 * pp),))
    return fx


def s19(d, t, D):
    """Три способа."""
    fx = {"tone": (18, 28, 58), "energy": 1.2}
    p0 = spring(seg(t, 0.0, 0.6))
    d.text((960 * S, 200 * S), T["three_ways"], font=font(int(74 * (0.88 + 0.12 * p0)), 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p0)),))
    for i, k in enumerate(("way1", "way2", "way3")):
        p = spring(seg(t, 0.5 + i * 0.4, 1.2 + i * 0.4))
        if p <= 0.01:
            continue
        x = 480 + i * 480
        door(d, x, 840 - 40 * (1 - p), 300, 450, int(245 * p), (56, 84, 142), T[k],
             False, ("coin", "clock", "press")[i], t)
    if t / D > 0.8:
        pp = ease_out(seg(t / D, 0.8, 0.98))
        d.text((960 * S, 980 * S), "И КАЖДЫЙ УПИРАЕТСЯ", font=font(42, 800), anchor="mm",
               fill=RED + (int(255 * pp),))
    return fx


def s20(d, t, D):
    """Поднять взносы."""
    fx = {"tone": (20, 26, 54)}
    plate(d, 960, 190, T["way1"], 800, 130, (20, 44, 80), CYAN, int(255 * ease_out(seg(t, 0.0, 0.45))), 52)
    # КОМБИ (БРИФ-КОМБИ.md, строка 11): конвейер окном в верхнем правом углу — правее
    # заголовка-плашки (x560-1360) и выше силуэта работника (human() верх ≈y480).
    if 0.3 <= t < 2.3:
        realnoe.okno(d, 11, 0, 1650, 350, 500, 350, t - 0.3, 2.0, scene="s20")
    if t > 0.5:
        p = ease_out(seg(t, 0.5, 1.2))
        factory(d, 600, 760, 320, (54, 78, 128), int(245 * p))
        human(d, 1340, 760, 280, WHITE, int(245 * p), 0.1)
        arrow(d, (800, 600), (1180, 600), GOLD, 7, 24, ease_out(seg(t, 0.9, 1.5)))
        d.text((990 * S, 550 * S), "ВЗНОС", font=font(34, 800), anchor="mm", fill=GOLD + (int(235 * p),))
    if t / D > 0.62:
        pp = spring(seg(t / D, 0.62, 0.9))
        plate(d, 960, 930, T["way1_sub"], 1400, 120, (54, 22, 36), RED, int(245 * pp), 42)
    return fx


def s21(d, t, D):
    """Поднять возраст."""
    fx = {"tone": (22, 24, 50)}
    plate(d, 960, 190, T["way2"], 800, 130, (44, 36, 12), GOLD, int(255 * ease_out(seg(t, 0.0, 0.45))), 52)
    # шкала лет с отодвигающейся отметкой
    if t > 0.4:
        p = ease_out(seg(t, 0.4, 1.6))
        x0, x1, y = 420, 1500, 620
        rr(d, (x0, y - 20, x1, y + 20), 20, fill=(16, 26, 54, 240))
        xm = x0 + (x1 - x0) * (0.45 + 0.3 * p)
        rr(d, (x0, y - 20, xm, y + 20), 20, fill=(90, 140, 220, 245))
        circle(d, xm, y, 34, fill=GOLD + (245,))
        d.text((xm * S, (y - 90) * S), "ПЕНСИЯ", font=font(36, 800), anchor="mm", fill=GOLD + (245,))
        elder(d, 1620, 720, 230, int(245 * p))
    if t / D > 0.6:
        pp = spring(seg(t / D, 0.6, 0.9))
        plate(d, 960, 900, T["way2_sub"], 1300, 120, (54, 22, 36), RED, int(245 * pp), 42)
    return fx


def s22(d, t, D):
    """Напечатать деньги."""
    fx = {"tone": (28, 22, 48), "energy": 1.2}
    plate(d, 960, 190, T["way3"], 800, 130, (54, 22, 36), RED, int(255 * ease_out(seg(t, 0.0, 0.45))), 52)
    # КОМБИ (БРИФ-КОМБИ.md, строка 13; правка координатора 02.01 — «архивная печать банкнот —
    # полным кадром», как и цех s10): полный кадр 2 с в начале сцены, приглушено и тонировано,
    # график и плашка v1 рисуются поверх как обычно.
    if t < 2.0:
        realnoe.fon(d, 13, 0, t, 2.0, dim=0.45, tone=(20, 60, 120))
    # пенсия растёт, цены обгоняют
    p = seg(t, 0.4, D * 0.85)
    x0, y0, w, h = 420, 860, 1100, 420
    prev = None
    for i in range(41):
        u = i / 40.0
        if u > p:
            break
        x = x0 + w * u
        y = y0 - h * u * 0.5
        if prev:
            line(d, prev, (x, y), MINT + (245,), 6)
        prev = (x, y)
    prev = None
    for i in range(41):
        u = i / 40.0
        if u > p:
            break
        x = x0 + w * u
        y = y0 - h * (u ** 0.85) * 0.85
        if prev:
            line(d, prev, (x, y), RED + (245,), 6)
        prev = (x, y)
    if p > 0.5:
        d.text((1580 * S, 560 * S), "ЦЕНЫ", font=font(38, 800), anchor="mm", fill=RED + (235,))
        d.text((1580 * S, 700 * S), "ПЕНСИЯ", font=font(38, 800), anchor="mm", fill=MINT + (235,))
    if t / D > 0.72:
        pp = spring(seg(t / D, 0.72, 0.95))
        plate(d, 960, 980, T["way3_sub"], 1200, 110, (16, 26, 54), GOLD, int(245 * pp), 42)
    return fx


def s23(d, t, D):
    """Вопрос не в доброте чиновника."""
    fx = {"tone": (18, 26, 56)}
    # КОМБИ (БРИФ-КОМБИ.md, строка 14): городская улица окном ≈38% ширины, 2,5 с, в самой
    # верхней полосе кадра — заголовки v1 начинаются только с y≈265.
    if 0.2 <= t < 2.7:
        realnoe.okno(d, 14, 0, 960, 120, 730, 200, t - 0.2, 2.5, scene="s23")
    d.text((960 * S, 300 * S), T["not_kindness"], font=fit_font(d, T["not_kindness"], 1700, 56, 800),
           anchor="mm", fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.45))),))
    p = spring(seg(t, 0.6, 1.3))
    d.text((960 * S, 430 * S), T["question_is"], font=fit_font(d, T["question_is"], 1750, 52, 800),
           anchor="mm", fill=GOLD + (int(255 * clamp(p)),))
    if t > 1.2:
        pp = ease_out(seg(t, 1.2, 2.0))
        ratio_group(d, 960, 780, 2, max(0.0, t - 1.2), int(245 * pp), "2 : 1")
    return fx


def s24(d, t, D):
    """Что делать лично тебе."""
    fx = {"tone": (16, 26, 56)}
    d.text((960 * S, 190 * S), T["what_to_do"], font=font(60, 800), anchor="mm",
           fill=WHITE + (int(255 * ease_out(seg(t, 0.0, 0.42))),))
    p = spring(seg(t, 0.4, 1.1))
    plate(d, 960, 420, T["less_half"], 1500, 160, (44, 36, 12), GOLD, int(245 * p), 48)
    if t > 1.0:
        pp = ease_out(seg(t, 1.0, 1.8))
        # половина корзины закрыта
        cx, cy = 960, 760
        for i in range(8):
            x = cx - 340 + i * 96
            col = (90, 160, 230) if i < 4 else (70, 84, 120)
            rr(d, (x - 36, cy - 70, x + 36, cy + 70), 10, fill=col + (int(245 * pp),))
        d.text((cx * S, (cy + 150) * S), "ПЕНСИЯ ЗАКРОЕТ ЛЕВУЮ ПОЛОВИНУ", font=font(38, 800), anchor="mm",
               fill=GREY + (int(235 * pp),))
    return fx


def s25(d, t, D):
    """Финал: договор между поколениями."""
    fx = {"tone": (20, 30, 62), "energy": 1.2}
    # КОМБИ (БРИФ-КОМБИ.md, строка 15 — самый важный кадр ролика): дед с внуком приглушённым
    # фоном 45% на протяжении всей сцены, мягкий вход 0,4 с (внутри fon()) — плашки и фигуры
    # v1 поверх как обычно.
    realnoe.fon(d, 15, 0, t, D, dim=0.45, tone=(20, 60, 120))
    d.text((960 * S, 240 * S), T["final1"], font=fit_font(d, T["final1"], 1750, 56, 800), anchor="mm",
           fill=GREY + (int(235 * ease_out(seg(t, 0.0, 0.45))),))
    p = spring(seg(t, 0.6, 1.3))
    d.text((960 * S, 370 * S), T["final2"], font=fit_font(d, T["final2"], 1750, 64, 800), anchor="mm",
           fill=GOLD + (int(255 * clamp(p)),))
    if t > 1.2:
        pp = ease_out(seg(t, 1.2, 2.0))
        human(d, 560, 880, 300, WHITE, int(245 * pp), 0.2)
        elder(d, 1360, 880, 300, int(245 * pp))
        for i in range(6):
            u = ((t - 1.2) * 0.4 + i / 6.0) % 1.0
            x = 700 + (1220 - 700) * u
            coin(d, x, 700 - math.sin(u * math.pi) * 110, 26, int(220 * pp))
        d.text((960 * S, 1010 * S), "ОДНО ПОКОЛЕНИЕ ПЛАТИТ ЗА ДРУГОЕ", font=font(40, 800), anchor="mm",
               fill=WHITE + (int(235 * pp),))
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
        human(d, 480, 880, 220, WHITE, int(220 * pz), 0.15)
        elder(d, 1440, 880, 220, int(220 * pz))
        for i in range(4):
            coin(d, 820 + i * 90, 820, 34, int(220 * pz))
    DUST.draw(d, t, 0.6)
    return fx


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18,
          s19, s20, s21, s22, s23, s24, s25, s26]


def intro(d, t, D):
    fx = {"tone": (12, 18, 40), "energy": 1.3}
    p = spring(seg(t, 0.02, 0.5))
    for i, ln in enumerate(T["intro_title"].split("\n")):
        f = fit_font(d, ln, 1700, int((66 if i else 62) * (0.8 + 0.2 * p)), 800)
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
