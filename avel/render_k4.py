#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К4: ПАВЕЛ (n29-n38, 311,2-433,8 с). n30: первый план по правке режиссёра 24.12 — vMKAyxsQkdA
(реконструкция развода караула, чистый материал без детей, в каталоге отдельной строки нет — код видео напрямую)."""
from plan import *
init(4)

W29t = repl(29, [2.0, None, None])
SPEC = [T(W29t[0], "ПАВЕЛ", "декабрь 1796", bg_v("Uw5PmBD-y6I", 70), px=92),
        V(W29t[1], "Uw5PmBD-y6I", 60, None, None, move="in", zoom=0.08),
        V(W29t[2], "Uw5PmBD-y6I", 25, None, None, move="out", zoom=0.08)]
LAST_KIND[0] = "vid"
SPEC += seq(30, [  # (11,1) — правка режиссёра 24.12: первый план vMKAyxsQkdA
    ("vid", lambda w: V(w, "vMKAyxsQkdA", 150, "Гатчина · 12 декабря 1796", "реконструкция развода караула · «Русский архив», 1878", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 30, None, None, move="in", zoom=0.1), None),
    ("word", lambda w: W(w, "14 ДЕКАБРЯ", bg_v("Uw5PmBD-y6I", 100), px=120), 2.5),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 30, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(31, [  # (19,9)
    ("foto", lambda w: F(w, "V12.jpg", "Михайловский замок", "план 1800-1801", move="in", zoom=0.1), None),
    ("foto", lambda w: F(w, "V13.jpg", "Михайловский замок", "акварель, начало XIX века", move="left", zoom=0.1), None),
    ("doc", lambda w: D(w, "d05t.png", "«Житие»", "«Русская старина», 1875, титульный лист", bg_v("S6YSSk2_bmA", 44)), 3.0),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 46, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 24, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 60.3, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(32, [  # (10,2)
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 8, "Валаам · 1800", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 65, None, None, move="in", zoom=0.1), None),
    ("doc", lambda w: D(w, "d11a.png", "«зело престрашная книга»", "схемы · «Русская старина», 1875", bg_v("_9bs_VmPhhY", 95),
                         box=box_px((0.10, 0.20, 0.90, 0.24), (1274, 2000))), 3.0),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 37, None, None, move="out", zoom=0.14), None),
])
SPEC += seq(33, [  # (11,3)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 20, "Петербург · 26 мая 1800", "«Русский архив», 1878", move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "V20.jpg", "Секретный дом Алексеевского равелина", "фото 1890-х", move="right", zoom=0.1), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 22, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 24, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(34, [  # (7,4) — его слово 25.12: трапезная/ложки запрещены, @140 + A_m6Fmz3VEI@305 (иконостас)
    ("vid", lambda w: V(w, "1SpgwugpSGU", 140, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "A_m6Fmz3VEI", 305, "монастырь", "наши дни", move="out", zoom=0.08), None),
])
SPEC += seq(35, [  # (11,7)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 48, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 61.5, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 54, "Петропавловский собор", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 46, None, None, move="out", zoom=0.14), None),
])
SPEC += seq(36, [  # (17,8)
    ("portrait", lambda w: P(w, "V31.jpg", "Алексей Ермолов", "Доу, Эрмитаж", zoom=0.1), None),
    ("doc", lambda w: D(w, "d09.png", "Чтения ОИДР, 1863", "рассказ Ермолова · напечатан через 60 лет", bg_v("S6YSSk2_bmA", 56),
                         box=box_px((0.04, 0.13, 0.97, 0.15), (1331, 2000))), 4.0),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 14, "реконструкция · Бородино, 2023", None, move="in", zoom=0.1), None),
    ("number", lambda w: N(w, "60", "лет спустя", bg_v("ATsAJqoam3Y", 22)), 2.5),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 16, None, None, move="in", zoom=0.08), 2.5),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 28, "пушки, дым · реконструкция", None, move="out", zoom=0.08), None),
])
SPEC += seq(37, [  # (16,6)
    ("vid", lambda w: V(w, "_in8mseuiuM", 5, "Михайловский замок · 11 марта 1801", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "_in8mseuiuM", 70, None, None, move="in", zoom=0.1), None),
    ("foto", lambda w: F(w, "V11.jpg", "план замка", "план 1799-1800", move="left", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "VzY-dNr4c5I", 930, None, None, move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "V13.jpg", "акварель замка", "начало XIX века", move="right", zoom=0.1), None),
    ("vid", lambda w: V(w, "VzY-dNr4c5I", 925, None, None, move="out", zoom=0.08, dark=0.5), None),
    ("number", lambda w: N(w, "40", "дней прожил в замке", bg_v("_in8mseuiuM", 20)), 2.3),
])
SPEC += seq(38, [  # (5,8)
    ("portrait", lambda w: P(w, "V28.jpg", "Александр I", "Боровиковский", zoom=0.22), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 10, None, None, move="in", zoom=0.14), None),
])

if __name__ == "__main__":
    run(4, SPEC, music="eyes.mp3")
