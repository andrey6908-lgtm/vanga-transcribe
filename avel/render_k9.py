#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К9: ПИСЬМО СЕРАФИМА (n84-n94, 907,1-1009,6 с). n90: d10 (дневник, djvu) нет — запасной
вариант режиссёра в раскадровке (V с той же плашкой)."""
from plan import *
init(9)
EN = dict(vzoom=0.22, cy=0.35)   # y6f7hbFYOeg / X_5KuUnuvV8 — англ. подписи внизу кадра
BC = dict(vzoom=0.22, cy=0.4)    # -Bc7-nK8vA4 — надписи

W84t = repl(84, [2.0, None])
SPEC = [T(W84t[0], "СЕРАФИМ", "Саров · июль 1903", bg_v("RUOA5jlrp3k", 20), px=92),
        F(W84t[1], "W05.jpg", "Серафим Саровский", "икона по прижизненному портрету", move="in", zoom=0.1)]
LAST_KIND[0] = "foto"
SPEC += seq(85, [  # (14,4)
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 25, "Саров · июль 1903", "хроника 1903", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 52, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 55, "толпы у монастыря", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 65, None, None, move="in", zoom=0.1, **EN), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 100, "офицеры, царь", None, move="out", zoom=0.08), None),
])
SPEC += seq(86, [  # (12,7)
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 25, "Дивеево · 20 июля 1903", "свидетельство игумена Серафима (Кузнецова), 1920", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 30, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 64, "игумения Мария", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 20, "звонница", None, move="out", zoom=0.08), None),
])
SPEC += seq(87, [  # (4,9)
    ("vid", lambda w: V(w, "heONwalByHQ", 44, "Елена Мотовилова", "предание", move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 12, "Дивеево", None, move="out", zoom=0.08), None),
])
SPEC += seq(88, [  # (6,4)
    ("vid", lambda w: V(w, "mnCp2oLQG10", 41, "предание · со слов Чичаговой", None, move="in", zoom=0.08), None),
    ("portrait", lambda w: P(w, "V06.jpg", "Николай II", None, zoom=0.1, bw_=True), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 110, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(89, [  # (5,0)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 45, "содержание осталось тайной", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "d9yiyGs73Rw", 16, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(90, [  # (9,7) — d10 нет, запасной вариант
    ("vid", lambda w: V(w, "mnCp2oLQG10", 72, "дневник Николая II · 20 июля 1903", "«любопытное было свидание с нею»", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 58, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "RUOA5jlrp3k", 25, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(91, [  # (13,9)
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 50, "1917", None, move="in", zoom=0.1, **EN), None),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 90, None, None, move="in", zoom=0.1, **EN), None),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 75, "княгиня Урусова", "воспоминания · свидетельство позднее", move="in", zoom=0.12, **EN), None),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 60, "Кремль", None, move="in", zoom=0.1, **EN), None),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 205, "толпа", None, move="out", zoom=0.08, **BC), None),
])
SPEC += seq(92, [  # (8,8)
    ("vid", lambda w: V(w, "AV08", 1, "Екатеринбург · 1918", "поздние пересказы · «якобы»", move="in", zoom=0.08, bw_=True), None),
    ("vid", lambda w: V(w, "AV08", 6, None, None, move="in", zoom=0.1, bw_=True), None),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 105, None, None, move="out", zoom=0.08, **BC), None),
])
SPEC += seq(93, [  # (12,9)
    ("vid", lambda w: V(w, "AV08", 2, None, None, move="in", zoom=0.1, bw_=True), None),
    ("vid", lambda w: V(w, "heONwalByHQ", 58, "конверт", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 6, "второй конверт", None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 43, "царь", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 145.8, None, None, move="out", zoom=0.08), 2.4),
])
SPEC += seq(94, [
    ("vid", lambda w: V(w, "1SpgwugpSGU", 140.5, None, None, move="in", zoom=0.14), 1.2),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 141.5, None, None, move="out", zoom=0.16), None),
])

if __name__ == "__main__":
    run(9, SPEC, music="inception.mp3")
