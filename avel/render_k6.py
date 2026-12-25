#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — К6: ПИСЬМО 1825 ГОДА (n48-n63, 524,2-683,1 с). Главный блок. V37 (обложка дела 1826) не найден
в обработанном фото-архиве (есть в KATALOG как f058, но файла V37.jpg в archiv/foto нет) — заменено на
d18.png (та же обложка, отсканирована как документ, DOC_LINES.tsv строка d18)."""
from plan import *
init(6)
DEC = "«Декабристы», 1971 · игровой фильм"

W48t = repl(48, [2.0, None, None])
SPEC = [T(W48t[0], "ПИСЬМО", "12 августа 1825", bg_v("heONwalByHQ", 12), px=92),
        V(W48t[1], "SD2jRHN1FEQ", 14, "ГА РФ ф. 48, д. 13", "документ", move="in", zoom=0.12),
        V(W48t[2], "mnCp2oLQG10", 166, None, None, move="out", zoom=0.14)]
LAST_KIND[0] = "vid"
SPEC += seq(49, [  # (15,1)
    ("doc", lambda w: D(w, "d01.png", "12 августа 1825", "письмо Лешевича-Бородулича · документ", bg_v("mnCp2oLQG10", 172),
                         box=box_px((0.181, 0.541, 0.831, 0.556), (1414, 2000))), 4.5),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 155, None, None, move="in", zoom=0.12), None),
    ("foto", lambda w: F(w, "V19.jpg", "Петербург · август 1825", None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 18, None, None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 50, "чужая рука", None, move="out", zoom=0.14), None),
])
SPEC += [W(rep(50), "БЕДЫ, МОНАХОМ АВЕЛЕМ ПРЕДСКАЗАННОЙ", bg_v("mnCp2oLQG10", 174, dark=0.6), px=84)]
LAST_KIND[0] = "word"
# n51 (9,0) — первый план сдвинут на rep(50)+4,4, чтобы слово n50 держалось РОВНО 4,4 с (его слово
# 25.12: «укоротить до длины реплики n50»), а не наезжало на паузу перед n51
SPEC += seq(51, [
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 20, None, None, move="in", zoom=0.14), None),
    ("number", lambda w: N(w, "35", "лет избавит тебя и Россию", bg_v("SD2jRHN1FEQ", 22)), 3.4),
    ("portrait", lambda w: P(w, "V28.jpg", "Александр I", None, move="in", zoom=0.08, bw_=True), 3.4),
])
SPEC[-3] = (rep(50) + 4.4,) + SPEC[-3][1:]
SPEC += seq(52, [("vid", lambda w: V(w, "heONwalByHQ", 58, "конверт закрывают", None, move="in", zoom=0.08), None)])
SPEC += seq(53, [  # (7,1)
    ("map", lambda w: M(w, band=[Kn.PT["Петербург"], Kn.PT["Таганрог"]], points=[("Петербург", "r"), ("Таганрог", "b")],
                         glow=["Таганрог"], date="1 сентября 1825", label="карта условная", zoom=0.1), 3.0),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 388, "Таганрог", "съёмка наших дней", move="in", zoom=0.1), 2.0),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 210, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(54, [  # (4,2)
    ("vid", lambda w: V(w, "hVxsa_G98lk", 210, "половина ноября 1825", "срок из письма", frame=DEC, move="in", zoom=0.06, dark=0.3), None),
    ("vid", lambda w: V(w, "_9bs_VmPhhY", 105, None, None, move="out", zoom=0.08), None),
])
SPEC += seq(55, [  # (5,1)
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 388, "19 ноября 1825", "Таганрог · смерть Александра I", move="in", zoom=0.1), 2.0),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 152, None, None, zoom=0.1, dark=0.3), 2.1),
])
# n56+n57 (16,6 + 2,4) — порядок руками (не seq()): 5 кадров «Декабристов» (frame=) на всего два
# иных кадра (ATsAJqoam3Y, слово) — развести ПОЛНОСТЬЮ математически нельзя (нужно 4 разделителя,
# есть 2), разведено максимально: с 3 соседств до 2 (его слово 25.12 — «развести», не «убрать совсем»)
# n56+n57 (16,6 + 2,4) — порядок руками: 5 кадров «Декабристов» (frame=) — добавлены ДВЕ короткие
# перебивки уже используемым в этой сцене материалом (ATsAJqoam3Y второй раз на другой секунде —
# vid-vid теперь можно, это разные (код,секунда); dd2nyHI5EuU — коридор равелина, тоже уже в
# фильме) — 4 разделителя на 5 кадров разводят «чужое видео подряд» ПОЛНОСТЬЮ, до 0
W56 = repl(56, [3.0, 3.0, 2.3, 2.2, 2.6, 0.8, 2.6])
SPEC += [
    V(W56[0], "hVxsa_G98lk", 105, "Сенатская площадь", None, frame=DEC, move="in", zoom=0.06),
    V(W56[1], "ATsAJqoam3Y", 18, "реконструкция · Бородино", None, move="in", zoom=0.1),
    V(W56[2], "hVxsa_G98lk", 1205, None, None, frame=DEC, move="in", zoom=0.06),
    W(W56[3], "14 ДЕКАБРЯ", bg_v("hVxsa_G98lk", 205), px=130),
    V(W56[4], "hVxsa_G98lk", 605, None, None, frame=DEC, move="in", zoom=0.06),
    V(W56[5], "ATsAJqoam3Y", 212, None, None, move="in", zoom=0.1),
    V(W56[6], "hVxsa_G98lk", 210, "Петербург, архитектура", None, frame=DEC, move="out", zoom=0.06),
]
LAST_KIND[0] = "vid"
W57 = repl(57, [0.8, None])
SPEC += [
    V(W57[0], "S6YSSk2_bmA", 28, None, None, move="in", zoom=0.1),
    V(W57[1], "hVxsa_G98lk", 115, "14 декабря 1825", None, frame=DEC, move="in", zoom=0.08, dark=0.4),
]
LAST_KIND[0] = "vid"
SPEC += seq(58, [  # (12,4) — V37 (обложка дела 1826) нет в архиве фото, заменено на d18.png (см. шапку файла)
    ("portrait", lambda w: P(w, "V29.jpg", "Николай I · 22 декабря 1825", "помета карандашом", zoom=0.1), 3.0),
    ("doc", lambda w: D(w, "d01.png", "помета Николая I", "документ · ГА РФ", bg_v("hVxsa_G98lk", 115),
                         box=box_px((0.538, 0.758, 0.612, 0.771), (1414, 2000))), 4.0),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 26, None, None, move="in", zoom=0.12), 2.4),
    ("doc", lambda w: D(w, "d18.png", "следственное дело", "воспроизведение обложки", bg_v("SD2jRHN1FEQ", 32)), 3.0),
])
W59 = rep(59)
SPEC += [W(W59, "ОСТАВЛЕНО БЕЗ ВНИМАНИЯ", bg_v("SD2jRHN1FEQ", 38, dark=0.65), px=84)]
LAST_KIND[0] = "word"
W60_0 = W59 + 3.0   # держать 3,0 с — заходит на начало n60 (его слово в раскадровке)
SPEC += [
    V(W60_0, "SD2jRHN1FEQ", 52, "не рука Авеля", None, move="in", zoom=0.14),
]
LAST_KIND[0] = "vid"
SPEC += seq(60, [  # (16,9), первый план уже поставлен выше (W60_0) — остальные пять
    ("vid", lambda w: V(w, "hVxsa_G98lk", 620, None, None, frame=DEC, move="in", zoom=0.06), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 46, "прочёл ли Александр — неизвестно", None, move="in", zoom=0.12), None),
    ("vid", lambda w: V(w, "mnCp2oLQG10", 168, None, None, move="in", zoom=0.14), None),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 72, None, None, move="in", zoom=0.1), None),
    ("vid", lambda w: V(w, "S6YSSk2_bmA", 35, "крепость", None, move="out", zoom=0.08), None),
])
# n61 (24,7) — порядок руками: три кадра «Декабристов» (frame=) разведены документами/числом,
# которых здесь достаточно (3 разделителя на 3 кадра — разводится полностью, 0 соседств)
W61 = repl(61, [4.0, 3.0, 3.0, 3.0, 2.7, 3.0, 3.0, 3.0])
SPEC += [
    D(W61[0], "d06.png", "М. Толстой, «Хранилище моей памяти», 1893", "предание · через 70 лет", bg_v("hVxsa_G98lk", 110)),
    V(W61[1], "hVxsa_G98lk", 608, None, None, frame=DEC, move="in", zoom=0.06),
    D(W61[2], "d06t.png", "М. Толстой", "титульный лист", bg_v("hVxsa_G98lk", 609)),
    V(W61[3], "hVxsa_G98lk", 220, None, None, frame=DEC, move="in", zoom=0.06),
    N(W61[4], "70", "лет спустя", bg_v("hVxsa_G98lk", 1205)),
    V(W61[5], "hVxsa_G98lk", 120, None, None, frame=DEC, move="in", zoom=0.06),
    V(W61[6], "BP3dkINr_iU", 38, "печать", None, move="in", zoom=0.14),
    V(W61[7], "hVxsa_G98lk", 140, None, None, frame=DEC, move="out", zoom=0.06),
]
LAST_KIND[0] = "vid"
SPEC += seq(62, [  # (13,0)
    ("word", lambda w: W(w, "ДО СОБЫТИЯ", bg_v("SD2jRHN1FEQ", 40), px=120), 3.3),
    ("vid", lambda w: V(w, "AFR56ZGTlGQ", 205, "Таганрог", None, move="in", zoom=0.1), 3.3),
    ("vid", lambda w: V(w, "hVxsa_G98lk", 110, None, None, frame=DEC, move="in", zoom=0.06), 3.3),
    ("vid", lambda w: V(w, "SD2jRHN1FEQ", 58, None, None, move="out", zoom=0.14), 3.5),
])
SPEC += seq(63, [  # последняя реплика куска — разбита на два плана (вторым V, не портрет — иначе
    # два портрета подряд), чтобы не вылезти за 4,5 с на границе с K7
    ("portrait", lambda w: P(w, "V29.jpg", "Николай I", "Крюгер, 1846", zoom=0.1), 2.4),
    ("vid", lambda w: V(w, "Uw5PmBD-y6I", 135, None, None, move="out", zoom=0.08), None),
])
Kn.HUSH = [(rep(50), 4.4), (rep(55) + 3.0 - 0.1, 0.8), (W59 - 0.1, 3.1)]
if __name__ == "__main__":
    run(6, SPEC, music="tense.mp3")
