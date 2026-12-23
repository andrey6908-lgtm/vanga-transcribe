#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К8 (17:33,4–20:24,9): 17 октября 1996 — отставка Лебедя и проверка связи с письмом; Генерал ушёл. Требование осталось: Лужков, закон Думы,
Совет Федерации 110:14, заявление № 405-СФ, «за столом переговоров», комиссия и проект, Дума 408:5, май 1997."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K8")
from f5 import *
import core as C
import karta as K

T = dict(
    snim=pstart(0), tv=cue("по телевидению"), dvenadcat=cue("Двенадцать дней"), chetyre=cue("неполных четыре месяца"), soblazn=cue("Соблазн связать"), ubrali=cue("и убрали"),
    prover=pstart(1), prichiny=cue("Ельцин называет причины"), soglas=cue("без согласования"), raskal=cue("раскалывает команду"), gonka=cue("предвыборную гонку"), korzh=cue("Коржаковым"),
    lebedpk=cue("Лебедь в тот же день"), chubais=cue("интриги Чубайса"), dokchech=cue("документы по Чечне"), nitot=cue("О Севастополе не говорит"), mashadov=cue("Масхадов скажет"),
    spor=cue("Спор шёл о Чечне"), svyazi=cue("Связи между письмом"), neprovodim=cue("Поэтому её и не проводим"),
    ushel=pstart(2), neodin=cue("не в одном генерале"), rastet=cue("а требование растёт"), luzhkov=cue("Лужков и ещё"), duma=cue("Дума принимает закон"), otklon=cue("президент этот закон отклоняет"),
    sf=pstart(3), palata=cue("верхняя палата"), prinyato=cue("принято заявление"), sto=cue("Сто десять голосов"),
    q=pstart(4), nepismo=pstart(5), vyshe=cue("Выше этого"), zapisano=cue("И вот что записано"), zastolom=cue("за столом переговоров"), gromkiy=cue("Самый громкий"),
    komissiya=pstart(6), devyat=cue("девятого декабря"), neprinyala=cue("так и не приняла"),
    duma2=pstart(7), chetyresta=cue("четырьмястами"), aprel97=cue("А в апреле"),
    polgoda=pstart(8), seli=cue("за стол сели"), may28=cue("Двадцать восьмого мая"), may31=cue("тридцать первого"), arenda=cue("на правах аренды"),
)
OK_SV = okno((31.0, 37.0), (43.6, 46.2))

def s_title(t):
    img = bg_dark(); k = C.seg(t, 0.0, 0.6) * (1 - C.seg(t, T["snim"] + 0.4, T["snim"] + 1.0))
    return C.over(img, act_card(t, k, "17", "Отставка", "17 октября 1996 года")).convert("RGB")

def timeline(t, k, year, marks, y=300, xa=SAFE_X + 60, xb=W - SAFE_X - 60, wrapw=250):
    """marks = [(frac, дата, что, t_show, красный?)]"""
    lay = C.layer(); d = ImageDraw.Draw(lay); yy = y * SS; XA, XB = xa * SS, xb * SS
    d.line([(XA, yy), (XA + (XB - XA) * C.out_cubic(k), yy)], fill=C.GREY2 + (255,), width=3 * SS)
    C.tracked(d, XA, yy - 90 * SS, year, C.font("head", 40 * SS), C.WHITE + (int(255 * k),), 0.08)
    for frac, d1, d2, t0, red in marks:
        kk = C.seg(t, t0, t0 + 0.5)
        if kk <= 0: continue
        x = XA + (XB - XA) * frac; col = C.RED if red else C.WHITE
        d.rectangle([x - 2 * SS, yy - 20 * SS * kk, x + 2 * SS, yy + 20 * SS * kk], fill=col + (255,))
        C.tracked(d, x, yy - 40 * SS, d1, C.font("head_r", 30 * SS), col + (int(255 * kk),), 0.14, "ms")
        for i, ln in enumerate(C.wrap(d2, "head_l", 24, wrapw)): C.tracked(d, x, yy + (56 + i * 30) * SS, ln.upper(), C.font("head_l", 24 * SS), C.GREY + (int(255 * kk),), 0.12, "ms")
    return C.done(lay)

