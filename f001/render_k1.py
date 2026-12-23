#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F001 · К1 — первая минута (0:00–1:37,2), версия 2. Сцены рисуются заново на примитивах
движка (core.py, karta.py). Звук уже собран: voice/voice_K1.mp3 (границы реплик — по тишине).

Что добавлено во второй версии (по замечаниям 22.12):
  · диаграмма голоса под оригинальной речью героя (полосы живут от его звука);
  · музыка далёким фоном (zvuk/eyes.mp3, −22 дБ, под героем −30 дБ);
  · «телевизор в комнате» (приём N93): на переводе кадр отъезжает в экран в тёмной комнате;
  · карта в углу с кольцом-пульсом на Крыме (приём O21) — когда звучит слово «Крым»;
  · звук на движениях (whoosh/swoosh/click/thud/tick, тихо);
  · медленный наезд на герое, чтобы план не стоял.

Запуск (облако):  python3 render_k1.py --workers 4 --out out
Проба кадра:      python3 render_k1.py --frame 12.0 --png probe.png
"""
import argparse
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

DUR = 97.205

# ── тайминг К1 (секунды внутри куска; из voice/timing_K1.json и фразовых SRT озвучки)
T = dict(
    orig1=1.0, olga1=4.34, pause1=8.23,
    nar1=10.23, nar1_micro=14.3, nar1_86=16.57, nar1_warn=19.79,
    orig2=22.805, en_crimea=28.2, olga2=33.365, ru_crimea=37.6, pause2=41.71,
    nar2=43.21, nar2_polyak=50.4, nar2_sovet=52.0, nar2_friend=57.24, nar2_ne=59.8,
    nar3=62.145, nar3_8=64.2, nar3_predel=67.4,
    orig3=71.25, olga3=78.55,
    title=87.785, t_priznaet=89.5, t_podpis=91.5, t_zhivut=93.0, t_zapomni=95.5,
)

EN1 = "What I'm now going to say is going to outrage my Ukrainian friends."
RU1 = "То, что я сейчас скажу, возмутит моих украинских друзей."
EN2 = "I don't see that we have any real obligation to pursue the recovery of Crimea, at least until circumstances change in general."
RU2 = "Я не вижу, чтобы у нас было какое-то реальное обязательство добиваться возвращения Крыма. По крайней мере, пока не изменятся обстоятельства в целом."
EN3 = "I think the most going to be expected is some in effect de facto, but not explicit, arrangement…"
RU3 = "Думаю, то, чего, скорее всего, следует ожидать, — это в каком-то смысле договорённость де-факто, но не оформленная открыто…"

SAFE_X, SAFE_Y = 96, 54

# ── звук куска → спектр для «диаграммы голоса» (считается один раз на процесс)
_AUDIO = None
_SR = 22050


def audio():
    global _AUDIO
    if _AUDIO is None:
        raw = subprocess.run([C.ffmpeg(), "-nostdin", "-loglevel", "error", "-i", os.path.join(HERE, "voice", "voice_K1.mp3"),
                              "-f", "s16le", "-ac", "1", "-ar", str(_SR), "-"], capture_output=True).stdout
        _AUDIO = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    return _AUDIO


def spectrum(t, nb=42):
    """nb полос, 0…1: громкость голоса по частотам в окне 70 мс вокруг t"""
    a = audio()
    n = 1536
    c = int(t * _SR)
    seg_ = a[max(0, c - n // 2): c + n // 2]
    if len(seg_) < n:
        seg_ = np.pad(seg_, (0, n - len(seg_)))
    win = np.hanning(n)
    mag = np.abs(np.fft.rfft(seg_ * win))
    freqs = np.fft.rfftfreq(n, 1.0 / _SR)
    edges = np.geomspace(90, 6000, nb + 1)
    out = np.zeros(nb, np.float32)
    for i in range(nb):
        m = (freqs >= edges[i]) & (freqs < edges[i + 1])
        if m.any():
            out[i] = mag[m].mean()
    out = np.log1p(out * 40.0) / np.log1p(40.0 * 8.0)
    return np.clip(out, 0, 1)


def wave_layer(t, k, y_base, x0=SAFE_X + 40, x1=W - SAFE_X - 40, hmax=96):
    """диаграмма голоса: полосы от базовой линии вверх, белые, живут только пока звучит оригинал"""
    if k <= 0:
        return None
    sp = spectrum(t)
    im = C.layer()
    d = ImageDraw.Draw(im)
    a = int(200 * C.smoother(k))
    nb = len(sp)
    gap = 6
    bw = ((x1 - x0) - gap * (nb - 1)) / nb
    d.rectangle([x0 * SS, (y_base) * SS, x1 * SS, (y_base + 1) * SS], fill=(200, 200, 204, int(a * 0.5)))
    for i, v in enumerate(sp):
        h = max(2, v * hmax)
        xa = x0 + i * (bw + gap)
        d.rectangle([xa * SS, (y_base - h) * SS, (xa + bw) * SS, y_base * SS], fill=C.WHITE + (a,))
    return C.done(im)


# ── архивное видео (куски лежат в archiv/, время — внутри куска)
_vids = {}


def vid(name, src_start, zoom=1.0, cy=0.5, cx=0.5):
    key = (name, src_start, zoom, cy, cx)
    if key not in _vids:
        _vids[key] = C.Vid(name, src_start=src_start, zoom=zoom, cx=cx, cy=cy)
    return _vids[key]


# средний план с трибуны: плашка CSIS внизу срезается кропом (zoom 1.38, cy 0.02)
def podium(name, src_start, t_local):
    return vid(name, src_start, zoom=1.38, cy=0.02).at(t_local)


# ── перспектива: вклеить картинку в четырёхугольник
def _coeffs(dst, src):
    A = []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    b = np.array(src, float).reshape(8)
    return np.linalg.solve(np.array(A, float), b)


def paste_quad(base, im, quad):
    """base RGBA (W×H) ← im RGBA, растянутая в quad (4 точки по часовой от левого верха)"""
    w, h = im.size
    co = _coeffs(quad, [(0, 0), (w, 0), (w, h), (0, h)])
    warped = im.transform(base.size, Image.PERSPECTIVE, tuple(co), Image.BICUBIC)
    base.alpha_composite(warped)


_room = None


def room():
    """тёмная комната: стена с мягким пятном света, пол чуть светлее"""
    global _room
    if _room is None:
        a = np.zeros((H, W, 3), np.float32)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
        wall = 13 + 11 * np.exp(-((yy - 0.42) / 0.33) ** 2) * np.exp(-((xx - 0.42) / 0.5) ** 2)
        a[:, :, :] = wall[:, :, None]
        a[int(H * 0.74):, :, :] += 7
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
        im = Image.blend(im, C.paper(W, H, seed=41, tone=(26, 25, 28)), 0.3)
        _room = C.vignette(im, 0.5)
    return _room.copy()


def tv_room(frame, k, cx=W * 0.42, cy=H * 0.46, w_px=1150, yaw=24.0):
    """приём N93 «телевизор в комнате»: кадр героя отъезжает (k 0→1) в экран телевизора,
    стоящего наискосок в тёмной комнате; свечение на стене, отражение на полу, рамка"""
    e = C.smoother(C.clamp(k))
    if e <= 0:
        return frame.convert("RGB")
    h_px = w_px * 9 / 16
    f = math.cos(math.radians(yaw * e))
    near, far = 1.0 + (1 - f) * 0.42, 1.0 - (1 - f) * 0.42
    # цель: экран; старт: весь кадр. Углы интерполируются
    xl, xr = cx - w_px / 2 * f, cx + w_px / 2 * f
    hl, hr = h_px * near, h_px * far
    tgt = [(xl, cy - hl / 2), (xr, cy - hr / 2), (xr, cy + hr / 2), (xl, cy + hl / 2)]
    full = [(0, 0), (W, 0), (W, H), (0, H)]
    pts = [(C.lerp(a[0], b[0], e), C.lerp(a[1], b[1], e)) for a, b in zip(full, tgt)]
    img = room().convert("RGBA")
    # свечение экрана на стене
    glow, pad = C.shadow_box((int(xr - xl), int(h_px)), blur=70, a=int(120 * e))
    g = glow.split()[3]
    glow = Image.merge("RGBA", (Image.new("L", g.size, 190), Image.new("L", g.size, 192), Image.new("L", g.size, 200), g))
    img.alpha_composite(glow, (int(xl - pad), int(cy - h_px / 2 - pad)))
    # отражение на полу
    refl = frame.transpose(Image.FLIP_TOP_BOTTOM).convert("RGBA")
    refl.putalpha(int(70 * e))
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    hL, hR = y3 - y0, y2 - y1
    rp = [(x3, y3 + 10), (x2, y2 + 10), (x2, y2 + hR * 0.7), (x3, y3 + hL * 0.7)]
    paste_quad(img, refl, rp)
    # рамка
    bez = Image.new("RGBA", (frame.size[0] + 40, frame.size[1] + 40), (22, 22, 25, int(255 * e)))
    m = 22 * e
    bp = [(x + (-m if i in (0, 3) else m), y + (-m if i in (0, 1) else m)) for i, (x, y) in enumerate(pts)]
    paste_quad(img, bez, bp)
    # экран
    scr = frame.convert("RGBA")
    scr = Image.blend(scr, Image.new("RGBA", scr.size, (0, 0, 0, 255)), 0.08 * e)
    paste_quad(img, scr, pts)
    # блик по экрану
    gl = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl)
    dg.polygon([(0, 0), (frame.size[0] * 0.55, 0), (frame.size[0] * 0.25, frame.size[1]), (0, frame.size[1])], fill=(255, 255, 255, int(14 * e)))
    paste_quad(img, gl, pts)
    return img.convert("RGB")


# ── карта в углу с кольцом-пульсом (приём O21)
PW, PH = 560, 315
_panel_base = None


def panel_okno():
    return K.Okno(lon=(31.2, 38.2), lat=(43.9, 46.68), w=PW, h=PH)


def panel_base():
    global _panel_base
    if _panel_base is None:
        okno = panel_okno()
        base = K.base(okno=okno, hot="Ukraine", size=(PW, PH))
        zone = K.zone_layer(K.CRIMEA, 1.0, okno=okno, color=C.RED, fill_a=70, outline=True, hatch=True).crop((0, 0, PW, PH))
        im = C.over(base, zone).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, PW - 1, PH - 1], outline=(66, 67, 72), width=2)
        _panel_base = im
    return _panel_base


def map_panel(t, k, x, y, label="КРЫМ", point=(34.1, 45.0), t0=0.0):
    """окно карты в углу: Крым подсвечен, точка с кольцом-пульсом, подпись; k — появление"""
    if k <= 0:
        return None
    e = C.smoother(k)
    dx = (1 - C.out_cubic(k)) * 90
    im = C.layer()
    pb = panel_base().convert("RGBA")
    pb.putalpha(int(255 * e))
    pb_ss = pb.resize((PW * SS, PH * SS), Image.LANCZOS)
    im.alpha_composite(pb_ss, (int((x + dx) * SS), int(y * SS)))
    d = ImageDraw.Draw(im)
    px, py = panel_okno().xy(*point)
    px, py = (x + dx + px) * SS, (y + py) * SS
    kk = t - t0
    for j in range(3):
        ph = (kk * 0.7 + j * 0.33) % 1.0
        r = (8 + 48 * ph) * SS
        a = int(210 * (1 - ph) * e)
        d.ellipse([px - r, py - r, px + r, py + r], outline=C.RED + (a,), width=2 * SS)
    r0 = 7 * SS
    d.ellipse([px - r0, py - r0, px + r0, py + r0], fill=C.RED + (int(255 * e),))
    d.ellipse([px - 3 * SS, py - 3 * SS, px + 3 * SS, py + 3 * SS], fill=C.WHITE + (int(255 * e),))
    f = C.font("head", 26 * SS)
    tw = C.text_w(d, label, f, 0.1)
    lx, ly = px + 20 * SS, py - 22 * SS
    d.rectangle([lx, ly - 20 * SS, lx + tw + 24 * SS, ly + 14 * SS], fill=(6, 10, 18, int(220 * e)))
    d.rectangle([lx, ly - 20 * SS, lx + 4 * SS, ly + 14 * SS], fill=C.RED + (int(255 * e),))
    C.tracked(d, lx + 14 * SS, ly + 6 * SS, label, f, C.WHITE + (int(255 * e),), 0.1)
    return C.done(im)


# ── текстовые слои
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
    band.last_y0 = y0
    d.rectangle([SAFE_X * SS, y0 * SS, (W - SAFE_X) * SS, (H - SAFE_Y) * SS], fill=(14, 14, 17, a_band))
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


def hero(name, src_start, t0_scene, t1_scene, t, push=0.06):
    """герой у трибуны с медленным наездом, чтобы план не стоял"""
    tl = t - t0_scene
    img = podium(name, src_start, tl)
    p = C.clamp((t - t0_scene) / max(1.0, t1_scene - t0_scene))
    img = C.kb(img, p, zoom=push, cx=0.5, cy=0.42)
    return C.vignette(img, 0.25)


def s_orig1(t):
    """цитата 1: герой крупно; на переводе кадр отъезжает в телевизор в тёмной комнате (N93)"""
    img = hero("csis_outrage.mp4", 1.22, T["orig1"], T["olga1"], t, push=0.05)
    k_tv = C.seg(t, T["olga1"], T["olga1"] + 0.8)
    if k_tv > 0:
        img = tv_room(img, k_tv)
    k_en = C.seg(t, T["orig1"] + 0.15, T["orig1"] + 0.6)
    k_ru = C.seg(t, T["olga1"], T["olga1"] + 0.45)
    layers = [band(EN1, RU1 if t >= T["olga1"] - 0.01 else None, k_en, k_ru)]
    k_w = C.seg(t, T["orig1"], T["orig1"] + 0.4) * (1 - C.seg(t, T["olga1"] - 0.25, T["olga1"] + 0.15))
    layers.append(wave_layer(t, k_w, band.last_y0 - 18))
    layers.append(C.caption("Вашингтон", "14 ноября 2014", "CSIS", C.seg(t, T["orig1"] + 0.5, T["orig1"] + 1.3), y=SAFE_Y + 80))
    out = C.over(img, *layers).convert("RGB")
    if t >= T["pause1"]:
        out = dim(out, C.seg(t, T["pause1"], T["pause1"] + 0.8))
    return out


def s_orig2(t):
    """цитата 2: герой с наездом; на слове «Crimea» / «Крыма» — карта в углу с кольцом (O21)"""
    img = hero("csis_obligation.mp4", 1.22, T["orig2"], T["pause2"], t, push=0.07)
    k_en = C.seg(t, T["orig2"] + 0.15, T["orig2"] + 0.6)
    k_ru = C.seg(t, T["olga2"], T["olga2"] + 0.45)
    layers = [band(EN2, RU2 if t >= T["olga2"] - 0.01 else None, k_en, k_ru, hl_en=("crimea",), hl_ru=("крыма",))]
    k_w = C.seg(t, T["orig2"], T["orig2"] + 0.4) * (1 - C.seg(t, T["olga2"] - 0.25, T["olga2"] + 0.15))
    layers.append(wave_layer(t, k_w, band.last_y0 - 18))
    km = C.seg(t, T["en_crimea"], T["en_crimea"] + 0.6)
    layers.append(map_panel(t, km, W - SAFE_X - PW, SAFE_Y + 60, t0=T["en_crimea"]))
    out = C.over(img, *layers).convert("RGB")
    if t >= T["pause2"]:
        out = dim(out, C.seg(t, T["pause2"], T["pause2"] + 0.8))
    return out


def s_orig3(t):
    """цитата 3: «de facto» — чистый кадр, слово подчёркнуто и в английской, и в русской строке"""
    img = hero("csis_defacto.mp4", 1.28, T["orig3"], T["title"], t, push=0.06)
    k_en = C.seg(t, T["orig3"] + 0.15, T["orig3"] + 0.6)
    k_ru = C.seg(t, T["olga3"], T["olga3"] + 0.45)
    layers = [band(EN3, RU3 if t >= T["olga3"] - 0.01 else None, k_en, k_ru, hl_en=("de", "facto"), hl_ru=("де-факто",))]
    k_w = C.seg(t, T["orig3"], T["orig3"] + 0.4) * (1 - C.seg(t, T["olga3"] - 0.25, T["olga3"] + 0.15))
    layers.append(wave_layer(t, k_w, band.last_y0 - 18))
    return C.over(img, *layers).convert("RGB")


def s_nar1(t):
    """диктор: Вашингтон, дата, у микрофона — три плана ≤5 с"""
    a, b = T["nar1"] + 4.3, T["nar1"] + 8.1
    if t < a:
        v = vid("csis_hall.mp4", 0.0).at(t - T["nar1"])
        img = C.kb(v, (t - T["nar1"]) / 4.7, zoom=0.07, cx=0.5, cy=0.45)
        cap = C.caption("Вашингтон", "14 ноября 2014", "CSIS", C.seg(t, T["nar1"] + 0.2, T["nar1"] + 0.9))
        img = C.over(C.vignette(img, 0.3), cap).convert("RGB")
        return C.fade(img, C.seg(t, T["nar1"], T["nar1"] + 0.4))
    if t < b:
        v = vid("csis_wide_podium.mp4", 2.0, zoom=1.36, cy=0.0, cx=0.9).at(t - a)
        img = C.vignette(v, 0.3)
        pl = plate("Збигнев Бжезинский", "86 лет · советник президента Картера в 1977–1981", C.seg(t, T["nar1_86"], T["nar1_86"] + 0.5))
        return C.over(img, pl).convert("RGB")
    v = podium("csis_broll_b.mp4", 1.0, t - b)
    img = C.kb(v, (t - b) / max(1.0, T["orig2"] - b), zoom=0.05, cx=0.5, cy=0.45)
    return C.vignette(img, 0.25).convert("RGB")


PHOTOS = [
    # (файл, год, место, источник, cx, cy)
    ("brzezinski_ovaloffice_1977.jpg", "1977", "Белый дом, Овальный кабинет", "NARA", 0.5, 0.4),
    ("brzezinski_carter_vance_1977_nara175908.jpg", "1977", "с Картером и Вэнсом", "NARA", 0.5, 0.45),
    ("brzezinski_harold_brown_nara175981.jpg", "1977", "с министром обороны Брауном", "NARA", 0.5, 0.4),
    ("brzezinski_situationroom_2010.jpg", "2010", "Белый дом, Ситуационная комната", "Белый дом", 0.5, 0.5),
]
PHOTO_T = [T["nar2"], T["nar2_polyak"], T["nar2_sovet"] + 1.2, T["nar2_friend"], T["nar3"]]


def s_nar2(t):
    """диктор: кто он — четыре фото по годам, каждое ≤5 с, медленный наезд, год крупно;
    на «возвращать Крым Запад не обязан» — карта в углу снизу справа"""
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
    km = C.seg(t, T["nar2_ne"], T["nar2_ne"] + 0.6)
    mp = map_panel(t, km, W - SAFE_X - PW, H - SAFE_Y - PH - 30, t0=T["nar2_ne"])
    return C.over(img, cap, yt, mp).convert("RGB")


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
    """карта во весь кадр (угловое окно «раскрывается»): Крым под контролем России, ноябрь 2014"""
    img = crimea_base().copy()
    k = C.seg(t, T["nar3"], T["nar3"] + 0.7)
    # из окна в углу — в полный кадр: лёгкий наезд от 1.08 к 1.0
    z = 1.08 - 0.08 * C.out_cubic(k)
    img = C.kb(img, 1.0, zoom=z - 1.0, cx=0.78, cy=0.72) if z > 1.001 else img
    img = C.fade(img, k)
    tag = K.date_tag("НОЯБРЬ 2014", C.seg(t, T["nar3"] + 0.3, T["nar3"] + 1.0), sub="Крым под контролем России с марта 2014")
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
    # кольцо-пульс на Крыму остаётся и на большой карте (та же точка, что в окне)
    ring = None
    kr = C.seg(t, T["nar3"], T["nar3"] + 0.5) * (1 - C.seg(t, T["nar3_8"] - 0.3, T["nar3_8"] + 0.4))
    if kr > 0:
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        okno = K.Okno(lon=(30.5, 38.5), lat=(43.6, 47.2))
        px, py = okno.xy(34.1, 45.0)
        px, py = px * SS, py * SS
        for j in range(3):
            ph = ((t - T["nar3"]) * 0.7 + j * 0.33) % 1.0
            r = (10 + 70 * ph) * SS
            d.ellipse([px - r, py - r, px + r, py + r], outline=C.RED + (int(200 * (1 - ph) * kr),), width=2 * SS)
        ring = C.done(lay)
    return C.over(img, ring, tag, num, predel).convert("RGB")


def s_title(t):
    """титр: слово de facto, затем три строки диктора по репликам, «Запомните это слово»"""
    img = Image.new("RGB", (W, H), C.BG)
    img = C.vignette(img, 0.35)
    k = C.seg(t, T["title"], T["title"] + 0.7)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    sc = 0.7 + 0.3 * C.out_cubic(k)
    pulse = 0.0
    if t >= T["t_zapomni"]:
        pulse = 0.03 * math.sin((t - T["t_zapomni"]) * 3.0) * (1 - C.seg(t, T["t_zapomni"], T["t_zapomni"] + 2.5))
    f = C.font("head", int(260 * (sc + pulse) * SS))
    a = int(255 * C.smoother(k))
    C.tracked(d, W / 2 * SS, (H / 2 + 60) * SS, "de facto", f, C.WHITE + (a,), 0.02, "ms")
    ku = C.seg(t, T["t_zapomni"], T["t_zapomni"] + 0.7)
    if ku > 0:
        half = 330 * SS * C.out_cubic(ku)
        d.rectangle([W / 2 * SS - half, (H / 2 + 92) * SS, W / 2 * SS + half, (H / 2 + 96) * SS], fill=C.RED + (255,))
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
    elif t < T["nar1"]:
        img = s_orig1(t)
        img = C.fade(img, C.seg(t, T["orig1"], T["orig1"] + 0.6))
    elif t < T["orig2"]:
        img = s_nar1(t)
    elif t < T["nar2"]:
        img = s_orig2(t)
    elif t < T["nar3"]:
        img = s_nar2(t)
    elif t < T["orig3"]:
        img = s_nar3(t)
    elif t < T["title"]:
        img = s_orig3(t)
    else:
        img = s_title(t)
    return C.grain(img.convert("RGB"), t, 0.02)


# ── звук на движениях: (файл, секунда, громкость)
SFX = [
    ("whoosh.mp3", T["olga1"], 0.35),            # кадр отъезжает в телевизор
    ("swoosh.mp3", T["en_crimea"], 0.3),         # окно карты въезжает
    ("click.mp3", T["nar2"], 0.25),              # смены фотографий
    ("click.mp3", T["nar2_polyak"], 0.25),
    ("click.mp3", T["nar2_sovet"] + 1.2, 0.25),
    ("click.mp3", T["nar2_friend"], 0.25),
    ("swoosh.mp3", T["nar2_ne"], 0.3),           # окно карты снизу
    ("whoosh.mp3", T["nar3"], 0.3),              # карта раскрывается
    ("thud.mp3", T["nar3_8"], 0.35),             # «8 МЕСЯЦЕВ»
    ("thud.mp3", T["title"], 0.3),               # «de facto»
    ("tick.mp3", T["t_zapomni"], 0.35),          # черта под словом
]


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


def mix(silent, final):
    """Сведение звука куска: голос voice_K1.mp3 + музыка + sfx поверх немого видео (remux.py зовёт отдельно)."""
    # музыка −22 дБ (≈8%), под оригинальным голосом героя −30 дБ; вход 1,5 с, конец без спада (кусок стыкуется с К2)
    duck = "if(between(t,%.2f,%.2f)+between(t,%.2f,%.2f)+between(t,%.2f,%.2f),0.032,0.08)" % (
        T["orig1"], T["olga1"], T["orig2"], T["olga2"], T["orig3"], T["olga3"])
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_K1.mp3"), "-i", os.path.join(HERE, "zvuk", "eyes.mp3")]
    parts = ["[2:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,volume='%s':eval=frame[m]" % (DUR, duck)]
    mix = ["[1:a]", "[m]"]
    for j, (name, at, vol) in enumerate(SFX):
        inputs += ["-i", os.path.join(HERE, "zvuk", name)]
        ms = int(at * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (3 + j, vol, ms, ms, j))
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
    final = os.path.join(a.out, "F001_K1.mp4")
    mix(silent, final)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/2.4,scale=384:-1,tile=8x5",
                    "-frames:v", "1", "-update", "1", os.path.join(a.out, "F001_K1_sheet.jpg")], check=True)
    print("done", final)


if __name__ == "__main__":
    main()
