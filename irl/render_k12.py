#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К12: КУРЬЕР-ТЕКСТ (блок 12, реплики 126–132): форум 2002, дата 1945, строки текста, дома до облаков, вывод Берндта."""
from plan import *
init(12)
SPEC = [
    T(0.0, "КУРЬЕР-ТЕКСТ", "известен с 2002 года", bg_v("1945-05-17_U-Boat_Menace_Ended", 172, bw=True)),
    V("две тысячи второго года", "1945-05-10_Funeral_Pyres_of_Nazidom", 4, "руины Берлина", "1945 · " + UN, move="in", zoom=0.08, bw_=True, word_="28 МАРТА 2002", t_word=0.2),
    F("На немецком интернет-форуме", "internet_3_03.jpg", "компьютер начала 2000-х", "", move="in", zoom=0.12),
    D("На нём стоит дата", "kurier_unbekannt_1945_p001.png", "Курьер-текст, лист 1", "«Abschrift v. Kurier v. 12.10.45»", bg_v("WorldInFilmI161", 388, bw=True), cy=0.05, scale=1.1),
    V("И заголовок", "vogt_berndt_teil1", 2880, None, None, frame=VBS, move="in", zoom=0.06),
    F("Фамилия с ошибкой", "schreibmaschine_3_02.jpg", "машинопись", "", move="in", zoom=0.12, bw_=True, word_="«IRLMAYR AUS ITZLING»", t_word=0.2),
    V("И городок не тот", "PostwarG_4", 312, "Мюнхен, 1947", PG, move="in", zoom=0.08, bw_=True),
    F("Название тексту дали", "alpen_3_06.jpg", "церковь на Кёнигзе, теплоход", "", move="in", zoom=0.12),
    V("Будто бы его напечатал", "WorldInFilm166", 96, "немецкая газета", "1948 · Welt im Film · archive.org", move="in", zoom=0.08, bw_=True),
    W("Какой именно", "КАКОЙ «КУРЬЕР» — НЕ ЗНАЕТ НИКТО", bg_v("GermanyHandleWithCare", 68, bw=True), px=96),
    D("Читаем по строкам", "kurier_unbekannt_1945_p002.png", "Курьер-текст, лист 2", "машинописная копия", bg_v("1945-03-26_Allies_Drive_Across_Rhine_To_Victory", 216, bw=True), cy=0.3, scale=1.0),
    V("Через двадцать лет нужду", "GermanyA1958", 420, "улица, 1958", "archive.org", move="in", zoom=0.08, bw_=True),
    F("Через Германию пройдёт железный", "ostsee_3_01.jpg", "побережье", "", move="in", zoom=0.12, bw_=True),
    V("и кто подойдёт к нему, умрёт", "NewsMaga1957", 88, "пограничный шлагбаум", "1956 · archive.org", move="in", zoom=0.08, bw_=True, word_="ЖЕЛЕЗНЫЙ ЗАБОР", t_word=0.3),
    F("Святой папа недолго походит", "glocke_3_01.jpg", "церковь", "", move="in", zoom=0.12),
    V("Америка будет убивать своих", "youtube-Zu5Fec_Xa7k", 256, "небо в парашютах", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Власть получат чернокожие", "internet_3_05.jpg", "монитор", "", move="in", zoom=0.12),
    V("Америка будет вечно воевать", "2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 104, "марш через пустыню", "1948 · archive.org", move="in", zoom=0.08, bw_=True, word_="«ВЕЧНО ВОЕВАТЬ НА ВОСТОКЕ»", t_word=0.3, **PF),
    F("и больше не победит", "jugend_3_06.jpg", "огонь, толпа", "", move="in", zoom=0.12),
    V("И строка, из-за которой", "mq9_reaper", 0, "беспилотник", WC, move="in", zoom=0.08),
    W("Я вижу, как дома высотой", "«ДОМА ВЫСОТОЙ ДО ОБЛАКОВ РУШАТСЯ САМИ В СЕБЯ»", bg_v("1945-05-17_U-Boat_Menace_Ended", 164, bw=True), px=72),
    V(rep_end(129) + 0.2, "PostwarG_2", 96, "разрушенное здание с колоннами", "1947 · " + PG, move="in", zoom=0.08, bw_=True),
    W("Если это написано в сорок пятом", "1945 ИЛИ 2002?", bg_v("PostwarG_2", 200, bw=True), px=150),
    F("перед нами самый точный список", "schreibmaschine_3_03.jpg", "печатная машинка", "", move="in", zoom=0.12, bw_=True),
    V("Если в две тысячи втором", "nd_fire_2019_b", 32, "Нотр-Дам после пожара", "2019 · " + WC, move="in", zoom=0.08, vzoom=0.4, cx=0.62, cy=0.62, word_="ПЕРЕСКАЗ НОВОСТЕЙ?", t_word=0.3),
    F("Берндт разбирает обе возможности", "irlmaier_08.jpg", "обложка: М. Доблер", "", move="in", zoom=0.1),
    D("Стиль, пишет он", "berndt_2009_p002.png", "Ш. Берндт, 2009", "обе возможности", bg_v("PostwarG_2", 200, bw=True), cy=0.3, scale=1.0),
    V("Список сбывшегося подозрительно", "1945-05-10_Funeral_Pyres_of_Nazidom", 36, "разрушенное здание", "1945 · " + UN, move="in", zoom=0.08, bw_=True),
    F("Вывода он не делает", "karte_3_05.jpg", "старая карта", "", move="in", zoom=0.12, bw_=True, word_="ВЫВОДА НЕТ", t_word=0.2),
    V("Не сделаем и мы", "1945-03-15_Allies_Open_Final_Drive_In_Germany", 16, "разрушенный город", "1945 · " + UN, move="in", zoom=0.08, bw_=True),
    F("Оригинала сорок пятого года", "schreibmaschine_3_06.jpg", "пожелтевшая машинопись", "", move="in", zoom=0.12, bw_=True),
    V("Подделку никто не доказал", "1945-05-17_U-Boat_Menace_Ended", 196, "руины", "1945 · " + UN, move="out", zoom=0.08, bw_=True, word_="ПОДДЕЛКУ НИКТО НЕ ДОКАЗАЛ", t_word=0.3),
    F("А теперь о том, чего в его записях", "karte_3_01.jpg", "карта", "", move="in", zoom=0.12),
    V("О датах", "ARC-39131", 416, "всадник в степи", "1944 · archive.org", move="in", zoom=0.08, bw_=True, word_="О ДАТАХ", t_word=0.2),
]
if __name__ == "__main__":
    run(12, SPEC, music="tense.mp3")
