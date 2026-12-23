#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К7 (15:03,0–17:33,4): Ступень третья. Требование. Октябрь 1996: письмо «Севастополь — российский город», довод 1954, «Коммерсантъ», чего нет в письме,
подлинность, пять недель; Три ответа: Крылов, Удовенко, Соколов; лестница с третьим документом."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K7")
from f5 import *
import core as C
import karta as K

T = dict(
    okt=pstart(0), sevast=cue("Севастополь. Газета"), flag=cue("Флаг Родины"), zagol=cue("Заголовок"), podpis=cue("Подпись"), pravda=cue("Крымская правда"),
    chestno=pstart(1), netteksta=cue("Полного текста"), pereskaz=cue("по пересказам"), dovod=cue("Довод такой"), peredali=cue("передали Крым"), nekosn=cue("не коснулась"), statusa=cue("статуса город не терял"), vyvod=cue("вывод приводит"),
    q=pstart(2), glavnoe=pstart(3), netvoysk=cue("В них нет войск"), netsily=cue("Нет слова"), dudvoyska=cue("Дудаев говорил о войсках"), status=cue("Письмо говорит о статусе"), yuristy=cue("для юристов"), rychag=cue("рычагом в торге"),
    ogov=pstart(4), omri=cue("сводка OMRI"), nekomm=cue("пока не комментирует"), nenashli=cue("мы не нашли"), tochno=cue("Поэтому говорим точно"),
    nedel=pstart(5), vyglyadit=cue("Выглядит так"), sovpad=cue("Но совпадение"), neposhli=cue("в Крым не пошли"), poshlo=cue("Пошло письмо"), posmotrite=cue("И посмотрите"),
    tri=pstart(6) - 0.9, otvet1=pstart(6), krylov=cue("Сергей Крылов"), priznaet=cue("Россия признаёт"), kommers1=cue("«Коммерсантъ» описал"),
    otvet2=pstart(7), udovenko=cue("Геннадий Удовенко"), sorvat=cue("может сорвать"), opiraetsya=cue("опирается на заявление"),
    otvet3=pstart(8), sokolov=cue("Максим Соколов"), kapitul=cue("капитуляцию в Чечне"),
    netotv=pstart(9), trebov=pstart(10), sekretar=cue("От секретаря"), shest=cue("через шесть дней"),
)
OK_SV = okno((31.0, 37.0), (43.6, 46.2))
OK_GS = okno((30.0, 48.0), (41.5, 48.0))

def s_title(t):
    img = bg_dark(); k = C.seg(t, 0.0, 0.6) * (1 - C.seg(t, T["okt"] + 0.4, T["okt"] + 1.0))
    return C.over(img, act_card(t, k, "3", "Требование", "ступень третья · октябрь 1996 года")).convert("RGB")

