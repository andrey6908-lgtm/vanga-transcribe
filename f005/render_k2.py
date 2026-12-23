#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К2 (1:41,9–5:10,0): кто такой Дудаев (карта), лента записи, Украина дважды, КАРТА СПИСКА, кусок 3, «до конца 1995»,
три вещи (карта о Дагестане, источник, зачем), деталь о Грачёве, кусок 4, итог «0 документов»."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K2")
from f5 import *
import core as C
import karta as K

T = dict(
    kto=pstart(0), est=cue("служил в Эстонии"), prez=cue("президент Чечни"), pyatyi=cue("Пятый месяц"),
    zapis=pstart(1), dlits=cue("Она длится"), data=cue("Дату подсказывает"), devyat=cue("скоро девятое"), efir=cue("В эфире"),
    neznaem=cue("мы не знаем"), polnuyu=cue("Полную запись"), syn=cue("сын Дудаева"), razosh=cue("разошлась"), dvadcat=cue("Через двадцать два"),
    ukr=pstart(2), pervyi=cue("Первый раз"), ukraincy=cue("украинцы"), vtoroi=cue("Второй раз"), izmenit=cue("изменить всю Россию"), perech=cue("начинает перечислять"),
    spisok=pstart(3), genshtab=cue("Генеральный штаб"), faktor=cue("только фактор"), kavkaz=cue("Дальше Кавказ"), adj=cue("Аджария"), abh=cue("Абхазия"),
    karab=cue("Нагорный Карабах"), oset=cue("Южная Осетия"), kaspiy=cue("Берег Каспия"), krym=cue("Потом Крым"), koridor=cue("коридор через Литву"),
    latvia=cue("В Латвии"), narva=cue("Нарвский"), kazah=cue("Казахстан"), kolonii=cue("как колонии"),
    srok=pstart(4), dokonca=pstart(5), ves=cue("Весь список разом"), odna=cue("одна строка"), vyrezhte=cue("Вырежьте"), prochtite=cue("Прочтите"),
    obvin=cue("обвинение"), nashvopros=cue("Наш вопрос"),
    tri=pstart(6), karta=cue("Первая — карта"), demonstr=cue("мы демонстрировали"), dagestan=cue("о Дагестане"), hunzah=cue("Хунзахе"),
    ges=cue("Черкейской"), pozzhe=cue("Крым он называет позже"), netkarty=cue("Карты с Крымом"),
    istochnik=pstart(7), imen=cue("Ни имён"), pervyh=cue("из первых источников"),
    zachem=pstart(8), storona=cue("кто встаёт"), zovet=cue("Он зовёт мир"), prizyv=cue("часть этого призыва"),
    detal=pstart(9), grachev=cue("Грачёве"), zhertva=cue("это жертва"), politik=cue("а политиков"),
    posle=pstart(10), prognoz=pstart(11), itogo=cue("Итого у нас"), chuzhom=cue("рассказ о чужом"), odinprog=cue("один прогноз"),
    nidoc=cue("ни одного документа"), idem=cue("Идём за документами"),
)
O3 = next(o for o in O if o["clip"] == 3); O4 = next(o for o in O if o["clip"] == 4)
T["o3"] = rel(O3["clip_start"]); T["o4"] = rel(O4["clip_start"])

# ── окна карт
OK_A = okno((18.0, 52.0), (40.5, 61.0))          # запад бывшего СССР: Эстония — Чечня
OK_B = okno((8.0, 86.0), (34.0, 62.0))           # от Балтики до Средней Азии
OK_C = okno((43.5, 48.9), (41.7, 44.6))          # Чечня — Дагестан
CASPIAN = [(47.0, 44.3), (47.6, 43.0), (48.1, 42.0), (48.9, 41.0), (49.3, 40.0), (49.1, 39.0), (48.8, 38.4), (48.0, 38.5), (48.1, 39.6), (48.3, 40.6), (47.5, 41.6), (46.9, 42.6), (46.4, 43.6), (46.5, 44.3)]
CORRIDOR = [(28.0, 53.5), (26.0, 54.4), (24.2, 54.9), (22.3, 54.8), (20.6, 54.7)]
LIST = [  # подпись, lon, lat, ключ времени, сторона
    ("Аджария", 41.8, 41.65, "adj", "b"), ("Абхазия", 41.0, 43.1, "abh", "l"), ("Нагорный Карабах", 46.8, 39.8, "karab", "l"), ("Южная Осетия", 44.0, 42.3, "oset", "b"),
    ("Крым", 34.1, 45.0, "krym", "t"), ("Латвия · 2 морские + 7 наземных баз", 24.3, 56.9, "latvia", "t"), ("Нарва", 28.2, 59.4, "narva", "r"),
    ("Казахстан", 67.0, 48.5, "kazah", "t"), ("Киргизия", 74.5, 41.6, "kazah", "r"),
]

