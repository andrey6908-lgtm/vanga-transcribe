#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 — К3 (5:10,0–6:58,0): Ступень первая. Просьба. Январь 1995: Мешков, парламент Крыма, доклад Заборского, обратный перевод, сравнение, пять голосов, лестница."""
import math
from PIL import Image, ImageDraw
import f5
f5.init("K3")
from f5 import *
import core as C
import karta as K

T = dict(
    yanvar=pstart(0), mesyac=cue("Войска в Чечне всего месяц"), simf=cue("Симферополь."), meshkov=cue("Юрий Мешков"), konst=cue("и своя конституция"),
    vybory=cue("Мешков победил"), moskva=cue("Но Москва его"), osen=cue("осенью того же года"), kreml=cue("Кремль, как пишет"), frakciya=cue("фракция с названием"),
    istochnik=pstart(1), zabor=cue("доклад Виктора Заборского"), garvard=cue("Гарвардском"), seredina=cue("в середине января"), netteksta=cue("Русского текста"), obratnyi=cue("Читаем в обратном"),
    ekran=pstart(2) - 0.45, chitaem=pstart(2), sevast=cue("навести порядок в Севастополе"),
    sravnite=pstart(3), dudaev=cue("Дудаев в мае"), deputaty=cue("Крымские депутаты"), odna=cue("Одна мысль"),
    kto=pstart(4), negensh=cue("Не Генеральный штаб"), snizu=cue("просьба снизу"), neproshla=cue("И даже она не прошла"), pyat=cue("не хватило пяти"), zapomnite=cue("Запомните"),
    znal=cue("Знал ли Дудаев"), sovpad=cue("Совпадение мысли"),
    stupen=pstart(5), bumaga=cue("бумага есть"), ostanov=cue("её остановили"), dva=cue("А через два месяца"),
)
OK_CR = okno((28.0, 40.0), (43.0, 47.5))     # Крым и Чёрное море
OK_RU = okno((24.0, 50.0), (43.0, 58.0))     # Симферополь — Москва
FR = list(range(0, 98)); FRAC = set(range(14, 14 + 24)) | set(range(42, 42 + 10))   # условная схема: 98 кресел, фракция условно
MISS = {55, 56, 57, 58, 59}

def s_title(t):
    img = bg_dark()
    k = C.seg(t, 0.0, 0.6) * (1 - C.seg(t, T["yanvar"] + 0.6, T["yanvar"] + 1.2))
    return C.over(img, act_card(t, k, "1", "Просьба", "ступень первая · январь 1995 года")).convert("RGB")

