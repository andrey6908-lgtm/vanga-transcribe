#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К10: ДВАДЦАТЫЙ ВЕК: КТО ЗАПИСАЛ СЛОВА (n95-n107, 1009,6-1145,4 с). V23 («Руль», обложка 1922)
не найден в обработанном фото-архиве — в F() заменён на d13.png (та же обложка, отсканирована как документ);
фоном у надписей (bg_f) — V22.jpg / V19.jpg вместо недостающего V23.jpg."""
from plan import *
init(10)
AV1 = dict(vzoom=0.3, cx=0.4, cy=0.35)   # AV01 — лого внизу справа
IR = dict(vzoom=0.2, cy=0.4)             # I-RZEfditf8 — титры глав
BC = dict(vzoom=0.22, cy=0.4)            # -Bc7-nK8vA4 — надписи
MM = dict(vzoom=0.18, cx=0.42, cy=0.56)  # MSqhyvDCGcA/mkqVFPnSt-8 — логотип справа вверху (его слово 25.12)

W95t = repl(95, [2.0, None, None, None])
SPEC = [T(W95t[0], "СКАЗАНИЕ", "Берлин · 1930", bg_v("R68bn4STCGk", 12), px=92),
        V(W95t[1], "56N0iFYMhZM", 16, None, None, move="in", zoom=0.14),
        V(W95t[2], "Uw5PmBD-y6I", 130, None, None, move="in", zoom=0.08),
        V(W95t[3], "1SpgwugpSGU", 145.3, None, None, move="out", zoom=0.08)]
LAST_KIND[0] = "vid"
SPEC += seq(96, [  # (7,8)
    ("vid", lambda w: V(w, "R68bn4STCGk", 12, "Коронация · 1896", "сказание · Шабельский-Борк, 1930", move="in", zoom=0.08), 2.0),
    ("vid", lambda w: V(w, "AV01", 6, None, None, move="in", zoom=0.08, **AV1), 2.0),
    ("vid", lambda w: V(w, "Kz3C_MRzDSc", 250, "царь перед строем", None, move="in", zoom=0.1), 2.0),
    ("vid", lambda w: V(w, "AV08", 2, "1918", None, move="out", zoom=0.08, bw_=True), 1.8),
])
SPEC += seq(97, [  # (8,5)
    ("vid", lambda w: V(w, "_J9qIJ2UPic", 12, "Первая мировая", "хроника", move="in", zoom=0.08), 1.8),
    ("vid", lambda w: V(w, "_J9qIJ2UPic", 37, None, None, move="in", zoom=0.1), 2.0),
    ("vid", lambda w: V(w, "I-RZEfditf8", 15, None, None, move="in", zoom=0.1, **IR), 2.0),
    ("vid", lambda w: V(w, "I-RZEfditf8", 105, "взрывы на море", None, move="out", zoom=0.08, **IR), 2.7),
])
SPEC += seq(98, [  # (3,7)
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 60, "1917", None, move="in", zoom=0.1, vzoom=0.22, cy=0.35), 1.9),
    ("vid", lambda w: V(w, "MSqhyvDCGcA", 605, "Москва · 1931", None, move="out", zoom=0.08, **MM), 1.8),
])
SPEC += seq(99, [  # (4,8)
    ("vid", lambda w: V(w, "_J9qIJ2UPic", 45, None, None, move="in", zoom=0.1), 1.6),
    ("vid", lambda w: V(w, "R68bn4STCGk", 45, "толпа молится", None, move="in", zoom=0.08), 1.6),
    ("vid", lambda w: V(w, "mkqVFPnSt-8", 605, "снос храма", None, move="out", zoom=0.08, **MM), None),
])
SPEC += seq(100, [  # (14,1) — три «текстовых» вставки (W/N/W/N), гейт «текст на тексте» держит TEXTY подряд —
    # три живых разбивки вместо двух, чтобы ни одна текстовая вставка не стояла рядом с другой
    ("word", lambda w: W(w, "БЕРЛИН · 1930", bg_v("SD2jRHN1FEQ", 70, dark=0.7), px=84), 3.4),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 208, None, None, move="in", zoom=0.08, **BC), 1.2),
    ("number", lambda w: N(w, "13", "лет после революции", bg_v("X_5KuUnuvV8", 70)), 2.2),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 210, None, None, move="in", zoom=0.08, **BC), 1.2),
    ("number", lambda w: N(w, "12", "лет после расстрела", bg_v("AV08", 3)), 2.2),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 110, None, None, move="in", zoom=0.08, **BC), 1.2),
    ("word", lambda w: W(w, "ХАРБИН · 1931", bg_v("I-RZEfditf8", 110, dark=0.5, **IR), px=90), 2.7),
])
Kn.HUSH = [(rep(100) - 1.6, 1.6)]
SPEC += seq(101, [  # (17,5)
    ("doc", lambda w: D(w, "d13.png", "«Руль», Берлин · 13 июля 1922", "обложка выпуска", bg_v("-Bc7-nK8vA4", 75, **BC)), 3.0),
    ("foto", lambda w: F(w, "V22.jpg", "Шабельский-Борк и Таборицкий", "«Руль», 1922, судебный рисунок", move="in", zoom=0.1), 3.5),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 75, None, None, move="in", zoom=0.1, vzoom=0.22, cy=0.35), 2.5),
    ("foto", lambda w: F(w, "W04.jpg", "Владимир Набоков, отец писателя", "фото · kommersant.ru", move="right", zoom=0.1), 3.5),
    ("vid", lambda w: V(w, "R68bn4STCGk", 50, "толпа", None, move="in", zoom=0.08), 2.5),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 40, None, None, move="out", zoom=0.14), None),
])
# n102 (7,4) — порядок задан руками (не seq()): n101 заканчивается doc(d13), гейт «три вставки подряд»
# не пропускает doc-word-doc — между словом и документом ставим живой кадр
W102 = repl(102, [3.2, None, 2.2])
SPEC += [
    W(W102[0], "ИСТОРИЧЕСКОЕ СКАЗАНИЕ", bg_f("V22.jpg", dark=0.6), px=76),
    V(W102[1], "SD2jRHN1FEQ", 14, None, None, move="in", zoom=0.14),
    D(W102[2], "d12.png", "«Вещие были», 1938", "современный набор, не факсимиле", bg_v("56N0iFYMhZM", 20)),
]
LAST_KIND[0] = "doc"
SPEC += seq(103, [  # (12,7) — веер старых титулов
    ("doc", lambda w: D(w, "d02t.png", "«Русский архив»", "титульный лист", bg_v("S6YSSk2_bmA", 56)), 2.5),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 66, None, None, move="in", zoom=0.1), 2.0),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 48, None, None, move="in", zoom=0.08), 2.5),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 52, None, None, move="in", zoom=0.08), 2.0),
    ("doc", lambda w: D(w, "d06t.png", "М. Толстой", "титульный лист", bg_v("S6YSSk2_bmA", 68)), 2.5),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 70, "ни слова о Николае Втором, ни слова о ларце", None, move="out", zoom=0.1), 1.2),
])
SPEC += seq(104, [  # (18,7)
    ("doc", lambda w: D(w, "d12.png", "версия 1938", "«Вещие были»", bg_v("eXgGqczMzOs", 14)), 3.0),
    ("vid", lambda w: V(w, "eXgGqczMzOs", 15, "Москва · 7 ноября 1941", "хроника", move="in", zoom=0.08), 3.0),
    ("vid", lambda w: V(w, "f6PKKDeDAAY", 482, "бои под Москвой · 1941-1942", None, move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "f6PKKDeDAAY", 502, "пехота", None, move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "f6PKKDeDAAY", 622, "орудие", None, move="in", zoom=0.1), 3.0),
    ("word", lambda w: W(w, "1992", bg_v("f6PKKDeDAAY", 1242), px=140), 3.7),
])
SPEC += seq(105, [  # (11,3)
    ("number", lambda w: N(w, "25000", "тираж", bg_v("f6PKKDeDAAY", 1342), bottom="Коломна · 1995"), 3.5),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 56, None, None, move="in", zoom=0.14), 3.0),
    ("vid", lambda w: V(w, "f6PKKDeDAAY", 1602, None, None, move="in", zoom=0.08), 2.8),
    ("word", lambda w: W(w, "«ДОКУМЕНТ»", bg_v("56N0iFYMhZM", 28), px=110), 2.0),
])
SPEC += seq(106, [  # (4,7)
    ("vid", lambda w: V(w, "mnCp2oLQG10", 170, "листы", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 61.3, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(107, [  # (6,4)
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 5, "Москва · наши дни", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 63.7, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 205, "флаг", None, move="out", zoom=0.08), None),
])

if __name__ == "__main__":
    run(10, SPEC, music="topass.mp3")
