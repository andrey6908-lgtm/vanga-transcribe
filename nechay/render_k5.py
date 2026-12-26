#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K5: Два лагеря, силуэт, список богатств (n50-60)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(5)

SPEC = []
SPEC += seq(50, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5838), perevod=None, source=None), 2.5),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 80, '2007', None), 2.5),
])
SPEC += seq(51, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5838), perevod='Вона вже і збудована була, але розпалася на два табори', source=None), None),
])
SPEC += seq(52, [
    ("word", lambda w: W(w, 'Она уже была построена, но распалась на два лагеря', bg_v("V001", 5842), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("split2", lambda w: SPLIT2(w, bg_v("elections_2007_hf0QyqIjAoU", 100), bg_v("yanukovich_2010_JRFbBNnaalk", 60), place_l=None, place_r=None), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5916, move='out'), 'В ЗАПИСИ ЕСТЬ'), 2.4),
])
SPEC += seq(53, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5846), perevod='Третя сторона так зробила', source=None), None),
])
SPEC += seq(54, [
    ("word", lambda w: W(w, 'Так сделала третья сторона', bg_v("V001", 5849), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.6),
])
SPEC += seq(55, [
    ("silhouette", lambda w: SILH(w, []), 2.6),
    ("word", lambda w: W(w, 'не названа · ни страной, ни именем', bg_v("V001", 5919, move='left'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.5),
])
SPEC += seq(56, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5850), perevod=None, source=None), 2.6),
    ("slovo_nabor", lambda w: SLOVO(w, bg_v("V001", 5922, move='right'), ['чернозём', '·', 'золото', '·', 'серебро', '·', 'уран', '·', 'газ', '·', 'нефть'], gap_index=None), 2.8),
    ("golos", lambda w: GD(w, bg_v("V001", 5855), 544.267, 567.545, gap=None, title=None), 2.6),
    ("word", lambda w: W(w, 'голос: Нечай', bg_v("V001", 5858), px=90, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5928, move='out'), 'В ЗАПИСИ ЕСТЬ'), 2.6),
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='землю делят ради того, что в ней лежит'), 2.6),
    ("silhouette", lambda w: SILH(w, []), 2.6),
    ("vid", lambda w: V(w, "V001", 5931, None, None, move='left'), 2.6),
    ("vid", lambda w: V(w, "V001", 100, None, None), 2.6),
])
SPEC += seq(57, [
    ("doc", lambda w: D(w, "S001_unian_2008_view.png", 'УНИАН', '12.04.2008', bg_v("lviv_drone_ZPACtYooz0Q", 229, move='out'), box=None), 2.21),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 229, None, None), None),
    ("word", lambda w: W(w, 'когда две партии дерутся — третья лапу наложит', bg_v("lviv_drone_ZPACtYooz0Q", 237, move='left'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.8),
    ("silhouette", lambda w: SILH(w, ["Россия", "Запад", "враги"]), 4.8),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 245, None, None, move='right'), None),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 237, None, None), None),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5865), perevod=None, source=None), 3.0),
])
SPEC += seq(58, [
    ("silhouette", lambda w: SILH(w, []), 2.4),
    ("silhouette", lambda w: SILH(w, []), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5934, move='right'), 'В ЗАПИСИ НЕТ'), 2.2),
    ("silhouette", lambda w: SILH(w, []), 2.0),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 253, None, None, move='in'), 0.7),
])
SPEC += seq(59, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5937, move='in'), ['Россия — противник', 'война']), 2.6),
    ("word", lambda w: W(w, 'два лагеря — о стране, которая уже распалась', bg_v("V001", 5943, move='left'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5946, move='right'), 'НЕ ПОЗЖЕ 2008'), 2.6),
    ("vid", lambda w: V(w, "V001", 5949, None, None, move='in'), 2.6),
    ("number", lambda w: N(w, '2008', '2008', bg_v("elections_2007_hf0QyqIjAoU", 10), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 110, None, None), 2.6),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 261, None, None, move='out'), 0.7),
])
SPEC += seq(60, [
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 20, '2007', None), 2.6),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 310, None, None), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 120, '2010', None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5871), perevod=None, source=None), 2.6),
    ("silhouette", lambda w: SILH(w, []), 2.6),
    ("vid", lambda w: V(w, "V014", 2, None, None), 2.6),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 3, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 15, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 27, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 39, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 51, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 57, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 14, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 20, None, None, move='in'), 0.7),
])
if __name__ == "__main__":
    run(5, SPEC, music="inception.mp3")
