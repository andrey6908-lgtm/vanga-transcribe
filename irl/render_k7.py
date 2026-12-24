#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К7: АНГЛИЯ И СЕВЕР (блок 7, реплики 79–86): большая вода, самолёт над морем, острова, Лондон по Берндту, Юханссон."""
from plan import *
init(7)
Kn.PT.update({"Амстердам": (4.9, 52.37), "Гамбург": (9.99, 53.55), "Эдинбург": (-3.19, 55.95)})
NS = Kn.K.Okno(lon=(-9.0, 13.0), lat=(48.5, 61.5))
SPEC = [
    T(0.0, "БОЛЬШАЯ ВОДА", "север", bg_v("storm_1900", 8, bw=True)),
    V("Баварская газета печатает", "oi26368", 80, "штормовое море", "archive.org", move="in", zoom=0.08, bw_=True),
    F("на родном говоре", "nordsee_04.jpg", "шторм у пирса", "deutschlandfunk.de", move="in", zoom=0.14),
    V("Одно, говорит он", "75964-churchills-island", 24, "меловые утёсы Англии", "1941 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    M("Когда придёт война", ok=NS, wedges=(), donau=False, points=[("Лондон", "l"), ("Амстердам", "r"), ("Гамбург", "r"), ("Эдинбург", "l")], glow=["Лондон"], date="СЕВЕР", label="«хуже всего будет на севере» · карта условная", zoom=0.1, zoom_c=(0.45, 0.5)),
    O(rep(80) - 1.0, 80, 9, bg_v("NewsMaga00_7", 176, bw=True), "Altbayerische Heimatpost · 20 ноября 1949 · с. 8", hold=3.0),
    V("Откуда вода", "Flood53", 40, "волны перехлёстывают ограждение", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    D("Брошюра пятидесятого года", "adlmaier_1950_p020.png", "Адльмайер, «Blick in die Zukunft», 1950", "большая вода", bg_v("MijnFilm19", 4, bw=True), cy=0.2, scale=1.0),
    V("С востока летит один", "gov_archives_arc_65422_b", 228, "бомбардировщик в полёте", "1942 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Бросает что-то в большую воду", "flugzeug_1940_02.jpg", "бомбардировщик на земле", "1940-е · cont.ws", move="right", zoom=0.12, bw_=True),
    V("И вода встаёт единым куском", "CEP00110", 24, "столб воды, Бикини", "1946 · archive.org", move="in", zoom=0.1),
    F("И падает обратно", "nordsee_02.jpg", "шторм у дамбы", "pinimg.com", move="in", zoom=0.14),
    V("Издание пятьдесят пятого года", "Antonwithagen-DutchKatrina349", 100, "затопленный польдер, аэросъёмка", "1953 · archive.org", move="left", zoom=0.08, bw_=True),
    F("Страны у моря", "nordsee_03.jpg", "волна у дамбы", "nos.nl", move="in", zoom=0.14),
    V("Острова исчезают", "Antonwithagen-DutchKatrina349", 292, "затопленная деревня", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Часть гордого острова", "london_03.jpg", "разрушенная улица Лондона", "Блиц · flickr.com", move="in", zoom=0.12, bw_=True),
    V("когда в море падает то", "75964-churchills-island", 320, "самолёт пикирует", "1941 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    W("И там же: меняется климат", "МЕНЯЕТСЯ КЛИМАТ", bg_v("Antonwithagen-DutchKatrina349", 300, bw=True), px=130),
    V("А рядом ещё три города", "Flood53", 68, "улица залита водой", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Один на юге тонет в грязи", "staub_03.jpg", "пыльная дымка над рекой", "dzen.ru", move="in", zoom=0.12),
    V("Другой на севере уходит", "Flood53", 148, "эвакуация по воде", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    W("Названий нет", "НАЗВАНИЙ НЕТ", bg_v("xd-10254-castle-film-news-parade-of-1953-vwr", 176, bw=True, **PF), px=140),
    V("Какой остров", "62644ThisWorldOfOursLondon", 248, "Тауэрский мост", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("В записях принца Константина", "london_01.jpg", "улица Лондона", "1950-е · pinimg.com", move="in", zoom=0.12),
    V("к небу бьёт столб воды", "Birthoft1945", 40, "облако взрыва", "1945 · archive.org", move="in", zoom=0.1, bw_=True),
    M("и большой город на острове", ok=NS, wedges=(), donau=False, points=[("Лондон", "l"), ("Амстердам", "r")], glow=["Лондон"], date="ПО БЕРНДТУ", label="«атомный взрыв в Северном море, город — Лондон» · его прочтение", zoom=0.12, zoom_c=(0.4, 0.55)),
    V("Берндт читает это так", "62644ThisWorldOfOursLondon", 220, "купол собора Св. Павла", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("Это его прочтение", "berndt_buch_2_05.jpg", "обложка: Ш. Берндт, «Refugium»", "reichel-verlag.de", move="in", zoom=0.1),
    V("Он кладёт рядом", "storm_1900", 60, "открытое бурное море", "1900 · " + WC, move="in", zoom=0.08, bw_=True),
    W("Норвежский провидец", "АНТОН ЮХАНССОН · † 1929", bg_v("oi26368", 144, bw=True), px=110),
    V("указывал на то же море", "75964-churchills-island", 36, "береговая линия, скалы", "1941 · archive.org", move="left", zoom=0.08, bw_=True, **PF),
    F("Между Шотландией", "nordsee_06.jpg", "спасательный катер в шторм", "ytimg.com", move="in", zoom=0.14),
    V("Вода уходит", "Antonwithagen-DutchKatrina349", 368, "затопленная улица с лодками", "1953 · archive.org", move="out", zoom=0.08, bw_=True),
    F("А в небе появляется", "drohne_05.jpg", "беспилотник на полосе, закат", "tvzvezda.ru", move="in", zoom=0.14),
]
if __name__ == "__main__":
    run(7, SPEC, music="eyes.mp3", hush=[(rep(80) - 1.2, 1.0)])
