#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F001 · К3 — разбор речи: три «вещи» (2:50,0–6:43,1; 233,1 с).
Три тона для трёх вещей (палитра фильма: красный — линии и числа, белый, серый):
  1 ОЖИДАЮ — прогноз  → красная метка
  2 ПРЕДЛАГАЮ — предложение → белая метка
  3 ХОТЕЛ БЫ — пожелание → серая метка
Общие слои (полоса речи, диаграмма голоса, имя героя, окно карты) — из render_k1.

Запуск (облако):  python3 render_k3.py --workers 4 --out out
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
from render_k2 import window  # своё кадрирование окна в полном кадре

DUR = 233.085
SAFE_X, SAFE_Y = 96, 54

# диаграмма голоса в К1 читает voice_K1 — подменяем звук на К3 (один раз на процесс при импорте)
_raw = subprocess.run([C.ffmpeg(), "-nostdin", "-loglevel", "error", "-i", os.path.join(HERE, "voice", "voice_K3.mp3"),
                       "-f", "s16le", "-ac", "1", "-ar", str(K1._SR), "-"], capture_output=True).stdout
K1._AUDIO = np.frombuffer(_raw, np.int16).astype(np.float32) / 32768.0

T = dict(
    a_start=2.0, a_odna=4.22, a_tri=7.42, a_razn=9.42,
    b_vesh1=12.82, orig1=13.91, olga1=25.0,
    c_nezhdu=31.81, c_nado=33.56, c_budet=34.8, c_prognoz=35.9, c_objasn=36.91, c_maski=39.8, c_krym=42.52, c_12=43.56,
    orig2=47.69, olga2=49.61,
    e_vyvod=51.92, e_risk=53.0, e_zhestko=58.3, e_ocenka=59.62, e_chertezh=60.81,
    f_vesh2=62.24, f_ton=64.95, f_publ=67.59, f_sporno=69.6,
    orig3=72.71, olga3=83.63,
    h_fevral=93.13, h_munich=94.16, h_formula=96.56, h_econ=97.3, h_blok=99.28, h_vozr=101.69, h_finl=103.45, h_stoyal=104.98,
    h_nezhdu=107.77, h_davayte=109.3, h_predl=110.5, h_zapomni=111.37,
    i_vesh3=114.12, i_granicy=116.79, i_rayony=120.01, i_status=122.17, i_donbass=124.97, i_krym=126.89, i_kogda=129.87, i_esli=132.24, i_vozm1=134.16, i_sovm=135.05, i_vozm2=137.3,
    j_pause=138.43, j_mesto=139.93, j_opis=144.39, j_osen=147.85, j_izmat=149.5, j_davit=151.49, j_poka=153.5,
    k_dalshe=157.13, k_stolk=158.79, k_barroso=163.62, k_namek=169.62, k_ocenka=173.06, k_sem=174.1,
    orig4=177.83, olga4=188.67,
    m_pervaya=197.65, m_vtoruyu=200.65, m_nuzhno=204.0, m_oruzhie=205.4, m_nenast=208.57, m_goroda=209.6, m_pobedit=212.87, m_gorod=216.01, m_zapomni=220.16,
    n_itak=221.55, n_krym=222.9, n_nato=224.6, n_donbass=226.47, n_odnoy=229.53, n_vybir=231.21,
)

# планы хроники Крыма: (с, по, файл в archiv/ — режется в облаке archiv_prep.sh, подпись место·дата·источник)
CRIMEA_CUTS = [
    (T["c_maski"], T["c_maski"] + 2.7, "crimea_a.mp4", ("Чонгар, въезд в Крым", "9 марта 2014", "блокпост · Wikimedia Commons, CC BY")),
    (T["c_maski"] + 2.7, T["c_maski"] + 5.3, "crimea_b.mp4", ("Джанкой", "16 марта 2014", "день референдума · Wikimedia Commons, CC BY")),
    (T["c_maski"] + 5.3, T["orig2"], "crimea_c.mp4", ("Севастополь", "28 февраля 2014", "блокпост на въезде · Wikimedia Commons, CC BY")),
]

EN1 = "I don't anticipate an outcome, looking at it even optimistically, in which Russia gets on its knees and returns Crimea to Ukraine."
RU1 = "Я не жду исхода, даже если смотреть оптимистично, при котором Россия встанет на колени и вернёт Крым Украине."
EN2 = "Not a single one fired a shot."
RU2 = "Ни один не сделал ни единого выстрела."
EN3 = "…while we fully support Ukraine's long road to full European membership, we do not envisage it leading to full Ukrainian membership in NATO."
RU3 = "Мы полностью поддерживаем долгий путь Украины к полному членству в Европе, но не видим, чтобы он вёл к полному членству Украины в НАТО."
EN4 = "…an all-out attack would certainly bring the Europeans and the Americans together, although perhaps too late to do much good for the Ukrainians."
RU4 = "Полномасштабное нападение наверняка сплотило бы европейцев и американцев. Хотя, возможно, слишком поздно, чтобы это сильно помогло украинцам."

TONES = {1: C.RED, 2: C.WHITE, 3: C.GREY}
NAMES = {1: ("ОЖИДАЮ", "ПРОГНОЗ"), 2: ("ПРЕДЛАГАЮ", "ПРЕДЛОЖЕНИЕ"), 3: ("ХОТЕЛ БЫ", "ПОЖЕЛАНИЕ")}


# ── метка-чип вещи (справа сверху): номер, слово, что это
def chip(n, k, x=W - SAFE_X, y=SAFE_Y + 70):
    if k <= 0:
        return None
    im = C.layer()
    d = ImageDraw.Draw(im)
    a = int(255 * C.smoother(k))
    col = TONES[n]
    f1 = C.font("head", 44 * SS)
    f2 = C.font("head_l", 24 * SS)
    word, what = NAMES[n]
    dx = (1 - C.out_cubic(k)) * 30
    C.tracked(d, (x + dx) * SS, y * SS, "%d · %s" % (n, word), f1, C.WHITE + (a,), 0.08, "rs")
    C.tracked(d, (x + dx) * SS, (y + 34) * SS, what, f2, C.GREY + (a,), 0.3, "rs")
    d.rectangle([(x - 220) * SS, (y + 46) * SS, x * SS, (y + 50) * SS], fill=col + (a,))
    return C.done(im)


DT_Y_CHIP = SAFE_Y + 250   # плашка даты в сценах, где справа сверху стоит чип: один угол — одна надпись (его замечание 22.12)


# ── засвет на склейке (D4 из библиотеки): белая вспышка 0,09 с на стыке
def flash(img, t, times, dur=0.09, amp=0.8):
    for f in times:
        if 0 <= t - f < dur:
            a = amp * (1 - (t - f) / dur)
            return Image.blend(img.convert("RGB"), Image.new("RGB", img.size, (255, 255, 255)), a)
    return img


# ── трещины расползаются (P36): красные ломаные из точки, растут с k
def cracks_layer(k, cx, cy, seed=7, n=9, length=900, color=None):
    if k <= 0:
        return None
    import random
    rnd = random.Random(seed)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    col = (color or C.RED) + (int(230 * min(1.0, k * 1.5)),)
    for i in range(n):
        ang = -math.pi / 2 + (i - n / 2) * 0.42 + rnd.uniform(-0.15, 0.15)
        x, y = cx, cy
        pts = [(x, y)]
        total = 0.0
        while total < length * C.out_cubic(k):
            step = rnd.uniform(28, 70)
            ang += rnd.uniform(-0.55, 0.55)
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            total += step
            pts.append((x, y))
        if len(pts) > 1:
            d.line([(px * SS, py * SS) for px, py in pts], fill=col, width=max(1, int(3 * SS - i % 3)))
            # ветки
            for j in range(2, len(pts) - 1, 3):
                bx, by = pts[j]
                ba = ang + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.2)
                bl = rnd.uniform(60, 160)
                d.line([(bx * SS, by * SS), ((bx + math.cos(ba) * bl) * SS, (by + math.sin(ba) * bl) * SS)], fill=col, width=max(1, int(2 * SS)))
    return C.done(lay)


