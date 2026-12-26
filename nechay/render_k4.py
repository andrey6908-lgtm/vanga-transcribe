#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K4: Дыра в записи видна глазами; карта срастается (n37-49)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
from plan import *
init(4)

SPEC = []
SPEC += seq(37, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5831), perevod=None, source=None), 2.6),
    ("word", lambda w: W(w, '«певне»', bg_v("V001", 5832), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.8),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5832), 'В ЗАПИСИ ЕСТЬ'), 1.8),
    ("vid", lambda w: V(w, "V001", 5833, None, None), 2.6),
])
SPEC += seq(38, [
    ("vid", lambda w: V(w, "V012", 20, '«Даже на карте её не будет!»', None), 3.0),
    ("slovo", lambda w: SLOVO(w, bg_v("V001", 5833), ['…на', '[шум]', 'її', 'не', 'буде'], gap_index=1), 3.0),
    ("golos", lambda w: GD(w, bg_v("V001", 5834), 400.522, 421.67, gap=(406.8664, 415.3256), title='неразборчиво'), 3.0),
    ("okna4", lambda w: OKNA4(w, [('V001', 5833.0), ('V004', 1836.0), ('V011', 210.0), ('V012', 22.0)]), 3.0),
    ("word", lambda w: W(w, 'по смыслу подходит «на карте» · доказать нельзя', bg_v("V001", 5834), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5835), 'ТОЧНОЙ ЦИТАТЫ НЕТ'), 3.0),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='страны в прежнем виде какое-то время не будет'), 3.4),
])
SPEC += seq(39, [
    ("vid", lambda w: V(w, "V001", 5836, None, None), None),
])
SPEC += seq(40, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5833), perevod='але це тимчасове явище', source=None), None),
])
SPEC += seq(41, [
    ("word", lambda w: W(w, 'Но это временное явление', bg_v("V001", 5835), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
])
SPEC += seq(42, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5838), perevod='збудується', source=None), None),
])
SPEC += seq(43, [
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='Отстроится'), 1.0),
])
SPEC += seq(44, [
    ("vid", lambda w: V(w, "V012", 30, None, None), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("V012", 0), 'ПОЛОВИНА ФРАЗЫ ОТРЕЗАНА'), 2.6),
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='раздел — не конец'), 2.4),
    ("word", lambda w: W(w, 'ни года · ни срока', bg_v("V012", 0), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 5840, None, None), 2.4),
])
SPEC += seq(45, [
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 8, None, None), 2.6),
    ("word", lambda w: W(w, 'война продолжается', bg_v("war_tech_column_Q9I0RlxaqhA", 12), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 250, None, None), 2.6),
    ("word", lambda w: W(w, 'конец декабря 2026 · фронт стабилизирован', bg_v("carpathians_drone_cf4IBzeZO3g", 100), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 20, None, None), 2.6),
    ("word", lambda w: W(w, 'перемирия на Новый год и Рождество', bg_v("uzhhorod_drone_INYiFNM5BTQ", 22), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("word", lambda w: W(w, 'мирных переговоров нет', bg_v("uzhhorod_drone_INYiFNM5BTQ", 22), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("number", lambda w: N(w, 'июнь 2027', 'Блумберг: не раньше июня 2027', bg_v("uzhhorod_drone_INYiFNM5BTQ", 22), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "odesa_drone_LJjR50j1784", 200, None, None), 2.6),
])
SPEC += seq(46, [
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='?'), 2.6),
    ("word", lambda w: W(w, 'временное', bg_v("odesa_drone_LJjR50j1784", 200), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V001", 5841, None, None), 2.6),
])
SPEC += seq(47, [
    ("doc", lambda w: D(w, "S010_unian_2023.png", 'УНИАН', '10.02.2023', bg_v("V001", 5841)), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5841), 'В ЗАПИСИ НЕТ · 2023'), 2.6),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 20, None, None), 2.6),
    ("doc", lambda w: D(w, "S004_tsn_2026.png", 'ТСН', '29.04.2026', bg_v("war_tech_column_Q9I0RlxaqhA", 20)), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("war_tech_column_Q9I0RlxaqhA", 20), 'В ЗАПИСИ НЕТ · 2026'), 2.6),
    ("word", lambda w: W(w, 'ни та, ни другая фраза в записи не звучит', bg_v("war_tech_column_Q9I0RlxaqhA", 20.5), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5833), perevod=None, source='голос подкладом'), 2.6),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='сказано о разделе'), 2.6),
])
SPEC += seq(48, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5833), perevod='тимчасове явище', source=None), None),
])
SPEC += seq(49, [
    ("pechat", lambda w: PECH(w, bg_v("V001", 5834.0), 'О РАЗДЕЛЕ, НЕ О ВОЙНЕ'), 3.2),
])
if __name__ == "__main__":
    run(4, SPEC, music="tense.mp3")