def map_b(t, k_items=1.0, dim_except=None, t_ref=None):
    """большая карта списка; k_items — общая прозрачность подписей; dim_except — оставить только эту подпись"""
    img = map_base(OK_B)
    layers = []
    tt = t if t_ref is None else t_ref
    kk = lambda key: C.seg(tt, T[key], T[key] + 0.5)
    # Чечня — фактор
    layers.append(C.alpha(map_points(tt, OK_B, [("Чечня · «только фактор»", 45.7, 43.3, T["faktor"], "t")], px=22) or C.layer().resize((W, H)), 0.85))
    kz = kk("kaspiy")
    if kz > 0: layers.append(C.alpha(K.zone_layer(CASPIAN, kz, OK_B, fill_a=60, hatch=True), 1.0 if dim_except in (None, "kaspiy") else 0.15))
    kc = kk("krym")
    if kc > 0: layers.append(C.alpha(K.zone_layer(K.CRIMEA, kc, OK_B, fill_a=70), 1.0))
    kl = kk("koridor")
    if kl > 0: layers.append(C.alpha(K.line_layer(CORRIDOR, C.out_cubic(C.seg(tt, T["koridor"], T["koridor"] + 1.2)), OK_B, width=5, dash=None), 1.0 if dim_except in (None, "koridor") else 0.15))
    for nm in ("Kazakhstan", "Kyrgyzstan"):
        kq = kk("kazah")
        if kq > 0: layers.append(C.alpha(K.zone_layer(country_ring(nm), kq, OK_B, fill_a=32, outline=True), 1.0 if dim_except is None else 0.15))
    items = [(lab, lon, lat, T[key], side) for lab, lon, lat, key, side in LIST]
    pts = map_points(tt, OK_B, items, px=22)
    if dim_except is not None:
        keep = map_points(tt, OK_B, [(lab, lon, lat, T[key], side) for lab, lon, lat, key, side in LIST if key == dim_except], px=22)
        layers.append(C.alpha(pts, 0.15)); layers.append(keep)
    else:
        layers.append(C.alpha(pts, k_items))
    kg = C.seg(t, T["genshtab"], T["genshtab"] + 0.5) if t >= T["spisok"] else 1.0
    layers.append(K.date_tag("МАЙ 1995", kg, sub="по словам Дудаева · карта условная"))
    layers.append(label(["ПЛАН ГЕНЕРАЛЬНОГО ШТАБА — ПО СЛОВАМ ДУДАЕВА"], kg, SAFE_X, SAFE_Y + 70, px=30, color=C.GREY, track=0.26))
    return C.over(img, *layers).convert("RGB")

# ── сцены
def s_kto(t):
    img = map_base(OK_A)
    k = C.seg(t, T["kto"], T["kto"] + 0.6)
    pts = map_points(t, OK_A, [("Тарту · служил в Эстонии", 26.7, 58.4, T["est"], "r"), ("Грозный · президент с 1991", 45.7, 43.3, T["prez"], "l")], px=30)
    layers = [pts, K.date_tag("МАЙ 1995", k, sub="карта условная")]
    kp = C.seg(t, T["pyatyi"], T["pyatyi"] + 0.6)
    if kp > 0:
        layers.append(ring_pulse(t, OK_A, 45.7, 43.3, kp, T["pyatyi"]))
        layers.append(label(["5-Й МЕСЯЦ ВОЙНЫ"], kp, OK_A.xy(45.7, 43.3)[0] - 40, OK_A.xy(45.7, 43.3)[1] - 70, px=44, kind="head", color=C.WHITE, anchor="rs", track=0.1))
    # запись в малой рамке — слева внизу (Чёрное море), чтобы не закрывать Грозный
    sc = 0.3; pos = (SAFE_X + FW * sc / 2, H - SAFE_Y - FH * sc / 2 - 40)
    layers.append(frame_window(tape(still(3), t, 0.6), C.seg(t, T["kto"] + 0.4, T["kto"] + 1.0), sc, pos, 0.2))
    layers.append(label(["„ВЗГЛЯД“, НАЧАЛО МАЯ 1995"], C.seg(t, T["kto"] + 0.8, T["kto"] + 1.3), pos[0], pos[1] + FH * sc / 2 + 34, px=20, anchor="ms", track=0.24))
    return C.fade(C.over(img, *layers).convert("RGB"), k)

