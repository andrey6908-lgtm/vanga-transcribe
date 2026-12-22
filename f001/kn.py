#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F001 «Киссинджер и Бжезинский» — куски К4…К9 одним модулем (сцены, документы, карты, звук).
Запуск: render_k4.py … render_k9.py → kn.run(N). Планка К3 v2: план ≤5 с, хроника под событие, один угол — одна надпись,
эффекты из библиотеки (D4 засвет, P13 стрелки, P36 трещины, O21 карта в углу, C9 push, L8 штамп, A39 две позиции, P29 поиск, D8 красная черта).
Тайминг реплик — voice/timing_KN.json (голос v3); метки внутри реплики — по доле букв (mk) — проверять пробными кадрами в облаке.
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
sys.path.insert(0, HERE)
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))   # ДО импорта движка — иначе архив ищется в engine/archiv
import core as C
from core import W, H, FPS, SS
import karta as K
import render_k1 as K1
import render_k2 as K2
import render_k3 as K3

SAFE_X, SAFE_Y = 96, 54
BOUNDS = {4: (403.075, 482.045), 5: (482.045, 589.12), 6: (589.12, 702.635), 7: (702.635, 894.925), 8: (894.925, 1079.685), 9: (1079.685, 1289.304)}
PIECE = None
DUR = None
R = []          # реплики куска: dict(kind,text,start,end) относительно начала куска


def load_piece(n):
    global PIECE, DUR, R
    PIECE = n
    b0, b1 = BOUNDS[n]
    DUR = round(b1 - b0, 3)
    tim = json.load(open(os.path.join(HERE, "voice", "timing_K%d.json" % n), encoding="utf-8"))
    R = [dict(kind=e["kind"], text=e["label"], start=e["start"] - b0, end=e["end"] - b0) for e in tim if e["kind"] in ("planeta", "olga", "original", "pause")]
    # диаграмма голоса читает K1._AUDIO — подменяем на этот кусок
    raw = subprocess.run([C.ffmpeg(), "-nostdin", "-loglevel", "error", "-i", os.path.join(HERE, "voice", "voice_K%d.mp3" % n),
                          "-f", "s16le", "-ac", "1", "-ar", str(K1._SR), "-"], capture_output=True).stdout
    K1._AUDIO = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def rep(i):
    """i-я озвученная реплика (planeta/olga) куска"""
    sp = [r for r in R if r["kind"] in ("planeta", "olga")]
    return sp[i]


def mk(i, sub, shift=0.0):
    """время слова/фразы sub внутри реплики i — по доле букв до неё (sub — начало фразы из f001_segments, не из обрезанного label)"""
    r = rep(i)
    full = FULL.get((PIECE, i)) or r["text"]
    pos = full.find(sub)
    if pos < 0:
        pos = 0
    frac = pos / max(1, len(full))
    return r["start"] + (r["end"] - r["start"]) * frac + shift


def at(i, frac=0.0):
    r = rep(i)
    return r["start"] + (r["end"] - r["start"]) * frac


FULL = {}   # (piece, i) → полный текст реплики (label в timing обрезан до 60 знаков)


def load_full():
    segs = json.load(open(os.path.join(HERE, "voice", "src", "f001_segments.json"), encoding="utf-8"))
    tim = json.load(open(os.path.join(HERE, "voice", "src", "timing.json"), encoding="utf-8"))
    spoken_tim = [e for e in tim if e["kind"] in ("planeta", "olga")]
    spoken_seg = [s for s in segs if s["type"] in ("planeta", "olga")]
    assert len(spoken_tim) == len(spoken_seg), (len(spoken_tim), len(spoken_seg))
    for n, (b0, b1) in BOUNDS.items():
        k = 0
        for e, s in zip(spoken_tim, spoken_seg):
            if b0 - 0.01 <= e["start"] and e["end"] <= b1 + 0.01:
                FULL[(n, k)] = s["text"]
                k += 1


# ═══════════════ ОБЩИЕ СЛОИ ═══════════════
def bg():
    return C.vignette(Image.new("RGB", (W, H), C.BG), 0.45)


