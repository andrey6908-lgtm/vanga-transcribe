#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K3: Карта рвётся — главный сквозной ход (n22-36)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(3)
SHORT_MERGED.update(set())   # круг 16: реплики короче 0,6с — рисует предыдущая

SPEC = []
SPEC += seq(22, [
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='Украина'), 2.5),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5811), perevod=None, source=None), 2.5),
    ("vid", lambda w: V(w, "V012", 8, None, None), 2.5),
])
SPEC += seq(23, [
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'zakarp'}, label='Закарпатье · половина'), 2.0),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 30, 'Ужгород', None), 1.8),
    ("word", lambda w: W(w, '«мадярам і чехам»', bg_v("V001", 5812), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.8),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5856, move='out'), 'СЛОВА „ВЕНГРИЯ“ В ЗАПИСИ НЕТ'), 1.7),
])
SPEC += seq(24, [
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'zakarp'}, label='Галичина'), 1.0),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 120, 'Львов', None), 0.9),
])
SPEC += seq(25, [
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'vostok_yug', 'zakarp'}, label='Восток и юг'), 1.7),
    ("vid", lambda w: V(w, "odesa_drone_LJjR50j1784", 100.0, 'Одесса', None), 1.7),
    ("word", lambda w: W(w, '«Східна і південна»', bg_v("V001", 5819), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.7),
])
SPEC += seq(26, [
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='Буковина'), 1.7),
    ("foto", lambda w: F(w, "map_romania_1930_06.jpg", 'этническая карта Буковины · 1930', None, zoom=0.14), 1.7),
])
SPEC += seq(27, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5825), perevod='як і було вже панування таке', source=None), None),
])
SPEC += seq(28, [
    ("word", lambda w: W(w, 'Как уже и было такое господство', bg_v("V001", 5827), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.5),
])
SPEC += seq(29, [
    ("okno", lambda w: OKNO(w, bg_v("V004", 1770), perevod='панування', source=None), None),
])
SPEC += seq(30, [
    ("karta", lambda w: KUA(w, mode="versii", versii=[("половина · треть", {"zakarp"}), ("юг · центр", {"vostok_yug"}), ("+ Киев к востоку", {"vostok_yug"}), ("Северная Буковина", {"bukov"})]), 4.8),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 88, None, None, move='in'), None),
    ("vid", lambda w: V(w, "V004", 1774.0, None, None), None),
])
SPEC += seq(31, [
    ("karta", lambda w: KUA(w, mode="versii", versii=[('юг · центр', {'galich', 'bukov', 'vostok_yug', 'zakarp'}), ('+ Киев', {'galich', 'bukov', 'vostok_yug', 'zakarp'}), ('Северная Буковина', {'galich', 'bukov', 'vostok_yug', 'zakarp'})]), 2.784),
    ("vid", lambda w: V(w, "V004", 1772.0, None, None), None),
    ("vid", lambda w: V(w, "V004", 1774.0, None, None), None),
    ("vid", lambda w: V(w, "V004", 1776.0, None, None), None),
    ("pechat", lambda w: PECH(w, bg_v("carpathians_drone_cf4IBzeZO3g", 96, move='left'), 'В ЗАПИСИ НЕТ'), 2.5),
])
SPEC += seq(32, [
    ("word", lambda w: W(w, 'Венгрия · мадярам · Чехия · чехам · Румыния · румынам', bg_v("V001", 5813), px=56), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5814), perevod=None, source=None), 2.6),
    ("foto", lambda w: F(w, "map_czechoslovakia_1930_03.jpg", 'Подкарпатская Русь · карта 1920-х', None, zoom=0.12), 2.6),
    ("foto", lambda w: F(w, "map_poland_1930_07.jpg", 'атлас Ромера · 1934', None, zoom=0.12), 2.6),
    ("foto", lambda w: F(w, "map_romania_1930_03.jpg", 'Румыния · 1930', None, zoom=0.12), 2.6),
    ("number", lambda w: N(w, '1930', 'родился в 1930 · другие границы', bg_f("map_poland_1930_05.png", zoom=0.1), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='возврат к старой карте'), 2.6),
    ("vid", lambda w: V(w, "V001", 5859, None, None, move='left'), 2.6),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 40, None, None), 2.5),
])
SPEC += seq(33, [
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 45, 'Ужгород · сегодня', None), 1.6),
    ("vid", lambda w: V(w, "lviv_drone_ZPACtYooz0Q", 200, 'Львов · сегодня', None), 1.6),
    ("vid", lambda w: V(w, "odesa_drone_LJjR50j1784", 120, 'Одесса · сегодня', None), 1.6),
    ("number", lambda w: N(w, '20', 'почти 20 лет', bg_v("carpathians_drone_cf4IBzeZO3g", 200), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 1.6),
    ("pechat", lambda w: PECH(w, bg_v("carpathians_drone_cf4IBzeZO3g", 104, move='in'), 'РАЗДЕЛА НЕТ'), 2.4),
    ("word", lambda w: W(w, 'ни Польша · ни Венгрия · ни Румыния', bg_v("carpathians_drone_cf4IBzeZO3g", 104), px=72), 2.3),
])
# лист K3 26.12 18:30: peter_madar (НОВИНИ LIVE) покрыт ПЛИТКОЙ водяных знаков по всему кадру — кропом не убрать, фото Мадяра в архиве нет → дрон Ужгорода с той же подписью
SPEC += seq(34, [
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 10, 'Ужгород', None), 2.4),
    ("word", lambda w: W(w, 'язык · школы · культура', bg_v("uzhhorod_drone_INYiFNM5BTQ", 12), px=72), 2.4),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 60, 'Ужгород · ноябрь 2026 · Петер Мадяр', None), 2.6),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 95, None, None), 2.4),
    ("number", lambda w: N(w, 'июнь · ноябрь 2026', 'договорённости с Киевом · июнь и ноябрь 2026', bg_v("uzhhorod_drone_INYiFNM5BTQ", 95), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 130, None, None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("uzhhorod_drone_INYiFNM5BTQ", 130), 'О ПЕРЕДАЧЕ ЗЕМЛИ РЕЧИ НЕТ'), 2.4),
    ("vid", lambda w: V(w, "uzhhorod_drone_INYiFNM5BTQ", 50, None, None), 2.4),
])
SPEC += seq(35, [
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='восток и юг'), 2.4),
    ("vid", lambda w: V(w, "crimea_2014b_fmxPY5rUWBs", 30, 'Крым · февраль 2014', None), 2.2),
    ("vid", lambda w: V(w, "crimea_2014b_fmxPY5rUWBs", 90, None, None), 2.2),
    ("word", lambda w: W(w, 'в записи нет ни слова о войне', bg_v("carpathians_drone_cf4IBzeZO3g", 112, move='left'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("word", lambda w: W(w, 'дат нет', bg_v("carpathians_drone_cf4IBzeZO3g", 112), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='Польша · Россия · Румыния'), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5818), perevod=None, source=None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5862, move='right'), 'В ЗАПИСИ: ОДНА ИЗ СТОРОН'), 2.4),
])
SPEC += seq(36, [
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5862, move='right'), bg_v("V001", 5862, move='right'), place_l='в записи', place_r='сегодня'), 2.3),
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5820), bg_v("uzhhorod_drone_INYiFNM5BTQ", 55), place_l=None, place_r=None), 2.3),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5831), perevod=None, source=None), 2.0),
])
if __name__ == "__main__":
    run(3, SPEC, music="mystery.mp3")