def s_zapis(t):
    img = bg_dark()
    marks = [(132, "«скоро 9 мая»", T["devyat"])]
    layers = [tape_bar(t, C.seg(t, T["dlits"], T["dlits"] + 1.2), marks, y=420, active=132 if t >= T["devyat"] else None)]
    layers.append(label(["ДАТУ ПОДСКАЗЫВАЕТ ЖУРНАЛИСТ"], C.seg(t, T["data"], T["data"] + 0.5), SAFE_X + 60, 300, px=34, track=0.24))
    layers.append(label(["ДО 9 МАЯ 1995"], C.seg(t, T["devyat"] + 0.4, T["devyat"] + 0.9), W - SAFE_X - 60, 300, px=54, kind="head", color=C.WHITE, anchor="rs", track=0.08))
    # эфир «Взгляда»: карточка
    ke = C.seg(t, T["efir"], T["efir"] + 0.6) * (1 - C.seg(t, T["polnuyu"] - 0.3, T["polnuyu"]))
    if ke > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); x0, y0, w, h = SAFE_X + 60, 560, 820, 300; a = int(255 * C.smoother(ke))
        d.rectangle([x0 * SS, y0 * SS, (x0 + w) * SS, (y0 + h) * SS], fill=C.BG2 + (a,), outline=C.GREY3 + (a,), width=2 * SS)
        C.tracked(d, (x0 + 40) * SS, (y0 + 70) * SS, "«ВЗГЛЯД» · ЭФИР 12 МАЯ 1995", C.font("head_r", 34 * SS), C.WHITE + (a,), 0.16)
        C.tracked(d, (x0 + 40) * SS, (y0 + 120) * SS, "в программе — сюжет о Дудаеве", C.font("serif_i", 32 * SS), C.GREY + (a,), 0.0)
        kn = C.seg(t, T["neznaem"] - 1.2, T["neznaem"] - 0.6)
        C.tracked(d, (x0 + 40) * SS, (y0 + 200) * SS, "прозвучали ли слова о Крыме —", C.font("serif", 32 * SS), C.WHITE + (int(a * kn),), 0.0)
        C.tracked(d, (x0 + 40) * SS, (y0 + 250) * SS, "НЕИЗВЕСТНО", C.font("head", 40 * SS), C.WHITE + (int(a * C.seg(t, T["neznaem"], T["neznaem"] + 0.4)),), 0.1)
        C.tracked(d, (x0 + w - 40) * SS, (y0 + h - 24) * SS, "по архиву телепрограмм", C.font("head_l", 20 * SS), C.GREY2 + (a,), 0.2, "rs")
        layers.append(C.done(lay))
    # 1995 → 2017, 22 года
    kp = C.seg(t, T["polnuyu"], T["polnuyu"] + 1.4)
    if kp > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay); y = 700 * SS; xa, xb = (SAFE_X + 60) * SS, (W - SAFE_X - 60) * SS
        d.line([(xa, y), (xa + (xb - xa) * C.out_cubic(kp), y)], fill=C.RED + (255,), width=3 * SS)
        for xx, lab, anc, show in ((xa, "1995 · запись", "ls", True), (xb, "2017 · полная запись в сети", "rs", kp > 0.95)):
            if not show: continue
            d.rectangle([xx - 2 * SS, y - 16 * SS, xx + 2 * SS, y + 16 * SS], fill=C.WHITE + (255,))
            C.tracked(d, xx, y + 50 * SS, lab.upper(), C.font("head_r", 26 * SS), C.GREY + (255,), 0.15, anc)
        layers.append(C.done(lay))
        layers.append(label(["ВЫЛОЖИЛ СЫН ДУДАЕВА"], C.seg(t, T["syn"], T["syn"] + 0.5), W - SAFE_X - 60, 790, px=28, anchor="rs", track=0.22))
        kd = C.seg(t, T["dvadcat"], T["dvadcat"] + 1.0)
        if kd > 0: layers.append(C.big_number("22 ГОДА", label_top="между словами и новостью", k=kd, cx=W / 2, cy=560, px=170))
    # разошлась по новостям: три условных заголовка (без имён изданий)
    kr = C.seg(t, T["razosh"], T["razosh"] + 1.0)
    if kr > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA")
        for i in range(3):
            ki = C.seg(t, T["razosh"] + i * 0.25, T["razosh"] + i * 0.25 + 0.4)
            if ki <= 0: continue
            x0 = SAFE_X + 60 + i * 560; y0 = 830 + (1 - C.out_cubic(ki)) * 30; a = int(255 * ki)
            d.rectangle([x0 * SS, y0 * SS, (x0 + 500) * SS, (y0 + 110) * SS], fill=C.PAPER + (a,))
            d.rectangle([(x0 + 24) * SS, (y0 + 28) * SS, (x0 + 420) * SS, (y0 + 44) * SS], fill=(70, 66, 60, a))
            d.rectangle([(x0 + 24) * SS, (y0 + 62) * SS, (x0 + 300) * SS, (y0 + 72) * SS], fill=(140, 132, 120, a))
            C.tracked(d, (x0 + 24) * SS, (y0 + 98) * SS, "2017 · «ДУДАЕВ ПРЕДСКАЗАЛ…»", C.font("head_l", 18 * SS), (110, 100, 90, a), 0.2)
        layers.append(C.done(lay))
    return C.over(img, *layers).convert("RGB")