def label(d, x, y, text, px=34, col=None, a=1.0, anchor="ls", kind="head_l", track=0.25):
    C.tracked(d, x * SS, y * SS, text, C.font(kind, px * SS), (col or C.WHITE) + (int(255 * a),), track, anchor)


def lines_layer(items, t):
    """items: (text, x, y, t0, px, col, anchor, kind) — строки появляются каждая в своё время (сдвиг слева, затухание)"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    for it in items:
        text, x, y, t0 = it[:4]
        px = it[4] if len(it) > 4 else 34
        col = it[5] if len(it) > 5 else C.WHITE
        anchor = it[6] if len(it) > 6 else "ls"
        kind = it[7] if len(it) > 7 else "head_l"
        k = C.seg(t, t0, t0 + 0.45)
        if k <= 0:
            continue
        dx = (1 - C.out_cubic(k)) * 30
        label(d, x + dx, y, text, px, col, C.smoother(k), anchor, kind)
    return C.done(lay)


def strike_layer(x0, x1, y, k, col=None, h=5):
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.rectangle([x0 * SS, y * SS, (x0 + (x1 - x0) * C.out_cubic(k)) * SS, (y + h) * SS], fill=(col or C.RED) + (255,))
    return C.done(lay)


def stamp(text, k, cx, cy, ang=-12, col=None, px=64):
    """штамп (L8/O22): рамка + слово, падает с лёгким перелётом масштаба"""
    if k <= 0:
        return None
    col = col or C.RED
    e = C.out_back(k) if hasattr(C, "out_back") else C.out_cubic(k)
    sc = 1.6 - 0.6 * e
    f = C.font("head", int(px * SS))
    tmp = Image.new("RGBA", (int(W * SS * 0.6), int(200 * SS)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    tw = C.text_w(d, text, f, 0.12)
    bw, bh = tw + 60 * SS, 120 * SS
    box = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
    db = ImageDraw.Draw(box)
    db.rectangle([3 * SS, 3 * SS, bw - 3 * SS, bh - 3 * SS], outline=col + (255,), width=6 * SS)
    C.tracked(db, bw / 2, bh * 0.68, text, f, col + (255,), 0.12, "ms")
    box = box.resize((max(2, int(bw * sc / SS)), max(2, int(bh * sc / SS))), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC)
    box.putalpha(box.split()[3].point(lambda v: int(v * min(1.0, k * 1.5))))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(box, (int(cx - box.width / 2), int(cy - box.height / 2)))
    return lay


# ── документ: лист бумаги с заголовком, подзаголовком, абзацами; одна-две строки подсвечены маркером
_docs = {}


def doc(key, title, sub, paras, hl=None, w=1100, h=700, seed=3, serif_px=31, quote_idx=None):
    """hl — индекс абзаца, который подсвечивается маркером (жёлтая полоса под строками); quote_idx — абзац курсивом"""
    if key in _docs:
        return _docs[key]
    s = 2
    im = C.paper(w * s, h * s, seed=seed, tone=C.PAPER)
    d = ImageDraw.Draw(im)
    x0 = 56 * s
    C.tracked(d, x0, 62 * s, title.upper(), C.font("head_l", 24 * s), C.INK + (255,), 0.16)
    C.tracked(d, x0, 92 * s, sub.upper(), C.font("head", 15 * s), (110, 104, 96, 255), 0.2)
    d.line([x0, 110 * s, (w - 56) * s, 110 * s], fill=(150, 142, 128), width=s)
    y = 160 * s
    boxes = []
    for pi, par in enumerate(paras):
        kind = "serif_i" if (quote_idx is not None and pi == quote_idx) else "serif"
        fb = C.font(kind, serif_px * s)
        ls = C.wrap(par, kind, serif_px, w - 112)
        y0 = y
        for ln in ls:
            d.text((x0, y), ln, font=fb, fill=C.INK, anchor="ls")
            y += serif_px * 1.4 * s
        boxes.append((x0 - 8 * s, y0 - serif_px * 1.05 * s, (w - 48) * s, y - serif_px * 0.25 * s))
        y += 20 * s
    _docs[key] = (im, boxes)
    return _docs[key]


def place_doc(frame, dockey, cx, cy, scale, k_in=1.0, hl=None, hl_k=0.0, tilt=0.0, zoom_focus=None):
    """лист в кадр: центр, масштаб, появление, подсветка абзаца hl маркером (hl_k 0…1), лёгкий наклон"""
    im, boxes = _docs[dockey]
    im = im.copy()
    if hl is not None and hl_k > 0:
        d = ImageDraw.Draw(im, "RGBA")
        xa, ya, xb, yb = boxes[hl]
        d.rectangle([xa, ya, xa + (xb - xa) * C.out_cubic(hl_k), yb], fill=(255, 226, 120, 150))
    sw, sh = im.size
    if zoom_focus is None:
        small = im.resize((int(sw / 2 * scale), int(sh / 2 * scale)), Image.LANCZOS)
        x, y = int(cx - small.width / 2), int(cy - small.height / 2)
    else:
        fx, fy = zoom_focus
        need_w, need_h = W / scale * 2 + 4, H / scale * 2 + 4
        bx0, by0 = int(max(0, fx - need_w / 2)), int(max(0, fy - need_h / 2))
        bx1, by1 = int(min(sw, fx + need_w / 2)), int(min(sh, fy + need_h / 2))
        crop = im.crop((bx0, by0, bx1, by1))
        small = crop.resize((int((bx1 - bx0) * scale / 2), int((by1 - by0) * scale / 2)), Image.LANCZOS)
        x, y = int(cx - (fx - bx0) * scale / 2), int(cy - (fy - by0) * scale / 2)
    sm = small.convert("RGBA")
    if tilt:
        sm = sm.rotate(tilt, expand=True, resample=Image.BICUBIC)
        x, y = int(cx - sm.width / 2), int(cy - sm.height / 2)
    e = C.smoother(k_in)
    sm.putalpha(sm.split()[3].point(lambda v: int(v * e)))
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    shd, pad = C.shadow_box(sm.size, blur=26, a=int(150 * e))
    lay.alpha_composite(shd, (x - pad, y - pad + 10 + int((1 - e) * 30)))
    lay.alpha_composite(sm, (x, y + int((1 - e) * 30)))
    frame = frame.convert("RGBA")
    frame.alpha_composite(lay)
    return frame


def doc_scene(t, dockey, t0, hl=None, t_hl=None, cap=None, t_cap=None, scale=0.98, cy=None, zoom_to=None, extra=None):
    """лист на графите: въезжает, абзац hl подсвечивается с t_hl, подпись cap=(место,дата,источник)"""
    img = bg().convert("RGBA")
    k_in = C.seg(t, t0, t0 + 0.6)
    hk = C.seg(t, t_hl, t_hl + 0.7) if (hl is not None and t_hl is not None) else 0.0
    zf = None
    sc = scale
    if zoom_to is not None and hk > 0:
        # медленный наезд к подсвеченному абзацу
        im, boxes = _docs[dockey]
        xa, ya, xb, yb = boxes[hl]
        zf = ((xa + xb) / 2, (ya + yb) / 2)
        sc = scale + (zoom_to - scale) * C.smoother(C.seg(t, t_hl, t_hl + 1.6))
    img = place_doc(img, dockey, W / 2, cy if cy else H / 2, sc, k_in, hl, hk, zoom_focus=zf)
    layers = []
    if cap and t_cap is not None:
        layers.append(C.caption(cap[0], cap[1], cap[2], C.seg(t, t_cap, t_cap + 0.5)))
    if extra:
        layers.extend(extra)
    return C.over(img, *layers).convert("RGB")


# ── фото со сдержанным наездом
def foto_scene(t, name, t0, dur, zoom=0.07, cx=0.5, cy=0.4, film=0.25, cap=None, t_cap=None, plate=None, t_plate=None, dark=0.0):
    im = C.cover(C.foto(name), (W, H), cx, cy) if hasattr(C, "cover") else C.foto(name)
    img = C.kb(im, C.clamp((t - t0) / max(1.0, dur)), zoom=zoom, cx=cx, cy=cy)
    if film:
        img = C.film_look(img, t, k=film, scratches=False)
    img = C.vignette(img, 0.3)
    if dark:
        img = C.fade(img, 1 - dark)
    layers = []
    if cap and t_cap is not None:
        layers.append(C.caption(cap[0], cap[1], cap[2], C.seg(t, t_cap, t_cap + 0.5)))
    if plate and t_plate is not None:
        layers.append(K1.plate(plate[0], plate[1], C.seg(t, t_plate, t_plate + 0.5)))
    return C.over(img, *layers).convert("RGB")


# ── архивное видео со сдержанным наездом
def vid_scene(t, name, t0, dur, src=0.0, zoom=0.06, cx=0.5, cy=0.45, vz=1.0, vcx=0.5, vcy=0.5, film=0.2, cap=None, t_cap=None, plate=None, t_plate=None, dark=0.0):
    v = K1.vid(name, src, zoom=vz, cx=vcx, cy=vcy).at(max(0.0, t - t0))
    img = C.kb(v, C.clamp((t - t0) / max(1.0, dur)), zoom=zoom, cx=cx, cy=cy)
    if film:
        img = C.film_look(img, t, k=film, scratches=False)
    img = C.vignette(img, 0.3)
    if dark:
        img = C.fade(img, 1 - dark)
    layers = []
    if cap and t_cap is not None:
        layers.append(C.caption(cap[0], cap[1], cap[2], C.seg(t, t_cap, t_cap + 0.5)))
    if plate and t_plate is not None:
        layers.append(K1.plate(plate[0], plate[1], C.seg(t, t_plate, t_plate + 0.5)))
    return C.over(img, *layers).convert("RGB")


# ── герой говорит (оригинальный голос) + полоса перевода + диаграмма голоса
def hero_scene(t, name, src, t0, t_olga, t_end, ru, en=None, hl_en=None, hl_ru=None, vz=1.38, vcy=0.02, vcx=0.5, push=0.06, cap=None):
    v = K1.vid(name, src, zoom=vz, cy=vcy, cx=vcx).at(max(0.0, t - t0))
    img = C.kb(v, C.clamp((t - t0) / max(1.0, t_end - t0)), zoom=push, cx=0.5, cy=0.42)
    img = C.vignette(img, 0.25)
    k_en = C.seg(t, t0 + 0.15, t0 + 0.6)
    k_ru = C.seg(t, t_olga, t_olga + 0.45)
    layers = [K1.band(en, ru if t >= t_olga - 0.01 else None, k_en if en else 0.0, k_ru, hl_en, hl_ru)]
    k_w = C.seg(t, t0, t0 + 0.4) * (1 - C.seg(t, t_olga - 0.25, t_olga + 0.15))
    layers.append(K1.wave_layer(t, k_w, K1.band.last_y0 - 18))
    if cap:
        layers.append(C.caption(cap[0], cap[1], cap[2], C.seg(t, t0 + 0.3, t0 + 0.8) * (1 - C.seg(t, t0 + 4.5, t0 + 5.0)), y=SAFE_Y + 60))
    return C.over(img, *layers).convert("RGB")


# ── «текст на экране» + перевод: документ с подсвеченной цитатой и полосой перевода
def text_quote_scene(t, dockey, t_doc, hl, t_olga, ru, cap=None):
    img = bg().convert("RGBA")
    k_in = C.seg(t, t_doc, t_doc + 0.6)
    hk = C.seg(t, t_olga - 0.3, t_olga + 0.5)
    img = place_doc(img, dockey, W / 2, H / 2 - 90, 0.9, k_in, hl, hk)
    layers = [K1.band(None, ru if t >= t_olga - 0.01 else None, 0.0, C.seg(t, t_olga, t_olga + 0.45))]
    if cap:
        layers.append(C.caption(cap[0], cap[1], cap[2], C.seg(t, t_doc + 0.2, t_doc + 0.7), y=SAFE_Y + 60))
    return C.over(img, *layers).convert("RGB")


# ── карта
def ua_map(t, k_in=1.0, zones=(), lines=(), cities=(), labels=(), okno=None, hot="Ukraine", drift=0.0, extra=()):
    """zones: (coords, k, color, fill_a, hatch); lines: (coords, k, color, width); cities: (names, k); labels: (text,lon,lat,k,px)"""
    okno = okno or K.UA
    img = K3.base("ua" if okno is K.UA else "eu", okno, hot)
    layers = []
    for (coords, k, col, fa, hatch) in zones:
        if k > 0:
            layers.append(K.zone_layer(coords, k, okno=okno, color=col, fill_a=fa, outline=True, hatch=hatch))
    for (coords, k, col, wd) in lines:
        if k > 0:
            layers.append(K.line_layer(coords, k, okno=okno, color=col, width=wd, glow=True, head=False))
    for (names, k) in cities:
        if k > 0:
            layers.append(K.city_layer(names, k, okno=okno, px=24))
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    for (text, lon, lat, k, px) in labels:
        if k > 0:
            px_, py_ = okno.xy(lon, lat)
            label(d, px_, py_, text, px, C.WHITE, C.smoother(k), "ms", "head", 0.12)
    layers.append(C.done(lay))
    layers.extend(extra)
    out = C.over(img, *layers).convert("RGB")
    if drift:
        out = C.kb(out, drift, zoom=0.06, cx=0.55, cy=0.5)
    return C.fade(out, k_in)


# ── шкала лет (D2/P28): год крупно, бегущий счётчик и засечки
def years_layer(t, t0, dur, y_from, y_to, cx=W / 2, cy=H / 2):
    k = C.seg(t, t0, t0 + dur)
    if k <= 0:
        return None
    e = C.out_cubic(k)
    yr = int(round(y_from + (y_to - y_from) * e))
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    label(d, cx, cy + 60, "%d" % yr, 220, C.WHITE, 1.0, "ms", "head", 0.04)
    n = abs(y_to - y_from)
    for i in range(n + 1):
        x = SAFE_X + 120 + (W - 2 * SAFE_X - 240) * i / n
        on = (i <= n * e) if y_to > y_from else (i >= n * (1 - e))
        col = (C.RED if on else C.GREY) + (255 if on else 120,)
        d.rectangle([x * SS, (cy + 130) * SS, (x + 3) * SS, (cy + 130 + (16 if i % 5 == 0 else 8)) * SS], fill=col)
    return C.done(lay)


# ── цепочка карточек (К7): до 4 карточек в ряд, между 3 и 4 — пустое место с «?»
def chain_layer(t, cards, gap_k=0.0, strike=None):
    """cards: (title, sub, t0); карточка j появляется в t0; gap_k — «пустое место» между 3-й и 4-й"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    n = 4
    cw, ch = 330, 300
    gap = 60 + 160 * C.out_cubic(gap_k)
    total = n * cw + (n - 1) * gap
    x0 = W / 2 - total / 2
    y = H / 2 - ch / 2 + 30
    for j, (title, sub, t0) in enumerate(cards):
        k = C.seg(t, t0, t0 + 0.5)
        if k <= 0:
            continue
        e = C.out_cubic(k)
        x = x0 + j * (cw + gap)
        a = int(255 * C.smoother(k))
        dy = (1 - e) * 40
        d.rectangle([x * SS, (y + dy) * SS, (x + cw) * SS, (y + dy + ch) * SS], fill=(16, 20, 28, a), outline=(90, 96, 110, a), width=2 * SS)
        d.rectangle([x * SS, (y + dy) * SS, (x + cw) * SS, (y + dy + 6) * SS], fill=C.RED + (a,))
        label(d, x + 24, y + dy + 70, "ЗВЕНО %d" % (j + 1), 22, C.GREY, a / 255, "ls", "head_l", 0.3)
        for li, ln in enumerate(C.wrap(title, "head", 34, cw - 48)):
            label(d, x + 24, y + dy + 130 + li * 44, ln, 34, C.WHITE, a / 255, "ls", "head", 0.06)
        for li, ln in enumerate(C.wrap(sub, "head_l", 22, cw - 48)):
            label(d, x + 24, y + dy + ch - 70 + li * 28, ln, 22, C.GREY, a / 255, "ls", "head_l", 0.2)
        if j < n - 1:
            kk = C.seg(t, t0 + 0.5, t0 + 0.9)
            if kk > 0:
                gx0, gx1 = x + cw + 8, x + cw + gap - 8
                d.line([gx0 * SS, (y + ch / 2) * SS, (gx0 + (gx1 - gx0) * kk) * SS, (y + ch / 2) * SS], fill=C.GREY + (200,), width=3 * SS)
    if gap_k > 0:
        x = x0 + 3 * (cw + gap) - gap / 2
        label(d, x, H / 2 + 60, "?", 160, C.RED, gap_k, "ms", "head", 0.0)
        label(d, x, H / 2 + 120, "8 ЛЕТ", 30, C.GREY, gap_k, "ms", "head_l", 0.3)
    return C.done(lay)