# ── стрелки наступления на карте (P13): несколько параллельных стрелок выезжают с востока
def arrows_layer(t, t0, okno, rows, color=None, length=0.28, dur=1.2, stagger=0.22, width=12):
    """rows — список (lon_from, lat, lon_to); стрелка j стартует в t0 + j*stagger"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    col = color or C.RED
    drawn = False
    for j, (lon_a, lat, lon_b) in enumerate(rows):
        k = C.seg(t, t0 + j * stagger, t0 + j * stagger + dur)
        if k <= 0:
            continue
        drawn = True
        e = C.out_cubic(k)
        xa, ya = okno.xy(lon_a, lat)
        xb, yb = okno.xy(lon_b, lat)
        xe, ye = xa + (xb - xa) * e, ya + (yb - ya) * e
        a = int(235 * min(1.0, k * 2))
        d.line([(xa * SS, ya * SS), (xe * SS, ye * SS)], fill=col + (a,), width=width * SS)
        hx = -1 if xb < xa else 1
        hw = width * 1.9
        d.polygon([(xe * SS, ye * SS), ((xe - hx * hw * 1.6) * SS, (ye - hw) * SS), ((xe - hx * hw * 1.6) * SS, (ye + hw) * SS)], fill=col + (a,))
    return C.done(lay) if drawn else None


# ── лист стенограммы с тремя вещами (2×, кэш)
SW, SH = 900, 980
_sheet = None


def sheet():
    """лист: заголовок, три блока с метками 1/2/3 слева; возвращает (im 2×, позиции меток ×2)"""
    global _sheet
    if _sheet is None:
        s = 2
        im = C.paper(SW * s, SH * s, seed=5, tone=C.PAPER)
        d = ImageDraw.Draw(im)
        fh = C.font("head_l", 22 * s)
        fs = C.font("head", 15 * s)
        fb = C.font("serif", 24 * s)
        fl = C.font("head", 20 * s)
        x0 = 110 * s
        C.tracked(d, 60 * s, 90 * s, "CSIS · ВАШИНГТОН · 14 НОЯБРЯ 2014", fh, C.INK + (255,), 0.18)
        C.tracked(d, 60 * s, 122 * s, "СТЕНОГРАММА ВЫСТУПЛЕНИЯ ЗБИГНЕВА БЖЕЗИНСКОГО · С. 4–6", fs, (110, 104, 96, 255), 0.22)
        d.line([60 * s, 150 * s, (SW - 60) * s, 150 * s], fill=(150, 142, 128), width=s)
        blocks = [
            (1, "с. 6", EN1),
            (2, "с. 5", EN3),
            (3, "с. 5", "Russia accepts the existing borders of Ukraine; the contested districts get a special status… (пересказ, с. 5)"),
        ]
        y = 220 * s
        marks = {}
        for n, page, txt in blocks:
            lines = C.wrap(txt, "serif", 24, SW - 200)
            y0 = y
            for ln in lines:
                d.text((x0, y), ln, font=fb, fill=C.INK, anchor="ls")
                y += 24 * 1.4 * s
            C.tracked(d, 60 * s, y0, page.upper(), fs, (110, 104, 96, 255), 0.2)
            marks[n] = (60 * s, y0 - 20 * s, 60 * s + 8 * s, y)
            y += 46 * s
        _sheet = (im, marks)
    return _sheet


def sheet_scene(t, k_in, marks_k, focus_n=None, zoom=1.0, labels=None):
    """лист на графите; marks_k — {n: k} появление цветных меток; focus_n — наезд к блоку"""
    img = C.vignette(Image.new("RGB", (W, H), C.BG), 0.4).convert("RGBA")
    im, marks = sheet()
    im = im.copy()
    d = ImageDraw.Draw(im)
    for n, k in (marks_k or {}).items():
        if k <= 0:
            continue
        xa, ya, xb, yb = marks[n]
        col = TONES[n]
        d.rectangle([xa, ya, xa + 10, ya + (yb - ya) * C.out_cubic(k)], fill=col)
    scale = 0.92 * zoom
    if focus_n is None:
        cx, cy = W / 2, H / 2 + 30
        fx, fy = SW, SH
    else:
        xa, ya, xb, yb = marks[focus_n]
        fx, fy = SW, (ya + yb) / 2
        cx, cy = W / 2, H / 2
    need_w, need_h = W / scale * 2 + 4, H / scale * 2 + 4
    bx0, by0 = int(max(0, fx - need_w / 2)), int(max(0, fy - need_h / 2))
    bx1, by1 = int(min(SW * 2, fx + need_w / 2)), int(min(SH * 2, fy + need_h / 2))
    crop = im.crop((bx0, by0, bx1, by1))
    small = crop.resize((int((bx1 - bx0) * scale / 2), int((by1 - by0) * scale / 2)), Image.LANCZOS)
    x = int(cx - (fx - bx0) * scale / 2)
    y = int(cy - (fy - by0) * scale / 2)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh, pad = C.shadow_box(small.size, blur=26, a=int(150 * k_in))
    lay.alpha_composite(sh, (x - pad, y - pad + 10))
    sm = small.convert("RGBA")
    sm.putalpha(int(255 * k_in))
    lay.alpha_composite(sm, (x, y))
    img.alpha_composite(lay)
    return img


# ── полоса речи с подсветкой половин фразы (для «первая половина точной»)
def quote_scene(t, clip, src, t0, t_olga, t_end, en, ru, hl_en=None, hl_ru=None, n=None, push=0.06, cuts=None):
    """cuts — список (t_a, t_b, что): что = ("hall"|"wide", src_start) — врезка зала/общего плана, или ("ua_arrows", t_start)"""
    img = None
    for (ta, tb, what) in (cuts or []):
        if ta <= t < tb:
            kind, arg = what
            if kind == "hall":
                v = K1.vid("csis_hall.mp4", arg).at(t - ta)
                img = C.vignette(C.kb(v, (t - ta) / max(1.0, tb - ta), zoom=0.07, cx=0.5, cy=0.45), 0.3)
            elif kind == "wide":
                v = K1.vid("csis_wide_podium.mp4", arg, zoom=1.3, cy=0.0, cx=0.85).at(t - ta)
                img = C.vignette(C.kb(v, (t - ta) / max(1.0, tb - ta), zoom=0.05, cx=0.6, cy=0.4), 0.3)
            elif kind == "ua_arrows":
                base_ = base("ua", K.UA, "Ukraine")
                border = K.line_layer(country_ring("Ukraine"), 1.0, okno=K.UA, color=C.WHITE, width=3, glow=False, head=False)
                cities = K.city_layer(["Киев", "Харьков", "Донецк", "Одесса"], 1.0, okno=K.UA, px=24)
                rows = [(40.2, 50.4, 33.0), (40.2, 49.3, 35.6), (40.2, 48.2, 36.2), (40.2, 47.1, 34.0), (36.0, 45.9, 32.0)]
                arr = arrows_layer(t, arg, K.UA, rows)
                img = C.over(base_, border, cities, arr).convert("RGB")
                img = C.fade(img, C.seg(t, ta, ta + 0.4))
            break
    if img is None:
        img = K1.hero(clip, src, t0, t_end, t, push=push)
    k_en = C.seg(t, t0 + 0.15, t0 + 0.6)
    k_ru = C.seg(t, t_olga, t_olga + 0.45)
    layers = [K1.band(en, ru if t >= t_olga - 0.01 else None, k_en, k_ru, hl_en, hl_ru)]
    k_w = C.seg(t, t0, t0 + 0.4) * (1 - C.seg(t, t_olga - 0.25, t_olga + 0.15))
    layers.append(K1.wave_layer(t, k_w, K1.band.last_y0 - 18))
    if n:
        layers.append(chip(n, C.seg(t, t0, t0 + 0.5)))
    return C.over(img, *layers).convert("RGB")


def card(lines, t, t0s, px=96, y0=None, cols=None, strike=None, sub=None, sub_t=None):
    """карточка слов на графите: каждая строка появляется в своё время; strike — индексы строк, которые зачёркиваются"""
    img = C.vignette(Image.new("RGB", (W, H), C.BG), 0.45)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    f = C.font("head", px * SS)
    n = len(lines)
    y0 = y0 if y0 is not None else H / 2 - (n - 1) * px * 0.7
    for i, (txt, t0) in enumerate(zip(lines, t0s)):
        k = C.seg(t, t0, t0 + 0.45)
        if k <= 0:
            continue
        col = (cols[i] if cols else C.WHITE)
        a = int(255 * C.smoother(k))
        dx = (1 - C.out_cubic(k)) * 40
        y = y0 + i * px * 1.4
        C.tracked(d, (W / 2 + dx) * SS, y * SS, txt, f, col + (a,), 0.03, "ms")
        if strike and i in strike:
            ks = C.seg(t, t0 + 0.5, t0 + 0.9)
            tw = C.text_w(d, txt, f, 0.03)
            d.rectangle([(W / 2 * SS - tw / 2), (y - px * 0.32) * SS, (W / 2 * SS - tw / 2) + tw * C.out_cubic(ks), (y - px * 0.32) * SS + 5 * SS], fill=C.RED + (int(255 * ks),))
    if sub:
        ks = C.seg(t, sub_t, sub_t + 0.4)
        if ks > 0:
            C.tracked(d, W / 2 * SS, (y0 + n * px * 1.4 + 10) * SS, sub.upper(), C.font("head_l", 30 * SS), C.GREY + (int(255 * C.smoother(ks)),), 0.3, "ms")
    return C.over(img, C.done(lay)).convert("RGB")


# ── карты
EU = K.Okno(lon=(-12.0, 42.0), lat=(35.0, 65.5))
_bases = {}


def country_ring(name):
    best = None
    for ft in K.feats():
        if K.name_of(ft) == name:
            for r in K.rings(ft):
                if best is None or len(r) > len(best):
                    best = r
    # кортежи, а не списки: слои карты кэшируются по tuple(coords)
    return [tuple(p[:2]) for p in (best or [])]


def base(key, okno, hot):
    if key not in _bases:
        _bases[key] = K.base(okno=okno, hot=hot)
    return _bases[key].copy()


def ring_layer(t, k, okno, lon, lat, t0, color=C.RED, rmax=70):
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    px, py = okno.xy(lon, lat)
    px, py = px * SS, py * SS
    for j in range(3):
        ph = ((t - t0) * 0.7 + j * 0.33) % 1.0
        r = (10 + rmax * ph) * SS
        d.ellipse([px - r, py - r, px + r, py + r], outline=color + (int(200 * (1 - ph) * k),), width=2 * SS)
    r0 = 7 * SS
    d.ellipse([px - r0, py - r0, px + r0, py + r0], fill=color + (int(255 * k),))
    return C.done(lay)


# ═══════════════ СЦЕНЫ ═══════════════
def s_a(t):
    """лист с тремя вещами"""
    k_in = C.seg(t, 0.6, 1.6)
    mk = {1: C.seg(t, T["a_tri"], T["a_tri"] + 0.5), 2: C.seg(t, T["a_tri"] + 0.5, T["a_tri"] + 1.0), 3: C.seg(t, T["a_tri"] + 1.0, T["a_tri"] + 1.5)}
    img = sheet_scene(t, k_in, mk)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    # «одной строкой» — серая строка-пересказ сверху, потом три метки
    ko = C.seg(t, T["a_odna"], T["a_odna"] + 0.4) * (1 - C.seg(t, T["a_tri"], T["a_tri"] + 0.4))
    if ko > 0:
        C.tracked(d, W / 2 * SS, (SAFE_Y + 60) * SS, "ОБЫЧНО — ОДНОЙ СТРОКОЙ", C.font("head_l", 34 * SS), C.GREY + (int(255 * C.smoother(ko)),), 0.3, "ms")
    kt = C.seg(t, T["a_tri"], T["a_tri"] + 0.4)
    if kt > 0:
        C.tracked(d, W / 2 * SS, (SAFE_Y + 60) * SS, "А В НЕЙ — ТРИ РАЗНЫЕ ВЕЩИ", C.font("head_l", 34 * SS), C.WHITE + (int(255 * C.smoother(kt)),), 0.3, "ms")
    # легенда справа
    for n in (1, 2, 3):
        kn = mk[n]
        if kn <= 0:
            continue
        y = H / 2 - 60 + (n - 1) * 90
        a = int(255 * C.smoother(kn))
        d.rectangle([(W - SAFE_X - 300) * SS, (y - 26) * SS, (W - SAFE_X - 290) * SS, (y + 10) * SS], fill=TONES[n] + (a,))
        C.tracked(d, (W - SAFE_X - 270) * SS, y * SS, NAMES[n][0], C.font("head", 40 * SS), C.WHITE + (a,), 0.08)
        C.tracked(d, (W - SAFE_X - 270) * SS, (y + 32) * SS, NAMES[n][1], C.font("head_l", 24 * SS), C.GREY + (a,), 0.3)
    kr = C.seg(t, T["a_razn"], T["a_razn"] + 0.5)
    if kr > 0:
        a = int(255 * C.smoother(kr))
        C.tracked(d, W / 2 * SS, (H - SAFE_Y - 30) * SS, "ПРОГНОЗ  ≠  ПЛАН", C.font("head", 44 * SS), C.WHITE + (a,), 0.2, "ms")
    img.alpha_composite(C.done(lay))
    return img.convert("RGB")


def s_b(t):
    """вещь первая → цитата «I don't anticipate…»"""
    if t < T["orig1"]:
        img = sheet_scene(t, 1.0, {1: 1.0, 2: 1.0, 3: 1.0}, focus_n=1, zoom=1.0 + 0.6 * C.out_cubic(C.seg(t, T["b_vesh1"], T["orig1"])))
        return C.over(img, chip(1, C.seg(t, T["b_vesh1"], T["b_vesh1"] + 0.5))).convert("RGB")
    return quote_scene(t, "csis_anticipate.mp4", 1.22, T["orig1"], T["olga1"], T["c_nezhdu"], EN1, RU1, hl_en=("anticipate",), hl_ru=("жду",), n=1,
                       cuts=[(T["orig1"] + 6.0, T["orig1"] + 8.6, ("hall", 22.0)), (T["olga1"] + 2.4, T["olga1"] + 4.9, ("wide", 3.0))])