def s_snim(t):
    img = bg_dark(); k = C.seg(t, T["snim"] + 0.4, T["snim"] + 1.2)
    layers = [timeline(t, k, "ОКТЯБРЬ 1996", [(0.12, "5 ОКТЯБРЯ", "письмо о Севастополе", T["snim"] + 0.5, False), (0.42, "11 ОКТЯБРЯ", "МИД отказался от претензий", T["snim"] + 0.9, False), (0.74, "17 ОКТЯБРЯ", "Ельцин объявляет об отставке Лебедя по телевидению", T["tv"], True)])]
    kd = C.seg(t, T["dvenadcat"], T["dvenadcat"] + 1.0)
    if kd > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); xa = (SAFE_X + 60) * SS; xb = (W - SAFE_X - 60) * SS; x1 = xa + (xb - xa) * 0.12; x2 = xa + (xb - xa) * 0.74; y = 440 * SS
        d.line([(x1, y), (x1 + (x2 - x1) * C.out_cubic(kd), y)], fill=C.RED + (255,), width=3 * SS)
        C.tracked(d, (x1 + x2) / 2, y + 60 * SS, "%d ДНЕЙ ПОСЛЕ ПИСЬМА" % int(round(12 * C.out_expo(kd))), C.font("head", 48 * SS), C.RED + (255,), 0.06, "ms")
        layers.append(C.done(lay))
    layers.append(label(["В СОВЕТЕ БЕЗОПАСНОСТИ — НЕПОЛНЫХ 4 МЕСЯЦА"], C.seg(t, T["chetyre"] - 1.2, T["chetyre"] - 0.7), SAFE_X + 60, 640, px=34, kind="head_r", color=C.WHITE, track=0.18))
    ks = C.seg(t, T["soblazn"], T["soblazn"] + 0.6)
    layers.append(label(["СОБЛАЗН СВЯЗАТЬ ОДНО С ДРУГИМ:"], ks, SAFE_X + 60, 760, px=28, track=0.26))
    layers.append(label(["ЗАГОВОРИЛ О СЕВАСТОПОЛЕ — И УБРАЛИ"], C.seg(t, T["ubrali"] - 1.4, T["ubrali"] - 0.8), SAFE_X + 60, 840, px=52, kind="head", color=C.WHITE, track=0.08))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_prover(t):
    img = bg_dark()
    layers = [label(["ПРОВЕРЯЕМ"], C.seg(t, T["prover"], T["prover"] + 0.4), SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1)]
    if t < T["mashadov"] - 0.5:
        layers.append(label(["ЕЛЬЦИН · ТЕЛЕОБРАЩЕНИЕ 17 ОКТЯБРЯ"], C.seg(t, T["prichiny"], T["prichiny"] + 0.5), SAFE_X + 60, 240, px=26, track=0.26))
        layers.append(strike_lines([("ДЕЙСТВУЕТ БЕЗ СОГЛАСОВАНИЯ С ПРЕЗИДЕНТОМ", T["soglas"], None), ("РАСКАЛЫВАЕТ КОМАНДУ", T["raskal"], None), ("ВЕДЁТ СЕБЯ КАК В ПРЕДВЫБОРНОЙ ГОНКЕ", T["gonka"] - 0.8, None), ("СОЮЗ С КОРЖАКОВЫМ", T["korzh"] - 0.6, None)], t, SAFE_X + 60, 310, px=32, step=56))
        layers.append(label(["ЛЕБЕДЬ · ПРЕСС-КОНФЕРЕНЦИЯ В ТОТ ЖЕ ДЕНЬ"], C.seg(t, T["lebedpk"], T["lebedpk"] + 0.5), W / 2 + 60, 240, px=26, track=0.26))
        layers.append(strike_lines([("ИНТРИГИ ЧУБАЙСА", T["chubais"], None), ("ДОКУМЕНТЫ ПО ЧЕЧНЕ", T["dokchech"], None)], t, W / 2 + 60, 310, px=32, step=56))
        kn = C.seg(t, T["nitot"], T["nitot"] + 0.6)
        if kn > 0:
            lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * kn); x = (SAFE_X + 60) * SS; y = 640 * SS
            C.tracked(d, x, y, "0", C.font("head", 96 * SS), C.RED + (a,), 0.0); C.tracked(d, x + 100 * SS, y, "СЕВАСТОПОЛЬ — НИ У ТОГО, НИ У ДРУГОГО", C.font("head_r", 44 * SS), C.WHITE + (a,), 0.1)
            layers.append(C.done(lay))
    else:
        layers.append(name_card(t, C.seg(t, T["mashadov"] - 0.5, T["mashadov"] + 0.1), "Аслан Масхадов", "командующий чеченскими силами · через два дня", y=300, px=54))
        layers.append(label(["«отставка Лебедя ставит под угрозу весь мирный процесс»"], C.seg(t, T["mashadov"] + 0.4, T["mashadov"] + 0.9), SAFE_X + 60, 420, px=32, kind="serif_i", color=C.WHITE, track=0.0))
        layers.append(strike_lines([("СПОР ШЁЛ О ЧЕЧНЕ И О ВЛАСТИ", T["spor"], None), ("СВЯЗЬ ПИСЬМА И ОТСТАВКИ — НЕ НАШЛИ", T["svyazi"], None)], t, SAFE_X + 60, 580, px=40, step=90))
        layers.append(strike_lines([("ЗАГОВОРИЛ О СЕВАСТОПОЛЕ — И УБРАЛИ", T["neprovodim"] - 0.3, T["neprovodim"] + 0.1)], t, SAFE_X + 60, 820, px=40))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_ushel(t):
    img = bg_dark()
    kt = C.seg(t, T["ushel"] - 1.8, T["ushel"] - 1.2) * (1 - C.seg(t, T["neodin"], T["neodin"] + 0.5))
    layers = [label(["ГЕНЕРАЛ УШЁЛ.", "ТРЕБОВАНИЕ ОСТАЛОСЬ"], kt, W / 2, H / 2 - 20, px=72, kind="head", color=C.WHITE, anchor="ms", track=0.1, lead=1.25)]
    k = C.seg(t, T["neodin"], T["neodin"] + 1.0)
    if k > 0:
        layers.append(timeline(t, k, "ОСЕНЬ 1996", [(0.08, "17 ОКТЯБРЯ", "Лебедя в Кремле нет", T["neodin"] + 0.3, False), (0.36, "21 ОКТЯБРЯ", "Лужков и другие: открытое письмо Ельцину, Черномырдину и парламенту", T["luzhkov"], False),
                                                      (0.64, "24 ОКТЯБРЯ", "Дума: закон о прекращении раздела Черноморского флота", T["duma"], False), (0.92, "НОЯБРЬ", "президент закон отклоняет · по севастопольской прессе", T["otklon"] - 1.0, True)], y=420))
        layers.append(label(["ТРЕБОВАНИЕ РАСТЁТ"], C.seg(t, T["rastet"], T["rastet"] + 0.5), SAFE_X, SAFE_Y + 70, px=40, kind="head", color=C.WHITE, track=0.1))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_sf(t):
    ph = foto("sovfed_01.jpg"); k = C.seg(t, T["sf"], T["sf"] + 0.6)
    img = bottom_shade(C.fade(C.kb(ph, t - T["sf"], 0.04, 0.5, 0.4), 0.3 + 0.7 * k))
    layers = [C.caption("Москва · здание Совета Федерации", "фото 2017 года, Mr Savva, CC BY-SA 4.0 · Викисклад", None, k=C.seg(t, T["sf"] + 0.4, T["sf"] + 1.0)), K.date_tag("5 ДЕКАБРЯ 1996", k, sub="Совет Федерации · верхняя палата")]
    layers.append(label(["ПО ПРЕДЛОЖЕНИЮ ЮРИЯ ЛУЖКОВА —", "ЗАЯВЛЕНИЕ О СТАТУСЕ СЕВАСТОПОЛЯ"], C.seg(t, T["prinyato"] - 1.5, T["prinyato"] - 1.0), SAFE_X, SAFE_Y + 70, px=28, kind="head_r", color=C.WHITE, track=0.18, lead=1.3))
    ks = C.seg(t, T["sto"], T["sto"] + 1.2)
    if ks > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.clamp(ks * 3)); x = SAFE_X * SS; y = 700 * SS
        n1 = int(round(110 * C.out_expo(ks))); n2 = int(round(14 * C.out_expo(ks)))
        C.tracked(d, x, y, str(n1), C.font("head", 200 * SS), C.RED + (a,), 0.02); w1 = C.text_w(d, str(n1), C.font("head", 200 * SS), 0.02)
        C.tracked(d, x + w1 + 30 * SS, y, ":", C.font("head_l", 160 * SS), C.WHITE + (a,), 0.0)
        C.tracked(d, x + w1 + 110 * SS, y, str(n2), C.font("head", 200 * SS), C.WHITE + (a,), 0.02)
        C.tracked(d, x, y + 60 * SS, "ГОЛОСОВ ЗА И ПРОТИВ", C.font("head_l", 30 * SS), C.GREY + (a,), 0.3)
        layers.append(C.done(lay))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def statement_page(t, k, hl1, hl2):
    """страница заявления № 405-СФ: шапка — факт, тело — условные строки, две подсвеченные цитаты"""
    if k <= 0: return None
    pw, ph = 1240, 880; x0, y0 = (W - pw) // 2, 70
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); kk = C.smoother(k)
    sh, pad = C.shadow_box((pw * SS, ph * SS), blur=26 * SS, a=int(160 * kk)); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 8 * SS)
    lay.alpha_composite(C.alpha(sheet(pw * SS, ph * SS, 81).convert("RGBA"), kk), (x0 * SS, y0 * SS)); a = int(255 * kk)
    C.tracked(d, (x0 + pw / 2) * SS, (y0 + 80) * SS, "СОВЕТ ФЕДЕРАЦИИ ФЕДЕРАЛЬНОГО СОБРАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", C.font("head_r", 24 * SS), (90, 84, 76, a), 0.22, "ms")
    C.tracked(d, (x0 + pw / 2) * SS, (y0 + 150) * SS, "ЗАЯВЛЕНИЕ", C.font("serif_b", 44 * SS), C.INK + (a,), 0.1, "ms")
    C.tracked(d, (x0 + pw / 2) * SS, (y0 + 195) * SS, "о статусе города Севастополя · 5 декабря 1996 года · № 405-СФ", C.font("serif_i", 28 * SS), C.INK + (a,), 0.0, "ms")
    doc_lines(d, x0 + 70, y0 + 250, pw - 140, 5, kk * 0.8, seed=31)
    fq = C.font("serif", 32 * SS)
    for i, (q, kq, yq) in enumerate(((hl1, "«Украинская Сторона вопреки объективным реальностям не желает обсуждать на переговорах вопрос о российском статусе города Севастополя»", 400), (hl2, "…разногласия должны быть разрешены за столом переговоров", 640))):
        kq_, text, yq_ = q, kq, yq
        lines = C.wrap(text, "serif", 32, pw - 140)
        if kq_ > 0:
            d.rectangle([(x0 + 56) * SS, (yq_ - 40) * SS, (x0 + pw - 56) * SS, (yq_ - 40 + len(lines) * 44 + 24) * SS], fill=(236, 229, 213, int(235 * kq_)))
        for j, ln in enumerate(lines): C.tracked(d, (x0 + 70) * SS, (yq_ + j * 44) * SS, ln, fq, C.INK + (a,), 0.0)
        if kq_ > 0:
            tw = C.text_w(d, lines[-1], fq); yy = (yq_ + (len(lines) - 1) * 44 + 10) * SS
            d.line([((x0 + 70) * SS, yy), ((x0 + 70) * SS + tw * C.out_cubic(kq_), yy)], fill=C.RED + (255,), width=4 * SS)
    doc_lines(d, x0 + 70, y0 + 760, pw - 140, 4, kk * 0.8, seed=32)
    return C.done(lay)

