#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K8: Три фигуры; главная фраза; передышка (n97-108)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(8)
SHORT_MERGED.update(set())   # круг 16: реплики короче 0,6с — рисует предыдущая

SPEC = []
SPEC += seq(97, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5898), perevod=None, source=None), 1.9),
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"]), 1.9),
])
SPEC += seq(98, [
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"], keep=2), 4.3),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 284, None, None, move='out'), None),
    ("vid", lambda w: V(w, "V001", 5902.0, None, None), None),
])
SPEC += seq(100, [
    ("word", lambda w: W(w, 'Третья часть', bg_v("V001", 6009, move='in'), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.3),
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"]), 2.3),
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"]), 2.3),
    ("pechat", lambda w: PECH(w, bg_v("V001", 6012, move='out'), 'ВТОРОЕ СЛОВО — НЕРАЗБОРЧИВО'), 2.3),
    ("vid", lambda w: V(w, "V001", 6015, None, None, move='left'), 2.3),
])
SPEC += seq(101, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5904), perevod=None, source=None), 2.6),
    ("vid", lambda w: V(w, "V001", 6018, None, None, move='right'), 2.6),
])
SPEC += seq(102, [
    ("golos", lambda w: GD(w, bg_v("V001", 5805, move='in'), 922.045, 926.365, gap=None, title=None), 2.2),
    ("vid", lambda w: V(w, "V001", 5808, None, None, move='out'), 2.1),
])
SPEC += seq(103, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5908), perevod='Нічого так не учить людину як біда', source=None), None),
])
SPEC += seq(104, [
    ("word", lambda w: W(w, 'Ничто так не учит человека, как беда', bg_v("V001", 5817, move='in'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.9),
])
SPEC += seq(105, [
    ("word", lambda w: W(w, 'раздел · временно', bg_v("carpathians_drone_cf4IBzeZO3g", 30), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("word", lambda w: W(w, 'катастрофа · третья часть', bg_v("carpathians_drone_cf4IBzeZO3g", 60), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("word", lambda w: W(w, 'беда · учит', bg_v("carpathians_drone_cf4IBzeZO3g", 90), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("karta", lambda w: KUA(w, mode='srastaetsya', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='страна отстроится'), 2.2),
    ("figury3", lambda w: FIG3(w, ["?", "?", "?"]), 2.2),
    ("vid", lambda w: V(w, "V001", 5912, None, None), 2.2),
])
SPEC += seq(106, [
    ("vid", lambda w: V(w, "V012", 6.0, '«Даже на карте её не будет!»', None), 3.0),
    ("word", lambda w: W(w, '…але це тимчасове явище — ОТРЕЗАНО', bg_v("V012", 14.0), px=72), 3.0),
    ("doc", lambda w: D(w, "S013_360ru_2025_full.png", '360.ru', '2025 · «на карте не будет»', bg_v("V012", 14.0), box=box_px((0, 370, 1090, 560), (1600, 5665))), 2.733),
    ("vid", lambda w: V(w, "V012", 16.0, None, None), None),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 3, move='right'), 'СТРАШНЫЙ ЗАГОЛОВОК РАСХОДИТСЯ ЛУЧШЕ'), 3.1),
])
SPEC += seq(107, [
    # его слово 26.12 (лист K8, п.15): carpathians_drone@220 — тёмный лес в тумане (часть «трёх почти
    # чёрных кадров подряд»); заменено на свежую секунду. V004@0 — самое начало файла (частый тёмный
    # интро-кадр у сырой хроники) — сдвинуто вглубь файла.
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 248, None, None), 4.0),
    ("word", lambda w: W(w, 'не прогноз с датой', bg_v("carpathians_drone_cf4IBzeZO3g", 224), px=90, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V004", 20, None, None), 2.3),
])
SPEC += seq(108, [
    ("vid", lambda w: V(w, "floods_carpathians_2008_oqin4Sdef-8", 60, 'паводок · Прикарпатье', None), 2.4),
    ("vid", lambda w: V(w, "V001", 14, None, None), 2.4),
    ("vid", lambda w: V(w, "V001", 32, None, None), 2.4),
    ("doc", lambda w: D(w, "S003_pravdaif_2008zapis_view.png", 'pravda.if.ua', 'ноябрь 2008', bg_v("verkhniy_yasenov_PJLunPfyVB8", 11, move='out'), box=None), 2.827),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 13.0, None, None), None),
    ("word", lambda w: W(w, 'наводнения — кара за вырубленные леса', bg_v("verkhniy_yasenov_PJLunPfyVB8", 11), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("number", lambda w: N(w, '12', 'молиться двенадцать ночей', bg_v("V001", 85), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 1420, None, None), 2.4),
    ("word", lambda w: W(w, 'беда приходит как счёт и как урок', bg_v("V001", 45), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 2560, None, None), 2.4),
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5823, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.2),
])
if __name__ == "__main__":
    run(8, SPEC, music="eyes.mp3")
