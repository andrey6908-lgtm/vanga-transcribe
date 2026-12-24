#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — К1: ХУК (блок 1 целиком, до титра названия). Первая минута: план 1–2 с, под каждую фразу диктора свой живой кадр,
виды чередуются (хроника · фото · документ · карта · лицо), вставки только поверх живого кадра, ни одного кадра без картинки."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kino as Kn
from kino import clip, cue, rep, rep_end
TL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice", "timeline.json"), encoding="utf-8"))
t12_end = next(e["end"] for e in TL if e["n"] == 12); t13 = next(e["start"] for e in TL if e["n"] == 13)
Kn.init("K1", 0.0, t12_end + 0.35, first_minute=True)   # титр названия — в хвосте EXTRA 2 с (пауза сценария)

UN = "Universal Newsreel · archive.org"; CAST = "Castle Films · archive.org"; WC = "Wikimedia Commons"; VB = "Vogt / Berndt · «Ich seh's ganz deutlich»"
V = lambda key, src, place, sub, **p: dict(key=key, src=src, place=place, sub=sub, **p)
vid = lambda vid_id, start, **p: ("vid", clip(vid_id, start), 0.0, p)
fot = lambda name, **p: ("foto", name, p)

SPEC = [
    (0.0, "vid", V(clip("1945-05-10_Funeral_Pyres_of_Nazidom", 4), 0.0, None, None, dark=0.55, bw_=True, move="out", zoom=0.1)),
    ("Сначала убьют человека", "foto", dict(key="gandhi_02.jpg", place="похороны Ганди, Дели", sub="1948 · magnumphotos.com", move="in", zoom=0.12, bw_=True)),
    (("after_1", 0), "vid", V(clip("gandhi_video", 16), 0.0, "похоронная процессия, Дели", "1948 · " + WC, move="in", zoom=0.08)),
    ("Высокопоставленного", "foto", dict(key="gandhi_01.jpg", place="похороны Ганди, солдаты и толпа", sub="1948 · magnumphotos.com", move="right", zoom=0.1, bw_=True)),
    ("Третьего по счёту", "vid", V(clip("gandhi_video", 180), 0.0, "Махатма Ганди", "убит в январе 1948 · " + WC, move="in", zoom=0.1)),
    ("Двое уже убиты", "foto", dict(key="gandhi_07.jpg", place="толпа на крышах, Дели", sub="1948 · blogger.com", move="up", zoom=0.1, bw_=True)),
    ("и граф Бернадот", "word", dict(bg=vid("2IYG9dUCgBw85Nj8aNW1n16KMcTRo6", 104, bw=True), text="ГРАФ БЕРНАДОТ · 1948", px=120, place="Палестина, 1948", sub="News Review of 1948 · archive.org")),
    ("Имени третьего", "doc", dict(bg=vid("63814bYesterdaysNewsreelStateOfIsraelVwr", 156, bw=True), page="echo_1950-05-12_p001.png", place="Echo der Woche, 12 мая 1950", sub="строка о третьем убийстве", box=[140, 266, 300, 300], cx=0.5, cy=0.15, zoom_box=0.9)),
    (("after_2", 0), "foto", dict(key="ruinen_1945_06.jpg", place="Германия, 1945", sub="архивное фото", move="in", zoom=0.1, bw_=True)),
    (("okno1", 0), "okno", dict(bg=fot("ruinen_1945_02.jpg", move="in", zoom=0.08, bw=True), line="okno_01.png", source="Echo der Woche · 12 мая 1950 · с. 7",
                                perevod="Мировая катастрофа разразится за одну ночь, когда случится третье убийство.", t_perevod=rep(3))),
    (("after_okno1", 0), "vid", V(clip("1945-03-15_Allies_Open_Final_Drive_In_Germany", 112), 0.0, "Германия, весна 1945", UN, move="right", zoom=0.08)),
    ("Так немецкая газета", "foto", dict(key="zeitung_1949_01.jpg", place="газетный киоск", sub="конец 1940-х · pastvu.com", move="in", zoom=0.12)),
    ("слова колодезника", "vid", V(clip("vogt_berndt_teil1", 3420), 0.0, None, None, frame=VB, move="in", zoom=0.06)),
    ("из баварского городка", "map", dict(ok=Kn.K.Okno(lon=(8.5, 15.5), lat=(46.3, 50.7)), wedges=(), donau=True, points=[("Фрайлассинг", "r"), ("Мюнхен", "l"), ("Розенхайм", "b")], glow=["Фрайлассинг"], date="БАВАРИЯ · 1950", label="Фрайлассинг, у границы с Австрией", zoom=0.12, zoom_c=(0.6, 0.55))),
    ("Алоис Ирльмайер", "portrait", dict(key="irlmaier_04.jpg", place="Алоис Ирльмайер, колодезник из Фрайлассинга", sub="1894–1959 · odycdn.com", move="in", zoom=0.1, cy=0.3)),
    ("И вот что, по записям", "vid", V(clip("vogt_berndt_teil1", 3760), 0.0, None, None, frame=VB, move="in", zoom=0.06)),
    (("pause_before_5", 0), "portrait", dict(key="irlmaier_03.jpg", place="Алоис Ирльмайер с лозой", sub="архивное фото · compact-online.de", move="left", zoom=0.1, bw_=True)),
    ("Деньги теряют цену", "foto", dict(key="markt_1948_05.jpg", place="чёрный рынок, Германия", sub="1948 · Bundesarchiv · ranker.com", move="in", zoom=0.14, bw_=True)),
    ("Потом революция", "vid", V(clip("70374e-castle-films-news-parade-of-the-year-1950-vwr", 16), 0.0, "демонстрация, 1950", CAST, move="in", zoom=0.08)),
    ("Потом ночь", "word", dict(bg=vid("Flickr-36335368056", 0), text="НОЧЬ", px=170)),
    ("Русские нападают", "vid", V(clip("48834UnknownRussianFilm7", 92), 0.0, "советские танки и пехота", "1945 · archive.org", move="in", zoom=0.1)),
    ("Три клина идут", "map", dict(wedges=[((24.0, 53.5), (7.5, 52.0)), ((23.0, 51.0), (8.5, 50.0)), ((22.0, 48.8), (11.5, 48.4))], donau=True, points=[("Берлин", "t"), ("Мюнхен", "b"), ("Рур", "l"), ("Вена", "r")], date="ТРИ КЛИНА", label="по брошюре Адльмайера, 1950–1955 · Дунай — голубая вода", zoom=0.1, zoom_c=(0.45, 0.5))),
    ("В Италии убивают священников", "foto", dict(key="rom_vatikan_08.jpg", place="Пий XII и кардиналы, Ватикан", sub="1950-е · vaticannews.va", move="in", zoom=0.12, bw_=True)),
    ("Рушатся церкви", "vid", V(clip("NPC-10588", 160), 0.0, "собор после бомбёжки, Италия", "1943 · Giornale Luce · archive.org", move="up", zoom=0.1, bw_=True)),
    ("Папа бежит из Рима", "foto", dict(key="rom_vatikan_09.jpg", place="Пий XII", sub="1950-е · vijesti.me", move="in", zoom=0.12, cy=0.3)),
    ("в одежде паломника", "vid", V(clip("48014CastleFilmsTheStoryOfPopePiusXII", 200), 0.0, "Пий XII в толпе, Рим", "1954 · " + CAST, move="in", zoom=0.1)),
    ("Горит город с высокой", "foto", dict(key="paris_03.jpg", place="Париж, ночь", sub="1940-е · ww2abc.com", move="in", zoom=0.14, cy=0.4)),
    ("железной башней", "vid", V(clip("29egzIoqhQtmBWLAmXTPxw4PQesXSv", 24), 0.0, "Эйфелева башня", "1950 · archive.org", move="in", zoom=0.1)),
    ("Поджигают его не те", "foto", dict(key="paris_2005_02.jpg", place="пригороды Парижа, оцепление", sub="ноябрь 2005 · independent.co.uk", move="in", zoom=0.12)),
    ("кто пришёл с востока", "vid", V(clip("54904-russian-film-liberation-of-zcechslovakia-mos", 32), 0.0, "танки идут по полю", "1945 · archive.org", move="in", zoom=0.1, bw_=True)),
    ("Свои", "foto", dict(key="paris_2005_03.jpg", place="пригороды Парижа", sub="ноябрь 2005 · cgtn.com", move="in", zoom=0.14)),
    ("И город сровняют", "vid", V(clip("24692nuremburg", 24), 0.0, "Нюрнберг, 1945", "archive.org", move="out", zoom=0.1, bw_=True)),
    ("землёй", "foto", dict(key="ruinen_1945_07.jpg", place="арка в руинах", sub="1945 · zb-media.com", move="up", zoom=0.12, bw_=True)),
    ("С востока летит самолёт", "vid", V(clip("1944-6_Battle_For_Rome", 200), 0.0, "бомбардировщик", "1944 · " + UN, move="in", zoom=0.1, bw_=True), "cut"),
    ("Бросает что-то в море", "foto", dict(key="flugzeug_1940_01.jpg", place="бомбардировщик He-111 в полёте", sub="1940-е · mk.ru", move="right", zoom=0.12, bw_=True)),
    ("Вода встаёт, как башня", "vid", V(clip("CEP00110", 24), 0.0, "столб воды, Бикини", "1946 · archive.org", move="in", zoom=0.1)),
    ("Часть гордого острова", "foto", dict(key="nordsee_03.jpg", place="Северное море, волна у дамбы", sub="nos.nl", move="in", zoom=0.14)),
    ("уходит на дно", "vid", V(clip("Flood53", 60), 0.0, "наводнение, Нидерланды", "1953 · archive.org", move="left", zoom=0.08)),
    ("Потом с неба сыплется", "foto", dict(key="staub_02.jpg", place="стена песчаной бури", sub="quantamagazine.org", move="in", zoom=0.14)),
    ("Потом становится темно", "vid", V(clip("eclipse_australia", 16), 0.0, "полное солнечное затмение", "2012 · " + WC, move="in", zoom=0.08)),
    ("На семьдесят два часа", "number", dict(bg=vid("eclipse_south_carolina", 24), value="72 ЧАСА", top="тьма длится", px=220)),
    ("А когда тьма уходит", "vid", V(clip("70352Berchtesgarten", 24), 0.0, "Альпы, Берхтесгаден", "1950-е · archive.org", move="right", zoom=0.08)),
    ("И в Баварии растёт", "foto", dict(key="weinberg_02.jpg", place="виноградник на склоне", sub="cisterscapes.eu", move="in", zoom=0.12)),
    (("vinograd", 0), "vid", V(clip("botrytis_wine", 48), 0.0, "сбор винограда", WC, move="in", zoom=0.08)),
    (("pause_before_11", 0), "doc", dict(bg=vid("1945-05-17_U-Boat_Menace_Ended", 156, bw=True), page="echo_1950-05-12_p001.png", place="Echo der Woche, 12 мая 1950", sub="газетная полоса", box=None, cx=0.5, cy=0.12, scale=1.0)),
    ("Это не один текст", "vid", V(clip("PostwarG", 104), 0.0, "над Германией", "1947 · Postwar Germany · archive.org", move="in", zoom=0.08)),
    ("Это собрано из газет", "foto", dict(key="zeitung_1949_02.jpg", place="газетный киоск «Der Tag»", sub="конец 1940-х · pastvu.com", move="left", zoom=0.1)),
    ("Мы пройдём по каждому", "vid", V(clip("vogt_berndt_teil1", 3520), 0.0, None, None, frame=VB, move="in", zoom=0.06)),
    ("Где напечатано", "doc", dict(bg=vid("PostwarG_2", 52, bw=True), page="landeszeitung_1949-10-22_p001.png", place="Bayerische Landeszeitung, 22 октября 1949", sub="с. 7", box=[870, 1392, 1171, 1430], cx=0.5, cy=0.2, zoom_box=0.8)),
    ("В каком году", "vid", V(clip("1945-03-26_Allies_Drive_Across_Rhine_To_Victory", 8), 0.0, "Германия, 1945", UN, move="in", zoom=0.08, bw_=True, word_="1949 · 1950 · 1955", t_word=0.2)),
    ("На какой странице", "doc", dict(bg=vid("PostwarG_2", 96, bw=True), page="adlmaier_1955_p048.png", place="Адльмайер, «Blick in die Zukunft», 1955", sub="с. 93", box=[805, 232, 1560, 305], cx=0.5, cy=0.1, zoom_box=0.8)),
    ("Что сказал он сам", "portrait", dict(key="irlmaier_01.jpg", place="Алоис Ирльмайер", sub="архивное фото · bolgegundem.com.tr", move="in", zoom=0.1, bw_=True)),
    ("Что дописали после", "vid", V(clip("vogt_berndt_teil1", 3940), 0.0, None, None, frame=VB, move="in", zoom=0.06)),
    ("И что к этим словам", "foto", dict(key="notre_dame_2019_01.jpg", place="пожар Нотр-Дам, Париж", sub="апрель 2019 · vedomosti.ru", move="in", zoom=0.14)),
    ("И главное", "vid", V(clip("youtube-s4oh1WCGfdM", 20), 0.0, "Москва, Красная площадь", "1 мая 1950 · archive.org", move="in", zoom=0.1)),
    ("Что в этих записях сказано", "foto", dict(key="sowjet_1945_07.jpg", place="колонна Т-34", sub="1940-е · waralbum.ru", move="right", zoom=0.12, bw_=True)),
    ("Потому что у каждого", "foto", dict(key="prag_03.jpg", place="колонна у Карлова моста, Прага", sub="1945 · waralbum.ru", move="right", zoom=0.12, bw_=True)),
    ("Всё начинается с востока", "vid", V(clip("xd-10524-revolt-in-hungary-vwr", 456), 0.0, "советские танки, Будапешт", "1956 · " + CAST, move="in", zoom=0.1, bw_=True, word_="С ВОСТОКА", t_word=0.2)),
    (("title", 0), "title", dict(bg=vid("1945-04-05_Air_Army_Invades_Germany", 96, bw=True), name="ПРЕДСКАЗАНИЯ АЛОИСА ИРЛЬМАЙЕРА", sub="будущее России, Европы и человечества", px=120)),
]
# именованные моменты
MARK = {"okno1": rep(3) - 1.0, "after_okno1": rep(3) + 4.4, "pause_before_5": cue("он видит дальше"), "vinograd": cue("виноград"), "after_2": rep_end(2) + 0.1, "after_1": rep_end(1) + 0.1,
        "pause_before_11": rep_end(10) + 0.4, "title": rep_end(12) + 0.35}
SPEC = [((MARK[w[0]] if isinstance(w, tuple) and w[0] in MARK else w), k, p) + tuple(rest) for (w, k, p, *rest) in SPEC]
Kn.HUSH = [(rep(1) - 1.0, 1.0), (rep(12) - 0.3, 0.5)]
if __name__ == "__main__":
    Kn.run(SPEC, "IRL_K1", music="mystery.mp3", extra=2.0)
