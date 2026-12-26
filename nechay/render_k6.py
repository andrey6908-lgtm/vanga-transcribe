#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K6: Вторая запись: темп ниже, крест с красной тканью (n61-80)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
from plan import *
init(6)

SPEC = []
SPEC += seq(61, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4560, 'вторая запись · «фильм второй» · 2009', None), 3.0),
    ("number", lambda w: N(w, '5:30', 'пять с половиной минут', bg_v("moliar_1992_JmhCntzcJCA", 4565), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V014", 5, None, None), 2.6),
    ("word", lambda w: W(w, 'первые две минуты — текст, которого в фильме нет', bg_v("moliar_1992_JmhCntzcJCA", 4570), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 5890, None, None), 2.6),
    ("doc", lambda w: D(w, "S043_proza_karasev_2009zapis.png", 'Проза.ру', 'перевод Карасёва · 29.08.2009', bg_v("moliar_1992_JmhCntzcJCA", 5890)), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("moliar_1992_JmhCntzcJCA", 5890), 'НЕ ПОЗЖЕ АВГУСТА 2009'), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4575, None, None), 2.6),
    ("title", lambda w: T(w, 'Одна копия', 'не позднее августа 2009 · статус: вероятно', bg_v("moliar_1992_JmhCntzcJCA", 4578)), 3.0),
])
SPEC += seq(62, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4568, None, None), 2.7),
])
SPEC += seq(63, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4572), perevod='держави нема', source=None), None),
])
SPEC += seq(64, [
    ("word", lambda w: W(w, 'Государства нет', bg_v("moliar_1992_JmhCntzcJCA", 4576), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("moliar_1992_JmhCntzcJCA", 4576), 'В ЗАПИСИ ЕСТЬ · одна копия'), 2.4),
    ("doc", lambda w: D(w, "S003_pravdaif_2008zapis.png", 'газета', '«лучшей Рады не будет»', bg_v("moliar_1992_JmhCntzcJCA", 4576)), 2.6),
])
SPEC += seq(65, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4596), perevod=None, source='голос спрашивающего подкладом'), 2.2),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 5, 'Янукович · 2010', None), 2.2),
])
SPEC += seq(66, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4599), perevod='Яка там різниця? Хто би не був', source=None), None),
])
SPEC += seq(67, [
    ("word", lambda w: W(w, 'Какая разница, кто бы ни был', bg_v("moliar_1992_JmhCntzcJCA", 4603), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 90, None, None), 2.2),
    ("word", lambda w: W(w, 'старых прогонят · молодые встанут · лучше не станет', bg_v("yanukovich_2010_JRFbBNnaalk", 95), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
])
SPEC += seq(68, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4607), perevod='Ми ще до апогея біди не дійшли', source=None), None),
])
SPEC += seq(69, [
    ("word", lambda w: W(w, 'Мы ещё не дошли до вершины беды', bg_v("moliar_1992_JmhCntzcJCA", 4610), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
])
SPEC += seq(70, [
    ("doc", lambda w: D(w, "S043_proza_karasev_2009zapis.png", 'Проза.ру', '29.08.2009 · «будет в семь раз хуже»', bg_v("moliar_1992_JmhCntzcJCA", 4610)), 3.0),
    ("pechat", lambda w: PECH(w, bg_v("moliar_1992_JmhCntzcJCA", 4610), 'В ЗВУКЕ НЕ НАЙДЕНО'), 2.7),
])
SPEC += seq(71, [
    ("vid", lambda w: V(w, "hutsul_village_hERTTBfjrqA", 60, None, None), 2.0),
    ("vid", lambda w: V(w, "V001", 585, None, None), 2.0),
    ("vid", lambda w: V(w, "hutsul_village_hERTTBfjrqA", 120, None, None), 2.0),
])
SPEC += seq(72, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4640, None, None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4642), perevod=None, source=None), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 30, None, None), 2.4),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 100, None, None), 2.4),
    ("word", lambda w: W(w, 'будет флаг · трезубец будет висеть', bg_v("moliar_1992_JmhCntzcJCA", 4644), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.1),
])
SPEC += seq(73, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4645), perevod='Україна не буде справжня', source=None), None),
])
SPEC += seq(74, [
    ("word", lambda w: W(w, 'Украина не будет настоящей', bg_v("moliar_1992_JmhCntzcJCA", 4648), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("moliar_1992_JmhCntzcJCA", 4648), 'В ЗАПИСИ ЕСТЬ · одна копия'), 2.6),
    ("golos", lambda w: GD(w, bg_v("moliar_1992_JmhCntzcJCA", 4650), 726.23, 741.036, gap=(730.6718, 736.5942), title='неразборчиво'), 2.6),
    ("word", lambda w: W(w, 'каждая религия, каждое государство — через кровь · войнами', bg_v("moliar_1992_JmhCntzcJCA", 4650), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "maidan_2014_OhWa4SW-prY", 120, '2014', None), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4655, None, None), 2.0),
])
SPEC += seq(75, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4660), perevod=None, source='голос подкладом'), 2.4),
    ("word", lambda w: W(w, 'чтобы один народ воцарился над остальными', bg_v("moliar_1992_JmhCntzcJCA", 4662), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("silhouette", lambda w: SILH(w, []), 2.4),
])
SPEC += seq(76, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4667), perevod='Але то теж не буде', source=None), None),
])
SPEC += seq(77, [
    ("word", lambda w: W(w, 'Но и этого не будет', bg_v("moliar_1992_JmhCntzcJCA", 4670), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.5),
])
SPEC += seq(78, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4673), perevod='Людина мислить, а Бог крестить', source=None), None),
])
SPEC += seq(79, [
    ("word", lambda w: W(w, 'человек предполагает, а Бог располагает', bg_v("moliar_1992_JmhCntzcJCA", 4676), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.1),
    ("pechat", lambda w: PECH(w, bg_v("moliar_1992_JmhCntzcJCA", 4676), 'В ЗАПИСИ ЕСТЬ · машина слышит неуверенно'), 2.1),
])
SPEC += seq(80, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4680, None, None), 2.6),
    ("word", lambda w: W(w, 'какие враги · какой народ — не сказано', bg_v("moliar_1992_JmhCntzcJCA", 4682), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 140, 'флаг и трезубец — давно государственные', None), 2.6),
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='страна уже есть'), 2.6),
    ("word", lambda w: W(w, 'настоящей, по его мерке, ещё не стала', bg_v("yanukovich_2010_JRFbBNnaalk", 140), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 5895, None, None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5883), perevod=None, source=None), 2.5),
])
if __name__ == "__main__":
    run(6, SPEC, music="calm.mp3")
