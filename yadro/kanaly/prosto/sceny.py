# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» (prosto) — вид кадра для ВВП-2: база + все наложения. Контейнеры для
низкого разрешения — в konteyner.py (своя геометрия/подложка, см. докстринг там). Палитра: глубокий
синий фон версии 1 остаётся узнаваем ТОЛЬКО в подложке контейнеров и плашках; хроника без тонирования
(п.1.2.10 брифа ВВП-2). Иконки/счётчики/стрелки/график/весы/чек — перенос из vvp/scenes.py под API
ядра (render_base/OVERLAY); силуэты людей (vvp.engine.human) НЕ переносятся (п.1.2.2)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from yadro import risunok as C
from yadro.proekt import P
from yadro.media import W, H, FPS, resolve_asset, vid, cover_fit, _parse_motion, _crop_src, motion_img, razmer
import konteyner as KO
import texts as T

SS = C.SS
SAFE_X, SAFE_Y = 96, 54
MIN_PX = 44
CAPTION_MIN_PX = 32
TEMNO_MOZHNO = False      # последний отданный кадр законно тёмный (контейнер) — читает ядро

# палитра: синий — только подложка контейнеров/плашек (п.1.2.10); на хронике тонирования нет
INK = (10, 16, 34)
GOLD = (255, 197, 61)
CYAN = (86, 206, 255)
MINT = (92, 224, 170)
RED = (255, 99, 99)
WHITE = (240, 246, 255)
GREY = (160, 174, 204)

CAPTION_TYPES = {"caption"}   # чем закрывается обязательная подпись под фото/хроникой


# ───────────────────────────────────────── шрифт (системный DejaVu — простейшее прочтение,
# бренд-шрифт в брифе не назван; см. доклад) и примитивы рисования поверх супер-сэмплинга C.SS
_fc = {}


def font(px, bold=True):
    px = max(6, int(round(px)))
    key = (px, bold)
    if key in _fc:
        return _fc[key]
    for p in (("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),):
        if os.path.exists(p):
            _fc[key] = ImageFont.truetype(p, px)
            return _fc[key]
    _fc[key] = ImageFont.load_default()
    return _fc[key]


def rr(d, box, r, fill=None, outline=None, width=3):
    d.rounded_rectangle([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS], radius=r * SS,
                        fill=fill, outline=outline, width=max(1, int(width * SS)))


def circle(d, cx, cy, r, fill=None, outline=None, width=3):
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill, outline=outline,
              width=max(1, int(width * SS)))


def line(d, p0, p1, fill, width=4):
    d.line([p0[0] * SS, p0[1] * SS, p1[0] * SS, p1[1] * SS], fill=fill, width=max(1, int(width * SS)))


def poly(d, pts, fill=None, outline=None, width=3):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill, outline=outline, width=max(1, int(width * SS)))


def txt(d, x, y, s, px, fill, anchor="mm", bold=True, track=0.0):
    f = font(px * SS, bold)
    if track:
        C.tracked(d, x * SS, y * SS, s, f, fill, track, anchor)
    else:
        d.text((x * SS, y * SS), s, font=f, anchor=anchor, fill=fill)


def arrow(d, p0, p1, color, width=7, head=22, p=1.0):
    x0, y0 = p0
    x1 = x0 + (p1[0] - x0) * p
    y1 = y0 + (p1[1] - y0) * p
    line(d, (x0, y0), (x1, y1), color, width)
    if p > 0.08:
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            b = a + s * 2.5
            line(d, (x1, y1), (x1 + math.cos(b) * head, y1 + math.sin(b) * head), color, width)


def money(n):
    s = "%d" % int(round(n))
    out, c = "", 0
    for ch in reversed(s):
        out = ch + out; c += 1
        if c % 3 == 0 and c < len(s):
            out = " " + out
    return out


