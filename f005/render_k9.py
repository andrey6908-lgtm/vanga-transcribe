#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К9 (20:24,9–22:36,5): вся лестница; приказа не нашли — где искали и чего не сделали; каждый раз кто-то говорил «нет»; был ли Крым следующим;
кусок 5 (звук целиком, видео 4 с, затем фото); «не приостановила»; люди между словом и приказом; лестница гаснет."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K9")
from f5 import *
import core as C
import karta as K

T = dict(
    lest=pstart(0), prosba=cue("Просьба была"), ugroza=cue("Угроза была"), trebov=cue("Требование было"), prikaz=cue("А приказ?"),
    nenashli=pstart(1), niplana=cue("Ни приказа, ни плана"), gde=cue("Где искали"), gazety=cue("газеты и сводки"), zabor=cue("доклад Заборского"), kniga=cue("книга Лебедя"), intervyu=cue("открытые интервью"),
    chego=cue("Чего не сделали"), memuary=cue("мемуары целиком"), arhivy=cue("военные архивы"), negovorim=cue("мы не говорим"), govorim=cue("Мы говорим: не нашли"), zakryt=cue("Закрыть вопрос"), svidetel=cue("один свидетель"),
    zato=pstart(2), kazhdyi=cue("Каждый раз"), yanvar=cue("В январе"), mart=cue("В марте"), aprel=cue("В апреле"), oktyabr=cue("В октябре"), noyabr=cue("В ноябре"), dekabr=cue("В декабре"),
    byl=pstart(3), razgovor=cue("В разговорах"), prosbah=cue("В просьбах"), doprikaza=cue("До приказа"), znaete=cue("вы знаете"), drugie=cue("другие люди"), taframa=cue("А теперь та самая"),
    fraza=pstart(4), ocenka=cue("Это его оценка"), storona=cue("Он сторона"), vidno=cue("Но одно"), lyudi=cue("всегда стоят люди"), net=cue("говорили «нет»"),
)
O5 = next(o for o in O if o["clip"] == 5); T["o5"] = rel(O5["clip_start"]); T["o5d"] = O5["clip_dur"]
DOCS = [(0, "ЯНВАРЬ 1995 · СИМФЕРОПОЛЬ"), (1, "АПРЕЛЬ 1995 · МОСКВА · МИНИСТР"), (2, "ОКТЯБРЬ 1996 · ПИСЬМО И ПАЛАТА")]

def s_lest(t):
    img = bg_dark(); k = C.seg(t, 0.4, 1.4)
    layers = [ladder(t, k, docs=DOCS, lit=3)]
    layers.append(label(["ТЕПЕРЬ ВСЯ ЛЕСТНИЦА"], C.seg(t, T["lest"], T["lest"] + 0.5), SAFE_X, SAFE_Y + 70, px=40, kind="head", color=C.WHITE, track=0.1))
    layers.append(strike_lines([("ПРОСЬБА БЫЛА · январь 1995, Симферополь", T["prosba"], None), ("УГРОЗА БЫЛА · апрель 1995, министр, не о Крыме", T["ugroza"], None), ("ТРЕБОВАНИЕ БЫЛО · осень 1996, письмо и палата", T["trebov"], None)], t, SAFE_X, SAFE_Y + 140, px=26, step=44))
    kp = C.seg(t, T["prikaz"], T["prikaz"] + 0.6)
    if kp > 0:
        layers.append(label(["А ПРИКАЗ?"], kp, W - SAFE_X, SAFE_Y + 110, px=72, kind="head", color=C.RED, anchor="rs", track=0.08))
    return C.over(img, *layers).convert("RGB")

