#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K2: Голос Нечая впервые полноценно; прижизненные интервью (n10-21)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(2)

SPEC = []
SPEC += seq(10, [
    ("vid", lambda w: V(w, "V001", 575, None, None), 2.4),
    ("vid", lambda w: V(w, "V001", 760, None, None), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5792), perevod=None, source=None), 2.4),
    ("vid", lambda w: V(w, "V001", 5817, None, None, move='in'), 1.8),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 27, None, None, move='right'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 39, None, None, move='out'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 51, None, None, move='right'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 63, None, None, move='out'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 75, None, None, move='right'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 87, None, None, move='out'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 99, None, None, move='right'), 0.7),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 111, None, None, move='out'), 0.7),
])
SPEC += seq(11, [
    ("vid", lambda w: V(w, "V001", 5970, None, None), 2.0),
    ("golos", lambda w: GD(w, bg_v("V001", 5975), 136.909, 140.457, gap=None, title=None), 2.3),
])
SPEC += seq(12, [
    ("word", lambda w: W(w, '«ми йдемо вниз, генофонд вимирає»', bg_v("V001", 5980), px=72), None),
])
SPEC += seq(13, [
    ("pechat", lambda w: PECH(w, bg_v("V001", 5820, move='out'), 'В ЗАПИСИ ЕСТЬ'), 2.3),
    ("vid", lambda w: V(w, "V001", 549, None, None, move='left'), 0.7),
])
SPEC += seq(14, [
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 120, None, None), 2.6),
    ("vid", lambda w: V(w, "hutsul_village_hERTTBfjrqA", 20, None, None), 2.6),
    ("vid", lambda w: V(w, "V001", 563, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "V001", 577, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "V001", 591, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "V001", 605, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "V001", 619, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "V001", 633, None, None, move='left'), 0.7),
    ("vid", lambda w: V(w, "V001", 647, None, None, move='in'), 0.7),
    ("vid", lambda w: V(w, "V001", 661, None, None, move='left'), 0.7),
])
SPEC += seq(15, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5803), perevod=None, source=None), 2.4),
    ("word", lambda w: W(w, '«і Україна»', bg_v("V001", 5823, move='left'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5826, move='right'), 'В ЗАПИСИ ЕСТЬ'), 1.6),
])
SPEC += seq(16, [
    ("doc", lambda w: D(w, "S001_unian_2008_view.png", 'УНИАН', '12.04.2008 · «парламент лучше не будет»', bg_v("V001", 5829, move='in'), box=None), 2.378),
    ("vid", lambda w: V(w, "V001", 675, None, None, move='in'), None),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5832, move='out'), 'ВОЙНЫ НЕТ · РАЗДЕЛА НЕТ'), 2.5),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 40, '2007', None), 2.5),
    ("doc", lambda w: D(w, "S003_pravdaif_2008zapis_view.png", 'pravda.if.ua', 'запись ноября 2008 · «родова карма»', bg_v("V001", 689, move='left'), box=None), 2.378),
    ("vid", lambda w: V(w, "V001", 689, None, None), None),
    ("foto", lambda w: F(w, "molfar_nechay_03.png", None, None, zoom=0.12), 2.5),
    ("word", lambda w: W(w, 'со времён князя Владимира · виноват не власть, а народ', bg_f("molfar_nechay_03.png", zoom=0.12), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.5),
    ("vid", lambda w: V(w, "V001", 2450, None, None), 2.5),
    ("vid", lambda w: V(w, "V001", 3450, None, None), 2.5),
    ("word", lambda w: W(w, 'счастливое государство?', bg_v("V001", 3455), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 3.0),
])
SPEC += seq(17, [
    ("word", lambda w: W(w, '«ще не пора»', bg_v("V001", 3460), px=90), None),
])
SPEC += seq(18, [
    ("word", lambda w: W(w, 'Ещё не время', bg_v("V001", 703, move='in'), px=90), 1.1),
    ("vid", lambda w: V(w, "V001", 717, None, None, move='left'), 0.7),
])
SPEC += seq(19, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5844, move='out'), ['ВОЙНА', 'РАЗДЕЛ', 'РОССИЯ-ВРАГ']), 3.0),
    ("doc", lambda w: D(w, "S001_unian_2008_view.png", '', None, bg_v("V001", 703), box=None), 2.6),
    ("vid", lambda w: V(w, "V001", 4212, None, None), 2.6),
    ("foto", lambda w: F(w, "gutsulshchyna_01.jpg", 'Гуцульщина', None, zoom=0.1), 2.6),
    ("vid", lambda w: V(w, "V001", 1175, None, None), 2.6),
])
SPEC += seq(20, [
    ("golos", lambda w: GD(w, bg_v("V001", 731, move='in'), 206.167, 227.524, gap=None, title=None), 3.0),
    ("doc", lambda w: D(w, "S002_report_2010_view.png", '«Репортер»', '09.02.2010', bg_v("V001", 731), box=None), 2.6),
    ("doc", lambda w: D(w, "S003_pravdaif_2008zapis_view.png", '', None, bg_v("V001", 752, move='right'), box=None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5840), perevod=None, source=None), 2.6),
    ("vid", lambda w: V(w, "V014", 10, 'вторая запись · 2009', None), 2.6),
    ("golos", lambda w: GD(w, bg_v("V001", 5845), 206.167, 227.524, gap=(212.5741, 221.1169), title='неразборчиво'), 2.6),
    ("vid", lambda w: V(w, "V001", 5847, None, None, move='left'), 2.6),
    ("word", lambda w: W(w, 'каждое слово — по четырём копиям', bg_v("V001", 5850, move='right'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
])
SPEC += seq(21, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5930), perevod=None, source=None), 2.6),
    ("word", lambda w: W(w, '«сімдесят вісім»', bg_v("V001", 5932), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.8),
    ("number", lambda w: N(w, '1930', 'родился в феврале 1930', bg_v("V001", 5935), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.2),
    ("foto", lambda w: F(w, "molfar_nechay_05.jpg", None, None, zoom=0.12), 2.6),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 90, None, None), 2.6),
    ("vid", lambda w: V(w, "V001", 2372, None, None), 2.6),
    ("vid", lambda w: V(w, "V001", 5853, None, None, move='in'), 2.4),
    ("vid", lambda w: V(w, "V001", 5942, None, None), 2.2),
])
if __name__ == "__main__":
    run(2, SPEC, music="inception.mp3")
