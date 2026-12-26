#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — К8 «Гулящий год» (блок 8 timeline.json): раскадровка RASKADROVKA_K8_K11.md, реплики 86-99.
Правки координатора 26.12 (третий лист): 2020_moskva_pustaya (ARAB NEWS, курьеры «Яндекс.Еда») убран
ПОЛНОСТЬЮ — логотип был виден даже после кропа (Кен-Бёрнс zoom крадёт только к концу плана, не с начала).
Вместо неё — 2020_moskva_pustaya_02 (K2-156 день/AFP, K2-157 ночь/без знака), не больше 3 планов по 2 с
суммарно; остальные проходные планы — настоящие вetted-фото (катушка/куранты/полки/телевизор, без лого),
без искусственных «фотошков-заполнителей» между ними — TR/NC/D/SEARCH/LUPA просто держат кадр дольше
(его слово 26.12: гейт вставок ≤33% для К8 сознательно снят, kino_gates=0 — блок про сайты/склейку
документов по смыслу гуще обычного). Кроп логотипов — через vzoom (статический, с 0-й секунды плана),
не zoom (Кен-Бёрнс). Козлов на фоне иконостаса — vzoom=1.6 к лицу, ≤2,5 с. GOLOS 5 bg — K2-490, катушка
(второй файл), K4-166 Сходня (платформа/табличка)."""
from plan import *
from kino_extra import SEARCH, LUPA, GOLOSFLASH

init(8)
# кроп через vzoom (vid_at() применяет его как статический множитель с кадра 0 — не Кен-Бёрнс zoom)
CROP.update({"AFP02": dict(vzoom=1.4, cx=0.40, cy=0.60)})
def afp(): return crop("AFP02")

SPEC = []

# ── 86 (2.2 с): «У этого года есть точный адрес» — телевизор (настоящее фото)
t86 = repl(86, [None])
SPEC += [F(t86[0], "televizor_komnata_05.jpg", "телевизор", "2012", zoom=0.16, move="in")]

# ── 87 (18.1 с): K2-390 толпа у раки (рамка ТВ) → K2-387 Козлов (рамка, кроп на лицо от иконостаса) → TR (долго, ≥4 с)
t87 = repl(87, [3.0, 2.5, None])
SPEC += [
    V(t87[0], "golos__QO73MoSI3wQ", 2440, "Первый канал", "«Подлинная история жизни святой Матроны» · 2012",
      frame="Первый канал · 2012"),
    V(t87[1], "golos__QO73MoSI3wQ", 2390, "протоиерей Максим Козлов", "настоятель храма при МГУ",
      vzoom=1.6, cy=0.42),
    TR(t87[2], tracks=[("Малахова", (200, 60, 56)), ("слова из книги", (120, 120, 124)), ("диктор", (60, 120, 200))],
       bg=bg_v("video_2_pokrovskii", 1060, dark=0.85), title="слова сходятся?"),
]

# ── 88 ГОЛОС 4 (2.9 с): «И якобы назвала цифру 2017» — число вспыхивает поверх G()
t88 = repl(88, [None])
SPEC += [
    GOLOSFLASH(t88[0], "golos_04.mp3", bg=[(0.0, bg_v("video_2_pokrovskii", 1065, dark=0.4))],
               flash="2017", flash_at=1.3, flash_dur=1.3, kto="диктор фильма", god="Первый канал · 2012", win=2.6),
]

# ── 89 (6.7 с): те же три дорожки, шов на стыке (краснеет, имена расходятся) → «якобы»
t89 = repl(89, [1.2, 3.0, None])
SPEC += [
    F(t89[0], "kuranty_novyj_god_06.jpg", None, None, zoom=0.08, move="in"),
    TR(t89[1], tracks=[("Малахова", (200, 60, 56)), ("слова из книги", (120, 120, 124)), ("диктор", (60, 120, 200))],
       bg=bg_v("video_2_pokrovskii", 1060, dark=0.85), seam=1.6),
    W(t89[2], "якобы", bg_v("video_2_pokrovskii", 1065, dark=0.85)),
]

# ── 90 (5.85 с): запись Малаховой — катушки, «без склейки»
t90 = repl(90, [2.6, 1.5, None])
SPEC += [
    F(t90[0], "katushka_07.jpg", "Антонина Малахова", "запись радио «Радонеж»", zoom=0.12, move="in"),
    W(t90[1], "без склейки", bg_f("katushka_07.jpg", dark=0.65)),
    F(t90[2], "katushka_04.jpg", None, None, zoom=0.1, move="out"),
]

# ── 91 ГОЛОС 5 (11.9 с): K2-490 (слайды Москвы 1950-х) → катушка (второй файл) → K4-166 Сходня (платформа/табличка)
t91 = repl(91, [None])
SPEC += [
    G(t91[0], "golos_05.mp3", kto="Антонина Малахова", god="радио «Радонеж»", win=9.0,
      bg=[(0.0, bg_v("moscow_1950s_tram", 300, **crop("RFE"))), (4.0, bg_f("katushka_04.jpg")),
          (7.5, bg_v("shodnya_station", 140))]),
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
    LUPA(t93[0], bg_f("polki_magazina_01.jpg", dark=0.6), "god2017_kp.png", [BOX_DATE_KP], cap="kp.ua · 4 января 2017"),
    F(t93[1], "kuranty_novyj_god_04.jpg", "куранты", "31 декабря", zoom=0.12, move="in"),
]

# ── 94 (10.7 с): лупа едет к заголовку ezoterik (2-я и последняя подача) → счётчик 2017→2019
BOX_ADDR = box_px((0.0, 0.0, 1.0, 0.045), (1920, 1150))
BOX_HEAD_EZ = box_px((0.26, 0.25, 0.74, 0.29), (1920, 1150))
t94 = repl(94, [2.5, 2.0, 2.8, None])
SPEC += [
    LUPA(t94[0], bg_f("polki_magazina_02.jpg", dark=0.6), "god2017_2019_ezoterik.png", [BOX_ADDR, BOX_HEAD_EZ], cap="ezoterik-page.com · 27.10.2016"),
    NC(t94[1], [2017, 2019], bg_v("video_2_pokrovskii", 1065, dark=0.75), mode="step"),
    F(t94[2], "kuranty_novyj_god_05.jpg", None, None, zoom=0.07, move="in"),
    W(t94[3], "ушёл", bg_f("kuranty_novyj_god_05.jpg", dark=0.6)),
]

# ── 95 (13.8 с): fedpress → «Москва · 2020» (K2-156, AFP, кроп vzoom) → счётчик 2020→2022→2025→2027 со сканами
t95 = repl(95, [2.2, 2.0, 1.5, 1.5, 1.5, 1.5, 1.5, None])
SPEC += [
    D(t95[0], "god2020_fedpress.png", "fedpress.ru", "ноябрь 2019", bg_v("video_2_pokrovskii", 1060, dark=0.6)),
    V(t95[1], "2020_moskva_pustaya_02", 10, "Москва", "2020", **afp()),
    NC(t95[2], [2020, 2022], bg_v("video_2_pokrovskii", 1065, dark=0.75), mode="step"),
    D(t95[3], "god2022_ura.png", "ura.news", "февраль 2022", bg_v("video_2_pokrovskii", 1065, dark=0.6)),
    F(t95[4], "katushka_08.jpg", None, None, zoom=0.07, move="in"),
    NC(t95[5], [2025, 2027], bg_v("video_2_pokrovskii", 1060, dark=0.75), mode="step"),
    D(t95[6], "god2025_ria.png", "ria.ru", "2025", bg_v("video_2_pokrovskii", 1060, dark=0.6)),
    F(t95[7], "katushka_02.jpg", None, None, zoom=0.07, move="in"),
]

# ── 96 (2.6 с): «Одна фраза. Шесть разных лет.» — шесть лет в ряд
t96 = repl(96, [None])
SPEC += [
    NC(t96[0], [2017, 2019, 2020, 2022, 2025, 2027], bg_v("video_2_pokrovskii", 1065, dark=0.8), mode="all",
       bottom="без войны все умрёте"),
]

# ── 97 (13.4 с): плашка 78.ru → строка поиска «0» → «Москва · 2020» ночь (K2-157, без знака)
t97 = repl(97, [3.0, 2.0, 2.0, 3.0, None])
SPEC += [
    F(t97[0], "polki_magazina_01.jpg", None, None, zoom=0.07, move="in", word_="78.ru · 22 ноября 2023", t_word=0.3),
    SEARCH(t97[1], bg_v("video_2_pokrovskii", 1060, dark=0.7), query="2017 2019 2020 2022 2025 2027", result="совпадений: 0", alt=True),
    V(t97[2], "2020_moskva_pustaya_02", 45, "Москва", "2020"),
    F(t97[3], "katushka_05.jpg", None, None, zoom=0.07, move="out"),
    V(t97[4], "video_2_pokrovskii", 1065, None, None, dark=0.2),
]

# ── 98 (11.2 с): «цифр нет» словом → ТВ-рамка без звука (отдельный короткий повтор) → двор монастыря
t98 = repl(98, [1.2, 2.0, 3.8, None])
SPEC += [
    N(t98[0], "0", "цифр нет", bg_v("video_2_pokrovskii", 1065, dark=0.75)),
    V(t98[1], "golos__QO73MoSI3wQ", 2405, None, None, frame="Первый канал · 2012 · 40:02", vzoom=1.7, cy=0.42),
    V(t98[2], "video_2_pokrovskii", 1060, "Покровский монастырь", "наши дни"),
    V(t98[3], "video_2_pokrovskii", 1065, "Покровский монастырь", "очередь"),
]

# ── 99 (3.6 с): «перо» дописывает строку — титр обложки книги (фото уже показано дважды в К5/К6)
t99 = repl(99, [None])
SPEC += [
    F(t99[0], "kniga1993_oblozhka_titr.jpg", pen_text="…и назвала год", t_pen=0.4, zoom=0.08, move="in"),
]

if __name__ == "__main__":
    run(8, SPEC)