def s_ukr(t):
    img = bg_dark()
    marks = [(413, "об Украине · 1", T["pervyi"]), (4610, "об Украине · 2", T["vtoroi"])]
    act = 413 if t < T["vtoroi"] else 4610
    layers = [tape_bar(t, 1.0, marks, y=200, active=act), label(["ОБ УКРАИНЕ — ДВАЖДЫ"], C.seg(t, T["ukr"], T["ukr"] + 0.5), SAFE_X + 60, 130, px=34, color=C.WHITE, kind="head_r", track=0.2)]
    if t < T["vtoroi"]:
        layers.append(quote_card(t, C.seg(t, T["ukraincy"] - 0.6, T["ukraincy"]), "«…главный составляющий компонент славянизации — украинцы — никогда не смирятся с русификацией и с русизмом»", "00:06:53", y=400))
    else:
        layers.append(quote_card(t, C.seg(t, T["izmenit"] - 0.5, T["izmenit"]), "«…для этого нужно изменить всю Россию»", "01:16:50", y=400))
        layers.append(label(["ЖУРНАЛИСТ: МОЖЕТ ЛИ ПОЛИТИКА РОССИИ В ЧЕЧНЕ РЕЗКО ИЗМЕНИТЬСЯ?"], C.seg(t, T["vtoroi"] + 0.6, T["vtoroi"] + 1.1), SAFE_X + 88, 330, px=24, track=0.22))
        layers.append(label(["И НАЧИНАЕТ ПЕРЕЧИСЛЯТЬ"], C.seg(t, T["perech"], T["perech"] + 0.5), SAFE_X + 88, 720, px=40, kind="head", color=C.WHITE, track=0.12))
    return C.over(img, *layers).convert("RGB")

def s_spisok(t):
    img = map_b(t)
    k = C.seg(t, T["spisok"], T["spisok"] + 0.8)
    return C.fade(img, k)

def s_srok(t):
    base = C.fade(map_b(T["srok"] - 0.01), 0.45)
    return clip_scene(base, t, 3, T["srok"], pic_before=still(3), words="«Вот примерно планы до конца 1995 года…»", tc="01:19:45")

