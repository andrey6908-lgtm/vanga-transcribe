#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К13: КАК ЭТО ЧИТАЮТ СЕГОДНЯ (блок 13, реплики 133–140): без дат; COMPACT 2025 и Будапешт; Доблер; трактовки по странам."""
from plan import *
init(13)
Kn.PT.update({"Бухарест": (26.1, 44.43)})
BAL = Kn.K.Okno(lon=(9.0, 31.0), lat=(41.0, 51.0))
SPEC = [
    T(0.0, "СЕГОДНЯ", "трактовки", bg_v("gj_paris_tuileries", 220)),
    V("своей войны Ирльмайер не назвал", "NASA_Launchpad_Eclipse_HD", 204, "затмение", "NASA · archive.org", move="in", zoom=0.08, word_="НИ ОДНОЙ ДАТЫ", t_word=0.2),
    W("Мы видели: цифры он не толковал", "ЦИФРЫ ОН НЕ ТОЛКОВАЛ", bg_v("eclipse_1999_hungary", 72), px=120),
    V("на вопрос о сроке отвечал тройкой", "eclipse_australia", 16, "затмение", "2012 · " + WC, move="in", zoom=0.08),
    F("Года нет ни в газетах", "schreibmaschine_3_07.jpg", "машинопись", "", move="in", zoom=0.12, bw_=True),
    V("ни в спорном тексте", "WorldInFilmI161", 160, "толпа под зонтами", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True),
    F("Но каждое поколение читателей", "jugend_3_04.jpg", "факельное шествие", "", move="in", zoom=0.12),
    V("И свои имена", "youtube-Zu5Fec_Xa7k", 364, "толпа на улице", "1944 · archive.org", move="in", zoom=0.08, bw_=True, word_="СВОЙ ГОД · СВОИ ИМЕНА", t_word=0.2),
    F("Пример первый", "compact_3_03.jpg", "журнал COMPACT", "", move="in", zoom=0.12),
    V("немецкий журнал пишет", "xd-10524-revolt-in-hungary-vwr", 196, "Будапешт", "1956 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("мирную конференцию в Будапеште", "budapest_3_02.jpg", "Будапешт", "", move="in", zoom=0.12),
    V("И ставит рядом два имени", "72492NewsParadeOfTheYear1949", 248, "колонна с флагами", "1949 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("Трамп и Путин", "trump_putin_3_01.jpg", "Трамп и Путин, встреча", "", move="in", zoom=0.12),
    W("Мы прошли по следу", "«БУДАПЕШТ» — НЕТ В БРОШЮРАХ АДЛЬМАЙЕРА", bg_v("1945-05-17_U-Boat_Menace_Ended", 140, bw=True), px=84),
    D("В брошюрах Адльмайера слова", "adlmaier_1955_p047.png", "Адльмайер, 1955", "слова «Будапешт» нет", bg_v("youtube-s4oh1WCGfdM", 20, bw=True), cy=0.3, scale=1.0),
    V("Рассказ о конференции впервые", "GermanyA1958", 420, "улица, 1958", "archive.org", move="in", zoom=0.08, bw_=True),
    F("со слов одного свидетеля", "bukarest_3_01.jpg", "Бухарест", "", move="in", zoom=0.12),
    M("и город там Бухарест", ok=BAL, wedges=(), donau=True, points=[("Вена", "l"), ("Будапешт", "t"), ("Бухарест", "r")], glow=["Бухарест"], date="2002 → 2003", label="Бухарест у одного автора, Будапешт — у другого через год · карта условная", zoom=0.1, zoom_c=(0.6, 0.5)),
    V("Через год, у другого автора", "xd-10524-revolt-in-hungary-vwr", 472, "Будапешт", "1956 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("это уже Будапешт", "budapest_3_04.jpg", "парламент Будапешта", "", move="in", zoom=0.12),
    V("Сам Берндт называет первого", "vogt_berndt_teil1", 3760, None, None, frame=VBS, move="in", zoom=0.06),
    W("небрежным исследователем", "«НЕБРЕЖНЫЙ ИССЛЕДОВАТЕЛЬ»", bg_v("GermanyA1958", 420, bw=True), px=110),
    F("Пример второй", "dobler_3_02.jpg", "книги Михаэля Доблера", "", move="in", zoom=0.12),
    V("В Германии выходит целая серия", "GermanyHandleWithCare", 240, "рабочие на путях", "1948 · March of Time · archive.org", move="in", zoom=0.08, bw_=True),
    F("Отдельные тома о потопе", "dobler_01.jpg", "обложка книги Доблера", "", move="in", zoom=0.12),
    V("о жёлтой черте", "Flood53", 52, "вода заливает дамбу", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("о тьме", "dobler_02.jpg", "обложка книги Доблера", "", move="in", zoom=0.12),
    D("Названия почти повторяют главы", "berndt_2009_p001.png", "Ш. Берндт, «Alois Irlmaier»", "2009", bg_v("eclipse_south_carolina", 24), cy=0.1, scale=1.0),
    V("А на обложке последнего тома", "nd_fire_2019_b", 12, "Нотр-Дам", "2019 · " + WC, move="in", zoom=0.08, vzoom=0.4, cx=0.62, cy=0.62, word_="НА ОБЛОЖКЕ — ТОЧНЫЙ ГОД", t_word=0.3),
    W("время пришло", "«ВРЕМЯ ПРИШЛО»", bg_v("Flood53", 52, bw=True), px=140),
    F("Скажу прямо", "dobler_04.jpg", "обложка", "", move="in", zoom=0.12),
    V("Поэтому не будем пересказывать", "1945-04-05_Air_Army_Invades_Germany", 96, "небо в парашютах", "1945 · " + UN, move="in", zoom=0.08, bw_=True),
    W("год на обложке поставил автор", "ГОД ПОСТАВИЛ АВТОР КНИГИ. НЕ ИРЛЬМАЙЕР.", bg_v("youtube-fjFN9jnsX1A", 60), px=84),
    V(rep_end(136) + 0.2, "gj_toulouse_2019", 196, "улица в дыму, Франция", "2019 · " + WC, move="in", zoom=0.08),
    W("Железную башню прикладывают", "ЖЕЛЕЗНАЯ БАШНЯ → ПРОТЕСТЫ ВО ФРАНЦИИ", bg_v("gj_paris_tuileries", 248), px=84),
    F("Жёлтую пыль польские издания", "warschau_3_01.jpg", "Варшава", "", move="in", zoom=0.12),
    V("ставят рядом с папой", "youtube-Vdl-Cu_6_uA", 40, "священники смотрят на балкон", "1948 · archive.org", move="in", zoom=0.08, bw_=True),
    F("На венгерском сайте", "budapest_3_06.jpg", "парламент на Дунае", "", move="in", zoom=0.12),
    V("уже срослись в одно пророчество", "aGLppyKl9VevjQx8ipBSQEVUIzNC4c", 356, "конная процессия", "1953 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("А во Франции вышла книга", "nostradamus_3_05.jpg", "Нострадамус", "", move="in", zoom=0.12, bw_=True),
    V("и годами с семнадцатого", "72472VoiciLaFrance", 80, "Эйфелева башня", "1950-е · archive.org", move="in", zoom=0.08, word_="2017 — 2033", t_word=0.3, **PF),
    F(rep_end(137) + 0.2, "internet_3_06.jpg", "экран", "", move="in", zoom=0.12),
    V("Годы каждый раз новые", "WorldInFilm166", 96, "газета", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True),
    F("В пятидесятом читатели брошюры", "bender_01.jpg", "машинопись", "", move="in", zoom=0.12, bw_=True, word_="1950", t_word=0.2),
    V("В девятнадцатом считали дни", "NASA_Launchpad_Eclipse_HD", 140, "корона", "NASA · archive.org", move="in", zoom=0.08, word_="2019", t_word=0.2),
    F("Между записью и датой всегда", "praha_3_03.jpg", "Карлов мост", "", move="in", zoom=0.12),
    V("который соединяет одно с другим", "ARC-39131", 356, "крестьяне идут по полю", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Осталось посчитать", "bukarest_3_03.jpg", "дворец парламента", "", move="in", zoom=0.12),
]
if __name__ == "__main__":
    run(13, SPEC, music="eyes.mp3")
