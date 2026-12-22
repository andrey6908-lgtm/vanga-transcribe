#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F001 · К1 — первая минута (0:00–1:36,5). Сцены рисуются заново на примитивах
движка (core.py, karta.py). Звук уже собран: voice/voice_K1.mp3.

Запуск (облако):  python3 render_k1.py --workers 4 --out out
Проба кадра:      python3 render_k1.py --frame 12.0 --png probe.png
"""
import argparse
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
from core import W, H, FPS, SS
import karta as K

DUR = 96.547

# ── тайминг К1 (секунды внутри куска; из voice/timing_K1.json и фразовых SRT)
T = dict(
    orig1=1.0, olga1=4.34, pause1=7.814,
    nar1=9.814, nar1_micro=12.55, nar1_86=16.05, nar1_warn=19.27,
    orig2=21.974, olga2=32.534, pause2=41.666,
    nar2=43.166, nar2_polyak=48.79, nar2_sovet=51.99, nar2_friend=56.87, nar2_ne=59.43,
    nar3=61.544, nar3_8=62.79, nar3_predel=67.03,
    orig3=70.874, olga3=78.174,
    title=86.872, t_priznaet=87.91, t_podpis=89.7, t_zhivut=91.51, t_zapomni=93.92,
)

EN1 = "What I'm now going to say is going to outrage my Ukrainian friends."
RU1 = "То, что я сейчас скажу, возмутит моих украинских друзей."
EN2 = "I don't see that we have any real obligation to pursue the recovery of Crimea, at least until circumstances change in general."
RU2 = "Я не вижу, чтобы у нас было какое-то реальное обязательство добиваться возвращения Крыма. По крайней мере, пока не изменятся обстоятельства в целом."
EN3 = "I think the most going to be expected is some in effect de facto, but not explicit, arrangement…"
RU3 = "Думаю, то, чего, скорее всего, следует ожидать, — это в каком-то смысле договорённость де-факто, но не оформленная открыто…"

SAFE_X, SAFE_Y = 96, 54

# ── архивное видео (куски лежат в archiv/, время — внутри куска)
_vids = {}


def vid(name, src_start, zoom=1.0, cy=0.5, cx=0.5):
    key = (name, src_start, zoom, cy, cx)
    if key not in _vids:
        _vids[key] = C.Vid(name, src_start=src_start, zoom=zoom, cx=cx, cy=cy)
    return _vids[key]


# средний план с трибуны: плашка CSIS внизу срезается кропом (zoom 1.32, cy 0.03)
def podium(name, src_start, t_local):
    return vid(name, src_start, zoom=1.38, cy=0.02).at(t_local)


# ── текстовые слои (свои, не из прошлого фильма)
def band(en=None, ru=None, k_en=1.0, k_ru=0.0, hl_en=None, hl_ru=None):
    """нижняя полоса речи: английская строка (оригинал) и русская (перевод Ольги).
    Фон — графит с прозрачностью, внутри безопасных полей. hl — слово с подчёркиванием."""
    im = C.layer()
    d = ImageDraw.Draw(im)
    fe = C.font("serif_i", 36 * SS)
    fr = C.font("head_r", 40 * SS)
    lines_en = C.wrap(en, "serif_i", 36, W - 2 * SAFE_X - 80) if en else []
    lines_ru = C.wrap(ru, "head_r", 40, W - 2 * SAFE_X - 80) if ru else []
    h_en = len(lines_en) * 36 * 1.25 if lines_en else 0
    h_ru = len(lines_ru) * 40 * 1.25 if lines_ru else 0
    gap = 18 if (lines_en and lines_ru) else 0
    total = h_en + h_ru + gap + 44
    a_band = int(175 * max(C.clamp(k_en), C.clamp(k_ru)))
    y0 = H - SAFE_Y - total
    d.rectangle([SAFE_X * SS, y0 * SS, (W - SAFE_X) * SS, (H - SAFE_Y) * SS], fill=(14, 14, 17, a_band))
    # тонкая черта слева — только графит/белый, красное лишь под выделенным словом
    d.rectangle([SAFE_X * SS, y0 * SS, (SAFE_X + 3) * SS, (H - SAFE_Y) * SS], fill=C.WHITE + (int(220 * C.clamp(max(k_en, k_ru))),))
    x = (SAFE_X + 40) * SS
    y = (y0 + 22 + 36) * SS
    ae = int(255 * C.smoother(k_en))
    for ln in lines_en:
        _line_with_hl(d, x, y, ln, fe, (210, 206, 198, ae), hl_en, ae)
        y += 36 * 1.25 * SS
    if lines_ru:
        y += gap * SS + (40 - 36) * SS
        ar = int(255 * C.smoother(k_ru))
        for ln in lines_ru:
            _line_with_hl(d, x, y, ln, fr, C.WHITE + (ar,), hl_ru, ar)
            y += 40 * 1.25 * SS
    return C.done(im)


def _line_with_hl(d, x, y, line, fnt, fill, hl, a):
    """строка; слово hl (без учёта регистра/пунктуации) — ярче и с красной чертой под ним"""
    if not hl:
        d.text((x, y), line, font=fnt, fill=fill, anchor="ls")
        return
    cur = x
    for w in line.split(" "):
        tw = d.textlength(w, font=fnt)
        clean = "".join(ch for ch in w.lower() if ch.isalnum() or ch == "-")
        if clean and clean in hl:
            d.text((cur, y), w, font=fnt, fill=C.WHITE + (a,), anchor="ls")
            d.rectangle([cur, y + 6 * SS, cur + tw, y + 9 * SS], fill=C.RED + (a,))
        else:
            d.text((cur, y), w, font=fnt, fill=fill, anchor="ls")
        cur += tw + d.textlength(" ", font=fnt)


def plate(name, sub, k, x=SAFE_X, y=SAFE_Y + 70):
    """имя героя сверху слева: имя крупно, под ним строка меньше; без подложки"""
    if k <= 0:
        return None
    im = C.layer()
    d = ImageDraw.Draw(im)
    a = int(255 * C.smoother(k))
    f1 = C.font("head", 46 * SS)
    f2 = C.font("head_l", 28 * SS)
    dx = (1 - C.out_cubic(k)) * 30
    C.tracked(d, (x + dx) * SS, y * SS, name.upper(), f1, C.WHITE + (a,), 0.08)
    if sub:
        C.tracked(d, (x + dx) * SS, (y + 36) * SS, sub.upper(), f2, C.GREY + (a,), 0.22)
    return C.done(im)


def year_tag(text, k, x=W - SAFE_X, y=SAFE_Y + 70):
    if k <= 0:
        return None
    im = C.layer()
    d = ImageDraw.Draw(im)
    a = int(255 * C.smoother(k))
    f = C.font("head", 64 * SS)
    C.tracked(d, x * SS, y * SS, text, f, C.WHITE + (a,), 0.04, "rs")
    d.rectangle([(x - 140) * SS, (y + 12) * SS, x * SS, (y + 15) * SS], fill=C.RED + (a,))
    return C.done(im)


def dim(img, k):
    return C.fade(img, 1 - 0.35 * C.clamp(k))


# ── сцены
def s_black(t):
    return Image.new("RGB", (W, H), (0, 0, 0))


def s_orig(t, name, src_start, t0_scene, t_olga, t_end, en, ru, hl_en=None, hl_ru=None, title=False):
    """оригинал: запись крупно, английская строка; после — перевод Ольги, запись идёт без звука"""
    tl = t - t0_scene
    img = podium(name, src_start, tl)
    img = C.vignette(img, 0.25)
    k_en = C.seg(t, t0_scene + 0.15, t0_scene + 0.6)
    k_ru = C.seg(t, t_olga, t_olga + 0.45)
    # после начала перевода английская строка остаётся, но тише
    layers = [band(en, ru if t >= t_olga - 0.01 else None, k_en, k_ru, hl_en, hl_ru)]
    if title:
        layers.append(C.caption("Вашингтон", "14 ноября 2014", "CSIS", C.seg(t, t0_scene + 0.5, t0_scene + 1.3), y=SAFE_Y + 80))
    return C.over(img, *layers).convert("RGB")


def s_pause_hold(t, name, src_start, t0_scene):
    tl = t - t0_scene
    return dim(C.vignette(podium(name, src_start, tl), 0.25), C.seg(t, t0_scene, t0_scene + 0.8))


def s_nar1(t):
    """диктор: Вашингтон, дата, у микрофона — три плана ≤5 с"""
    if t < 14.5:
        v = vid("csis_hall.mp4", 0.0).at(t - T["nar1"])
        img = C.kb(v, (t - T["nar1"]) / 4.7, zoom=0.07, cx=0.5, cy=0.45)
        cap = C.caption("Вашингтон", "14 ноября 2014", "CSIS", C.seg(t, T["nar1"] + 0.2, T["nar1"] + 0.9))
        return C.over(C.vignette(img, 0.3), cap).convert("RGB")
    if t < 18.3:
        v = vid("csis_wide_podium.mp4", 2.0, zoom=1.36, cy=0.0, cx=0.9).at(t - 14.5)
        img = C.vignette(v, 0.3)
        pl = plate("Збигнев Бжезинский", "86 лет · советник президента Картера в 1977–1981", C.seg(t, T["nar1_86"], T["nar1_86"] + 0.5))
        return C.over(img, pl).convert("RGB")
    v = podium("csis_broll_b.mp4", 1.0, t - 18.3)
    img = C.vignette(v, 0.25)
    return img.convert("RGB")


PHOTOS = [
    # (файл, год, место, источник, cx, cy)
    ("brzezinski_ovaloffice_1977.jpg", "1977", "Белый дом, Овальный кабинет", "NARA", 0.5, 0.4),
    ("brzezinski_carter_vance_1977_nara175908.jpg", "1977", "с Картером и Вэнсом", "NARA", 0.5, 0.45),
    ("brzezinski_harold_brown_nara175981.jpg", "1977", "с министром обороны Брауном", "NARA", 0.5, 0.4),
    ("brzezinski_situationroom_2010.jpg", "2010", "Белый дом, Ситуационная комната", "Белый дом", 0.5, 0.5),
]
PHOTO_T = [T["nar2"], T["nar2_polyak"], T["nar2_sovet"] + 1.2, T["nar2_friend"], T["nar3"]]


def s_nar2(t):
    """диктор: кто он — четыре фото по годам, каждое ≤5 с, медленный наезд, год крупно"""
    i = 0
    while i < 3 and t >= PHOTO_T[i + 1]:
        i += 1
    name, year, place, src, cx, cy = PHOTOS[i]
    t0, t1 = PHOTO_T[i], PHOTO_T[i + 1]
    im = C.foto(name)
    img = C.kb(im, (t - t0) / max(0.5, t1 - t0), zoom=0.08, cx=cx, cy=cy)
    img = C.film_look(img, t, k=0.35, scratches=False)
    k_in = C.seg(t, t0, t0 + 0.35)
    img = C.fade(img, k_in)
    cap = C.caption(place, year, src, C.seg(t, t0 + 0.3, t0 + 0.9))
    yt = year_tag(year, C.seg(t, t0 + 0.1, t0 + 0.6))
    return C.over(img, cap, yt).convert("RGB")


_crimea_base = None


def crimea_base():
    global _crimea_base
    if _crimea_base is None:
        okno = K.Okno(lon=(30.5, 38.5), lat=(43.6, 47.2))
        base = K.base(okno=okno, hot="Ukraine")
        zone = K.zone_layer(K.CRIMEA, 1.0, okno=okno, color=C.RED, fill_a=60, outline=True, hatch=True)
        cities = K.city_layer(["Севастополь", "Херсон", "Мариуполь"], 1.0, okno=okno, px=24,
                              side={"Севастополь": "l", "Херсон": "r", "Мариуполь": "r"})
        _crimea_base = C.over(base, zone, cities).convert("RGB")
    return _crimea_base


def s_nar3(t):
    """карта: Крым под контролем России, ноябрь 2014; число месяцев цифрами"""
    img = crimea_base().copy()
    k = C.seg(t, T["nar3"], T["nar3"] + 0.6)
    img = C.fade(img, k)
    tag = K.date_tag("НОЯБРЬ 2014", C.seg(t, T["nar3"] + 0.2, T["nar3"] + 0.9), sub="Крым под контролем России с марта 2014")
    num = None
    kn = C.seg(t, T["nar3_8"], T["nar3_8"] + 1.1)
    if kn > 0:
        a = 1.0 - 0.6 * C.seg(t, T["nar3_predel"], T["nar3_predel"] + 0.5)
        num = C.alpha(C.big_number("8 МЕСЯЦЕВ", label_top="Крым в составе России", k=kn,
                                   cx=W * 0.68, cy=H * 0.42, px=200), a)
    predel = None
    kp = C.seg(t, T["nar3_predel"] + 0.3, T["nar3_predel"] + 0.8)
    if kp > 0:
        predel = C.text_layer(["ПРЕДЕЛ ОЖИДАНИЙ"], "head_l", 44, C.WHITE, W * 0.68, H * 0.62, "ms", track=0.3, a=kp)
    return C.over(img, tag, num, predel).convert("RGB")


def s_title(t):
    """титр: слово de facto, затем три строки диктора по репликам, «Запомните это слово»"""
    img = Image.new("RGB", (W, H), C.BG)
    img = C.vignette(img, 0.35)
    k = C.seg(t, T["title"], T["title"] + 0.7)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    # слово растёт из 70% до 100%
    sc = 0.7 + 0.3 * C.out_cubic(k)
    pulse = 0.0
    if t >= T["t_zapomni"]:
        pulse = 0.03 * math.sin((t - T["t_zapomni"]) * 3.0) * (1 - C.seg(t, T["t_zapomni"], T["t_zapomni"] + 2.5))
    f = C.font("head", int(260 * (sc + pulse) * SS))
    a = int(255 * C.smoother(k))
    C.tracked(d, W / 2 * SS, (H / 2 + 60) * SS, "de facto", f, C.WHITE + (a,), 0.02, "ms")
    # красная черта под словом — рисуется на «Запомните это слово»
    ku = C.seg(t, T["t_zapomni"], T["t_zapomni"] + 0.7)
    if ku > 0:
        half = 330 * SS * C.out_cubic(ku)
        d.rectangle([W / 2 * SS - half, (H / 2 + 92) * SS, W / 2 * SS + half, (H / 2 + 96) * SS], fill=C.RED + (255,))
    # строки диктора
    sub = [("никто ничего не признаёт", T["t_priznaet"]), ("никто ничего не подписывает", T["t_podpis"]),
           ("все просто живут с тем, что есть", T["t_zhivut"])]
    fs = C.font("head_l", 38 * SS)
    for i, (txt, t0) in enumerate(sub):
        ks = C.seg(t, t0, t0 + 0.4)
        if ks <= 0:
            continue
        aa = int(255 * C.smoother(ks) * (1 - 0.7 * C.seg(t, T["t_zapomni"], T["t_zapomni"] + 0.5)))
        C.tracked(d, W / 2 * SS, (H / 2 + 170 + i * 50) * SS, txt.upper(), fs, C.GREY + (aa,), 0.26, "ms")
    return C.over(img, C.done(lay)).convert("RGB")


def frame(t):
    if t < T["orig1"]:
        img = s_black(t)
    elif t < T["pause1"]:
        img = s_orig(t, "csis_outrage.mp4", 1.22, T["orig1"], T["olga1"], T["pause1"], EN1, RU1, title=True)
        img = C.fade(img, C.seg(t, T["orig1"], T["orig1"] + 0.6))
    elif t < T["nar1"]:
        img = s_pause_hold(t, "csis_outrage.mp4", 1.22, T["orig1"])
    elif t < T["orig2"]:
        img = s_nar1(t)
    elif t < T["pause2"]:
        img = s_orig(t, "csis_obligation.mp4", 1.22, T["orig2"], T["olga2"], T["pause2"], EN2, RU2)
    elif t < T["nar2"]:
        img = s_pause_hold(t, "csis_obligation.mp4", 1.22, T["orig2"])
    elif t < T["nar3"]:
        img = s_nar2(t)
    elif t < T["orig3"]:
        img = s_nar3(t)
    elif t < T["title"]:
        img = s_orig(t, "csis_defacto.mp4", 1.28, T["orig3"], T["olga3"], T["title"], EN3, RU3,
                     hl_en=("de", "facto"), hl_ru=("де-факто",))
    else:
        img = s_title(t)
    return C.grain(img.convert("RGB"), t, 0.02)


# ── рендер: кадры → ffmpeg кусками по процессам
def render_chunk(args):
    i0, i1, out = args
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1):
        im = frame(i / FPS)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    return out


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
    final = os.path.join(a.out, "F001_K1.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", silent, "-i", os.path.join(HERE, "voice", "voice_K1.mp3"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/2.4,scale=384:-1,tile=8x5",
                    "-frames:v", "1", "-update", "1", os.path.join(a.out, "F001_K1_sheet.jpg")], check=True)
    print("done", final)


if __name__ == "__main__":
    main()