def s_yanvar(t):
    layers = []
    if t < T["meshkov"] - 0.3:
        img = map_base(OK_CR)
        kk = C.seg(t, T["yanvar"] + 0.8, T["yanvar"] + 1.4); img = C.fade(img, kk)
        layers.append(K.date_tag("ЯНВАРЬ 1995", kk, sub="карта условная"))
        layers.append(map_points(t, OK_CR, [("Симферополь", 34.1, 44.95, T["simf"], "r"), ("Севастополь", 33.52, 44.6, T["simf"] + 0.4, "b")], px=30))
        layers.append(label(["ВОЙСКА В ЧЕЧНЕ — 1 МЕСЯЦ"], C.seg(t, T["mesyac"], T["mesyac"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2))
        return C.over(img, *layers).convert("RGB")
    img = bg_dark()
    if t < T["frakciya"] - 0.3:
        layers.append(name_card(t, C.seg(t, T["meshkov"] - 0.3, T["meshkov"] + 0.3), "Юрий Мешков", "президент Крыма · избран в 1994 году · свободного фото нет"))
        layers.append(strike_lines([("СВОЯ КОНСТИТУЦИЯ", T["konst"], None), ("ЛИДЕР ПРОРОССИЙСКОГО ДВИЖЕНИЯ", T["vybory"] + 0.6, None),
                                    ("ОСЕНЬ 1994 · КОНФЛИКТ С ПАРЛАМЕНТОМ", T["osen"], None), ("КРЕМЛЬ НЕ ВМЕШАЛСЯ", T["kreml"] + 0.4, None)], t, SAFE_X + 60, 460, px=44, step=84))
        layers.append(label(["А. Малыгин, «Крымский узел»"], C.seg(t, T["kreml"] + 0.9, T["kreml"] + 1.4), SAFE_X + 60, 860, px=26, kind="serif_i", track=0.0))
    else:
        kf = C.seg(t, T["frakciya"] - 0.3, T["frakciya"] + 0.3)
        layers.append(label(["ПАРЛАМЕНТ КРЫМА · СХЕМА УСЛОВНАЯ"], kf, SAFE_X, SAFE_Y + 70, px=30, track=0.26))
        layers.append(seat_grid(t, kf, 98, FRAC if t >= T["frakciya"] + 0.5 else set(), y=300))
        layers.append(label(["ФРАКЦИЯ «РОССИЯ»"], C.seg(t, T["frakciya"] + 0.5, T["frakciya"] + 1.0), SAFE_X + 60 + 14 * 40 + 80, 420, px=60, kind="head", color=C.WHITE, track=0.08))
        layers.append(label(["группа депутатов с таким названием · январь 1995"], C.seg(t, T["frakciya"] + 0.9, T["frakciya"] + 1.4), SAFE_X + 60 + 14 * 40 + 80, 470, px=28, track=0.16))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def report_page(t, k, lines_en=(), kq=0.0, head=True):
    """страница доклада: шапка с данными, английский абзац, красная черта по мере чтения"""
    if k <= 0: return None
    pw, ph = 1180, 900; x0, y0 = (W - pw) // 2, (H - ph) // 2 + 10
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); kk = C.smoother(k)
    sh, pad = C.shadow_box((pw * SS, ph * SS), blur=26 * SS, a=int(160 * kk)); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 8 * SS)
    lay.alpha_composite(C.alpha(sheet(pw * SS, ph * SS, 51).convert("RGBA"), kk), (x0 * SS, y0 * SS))
    a = int(255 * kk)
    if head:
        C.tracked(d, (x0 + 70) * SS, (y0 + 80) * SS, "HARVARD UNIVERSITY · SEPTEMBER 1995", C.font("head_r", 26 * SS), (90, 84, 76, a), 0.22)
        C.tracked(d, (x0 + 70) * SS, (y0 + 150) * SS, "Victor Zaborsky", C.font("serif_b", 44 * SS), C.INK + (a,), 0.0)
        C.tracked(d, (x0 + 70) * SS, (y0 + 205) * SS, "Crimea and the Black Sea Fleet", C.font("serif_i", 36 * SS), C.INK + (a,), 0.0)
        C.tracked(d, (x0 + 70) * SS, (y0 + 250) * SS, "in Russian-Ukrainian Relations", C.font("serif_i", 36 * SS), C.INK + (a,), 0.0)
    if lines_en:
        fq = C.font("serif", 34 * SS); qy = y0 + 330
        n_total = sum(len(l) for l in lines_en); shown = int(n_total * C.clamp(kq)); used = 0
        for i, ln in enumerate(lines_en):
            yy = (qy + i * 48) * SS
            C.tracked(d, (x0 + 70) * SS, yy, ln, fq, C.INK + (a,), 0.0)
            take = max(0, min(len(ln), shown - used))
            if take > 0:
                tw = C.text_w(d, ln[:take], fq); d.line([((x0 + 70) * SS, yy + 10 * SS), ((x0 + 70) * SS + tw, yy + 10 * SS)], fill=C.RED + (255,), width=3 * SS)
            used += len(ln)
    else:
        doc_lines(d, x0 + 70, y0 + 330, pw - 140, 18, kk * 0.85, seed=9)
    return C.done(lay)

EN = ["«…actions against Dudayev can be considered a first step",
      "on the way of strengthening Russian statehood and (the)",
      "reunion of all Russian territories. It is time for Russia",
      "to put in order the situation in Sevastopol — the main",
      "(Russian) Black Sea naval base, and in Crimea in general.»"]

