#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К8: ПЫЛЬ И ПТИЦЫ БЕЗ ЛЮДЕЙ (блок 8, реплики 87–95): жёлтый дождь, белые птицы, Курьер-текст, беспилотники, «жёлтая черта» Берндта."""
from plan import *
init(8)
Kn.PT.update({"Зальцбург": (13.04, 47.81), "Гданьск": (18.65, 54.35)})
YL = Kn.K.Okno(lon=(6.0, 26.0), lat=(44.0, 56.5))
SPEC = [
    T(0.0, "ЖЁЛТАЯ ПЫЛЬ", "и птицы без людей", bg_v("dubai_sandstorm", 0)),
    V("Те же страницы", "youtube-fjFN9jnsX1A", 0, "стена песчаной бури", WC, move="in", zoom=0.08, **FJ),
    D("Он говорит: и вдруг", "adlmaier_1955_p049.png", "Адльмайер, «Blick in die Zukunft», 1955", "«совсем жёлтый дождь»", bg_v("youtube-fjFN9jnsX1A", 60, bw=False, **FJ), cy=0.5, scale=1.0),
    V("Совсем жёлтый", "youtube-fjFN9jnsX1A", 124, "плотная оранжевая пыль", WC, move="in", zoom=0.1, word_="СОВСЕМ ЖЁЛТЫЙ", t_word=0.3, **FJ),
    F("В записях принца Константина", "staub_04.jpg", "человек в песчаную бурю", "petapixel.com", move="in", zoom=0.12),
    V("Белые птицы в небе", "1945-04-05_Air_Army_Invades_Germany", 124, "звено самолётов над полем", "1945 · " + UN, move="in", zoom=0.08, bw_=True),
    F("И из них падают", "staub_01.jpg", "песчаная буря, дюна", "meteored.com", move="right", zoom=0.12),
    V("Жёлтый дождь", "youtube-Zu5Fec_Xa7k", 244, "десант заполняет небо", "1944 · archive.org", move="in", zoom=0.08, bw_=True),
    W("В другом месте просто", "«ТОГДА ЗАПЫЛИТ»", bg_v("youtube-fjFN9jnsX1A", 96, **FJ), px=130),
    V("Что это за пыль", "iraqi_sandstorm", 12, "стена бури накатывает", WC, move="in", zoom=0.08),
    F("Говорит только, где она", "staub_06.jpg", "дюны, пыль на ветру", "artstation.com", move="in", zoom=0.12),
    M("Полосой", ok=YL, wedges=[((24.0, 53.5), (12.0, 52.0)), ((23.0, 50.5), (12.5, 49.5))], donau=True, band=[(18.6, 54.4), (16.5, 51.5), (14.4, 50.1), (13.8, 48.4), (13.2, 46.8)], points=[("Прага", "r"), ("Вена", "r"), ("Берлин", "l")], date="ПОЛОСА", label="поперёк наступающих войск · карта условная", zoom=0.1, zoom_c=(0.5, 0.5)),
    V("И кто её принесёт", "mq9_su27", 0, "вид с камеры беспилотника", WC, move="in", zoom=0.08),
    D("Об этом в Курьер-тексте", "kurier_unbekannt_1945_p002.png", "Курьер-текст, лист 2", "«большие птицы… яйца смерти»", bg_v("2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 148, bw=True, **PF), cy=0.5, scale=1.0),
    V("Из песков африканской", "2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 104, "марш через пустыню", "1948 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("Несут яйца смерти", "drohne_04.jpg", "MQ-9 Reaper над пустыней", "insider.com", move="in", zoom=0.14),
    V("И в птицах нет людей", "mq9_reaper", 0, "MQ-9 Reaper над горами", WC, move="in", zoom=0.08, word_="НЕТ ЛЮДЕЙ", t_word=0.6),
    F("Большие птицы без людей", "drohne_01.jpg", "беспилотник над полями", "ga-asi.com", move="right", zoom=0.14),
    W("Если этот текст и правда", "НАПИСАН В 1945-М?", bg_v("Birthoft1945", 220, bw=True), px=130),
    V("до первых боевых беспилотников", "Birthoft1945", 228, "крыло, облака", "1945 · archive.org", move="in", zoom=0.08, bw_=True, word_="ПОЛВЕКА ДО БЕСПИЛОТНИКОВ", t_word=0.3),
    W("Если нет, это просто описание", "ОПИСАНИЕ ТОГО, ЧТО АВТОР ВИДЕЛ В НОВОСТЯХ", bg_v("mq9_su27", 0), px=84),
    V("уже видел в новостях", "youtube-fjFN9jnsX1A", 96, "буря накрывает шоссе", WC, move="in", zoom=0.08, **FJ),
    F("Берндт читает строку", "berndt_buch_2_02.jpg", "обложка: Ш. Берндт, «3 Tage im Spätherbst»", "amazon.com", move="in", zoom=0.1),
    V("беспилотные самолёты", "mq9_reaper", 0, "MQ-9 Reaper", WC, move="in", zoom=0.08, word_="БЕСПИЛОТНЫЕ САМОЛЁТЫ", t_word=0.3),
    W("И откуда они летят", "ОТКУДА ОНИ ЛЕТЯТ?", bg_v("23084TheNavalWorkersDigestAttackCounterAttackVwr", 396, bw=True, **PF), px=130),
    V("Не с запада", "63814bYesterdaysNewsreelStateOfIsraelVwr", 156, "солдаты маршируют", "1948 · archive.org", move="in", zoom=0.08, bw_=True, **PF),
    F("Из африканской пустыни", "staub_02.jpg", "стена песчаной бури", "quantamagazine.org", move="in", zoom=0.14),
    V("Кто их поднимает", "dubai_sandstorm", 40, "жёлтая мгла", WC, move="in", zoom=0.08, word_="КТО ИХ ПОДНИМАЕТ — НЕ СКАЗАНО", t_word=0.3),
    F("Авторы фильма долго считают", "drohne_02.jpg", "два MQ-9 Reaper", "pinimg.com", move="in", zoom=0.12),
    W("Но это уже их арифметика", "ИХ АРИФМЕТИКА", bg_v("SpecialD1946", 212, bw=True), px=140),
    V("У него только песок", "youtube-fjFN9jnsX1A", 72, "люди смотрят на бурю", WC, move="in", zoom=0.08, **FJ),
    W("У этой полосы есть имя", "«ЖЁЛТАЯ ЧЕРТА»", bg_v("iraqi_sandstorm", 56), px=150),
    D("В книге Берндта ей отдано", "berndt_2009_p001.png", "Ш. Берндт, «Alois Irlmaier — Ein Mann sagt, was er sieht»", "2009 · с. 266–280", bg_v("youtube-fjFN9jnsX1A", 60, bw=True, **FJ), cy=0.1, scale=1.0),
    V("Он вычерчивает её по карте", "1945-04-05_Air_Army_Invades_Germany", 48, "бомбардировщик силуэтом", "1945 · " + UN, move="in", zoom=0.08, bw_=True),
    M("от Балтики мимо Праги", ok=YL, wedges=(), donau=True, band=[(18.6, 54.4), (16.5, 51.5), (14.4, 50.1), (13.8, 48.4), (13.2, 46.8)], points=[("Гданьск", "r"), ("Прага", "l"), ("Вена", "r"), ("Зальцбург", "l")], glow=["Вена", "Зальцбург"], date="РЕКОНСТРУКЦИЯ БЕРНДТА, 2009", label="«жёлтая черта» · линия исследователя, не Ирльмайера · карта условная", zoom=0.12, zoom_c=(0.5, 0.5)),
    F("Считает ширину", "koenigssee_04.jpg", "старинная открытка, Кёнигзе", "hotel-koenigssee.com", move="in", zoom=0.12),
    V("Спорит, заденет ли", "Flickr-2946112413", 0, "Кёнигзе", WC, move="in", zoom=0.08),
    F("Сама карта работа", "donau_04.jpg", "карта Дуная (иллюстрация)", "velo-touring.de", move="in", zoom=0.1),
    V("У Ирльмайера только жёлтый", "dubai_sandstorm", 40, "жёлтая мгла", WC, move="in", zoom=0.08),
    W("и полоса, за которую", "ПОЛОСА, ЗА КОТОРУЮ НИКТО НЕ ПРОЙДЁТ", bg_v("iraqi_sandstorm", 56), px=84),
    V(rep_end(94) + 0.2, "54904-russian-film-liberation-of-zcechslovakia-mos", 196, "колонна танков у здания", "1945 · archive.org", move="out", zoom=0.08, bw_=True, **PF),
    F("И тогда наступает то", "finsternis_06.jpg", "фазы затмения", "asiaone.com", move="in", zoom=0.12),
]
if __name__ == "__main__":
    run(8, SPEC, music="mystery.mp3")
