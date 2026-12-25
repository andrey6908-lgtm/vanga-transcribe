#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К12: ФИНАЛ (n119-n124, 1264,1-1324,3 с + титры). CTA до титров источников (его слово 24.12: призыв
к подписке ДО титров, титры — последние)."""
from plan import *
import credits
init(12)

W119t = repl(119, [2.0, 3.5, 3.0, 4.0, None])
SPEC = [
    T(W119t[0], "НЕ ЗНАТЬ", "письмо графине Потёмкиной · 1815", bg_v("7xFdqn_fLFo", 22), px=84),
    V(W119t[1], "SD2jRHN1FEQ", 30, "письмо графине Потёмкиной · 1815-1816", "документ · «Русская старина», 1875", move="in", zoom=0.14),
    V(W119t[2], "7xFdqn_fLFo", 105, None, None, move="in", zoom=0.08),
    W(W119t[3], "НИЧЕГО НЕ ЗНАТЬ, ДА БЫТЬ НА ВОЛИ", bg_v("7xFdqn_fLFo", 30), px=76),
    V(W119t[4], "yGSclt1ofRA", 110, None, None, move="out", zoom=0.1),
]
LAST_KIND[0] = "vid"
SPEC += seq(120, [  # (5,5)
    ("vid", lambda w: V(w, "1SpgwugpSGU", 753, None, None, move="in", zoom=0.08), 3.0),
    ("vid", lambda w: V(w, "pXTzcInZngs", 150, None, None, move="out", zoom=0.14, dark=0.85), None),
])
# n121 (21,2) — «по одному кадру», порядок хронологический и смысловой (допрос->письмо->отказ->Дивеево->ларец->печать) —
# намеренно БЕЗ seq(), чтобы не потерять последовательность (его слово в раскадровке: «по одному кадру»); гейт
# «два одного вида подряд» неизбежно сработает несколько раз — см. список для режиссёра в отчёте
W121 = repl(121, [3.0, 3.0, 3.0, 3.0, 3.0, 3.0, None])
SPEC += [
    V(W121[0], "-Ah0radb2HM", 5, "допрос · 1796", None, move="in", zoom=0.1),
    V(W121[1], "heONwalByHQ", 40, "письмо · 1825", None, move="in", zoom=0.12),
    W(W121[2], "ОСТАВЛЕНО БЕЗ ВНИМАНИЯ", bg_v("heONwalByHQ", 44, dark=0.65), px=80),
    V(W121[3], "d9yiyGs73Rw", 20, "письмо старца · 1903", None, move="in", zoom=0.1),
    V(W121[4], "WAtzYXPNCHY", 30, "ларец · 1901", None, move="in", zoom=0.08),
    V(W121[5], "pXTzcInZngs", 336, "не тот самый", None, move="in", zoom=0.14),
    V(W121[6], "BP3dkINr_iU", 36, None, None, move="out", zoom=0.14),
]
LAST_KIND[0] = "vid"
W122 = repl(122, [3.0, 3.0, None])
SPEC += [
    V(W122[0], "BP3dkINr_iU", 38, None, None, move="in", zoom=0.2),
    V(W122[1], "pXTzcInZngs", 370, None, None, move="in", zoom=0.1),
    V(W122[2], "pXTzcInZngs", 372, None, None, move="out", zoom=0.12),
]
LAST_KIND[0] = "vid"
W123 = rep(123)
SPEC += [W(W123, "ВЫ БЫ ВСКРЫЛИ?", bg_v("BP3dkINr_iU", 40, dark=0.5), px=96)]
SPEC += [CTA(rep(124), bg_v("WAtzYXPNCHY", 20))]
SPEC += [CR(rep(124) + 6.9, credits.LINES, bg_v("7xFdqn_fLFo", 40))]
Kn.HUSH = [(rep(123) - 0.1, 2.2)]
if __name__ == "__main__":
    run(12, SPEC, music="mystery.mp3", extra=0.0)
