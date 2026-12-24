#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К6: ПАРИЖ (блок 6, реплики 70–78): город с железной башней, «подожгли свои», принц Константин, 2005, Нотр-Дам, Курьер-текст."""
from plan import *
init(6)
SPEC = [
    T(0.0, "ГОРОД С ЖЕЛЕЗНОЙ БАШНЕЙ", "примета, не имя", bg_f("paris_06.jpg", move="in", zoom=0.1), px=84),
    V("он не называет ни разу", "72472VoiciLaFrance", 300, "проспект, Париж", "1950-е · archive.org", move="in", zoom=0.08, **PF),
    F("Только примета", "paris_07.jpg", "Эйфелева башня, вечер", "pinimg.com", move="in", zoom=0.14),
    O(rep(71) - 1.0, 71, 8, bg_v("29egzIoqhQtmBWLAmXTPxw4PQesXSv", 56, bw=True, **PF), "Адльмайер · «Blick in die Zukunft» · 1950 · с. 38"),
    V(rep(71) + 4.4, "208-un-163", 328, "Триумфальная арка, колонны", "1945 · " + UN, move="in", zoom=0.08, bw_=True),
    W("И сразу уточняет", "ПОДОЖГЛИ СВОИ", bg_f("paris_2005_04.jpg", move="in", zoom=0.1), px=150),
    V("Не те, кто пришёл", "48834UnknownRussianFilm7", 316, "танк на горной дороге", "1945 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("А город сровняют с землёй", "freilassing_1945_05.jpg", "разрушенный город, аэрофото", "1945 · waralbum.ru", move="up", zoom=0.12, bw_=True),
    V("Он добавляет", "1948-10-25_Berlin_Airlift_increased", 24, "Эйфелева башня, флаги", "1948 · " + UN, move="in", zoom=0.1, bw_=True, word_="«ЭТО Я ВИЖУ СОВСЕМ ТОЧНО»", t_word=0.6),
    D("В издании пятьдесят пятого", "adlmaier_1955_p050.png", "Адльмайер, «Blick in die Zukunft», 1955", "город с железной башней", bg_v("29egzIoqhQtmBWLAmXTPxw4PQesXSv", 92, bw=True, **PF), cy=0.4, scale=1.0),
    V("Город с железной башней гибнет", "youtube-Zu5Fec_Xa7k", 364, "ликующая толпа, Париж", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    F("Поджигают свои", "paris_2005_01.jpg", "горящий автобус, пожарные", "2005 · sky.com", move="in", zoom=0.14),
    V("Будет революция", "gj_paris_tuileries", 248, "колонна демонстрантов, Париж", "2019 · " + WC, move="in", zoom=0.08),
    V("Есть и свидетель", "GermanyA1958", 420, "улица немецкого города", "1958 · archive.org", move="in", zoom=0.08, bw_=True, word_="ПРИНЦ КОНСТАНТИН БАВАРСКИЙ · 1920–1969", t_word=0.3),
    F("приезжал к Ирльмайеру", "koenigssee_05.jpg", "Кёнигзе, аэрофото", "geo.de", move="in", zoom=0.12),
    V("и записывал за ним", "vogt_berndt_teil1", 3960, None, None, frame=VBS, move="in", zoom=0.06),
    F("Записи вышли в восемьдесят", "koenigssee_02.jpg", "Кёнигзе, лодка и церковь", "panoramatours.com", move="in", zoom=0.12),
    W("Там коротко", "«ПАРИЖ ТОЖЕ ГОРИТ»", bg_f("notre_dame_2019_03.jpg", move="in", zoom=0.1), px=120),
    V("Принц потом стал депутатом", "1948-10-25_Berlin_Airlift_increased", 28, "зал заседаний", "1948 · " + UN, move="in", zoom=0.08, bw_=True),
    F("и в шестьдесят девятом", "flugzeug_1940_05.jpg", "посадка в самолёт", "pinimg.com", move="right", zoom=0.12, bw_=True),
    D("А в Курьер-тексте сказано", "kurier_unbekannt_1945_p003.png", "Курьер-текст, лист 3", "«молодёжь»", bg_v("gj_toulouse_2019", 196, bw=True), cy=0.3, scale=1.0),
    V("Молодёжь", "xd-10524-revolt-in-hungary-vwr", 220, "молодёжь на улице", "1956 · " + CAST, move="in", zoom=0.08, bw_=True, **PF),
    F("Дальше начинаются прочтения", "berndt_06.jpg", "Штефан Берндт", "", move="in", zoom=0.1),
    V("вспоминает осень две тысячи", "gj_toulouse_2019", 196, "улица в дыму", "2019 · " + WC, move="left", zoom=0.08),
    F("Французские пригороды", "paris_2005_05.jpg", "полицейский у горящей машины", "2005 · kurir.rs", move="in", zoom=0.14),
    N("Больше десяти тысяч", "10 000", "сожжённых машин", bg_f("paris_2005_06.jpg", move="in", zoom=0.1), bottom="осень 2005", px=220),
    F("Из них четыре тысячи двести", "paris_2005_2_03.jpg", "пригороды Парижа", "2005", move="in", zoom=0.14),
    N("в Париже", "4 200", "в Париже", bg_f("paris_2005_2_06.jpg", move="in", zoom=0.1), px=220),
    V("Потом к этой строке приложат", "nd_fire_2019_b", 12, "Нотр-Дам после пожара", "2019 · " + WC, move="in", zoom=0.08, vzoom=0.4, cx=0.62, cy=0.62),
    F("Потом уличные протесты", "notre_dame_2019_01.jpg", "пожар Нотр-Дам", "2019 · vedomosti.ru", move="in", zoom=0.14),
    V("Это прикладывают другие", "gj_paris_tuileries", 220, "мост, колонна демонстрантов", "2019 · " + WC, move="in", zoom=0.08),
    F("У него только башня", "paris_02.jpg", "Эйфелева башня, 1940-е", "imgur.com", move="in", zoom=0.12, bw_=True, word_="БАШНЯ · ОГОНЬ · «СВОИ»", t_word=0.2),
    D("И порядок", "kurier_unbekannt_1945_p001.png", "Курьер-текст, лист 1", "«город с железной башней поджигает себя первым»", bg_v("72472VoiciLaFrance", 80, bw=True, **PF), cy=0.1, scale=1.0),
    F("Раньше всего остального", "paris_08.jpg", "Париж, иллюминация Трокадеро", "1900 · cloudfront.net", move="in", zoom=0.12, bw_=True),
    V("И смута от этого идёт", "WorldInFilm166", 340, "митинг, толпа", "1948 · Welt im Film · archive.org", move="right", zoom=0.08),
    W("Третий удар приходит", "НЕ ПО СУШЕ", bg_v("storm_1900", 60, bw=True), px=150),
]
if __name__ == "__main__":
    run(6, SPEC, music="tense.mp3", hush=[(rep(71) - 1.2, 1.0)])
