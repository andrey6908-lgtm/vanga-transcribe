#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К5: РИМ И ПАПА (блок 5, реплики 59–69): страна-сапог, священники, три версии бегства папы, Кёльн, «от своих»."""
from plan import *
init(5)
Kn.PT.update({"Милан": (9.19, 45.46), "Неаполь": (14.27, 40.85)})
IT = Kn.K.Okno(lon=(4.0, 20.0), lat=(36.5, 48.5))
SPEC = [
    T(0.0, "РИМ", "страна-сапог", bg_v("77294TheCoronationOfPopePuisXII", 460, bw=True, **PF)),
    M("Страна-сапог", ok=IT, wedges=(), donau=False, points=[("Рим", "r"), ("Милан", "t"), ("Неаполь", "b")], glow=["Рим"], date="ИТАЛИЯ", label="«страна-сапог» · карта условная", zoom=0.1, zoom_c=(0.55, 0.5)),
    V("Брошюра пятидесятого года", "ARC-39131", 148, "толпа на площади Св. Петра", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    D("страница тридцать восемь", "adlmaier_1950_p022.png", "Адльмайер, «Blick in die Zukunft», 1950", "с. 38", bg_v("ARC-39131", 156, bw=True), cy=0.2, scale=1.0),
    V("В Италии, говорит он", "1944-6_Battle_For_Rome", 40, "солдаты бегут через завалы", "1944 · " + UN, move="in", zoom=0.08, bw_=True),
    F("Там убивают много людей", "rom_vatikan_02.jpg", "Пий XII среди толпы", "vaticannews.va", move="in", zoom=0.12, bw_=True),
    V("Убивают много священников", "44934TheCoronationOfPopeJohnXIII", 248, "процессия гвардии", "1958 · archive.org", move="in", zoom=0.08, **PF),
    F("Рушится много церквей", "koeln_dom_05.jpg", "собор и мост, аэрофото", "1945 · rarehistoricalphotos.com", move="up", zoom=0.12, bw_=True),
    V("И папа от них уходит", "youtube-Vdl-Cu_6_uA", 28, "Пий XII на балконе", "1948 · archive.org", move="in", zoom=0.08, bw_=True),
    W("Кто убивает", "КТО УБИВАЕТ? НЕ АРМИЯ.", bg_f("rom_vatikan_01.jpg", move="in", zoom=0.1, bw=True), px=110),
    V("В пересказе немецкого фильма", "2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 228, "толпа среди завалов", "1948 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("Толпа против церкви", "rom_vatikan_03.jpg", "Пий XII на балконе, руки раскинуты", "insider.com", move="in", zoom=0.12, bw_=True),
    V("Священников убивают прямо", "1944-6_Battle_For_Rome", 148, "колонна среди руин", "1944 · " + UN, move="right", zoom=0.08, bw_=True),
    D("В другом издании", "adlmaier_1961_p055.png", "Адльмайер, «Blick in die Zukunft», 1961", "с. 110–111", bg_v("77294TheCoronationOfPopePuisXII", 336, bw=True, **PF), cy=0.25, scale=1.0),
    V("Он видит священников", "44934TheCoronationOfPopeJohnXIII", 348, "процессия кардиналов", "1958 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("Они лежат мёртвые", "rom_vatikan_04.jpg", "Пий XII на троне", "newenglishreview.org", move="out", zoom=0.12, bw_=True),
    W("Куда бежит папа", "КУДА БЕЖИТ ПАПА?", bg_v("48014CastleFilmsTheStoryOfPopePiusXII", 100, bw=True, **PF), px=120),
    V("Здесь записи расходятся", "77294TheCoronationOfPopePuisXII", 232, "толпа на площади", "1939 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("И мы не будем их склеивать", "rom_vatikan_06.jpg", "Пий XII", "mk.ru", move="in", zoom=0.12),
    W("Версия первая", "ВЕРСИЯ ПЕРВАЯ · ИЗДАНИЕ 1955", bg_v("Flood53", 20), px=96),
    V("Папа бежит в одежде", "48014CastleFilmsTheStoryOfPopePiusXII", 248, "папская гвардия", "1954 · " + CAST, move="in", zoom=0.08, **PF),
    F("Через воду или к воде", "nordsee_01.jpg", "люди идут через паводок", "weather.com", move="in", zoom=0.12, bw_=True),
    V("Ненадолго устраивается", "MijnFilm19", 44, "дорога под водой, ночь", "1953 · archive.org", move="in", zoom=0.08, bw_=True),
    F("И возвращается, когда", "rom_vatikan_07.jpg", "Пий XII на троне", "si.edu", move="in", zoom=0.12),
    V("Версия вторая", "1944-6_Battle_For_Rome", 216, "взрыв, дым", "1944 · " + UN, move="in", zoom=0.08, bw_=True, word_="ВЕРСИЯ ВТОРАЯ · ГАЗЕТА 1950", t_word=0.2),
    W("Папа едва уходит от погони", "ЕДВА УХОДИТ ОТ ПОГОНИ", bg_v("64064Kveten1945PragueRebellionMosVwr", 56, bw=True, **PF), px=110),
    V("Потом возвращается и коронует", "a-queen-is-crowned-1953", 28, "толпа на улице, коронация", "1953 · archive.org", move="in", zoom=0.08),
    F("К королям мы ещё придём", "krone_03.jpg", "момент коронации", "1953 · vogue.co.uk", move="in", zoom=0.12),
    V("Об этом писали не один раз", "WorldInFilm166", 96, "немецкая газета", "1948 · Welt im Film · archive.org", move="in", zoom=0.08),
    D("Папу и Рим в те годы", "heimatpost_1949-11-20_p001.png", "Altbayerische Heimatpost, 20 ноября 1949", "одна из четырёх газет", bg_v("ARC-39131", 180, bw=True), cy=0.2, scale=1.0),
    V("Канва одна", "77294TheCoronationOfPopePuisXII", 360, "толпа заполняет площадь", "1939 · archive.org", move="left", zoom=0.08, bw_=True, **PF),
    F("церкви падают", "koeln_dom_06.jpg", "Кёльн, аэрофото", "1945 · fotocdn.net", move="in", zoom=0.12, bw_=True),
    V("папа спасается", "48014CastleFilmsTheStoryOfPopePiusXII", 300, "толпа, купол собора", "1954 · " + CAST, move="in", zoom=0.08, **PF),
    W("Версия третья", "ВЕРСИЯ ТРЕТЬЯ · НЕМЕЦКИЙ ФИЛЬМ", bg_v("ARC-39131", 180, bw=True), px=96),
    V("Папа бежит в последнюю", "48834UnknownRussianFilm7", 92, "танки и пехота на марше", "1945 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("перед тем как русские берут", "aachen_05.jpg", "Ахен, 1944", "", move="in", zoom=0.12, bw_=True),
    V("И окольными путями добирается", "88364-epic-of-flight", 436, "Кёльнский собор через реку", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("Это пересказ авторов фильма", "koeln_dom_02.jpg", "Кёльн с собором, аэрофото", "1945 · trolley-mission.de", move="right", zoom=0.12, bw_=True),
    V("страницы за ним мы не нашли", "1945-03-26_Allies_Drive_Across_Rhine_To_Victory", 88, "Кёльн, 1945", UN, move="in", zoom=0.08, bw_=True),
    W(("Через воду", rep(68) - 0.5), "ЧЕРЕЗ ВОДУ · ОТ ПОГОНИ · В КЁЛЬН", bg_v("1945-03-26_Allies_Drive_Across_Rhine_To_Victory", 148, bw=True), px=90),
    V("Три записи, три дороги", "ARC-39131", 196, "толпа у Ватикана", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Рим горит изнутри", "paris_2005_2_05.jpg", "горящая машина, ночь", "2005", move="in", zoom=0.14),
    V("Не от чужих солдат", "gj_toulouse_2019", 196, "улица в дыму", "2019 · " + WC, move="in", zoom=0.08, word_="ОТ СВОИХ", t_word=0.8),
    F("И то же самое он говорит", "paris_05.jpg", "ночной Париж", "pinimg.com", move="in", zoom=0.14),
]
if __name__ == "__main__":
    run(5, SPEC, music="mystery.mp3")