# ── стол с бумагами (К8): перспектива — четыре листа ложатся на тёмный стол
def table_scene(t, papers, t_in):
    """papers: (title, date, t0, stamp_text) — лист j ложится в t0; stamp_text появляется через 0,8 с"""
    img = bg().convert("RGBA")
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    k0 = C.seg(t, t_in, t_in + 0.8)
    # стол: трапеция
    d.polygon([(W * 0.08 * SS, H * 0.92 * SS), (W * 0.92 * SS, H * 0.92 * SS), (W * 0.78 * SS, H * 0.38 * SS), (W * 0.22 * SS, H * 0.38 * SS)], fill=(22, 24, 30, int(255 * k0)))
    d.line([(W * 0.22 * SS, H * 0.38 * SS), (W * 0.78 * SS, H * 0.38 * SS)], fill=(70, 74, 84, int(255 * k0)), width=2 * SS)
    img.alpha_composite(C.done(lay))
    pw, ph = 300, 400
    xs = [W * 0.2, W * 0.4, W * 0.6, W * 0.8]
    for j, (title, date, t0, st) in enumerate(papers):
        k = C.seg(t, t0, t0 + 0.6)
        if k <= 0:
            continue
        e = C.out_cubic(k)
        paper = C.paper(pw, ph, seed=20 + j, tone=C.PAPER)
        dp = ImageDraw.Draw(paper)
        for li, ln in enumerate(C.wrap(title, "head_l", 24, pw - 50)):
            C.tracked(dp, 25, 60 + li * 30, ln.upper(), C.font("head_l", 22), C.INK + (255,), 0.1)
        C.tracked(dp, 25, 60 + 30 * 3, date.upper(), C.font("head", 15), (110, 104, 96, 255), 0.2)
        for li in range(9):
            dp.rectangle([25, 190 + li * 20, pw - 25 - (li * 53) % 90, 196 + li * 20], fill=(200, 192, 176))
        kst = C.seg(t, t0 + 0.8, t0 + 1.2)
        if st and kst > 0:
            f = C.font("head", 36)
            dp2 = ImageDraw.Draw(paper, "RGBA")
            dp2.rectangle([40, ph - 110, pw - 40, ph - 50], outline=C.RED + (int(255 * kst),), width=4)
            C.tracked(dp2, pw / 2, ph - 66, st, f, C.RED + (int(255 * kst),), 0.1, "ms")
        sc = 0.75 - 0.08 * (1 - e)
        ang = (-6 + 4 * j) * e
        pim = paper.convert("RGBA").resize((int(pw * sc), int(ph * sc)), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC)
        pim.putalpha(pim.split()[3].point(lambda v: int(v * C.smoother(k))))
        y = H * 0.62 - (1 - e) * 220
        shd, pad = C.shadow_box(pim.size, blur=20, a=int(140 * k))
        img.alpha_composite(shd, (int(xs[j] - pim.width / 2) - pad, int(y - pim.height / 2) - pad + 8))
        img.alpha_composite(pim, (int(xs[j] - pim.width / 2), int(y - pim.height / 2)))
    return img


