#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К8: ПРОВЕРКА ЛАРЦА (n73-n83, 797,5-907,1 с). n74: страницы d10 (дневник Николая II, djvu) нет —
по собственному запасному варианту режиссёра в раскадровке: V вместо D, та же плашка."""
from plan import *
init(8)

W73t = repl(73, [2.0, None, None])
SPEC = [T(W73t[0], "ПРОВЕРКА", "Гатчина · 1901 · по документам", bg_v("WAtzYXPNCHY", 35), px=88),
        V(W73t[1], "Uw5PmBD-y6I", 2, None, None, move="in", zoom=0.08),
        V(W73t[2], "A_m6Fmz3VEI", 115, "бумаги", None, move="out", zoom=0.12)]
LAST_KIND[0] = "vid"
SPEC += seq(74, [  # (13,0) — d10 нет, запасной вариант: V с плашкой дневника
    ("vid", lambda w: V(w, "cS9tdQj_kqA", 90, "дневник Николая II · 11-12 марта 1901", "издание 2011", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "cS9tdQj_kqA", 20, "Царское Село · съёмка 1913 года", "хроника", move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "cS9tdQj_kqA", 95, None, None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 38, "в Гатчину он не ездил", None, move="out", zoom=0.08), None),
])
SPEC += seq(75, [  # (18,6)
    ("foto", lambda w: F(w, "V15.jpg", "Гатчина · 8 апреля 1901", "статья Гатчинского музея, 2004", move="in", zoom=0.1), 3.5),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 18, None, None, move="in", zoom=0.08), 3.0),
    ("foto", lambda w: F(w, "V41.jpg", "Гатчина", "интерьер", move="right", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 125, "караул", None, move="in", zoom=0.08), 3.0),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 88, "кавалерия", None, move="in", zoom=0.08), 3.0),
    ("number", lambda w: N(w, "4", "раза в апреле", bg_v("Uw5PmBD-y6I", 30)), 2.6),
])
SPEC += seq(76, [  # (17,5)
    ("foto", lambda w: F(w, "V16.jpg", "Арсенальный зал", None, move="right", zoom=0.1), 3.0),
    ("foto", lambda w: F(w, "V17.jpg", "спальня", None, move="in", zoom=0.1), 3.0),
    ("number", lambda w: N(w, "1035", "предметов в описи", bg_f("V41.jpg"), bottom="1872"), 3.0),
    ("vid", lambda w: V(w, "heONwalByHQ", 26, "бумаги", None, move="in", zoom=0.12), 3.0),
    ("foto", lambda w: F(w, "V20.jpg", None, None, move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 35, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(77, [  # (4,8)
    ("vid", lambda w: V(w, "mnCp2oLQG10", 40, "«я верю государю»", None, move="in", zoom=0.08), 2.4),
    ("portrait", lambda w: P(w, "V33.jpg", "«я не верю Нилусу»", None, zoom=0.1, bw_=True), 2.4),
])
SPEC += seq(78, [  # (8,9)
    ("vid", lambda w: V(w, "mnCp2oLQG10", 138, "Мария Герингер", "ГА РФ 625-1-439", move="in", zoom=0.08), 3.0),
    ("foto", lambda w: F(w, "V43.jpg", "кабинет Нилуса", None, move="out", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 58, None, None, move="in", zoom=0.16), None),
])
SPEC += seq(79, [("vid", lambda w: V(w, "WAtzYXPNCHY", 40, None, None, move="in", zoom=0.08, dark=0.4), None)])
SPEC += seq(80, [  # (9,7)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 15, None, None, move="in", zoom=0.16), 3.0),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 225, "конверты", None, move="in", zoom=0.12), 3.0),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 26, "Гатчина · 1905", "статья Гатчинского музея", move="out", zoom=0.14), None),
])
SPEC += seq(81, [  # (7,1)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 18, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 66, None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 26, None, None, move="out", zoom=0.14), None),
])
SPEC += seq(82, [  # (8,7)
    ("vid", lambda w: V(w, "WAtzYXPNCHY", 25, None, None, move="in", zoom=0.08, dark=0.4), None),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 160, "письмо, печать", "реконструкция", move="in", zoom=0.16), None),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 40, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(83, [  # (4,7) — последняя реплика куска, конец «висит» до границы с K9: разбито на два плана, чтобы не вылезти за 4,5 с
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 52, "Саров · 1903", None, move="in", zoom=0.08), 2.4),
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 15, None, None, move="out", zoom=0.1), None),
])

if __name__ == "__main__":
    run(8, SPEC, music="inception.mp3")
