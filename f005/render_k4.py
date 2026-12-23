#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К4 (6:58,0–9:25,6): Проверка делом. Март 1995: Рада отменяет конституцию Крыма, Марчук, повод, Москва («внутреннее дело»), «Известия» 21 марта, 20 апреля, странная картина."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K4")
from f5 import *
import core as C
import karta as K

T = dict(
    marta=pstart(0), rada=cue("Верховная рада"), otmeneny=cue("Одним решением"), meshkov=cue("Мешков, избранный"), specnaz=cue("высадился украинский спецназ"), netpodtv=cue("Второго подтверждения"),
    kiev=pstart(1), marchuk=cue("Евгений Марчук"), gruppa=cue("на вертолётах"),
    povod=pstart(2), snyali=cue("Пророссийского президента сняли"), cekov=cue("Сергей Цеков"),
    amoskva=pstart(3), rybkin=cue("Иван Рыбкин"), vnutr=cue("внутренним делом Украины"), formula=cue("Формула знакомая"), kievchechnya=cue("внутренним делом России"),
    ryurikov=cue("Дмитрий Рюриков"), mery=cue("серьёзные правовые меры"), izvestia=cue("из «Известий»"), perepech=cue("Читаем по перепечатке"),
    q1=pstart(4), q2=pstart(5), nisil=pstart(6), voysk=cue("О войсках для Крыма"), malygin=cue("Тот же Малыгин"),
    aprel=pstart(7), miting=cue("разгоняет митинг"), tysyacha=cue("около тысячи"), ap=cue("Ассошиэйтед"), nevoysk=cue("Российские войска не появляются"), noyabr=cue("первого ноября"), netposta=cue("Поста президента"),
    kartina=pstart(8), podudaevu=cue("По Дудаеву"), poizvest=cue("По «Известиям»"), odna=cue("Война одна"), vernemsya=cue("Мы к этому вернёмся"), sila=cue("заговорили о силе"),
)
OK_RU = okno((24.0, 50.0), (43.0, 58.0))

def s_title(t):
    img = bg_dark()
    k = C.seg(t, 0.0, 0.6) * (1 - C.seg(t, T["marta"] + 0.4, T["marta"] + 1.0))
    return C.over(img, act_card(t, k, "17", "Проверка делом", "17 марта 1995 года")).convert("RGB")

