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
    ("vid", lambda w: V(w, "vMKAyxsQkdA", 90, "Гатчина · 12 декабря 1796", "реконструкция развода караула · «Русский архив», 1878", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 145, None, None, move="in", zoom=0.1), None),
    ("word", lambda w: W(w, "14 ДЕКАБРЯ", bg_v("Uw5PmBD-y6I", 100), px=120), 2.5),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 30, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(31, [  # (19,9)
    ("vid", lambda w: V(w, "VzY-dNr4c5I", 110, "Золотой зал", "Михайловский замок", move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "V16.jpg", "Гатчина, Арсенальный зал", None, move="left", zoom=0.1), None),
    ("doc", lambda w: D(w, "d05t.png", "«Житие»", "«Русская старина», 1875, титульный лист", bg_v("VzY-dNr4c5I", 115)), 3.0),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 610, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 24, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 66, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(32, [  # (10,2)
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 5, "Валаам · 1800", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 65, None, None, move="in", zoom=0.1), None),
    ("doc", lambda w: D(w, "d11a.png", "«зело престрашная книга»", "схемы · «Русская старина», 1875", bg_v("_9bs_VmPhhY", 95),
                         box=box_px((0.10, 0.20, 0.90, 0.24), (1274, 2000))), 3.0),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 36, None, None, move="out", zoom=0.14), None),
])
SPEC += seq(33, [  # (11,3)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 20, "Петербург · 26 мая 1800", "«Русский архив», 1878", move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "V20.jpg", "Секретный дом Алексеевского равелина", "фото 1890-х", move="right", zoom=0.1), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 530, "равелин", "съёмка наших дней", move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 170, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(34, [  # (7,4)
    ("vid", lambda w: V(w, "1SpgwugpSGU", 1182, "монастырская трапезная", "съёмка наших дней", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 140, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 1202, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(35, [  # (11,7)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 48, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 347, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "EiOMPbJzFXI", 605, "Петропавловский собор", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "56N0iFYMhZM", 26, None, None, move="out", zoom=0.14), None),
])
SPEC += seq(36, [  # (17,8)
    ("portrait", lambda w: P(w, "V31.jpg", "Алексей Ермолов", "Доу, Эрмитаж", zoom=0.1), None),
    ("doc", lambda w: D(w, "d09.png", "Чтения ОИДР, 1863", "рассказ Ермолова · напечатан через 60 лет", bg_v("dd2nyHI5EuU", 362),
                         box=box_px((0.04, 0.13, 0.97, 0.15), (1331, 2000))), 4.0),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 5, "реконструкция · Бородино, 2023", None, move="in", zoom=0.1), None),
    ("number", lambda w: N(w, "60", "лет спустя", bg_v("ATsAJqoam3Y", 210)), 2.5),
    ("doc", lambda w: D(w, "d09t.png", "Чтения ОИДР", "титульный лист", bg_v("ATsAJqoam3Y", 212)), 2.5),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 215, "пушки, дым · реконструкция", None, move="out", zoom=0.08), None),
])
SPEC += seq(37, [  # (16,6)
    ("vid", lambda w: V(w, "_in8mseuiuM", 5, "Михайловский замок · 11 марта 1801", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "_in8mseuiuM", 70, None, None, move="in", zoom=0.1), None),
    ("foto", lambda w: F(w, "V11.jpg", "план замка", "план 1799-1800", move="left", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "VzY-dNr4c5I", 605, None, None, move="in", zoom=0.08), None),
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
