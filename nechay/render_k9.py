#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K9: ЛЕНТА ВРЕМЕНИ на весь блок, нарост растёт до k=1 (n109-125)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3). Порядок планов внутри
каждой реплики передан через seq() — он сам переставляет виды кадров так, чтобы одинаковый вид не шёл
подряд (гейт kino.build()), кроме vid (хроника — основа, два РАЗНЫХ клипа подряд разрешены). Слияния
нескольких строк раскадровки в один вызов (narost-аккумулятор на лице, karta(versii), okna4, silhouette,
figury3, plashki) сделаны явно по месту — список таких слияний и допущений (фон для абстрактных bg=,
звук по эвристике) — в отчёте механика. ТАЙМЛАЙН ЧЕРНОВОЙ (озвучка ещё пересобирается) — секунды блоков
пересчитаются сами через bounds()/repl(), править тут ничего не нужно при обновлении timeline.json."""
from plan import *
init(9)

SPEC = []
SPEC += seq(109, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.3),
])
SPEC += seq(110, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.4),
    ("foto", lambda w: F(w, "berdnyk_01.jpg", 'Громовица Бердник', None, zoom=0.12), 2.6),
    ("foto", lambda w: F(w, "berdnyk_book_02.jpg", '«Знаки карпатської магії»', None, zoom=0.12), 2.6),
    ("word", lambda w: W(w, 'полный текст книги — по ключевым словам', bg_f("berdnyk_book_01.webp", zoom=0.08), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['Путин', 'Торонто', 'раздел']), 2.4),
    ("pechat", lambda w: PECH(w, bg_f("berdnyk_book_02.jpg"), 'В КНИГЕ НЕТ'), 2.4),
])
SPEC += seq(111, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 3), 2.4),
    ("vid", lambda w: V(w, "V001", 5839, 'Нечай ещё жив', None), 2.2),
    ("doc", lambda w: D(w, "S043_proza_karasev_2009zapis.png", 'Проза.ру', 'Карасёв · 29.08.2009', bg_v("V001", 5839)), 3.0),
    ("word", lambda w: W(w, '«Восточная и Центральная»', bg_v("V001", 5839), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='юг → центр'), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5839.5), 'В ЗАПИСИ НЕТ · 2009'), 2.4),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['Восточная и Центральная']), 2.5),
])
SPEC += seq(112, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 4), 2.2),
    ("doc", lambda w: D(w, "S015_lb_ua_2010.png", 'lb.ua', '10.06.2010', bg_v("V001", 5840.0)), 3.0),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 260, None, None), 2.3),
    ("word", lambda w: W(w, 'старик на горной дороге · «три года»', bg_v("carpathians_drone_cf4IBzeZO3g", 260), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.3),
    ("pechat", lambda w: PECH(w, bg_v("carpathians_drone_cf4IBzeZO3g", 260), 'ИМЕНИ НЕЧАЯ В ТЕКСТЕ НЕТ'), 3.3),
])
SPEC += seq(113, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 5), 1.8),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 10, None, None), 2.0),
    ("vid", lambda w: V(w, "nechay_death_2011_e8b4vifVbKQ", 70, None, None), 1.7),
])
SPEC += seq(114, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 7), 2.2),
    ("doc", lambda w: D(w, "ugkc_2014.png", 'Архив УГКЦ', '30.01.2014', bg_v("nechay_death_2011_e8b4vifVbKQ", 70)), 3.0),
    ("word", lambda w: W(w, 'Будзинский этого не писал', bg_v("nechay_death_2011_e8b4vifVbKQ", 70), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("nechay_death_2011_e8b4vifVbKQ", 70.5), 'ДРУГАЯ ЛИНИЯ'), 2.4),
    ("vid", lambda w: V(w, "maidan_2014_OhWa4SW-prY", 30, '2014', None), 2.4),
])
SPEC += seq(115, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 7), 2.0),
    ("split2", lambda w: SPLIT2(w, bg_v("maidan_2014_OhWa4SW-prY", 150), bg_v("crimea_2014b_fmxPY5rUWBs", 60), place_l='эфир', place_r='эфир'), 2.2),
    ("word", lambda w: W(w, 'каждая сторона — по-своему', bg_v("maidan_2014_OhWa4SW-prY", 30), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.1),
])
SPEC += seq(116, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 8), 2.2),
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['крупное агентство · апрель 2018 · «предсказание Нечая на 2018 год»']), 2.6),
    ("word", lambda w: W(w, 'раздел отнесён к записи 2007 года', bg_v("maidan_2014_OhWa4SW-prY", 30), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("maidan_2014_OhWa4SW-prY", 30.5), 'В ЗАПИСИ НЕТ · 2018'), 2.4),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5793), [2018, 2019, 2020, 2021, 2022, 2023], stop=None, label='→ 2023'), 1.5),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год']), 2.6),
])
SPEC += seq(117, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 9), 2.0),
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['Ukr-Life · 29.11.2019']), 2.4),
    ("doc", lambda w: D(w, "znaj_2019_03_30.png", 'znaj.ua', '30.03.2019 · «столица — на месте Торонто»', bg_v("maidan_2014_OhWa4SW-prY", 31.0)), 2.0),
    ("pechat", lambda w: PECH(w, bg_v("maidan_2014_OhWa4SW-prY", 31.5), 'В ЗАПИСИ НЕТ · 2019'), 1.7),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто']), 1.6),
])
SPEC += seq(118, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 10), 2.0),
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['Знай.ua · 02.07.2020']), 2.4),
    ("kalendar", lambda w: KAL(w, bg_v("V001", 5793), [2020, 2021, 2022], stop=None, label='2021 — пусто'), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("maidan_2014_OhWa4SW-prY", 32.0), 'В ЗАПИСИ НЕТ · 2020'), 2.2),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто', '2021']), 1.6),
])
SPEC += seq(119, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 11), 2.0),
    ("vid", lambda w: V(w, "war_tech_column_Q9I0RlxaqhA", 28, None, None), 2.2),
    ("doc", lambda w: D(w, "S007_fakty_ictv_2022.png", 'Факти ICTV', '16.03.2022', bg_v("war_tech_column_Q9I0RlxaqhA", 28)), 3.0),
    ("word", lambda w: W(w, 'слова жены — без указания, откуда', bg_v("war_tech_column_Q9I0RlxaqhA", 28), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("war_tech_column_Q9I0RlxaqhA", 28.5), 'ПРЕДСКАЗАЛ ВОЙНУ'), 2.2),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто', '2021', 'предсказал войну']), 1.6),
])
SPEC += seq(120, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 12), 2.0),
    ("doc", lambda w: D(w, "S010_unian_2023.png", 'УНИАН', '10.02.2023 · «Путин»', bg_v("war_tech_column_Q9I0RlxaqhA", 29.0)), 3.0),
    ("number", lambda w: N(w, '10 файлов · 6,5 часа', '10 файлов · 6,5 часа звука', bg_v("war_tech_column_Q9I0RlxaqhA", 29.5), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.4),
    ("golos", lambda w: GD(w, bg_v("war_tech_column_Q9I0RlxaqhA", 30.0), 1131.461, 1145.933, gap=None, title=None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("war_tech_column_Q9I0RlxaqhA", 30.5), 'В ЗАПИСИ НЕТ · 2023'), 2.4),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин']), 2.0),
])
SPEC += seq(121, [
    ("vid", lambda w: V(w, "V008", 30, '«запись 2007 года»', None), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V008", 0), 'НЕ НЕЧАЙ · диктор 2026'), 2.4),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5840), perevod=None, source='голос Нечая подкладом'), 2.4),
    ("golos", lambda w: GD(w, bg_v("V001", 5840), 1146.683, 1156.096, gap=None, title=None), 2.6),
])
SPEC += seq(122, [
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 13), 2.2),
    ("doc", lambda w: D(w, "S013_360ru_2025.png", '360.ru', '07.10.2025', bg_v("V001", 5840)), 3.0),
    ("word", lambda w: W(w, 'переворот · гибель президента · империя', bg_v("V001", 5840.5), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5841.0), 'В ЗАПИСИ НЕТ · 2025'), 2.2),
    ("split2", lambda w: SPLIT2(w, bg_v("V001", 5840), bg_v("V001", 5840), place_l='360.ru · 01.02.2026', place_r='ТСН · 29.04.2026'), 3.0),
    ("word", lambda w: W(w, '«империя» ↔ «духовная держава»', bg_v("V001", 5841.5), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.2),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5842.0), 'В ЗАПИСИ НЕТ · 2026'), 2.2),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин', 'империя', 'держава']), 1.8),
])
SPEC += seq(123, [
    ("karta", lambda w: KUA(w, mode="versii", versii=Kn.VERSII_DEFAULT), 5.0),
    ("word", lambda w: W(w, 'чем дальше от записи — тем больше подробностей', bg_v("V001", 5842.5), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.9),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин', 'империя', 'держава']), 2.6),
])
SPEC += seq(124, [
    ("plashki", lambda w: PLASHKI(w, bg_v("V001", 5793), ['форум · «оригинала нет, остались какие-то нарезки»']), 2.4),
    ("title", lambda w: T(w, 'ОРИГИНАЛ ЕСТЬ', None, bg_v("V001", 2)), 2.4),
    ("vid", lambda w: V(w, "V001", 540, None, None, evt_sfx=[(0.05, "rustle.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V001", 3420, None, None), 2.4),
    ("number", lambda w: N(w, '1:40', 'фильм · 1 час 40 минут', bg_v("V001", 5000), evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.4),
    ("vid", lambda w: V(w, "V012", 15, None, None), 2.3),
])
SPEC += seq(125, [
    ("vid", lambda w: V(w, "putin_july_2026_Zo5h2GkFr2g", 10, 'июль 2026', None), 2.6),
    ("word", lambda w: W(w, 'Польша · Венгрия · Румыния', bg_v("putin_july_2026_Zo5h2GkFr2g", 12), px=72), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("putin_july_2026_Zo5h2GkFr2g", 14), 'СОВПАДЕНИЕ ПО МОТИВУ'), 2.6),
    ("word", lambda w: W(w, 'речь политика, а не событие', bg_v("putin_july_2026_Zo5h2GkFr2g", 14), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("karta", lambda w: KUA(w, mode='rezhem', parts={'vostok_yug', 'zakarp', 'galich', 'bukov'}, label='свою часть получает и Россия'), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5818), perevod=None, source='голос Нечая подкладом'), 2.6),
    ("lenta", lambda w: LENTA(w, bg_v("V001", 5793), [2005, 2006, 2008, 2009, 2010, 2011, 2012, 2014, 2018, 2019, 2020, 2022, 2023, 2025, 2026], 0), 2.0),
    ("narost", lambda w: NAROST(w, bg_v("V001", 5793), ['2007 год', 'Торонто', '2021', 'предсказал войну', 'Путин', 'империя', 'держава'], mode="osypaetsya"), 2.4),
])
if __name__ == "__main__":
    run(9, SPEC, music="topass.mp3")
