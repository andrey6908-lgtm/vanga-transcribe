#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K10: Нарост осыпается; финал голосом Нечая; призыв до титров (n126-138 + хвост)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
from plan import *
init(10)

SPEC = []
SPEC += seq(126, [
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), [], mode="osypaetsya"), 4.7),
])
SPEC += seq(127, [
    ("vid", lambda w: V(w, "V001", 2470, None, None), 2.4),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 20, None, None), 2.3),
    ("vid", lambda w: V(w, "V001", 5925, None, None), 2.3),
])
SPEC += seq(128, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5798), perevod=None, source=None), 1.6),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='страну поделят соседи'), 1.6),
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='временно · отстроится'), 1.6),
    ("silhouette", lambda w: SILH(w, []), 1.6),
    ("vid", lambda w: V(w, "floods_carpathians_2008_oqin4Sdef-8", 150, 'катастрофа', None), 1.6),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 30, 'большая война', None), 1.6),
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"]), 1.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5909), perevod=None, source='голос Нечая подкладом тихо'), 1.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5909), 'В ЗАПИСИ ЕСТЬ'), 1.5),
])
SPEC += seq(129, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4645, None, None), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 35, 'флаг и трезубец', None), 2.4),
    ("word", lambda w: W(w, 'настоящей — через кровь', bg_v("moliar_1992_JmhCntzcJCA", 4650), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("silhouette", lambda w: SILH(w, []), 2.4),
])
SPEC += seq(130, [
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ["Путин", "Торонто", "2021", "война с Россией"]), 8.8),
    ("word", lambda w: W(w, 'единственная дата — 2012 · и ту назвал не он', bg_v("moliar_1992_JmhCntzcJCA", 4650), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
])
SPEC += seq(131, [
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='раздела нет'), 2.4),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5793), [2011, 2012, 2013], stop=2012, label='рубеж прошёл без катастрофы'), 2.4),
    ("word", lambda w: W(w, 'третьей мировой нет', bg_v("moliar_1992_JmhCntzcJCA", 4650), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 18, None, None), 2.4),
    ("word", lambda w: W(w, 'временное ли явление — не знает никто', bg_v("carpathians_drone_cf4IBzeZO3g", 170), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 5960, None, None), 2.4),
])
SPEC += seq(132, [
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ["2021", "короткая война"]), 4.8),
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5960), bg_v("V001", 5960), place_l='империя', place_r='духовная держава'), 2.4),
    ("word", lambda w: W(w, 'исключают друг друга', bg_v("V001", 5960), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V012", 33, None, None), 2.4),
])
SPEC += seq(133, [
    ("foto", lambda w: F(w, "berdnyk_01.jpg", 'Громовица Бердник', None, zoom=0.1), 2.6),
    ("word", lambda w: W(w, 'за десять дней до гибели — съёмочная группа', bg_f("berdnyk_01.jpg"), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 2375, None, None), 2.6),
    ("word", lambda w: W(w, 'отказывал во встречах после 15 июля', bg_v("V001", 55), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5793), [2010, 2011, 2012], stop='15 июля 2011', label='15 июля 2011'), 2.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 30, None, None), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("nechay_death_2011_e8b4vifVbKQ", 50), 'РАССКАЗ ОДНОГО ЧЕЛОВЕКА · ПРОВЕРИТЬ НЕЛЬЗЯ'), 2.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 130, None, None), 2.6),
])
SPEC += seq(134, [
    ("vid", lambda w: V(w, "V001", 5793, None, None), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 280, None, None), 2.6),
    ("word", lambda w: W(w, 'запись не доказывает и не опровергает', bg_v("carpathians_drone_cf4IBzeZO3g", 282), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("number", lambda w: N(w, '20 лет', 'несколько минут → двадцать лет → десятки пророчеств', bg_v("carpathians_drone_cf4IBzeZO3g", 282), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 2640, None, None), 2.5),
])
SPEC += seq(135, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5795), perevod=None, source=None), 2.4),
    ("word", lambda w: W(w, 'или это сказали за него?', bg_v("V001", 5796), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5796), '?'), 1.5),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['ЗАГОЛОВОК ПРО МОЛЬФАРА']), 4.8),
])
SPEC += seq(136, [
    ("vid", lambda w: V(w, "V001", 5907, None, None), 2.4),
    ("golos", lambda w: GD(w, bg_v("V001", 5908), 1349.313, 1353.801, gap=None, title=None), 2.1),
])
SPEC += seq(137, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5908), perevod='Нічого так не учить людину як біда', source=None), None),
])
SPEC += seq(138, [
    ("word", lambda w: W(w, 'Ничто так не учит человека, как беда', bg_v("V001", 5916), px=72), 2.9),
])

# ---- ХВОСТ после голоса n138 (музыка тихо, ~30 с; его слово: призыв ДО титров источников) ----
_t0 = rep_end(138) + 0.3
_W = [_t0]
for _dd in [1.5, 3.0, 5.0, 4.0]:
    _W.append(_W[-1] + _dd)
SPEC += [
    V(_W[0], "V001", 5918, None, None),
    W(_W[1], "Это сказал он? Или это сказали за него?", bg_v("V001", 5918, dark=0.5), px=68),
    CTA(_W[2], bg_v("carpathians_drone_cf4IBzeZO3g", 100)),
    T(_W[3], "Расшифровка машинная, на слух не сверена", "данные о войне на дату выпуска", bg_v("V001", 5918)),
    CR(_W[4], [
        "Источники: фильм Я. Яковлева «Мудрість карпатського мольфара» (2007/2008)",
        "и фильм второй (2009, студия «ІЄРОГЛІФ»)",
        "УНИАН · pravda.if.ua · «Репортер» · lb.ua · Проза.ру",
        "Архив УГКЦ · Факти ICTV · 100m.if.ua · znaj.ua · 360.ru · ТСН",
        "Polskie Radio · Українська правда · Еспресо",
        "аэросъёмка Ужгорода, Львова, Одессы, Карпат, Верхнего Ясенова",
        "НТК · СТБ · «Світ очима гуцулів»",
        "фото — открытые источники (Яндекс)",
    ], bg_v("V001", 10)),
]
Kn.HUSH = [(_W[0] - 0.1, 1.6)]

if __name__ == "__main__":
    run(10, SPEC, music="mystery.mp3")
