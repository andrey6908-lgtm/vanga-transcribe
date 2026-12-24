#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010 «Сталин» — К4: письмо Кагановичу 11 августа 1932, Балицкий, голод 1933 (спокойно, музыка убрана, одна цифра), 1 декабря 1991."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f10 as f5
f5.init("K4")
from f10 import cue, rel, O
import shot as S
from shot import ph
import karta as K

EUR = K.Okno((16.0, 71.6), (40.0, 60.0))
FOTO = "фото: Яндекс.Картинки, источник в реестре"
WIEN = "фото Александра Винербергера, Харьков, 1933 · garethjones.org"
S.PT["Варшава"] = (21.01, 52.23); S.PT["Сочи"] = (39.72, 43.59)
S.AMBIENT = [ph("ukraine_cities_1920s_b_ukraine_cities_1920s_b_01.jpg"), ph("ukraine_cities_1920s_b_ukraine_cities_1920s_b_02.jpg"), ph("ukraine_cities_1920s_b_ukraine_cities_1920s_b_03.jpg"), ph("ukraine_cities_1920s_b_ukraine_cities_1920s_b_04.jpg"),
             ph("ukraine_cities_1920s_ukraine_cities_1920s_10.jpg"), ph("ukraine_cities_1920s_ukraine_cities_1920s_11.jpg"), ph("ukraine_cities_1920s_ukraine_cities_1920s_14.jpg"), ph("ukraine_cities_1920s_ukraine_cities_1920s_15.jpg"),
             ph("dacha_interior_dacha_interior_03.jpg"), ph("dacha_interior_dacha_interior_04.jpg"), ph("gori_muzey_a.jpg"), ph("gori_muzey_b.jpg")]