def s_c(t):
    if t < T["c_objasn"]:
        return card(["«Я НЕ ЖДУ»", "«ТАК НАДО»", "«ТАК БУДЕТ»"], t, [T["c_nezhdu"], T["c_nado"], T["c_budet"]], px=90,
                    cols=[C.WHITE, C.GREY, C.WHITE], strike=[1], sub="это прогноз", sub_t=T["c_prognoz"])
    if t < T["c_maski"]:
        v = K1.vid("csis_broll_a.mp4", 2.0).at(t - T["c_objasn"])
        img = C.kb(v, (t - T["c_objasn"]) / 3.0, zoom=0.05, cx=0.5, cy=0.4)
        img = C.vignette(img, 0.3)
        return C.over(img, chip(1, 1.0), C.caption("Вашингтон", "14 ноября 2014", "CSIS", C.seg(t, T["c_objasn"] + 0.2, T["c_objasn"] + 0.8))).convert("RGB")
    # хроника Крыма (его замечание 22.12: «люди в масках берут власть — есть же куча кадров, показать»):
    # три плана ≤2,7 с — захват узла связи 28.02, «вежливые люди» на участке в Джанкое 16.03, блокпост на Чонгаре 9.03;
    # карта Крыма — окном в углу (O21), число 12 000 — поверх затемнённого кадра
    kn = C.seg(t, T["c_12"], T["c_12"] + 1.0)
    img = None
    for (ta, tb, name, cap) in CRIMEA_CUTS:
        if ta <= t < tb:
            v = K1.vid(name, 0.0)
            if v.ok:
                fr = v.at(t - ta)
                fr = C.kb(fr, (t - ta) / max(1.0, tb - ta), zoom=0.07, cx=0.5, cy=0.45)
                img = C.vignette(C.film_look(fr, t, k=0.35, scratches=False), 0.3)
                img = C.fade(img, 1 - 0.45 * kn)
                capl = C.caption(cap[0], cap[1], cap[2], C.seg(t, ta + 0.15, ta + 0.6))
                img = C.over(img, capl).convert("RGB")
            break
    if img is None:
        img = K1.crimea_base().copy()
        img = C.fade(img, C.seg(t, T["c_maski"], T["c_maski"] + 0.5))
    tag = K.date_tag("МАРТ 2014", C.seg(t, T["c_maski"] + 0.2, T["c_maski"] + 0.8), y=DT_Y_CHIP, sub="люди в масках и без знаков берут власть")
    panel = K1.map_panel(t, C.seg(t, T["c_krym"], T["c_krym"] + 0.6), W - SAFE_X - K1.PW, H - SAFE_Y - K1.PH - 10, label="КРЫМ", t0=T["c_krym"])
    num = None
    if kn > 0:
        num = C.big_number("12 000", label_top="украинских солдат в Крыму", label_bottom="ни единого выстрела" if t >= T["orig2"] - 0.2 else None,
                           k=kn, cx=W * 0.36, cy=H * 0.47, px=190)
    return C.over(img, tag, panel, num, chip(1, 1.0)).convert("RGB")