def s_dokonca(t):
    dim = None
    if T["vyrezhte"] <= t < T["prochtite"]: dim = "krym"
    img = map_b(t, 1.0, dim_except=dim, t_ref=T["srok"] - 0.01)
    layers = []
    kd = C.seg(t, T["dokonca"], T["dokonca"] + 0.6)
    layers.append(K.date_tag("ДО КОНЦА 1995", kd, y=H - 120, x=W - SAFE_X, px=80, sub="срок — по словам Дудаева"))
    if dim == "krym":
        layers.append(label(["«ПРОРОЧЕСТВО»"], C.seg(t, T["vyrezhte"] + 0.6, T["vyrezhte"] + 1.1), OK_B.xy(34.1, 45.0)[0], OK_B.xy(34.1, 45.0)[1] + 80, px=36, color=C.WHITE, kind="head_r", anchor="ms", track=0.2))
    elif t >= T["prochtite"]:
        layers.append(label(["ОБВИНЕНИЕ ПРОТИВНИКУ — ВЕСЬ ПЕРЕЧЕНЬ"], C.seg(t, T["obvin"], T["obvin"] + 0.5), SAFE_X, SAFE_Y + 120, px=30, color=C.WHITE, track=0.24))
    kn = C.seg(t, T["nashvopros"], T["nashvopros"] + 0.5)
    if kn > 0:
        layers.append(ring_pulse(t, OK_B, 34.1, 45.0, kn, T["nashvopros"]))
        layers.append(label(["НАШ ВОПРОС — КРЫМ"], kn, SAFE_X, H - SAFE_Y - 30, px=44, kind="head", color=C.WHITE, track=0.1))
    return C.over(img, *layers).convert("RGB")

def s_tri(t):
    img = map_base(OK_C) if t >= T["karta"] + 0.3 else bg_dark()
    layers = [label(["В ПОЛНОЙ ЗАПИСИ — ЕЩЁ ТРИ ВЕЩИ"], C.seg(t, T["tri"], T["tri"] + 0.5) * (1 - C.seg(t, T["karta"] + 0.3, T["karta"] + 0.8)), W / 2, H / 2, px=54, kind="head", color=C.WHITE, anchor="ms", track=0.12)]
    if t >= T["karta"] + 0.3:
        kk = C.seg(t, T["karta"] + 0.3, T["karta"] + 0.9)
        img = C.fade(img, kk)
        layers.append(label(["1 · КАРТА"], kk, SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1))
        layers.append(K.date_tag("ДАГЕСТАН", C.seg(t, T["dagestan"], T["dagestan"] + 0.5), sub="о чём он говорит, называя карту"))
        layers.append(map_points(t, OK_C, [("Грозный", 45.7, 43.3, T["karta"] + 0.5, "l"), ("Хунзах", 46.7, 42.55, T["hunzah"], "r"), ("Черкейская ГЭС", 46.87, 43.0, T["ges"], "r")], px=30))
        layers.append(quote_card(t, C.seg(t, T["demonstr"] - 0.4, T["demonstr"] + 0.2), "«…мы демонстрировали карту, спланированную в Генеральном штабе. Границы между Чечнёй и Дагестаном нет, включая Хунзах, Черкей и Черкейскую ГЭС…»", "01:17:52", x=SAFE_X + 60, y=640, maxw=1000, px=36))
        kp = C.seg(t, T["pozzhe"], T["pozzhe"] + 1.0)
        if kp > 0:
            layers.append(tape_bar(t, kp, [(4672, "карта", T["pozzhe"]), (4725, "Крым", T["pozzhe"] + 0.5)], y=H - 120, x0=W - SAFE_X - 700, x1=W - SAFE_X, title="ТА ЖЕ ЗАПИСЬ", active=4725))
            layers.append(label(["+53 С"], C.seg(t, T["pozzhe"] + 0.6, T["pozzhe"] + 1.0), W - SAFE_X - 350, H - 150, px=40, kind="head", color=C.RED, anchor="ms", track=0.06))
        layers.append(label(["КАРТЫ С КРЫМОМ В ЕГО СЛОВАХ НЕТ"], C.seg(t, T["netkarty"], T["netkarty"] + 0.5), SAFE_X, H - SAFE_Y - 30, px=40, kind="head_r", color=C.WHITE, track=0.14))
    return C.over(img, *layers).convert("RGB")

def s_istochnik(t):
    img = bg_dark()
    layers = [label(["2 · ИСТОЧНИК"], C.seg(t, T["istochnik"], T["istochnik"] + 0.5), SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1)]
    layers.append(strike_lines([("ИМЁН — НЕТ", T["imen"], None), ("ДОКУМЕНТОВ — НЕТ", T["imen"] + 0.7, None)], t, SAFE_X + 60, 380, px=64, step=110))
    layers.append(quote_card(t, C.seg(t, T["pervyh"] - 0.5, T["pervyh"]), "«…достаточно известные из первых источников»", "00:56:17", y=700, px=44))
    return C.over(img, *layers).convert("RGB")

