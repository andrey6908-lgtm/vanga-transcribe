#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К6 (12:58,9–15:03,0): Второй генерал: Лебедь, Приднестровье, «полк из детей депутатов», Хасавюрт, книга «За державу обидно», два генерала, торг о флоте, Лужков."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K6")
from f5 import *
import core as C
import karta as K

T = dict(
    lebed=pstart(0), desant=cue("Десантник"), nevoeval=cue("В Чечне он не воевал"), pridn=cue("в Приднестровье"), skazal=cue("А о чеченской войне"), sekretno=cue("Совершенно секретно"),
    netzapisi=cue("Записи эфира"), bai=cue("Сергея Баймухаметова"),
    polk=pstart(1), peredel=pstart(2), rota=cue("в роту или в две"), chinov=cue("детей чиновников"), vistochnike=cue("В источнике — полк"), deti=cue("И дети тех"),
    iyun=pstart(3), sovbez=cue("секретарём Совета"), avgust=cue("Тридцать первого августа"), mashadov=cue("Асланом Масхадовым"), ostanov=cue("останавливают войну"), nedozhil=cue("Дудаев до этого дня"), pogib=cue("он погиб в апреле"),
    dumal=pstart(4), kniga=cue("За державу обидно"), odinraz=cue("упомянут там один раз"), goryach=cue("горячих точек"), nenashli=cue("мы не нашли"),
    dva=pstart(5), vel=cue("Один генерал вёл"), ostanovil=cue("Другой её остановил"), zakonch=cue("Кампания в Чечне закончилась"), ochered=cue("теперь очередь Крыма"), vtoroi=cue("А второй в сентябре"), flot=cue("о Черноморском флоте"),
    torg=pstart(6), delyat=cue("делят с девяносто второго"), nedogov=cue("так и не договорились"), baza=cue("Главная база"), neodin=cue("не один Лебедь"), luzhkov=cue("Юрий Лужков"),
    gorod=cue("Севастополь — российский город"), nikomu=cue("отдавать его нельзя никому"), mid=cue("МИД Украины отвечает"), vredyat=cue("только вредят"),
)
OK_PR = okno((25.5, 33.5), (45.0, 49.5))
OK_DG = okno((44.0, 48.4), (42.0, 44.4))

def s_title(t):
    img = bg_dark(); k = C.seg(t, 0.0, 0.6) * (1 - C.seg(t, T["lebed"] + 0.4, T["lebed"] + 1.0))
    return C.over(img, act_card(t, k, "", "Второй генерал", "1995 — 1996")).convert("RGB")

def lebed_photo(t, k, x0=SAFE_X + 60, y0=200, pw=360):
    ph = foto("lebed_01.png"); phh = int(pw * ph.size[1] / ph.size[0])
    lay = C.layer(); d = ImageDraw.Draw(lay)
    sh, pad = C.shadow_box((pw * SS, phh * SS), blur=20 * SS, a=int(150 * C.smoother(k))); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 6 * SS)
    lay.alpha_composite(C.alpha(ph.resize((pw * SS, phh * SS), Image.LANCZOS).convert("RGBA"), C.smoother(k)), (x0 * SS, y0 * SS))
    d.rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + phh) * SS], outline=C.GREY2 + (int(255 * k),), width=2 * SS)
    return [C.done(lay), C.caption("Александр Лебедь · фото 17 октября 1996", "Mikhail Evstafiev · CC BY-SA 2.5 · Викисклад", None, k=k, y=y0 + phh + 60, x=x0)], phh

