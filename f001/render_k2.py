#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F001 · К2 — «Проходит одиннадцать лет» → «…чем всё это, вероятно, закончится» (1:37,2–2:50,0; 72,8 с).
Сцены — заново на примитивах движка; общие слои (полоса речи, имя героя, год) — из render_k1.

Сцены:
  A  два листа: стенограмма CSIS 2014 (слева) и план из 28 пунктов 2025 (справа); годы бегут 2014→2025;
     правый лист заполняется текстом и подъезжает; наезд на пункт 21.
  B  Ольга читает пункт 21: слово «de facto» подчёркивается на листе и в русской строке.
  C  «То же самое слово»: оба листа рядом, красная нить между двумя «de facto»; «нет в живых» — Бжезинский 2014, годы жизни.
  D  «Это не прогноз. Это план»: карточка-цитата; «начертили» — карта Украины, линия рисуется карандашом, зона заливается.
  E  «У нас двое»: сплит Бжезинский | Киссинджер, имена, должности, годы жизни.
  F  «Три вопроса»: 1 · 2 · 3 по репликам; «бумаги · записи · даты».
  G  Киссинджер, июнь 2023, за полгода до смерти — наезд, подпись.

Запуск (облако):  python3 render_k2.py --workers 4 --out out
"""
import argparse
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
sys.path.insert(0, HERE)
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
from core import W, H, FPS, SS
import karta as K
import render_k1 as K1

DUR = 72.785
SAFE_X, SAFE_Y = 96, 54

T = dict(
    nar_a=1.5, a_noyabr=2.9, a_pressa=5.2, a_plan=5.83, a_28=7.6, a_otkr=9.3,
    olga=11.49, olga_end=17.095,
    b_tozhe=17.1, b_net=20.0,
    c_pod=22.02, c_quote=25.5, c_plan=26.9, c_nichego=28.4, c_nachert=32.04, c_ostal=33.39,
    d_obvin=35.09, d_prover=36.76, d_dvoe=38.3, d_brz=39.2, d_kiss=41.5, d_oba1=43.64, d_oba2=45.3, d_oba3=47.07, d_net=49.9,
    e_prov=51.3, e_tri=52.5, e_1=53.7, e_1q=54.3, e_2=56.3, e_2q=57.0, e_3=59.5, e_3q=60.2, e_bumagi=62.0, e_zapisi=63.4, e_daty=64.4,
    f_konec=65.2, f_kiss=65.96, f_polgoda=66.9, f_konch=71.64,
)

EN_2014 = "I think the most going to be expected is some in effect de facto, but not explicit, arrangement…"
P20 = "20. Both countries commit to implement educational programs in schools and society aimed at promoting understanding and tolerance of different cultures…"
P21 = "21. Territories: Crimea, Luhansk and Donetsk will be recognized as de facto Russian, including by the United States. Kherson and Zaporizhzhia will be frozen along the line of contact, which will mean de facto recognition along the line of contact."
P22 = "22. After agreeing on future territorial arrangements, both the Russian Federation and Ukraine undertake not to change these arrangements by force."
RU21 = "Крым, Луганск и Донецк будут признаны де-факто российскими, в том числе Соединёнными Штатами."

# ── листы (рисуются один раз в 2× и кэшируются)
SW, SH = 760, 980          # лист в кадре при масштабе 1
_sheets = {}


def _draw_sheet(key):
    """возвращает (RGB 2×, словарь позиций: y строк с «de facto» в координатах листа ×2)"""
    s = 2
    im = C.paper(SW * s, SH * s, seed=7 if key == "left" else 11, tone=C.PAPER)
    d = ImageDraw.Draw(im)
    pos = {"defacto": []}
    fh = C.font("head_l", 22 * s)
    fs = C.font("head", 15 * s)
    fb = C.font("serif", 26 * s)
    x0 = 70 * s
    if key == "left":
        C.tracked(d, x0, 90 * s, "CSIS · ВАШИНГТОН · 14 НОЯБРЯ 2014", fh, C.INK + (255,), 0.18)
        C.tracked(d, x0, 122 * s, "ЗАПИСЬ ВЫСТУПЛЕНИЯ ЗБИГНЕВА БЖЕЗИНСКОГО · С. 6", fs, (110, 104, 96, 255), 0.22)
        d.line([x0, 150 * s, (SW - 70) * s, 150 * s], fill=(150, 142, 128), width=s)
        body = [EN_2014]
        y = 230 * s
    else:
        C.tracked(d, x0, 90 * s, "PEACE PLAN · 28 POINTS · НОЯБРЬ 2025", fh, C.INK + (255,), 0.18)
        C.tracked(d, x0, 122 * s, "ПЛАН ИЗ 28 ПУНКТОВ · ПО ПУБЛИКАЦИЯМ В ПРЕССЕ, 20–26 НОЯБРЯ 2025", fs, (110, 104, 96, 255), 0.22)
        d.line([x0, 150 * s, (SW - 70) * s, 150 * s], fill=(150, 142, 128), width=s)
        body = [P20, P21, P22]
        y = 200 * s
    maxw = (SW - 140)
    pos["p21"] = None
    for par in body:
        lines = C.wrap(par, "serif", 26, maxw)
        if par is P21:
            pos["p21"] = (y, y + len(lines) * 26 * 1.35 * s)
        for ln in lines:
            cur = x0
            for w in ln.split(" "):
                tw = d.textlength(w, font=fb)
                clean = "".join(ch for ch in w.lower() if ch.isalnum())
                d.text((cur, y), w, font=fb, fill=C.INK, anchor="ls")
                if clean in ("de", "facto"):
                    pos["defacto"].append((cur, y + 6 * s, cur + tw, y + 9 * s))
                cur += tw + d.textlength(" ", font=fb)
            y += 26 * 1.35 * s
        y += 22 * s
    return im, pos


def sheet(key):
    if key not in _sheets:
        _sheets[key] = _draw_sheet(key)
    return _sheets[key]


def place_sheet(frame, key, cx, cy, scale, a=1.0, hl=0.0, fill_k=1.0, zoom_focus=None):
    """вклеить лист в кадр: центр (cx,cy), масштаб; hl — подчёркивание de facto (0…1);
    fill_k — доля заполнения текстом (правый лист «заполняется»); zoom_focus — (fx,fy) точка листа ×2 → центр"""
    im, pos = sheet(key)
    im = im.copy()
    d = ImageDraw.Draw(im)
    if fill_k < 1.0:
        # текст ещё не «попал в прессу»: закрываем нижнюю часть листа бумагой
        yk = int(170 * 2 + (SH * 2 - 170 * 2) * fill_k)
        cover = C.paper(SW * 2, SH * 2, seed=11, tone=C.PAPER).crop((0, yk, SW * 2, SH * 2))
        im.paste(cover, (0, yk))
    if hl > 0:
        for (xa, ya, xb, yb) in pos["defacto"]:
            d.rectangle([xa, ya, xa + (xb - xa) * C.out_cubic(hl), yb], fill=C.RED)
    w2, h2 = int(SW * scale), int(SH * scale)
    if zoom_focus is None:
        small = im.resize((w2, h2), Image.LANCZOS)
        x, y = int(cx - w2 / 2), int(cy - h2 / 2)
    else:
        # вырезаем область вокруг фокуса, чтобы не масштабировать весь лист
        fx, fy = zoom_focus
        need_w, need_h = W / scale * 2 + 4, H / scale * 2 + 4
        bx0, by0 = int(max(0, fx - need_w / 2)), int(max(0, fy - need_h / 2))
        bx1, by1 = int(min(SW * 2, fx + need_w / 2)), int(min(SH * 2, fy + need_h / 2))
        crop = im.crop((bx0, by0, bx1, by1))
        small = crop.resize((int((bx1 - bx0) * scale / 2), int((by1 - by0) * scale / 2)), Image.LANCZOS)
        x = int(cx - (fx - bx0) * scale / 2)
        y = int(cy - (fy - by0) * scale / 2)
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    sh, pad = C.shadow_box(small.size, blur=26, a=int(150 * a))
    lay.alpha_composite(sh, (x - pad, y - pad + 10))
    sm = small.convert("RGBA")
    sm.putalpha(int(255 * a))
    lay.alpha_composite(sm, (x, y))
    frame.alpha_composite(lay)
    return pos


def window(frame, cx, cy, z, size=(W, H)):
    """окно в полном кадре: центр (cx,cy в долях), приближение z, результат size (своё кадрирование, без клампа движка)"""
    ow, oh = size
    bw = W / z
    bh = bw * oh / ow
    x0 = min(max(0, cx * W - bw / 2), W - bw)
    y0 = min(max(0, cy * H - bh / 2), H - bh)
    return frame.crop((int(x0), int(y0), int(x0 + bw), int(y0 + bh))).resize((ow, oh), Image.LANCZOS)


# Бжезинский в записи Atlantic Council сидит у правого края кадра (центр ≈0,88 по ширине)
BRZ_CX, BRZ_CY = 0.88, 0.40


def bg(t):
    img = Image.new("RGB", (W, H), C.BG)
    return C.vignette(img, 0.4).convert("RGBA")


# ── A: два листа, 11 лет
def s_a(t):
    img = bg(t)
    k_in = C.seg(t, 0.0, 1.0)
    # левый лист: стенограмма — стоит с самого начала (пришёл из К1)
    kz = C.seg(t, T["a_otkr"], T["a_otkr"] + 1.6)          # наезд на пункт 21
    kslide = C.out_cubic(C.seg(t, T["a_plan"], T["a_plan"] + 1.2))   # правый лист подъезжает к центру
    fill = C.seg(t, T["a_pressa"], T["a_plan"] + 1.0)      # «попадает в прессу» — текст проявляется
    base_scale = 0.78
    lx = W / 2 - 440 - 160 * kslide
    la = (1 - 0.7 * kslide) * (1 - kz)
    if la > 0:
        place_sheet(img, "left", lx, H / 2 + 20, base_scale, a=la * k_in, hl=1.0)
    # правый лист
    _, pos = sheet("right")
    y21 = (pos["p21"][0] + pos["p21"][1]) / 2
    if kz <= 0:
        rx = W / 2 + 440 - 440 * kslide
        place_sheet(img, "right", rx, H / 2 + 20, base_scale + 0.1 * kslide, a=k_in, fill_k=fill)
    else:
        zc = C.in_out(kz)
        scale = base_scale + 0.1 + (2.3 - base_scale - 0.1) * zc
        # фокус скользит от центра листа к пункту 21
        fx = SW
        fy = SH + (y21 - SH) * zc
        place_sheet(img, "right", W / 2, H / 2 + 20 - 40 * zc, scale, a=1.0, zoom_focus=(fx, fy))
    # годы бегут между листами: 2014 → 2025
    ky = C.seg(t, T["nar_a"], T["a_noyabr"] + 0.4) * (1 - C.seg(t, T["a_pressa"], T["a_pressa"] + 0.5))
    if ky > 0:
        yr = 2014 + int(round(11 * C.out_cubic(C.seg(t, T["nar_a"], T["a_noyabr"]))))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        f = C.font("head", 150 * SS)
        a = int(255 * C.smoother(ky))
        C.tracked(d, W / 2 * SS, (H / 2 + 50) * SS, str(yr), f, C.WHITE + (a,), 0.04, "ms")
        f2 = C.font("head_l", 30 * SS)
        kk = C.seg(t, T["nar_a"] + 0.3, T["nar_a"] + 0.8)
        C.tracked(d, W / 2 * SS, (H / 2 + 100) * SS, "11 ЛЕТ", f2, C.GREY + (int(255 * kk * C.smoother(ky)),), 0.3, "ms")
        img.alpha_composite(C.done(lay))
    tag = K.date_tag("НОЯБРЬ 2025", C.seg(t, T["a_noyabr"], T["a_noyabr"] + 0.6) * (1 - kz), sub="план из 28 пунктов")
    if tag is not None:
        img.alpha_composite(tag)
    cap = C.caption("Пункт 21", "план из 28 пунктов", "ноябрь 2025", C.seg(t, T["a_otkr"] + 0.8, T["a_otkr"] + 1.4))
    if cap is not None:
        img.alpha_composite(cap)
    return img.convert("RGB")


# ── B: Ольга читает пункт 21
def s_b(t):
    img = bg(t)
    _, pos = sheet("right")
    y21 = (pos["p21"][0] + pos["p21"][1]) / 2
    k_hl = C.seg(t, T["olga"] + 1.0, T["olga"] + 1.7)
    place_sheet(img, "right", W / 2, H / 2 - 20, 2.3, a=1.0, hl=k_hl, zoom_focus=(SW, y21))
    img.alpha_composite(K1.band(None, RU21, 0.0, C.seg(t, T["olga"], T["olga"] + 0.45), hl_ru=("де-факто",)))
    cap = C.caption("Пункт 21", "план из 28 пунктов", "ноябрь 2025", 1.0)
    img.alpha_composite(cap)
    return img.convert("RGB")


# ── C: то же самое слово / нет в живых
def s_c(t):
    if t < T["b_net"]:
        img = bg(t)
        k = C.seg(t, T["b_tozhe"], T["b_tozhe"] + 0.6)
        sc = 0.72
        pl = place_sheet(img, "left", W / 2 - 420, H / 2 + 20, sc, a=1.0, hl=1.0)
        pr = place_sheet(img, "right", W / 2 + 420, H / 2 + 20, sc, a=1.0, hl=1.0)
        # красная нить между словами «de facto» на двух листах
        kl = C.seg(t, T["b_tozhe"] + 0.4, T["b_tozhe"] + 1.3)
        if kl > 0:
            def to_frame(pos, cx, cy):
                xa, ya, xb, yb = pos["defacto"][0]
                return (cx - SW * sc / 2 + xa * sc / 2, cy - SH * sc / 2 + ya * sc / 2), (cx - SW * sc / 2 + xb * sc / 2, cy - SH * sc / 2 + ya * sc / 2)
            (ax0, ay), (ax1, _) = to_frame(pl, W / 2 - 420, H / 2 + 20)
            (bx0, by), (bx1, _) = to_frame(pr, W / 2 + 420, H / 2 + 20)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            e = C.out_cubic(kl)
            x_end = ax1 + (bx0 - ax1) * e
            y_end = ay + (by - ay) * e
            d.line([(ax1 * SS, ay * SS), (x_end * SS, y_end * SS)], fill=C.RED + (230,), width=3 * SS)
            r = 6 * SS
            d.ellipse([x_end * SS - r, y_end * SS - r, x_end * SS + r, y_end * SS + r], fill=C.RED + (255,))
            img.alpha_composite(C.done(lay))
        ttl = C.text_layer(["ТО ЖЕ САМОЕ СЛОВО"], "head_l", 40, C.WHITE, W / 2, SAFE_Y + 100, "ms", track=0.3, a=C.seg(t, T["b_tozhe"] + 0.2, T["b_tozhe"] + 0.7))
        img.alpha_composite(ttl)
        img = img.convert("RGB")
        return C.fade(img, 1 - 0.5 * C.seg(t, T["b_net"] - 0.4, T["b_net"]))
    # Бжезинский, Atlantic Council 2014 — 11 лет спустя его уже нет
    tl = t - T["b_net"]
    v = window(K1.vid("brz_ac.mp4", 0.0).at(tl), BRZ_CX, BRZ_CY, 1.8)
    img = C.film_look(v, t, k=0.25, scratches=False)
    img = C.vignette(img, 0.35)
    k = C.seg(t, T["b_net"], T["b_net"] + 0.5)
    img = C.fade(img, 0.65 + 0.35 * k)
    pl = K1.plate("Збигнев Бжезинский", "1928 — 2017 · умер за восемь лет до плана", C.seg(t, T["b_net"] + 0.3, T["b_net"] + 0.8))
    cap = C.caption("Вашингтон", "апрель 2014", "Atlantic Council", C.seg(t, T["b_net"] + 0.3, T["b_net"] + 0.9))
    return C.over(img, pl, cap).convert("RGB")


# ── D: «это не прогноз, это план» / начертили
_ua_base = None


def ua_base():
    global _ua_base
    if _ua_base is None:
        _ua_base = K.base(okno=K.UA, hot="Ukraine")
    return _ua_base


def s_d(t):
    if t < T["c_nichego"] + 1.2:
        img = Image.new("RGB", (W, H), C.BG)
        img = C.vignette(img, 0.45)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kq = C.seg(t, T["c_quote"], T["c_quote"] + 0.5)
        kp = C.seg(t, T["c_plan"], T["c_plan"] + 0.5)
        ksub = C.seg(t, T["c_pod"] + 0.3, T["c_pod"] + 0.9) * (1 - 0.6 * kq)
        C.tracked(d, W / 2 * SS, (H / 2 - 150) * SS, "ПОД ТАКИМИ ФИЛЬМАМИ ЗРИТЕЛИ ПИШУТ ОДНО И ТО ЖЕ", C.font("head_l", 40 * SS), C.WHITE + (int(255 * C.smoother(ksub)),), 0.28, "ms")
        f = C.font("head", 120 * SS)
        if kq > 0:
            dx = (1 - C.out_cubic(kq)) * 40
            C.tracked(d, (W / 2 - dx) * SS, (H / 2 + 10) * SS, "«ЭТО НЕ ПРОГНОЗ.", f, C.WHITE + (int(255 * C.smoother(kq)),), 0.02, "ms")
        if kp > 0:
            dx = (1 - C.out_cubic(kp)) * 40
            C.tracked(d, (W / 2 + dx) * SS, (H / 2 + 150) * SS, "ЭТО ПЛАН»", f, C.RED + (int(255 * C.smoother(kp)),), 0.02, "ms")
        kn = C.seg(t, T["c_nichego"], T["c_nichego"] + 0.5)
        if kn > 0:
            C.tracked(d, W / 2 * SS, (H / 2 + 250) * SS, "НИЧЕГО НЕ ПРЕДВИДЕЛИ — НАЧЕРТИЛИ, А ОСТАЛЬНЫЕ ИСПОЛНИЛИ", C.font("head_l", 30 * SS), C.GREY + (int(255 * C.smoother(kn)),), 0.26, "ms")
        img = C.over(img, C.done(lay)).convert("RGB")
        return C.fade(img, 1 - 0.6 * C.seg(t, T["c_nachert"] - 0.5, T["c_nachert"]))
    # карта: линию «чертят», зону заливают
    img = ua_base().copy()
    k_in = C.seg(t, T["c_nachert"] - 0.4, T["c_nachert"] + 0.3)
    kl = C.seg(t, T["c_nachert"], T["c_nachert"] + 2.0)
    line = K.line_layer(K.LINE_NOW, kl, okno=K.UA, color=C.RED, width=5, glow=True, head=True) if kl > 0 else None
    kz = C.seg(t, T["c_ostal"], T["c_ostal"] + 1.4)
    zone = K.zone_layer(K.ZONE_2022, kz, okno=K.UA, color=C.RED, fill_a=55, outline=False, hatch=True) if kz > 0 else None
    cities = K.city_layer(["Киев", "Донецк", "Севастополь"], C.seg(t, T["c_nachert"] + 0.5, T["c_nachert"] + 1.2), okno=K.UA, px=24)
    lab = C.text_layer(["«НАЧЕРТИЛИ»"], "head_l", 44, C.WHITE, SAFE_X, SAFE_Y + 110, "ls", track=0.3, a=C.seg(t, T["c_nachert"] + 0.3, T["c_nachert"] + 0.8) * (1 - 0.5 * kz))
    lab2 = C.text_layer(["«ИСПОЛНИЛИ»"], "head_l", 44, C.WHITE, SAFE_X, SAFE_Y + 170, "ls", track=0.3, a=C.seg(t, T["c_ostal"] + 0.3, T["c_ostal"] + 0.8))
    kv = C.seg(t, T["d_obvin"], T["d_obvin"] + 0.6)
    ver = None
    if kv > 0:
        ver = C.text_layer(["ОБВИНЕНИЕ СЕРЬЁЗНОЕ.", "И ЕГО МОЖНО ПРОВЕРИТЬ."], "head", 48, C.WHITE, W - SAFE_X, H - SAFE_Y - 120, "rs", track=0.1, lead=1.25, a=kv)
    out = C.over(img, zone, line, cities, lab, lab2, ver).convert("RGB")
    out = C.fade(out, k_in)
    return C.fade(out, 1 - 0.5 * C.seg(t, T["d_dvoe"] - 0.4, T["d_dvoe"]))


# ── E: двое
def half(frame, side, cx_src=0.5):
    """половина кадра 960×1080 из полного кадра: окно вокруг cx_src"""
    x0 = int(max(0, min(W - 960, W * cx_src - 480)))
    return frame.crop((x0, 0, x0 + 960, H))


def s_e(t):
    tl = t - T["d_dvoe"]
    vb = K1.vid("brz_ac.mp4", 6.0).at(tl)
    vk = K1.vid("kiss_close_a.mp4", 0.0).at(tl)
    img = Image.new("RGB", (W, H), C.BG)
    kn = C.seg(t, T["d_net"], T["d_net"] + 0.8)
    # плёночный вид — на полном кадре (зерно движка считается на W×H), потом вырезаем половину
    left = window(C.film_look(vb, t, k=0.25, scratches=False), BRZ_CX, BRZ_CY, 2.0, size=(960, H))
    right = window(vk, 0.5, 0.42, 1.15, size=(960, H))
    if kn > 0:
        left = Image.blend(left, left.convert("L").convert("RGB"), kn)
        right = Image.blend(right, right.convert("L").convert("RGB"), kn)
    k_in = C.seg(t, T["d_dvoe"], T["d_dvoe"] + 0.5)
    e = C.out_cubic(k_in)
    img.paste(left, (int(-960 * (1 - e)), 0))
    img.paste(right, (int(960 + 960 * (1 - e)), 0))
    img = C.vignette(img, 0.3)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.rectangle([(W / 2 - 2) * SS, 0, (W / 2 + 2) * SS, H * SS], fill=C.BG + (int(255 * e),))
    img = C.over(img, C.done(lay))
    # имена и должности
    pb = K1.plate("Збигнев Бжезинский", "советник президента Картера · 1977–1981" if t >= T["d_oba1"] else "", C.seg(t, T["d_brz"], T["d_brz"] + 0.5), x=SAFE_X, y=SAFE_Y + 70)
    pk = K1.plate("Генри Киссинджер", "госсекретарь США · 1973–1977" if t >= T["d_oba1"] else "", C.seg(t, T["d_kiss"], T["d_kiss"] + 0.5), x=W / 2 + 40, y=SAFE_Y + 70)
    # «вечный соперник» — между ними
    kv = C.seg(t, T["d_oba2"], T["d_oba2"] + 0.5)
    vs = C.text_layer(["ВСЮ ЖИЗНЬ СПОРИЛИ ДРУГ С ДРУГОМ"], "head_l", 30, C.GREY, W / 2, H - SAFE_Y - 60, "ms", track=0.3, a=kv) if kv > 0 else None
    # слова о Крыме и Донбассе — окно карты в углу
    km = C.seg(t, T["d_oba3"], T["d_oba3"] + 0.6) * (1 - C.seg(t, T["d_net"], T["d_net"] + 0.4))
    mp = K1.map_panel(t, km, W / 2 - K1.PW / 2, H - SAFE_Y - K1.PH - 110, label="КРЫМ · ДОНБАСС", point=(34.1, 45.0), t0=T["d_oba3"]) if km > 0 else None
    # годы жизни
    yrs = None
    if kn > 0:
        yrs = C.layer()
        d = ImageDraw.Draw(yrs)
        f = C.font("head", 64 * SS)
        a = int(255 * C.smoother(kn))
        C.tracked(d, (W / 4) * SS, (H - SAFE_Y - 90) * SS, "1928 — 2017", f, C.WHITE + (a,), 0.06, "ms")
        C.tracked(d, (3 * W / 4) * SS, (H - SAFE_Y - 90) * SS, "1923 — 2023", f, C.WHITE + (a,), 0.06, "ms")
        C.tracked(d, W / 2 * SS, (H - SAFE_Y - 30) * SS, "ОБОИХ УЖЕ НЕТ", C.font("head_l", 30 * SS), C.GREY + (a,), 0.3, "ms")
        yrs = C.done(yrs)
    capb = C.caption("Вашингтон", "апрель 2014", "Atlantic Council", C.seg(t, T["d_brz"] + 0.3, T["d_brz"] + 0.9) * (1 - kv), y=H - 92, x=SAFE_X)
    capk = C.caption("Нью-Йорк", "июнь 2023", "Bloomberg", C.seg(t, T["d_kiss"] + 0.3, T["d_kiss"] + 0.9) * (1 - kv), y=H - 92, x=W / 2 + 40)
    return C.over(img, pb, pk, capb, capk, vs, mp, yrs).convert("RGB")


# ── F: три вопроса
def s_f(t):
    img = Image.new("RGB", (W, H), C.BG)
    img = C.vignette(img, 0.45)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    kh = C.seg(t, T["e_tri"], T["e_tri"] + 0.5)
    C.tracked(d, W / 2 * SS, (SAFE_Y + 130) * SS, "ТРИ ВОПРОСА", C.font("head", 56 * SS), C.WHITE + (int(255 * C.smoother(kh)),), 0.2, "ms")
    if kh > 0:
        half_w = 120 * SS * C.out_cubic(kh)
        d.rectangle([W / 2 * SS - half_w, (SAFE_Y + 148) * SS, W / 2 * SS + half_w, (SAFE_Y + 151) * SS], fill=C.RED + (255,))
    items = [("1", "КТО СКАЗАЛ РАНЬШЕ?", T["e_1"], T["e_1q"]), ("2", "БЫЛ ЛИ ДОСТУП?", T["e_2"], T["e_2q"]), ("3", "ЧЕЙ ПОЧЕРК?", T["e_3"], T["e_3q"])]
    fn = C.font("head", 150 * SS)
    fq = C.font("head_r", 54 * SS)
    for i, (num, q, t0, t1) in enumerate(items):
        y = (SAFE_Y + 300 + i * 170)
        kn = C.seg(t, t0, t0 + 0.4)
        if kn <= 0:
            continue
        dx = (1 - C.out_cubic(kn)) * 60
        C.tracked(d, (SAFE_X + 140 - dx) * SS, (y + 40) * SS, num, fn, C.RED + (int(255 * C.smoother(kn)),), 0.0, "rs")
        kq = C.seg(t, t1, t1 + 0.4)
        if kq > 0:
            C.tracked(d, (SAFE_X + 200) * SS, (y + 20) * SS, q, fq, C.WHITE + (int(255 * C.smoother(kq)),), 0.08)
    # только бумаги, записи и даты
    words = [("БУМАГИ", T["e_bumagi"]), ("ЗАПИСИ", T["e_zapisi"]), ("ДАТЫ", T["e_daty"])]
    fw = C.font("head_l", 34 * SS)
    xw = W - SAFE_X
    for i, (wd, t0) in enumerate(reversed(words)):
        kw = C.seg(t, t0, t0 + 0.4)
        if kw <= 0:
            continue
        tw = C.text_w(d, wd, fw, 0.3)
        C.tracked(d, xw * SS, (H - SAFE_Y - 40) * SS, wd, fw, C.GREY + (int(255 * C.smoother(kw)),), 0.3, "rs")
        xw -= tw / SS + 48
        if i < 2:
            d.ellipse([(xw + 20) * SS - 4 * SS, (H - SAFE_Y - 52) * SS - 4 * SS, (xw + 20) * SS + 4 * SS, (H - SAFE_Y - 52) * SS + 4 * SS], fill=C.RED + (int(255 * C.smoother(kw)),))
    ko = C.seg(t, T["e_bumagi"] - 0.3, T["e_bumagi"] + 0.2)
    if ko > 0:
        C.tracked(d, (SAFE_X) * SS, (H - SAFE_Y - 40) * SS, "ТОЛЬКО", fw, C.GREY + (int(255 * C.smoother(ko)),), 0.3)
    return C.over(img, C.done(lay)).convert("RGB")


# ── G: Киссинджер 2023
def s_g(t):
    tl = t - T["f_konec"]
    v = K1.vid("kiss_close_b.mp4", 0.0, zoom=1.08, cx=0.5, cy=0.4).at(tl)
    p = C.clamp(tl / (DUR - T["f_konec"]))
    img = C.kb(v, p, zoom=0.07, cx=0.5, cy=0.4)
    img = C.vignette(img, 0.3)
    img = C.fade(img, C.seg(t, T["f_konec"], T["f_konec"] + 0.5))
    pl = K1.plate("Генри Киссинджер", "100 лет · последние интервью", C.seg(t, T["f_kiss"], T["f_kiss"] + 0.5))
    cap = C.caption("Нью-Йорк", "июнь 2023", "Bloomberg", C.seg(t, T["f_kiss"] + 0.3, T["f_kiss"] + 0.9))
    kp = C.seg(t, T["f_polgoda"], T["f_polgoda"] + 0.5)
    tag = K.date_tag("ЗА ПОЛГОДА ДО СМЕРТИ", kp, px=44, sub="умер 29 ноября 2023") if kp > 0 else None
    return C.over(img, pl, cap, tag).convert("RGB")


def frame(t):
    if t < T["olga"]:
        img = s_a(t)
    elif t < T["b_tozhe"]:
        img = s_b(t)
    elif t < T["c_pod"]:
        img = s_c(t)
    elif t < T["d_dvoe"]:
        img = s_d(t)
    elif t < T["e_prov"]:
        img = s_e(t)
    elif t < T["f_konec"]:
        img = s_f(t)
    else:
        img = s_g(t)
    return C.grain(img.convert("RGB"), t, 0.02)


SFX = [
    ("thud.mp3", T["nar_a"], 0.25),            # листы
    ("swoosh.mp3", T["a_plan"], 0.3),          # правый лист подъезжает
    ("whoosh.mp3", T["a_otkr"], 0.3),          # наезд на пункт 21
    ("tick.mp3", T["olga"] + 1.0, 0.3),        # подчёркивание
    ("swoosh.mp3", T["b_tozhe"] + 0.4, 0.3),   # нить
    ("click.mp3", T["b_net"], 0.25),
    ("thud.mp3", T["c_quote"], 0.3),
    ("thud.mp3", T["c_plan"], 0.35),
    ("scribble.mp3", T["c_nachert"], 0.35),    # карандаш по карте
    ("swoosh.mp3", T["d_dvoe"], 0.3),          # сплит
    ("click.mp3", T["d_brz"], 0.25),
    ("click.mp3", T["d_kiss"], 0.25),
    ("tick.mp3", T["d_net"], 0.3),
    ("thud.mp3", T["e_tri"], 0.3),
    ("tick.mp3", T["e_1"], 0.3), ("tick.mp3", T["e_2"], 0.3), ("tick.mp3", T["e_3"], 0.3),
    ("whoosh.mp3", T["f_konec"], 0.25),
]


def render_chunk(args):
    i0, i1, out = args
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close()
    p.wait()
    return out


def mix(silent, final):
    """Сведение звука куска: голос voice_K2.mp3 + музыка + sfx поверх немого видео (remux.py зовёт отдельно)."""
    # музыка: eyes продолжается с того места, где кончился К1 (97,205 с), уходит к «Под фильмами» (22 с);
    # с 22 с — mystery, тихо (−23 дБ), без спада в конце (стык с К3)
    K1_END = 97.205
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_K2.mp3"),
              "-i", os.path.join(HERE, "zvuk", "eyes.mp3"), "-i", os.path.join(HERE, "zvuk", "mystery.mp3")]
    parts = [
        "[2:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=out:st=%.2f:d=3,volume=0.08[m1]" % (K1_END, K1_END + T["c_pod"] + 0.5, T["c_pod"] - 2.5),
        "[3:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=2.5,volume=0.07,adelay=%d|%d[m2]" % (DUR - T["c_pod"] + 1.0, int(T["c_pod"] * 1000 - 1000), int(T["c_pod"] * 1000 - 1000)),
    ]
    mix = ["[1:a]", "[m1]", "[m2]"]
    for j, (name, at, vol) in enumerate(SFX):
        inputs += ["-i", os.path.join(HERE, "zvuk", name)]
        ms = int(at * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (4 + j, vol, ms, ms, j))
        mix.append("[s%d]" % j)
    fc = ";".join(parts) + ";" + "".join(mix) + "amix=inputs=%d:duration=first:normalize=0[a]" % len(mix)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="out")
    ap.add_argument("--frame", type=float, default=None)
    ap.add_argument("--png", default="probe.png")
    a = ap.parse_args()
    if a.frame is not None:
        frame(a.frame).save(a.png)
        print("saved", a.png)
        return
    os.makedirs(a.out, exist_ok=True)
    n = int(round(DUR * FPS))
    step = int(math.ceil(n / a.workers))
    jobs = [(i, min(n, i + step), os.path.join(a.out, "chunk_%02d.mp4" % (i // step))) for i in range(0, n, step)]
    from multiprocessing import Pool
    with Pool(a.workers) as pool:
        outs = pool.map(render_chunk, jobs)
    lst = os.path.join(a.out, "list.txt")
    with open(lst, "w") as f:
        for o in outs:
            f.write("file '%s'\n" % os.path.abspath(o))
    silent = os.path.join(a.out, "video.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    final = os.path.join(a.out, "F001_K2.mp4")
    mix(silent, final)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/1.8,scale=384:-1,tile=8x5",
                    "-frames:v", "1", "-update", "1", os.path.join(a.out, "F001_K2_sheet.jpg")], check=True)
    print("done", final)


if __name__ == "__main__":
    main()