def s_istochnik(t):
    img = bg_dark()
    layers = [label(["ОДИН ИСТОЧНИК"], C.seg(t, T["istochnik"], T["istochnik"] + 0.5), SAFE_X, SAFE_Y + 70, px=34, kind="head_r", color=C.WHITE, track=0.2)]
    layers.append(report_page(t, C.seg(t, T["zabor"] - 0.3, T["zabor"] + 0.4)))
    # левая колонка (страница по центру, 370 px слева свободны)
    layers.append(label(["СЕРЕДИНА", "ЯНВАРЯ 1995"], C.seg(t, T["seredina"], T["seredina"] + 0.5), SAFE_X, 300, px=26, kind="head_r", color=C.WHITE, track=0.18, lead=1.25))
    layers.append(label(["обращение", "к президенту", "и парламенту", "России"], C.seg(t, T["seredina"] + 0.3, T["seredina"] + 0.8), SAFE_X, 380, px=22, track=0.14, lead=1.3))
    layers.append(label(["РУССКИЙ ТЕКСТ —", "НЕ НАЙДЕН"], C.seg(t, T["netteksta"], T["netteksta"] + 0.5), SAFE_X, 620, px=24, kind="head_r", color=C.WHITE, track=0.16, lead=1.3))
    layers.append(label(["читаем", "в обратном", "переводе"], C.seg(t, T["obratnyi"], T["obratnyi"] + 0.5), SAFE_X, 720, px=22, track=0.14, lead=1.3))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_ekran(t):
    img = bg_dark()
    kq = C.seg(t, T["chitaem"], pstart(3) - 0.6)
    layers = [report_page(t, 1.0, EN, kq, head=True)]
    layers.append(label(["В. ЗАБОРСКИЙ,", "СЕНТЯБРЬ 1995", "", "обратный перевод", "читает диктор"], C.seg(t, T["ekran"], T["ekran"] + 0.5), SAFE_X, 300, px=22, track=0.16, lead=1.3))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_sravnite(t):
    img = bg_dark()
    layers = [label(["СРАВНИТЕ"], C.seg(t, T["sravnite"], T["sravnite"] + 0.4), W / 2, SAFE_Y + 90, px=44, kind="head", color=C.WHITE, anchor="ms", track=0.2)]
    kd = C.seg(t, T["dudaev"], T["dudaev"] + 0.6); kp = C.seg(t, T["deputaty"], T["deputaty"] + 0.6)
    # слева — стоп-кадр записи, справа — страница
    sc = 0.46; posL = (SAFE_X + FW * sc / 2 + 20, 440)
    layers.append(frame_window(tape(still(2, last=True), t, 0.6), kd, sc, posL, 0.25))
    layers.append(label(["ДУДАЕВ · МАЙ 1995"], kd, posL[0], 680, px=30, kind="head_r", color=C.WHITE, anchor="ms", track=0.2))
    layers.append(label(["закончат в Чечне — пойдут в Крым"], kd, posL[0], 725, px=30, kind="serif_i", color=C.GREY, anchor="ms", track=0.0))
    if kp > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); pw, ph = 480, 360; x0, y0 = W - SAFE_X - 20 - pw, 260; a = int(255 * C.smoother(kp))
        lay.alpha_composite(C.alpha(sheet(pw * SS, ph * SS, 51).convert("RGBA"), C.smoother(kp)), (x0 * SS, y0 * SS))
        doc_lines(d, x0 + 40, y0 + 50, pw - 80, 11, C.smoother(kp) * 0.85, seed=12)
        layers.append(C.done(lay))
        layers.append(label(["ДЕПУТАТЫ КРЫМА · ЯНВАРЬ 1995"], kp, x0 + pw / 2, 680, px=30, kind="head_r", color=C.WHITE, anchor="ms", track=0.2))
        layers.append(label(["Чечня — первый шаг, дальше Крым"], kp, x0 + pw / 2, 725, px=30, kind="serif_i", color=C.GREY, anchor="ms", track=0.0))
    ko = C.seg(t, T["odna"], T["odna"] + 0.6)
    if ko > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay)
        half = 300 * SS * C.out_cubic(ko); y = 820 * SS
        d.line([(W / 2 * SS - half, y), (W / 2 * SS + half, y)], fill=C.RED + (255,), width=4 * SS)
        layers.append(C.done(lay))
        layers.append(label(["ОДНА МЫСЛЬ — С ДВУХ ПРОТИВОПОЛОЖНЫХ СТОРОН"], ko, W / 2, 880, px=36, kind="head_r", color=C.WHITE, anchor="ms", track=0.16))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_kto(t):
    if t < T["neproshla"] - 0.3:
        img = map_base(OK_RU)
        k = C.seg(t, T["kto"], T["kto"] + 0.6); img = C.fade(img, k)
        layers = [K.date_tag("ЯНВАРЬ 1995", k, sub="карта условная")]
        layers.append(label(["КТО ЭТО ПИШЕТ?"], k, SAFE_X, SAFE_Y + 70, px=44, kind="head", color=C.WHITE, track=0.1))
        layers.append(strike_lines([("ГЕНЕРАЛЬНЫЙ ШТАБ", T["negensh"], T["negensh"] + 0.5), ("КРЕМЛЬ", T["negensh"] + 1.0, T["negensh"] + 1.5)], t, SAFE_X, SAFE_Y + 160, px=40, step=64))
        ks = C.seg(t, T["snizu"], T["snizu"] + 1.2)
        if ks > 0:
            layers.append(K.line_layer([(34.1, 44.95), (35.5, 47.5), (36.8, 51.0), (37.6, 55.75)], C.out_cubic(ks), OK_RU, width=5))
            layers.append(map_points(t, OK_RU, [("Симферополь", 34.1, 44.95, T["snizu"], "r"), ("Москва", 37.6, 55.75, T["snizu"] + 0.9, "r")], px=32))
            layers.append(label(["ПРОСЬБА СНИЗУ"], C.seg(t, T["snizu"] + 0.4, T["snizu"] + 0.9), OK_RU.xy(36.2, 50.0)[0] + 40, OK_RU.xy(36.2, 50.0)[1], px=36, kind="head_r", color=C.WHITE, track=0.2))
        layers.append(mini_ladder(t, 1.0, 1))
        return C.over(img, *layers).convert("RGB")
    img = bg_dark()
    layers = [label(["ПАРЛАМЕНТ КРЫМА · СХЕМА УСЛОВНАЯ"], 1.0, SAFE_X, SAFE_Y + 70, px=30, track=0.26)]
    layers.append(seat_grid(t, C.seg(t, T["neproshla"] - 0.3, T["neproshla"] + 0.3), 98, FRAC, y=300, miss=MISS, t_miss=T["pyat"]))
    layers.append(label(["НЕ ПРОШЛО"], C.seg(t, T["neproshla"], T["neproshla"] + 0.5), SAFE_X + 60 + 14 * 40 + 80, 420, px=60, kind="head", color=C.WHITE, track=0.08))
    kp = C.seg(t, T["pyat"], T["pyat"] + 0.6)
    layers.append(label(["НЕ ХВАТИЛО 5 ГОЛОСОВ"], kp, SAFE_X + 60 + 14 * 40 + 80, 490, px=40, kind="head_r", color=C.RED, track=0.1))
    layers.append(label(["по докладу Заборского"], kp, SAFE_X + 60 + 14 * 40 + 80, 530, px=26, track=0.16))
    layers.append(strike_lines([("ЗНАЛ ЛИ ДУДАЕВ ОБ ЭТОМ ТЕКСТЕ? — НЕИЗВЕСТНО", T["znal"], None), ("СОВПАДЕНИЕ МЫСЛИ — ЕЩЁ НЕ ОДИН ИСТОЧНИК", T["sovpad"], None)], t, SAFE_X + 60, 760, px=36, step=70))
    layers.append(mini_ladder(t, 1.0, 1))
    return C.over(img, *layers).convert("RGB")