def s_nenashli(t):
    img = bg_dark()
    layers = [label(["ПРИКАЗА МЫ НЕ НАШЛИ"], C.seg(t, T["nenashli"], T["nenashli"] + 0.5), SAFE_X, SAFE_Y + 80, px=54, kind="head", color=C.WHITE, track=0.08)]
    layers.append(label(["ни приказа · ни плана · ни второго человека, который подтвердил бы слова Дудаева о войсках"], C.seg(t, T["niplana"], T["niplana"] + 0.5), SAFE_X, SAFE_Y + 130, px=26, kind="serif_i", track=0.0))
    if t < T["negovorim"] - 0.3:
        layers.append(label(["ГДЕ ИСКАЛИ"], C.seg(t, T["gde"], T["gde"] + 0.4), SAFE_X + 60, 300, px=28, track=0.3))
        layers.append(strike_lines([("ГАЗЕТЫ И СВОДКИ 1995–1997", T["gazety"], None), ("ДОКЛАД ЗАБОРСКОГО", T["zabor"], None), ("КНИГА ЛЕБЕДЯ «ЗА ДЕРЖАВУ ОБИДНО»", T["kniga"], None), ("ИНТЕРВЬЮ И СТАТЬИ 10 УЧАСТНИКОВ — ОТ ГРАЧЁВА ДО МАРЧУКА", T["intervyu"], None)], t, SAFE_X + 60, 360, px=30, step=54))
        layers.append(label(["ЧЕГО НЕ СДЕЛАЛИ"], C.seg(t, T["chego"], T["chego"] + 0.4), W / 2 + 100, 300, px=28, track=0.3))
        layers.append(strike_lines([("МЕМУАРЫ ЦЕЛИКОМ — НЕ ПРОЧИТАНЫ", T["memuary"] - 0.4, None), ("ВОЕННЫЕ АРХИВЫ — НЕДОСТУПНЫ", T["arhivy"], None)], t, W / 2 + 100, 360, px=30, step=54))
    else:
        layers.append(strike_lines([("«ПРИКАЗА НЕ БЫЛО»", T["negovorim"], T["negovorim"] + 0.8), ("«НЕ НАШЛИ»", T["govorim"] + 0.4, None)], t, SAFE_X + 60, 380, px=72, step=120))
        layers.append(label(["ЗАКРЫТЬ ВОПРОС МОЖЕТ:"], C.seg(t, T["zakryt"], T["zakryt"] + 0.4), SAFE_X + 60, 660, px=28, track=0.3))
        layers.append(strike_lines([("ОДНА БУМАГА ИЗ АРХИВА ГЕНЕРАЛЬНОГО ШТАБА", T["zakryt"] + 0.8, None), ("ОДИН СВИДЕТЕЛЬ, ВИДЕВШИЙ ПЛАН СВОИМИ ГЛАЗАМИ", T["svidetel"] - 0.2, None)], t, SAFE_X + 60, 740, px=34, step=70))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

NETS = [("ЯНВАРЬ", "крымский парламент — не набралось 5 голосов", "yanvar"), ("МАРТ", "Москва — не вмешалась", "mart"), ("АПРЕЛЬ", "Ельцин — если верить Киеву", "aprel"),
        ("ОКТЯБРЬ", "собственный МИД", "oktyabr"), ("НОЯБРЬ", "президент отклонил закон о флоте", "noyabr"), ("ДЕКАБРЬ", "Совет Федерации — слово «переговоры»", "dekabr")]
def s_zato(t):
    img = bg_dark(); k = C.seg(t, T["zato"], T["zato"] + 0.6)
    layers = [C.alpha(ladder(t, 1.0, docs=DOCS, lit=3, bx=980, base_y=940, sw=190, sh=100) or C.layer().resize((W, H)), 0.55 * k)]
    layers.append(label(["ЗАТО НАШЛИ ДРУГОЕ"], k, SAFE_X, SAFE_Y + 70, px=40, kind="head", color=C.WHITE, track=0.1))
    layers.append(label(["каждый раз, когда Крым поднимался на ступень, кто-то отвечал «нет»"], C.seg(t, T["kazhdyi"], T["kazhdyi"] + 0.5), SAFE_X, SAFE_Y + 120, px=28, kind="serif_i", track=0.0))
    lay = C.layer(); d = ImageDraw.Draw(lay)
    for i, (mon, who, key) in enumerate(NETS):
        kk = C.seg(t, T[key], T[key] + 0.45)
        if kk <= 0: continue
        y = (270 + i * 112) * SS; a = int(255 * C.smoother(kk)); dx = (1 - C.out_cubic(kk)) * 40 * SS
        C.tracked(d, (SAFE_X) * SS + dx, y, "НЕТ", C.font("head", 56 * SS), C.RED + (a,), 0.06)
        C.tracked(d, (SAFE_X + 150) * SS + dx, y - 26 * SS, mon, C.font("head_r", 26 * SS), C.GREY + (a,), 0.22)
        C.tracked(d, (SAFE_X + 150) * SS + dx, y + 12 * SS, who, C.font("serif", 30 * SS), C.WHITE + (a,), 0.0)
    layers.append(C.done(lay))
    return C.over(img, *layers).convert("RGB")

