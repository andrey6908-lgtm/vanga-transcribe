#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К10: ЧИСЛА (блок 10, реплики 108–114): 8-8-9, три девятки, расчёты 2019."""
from plan import *
init(10)
SPEC = [
    V(0.0, "Flickr-36335368056", 12, "гроза ночью", WC, move="in", zoom=0.08, word_="ВОСЕМЬ. ВОСЕМЬ. ДЕВЯТЬ.", t_word=0.1),
    O(rep(108) - 1.0, 108, 10, bg_v("youtube-fjFN9jnsX1A", 124, **FJ), "Адльмайер · «Blick in die Zukunft» · 1961 · с. 106", hold=4.4),
    V(rep(108) + 4.6, "eclipse_south_carolina", 24, "корона затмения", "2017 · " + WC, move="in", zoom=0.08),
    W("И тут же: что это значит", "8 · 8 · 9 — «ЧТО ЭТО ЗНАЧИТ, Я НЕ ЗНАЮ»", bg_v("dubai_sandstorm", 0), px=84),
    F("Времени назвать не могу", "finsternis_3_01.jpg", "затмение", "", move="in", zoom=0.12),
    V("Цифры приходят к нему", "iraqi_sandstorm", 12, "стена бури", WC, move="in", zoom=0.08),
    F("когда начинается пыль", "alpen_3_07.jpg", "горы в дымке", "", move="in", zoom=0.12),
    D("Через несколько страниц", "adlmaier_1961_p056.png", "Адльмайер, «Blick in die Zukunft», 1961", "с. 112–113", bg_v("eclipse_1999_hungary", 72), cy=0.6, scale=1.0),
    V("Три девятки", "botrytis_wine", 4, "виноградники", WC, move="in", zoom=0.08, word_="9 · 9 · 9", t_word=0.2),
    F("И третья девятка приносит мир", "ostsee_3_04.jpg", "виноградник", "", move="in", zoom=0.12),
    V(rep_end(111) + 0.2, "70352Berchtesgarten", 24, "Альпы", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    W(("Что это", rep(112) - 0.5), "ДАТА? ЧИСЛО ДНЕЙ?", bg_v("eclipse_australia", 24), px=130),
    V("Восьмое августа какого-то года", "NASA_Launchpad_Eclipse_HD", 164, "«бриллиантовое кольцо»", "NASA · archive.org", move="in", zoom=0.08),
    F("Восемьсот восемьдесят девять дней", "finsternis_3_02.jpg", "затмение", "", move="in", zoom=0.12, word_="889 ДНЕЙ?", t_word=0.2),
    V("Берндт допускает", "vogt_berndt_teil1", 3940, None, None, frame=VBS, move="in", zoom=0.06, src=2.2),
    D("И прямо просит читателя", "berndt_2009_p002.png", "Ш. Берндт, 2009", "«не принимать догадки за знание»", bg_v("Flickr-36335368056", 32), cy=0.2, scale=1.0),
    F("не принимать его догадки", "staub_05.jpg", "стена пыльной бури", "", move="in", zoom=0.12),
    V("Другие были смелее", "xd-10524-revolt-in-hungary-vwr", 356, "толпа на улице", "1956 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("В сербской прессе описан расчёт", "budapest_3_01.jpg", "Будапешт", "", move="in", zoom=0.12),
    V("между восемнадцатым августа", "00001_201708", 196, "затмение", "2017 · " + WC, move="in", zoom=0.08, word_="18 АВГУСТА — 9 СЕНТЯБРЯ 2019", t_word=0.2),
    F("и девятым сентября", "bukarest_3_04.jpg", "ночь, дворец", "", move="in", zoom=0.12, word_="9 СЕНТЯБРЯ 2019", t_word=0.2),
    V("Срок прошёл", "00001_201708", 196, "затмение", "2017 · " + WC, move="out", zoom=0.08, word_="СРОК ПРОШЁЛ", t_word=0.2),
    F("Сам он цифры не толковал", "finsternis_3_03.jpg", "затмение", "", move="in", zoom=0.12),
    W("Запомним одно", "ТРЕТЬЯ ДЕВЯТКА ПРИНОСИТ МИР", bg_v("botrytis_wine", 4), px=100),
    V("Каким он его видел", "alps_aerial", 0, "Альпы", WC, move="in", zoom=0.08),
]
if __name__ == "__main__":
    run(10, SPEC, music="calm.mp3", hush=[(rep(108) - 1.2, 1.0)])
