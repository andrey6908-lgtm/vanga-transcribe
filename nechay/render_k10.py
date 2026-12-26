#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K10: Нарост осыпается; финал голосом Нечая; призыв до титров (n126-138 + хвост)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(10)

SPEC = []
SPEC += seq(126, [
    ("narost", lambda w: NAROST(w, bg_v("V001", 5796, move='in'), [], mode="osypaetsya"), 3.687),
    ("vid", lambda w: V(w, "V001", 766, None, None, move='in'), None),
    ("vid", lambda w: V(w, "V001", 773, None, None, move='in'), None),
])
SPEC += seq(127, [
    ("vid", lambda w: V(w, "V001", 2470, None, None), 2.4),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 20, None, None), 2.3),
    ("vid", lambda w: V(w, "V001", 5799, None, None, move='in'), 2.3),
    ("vid", lambda w: V(w, "V001", 780, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "V001", 787, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 5, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 13, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 21, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 29, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 37, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 45, None, None, move='in'), 0.7),
])
SPEC += seq(128, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5798), perevod=None, source=None), 1.6),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'zakarp', 'vostok_yug'}, label='страну поделят соседи'), 1.6),
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'galich', 'bukov', 'zakarp', 'vostok_yug'}, label='временно · отстроится'), 1.6),
    ("silhouette", lambda w: SILH(w, []), 1.6),
    ("vid", lambda w: V(w, "floods_carpathians_2008_oqin4Sdef-8", 150, 'катастрофа', None), 1.6),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 30, 'большая война', None, vzoom=0.5, cx=0.6, cy=0.35), 1.6),
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"]), 1.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5909), perevod=None, source=None), 1.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5802, move='in'), 'В ЗАПИСИ ЕСТЬ'), 1.5),
])
SPEC += seq(129, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4645, None, None), 2.6),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5995, move="out"), ["Путин", "Торонто", "2021", "война с Россией"]), 4.0),
    ("vid", lambda w: V(w, "V001", 5995, None, None), None),
])
SPEC += seq(130, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5805, move='in'), ['Торонто']), 2.2),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5808, move='in'), ['2021']), 2.2),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5817, move='in'), ['война с Россией']), 2.2),
    ("word", lambda w: W(w, 'единственная дата — 2012 · и ту назвал не он', bg_v("lviv_drone_ZPACtYooz0Q", 53, move='in'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 61, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 69, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 77, None, None, move='in'), 0.7),
])
SPEC += seq(131, [
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='раздела нет'), 2.4),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5823, move='in'), [2011, 2012, 2013], stop=2012, label='рубеж прошёл без катастрофы'), 2.4),
    ("word", lambda w: W(w, 'третьей мировой нет', bg_v("lviv_drone_ZPACtYooz0Q", 85, move='in'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5995, move="left"), ["2021", "короткая война"]), 3.6),
    ("vid", lambda w: V(w, "V001", 5995, None, None), None),
    ("vid", lambda w: V(w, "V001", 5826, None, None, move='in'), 2.4),
])
SPEC += seq(132, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5829, move='in'), ['2021']), 2.4),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5832, move='in'), ['короткая война']), 2.4),
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5826, move='in'), bg_v("V001", 5826, move='in'), place_l='империя', place_r='духовная держава'), 2.4),
    ("word", lambda w: W(w, 'исключают друг друга', bg_v("V001", 5835, move='in'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V012", 14.0, None, None), 2.4),
])
SPEC += seq(133, [
    ("foto", lambda w: F(w, "berdnyk_09.jpg", 'Громовица Бердник', None, zoom=0.1), 2.6),
    ("word", lambda w: W(w, 'за десять дней до гибели — съёмочная группа', bg_f("berdnyk_01.jpg", zoom=0.1), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 2375, None, None), 2.6),
    ("word", lambda w: W(w, 'отказывал во встречах после 15 июля', bg_v("V001", 55), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5841, move='in'), [2010, 2011, 2012], stop='15 июля 2011', label='15 июля 2011'), 2.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 30, None, None), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("nechay_death_2011_e8b4vifVbKQ", 50), 'РАССКАЗ ОДНОГО ЧЕЛОВЕКА · ПРОВЕРИТЬ НЕЛЬЗЯ'), 2.6),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 130, None, None), 2.6),
])
SPEC += seq(134, [
    ("vid", lambda w: V(w, "V001", 6005, None, None), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 280, None, None), 2.6),
    ("word", lambda w: W(w, 'запись не доказывает и не опровергает', bg_v("carpathians_drone_cf4IBzeZO3g", 282), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("number", lambda w: N(w, '20 лет', 'несколько минут → двадцать лет → десятки пророчеств', bg_v("lviv_drone_ZPACtYooz0Q", 93, move='in'), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 2640, None, None), 2.5),
])
SPEC += seq(135, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5795), perevod=None, source=None), 2.4),
    ("word", lambda w: W(w, 'или это сказали за него?', bg_v("V001", 5844, move='in'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5847, move='in'), '?'), 1.5),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5853, move='in'), ['ЗАГОЛОВОК ПРО МОЛЬФАРА']), 4.025),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 109, None, None, move='in'), None),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 117, None, None, move='in'), None),
])
SPEC += seq(136, [
    ("vid", lambda w: V(w, "V001", 5856, None, None, move='in'), 2.4),
    ("golos", lambda w: GD(w, bg_v("V001", 5945), 1343.913, 1348.401, gap=None, title=None), 2.1),
])
SPEC += seq(137, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5908), perevod='Нічого так не учить людину як біда', source=None), None),
])
SPEC += seq(138, [
    ("word", lambda w: W(w, 'Ничто так не учит человека, как беда', bg_v("V001", 5859, move='in'), px=72), 2.9),
])

# ---- ХВОСТ после голоса n138 (музыка тихо, ~30 с; его слово: призыв ДО титров источников) ----
# круг 15 (его слово 26.12): CTA/title/credits подряд — «три вставки подряд» на гейте; разводим
# живой распоркой (0.9-1.2с) между CTA и титром, и укорачиваем титр (был 4,0с > кэпа 2,6с титра).
_t0 = rep_end(138) + 0.3
_W = [_t0]
for _dd in [1.5, 3.0, 3.3, 1.0, 1.9]:
    _W.append(_W[-1] + _dd)
SPEC += [
    V(_W[0], "V001", 5918, None, None),
    W(_W[1], "Это сказал он? Или это сказали за него?", bg_v("V001", 5918, dark=0.5), px=68),
    CTA(_W[2], bg_v("carpathians_drone_cf4IBzeZO3g", 100),
        text1="ПОДПИШИТЕСЬ", text2="разбираем, что звучит в записи на самом деле", text3=""),
    V(_W[3], "carpathians_drone_cf4IBzeZO3g", 110, None, None, move="out"),
    T(_W[4], "Расшифровка машинная, на слух не сверена", "данные о войне на дату выпуска", bg_v("V001", 5918)),
    CR(_W[5], [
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
