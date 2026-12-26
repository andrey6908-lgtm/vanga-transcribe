#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K6: Вторая запись: темп ниже, крест с красной тканью (n61-80)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(6)

SPEC = []
SPEC += seq(61, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4560, 'вторая запись · «фильм второй» · 2009', None), 3.0),
    ("number", lambda w: N(w, '5:30', 'пять с половиной минут', bg_v("moliar_1992_JmhCntzcJCA", 4565), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "V014", 5, None, None), 2.6),
    ("word", lambda w: W(w, 'первые две минуты — текст, которого в фильме нет', bg_v("moliar_1992_JmhCntzcJCA", 4570), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 5890, None, None), 2.6),
    ("doc", lambda w: D(w, "S043_proza_karasev_2009zapis_view.png", 'Проза.ру', 'перевод Карасёва · 29.08.2009', bg_v("verkhniy_yasenov_PJLunPfyVB8", 87, move='out'), box=None), 2.757),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 87, None, None), 0.243),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 99, move='right'), 'НЕ ПОЗЖЕ АВГУСТА 2009'), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4575, None, None), 2.6),
    ("title", lambda w: T(w, 'Одна копия', 'не позднее августа 2009 · статус: вероятно', bg_v("moliar_1992_JmhCntzcJCA", 4578)), 2.186),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 111, None, None, move='out'), 0.814),
])
SPEC += seq(62, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4568, None, None), 2.7),
])
SPEC += seq(63, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4572), perevod='держави нема', source=None), None),
])
SPEC += seq(64, [
    ("word", lambda w: W(w, 'Государства нет', bg_v("moliar_1992_JmhCntzcJCA", 4576), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 549, move='left'), 'В ЗАПИСИ ЕСТЬ · одна копия'), 2.4),
    ("doc", lambda w: D(w, "S003_pravdaif_2008zapis_view.png", 'газета', '«лучшей Рады не будет»', bg_v("V001", 549), box=None), 2.6),
    ("vid", lambda w: V(w, "V001", 563, None, None, move='in'), 0.7),
])
SPEC += seq(65, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4596), perevod=None, source=None), 2.2),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 5, 'Янукович · 2010', None), 2.2),
])
SPEC += seq(66, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4599), perevod='Яка там різниця? Хто би не був', source=None), None),
])
SPEC += seq(67, [
    ("word", lambda w: W(w, 'Какая разница, кто бы ни был', bg_v("moliar_1992_JmhCntzcJCA", 4603), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 90, None, None), 2.2),
    ("word", lambda w: W(w, 'старых прогонят · молодые встанут · лучше не станет', bg_v("yanukovich_2010_JRFbBNnaalk", 95), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
    ("vid", lambda w: V(w, "V001", 577, None, None, move='left'), 0.7),
])
SPEC += seq(68, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4607), perevod='Ми ще до апогея біди не дійшли', source=None), None),
])
SPEC += seq(69, [
    ("word", lambda w: W(w, 'Мы ещё не дошли до вершины беды', bg_v("moliar_1992_JmhCntzcJCA", 4610), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.0),
    ("vid", lambda w: V(w, "V001", 591, None, None, move='in'), 0.7),
])
SPEC += seq(70, [
    ("doc", lambda w: D(w, "S043_proza_karasev_2009zapis_view.png", 'Проза.ру', '29.08.2009 · «будет в семь раз хуже»', bg_v("V001", 605, move='left'), box=None), 2.595),
    ("vid", lambda w: V(w, "V001", 605, None, None), 0.405),
    ("pechat", lambda w: PECH(w, bg_v("V001", 619, move='in'), 'В ЗВУКЕ НЕ НАЙДЕНО'), 2.7),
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
    ("pechat", lambda w: PECH(w, bg_v("V001", 633, move='left'), 'В ЗАПИСИ ЕСТЬ · одна копия'), 2.6),
    ("golos", lambda w: GD(w, bg_v("moliar_1992_JmhCntzcJCA", 4650), 722.73, 737.536, gap=(727.1718, 733.0942), title='неразборчиво'), 2.6),
    ("word", lambda w: W(w, 'каждая религия, каждое государство — через кровь · войнами', bg_v("V001", 647, move='in'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "maidan_2014_OhWa4SW-prY", 120, '2014', None, vzoom=0.8, cy=0.22), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4655, None, None), 2.0),
])
SPEC += seq(75, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4660), perevod=None, source=None), 2.4),
    ("word", lambda w: W(w, 'чтобы один народ воцарился над остальными', bg_v("moliar_1992_JmhCntzcJCA", 4662), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("silhouette", lambda w: SILH(w, []), 2.4),
])
SPEC += seq(76, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4667), perevod='Але то теж не буде', source=None), None),
])
SPEC += seq(77, [
    ("word", lambda w: W(w, 'Но и этого не будет', bg_v("moliar_1992_JmhCntzcJCA", 4670), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.5),
    ("vid", lambda w: V(w, "V001", 661, None, None, move='left'), 0.7),
])
SPEC += seq(78, [
    ("okno", lambda w: OKNO(w, bg_v("moliar_1992_JmhCntzcJCA", 4673), perevod='Людина мислить, а Бог крестить', source=None), None),
])
SPEC += seq(79, [
    ("word", lambda w: W(w, 'человек предполагает, а Бог располагает', bg_v("moliar_1992_JmhCntzcJCA", 4676), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.1),
    ("pechat", lambda w: PECH(w, bg_v("V001", 675, move='in'), 'В ЗАПИСИ ЕСТЬ · машина слышит неуверенно'), 2.1),
    ("vid", lambda w: V(w, "V001", 689, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "V001", 703, None, None, move='in'), 0.7),
])
SPEC += seq(80, [
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 4680, None, None), 2.6),
    ("word", lambda w: W(w, 'какие враги · какой народ — не сказано', bg_v("moliar_1992_JmhCntzcJCA", 4682), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 140, 'флаг и трезубец — давно государственные', None), 2.6),
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='страна уже есть'), 2.6),
    ("word", lambda w: W(w, 'настоящей, по его мерке, ещё не стала', bg_v("V001", 717, move='left'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("vid", lambda w: V(w, "moliar_1992_JmhCntzcJCA", 5895, None, None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5883), perevod=None, source=None), 2.5),
])
if __name__ == "__main__":
    run(6, SPEC, music="calm.mp3")