def s_d(t):
    return quote_scene(t, "csis_shot.mp4", 1.22, T["orig2"], T["olga2"], T["e_vyvod"], EN2, RU2, hl_en=("shot",), hl_ru=("выстрела",), n=1, push=0.08)


def s_e(t):
    if t < T["e_zhestko"]:
        if t < T["e_risk"] + 2.6:
            v = K1.vid("csis_wide_podium.mp4", 8.0, zoom=1.36, cy=0.0, cx=0.9).at(t - T["e_vyvod"])
        else:
            v = K1.vid("csis_hall.mp4", 20.0).at(t - T["e_risk"] - 2.6)
            v = C.kb(v, (t - T["e_risk"] - 2.6) / 3.0, zoom=0.05, cx=0.5, cy=0.45)
        img = C.vignette(v, 0.3)
        lab = C.text_layer(["ЕГО ВЫВОД:", "НЕ ОБЯЗАНО ИДТИ НА БОЛЬШОЙ РИСК", "И БОЛЬШИЕ РАСХОДЫ"], "head_l", 36, C.WHITE, SAFE_X, H - SAFE_Y - 110, "ls", track=0.2, lead=1.25,
                           a=C.seg(t, T["e_risk"], T["e_risk"] + 0.5))
        return C.over(img, lab, chip(1, 1.0)).convert("RGB")
    return card(["ОЦЕНКА", "НЕ ЧЕРТЁЖ"], t, [T["e_ocenka"], T["e_chertezh"]], px=120, cols=[C.WHITE, C.GREY], sub="жёстко — но всё ещё оценка", sub_t=T["e_zhestko"] + 0.2)


def s_f(t):
    if t < T["f_ton"]:
        img = sheet_scene(t, 1.0, {1: 1.0, 2: 1.0, 3: 1.0}, focus_n=2, zoom=1.0 + 0.6 * C.out_cubic(C.seg(t, T["f_vesh2"], T["f_vesh2"] + 1.2)))
        return C.over(img, chip(2, C.seg(t, T["f_vesh2"], T["f_vesh2"] + 0.5))).convert("RGB")
    v = K1.vid("csis_broll_b.mp4", 4.0).at(t - T["f_ton"])
    img = C.kb(v, (t - T["f_ton"]) / 7.0, zoom=0.06, cx=0.5, cy=0.4)
    img = C.vignette(img, 0.3)
    l1 = C.text_layer(["ТОН МЕНЯЕТСЯ"], "head_l", 40, C.WHITE, SAFE_X, SAFE_Y + 110, "ls", track=0.3, a=C.seg(t, T["f_ton"] + 0.2, T["f_ton"] + 0.7) * (1 - 0.6 * C.seg(t, T["f_publ"], T["f_publ"] + 0.4)))
    l2 = C.text_layer(["СКАЗАТЬ ПУБЛИЧНО И ОТКРЫТО"], "head_l", 40, C.WHITE, SAFE_X, SAFE_Y + 170, "ls", track=0.3, a=C.seg(t, T["f_publ"], T["f_publ"] + 0.5))
    l3 = C.text_layer(["«я знаю, что это спорно»"], "serif_i", 44, C.WHITE, W / 2, H - SAFE_Y - 60, "ms", a=C.seg(t, T["f_sporno"], T["f_sporno"] + 0.5))
    return C.over(img, l1, l2, l3, chip(2, 1.0)).convert("RGB")


def s_g(t):
    return quote_scene(t, "csis_nato.mp4", 1.22, T["orig3"], T["olga3"], T["h_fevral"], EN3, RU3, hl_en=("nato",), hl_ru=("нато",), n=2,
                       cuts=[(T["orig3"] + 5.5, T["orig3"] + 8.0, ("wide", 9.0)), (T["olga3"] + 3.0, T["olga3"] + 5.6, ("hall", 30.0))])