def s_zachem(t):
    img = bg_dark()
    kp = C.seg(t, T["prizyv"] - 0.5, T["prizyv"] + 0.3)
    if kp > 0: img = C.fade(map_b(T["srok"] - 0.01), 0.3 * kp)
    layers = [label(["3 · ЗАЧЕМ ОН ЭТО РАССКАЗЫВАЕТ"], C.seg(t, T["zachem"], T["zachem"] + 0.5), SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1)]
    layers.append(quote_card(t, C.seg(t, T["storona"] - 0.3, T["storona"] + 0.3), "«…становясь на позиции на стороне чеченцев, они защищают себя от будущего уничтожения русизмом»", "00:51:02", y=400))
    layers.append(label(["ОН ЗОВЁТ МИР НА ПОМОЩЬ"], C.seg(t, T["zovet"], T["zovet"] + 0.5), SAFE_X + 60, 760, px=54, kind="head", color=C.WHITE, track=0.1))
    layers.append(label(["ПЕРЕЧЕНЬ ЧУЖИХ ПЛАНОВ — ЧАСТЬ ЭТОГО ПРИЗЫВА"], C.seg(t, T["prizyv"], T["prizyv"] + 0.5), SAFE_X + 60, 830, px=30, track=0.24))
    return C.over(img, *layers).convert("RGB")