def s_q(t):
    img = bg_dark()
    layers = [statement_page(t, C.seg(t, T["q"] - 0.4, T["q"] + 0.2), C.seg(t, T["q"], T["q"] + 1.0), C.seg(t, T["zastolom"] - 1.5, T["zastolom"] - 0.5))]
    layers.append(C.caption("Заявление Совета Федерации № 405-СФ", "5 декабря 1996 года · текст по копии", None, k=C.seg(t, T["q"], T["q"] + 0.5), y=1000))
    if t >= T["nepismo"]:
        layers.append(label(["НЕ ПИСЬМО", "ОДНОГО ЧЕЛОВЕКА —", "ПАЛАТА", "ПАРЛАМЕНТА"], C.seg(t, T["nepismo"], T["nepismo"] + 0.5), SAFE_X, 300, px=24, kind="head_r", color=C.WHITE, track=0.16, lead=1.3))
        layers.append(label(["ЗА СТОЛ,", "А НЕ", "К ОРУЖИЮ"], C.seg(t, T["gromkiy"] + 1.8, T["gromkiy"] + 2.3), W - SAFE_X, 300, px=30, kind="head", color=C.WHITE, anchor="rs", track=0.12, lead=1.25))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_komissiya(t):
    img = bg_dark()
    layers = [label(["В ТОТ ЖЕ ДЕНЬ И ЧЕТЫРЕ ДНЯ СПУСТЯ"], C.seg(t, T["komissiya"], T["komissiya"] + 0.4), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    layers.append(strike_lines([("5 ДЕКАБРЯ · СОВЕТ ФЕДЕРАЦИИ: КОМИССИЯ ПО ПРАВОВОМУ СТАТУСУ ГОРОДА", T["komissiya"] + 0.5, None), ("9 ДЕКАБРЯ · ДУМСКИЙ КОМИТЕТ: ПРОЕКТ О РОССИЙСКОМ СТАТУСЕ СЕВАСТОПОЛЯ", T["devyat"], T["neprinyala"])], t, SAFE_X + 60, 320, px=30, step=90))
    layers.append(label(["ДУМА ЕГО ТАК И НЕ ПРИНЯЛА"], C.seg(t, T["neprinyala"], T["neprinyala"] + 0.5), SAFE_X + 60, 540, px=44, kind="head", color=C.WHITE, track=0.1))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_duma2(t):
    img = bg_dark()
    layers = [label(["ДУМА 5 ДЕКАБРЯ ГОЛОСУЕТ О ДРУГОМ"], C.seg(t, T["duma2"], T["duma2"] + 0.4), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    ks = C.seg(t, T["chetyresta"], T["chetyresta"] + 1.2)
    if ks > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.clamp(ks * 3)); x = (SAFE_X + 60) * SS; y = 520 * SS
        n1 = int(round(408 * C.out_expo(ks))); n2 = int(round(5 * C.out_expo(ks)))
        C.tracked(d, x, y, str(n1), C.font("head", 200 * SS), C.RED + (a,), 0.02); w1 = C.text_w(d, str(n1), C.font("head", 200 * SS), 0.02)
        C.tracked(d, x + w1 + 30 * SS, y, ":", C.font("head_l", 160 * SS), C.WHITE + (a,), 0.0); C.tracked(d, x + w1 + 110 * SS, y, str(n2), C.font("head", 200 * SS), C.WHITE + (a,), 0.02)
        C.tracked(d, x, y + 60 * SS, "ПРОСЬБА К ЕЛЬЦИНУ И КУЧМЕ: СОХРАНИТЬ ФЛОТ ЕДИНЫМ", C.font("head_l", 30 * SS), C.GREY + (a,), 0.24)
        layers.append(C.done(lay))
    layers.append(strike_lines([("АПРЕЛЬ 1997 · СОВЕТ ФЕДЕРАЦИИ ПОВТОРЯЕТ: РЕШАТЬ СПОР МИРНО, ПЕРЕГОВОРАМИ", T["aprel97"], None)], t, SAFE_X + 60, 760, px=30))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def s_polgoda(t):
    img = map_base(OK_SV); k = C.seg(t, T["polgoda"], T["polgoda"] + 0.6); img = C.fade(img, 0.7 * k)
    layers = [K.date_tag("МАЙ 1997", k, sub="карта условная"), map_points(t, OK_SV, [("Севастополь · флот остаётся на правах аренды", 33.52, 44.6, T["arenda"] - 1.0, "r")], px=30)]
    layers.append(timeline(t, k, "ЧЕРЕЗ ПОЛГОДА — ЗА СТОЛ СЕЛИ", [(0.10, "5 ДЕКАБРЯ 1996", "заявление Совета Федерации", T["polgoda"] + 0.4, False), (0.60, "28 МАЯ 1997", "соглашения о Черноморском флоте", T["may28"], False), (0.88, "31 МАЯ 1997", "большой договор России и Украины", T["may31"], False)], y=260))
    layers.append(mini_ladder(t, 1.0, 3))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["snim"] + 0.4: img = s_title(t)
    elif t < T["prover"]: img = s_snim(t)
    elif t < T["ushel"] - 1.8: img = s_prover(t)
    elif t < T["sf"]: img = s_ushel(t)
    elif t < T["q"] - 0.4: img = s_sf(t)
    elif t < T["komissiya"]: img = s_q(t)
    elif t < T["duma2"]: img = s_komissiya(t)
    elif t < T["polgoda"]: img = s_duma2(t)
    else: img = s_polgoda(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("thud.mp3", 0.3, 0.3), ("whoosh.mp3", T["snim"] + 0.4, 0.3), ("tick.mp3", T["tv"], 0.25), ("thud.mp3", T["dvenadcat"], 0.3), ("tick.mp3", T["soblazn"], 0.25),
       ("swoosh.mp3", T["prover"], 0.3), ("tick.mp3", T["soglas"], 0.2), ("tick.mp3", T["raskal"], 0.2), ("tick.mp3", T["chubais"], 0.2), ("thud.mp3", T["nitot"], 0.3),
       ("click.mp3", T["mashadov"] - 0.5, 0.25), ("tick.mp3", T["neprovodim"] + 0.1, 0.3), ("thud.mp3", T["ushel"] - 1.8, 0.3), ("swoosh.mp3", T["neodin"], 0.3), ("tick.mp3", T["luzhkov"], 0.2),
       ("tick.mp3", T["duma"], 0.2), ("tick.mp3", T["otklon"] - 1.0, 0.25), ("whoosh.mp3", T["sf"], 0.3), ("thud.mp3", T["sto"], 0.35), ("swoosh.mp3", T["q"] - 0.4, 0.3),
       ("tick.mp3", T["q"], 0.25), ("tick.mp3", T["zastolom"] - 1.5, 0.25), ("swoosh.mp3", T["komissiya"], 0.3), ("tick.mp3", T["neprinyala"], 0.3), ("swoosh.mp3", T["duma2"], 0.3),
       ("thud.mp3", T["chetyresta"], 0.3), ("whoosh.mp3", T["polgoda"], 0.3), ("tick.mp3", T["may28"], 0.25), ("tick.mp3", T["may31"], 0.25)]

if __name__ == "__main__":
    run(frame, SFX, "inception.mp3", music_start=40.0)