def s_h(t):
    if t < T["h_vozr"]:
        img = base("eu", EU, "Finland")
        k = C.seg(t, T["h_fevral"] - 0.3, T["h_fevral"] + 0.4)
        ua = K.zone_layer(country_ring("Ukraine"), 1.0, okno=EU, color=C.WHITE, fill_a=40, outline=True, hatch=False)
        fin = None
        kf = C.seg(t, T["h_formula"], T["h_formula"] + 0.8)
        if kf > 0:
            fin = K.zone_layer(country_ring("Finland"), kf, okno=EU, color=C.WHITE, fill_a=70, outline=True, hatch=True)
        ring = ring_layer(t, C.seg(t, T["h_munich"], T["h_munich"] + 0.5), EU, 11.58, 48.14, T["h_munich"])
        tag = K.date_tag("ФЕВРАЛЬ 2014", C.seg(t, T["h_fevral"], T["h_fevral"] + 0.6), y=DT_Y_CHIP, sub="Мюнхен · конференция по безопасности")
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        f = C.font("head", 36 * SS)
        if kf > 0:
            px, py = EU.xy(26.0, 64.5)
            C.tracked(d, (px - 30) * SS, (py + 80) * SS, "ФИНСКИЙ ВАРИАНТ", f, C.WHITE + (int(255 * C.smoother(kf)),), 0.1, "rs")
        ke = C.seg(t, T["h_econ"], T["h_econ"] + 0.5)
        kb_ = C.seg(t, T["h_blok"], T["h_blok"] + 0.5)
        fl = C.font("head_l", 34 * SS)
        if ke > 0:
            C.tracked(d, SAFE_X * SS, (H - SAFE_Y - 90) * SS, "В ЭКОНОМИКЕ — С ЕВРОПОЙ", fl, C.WHITE + (int(255 * C.smoother(ke)),), 0.25)
        if kb_ > 0:
            C.tracked(d, SAFE_X * SS, (H - SAFE_Y - 40) * SS, "В ВОЕННЫХ БЛОКАХ — НИ С КЕМ", fl, C.WHITE + (int(255 * C.smoother(kb_)),), 0.25)
        img = C.over(img, ua, fin, ring, tag, C.done(lay), chip(2, 1.0)).convert("RGB")
        return C.fade(img, k)
    if t < T["h_stoyal"]:
        v = K1.vid("ac_finland.mp4", 0.0).at(t - T["h_vozr"])
        img = window(v, 0.5, 0.45, 1.25)
        img = C.film_look(img, t, k=0.25, scratches=False)
        img = C.vignette(img, 0.3)
        cap = C.caption("Вашингтон", "апрель 2014", "Atlantic Council · вопрос из зала", C.seg(t, T["h_vozr"] + 0.2, T["h_vozr"] + 0.8))
        kf = C.seg(t, T["h_finl"], T["h_finl"] + 0.5)
        lab = C.text_layer(["«ФИНЛЯНДИЯ — НЕ УКРАИНА»"], "head", 56, C.WHITE, W / 2, H / 2 - 160, "ms", track=0.1, a=kf) if kf > 0 else None
        return C.over(img, cap, lab, chip(2, 1.0)).convert("RGB")
    if t < T["h_nezhdu"]:
        v = K1.vid("ac_finland.mp4", 20.0).at(t - T["h_stoyal"])
        img = window(C.film_look(v, t, k=0.25, scratches=False), 0.88, 0.42, 1.8)
        img = C.vignette(img, 0.3)
        lab = C.text_layer(["ОН СТОЯЛ НА СВОЁМ"], "head_l", 40, C.WHITE, SAFE_X, SAFE_Y + 110, "ls", track=0.3, a=C.seg(t, T["h_stoyal"] + 0.2, T["h_stoyal"] + 0.7))
        return C.over(img, lab, chip(2, 1.0)).convert("RGB")
    img = card(["«Я ЖДУ»", "«ДАВАЙТЕ СДЕЛАЕМ»"], t, [T["h_nezhdu"], T["h_davayte"]], px=100, cols=[C.GREY, C.WHITE], strike=[0], sub="это предложение", sub_t=T["h_predl"])
    kz = C.seg(t, T["h_zapomni"], T["h_zapomni"] + 0.5)
    tag = None
    if kz > 0:
        pulse = 1 + 0.03 * math.sin((t - T["h_zapomni"]) * 4.0)
        tag = K.date_tag("ФЕВРАЛЬ 2014", kz, y=DT_Y_CHIP, px=int(64 * pulse), sub="запомните — мы к нему вернёмся")
    return C.over(img, tag, chip(2, 1.0)).convert("RGB")


_ua_ring = None


def s_i(t):
    if t < T["i_granicy"]:
        img = sheet_scene(t, 1.0, {1: 1.0, 2: 1.0, 3: 1.0}, focus_n=3, zoom=1.0 + 0.6 * C.out_cubic(C.seg(t, T["i_vesh3"], T["i_vesh3"] + 1.2)))
        return C.over(img, chip(3, C.seg(t, T["i_vesh3"], T["i_vesh3"] + 0.5))).convert("RGB")
    img = base("ua", K.UA, "Ukraine")
    kg = C.seg(t, T["i_granicy"], T["i_granicy"] + 1.5)
    border = K.line_layer(country_ring("Ukraine"), kg, okno=K.UA, color=C.WHITE, width=4, glow=True, head=False) if kg > 0 else None
    kd = C.seg(t, T["i_rayony"], T["i_rayony"] + 1.2)
    donbas = K.zone_layer(K.DONBAS_OLD, kd, okno=K.UA, color=C.GREY, fill_a=70, outline=True, hatch=True) if kd > 0 else None
    cities = K.city_layer(["Киев", "Донецк", "Луганск", "Севастополь"], C.seg(t, T["i_granicy"] + 0.5, T["i_granicy"] + 1.2), okno=K.UA, px=24)
    kc = C.seg(t, T["i_krym"], T["i_krym"] + 1.0)
    crimea = K.zone_layer(K.CRIMEA, kc, okno=K.UA, color=C.WHITE, fill_a=50, outline=True, hatch=False) if kc > 0 else None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    fl = C.font("head_l", 36 * SS)
    k1_ = C.seg(t, T["i_granicy"] + 0.3, T["i_granicy"] + 0.8)
    C.tracked(d, SAFE_X * SS, (SAFE_Y + 110) * SS, "СУЩЕСТВУЮЩИЕ ГРАНИЦЫ — ПРИНЯТЬ", fl, C.WHITE + (int(255 * C.smoother(k1_)),), 0.25)
    ks = C.seg(t, T["i_status"], T["i_status"] + 0.5)
    if ks > 0:
        px, py = K.UA.xy(38.6, 48.9)
        C.tracked(d, px * SS, py * SS, "ОСОБЫЙ СТАТУС", C.font("head", 34 * SS), C.WHITE + (int(255 * C.smoother(ks)),), 0.12, "ms")
    kdb = C.seg(t, T["i_donbass"], T["i_donbass"] + 0.5)
    C.tracked(d, SAFE_X * SS, (SAFE_Y + 165) * SS, "ДОНБАСС — В УКРАИНЕ, С ОСОБЫМ СТАТУСОМ", fl, C.WHITE + (int(255 * C.smoother(kdb)),), 0.25)
    kk = C.seg(t, T["i_sovm"], T["i_sovm"] + 0.5)
    if kk > 0:
        px, py = K.UA.xy(34.0, 44.2)
        C.tracked(d, px * SS, py * SS, "СОВМЕСТНОЕ УПРАВЛЕНИЕ?", C.font("head", 32 * SS), C.WHITE + (int(255 * C.smoother(kk)),), 0.12, "ms")
    for i, (t0, px_) in enumerate([(T["i_vozm1"], 36), (T["i_vozm2"], 64)]):
        kv = C.seg(t, t0, t0 + 0.4)
        if kv > 0:
            C.tracked(d, (W - SAFE_X) * SS, (H - SAFE_Y - 40 - i * 70) * SS, "ВОЗМОЖНО", C.font("head_l", px_ * SS), C.GREY + (int(255 * C.smoother(kv)),), 0.3, "rs")
    ke = C.seg(t, T["i_esli"], T["i_esli"] + 0.4)
    if ke > 0:
        C.tracked(d, (W - SAFE_X) * SS, (H - SAFE_Y - 190) * SS, "ЕСЛИ РОССИЯ ВЕРНЁТСЯ В ЕВРОПУ", C.font("head_l", 30 * SS), C.GREY + (int(255 * C.smoother(ke)),), 0.3, "rs")
    out = C.over(img, donbas, crimea, border, cities, C.done(lay)).convert("RGB")
    out = C.kb(out, (t - T["i_granicy"]) / (T["j_pause"] - T["i_granicy"]), zoom=0.06, cx=0.55, cy=0.5)
    out = C.over(out, chip(3, 1.0)).convert("RGB")
    out = C.fade(out, C.seg(t, T["i_granicy"], T["i_granicy"] + 0.5))
    return C.fade(out, 1 - 0.5 * C.seg(t, T["j_pause"], T["j_pause"] + 0.8))