# ── две позиции (A39) / две колонки (К9)
def two_columns(t, left_title, right_title, rows, t_title, strike_side=None):
    """rows: (side 'L'|'R', text, t0, kind 'za'|'protiv')"""
    img = bg().convert("RGBA")
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    kt = C.seg(t, t_title, t_title + 0.5)
    for side, txt, cx in (("L", left_title, W * 0.27), ("R", right_title, W * 0.73)):
        label(d, cx, SAFE_Y + 110, txt, 56, C.WHITE, C.smoother(kt), "ms", "head", 0.1)
        d.rectangle([(cx - 220) * SS, (SAFE_Y + 128) * SS, (cx - 220 + 440 * C.out_cubic(kt)) * SS, (SAFE_Y + 132) * SS], fill=C.RED + (255,))
    d.line([(W / 2) * SS, (SAFE_Y + 80) * SS, (W / 2) * SS, (H - SAFE_Y) * SS], fill=(70, 74, 84, int(255 * kt)), width=2 * SS)
    ys = {"L": SAFE_Y + 200, "R": SAFE_Y + 200}
    for (side, txt, t0, kind) in rows:
        k = C.seg(t, t0, t0 + 0.45)
        cx = W * 0.27 if side == "L" else W * 0.73
        lines = C.wrap(txt, "head_l", 34, 780)
        if k > 0:
            e = C.out_cubic(k)
            mark = "ЗА" if kind == "za" else "ПРОТИВ"
            col = C.WHITE if kind == "za" else C.GREY
            label(d, cx - 390 + (1 - e) * 30, ys[side], mark, 22, C.RED if kind == "za" else C.GREY, C.smoother(k), "ls", "head", 0.3)
            for li, ln in enumerate(lines):
                label(d, cx - 390 + (1 - e) * 30, ys[side] + 40 + li * 42, ln, 34, col, C.smoother(k), "ls", "head_l", 0.12)
        ys[side] += 40 + len(lines) * 42 + 34
    img.alpha_composite(C.done(lay))
    return img