def zone_xy(zone):
    return {
        "tl": (SAFE_X + 10, SAFE_Y + 10), "tr": (W - SAFE_X - 10, SAFE_Y + 10),
        "bl": (SAFE_X + 10, H - SAFE_Y - 160), "br": (W - SAFE_X - 10, H - SAFE_Y - 160),
        "bottom": (W // 2, H - SAFE_Y - 130), "top": (W // 2, SAFE_Y + 110),
        "center": (W // 2, H // 2), "left": (int(W * 0.27), H // 2), "right": (int(W * 0.73), H // 2),
    }.get(zone or "bottom", (W // 2, H // 2))


def anchor_box_center(zone, w, h):
    """центр прямоугольника w×h для угловых/боковых зон: zone_xy отдаёт точку У КРАЯ поля (под
    якорь-угол коробки), а не её центр — коробка фиксированного размера, посаженная центром прямо
    на эту точку, вылетает за безопасные поля (нашлось на первой пробе раскадровки, 7-й круг)."""
    x, y = zone_xy(zone)
    cx = x + w / 2 if zone in ("tl", "bl", "left") else x - w / 2 if zone in ("tr", "br", "right") else x
    cy = y + h / 2 if zone in ("tl", "tr", "top") else y - h / 2 if zone in ("bl", "br", "bottom") else y
    cx = C.clamp(cx, SAFE_X + w / 2, W - SAFE_X - w / 2)
    cy = C.clamp(cy, SAFE_Y + h / 2, H - SAFE_Y - h / 2)
    return cx, cy


def _fade_k(t, dur, fi=0.3, fo=0.3):
    return min(C.clamp(t / fi), C.clamp((dur - t) / fo) if dur > fo else 1.0)


def _text_of(ov):
    if ov.get("text"):
        return str(ov["text"])
    if ov.get("text_key"):
        return T.get(ov["text_key"])
    return ""


# ───────────────────────────────────────── иконки (пиктограммы формами — ни одной стикмен-фигуры,
# п.1.2.2 брифа; перенос непустышечных пиктограмм из vvp/scenes.py:icon())
def icon(d, kind, x, y, r=54, color=CYAN, a=255):
    c = color + (a,)
    if kind == "scissors":
        line(d, (x - r * 0.7, y - r * 0.7), (x + r * 0.55, y + r * 0.5), c, 7)
        line(d, (x + r * 0.55, y - r * 0.7), (x - r * 0.7, y + r * 0.5), c, 7)
        circle(d, x - r * 0.6, y + r * 0.62, r * 0.26, outline=c, width=6)
        circle(d, x + r * 0.6, y + r * 0.62, r * 0.26, outline=c, width=6)
    elif kind == "med":
        rr(d, (x - r * 0.22, y - r * 0.8, x + r * 0.22, y + r * 0.8), r * 0.1, fill=c)
        rr(d, (x - r * 0.8, y - r * 0.22, x + r * 0.8, y + r * 0.22), r * 0.1, fill=c)
    elif kind == "code":
        txt(d, x, y, "</>", int(r * 1.3), c, anchor="mm")
    elif kind == "steel":
        rr(d, (x - r, y - r * 0.42, x + r, y + r * 0.3), 4, fill=c)
        for i in range(3):
            cx = x - r * 0.6 + i * r * 0.6
            rr(d, (cx - r * 0.11, y - r * 0.9, cx + r * 0.11, y - r * 0.42), 3, fill=c)
    elif kind == "bread":
        poly(d, [(x - r, y + r * 0.35), (x - r * 0.8, y - r * 0.35), (x + r * 0.8, y - r * 0.5),
                 (x + r, y + r * 0.3), (x + r * 0.5, y + r * 0.55), (x - r * 0.6, y + r * 0.55)], fill=c)
    else:
        circle(d, x, y, r * 0.6, fill=c)


# ───────────────────────────────────────── база кадра
def render_base(base, t, dur, frame, size=None):
    global TEMNO_MOZHNO
    TEMNO_MOZHNO = False
    out_w, out_h = size or (W, H)
    typ = base.get("type", "none")
    if typ == "none":
        g = C.noise(out_w, out_h, seed=int(t * 31) % 89, scale=1.0)
        return Image.blend(Image.new("RGB", (out_w, out_h), (6, 8, 14)), g.convert("RGB"), 0.02)
    if typ == "photo":
        asset = base.get("asset")
        path = resolve_asset(asset)
        if not path:
            raise RuntimeError("ДВИЖОК: нет файла фото %r (кадр %s)" % (asset, frame.get("id")))
        im = Image.open(path).convert("RGB")
        low = im.size[0] < 1600
        if low and not base.get("full") and frame.get("kind") not in ("golos", "split"):
            def _src_img_fn(dt, _im=im):
                return _crop_src(_im, base.get("crop"))
            TEMNO_MOZHNO = True
            return KO.okno(_src_img_fn, im.size, t, dur, out_w, out_h, dim=float(base.get("darken", 0.0)))
        im = _crop_src(im, base.get("crop"))
        covered = cover_fit(im, out_w, out_h, crop_y=float(base.get("crop_y", 0.35)), t_seed=t, trim=False)
        img = motion_img(lambda tt: covered, t, dur, base.get("motion"), 0.5, 0.42, size=(out_w, out_h))
        dk = float(base.get("darken", 0.0))
        return C.fade(img, 1 - min(dk, 0.6)) if dk > 0 else img
    if typ == "video":
        asset = base.get("asset")
        path = resolve_asset(asset)
        if not path:
            raise RuntimeError("ДВИЖОК: нет куска хроники %r (кадр %s)" % (asset, frame.get("id")))
        kind, slow_factor = _parse_motion(base.get("motion"))
        s0 = float(base.get("s0", 0.0))
        fps_read = FPS * (slow_factor if kind == "slow" else 1.0)
        v = vid(asset, path, src_start=s0, fps_read=max(1.0, fps_read))
        raw = v.at(t)
        low = raw.size[0] < 1000
        if low and not base.get("full") and frame.get("kind") not in ("golos", "split"):
            fps_r = max(1.0, fps_read)
            def _src_img_fn(dt, _v=v, _asset=asset, _path=path, _s0=s0, _fps=fps_r):
                r = _v.at(t) if dt == 0.0 else vid(_asset, _path, src_start=max(0.0, _s0 + dt), fps_read=_fps).at(t)
                return _crop_src(r, base.get("crop"))
            TEMNO_MOZHNO = True
            return KO.okno(_src_img_fn, raw.size, t, dur, out_w, out_h, dim=float(base.get("darken", 0.0)))
        raw = _crop_src(raw, base.get("crop"))
        covered = cover_fit(raw, out_w, out_h, crop_y=float(base.get("crop_y", 0.35)), t_seed=t, trim=True)
        img = motion_img(lambda tt: covered, t, dur, base.get("motion"), 0.5, 0.42, size=(out_w, out_h))
        dk = float(base.get("darken", 0.0))
        return C.fade(img, 1 - min(dk, 0.6)) if dk > 0 else img
    if typ == "split":
        lw = out_w // 2; rw = out_w - lw
        L = render_base(base["left"], t, dur, frame, size=(lw, out_h))
        R = render_base(base["right"], t, dur, frame, size=(rw, out_h))
        im = Image.new("RGB", (out_w, out_h), (8, 10, 16))
        im.paste(L, (0, 0)); im.paste(R, (lw, 0))
        d = ImageDraw.Draw(im)
        wob = int(3 * math.sin(t * 2.4))     # «живая линия» разделителя — своя анимация, не статика politiki
        d.rectangle([lw - 2 + wob, 0, lw + 2 + wob, out_h], fill=(226, 234, 255))
        return im
    raise RuntimeError("ДВИЖОК: неизвестный тип базы %r (кадр %s)" % (typ, frame.get("id")))


# ───────────────────────────────────────── наложения
def ov_caption(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    k = _fade_k(t, dur, 0.25, 0.2)
    if k <= 0.01:
        return C.done(im)
    bits = [x for x in (ov.get("who"), ov.get("year"), ov.get("source")) if x]
    s = " · ".join(bits) if bits else T.get("chto")
    x0, y0 = SAFE_X + 10, H - SAFE_Y - 56
    bw = min(640, int(C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), s, font(CAPTION_MIN_PX * SS)) / SS) + 32)
    d.rectangle([x0 * SS, y0 * SS, (x0 + bw) * SS, (y0 + 44) * SS], fill=(6, 8, 12, int(140 * k)))
    txt(d, x0 + 16, y0 + 32, s, CAPTION_MIN_PX, WHITE + (int(230 * k),), anchor="lm")
    return C.done(im)


def ov_plashka(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.35)) * (1 - C.seg(t, dur - 0.25, dur) if dur > 0.25 else 1)
    if p <= 0.02:
        return C.done(im)
    text = _text_of(ov)
    px = int(ov.get("px", 44))
    zone = ov.get("zone", "bottom")
    w, h = (640, 130) if zone in ("tl", "tr", "bl", "br") else (900, 150)
    x, y = anchor_box_center(zone, w, h)
    dy = (1 - C.clamp(p * 1.4)) * 40
    rr(d, (x - w / 2, y - h / 2 + dy, x + w / 2, y + h / 2 + dy), 16, fill=INK + (int(226 * C.clamp(p)),))
    rr(d, (x - w / 2, y - h / 2 + dy, x - w / 2 + 6, y + h / 2 + dy), 4, fill=GOLD + (int(240 * C.clamp(p)),))
    if p > 0.3:
        a = int(255 * C.seg(p, 0.2, 0.7))
        txt(d, x, y + dy, text, px, WHITE + (a,), anchor="mm", track=0.02)
    return C.done(im)


def ov_citata(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5))
    if p <= 0.02:
        return C.done(im)
    w, h = 820, 300
    x0, y0 = W / 2 - w / 2, H / 2 - h / 2
    rr(d, (x0, y0, x0 + w, y0 + h), 18, fill=(246, 244, 236, int(248 * p)))
    if p > 0.4:
        a = int(255 * C.seg(t, 0.25, 0.7))
        txt(d, W / 2, y0 + 60, "«", 90, (30, 28, 24, a), anchor="mm")
        txt(d, W / 2, y0 + 155, _text_of({"text_key": "citata_tekst"}), 30, (40, 36, 32, a), anchor="mm")
        txt(d, W / 2, y0 + h - 44, "— " + _text_of({"text_key": "citata_istochnik"}), 24, (120, 110, 60, a), anchor="mm")
    return C.done(im)


def ov_chek(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5))
    if p <= 0.02:
        return C.done(im)
    cw, ch = int(W * 0.22), int(H * 0.52)
    x0, y0 = W - SAFE_X - 40 - cw, SAFE_Y + 60
    dy = (1 - p) * 60
    rr(d, (x0, y0 + dy, x0 + cw, y0 + ch + dy), 10, fill=(238, 243, 252, int(248 * p)))
    if p > 0.25:
        a = int(255 * C.seg(t, 0.2, 0.55))
        txt(d, x0 + cw / 2, y0 + 52 + dy, T.get("chek_title"), 34, (14, 22, 44, a), anchor="mm")
        txt(d, x0 + cw / 2, y0 + 92 + dy, T.get("chek_sub"), 22, (90, 104, 134, a), anchor="mm")
        line(d, (x0 + 24, y0 + 118 + dy), (x0 + cw - 24, y0 + 118 + dy), (150, 162, 190, a), 2)
        rows = [("chek_row1_a", "chek_row1_b"), ("chek_row2_a", "chek_row2_b"),
                ("chek_row3_a", "chek_row3_b"), ("chek_row4_a", "chek_row4_b")]
        for j, (ka, kb) in enumerate(rows):
            pr = C.seg(t, 0.55 + j * 0.18, 0.95 + j * 0.18)
            if pr <= 0.02:
                continue
            yy = y0 + 160 + j * 52 + dy
            txt(d, x0 + 24, yy, T.get(ka), 20, (40, 52, 80, int(255 * pr)), anchor="lm")
            txt(d, x0 + cw - 24, yy, T.get(kb), 19, (150, 120, 20, int(255 * pr)), anchor="rm")
        if t > 1.9:
            pt = C.seg(t, 1.9, 2.3)
            yy = y0 + ch - 50 + dy
            line(d, (x0 + 24, yy - 14), (x0 + cw - 24, yy - 14), (150, 162, 190, 255), 2)
            txt(d, x0 + 24, yy + 14, T.get("chek_itogo"), 26, (14, 22, 44, int(255 * pt)), anchor="lm")
            txt(d, x0 + cw - 24, yy + 14, T.get("chek_vvp"), 28, (190, 140, 10, int(255 * pt)), anchor="rm")
    return C.done(im)


