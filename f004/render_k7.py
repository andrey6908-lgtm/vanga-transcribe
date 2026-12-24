#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004 «Собчак» — К7 (реплики 84–89): подчинённый мэра — Путин; Финляндия, май 1992 (архив Yle); свидетельств нет; «Я с ним долго работал»; откуда совпадение.
Метод F005: фамилия = портрет, место = карта с иконкой, хроника — основа; снимок ≤2 раз на фильм."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f4
f4.init("K7")
from f4 import cue, rel, pstart_n
import shot4 as S4
from shot4 import S, ph, dk
import shot

C = f4.C; W, H = f4.W, f4.H
S.AMBIENT = [ph("putin_1990s", 1), ph("putin_1990s", 2)]
shot.OKNA["SPB"] = shot.K.Okno(lon=(20.0, 38.0), lat=(55.5, 63.5))
shot.PT.update({"Санкт-Петербург": (30.32, 59.94), "Хельсинки": (24.94, 60.17)})

S4.MINIMAP = [dict(okno="SPB", ring="Хельсинки", label="Финляндия · май 1992"), dict(okno="SPB", ring="Санкт-Петербург", label="Санкт-Петербург · мэрия · 1992")]

SPEC = [
    # 84 · подчинённый мэра — председатель комитета по внешним связям
    ("В день того эфира", "clip", dict(key="fin", sec=11.0, zoom=1.1, drift=(0.02, 0.0))),
    ("у мэра Петербурга", "foto", dict(key=ph("putin_1990s", 4), place="Владимир Путин в мэрии Петербурга", date="1990-е", cx=0.5, cy=0.4, zoom=0.14, word_="ПОДЧИНЁННЫЙ")),
    ("Председатель комитета", "words", dict(text="КОМИТЕТ ПО ВНЕШНИМ СВЯЗЯМ", sub="мэрия Санкт-Петербурга · 1992", px=84, bg=("clip", dict(key="fin", sec=78.0, label=False)))),
    ("Владимир Путин", "portrait", dict(key=ph("putin_1990s", 3), who="Владимир Путин", what="председатель комитета по внешним связям мэрии Петербурга", year="1992", cy=0.3)),
    # 85 · через четыре месяца — Финляндия, плёнка Yle
    ("Через четыре месяца", "clip", dict(key="fin", sec=66.0, zoom=1.1), "wipe"),
    ("они вместе отдыхают", "map", dict(okno="SPB", points=[("Санкт-Петербург", "r"), ("Хельсинки", "l")], ring="Хельсинки", date="май 1992", label="из Петербурга — в Финляндию", zoom=0.1, step=0.3,
                                        icons=[("column", "ship", "Санкт-Петербург", "Хельсинки", 0.2, 1.6, 56)])),
    ("в Финляндии", "clip", dict(key="fin", sec=142.0, zoom=1.1, drift=(-0.02, 0.0))),
    ("Плёнку много лет", "clip", dict(key="fin", sec=2.0, zoom=1.08, word_="АРХИВ YLE")),
    ("финское телевидение", "clip", dict(key="fin", sec=133.0, zoom=1.12, label=False, icons=[("tv", 1620, 300, 0.2, 100)])),
    # 86 · стол, лодка, рыбалка, теннис
    ("Стол", "clip", dict(key="fin", sec=19.0, zoom=1.1, label=False)),
    ("Лодка", "clip", dict(key="fin", sec=161.0, zoom=1.1, label=False)),
    ("Рыбалка", "clip", dict(key="fin", sec=190.0, zoom=1.12, label=False)),
    ("Настольный теннис", "clip", dict(key="fin", sec=123.0, zoom=1.1, label=False)),
    ("Начальник и подчинённый", "words", dict(text="НАЧАЛЬНИК И ПОДЧИНЁННЫЙ", px=84, bg=("clip", dict(key="fin", sec=114.0, label=False)))),
    # 87 · говорили ли об Украине — свидетельств нет
    ("Говорили они об Украине", "clip", dict(key="fin", sec=228.0, zoom=1.1, shake=2)),
    ("о Крыме", "map", dict(okno="BLACK", zone="Крым", ring="Севастополь", points=[("Севастополь", "l")], date="1992", label="говорили ли о Крыме — неизвестно", word_="О КРЫМЕ?", zoom=0.12, icons=[("ship", "Севастополь", 0.3, 80)])),
    ("Свидетельств нет", "stamps", dict(items=[("СВИДЕТЕЛЬСТВ НЕТ", "red")], px=110, bg=("clip", dict(key="fin", sec=68.0, label=False)))),
    ("Ни записи", "strike", dict(items=[("ЗАПИСИ", 0.0, 0.5), ("ПИСЬМА", 0.5, 1.0), ("ВОСПОМИНАНИЯ", 1.0, 1.5)], title="ни одного свидетельства", bg=("clip", dict(key="fin", sec=199.0, label=False)))),
    ("ни воспоминания", "clip", dict(key="fin", sec=145.0, zoom=1.1, label=False)),
    # 88 · «Я с ним долго работал»
    ("Есть одна фраза", "clip", dict(key="p23", sec=22.0, zoom=1.32)),
    ("из того же выступления", "clip", dict(key="p23", sec=73.0, zoom=1.34, label=False)),
    ("Я с ним долго работал", "quote", dict(text="Я с ним долго работал", tc="13 июня 2023", who="Владимир Путин · встреча с военкорами · kremlin.ru", px=60, bg=("clip", dict(key="fin", sec=231.0, label=False)))),
    ("Больше ничего", "clip", dict(key="fin", sec=234.0, zoom=1.1, label=False, word_="БОЛЬШЕ НИЧЕГО")),
    # 89 · откуда совпадение
    ("Тогда откуда совпадение", "clip", dict(key="fin", sec=266.0, zoom=1.1)),
    ("которое вы сейчас увидите", "clip", dict(key="fin", sec=271.0, zoom=1.15, shake=3, label=False, word_="СОВПАДЕНИЕ")),
]
frame = S4.build(SPEC)
if __name__ == "__main__":
    f4.run(frame, S4.sfx_auto(), "mystery.mp3")
