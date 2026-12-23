#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К5 (9:25,6–12:58,9): Ступень вторая. Угроза. Апрель 1995: Ельцин 15 апреля, Козырев 18 апреля, карта «русские за границей», Лукин и Карасин,
Марчук в Кремле, две Москвы за три дня, лестница; поворот «Чечня вела к Крыму или закрыла дорогу»: четыре взгляда, Дудаев, факт и замысел."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K5")
from f5 import *
import core as C
import karta as K

T = dict(
    aprel=pstart(0), dogovor=cue("откладывает большой договор"), interesy=cue("значительные интересы"), podpis=cue("И подписывать документы"), krymchan=cue("интересов крымчан"),
    tridnya=pstart(1), kozyrev=cue("Андрей Козырев"), privodyat=cue("приводят его слова"),
    q=pstart(2), zashita=pstart(3), zagolovok=cue("Заголовок «Известий»"), gazeta=cue("Газета тут же"), nenazyval=cue("Крыма не называл"), pribalt=cue("в Прибалтике"), lebed=cue("Александр Лебедь"),
    odernuli=pstart(4), lukin=cue("Владимир Лукин"), otmezh=cue("отмежевался"), karasin=cue("Григорий Карасин"), baltii=cue("странам Балтии"), ugroza=cue("при прямой угрозе"), spore=cue("в споре"),
    kreml=pstart(5), marchuk=cue("Евгения Марчука"), soslov=cue("со слов украинской"), interfax=cue("Интерфакс-Украина"), neotem=cue("неотъемлемая часть"), zaveril=cue("президент России заверил"),
    flot=cue("переговоры о флоте"), omri=cue("OMRI"),
    dve=pstart(6), odna=cue("Одна говорит"), drugaya=cue("Другая обещает"), stupen=cue("На второй ступени"), neokryme=cue("Но не о Крыме"), pogasil=cue("погасил сам президент"),
    povorot=pstart(7), vopros=cue("Чечня вела к Крыму"),
    vzglyady=pstart(8), frakciya=cue("Крымская фракция"), izv=cue("«Известия» в марте"), stank=cue("Сергей Станкевич"), razvyazala=cue("развязала руки"), kogda=cue("Когда именно"),
    zabor=pstart(9), sderzh=cue("Москва сдерживалась"), mnenie=cue("Это его мнение"), tank=cue("танковую атаку"), ogovorka=cue("И оговорка"),
    dudaev=pstart(10), afgan=cue("Сначала Афганистан"), chechnya=cue("Теперь Чечня"), vkonce=cue("услышите в конце"),
    fakt=pstart(11), neposhla=cue("в Крым не пошла"), zamysel=cue("Спорят о замысле"), dokument=cue("доказывает только документ"), net=cue("Его пока нет"), idem=cue("Идём в девяносто"),
)
OK_W = okno((18.0, 52.0), (40.5, 61.0))
OK_GK = okno((29.0, 51.0), (40.0, 50.0))

def s_title(t):
    img = bg_dark()
    k = C.seg(t, 0.0, 0.6) * (1 - C.seg(t, T["aprel"] + 0.4, T["aprel"] + 1.0))
    return C.over(img, act_card(t, k, "2", "Угроза", "ступень вторая · апрель 1995 года")).convert("RGB")

def photo_side(name, t, k, cap1, cap2, t0, cx=0.5, cy=0.3):
    """фото в правой половине кадра с честной подписью"""
    ph = foto(name); w, h = 860, 980; x0 = W - SAFE_X - w; y0 = (H - h) // 2
    lay = C.layer(); im = C.kb(ph, t - t0, 0.04, cx, cy, size=(w, h)).convert("RGBA")
    lay.alpha_composite(C.alpha(im, C.smoother(k)), (x0, y0)) if False else None
    big = C.layer(); big.paste(C.alpha(im.resize((w * SS, h * SS)), C.smoother(k)), (x0 * SS, y0 * SS))
    d = ImageDraw.Draw(big); d.rectangle([x0 * SS, y0 * SS, (x0 + w) * SS, (y0 + h) * SS], outline=C.GREY2 + (int(255 * k),), width=2 * SS)
    return [C.done(big), C.caption(cap1, cap2, None, k=C.seg(t, t0 + 0.4, t0 + 1.0), y=H - 60, x=x0)]

