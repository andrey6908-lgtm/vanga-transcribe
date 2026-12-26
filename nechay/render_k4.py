#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K4: Дыра в записи видна глазами; карта срастается (n37-49)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(4)

SPEC = []
SPEC += seq(37, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5831), perevod=None, source=None), 2.6),
    ("word", lambda w: W(w, '«певне»', bg_v("V001", 5865, move='in'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.8),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5868, move='out'), 'В ЗАПИСИ ЕСТЬ'), 1.8),
    ("vid", lambda w: V(w, "V001", 5871, None, None, move='left'), 2.6),
])
SPEC += seq(38, [
    ("vid", lambda w: V(w, "V012", 20, '«Даже на карте её не будет!»', None), 3.0),
    ("slovo_nabor", lambda w: SLOVO(w, bg_v("V001", 5874, move='right'), ['…на', '[шум]', 'її', 'не', 'буде'], gap_index=1), 3.0),
    ("golos", lambda w: GD(w, bg_v("V001", 5877, move='in'), 399.822, 420.97, gap=(406.1664, 414.6256), title='неразборчиво'), 3.0),
    ("okna4", lambda w: OKNA4(w, [('V001', 5833.0), ('V004', 1836.0), ('V011', 210.0), ('V012', 22.0)]), 3.0),
    ("word", lambda w: W(w, 'по смыслу подходит «на карте» · доказать нельзя', bg_v("V001", 5880, move='out'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5886, move='right'), 'ТОЧНОЙ ЦИТАТЫ НЕТ'), 3.0),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'bukov', 'galich', 'zakarp'}, label='страны в прежнем виде какое-то время не будет'), 3.4),
])
SPEC += seq(39, [
    ("vid", lambda w: V(w, "V001", 5889, None, None, move='in'), None),
])
SPEC += seq(40, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5833), perevod='але це тимчасове явище', source=None), None),
])
SPEC += seq(41, [
    ("word", lambda w: W(w, 'Но это временное явление', bg_v("V001", 5892, move='out'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 206, None, None, move='out'), 0.7),
])
SPEC += seq(42, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5838), perevod='збудується', source=None), None),
])
SPEC += seq(43, [
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'vostok_yug', 'bukov', 'galich', 'zakarp'}, label='Отстроится'), 1.0),
])
SPEC += seq(44, [
    ("vid", lambda w: V(w, "V012", 30, None, None), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("V012", 0), 'ПОЛОВИНА ФРАЗЫ ОТРЕЗАНА'), 2.6),
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'vostok_yug', 'bukov', 'galich', 'zakarp'}, label='раздел — не конец'), 2.4),
    ("word", lambda w: W(w, 'ни года · ни срока', bg_v("V012", 0), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 5895, None, None, move='left'), 2.4),
])
SPEC += seq(45, [
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 8, None, None, vzoom=0.5, cx=0.6, cy=0.35), 2.6),
    ("word", lambda w: W(w, 'война продолжается', bg_v("war_tech_column_Q9I0RlxaqhA", 12, vzoom=0.5, cx=0.6, cy=0.35), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 250, None, None), 2.6),
    ("word", lambda w: W(w, 'конец декабря 2026 · фронт стабилизирован', bg_v("carpathians_drone_cf4IBzeZO3g", 100), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 20, None, None), 2.6),
    ("word", lambda w: W(w, 'перемирия на Новый год и Рождество', bg_v("uzhhorod_drone_INYiFNM5BTQ", 22), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("word", lambda w: W(w, 'мирных переговоров нет', bg_v("carpathians_drone_cf4IBzeZO3g", 218, move='right'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("number", lambda w: N(w, 'июнь 2027', 'Блумберг: не раньше июня 2027', bg_v("carpathians_drone_cf4IBzeZO3g", 218), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "odesa_drone_LJjR50j1784", 200, None, None), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 230, None, None, move='out'), 0.7),
])
SPEC += seq(46, [
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='?'), 2.6),
    ("word", lambda w: W(w, 'временное', bg_v("carpathians_drone_cf4IBzeZO3g", 242, move='right'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 5901, None, None, move='in'), 2.6),
])
SPEC += seq(47, [
    ("doc", lambda w: D(w, "S010_unian_2023_view.png", 'УНИАН', '10.02.2023', bg_v("V001", 5904, move='out'), box=None), 2.485),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 254, None, None, move='out'), 0.515),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5910, move='right'), 'В ЗАПИСИ НЕТ · 2023'), 2.6),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 20, None, None, vzoom=0.5, cx=0.6, cy=0.35), 2.6),
    ("doc", lambda w: D(w, "S004_tsn_2026_view.png", 'ТСН', '29.04.2026', bg_v("carpathians_drone_cf4IBzeZO3g", 266, move='right'), box=None), 2.485),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 266, None, None), 0.515),
    ("pechat", lambda w: PECH(w, bg_v("carpathians_drone_cf4IBzeZO3g", 278, move='out'), 'В ЗАПИСИ НЕТ · 2026'), 2.6),
    ("word", lambda w: W(w, 'ни та, ни другая фраза в записи не звучит', bg_v("carpathians_drone_cf4IBzeZO3g", 278), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5833), perevod=None, source=None), 2.6),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'bukov', 'galich', 'zakarp'}, label='сказано о разделе'), 2.6),
])
SPEC += seq(48, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5833), perevod='тимчасове явище', source=None), None),
])
SPEC += seq(49, [
    ("pechat", lambda w: PECH(w, bg_v("V001", 5913, move='in'), 'О РАЗДЕЛЕ, НЕ О ВОЙНЕ'), 3.2),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 3, None, None, move='right'), 0.7),
])
if __name__ == "__main__":
    run(4, SPEC, music="tense.mp3")
