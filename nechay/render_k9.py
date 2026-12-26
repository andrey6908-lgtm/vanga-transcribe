#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K9: ЛЕНТА ВРЕМЕНИ на весь блок, нарост растёт до k=1 (n109-125)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(9)
SHORT_MERGED.update(set())   # круг 16: реплики короче 0,6с — рисует предыдущая

SPEC = []
SPEC += seq(109, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5826, move='right'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.3),
])
SPEC += seq(110, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5844, move='out'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.4),
    ("foto", lambda w: F(w, "berdnyk_01.jpg", 'Громовица Бердник', None, zoom=0.12), 2.6),
    ("foto", lambda w: F(w, "berdnyk_book_02.jpg", '«Знаки карпатської магії»', None, zoom=0.12), 2.6),
    ("word", lambda w: W(w, 'полный текст книги — по ключевым словам', bg_f("berdnyk_03.jpg", zoom=0.08), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5847, move='left'), ['Путин', 'Торонто', 'раздел']), 2.4),
    ("pechat", lambda w: PECH(w, bg_f("berdnyk_book_02.jpg", zoom=0.1), 'В КНИГЕ НЕТ'), 2.4),
])
SPEC += seq(111, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5856, move='out'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 3), 2.4),
    ("vid", lambda w: V(w, "V001", 5839, 'Нечай ещё жив', None), 2.2),
    ("doc", lambda w: D(w, "S043_proza_karasev_2009zapis_view.png", 'Проза.ру', 'Карасёв · 29.08.2009', bg_v("V001", 5859, move='left'), box=None), 2.779),
    ("vid", lambda w: V(w, "V001", 5861.0, None, None), None),
    ("word", lambda w: W(w, '«Восточная и Центральная»', bg_v("V001", 5874, move='right'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='юг → центр'), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5877, move='in'), 'В ЗАПИСИ НЕТ · 2009'), 2.4),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5880, move='out'), ['Восточная и Центральная']), 2.5),
])
SPEC += seq(112, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5892, move='out'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 4), 2.2),
    ("doc", lambda w: D(w, "S015_lb_ua_2010_view.png", 'lb.ua', '10.06.2010', bg_v("V001", 5901, move='in'), box=None), 2.743),
    ("vid", lambda w: V(w, "V001", 5903.0, None, None), None),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 260, None, None), 2.3),
    ("word", lambda w: W(w, 'старик на горной дороге · «три года»', bg_v("verkhniy_yasenov_PJLunPfyVB8", 19, move='right'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.3),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 19), 'ИМЕНИ НЕЧАЯ В ТЕКСТЕ НЕТ'), 3.3),
])
SPEC += seq(113, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5913, move='in'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 5), 1.8),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 10, None, None), 2.0),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 70, None, None), 1.7),
])
SPEC += seq(114, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5919, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 7), 2.2),
    ("doc", lambda w: D(w, "ugkc_2014_view.png", 'Архив УГКЦ', '30.01.2014', bg_v("verkhniy_yasenov_PJLunPfyVB8", 27, move='out'), box=None), 2.758),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 29.0, None, None), None),
    ("word", lambda w: W(w, 'Будзинский этого не писал', bg_v("verkhniy_yasenov_PJLunPfyVB8", 27), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 35, move='right'), 'ДРУГАЯ ЛИНИЯ'), 2.4),
    ("vid", lambda w: V(w, "maidan_2014_OhWa4SW-prY", 145, '2014', None, vzoom=0.8, cy=0.22), 2.4),
])
SPEC += seq(115, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5928, move='out'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 7), 2.0),
    ("split2", lambda w: SPLIT2(w, bg_v("maidan_2014_OhWa4SW-prY", 150, vzoom=0.8, cy=0.22), bg_v("crimea_2014b_fmxPY5rUWBs", 60), place_l='эфир', place_r='эфир'), 2.2),
    ("word", lambda w: W(w, 'каждая сторона — по-своему', bg_v("verkhniy_yasenov_PJLunPfyVB8", 43, move='out'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.1),
])
SPEC += seq(116, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5931, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 8), 2.2),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("lviv_drone_ZPACtYooz0Q", 60), ['крупное агентство · апрель 2018 · «предсказание Нечая на 2018 год»']), 2.6),
    ("word", lambda w: W(w, 'раздел отнесён к записи 2007 года', bg_v("verkhniy_yasenov_PJLunPfyVB8", 51, move='right'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 51), 'В ЗАПИСИ НЕТ · 2018'), 2.4),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5934, move='right'), [2018, 2019, 2020, 2021, 2022, 2023], stop=None, label='→ 2023'), 1.5),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5937, move='in'), ['2007 год']), 2.6),
])
SPEC += seq(117, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5943, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 9), 2.0),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("odesa_drone_LJjR50j1784", 150), ['Ukr-Life · 29.11.2019']), 2.4),
    ("doc", lambda w: D(w, "znaj_2019_03_30_view.png", 'znaj.ua', '30.03.2019 · «столица — на месте Торонто»', bg_v("verkhniy_yasenov_PJLunPfyVB8", 59, move='out'), box=None), 2.0),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 59), 'В ЗАПИСИ НЕТ · 2019'), 1.7),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5946, move='right'), ['2007 год', 'Торонто']), 1.6),
])
SPEC += seq(118, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5949, move='in'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 10), 2.0),
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("uzhhorod_drone_INYiFNM5BTQ", 40), ['Знай.ua · 02.07.2020']), 2.4),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5952, move='out'), [2020, 2021, 2022], stop=None, label='2021 — пусто'), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 67, move='right'), 'В ЗАПИСИ НЕТ · 2020'), 2.2),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5958, move='right'), ['2007 год', 'Торонто', '2021']), 1.6),
])
SPEC += seq(119, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5961, move='in'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 11), 2.0),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 28, None, None, vzoom=0.5, cx=0.6, cy=0.35), 2.2),
    ("doc", lambda w: D(w, "S007_fakty_ictv_2022_view.png", 'Факти ICTV', '16.03.2022', bg_v("verkhniy_yasenov_PJLunPfyVB8", 75, move='out'), box=None), 2.9),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 77.0, None, None), None),
    ("word", lambda w: W(w, 'слова жены — без указания, откуда', bg_v("verkhniy_yasenov_PJLunPfyVB8", 75), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 83, move='right'), 'ПРЕДСКАЗАЛ ВОЙНУ'), 2.2),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5964, move='out'), ['2007 год', 'Торонто', '2021', 'предсказал войну']), 1.6),
])
SPEC += seq(120, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5967, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 12), 2.0),
    ("doc", lambda w: D(w, "S010_unian_2023_view.png", 'УНИАН', '10.02.2023 · «Путин»', bg_v("verkhniy_yasenov_PJLunPfyVB8", 83), box=None), 2.705),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 85.0, None, None), None),
    ("number", lambda w: N(w, '10 файлов · 6,5 часа', '10 файлов · 6,5 часа звука', bg_v("verkhniy_yasenov_PJLunPfyVB8", 91, move='out'), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.4),
    ("golos", lambda w: GD(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 91), 1126.061, 1140.533, gap=None, title=None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("verkhniy_yasenov_PJLunPfyVB8", 99, move='right'), 'В ЗАПИСИ НЕТ · 2023'), 2.4),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5973, move='in'), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин']), 2.0),
])
SPEC += seq(121, [
    ("vid", lambda w: V(w, "V008", 30, '«запись 2007 года»', None, stamp='НЕ НЕЧАЙ · диктор 2026', stamp_at=0.6), 4.146),
    ("vid", lambda w: V(w, "V008", 32.0, None, None), None),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5840), perevod=None, source=None), 2.4),
    ("golos", lambda w: GD(w, bg_v("V001", 5976, move='out'), 1141.283, 1150.696, gap=None, title=None), 2.6),
])
SPEC += seq(122, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5979, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 13), 2.2),
    ("doc", lambda w: D(w, "S013_360ru_2025_full.png", '360.ru', '07.10.2025', bg_v("V001", 5982, move='right'), box=box_px((0, 370, 1090, 560), (1600, 5665))), 2.422),
    ("vid", lambda w: V(w, "V001", 5984.0, None, None), None),
    ("word", lambda w: W(w, 'переворот · гибель президента · империя', bg_v("V001", 5985, move='in'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5988, move='out'), 'В ЗАПИСИ НЕТ · 2025'), 2.2),
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5988, move='out'), bg_v("V001", 5988, move='out'), place_l='360.ru · 01.02.2026', place_r='ТСН · 29.04.2026'), 3.0),
    ("karta", lambda w: KUA(w, mode="versii", versii=Kn.VERSII_DEFAULT), 4.8),
    ("vid", lambda w: V(w, "verkhniy_yasenov_PJLunPfyVB8", 107, None, None, move='out'), None),
    ("vid", lambda w: V(w, "V001", 5992.0, None, None), None),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5991, move='left'), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин', 'империя', 'держава']), 1.8),
])
SPEC += seq(123, [
    ("karta", lambda w: KUA(w, mode="versii", versii=[('', {'galich', 'bukov', 'vostok_yug', 'zakarp'}), ('', {'galich', 'bukov', 'vostok_yug', 'zakarp'})]), 4.677),
    ("vid", lambda w: V(w, "V001", 549, None, None, move='right'), None),
    ("word", lambda w: W(w, 'чем дальше от записи — тем больше подробностей', bg_v("V001", 5994, move='right'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.9),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5997, move='in'), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин', 'империя', 'держава']), 2.6),
])
SPEC += seq(124, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 6000, move='out'), ['форум · «оригинала нет, остались какие-то нарезки»']), 2.4),
    ("title", lambda w: T(w, 'ОРИГИНАЛ ЕСТЬ', None, bg_v("V001", 2)), 2.193),
    ("vid", lambda w: V(w, "V001", 4.0, None, None), None),
    ("vid", lambda w: V(w, "V001", 540, None, None, evt_sfx=[(0.05, "rustle.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 3420, None, None), 2.4),
    ("number", lambda w: N(w, '1:40', 'фильм · 1 час 40 минут', bg_v("V001", 5000), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V012", 15, None, None), 2.3),
])
SPEC += seq(125, [
    ("vid", lambda w: V(w, "putin_july_2026_Zo5h2GkFr2g", 10, 'июль 2026', None), 2.6),
    ("word", lambda w: W(w, 'Польша · Венгрия · Румыния', bg_v("putin_july_2026_Zo5h2GkFr2g", 12), px=72), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("putin_july_2026_Zo5h2GkFr2g", 14), 'СОВПАДЕНИЕ ПО МОТИВУ'), 2.6),
    ("word", lambda w: W(w, 'речь политика, а не событие', bg_v("V001", 559, move='out'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'galich', 'bukov', 'vostok_yug', 'zakarp'}, label='свою часть получает и Россия'), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5818), perevod=None, source=None), 2.6),
    ("lenta", lambda w: LENTA(w, bg_v("V001", 6003, move='left'), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.0),
    ("narost", lambda w: NAROST(w, bg_v("V001", 6006, move='right'), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин', 'империя', 'держава'], mode="osypaetsya"), 2.4),
])
if __name__ == "__main__":
    run(9, SPEC, music="topass.mp3", max_insert_share=0.5)
