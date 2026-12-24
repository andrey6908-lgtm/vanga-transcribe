#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004 «Собчак» — К3 (реплики 38–50): 42-я минута, Макаров, Казахстан и Литва по формуле 1922 года, главный вопрос, «не призываю», рассыпавшаяся расшифровка, Беловежье, «не записали».
Метод F005: фамилия = портрет/крупный план, топоним = карта (зоны стран по-английски из geojson), документ = скан поверх живого кадра; снимок ≤2 раз на фильм."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f4
f4.init("K3")
from f4 import cue, rel, pstart_n
import shot4 as S4
from shot4 import S, ph, dk
import shot

C = f4.C; W, H = f4.W, f4.H
S.AMBIENT = [ph("moscow_1991", 4), ph("kiev_1991", 6), ph("yeltsin", 6)]
shot.PT.update({"Алма-Ата": (76.95, 43.24), "Вильнюс": (25.28, 54.69), "Первомайск": (30.85, 48.05), "Санкт-Петербург": (30.32, 59.94)})
f4.f5.REC_LEN = 3359.7
Q = {n: pstart_n(n) for n in (42, 46)}
BEL = dk("belovezh_dokumenty_1991-12-03")

S4.MINIMAP = [dict(okno="UA", zone="Ukraine", ring="Киев", label="Украина · границы 1922 года"), dict(okno="KAZ", zone="Kazakhstan", ring="Алма-Ата", label="Казахстан · формула 1922"), dict(okno="BALT", zone="Lithuania", ring="Вильнюс", label="Литва · договор 1939 отменён")]

