#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К3: ЕКАТЕРИНА (n18-n28, 181,2-311,2 с)."""
from plan import *
init(3)

W18 = repl(18, [2.0, None, None])
SPEC = [T(W18[0], "ЕКАТЕРИНА", "Тайная экспедиция · 1796", bg_v("S6YSSk2_bmA", 5), px=92),
        V(W18[1], "S6YSSk2_bmA", 10, None, None, move="in", zoom=0.08),
        V(W18[2], "SD2jRHN1FEQ", 30, None, None, move="in", zoom=0.14)]
LAST_KIND[0] = "vid"
SPEC += seq(19, [  # (15,2)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 30, "Петербург · 5 марта 1796", "документ · РГАДА ф. 7, оп. 2, д. 2881", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 485, "Секретный дом Алексеевского равелина", "съёмка наших дней", move="in", zoom=0.1), None),
    ("foto", lambda w: F(w, "V05.jpg", "Екатерина II", "Эриксен, 1778", move="right", zoom=0.1), None),
    ("vid", lambda w: V(w, "56N0iFYMhZM", 18, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 605, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(20, [  # (13,5)
    ("doc", lambda w: D(w, "d02.png", "«Русский архив», 1878", "документ · протокол допроса, печ. 356", bg_v("dd2nyHI5EuU", 620),
                         box=box_px((0.06, 0.640, 0.95, 0.660), (1309, 2000))), 5.0),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 40, None, None, move="in", zoom=0.12), 2.0),
    ("doc", lambda w: D(w, "d17.png", "опись РГАДА", "дело 2881", bg_v("S6YSSk2_bmA", 40),
                         box=box_px((0.0, 0.648, 1.0, 0.722), (1999, 1413))), 2.0),
    ("portrait", lambda w: P(w, "V02.jpg", "сын на мать восстанет", "тот же протокол", zoom=0.1, bw_=True), 2.5),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 150, None, None, move="out", zoom=0.08), 2.0),
])
SPEC += seq(21, [  # (16,0)
    ("vid", lambda w: V(w, "56N0iFYMhZM", 22, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 520, None, None, move="in", zoom=0.1), None),
    ("word", lambda w: W(w, "ЕСТЬ ЛИ БОГ?", bg_v("1SpgwugpSGU", 340), px=130), 2.5),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 44, None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 346, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(22, [  # (10,1)
    ("vid", lambda w: V(w, "pXTzcInZngs", 331, "«предать смертной казни и тело моё сжечь»", "тот же протокол", move="in", zoom=0.16), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 347.5, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 755, None, None, move="out", zoom=0.08, dark=0.3), None),
])
W23 = repl(23, [1.6, 0.9, None])
SPEC += [
    P(W23[0], "V30.jpg", "Александр Самойлов, генерал-прокурор", "предание · «Русская старина», 1875", zoom=0.22),
    V(W23[1], "dd2nyHI5EuU", 500, None, None, move="in", zoom=0.08, dark=0.5),
    P(W23[2], "V30.jpg", "Александр Самойлов", "смотрит в упор", zoom=0.3),
]
LAST_KIND[0] = "portrait"
SPEC += seq(24, [  # (11,5)
    ("vid", lambda w: V(w, "-Ah0radb2HM", 2, "Шлиссельбург · 17 марта 1796", "приговор · «Русский архив», 1878", move="in", zoom=0.08), None),
    ("map", lambda w: M(w, points=[("Петербург", "r"), ("Шлиссельбург", "t")], glow=["Шлиссельбург"], date="1796", label="карта условная", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "KciFkS48_fM", 85, None, None, move="in", zoom=0.1), None),
    ("number", lambda w: N(w, "22", "казарма №", bg_v("KciFkS48_fM", 10)), 2.0),
    ("vid", lambda w: V(w, "-Ah0radb2HM", 35, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(25, [  # (13,1)
    ("number", lambda w: N(w, "40", "обещано лет", bg_v("S6YSSk2_bmA", 40)), 2.0),
    ("vid", lambda w: V(w, "a8Ir8HHASXo", 15, None, None, move="in", zoom=0.1), 2.5),
    ("number", lambda w: N(w, "34", "правила лет", bg_v("-Ah0radb2HM", 65)), 2.0),
    ("foto", lambda w: F(w, "V04.jpg", "Екатерина II", "Боровиковский, посмертный портрет", move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "-Ah0radb2HM", 95, "«вся земля Турецкая» — тоже мимо", None, move="out", zoom=0.08), None),
])
# n26 (20,2) — порядок задан руками (не seq()): foto должен остаться МЕЖДУ двумя doc, а не уйти в
# конец реплики (иначе на стыке с n27 — ещё одно фото, два foto подряд; vid-vid теперь не проблема)
W26 = repl(26, [4.5, 3.0, 3.0, 3.0, 3.0, 3.7])
SPEC += [
    D(W26[0], "d05.png", "«Житие» · «Русская старина», 1875", "поздний рассказ", bg_v("dd2nyHI5EuU", 640),
      box=box_px((0.04, 0.2425, 0.97, 0.2600), (1274, 2000))),
    F(W26[1], "V05.jpg", "Екатерина II", "Эриксен, 1778", move="out", zoom=0.1),
    D(W26[2], "d07t.png", "Энгельгардт, Записки", "мемуары · 1860, титульный лист", bg_v("dd2nyHI5EuU", 160)),
    V(W26[3], "SD2jRHN1FEQ", 16, None, None, move="in", zoom=0.12),
    V(W26[4], "KciFkS48_fM", 20, "архивный кадр", None, move="in", zoom=0.1, bw_=True),
    V(W26[5], "S6YSSk2_bmA", 45, None, None, move="out", zoom=0.08),
]
LAST_KIND[0] = "vid"
SPEC += seq(27, [  # (9,0)
    ("foto", lambda w: F(w, "V04.jpg", "ноябрь 1796", "смерть Екатерины", move="in", zoom=0.1, bw_=True, dark=0.3), None),
    ("foto", lambda w: F(w, "V19.jpg", "Зимний дворец", "фото 1890-1900", move="right", zoom=0.1), None),
    ("portrait", lambda w: P(w, "V03.jpg", "на престоле — сын", None, zoom=0.1), None),
])
SPEC += seq(28, [  # (3,5)
    ("vid", lambda w: V(w, "a8Ir8HHASXo", 30, "Шлиссельбург · 12 декабря 1796", "повеление Павла · «Русский архив», 1878", move="in", zoom=0.08), None),
])

if __name__ == "__main__":
    run(3, SPEC, music="eyes.mp3")