def s_stupen(t):
    img = bg_dark()
    k = C.seg(t, T["stupen"], T["stupen"] + 0.8)
    layers = [ladder(t, k, docs=(), lit=1, new_doc=(0, "ЯНВАРЬ 1995 · СИМФЕРОПОЛЬ"), t_new=T["bumaga"])]
    layers.append(label(["НА ПЕРВОЙ СТУПЕНИ БУМАГА ЕСТЬ"], C.seg(t, T["bumaga"], T["bumaga"] + 0.5), SAFE_X, SAFE_Y + 70, px=36, kind="head_r", color=C.WHITE, track=0.2))
    layers.append(label(["ОСТАНОВЛЕНО В САМОМ СИМФЕРОПОЛЕ"], C.seg(t, T["ostanov"], T["ostanov"] + 0.5), SAFE_X, SAFE_Y + 120, px=30, track=0.24))
    kd = C.seg(t, T["dva"], T["dva"] + 0.5)
    layers.append(label(["ЧЕРЕЗ 2 МЕСЯЦА…"], kd, W - SAFE_X, H - SAFE_Y - 30, px=44, kind="head", color=C.WHITE, anchor="rs", track=0.1))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["yanvar"] + 0.8: img = s_title(t)
    elif t < T["istochnik"]: img = s_yanvar(t)
    elif t < T["ekran"]: img = s_istochnik(t)
    elif t < T["sravnite"]: img = s_ekran(t)
    elif t < T["kto"]: img = s_sravnite(t)
    elif t < T["stupen"]: img = s_kto(t)
    else: img = s_stupen(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

SFX = [("thud.mp3", 0.3, 0.3), ("whoosh.mp3", T["yanvar"] + 0.8, 0.3), ("tick.mp3", T["simf"], 0.25), ("swoosh.mp3", T["meshkov"], 0.3), ("tick.mp3", T["konst"], 0.2),
       ("tick.mp3", T["osen"], 0.2), ("swoosh.mp3", T["frakciya"], 0.3), ("click.mp3", T["frakciya"] + 0.5, 0.25), ("whoosh.mp3", T["zabor"], 0.3), ("tick.mp3", T["netteksta"], 0.25),
       ("scribble.mp3", T["chitaem"], 0.25), ("swoosh.mp3", T["sravnite"], 0.3), ("click.mp3", T["dudaev"], 0.25), ("click.mp3", T["deputaty"], 0.25), ("tick.mp3", T["odna"], 0.3),
       ("whoosh.mp3", T["kto"], 0.3), ("tick.mp3", T["negensh"] + 0.5, 0.25), ("tick.mp3", T["negensh"] + 1.5, 0.25), ("swoosh.mp3", T["snizu"], 0.3), ("thud.mp3", T["pyat"], 0.35),
       ("whoosh.mp3", T["stupen"], 0.3), ("thud.mp3", T["bumaga"] + 0.5, 0.3), ("tick.mp3", T["dva"], 0.3)]

if __name__ == "__main__":
    run(frame, SFX, "calm.mp3")
