#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К7: АНГЛИЯ И СЕВЕР (блок 7, реплики 79–86): большая вода, самолёт над морем, острова, Лондон по Берндту, Юханссон."""
from plan import *
init(7)
Kn.PT.update({"Амстердам": (4.9, 52.37), "Гамбург": (9.99, 53.55), "Эдинбург": (-3.19, 55.95)})
NS = Kn.K.Okno(lon=(-9.0, 13.0), lat=(48.5, 61.5))
SPEC = [
    T(0.0, "БОЛЬШАЯ ВОДА", "север", bg_v("storm_1900", 8, bw=True)),
    F("Баварская газета печатает", "nordsee_04.jpg", "шторм у пирса", "deutschlandfunk.de", move="in", zoom=0.14),
    V("на родном говоре", "75964-churchills-island", 24, "меловые утёсы Англии", "1941 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    W("Одно, говорит он", "ОДНО Я ЗНАЮ ПОЧТИ НАВЕРНЯКА", bg_v("oi26368", 80, bw=True), px=96),
    V("Когда придёт война", "75964-churchills-island", 280, "самолёты над побережьем", "1941 · archive.org", move="in", zoom=0.08, bw_=True, word_="ХУЖЕ ВСЕГО — НА СЕВЕРЕ", t_word=0.3, **PF),
    O(rep(80) - 1.0, 80, 9, bg_v("NewsMaga00_7", 176, bw=True), "Altbayerische Heimatpost · 20 ноября 1949 · с. 8", hold=3.0),
    V("Откуда вода", "Flood53", 40, "волны перехлёстывают ограждение", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    D("Брошюра пятидесятого года", "adlmaier_1950_p020.png", "Адльмайер, «Blick in die Zukunft», 1950", "большая вода", bg_v("MijnFilm19", 4, bw=True), cy=0.2, scale=1.0),
    V("С востока летит один", "gov_archives_arc_65422_b", 228, "бомбардировщик в полёте", "1942 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Бросает что-то в большую воду", "flugzeug_1940_02.jpg", "бомбардировщик на земле", "1940-е · cont.ws", move="right", zoom=0.12, bw_=True),
    V("И вода встаёт единым куском", "CEP00110", 24, "столб воды, Бикини", "1946 · archive.org", move="in", zoom=0.1),
    F("И падает обратно", "donau_02.jpg", "река, аэрофото", "pinimg.com", move="in", zoom=0.14),
    D("Издание пятьдесят пятого года", "adlmaier_1955_p049.png", "Адльмайер, «Blick in die Zukunft», 1955", "«острова исчезают»", bg_v("Antonwithagen-DutchKatrina349", 100, bw=True), cy=0.6, scale=1.0),
    V("Страны у моря", "Antonwithagen-DutchKatrina349", 292, "затопленная деревня", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Острова исчезают", "koenigssee_06.jpg", "судно на озере", "pinimg.com", move="in", zoom=0.14),
    V("Часть гордого острова", "75964-churchills-island", 320, "самолёт пикирует", "1941 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("когда в море падает то", "london_03.jpg", "разрушенная улица Лондона", "Блиц · flickr.com", move="in", zoom=0.12, bw_=True),
    W("И там же: меняется климат", "МЕНЯЕТСЯ КЛИМАТ", bg_v("Antonwithagen-DutchKatrina349", 300, bw=True), px=130),
    V("А рядом ещё три города", "Flood53", 68, "улица залита водой", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Один на юге тонет в грязи", "staub_03.jpg", "пыльная дымка над рекой", "dzen.ru", move="in", zoom=0.12),
    V("Другой на севере уходит", "Flood53", 148, "эвакуация по воде", "1953 · archive.org", move="in", zoom=0.08, bw_=True, word_="ДРУГОЙ — НА СЕВЕРЕ · НАЗВАНИЙ НЕТ", t_word=0.3),
    W(rep_end(83) + 0.2, "КАКОЙ ОСТРОВ?", bg_v("xd-10254-castle-film-news-parade-of-1953-vwr", 176, bw=True, **PF), px=150),
    V("Какой остров", "62644ThisWorldOfOursLondon", 248, "Тауэрский мост", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("В записях принца Константина", "london_01.jpg", "улица Лондона", "1950-е · pinimg.com", move="in", zoom=0.12),
    V("к небу бьёт столб воды", "Birthoft1945", 40, "облако взрыва", "1945 · archive.org", move="in", zoom=0.1, bw_=True),
    M("и большой город на острове", ok=NS, wedges=(), donau=False, points=[("Лондон", "l"), ("Амстердам", "r")], glow=["Лондон"], date="ПО БЕРНДТУ", label="«атомный взрыв в Северном море, город — Лондон» · его прочтение", zoom=0.12, zoom_c=(0.4, 0.55)),
    V("Берндт читает это так", "62644ThisWorldOfOursLondon", 220, "купол собора Св. Павла", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    W("а город Лондон", "ЕГО ПРОЧТЕНИЕ", bg_v("62644ThisWorldOfOursLondon", 24, **PF), px=140),
    F("Он кладёт рядом", "berndt_buch_2_05.jpg", "обложка: Ш. Берндт, «Refugium»", "reichel-verlag.de", move="in", zoom=0.1),
    V("Норвежский провидец", "oi26368", 144, "рыбацкая гавань", "archive.org", move="in", zoom=0.08, bw_=True, word_="АНТОН ЮХАНССОН · † 1929", t_word=0.3),
    W("указывал на то же море", "МЕЖДУ ШОТЛАНДИЕЙ И АТЛАНТИКОЙ", bg_v("75964-churchills-island", 36, bw=True, **PF), px=90),
    V(rep_end(85) + 0.2, "Antonwithagen-DutchKatrina349", 368, "затопленная улица с лодками", "1953 · archive.org", move="out", zoom=0.08, bw_=True),
    F("А в небе появляется", "drohne_05.jpg", "беспилотник на полосе, закат", "tvzvezda.ru", move="in", zoom=0.14),
]
if __name__ == "__main__":
    run(7, SPEC, music="eyes.mp3", hush=[(rep(80) - 1.2, 1.0)])
