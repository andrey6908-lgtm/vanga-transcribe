#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К6: ПИСЬМО 1825 ГОДА (n48-n63, 524,2-683,1 с). Главный блок. V37 (обложка дела 1826) не найден
в обработанном фото-архиве (есть в KATALOG как f058, но файла V37.jpg в archiv/foto нет) — заменено на
d18.png (та же обложка, отсканирована как документ, DOC_LINES.tsv строка d18)."""
from plan import *
init(6)

W48t = repl(48, [2.0, None, None])
SPEC = [T(W48t[0], "ПИСЬМО", "12 августа 1825", bg_v("heONwalByHQ", 12), px=92),
        V(W48t[1], "heONwalByHQ", 16, "ГА РФ ф. 48, д. 13", "документ", move="in", zoom=0.12),
        V(W48t[2], "BP3dkINr_iU", 21, None, None, move="out", zoom=0.14)]
LAST_KIND[0] = "vid"
SPEC += seq(49, [  # (15,1)
    ("doc", lambda w: D(w, "d01.png", "12 августа 1825", "письмо Лешевича-Бородулича · документ", bg_v("heONwalByHQ", 40),
                         box=box_px((0.181, 0.541, 0.831, 0.556), (1414, 2000))), 4.5),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 28, None, None, move="in", zoom=0.12), None),
    ("foto", lambda w: F(w, "V19.jpg", "Петербург · август 1825", None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "heONwalByHQ", 52, None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "56N0iFYMhZM", 12, "чужая рука", None, move="out", zoom=0.14), None),
])
SPEC += [W(rep(50), "БЕДЫ, МОНАХОМ АВЕЛЕМ ПРЕДСКАЗАННОЙ", bg_v("heONwalByHQ", 40, dark=0.6), px=84)]
LAST_KIND[0] = "word"
SPEC += seq(51, [  # (9,0)
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 20, None, None, move="in", zoom=0.14), None),
    ("number", lambda w: N(w, "35", "лет избавит тебя и Россию", bg_v("heONwalByHQ", 30)), 3.0),
    ("portrait", lambda w: P(w, "V28.jpg", "Александр I", None, move="in", zoom=0.1), 3.0),
])
SPEC += seq(52, [("vid", lambda w: V(w, "heONwalByHQ", 58, "конверт закрывают", None, move="in", zoom=0.14), None)])
SPEC += seq(53, [  # (7,1)
    ("map", lambda w: M(w, band=[Kn.PT["Петербург"], Kn.PT["Таганрог"]], points=[("Петербург", "r"), ("Таганрог", "b")],
                         glow=["Таганрог"], date="1 сентября 1825", label="карта условная", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 615, "Таганрог", "съёмка наших дней", move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 210, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(54, [  # (4,2)
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 370, "половина ноября 1825", "срок из письма", move="in", zoom=0.1, dark=0.3), None),
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 105, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(55, [  # (5,1)
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 640, "19 ноября 1825", "Таганрог · смерть Александра I", move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "pXTzcInZngs", 140, None, None, move="out", zoom=0.1, dark=0.75), 2.1),
])
DEC = "«Декабристы», 1971 · игровой фильм"
SPEC += seq(56, [  # (16,6) — восстание декабристов, хроника игрового фильма в рамке (frame=)
    ("vid", lambda w: V(w, "hVxsa_G98lk", 105, "Сенатская площадь", None, frame=DEC, move="in", zoom=0.06), 3.0),
    ("vid", lambda w: V(w, "ATsAJqoam3Y", 212, "реконструкция · Бородино", None, move="in", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 1205, None, None, frame=DEC, move="in", zoom=0.06), 2.5),
    ("word", lambda w: W(w, "14 ДЕКАБРЯ", bg_v("hVxsa_G98lk", 205), px=130), 2.5),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 605, None, None, frame=DEC, move="in", zoom=0.06), 3.0),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 210, "Петербург, архитектура", None, frame=DEC, move="out", zoom=0.06), 2.6),
])
SPEC += seq(57, [  # (2,4)
    ("vid", lambda w: V(w, "hVxsa_G98lk", 115, "14 декабря 1825", None, frame=DEC, move="in", zoom=0.08, dark=0.4), None),
])
SPEC += seq(58, [  # (12,4) — V37 (обложка дела 1826) нет в архиве фото, заменено на d18.png (см. шапку файла)
    ("portrait", lambda w: P(w, "V29.jpg", "Николай I · 22 декабря 1825", "помета карандашом", zoom=0.1), 3.0),
    ("doc", lambda w: D(w, "d01.png", "помета Николая I", "документ · ГА РФ", bg_v("heONwalByHQ", 44),
                         box=box_px((0.538, 0.758, 0.612, 0.771), (1414, 2000))), 4.0),
    ("vid", lambda w: V(w, "heONwalByHQ", 48, None, None, move="in", zoom=0.12), 2.4),
    ("doc", lambda w: D(w, "d18.png", "следственное дело", "воспроизведение обложки", bg_v("heONwalByHQ", 50)), 3.0),
])
W59 = rep(59)
SPEC += [W(W59, "ОСТАВЛЕНО БЕЗ ВНИМАНИЯ", bg_v("heONwalByHQ", 60, dark=0.65), px=84)]
LAST_KIND[0] = "word"
W60_0 = W59 + 3.0   # держать 3,0 с — заходит на начало n60 (его слово в раскадровке)
SPEC += [
    V(W60_0, "56N0iFYMhZM", 12, "не рука Авеля", None, move="in", zoom=0.14),
]
LAST_KIND[0] = "vid"
SPEC += seq(60, [  # (16,9), первый план уже поставлен выше (W60_0) — остальные пять
    ("vid", lambda w: V(w, "heONwalByHQ", 34, None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "heONwalByHQ", 56, "прочёл ли Александр — неизвестно", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 36, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "dd2nyHI5EuU", 165, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 35, "крепость", None, move="out", zoom=0.08), None),
])
SPEC += seq(61, [  # (24,7)
    ("doc", lambda w: D(w, "d06.png", "М. Толстой, «Хранилище моей памяти», 1893", "предание · через 70 лет", bg_v("hVxsa_G98lk", 215)), 4.0),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 305, None, None, frame=DEC, move="in", zoom=0.06), 3.0),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 220, None, None, frame=DEC, move="in", zoom=0.06), 3.0),
    ("doc", lambda w: D(w, "d06t.png", "М. Толстой", "титульный лист", bg_v("hVxsa_G98lk", 222)), 3.0),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 120, None, None, frame=DEC, move="in", zoom=0.06), 3.0),
    ("number", lambda w: N(w, "70", "лет спустя", bg_v("hVxsa_G98lk", 615)), 2.7),
    ("vid", lambda w: V(w, "BP3dkINr_iU", 38, "печать", None, move="in", zoom=0.14), 3.0),
    ("vid", lambda w: V(w, "heONwalByHQ", 60, None, None, move="out", zoom=0.12), 3.0),
])
SPEC += seq(62, [  # (13,0)
    ("word", lambda w: W(w, "ДО СОБЫТИЯ", bg_v("heONwalByHQ", 28), px=120), 3.3),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 225, "Таганрог", None, move="in", zoom=0.1), 3.3),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 110, None, None, frame=DEC, move="in", zoom=0.06), 3.3),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 58, None, None, move="out", zoom=0.14), 3.5),
])
SPEC += seq(63, [  # последняя реплика куска — разбита на два плана, чтобы не вылезти за 4,5 с на границе с K7
    ("portrait", lambda w: P(w, "V29.jpg", "Николай I", "Крюгер, 1846", zoom=0.1), 2.4),
    ("portrait", lambda w: P(w, "V29.jpg", "Николай I", None, zoom=0.22), None),
])
Kn.HUSH = [(rep(50), 4.4), (rep(55) + 3.0 - 0.1, 0.8), (W59 - 0.1, 3.1)]
if __name__ == "__main__":
    run(6, SPEC, music="tense.mp3")