def s_detal(t):
    img = bg_dark()
    layers = [label(["ДЕТАЛЬ, КОТОРАЯ В НАРЕЗКИ НЕ ПОПАДАЕТ"], C.seg(t, T["detal"], T["detal"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    kg = C.seg(t, T["grachev"], T["grachev"] + 0.5)
    layers.append(label(["ПАВЕЛ ГРАЧЁВ"], kg, SAFE_X + 60, 300, px=64, kind="head", color=C.WHITE, track=0.08))
    layers.append(label(["министр обороны России · его армия воюет против Дудаева"], kg, SAFE_X + 60, 345, px=28, track=0.16))
    layers.append(quote_card(t, C.seg(t, T["zhertva"] - 0.8, T["zhertva"]), "«Я Грачёву неприязни никакой не питаю. Это жертва, которую сейчас эти политики-авантюристы отдадут на заклание»", "00:45:22", y=480))
    layers.append(strike_lines([("ВИНОВАТЫ ВОЕННЫЕ", T["politik"] - 1.6, T["politik"] - 0.8), ("ВИНОВАТЫ ПОЛИТИКИ", T["politik"], None)], t, SAFE_X + 60, 820, px=48, step=70))
    return C.over(img, *layers).convert("RGB")

def s_posle(t):
    return clip_scene(bg_dark(), t, 4, T["posle"], pic_before=still(3, last=True), words="«В Крыму ещё будет бойня»", tc="01:21:21")

def s_prognoz(t):
    img = bg_dark()
    ks = C.seg(t, T["prognoz"], T["prognoz"] + 0.7)
    sc = C.lerp(1.0, 0.42, C.out_cubic(ks)); pos = (C.lerp(FX + FW / 2, W - SAFE_X - FW * 0.21, C.out_cubic(ks)), C.lerp(FY + FH / 2, SAFE_Y + 40 + FH * 0.21, C.out_cubic(ks)))
    layers = [frame_window(tape(still(4, last=True), t, 0.6), 1.0, sc, pos, 0.35)]
    LX = SAFE_X + 40
    layers.append(label(["А ВОТ ЭТО УЖЕ ПРОГНОЗ"], C.seg(t, T["prognoz"] + 0.2, T["prognoz"] + 0.7), LX, 300, px=60, kind="head", color=C.WHITE, track=0.08))
    layers.append(label(["от себя · без срока · без подробностей"], C.seg(t, T["prognoz"] + 1.2, T["prognoz"] + 1.7), LX, 350, px=30, track=0.2))
    ki = C.seg(t, T["itogo"], T["itogo"] + 0.4)
    if ki > 0:
        layers.append(label(["ИТОГО"], ki, LX, 470, px=30, track=0.3))
        rows = [("РАССКАЗ О ЧУЖОМ ПЛАНЕ", None, T["chuzhom"]), ("ПРОГНОЗ", "1", T["odinprog"]), ("ДОКУМЕНТОВ", "0", T["nidoc"])]
        lay = C.layer(); d = ImageDraw.Draw(lay)
        for i, (txt, num, t0) in enumerate(rows):
            k = C.seg(t, t0, t0 + 0.45)
            if k <= 0: continue
            y = (560 + i * 100) * SS; a = int(255 * C.smoother(k)); x = LX * SS
            if num:
                C.tracked(d, x, y, num, C.font("head", 84 * SS), C.RED + (a,), 0.02); x += 80 * SS
            C.tracked(d, x, y, txt, C.font("head_r", 52 * SS), C.WHITE + (a,), 0.1)
        layers.append(C.done(lay))
    kd = C.seg(t, T["idem"], T["idem"] + 0.5)
    layers.append(label(["ИДЁМ ЗА ДОКУМЕНТАМИ"], kd, LX, 920, px=54, kind="head", color=C.WHITE, track=0.1))
    layers.append(mini_ladder(t, kd, 1))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["kto"]: img = Image.new("RGB", (W, H), (6, 6, 7))
    elif t < T["zapis"] - 0.3: img = s_kto(t)
    elif t < T["zapis"]: img = C.fade(s_kto(T["zapis"] - 0.31), 1 - C.seg(t, T["zapis"] - 0.3, T["zapis"]))
    elif t < T["ukr"] - 0.3: img = s_zapis(t)
    elif t < T["ukr"]: img = C.fade(s_zapis(T["ukr"] - 0.31), 1 - C.seg(t, T["ukr"] - 0.3, T["ukr"]))
    elif t < T["spisok"]: img = s_ukr(t)
    elif t < T["srok"]: img = s_spisok(t)
    elif t < T["dokonca"]: img = s_srok(t)
    elif t < T["tri"] - 0.3: img = s_dokonca(t)
    elif t < T["tri"]: img = C.fade(s_dokonca(T["tri"] - 0.31), 1 - C.seg(t, T["tri"] - 0.3, T["tri"]))
    elif t < T["istochnik"]: img = s_tri(t)
    elif t < T["zachem"]: img = s_istochnik(t)
    elif t < T["detal"]: img = s_zachem(t)
    elif t < T["posle"]: img = s_detal(t)
    elif t < T["prognoz"]: img = s_posle(t)
    else: img = s_prognoz(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("whoosh.mp3", T["kto"], 0.3), ("tick.mp3", T["est"], 0.25), ("tick.mp3", T["prez"], 0.25), ("thud.mp3", T["pyatyi"], 0.3),
       ("swoosh.mp3", T["dlits"], 0.3), ("tick.mp3", T["devyat"], 0.3), ("click.mp3", T["efir"], 0.25), ("swoosh.mp3", T["polnuyu"], 0.3), ("thud.mp3", T["dvadcat"], 0.35),
       ("click.mp3", T["razosh"], 0.25), ("tick.mp3", T["pervyi"], 0.3), ("tick.mp3", T["vtoroi"], 0.3), ("whoosh.mp3", T["spisok"], 0.35)] + \
      [("tick.mp3", T[k], 0.25) for k in ("faktor", "adj", "abh", "karab", "oset", "kaspiy", "krym", "latvia", "narva", "kazah")] + \
      [("whoosh.mp3", T["koridor"], 0.3), ("click.mp3", T["srok"], 0.3), ("thud.mp3", T["dokonca"], 0.35), ("tick.mp3", T["vyrezhte"], 0.3), ("tick.mp3", T["prochtite"], 0.3),
       ("thud.mp3", T["nashvopros"], 0.3), ("swoosh.mp3", T["karta"], 0.3), ("tick.mp3", T["hunzah"], 0.25), ("tick.mp3", T["ges"], 0.25), ("tick.mp3", T["pozzhe"], 0.3),
       ("thud.mp3", T["netkarty"], 0.3), ("swoosh.mp3", T["istochnik"], 0.3), ("tick.mp3", T["imen"], 0.25), ("swoosh.mp3", T["zachem"], 0.3), ("thud.mp3", T["zovet"], 0.3),
       ("swoosh.mp3", T["detal"], 0.3), ("tick.mp3", T["politik"] - 0.8, 0.25), ("click.mp3", T["posle"], 0.3), ("swoosh.mp3", T["prognoz"] + 0.2, 0.3),
       ("thud.mp3", T["odinprog"], 0.3), ("thud.mp3", T["nidoc"], 0.35), ("whoosh.mp3", T["idem"], 0.3)]

if __name__ == "__main__":
    run(frame, SFX, "tense.mp3")