def ov_ikonka(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.4))
    if p <= 0.02:
        return C.done(im)
    x, y = zone_xy(ov.get("zone", "bottom"))
    r = int(ov.get("size", 56))
    a = int(255 * C.clamp(p))
    circle(d, x, y, r + 14, fill=INK + (int(210 * p),))
    icon(d, ov.get("name", "bread"), x, y, r, GOLD, a)
    label = _text_of(ov)
    if label and p > 0.3:
        txt(d, x, y + r + 40, label, 26, WHITE + (int(255 * C.seg(p, 0.3, 0.8)),), anchor="mm")
    return C.done(im)


def ov_strelka(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.out_cubic(C.seg(t, 0.05, 0.6))
    if p <= 0.01:
        return C.done(im)
    to_zone = ov.get("zone") or ov.get("to") or "bottom"
    x0, y0 = zone_xy(ov.get("from", "left"))
    x1, y1 = zone_xy(to_zone)
    lx, ly = anchor_box_center(to_zone, 520, 100)   # подпись — та же коробка, что считает гейт полей
    arrow(d, (x0, y0), (x1, y1), MINT + (int(255 * C.clamp(p * 1.3)),), 8, 24, p)
    label = _text_of(ov)
    if label and p > 0.5:
        a = int(255 * C.seg(p, 0.5, 1.0))
        rr(d, (lx - 230, ly - 42, lx + 230, ly + 42), 14, fill=INK + (int(220 * C.seg(p, 0.5, 1.0)),))
        txt(d, lx, ly, label, int(ov.get("px", 44)), GOLD + (a,), anchor="mm")
    return C.done(im)


def ov_zapret(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.out_cubic(C.seg(t, 0, 0.5))
    if p <= 0.01:
        return C.done(im)
    cx, cy = zone_xy(ov.get("zone", "center"))
    r = 150
    a1 = C.seg(p, 0, 0.55); a2 = C.seg(p, 0.35, 1.0)
    col = RED + (255,)
    if a1 > 0: line(d, (cx - r, cy - r), (cx - r + 2 * r * a1, cy - r + 2 * r * a1), col, 16)
    if a2 > 0: line(d, (cx + r, cy - r), (cx + r - 2 * r * a2, cy - r + 2 * r * a2), col, 16)
    label = _text_of(ov)
    if label and p > 0.6:
        txt(d, cx, cy + r + 50, label, 30, RED + (int(255 * C.seg(p, 0.6, 1.0)),), anchor="mm")
    return C.done(im)


def ov_grafik(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    pts = ov.get("points") or [(0.0, 0.1), (0.3, 0.2), (0.6, 0.45), (1.0, 0.85)]
    k = C.clamp(C.seg(t, 0.1, dur - 0.1) if dur > 0.2 else 1.0)
    pw, ph = int(W * 0.6), 260
    x0, y0 = SAFE_X + 60, H * 0.58
    n = max(2, int(len(pts) * k))
    sc = [(x0 + pw * px, y0 - ph * py) for px, py in pts[:n]]
    if len(sc) > 1:
        poly(d, sc + [(sc[-1][0], y0), (x0, y0)], fill=MINT + (36,))
        d.line([(a * SS, b * SS) for a, b in sc], fill=MINT + (255,), width=int(7 * SS), joint="curve")
        circle(d, sc[-1][0], sc[-1][1], 12, fill=WHITE + (255,))
    line(d, (x0, y0), (x0 + pw, y0), GREY + (170,), 3)
    label = _text_of(ov)
    if label and k > 0.3:
        txt(d, x0 + pw, y0 - ph - 24, label, 34, MINT + (int(255 * k),), anchor="rm")
    return C.done(im)


def ov_vesy(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5))
    if p <= 0.02:
        return C.done(im)
    cx, cy = W / 2, H * 0.5
    beam_w = 520
    tilt = 10 * math.sin(t * 1.1) * (1 - p) + 0
    line(d, (cx, cy - 170), (cx, cy + 60), GREY + (int(230 * p),), 10)
    rr(d, (cx - 60, cy + 40, cx + 60, cy + 90), 10, fill=GREY + (int(230 * p),))
    y_l = cy - 170 - beam_w / 2 * math.sin(math.radians(tilt))
    y_r = cy - 170 + beam_w / 2 * math.sin(math.radians(tilt))
    line(d, (cx - beam_w / 2, y_l), (cx + beam_w / 2, y_r), GOLD + (int(240 * p),), 8)
    for x, yb, key_label in ((cx - beam_w / 2, y_l, "vesy_sozidanie"), (cx + beam_w / 2, y_r, "vesy_beda")):
        line(d, (x, yb), (x, yb + 90), GREY + (int(200 * p),), 3)
        rr(d, (x - 110, yb + 90, x + 110, yb + 150), 10, outline=GOLD + (int(230 * p),), width=5)
        if p > 0.4:
            a = int(255 * C.seg(p, 0.4, 1.0))
            txt(d, x, yb + 70, T.get(key_label), 26, WHITE + (a,), anchor="mm")
            txt(d, x, yb + 120, T.get("vesy_summa"), 24, GOLD + (a,), anchor="mm")
    return C.done(im)


def ov_chislo(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    mode = ov.get("mode", "schetchik")
    pos = ov.get("pos", "center")
    cx, cy = zone_xy("left" if pos == "left" else "right" if pos == "right" else "center")
    if mode == "delitel":
        p = C.smoother(C.seg(t, 0, 0.4))
        if p <= 0.02:
            return C.done(im)
        a = int(255 * C.clamp(p))
        txt(d, cx, cy, _text_of(ov) or T.get("delitel"), int(ov.get("px", 70)), CYAN + (a,), anchor="mm")
        return C.done(im)
    if mode == "sharik":
        p = C.clamp(t / max(dur, 0.1))
        grow = C.out_cubic(C.seg(p, 0, 0.55)); shrink = C.seg(p, 0.55, 1.0)
        r = 150 * (1 + 0.6 * grow) * (1 - 0.5 * shrink)
        circle(d, cx, cy, r, fill=GOLD + (210,))
        label = _text_of(ov) or (T.get("nadutyy_vozduh") if p < 0.55 else T.get("ochishcheno_ot_cen"))
        txt(d, cx, cy, label, 28, INK + (255,), anchor="mm")
        return C.done(im)
    if mode == "plitki":
        items = ov.get("items") or [T.get(k) for k in ("plitka_1", "plitka_2", "plitka_3", "plitka_4")]
        n = len(items); tw = n * 300 + (n - 1) * 24
        x0 = W / 2 - tw / 2; y0 = H * 0.42
        for i, label in enumerate(items):
            p = C.smoother(C.seg(t, 0.15 * i, 0.15 * i + 0.4))
            if p <= 0.02:
                continue
            x = x0 + i * (300 + 24)
            dy = (1 - p) * 50
            rr(d, (x, y0 - 90 + dy, x + 300, y0 + 90 + dy), 12, fill=INK + (int(220 * p),))
            txt(d, x + 150, y0 + dy, label, 28, WHITE + (int(255 * p),), anchor="mm")
        if t > dur - 0.8:
            pf = C.seg(t, dur - 0.8, dur)
            txt(d, W / 2, y0 + 220, ov.get("final") or T.get("final_cifra"), 90, GOLD + (int(255 * pf),), anchor="mm")
        return C.done(im)
    # schetchik — большая цифра тикает до значения
    target = float(ov.get("value", 100))
    p = C.out_cubic(C.seg(t, 0.05, max(0.2, dur * 0.6)))
    v = target * p
    label = _text_of(ov)
    px = int(ov.get("px", 150))
    txt(d, cx, cy, ov.get("prefix", "") + money(v) + ov.get("suffix", ""),
        px, GOLD + (int(255 * C.clamp(p * 1.3)),), anchor="mm")
    if label:
        txt(d, cx, cy + px * 0.62, label, 28, GREY + (int(255 * C.seg(p, 0.3, 0.8)),), anchor="mm")
    return C.done(im)


def ov_karta(ov, t, dur, frame):
    """карта — схематичная (две страны-метки на силуэте мира), не геодвижок politiki (п.1.2.10:
    ничего из kanaly/politiki не копируется; настоящая картография — материал следующих кругов)."""
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.45))
    if p <= 0.02:
        return C.done(im)
    pw, ph = 900, 420
    x0, y0 = W / 2 - pw / 2, SAFE_Y + 80
    rr(d, (x0, y0, x0 + pw, y0 + ph), 16, fill=INK + (int(220 * p),))
    points = ov.get("points") or [{"x": 0.28, "y": 0.4, "name": "kitay"}, {"x": 0.74, "y": 0.42, "name": "lyuksemburg"}]
    for i, pt in enumerate(points):
        pi = C.smoother(C.seg(t, 0.2 + i * 0.25, 0.65 + i * 0.25))
        if pi <= 0.02:
            continue
        x = x0 + pw * float(pt["x"]); y = y0 + ph * float(pt["y"])
        circle(d, x, y, 12, fill=GOLD + (int(255 * pi),))
        txt(d, x, y - 30, T.get(pt["name"]) if pt.get("name") in T.TXT else str(pt.get("name", "")), 26, WHITE + (int(255 * pi),), anchor="mm")
    return C.done(im)


def ov_prizyv(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5)) * (1 - C.seg(t, dur - 0.3, dur) if dur > 0.3 else 1)
    if p <= 0.02:
        return C.done(im)
    cy = H * 0.74
    txt(d, W / 2, cy - 40, T.get("prizyv_glavnoe"), 72, GOLD + (int(255 * C.clamp(p)),), anchor="mm", track=0.04)
    txt(d, W / 2, cy + 40, T.get("prizyv_sub"), 32, WHITE + (int(255 * C.seg(p, 0.3, 0.8)),), anchor="mm")
    return C.done(im)