def s_j(t):
    """место, которое не цитируют: страница 4, строка; изматывание"""
    img = C.vignette(Image.new("RGB", (W, H), C.BG), 0.45)
    k_in = C.seg(t, T["j_mesto"], T["j_mesto"] + 0.6)
    # лист-страница 4 с одной подсвеченной строкой (рисуем: серые строки-«текст», одна строка — реальные слова)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    pw, ph = 1000, 560
    x0, y0 = W / 2 - pw / 2, SAFE_Y + 70
    a = int(255 * C.smoother(k_in))
    d.rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + ph) * SS], fill=C.PAPER + (a,))
    C.tracked(d, (x0 + 40) * SS, (y0 + 44) * SS, "СТЕНОГРАММА · С. 4", C.font("head", 15 * SS), (110, 104, 96, a), 0.22)
    fb = C.font("serif", 24 * SS)
    lines = ["…what Russia is doing to Ukraine right now: a policy of attrition —",
             "pressing it politically and financially, until independence begins",
             "to seem too costly to the Ukrainians themselves…"]
    for i in range(9):
        y = y0 + 100 + i * 46
        if 3 <= i <= 5:
            ln = lines[i - 3]
            kh = C.seg(t, T["j_opis"], T["j_opis"] + 0.6)
            if kh > 0 and i == 3:
                d.rectangle([(x0 + 30) * SS, (y0 + 100 + 3 * 46 - 30) * SS, (x0 + 30 + (pw - 60) * C.out_cubic(kh)) * SS, (y0 + 100 + 5 * 46 + 12) * SS], fill=(255, 240, 200, int(160 * a / 255)))
            d.text(((x0 + 40) * SS, y * SS), ln, font=fb, fill=C.INK + (a,), anchor="ls")
        else:
            d.rectangle([(x0 + 40) * SS, (y - 18) * SS, (x0 + pw - 40 - (i * 97) % 300) * SS, (y - 6) * SS], fill=(200, 192, 176, int(a * 0.8)))
    kz = C.seg(t, T["j_izmat"], T["j_izmat"] + 0.5)
    if kz > 0:
        C.tracked(d, W / 2 * SS, (H - SAFE_Y - 120) * SS, "ИЗМАТЫВАНИЕ", C.font("head", 110 * SS), C.WHITE + (int(255 * C.smoother(kz)),), 0.06, "ms")
    kd = C.seg(t, T["j_davit"], T["j_davit"] + 0.5)
    if kd > 0:
        C.tracked(d, W / 2 * SS, (H - SAFE_Y - 60) * SS, "ДАВИТЬ ПОЛИТИЧЕСКИ И ФИНАНСОВО", C.font("head_l", 34 * SS), C.GREY + (int(255 * C.smoother(kd)),), 0.3, "ms")
    kp = C.seg(t, T["j_poka"], T["j_poka"] + 0.5)
    if kp > 0:
        C.tracked(d, W / 2 * SS, (H - SAFE_Y - 15) * SS, "ПОКА НЕЗАВИСИМОСТЬ НЕ ПОКАЖЕТСЯ СЛИШКОМ ДОРОГОЙ", C.font("head_l", 30 * SS), C.GREY + (int(255 * C.smoother(kp)),), 0.3, "ms")
    tag = K.date_tag("ОСЕНЬ 2014", C.seg(t, T["j_osen"], T["j_osen"] + 0.5), sub="почти никогда не цитируют")
    kc = C.seg(t, T["j_izmat"], T["j_izmat"] + 2.2)
    cr = cracks_layer(kc, W / 2, H - SAFE_Y - 150, seed=11, n=11, length=1100)
    out = C.over(img, C.done(lay), cr, tag).convert("RGB")
    # короткий наезд-удар на слове (C9 push), дальше медленный дрейф
    kp = C.out_cubic(C.seg(t, T["j_izmat"], T["j_izmat"] + 0.6))
    return C.kb(out, 1.0, zoom=0.035 * kp + 0.02 * C.seg(t, T["j_mesto"], T["k_dalshe"]), cx=0.5, cy=0.55)


def s_k(t):
    if t < T["k_barroso"]:
        return card(["ПОЛНОЕ", "СТОЛКНОВЕНИЕ"], t, [T["k_stolk"], T["k_stolk"] + 0.3], px=120, sub="другой вариант", sub_t=T["k_dalshe"] + 0.3)
    if t < T["k_sem"]:
        if t < T["k_barroso"] + 4.0:
            v = K1.vid("presser_wide.mp4", 0.0, zoom=1.3, cy=0.0).at(t - T["k_barroso"])
        else:
            v = K1.vid("barroso.mp4", 0.0, zoom=1.35, cy=0.0).at(t - T["k_barroso"] - 4.0)
        img = C.film_look(v, t, k=0.2, scratches=False)
        img = C.vignette(img, 0.3)
        cap = C.caption("Брюссель", "26 марта 2014", "саммит ЕС — США", C.seg(t, T["k_barroso"] + 0.2, T["k_barroso"] + 0.8))
        pl = K1.plate("Жозе Мануэл Баррозу", "глава Еврокомиссии · разговор с Путиным", C.seg(t, T["k_barroso"] + 4.2, T["k_barroso"] + 4.7))
        kn = C.seg(t, T["k_namek"], T["k_namek"] + 0.5)
        lab = C.text_layer(["«НАМЁК НА БЫСТРУЮ ВОЕННУЮ ПОБЕДУ»"], "head", 48, C.WHITE, W / 2, H / 2 - 170, "ms", track=0.1, a=kn) if kn > 0 else None
        ko = C.seg(t, T["k_ocenka"], T["k_ocenka"] + 0.4)
        lab2 = C.text_layer(["ВОТ ЕГО ОЦЕНКА"], "head_l", 34, C.GREY, W / 2, H / 2 - 110, "ms", track=0.3, a=ko) if ko > 0 else None
        return C.over(img, cap, pl, lab, lab2).convert("RGB")
    # семь с лишним лет: шкала 2014 → 2022
    img = C.vignette(Image.new("RGB", (W, H), C.BG), 0.45)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    k = C.seg(t, T["k_sem"], T["k_sem"] + 2.2)
    e = C.out_cubic(k)
    xa, xb, y = SAFE_X + 200, W - SAFE_X - 200, H / 2 + 20
    d.rectangle([xa * SS, (y - 2) * SS, (xa + (xb - xa) * e) * SS, (y + 2) * SS], fill=C.RED + (255,))
    f = C.font("head", 90 * SS)
    C.tracked(d, xa * SS, (y - 40) * SS, "НОЯБРЬ 2014", f, C.WHITE + (255,), 0.04, "ls")
    if e > 0.98:
        C.tracked(d, xb * SS, (y - 40) * SS, "ФЕВРАЛЬ 2022", f, C.WHITE + (int(255 * C.seg(t, T["k_sem"] + 2.2, T["k_sem"] + 2.6)),), 0.04, "rs")
    yr = 2014 + int(round(7.25 * e))
    C.tracked(d, W / 2 * SS, (y + 120) * SS, "%d" % yr if e < 0.98 else "7 ЛЕТ С ЛИШНИМ", C.font("head", 64 * SS), C.GREY + (255,), 0.1, "ms")
    return C.over(img, C.done(lay)).convert("RGB")


