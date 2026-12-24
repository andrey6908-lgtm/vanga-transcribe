#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К14: СЧЁТ (блок 14, реплики 141–145): слева напечатано при жизни, справа — позже и со слов других; Бендер; ответ Берндта. Каждый пункт — свой живой кадр с короткой надписью."""
from plan import *
init(14)
SPEC = [
    V(0.0, "1945-03-15_Allies_Open_Final_Drive_In_Germany", 112, "Германия, 1945", UN, move="in", zoom=0.08, bw_=True, word_="СЧЁТ", t_word=0.1),
    W("Слева то, что напечатано", "НАПЕЧАТАНО ПРИ ЖИЗНИ", bg_v("WorldInFilm166", 96, bw=True), px=120),
    V("Третье убийство", "youtube-fZXjnot1vsY", 8, "Ганди", "1940-е · archive.org", move="in", zoom=0.08, bw_=True, word_="ТРЕТЬЕ УБИЙСТВО", t_word=0.1),
    F("Ночь нападения", "jugend_3_03.jpg", "ночной костёр", "", move="in", zoom=0.12, word_="НОЧЬ НАПАДЕНИЯ", t_word=0.1),
    V("Три клина и Дунай", "danube_vienna", 72, "Дунай", WC, move="in", zoom=0.08, word_="ТРИ КЛИНА · ДУНАЙ", t_word=0.1),
    F("Священники в Италии", "koeln_3_04.jpg", "собор ночью", "", move="in", zoom=0.12, word_="СВЯЩЕННИКИ", t_word=0.1),
    V("Город с железной башней", "72472VoiciLaFrance", 80, "Эйфелева башня", "1950-е · archive.org", move="in", zoom=0.08, word_="ЖЕЛЕЗНАЯ БАШНЯ", t_word=0.1, **PF),
    F("Большая вода", "ostsee_3_05.jpg", "пирс, море", "", move="in", zoom=0.12, word_="БОЛЬШАЯ ВОДА", t_word=0.1),
    V("Жёлтый дождь", "dubai_sandstorm", 0, "жёлтая мгла", WC, move="in", zoom=0.08, word_="ЖЁЛТЫЙ ДОЖДЬ", t_word=0.1),
    F("Тройка", "finsternis_3_04.jpg", "затмение", "", move="in", zoom=0.12, word_="ТРОЙКА", t_word=0.1),
    V("Короли", "a-queen-is-crowned-1953", 4, "Вестминстер", "1953 · archive.org", move="in", zoom=0.08, word_="КОРОЛИ", t_word=0.1),
    F("Тёплая Бавария", "weinberg_3_06.jpg", "виноградник", "", move="in", zoom=0.12, word_="ТЁПЛАЯ БАВАРИЯ", t_word=0.1),
    V("Справа то, что появилось позже", "youtube-fjFN9jnsX1A", 124, "пыль", WC, move="in", zoom=0.08, word_="ПОЗЖЕ · СО СЛОВ ДРУГИХ", t_word=0.2),
    F("Семьдесят два часа тьмы", "nacht_3_06.jpg", "свеча", "", move="in", zoom=0.12, word_="72 ЧАСА", t_word=0.1),
    V("Цифры", "eclipse_1999_hungary", 8, "затмение", "1999 · " + WC, move="in", zoom=0.08, word_="8 · 8 · 9", t_word=0.1),
    F("Записи принца", "alpen_3_06.jpg", "церковь на Кёнигзе", "", move="in", zoom=0.12, word_="ЗАПИСИ ПРИНЦА", t_word=0.1),
    V("Кёльн", "88364-epic-of-flight", 444, "Кёльнский собор", "1950-е · archive.org", move="in", zoom=0.08, word_="КЁЛЬН", t_word=0.1, **PF),
    D("Курьер-текст", "kurier_unbekannt_1945_p003.png", "Курьер-текст", "2002", bg_v("1945-05-17_U-Boat_Menace_Ended", 156, bw=True), cy=0.5, scale=1.0),
    F("Будапешт", "budapest_3_03.jpg", "Будапешт", "", move="in", zoom=0.12, word_="БУДАПЕШТ", t_word=0.1),
    V("И любая точная дата", "00001_201708", 196, "затмение", "2017 · " + WC, move="in", zoom=0.08, word_="ЛЮБАЯ ТОЧНАЯ ДАТА", t_word=0.1),
    F("Есть и приговор учёного", "bender_3_01.jpg", "Ханс Бендер", "", move="in", zoom=0.12, bw_=True),
    V("Профессор Ханс Бендер", "WorldInFilmI161", 388, "зал", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True, word_="ХАНС БЕНДЕР · ПАРАПСИХОЛОГ · ФРАЙБУРГ", t_word=0.3),
    F("в семидесятые сказал две вещи", "bender_03.jpg", "Ханс Бендер", "", move="in", zoom=0.12, bw_=True),
    V("Способности у Ирльмайера", "vogt_berndt_teil1", 3360, None, None, frame=VBS, move="in", zoom=0.06),
    F("А война, которую он обещал", "alpen_3_09.jpg", "причал на озере", "", move="in", zoom=0.12),
    V("И всё же, добавил он", "vogt_berndt_teil2", 40, None, None, frame=VBS, move="in", zoom=0.06),
    W("одно из самых поразительных", "«ОДНО ИЗ САМЫХ ПОРАЗИТЕЛЬНЫХ ЯВЛЕНИЙ»", bg_f("bender_3_03.jpg", move="in", zoom=0.1, bw=True), px=84),
    D("Берндт отвечает", "berndt_2009_p002.png", "Ш. Берндт, 2009", "«срока Ирльмайер не называл»", bg_v("PostwarG_2", 52, bw=True), cy=0.2, scale=1.0),
    V("Пятидесятый год читателю внушил", "GermanyA1958", 420, "улица, 1958", "archive.org", move="in", zoom=0.08, bw_=True),
    F("одной ловкой фразой", "bender_04.jpg", "печатная машинка", "", move="in", zoom=0.12, bw_=True),
    V("И добавляет: институт Бендера", "GermanyHandleWithCare", 240, "рабочие", "1948 · March of Time · archive.org", move="in", zoom=0.08, bw_=True),
    W("Оба довода перед вами", "ОБА ДОВОДА ПЕРЕД ВАМИ. ВЫБИРАТЬ НЕ НАМ.", bg_v("alps_aerial", 0), px=80),
]
if __name__ == "__main__":
    run(14, SPEC, music="inception.mp3")