# ── чип исхода (К6): «ИСХОД 1/2/3» справа сверху
OUT_TONES = {1: C.RED, 2: C.GREY, 3: C.WHITE}


def chip_out(n, k, what):
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    a = C.smoother(k)
    dx = (1 - C.out_cubic(k)) * 30
    label(d, W - SAFE_X + dx, SAFE_Y + 70, "ИСХОД %d" % n, 44, C.WHITE, a, "rs", "head", 0.08)
    label(d, W - SAFE_X + dx, SAFE_Y + 104, what, 24, C.GREY, a, "rs", "head_l", 0.3)
    d.rectangle([(W - SAFE_X - 220) * SS, (SAFE_Y + 116) * SS, (W - SAFE_X) * SS, (SAFE_Y + 120) * SS], fill=OUT_TONES[n] + (int(255 * a),))
    return C.done(lay)


# ── счёт (К4/К7): «ПРЕДСКАЗАЛИ 1 : 0 СПЛАНИРОВАЛИ»
def score_scene(t, t0, left, right, note=None, t_note=None, dim_after=None):
    img = bg()
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    k = C.seg(t, t0, t0 + 0.6)
    e = C.smoother(k)
    label(d, W * 0.28, H / 2 - 40, "ПРЕДСКАЗАЛИ", 44, C.WHITE, e, "ms", "head", 0.12)
    label(d, W * 0.72, H / 2 - 40, "СПЛАНИРОВАЛИ", 44, C.WHITE, e, "ms", "head", 0.12)
    kn = C.seg(t, t0 + 0.4, t0 + 0.9)
    label(d, W * 0.28, H / 2 + 150, str(left), 200, C.RED, C.smoother(kn), "ms", "head", 0.0)
    label(d, W * 0.72, H / 2 + 150, str(right), 200, C.GREY, C.smoother(kn), "ms", "head", 0.0)
    label(d, W / 2, H / 2 + 120, ":", 160, C.GREY, e, "ms", "head", 0.0)
    if note and t_note is not None:
        label(d, W / 2, H - SAFE_Y - 40, note.upper(), 34, C.GREY, C.smoother(C.seg(t, t_note, t_note + 0.4)), "ms", "head_l", 0.3)
    out = C.over(img, C.done(lay)).convert("RGB")
    if dim_after is not None:
        out = C.fade(out, 1 - 0.5 * C.seg(t, dim_after, dim_after + 0.8))
    return out


