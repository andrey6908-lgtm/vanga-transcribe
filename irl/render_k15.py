#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К15: ФИНАЛ (блок 15, реплики 146–151) + титры источников поверх живой картинки + призыв. EXTRA 22 с после последней фразы."""
from plan import *
from credits import LINES
init(15)
SPEC = [
    D(0.0, "echo_1950-05-12_p001.png", "Echo der Woche, 12 мая 1950", "вернёмся к первой строке", bg_v("1945-05-10_Funeral_Pyres_of_Nazidom", 16, bw=True), box=[140, 266, 300, 300], cy=0.15, zoom_box=0.9),
    V("Сначала убьют человека", "gandhi_footage", 8, "похороны Ганди", "1948 · " + WC, move="in", zoom=0.08, bw_=True),
    F("Третьего", "gandhi_03.jpg", "кремация Ганди", "1948", move="in", zoom=0.12, bw_=True, word_="ТРЕТЬЕГО", t_word=0.1),
    V("Кто он", "2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 176, "построение, флаг", "1948 · archive.org", move="in", zoom=0.08, bw_=True, word_="КТО ОН?", t_word=0.2, **PF),
    F("В записях нет имени", "wien_salzburg_3_06.jpg", "площадь у собора", "", move="in", zoom=0.12, bw_=True),
    M("Есть город где-то на юго-востоке", ok=Kn.K.Okno(lon=(9.0, 25.0), lat=(40.5, 50.5)), wedges=[((12.98, 47.84), (19.0, 44.8))], donau=True, points=[("Фрайлассинг", "t"), ("Белград", "r"), ("Сараево", "b")], date="ЮГО-ВОСТОК", label="«к юго-востоку от нас» · карта условная", zoom=0.1, zoom_c=(0.45, 0.45)),
    V("И слово «после»", "thunderstorm_night", 56, "гроза", WC, move="in", zoom=0.08, word_="«ПОСЛЕ»", t_word=0.2),
    F("С сорок восьмого года в мире", "praha_3_04.jpg", "Карлов мост", "", move="in", zoom=0.12, bw_=True),
    V("убили многих высокопоставленных", "gandhi_video", 64, "толпа с флагами", "1948 · " + WC, move="in", zoom=0.08, bw_=True),
    F("Каждый раз кто-то открывал", "compact_3_06.jpg", "стопка журналов", "", move="in", zoom=0.12),
    W("вот он, третий", "«ВОТ ОН, ТРЕТИЙ»", bg_v("2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 60, bw=True, **PF), px=130),
    V("И каждый раз ночь не наступала", "eclipse_australia", 24, "затмение", "2012 · " + WC, move="out", zoom=0.08),
    F("Что остаётся", "sowjet_1945_07.jpg", "советские танки на дороге", "1945", move="in", zoom=0.12, bw_=True, word_="ЧТО ОСТАЁТСЯ?", t_word=0.2),
    D("Колодезник, которого суд", "urteil_1947_scan_p001.png", "приговор, 19 мая 1947", "«нельзя назвать шарлатаном»", bg_v("ADC-9927", 108, bw=True), box=[50, 282, 1165, 350], cy=0.2, zoom_box=0.6),
    V("Десяток газетных полос", "GermanyHandleWithCare", 68, "улица, 1948", "March of Time · archive.org", move="in", zoom=0.08, bw_=True),
    D("Три издания одной брошюры", "adlmaier_1955_p001.png", "Адльмайер, «Blick in die Zukunft»", "1950 · 1955 · 1961", bg_v("PostwarG_4", 288, bw=True), cy=0.2, scale=1.0),
    V("И порядок знаков", "1945-04-05_Air_Army_Invades_Germany", 96, "небо в парашютах", "1945 · " + UN, move="in", zoom=0.08, bw_=True, word_="НИ ОДНОЙ ДАТЫ", t_word=0.3),
    F(("Убийство", rep(150) - 0.5), "jugend_3_02.jpg", "факельное шествие", "", move="in", zoom=0.12, word_="УБИЙСТВО", t_word=0.1),
    V(("Ночь", rep(150) - 0.5), "Flickr-36335368056", 0, "ночь", WC, move="in", zoom=0.08, word_="НОЧЬ", t_word=0.1),
    F(("Три клина с востока", rep(150) - 0.5), "bukarest_3_02.jpg", "Дунай", "", move="in", zoom=0.12, word_="ТРИ КЛИНА", t_word=0.1),
    V(("Рим", rep(150) - 0.5), "77294TheCoronationOfPopePuisXII", 460, "площадь Св. Петра", "1939 · archive.org", move="in", zoom=0.08, bw_=True, word_="РИМ", t_word=0.1, **PF),
    F(("Город с железной башней", rep(150) - 0.5), "koeln_3_06.jpg", "вечерняя улица", "", move="in", zoom=0.12, word_="ЖЕЛЕЗНАЯ БАШНЯ", t_word=0.1),
    V(("Большая вода", rep(150) - 0.5), "MijnFilm19", 4, "волны через дамбу", "1953 · archive.org", move="in", zoom=0.08, bw_=True, word_="БОЛЬШАЯ ВОДА", t_word=0.1),
    W(("Жёлтая пыль", rep(150) - 0.5), "ЖЁЛТАЯ ПЫЛЬ", bg_v("dubai_sandstorm", 40), px=150),
    V(("Тьма", rep(150) - 0.5), "NASA_Launchpad_Eclipse_HD", 204, "тёмный диск", "NASA · archive.org", move="in", zoom=0.08, word_="ТЬМА", t_word=0.1),
    F(("И потом мир", rep(150) - 0.5), "weinberg_3_10.jpg", "виноградник", "", move="in", zoom=0.12, word_="МИР", t_word=0.1),
    V("под Альпами зреет инжир", "70352Berchtesgarten", 24, "Альпы", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    W("Дату к нему приставляют", "ДАТУ ПРИСТАВЛЯЮТ КАЖДЫЙ РАЗ ЗАНОВО", bg_v("iraqi_sandstorm", 56), px=90),
    V("Он сам не назвал ни одной", "vogt_berndt_teil1", 3960, None, None, frame=VBS, move="in", zoom=0.06),
    D(rep_end(151) + 0.3, "landeszeitung_1949-10-22_p001.png", "Bayerische Landeszeitung, 22 октября 1949", "«Nach dem dritten Mord!»", bg_v("Flickr-36335368056", 12), box=[870, 1392, 1171, 1430], cy=0.35, zoom_box=0.9),
    CTA(rep_end(151) + 3.0, bg_v("alps_aerial", 0)),
    CR(rep_end(151) + 10.9, LINES, bg_v("vignes_france", 24, vzoom=0.4, cx=0.6, cy=0.6), speed=62.0),
]
if __name__ == "__main__":
    run(15, SPEC, music="topass.mp3", extra=22.0, hush=[(rep(146) - 0.8, 0.8)])
