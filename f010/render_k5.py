#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010 «Сталин» — К5: «беседа с Коллонтай» (четыре улики, на экране только обложка и год), «ветер истории», 1951–1952, голос 14 октября 1952."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f10 as f5
f5.init("K5")
from f10 import cue, rel, O
import shot as S
from shot import ph
import karta as K

EUR = K.Okno((16.0, 71.6), (40.0, 60.0)); KOREA = K.Okno((114.0, 136.6), (33.0, 43.0))
FOTO = "фото: Яндекс.Картинки, источник в реестре"; SRC = "хроника · archive.org"
S.PT["Париж"] = (2.35, 48.86)
S.AMBIENT = [ph("stalin2_1935_stalin2_1935_02.jpg"), ph("stalin2_1935_stalin2_1935_03.webp"), ph("stalin2_1937_stalin2_1937_01.jpg"), ph("stalin2_1937_stalin2_1937_03.png"), ph("stalin2_1939_stalin2_1939_02.jpg"),
             ph("stalin2_1943_stalin2_1943_01.jpg"), ph("stalin2_1943_stalin2_1943_02.jpg"), ph("lenin_1922_b_lenin_1922_b_03.jpg"), ph("khrushchev_50s_khrushchev_50s_06.jpg"), ph("stalin2_1928_stalin2_1928_01.jpg"),
             ph("stalin2_1928_stalin2_1928_03.jpg"), ph("stalin2_1930_stalin2_1930_01.jpg")]