# ═══════════════ ЗВУК ═══════════════
def mix_audio(silent, final, music, sfx):
    """music: список (file, offset_in_track, t_from, t_to, fade_in, fade_out, vol); sfx: (file, at, vol).
    Голос героя (оригинальные вставки) уже в voice_KN.mp3; под ним музыка приглушается через duck-окна DUCK."""
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_K%d.mp3" % PIECE)]
    parts, mix = [], ["[1:a]"]
    for j, (name, off, ta, tb, fi, fo, vol) in enumerate(music):
        inputs += ["-i", os.path.join(HERE, "zvuk", name)]
        dur = tb - ta
        fl = "[%d:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS" % (2 + j, off, off + dur + 0.5)
        if fi > 0:
            fl += ",afade=t=in:st=0:d=%.2f" % fi
        if fo > 0:
            fl += ",afade=t=out:st=%.2f:d=%.2f" % (max(0, dur - fo), fo)
        fl += ",volume=%.3f,adelay=%d|%d[m%d]" % (vol, int(ta * 1000), int(ta * 1000), j)
        parts.append(fl)
        mix.append("[m%d]" % j)
    nmus = len(music)
    for j, (name, at_, vol) in enumerate(sfx):
        inputs += ["-i", os.path.join(HERE, "zvuk", name)]
        ms = int(max(0, at_) * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (2 + nmus + j, vol, ms, ms, j))
        mix.append("[s%d]" % j)
    duck = ""
    if DUCK:
        duck = "+".join("between(t,%.2f,%.2f)" % (a, b) for a, b in DUCK)
    if nmus and duck:
        # музыка — отдельным саммиксом с приглушением под голос героя
        parts.append("".join("[m%d]" % j for j in range(nmus)) + "amix=inputs=%d:duration=longest:normalize=0,volume='if(%s,0.4,1.0)':eval=frame[mus]" % (nmus, duck))
        mix = ["[1:a]", "[mus]"] + [m for m in mix if m.startswith("[s")]
    fc = ";".join(parts) + ";" + "".join(mix) + "amix=inputs=%d:duration=first:normalize=0[a]" % len(mix)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)


