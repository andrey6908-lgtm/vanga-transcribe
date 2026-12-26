#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — К8 «Гулящий год» (блок 8 timeline.json): раскадровка RASKADROVKA_K8_K11.md, реплики 86-99.
Самый быстрый блок: кадр 1,5-2,5 с, щелчки, музыка ритмичная. Дыры фото (televizor_komnata, kuranty,
staruha_u_okna) не прошли отбор к моменту сборки (foto_otbor.tsv — 0 строк по этим ключам) — используются
запасные варианты по заданию: tvroom (код), N на затемн. K2-159, K2-447 вместо старухи у окна."""
from plan import *
from kino_extra import SEARCH, PHONE, LUPA, TVROOM

init(8)

SPEC = []

# ── 86 (2.2 с): «У этого года есть точный адрес» — телевизор (код, дыра televizor_komnata)
t86 = repl(86, [None])
SPEC += [TVROOM(t86[0], cap="телевизор · 2012")]

# ── 87 (18.1 с): Первый канал 2012, протоиерей Максим Козлов (больше живой хроники), три дорожки появляются
t87 = repl(87, [4.3, 4.3, 1.0, 3.6, 2.2, None])
SPEC += [
    V(t87[0], "golos__QO73MoSI3wQ", 2440, "Первый канал", "«Подлинная история жизни святой Матроны» · 2012",
      frame="Первый канал · 2012"),
    V(t87[1], "golos__QO73MoSI3wQ", 2390, "протоиерей Максим Козлов", "настоятель храма при МГУ"),
    TR(t87[2], tracks=[("Малахова", (200, 60, 56)), ("слова из книги", (120, 120, 124)), ("диктор", (60, 120, 200))],
       bg=bg_v("golos__QO73MoSI3wQ", 2400, dark=0.75), title="слова сходятся?"),
    V(t87[3], "golos__QO73MoSI3wQ", 2395, "золочёный иконостас", None),
    V(t87[4], "golos__QO73MoSI3wQ", 2398, None, None),
    V(t87[5], "golos__QO73MoSI3wQ", 2401, None, None),
]

# ── 88 ГОЛОС 4 (2.9 с): «И якобы назвала цифру 2017»
t88 = repl(88, [None])
SPEC += [
    G(t88[0], "golos_04.mp3", bg=bg_v("golos__QO73MoSI3wQ", 2400, dark=0.3), kto="диктор фильма", god="Первый канал · 2012", win=3.2),
]

# ── 89 (6.7 с): те же три дорожки, шов на стыке, «якобы»
t89 = repl(89, [1.8, 0.8, 1.0, None])
SPEC += [
    V(t89[0], "golos__QO73MoSI3wQ", 2415, "Первый канал", "2012"),
    TR(t89[1], tracks=[("Малахова", (200, 60, 56)), ("слова из книги", (120, 120, 124)), ("диктор", (60, 120, 200))],
       bg=bg_v("golos__QO73MoSI3wQ", 2420, dark=0.78), seam=1.6),
    W(t89[2], "якобы", bg_v("golos__QO73MoSI3wQ", 2420, dark=0.8)),
    V(t89[3], "golos__QO73MoSI3wQ", 2422, None, None),
]

# ── 90 (5.85 с): запись Малаховой — катушки, «без склейки»
t90 = repl(90, [2.6, 1.5, None])
SPEC += [
    F(t90[0], "katushka_07.jpg", "Антонина Малахова", "запись радио «Радонеж»", zoom=0.12, move="in"),
    W(t90[1], "без склейки", bg_f("katushka_07.jpg", dark=0.65)),
    F(t90[2], "katushka_04.jpg", None, None, zoom=0.1, move="out"),
]

# ── 91 ГОЛОС 5 (11.9 с): кровать в музее / Сходня / К2-447 (замена «старухи у окна») / катушки
t91 = repl(91, [None])
SPEC += [
    G(t91[0], "golos_05.mp3", kto="Антонина Малахова", god="радио «Радонеж»", win=9.0,
      bg=[(0.0, bg_v("video_2_pokrovskii", 460)), (3.5, bg_v("shodnya_station", 0)),
          (7.0, bg_v("golos__mirHommAkz8", 100, dark=0.2)), (9.5, bg_f("katushka_04.jpg"))]),
]

# ── 92 (3.0 с): «Года нет» — строка поиска
t92 = repl(92, [0.7, None])
SPEC += [
    V(t92[0], "golos__mirHommAkz8", 110, None, None, dark=0.3),
    SEARCH(t92[1], bg_v("golos__mirHommAkz8", 112, dark=0.75), query="2017 · без войны", result="совпадений: 0"),
]

# ── 93 (4.7 с): лупа на дату kp.ua (2-я и последняя подача) → число-дата (замена дыры «куранты»)
BOX_DATE_KP = box_px((0.41, 0.33, 0.50, 0.37), (1920, 1150))
t93 = repl(93, [1.2, 1.2, 1.8, None])
SPEC += [
    LUPA(t93[0], bg_v("2020_moskva_pustaya", 20, dark=0.65), "god2017_kp.png", [BOX_DATE_KP], cap="kp.ua · 4 января 2017"),
    V(t93[1], "2020_moskva_pustaya", 25, None, None),
    N(t93[2], "31 ДЕКАБРЯ 2016", "23:59", bg_v("2020_moskva_pustaya", 30, dark=0.7)),
    V(t93[3], "2020_moskva_pustaya", 32, None, None),
]

# ── 94 (10.7 с): лупа едет к заголовку ezoterik (2-я и последняя подача) → отбивка → счётчик 2017→2019
BOX_ADDR = box_px((0.0, 0.0, 1.0, 0.045), (1920, 1150))
BOX_HEAD_EZ = box_px((0.26, 0.25, 0.74, 0.29), (1920, 1150))
t94 = repl(94, [1.2, 2.6, 0.65, 2.7, None])
SPEC += [
    LUPA(t94[0], bg_v("2020_moskva_pustaya", 35, dark=0.65), "god2017_2019_ezoterik.png", [BOX_ADDR, BOX_HEAD_EZ], cap="ezoterik-page.com · 27.10.2016"),
    V(t94[1], "2020_moskva_pustaya", 38, "Москва", "2020"),
    NC(t94[2], [2017, 2019], bg_v("2020_moskva_pustaya", 40, dark=0.75), mode="step"),
    V(t94[3], "2020_moskva_pustaya", 42, None, None),
    V(t94[4], "2020_moskva_pustaya", 44, None, None),
]

# ── 95 (13.8 с): «потом был двадцатый» — счётчик/скан парами, разведены живым планом (ритм как К1/реплика 5)
t95 = repl(95, [1.5, 0.65, 0.8, 1.0, 0.65, 0.8, 1.0, 0.65, 0.8, 1.9, 2.0, None])
SPEC += [
    V(t95[0], "2020_moskva_pustaya", 45, "Москва", "2020"),
    NC(t95[1], [2020], bg_v("2020_moskva_pustaya", 47, dark=0.75)),
    D(t95[2], "god2020_fedpress.png", "fedpress.ru", "ноябрь 2019", bg_v("2020_moskva_pustaya", 47, dark=0.6), hold=0.65),
    V(t95[3], "2020_moskva_pustaya", 50, None, None),
    NC(t95[4], [2022], bg_v("2020_moskva_pustaya", 52, dark=0.75)),
    D(t95[5], "god2022_ura.png", "ura.news", "февраль 2022", bg_v("2020_moskva_pustaya", 52, dark=0.6)),
    V(t95[6], "2020_moskva_pustaya", 55, None, None),
    NC(t95[7], [2025], bg_v("2020_moskva_pustaya", 57, dark=0.75)),
    D(t95[8], "god2025_ria.png", "ria.ru", "2025", bg_v("2020_moskva_pustaya", 57, dark=0.6)),
    V(t95[9], "2020_moskva_pustaya", 58, None, None),
    V(t95[10], "2020_moskva_pustaya", 59, None, None),
    V(t95[11], "2020_moskva_pustaya", 53, None, None),
]

# ── 96 (2.6 с): «Одна фраза. Шесть разных лет.» — шесть лет в ряд (включая 2027)
t96 = repl(96, [1.0, None])
SPEC += [
    NC(t96[0], [2017, 2019, 2020, 2022, 2025, 2027], bg_v("2020_moskva_pustaya", 58, dark=0.8), mode="all",
       bottom="без войны все умрёте"),
    V(t96[1], "2020_moskva_pustaya", 59, None, None),
]

# ── 97 (13.4 с): плашка 78.ru → строка поиска «0» → живой план (разводит с 98)
# (страница kniga1993_stranitsa.png тут НЕ используется — у неё общий лимит показов на фильм с К1/К5/К6/К10/К11,
# бюджет уже выбран другими кусками; мысль «записи с этим годом не существует» уже несёт сам поиск=«совпадений: 0»)
t97 = repl(97, [4.2, 1.1, 4.3, None])
SPEC += [
    V(t97[0], "video_2_pokrovskii", 1250, "монастырский двор", None, word_="78.ru · 22 ноября 2023", t_word=0.3),
    SEARCH(t97[1], bg_v("video_2_pokrovskii", 1255, dark=0.7), query="2017 2019 2020 2022 2025 2027", result="совпадений: 0", alt=True),
    V(t97[2], "video_2_pokrovskii", 1255, "монастырский двор", None),
    V(t97[3], "video_2_pokrovskii", 1257, None, None),
]

# ── 98 (11.2 с): «цифр нет» словом (не страница книги — тот же лимит показов) → ТВ-рамка без звука → двор монастыря (без икон)
t98 = repl(98, [0.9, 3.8, 3.8, 1.2, None])
SPEC += [
    W(t98[0], "цифр нет", bg_v("video_2_pokrovskii", 1258, dark=0.75)),
    V(t98[1], "golos__QO73MoSI3wQ", 2405, None, None, frame="Первый канал · 2012 · 40:02"),
    V(t98[2], "video_2_pokrovskii", 1060, "Покровский монастырь", "наши дни"),
    V(t98[3], "video_2_pokrovskii", 1065, "Покровский монастырь", "очередь"),
    V(t98[4], "video_2_pokrovskii", 1068, None, None),
]

# ── 99 (3.6 с): «перо» дописывает строку (2-я и последняя подача)
t99 = repl(99, [None])
SPEC += [
    F(t99[0], "kniga_1993_02.jpg", pen_text="…и назвала год", t_pen=0.4, zoom=0.08, move="in"),
]

if __name__ == "__main__":
    run(8, SPEC)
