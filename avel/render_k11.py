#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К11: НАШЕ ВРЕМЯ (n108-n118, 1145,4-1264,1 с). Подписи нейтральные: дата и место."""
from plan import *
init(11)
BC = dict(vzoom=0.22, cy=0.4)   # -Bc7-nK8vA4 — надписи
UU = dict(vzoom=0.12, cx=0.46, cy=0.46)   # UUySkx_3TLo — «эфир» справа внизу (его слово 25.12)

W108t = repl(108, [2.0, None])
SPEC = [T(W108t[0], "НАШЕ ВРЕМЯ", "1998-2024", bg_v("4tHxVoOyJrE", 10), px=88),
        V(W108t[1], "4tHxVoOyJrE", 42, None, None, move="in", zoom=0.08)]
LAST_KIND[0] = "vid"
SPEC += seq(109, [  # (6,5)
    ("vid", lambda w: V(w, "53GQiLulT3Y", 602, "Петербург · 17 июля 1998", "захоронение царской семьи", move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "LQJDMp_ORlA", 12, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "LQJDMp_ORlA", 105, "1998", None, move="out", zoom=0.08), 2.5),
])
SPEC += seq(110, [  # (11,2)
    ("word", lambda w: W(w, "ВЕЛИКИЙ КНЯЗЬ", bg_v("-Bc7-nK8vA4", 210, **BC), px=100), 3.0),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 132, None, None, move="in", zoom=0.08, dark=0.3), 3.0),
    ("vid", lambda w: V(w, "_in8mseuiuM", 365, None, None, move="in", zoom=0.1), 2.6),
    ("vid", lambda w: V(w, "VzY-dNr4c5I", 925, "герб, потолок", None, move="out", zoom=0.08), 2.6),
])
SPEC += seq(111, [  # (9,4)
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 165, "парадная лестница", None, move="in", zoom=0.08), None),
    ("vid", lambda w: V(w, "VzY-dNr4c5I", 930, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 525, "церемония, иконы", None, move="out", zoom=0.08), None),
])
SPEC += seq(112, [  # (5,0)
    ("word", lambda w: W(w, "МИХАИЛ", bg_v("VzY-dNr4c5I", 118), px=130), 3.0),
    ("vid", lambda w: V(w, "_in8mseuiuM", 370, None, None, move="out", zoom=0.1), None),
])
SPEC += seq(113, [  # (11,3)
    ("word", lambda w: W(w, "ВЛАДИМИР", bg_v("UUySkx_3TLo", 42, **UU), px=130), 3.0),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 44, "Ленин · 1918-1921", "хроника", move="in", zoom=0.08, **BC), 2.5),
    ("vid", lambda w: V(w, "UUySkx_3TLo", 142, "Инаугурация · 7 мая 2000", "НТВ", move="in", zoom=0.1, **UU), 3.0),
    ("vid", lambda w: V(w, "UUySkx_3TLo", 422, None, None, move="out", zoom=0.08, **UU), 2.8),
])
SPEC += seq(114, [  # (12,3)
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 74, "князь Владимир · крещение Руси", "Петропавловский собор", move="in", zoom=0.08), 3.2),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 12, "Ленин", None, move="in", zoom=0.1, **BC), 2.9),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 138, "Инаугурация · 7 мая 2024", "kremlin.ru", move="in", zoom=0.08), 3.2),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 425, "Кремлёвская стена", "РЕН ТВ, 2015 · РИА Новости, 2025", move="out", zoom=0.08), 3.2),
])
SPEC += seq(115, [  # (14,0)
    ("number", lambda w: N(w, "3", "ответа", bg_v("4tHxVoOyJrE", 170)), 2.5),
    ("vid", lambda w: V(w, "UUySkx_3TLo", 282, "Кремль", None, move="in", zoom=0.08, **UU), 3.0),
    ("word", lambda w: W(w, "БЕЗ АВТОРА", bg_v("UUySkx_3TLo", 202, **UU), px=110), 3.0),
    ("number", lambda w: N(w, "160", "лет со смерти монаха", bg_v("zzI4Z-E2J0U", 125)), 2.8),
    ("vid", lambda w: V(w, "MKZVfi68YeE", 30, "Суздаль", None, move="out", zoom=0.08), 2.7),
])
SPEC += seq(116, [  # (20,4) — монтаж через XX-XXI века
    ("vid", lambda w: V(w, "LQJDMp_ORlA", 110, "Ельцин · 1998", None, move="in", zoom=0.08), 3.0),
    ("vid", lambda w: V(w, "53GQiLulT3Y", 52, "дворец", None, move="in", zoom=0.1), 3.0),
    ("word", lambda w: W(w, "СЛУХ", bg_v("53GQiLulT3Y", 602), px=140), 3.0),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 602, "толпа", None, move="in", zoom=0.08, **BC), 3.0),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 1310, None, None, move="in", zoom=0.1, **BC), 3.0),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 205, "флаг", None, move="in", zoom=0.08), 1.8),
    ("vid", lambda w: V(w, "-Bc7-nK8vA4", 14, None, None, move="in", zoom=0.1, **BC), 1.2),
    ("vid", lambda w: V(w, "UUySkx_3TLo", 45, "2000", None, move="in", zoom=0.1, **UU), 1.2),
    ("vid", lambda w: V(w, "4tHxVoOyJrE", 120, "2024", None, move="out", zoom=0.08), None),
])
SPEC += seq(117, [  # (10,4)
    ("vid", lambda w: V(w, "y6f7hbFYOeg", 55, "1903", None, move="in", zoom=0.1, vzoom=0.22, cy=0.35), 3.4),
    ("vid", lambda w: V(w, "X_5KuUnuvV8", 80, "1917", None, move="in", zoom=0.1, vzoom=0.22, cy=0.35), 3.5),
    ("vid", lambda w: V(w, "53GQiLulT3Y", 610, "1998", None, move="out", zoom=0.08), None),
])
SPEC += seq(118, [  # (7,1)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 8, "рука и перо", None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "1SpgwugpSGU", 64.5, None, None, move="out", zoom=0.1), None),
])

if __name__ == "__main__":
    run(11, SPEC, music="topass.mp3")
