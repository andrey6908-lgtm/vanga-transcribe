#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010 «Сталин» — общие помощники (перенос из F005) кусков (инфраструктура, не сцены): тайминг и фразы диктора, окно записи, плёнка, бумага, газетная полоса,
карты по координатам, звук и рендер. Сцены каждого куска — в своём render_kN.py."""
import argparse, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C
import karta as K
from core import W, H, FPS, SS
SAFE_X, SAFE_Y = 96, 54
ZVUK = os.path.join(HERE, "..", "f001", "zvuk")

PIECE = None; TIM = []; T0 = 0.0; DUR = 0.0; P = []; O = []; _CUES = []
def init(piece):
    global PIECE, TIM, T0, DUR, P, O, _CUES
    PIECE = piece
    TIM = json.load(open(os.path.join(HERE, "voice", "timing_%s.json" % piece), encoding="utf-8"))
    T0 = TIM[0]["start"]; DUR = max(e["end"] for e in TIM) - T0
    P = [e for e in TIM if e["kind"] == "planeta"]; O = [e for e in TIM if e["kind"] == "original"]
    _CUES = []
    for blk in re.split(r"\n\s*\n", open(os.path.join(HERE, "voice", "voice_%s.srt" % piece), encoding="utf-8-sig").read().strip()):
        ls = blk.split("\n")
        if len(ls) < 3: continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)", ls[1]); g = [int(x) for x in m.groups()]
        _CUES.append((g[0]*3600+g[1]*60+g[2]+g[3]/1000, g[4]*3600+g[5]*60+g[6]+g[7]/1000, ls[2]))
def rel(x): return x - T0
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower())
def cue(phrase, default=None, after=0.0):
    """начало фразы (с от начала куска) по субтитрам (внутри фразы — по доле букв); after — искать не раньше этой секунды"""
    n = norm(phrase)
    for s, e, txt in _CUES:
        if e < after: continue
        nt = norm(txt); i = nt.find(n[:14])
        if i >= 0: return s + (e - s) * i / max(1, len(nt))
    # нет в одной строке субтитров — ищем в тексте реплики и считаем время по доле букв внутри реплики
    for e in P:
        if rel(e["end"]) < after: continue
        nt = norm(e["text"]); i = nt.find(n[:14])
        if i >= 0: return rel(e["start"]) + (rel(e["end"]) - rel(e["start"])) * i / max(1, len(nt))
    if default is None: raise KeyError("фраза не найдена ни в srt, ни в репликах: " + phrase)
    return default
def pstart(i): return rel(P[i]["start"])
def pend(i): return rel(P[i]["end"])

# ── окно записи
FW, FH = 1120, 840
FX, FY = 160, 112
_vids = {}
def ofile(n):
    """файл подлинной записи/клипа по номеру слота n (timing: kind=original, clip=n, file=имя в archiv)"""
    return next(o["file"] for o in O if o["clip"] == n)
def vid(n):
    if n not in _vids: _vids[n] = C.Vid(ofile(n), size=(FW, FH))
    return _vids[n]
_vfull = {}
def vidfull(name, start=0.0, cx=0.5, cy=0.5, zoom=1.0):
    """хроника во весь кадр: файл из archiv/clips, с секунды start"""
    key = (name, round(start, 2), cx, cy, zoom)
    if key not in _vfull: _vfull[key] = C.Vid(name, src_start=start, size=(W, H), cx=cx, cy=cy, zoom=zoom)
    return _vfull[key]
_still = {}
def still(n, last=False):
    key = (n, last)
    if key not in _still:
        v = C.Vid(ofile(n), size=(FW, FH))
        d = next(o["clip_dur"] for o in O if o["clip"] == n) if any(o["clip"] == n for o in O) else 3.0
        _still[key] = v.at((d - 0.08) if last else 0.0).copy()
    return _still[key]
_tape_noise = {}
def tape(img, t, k=1.0):
    """запись как старая плёнка (окно любого размера): чуть сепии, мерцание, зерно, виньетка"""
    a = np.asarray(img.convert("RGB"), np.float32)
    lum = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.3 * k) + lum * 0.3 * k
    a[:, :, 0] += 8 * k; a[:, :, 2] -= 10 * k
    a *= 1.0 + 0.03 * k * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0)
    key = (img.size, int(t * FPS) % 61)
    if key not in _tape_noise:
        rng = np.random.default_rng(500 + key[1]); _tape_noise[key] = rng.normal(0, 1, (img.size[1], img.size[0])).astype(np.float32)
    a += _tape_noise[key][:, :, None] * 0.06 * k * 255
    return C.vignette(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB"), 0.6 * k)
def comp(lay, im, x, y):
    """наложить im на lay в (x, y), допуская отрицательные/выходящие координаты"""
    x, y = int(x), int(y); sx = max(0, -x); sy = max(0, -y)
    if sx or sy: im = im.crop((sx, sy, im.size[0], im.size[1])); x += sx; y += sy
    if x >= lay.size[0] or y >= lay.size[1]: return
    w = min(im.size[0], lay.size[0] - x); h = min(im.size[1], lay.size[1] - y)
    if w <= 0 or h <= 0: return
    if (w, h) != im.size: im = im.crop((0, 0, w, h))
    lay.alpha_composite(im, (x, y))
def frame_window(img_in, k, scale=1.0, pos=None, dimk=0.0):
    """рамка с записью: img_in — FW×FH; k — появление; scale/pos (центр); dimk — затемнение"""
    if k <= 0: return None
    w, h = int(FW * scale), int(FH * scale)
    cx, cy = pos or (FX + FW / 2, FY + FH / 2)
    lay = C.layer(); d = ImageDraw.Draw(lay); kk = C.smoother(k)
    x0, y0 = int((cx - w / 2) * SS), int((cy - h / 2) * SS)
    sh, pad = C.shadow_box((w * SS, h * SS), blur=24 * SS, a=int(170 * kk)); comp(lay, sh, x0 - pad, y0 - pad + 10 * SS)
    im = img_in.resize((w * SS, h * SS), Image.LANCZOS).convert("RGBA")
    if dimk > 0: im = Image.blend(im, Image.new("RGBA", im.size, (10, 10, 12, 255)), C.clamp(dimk))
    lay.alpha_composite(C.alpha(im, kk), (x0, y0))
    d.rectangle([x0, y0, x0 + w * SS, y0 + h * SS], outline=C.GREY2 + (int(255 * kk),), width=2 * SS)
    return C.done(lay)
def source_caption(k, y=FY + FH + 42, x=FX):
    return C.caption("„Взгляд“, начало мая 1995 года", "запись интервью · 1 ч 29 мин", None, k=k, y=y, x=x)
def tc_tag(text, k, x=FX + FW, y=FY - 16):
    if k <= 0: return None
    return C.text_layer([text], "head_l", 26, C.GREY, x, y, "rs", track=0.2, a=k)
def typed(text, k, x, y, maxw, px=44, kind="serif_i", color=C.WHITE, a=1.0):
    """слова по буквам"""
    if k <= 0: return None
    lines = C.wrap(text, kind, px, maxw); n = int(len(text) * C.clamp(k)); out = []; used = 0
    for ln in lines:
        take = max(0, min(len(ln), n - used)); out.append(ln[:take]); used += len(ln) + 1
    return C.text_layer(out, kind, px, color, x, y, "ls", lead=1.25, a=a)
def clip_scene(img, t, n, t_grow, pic_before=None, words="", tc="", words_xy=(FX + FW + 60, 420)):
    """общий ход: рамка вырастает в t_grow, в слоте играет кусок n со словами строкой; до/после — стоп-кадр"""
    o = next(o for o in O if o["clip"] == n); a0 = rel(o["clip_start"]); d = o["clip_dur"]
    playing = a0 <= t < a0 + d
    pic = vid(n).at(t - a0) if playing else (still(n, last=t >= a0 + d) if pic_before is None or t >= a0 else pic_before)
    pic = tape(pic, t, 0.6)
    k = C.seg(t, t_grow, t_grow + 0.6)
    layers = [frame_window(pic, k, 1.0, None, 0.0 if playing or t < a0 else 0.3), source_caption(C.seg(t, t_grow + 0.4, t_grow + 1.0))]
    if t >= a0:
        layers.append(tc_tag(tc, C.seg(t, a0, a0 + 0.4)))
        layers.append(typed(words, (t - a0) / (d * 0.85), words_xy[0], words_xy[1], W - SAFE_X - words_xy[0]))
    return C.over(img, *layers).convert("RGB")

# ── фон, бумага, документы
def bg_dark(): return C.vignette(Image.new("RGB", (W, H), C.BG), 0.4)
_shade = None
def bottom_shade(img, h=300, k=0.78):
    global _shade
    if _shade is None:
        g = np.linspace(0, 1, h, dtype=np.float32) ** 1.6
        _shade = np.ones((H, W, 1), np.float32); _shade[H - h:, :, 0] = (1 - k * g)[:, None]
    a = np.asarray(img.convert("RGB"), np.float32) * _shade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
_tshade = None
def top_shade(img, h=260, k=0.7):
    """тёмный градиент сверху — чтобы надписи читались на светлом небе"""
    global _tshade
    if _tshade is None:
        g = np.linspace(1, 0, h, dtype=np.float32) ** 1.6
        _tshade = np.ones((H, W, 1), np.float32); _tshade[:h, :, 0] = (1 - k * g)[:, None]
    a = np.asarray(img.convert("RGB"), np.float32) * _tshade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
_foto_cache = {}
def foto(name, maxw=2100):
    if name not in _foto_cache:
        im = C.foto(name)
        if im.size[0] > maxw: im = im.resize((maxw, int(im.size[1] * maxw / im.size[0])), Image.LANCZOS)
        _foto_cache[name] = im
    return _foto_cache[name]
_paper = {}
def sheet(w, h, seed):
    key = (w, h, seed)
    if key not in _paper: _paper[key] = C.paper(w, h, seed=seed)
    return _paper[key]
def doc_lines(d, x, y, w, n, a, gap=26, seed=3):
    rng = np.random.default_rng(seed)
    for i in range(n):
        lw = w * (0.55 + 0.45 * rng.random()) if i < n - 1 else w * 0.4
        d.rectangle([x * SS, (y + i * gap) * SS, (x + lw) * SS, (y + i * gap + 9) * SS], fill=(120, 112, 100, int(a * 255)))
def newspaper(t, k, head_lines, date_line, body_seed, quote=None, kq=0.0, sign=None, ks=0.0, head_k=1.0, w=1500, h=760):
    """стилизованная полоса: место и дата (шапку не копируем), заголовок, серые строки, одна выделенная цитата, подпись"""
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); kk = C.smoother(k)
    x0, y0 = (W - w) // 2, (H - h) // 2 - 30
    sh, pad = C.shadow_box((w * SS, h * SS), blur=26 * SS, a=int(170 * kk)); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 10 * SS)
    lay.alpha_composite(C.alpha(sheet(w * SS, h * SS, body_seed).convert("RGBA"), kk), (x0 * SS, y0 * SS))
    a = int(255 * kk)
    d.line([((x0 + 50) * SS, (y0 + 70) * SS), ((x0 + w - 50) * SS, (y0 + 70) * SS)], fill=(60, 56, 50, a), width=2 * SS)
    C.tracked(d, (x0 + 50) * SS, (y0 + 56) * SS, date_line, C.font("head_r", 26 * SS), (90, 84, 76, a), 0.22)
    fh = C.font("serif_b", 64 * SS)
    for i, ln in enumerate(head_lines):
        kh = C.clamp(head_k * len(head_lines) - i)
        C.tracked(d, (x0 + 50) * SS, (y0 + 160 + i * 74) * SS, ln, fh, C.INK + (int(255 * C.smoother(kh) * kk),), 0.0)
    ytxt = y0 + 160 + len(head_lines) * 74 + 20; colw = (w - 100 - 80) // 3
    for c in range(3): doc_lines(d, x0 + 50 + c * (colw + 40), ytxt, colw, max(1, (h - (ytxt - y0) - 60) // 26), kk * 0.8, seed=body_seed + c)
    if quote and kq > 0:
        fq = C.font("serif", 40 * SS); qx, qy = x0 + 50, ytxt + 60; lines = C.wrap(quote, "serif", 40, w - 100); qh = len(lines) * 52 + 30
        d.rectangle([(qx - 16) * SS, (qy - 46) * SS, (x0 + w - 50) * SS, (qy - 46 + qh) * SS], fill=(236, 229, 213, int(235 * kq)))
        for i, ln in enumerate(lines): C.tracked(d, qx * SS, (qy + i * 52) * SS, ln, fq, C.INK + (int(255 * C.smoother(kq)),), 0.0)
        tw = C.text_w(d, lines[-1], fq); yy = (qy + (len(lines) - 1) * 52 + 12) * SS
        d.line([(qx * SS, yy), (qx * SS + tw * C.out_cubic(C.clamp(kq * 1.5 - 0.5)), yy)], fill=C.RED + (255,), width=4 * SS)
    if sign and ks > 0:
        C.tracked(d, (x0 + w - 60) * SS, (y0 + h - 50) * SS, sign, C.font("serif_i", 46 * SS), C.INK + (int(255 * C.smoother(ks)),), 0.0, "rs")
    return C.done(lay)

# ── карточка-цитата с таймкодом записи (типографская, без фото)
def quote_card(t, k, text, tc, who="Дудаев, та же запись", x=SAFE_X + 60, y=330, maxw=1100, px=50):
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); kk = C.smoother(k)
    d.rectangle([x * SS, (y - 60) * SS, (x + 4) * SS, (y - 60 + int(90 * kk) + len(C.wrap(text, "serif_i", px, maxw)) * px * 1.25) * SS], fill=C.RED + (255,))
    layers = [C.done(lay), C.text_layer([tc + " · " + who.upper()], "head_l", 26, C.GREY, x + 28, y - 30, "ls", track=0.2, a=kk)]
    layers.append(typed(text, k * 1.6, x + 28, y + 30, maxw, px=px))
    return C.over(C.layer().resize((W, H)), *layers)

# ── подписи, метки, числа
def label(lines, k, x, y, px=40, kind="head_l", color=C.GREY, anchor="ls", track=0.22, lead=1.3):
    if k <= 0: return None
    return C.text_layer(lines, kind, px, color, x, y, anchor, track=track, lead=lead, a=k)
def strike_lines(items, t, x, y0, px=52, step=92):
    """строки с появлением и зачёркиванием: items = [(текст, t_show, t_strike|None)]"""
    lay = C.layer(); d = ImageDraw.Draw(lay); f = C.font("head_r", px * SS)
    for i, (txt, t0, strike) in enumerate(items):
        k = C.seg(t, t0, t0 + 0.45)
        if k <= 0: continue
        y = (y0 + i * step) * SS; dx = (1 - C.out_cubic(k)) * 40 * SS
        tw = C.tracked(d, x * SS + dx, y, txt, f, C.WHITE + (int(255 * C.smoother(k)),), 0.1)
        if strike:
            ks = C.seg(t, strike, strike + 0.5)
            if ks > 0: d.line([(x * SS, y - px * 0.35 * SS), (x * SS + tw * C.out_cubic(ks), y - px * 0.35 * SS)], fill=C.RED + (255,), width=4 * SS)
    return C.done(lay)

# ── лента записи (шкала 00:00 … 01:29:27) с метками
REC_LEN = 5366.9
def hms(sec):
    sec = int(round(sec)); return "%02d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)
def tape_bar(t, k, marks, y=520, x0=SAFE_X + 60, x1=W - SAFE_X - 60, title="ЗАПИСЬ · 1 Ч 29 МИН", active=None):
    """marks = [(сек записи, подпись, t_show)]; active — секунда, подсвеченная сейчас"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); kk = C.out_cubic(k)
    yy = y * SS; xa, xb = x0 * SS, x1 * SS
    d.line([(xa, yy), (xa + (xb - xa) * kk, yy)], fill=C.GREY2 + (255,), width=3 * SS)
    f = C.font("head_l", 24 * SS)
    C.tracked(d, xa, yy - 24 * SS, title, C.font("head_r", 28 * SS), C.GREY + (int(255 * kk),), 0.22)
    if kk > 0.98:
        C.tracked(d, xa, yy + 44 * SS, "00:00", f, C.GREY2 + (255,), 0.15); C.tracked(d, xb, yy + 44 * SS, "01:29:27", f, C.GREY2 + (255,), 0.15, "rs")
    for sec, lab, t0 in marks:
        km = C.seg(t, t0, t0 + 0.4)
        if km <= 0: continue
        x = xa + (xb - xa) * sec / REC_LEN; col = C.RED if (active is not None and abs(active - sec) < 1) else C.WHITE
        d.rectangle([x - 2 * SS, yy - 18 * SS * km, x + 2 * SS, yy + 18 * SS * km], fill=col + (255,))
        C.tracked(d, x, yy - 30 * SS, hms(sec), C.font("head_r", 26 * SS), col + (int(255 * km),), 0.12, "ms")
        if lab: C.tracked(d, x, yy + 48 * SS, lab, f, C.GREY + (int(255 * km),), 0.12, "ms")
    return C.done(lay)

