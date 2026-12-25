#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К2: ЛАРЕЦ (n8-n17, 75,8-181,2 с)."""
from plan import *
init(2)

W8 = repl(8, [1.8, None])   # титр «ЛАРЕЦ» занимает первые 1,8 с реплики n8 (раскадровка: «с первой секунды»)
SPEC = [T(W8[0], "ЛАРЕЦ", "Гатчина · 1901", bg_v("WAtzYXPNCHY", 20), px=92),
        V(W8[1], "Uw5PmBD-y6I", 12, None, None, move="in", zoom=0.08)]
LAST_KIND[0] = "vid"
SPEC += seq(9, [  # (15,5)
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 50, "Гатчинский дворец", "смена караула · наши дни", move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "V16.jpg", "Гатчина, Арсенальный зал", "открытка до 1917", move="left", zoom=0.1), None),
    ("vid", lambda w: V(w, "pXTzcInZngs", 362, "ларец из музея", "не тот самый", move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "heONwalByHQ", 20, None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 24, None, None, move="in", zoom=0.14), None),
    ("foto", lambda w: F(w, "V17.jpg", "Гатчина", "начало XX века", move="in", zoom=0.1), None),
])
SPEC += seq(10, [  # (9,7)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 20, None, None, move="in", zoom=0.14), None),
    ("portrait", lambda w: P(w, "V02.jpg", "Павел I", "предание · Шабельский-Борк, 1938", zoom=0.1), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 343, None, None, move="in", zoom=0.08), None),
])
# n11 (9,9): четыре портрета государей — гейт «один вид подряд» держит P-P-P-P, между ними короткая связка «печать» (v006)
W11 = repl(11, [1.5, None, 1.5, None, 1.5, None, 1.5, None])
SPEC += [
    P(W11[0], "V28.jpg", "Александр I", None, zoom=0.1),
    V(W11[1], "BP3dkINr_iU", 31, None, None, move="in", zoom=0.14),
    P(W11[2], "V29.jpg", "Николай I", None, zoom=0.1),
    V(W11[3], "BP3dkINr_iU", 33, None, None, move="in", zoom=0.16),
    P(W11[4], "W01.jpg", "Александр II", "Ботман, 1856", zoom=0.1),
    V(W11[5], "BP3dkINr_iU", 35, None, None, move="in", zoom=0.18),
    P(W11[6], "W02.jpg", "Александр III", "Крамской, 1886", zoom=0.1),
    V(W11[7], "BP3dkINr_iU", 37, "печать цела", None, move="out", zoom=0.08),
]
LAST_KIND[0] = "vid"
SPEC += seq(12, [  # (17,3)
    ("vid", lambda w: V(w, "mnCp2oLQG10", 45, "12 марта 1901", "предание · Нилус", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 40, None, None, move="in", zoom=0.1), None),
    ("foto", lambda w: F(w, "V14.jpg", "Гатчина · около 1900", None, move="right", zoom=0.1), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 120, None, None, move="in", zoom=0.08), None),
    ("portrait", lambda w: P(w, "V06.jpg", "Николай II", "Библиотека Конгресса", zoom=0.1), None),
    ("portrait", lambda w: P(w, "V07.jpg", "Александра Фёдоровна", "Библиотека Конгресса", zoom=0.1), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 144, None, None, move="out", zoom=0.08, dark=0.3), None),
])
SPEC += seq(13, [  # (9,6)
    ("vid", lambda w: V(w, "Kz3C_MRzDSc", 25, "Николай II · 1914-1917", "хроника", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "Kz3C_MRzDSc", 165, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "Kz3C_MRzDSc", 250, None, None, move="out", zoom=0.08, dark=0.4), None),
])
SPEC += seq(14, [  # (2,0)
    ("vid", lambda w: V(w, "AV08", 5, "Екатеринбург · 1918", None, move="in", zoom=0.08, bw_=True, dark=0.4), None),
])
SPEC += seq(15, [  # (10,9)
    ("portrait", lambda w: P(w, "V33.jpg", "Сергей Нилус", "фото 1920-х", zoom=0.1), None),
    ("foto", lambda w: F(w, "V43.jpg", "кабинет Нилуса", "иллюстрация", move="right", zoom=0.1), None),
    ("doc", lambda w: D(w, "d16.png", "Мария Герингер", "ГА РФ 625-1-439", bg_v("mnCp2oLQG10", 140)), 3.0),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 134, None, None, move="in", zoom=0.08), None),
])
SPEC += seq(16, [  # (13,2)
    ("portrait", lambda w: P(w, "V03.jpg", "сам Павел", "сказание 1938", zoom=0.22, bw_=True), None),
    ("portrait", lambda w: P(w, "V45.jpg", "вдова Павла", "в манере Лампи Старшего", zoom=0.1), None),
    ("vid", lambda w: V(w, "WAtzYXPNCHY", 30, "11 марта", "сказание 1938", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 20, "12 марта", "Нилус", move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "V44.jpg", "Гатчина", "акварель Щедрина, около 1798", move="in", zoom=0.1), None),
])
SPEC += seq(17, [  # (5,4)
    ("vid", lambda w: V(w, "1SpgwugpSGU", 700, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 345, None, None, move="out", zoom=0.14), None),
])
Kn.HUSH = [(rep(14) - 0.6, 0.6)]
if __name__ == "__main__":
    run(2, SPEC, music="inception.mp3")