def s_l(t):
    return quote_scene(t, "csis_attack.mp4", 1.22, T["orig4"], T["olga4"], T["m_pervaya"], EN4, RU4, hl_en=("perhaps",), hl_ru=("возможно",), n=None, push=0.05,
                       cuts=[(T["orig4"] + 5.0, T["orig4"] + 7.4, ("hall", 38.0)), (T["olga4"] + 0.3, T["olga4"] + 4.6, ("ua_arrows", T["olga4"] + 0.5))])


def s_m(t):
    if t < T["m_nuzhno"]:
        # кадр героя замирает и темнеет, на полосе речи — две половины фразы
        img = K1.podium("csis_attack.mp4", 1.22, T["m_pervaya"] - T["orig4"])
        img = C.vignette(img, 0.25)
        img = C.fade(img, 0.55)
        k1_ = C.seg(t, T["m_pervaya"], T["m_pervaya"] + 0.5)
        k2_ = C.seg(t, T["m_vtoruyu"], T["m_vtoruyu"] + 0.5)
        bd = K1.band(EN4, RU4, 1.0, 1.0, hl_en=("perhaps",), hl_ru=("возможно",))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        fl = C.font("head_l", 34 * SS)
        C.tracked(d, SAFE_X * SS, (SAFE_Y + 110) * SS, "ПЕРВАЯ ПОЛОВИНА — ТОЧНАЯ", fl, C.WHITE + (int(255 * C.smoother(k1_)),), 0.25)
        C.tracked(d, SAFE_X * SS, (SAFE_Y + 165) * SS, "ВТОРУЮ СМЯГЧИЛ СЛОВОМ «ВОЗМОЖНО»", fl, C.WHITE + (int(255 * C.smoother(k2_)),), 0.25)
        return C.over(img, bd, C.done(lay)).convert("RGB")
    if t < T["m_goroda"]:
        return card(["ОБОРОНИТЕЛЬНОЕ", "ОРУЖИЕ"], t, [T["m_oruzhie"], T["m_oruzhie"] + 0.3], px=110, sub="чтобы поздно не стало", sub_t=T["m_nuzhno"] + 0.2)
    img = base("ua", K.UA, "Ukraine")
    k_in = C.seg(t, T["m_goroda"], T["m_goroda"] + 0.5)
    names = ["Киев", "Харьков", "Одесса", "Днепр", "Запорожье"]
    cities = K.city_layer(names, C.seg(t, T["m_goroda"], T["m_goroda"] + 0.8), okno=K.UA, px=26)
    rings_ = []
    for i, nm in enumerate(names):
        lon, lat = K.CITIES[nm]
        kr = C.seg(t, T["m_pobedit"] + i * 0.25, T["m_pobedit"] + i * 0.25 + 0.4)
        rings_.append(ring_layer(t, kr, K.UA, lon, lat, T["m_pobedit"] + i * 0.25, color=C.WHITE, rmax=50))
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    fl = C.font("head_l", 36 * SS)
    C.tracked(d, SAFE_X * SS, (SAFE_Y + 110) * SS, "НЕ ДЛЯ НАСТУПЛЕНИЯ — ДЛЯ ЗАЩИТЫ ГОРОДОВ", fl, C.WHITE + (int(255 * C.smoother(C.seg(t, T["m_goroda"] + 0.2, T["m_goroda"] + 0.7))),), 0.25)
    kp = C.seg(t, T["m_pobedit"], T["m_pobedit"] + 0.5)
    C.tracked(d, SAFE_X * SS, (SAFE_Y + 165) * SS, "ПОБЕДИТЬ — ЗНАЧИТ ЗАНЯТЬ БОЛЬШИЕ ГОРОДА", fl, C.WHITE + (int(255 * C.smoother(kp)),), 0.25)
    kg = C.seg(t, T["m_gorod"], T["m_gorod"] + 0.5)
    C.tracked(d, SAFE_X * SS, (SAFE_Y + 220) * SS, "ГОРОД, КОТОРЫЙ ОБОРОНЯЮТ, ВЗЯТЬ ОЧЕНЬ ТРУДНО", fl, C.GREY + (int(255 * C.smoother(kg)),), 0.25)
    kz = C.seg(t, T["m_zapomni"], T["m_zapomni"] + 0.5)
    tag = K.date_tag("ОБОРОНИТЕЛЬНОЕ ОРУЖИЕ", kz, px=40, sub="запомните — оно нам понадобится") if kz > 0 else None
    out = C.over(img, cities, *rings_, C.done(lay), tag).convert("RGB")
    return C.fade(out, k_in)


def s_n(t):
    img = C.vignette(Image.new("RGB", (W, H), C.BG), 0.45)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    kh = C.seg(t, T["n_itak"], T["n_itak"] + 0.5)
    C.tracked(d, W / 2 * SS, (SAFE_Y + 130) * SS, "ОДНА РЕЧЬ", C.font("head", 56 * SS), C.WHITE + (int(255 * C.smoother(kh)),), 0.2, "ms")
    rows = [(1, "КРЫМ", "«ОЖИДАЮ»", "прогноз", T["n_krym"]), (2, "НАТО", "«ПРЕДЛАГАЮ»", "предложение", T["n_nato"]), (3, "ДОНБАСС", "«ХОТЕЛ БЫ»", "пожелание", T["n_donbass"])]
    ko = C.seg(t, T["n_odnoy"], T["n_odnoy"] + 0.6)
    for i, (n, what, word, kind, t0) in enumerate(rows):
        k = C.seg(t, t0, t0 + 0.45)
        if k <= 0:
            continue
        a = int(255 * C.smoother(k))
        y = SAFE_Y + 300 + i * 150 - 60 * C.out_cubic(ko) * i  # «одной фразой» — строки сжимаются
        dx = (1 - C.out_cubic(k)) * 60
        d.rectangle([(SAFE_X + 140 - dx) * SS, (y - 44) * SS, (SAFE_X + 152 - dx) * SS, (y + 14) * SS], fill=TONES[n] + (a,))
        C.tracked(d, (SAFE_X + 180 - dx) * SS, y * SS, what, C.font("head", 72 * SS), C.WHITE + (a,), 0.06)
        C.tracked(d, (SAFE_X + 560) * SS, y * SS, word, C.font("head_r", 64 * SS), C.WHITE + (a,), 0.06)
        C.tracked(d, (W - SAFE_X - 100) * SS, y * SS, kind.upper(), C.font("head_l", 30 * SS), C.GREY + (a,), 0.3, "rs")
    kv = C.seg(t, T["n_vybir"], T["n_vybir"] + 0.5)
    if kv > 0:
        C.tracked(d, W / 2 * SS, (H - SAFE_Y - 40) * SS, "ОДНОЙ ФРАЗОЙ — ВЫБИРАЕТ, ЧТО УДОБНЕЕ", C.font("head_l", 36 * SS), C.GREY + (int(255 * C.smoother(kv)),), 0.3, "ms")
    return C.over(img, C.done(lay)).convert("RGB")