# ── карта по координатам: точки с подписями, зоны, линии
def okno(lon, lat): return K.Okno(lon, lat)
_mb = {}
def map_base(ok, hot=None, lift=22):
    """подложка карты; суша поднята по яркости (в движке она почти сливается с морем)"""
    key = (ok.lon, ok.lat, hot, lift)
    if key not in _mb:
        im = K.base(ok, hot=hot or "")
        a = np.asarray(im, np.float32); mask = (a[:, :, 0] > 20).astype(np.float32)
        a += (lift * mask)[:, :, None]; a -= (8 * (1 - mask))[:, :, None]   # суша светлее, море темнее (его слово: «тёмно-серый экран — какашка»)
        _mb[key] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return _mb[key].copy()
def map_points(t, ok, items, px=30):
    """items = [(подпись, lon, lat, t_show, side)] side: r/l/t; точка белая с кольцом"""
    lay = C.layer(); d = ImageDraw.Draw(lay); f = C.font("head_r", px * SS)
    for lab, lon, lat, t0, side in items:
        k = C.seg(t, t0, t0 + 0.5)
        if k <= 0: continue
        x, y = ok.xy(lon, lat); x, y = x * SS, y * SS; a = int(255 * C.smoother(k))
        r = 5 * SS * (0.6 + 0.4 * C.out_back(k))
        d.ellipse([x - r, y - r, x + r, y + r], fill=C.WHITE + (a,))
        rr = r * (1.8 + 1.6 * (1 - C.out_cubic(k)))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=C.WHITE + (int(a * 0.4),), width=SS)
        if side == "r": C.tracked(d, x + 14 * SS, y + px * 0.36 * SS, lab.upper(), f, C.WHITE + (a,), 0.14)
        elif side == "l": C.tracked(d, x - 14 * SS, y + px * 0.36 * SS, lab.upper(), f, C.WHITE + (a,), 0.14, "rs")
        elif side == "b": C.tracked(d, x, y + px * 1.3 * SS, lab.upper(), f, C.WHITE + (a,), 0.14, "ms")
        else: C.tracked(d, x, y - 12 * SS, lab.upper(), f, C.WHITE + (a,), 0.14, "ms")
    return C.done(lay)
