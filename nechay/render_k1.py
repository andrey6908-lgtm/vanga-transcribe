#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K1: ПЕРВАЯ МИНУТА (n1-9) — Путин 2026 и эхо слов Нечая, бешеная динамика
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
from plan import *
init(1)

SPEC = []
SPEC += seq(1, [
    ("vid", lambda w: V(w, "putin_july_2026_Zo5h2GkFr2g", 2, 'конец июля 2026', None, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 1.6),
    ("doc", lambda w: D(w, "putin_polskieradio_2026.png", 'Polskie Radio', '26.07.2026', bg_v("putin_july_2026_Zo5h2GkFr2g", 2)), 1.4),
    ("doc", lambda w: D(w, "putin_ukrpravda_2026.png", 'Українська правда', '26.07.2026', bg_v("putin_july_2026_Zo5h2GkFr2g", 2)), 1.4),
    ("doc", lambda w: D(w, "putin_espreso_2026.png", 'Еспресо', '27.07.2026', bg_v("putin_july_2026_Zo5h2GkFr2g", 2.5)), 1.4),
    ("vid", lambda w: V(w, "putin_july_2026_Zo5h2GkFr2g", 20, None, None), 1.6),
    ("word", lambda w: W(w, 'ПОЛЬШЕ · ВЕНГРИИ · РУМЫНИИ', bg_v("putin_july_2026_Zo5h2GkFr2g", 30), px=72), 1.6),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 5, None, None), 1.4),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 40, None, None), 1.4),
    ("vid", lambda w: V(w, "V001", 5811, None, None), 1.4),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'zakarp', 'galich', 'bukov'}, label=None), 1.6),
    ("vid", lambda w: V(w, "V001", 5815, None, None), 1.4),
])
SPEC += seq(2, [
    ("vid", lambda w: V(w, "V001", 2440, None, None), 1.6),
    ("vid", lambda w: V(w, "V001", 1805, None, None), 1.4),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 10, 'Верхний Ясенов', None), 1.4),
    ("title", lambda w: T(w, 'Михаил Нечай', 'мольфар', bg_v("verkhniy_yasenov_PJLunPfyVB8", 30)), 1.6),
    ("vid", lambda w: V(w, "V001", 1400, None, None), 1.4),
    ("vid", lambda w: V(w, "V001", 740, None, None), 1.4),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 60, None, None), 1.6),
    ("vid", lambda w: V(w, "V001", 560, None, None), 1.4),
    ("vid", lambda w: V(w, "V001", 2600, None, None), 1.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 20, None, None), 1.6),
    ("number", lambda w: N(w, '2011', '2011 · убит во время приёма', bg_v("nechay_death_2011_e8b4vifVbKQ", 40), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 1.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 60, None, None), 1.4),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 100, None, None), 1.6),
])
SPEC += seq(3, [
    ("vid", lambda w: V(w, "V001", 5793, None, None), 1.5),
    ("word", lambda w: W(w, 'РАЗДЕЛ', bg_v("V001", 5793), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("word", lambda w: W(w, 'ВРАГ САМ СЕБЕ', bg_v("maidan_2014_OhWa4SW-prY", 40), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("word", lambda w: W(w, 'ВОЙНА', bg_v("war_tech_column_Q9I0RlxaqhA", 10), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("vid", lambda w: V(w, "V001", 5800, None, None), 1.6),
    ("golos", lambda w: GD(w, bg_v("V001", 5800), 40.11, 50.333, gap=None, title=None), 2.0),
])
SPEC += seq(4, [
    ("pechat", lambda w: PECH(w, bg_v("V001", 5800), '?'), 1.2),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5884), ['Путин', 'Война с Россией', '2021', 'Торонто']), 7.5),
])
SPEC += seq(5, [
    ("vid", lambda w: V(w, "V001", 1, None, None, evt_sfx=[(0.05, "rustle.wav", Kn.SFX_VOL)]), 1.8),
    ("title", lambda w: T(w, '«Мудрость карпатского мольфара»', 'Ярослав Яковлев', bg_v("V001", 10)), 1.7),
    ("vid", lambda w: V(w, "V001", 540, None, None), 1.7),
    ("number", lambda w: N(w, '12', '12 тем · последняя — «Пророчество»', bg_v("V001", 3420), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("vid", lambda w: V(w, "V001", 3870, None, None), 1.7),
    ("doc", lambda w: D(w, "S001_unian_2008.png", 'УНИАН', '12.04.2008', bg_v("V001", 3870)), 1.7),
    ("number", lambda w: N(w, 'март 2008', 'диск продавали · март 2008', bg_v("V001", 30), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 40), 'СНЯТО НЕ ПОЗЖЕ 2008'), 1.8),
    ("vid", lambda w: V(w, "V001", 5000, None, None), 1.8),
])
SPEC += seq(6, [
    ("golos", lambda w: GD(w, bg_v("V001", 5795), 78.786, 90.446, gap=None, title=None), 2.6),
    ("okna4", lambda w: OKNA4(w, [('V001', 5795.0), ('V004', 10.0), ('V011', 20.0), ('V015', 5.0)]), 2.4),
    ("word", lambda w: W(w, 'НА СЛУХ НЕ СВЕРЯЛИ', bg_v("V001", 5795), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("golos", lambda w: GD(w, bg_v("V001", 5802), 78.786, 90.446, gap=(82.284, 86.948), title='неразборчиво'), 2.2),
    ("vid", lambda w: V(w, "V001", 5800, None, None), 2.0),
])
SPEC += seq(7, [
    ("okna4", lambda w: OKNA4(w, [("V001", 5811.0), ("V004", 1761.0), ("V011", 188.0), ("V012", 5.0)], sub="это нарезки одного фильма"), 5.0),
    ("vid", lambda w: V(w, "V012", 10, 'ЧУЖИЕ СУБТИТРЫ', None), 2.3),
    ("vid", lambda w: V(w, "V011", 30, None, None), 2.3),
    ("word", lambda w: W(w, 'свидетель один: плёнка', bg_v("V001", 3), px=72, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.3),
    ("vid", lambda w: V(w, "V001", 12, None, None), 2.5),
    ("vid", lambda w: V(w, "V001", 5400, None, None), 2.5),
])
SPEC += seq(8, [
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5793), bg_v("V001", 5400), place_l=None, place_r=None), 3.4),
    ("vid", lambda w: V(w, "V001", 2500, None, None), 2.4),
    ("word", lambda w: W(w, 'где кончаются его слова и начинаются чужие', bg_v("carpathians_drone_cf4IBzeZO3g", 40), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 60, None, None), 2.0),
])
SPEC += seq(9, [
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['В ЗАПИСИ', 'ДОПИСАЛИ', 'ПРОИЗОШЛО']), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5793), 'В ЗАПИСИ ЕСТЬ'), 2.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5793), 'В ЗАПИСИ НЕТ'), 1.8),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5792), perevod=None, source=None), 1.6),
])
if __name__ == "__main__":
    run(1, SPEC, music="tense.mp3")