def s_lebed(t):
    img = bg_dark(); k = C.seg(t, T["lebed"] + 0.4, T["lebed"] + 1.0)
    layers, phh = lebed_photo(t, k)
    RX = SAFE_X + 60 + 360 + 90
    layers.append(name_card(t, k, "Александр Лебедь", "десантник, генерал", x=RX, y=290, px=64))
    if t < T["skazal"]:
        km = C.seg(t, T["pridn"] - 0.8, T["pridn"] - 0.2)
        if km > 0:
            lay = C.layer(); mp = map_base(OK_PR).resize((760, 430), Image.LANCZOS).convert("RGBA")
            lay.paste(C.alpha(mp.resize((760 * SS, 430 * SS)), C.smoother(km)), (RX * SS, 420 * SS))
            ImageDraw.Draw(lay).rectangle([RX * SS, 420 * SS, (RX + 760) * SS, 850 * SS], outline=C.GREY2 + (int(255 * km),), width=2 * SS)
            layers.append(C.done(lay))
            ok2 = okno(OK_PR.lon, OK_PR.lat); ok2.w, ok2.h = 760, 430
            pts = map_points(t, ok2, [("Тирасполь · 14-я армия", 29.6, 46.85, T["pridn"] - 0.2, "r")], px=26)
            lay2 = C.layer(); lay2.alpha_composite(pts.resize((W * SS, H * SS)) if False else C.layer(), (0, 0))
            # точки считаем в координатах окна карты, смещаем на место окна
            d2 = ImageDraw.Draw(lay2); px_, py_ = ok2.xy(29.6, 46.85); px_, py_ = (RX + px_) * SS, (420 + py_) * SS
            kp = C.seg(t, T["pridn"] - 0.2, T["pridn"] + 0.3); r = 6 * SS * C.out_back(kp)
            d2.ellipse([px_ - r, py_ - r, px_ + r, py_ + r], fill=C.WHITE + (int(255 * kp),))
            C.tracked(d2, px_ + 14 * SS, py_ + 10 * SS, "ТИРАСПОЛЬ · 14-Я АРМИЯ", C.font("head_r", 26 * SS), C.WHITE + (int(255 * kp),), 0.14)
            layers.append(C.done(lay2))
            layers.append(label(["ДО 1995 · ПРИДНЕСТРОВЬЕ · карта условная"], km, RX, 400, px=24, track=0.2))
        layers.append(label(["В ЧЕЧНЕ НЕ ВОЕВАЛ"], C.seg(t, T["nevoeval"], T["nevoeval"] + 0.5), RX, 370, px=34, kind="head_r", color=C.WHITE, track=0.18))
    else:
        layers.append(strike_lines([("1995 · ПРОГРАММА «СОВЕРШЕННО СЕКРЕТНО»", T["sekretno"] - 1.0, None), ("ЗАПИСИ ЭФИРА — НЕ НАШЛИ", T["netzapisi"], None), ("СЛОВА — ПО ПЕРЕСКАЗУ С. БАЙМУХАМЕТОВА", T["bai"] - 1.2, None)], t, RX, 460, px=34, step=80))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_polk(t):
    img = bg_dark()
    layers = [quote_card(t, C.seg(t, T["polk"] - 0.3, T["polk"] + 1.0), "«…полк надо сформировать из детей народных депутатов, из детей членов правительства, из детей всех тех политиков, которые говорят сейчас о необходимости войны в Чечне»", "ЛЕБЕДЬ, 1995 · ПО ПЕРЕСКАЗУ С. БАЙМУХАМЕТОВА", who="", y=380, maxw=1500, px=48)]
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_peredel(t):
    img = bg_dark()
    layers = [label(["ЭТУ ФРАЗУ ЧАСТО ПЕРЕДЕЛЫВАЮТ"], C.seg(t, T["peredel"], T["peredel"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    layers.append(strike_lines([("РОТА", T["rota"], T["rota"] + 0.5), ("ДВЕ РОТЫ", T["rota"] + 0.7, T["rota"] + 1.2), ("ДЕТИ ЧИНОВНИКОВ", T["chinov"] - 0.4, T["chinov"] + 0.2)], t, SAFE_X + 60, 330, px=56, step=96))
    layers.append(label(["ПОЛК"], C.seg(t, T["vistochnike"] + 0.4, T["vistochnike"] + 0.9), SAFE_X + 60, 760, px=120, kind="head", color=C.WHITE, track=0.08))
    layers.append(label(["ДЕТИ ТЕХ, КТО ТРЕБУЕТ ВОЙНЫ"], C.seg(t, T["deti"], T["deti"] + 0.5), SAFE_X + 60, 860, px=44, kind="head_r", color=C.WHITE, track=0.14))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_iyun(t):
    img = bg_dark(); layers = []
    if t >= T["avgust"] - 0.3:
        mp = map_base(OK_DG); km = C.seg(t, T["avgust"] - 0.3, T["avgust"] + 0.3); img = C.fade(mp, 0.6 * km)
        layers.append(map_points(t, OK_DG, [("Хасавюрт", 46.58, 43.25, T["avgust"] + 0.3, "r"), ("Грозный", 45.7, 43.3, T["avgust"] + 0.3, "l")], px=30))
        layers.append(K.date_tag("31 АВГУСТА 1996", km, sub="Хасавюрт · война остановлена · карта условная"))
    lay = C.layer(); d = ImageDraw.Draw(lay); k = C.seg(t, T["iyun"], T["iyun"] + 1.0); y = 300 * SS; xa, xb = (SAFE_X + 60) * SS, (W - SAFE_X - 60) * SS
    d.line([(xa, y), (xa + (xb - xa) * C.out_cubic(k), y)], fill=C.GREY2 + (255,), width=3 * SS)
    C.tracked(d, xa, y - 30 * SS, "1996", C.font("head", 40 * SS), C.WHITE + (int(255 * k),), 0.08)
    for frac, d1, d2, t0 in ((0.44, "ИЮНЬ", "Лебедь — секретарь Совета безопасности", T["sovbez"] - 0.6), (0.74, "31 АВГУСТА", "Хасавюрт: соглашения с Масхадовым, война остановлена", T["avgust"]), (0.22, "АПРЕЛЬ", "гибель Дудаева", T["pogib"] - 0.3)):
        kk = C.seg(t, t0, t0 + 0.5)
        if kk <= 0: continue
        x = xa + (xb - xa) * frac; col = C.RED if d1 == "АПРЕЛЬ" else C.WHITE
        d.rectangle([x - 2 * SS, y - 20 * SS * kk, x + 2 * SS, y + 20 * SS * kk], fill=col + (255,))
        C.tracked(d, x, y - 40 * SS, d1, C.font("head_r", 30 * SS), col + (int(255 * kk),), 0.14, "ms")
        for i, ln in enumerate(C.wrap(d2, "head_l", 24, 260)): C.tracked(d, x, y + (56 + i * 30) * SS, ln.upper(), C.font("head_l", 24 * SS), C.GREY + (int(255 * kk),), 0.12, "ms")
    layers.append(C.done(lay))
    kn = C.seg(t, T["nedozhil"], T["nedozhil"] + 0.6)
    if kn > 0:
        sc = 0.3; pos = (SAFE_X + FW * sc / 2 + 20, H - SAFE_Y - FH * sc / 2 - 60)
        layers.append(frame_window(tape(still(5), t, 0.6), kn, sc, pos, 0.5))
        layers.append(label(["ДУДАЕВ ДО ЭТОГО ДНЯ НЕ ДОЖИЛ"], kn, pos[0] + FW * sc / 2 + 40, pos[1], px=34, kind="head_r", color=C.WHITE, track=0.18))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_dumal(t):
    img = bg_dark()
    layers = [label(["ДУМАЛ ЛИ ЛЕБЕДЬ О КРЫМЕ РАНЬШЕ?"], C.seg(t, T["dumal"], T["dumal"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    kb_ = C.seg(t, T["kniga"] - 1.0, T["kniga"] - 0.3)
    if kb_ > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); bw, bh = 420, 600; x0, y0 = SAFE_X + 80, 260; a = int(255 * C.smoother(kb_))
        sh, pad = C.shadow_box((bw * SS, bh * SS), blur=22 * SS, a=int(170 * kb_)); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 8 * SS)
        d.rectangle([x0 * SS, y0 * SS, (x0 + bw) * SS, (y0 + bh) * SS], fill=(58, 54, 52, a))
        d.rectangle([x0 * SS, y0 * SS, (x0 + 26) * SS, (y0 + bh) * SS], fill=(40, 37, 36, a))
        for i, ln in enumerate(["ЗА ДЕРЖАВУ", "ОБИДНО"]): C.tracked(d, (x0 + bw / 2 + 13) * SS, (y0 + 230 + i * 70) * SS, ln, C.font("head", 56 * SS), C.PAPER + (a,), 0.12, "ms")
        C.tracked(d, (x0 + bw / 2 + 13) * SS, (y0 + 140) * SS, "АЛЕКСАНДР ЛЕБЕДЬ", C.font("head_l", 28 * SS), C.PAPER + (a,), 0.3, "ms")
        C.tracked(d, (x0 + bw / 2 + 13) * SS, (y0 + bh - 60) * SS, "1995", C.font("head_r", 30 * SS), C.PAPER + (a,), 0.2, "ms")
        layers.append(C.done(lay))
    RX = SAFE_X + 80 + 420 + 100
    layers.append(label(["КРЫМ — 1 УПОМИНАНИЕ"], C.seg(t, T["odinraz"], T["odinraz"] + 0.5), RX, 420, px=54, kind="head", color=C.WHITE, track=0.08))
    layers.append(label(["в перечне горячих точек, рядом с Чечнёй · по нашей проверке"], C.seg(t, T["goryach"], T["goryach"] + 0.5), RX, 470, px=28, track=0.16))
    layers.append(strike_lines([("О СЕВАСТОПОЛЕ ДО ОСЕНИ 1996 — НЕ НАШЛИ", T["nenashli"] - 2.4, None), ("ПОСЛЕ ОТСТАВКИ — НЕ НАШЛИ", T["nenashli"] - 0.6, None)], t, RX, 640, px=34, step=70))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_dva(t):
    img = bg_dark(); layers = []
    kv = C.seg(t, T["vel"], T["vel"] + 0.6); ko = C.seg(t, T["ostanovil"], T["ostanovil"] + 0.6)
    sc = 0.42; posL = (SAFE_X + FW * sc / 2 + 20, 440)
    layers.append(frame_window(tape(still(4, last=True), t, 0.6), kv, sc, posL, 0.25))
    layers.append(label(["ОДИН ВЁЛ ЭТУ ВОЙНУ"], kv, posL[0], 700, px=34, kind="head_r", color=C.WHITE, anchor="ms", track=0.18))
    if ko > 0:
        # второй генерал — без повтора фото (снимок один раз на фильм): карточка имени и Хасавюрт
        layers.append(name_card(t, ko, "Александр Лебедь", "секретарь Совета безопасности · Хасавюрт, 31 августа 1996", x=W / 2 + 140, y=400, px=54))
        layers.append(label(["ДРУГОЙ ЕЁ ОСТАНОВИЛ"], ko, W / 2 + 140, 520, px=34, kind="head_r", color=C.WHITE, track=0.18))
    layers.append(label(["КАМПАНИЯ В ЧЕЧНЕ ЗАКОНЧИЛАСЬ"], C.seg(t, T["zakonch"], T["zakonch"] + 0.5), W / 2, 800, px=36, kind="head", color=C.WHITE, anchor="ms", track=0.12))
    layers.append(label(["если верить словам первого — теперь очередь Крыма"], C.seg(t, T["ochered"] - 1.2, T["ochered"] - 0.6), W / 2, 850, px=28, kind="serif_i", anchor="ms", track=0.0))
    layers.append(label(["СЕНТЯБРЬ 1996 · ВТОРОЙ БЕРЁТСЯ ЗА ПЕРЕГОВОРЫ О ЧЕРНОМОРСКОМ ФЛОТЕ"], C.seg(t, T["vtoroi"] + 0.5, T["vtoroi"] + 1.0), W / 2, 930, px=28, track=0.2, anchor="ms"))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def s_torg(t):
    layers = []
    if t < T["neodin"] - 0.4:
        ph = foto("sevastopol_01.jpg"); k = C.seg(t, T["torg"], T["torg"] + 0.6)
        img = top_shade(bottom_shade(C.fade(C.kb(ph, t - T["torg"], 0.04, 0.5, 0.5), 0.3 + 0.7 * k)), h=420, k=0.75)
        layers.append(C.caption("Севастополь · главная база Черноморского флота", "фото 2011 года, Petar Milošević, CC BY-SA 3.0 · Викисклад", None, k=C.seg(t, T["torg"] + 0.4, T["torg"] + 1.0)))
        layers.append(label(["НАПОМНИМ, О ЧЁМ ТОРГ"], k, SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2))
        kd = C.seg(t, T["delyat"], T["delyat"] + 1.0)
        if kd > 0:
            lay = C.layer(); d = ImageDraw.Draw(lay); y = 200 * SS; xa, xb = (SAFE_X) * SS, (SAFE_X + 900) * SS
            d.line([(xa, y), (xa + (xb - xa) * C.out_cubic(kd), y)], fill=C.RED + (255,), width=4 * SS)
            C.tracked(d, xa, y + 44 * SS, "1992 · ДЕЛЯТ СОВЕТСКИЙ ЧЕРНОМОРСКИЙ ФЛОТ", C.font("head_r", 26 * SS), C.WHITE + (255,), 0.14)
            if kd > 0.95: C.tracked(d, xb, y + 44 * SS, "1996", C.font("head_r", 26 * SS), C.WHITE + (255,), 0.14, "rs")
            layers.append(C.done(lay))
            layers.append(label(["4 С ЛИШНИМ ГОДА — НЕ ДОГОВОРИЛИСЬ"], C.seg(t, T["nedogov"] - 0.8, T["nedogov"] - 0.3), SAFE_X, 300, px=40, kind="head", color=C.WHITE, track=0.1))
        layers.append(label(["ГЛАВНАЯ БАЗА — СЕВАСТОПОЛЬ"], C.seg(t, T["baza"], T["baza"] + 0.5), SAFE_X, 360, px=34, kind="head_r", color=C.WHITE, track=0.18))
    else:
        img = bg_dark()
        layers.append(label(["ТЕМУ ПОДНИМАЕТ НЕ ОДИН ЛЕБЕДЬ"], C.seg(t, T["neodin"] - 0.4, T["neodin"] + 0.2), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2))
        kl = C.seg(t, T["luzhkov"] - 0.4, T["luzhkov"] + 0.2)
        if kl > 0:
            ph = foto("luzhkov_01.jpg"); pw = 380; phh = int(pw * ph.size[1] / ph.size[0]); x0, y0 = SAFE_X + 60, 200
            lay = C.layer(); d = ImageDraw.Draw(lay)
            sh, pad = C.shadow_box((pw * SS, phh * SS), blur=20 * SS, a=int(150 * C.smoother(kl))); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 6 * SS)
            lay.alpha_composite(C.alpha(ph.resize((pw * SS, phh * SS), Image.LANCZOS).convert("RGBA"), C.smoother(kl)), (x0 * SS, y0 * SS))
            d.rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + phh) * SS], outline=C.GREY2 + (int(255 * kl),), width=2 * SS)
            layers.append(C.done(lay))
            layers.append(C.caption("Юрий Лужков · мэр Москвы", "фото 1996 года, Лев Медведев, CC BY-SA 4.0 · Викисклад", None, k=kl, y=min(H - 60, y0 + phh + 60), x=x0))
        RX = SAFE_X + 60 + 380 + 90
        layers.append(name_card(t, kl, "Юрий Лужков", "мэр Москвы · сентябрь 1996", x=RX, y=290, px=60))
        layers.append(quote_card(t, C.seg(t, T["gorod"] - 0.3, T["gorod"] + 0.3), "«Севастополь — российский город, отдавать его нельзя никому»", "СЕНТЯБРЬ 1996", who="", x=RX - 28, y=430, maxw=1000, px=44))
        layers.append(strike_lines([("МИД УКРАИНЫ: ТАКИЕ СЛОВА ТОЛЬКО ВРЕДЯТ ОТНОШЕНИЯМ", T["mid"], None)], t, RX, 760, px=32))
    layers.append(mini_ladder(t, 1.0, 2))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["lebed"] + 0.4: img = s_title(t)
    elif t < T["polk"]: img = s_lebed(t)
    elif t < T["peredel"]: img = s_polk(t)
    elif t < T["iyun"]: img = s_peredel(t)
    elif t < T["dumal"]: img = s_iyun(t)
    elif t < T["dva"]: img = s_dumal(t)
    elif t < T["torg"]: img = s_dva(t)
    else: img = s_torg(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("thud.mp3", 0.3, 0.3), ("whoosh.mp3", T["lebed"] + 0.4, 0.3), ("swoosh.mp3", T["pridn"] - 0.8, 0.3), ("tick.mp3", T["pridn"] - 0.2, 0.25), ("click.mp3", T["sekretno"] - 1.0, 0.25),
       ("tick.mp3", T["netzapisi"], 0.25), ("swoosh.mp3", T["polk"] - 0.3, 0.3), ("whoosh.mp3", T["peredel"], 0.3), ("tick.mp3", T["rota"] + 0.5, 0.25), ("tick.mp3", T["rota"] + 1.2, 0.25),
       ("tick.mp3", T["chinov"] + 0.2, 0.25), ("thud.mp3", T["vistochnike"] + 0.4, 0.35), ("swoosh.mp3", T["iyun"], 0.3), ("tick.mp3", T["sovbez"] - 0.6, 0.25), ("tick.mp3", T["avgust"], 0.25),
       ("thud.mp3", T["ostanov"], 0.3), ("click.mp3", T["nedozhil"], 0.25), ("swoosh.mp3", T["dumal"], 0.3), ("thud.mp3", T["odinraz"], 0.3), ("swoosh.mp3", T["dva"], 0.3),
       ("click.mp3", T["vel"], 0.25), ("click.mp3", T["ostanovil"], 0.25), ("thud.mp3", T["zakonch"], 0.3), ("whoosh.mp3", T["torg"], 0.3), ("tick.mp3", T["delyat"], 0.25),
       ("thud.mp3", T["nedogov"] - 0.8, 0.3), ("swoosh.mp3", T["neodin"] - 0.4, 0.3), ("click.mp3", T["luzhkov"] - 0.4, 0.25), ("tick.mp3", T["gorod"], 0.3), ("tick.mp3", T["mid"], 0.25)]

if __name__ == "__main__":
    run(frame, SFX, "inception.mp3")