OVERLAY = {
    "plashka": ov_plashka, "strelka": ov_strelka, "ikonka": ov_ikonka, "chislo": ov_chislo,
    "grafik": ov_grafik, "vesy": ov_vesy, "chek": ov_chek, "karta": ov_karta, "citata": ov_citata,
    "prizyv": ov_prizyv, "caption": ov_caption, "zapret": ov_zapret,
}

DIM_BY_TYPE = {"karta": 0.25, "chek": 0.3, "citata": 0.3}
MAX_BASE_DIM = 0.6


def faktura(img, t):
    """лёгкое плёночное зерно — без синего тона (п.1.2.10: хроника идёт БЕЗ тонирования)."""
    rng = np.random.default_rng(int(t * FPS) % 9973)
    a = np.asarray(img.convert("RGB"), np.float32)
    g = rng.normal(0, 1, (a.shape[0] // 2, a.shape[1] // 2)).astype(np.float32)
    g = np.kron(g, np.ones((2, 2), np.float32))[:a.shape[0], :a.shape[1]]
    a += g[:, :, None] * 0.018 * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def podgotovit(frames):
    """одна раскладка контейнера на канал — выбирать нечего (в отличие от politiki/scena9 с пятью
    раскладками); функция оставлена ради контракта yadro/kanal.py (S.podgotovit(frames))."""
    return frames
