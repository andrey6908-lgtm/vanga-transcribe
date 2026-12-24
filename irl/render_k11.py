#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К11: ПОСЛЕ: МИР, КОРОЛИ, КЛИМАТ (блок 11, реплики 115–125): короны по изданиям, Landshuter Zeitung, виноград в Баварии, Кёнигзе, Хёгль, смоковница."""
from plan import *
init(11)
SPEC = [
    T(0.0, "ПОСЛЕ", "мир, короли, климат", bg_v("alps_aerial", 0)),
    V("в его записях приходит", "70352Berchtesgarten", 24, "Альпы, рассвет", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("почти сказочный мир", "alpen_3_03.jpg", "Альпы", "", move="in", zoom=0.12),
    V("С коронами", "a-queen-is-crowned-1953", 4, "Вестминстер, процессия", "1953 · archive.org", move="in", zoom=0.08, word_="С КОРОНАМИ", t_word=0.3),
    F("Но сколько корон", "krone_3_01.jpg", "корона", "", move="in", zoom=0.12),
    V("какую страницу открыть", "a-queen-is-crowned-1953", 28, "толпа, коронация", "1953 · archive.org", move="in", zoom=0.08),
    D("Брошюра пятидесятого года", "adlmaier_1950_p021.png", "Адльмайер, «Blick in die Zukunft», 1950", "с. 38: «drei Könige»", bg_v("aGLppyKl9VevjQx8ipBSQEVUIzNC4c", 356, bw=True, **PF), box=[60, 345, 900, 400], cy=0.25, zoom_box=0.8),
    V("Венгерского, австрийского", "aGLppyKl9VevjQx8ipBSQEVUIzNC4c", 96, "процессия", "1953 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("Газета того же года добавляет", "krone_3_02.jpg", "корона", "", move="in", zoom=0.12),
    V("баварский король седой", "ARC-39131", 376, "всадник в поле", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    F("как простой крестьянин", "krone_01.jpg", "корона", "", move="in", zoom=0.12, word_="В КОЖАНЫХ ШТАНАХ", t_word=0.2),
    O(rep(118) - 1.0, 118, 11, bg_f("wien_salzburg_3_03.jpg", move="in", zoom=0.08, bw=True), "Landshuter Zeitung · 12 апреля 1950", hold=3.9),
    V(rep(118) + 3.9, "twitter-1002483810985013248", 316, "улица Лондона", "1953 · archive.org", move="in", zoom=0.08),
    F("Другая газета, тот же год", "krone_04.jpg", "коронация, балкон", "1953 · vogue.co.uk", move="in", zoom=0.12),
    W("И здесь монарх уже один", "ОДИН МОНАРХ · СТАРЫЙ, СЕДОЙ, ХУДОЙ", bg_f("krone_3_03.jpg", move="in", zoom=0.1), px=90),
    V("Его коронует папа", "72492NewsParadeOfTheYear1949", 292, "папа благословляет с балкона", "1949 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    D("Издание пятьдесят пятого года", "adlmaier_1955_p050.png", "Адльмайер, «Blick in die Zukunft», 1955", "«блеснёт корона»", bg_v("a-queen-is-crowned-1953", 28), cy=0.4, scale=1.0),
    V("Королём станет худой старик", "queen-elizabeth-ii-visits-panama-canal-1953", 20, "толпа у причала", "1953 · archive.org", move="in", zoom=0.08),
    F("Трёх королей там нет", "krone_3_04.jpg", "корона", "", move="in", zoom=0.12),
    V("А в немецком фильме появляется", "88364-epic-of-flight", 444, "Кёльнский собор", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("коронованный в Кёльнском соборе", "koeln_3_02.jpg", "Кёльнский собор", "", move="up", zoom=0.12),
    W("Три короля", "ТРИ КОРОЛЯ · ОДИН МОНАРХ · ОДИН КОРОЛЬ · ИМПЕРАТОР", bg_v("aGLppyKl9VevjQx8ipBSQEVUIzNC4c", 148, bw=True, **PF), px=72),
    V("Четыре записи", "twitter-1002483810985013248", 40, "коронационная арка", "1953 · archive.org", move="in", zoom=0.08),
    F("Зато в одном газеты сходятся", "weinberg_3_04.jpg", "виноградник", "", move="in", zoom=0.12),
    V("Климат", "napa_vineyard", 36, "виноградник осенью", WC, move="in", zoom=0.08, word_="КЛИМАТ", t_word=0.3),
    F("в Баварии станет тепло", "weinberg_3_06.jpg", "виноградник", "", move="in", zoom=0.12),
    V("Будут собирать виноград", "botrytis_wine", 48, "сбор винограда", WC, move="in", zoom=0.08),
    F("Даже инжир", "weinberg_3_07.jpg", "инжир", "", move="in", zoom=0.12),
    V("Крестьяне снимут два урожая", "PostwarG_3", 176, "виноградные террасы у Рейна", "1947 · " + PG, move="in", zoom=0.08),
    F("В немецком фильме к этому", "alpen_3_04.jpg", "Кёнигзе", "", move="in", zoom=0.12),
    V("пальмы у озера Кёнигзе", "Flickr-2946112413", 0, "Кёнигзе", WC, move="in", zoom=0.08),
    F("он говорил, что вино будут растить", "alpen_3_05.jpg", "гора над Фрайлассингом", "", move="in", zoom=0.12),
    W("прямо над Фрайлассингом", "НАД ФРАЙЛАССИНГОМ · ГОРА ХЁГЛЬ", bg_v("alps_aerial", 0), px=100),
    V("В две тысячи восьмом Берндт нашёл", "reblaus_a", 84, "корни лозы", WC, move="in", zoom=0.08, vzoom=0.4, cx=0.4, cy=0.6),
    F("смоковницу", "weinberg_3_09.jpg", "инжир", "", move="in", zoom=0.12, word_="СМОКОВНИЦА · БЕРХТЕСГАДЕН · 2008", t_word=0.3),
    W("Она впервые за много лет", "ВПЕРВЫЕ ЗА МНОГО ЛЕТ — ПЛОДЫ", bg_v("napa_vineyard", 0), px=100),
    V("На этом записи, сделанные при жизни", "vignes_france", 24, "излучина реки и виноградники", WC, move="out", zoom=0.08, vzoom=0.4, cx=0.6, cy=0.6),
    F("Остаётся текст, который я уже", "schreibmaschine_3_01.jpg", "машинопись", "", move="in", zoom=0.12, bw_=True),
]
if __name__ == "__main__":
    run(11, SPEC, music="topass.mp3", hush=[(rep(118) - 1.2, 1.0)])