def dt(a, b): return max(0.0, cue(a) - cue(b))
SPEC = [
    (0.0, "title", dict(name="11 АВГУСТА 1932", sub="секретно · письмо Кагановичу", px=160)),
    ("Сталин в отпуске на юге", "map", dict(okno="BLACK", points=[("Сочи", "r"), ("Москва", "r")], ring="Сочи", date="АВГУСТ 1932", label="Сталин в отпуске на юге", zoom=0.08)),
    ("Он пишет Лазарю Кагановичу", "portrait", dict(key=ph("kaganovich_a.jpg"), who="Лазарь Каганович", what="секретарь ЦК · остался в Москве вместо Сталина", year="1932", cy=0.2)),
    ("От руки, восемь листов", "paper", dict(head="ПИСЬМО · ОТ РУКИ · ВОСЕМЬ ЛИСТОВ", lines=["11 августа 1932 · Кагановичу", "РГАСПИ, ф. 81, оп. 3, д. 99, л. 144–151", "опубликовано: «Сталин и Каганович. Переписка», 2001"], seed=71, px=40, caption_=("скана автографа в открытом доступе нет · лист условный", None)), "wipe"),
    ("прочесть его должен один человек", "words", dict(text="ОДИН ЧИТАТЕЛЬ", sub="письмо не для чужих глаз", px=130, bg=("foto", dict(key=ph("kaganovich_r4_kaganovich_r4_01.jpg"), place="Каганович", date=FOTO, cx=0.5, cy=0.3, zoom=0.06, bw=True)))),
    ("«Самое главное сейчас Украина", "quote", dict(text="Самое главное сейчас Украина. Дела на Украине из рук вон плохи.", tc="11 АВГУСТА 1932", who="письмо Кагановичу · «Сталин и Каганович. Переписка», 2001, с. 273", px=52, bg=("map", dict(okno="UA", hot="Ukraine", points=[("Харьков", "r")], date="1932", label="столица УССР — Харьков", zoom=0.04)))),
    ("На Украине срывается сдача хлеба", "map", dict(okno="UA", hot="Ukraine", zone="Ukraine", points=[("Харьков", "r"), ("Киев", "l"), ("Одесса", "b")], date="ЛЕТО 1932", label="срывается сдача хлеба", word_="ХЛЕБ", zoom=0.08), "wipe"),
    ("её первого секретаря Косиора", "portrait", dict(key=ph("kosior_a.jpg"), who="Станислав Косиор", what="первый секретарь ЦК КП(б) Украины", year="1932", cy=0.2)),
    ("польский маршал Пилсудский не дремлет", "map", dict(okno=EUR, hot="Poland", points=[("Варшава", "l"), ("Киев", "r")], date="1932", label="«Пилсудский не дремлет»", zoom=0.08, lift=70)),
    ("немало «гнилых элементов»", "stamps", dict(items=[("«ГНИЛЫЕ ЭЛЕМЕНТЫ»", "grey")], px=100, bg=("foto", dict(key=ph("kosior3_kosior3_01.jpg"), place="Косиор", date=FOTO, cx=0.5, cy=0.3, zoom=0.06, bw=True)))),
    ("И потом фраза, ради которой", "words", dict(text="ФРАЗА", sub="ради которой мы открыли это письмо", px=180), "wipe"),
    ("«Если не возьмёмся теперь же", "paper", dict(head="ПИСЬМО КАГАНОВИЧУ · 11 АВГУСТА 1932", lines=["Если не возьмёмся теперь же", "за выправление положения на Украине,", "Украину можем потерять."], mark=2, seed=72, px=48, caption_=("текст по изданию 2001 года · лист условный", None))),
    ("В конце письма он возвращается", "quote", dict(text="Повторяю — мы можем потерять Украину.", tc="ТАМ ЖЕ, В КОНЦЕ ПИСЬМА", who="письмо Кагановичу · 11 августа 1932", px=56, bg=("foto", dict(key=ph("stalin2_1933_stalin2_1933_03.jpg"), place="Сталин, 1933", date=FOTO, cx=0.5, cy=0.3, zoom=0.05)))),
    ("Это письмо пролежало в архиве", "flip", dict(values=["1932", "1950", "1970", "1990", "2001"], label="письмо напечатано", px=240, sub="«Сталин и Каганович. Переписка», 2001"), "wipe"),
    ("Что он предлагает? Сменить людей", "strike", dict(items=[("СМЕНИТЬ ЛЮДЕЙ", 0.0, None), ("ПОСЛАТЬ БАЛИЦКОГО", dt("Послать на Украину чекиста", "Что он предлагает"), None), ("«НАСТОЯЩАЯ КРЕПОСТЬ»", dt("И превратить республику", "Что он предлагает"), None)], title="что он предлагает", px=60, y0=330,
                                           bg=("foto", dict(key=ph("stalin2_1930_r4_stalin2_1930_r4_01.jpg"), place="Сталин, 1930", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Послать на Украину чекиста Балицкого", "name", dict(name="Всеволод Балицкий", role="чекист · с ноября 1932 — особоуполномоченный ОГПУ на Украине · подтверждённого снимка нет", seed=113)),
    ("в «настоящую крепость»", "map", dict(okno="UA", hot="Ukraine", zone="Ukraine", date="1932", label="«превратить в настоящую крепость»", word_="КРЕПОСТЬ", zoom=0.1), "wipe"),
    ("Дальше уже не прогноз", "words", dict(text="НЕ ПРОГНОЗ", sub="а то, что было", px=150)),
    ("В ноябре Балицкий едет на Украину", "map", dict(okno=EUR, hot="Ukraine", points=[("Москва", "r"), ("Харьков", "r")], route=("Москва", "Харьков"), date="НОЯБРЬ 1932", label="Балицкий едет на Украину с особыми полномочиями", zoom=0.08, lift=70)),
    ("Хлеб у деревни забирают подчистую", "foto", dict(key=ph("golod_wienerberger_1933_golod_wienerberger_1933_02.jpg"), place="Харьков, 1933", date=WIEN, cx=0.5, cy=0.4, zoom=0.06, bw=True, light=False)),
    ("Зимой и весной тридцать третьего", "foto", dict(key=ph("golod_wienerberger_1933_golod_wienerberger_1933_03.jpg"), place="Харьков, 1933", date=WIEN, cx=0.5, cy=0.4, zoom=0.06, bw=True, light=False)),
    ("Демографы Украины и Гарварда", "counter", dict(value="3,9 МЛН", top="избыточных смертей · 1932–1934", bottom="Институт демографии имени Птухи и Гарвардский университет", px=220, bg=("foto", dict(key=ph("golod_wienerberger_1933_golod_wienerberger_1933_06.jpg"), place="Харьков, 1933", date=WIEN, cx=0.5, cy=0.4, zoom=0.04, bw=True, light=False)))),
    ("Приказа о голоде в письме нет", "paper", dict(head="В ПИСЬМЕ", lines=["приказа о голоде — нет", "такой строки там не найти", "есть: «как не потерять республику»"], mark=2, seed=73, px=46)),
    ("Но оно показывает, о чём он думал", "foto", dict(key=ph("golod_wienerberger_1933_golod_wienerberger_1933_08.jpg"), place="Харьков, 1933", date=WIEN, cx=0.5, cy=0.4, zoom=0.06, bw=True, light=False, word_="КАК НЕ ПОТЕРЯТЬ")),
    ("Людей из письма ждала одна судьба", "strike", dict(items=[("БАЛИЦКИЙ — РАССТРЕЛЯН В 1937", dt("Балицкого, которого он послал", "Людей из письма"), None)], title="одна судьба", px=60, y0=360,
                                            bg=("foto", dict(key=ph("kosior2_kosior2_02.jpg"), place="Косиор", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True))), "wipe"),
    ("Косиора, которого он ругал", "flip", dict(values=["1932", "1937", "1939"], label="Балицкий — 1937 · Косиор — 1939", px=240, sub="расстреляны")),
    ("А Украину всё-таки потеряли", "foto", dict(key=ph("kiev_1991_ref_kiev_1991_ref_05.jpg"), place="Киев, 1 декабря 1991 · референдум о независимости", date=FOTO, cx=0.5, cy=0.4, zoom=0.1)),
    ("Первого декабря девяносто первого года", "counter", dict(value="90 %", top="за независимость · референдум 1 декабря 1991", px=240)),
    ("Без Пилсудского и без Польши", "map", dict(okno=EUR, hot="Ukraine", points=[("Варшава", "l"), ("Киев", "r")], strike=("Варшава",), date="ДЕКАБРЬ 1991", label="без Пилсудского и без Польши", zoom=0.08, lift=70), "wipe"),
    ("Опасность он назвал", "stamps", dict(items=[("ОПАСНОСТЬ — НАЗВАЛ", "grey"), ("ПРИЧИНУ — НЕ УГАДАЛ", "red")], px=84, bg=("foto", dict(key=ph("kiev_1991_ref_kiev_1991_ref_06.jpg"), place="Киев, 1991", date=FOTO, cx=0.5, cy=0.4, zoom=0.05)))),
    ("Всё, что вы слышали до сих пор, подлинное", "paper", dict(head="ПОДЛИННОЕ", lines=["речь · 4 февраля 1931", "резолюция · 17 июня 1941", "письмо Ленину · 22 сентября 1922", "письмо Кагановичу · 11 августа 1932"], seed=74, px=44)),
    ("А теперь та фраза, которую знают все", "words", dict(text="ТА САМАЯ ФРАЗА", sub="которую знают все", px=120, bg=("foto", dict(key=ph("kollontai_c.jpg"), place="Александра Коллонтай", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True))), "wipe"),
]
frame = S.build(SPEC)
if __name__ == "__main__":
    f5.run(frame, S.sfx_auto(), "calm.mp3", quiet=[(cue("Хлеб у деревни забирают"), cue("Людей из письма ждала"))])