DUCK = []
FLASHES = []
MUSIC = []
SFX = []
SCENES = []   # (t_end, fn)


def frame(t):
    for t_end, fn in SCENES:
        if t < t_end:
            img = fn(t)
            break
    else:
        img = SCENES[-1][1](t)
    img = K3.flash(img, t, FLASHES)
    return C.grain(img.convert("RGB"), t, 0.02)


def render_chunk(args):
    i0, i1, out, n = args
    if not SCENES:   # Python 3.14: дочерний процесс может стартовать без состояния модуля — собираем сцены заново
        import kn_scenes
        load_full()
        load_piece(n)
        kn_scenes.build(n)
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close()
    p.wait()
    return out


def run(n):
    import kn_scenes
    load_full()
    load_piece(n)
    kn_scenes.build(n)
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
    nfr = int(round(DUR * FPS))
    step = int(math.ceil(nfr / a.workers))
    jobs = [(i, min(nfr, i + step), os.path.join(a.out, "chunk_%02d.mp4" % (i // step)), n) for i in range(0, nfr, step)]
    import multiprocessing
    try:
        multiprocessing.set_start_method("fork")
    except RuntimeError:
        pass
    from multiprocessing import Pool
    with Pool(a.workers) as pool:
        outs = pool.map(render_chunk, jobs)
    lst = os.path.join(a.out, "list.txt")
    with open(lst, "w") as f:
        for o in outs:
            f.write("file '%s'\n" % os.path.abspath(o))
    silent = os.path.join(a.out, "video.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    final = os.path.join(a.out, "F001_K%d.mp4" % n)
    mix_audio(silent, final, MUSIC, SFX)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/%.2f,scale=384:-1,tile=8x6" % (DUR / 48.0),
                    "-frames:v", "1", "-update", "1", os.path.join(a.out, "F001_K%d_sheet.jpg" % n)], check=True)
    print("done", final)
