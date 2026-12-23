#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К3 (5:10–6:58): ступень первая — просьба. Январь 1995, Симферополь, Мешков, доклад Заборского, обращение фракции «Россия», пять голосов (версия 3: каждая фраза — картинка; фамилия = фото, документ = скан, место = карта с иконками)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f5
f5.init("K3")
from f5 import cue, rel, O, pstart
import shot as S
from shot import ph
SRC = "источник в реестре"

t_srav = cue("Крымские депутаты") - cue("Дудаев в мае")
ZAB = ["…actions against Dudayev can be considered a first step", "on the way of strengthening Russian statehood", "and reunion of all Russian territories.",
       "It is time for Russia to put in order the situation", "in Sevastopol — the main Black Sea naval base,", "and in Crimea in general."]
S.AMBIENT = [ph("соб_simferopol", 3), ph("соб_krym_1990e", 3), ph("соб_flot_sevastopol", 9), ph("соб_kiev_1995", 1), ph("соб_simferopol", 4), ph("соб_krym_1990e", 4), ph("соб_flot_sevastopol", 11)]  # realloc.py: планов на подложке 9, подложек 7 — без повторов внутри куска и с другими кусками
SPEC = [
    (0.0, "act", dict(num="I", word_="ПРОСЬБА", date="январь 1995 года")),
    ("Войска в Чечне всего", "foto", dict(key=ph("соб_grozny_1995", 5), place="Чечня, январь 1995 · первый месяц войны", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("tank", 300, 300, 0.2, 100), ("calendar", 1620, 300, 0.5, 90)])),
    (("Симферополь", 4.0), "map", dict(okno="BLACK", ring="Симферополь", zone="Крым", points=[("Симферополь", "l")], date="ЯНВАРЬ 1995", label="Симферополь · Республика Крым", zoom=0.16, icons=[("parliament", "Симферополь", 0.3, 100)]), "wipe"),
    ("У Крыма тогда свой", "foto", dict(key=ph("соб_parlament_kryma", 1), place="Симферополь · парламент Крыма", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("flag", 1620, 300, 0.3, 100), ("book", 1620, 440, 0.7, 90)], word_="СВОЙ ПРЕЗИДЕНТ")),
    ("Юрий Мешков", "portrait", dict(key=ph("meshkov", 1), who="Юрий Мешков", what="президент Республики Крым · 1994–1995", year="1994", cy=0.2)),
    ("Мешков победил на выборах", "foto", dict(key=ph("meshkov", 2), place="Юрий Мешков · выборы президента Крыма, 1994", date=SRC, cx=0.5, cy=0.3, zoom=0.1, icons=[("ballot", 1620, 300, 0.3, 100)], word_="1994")),
    ("Но Москва его уже", "map", dict(okno="RUW", route=("Симферополь", "Москва"), points=[("Симферополь", "l"), "Москва"], date="ОСЕНЬ 1994", label="Москва его не поддержала", zoom=0.08, icons=[("kremlin", "Москва", 0.3, 90), ("fly", "envelope", "Симферополь", "Москва", 0.3, 1.6, 60)]), "wipe"),
    ("когда он схватился", "foto", dict(key=ph("соб_parlament_kryma", 2), place="парламент Крыма · осень 1994: Мешков против парламента", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("gavel", 1620, 300, 0.3, 100)], word_="КОНФЛИКТ")),
    (("Кремль", 20.0), "foto", dict(key=ph("соб_kremlin", 3), place="Москва · Кремль", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("kremlin", 1620, 300, 0.3, 110)], word_="НЕ ВМЕШАЛСЯ")),
    ("как пишет Малыгин", "paper", dict(head="«Крымский узел»", lines=["А. Малыгин", "осень 1994: Кремль вмешиваться не стал"], caption_=("по книге А. Малыгина «Крымский узел»", None), seed=29)),
    ("А в крымском парламенте", "foto", dict(key=ph("соб_parlament_kryma", 3), place="парламент Крыма · фракция «Россия»", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("flag", 1620, 300, 0.3, 100)], word_="ФРАКЦИЯ «РОССИЯ»")),
    (pstart(1), "counter", dict(value="1 ИСТОЧНИК", top="об этом эпизоде мы знаем из", px=220, seed=1)),
    ("Это доклад Виктора", "name", dict(name="Виктор Заборский", role="автор доклада · научный центр при Гарвардском университете, сентябрь 1995")),
    ("в середине января", "foto", dict(key=ph("соб_parlament_kryma", 2), place="парламент Крыма · середина января 1995", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("calendar", 1620, 300, 0.3, 100)], word_="ЯНВАРЬ 1995")),
    ("подготовила обращение", "wall", dict(cards=[("обращение", "к президенту России"), ("обращение", "к парламенту России")], step=0.8, seed=11)),
    ("Русского текста мы не нашли", "map", dict(okno="RUW", route=("Симферополь", "Москва"), points=[("Симферополь", "l"), "Москва"], date="ЯНВАРЬ 1995", label="русского текста не нашли — читаем в обратном переводе с английского", word_="ОБРАТНЫЙ ПЕРЕВОД", zoom=0.08, icons=[("fly", "envelope", "Симферополь", "Москва", 0.3, 1.6, 60)])),
    (rel(52.22 + f5.T0) - 0.2, "paper", dict(head="Zaborsky, September 1995", lines=ZAB, px=36, mark=3, caption_=("доклад В. Заборского, Гарвард, сентябрь 1995 · обратный перевод", None), seed=35)),
    ("России пора навести порядок", "map", dict(okno="BLACK", ring="Севастополь", zone="Крым", points=[("Севастополь", "l")], date="ЯНВАРЬ 1995", label="«навести порядок в Севастополе… и в Крыму в целом»", zoom=0.16, icons=[("ship", "Севастополь", 0.3, 90)]), "wipe"),
    ("главной базе Черноморского", "foto", dict(key=ph("соб_flot_sevastopol", 1), place="Севастополь · главная база Черноморского флота", date=SRC, cx=0.5, cy=0.5, zoom=0.12, icons=[("ship", 1620, 300, 0.3, 110)])),
    ("и в Крыму в целом", "map", dict(okno="BLACK", zone="Крым", date="ЯНВАРЬ 1995", label="и в Крыму в целом", word_="И В КРЫМУ В ЦЕЛОМ", zoom=0.1)),
    (pstart(3), "wall", dict(cards=[("Дудаев · май 1995", "закончат в Чечне — пойдут в Крым"), ("депутаты · январь 1995", "Чечня — первый шаг, дальше Крым")], step=max(1.0, t_srav), seed=3)),
    ("Одна мысль с двух", "foto", dict(key=ph("dudaev", 10), place="одна мысль с двух противоположных сторон", date=SRC, cx=0.5, cy=0.3, zoom=0.1, bw=True, word_="ОДНА МЫСЛЬ")),
    (pstart(4), "foto", dict(key=ph("соб_kremlin", 4), place="кто это пишет: не Генеральный штаб и не Кремль", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("kremlin", 300, 300, 0.2, 100), ("epaulet", 1620, 300, 0.5, 90)], word_="НЕ КРЕМЛЬ")),
    ("из Симферополя в Москву", "map", dict(okno="RUW", route=("Симферополь", "Москва"), points=[("Симферополь", "l"), "Москва"], date="ЯНВАРЬ 1995", label="просьба снизу: из Симферополя в Москву", zoom=0.08, icons=[("fly", "envelope", "Симферополь", "Москва", 0.3, 1.8, 64)]), "wipe"),
    ("И даже она не прошла", "counter", dict(value="5 ГОЛОСОВ", top="не хватило", bottom="по Заборскому", px=210, seed=4)),
    ("Запомните эти пять", "foto", dict(key=ph("соб_parlament_kryma", 5), place="парламент Крыма · не хватило пяти голосов", date=SRC, cx=0.5, cy=0.4, zoom=0.1, icons=[("ballot", 1620, 300, 0.3, 100)], word_="ЗАПОМНИТЕ: 5")),
    ("Знал ли Дудаев", "foto", dict(key=ph("dudaev", 11), place="знал ли Дудаев об этом тексте — неизвестно", date=SRC, cx=0.5, cy=0.3, zoom=0.1, word_="НЕИЗВЕСТНО")),
    ("Совпадение мысли", "wall", dict(cards=[("совпадение мысли", ""), ("один источник — ?", "ещё не значит")], step=0.9, seed=5)),
    (pstart(5), "ladder", dict(lit=1, new_doc=(0, "ЯНВАРЬ 1995"), t_new=0.5, title="ступень первая · просьба — бумага есть")),
    ("её остановили в самом", "map", dict(okno="BLACK", ring="Симферополь", zone="Крым", date="ЯНВАРЬ 1995", label="остановлена в самом Симферополе", word_="ОСТАНОВЛЕНА", zoom=0.14, icons=[("parliament", "Симферополь", 0.3, 100)]), "wipe"),
    ("А через два месяца", "flip", dict(values=["ЯНВАРЬ 1995", "ФЕВРАЛЬ 1995", "МАРТ 1995"], label="через два месяца", sub="слова Дудаева проверила сама жизнь", px=170, seed=6)),
]

frame = S.build(SPEC)
if __name__ == "__main__":
    f5.run(frame, S.sfx_auto(), "inception.mp3")