def frame(t):
    if t < T["b_vesh1"]:
        img = s_a(t)
    elif t < T["c_nezhdu"]:
        img = s_b(t)
    elif t < T["orig2"]:
        img = s_c(t)
    elif t < T["e_vyvod"]:
        img = s_d(t)
    elif t < T["f_vesh2"]:
        img = s_e(t)
    elif t < T["orig3"]:
        img = s_f(t)
    elif t < T["h_fevral"]:
        img = s_g(t)
    elif t < T["i_vesh3"]:
        img = s_h(t)
    elif t < T["j_mesto"]:
        img = s_i(t)
    elif t < T["k_dalshe"]:
        img = s_j(t)
    elif t < T["orig4"]:
        img = s_k(t)
    elif t < T["m_pervaya"]:
        img = s_l(t)
    elif t < T["n_itak"]:
        img = s_m(t)
    else:
        img = s_n(t)
    img = flash(img, t, FLASHES)
    return C.grain(img.convert("RGB"), t, 0.02)


FLASHES = [T["orig1"], T["c_maski"], T["c_maski"] + 2.7, T["c_maski"] + 5.3, T["f_ton"], T["h_fevral"], T["h_vozr"], T["i_granicy"], T["j_mesto"], T["k_barroso"], T["orig4"], T["olga4"] + 0.3, T["n_itak"]]


SFX = [
    ("thud.mp3", T["a_start"] - 1.2, 0.25),
    ("tick.mp3", T["a_tri"], 0.3), ("tick.mp3", T["a_tri"] + 0.5, 0.3), ("tick.mp3", T["a_tri"] + 1.0, 0.3),
    ("whoosh.mp3", T["b_vesh1"], 0.3), ("click.mp3", T["orig1"], 0.25),
    ("thud.mp3", T["c_nezhdu"], 0.3), ("scribble.mp3", T["c_nado"] + 0.5, 0.3), ("thud.mp3", T["c_budet"], 0.3),
    ("swoosh.mp3", T["c_maski"], 0.3), ("click.mp3", T["c_maski"] + 2.7, 0.22), ("click.mp3", T["c_maski"] + 5.3, 0.22), ("swoosh.mp3", T["c_krym"], 0.25), ("thud.mp3", T["c_12"], 0.35),
    ("thud.mp3", T["e_ocenka"], 0.3), ("thud.mp3", T["e_chertezh"], 0.3),
    ("whoosh.mp3", T["f_vesh2"], 0.3), ("click.mp3", T["f_ton"], 0.25),
    ("swoosh.mp3", T["h_fevral"], 0.3), ("tick.mp3", T["h_munich"], 0.3), ("tick.mp3", T["h_formula"], 0.3),
    ("click.mp3", T["h_vozr"], 0.25), ("thud.mp3", T["h_finl"], 0.3), ("click.mp3", T["h_stoyal"], 0.25),
    ("scribble.mp3", T["h_nezhdu"] + 0.5, 0.3), ("thud.mp3", T["h_davayte"], 0.3), ("tick.mp3", T["h_zapomni"], 0.35),
    ("whoosh.mp3", T["i_vesh3"], 0.3), ("swoosh.mp3", T["i_granicy"], 0.3), ("tick.mp3", T["i_rayony"], 0.3), ("tick.mp3", T["i_krym"], 0.3),
    ("thud.mp3", T["j_mesto"], 0.25), ("thud.mp3", T["j_izmat"], 0.35),
    ("thud.mp3", T["k_stolk"], 0.35), ("click.mp3", T["k_barroso"], 0.25), ("swoosh.mp3", T["k_sem"], 0.3), ("tick.mp3", T["k_sem"] + 2.2, 0.3),
    ("tick.mp3", T["m_pervaya"], 0.3), ("tick.mp3", T["m_vtoruyu"], 0.3), ("thud.mp3", T["m_oruzhie"], 0.35), ("swoosh.mp3", T["m_goroda"], 0.3),
    ("tick.mp3", T["m_pobedit"], 0.25), ("tick.mp3", T["m_zapomni"], 0.35),
    ("click.mp3", T["orig1"] + 6.0, 0.2), ("click.mp3", T["olga1"] + 2.4, 0.2), ("click.mp3", T["orig3"] + 5.5, 0.2), ("click.mp3", T["olga3"] + 3.0, 0.2),
    ("click.mp3", T["orig4"] + 5.0, 0.2), ("swoosh.mp3", T["olga4"] + 0.5, 0.3), ("swoosh.mp3", T["olga4"] + 0.95, 0.25), ("scribble.mp3", T["j_izmat"] + 0.3, 0.3),
    ("thud.mp3", T["n_itak"], 0.3), ("tick.mp3", T["n_krym"], 0.3), ("tick.mp3", T["n_nato"], 0.3), ("tick.mp3", T["n_donbass"], 0.3), ("swoosh.mp3", T["n_odnoy"], 0.3),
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
    """Сведение звука куска: голос voice_K3.mp3 + музыка + sfx поверх немого видео (remux.py зовёт отдельно)."""
    # музыка по актам: mystery продолжается из К2 (там он шёл с 21,02 с, К2 длился 72,785) до «вещи второй»;
    # дальше tense до цитаты про нападение; с неё — inception до конца (К4 продолжит с 55,25 с)
    M_OFF = 72.785 - 21.02
    duck = "if(between(t,%.2f,%.2f)+between(t,%.2f,%.2f)+between(t,%.2f,%.2f)+between(t,%.2f,%.2f),0.4,1.0)" % (
        T["orig1"], T["olga1"], T["orig2"], T["olga2"], T["orig3"], T["olga3"], T["orig4"], T["olga4"])
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_K3.mp3"),
              "-i", os.path.join(HERE, "zvuk", "mystery.mp3"), "-i", os.path.join(HERE, "zvuk", "tense.mp3"), "-i", os.path.join(HERE, "zvuk", "inception.mp3")]
    t2, t3 = T["f_vesh2"], T["orig4"]
    parts = [
        "[2:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=out:st=%.2f:d=3,volume=0.07[m1]" % (M_OFF, M_OFF + t2 + 0.5, t2 - 2.5),
        "[3:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=2.5,afade=t=out:st=%.2f:d=3,volume=0.07,adelay=%d|%d[m2]" % (t3 - t2 + 1.0, t3 - t2 - 2.0, int(t2 * 1000 - 1000), int(t2 * 1000 - 1000)),
        "[4:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=2.5,volume=0.07,adelay=%d|%d[m3]" % (DUR - t3 + 1.0, int(t3 * 1000 - 500), int(t3 * 1000 - 500)),
        "[m1][m2][m3]amix=inputs=3:duration=longest:normalize=0,volume='%s':eval=frame[m]" % duck,
    ]
    mix = ["[1:a]", "[m]"]
    for j, (name, at, vol) in enumerate(SFX):
        inputs += ["-i", os.path.join(HERE, "zvuk", name)]
        ms = int(max(0, at) * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (5 + j, vol, ms, ms, j))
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
    final = os.path.join(a.out, "F001_K3.mp4")
    mix(silent, final)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/4.8,scale=384:-1,tile=8x6",
                    "-frames:v", "1", "-update", "1", os.path.join(a.out, "F001_K3_sheet.jpg")], check=True)
    print("done", final)


if __name__ == "__main__":
    main()