def s_aprel(t):
    img = bg_dark(); k = C.seg(t, T["aprel"] + 0.4, T["aprel"] + 1.0)
    layers = photo_side("yeltsin_01.jpg", t, k, "Борис Ельцин, президент России", "фото 1996 года, ИТАР-ТАСС, CC BY 4.0", T["aprel"] + 0.4, cx=0.5, cy=0.25)
    layers.append(K.date_tag("15 АПРЕЛЯ 1995", k, x=SAFE_X + 560, y=SAFE_Y + 110))
    layers.append(strike_lines([("БОЛЬШОЙ ДОГОВОР С УКРАИНОЙ — ОТЛОЖЕН", T["dogovor"], None), ("«У РОССИИ В КРЫМУ", T["interesy"] - 0.6, None), ("ЗНАЧИТЕЛЬНЫЕ ИНТЕРЕСЫ»", T["interesy"], None)], t, SAFE_X, 420, px=40, step=70))
    layers.append(label(["по сообщениям прессы"], C.seg(t, T["interesy"] + 0.6, T["interesy"] + 1.1), SAFE_X, 640, px=26, kind="serif_i", track=0.0))
    layers.append(label(["подписывать — только когда отношения Киева", "и Симферополя не задевают интересов крымчан"], C.seg(t, T["podpis"], T["podpis"] + 0.6), SAFE_X, 760, px=28, kind="serif", color=C.GREY, track=0.0, lead=1.3))
    layers.append(mini_ladder(t, 1.0, 2, x=SAFE_X, y=H - SAFE_Y - 40))
    return C.over(img, *layers).convert("RGB")

def s_kozyrev(t):
    img = bg_dark(); k = C.seg(t, T["kozyrev"] - 0.4, T["kozyrev"] + 0.2)
    layers = photo_side("kozyrev_01.jpg", t, k, "Андрей Козырев, министр иностранных дел России", "фото 1992 года, European Communities, CC BY 4.0", T["kozyrev"] - 0.4, cx=0.55, cy=0.3)
    kt = C.seg(t, T["tridnya"], T["tridnya"] + 0.8)
    layers.append(label(["+3 ДНЯ"], kt, SAFE_X, SAFE_Y + 130, px=72, kind="head", color=C.RED, track=0.04))
    layers.append(K.date_tag("18 АПРЕЛЯ 1995", C.seg(t, T["tridnya"] + 0.5, T["tridnya"] + 1.0), x=SAFE_X + 560, y=SAFE_Y + 230))
    if t >= T["q"] - 0.3:
        layers.append(quote_card(t, C.seg(t, T["q"] - 0.3, T["q"] + 0.5), "«Москва может использовать все средства, вплоть до применения вооружённой силы»", "«ИЗВЕСТИЯ», 20 АПРЕЛЯ 1995", who="", x=SAFE_X, y=460, maxw=820, px=44))
    else:
        layers.append(label(["«ИЗВЕСТИЯ» ПРИВОДЯТ ЕГО СЛОВА"], C.seg(t, T["privodyat"], T["privodyat"] + 0.5), SAFE_X, 520, px=30, track=0.24))
    layers.append(mini_ladder(t, 1.0, 2, x=SAFE_X, y=H - SAFE_Y - 40))
    return C.over(img, *layers).convert("RGB")