def s_byl(t):
    img = bg_dark()
    layers = [label(["БЫЛ ЛИ КРЫМ СЛЕДУЮЩИМ В ДЕВЯНОСТЫХ?"], C.seg(t, T["byl"], T["byl"] + 0.5), SAFE_X, SAFE_Y + 80, px=40, kind="head", color=C.WHITE, track=0.1)]
    layers.append(strike_lines([("В РАЗГОВОРАХ — БЫЛ", T["razgovor"], None), ("В ПРОСЬБАХ И ТРЕБОВАНИЯХ — БЫЛ", T["prosbah"], None), ("ДО ПРИКАЗА — НЕ ДОШЛО", T["doprikaza"], None)], t, SAFE_X + 60, 300, px=48, step=100))
    layers.append(label(["по всему, что нам удалось найти"], C.seg(t, T["doprikaza"] + 1.0, T["doprikaza"] + 1.5), SAFE_X + 60, 560, px=26, kind="serif_i", track=0.0))
    layers.append(label(["что случилось с Крымом через много лет — вы знаете", "но там уже другие люди и другие бумаги"], C.seg(t, T["znaete"] - 1.5, T["znaete"] - 1.0), SAFE_X + 60, 700, px=30, kind="serif", color=C.GREY, track=0.0, lead=1.4))
    kf = C.seg(t, T["taframa"], T["taframa"] + 0.5)
    layers.append(label(["А ТЕПЕРЬ — ТА САМАЯ ФРАЗА ДУДАЕВА"], kf, SAFE_X + 60, 880, px=36, kind="head_r", color=C.WHITE, track=0.16))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_fraza(t):
    """кусок 5: видео Дудаева первые 4 с, дальше под его голос — фото (его решение 23.12); слова строкой"""
    img = bg_dark(); a0 = T["o5"]; d5 = T["o5d"]; VID = 4.0
    t_grow = pstart(3) + (T["taframa"] - pstart(3)) + 1.2
    k = C.seg(t, t_grow, t_grow + 0.6)
    if t < a0: pic = still(5)
    elif t < a0 + VID: pic = vid(5).at(t - a0)
    else:
        ph = foto("dudaev_01.jpg"); pic = C.kb(ph, t - a0 - VID, 0.05, 0.5, 0.35, size=(FW, FH))
    pic = tape(pic, t, 0.6)
    dim = 0.0 if t < a0 + d5 else 0.4
    layers = [frame_window(pic, k, 1.0, None, dim)]
    if t < a0 + VID:
        layers.append(source_caption(C.seg(t, t_grow + 0.4, t_grow + 1.0)))
    else:
        layers.append(C.caption("Джохар Дудаев · митинг, начало 1990-х", "голос — та же запись „Взгляда“ · фото: автор неизвестен, общественное достояние", None, k=C.seg(t, a0 + VID, a0 + VID + 0.5), y=FY + FH + 42, x=FX))
    if t >= a0:
        layers.append(tc_tag("01:21:14", C.seg(t, a0, a0 + 0.4)))
        layers.append(typed("«Ичкерия поубавила немножко аппетиты, но не приостановила»", (t - a0) / (d5 * 0.9), FX + FW + 60, 420, W - SAFE_X - (FX + FW + 60)))
    if t >= T["fraza"]:
        RX = FX + FW + 60
        layers.append(strike_lines([("«НЕ ПРИОСТАНОВИЛА»", T["fraza"], None), ("ЭТО ОЦЕНКА, НЕ ДОКУМЕНТ", T["ocenka"], None), ("ОН СТОРОНА ТОЙ ВОЙНЫ", T["storona"], None)], t, RX, 620, px=30, step=56))
    return C.over(img, *layers).convert("RGB")