def s_marta(t):
    img = bg_dark(); layers = []
    if t < T["rada"] + 0.6:
        layers.append(calendar(t, C.seg(t, T["marta"] + 0.5, T["marta"] + 1.1), 1995, 3, 17, T["marta"] + 1.2))
        layers.append(label(["КИЕВ"], C.seg(t, T["rada"], T["rada"] + 0.4), W - SAFE_X - 60, 420, px=90, kind="head", color=C.WHITE, anchor="rs", track=0.08))
    elif t < T["meshkov"]:
        ph = foto("rada_01.jpg"); kph = C.seg(t, T["rada"] + 0.6, T["rada"] + 1.1)
        img = bottom_shade(C.fade(C.kb(ph, t - T["rada"], 0.05, 0.5, 0.45), 0.35 + 0.65 * kph))
        layers.append(C.caption("Киев · здание Верховной рады", "фото 2013 года, Wadco2, CC BY-SA 3.0", None, k=C.seg(t, T["rada"] + 0.9, T["rada"] + 1.4)))
        layers.append(K.date_tag("17 МАРТА 1995", kph))
        layers.append(strike_lines([("КОНСТИТУЦИЯ КРЫМА", T["otmeneny"] + 0.6, T["otmeneny"] + 1.2), ("ПОСТ ПРЕЗИДЕНТА КРЫМА", T["otmeneny"] + 1.4, T["otmeneny"] + 2.0)], t, SAFE_X + 60, 300, px=48, step=80))
    else:
        layers.append(name_card(t, C.seg(t, T["meshkov"], T["meshkov"] + 0.5), "Юрий Мешков", "лишается должности · 17 марта 1995"))
        layers.append(quote_card(t, C.seg(t, T["specnaz"] - 0.8, T["specnaz"]), "«…в тот день в Симферополе высадился украинский спецназ»", "ПОЗЖЕ · РАССКАЗ САМОГО МЕШКОВА", who="", y=520, px=44))
        layers.append(label(["ВТОРОГО ПОДТВЕРЖДЕНИЯ — НЕТ"], C.seg(t, T["netpodtv"], T["netpodtv"] + 0.5), SAFE_X + 60, 820, px=40, kind="head_r", color=C.WHITE, track=0.16))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_kiev(t):
    img = bg_dark()
    layers = [label(["КИЕВ ДЕЙСТВОВАЛ ЖЁСТКО И РАНЬШЕ"], C.seg(t, T["kiev"], T["kiev"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    layers.append(name_card(t, C.seg(t, T["marchuk"] - 0.3, T["marchuk"] + 0.3), "Евгений Марчук", "в 1994 году — глава Службы безопасности Украины · по его интервью"))
    layers.append(quote_card(t, C.seg(t, T["gruppa"] - 1.5, T["gruppa"] - 0.7), "сразу после избрания Мешкова в Крым на вертолётах перебросили специальную группу", "1994 · ПЕРЕСКАЗ ИНТЕРВЬЮ", who="", y=520, px=44))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_povod(t):
    img = map_base(OK_RU); k = C.seg(t, T["povod"], T["povod"] + 0.6); img = C.fade(img, k)
    layers = [K.date_tag("МАРТ 1995", k, sub="карта условная")]
    layers.append(label(["ЕСЛИ У МОСКВЫ ЕСТЬ ПЛАН —", "ЛУЧШЕГО ПОВОДА НЕ ПРИДУМАТЬ"], k, SAFE_X, SAFE_Y + 70, px=36, kind="head_r", color=C.WHITE, track=0.18))
    layers.append(map_points(t, OK_RU, [("Симферополь · президента сняли", 34.1, 44.95, T["snyali"], "r"), ("Москва", 37.6, 55.75, T["cekov"] + 0.6, "r")], px=30))
    kc = C.seg(t, T["cekov"], T["cekov"] + 1.2)
    if kc > 0:
        layers.append(K.line_layer([(34.1, 44.95), (35.5, 47.5), (36.8, 51.0), (37.6, 55.75)], C.out_cubic(kc), OK_RU, width=5, dash=(18, 14)))
        layers.append(label(["ЦЕКОВ — МОСКВЕ: ПРОСЬБА О ПОМОЩИ"], C.seg(t, T["cekov"] + 0.3, T["cekov"] + 0.8), OK_RU.xy(36.2, 50.0)[0] + 40, OK_RU.xy(36.2, 50.0)[1], px=30, kind="head_r", color=C.WHITE, track=0.2))
        layers.append(label(["Сергей Цеков — спикер парламента Крыма"], C.seg(t, T["cekov"] + 0.6, T["cekov"] + 1.1), OK_RU.xy(36.2, 50.0)[0] + 40, OK_RU.xy(36.2, 50.0)[1] + 36, px=24, track=0.16))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_amoskva(t):
    img = bg_dark(); layers = [label(["А МОСКВА?"], C.seg(t, T["amoskva"], T["amoskva"] + 0.4), SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1)]
    if t < T["ryurikov"] - 0.3:
        layers.append(name_card(t, C.seg(t, T["rybkin"] - 0.3, T["rybkin"] + 0.3), "Иван Рыбкин", "председатель Государственной думы", y=300))
        layers.append(label(["«ВНУТРЕННЕЕ ДЕЛО УКРАИНЫ»"], C.seg(t, T["vnutr"], T["vnutr"] + 0.5), SAFE_X + 60, 460, px=48, kind="head_r", color=C.WHITE, track=0.12))
        kf = C.seg(t, T["formula"], T["formula"] + 0.5)
        layers.append(label(["ФОРМУЛА ЗНАКОМАЯ:"], kf, SAFE_X + 60, 600, px=28, track=0.24))
        layers.append(label(["КИЕВ О ЧЕЧНЕ — «ВНУТРЕННЕЕ ДЕЛО РОССИИ»"], C.seg(t, T["kievchechnya"] - 0.8, T["kievchechnya"] - 0.3), SAFE_X + 60, 660, px=40, kind="head_r", color=C.GREY, track=0.12))
        layers.append(label(["по докладу Заборского"], C.seg(t, T["kievchechnya"], T["kievchechnya"] + 0.5), SAFE_X + 60, 700, px=24, track=0.16))
    elif t < T["izvestia"] - 0.3:
        layers.append(name_card(t, C.seg(t, T["ryurikov"] - 0.3, T["ryurikov"] + 0.3), "Дмитрий Рюриков", "помощник президента России", y=300))
        layers.append(label(["«СЕРЬЁЗНЫЕ ПРАВОВЫЕ МЕРЫ»"], C.seg(t, T["mery"], T["mery"] + 0.5), SAFE_X + 60, 460, px=48, kind="head_r", color=C.WHITE, track=0.12))
        layers.append(label(["«…И У НИХ БУДУТ ПОСЛЕДСТВИЯ»"], C.seg(t, T["mery"] + 1.2, T["mery"] + 1.7), SAFE_X + 60, 530, px=40, kind="head_r", color=C.GREY, track=0.12))
        layers.append(label(["какие — не уточняет"], C.seg(t, T["mery"] + 2.6, T["mery"] + 3.1), SAFE_X + 60, 580, px=28, kind="serif_i", track=0.0))
    else:
        lay = newspaper(t, C.seg(t, T["izvestia"] - 0.3, T["izvestia"] + 0.3), ["Крым: что дальше?"], "МОСКВА · «ИЗВЕСТИЯ» · 21 МАРТА 1995", 33, head_k=1.0)
        layers.append(lay)
        layers.append(C.caption("«Известия», 21 марта 1995 года", "по перепечатке 30letnazad.ru · заголовок полосы условный", None, k=C.seg(t, T["perepech"], T["perepech"] + 0.5)))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_quotes(t):
    img = bg_dark()
    if t < T["q2"]:
        kq = C.seg(t, T["q1"], T["q1"] + 0.8); q = "«Но сегодня Россия настолько глубоко увязла в Чечне, что у её руководителей нет ни сил, ни желания, ни возможностей разыгрывать крымскую карту»"
    else:
        kq = C.seg(t, T["q2"], T["q2"] + 0.8); q = "«И сколь бы ни сочувствовали крымчанам в глубине души российские власти, с юридической точки зрения позиции Киева безупречны»"
    lay = newspaper(t, 1.0, ["Крым: что дальше?"], "МОСКВА · «ИЗВЕСТИЯ» · 21 МАРТА 1995", 33, quote=q, kq=kq, head_k=1.0)
    full = C.over(img, lay).convert("RGB")
    z = 1.0 + 0.08 * C.smoother(C.seg(t, T["q1"], T["q1"] + 1.5)); full = C.kb(full, 1.0, zoom=z - 1.0, cx=0.5, cy=0.62) if z > 1.001 else full
    cap = C.caption("«Известия», 21 марта 1995 года", "по перепечатке 30letnazad.ru", None, k=1.0)
    return C.over(full, cap, mini_ladder(t, 1.0, 1)).convert("RGB")

def s_nisil(t):
    img = bg_dark()
    layers = [strike_lines([("НИ СИЛ", T["nisil"] + 0.2, None), ("НИ ЖЕЛАНИЯ", T["nisil"] + 0.9, None), ("НИ ВОЗМОЖНОСТЕЙ", T["nisil"] + 1.6, None)], t, SAFE_X + 60, 330, px=72, step=100)]
    kv = C.seg(t, T["voysk"], T["voysk"] + 0.5)
    layers.append(label(["ВОЙСКА ДЛЯ КРЫМА — В СТАТЬЕ 0 УПОМИНАНИЙ"], kv, SAFE_X + 60, 680, px=40, kind="head_r", color=C.WHITE, track=0.14))
    layers.append(quote_card(t, C.seg(t, T["malygin"] + 0.6, T["malygin"] + 1.2), "сдержанность российской власти в те дни помогла вернуть Крым в правовое поле Украины", "А. МАЛЫГИН, «КРЫМСКИЙ УЗЕЛ»", who="", y=800, px=34))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_aprel(t):
    img = bg_dark()
    # шкала года 1995: 17 марта → 20 апреля → 1 ноября
    k = C.seg(t, T["aprel"], T["aprel"] + 1.0)
    lay = C.layer(); d = ImageDraw.Draw(lay); y = 420 * SS; xa, xb = (SAFE_X + 60) * SS, (W - SAFE_X - 60) * SS
    d.line([(xa, y), (xa + (xb - xa) * C.out_cubic(k), y)], fill=C.GREY2 + (255,), width=3 * SS)
    C.tracked(d, xa, y - 30 * SS, "1995", C.font("head", 40 * SS), C.WHITE + (int(255 * k),), 0.08)
    for frac, d1, d2, t0 in ((0.12, "17 МАРТА", "конституция Крыма отменена", T["aprel"] + 0.3), (0.36, "20 АПРЕЛЯ", "спецназ разгоняет митинг · около 1000 человек", T["miting"]), (0.84, "1 НОЯБРЯ", "новая конституция Крыма · поста президента нет", T["noyabr"])):
        km = C.seg(t, t0, t0 + 0.5)
        if km <= 0: continue
        x = xa + (xb - xa) * frac
        d.rectangle([x - 2 * SS, y - 20 * SS * km, x + 2 * SS, y + 20 * SS * km], fill=C.WHITE + (255,))
        C.tracked(d, x, y - 40 * SS, d1, C.font("head_r", 30 * SS), C.WHITE + (int(255 * km),), 0.14, "ms")
        for i, ln in enumerate(C.wrap(d2, "head_l", 24, 300)):
            C.tracked(d, x, y + (56 + i * 30) * SS, ln.upper(), C.font("head_l", 24 * SS), C.GREY + (int(255 * km),), 0.12, "ms")
    layers = [C.done(lay)]
    layers.append(label(["У ЗДАНИЯ ПАРЛАМЕНТА КРЫМА"], C.seg(t, T["aprel"] + 0.5, T["aprel"] + 1.0), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(label(["так описана съёмка того дня в архиве агентства AP · сами кадры не используем"], C.seg(t, T["ap"], T["ap"] + 0.5), SAFE_X + 60, 640, px=26, track=0.16))
    layers.append(label(["РОССИЙСКИЕ ВОЙСКА НЕ ПОЯВЛЯЮТСЯ И ТУТ"], C.seg(t, T["nevoysk"], T["nevoysk"] + 0.5), SAFE_X + 60, 740, px=44, kind="head", color=C.WHITE, track=0.1))
    layers.append(strike_lines([("ПОСТ ПРЕЗИДЕНТА КРЫМА", T["netposta"] - 0.4, T["netposta"] + 0.2)], t, SAFE_X + 60, 860, px=40))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_kartina(t):
    img = bg_dark()
    layers = [label(["КАРТИНА ВЫХОДИТ СТРАННАЯ"], C.seg(t, T["kartina"], T["kartina"] + 0.5), W / 2, SAFE_Y + 90, px=40, kind="head", color=C.WHITE, anchor="ms", track=0.14)]
    kd = C.seg(t, T["podudaevu"], T["podudaevu"] + 0.6); ki = C.seg(t, T["poizvest"], T["poizvest"] + 0.6)
    lay = C.layer(); d = ImageDraw.Draw(lay)
    for side, k, head, body, arrow in ((0, kd, "ПО ДУДАЕВУ", "Чечня — дорога на Крым", "→"), (1, ki, "ПО «ИЗВЕСТИЯМ»", "Чечня эту дорогу закрыла", "✕")):
        if k <= 0: continue
        x = SAFE_X + 80 + side * 880; a = int(255 * C.smoother(k)); y = 380
        C.tracked(d, x * SS, y * SS, head, C.font("head_r", 36 * SS), C.GREY + (a,), 0.22)
        C.tracked(d, x * SS, (y + 90) * SS, "ЧЕЧНЯ", C.font("head", 72 * SS), C.WHITE + (a,), 0.08)
        ax, ay = (x + 300) * SS, (y + 62) * SS
        if arrow == "→":
            d.line([(ax, ay), (ax + 90 * SS, ay)], fill=C.RED + (a,), width=6 * SS); d.line([(ax + 60 * SS, ay - 26 * SS), (ax + 90 * SS, ay), (ax + 60 * SS, ay + 26 * SS)], fill=C.RED + (a,), width=6 * SS)
        else:
            d.line([(ax + 10 * SS, ay - 30 * SS), (ax + 80 * SS, ay + 30 * SS)], fill=C.RED + (a,), width=6 * SS); d.line([(ax + 10 * SS, ay + 30 * SS), (ax + 80 * SS, ay - 30 * SS)], fill=C.RED + (a,), width=6 * SS)
        C.tracked(d, (x + 420) * SS, (y + 90) * SS, "КРЫМ", C.font("head", 72 * SS), C.WHITE + (a,), 0.08)
        C.tracked(d, x * SS, (y + 150) * SS, body, C.font("serif_i", 32 * SS), C.GREY + (a,), 0.0)
    layers.append(C.done(lay))
    layers.append(label(["ВОЙНА ОДНА — ОБЪЯСНЕНИЯ ПРОТИВОПОЛОЖНЫЕ"], C.seg(t, T["odna"], T["odna"] + 0.5), W / 2, 700, px=36, kind="head_r", color=C.WHITE, anchor="ms", track=0.16))
    layers.append(label(["мы к этому вернёмся"], C.seg(t, T["vernemsya"], T["vernemsya"] + 0.5), W / 2, 750, px=28, kind="serif_i", anchor="ms", track=0.0))
    ks = C.seg(t, T["sila"] - 1.0, T["sila"] - 0.5)
    layers.append(label(["АПРЕЛЬ · В МОСКВЕ ЗАГОВОРИЛИ О СИЛЕ…"], ks, W - SAFE_X, H - SAFE_Y - 30, px=40, kind="head", color=C.WHITE, anchor="rs", track=0.1))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["marta"] + 0.5: img = s_title(t)
    elif t < T["kiev"]: img = s_marta(t)
    elif t < T["povod"]: img = s_kiev(t)
    elif t < T["amoskva"]: img = s_povod(t)
    elif t < T["q1"]: img = s_amoskva(t)
    elif t < T["nisil"]: img = s_quotes(t)
    elif t < T["aprel"]: img = s_nisil(t)
    elif t < T["kartina"]: img = s_aprel(t)
    else: img = s_kartina(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("thud.mp3", 0.3, 0.3), ("whoosh.mp3", T["marta"] + 0.5, 0.3), ("tick.mp3", T["marta"] + 1.2, 0.3), ("swoosh.mp3", T["rada"] + 0.6, 0.3), ("tick.mp3", T["otmeneny"] + 1.2, 0.25),
       ("tick.mp3", T["otmeneny"] + 2.0, 0.25), ("swoosh.mp3", T["meshkov"], 0.3), ("thud.mp3", T["netpodtv"], 0.3), ("swoosh.mp3", T["kiev"], 0.3), ("whoosh.mp3", T["povod"], 0.3),
       ("tick.mp3", T["snyali"], 0.25), ("swoosh.mp3", T["cekov"], 0.3), ("swoosh.mp3", T["amoskva"], 0.3), ("tick.mp3", T["vnutr"], 0.25), ("swoosh.mp3", T["ryurikov"], 0.3),
       ("whoosh.mp3", T["izvestia"], 0.3), ("tick.mp3", T["q1"], 0.3), ("tick.mp3", T["q2"], 0.3), ("thud.mp3", T["nisil"] + 0.2, 0.25), ("thud.mp3", T["nisil"] + 0.9, 0.25),
       ("thud.mp3", T["nisil"] + 1.6, 0.3), ("tick.mp3", T["voysk"], 0.25), ("swoosh.mp3", T["aprel"], 0.3), ("tick.mp3", T["miting"], 0.25), ("tick.mp3", T["noyabr"], 0.25),
       ("thud.mp3", T["nevoysk"], 0.3), ("tick.mp3", T["netposta"] + 0.2, 0.25), ("whoosh.mp3", T["kartina"], 0.3), ("click.mp3", T["podudaevu"], 0.25), ("click.mp3", T["poizvest"], 0.25),
       ("tick.mp3", T["sila"] - 1.0, 0.3)]

if __name__ == "__main__":
    run(frame, SFX, "tense.mp3", music_start=30.0)
