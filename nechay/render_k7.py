#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K7: Год 2012 отрывается от лица; календарь (n81-96)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
from plan import *
init(7)

SPEC = []
SPEC += seq(81, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5883), perevod=None, source=None), 2.6),
    ("number", lambda w: N(w, '2012', '2012', bg_v("V001", 5884), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.8),
    ("word", lambda w: W(w, 'вы об этом ничего не знаете?', bg_v("V001", 5885), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.8),
])
SPEC += seq(82, [
    ("vid", lambda w: V(w, "V001", 5886, None, None), 1.9),
])
SPEC += seq(83, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5887), perevod='Знаю', source=None), None),
])
SPEC += seq(84, [
    ("word", lambda w: W(w, 'всемирная катастрофа', bg_v("V001", 5890), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
    ("word", lambda w: W(w, 'страшные катаклизмы', bg_v("war_tech_column_Q9I0RlxaqhA", 25), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
    ("vid", lambda w: V(w, "floods_carpathians_2008_oqin4Sdef-8", 100, None, None), 2.0),
])
SPEC += seq(85, [
    ("okno", lambda w: OKNO(w, bg_v("V011", 270), perevod='зірветься третя світова', source=None), None),
])
SPEC += seq(86, [
    ("word", lambda w: W(w, 'Сорвётся третья мировая', bg_v("V001", 5895), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
])
SPEC += seq(87, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5893), perevod='третя світова', source=None), None),
])
SPEC += seq(88, [
    ("pechat", lambda w: PECH(w, bg_v("V001", 5896), 'В ЗАПИСИ ЕСТЬ · 3 копии'), 2.2),
])
SPEC += seq(89, [
    ("word", lambda w: W(w, 'две вещи', bg_v("V001", 5896), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.4),
])
SPEC += seq(90, [
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5884), bg_v("V001", 5896), place_l=None, place_r=None), 2.5),
    ("word", lambda w: W(w, 'год называет корреспондент', bg_v("V001", 5896), px=72, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5888), perevod=None, source=None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5889), 'ДАТУ САМ НЕ ПРОИЗНОСИЛ'), 2.0),
])
SPEC += seq(91, [
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5889), bg_v("V001", 5889), place_l='сам называет год', place_r='кивает на чужой год'), 3.0),
    ("vid", lambda w: V(w, "V012", 25, None, None), 3.0),
    ("doc", lambda w: D(w, "S013_360ru_2025.png", '360.ru', '07.10.2025', bg_v("V012", 25)), 3.0),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5891), perevod=None, source=None), 2.9),
])
SPEC += seq(92, [
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5793), [2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026], stop=2012, label='2012…'), 3.4),
    ("word", lambda w: W(w, 'всемирной катастрофы не было', bg_v("V001", 5891), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("word", lambda w: W(w, 'третьей мировой не было', bg_v("V001", 5891.5), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5892.0), 'НЕ СБЫЛОСЬ В СРОК'), 2.1),
])
SPEC += seq(93, [
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['2012']), 2.6),
    ("doc", lambda w: D(w, "S008_100m_if_2023.png", '100m.if.ua', '16.01.2023', bg_v("V001", 5892.5)), 3.0),
    ("word", lambda w: W(w, 'третья мировая — после войны в Украине', bg_v("V001", 5893.0), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5893.5), 'В ЗАПИСИ НЕТ · 2023'), 2.6),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 15, None, None), 2.6),
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 6), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5894), perevod=None, source='голос подкладом'), 2.6),
    ("word", lambda w: W(w, 'к Украине не привязана', bg_v("V001", 5894), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
])
SPEC += seq(94, [
    ("doc", lambda w: D(w, "S002_report_2010.png", '«Репортер»', '09.02.2010', bg_v("V001", 5894)), 3.0),
    ("word", lambda w: W(w, 'Ватикан скоро будет уничтожен · вернётся язычество', bg_v("V001", 5894.5), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "vatican_UqpnEniMnOI", 40, 'Ватикан · сегодня', None), 2.5),
    ("vid", lambda w: V(w, "vatican_UqpnEniMnOI", 120, None, None), 2.5),
    ("vid", lambda w: V(w, "vatican_UqpnEniMnOI", 200, None, None), 2.5),
])
SPEC += seq(95, [
    ("pechat", lambda w: PECH(w, bg_v("vatican_UqpnEniMnOI", 210), 'ВАТИКАН СТОИТ'), 1.2),
])
SPEC += seq(96, [
    ("vid", lambda w: V(w, "V001", 5950, None, None), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 150, None, None), 2.6),
    ("word", lambda w: W(w, 'слова со сроками — сроки прошли', bg_v("carpathians_drone_cf4IBzeZO3g", 160), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 5955, None, None), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5898), perevod=None, source=None), 1.5),
])
if __name__ == "__main__":
    run(7, SPEC, music="tense.mp3")