def country_ring(name):
    """самое большое кольцо страны из geojson"""
    best = None
    for ft in K.feats():
        if K.name_of(ft) == name:
            for r in K.rings(ft):
                if best is None or len(r) > len(best): best = r
    return [tuple(pt[:2]) for pt in (best or [])]
def ring_pulse(t, ok, lon, lat, k, t0, color=C.RED):
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); px, py = ok.xy(lon, lat); px, py = px * SS, py * SS
    for j in range(3):
        ph = ((t - t0) * 0.7 + j * 0.33) % 1.0; r = (10 + 70 * ph) * SS
        d.ellipse([px - r, py - r, px + r, py + r], outline=color + (int(200 * (1 - ph) * k),), width=2 * SS)
    return C.done(lay)
def mini_ladder(t, k, lit, x=W - SAFE_X - 300, y=H - SAFE_Y - 40, sw=72, sh=34):
    """лестница-указатель: 4 ступени, горят lit штук, текущая пульсирует"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k))
    for i in range(4):
        x0 = x + i * sw; y_top = y - (i + 1) * sh
        if i < 3:
            on = i < lit; pul = 0.25 * (0.5 + 0.5 * math.sin(t * 4)) if i == lit - 1 else 0
            fill = C.mix(C.BG2, (70, 70, 76), (1.0 if on else 0.0) + pul)
            d.rectangle([x0 * SS, y_top * SS, (x0 + sw) * SS, y * SS], fill=fill + (a,))
            d.line([(x0 * SS, y_top * SS), ((x0 + sw) * SS, y_top * SS)], fill=C.WHITE + (a if on else a // 3,), width=2 * SS)
        else:
            for xx in range(int(x0), int(x0 + sw), 10): d.line([(xx * SS, y_top * SS), ((xx + 5) * SS, y_top * SS)], fill=C.GREY2 + (a,), width=2 * SS)
    C.tracked(d, x * SS, (y + 30) * SS, "ПРОСЬБА · УГРОЗА · ТРЕБОВАНИЕ · ПРИКАЗ", C.font("head_l", 16 * SS), C.GREY2 + (a,), 0.2)
    return C.done(lay)

# ── рендер
_FRAME = None
def render_chunk(args):
    i0, i1, out = args
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(_FRAME(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return out
def run(frame_fn, sfx, music, music_start=0.0, music_vol=0.08, duck_vol=0.03, extra=0.0, quiet=()):
    """extra — хвост без голоса (титры, призыв): видео длиннее дорожки, голос дополняется тишиной"""
    global DUR
    TOTAL = DUR + extra
    global _FRAME; _FRAME = frame_fn
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--out", default="out")
    ap.add_argument("--frame", type=float, default=None); ap.add_argument("--png", default="probe.png")
    ap.add_argument("--frames", default=None, help="секунды через запятую: все пробы одним процессом в папку --out"); a = ap.parse_args()
    if a.frame is not None: frame_fn(a.frame).save(a.png); print("saved", a.png); return
    if a.frames:
        os.makedirs(a.out, exist_ok=True)
        for i, s_ in enumerate(a.frames.split(",")):
            png = os.path.join(a.out, "%02d_%s.png" % (i + 1, s_.strip())); frame_fn(float(s_)).save(png); print("saved", png, flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    n = int(round(TOTAL * FPS)); step = int(math.ceil(n / a.workers))
    jobs = [(i, min(n, i + step), os.path.join(a.out, "chunk_%02d.mp4" % (i // step))) for i in range(0, n, step)]
    import multiprocessing as mp
    with mp.get_context("fork").Pool(a.workers) as pool: outs = pool.map(render_chunk, jobs)   # Python 3.14: по умолчанию forkserver — рабочие не видят кадр
    lst = os.path.join(a.out, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(o) for o in outs))
    silent = os.path.join(a.out, "video.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    final = os.path.join(a.out, "F010_%s.mp4" % PIECE)
    duck = "+".join("between(t,%.2f,%.2f)" % (rel(o["start"]), rel(o["end"])) for o in O) or "0"
    # quiet — отрезки куска (с от начала), где музыка почти убрана (голод, слова из Ялты): его задание 24.12, п. 8.2
    qt = "+".join("between(t,%.2f,%.2f)" % (q0, q1) for q0, q1 in quiet) or "0"
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_%s.mp3" % PIECE), "-stream_loop", "-1", "-i", music if os.path.isabs(music) else os.path.join(ZVUK, music)]   # треки 125–162 с короче кусков — музыка зациклена (проверка целого 25.12: тишина после конца трека)
    parts = ["[2:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,afade=t=out:st=%.2f:d=1.2,volume='if(%s,%.3f,if(%s,%.3f,%.3f))':eval=frame[m]" % (music_start, music_start + TOTAL, TOTAL - 1.2, duck, duck_vol, qt, music_vol * 0.25, music_vol),
             "[1:a]apad=whole_dur=%.3f[v]" % TOTAL]
    mix = ["[v]", "[m]"]; idx = 3
    for o in O:
        inputs += ["-ss", "%.3f" % o.get("src_start", 0.0), "-t", "%.3f" % o["clip_dur"], "-i", C.apath(o["file"])]; ms = int(rel(o["clip_start"]) * 1000)
        # громкость подлинной записи выровнена с диктором (gain_db считает voice_build.py); шум не чистим (его задание 24.12, п. 5.7)
        parts.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=in:st=0:d=0.05,afade=t=out:st=%.2f:d=0.12,volume=%.1fdB,adelay=%d|%d[d%d]" % (idx, o["clip_dur"] - 0.12, o.get("gain_db", 0.0), ms, ms, o["clip"]))
        mix.append("[d%d]" % o["clip"]); idx += 1
    for j, (name, at, vol) in enumerate(sfx):
        inputs += ["-i", name if os.path.isabs(name) else os.path.join(ZVUK, name)]; ms = int(max(0, at) * 1000)
        parts.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (idx, vol, ms, ms, j)); mix.append("[s%d]" % j); idx += 1
    fc = ";".join(parts) + ";" + "".join(mix) + "amix=inputs=%d:duration=first:normalize=0[a]" % len(mix)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/2.4,scale=384:-1,tile=8x%d" % max(1, math.ceil(TOTAL / 2.4 / 8)), "-frames:v", "1", "-update", "1", os.path.join(a.out, "F010_%s_sheet.jpg" % PIECE)], check=True)
    print("done", final)

# ── большая лестница (держит весь фильм): ступени, подписи, документы на пройденных ступенях
STEPS = ["ПРОСЬБА", "УГРОЗА", "ТРЕБОВАНИЕ", "ПРИКАЗ"]
def ladder(t, k, docs=(), lit=0, bx=180, base_y=900, sw=300, sh=150, new_doc=None, t_new=0.0):
    """docs: [(ступень 0..2, подпись даты)] уже лежат; new_doc: (ступень, подпись) — прилетает в t_new; lit — сколько ступеней подписано"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); kk = C.smoother(k); fs = C.font("head_r", 44 * SS)
    for i in range(4):
        x0 = bx + i * sw; y_top = base_y - (i + 1) * sh; a = int(255 * kk)
        if i < 3:
            on = i < lit
            d.rectangle([x0 * SS, y_top * SS, (x0 + sw) * SS, base_y * SS], fill=(C.mix(C.BG2, (54, 54, 60), 1.0 if on else 0.0)) + (a,))
            d.line([(x0 * SS, y_top * SS), ((x0 + sw) * SS, y_top * SS)], fill=C.WHITE + (a,), width=3 * SS)
            C.tracked(d, (x0 + sw / 2) * SS, (y_top + 70) * SS, STEPS[i], fs, (C.WHITE if on else C.GREY2) + (a,), 0.18, "ms")
        else:
            dash = 18 * SS
            def dline(p0, p1):
                L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); nseg = int(L // (dash * 2))
                for s_ in range(nseg + 1):
                    f0 = s_ * 2 * dash / L; f1 = min(1.0, (s_ * 2 + 1) * dash / L)
                    d.line([(p0[0] + (p1[0] - p0[0]) * f0, p0[1] + (p1[1] - p0[1]) * f0), (p0[0] + (p1[0] - p0[0]) * f1, p0[1] + (p1[1] - p0[1]) * f1)], fill=C.GREY2 + (a,), width=3 * SS)
            dline((x0 * SS, y_top * SS), ((x0 + sw) * SS, y_top * SS)); dline(((x0 + sw) * SS, y_top * SS), ((x0 + sw) * SS, base_y * SS)); dline((x0 * SS, y_top * SS), (x0 * SS, (base_y - 3 * sh) * SS))
            C.tracked(d, (x0 + sw / 2) * SS, (y_top + 70) * SS, STEPS[3], fs, C.GREY2 + (a,), 0.18, "ms")
            C.tracked(d, (x0 + sw / 2) * SS, (y_top - 40) * SS, "?", C.font("head", 90 * SS), C.RED + (a,), 0.0, "ms")
    def paper_icon(step, lab, kd, lift=0.0):
        x0 = bx + step * sw; y_top = base_y - (step + 1) * sh; dw, dh = 110, 140
        dx0 = x0 + sw / 2 - dw / 2; dy0 = y_top - dh - 18 - lift
        sh_, pad = C.shadow_box((dw * SS, dh * SS), blur=10 * SS, a=int(120 * kd)); comp(lay, sh_, dx0 * SS - pad, dy0 * SS - pad + 4 * SS)
        d.rectangle([dx0 * SS, dy0 * SS, (dx0 + dw) * SS, (dy0 + dh) * SS], fill=C.PAPER + (int(240 * kd),))
        for j in range(7): d.rectangle([(dx0 + 16) * SS, (dy0 + 22 + j * 16) * SS, (dx0 + dw - 16 - (16 if j == 6 else 0)) * SS, (dy0 + 22 + j * 16 + 5) * SS], fill=(120, 112, 100, int(240 * kd)))
        C.tracked(d, (dx0 + dw / 2) * SS, (dy0 - 14) * SS, lab, C.font("head_l", 22 * SS), C.GREY + (int(255 * kd),), 0.16, "ms")
    for step, lab in docs: paper_icon(step, lab, kk)
    if new_doc is not None:
        kd = C.seg(t, t_new, t_new + 0.6)
        if kd > 0: paper_icon(new_doc[0], new_doc[1], C.out_cubic(kd), lift=(1 - C.out_cubic(kd)) * 120)
    return C.done(lay)

def act_card(t, k, num, word, date):
    """титр ступени: большой номер контуром, слово, дата (на тёмном)"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k))
    fn = C.font("head", 300 * SS); tw = C.text_w(d, num, fn)
    d.text((W / 2 * SS - tw / 2, (H / 2 + 20) * SS), num, font=fn, fill=(0, 0, 0, 0), stroke_width=3 * SS, stroke_fill=C.GREY + (a,), anchor="ls")
    C.tracked(d, W / 2 * SS, (H / 2 + 110) * SS, word.upper(), C.font("head_l", 54 * SS), C.WHITE + (a,), 0.32, "ms")
    d.rectangle([(W / 2 - 40) * SS, (H / 2 + 150) * SS, (W / 2 + 40) * SS, (H / 2 + 153) * SS], fill=C.RED + (a,))
    C.tracked(d, W / 2 * SS, (H / 2 + 210) * SS, date.upper(), C.font("head_l", 34 * SS), C.GREY + (a,), 0.3, "ms")
    return C.done(lay)

def name_card(t, k, name, role, x=SAFE_X + 60, y=300, px=64):
    """имя и должность вместо фото (свободного снимка нет) — честно, без портрета"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k)); dx = (1 - C.out_cubic(k)) * 30
    d.rectangle([(x - 28) * SS, (y - px) * SS, (x - 24) * SS, (y + 44) * SS], fill=C.RED + (a,))
    C.tracked(d, (x + dx) * SS, y * SS, name.upper(), C.font("head", px * SS), C.WHITE + (a,), 0.08)
    C.tracked(d, (x + dx) * SS, (y + 40) * SS, role, C.font("head_l", 28 * SS), C.GREY + (a,), 0.16)
    return C.done(lay)

MONTHS = ["ЯНВАРЬ", "ФЕВРАЛЬ", "МАРТ", "АПРЕЛЬ", "МАЙ", "ИЮНЬ", "ИЮЛЬ", "АВГУСТ", "СЕНТЯБРЬ", "ОКТЯБРЬ", "НОЯБРЬ", "ДЕКАБРЬ"]
def calendar(t, k, year, month, day, t_day, x=SAFE_X + 60, y=220, cell=92):
    """лист календаря: сетка месяца, день подсвечивается в t_day"""
    if k <= 0: return None
    import calendar as _cal
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k))
    C.tracked(d, x * SS, y * SS, "%s %d" % (MONTHS[month - 1], year), C.font("head", 54 * SS), C.WHITE + (a,), 0.1)
    for i, wd in enumerate(["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]):
        C.tracked(d, (x + i * cell + cell / 2) * SS, (y + 60) * SS, wd, C.font("head_l", 22 * SS), C.GREY2 + (a,), 0.2, "ms")
    f = C.font("head_r", 36 * SS); kd = C.seg(t, t_day, t_day + 0.5)
    for r, week in enumerate(_cal.Calendar(0).monthdayscalendar(year, month)):
        for c, dd in enumerate(week):
            if dd == 0: continue
            cx, cy = x + c * cell + cell / 2, y + 100 + r * cell + cell / 2
            if dd == day and kd > 0:
                rr = cell * 0.42 * C.out_back(kd)
                d.ellipse([(cx - rr) * SS, (cy - rr) * SS, (cx + rr) * SS, (cy + rr) * SS], outline=C.RED + (int(255 * kd),), width=4 * SS)
            C.tracked(d, cx * SS, (cy + 12) * SS, str(dd), f, (C.WHITE if dd == day and kd > 0 else C.GREY) + (a,), 0.0, "ms")
    return C.done(lay)

def seat_grid(t, k, total, lit_idx, x=SAFE_X + 60, y=360, cols=14, cell=40, color=C.WHITE, miss=(), t_miss=0.0):
    """схема зала: total кресел точками, lit_idx — какие горят (фракция), miss — какие обводятся красным в t_miss («не хватило»)"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k)); km = C.seg(t, t_miss, t_miss + 0.5)
    for i in range(total):
        cx, cy = x + (i % cols) * cell + cell / 2, y + (i // cols) * cell + cell / 2; r = cell * 0.22 * SS
        on = i in lit_idx
        d.ellipse([cx * SS - r, cy * SS - r, cx * SS + r, cy * SS + r], fill=(color if on else C.GREY3) + (a,))
        if i in miss and km > 0:
            rr = cell * 0.42 * SS * C.out_back(km)
            d.ellipse([cx * SS - rr, cy * SS - rr, cx * SS + rr, cy * SS + rr], outline=C.RED + (int(255 * km),), width=3 * SS)
    return C.done(lay)
