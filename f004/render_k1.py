#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004 «Собчак» — К1: первая минута (реплики 1–18, начало по варианту Б). Его слово 23.12: фамилия = фото, топоним = карта, событие = хроника;
планы 1–2 с, ни одной стоячей секунды, текст только поверх живого кадра, звук на каждой склейке тихо и разный, диаграмма голоса только на подлинных кусках."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f4
f4.init("K1")
from f4 import cue, rel, pstart_n
import shot4 as S4
from shot4 import S, ph, dk
import shot

C = f4.C; W, H = f4.W, f4.H
S.AMBIENT = [ph("putin_2023", 2), ph("sobchak_1990", 3), ph("moscow_1991", 2), ph("sevastopol_flot", 3), ph("kiev_1991", 2), ph("sobchak_1995", 2)]
SPB = (30.32, 59.94); KRYM = "Крым"
shot.PT.update({"Санкт-Петербург": SPB, "Харьков": (36.23, 49.99), "Одесса": (30.73, 46.48), "Луганск": (39.31, 48.57), "Херсон": (32.62, 46.64), "Николаев": (31.99, 46.97)})
q8 = pstart_n(8); q10 = pstart_n(10)

SPEC = [
    # 1 · тишина 1 с: Кремль, стол, резкий наезд, удар
    (0.0, "clip", dict(key="p23", sec=1.0, zoom=1.18, shake=6, label=False, grade_k=0.5)),
    # 2 · вариант Б: фраза печатается поверх кадров Кремля
    ("Вы хотите уходить", "words", dict(text="«ВЫ ХОТИТЕ УХОДИТЬ? УХОДИТЕ…»", px=96, line=False, bg=("clip", dict(key="p23", sec=22.0, label=False)))),
    ("Но уходите с тем", "words", dict(text="«…УХОДИТЕ С ТЕМ, С ЧЕМ ПРИШЛИ»", px=96, line=False, bg=("clip", dict(key="p23", sec=88.0, label=False, zoom=1.1)))),
    ("Это Путин", "foto", dict(key=ph("putin_2023", 1), place="Владимир Путин", date="13 июня 2023 · источник в реестре", cx=0.5, cy=0.3, zoom=0.14)),
    ("Кремль, июнь", "clip", dict(key="p23", sec=58.0, zoom=1.08, icons=[("kremlin", 1620, 300, 0.2, 110)], word_="ИЮНЬ 2023", date="13 июня 2023 · kremlin.ru · трансляция «Известий»")),
    # 3 · начальник — Собчак, первый мэр Петербурга
    ("Он пересказывает", "clip", dict(key="p23", sec=40.0, zoom=1.12, label=False, word_="ПЕРЕСКАЗЫВАЕТ")),
    ("Анатолия Собчака", "foto", dict(key=ph("sobchak_1990", 1), place="Анатолий Собчак", date="1991 · источник в реестре", cx=0.5, cy=0.25, zoom=0.18), "wipe"),
    ("первого мэра", "map", dict(okno="BALT", points=[("Санкт-Петербург", "r")], ring="Санкт-Петербург", date="1992", label="Санкт-Петербург · мэрия", zoom=0.12, icons=[("parliament", "Санкт-Петербург", 0.2, 96)])),
    ("Петербурга", "clip", dict(key="b", sec=0.3, zoom=1.06, flash_=True)),
    # 4 · запись существует
    ("Запись, на которую", "clip", dict(key="b", sec=60.0, zoom=1.08, drift=(0.03, 0.0))),
    ("существует", "clip", dict(key="b", sec=660.0, zoom=1.1, label=False, word_="ЗАПИСЬ ЕСТЬ")),
    ("Прямой эфир", "calendar", dict(year=1992, month=1, day=8, t_day=0.5, note="прямой эфир РТР · 8 января 1992")),
    ("восьмое января", "clip", dict(key="b", sec=1080.0, zoom=1.08, icons=[("tv", 1620, 300, 0.2, 100)])),
    ("девяносто второго", "clip", dict(key="b", sec=2553.0, zoom=1.1, drift=(-0.03, 0.0), label=False)),
    ("Пятьдесят шесть минут", "counter", dict(value="56 МИНУТ", top="полная запись передачи", px=230, count_from=0, bg=("clip", dict(key="b", sec=240.0, label=False)))),
    # 5 · прошли по секундам — этих слов нет
    ("Мы прошли", "clip", dict(key="b", sec=180.0, zoom=1.1, speed=2.5, label=False, icons=[("reel", 1620, 300, 0.1, 100)])),
    ("Этих слов", "stamps", dict(items=[("ЭТИХ СЛОВ НЕТ", "red")], px=110, bg=("clip", dict(key="b", sec=2100.0, label=False)))),
    # 6 · тишина 1 с
    (pstart_n(6), "clip", dict(key="b", sec=2700.0, zoom=1.14, shake=8, label=False, bw=True)),
    # 7 · есть другие, очень похожие
    ("Есть другие", "clip", dict(key="b", sec=2574.0, zoom=1.06, word_="ПОХОЖИЕ")),
    # 8 · ОРИГИНАЛ Собчак 00:42:53
    (q8 - 0.4, "zapis", dict(n=8, who="Анатолий Собчак", source="«Без ретуши», РТР · 8 января 1992 · 00:42:53", words="«…только на ту территорию, с которой она вошла в Союз»", tc="00:42:53")),
    # 9 · через несколько секунд
    ("Но послушайте", "clip", dict(key="b", sec=2580.0, zoom=1.08, label=False)),
    ("через несколько секунд", "counter", dict(value="+14 СЕКУНД", top="та же запись", px=200, count_from=0, bg=("clip", dict(key="b", sec=2577.0, label=False)))),
    # 10 · ОРИГИНАЛ Собчак 00:43:11
    (q10 - 0.4, "zapis", dict(n=10, who="Анатолий Собчак", source="«Без ретуши», РТР · 8 января 1992 · 00:43:11", words="«Не предметом борьбы, не предметом территориальных захватов…»", tc="00:43:11")),
    # 11 · не захват — переговоры
    ("Не захват", "words", dict(text="ПЕРЕГОВОРЫ", px=170, bg=("clip", dict(key="b", sec=2595.0, label=False)))),
    ("Этой половины", "clip", dict(key="p23", sec=40.0, zoom=1.1, label=False, bw=True, word_="НЕТ")),
    ("пересказе нет", "clip", dict(key="b", sec=2597.0, zoom=1.08, label=False)),
    # 12 · журналист останавливает
    ("Дальше интереснее", "clip", dict(key="b", sec=2521.0, zoom=1.1, label=False)),
    ("Прямо в студии", "clip", dict(key="b", sec=2480.0, zoom=1.0, drift=(0.04, 0.0), label=False)),
    ("его останавливает", "clip", dict(key="b", sec=2489.0, zoom=1.1, date="Олег Макаров · «Демократическая Россия»", icons=[("mic", 1620, 300, 0.2, 100)])),
    ("Вы не боитесь", "clip", dict(key="b", sec=2529.8, zoom=1.08, label=False)),
    ("вашими словами", "clip", dict(key="b", sec=2553.5, zoom=1.12, label=False, drift=(-0.03, 0.0))),
    # 13 · хватило двух дней — «Известия»
    ("Завтра не понадобилось", "flip", dict(values=["8 ЯНВАРЯ 1992", "9 ЯНВАРЯ 1992", "10 ЯНВАРЯ 1992"], label="хватило двух дней", px=150)),
    ("Хватило двух", "doc", dict(key=dk("izvestiya_1992-01-10_no8-1"), place="«Известия», 10 января 1992", date="первая полоса · скан", cx=0.5, cy=0.12, zoom=0.16, icon="newspaper")),
    ("Газета", "foto", dict(key=ph("moscow_1991", 3), place="Москва, газетный киоск", date="1992 · источник в реестре", cx=0.5, cy=0.5, zoom=0.14), "wipe"),
    ("Собчак грозит", "foto", dict(key=ph("sevastopol_flot", 1), place="Севастополь, Черноморский флот", date="начало 1990-х · источник в реестре", cx=0.5, cy=0.5, zoom=0.12, word_="«ГРОЗИТ»")),
    # 14 · угрозы нет
    ("В записи такой", "clip", dict(key="b", sec=1581.0, zoom=1.08, label=False)),
    ("Мы проверили", "clip", dict(key="b", sec=1471.0, zoom=1.06, label=False, word_="ПРОВЕРИЛИ")),
    # 15 · книга, три года спустя
    ("Через три года", "clip", dict(key="deb96", sec=615.0, zoom=1.1, date="теледебаты, 1996")),
    ("выходит его книга", "doc", dict(key=dk("sobchak_zhila-byla_1995-00"), place="А. Собчак, «Жила-была коммунистическая партия»", date="Лениздат, 1995 · скан", cx=0.5, cy=0.3, zoom=0.14, icon="book")),
    ("Харьков", "foto", dict(key=ph("kharkov_1920s", 1), place="Харьков", date="1920-е · источник в реестре", cx=0.5, cy=0.5, zoom=0.14)),
    ("Одесса", "foto", dict(key=ph("odessa_1920s", 1), place="Одесса", date="1920-е · источник в реестре", cx=0.5, cy=0.5, zoom=0.14)),
    ("Донецк", "foto", dict(key=ph("yuzovka_1920s", 1), place="Юзовка (Донецк)", date="около 1920 · источник в реестре", cx=0.5, cy=0.5, zoom=0.14)),
    # 16 · одна цифра
    ("Рядом стоит год", "doc", dict(key=dk("sobchak_zhila-byla_1995-112"), place="страница 112", date="«Жила-была коммунистическая партия», 1995", cx=0.5, cy=0.42, zoom=0.22, word_="1923")),
    ("Она неверная", "clip", dict(key="deb96", sec=975.0, zoom=1.1, label=False, word_="НЕВЕРНАЯ")),
    ("И на ней держится", "clip", dict(key="b", sec=2290.0, zoom=1.08, label=False)),
    ("что вы увидите", "foto", dict(key=ph("taran_1988", 1), place="Чёрное море, 12 февраля 1988", date="таран: «Беззаветный» и USS Yorktown · съёмка ВМС США", cx=0.5, cy=0.5, zoom=0.16)),
    # 17 · тот же список — Путин
    ("Потому что почти", "clip", dict(key="p14b", sec=6486.0, zoom=1.08, date="клуб «Валдай» · 24 октября 2014")),
    ("почти с тем же", "clip", dict(key="p14a", sec=3990.5, zoom=1.08, date="прямая линия · 17 апреля 2014")),
    ("произнесёт Владимир", "wall", dict(cards=[("Харьковская · Одесская · Донецкая · Херсонская · Николаевская", "Собчак, 1995"), ("Харьков · Луганск · Донецк · Николаев · Херсон · Одесса", "Путин, 2014")], step=0.5, bg=("clip", dict(key="p14b", sec=6493.0, label=False)))),
    ("В год, когда Крым", "map", dict(okno="BLACK", zone="Крым", ring="Севастополь", points=[("Севастополь", "l")], date="2014", label="Крым под контролем России", zoom=0.14, icons=[("flag", "Севастополь", 0.3, 90)])),
    ("под контроль", "clip", dict(key="fin", sec=9.0, zoom=1.08, date="Финляндия, май 1992 · архив Yle", word_="1992")),
    # 18 · предсказал или подсказал
    ("Так что сделал", "clip", dict(key="fin", sec=0.3, zoom=1.1, label=False)),
    ("Предсказал", "stamps", dict(items=[("ПРЕДСКАЗАЛ?", "white"), ("ПОДСКАЗАЛ?", "red")], px=104, step=0.7, bg=("clip", dict(key="b", sec=120.0, label=False)))),
    ("Отвечаем только", "clip", dict(key="p22", sec=219.0, zoom=1.08, date="обращение · 21 февраля 2022 · kremlin.ru")),
    ("по записям и бумагам", "doc", dict(key=dk("vs_sssr_12_6_2-0"), place="стенограмма Верховного Совета СССР", date="26 августа 1991 · скан", cx=0.5, cy=0.2, zoom=0.16, icon="seal")),
]
frame = S4.build(SPEC)
if __name__ == "__main__":
    f4.run(frame, S4.sfx_auto(), "mystery.mp3")
