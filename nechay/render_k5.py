#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K5: Два лагеря, силуэт, список богатств (n50-60)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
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
    ("pechat", lambda w: PECH(w, bg_v("V001", 5842), 'В ЗАПИСИ ЕСТЬ'), 2.4),
])
SPEC += seq(53, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5846), perevod='Третя сторона так зробила', source=None), None),
])
SPEC += seq(54, [
    ("word", lambda w: W(w, 'Так сделала третья сторона', bg_v("V001", 5849), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.6),
])
SPEC += seq(55, [
    ("silhouette", lambda w: SILH(w, []), 2.6),
    ("word", lambda w: W(w, 'не названа · ни страной, ни именем', bg_v("V001", 5849), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.5),
])
SPEC += seq(56, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5850), perevod=None, source='голос Нечая подкладом'), 2.6),
    ("slovo", lambda w: SLOVO(w, bg_v("V001", 5850), ['чернозём', '·', 'золото', '·', 'серебро', '·', 'уран', '·', 'газ', '·', 'нефть'], gap_index=None), 2.8),
    ("golos", lambda w: GD(w, bg_v("V001", 5855), 546.717, 569.995, gap=None, title=None), 2.6),
    ("word", lambda w: W(w, 'голос: Нечай', bg_v("V001", 5858), px=90, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5858), 'В ЗАПИСИ ЕСТЬ'), 2.6),
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='землю делят ради того, что в ней лежит'), 2.6),
    ("silhouette", lambda w: SILH(w, []), 2.6),
    ("vid", lambda w: V(w, "V001", 5862, None, None), 2.6),
    ("vid", lambda w: V(w, "V001", 100, None, None), 2.6),
])
SPEC += seq(57, [
    ("doc", lambda w: D(w, "S001_unian_2008.png", 'УНИАН', '12.04.2008', bg_v("V001", 100)), 3.0),
    ("word", lambda w: W(w, 'когда две партии дерутся — третья лапу наложит', bg_v("V001", 100), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.8),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 20, None, None), 2.8),
    ("vid", lambda w: V(w, "V001", 580, None, None), 2.8),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5865), perevod=None, source='голос подкладом'), 3.0),
])
SPEC += seq(58, [
    ("silhouette", lambda w: SILH(w, ["Россия", "Запад", "враги"]), 9.0),
    ("doc", lambda w: D(w, "S007_fakty_ictv_2022.png", 'Факти ICTV', '16.03.2022', bg_v("V001", 5865)), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5865), 'В ЗАПИСИ НЕТ'), 2.2),
])
SPEC += seq(59, [
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['Россия — противник', 'война']), 2.6),
    ("word", lambda w: W(w, 'два лагеря — о стране, которая уже распалась', bg_v("V001", 5865.5), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5870), 'НЕ ПОЗЖЕ 2008'), 2.6),
    ("vid", lambda w: V(w, "V001", 5870, None, None), 2.6),
    ("number", lambda w: N(w, '2008', '2008', bg_v("elections_2007_hf0QyqIjAoU", 10), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 110, None, None), 2.6),
])
SPEC += seq(60, [
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 20, '2007', None), 2.6),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 310, None, None), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 120, '2010', None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5871), perevod=None, source=None), 2.6),
    ("silhouette", lambda w: SILH(w, []), 2.6),
    ("vid", lambda w: V(w, "V014", 2, None, None), 2.6),
])
if __name__ == "__main__":
    run(5, SPEC, music="inception.mp3")