def s_final(t):
    img = bg_dark(); k = C.seg(t, T["vidno"], T["vidno"] + 0.8)
    layers = [ladder(t, k, docs=DOCS, lit=3)]
    kl = C.seg(t, T["lyudi"] - 1.6, T["lyudi"] - 1.0)
    layers.append(label(["МЕЖДУ СЛОВОМ ГЕНЕРАЛА И ПРИКАЗОМ"], kl, SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(label(["ВСЕГДА СТОЯТ ЛЮДИ"], C.seg(t, T["lyudi"], T["lyudi"] + 0.5), SAFE_X, SAFE_Y + 130, px=54, kind="head", color=C.WHITE, track=0.08))
    kn = C.seg(t, T["net"] - 0.6, T["net"])
    if kn > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * kn)
        for i in range(3):
            x0 = 180 + i * 300 + 150; y_top = 900 - (i + 1) * 150
            C.tracked(d, x0 * SS, (y_top - 200) * SS, "НЕТ", C.font("head", 60 * SS), C.RED + (a,), 0.06, "ms")
        layers.append(C.done(lay))
        layers.append(label(["В ДЕВЯНОСТЫХ ЭТИ ЛЮДИ ГОВОРИЛИ «НЕТ»"], kn, SAFE_X, SAFE_Y + 190, px=30, track=0.22))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < 0.4: img = Image.new("RGB", (W, H), (6, 6, 7))
    elif t < T["nenashli"]: img = s_lest(t)
    elif t < T["zato"]: img = s_nenashli(t)
    elif t < T["byl"]: img = s_zato(t)
    elif t < T["taframa"] + 1.2: img = s_byl(t)
    elif t < T["vidno"]: img = s_fraza(t)
    else: img = s_final(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 1.6, DUR - 0.2))

SFX = [("whoosh.mp3", 0.4, 0.3), ("tick.mp3", T["prosba"], 0.25), ("tick.mp3", T["ugroza"], 0.25), ("tick.mp3", T["trebov"], 0.25), ("thud.mp3", T["prikaz"], 0.35),
       ("swoosh.mp3", T["nenashli"], 0.3), ("tick.mp3", T["gazety"], 0.2), ("tick.mp3", T["zabor"], 0.2), ("tick.mp3", T["kniga"], 0.2), ("tick.mp3", T["intervyu"], 0.2),
       ("tick.mp3", T["memuary"] - 0.4, 0.2), ("tick.mp3", T["arhivy"], 0.2), ("tick.mp3", T["negovorim"] + 0.8, 0.3), ("thud.mp3", T["govorim"] + 0.4, 0.3), ("swoosh.mp3", T["zato"], 0.3)] + \
      [("thud.mp3", T[k], 0.25) for k in ("yanvar", "mart", "aprel", "oktyabr", "noyabr", "dekabr")] + \
      [("swoosh.mp3", T["byl"], 0.3), ("tick.mp3", T["razgovor"], 0.25), ("tick.mp3", T["prosbah"], 0.25), ("thud.mp3", T["doprikaza"], 0.3), ("click.mp3", T["o5"], 0.3),
       ("click.mp3", T["o5"] + 4.0, 0.25), ("swoosh.mp3", T["vidno"], 0.3), ("thud.mp3", T["lyudi"], 0.3), ("thud.mp3", T["net"], 0.35)]

if __name__ == "__main__":
    run(frame, SFX, "calm.mp3")
