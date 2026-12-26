#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K1: ПЕРВАЯ МИНУТА (n1-9) — Путин 2026 и эхо слов Нечая, бешеная динамика
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(1)

SPEC = []
SPEC += seq(1, [
    ("vid", lambda w: V(w, "putin_july_2026_Zo5h2GkFr2g", 2, 'конец июля 2026', None, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 1.6),
    ("doc", lambda w: D(w, "putin_ukrpravda_2026_view.png", 'Украинская правда', '26.07.2026', bg_v("carpathians_drone_cf4IBzeZO3g", 8, move='in'), box=box_px((400, 145, 1160, 300), (1600, 900))), 1.4),
    ("doc", lambda w: D(w, "putin_espreso_2026_view.png", 'Еспресо', '27.07.2026', bg_v("carpathians_drone_cf4IBzeZO3g", 8), box=box_px((280, 370, 1030, 560), (1600, 900))), 1.4),
    ("vid", lambda w: V(w, "putin_july_2026_Zo5h2GkFr2g", 20, None, None), 1.6),
    ("word", lambda w: W(w, 'ПОЛЬШЕ · ВЕНГРИИ · РУМЫНИИ', bg_v("putin_july_2026_Zo5h2GkFr2g", 30), px=72), 1.6),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 5, None, None), 1.4),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 40, None, None), 1.4),
    ("vid", lambda w: V(w, "V001", 5793, None, None, move='in'), 1.4),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'zakarp'}, label=None), 1.6),
    ("vid", lambda w: V(w, "V001", 5815, None, None), 1.4),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 20, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 32, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 44, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 56, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 68, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 80, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 92, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 104, None, None, move='in'), 0.7),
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
    ("number", lambda w: N(w, '2011', '2011 · убит во время приёма', bg_v("nechay_death_2011_e8b4vifVbKQ", 25), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 1.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 60, None, None), 1.4),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 100, None, None), 1.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 116, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 128, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 140, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 152, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 164, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 176, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 188, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 200, None, None, move='in'), 0.7),
])
SPEC += seq(3, [
    ("vid", lambda w: V(w, "V001", 5860, None, None), 1.5),
    ("word", lambda w: W(w, 'РАЗДЕЛ', bg_v("V001", 5799, move='left'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("word", lambda w: W(w, 'ВРАГ САМ СЕБЕ', bg_v("maidan_2014_OhWa4SW-prY", 135, vzoom=0.8, cy=0.22), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("word", lambda w: W(w, 'ВОЙНА', bg_v("war_tech_column_Q9I0RlxaqhA", 10, vzoom=0.5, cx=0.6, cy=0.35), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("vid", lambda w: V(w, "V001", 5900, None, None), 1.6),
    ("golos", lambda w: GD(w, bg_v("V001", 5905), 40.11, 50.333, gap=None, title=None), 1.8),
])
SPEC += seq(4, [
    ("narost", lambda w: NAROST(w, bg_v("V001", 5886, move="in"), ['Путин']), 1.9),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5889, move="out"), ['Путин', 'Война с Россией']), 1.7),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5891, move="left"), ['Путин', 'Война с Россией', '2021']), 1.7),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5894, move="right"), ['Путин', 'Война с Россией', '2021', 'Торонто']), 1.7),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 12, None, None, vzoom=0.5, cx=0.6, cy=0.35), 1.3),
    ("pechat", lambda w: PECH(w, bg_v("carpathians_drone_cf4IBzeZO3g", 120), 'ЧТО ИЗ ЭТОГО ПРАВДА?'), 1.1),
    ("vid", lambda w: V(w, "V001", 745, None, None), 1.0),
])
SPEC += seq(5, [
    ("vid", lambda w: V(w, "V001", 1, None, None, evt_sfx=[(0.05, "rustle.wav", Kn.SFX_VOL)]), 1.8),
    ("title", lambda w: T(w, '«Мудрость карпатского мольфара»', 'Ярослав Яковлев', bg_v("V001", 34)), 1.7),
    ("vid", lambda w: V(w, "V001", 540, None, None), 1.7),
    ("number", lambda w: N(w, '12', '12 тем · последняя — «Пророчество»', bg_v("V001", 3420), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
    ("vid", lambda w: V(w, "V001", 3870, None, None), 1.7),
    ("doc", lambda w: D(w, "S001_unian_2008_view.png", 'УНИАН', '12.04.2008', bg_v("carpathians_drone_cf4IBzeZO3g", 212, move='left'), box=None), 1.7),
    ("number", lambda w: N(w, 'март 2008', 'диск продавали · март 2008', bg_v("V001", 30), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 40), 'СНЯТО НЕ ПОЗЖЕ 2008'), 1.8),
    ("vid", lambda w: V(w, "V001", 5000, None, None), 1.8),
])
SPEC += seq(6, [
    ("golos", lambda w: GD(w, bg_v("V001", 5805, move='in'), 78.786, 90.446, gap=None, title=None), 2.6),
    ("okna4", lambda w: OKNA4(w, [('V001', 5795.0), ('V004', 10.0), ('V011', 20.0), ('V015', 5.0)]), 2.4),
    ("word", lambda w: W(w, 'НА СЛУХ НЕ СВЕРЯЛИ', bg_v("V001", 5808, move='out'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("golos", lambda w: GD(w, bg_v("V001", 5814, move='right'), 78.786, 90.446, gap=(82.284, 86.948), title='неразборчиво'), 2.2),
    ("okna4", lambda w: OKNA4(w, [("V001", 5811.0), ("V004", 1761.0), ("V011", 188.0), ("V012", 5.0)], sub="это нарезки одного фильма"), 5.0),
])
SPEC += seq(7, [
    # ПРОВЕРИТЬ строка 59: okna4 без [...]: 'съезжаются в одно'
    ("vid", lambda w: V(w, "V012", 10, 'ЧУЖИЕ СУБТИТРЫ', None), 2.3),
    ("vid", lambda w: V(w, "V011", 30, None, None), 2.3),
    ("word", lambda w: W(w, 'свидетель один: плёнка', bg_v("V001", 35), px=72, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.3),
    ("vid", lambda w: V(w, "V001", 36, None, None), 2.5),
    ("vid", lambda w: V(w, "V001", 5400, None, None), 2.5),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 224, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 236, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 248, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 260, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 272, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 284, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 3, None, None, move='right'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 15, None, None, move='out'), 0.7),
])
SPEC += seq(8, [
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5990), bg_v("carpathians_drone_cf4IBzeZO3g", 50), place_l=None, place_r=None), 3.4),
    ("vid", lambda w: V(w, "V001", 2500, None, None), 2.4),
    ("word", lambda w: W(w, 'где кончаются его слова и начинаются чужие', bg_v("carpathians_drone_cf4IBzeZO3g", 40), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 60, None, None), 2.0),
])

# n9: порядок явно задан координатором в RASKADROVKA.tsv (его слово 26.12, круг 8) — plashki -> vid ->
# pechat -> vid -> pechat -> okno; НЕ через seq()/altorder() (тот бы переставил иначе), прямое repl()
W9 = repl(9, [3.2, 1.2, 1.6, 1.0, 1.4, 1.4])
SPEC += [
    PLASHKI(W9[0], bg_v("carpathians_drone_cf4IBzeZO3g", 40), ["В ЗАПИСИ", "ДОПИСАЛИ", "ПРОИЗОШЛО"]),
    V(W9[1], "V001", 5990, None, None),
    PECH(W9[2], bg_v("V001", 2520), "В ЗАПИСИ ЕСТЬ"),
    V(W9[3], "verkhniy_yasenov_PJLunPfyVB8", 100, None, None),
    PECH(W9[4], bg_v("V012", 12), "В ЗАПИСИ НЕТ"),
    OKNO(W9[5], bg_v("V001", 5792), perevod=None, source=None),
]
LAST_KIND[0] = "okno"

if __name__ == "__main__":
    run(1, SPEC, music="tense.mp3")