def s_zashita(t):
    img = map_base(OK_W); k = C.seg(t, T["zashita"], T["zashita"] + 0.6); img = C.fade(img, k)
    layers = [K.date_tag("АПРЕЛЬ 1995", k, sub="карта условная")]
    layers.append(label(["О ЗАЩИТЕ РУССКИХ В БЫВШИХ СОВЕТСКИХ РЕСПУБЛИКАХ"], k, SAFE_X, SAFE_Y + 70, px=30, kind="head_r", color=C.WHITE, track=0.2))
    kz = C.seg(t, T["zagolovok"], T["zagolovok"] + 0.6)
    layers.append(label(["«КОЗЫРЕВ СТАНОВИТСЯ „СИЛОВЫМ“ МИНИСТРОМ?»", "— заголовок «Известий»"], kz, SAFE_X, SAFE_Y + 130, px=28, color=C.GREY, track=0.2, lead=1.4))
    kg = C.seg(t, T["gazeta"] + 1.0, T["gazeta"] + 1.6)
    if kg > 0:
        layers.append(K.zone_layer(K.CRIMEA, kg, OK_W, fill_a=70))
        layers.append(label(["УКРАИНА С КРЫМОМ?"], kg, OK_W.xy(34.1, 45.0)[0], OK_W.xy(34.1, 45.0)[1] + 70, px=30, kind="head_r", color=C.WHITE, anchor="ms", track=0.18))
    kn = C.seg(t, T["nenazyval"], T["nenazyval"] + 0.5)
    layers.append(label(["КОЗЫРЕВ КРЫМА НЕ НАЗЫВАЛ"], kn, OK_W.xy(34.1, 45.0)[0], OK_W.xy(34.1, 45.0)[1] + 110, px=26, color=C.GREY, anchor="ms", track=0.2))
    kp = C.seg(t, T["pribalt"], T["pribalt"] + 0.8)
    if kp > 0:
        for nm in ("Estonia", "Latvia", "Lithuania"): layers.append(K.zone_layer(country_ring(nm), kp, OK_W, fill_a=55, outline=True))
        layers.append(label(["ПРИБАЛТИКА — ВСТРЕВОЖИЛАСЬ ПЕРВОЙ"], kp, OK_W.xy(27.0, 57.0)[0] + 170, OK_W.xy(27.0, 57.0)[1] + 70, px=28, kind="head_r", color=C.WHITE, track=0.18))
    kl = C.seg(t, T["lebed"] - 0.3, T["lebed"] + 0.3)
    if kl > 0:
        layers.append(name_card(t, kl, "Александр Лебедь", "генерал · одобрил заявление · «с ним мы ещё встретимся»", x=W / 2 + 140, y=SAFE_Y + 300, px=54))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_odernuli(t):
    img = bg_dark()
    layers = [label(["А В САМОЙ МОСКВЕ МИНИСТРА ОДЁРНУЛИ"], C.seg(t, T["odernuli"], T["odernuli"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    layers.append(name_card(t, C.seg(t, T["lukin"] - 0.3, T["lukin"] + 0.3), "Владимир Лукин", "председатель комитета Госдумы по международным делам", y=280, px=54))
    layers.append(label(["ОТМЕЖЕВАЛСЯ"], C.seg(t, T["otmezh"], T["otmezh"] + 0.5), SAFE_X + 60, 400, px=44, kind="head", color=C.WHITE, track=0.1))
    layers.append(name_card(t, C.seg(t, T["karasin"] - 0.3, T["karasin"] + 0.3), "Григорий Карасин", "департамент информации и печати МИД России", y=540, px=54))
    layers.append(strike_lines([("СТРАНАМ БАЛТИИ БЕСПОКОИТЬСЯ НЕ О ЧЕМ", T["baltii"], None), ("СИЛА — ТОЛЬКО ПРИ ПРЯМОЙ УГРОЗЕ ЖИЗНИ ЛЮДЕЙ", T["ugroza"] - 0.8, None), ("СКАЗАНО В СПОРЕ, НЕ ПО ЗАГОТОВЛЕННОЙ БУМАГЕ", T["spore"] - 0.6, None)], t, SAFE_X + 60, 660, px=34, step=62))
    layers.append(label(["тоже по «Известиям»"], C.seg(t, T["spore"] + 1.4, T["spore"] + 1.9), SAFE_X + 60, 880, px=26, kind="serif_i", track=0.0))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_kreml(t):
    img = bg_dark()
    layers = [K.date_tag("18 АПРЕЛЯ 1995", C.seg(t, T["kreml"], T["kreml"] + 0.6), sub="тот же день · Кремль")]
    layers.append(name_card(t, C.seg(t, T["marchuk"] - 0.3, T["marchuk"] + 0.3), "Евгений Марчук", "исполняющий обязанности премьера Украины · принят в Кремле", y=280, px=54))
    layers.append(label(["ЧТО СКАЗАЛ ЕЛЬЦИН — ЗНАЕМ ТОЛЬКО СО СЛОВ УКРАИНСКОЙ СТОРОНЫ"], C.seg(t, T["soslov"], T["soslov"] + 0.5), SAFE_X + 60, 400, px=28, color=C.GREY, track=0.2))
    if t < T["flot"] - 0.4:
        layers.append(quote_card(t, C.seg(t, T["interfax"], T["interfax"] + 0.6), "Ельцин подтвердил, что Крым — неотъемлемая часть Украины", "«ИНТЕРФАКС-УКРАИНА»", who="", y=500, maxw=1200, px=40))
        layers.append(quote_card(t, C.seg(t, T["zaveril"] - 1.0, T["zaveril"] - 0.4), "президент России заверил, что Крым никогда не станет причиной конфликта", "МАРЧУК — ЖУРНАЛИСТАМ ПОСЛЕ ВСТРЕЧИ", who="", y=740, maxw=1200, px=40))
    else:
        layers.append(strike_lines([("ПЕРЕГОВОРЫ О ФЛОТЕ — КОНЧИЛИСЬ НИЧЕМ", T["flot"] - 0.4, None), ("ЕЛЬЦИН УПРЕКНУЛ ДЕЛЕГАЦИЮ В НЕУСТУПЧИВОСТИ", T["omri"] - 1.0, None)], t, SAFE_X + 60, 560, px=38, step=80))
        layers.append(label(["по сводке новостей института OMRI"], C.seg(t, T["omri"], T["omri"] + 0.5), SAFE_X + 60, 700, px=26, kind="serif_i", track=0.0))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_dve(t):
    img = bg_dark(); layers = []
    if t < T["stupen"] - 0.3:
        layers.append(label(["ДВЕ МОСКВЫ ЗА ТРИ ДНЯ"], C.seg(t, T["dve"], T["dve"] + 0.5), W / 2, SAFE_Y + 100, px=48, kind="head", color=C.WHITE, anchor="ms", track=0.12))
        lay = C.layer(); d = ImageDraw.Draw(lay)
        cols = [(C.seg(t, T["odna"], T["odna"] + 0.6), "ОДНА", [("15 АПРЕЛЯ", "Ельцин: «значительные интересы в Крыму»"), ("18 АПРЕЛЯ", "Козырев: «вплоть до вооружённой силы»")]),
                (C.seg(t, T["drugaya"], T["drugaya"] + 0.6), "ДРУГАЯ", [("18 АПРЕЛЯ", "Ельцин — Марчуку: «Крым — часть Украины»"), ("", "«конфликта не будет» · со слов Киева")])]
        for i, (k, head, rows) in enumerate(cols):
            if k <= 0: continue
            x = SAFE_X + 80 + i * 900; a = int(255 * C.smoother(k))
            C.tracked(d, x * SS, 300 * SS, head, C.font("head", 60 * SS), C.WHITE + (a,), 0.1)
            d.rectangle([x * SS, 318 * SS, (x + 120) * SS, 322 * SS], fill=C.RED + (a,))
            for j, (dt, tx) in enumerate(rows):
                C.tracked(d, x * SS, (420 + j * 150) * SS, dt, C.font("head_r", 30 * SS), C.GREY + (a,), 0.2)
                for q, ln in enumerate(C.wrap(tx, "serif", 34, 760)): C.tracked(d, x * SS, (420 + j * 150 + 50 + q * 44) * SS, ln, C.font("serif", 34 * SS), C.WHITE + (a,), 0.0)
        layers.append(C.done(lay))
        layers.append(mini_ladder(t, 1.0, 2))
    else:
        k = C.seg(t, T["stupen"] - 0.3, T["stupen"] + 0.5)
        layers.append(ladder(t, k, docs=[(0, "ЯНВАРЬ 1995 · СИМФЕРОПОЛЬ")], lit=2, new_doc=(1, "АПРЕЛЬ 1995 · МОСКВА · МИНИСТР"), t_new=T["stupen"] + 0.4))
        layers.append(label(["УГРОЗА ПРОЗВУЧАЛА. ВСЛУХ, ОТ МИНИСТРА."], k, SAFE_X, SAFE_Y + 70, px=36, kind="head_r", color=C.WHITE, track=0.2))
        layers.append(label(["НО НЕ О КРЫМЕ"], C.seg(t, T["neokryme"], T["neokryme"] + 0.5), SAFE_X, SAFE_Y + 130, px=40, kind="head", color=C.WHITE, track=0.12))
        layers.append(label(["в тот же день её погасил сам президент — если верить Киеву"], C.seg(t, T["pogasil"] - 1.4, T["pogasil"] - 0.9), SAFE_X, SAFE_Y + 180, px=28, kind="serif_i", track=0.0))
    return C.over(img, *layers).convert("RGB")

def s_povorot(t):
    img = map_base(OK_GK); k = C.seg(t, T["povorot"] - 1.5, T["povorot"] - 0.9); img = C.fade(img, k)
    layers = [K.date_tag("1995", k, sub="карта условная")]
    kq = C.seg(t, T["vopros"], T["vopros"] + 1.2)
    layers.append(map_points(t, OK_GK, [("Грозный", 45.7, 43.3, T["povorot"] - 0.9, "r"), ("Крым", 34.1, 45.0, T["povorot"] - 0.9, "t")], px=32))
    if kq > 0:
        layers.append(K.line_layer([(45.7, 43.3), (42.0, 44.6), (38.0, 45.4), (34.6, 45.1)], C.out_cubic(kq), OK_GK, width=6, dash=(20, 16)))
        layers.append(label(["?"], C.seg(t, T["vopros"] + 0.6, T["vopros"] + 1.0), OK_GK.xy(39.5, 45.3)[0], OK_GK.xy(39.5, 45.3)[1] - 40, px=140, kind="head", color=C.RED, anchor="ms", track=0.0))
    layers.append(label(["ЧЕЧНЯ ВЕЛА К КРЫМУ — ИЛИ ЗАКРЫЛА ДОРОГУ?"], kq, SAFE_X, SAFE_Y + 70, px=36, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

VIEWS = [("ФРАКЦИЯ «РОССИЯ» · ЯНВАРЬ", "Чечня — первый шаг", "frakciya"), ("«ИЗВЕСТИЯ» · МАРТ", "увязли, не до Крыма", "izv"),
         ("СЕРГЕЙ СТАНКЕВИЧ, депутат первой Думы", "война развязала руки не Москве, а Киеву", "stank"), ("ВИКТОР ЗАБОРСКИЙ, автор доклада", "Москва сдерживалась с расчётом", "zabor")]
def s_vzglyady(t):
    img = bg_dark()
    layers = [label(["ЧЕТЫРЕ ВЗГЛЯДА"], C.seg(t, T["vzglyady"], T["vzglyady"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    lay = C.layer(); d = ImageDraw.Draw(lay)
    for i, (who, what, key) in enumerate(VIEWS):
        k = C.seg(t, T[key], T[key] + 0.5)
        if k <= 0: continue
        y = 260 + i * 170; a = int(255 * C.smoother(k)); dx = (1 - C.out_cubic(k)) * 40
        C.tracked(d, (SAFE_X + 60 + dx) * SS, y * SS, "%d" % (i + 1), C.font("head", 60 * SS), C.RED + (a,), 0.0)
        C.tracked(d, (SAFE_X + 140 + dx) * SS, y * SS, who, C.font("head_r", 30 * SS), C.GREY + (a,), 0.2)
        C.tracked(d, (SAFE_X + 140 + dx) * SS, (y + 58) * SS, what, C.font("serif", 40 * SS), C.WHITE + (a,), 0.0)
    layers.append(C.done(lay))
    if t < T["zabor"]:
        layers.append(label(["«пока Россия занята Чечнёй, Крым можно взять под полный контроль»"], C.seg(t, T["razvyazala"] + 0.8, T["razvyazala"] + 1.3), SAFE_X + 140, 790, px=28, kind="serif_i", track=0.0))
        layers.append(label(["когда именно он это сказал — мы не установили"], C.seg(t, T["kogda"], T["kogda"] + 0.5), SAFE_X + 140, 840, px=26, track=0.14))
    else:
        layers.append(label(["ЗАБОРСКИЙ, ПОДРОБНЕЕ:"], C.seg(t, T["sderzh"] + 0.8, T["sderzh"] + 1.3), W / 2 + 120, 300, px=24, track=0.26))
        layers.append(strike_lines([("ПОДДЕРЖАТЬ КРЫМСКИХ СЕПАРАТИСТОВ —", T["sderzh"] + 1.2, None), ("ПОДБОДРИТЬ ЧЕЧЕНСКИХ", T["sderzh"] + 1.4, None), ("ЭТО МНЕНИЕ, А НЕ ДОКУМЕНТ", T["mnenie"], None),
                                    ("СЕНТЯБРЬ 1995: «ТАНКОВУЮ АТАКУ", T["tank"] - 1.0, None), ("ПРЕДСТАВИТЬ ТРУДНО»", T["tank"] - 0.8, None), ("ОГОВОРКА: ПОЛИТИКА РОССИИ", T["ogovorka"], None), ("НЕПРЕДСКАЗУЕМА", T["ogovorka"] + 0.2, None)], t, W / 2 + 120, 370, px=28, step=56))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_dudaev(t):
    img = bg_dark(); k = C.seg(t, T["dudaev"], T["dudaev"] + 0.6)
    sc = 0.5; pos = (SAFE_X + FW * sc / 2 + 20, H / 2)
    layers = [frame_window(tape(still(4, last=True), t, 0.6), k, sc, pos, 0.25), label(["„ВЗГЛЯД“, НАЧАЛО МАЯ 1995 · ТА ЖЕ ЗАПИСЬ"], k, pos[0], pos[1] + FH * sc / 2 + 40, px=22, anchor="ms", track=0.22)]
    RX = SAFE_X + FW * sc + 100
    layers.append(label(["А САМ ДУДАЕВ?"], k, RX, 330, px=48, kind="head", color=C.WHITE, track=0.1))
    layers.append(label(["что уже мешало этим планам раньше:"], C.seg(t, T["dudaev"] + 2.0, T["dudaev"] + 2.5), RX, 390, px=28, kind="serif_i", track=0.0))
    layers.append(strike_lines([("АФГАНИСТАН", T["afgan"], None), ("ЧЕЧНЯ", T["chechnya"], None)], t, RX, 500, px=72, step=110))
    layers.append(label(["саму фразу вы услышите в конце"], C.seg(t, T["vkonce"] - 0.8, T["vkonce"] - 0.3), RX, 760, px=28, kind="serif_i", track=0.0))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_fakt(t):
    img = bg_dark()
    layers = [strike_lines([("ФАКТ: В 1995 МОСКВА В КРЫМ НЕ ПОШЛА", T["neposhla"] - 1.6, None), ("СПОР — О ЗАМЫСЛЕ", T["zamysel"], None), ("ЗАМЫСЕЛ ДОКАЗЫВАЕТ ТОЛЬКО ДОКУМЕНТ", T["dokument"] - 0.8, None), ("ДОКУМЕНТА ПОКА НЕТ", T["net"], None)], t, SAFE_X + 60, 300, px=44, step=100)]
    ki = C.seg(t, T["idem"], T["idem"] + 0.6)
    layers.append(label(["ДАЛЬШЕ: 1996"], ki, W - SAFE_X, H - SAFE_Y - 60, px=120, kind="head", color=C.WHITE, anchor="rs", track=0.04))
    layers.append(mini_ladder(t, 1.0, 2, x=SAFE_X + 60, y=H - SAFE_Y - 40))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["aprel"] + 0.4: img = s_title(t)
    elif t < T["tridnya"]: img = s_aprel(t)
    elif t < T["zashita"]: img = s_kozyrev(t)
    elif t < T["odernuli"]: img = s_zashita(t)
    elif t < T["kreml"]: img = s_odernuli(t)
    elif t < T["dve"]: img = s_kreml(t)
    elif t < T["povorot"] - 1.5: img = s_dve(t)
    elif t < T["vzglyady"]: img = s_povorot(t)
    elif t < T["dudaev"]: img = s_vzglyady(t)
    elif t < T["fakt"]: img = s_dudaev(t)
    else: img = s_fakt(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("thud.mp3", 0.3, 0.3), ("whoosh.mp3", T["aprel"] + 0.4, 0.3), ("tick.mp3", T["dogovor"], 0.25), ("tick.mp3", T["interesy"], 0.25), ("swoosh.mp3", T["kozyrev"] - 0.4, 0.3),
       ("thud.mp3", T["tridnya"], 0.3), ("tick.mp3", T["q"], 0.3), ("whoosh.mp3", T["zashita"], 0.3), ("tick.mp3", T["gazeta"] + 1.0, 0.25), ("tick.mp3", T["pribalt"], 0.25),
       ("click.mp3", T["lebed"], 0.25), ("swoosh.mp3", T["odernuli"], 0.3), ("tick.mp3", T["otmezh"], 0.25), ("click.mp3", T["karasin"], 0.25), ("swoosh.mp3", T["kreml"], 0.3),
       ("click.mp3", T["marchuk"], 0.25), ("tick.mp3", T["interfax"], 0.25), ("tick.mp3", T["flot"] - 0.4, 0.25), ("whoosh.mp3", T["dve"], 0.3), ("click.mp3", T["odna"], 0.25),
       ("click.mp3", T["drugaya"], 0.25), ("swoosh.mp3", T["stupen"], 0.3), ("thud.mp3", T["stupen"] + 0.9, 0.3), ("whoosh.mp3", T["povorot"] - 1.5, 0.3), ("thud.mp3", T["vopros"] + 0.6, 0.3),
       ("swoosh.mp3", T["vzglyady"], 0.3), ("click.mp3", T["frakciya"], 0.2), ("click.mp3", T["izv"], 0.2), ("click.mp3", T["stank"], 0.2), ("click.mp3", T["zabor"], 0.2),
       ("swoosh.mp3", T["dudaev"], 0.3), ("tick.mp3", T["afgan"], 0.25), ("tick.mp3", T["chechnya"], 0.25), ("swoosh.mp3", T["fakt"], 0.3), ("thud.mp3", T["net"], 0.3), ("thud.mp3", T["idem"], 0.35)]

if __name__ == "__main__":
    run(frame, SFX, "mystery.mp3", music_start=20.0)
