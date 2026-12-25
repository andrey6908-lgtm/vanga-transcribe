#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К5: АЛЕКСАНДР I, 1812 (n39-n47, 433,8-524,2 с). n40: правка режиссёра 24.12 — страницы d07 (Энгельгардт)
нет, план «D d07…» заменён на «V v085@225 пушки, дым» с той же подписью, в сюжете остаётся как факт мемуаров."""
from plan import *
init(5)

W39t = repl(39, [2.0, None])
SPEC = [T(W39t[0], "АЛЕКСАНДР", "1812", bg_v("ATsAJqoam3Y", 10), px=92),
        V(W39t[1], "SD2jRHN1FEQ", 10, None, None, move="in", zoom=0.14)]
LAST_KIND[0] = "vid"
SPEC += seq(40, [  # (12,3) — без d07 (правка режиссёра)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 42, None, None, move="in", zoom=0.14), None),
    ("foto", lambda w: F(w, "V18.jpg", "Пожар Москвы · 1812", "гравюра Ругендаса, 1813", move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 13, "Энгельгардт, Записки · 1860", "мемуары · реконструкция Бородино", move="in", zoom=0.1), 3.5),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 17, "реконструкция · Бородино", None, move="out", zoom=0.08), None),
])
SPEC += seq(41, [  # (5,4)
    ("vid", lambda w: V(w, "yGSclt1ofRA", 22, "Соловки", "монастырь-тюрьма", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "quT52fvd_Xo", 12, None, None, move="out", zoom=0.1), None),
])
SPEC += seq(42, [  # (9,9)
    ("map", lambda w: M(w, band=[Kn.PT["Неман"], Kn.PT["Бородино"], Kn.PT["Москва"]], points=[("Бородино", "t"), ("Москва", "r")],
                         glow=["Москва"], date="1812", label="карта условная", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 12, "реконструкция · Бородино, 2023", None, move="in", zoom=0.1), None),
    ("foto", lambda w: F(w, "V18.jpg", "Москва горит", None, move="out", zoom=0.1, bw_=True), 2.5),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 28, "реконструкция", None, move="in", zoom=0.08), None),
])
SPEC += seq(43, [  # (8,0)
    ("vid", lambda w: V(w, "7xFdqn_fLFo", 25, "Соловки на закате", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "yGSclt1ofRA", 105, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "A_m6Fmz3VEI", 305, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(44, [  # (21,0)
    ("doc", lambda w: D(w, "d07t.png", "напечатано · 1860", "Энгельгардт, Записки, титульный лист", bg_v("SD2jRHN1FEQ", 68)), 3.0),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 15, "реконструкция", None, move="in", zoom=0.1), 3.0),
    ("doc", lambda w: D(w, "d05t.png", "напечатано · 1875", "«Русская старина», титульный лист", bg_v("ATsAJqoam3Y", 205)), 3.0),
    ("vid", lambda w: V(w, "A_m6Fmz3VEI", 105, "Соловки с воды", None, move="in", zoom=0.08), 3.0),
    ("word", lambda w: W(w, "1812", bg_v("quT52fvd_Xo", 20), px=150), 3.0),
    ("vid", lambda w: V(w, "A_m6Fmz3VEI", 685, "паломники", None, move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "yGSclt1ofRA", 30, None, None, move="out", zoom=0.08), 3.0),
])
SPEC += seq(45, [  # (15,4)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 28, None, None, move="in", zoom=0.14), None),
    ("word", lambda w: W(w, "ИМЕННЫМ УКАЗОМ", bg_v("SD2jRHN1FEQ", 36), px=110), 3.0),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 154, "от лица государя", None, zoom=0.1), None),
    ("vid", lambda w: V(w, "A_m6Fmz3VEI", 310, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 62, "письмо", None, move="out", zoom=0.12), None),
])
SPEC += seq(46, [  # (6,1)
    ("vid", lambda w: V(w, "heONwalByHQ", 26, "письмо складывают", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "_cJO3cd307k", 205, "монастырь", None, move="out", zoom=0.08), None),
])
SPEC += seq(47, [  # (3,1)
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 100, "озеро и лес, пустая дорога", None, move="in", zoom=0.08), None),
])

if __name__ == "__main__":
    run(5, SPEC, music="eyes.mp3")
