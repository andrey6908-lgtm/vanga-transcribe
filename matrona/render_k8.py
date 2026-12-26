#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — К8 «Гулящий год» (блок 8 timeline.json): раскадровка RASKADROVKA_K8_K11.md, реплики 86-99.
Самый быстрый блок: кадр 1,5-2,5 с, щелчки, музыка ритмичная. Правки координатора 26.12 (первый лист не
принят): Козлов суммарно ≤5,5 с в рамке ТВ, TR виден ≥4 с, K2-159 (2020_moskva_pustaya) кроп ARAB NEWS
и не дольше 2 с за показ, video_2_pokrovskii НЕ использовать на 1250-1061 (там дети — запрещено, в этом
диапазоне не всё безопасно — видел на листе детей даже на 1240-1250; используем только проверенные 1060-1069/1062-1063/1064-1065), kniga_1993 обложка — третий показ, заменена на титр
kniga1993_oblozhka_titr.jpg (как у К11/125). Дыры фото теперь отобраны: televizor_komnata_05.jpg,
kuranty_novyj_god_04.jpg — настоящие фото вместо запасных кода; foto:staruha_u_okna не берём (бюджет
занят другим куском) — bg golos_05 заменён на K2-490 (moscow_1950s_tram)."""
from plan import *
from kino_extra import SEARCH, LUPA, GOLOSFLASH

init(8)
CROP.update({"ARAB_NEWS": dict(zoom=0.22, cx=0.36, cy=0.64)})
def arab(): return crop("ARAB_NEWS")

SPEC = []

# ── 86 (2.2 с): «У этого года есть точный адрес» — телевизор (теперь настоящее фото, отбор прошёл)
t86 = repl(86, [None])
SPEC += [F(t86[0], "televizor_komnata_05.jpg", "телевизор", "2012", zoom=0.16, move="in")]

# ── 87 (18.1 с): K2-390 толпа у раки (рамка ТВ) → K2-387 Козлов (рамка, кратко) → TR (видимые ≥4 с)
t87 = repl(87, [3.0, 2.5, 4.0, 3.2, 1.8, None])
SPEC += [
    V(t87[0], "golos__QO73MoSI3wQ", 2440, "Первый канал", "«Подлинная история жизни святой Матроны» · 2012",
      frame="Первый канал · 2012"),
    V(t87[1], "golos__QO73MoSI3wQ", 2390, "протоиерей Максим Козлов", "настоятель храма при МГУ"),
    TR(t87[2], tracks=[("Малахова", (200, 60, 56)), ("слова из книги", (120, 120, 124)), ("диктор", (60, 120, 200))],
       bg=bg_v("video_2_pokrovskii", 1066, dark=0.85), title="слова сходятся?"),
    V(t87[3], "2020_moskva_pustaya", 20, None, None, **arab()),
    V(t87[4], "2020_moskva_pustaya", 50, None, None, **arab()),
    V(t87[5], "2020_moskva_pustaya", 24, None, None, **arab()),
]

# ── 88 ГОЛОС 4 (2.9 с): «И якобы назвала цифру 2017» — число вспыхивает поверх G()
t88 = repl(88, [None])
SPEC += [
    GOLOSFLASH(t88[0], "golos_04.mp3", bg=[(0.0, bg_v("video_2_pokrovskii", 1060, dark=0.4))],
               flash="2017", flash_at=1.3, flash_dur=1.3, kto="диктор фильма", god="Первый канал · 2012", win=2.6),
]

# ── 89 (6.7 с): те же три дорожки, шов на стыке (краснеет, имена расходятся) → «якобы»
t89 = repl(89, [1.0, 2.2, 2.0, None])
SPEC += [
    V(t89[0], "2020_moskva_pustaya", 26, None, None, **arab()),
    TR(t89[1], tracks=[("Малахова", (200, 60, 56)), ("слова из книги", (120, 120, 124)), ("диктор", (60, 120, 200))],
       bg=bg_v("video_2_pokrovskii", 1062, dark=0.85), seam=1.6),
    W(t89[2], "якобы", bg_v("video_2_pokrovskii", 1063, dark=0.85)),
    V(t89[3], "2020_moskva_pustaya", 48, None, None, **arab()),
]

# ── 90 (5.85 с): запись Малаховой — катушки, «без склейки»
t90 = repl(90, [2.6, 1.5, None])
SPEC += [
    F(t90[0], "katushka_07.jpg", "Антонина Малахова", "запись радио «Радонеж»", zoom=0.12, move="in"),
    W(t90[1], "без склейки", bg_f("katushka_07.jpg", dark=0.65)),
    F(t90[2], "katushka_04.jpg", None, None, zoom=0.1, move="out"),
]

# ── 91 ГОЛОС 5 (11.9 с): кровать в музее / Сходня / катушка / К2-490 (замена «старухи у окна» — её бюджет занят)
t91 = repl(91, [None])
SPEC += [
    G(t91[0], "golos_05.mp3", kto="Антонина Малахова", god="радио «Радонеж»", win=9.0,
      bg=[(0.0, bg_v("video_2_pokrovskii", 460)), (3.0, bg_v("shodnya_station", 0)),
          (6.0, bg_f("katushka_04.jpg")), (9.0, bg_v("moscow_1950s_tram", 300))]),
]

# ── 92 (3.0 с): «Года нет» — строка поиска
t92 = repl(92, [0.7, None])
SPEC += [
    V(t92[0], "golos__mirHommAkz8", 110, None, None, dark=0.3),
    SEARCH(t92[1], bg_v("golos__mirHommAkz8", 112, dark=0.75), query="2017 · без войны", result="совпадений: 0"),
]

# ── 93 (4.7 с): лупа на дату kp.ua (2-я и последняя подача) → куранты (настоящее фото)
BOX_DATE_KP = box_px((0.41, 0.33, 0.50, 0.37), (1920, 1150))
t93 = repl(93, [1.8, None])
SPEC += [
    LUPA(t93[0], bg_v("2020_moskva_pustaya", 20, dark=0.65, **arab()), "god2017_kp.png", [BOX_DATE_KP], cap="kp.ua · 4 января 2017"),
    F(t93[1], "kuranty_novyj_god_04.jpg", "куранты", "31 декабря", zoom=0.12, move="in"),
]

# ── 94 (10.7 с): лупа едет к заголовку ezoterik (2-я и последняя подача) → счётчик 2017→2019
BOX_ADDR = box_px((0.0, 0.0, 1.0, 0.045), (1920, 1150))
BOX_HEAD_EZ = box_px((0.26, 0.25, 0.74, 0.29), (1920, 1150))
t94 = repl(94, [2.2, 1.8, 2.5, 1.8, None])
SPEC += [
    LUPA(t94[0], bg_v("2020_moskva_pustaya", 24, dark=0.65, **arab()), "god2017_2019_ezoterik.png", [BOX_ADDR, BOX_HEAD_EZ], cap="ezoterik-page.com · 27.10.2016"),
    NC(t94[1], [2017, 2019], bg_v("video_2_pokrovskii", 1065, dark=0.75), mode="step"),
    V(t94[2], "2020_moskva_pustaya", 52, None, None, **arab()),
    V(t94[3], "2020_moskva_pustaya", 32, None, None, **arab()),
    V(t94[4], "2020_moskva_pustaya", 34, None, None, **arab()),
]

# ── 95 (13.8 с): fedpress → K2-159 (кроп ARAB NEWS, ≤2 с, один раз) → счётчик 2020→2022→2025→2027 со сканами
t95 = repl(95, [1.8, 1.5, 1.0, 0.9, 1.0, 1.0, 0.9, 1.0, 1.0, 0.9, 1.0, None])
SPEC += [
    D(t95[0], "god2020_fedpress.png", "fedpress.ru", "ноябрь 2019", bg_v("video_2_pokrovskii", 1061, dark=0.6)),
    V(t95[1], "2020_moskva_pustaya", 28, "Москва", "2020", **arab()),
    NC(t95[2], [2020], bg_v("video_2_pokrovskii", 1062, dark=0.75)),
    V(t95[3], "2020_moskva_pustaya", 36, None, None, **arab()),
    NC(t95[4], [2022], bg_v("video_2_pokrovskii", 1064, dark=0.75)),
    D(t95[5], "god2022_ura.png", "ura.news", "февраль 2022", bg_v("video_2_pokrovskii", 1064, dark=0.6)),
    V(t95[6], "2020_moskva_pustaya", 38, None, None, **arab()),
    NC(t95[7], [2025], bg_v("video_2_pokrovskii", 1067, dark=0.75)),
    D(t95[8], "god2025_ria.png", "ria.ru", "2025", bg_v("video_2_pokrovskii", 1067, dark=0.6)),
    V(t95[9], "2020_moskva_pustaya", 40, None, None, **arab()),
    NC(t95[10], [2027], bg_v("video_2_pokrovskii", 1067, dark=0.8)),
    V(t95[11], "2020_moskva_pustaya", 42, None, None, **arab()),
]

# ── 96 (2.6 с): «Одна фраза. Шесть разных лет.» — шесть лет в ряд
t96 = repl(96, [2.6, None])
SPEC += [
    NC(t96[0], [2017, 2019, 2020, 2022, 2025, 2027], bg_v("video_2_pokrovskii", 1063, dark=0.8), mode="all",
       bottom="без войны все умрёте"),
    V(t96[1], "2020_moskva_pustaya", 44, None, None, **arab()),
]

# ── 97 (13.4 с): плашка 78.ru → строка поиска «0» → живой план (без детей — безопасные секунды)
t97 = repl(97, [4.2, 1.5, 3.9, None])
SPEC += [
    V(t97[0], "video_2_pokrovskii", 1069, "монастырский двор", None, word_="78.ru · 22 ноября 2023", t_word=0.3),
    SEARCH(t97[1], bg_v("video_2_pokrovskii", 1064, dark=0.7), query="2017 2019 2020 2022 2025 2027", result="совпадений: 0", alt=True),
    V(t97[2], "video_2_pokrovskii", 1066, "монастырский двор", None),
    V(t97[3], "2020_moskva_pustaya", 46, None, None, **arab()),
]

# ── 98 (11.2 с): «цифр нет» словом → ТВ-рамка без звука (отдельный короткий повтор) → двор монастыря
t98 = repl(98, [0.9, 2.0, 3.8, 1.2, None])
SPEC += [
    W(t98[0], "цифр нет", bg_v("video_2_pokrovskii", 1068, dark=0.75)),
    V(t98[1], "golos__QO73MoSI3wQ", 2405, None, None, frame="Первый канал · 2012 · 40:02"),
    V(t98[2], "video_2_pokrovskii", 1060, "Покровский монастырь", "наши дни"),
    V(t98[3], "video_2_pokrovskii", 1065, "Покровский монастырь", "очередь"),
    V(t98[4], "2020_moskva_pustaya", 48, None, None, **arab()),
]

# ── 99 (3.6 с): «перо» дописывает строку — титр обложки книги (фото уже показано дважды в К5/К6)
t99 = repl(99, [None])
SPEC += [
    F(t99[0], "kniga1993_oblozhka_titr.jpg", pen_text="…и назвала год", t_pen=0.4, zoom=0.08, move="in"),
]

if __name__ == "__main__":
    run(8, SPEC)
