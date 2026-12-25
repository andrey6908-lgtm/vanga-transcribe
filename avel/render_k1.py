#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К1: ПЕРВАЯ МИНУТА (n1-n7, 0-75,8 с). Планы 1-2 с, без исключений. Музыка с первого кадра.
Порядок планов внутри каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы
одинаковый вид не шёл подряд (гейт kino.build()); там, где видов внутри реплики физически не хватает
(почти вся реплика — хроника без фото/портрета рядом), одно соседство неизбежно — см. отчёт B_otchet.txt."""
from plan import *
init(1)

SPEC = []
SPEC += seq(1, [  # (13,5): ларец, Гатчина 1901, Павел I
    ("vid", lambda w: V(w, "WAtzYXPNCHY", 0, "Гатчина · 1901", "предание · Нилус (со слов Герингер)", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 22, None, None, move="in", zoom=0.14), None),
    ("foto", lambda w: F(w, "V14.jpg", None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 36, "хроника начала XX века", None, move="right", zoom=0.08), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 76, None, None, move="in", zoom=0.14), None),
    ("portrait", lambda w: P(w, "V03.jpg", "Павел I", "Боровиковский", zoom=0.18), None),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 5, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 16, None, None, move="in", zoom=0.16), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 160, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(2, [  # (6,5): перо, свеча, монах со спины
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 12, "Музей имени Андрея Рублёва", None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 63, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "56N0iFYMhZM", 14, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 143, None, None, move="in", zoom=0.08), None),
])
SPEC += seq(3, [  # (8,1): четыре крепости, 21 год под замком, четыре государя
    ("vid", lambda w: V(w, "a8Ir8HHASXo", 2, None, None, move="in", zoom=0.1), 1.0),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 10, None, None, move="in", zoom=0.1), 1.0),
    ("vid", lambda w: V(w, "TVKeqUEM6PA", 5, None, None, move="in", zoom=0.1), 1.0),
    ("vid", lambda w: V(w, "MKZVfi68YeE", 8, None, None, move="in", zoom=0.1), 1.0),
    ("number", lambda w: N(w, "21", "лет под замком", bg_v("S6YSSk2_bmA", 15)), 1.3),
    ("portrait", lambda w: P(w, "V04.jpg", "Екатерина II", None, zoom=0.16), 0.75),
    ("portrait", lambda w: P(w, "V02.jpg", "Павел I", None, zoom=0.16), 0.75),
    ("portrait", lambda w: P(w, "V28.jpg", "Александр I", None, zoom=0.16), 0.75),
    ("portrait", lambda w: P(w, "V29.jpg", "Николай I", None, zoom=0.16), 0.75),
])
SPEC += seq(4, [  # (17,3): письмо 1825, Александр I, карта на Таганрог, смерть Александра I
    ("doc", lambda w: D(w, "d01.png", "12 августа 1825", "документ · ГА РФ ф. 48, д. 13", bg_v("heONwalByHQ", 24),
                         box=box_px((0.436, 0.327, 0.742, 0.342), (1414, 2000))), 3.5),
    ("portrait", lambda w: P(w, "V28.jpg", "Александр I", None, zoom=0.1), 1.5),
    ("map", lambda w: M(w, band=[Kn.PT["Петербург"], Kn.PT["Таганрог"]], points=[("Петербург", "r"), ("Таганрог", "b")],
                         glow=["Таганрог"], date="1825", label="карта условная", zoom=0.1), 2.5),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 205, "Таганрог", "съёмка наших дней", move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 210, "19 ноября 1825", "смерть Александра I", move="right", zoom=0.08), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 178, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 78, "это письмо цело", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 80, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(5, [  # (6,9): Саров 1903
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 20, "Саров · 1903", "свидетельство игумена Серафима (Кузнецова), 1920", move="in", zoom=0.08), None),
    ("foto", lambda w: F(w, "W05.jpg", None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 55, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 18, None, None, move="right", zoom=0.08), None),
])
SPEC += seq(6, [  # (11,6): монтаж через века — дом Ипатьева, 1917, Кремль наши дни, коронация 1896, Кремль 2024
    ("vid", lambda w: V(w, "AV08", 0, "Екатеринбург · 1918", None, move="in", zoom=0.08, bw_=True), None),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 70, "1917", None, move="in", zoom=0.1, vzoom=0.22, cy=0.35), None),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 2, "Москва · наши дни", None, move="right", zoom=0.08), None),
    ("vid", lambda w: V(w, "R68bn4STCGk", 13, "Коронация · 1896", None, move="in", zoom=0.1, bw_=True), None),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 85, "1917", None, move="in", zoom=0.1, vzoom=0.22, cy=0.35), None),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 135, "Кремль · 2024", None, move="in", zoom=0.08), None),
])
SPEC += seq(7, [  # (6,4): свеча, рука у свечи — обрыв в чёрное; последний план явно короткий
    # (его слово 25.12: «dark=0,95 не длиннее 0,8 с» — иначе стык с K2 читается как брак)
    ("vid", lambda w: V(w, "1SpgwugpSGU", 64, None, None, move="in", zoom=0.1), 2.15),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 65, None, None, move="in", zoom=0.16), 2.15),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 144, None, None, move="in", zoom=0.08, dark=0.5), 2.16),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 145, None, None, move="out", zoom=0.06, dark=0.4), 0.8),
])

if __name__ == "__main__":
    run(1, SPEC, music="inception.mp3")
