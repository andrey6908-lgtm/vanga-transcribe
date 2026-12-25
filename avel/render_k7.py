#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К7: НИКОЛАЙ I И КОНЕЦ МОНАХА (n64-n72, 683,1-797,5 с)."""
from plan import *
init(7)
PS = dict(vzoom=0.15, cx=0.45, cy=0.45)   # Lo__m6fiR0Q/dwikWrmdDPg — «photosuzdal.ru» справа внизу (его слово 25.12)
IC = dict(vzoom=0.18, cy=0.42)            # ic65gUigP8Q — лого слева внизу и текст справа внизу (его слово 25.12)

W64t = repl(64, [2.0, None, None, None])
SPEC = [T(W64t[0], "НИКОЛАЙ", "1826-1831", bg_v("Lo__m6fiR0Q", 22, **PS), px=92),
        V(W64t[1], "Uw5PmBD-y6I", 110, None, None, move="in", zoom=0.08),
        V(W64t[2], "mnCp2oLQG10", 158, "четвёртый государь", None, zoom=0.1),
        V(W64t[3], "S6YSSk2_bmA", 60, None, None, move="out", zoom=0.08)]
LAST_KIND[0] = "vid"
SPEC += seq(65, [  # (23,5)
    ("portrait", lambda w: P(w, "V32.jpg", "Денис Давыдов", "Доу, Эрмитаж", zoom=0.1), 3.0),
    ("doc", lambda w: D(w, "d08.png", "Давыдов, Записки · Лондон-Брюссель, 1863", "предание · напечатано 1863", bg_v("Uw5PmBD-y6I", 120),
                         box=box_px((0.04, 0.80, 0.95, 0.86), (1218, 2000))), 3.5),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 215, "реконструкция", None, move="in", zoom=0.1), 3.0),
    ("portrait", lambda w: P(w, "V29.jpg", "змей здесь — Николай", None, zoom=0.26), 3.0),
    ("number", lambda w: N(w, "29", "лет царствовал", bg_v("S6YSSk2_bmA", 62)), 2.5),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 64, None, None, move="in", zoom=0.1), 2.0),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 6, "рукописи Давыдова мы не видели", None, move="in", zoom=0.14), 3.0),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 25, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(66, [  # (11,2)
    ("vid", lambda w: V(w, "MKZVfi68YeE", 8, "Суздаль · 27 августа 1826", "указ · «Русская старина», 1875", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "Lo__m6fiR0Q", 25, None, None, move="in", zoom=0.1, **PS), None),
    ("foto", lambda w: F(w, "V08.jpg", "Спасо-Евфимиев монастырь", "фото 1912", move="right", zoom=0.1), None),
    ("vid", lambda w: V(w, "Lo__m6fiR0Q", 205, None, None, move="in", zoom=0.1, **PS), None),
    ("word", lambda w: W(w, "ДЛЯ СМИРЕНИЯ", bg_v("Lo__m6fiR0Q", 1005, **PS), px=110), 2.4),
])
SPEC += seq(67, [  # (6,4) — четыре тюрьмы другими кадрами, по 1,6 с
    ("vid", lambda w: V(w, "ic65gUigP8Q", 10, None, None, move="in", zoom=0.1, **IC), 1.6),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 32, None, None, move="in", zoom=0.1), 1.6),
    ("vid", lambda w: V(w, "quT52fvd_Xo", 15, None, None, move="in", zoom=0.1), 1.6),
    ("vid", lambda w: V(w, "_cJO3cd307k", 25, None, None, move="out", zoom=0.1), 1.6),
])
SPEC += seq(68, [  # (9,6)
    ("vid", lambda w: V(w, "_cJO3cd307k", 30, "Суздаль · 29 ноября 1831", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "_cJO3cd307k", 210, None, None, move="in", zoom=0.1), None),
    ("doc", lambda w: D(w, "d03.png", "монастырская ведомость", "документ · «Былое», 1907", bg_v("_cJO3cd307k", 215),
                         box=box_px((0.0, 0.178, 1.0, 0.357), (600, 869))), 3.5),
])
SPEC += seq(69, [  # (11,9)
    ("vid", lambda w: V(w, "1SpgwugpSGU", 143.5, "лица нет", None, move="in", zoom=0.08), 3.0),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 144.3, None, None, move="in", zoom=0.1), 3.0),
    ("doc", lambda w: D(w, "d06.png", "М. Толстой, 1893", "видел его в детстве", bg_v("1SpgwugpSGU", 145.5),
                         box=box_px((0.05, 0.560, 0.95, 0.600), (1275, 2000))), 3.0),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 34, None, None, move="out", zoom=0.14), 2.9),
])
SPEC += seq(70, [  # (7,2)
    ("number", lambda w: N(w, "83", "отмерил себе лет", bg_v("MKZVfi68YeE", 20), bottom="и четыре месяца"), 1.5),
    ("vid", lambda w: V(w, "Lo__m6fiR0Q", 1010, None, None, move="in", zoom=0.1, **PS), 2.2),
    ("number", lambda w: N(w, "74", "прожил", bg_v("zzI4Z-E2J0U", 110)), 2.5),
])
SPEC += seq(71, [  # (22,3)
    ("doc", lambda w: D(w, "d04.png", "Брокгауз и Ефрон", "словарь · год смерти 1841", bg_v("zzI4Z-E2J0U", 605),
                         box=box_px((0.50, 0.769, 0.94, 0.789), (960, 1521))), 3.5),
    ("vid", lambda w: V(w, "zzI4Z-E2J0U", 610, "иконостас", None, move="in", zoom=0.08), 3.0),
    ("number", lambda w: N(w, "1757", "родился", bg_v("_cJO3cd307k", 35)), 2.5),
    ("vid", lambda w: V(w, "Lo__m6fiR0Q", 30, None, None, move="in", zoom=0.1, **PS), 3.0),
    ("number", lambda w: N(w, "1841", "выйдет", bg_v("_cJO3cd307k", 225), bottom="наша догадка, не больше"), 1.8),
    ("vid", lambda w: V(w, "zzI4Z-E2J0U", 120, "Суздаль сверху", None, move="in", zoom=0.08), 3.0),
    ("doc", lambda w: D(w, "d03.png", "ведомость", "ведомость говорит другое", bg_v("_cJO3cd307k", 40)), 2.5),
    ("vid", lambda w: V(w, "Lo__m6fiR0Q", 1015, None, None, move="out", zoom=0.1, **PS), None),
])
SPEC += seq(72, [  # (8,0)
    ("vid", lambda w: V(w, "MKZVfi68YeE", 25, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "WAtzYXPNCHY", 10, "Гатчина", "снова ларец", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 36, None, None, move="out", zoom=0.14), None),
])

if __name__ == "__main__":
    run(7, SPEC, music="tense.mp3")
