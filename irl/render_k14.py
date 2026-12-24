#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К14: СЧЁТ (блок 14, реплики 141–145): слева напечатано при жизни, справа — позже и со слов других; Бендер; ответ Берндта. Каждый пункт — свой живой кадр с короткой надписью."""
from plan import *
init(14)
SPEC = [
    T(0.0, "СЧЁТ", "что на руках", bg_v("1945-03-15_Allies_Open_Final_Drive_In_Germany", 112, bw=True)),
    V("Слева то, что напечатано", "WorldInFilm166", 96, "газета", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True, word_="НАПЕЧАТАНО ПРИ ЖИЗНИ", t_word=0.3),
    F("Третье убийство", "@@gandhi", "Ганди", "", move="in", zoom=0.12, bw_=True, word_="ТРЕТЬЕ УБИЙСТВО", t_word=0.1),
    V("Ночь нападения", "Flickr-36335368056", 4, "ночь", WC, move="in", zoom=0.08, word_="НОЧЬ НАПАДЕНИЯ", t_word=0.1),
    F("Три клина и Дунай", "@@donau", "Дунай", "", move="in", zoom=0.12, word_="ТРИ КЛИНА · ДУНАЙ", t_word=0.1),
    V("Священники в Италии", "44934TheCoronationOfPopeJohnXIII", 248, "процессия", "1958 · archive.org", move="in", zoom=0.08, word_="СВЯЩЕННИКИ", t_word=0.1),
    F("Город с железной башней", "@@paris", "Париж", "", move="in", zoom=0.12, word_="ЖЕЛЕЗНАЯ БАШНЯ", t_word=0.1),
    V("Большая вода", "Flood53", 20, "волны у дамбы", "1953 · archive.org", move="in", zoom=0.08, bw_=True, word_="БОЛЬШАЯ ВОДА", t_word=0.1),
    F("Жёлтый дождь", "@@staub2", "пыль", "", move="in", zoom=0.12, word_="ЖЁЛТЫЙ ДОЖДЬ", t_word=0.1),
    V("Тройка", "eclipse_australia", 16, "затмение", "2012 · " + WC, move="in", zoom=0.08, word_="ТРОЙКА", t_word=0.1),
    F("Короли", "krone_3_06.jpg", "корона", "", move="in", zoom=0.12, word_="КОРОЛИ", t_word=0.1),
    V("Тёплая Бавария", "napa_vineyard", 0, "виноградник", WC, move="in", zoom=0.08, word_="ТЁПЛАЯ БАВАРИЯ", t_word=0.1),
    W("Справа то, что появилось позже", "ПОЗЖЕ · СО СЛОВ ДРУГИХ", bg_v("youtube-fjFN9jnsX1A", 124), px=120),
    V("Семьдесят два часа тьмы", "NASA_Launchpad_Eclipse_HD", 184, "корона", "NASA · archive.org", move="in", zoom=0.08, word_="72 ЧАСА", t_word=0.1),
    F("Цифры", "finsternis_3_04.jpg", "затмение", "", move="in", zoom=0.12, word_="8 · 8 · 9", t_word=0.1),
    V("Записи принца", "Flickr-2946112413", 0, "Кёнигзе", WC, move="in", zoom=0.08, word_="ЗАПИСИ ПРИНЦА", t_word=0.1),
    F("Кёльн", "koeln_3_03.jpg", "Кёльнский собор", "", move="in", zoom=0.12, word_="КЁЛЬН", t_word=0.1),
    D("Курьер-текст", "kurier_unbekannt_1945_p003.png", "Курьер-текст", "2002", bg_v("1945-05-17_U-Boat_Menace_Ended", 156, bw=True), cy=0.5, scale=1.0),
    F("Будапешт", "budapest_3_03.jpg", "Будапешт", "", move="in", zoom=0.12, word_="БУДАПЕШТ", t_word=0.1),
    V("И любая точная дата", "00001_201708", 196, "затмение", "2017 · " + WC, move="in", zoom=0.08, word_="ЛЮБАЯ ТОЧНАЯ ДАТА", t_word=0.1),
    F("Есть и приговор учёного", "bender_3_01.jpg", "Ханс Бендер", "", move="in", zoom=0.12, bw_=True),
    W("Профессор Ханс Бендер", "ХАНС БЕНДЕР · ПАРАПСИХОЛОГ · ФРАЙБУРГ", bg_v("WorldInFilmI161", 388, bw=True), px=90),
    V("Способности у Ирльмайера", "vogt_berndt_teil1", 3360, None, None, frame=VBS, move="in", zoom=0.06),
    F("А война, которую он обещал", "@@karte6", "карта", "", move="in", zoom=0.12, bw_=True),
    V("И всё же, добавил он", "vogt_berndt_teil2", 40, None, None, frame=VBS, move="in", zoom=0.06),
    W("одно из самых поразительных", "«ОДНО ИЗ САМЫХ ПОРАЗИТЕЛЬНЫХ ЯВЛЕНИЙ»", bg_f("bender_3_03.jpg", move="in", zoom=0.1, bw=True), px=84),
    F("Берндт отвечает", "@@berndt4", "Штефан Берндт", "", move="in", zoom=0.1),
    D("Пятидесятый год читателю внушил", "adlmaier_1950_p001.png", "Адльмайер, 1950", "титульный лист", bg_v("PostwarG_2", 52, bw=True), cy=0.2, scale=1.0),
    V("И добавляет: институт Бендера", "GermanyA1958", 420, "улица, 1958", "archive.org", move="in", zoom=0.08, bw_=True),
    W("Оба довода перед вами", "ОБА ДОВОДА ПЕРЕД ВАМИ. ВЫБИРАТЬ НЕ НАМ.", bg_f("@@karte7", move="in", zoom=0.1, bw=True), px=80),
]
if __name__ == "__main__":
    run(14, SPEC, music="inception.mp3")