def letter(t, k, kz, kp, x0=W // 2 - 60, y0=140, pw=900, ph=800):
    """лист открытого письма: заголовок и подпись — известны, тело — условные строки"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); kk = C.smoother(k)
    sh, pad = C.shadow_box((pw * SS, ph * SS), blur=26 * SS, a=int(160 * kk)); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 8 * SS)
    lay.alpha_composite(C.alpha(sheet(pw * SS, ph * SS, 61).convert("RGBA"), kk), (x0 * SS, y0 * SS)); a = int(255 * kk)
    C.tracked(d, (x0 + 60) * SS, (y0 + 80) * SS, "ОТКРЫТОЕ ПИСЬМО · «ФЛАГ РОДИНЫ» · 5 ОКТЯБРЯ 1996", C.font("head_r", 24 * SS), (90, 84, 76, a), 0.22)
    for i, ln in enumerate(["Севастополь —", "российский город"]):
        C.tracked(d, (x0 + 60) * SS, (y0 + 170 + i * 70) * SS, ln, C.font("serif_b", 58 * SS), C.INK + (int(255 * C.smoother(C.clamp(kz * 2 - i)) * kk),), 0.0)
    doc_lines(d, x0 + 60, y0 + 330, pw - 120, 14, kk * 0.85, seed=14)
    C.tracked(d, (x0 + pw - 60) * SS, (y0 + ph - 60) * SS, "Александр Лебедь", C.font("serif_i", 44 * SS), C.INK + (int(255 * C.smoother(kp)),), 0.0, "rs")
    return C.done(lay)

def s_okt(t):
    layers = []
    if t < T["flag"] - 0.6:
        img = map_base(OK_SV); k = C.seg(t, T["okt"] + 0.4, T["okt"] + 1.0); img = C.fade(img, k)
        layers.append(K.date_tag("5 ОКТЯБРЯ 1996", k, sub="карта условная"))
        layers.append(map_points(t, OK_SV, [("Севастополь", 33.52, 44.6, T["sevast"], "r")], px=34))
    else:
        img = bg_dark()
        layers.append(letter(t, C.seg(t, T["flag"] - 0.6, T["flag"]), C.seg(t, T["zagol"], T["zagol"] + 1.0), C.seg(t, T["podpis"], T["podpis"] + 0.8)))
        layers.append(label(["ГАЗЕТА ЧЕРНОМОРСКОГО ФЛОТА", "«ФЛАГ РОДИНЫ»", "", "Севастополь,", "5 октября 1996"], C.seg(t, T["flag"], T["flag"] + 0.5), SAFE_X, 300, px=24, track=0.16, lead=1.3))
        layers.append(label(["ЧЕРЕЗ 5 ДНЕЙ —", "перепечатка", "в «Крымской правде»"], C.seg(t, T["pravda"] - 1.4, T["pravda"] - 0.9), SAFE_X, 760, px=24, track=0.16, lead=1.3))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_chestno(t):
    img = bg_dark()
    layers = [label(["СРАЗУ ЧЕСТНО"], C.seg(t, T["chestno"], T["chestno"] + 0.4), SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1)]
    layers.append(strike_lines([("ПОЛНОГО ТЕКСТА ПИСЬМА — НЕ НАШЛИ", T["netteksta"], None), ("ЗНАЕМ ПО ПЕРЕСКАЗАМ ТОЙ ОСЕНИ", T["pereskaz"], None)], t, SAFE_X + 60, 260, px=36, step=64))
    kd = C.seg(t, T["dovod"], T["dovod"] + 0.6)
    if kd > 0:
        layers.append(label(["ДОВОД ПИСЬМА:"], kd, SAFE_X + 60, 440, px=28, track=0.26))
        lay = C.layer(); d = ImageDraw.Draw(lay); y = 560 * SS; xa, xb = (SAFE_X + 60) * SS, (SAFE_X + 1000) * SS
        d.line([(xa, y), (xa + (xb - xa) * C.out_cubic(kd), y)], fill=C.GREY2 + (255,), width=3 * SS)
        for frac, d1, d2, t0 in ((0.08, "1954", "Крым передан Украине", T["peredali"]), (0.5, "СЕВАСТОПОЛЬ", "передача не коснулась — по доводу письма", T["nekosn"]), (0.92, "СТАТУС", "«российского не терял»", T["statusa"])):
            kk = C.seg(t, t0, t0 + 0.5)
            if kk <= 0: continue
            x = xa + (xb - xa) * frac
            d.rectangle([x - 2 * SS, y - 18 * SS * kk, x + 2 * SS, y + 18 * SS * kk], fill=C.WHITE + (255,))
            C.tracked(d, x, y - 36 * SS, d1, C.font("head_r", 30 * SS), C.WHITE + (int(255 * kk),), 0.14, "ms")
            for i, ln in enumerate(C.wrap(d2, "head_l", 22, 300)): C.tracked(d, x, y + (50 + i * 28) * SS, ln.upper(), C.font("head_l", 22 * SS), C.GREY + (int(255 * kk),), 0.12, "ms")
        layers.append(C.done(lay))
    layers.append(label(["А ВЫВОД ПРИВОДИТ «КОММЕРСАНТЪ»"], C.seg(t, T["vyvod"], T["vyvod"] + 0.5), SAFE_X + 60, 800, px=32, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_q(t):
    img = bg_dark()
    layers = [quote_card(t, C.seg(t, T["q"] - 0.3, T["q"] + 0.6), "«…следует поставить вопрос о наличии территориального спора между Россией и Украиной»", "«КОММЕРСАНТЪ», 12 ОКТЯБРЯ 1996 · ВЫВОД ПИСЬМА", who="", y=420, maxw=1500, px=52), mini_ladder(t, 1.0, 3)]
    return C.over(img, *layers).convert("RGB")

def s_glavnoe(t):
    img = bg_dark()
    layers = [label(["ЧЕГО В ЭТИХ ПЕРЕСКАЗАХ НЕТ"], C.seg(t, T["glavnoe"], T["glavnoe"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    lay = C.layer(); d = ImageDraw.Draw(lay)
    for i, (word, t0) in enumerate((("ВОЙСКА", T["netvoysk"]), ("СИЛА", T["netsily"]))):
        k = C.seg(t, t0, t0 + 0.5)
        if k <= 0: continue
        x = (SAFE_X + 60) * SS; y = (300 + i * 110) * SS; a = int(255 * C.smoother(k))
        C.tracked(d, x, y, "0", C.font("head", 84 * SS), C.RED + (a,), 0.0); C.tracked(d, x + 90 * SS, y, word, C.font("head_r", 64 * SS), C.WHITE + (a,), 0.1)
    layers.append(C.done(lay))
    kd = C.seg(t, T["dudvoyska"], T["dudvoyska"] + 0.6); ks = C.seg(t, T["status"], T["status"] + 0.6)
    sc = 0.3; pos = (W - SAFE_X - 560, 330)
    layers.append(frame_window(tape(still(2, last=True), t, 0.6), kd, sc, pos, 0.25))
    layers.append(label(["ДУДАЕВ — О ВОЙСКАХ"], kd, pos[0] + FW * sc / 2 + 30, 330, px=30, kind="head_r", color=C.WHITE, track=0.18))
    layers.append(label(["ПИСЬМО — О СТАТУСЕ ГОРОДА"], ks, pos[0] - FW * sc / 2, 560, px=30, kind="head_r", color=C.WHITE, track=0.18))
    layers.append(label(["спор для юристов и дипломатов"], C.seg(t, T["yuristy"], T["yuristy"] + 0.5), pos[0] - FW * sc / 2, 610, px=28, kind="serif_i", track=0.0))
    layers.append(quote_card(t, C.seg(t, T["rychag"] - 1.2, T["rychag"] - 0.6), "письмо — рычаг в торге о флоте: признайте, что спор есть, и будет о чём торговаться", "ПО МНЕНИЮ А. МАЛЫГИНА", who="", x=SAFE_X + 60, y=760, maxw=1100, px=34))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_ogov(t):
    img = bg_dark()
    layers = [label(["И ЕЩЁ ОДНА ОГОВОРКА"], C.seg(t, T["ogov"], T["ogov"] + 0.4), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    layers.append(strike_lines([("11 ОКТЯБРЯ 1996 · СВОДКА OMRI", T["omri"] - 1.2, None), ("ПРЕСС-СЛУЖБА ЛЕБЕДЯ: ПОДЛИННОСТЬ ПИСЬМА НЕ КОММЕНТИРУЕТ", T["nekomm"] - 1.4, None), ("ПОДТВЕРДИЛ ЛИ АВТОРСТВО ПОЗЖЕ — НЕ НАШЛИ", T["nenashli"] - 0.5, None)], t, SAFE_X + 60, 300, px=34, step=80))
    layers.append(label(["ПОЭТОМУ ГОВОРИМ ТОЧНО:"], C.seg(t, T["tochno"], T["tochno"] + 0.5), SAFE_X + 60, 640, px=28, track=0.26))
    layers.append(label(["ПИСЬМО ЗА ПОДПИСЬЮ ЛЕБЕДЯ"], C.seg(t, T["tochno"] + 1.0, T["tochno"] + 1.5), SAFE_X + 60, 740, px=64, kind="head", color=C.WHITE, track=0.08))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_nedel(t):
    img = map_base(OK_GS); k = C.seg(t, T["nedel"], T["nedel"] + 0.6); img = C.fade(img, k)
    layers = [K.date_tag("ОСЕНЬ 1996", k, sub="карта условная")]
    layers.append(map_points(t, OK_GS, [("Хасавюрт · 31 августа", 46.58, 43.25, T["nedel"] + 0.3, "b"), ("Севастополь · 5 октября", 33.52, 44.6, T["nedel"] + 0.6, "t")], px=28))
    layers.append(label(["5 НЕДЕЛЬ МЕЖДУ МИРОМ В ЧЕЧНЕ И ПИСЬМОМ"], k, SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(label(["выглядит так, будто Дудаев был прав: закончили там — взялись здесь"], C.seg(t, T["vyglyadit"], T["vyglyadit"] + 0.5), SAFE_X, SAFE_Y + 120, px=28, kind="serif_i", track=0.0))
    layers.append(label(["СОВПАДЕНИЕ ПО ВРЕМЕНИ ОБЩЕГО ПЛАНА НЕ ДОКАЗЫВАЕТ"], C.seg(t, T["sovpad"], T["sovpad"] + 0.5), SAFE_X, SAFE_Y + 180, px=28, color=C.GREY, track=0.2))
    kv = C.seg(t, T["neposhli"] - 1.5, T["neposhli"]); kp = C.seg(t, T["poshlo"], T["poshlo"] + 1.2)
    if kv > 0:
        layers.append(K.line_layer([(46.58, 43.25), (42.0, 44.4), (38.0, 45.0), (34.0, 44.7)], C.out_cubic(kv), OK_GS, width=6, dash=(20, 16)))
        layers.append(strike_lines([("ВОЙСКА — НЕ ПОШЛИ", T["neposhli"] - 1.5, T["neposhli"])], t, SAFE_X, H - SAFE_Y - 120, px=44))
    if kp > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); x0, y0 = OK_GS.xy(33.52, 44.6); x0, y0 = (x0 + 190) * SS, (y0 - 40) * SS; dw, dh = 90 * SS, 115 * SS
        yy = y0 - (1 - C.out_cubic(kp)) * 200 * SS
        d.rectangle([x0 - dw / 2, yy - dh, x0 + dw / 2, yy], fill=C.PAPER + (int(240 * kp),))
        for j in range(6): d.rectangle([x0 - dw / 2 + 12 * SS, yy - dh + (18 + j * 15) * SS, x0 + dw / 2 - 12 * SS - (14 * SS if j == 5 else 0), yy - dh + (18 + j * 15 + 5) * SS], fill=(120, 112, 100, int(240 * kp)))
        layers.append(C.done(lay))
        layers.append(label(["ПОШЛО ПИСЬМО"], kp, SAFE_X, H - SAFE_Y - 50, px=44, kind="head", color=C.WHITE, track=0.1))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

SHEETS = [("МОСКВА", "11 октября 1996"), ("КИЕВ", "октябрь 1996"), ("МОСКВА · ПРЕССА", "«Коммерсантъ»")]
def sheets(t, lit):
    """три листа — Москва, Киев, Москва; lit — сколько активны"""
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); pw, ph = 500, 300
    for i, (city, date) in enumerate(SHEETS):
        x0 = SAFE_X + 40 + i * (pw + 100); y0 = 180; on = i < lit; a = 255 if on else 90
        lay.alpha_composite(C.alpha(sheet(pw * SS, ph * SS, 71 + i).convert("RGBA"), a / 255), (x0 * SS, y0 * SS))
        C.tracked(d, (x0 + 30) * SS, (y0 + 50) * SS, city, C.font("head_r", 30 * SS), (90, 84, 76, a), 0.22)
        C.tracked(d, (x0 + 30) * SS, (y0 + 86) * SS, date.upper(), C.font("head_l", 22 * SS), (110, 100, 90, a), 0.2)
        doc_lines(d, x0 + 30, y0 + 120, pw - 60, 6, a / 255 * 0.8, seed=20 + i)
        if on and i == lit - 1:
            d.rectangle([x0 * SS, (y0 + ph - 6) * SS, (x0 + pw) * SS, (y0 + ph) * SS], fill=C.RED + (255,))
    return C.done(lay)

def s_otvety(t):
    img = bg_dark(); layers = []
    kt = C.seg(t, T["tri"], T["tri"] + 0.5) * (1 - C.seg(t, T["otvet1"] + 1.0, T["otvet1"] + 1.5))
    layers.append(label(["ТРИ ОТВЕТА"], kt, W / 2, H / 2 + 20, px=100, kind="head", color=C.WHITE, anchor="ms", track=0.12))
    if t < T["otvet1"] + 1.0:
        return C.over(img, *layers, mini_ladder(t, 1.0, 3)).convert("RGB")
    lit = 1 if t < T["otvet2"] else (2 if t < T["otvet3"] else 3)
    layers.append(C.alpha(sheets(t, lit), C.seg(t, T["otvet1"] + 1.0, T["otvet1"] + 1.6)))
    if lit == 1:
        layers.append(name_card(t, C.seg(t, T["krylov"] - 0.3, T["krylov"] + 0.3), "Сергей Крылов", "заместитель министра иностранных дел России · 11 октября", y=600, px=48))
        layers.append(label(["Россия признаёт Севастополь украинским городом", "и поднимать этот вопрос перед Киевом не намерена"], C.seg(t, T["priznaet"], T["priznaet"] + 0.5), SAFE_X + 60, 700, px=32, kind="serif", color=C.WHITE, track=0.0, lead=1.3))
        layers.append(label(["«Коммерсантъ»: МИД поспешил откреститься от претензий генерала"], C.seg(t, T["kommers1"], T["kommers1"] + 0.5), SAFE_X + 60, 820, px=28, kind="serif_i", track=0.0))
    elif lit == 2:
        layers.append(name_card(t, C.seg(t, T["udovenko"] - 0.3, T["udovenko"] + 0.3), "Геннадий Удовенко", "министр иностранных дел Украины", y=600, px=48))
        layers.append(label(["такое письмо может сорвать переговоры о флоте"], C.seg(t, T["sorvat"] - 0.6, T["sorvat"]), SAFE_X + 60, 700, px=32, kind="serif", color=C.WHITE, track=0.0))
        layers.append(label(["и опирается на заявление Крылова"], C.seg(t, T["opiraetsya"], T["opiraetsya"] + 0.5), SAFE_X + 60, 760, px=28, kind="serif_i", track=0.0))
    else:
        layers.append(name_card(t, C.seg(t, T["sokolov"] - 0.3, T["sokolov"] + 0.3), "Максим Соколов", "обозреватель «Коммерсанта»", y=600, px=48))
        layers.append(label(["генерал, только что подписавший, по его выражению, капитуляцию в Чечне,", "берётся за территориальный спор с Украиной"], C.seg(t, T["kapitul"] - 1.8, T["kapitul"] - 1.2), SAFE_X + 60, 700, px=30, kind="serif_i", color=C.WHITE, track=0.0, lead=1.3))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_netotv(t):
    img = bg_dark(); k = C.seg(t, T["netotv"], T["netotv"] + 0.5)
    lay = C.layer(); d = ImageDraw.Draw(lay)
    for i, city in enumerate(("СИМФЕРОПОЛЬ", "СЕВАСТОПОЛЬ")):
        x0 = W / 2 - 560 + i * 620; y0 = 300; pw, ph = 500, 300; a = int(120 * C.smoother(k))
        for xx in range(int(x0), int(x0 + pw), 14): d.line([(xx * SS, y0 * SS), ((xx + 7) * SS, y0 * SS)], fill=C.GREY2 + (a,), width=2 * SS); d.line([(xx * SS, (y0 + ph) * SS), ((xx + 7) * SS, (y0 + ph) * SS)], fill=C.GREY2 + (a,), width=2 * SS)
        for yy in range(int(y0), int(y0 + ph), 14): d.line([(x0 * SS, yy * SS), (x0 * SS, (yy + 7) * SS)], fill=C.GREY2 + (a,), width=2 * SS); d.line([((x0 + pw) * SS, yy * SS), ((x0 + pw) * SS, (yy + 7) * SS)], fill=C.GREY2 + (a,), width=2 * SS)
        C.tracked(d, (x0 + pw / 2) * SS, (y0 + ph / 2 + 30) * SS, "?", C.font("head", 100 * SS), C.GREY2 + (int(255 * k),), 0.0, "ms")
        C.tracked(d, (x0 + pw / 2) * SS, (y0 + ph + 60) * SS, city, C.font("head_r", 30 * SS), C.GREY + (int(255 * k),), 0.2, "ms")
    layers = [C.done(lay), label(["ОТВЕТОВ НА САМО ПИСЬМО МЫ НЕ НАШЛИ"], k, W / 2, 780, px=36, kind="head_r", color=C.WHITE, anchor="ms", track=0.16), mini_ladder(t, 1.0, 3)]
    return C.over(img, *layers).convert("RGB")

def s_trebov(t):
    img = bg_dark(); k = C.seg(t, T["trebov"], T["trebov"] + 0.8)
    layers = [ladder(t, k, docs=[(0, "ЯНВАРЬ 1995 · СИМФЕРОПОЛЬ"), (1, "АПРЕЛЬ 1995 · МОСКВА · МИНИСТР")], lit=3, new_doc=(2, "ОКТЯБРЬ 1996 · ПИСЬМО"), t_new=T["trebov"] + 0.4)]
    layers.append(label(["ТРЕБОВАНИЕ ПРОЗВУЧАЛО"], k, SAFE_X, SAFE_Y + 70, px=36, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(label(["от секретаря Совета безопасности"], C.seg(t, T["sekretar"], T["sekretar"] + 0.5), SAFE_X, SAFE_Y + 120, px=28, kind="serif_i", track=0.0))
    layers.append(label(["ЧЕРЕЗ 6 ДНЕЙ — ОТКАЗАЛОСЬ СОБСТВЕННОЕ МИНИСТЕРСТВО"], C.seg(t, T["shest"], T["shest"] + 0.5), SAFE_X, SAFE_Y + 180, px=30, kind="head_r", color=C.WHITE, track=0.18))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["okt"] + 0.4: img = s_title(t)
    elif t < T["chestno"]: img = s_okt(t)
    elif t < T["q"]: img = s_chestno(t)
    elif t < T["glavnoe"]: img = s_q(t)
    elif t < T["ogov"]: img = s_glavnoe(t)
    elif t < T["nedel"]: img = s_ogov(t)
    elif t < T["tri"]: img = s_nedel(t)
    elif t < T["netotv"]: img = s_otvety(t)
    elif t < T["trebov"]: img = s_netotv(t)
    else: img = s_trebov(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("thud.mp3", 0.3, 0.3), ("whoosh.mp3", T["okt"] + 0.4, 0.3), ("tick.mp3", T["sevast"], 0.25), ("swoosh.mp3", T["flag"] - 0.6, 0.3), ("scribble.mp3", T["podpis"], 0.3),
       ("click.mp3", T["pravda"] - 1.4, 0.25), ("swoosh.mp3", T["chestno"], 0.3), ("tick.mp3", T["netteksta"], 0.25), ("tick.mp3", T["peredali"], 0.2), ("tick.mp3", T["nekosn"], 0.2),
       ("tick.mp3", T["statusa"], 0.2), ("swoosh.mp3", T["q"] - 0.3, 0.3), ("whoosh.mp3", T["glavnoe"], 0.3), ("thud.mp3", T["netvoysk"], 0.3), ("thud.mp3", T["netsily"], 0.3),
       ("click.mp3", T["dudvoyska"], 0.25), ("swoosh.mp3", T["ogov"], 0.3), ("thud.mp3", T["tochno"] + 1.0, 0.35), ("whoosh.mp3", T["nedel"], 0.3), ("tick.mp3", T["neposhli"], 0.3),
       ("swoosh.mp3", T["poshlo"], 0.3), ("thud.mp3", T["tri"], 0.3), ("click.mp3", T["otvet1"] + 1.0, 0.25), ("click.mp3", T["otvet2"], 0.25), ("click.mp3", T["otvet3"], 0.25),
       ("tick.mp3", T["netotv"], 0.3), ("whoosh.mp3", T["trebov"], 0.3), ("thud.mp3", T["trebov"] + 0.9, 0.3), ("tick.mp3", T["shest"], 0.3)]

if __name__ == "__main__":
    run(frame, SFX, "tense.mp3", music_start=60.0)