SPEC = [
    # 38 · 42-я минута: лента записи; Макаров с табличкой
    ("Сорок вторая минута", "tape", dict(marks=[(2521.0, "42-я минута · вопрос Макарова", 0.2), (3359.7, "конец записи", 0.0)], scrub=(0.0, 2521.0), counter="%d МИНУТ", title="ЗАПИСЬ · «БЕЗ РЕТУШИ» · 8 ЯНВАРЯ 1992", bg=("b", 2486.0))),
    ("Микрофон берёт", "clip", dict(key="b", sec=2486.0, zoom=1.1, date="Олег Макаров · еженедельник «Демократическая Россия»", icons=[("mic", 1620, 300, 0.1, 100)])),
    ("еженедельник", "clip", dict(key="b", sec=2480.0, zoom=1.06, label=False, drift=(0.03, 0.0))),
    # 39 · вежливо — и в слабое место: Казахстан
    ("Начинает вежливо", "clip", dict(key="b", sec=2529.0, zoom=1.08, label=False)),
    ("верю, что вы против", "clip", dict(key="b", sec=2537.0, zoom=1.12, label=False, word_="ПРОТИВ НАСИЛИЯ")),
    ("И сразу бьёт", "clip", dict(key="b", sec=2523.0, zoom=1.1, label=False, shake=4, bw=True)),
    ("По договору двадцать второго", "map", dict(okno="KAZ", zone="Kazakhstan", points=[("Алма-Ата", "b")], ring="Алма-Ата", date="1922", label="по формуле 1922 года Казахстан отошёл бы России", word_="КАЗАХСТАН", zoom=0.1, icons=[("pin", "Алма-Ата", 0.3, 80)])),
    ("должен отойти Казахстан", "foto", dict(key=ph("alma_ata_1991", 1), place="Алма-Ата", date="1991", cx=0.5, cy=0.5, zoom=0.14), "wipe"),
    # 40 · формула режет всю карту; пример с Литвой
    ("Формула режет", "map", dict(okno="RUW", zone=["Ukraine", "Belarus", "Lithuania", "Latvia", "Estonia", "Moldova"], points=[("Москва", "r")], date="1922 → 1991", label="формула режет всю карту", word_="ВСЮ КАРТУ", zoom=0.06, zone_step=0.25, fill=70)),
    ("Собчак отвечает примером", "clip", dict(key="b", sec=2499.0, zoom=1.08, label=False)),
    ("Литва отменила договор", "map", dict(okno="BALT", zone="Lithuania", points=[("Вильнюс", "l")], ring="Вильнюс", date="1939", label="Литва: договор 1939 года отменён", zoom=0.12, icons=[("seal", "Вильнюс", 0.3, 90)])),
    ("Тогда пусть вернётся", "foto", dict(key=ph("vilnius_1991", 1), place="Вильнюс", date="1991", cx=0.5, cy=0.5, zoom=0.14, word_="1938")),
    ("к границам тридцать восьмого", "clip", dict(key="b", sec=2505.0, zoom=1.1, label=False, drift=(-0.03, 0.0))),
    # 41 · главный вопрос
    ("И тогда Макаров", "clip", dict(key="b", sec=2526.5, zoom=1.12, label=False, word_="ГЛАВНЫЙ ВОПРОС")),
    # 42 · ОРИГИНАЛ Макаров 00:42:09
    (Q[42] - 0.4, "zapis", dict(n=42, who="Олег Макаров", source="«Без ретуши», РТР · 8 января 1992 · 00:42:09", words="«…вы не боитесь вот этими заявлениями навредить?»", tc="00:42:09", bg_clip=("b", 2541.0))),
    # 43 · навредить как: козыри сторонникам ядерной Украины
    ("Навредить как", "clip", dict(key="b", sec=2541.0, zoom=1.08, label=False)),
    ("авторитетный российский политик", "clip", dict(key="b", sec=2543.0, zoom=1.12, label=False, word_="ДЕЛИТЬ ЗЕМЛИ")),
    ("И это даст козыри", "clip", dict(key="b", sec=2547.0, zoom=1.08, label=False, drift=(0.03, 0.0))),
    ("украинской ядерной державы", "map", dict(okno="UA", points=[("Первомайск", "r"), ("Киев", "l")], ring="Первомайск", date="1992", label="ядерное оружие на Украине · 1992", word_="ЯДЕРНАЯ ДЕРЖАВА?", zoom=0.1, icons=[("rocket", "Первомайск", 0.2, 100)])),
    # 44 · не Москвы — Киева
    ("Заметьте, кого", "clip", dict(key="b", sec=2555.0, zoom=1.1, label=False)),
    ("Не Москвы", "map", dict(okno="RUW", points=[("Москва", "r"), ("Киев", "l")], ring="Киев", date="январь 1992", label="опасается не Москвы — Киева", word_="КИЕВА", zoom=0.08, icons=[("kremlin", "Москва", 0.2, 80), ("parliament", "Киев", 0.5, 90)])),
    # 45 · Собчак отвечает сразу — о журналистах
    ("Собчак отвечает сразу", "clip", dict(key="b", sec=2557.0, zoom=1.1, label=False)),
    ("они слышат то", "clip", dict(key="b", sec=1082.0, zoom=1.08, label=False, word_="СЛЫШАТ, ЧТО ХОТЯТ")),
    # 46 · ОРИГИНАЛ 00:42:39
    (Q[46] - 0.4, "zapis", dict(n=46, who="Анатолий Собчак", source="«Без ретуши», РТР · 8 января 1992 · 00:42:39", words="«Ведь я отнюдь не призываю…»", tc="00:42:39", bg_clip=("b", 2565.0))),
    # 47 · ни к каким притязаниям — только переговоры; расшифровка рассыпалась
    ("Ни к каким", "clip", dict(key="b", sec=2565.0, zoom=1.08, label=False)),
    ("Только переговоры", "words", dict(text="ТОЛЬКО ПЕРЕГОВОРЫ", px=130, bg=("clip", dict(key="b", sec=2567.0, label=False)))),
    ("А дальше идёт место", "clip", dict(key="b", sec=2601.0, zoom=1.08, label=False, bw=True)),
    ("в расшифровке рассыпалось", "words", dict(text="…ПРЕДМ ТОМ ПЕРЕГ  ОВ  Р  ЩЖЫ", sub="машинная расшифровка · 00:43:05–00:43:35", px=84, line=False, bg=("clip", dict(key="b", sec=2605.0, label=False)))),
    ("Тридцать секунд", "clip", dict(key="b", sec=2603.0, zoom=1.1, label=False, bw=True, word_="30 СЕКУНД")),
    ("набор букв", "clip", dict(key="b", sec=2609.0, zoom=1.1, label=False, bw=True, shake=3)),
    # 48 · прогнали четыре раза; Беловежское соглашение
    ("Мы прогнали", "clip", dict(key="b", sec=2615.0, zoom=1.08, label=False, icons=[("reel", 1620, 300, 0.1, 100)], word_="×4")),
    ("И услышали вот что", "clip", dict(key="b", sec=2621.0, zoom=1.12, label=False)),
    ("Готовь он сам", "foto", dict(key=ph("belovezh_1991", 2), place="Вискули, Беловежская пуща · подписание", date="8 декабря 1991", cx=0.5, cy=0.4, zoom=0.14), "wipe"),
    ("он потребовал бы записать", "dok", dict(key=BEL, place="документы о Беловежских соглашениях", date="декабрь 1991 · сборник, скан", cx=0.5, cy=0.25, zoom=0.16, word_="ПОСЛЕДСТВИЯ?", bg=("b", 2627.0), icons=[("seal", 1640, 300, 0.2, 100)])),
    ("последствия отмены", "clip", dict(key="b", sec=2627.0, zoom=1.1, label=False)),
    # 49 · не записали; через 28 лет пожалеет другой
    ("Не записали", "stamps", dict(items=[("НЕ ЗАПИСАЛИ", "red")], px=120, bg=("clip", dict(key="b", sec=2633.0, label=False)))),
    ("Через двадцать восемь лет", "clip", dict(key="p22", sec=222.0, zoom=1.08, date="обращение · 21 февраля 2022 · kremlin.ru", word_="+28 ЛЕТ")),
    # 50 · спор окончен; ждать ответа недолго
    ("Спор окончен", "clip", dict(key="b", sec=1890.0, zoom=1.08, label=False, bw=True)),
    ("Макаров остался", "clip", dict(key="b", sec=2539.0, zoom=1.12, label=False)),
    ("Ждать ответа", "clip", dict(key="b", sec=1900.0, zoom=1.1, label=False, word_="НЕДОЛГО")),
]
frame = S4.build(SPEC)
if __name__ == "__main__":
    f4.run(frame, S4.sfx_auto(), "tense.mp3")