def dt(a, b): return max(0.0, cue(a) - cue(b))
o4 = rel(O[0]["clip_start"]) - 0.3      # Сталин, 14 октября 1952
NATO = ["France", "United Kingdom", "Italy", "Norway", "Denmark", "Belgium", "Netherlands", "Portugal"]
SPEC = [
    (0.0, "title", dict(name="НОЯБРЬ 1939?", sub="Кремль · «беседа с Коллонтай»", px=170)),
    ("Сталин будто бы принимает в Кремле", "foto", dict(key=ph("stalin2_1939_stalin2_1939_01.webp"), place="Сталин, 1939", date=FOTO, cx=0.5, cy=0.3, zoom=0.08, word_="БУДТО БЫ")),
    ("Александру Коллонтай, посла в Швеции", "portrait", dict(key=ph("kollontai2_kollontai2_01.jpg"), who="Александра Коллонтай", what="посол СССР в Швеции с 1930 года", year="", cy=0.2)),
    ("И говорит с ней о будущем", "map", dict(okno=EUR, points=[("Стокгольм", "l"), ("Москва", "r")], route=("Стокгольм", "Москва"), date="НОЯБРЬ 1939", label="Стокгольм — Москва", zoom=0.08, lift=70), "wipe"),
    ("Его имя, говорит он", "strike", dict(items=[("«ИМЯ БУДЕТ ОБОЛГАНО, ОКЛЕВЕТАНО»", 0.0, None)], title="так напечатано в 1998 году", px=56, y0=340,
                                    bg=("foto", dict(key=ph("kollontai_c.jpg"), place="Коллонтай", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("В республиках «с особой силой", "strike", dict(items=[("«ПОДНИМЕТ ГОЛОВУ НАЦИОНАЛИЗМ»", 0.0, None), ("«ПРОТИВОРЕЧИЯ С ЗАПАДОМ»", dt("И ещё: «возникнут", "В республиках «с особой силой"), None)], title="так напечатано в 1998 году", px=56, y0=340,
                                    bg=("foto", dict(key=ph("kollontai_a.jpg"), place="Коллонтай", date=FOTO, cx=0.5, cy=0.25, zoom=0.05, bw=True))), "wipe"),
    ("Клевета. Национализм. Ссора", "stamps", dict(items=[("КЛЕВЕТА", "grey"), ("НАЦИОНАЛИЗМ", "grey"), ("ССОРА С ЗАПАДОМ", "grey")], px=84, step=max(0.5, dt("Национализм.", "Клевета.")))),
    ("Совпало всё", "words", dict(text="СЛИШКОМ ХОРОШО", sub="совпало всё", px=130, bg=("foto", dict(key=ph("kollontai_r4_kollontai_r4_02.jpg"), place="Коллонтай", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True))), "wipe"),
    ("Улика первая: где это напечатано", "newspaper", dict(head_lines=["Беседа", "со Сталиным"], date_line="ЖУРНАЛ «ДИАЛОГ» · 1998 · № 8 · «ПРАВДА», ИЮНЬ 1998", seed=81, caption_=("первая публикация — 1998 год", "обложка условная: скана нет · текст беседы на экран не выводим"))),
    ("Через сорок пять лет после смерти", "timeline", dict(points=[(1939, "«беседа»"), (1953, "смерть Сталина"), (1991, "распад СССР"), (1998, "первая публикация")], active=4, title="когда это напечатано")),
    ("К тому времени национализм", "stamps", dict(items=[("НЕ ПРОРОЧЕСТВО — НОВОСТИ", "red")], px=84, bg=("foto", dict(key=ph("kiev_1991_ref_kiev_1991_ref_03.png"), place="Киев, 1991", date=FOTO, cx=0.5, cy=0.4, zoom=0.05))), "wipe"),
    ("Улика вторая", "paper", dict(head="ЖУРНАЛ ПОСЕТИТЕЛЕЙ КАБИНЕТА СТАЛИНА", lines=["ноябрь 1939 · день за днём · фамилии, часы и минуты", "Коллонтай — в эти дни в журнале нет"], mark=1, seed=82, px=42, caption_=("публикация: «Исторический архив», 1995–1997 · страница условная", None))),
    ("Коллонтай в те дни в нём нет", "stamps", dict(items=[("В ЖУРНАЛЕ НЕТ", "red")], px=120, bg=("foto", dict(key=ph("stalin2_1937_stalin2_1937_02.jpg"), place="Сталин, 1937", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Улика третья, самая простая", "words", dict(text="УЛИКА ТРЕТЬЯ", sub="дневник самой Коллонтай", px=130), "wipe"),
    ("Дневник самой Коллонтай", "paper", dict(head="ДНЕВНИК · 22 НОЯБРЯ 1939", lines=["в Москве — два дня", "приказ лететь обратно", "«Сталина так и не видела. Досадно!»"], mark=2, seed=83, px=46, caption_=("«Дипломатические дневники», 2001, т. 2 · страница условная", None))),
    ("«Сталина так и не видела", "quote", dict(text="Сталина так и не видела. Досадно!", tc="22 НОЯБРЯ 1939", who="дневник Александры Коллонтай", px=60, bg=("foto", dict(key=ph("kollontai3_kollontai3_01.jpg"), place="Коллонтай", date=FOTO, cx=0.5, cy=0.3, zoom=0.05)))),
    ("Саму её уже не спросить", "portrait", dict(key=ph("kollontai2_kollontai2_04.jpg"), who="Александра Коллонтай", what="умерла в марте 1952 года · за шесть лет до публикации «беседы»", year="", bw=True, cy=0.2), "wipe"),
    ("Есть и четвёртая", "words", dict(text="УЛИКА ЧЕТВЁРТАЯ", sub="антисемитская вставка — читать не будем", px=120)),
    ("Читать это место мы не будем", "stamps", dict(items=[("ЧИТАТЬ НЕ БУДЕМ", "red")], px=100, bg=("foto", dict(key=ph("kollontai_r4_kollontai_r4_02.jpg"), place="Коллонтай", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Она многое говорит о времени", "flip", dict(values=["1939", "1998"], label="где и когда появился текст", px=240, sub="журнал «Диалог», 1998, № 8")),
    ("Кто его сочинил, не установлено", "foto", dict(key=ph("stalin2_1946_stalin2_1946_01.jpg"), place="Сталин, 1946", date=FOTO, cx=0.5, cy=0.3, zoom=0.06, bw=True, word_="АВТОР НЕИЗВЕСТЕН"), "wipe"),
    ("Подлинник, который будто бы лежит", "paper", dict(head="НЕ УСТАНОВЛЕНО", lines=["автор текста — неизвестен", "подлинник — никто не показал", "вывод: вероятно, подделка"], mark=2, seed=84, px=46)),
    ("Поэтому говорим осторожно", "stamps", dict(items=[("ВЕРОЯТНАЯ ПОДДЕЛКА", "red")], px=100, bg=("foto", dict(key=ph("kollontai_b_posol.jpg"), place="Коллонтай", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Но свидетельница сама записала", "words", dict(text="«НЕ ВИДЕЛА»", sub="запись в дневнике · 22 ноября 1939", px=150), "wipe"),
    ("Рядом ходит ещё одна фраза", "quote", dict(text="Я знаю, что после моей смерти на мою могилу нанесут кучу мусора. Но ветер истории безжалостно развеет её!", tc="ПРИПИСЫВАЕТСЯ", who="по книгам, изданным после смерти рассказчиков", px=46, bg=("foto", dict(key=ph("stalin2_1948_stalin2_1948_01.jpg"), place="Сталин, 1948", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Она известна по книгам", "portrait", dict(key=ph("molotov_molotov_05.jpg"), who="Вячеслав Молотов", what="«Сто сорок бесед с Молотовым» · книга Чуева вышла в 1991 году, после смерти Молотова", year="", cy=0.2)),
    ("Вывод тех, кто её проверял", "stamps", dict(items=[("СКОРЕЕ ВСЕГО, НЕПРАВДА", "red")], px=92, bg=("foto", dict(key=ph("stalin2_1948_stalin2_1948_03.jpg"), place="Сталин, 1948", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True))), "wipe"),
    ("Выходит, самые красивые пророчества", "words", dict(text="НАПИСАНЫ ЗА НЕГО", sub="самые красивые пророчества о его посмертной судьбе", px=110)),
    ("А что он говорил о жизни после себя", "foto", dict(key=ph("stalin2_1951_stalin2_1951_01.jpg"), place="Сталин, 1951", date=FOTO, cx=0.5, cy=0.3, zoom=0.08, word_="НА САМОМ ДЕЛЕ?")),
    ("Совсем другое", "title", dict(name="ФЕВРАЛЬ 1951", sub="ответ на вопросы корреспондента «Правды»", px=170), "wipe"),
    ("«Война может стать неизбежной", "newspaper", dict(head_lines=["Ответ корреспонденту", "«Правды»"], date_line="МОСКВА · «ПРАВДА» · 17 ФЕВРАЛЯ 1951", seed=85, quote="Война может стать неизбежной, если поджигателям войны удастся опутать ложью народные массы, обмануть их и вовлечь их в новую мировую войну.", t_quote=0.8, caption_=("«Правда», 17 февраля 1951 · том 16", "полоса условная: скана номера нет"))),
    ("обмануть их и вовлечь", "words", dict(text="НОВАЯ МИРОВАЯ ВОЙНА", sub="«если поджигателям войны удастся…»", px=110, bg=("foto", dict(key=ph("stalin_1950_b_za_stolom.jpg"), place="Сталин, 1950", date=FOTO, cx=0.5, cy=0.4, zoom=0.05, bw=True)))),
    ("Это напечатано, это подлинное", "stamps", dict(items=[("ПОДЛИННОЕ", "white")], px=130, bg=("foto", dict(key=ph("stalin2_1951_stalin2_1951_02.jpg"), place="Сталин, 1951", date=FOTO, cx=0.5, cy=0.3, zoom=0.05)))),
    ("Хотя в Корее в эти дни уже воюют", "chron", dict(file="korea_a.mp4", start=1.5, place="Корея, 1950", date=SRC), "wipe"),
    ("и не без его участия", "map", dict(okno=KOREA, hot="North Korea", points=[("Пхеньян", "r"), ("Сеул", "r"), ("Пекин", "l")], date="1951", label="война в Корее · с июня 1950", zoom=0.08, lift=70)),
    ("Каким он видел Запад", "words", dict(text="ОДНА СЦЕНА", sub="август 1952 · Кремль", px=150)),
    ("Август пятьдесят второго, Кремль", "foto", dict(key=ph("stalin2_1951_stalin2_1951_03.jpg"), place="Сталин, 1951", date=FOTO, cx=0.5, cy=0.3, zoom=0.08)),
    ("у Сталина посол Франции Луи Жокс", "name", dict(name="Луи Жокс", role="посол Франции в СССР, 1952–1955 · снимка в сборе нет", seed=114)),
    ("Знаем мы её из вторых рук", "paper", dict(head="ИЗ ВТОРЫХ РУК", lines=["письмо посла США Джорджа Кеннана, 25 августа 1952", "FRUS 1952–1954, том VIII, документ 521"], seed=86, px=42), "wipe"),
    ("Сталин назвал Атлантический союз", "map", dict(okno=EUR, zone=NATO, points=[("Париж", "l"), ("Лондон", "l"), ("Москва", "r")], date="АВГУСТ 1952", label="Атлантический союз · 1952", word_="«ОРУДИЕ АГРЕССИИ»", zoom=0.06, lift=70, zone_step=0.15)),
    ("Француз возразил", "stamps", dict(items=[("ОБОРОНИТЕЛЬНЫЙ", "grey")], px=110, bg=("map", dict(okno=EUR, zone=NATO, points=[("Париж", "l")], date="1952", label="«союз оборонительный»", zoom=0.03, lift=70, zone_step=0.1)))),
    ("Тогда Сталин повернулся к своему министру", "name", dict(name="Андрей Вышинский", role="министр иностранных дел СССР, 1949–1953 · снимка в сборе нет", seed=115)),
    ("почему бы и нам в него не вступить", "foto", dict(key=ph("stalin_1950_b_za_stolom.jpg"), place="Сталин за столом, 1950", date=FOTO, cx=0.5, cy=0.4, zoom=0.08, word_="ВСТУПИТЬ?"), "wipe"),
    ("Это насмешка, а не предсказание", "strike", dict(items=[("НАСМЕШКА", 0.0, None), ("ПРЕДСКАЗАНИЕ", 0.6, 1.1)], px=72, y0=360)),
    ("Но через год после его смерти", "map", dict(okno=EUR, points=[("Москва", "r"), ("Париж", "l"), ("Лондон", "l"), ("Вашингтон", "l")], route=("Москва", "Париж"), date="31 МАРТА 1954", label="нота СССР: просьба о вступлении в НАТО", zoom=0.06, lift=70)),
    ("И получила отказ", "stamps", dict(items=[("ОТКАЗ", "red")], px=160, bg=("map", dict(okno=EUR, points=[("Москва", "r")], date="1954", label="ответ трёх держав: отказ", zoom=0.03, lift=70)))),
    ("А вот как он говорил со своими", "foto", dict(key=ph("dacha_interior_dacha_interior_05.jpg"), place="Ближняя дача Сталина", date=FOTO, cx=0.5, cy=0.5, zoom=0.08), "wipe"),
    ("Осень пятьдесят второго, ближний круг", "mosaic", dict(keys=[ph("molotov_b_molotov_b_01.jpg"), ph("beria_beria_02.png"), ph("khrushchev_50s_khrushchev_50s_02.jpg"), ph("stalin2_1948_stalin2_1948_02.jpg")], caps=[("ближний круг · осень 1952 · Молотов, Берия, Хрущёв", FOTO)])),
    ("«Вы слепцы, котята", "quote", dict(text="Вы слепцы, котята, что же будет без меня — погибнет страна, потому что вы не можете распознать врагов.", tc="ОСЕНЬ 1952", who="по докладу Хрущёва, 25 февраля 1956", px=48, bg=("foto", dict(key=ph("dacha_interior_dacha_interior_06.jpg"), place="Ближняя дача", date=FOTO, cx=0.5, cy=0.5, zoom=0.04)))),
    ("Эти слова передал Хрущёв", "portrait", dict(key=ph("khrushchev_50s_khrushchev_50s_01.jpg"), who="Никита Хрущёв", what="первый секретарь ЦК · закрытый доклад XX съезду, 25 февраля 1956", year="1956", cy=0.2), "wipe"),
    ("В пятьдесят шестом, в закрытом докладе", "chron", dict(file="tito1956_a.mp4", start=1.5, place="Москва, июнь 1956 года", date=SRC)),
    ("Свидетель один, и он обвинитель", "stamps", dict(items=[("ОДИН СВИДЕТЕЛЬ", "grey"), ("ОБВИНИТЕЛЬ", "red")], px=92, bg=("foto", dict(key=ph("khrushchev_50s_khrushchev_50s_04.jpg"), place="Хрущёв", date=FOTO, cx=0.5, cy=0.3, zoom=0.05)))),
    ("Но страны и правда не стало", "flip", dict(values=["1953", "1960", "1970", "1980", "1991"], label="страны не стало", px=240, sub="через тридцать восемь лет после его смерти")),
    ("Только не так, как он пугал", "foto", dict(key=ph("stalin2_1946_stalin2_1946_02.jpg"), place="Сталин, 1946", date=FOTO, cx=0.5, cy=0.3, zoom=0.06, bw=True, word_="НЕ ТАК"), "wipe"),
    ("В октябре пятьдесят второго он в последний раз", "foto", dict(key=ph("stalin_1952_xix_sjezd.jpg"), place="XIX съезд партии · Москва, октябрь 1952", date=FOTO, cx=0.5, cy=0.4, zoom=0.08)),
    ("Запись сохранилась", "chron", dict(file="ovation_a.mp4", start=1.5, place="Сталин в зале · овация", date="год записи не установлен · archive.org")),
    (o4, "orig", dict(n=4, key=ph("stalin_1952_xix_sjezd.jpg"), who="Иосиф Сталин", what="речь на XIX съезде · 14 октября 1952 · staroeradio.ru", words="«Товарищи! Разрешите выразить благодарность от имени нашего съезда…»", cx=0.5, cy=0.4, zoom=0.05, place="XIX съезд, октябрь 1952", date="фото: Яндекс.Картинки · запись: staroeradio.ru, reportage.su")),
    ("Через пять месяцев его не станет", "chron", dict(file="ovation_c.mp4", start=1.5, place="Сталин в зале · овация", date="год записи не установлен · archive.org", word_="ПЯТЬ МЕСЯЦЕВ")),
    ("А мы возвращаемся в победный год", "flip", dict(values=["1953", "1951", "1949", "1947", "1945"], label="назад, в победный год", px=240), "wipe"),
    ("Главное слово он сказал там", "words", dict(text="«СНОВА»", sub="главное слово он сказал там", px=170)),
]
frame = S.build(SPEC)
if __name__ == "__main__":
    f5.run(frame, S.sfx_auto(), "mystery.mp3")
