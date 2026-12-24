#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К13: КАК ЭТО ЧИТАЮТ СЕГОДНЯ (блок 13, реплики 133–140): без дат; COMPACT 2025 и Будапешт; Доблер; трактовки по странам."""
from plan import *
init(13)
Kn.PT.update({"Бухарест": (26.1, 44.43)})
BAL = Kn.K.Okno(lon=(9.0, 31.0), lat=(41.0, 51.0))
SPEC = [
    T(0.0, "СЕГОДНЯ", "трактовки", bg_v("gj_paris_tuileries", 220)),
    V("Ни одной даты своей войны", "NASA_Launchpad_Eclipse_HD", 204, "затмение", "NASA · archive.org", move="in", zoom=0.08, word_="НИ ОДНОЙ ДАТЫ", t_word=0.3),
    F("Мы видели: цифры он не толковал", "finsternis_3_03.jpg", "затмение", "", move="in", zoom=0.12),
    V("Года нет ни в газетах", "WorldInFilmI161", 160, "толпа под зонтами", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True),
    F("Но каждое поколение читателей", "jugend_3_04.jpg", "факельное шествие", "", move="in", zoom=0.12),
    W("И свои имена", "СВОЙ ГОД · СВОИ ИМЕНА", bg_v("youtube-Zu5Fec_Xa7k", 364, bw=True), px=120),
    F("Пример первый", "compact_3_03.jpg", "журнал COMPACT, октябрь 2025", "", move="in", zoom=0.12),
    V("Ирльмайер предсказал мирную", "xd-10524-revolt-in-hungary-vwr", 196, "Будапешт", "1956 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("И ставит рядом два имени", "trump_putin_3_01.jpg", "Трамп и Путин", "", move="in", zoom=0.12),
    W("Мы прошли по следу", "«БУДАПЕШТ» — НЕТ В БРОШЮРАХ АДЛЬМАЙЕРА", bg_v("1945-05-17_U-Boat_Menace_Ended", 140, bw=True), px=84),
    D("В брошюрах Адльмайера слова", "adlmaier_1955_p047.png", "Адльмайер, 1955", "слова «Будапешт» нет", bg_v("youtube-s4oh1WCGfdM", 20, bw=True), cy=0.3, scale=1.0),
    V("Рассказ о конференции впервые", "GermanyA1958", 420, "улица, 1958", "archive.org", move="in", zoom=0.08, bw_=True),
    M("и город там Бухарест", ok=BAL, wedges=(), donau=True, points=[("Вена", "l"), ("Будапешт", "t"), ("Бухарест", "r")], glow=["Бухарест"], date="2002 → 2003", label="Бухарест у одного автора, Будапешт — у другого через год · карта условная", zoom=0.1, zoom_c=(0.6, 0.5)),
    F("Через год, у другого автора", "budapest_3_02.jpg", "Будапешт", "", move="in", zoom=0.12),
    V("Сам Берндт называет первого", "vogt_berndt_teil1", 3760, None, None, frame=VBS, move="in", zoom=0.06),
    F("Пример второй", "dobler_3_02.jpg", "книги Михаэля Доблера", "", move="in", zoom=0.12),
    V("Отдельные тома о потопе", "Flood53", 52, "вода заливает дамбу", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("о жёлтой черте", "dobler_01.jpg", "обложка книги Доблера", "", move="in", zoom=0.12),
    V("о тьме", "eclipse_south_carolina", 24, "корона затмения", "2017 · " + WC, move="in", zoom=0.08),
    D("Названия почти повторяют главы", "berndt_2009_p001.png", "Ш. Берндт, «Alois Irlmaier»", "2009", bg_v("Flood53", 60, bw=True), cy=0.1, scale=1.0),
    W("А на обложке последнего тома", "НА ОБЛОЖКЕ — ТОЧНЫЙ ГОД", bg_f("dobler_02.jpg", move="in", zoom=0.1), px=120),
    V("Скажу прямо", "GermanyHandleWithCare", 240, "рабочие на путях", "1948 · March of Time · archive.org", move="in", zoom=0.08, bw_=True),
    F("Поэтому не будем пересказывать", "dobler_04.jpg", "обложка", "", move="in", zoom=0.12),
    W("год на обложке поставил автор", "ГОД ПОСТАВИЛ АВТОР КНИГИ. НЕ ИРЛЬМАЙЕР.", bg_v("1945-04-05_Air_Army_Invades_Germany", 96, bw=True), px=84),
    V("И так с каждым звеном", "gj_toulouse_2019", 196, "улица в дыму, Франция", "2019 · " + WC, move="in", zoom=0.08),
    F("Жёлтую пыль польские издания", "warschau_3_01.jpg", "Варшава", "", move="in", zoom=0.12),
    V("На венгерском сайте", "xd-10524-revolt-in-hungary-vwr", 472, "Будапешт", "1956 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("А во Франции вышла книга", "nostradamus_3_01.jpg", "Нострадамус", "", move="in", zoom=0.12, bw_=True),
    W("и годами с семнадцатого", "2017 — 2033", bg_v("72472VoiciLaFrance", 80, **PF), px=170),
    V("Записи старые", "WorldInFilm166", 96, "газета", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True),
    F("Годы каждый раз новые", "internet_3_06.jpg", "экран", "", move="in", zoom=0.12),
    V("В пятидесятом читатели брошюры", "PostwarG_4", 312, "Мюнхен, 1947", PG, move="in", zoom=0.08, bw_=True),
    W("В девятнадцатом считали дни", "1950 · 2019 · …", bg_v("NASA_Launchpad_Eclipse_HD", 140), px=150),
    V("Между записью и датой всегда", "ARC-39131", 356, "крестьяне идут по полю", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Осталось посчитать", "budapest_3_04.jpg", "парламент Будапешта, аэросъёмка", "", move="in", zoom=0.12),
]
if __name__ == "__main__":
    run(13, SPEC, music="eyes.mp3")
