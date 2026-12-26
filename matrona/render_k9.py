#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — К9 «Восток» (блок 9 timeline.json): раскадровка RASKADROVKA_K8_K11.md, реплики 100-109.
Правки координатора 26.12 (третий лист): 2020_moskva_pustaya убран ПОЛНОСТЬЮ (логотип виден даже после
кропа — Кен-Бёрнс zoom прятал его только к концу плана). Вместо него — 2020_moskva_pustaya_02 (AFP,
кроп через vzoom, статично с 0-й секунды) и доп. секунды уже бюджетных источников (Кремль-1960, Брюссель,
K2-269). Кроп «Первый»/AlJazeera/AP — тоже через vzoom. Шкала на 105 больше не стоит на окладе иконы —
фон заменён на затемнённый BRICS (K4-059)."""
from plan import *
from kino_extra import SEARCH, PHONE, LUPA, MAPSTARS

init(9)
Kn.PRED.update({n: 1 for n in (101, 104, 105, 106, 107, 108)})
Kn.PT.update({"Хабаровск": (135.07, 48.48), "Амур": (135.0, 48.5)})
# кроп через vzoom (статический множитель с кадра 0 — НЕ zoom Кен-Бёрнса, который крадёт только к концу плана)
CROP.update({
    "Pathe2": dict(vzoom=1.3, cx=0.40, cy=0.60),
    "Pervyi2": dict(vzoom=1.5, cx=0.38, cy=0.62),
    "AlJazeera2": dict(vzoom=1.9, cx=0.64, cy=0.32),
    "AP2": dict(vzoom=1.5, cx=0.38, cy=0.62),
    "AFP02": dict(vzoom=1.4, cx=0.40, cy=0.60),
})
def pathe(): return crop("Pathe2")
def pervyi(): return crop("Pervyi2")
def aljaz(): return crop("AlJazeera2")
def ap(): return crop("AP2")
def afp(): return crop("AFP02")
BADGE = "приписано · первоисточник не найден"

SPEC = []

# ── 100 (5.85 с): лента новостей на телефоне (реальный скан, листается) — фон Кремль 1960 (без лого)
t100 = repl(100, [2.1, 1.3, None])
SPEC += [
    PHONE(t100[0], bg_v("kremlin_moscow_1960", 20, dark=0.6, **pathe()), ["vostok_2019_grimuar.png"]),
    V(t100[1], "kremlin_moscow_1960", 25, "Кремль", "из машины · 1960", **pathe()),
    PHONE(t100[2], bg_v("kremlin_moscow_1960", 30, dark=0.6, **pathe()), ["vostok_2019_grimuar.png"], alt=True),
]

# ── 101 (11.8 с, ПРЕДСКАЗАНИЕ): карта EURASIA → Кремль 1960 → foto:poezd_vostok_amur (настоящее фото) → карта ЕС «звёзды»
t101 = repl(101, [2.4, 2.2, 2.2, 2.2, None])
SPEC += [
    M(t101[0], ok=EURASIA, wedges=[(Kn.PT["Москва"], Kn.PT["Индия"]), (Kn.PT["Москва"], Kn.PT["Китай"]),
                                    (Kn.PT["Москва"], Kn.PT["Хабаровск"])],
      glow=["Индия", "Китай", "Хабаровск"], date="карта условная", badge=BADGE, n=101),
    V(t101[1], "kremlin_moscow_1960", 45, "Кремль", "из машины · 1960", **pathe()),
    F(t101[2], "poezd_vostok_amur_03.jpg", "мост через Амур", "Транссиб", zoom=0.10, move="in"),
    MAPSTARS(t101[3], date="карта условная", label="ЕС"),
    V(t101[4], "kremlin_moscow_1960", 55, None, None, **pathe()),
]

# ── 102 (6.77 с): искали в книге 1993 / житии / расшифровках — ничего (безопасные секунды, без детей)
t102 = repl(102, [2.3, 1.1, None])
SPEC += [
    SEARCH(t102[0], bg_v("video_2_pokrovskii", 1061, dark=0.7), query="Восток · Индия · Китай · Евросоюз · лидер",
           result="совпадений: 0", lines=["в книге 1993 года", "в житии", "в расшифровках записей"]),
    V(t102[1], "2020_moskva_pustaya_02", 15, "Москва", "2020", **afp()),
    SEARCH(t102[2], bg_v("video_2_pokrovskii", 1063, dark=0.7), query="Восток · Индия · Китай · Евросоюз · лидер",
           result="совпадений: 0", lines=["в житии блаженной старицы", "в расшифровках записей"], alt=True),
]

# ── 103 (13.5 с): у каждого слова — рассказчик с именем, пятое место пустует (безопасные секунды)
t103 = repl(103, [1.2, 4.2, 2.2, 2.2, 2.0, None])
SPEC += [
    V(t103[0], "kremlin_moscow_1960", 65, None, None, **pathe()),
    NAMES(t103[1], ["Выборнова — «без войны»", "Жданова — «появится Михаил»", "Носкова — «Москву враг не тронет»",
                     "Малахова — «войны теперь не будет»"], bg_v("video_2_pokrovskii", 1065, dark=0.65),
          empty_last=True, start=0.2, step=0.9),
    V(t103[2], "kremlin_moscow_1960", 50, None, None, **pathe()),
    V(t103[3], "2020_moskva_pustaya_02", 50, "Москва", "2020"),
    V(t103[4], "kremlin_moscow_1960", 68, None, None, **pathe()),
]

# ── 104 (15.7 с, ПРЕДСКАЗАНИЕ): скан grimuar (лупа на адресной строке) → плашка riafan → шкала → ОДИН план БРИКС (≤3 с, кроп, без титров)
BOX_ADDR2 = box_px((0.0, 0.0, 1.0, 0.045), (1920, 1150))
t104 = repl(104, [2.6, 2.6, 2.6, 3.0, 2.5, 2.5, None])
SPEC += [
    LUPA(t104[0], bg_v("video_2_pokrovskii", 1065, dark=0.6), "vostok_2019_grimuar.png", [BOX_ADDR2],
         cap="grimuar.ru · 25 января 2019 · страница не сохранилась", alt=True),
    V(t104[1], "brussels_ec_building", 70, None, None, word_="riafan.ru · 18 ноября 2021", t_word=0.3, **ap()),
    SH(t104[2], points=[("янв 2019", "сайт предсказаний"), ("ноя 2021", "новостное агентство")],
       bg=bg_v("brussels_ec_building", 80, dark=0.7, **ap())),
    V(t104[3], "brics_summit_2024", 16, "саммит БРИКС", "2024", **aljaz(), n=104, badge=BADGE),
    V(t104[4], "brussels_ec_building", 95, None, None, **ap()),
    V(t104[5], "kremlin_moscow_1960", 70, None, None, **pathe()),
]

# ── 105 (9.4 с, ПРЕДСКАЗАНИЕ): третья дата краснеет (фев 2022) — фон затемнённый BRICS, НЕ икона
t105 = repl(105, [3.5, 2.5, None])
SPEC += [
    SH(t105[0], points=[("янв 2019", "сайт предсказаний"), ("ноя 2021", "новостное агентство"), ("фев 2022", "события")],
       mark=2, bg=bg_v("brics_summit_2024", 17, dark=0.78, **aljaz()), n=105, badge=BADGE),
    V(t105[1], "brussels_ec_building", 90, None, None, **ap()),
    V(t105[2], "kremlin_moscow_1960", 75, None, None, **pathe()),
]

# ── 106 (5.6 с, ПРЕДСКАЗАНИЕ): «чей он, неизвестно» — штамп поверх того же затемнённого плана БРИКС (2-й и последний показ)
t106 = repl(106, [3.0, None])
SPEC += [
    V(t106[0], "brics_summit_2024", 16, None, None, dark=0.5, **aljaz(), n=106, badge=BADGE),
    V(t106[1], "brussels_ec_building", 100, None, None, **ap()),
]

# ── 107 (7.0 с, ПРЕДСКАЗАНИЕ): «новый духовный лидер» — плашка 78.ru, башня ночью (другая секунда, кроп «Первый» везде)
t107 = repl(107, [3.2, 2.2, None])
SPEC += [
    V(t107[0], "golos__QO73MoSI3wQ", 785, "кремлёвская башня", "ночь", word_="78.ru · ноябрь 2023 · «новый духовный лидер»",
      t_word=0.3, **pervyi()),
    SH(t107[1], points=[("янв 2019", None), ("ноя 2021", None), ("фев 2022", None), ("ноя 2023", "")],
       bg=bg_v("golos__QO73MoSI3wQ", 787, dark=0.75, **pervyi()), n=107, badge=BADGE),
    V(t107[2], "golos__QO73MoSI3wQ", 789, None, None, **pervyi()),
]

# ── 108 (6.4 с, ПРЕДСКАЗАНИЕ): Евросоюз «распадётся» — «Аргументы недели», Брюссель (кроп AP везде)
t108 = repl(108, [3.0, 2.2, None])
SPEC += [
    V(t108[0], "brussels_ec_building", 60, "Брюссель", "Еврокомиссия", word_="«Аргументы недели» · декабрь 2019",
      t_word=0.3, **ap()),
    V(t108[1], "brussels_ec_building", 120, None, None, n=108, badge=BADGE, **ap()),
    V(t108[2], "brussels_ec_building", 130, None, None, **ap()),
]

# ── 109: очередь к Матроне — темп замедляется, музыка теплеет (без икон в кадре, безопасный диапазон)
t109 = repl(109, [2.4, None])
SPEC += [
    V(t109[0], "video_2_pokrovskii", 1060, "Покровский монастырь", "очередь к Матроне"),
    V(t109[1], "kremlin_moscow_1960", 85, None, None, **pathe()),
]

if __name__ == "__main__":
    run(9, SPEC)
