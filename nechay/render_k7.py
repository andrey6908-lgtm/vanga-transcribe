#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K7: Год 2012 отрывается от лица; календарь (n81-96)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(7)
SHORT_MERGED.update(set())   # круг 16: реплики короче 0,6с — рисует предыдущая

SPEC = []
SPEC += seq(81, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5883), perevod=None, source=None), 2.6),
    ("number", lambda w: N(w, '2012', '2012', bg_v("V001", 5949, move='in'), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.8),
    ("word", lambda w: W(w, 'вы об этом ничего не знаете?', bg_v("V001", 5885), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.8),
])
SPEC += seq(82, [
    ("vid", lambda w: V(w, "V001", 5952, None, None, move='out'), 1.9),
])
SPEC += seq(83, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5887), perevod='Знаю', source=None), None),
])
SPEC += seq(84, [
    ("word", lambda w: W(w, 'всемирная катастрофа', bg_v("V001", 5890), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
    ("word", lambda w: W(w, 'страшные катаклизмы', bg_v("war_tech_column_Q9I0RlxaqhA", 25, vzoom=0.5, cx=0.6, cy=0.35), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
    ("vid", lambda w: V(w, "floods_carpathians_2008_oqin4Sdef-8", 100, None, None), 2.0),
])
SPEC += seq(85, [
    ("okno", lambda w: OKNO(w, bg_v("V011", 270), perevod='зірветься третя світова', source=None), None),
])
SPEC += seq(86, [
    ("word", lambda w: W(w, 'Сорвётся третья мировая', bg_v("V001", 5955, move='left'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
])
SPEC += seq(87, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5893), perevod='третя світова', source=None), None),
])
SPEC += seq(88, [
    ("pechat", lambda w: PECH(w, bg_v("V001", 5896), 'В ЗАПИСИ ЕСТЬ · 3 копии'), 2.2),
])
SPEC += seq(89, [
    ("word", lambda w: W(w, 'две вещи', bg_v("V001", 5958, move='right'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.4),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 252, None, None, move='out'), 0.7),
])
SPEC += seq(90, [
    # его слово 26.12 (лист K7, п.9): split2 из ДВУХ одинаковых кадров лица Нечая у стены рядом —
    # правая сторона заменена на другой источник (вторая запись, moliar_1992), не дубль того же плана
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5884), bg_v("moliar_1992_JmhCntzcJCA", 4590, move='right'), place_l=None, place_r=None), 2.5),
    ("word", lambda w: W(w, 'год называет корреспондент', bg_v("V001", 5961, move='in'), px=72, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5888), perevod=None, source=None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5964, move='out'), 'ДАТУ САМ НЕ ПРОИЗНОСИЛ'), 2.0),
])
SPEC += seq(91, [
    # его слово 26.12 (п.9): то же самое — левая половина Нечай «сам называет год», правая была тем
    # же кадром с другой подписью; теперь справа другой источник («кивает на чужой год» — вторая
    # запись). Подписи ≥44 px — теперь общий минимум в caption() (см. kino.py)
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5964, move='out'), bg_v("moliar_1992_JmhCntzcJCA", 4600, move='out'), place_l='сам называет год', place_r='кивает на чужой год'), 3.0),
    ("vid", lambda w: V(w, "V012", 4.0, None, None), 3.0),
    # его слово 26.12 (п.8): carpathians_drone@260/262 — тёмный лес в тумане («360.RU 07.10.2025» на
    # тёмном фоне плохо читается); заменено на свежие (не использованные в фильме) секунды
    ("doc", lambda w: D(w, "S013_360ru_2025_full.png", '360.ru', '07.10.2025', bg_v("carpathians_drone_cf4IBzeZO3g", 168, move='right'), box=box_px((0, 370, 1090, 560), (1600, 5665))), 2.731),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 174.0, None, None), None),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5891), perevod=None, source=None), 2.9),
])
SPEC += seq(92, [
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5967, move='left'), [2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], stop=2012, label='2012…'), 3.4),
    ("word", lambda w: W(w, 'всемирной катастрофы не было', bg_v("V001", 5973, move='in'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("word", lambda w: W(w, 'третьей мировой не было', bg_v("V001", 5976, move='out'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5979, move='left'), 'НЕ СБЫЛОСЬ В СРОК'), 2.1),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 268, None, None, move='out'), 0.7),
])
SPEC += seq(93, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5982, move='right'), ['2012']), 2.6),
    ("doc", lambda w: D(w, "S008_100m_if_2023_view.png", '100m.if.ua', '16.01.2023', bg_v("V001", 5985, move='in'), box=None), 2.855),
    ("vid", lambda w: V(w, "V001", 5987.0, None, None), None),
    ("word", lambda w: W(w, 'третья мировая — после войны в Украине', bg_v("V001", 5988, move='out'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5991, move='left'), 'В ЗАПИСИ НЕТ · 2023'), 2.6),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 15, None, None, vzoom=0.5, cx=0.6, cy=0.35), 2.6),
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5994, move='right'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 6), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5894), perevod=None, source=None), 2.6),
    ("word", lambda w: W(w, 'к Украине не привязана', bg_v("V001", 5997, move='in'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
])
SPEC += seq(94, [
    ("doc", lambda w: D(w, "S002_report_2010_view.png", '«Репортер»', '09.02.2010', bg_v("V001", 6000, move='out'), box=None), 2.641),
    ("vid", lambda w: V(w, "V001", 6002.0, None, None), None),
    ("word", lambda w: W(w, 'Ватикан скоро будет уничтожен · вернётся язычество', bg_v("V001", 6003, move='left'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "vatican_UqpnEniMnOI", 40, 'Ватикан · сегодня', None), 2.5),
    ("vid", lambda w: V(w, "vatican_UqpnEniMnOI", 120, None, None), 2.5),
    ("vid", lambda w: V(w, "vatican_UqpnEniMnOI", 200, None, None), 2.5),
])
SPEC += seq(95, [
    ("pechat", lambda w: PECH(w, bg_v("vatican_UqpnEniMnOI", 210), 'ВАТИКАН СТОИТ'), 1.2),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 276, None, None, move='right'), 0.7),
])
SPEC += seq(96, [
    ("vid", lambda w: V(w, "V001", 5950, None, None), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 150, None, None), 2.6),
    ("word", lambda w: W(w, 'слова со сроками — сроки прошли', bg_v("carpathians_drone_cf4IBzeZO3g", 160), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 6006, None, None, move='right'), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5898), perevod=None, source=None), 1.5),
])
if __name__ == "__main__":
    run(7, SPEC, music="tense.mp3")
