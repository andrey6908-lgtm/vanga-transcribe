#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F011 «Три генсека» — ГЕНЕРИК-ДВИЖОК раскадровки (26.12.2026).
Читает f011/raskadrovka.json: список кадров {id, block, n, t0, t1, base, overlays, sfx, note} —
секунды ОТНОСИТЕЛЬНО дорожки voice.wav. Каждый кадр = база (видео/фото/сплит/три окна/тёмный) +
список наложений со своим at/until. Низкоуровневые кирпичи — из общей библиотеки engine/ (core.py,
karta.py, fx.py — те же, что у f005/f004) и из f011/ikon.py. Формат целиком описан в sborka/ДВИЖОК.md.
Звуки — f011/zvuk.py. Гейты — f011/gates.py (вызываются из render.py ДО рендера)."""
import os, sys, math, json, glob, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(HERE, "engine"))
import core as C
import karta as K
import fx
import ikon as I
import zvuk
from core import W, H, SS

SAFE_X, SAFE_Y = 96, 54
CAP_Y = H - 150            # полоса подписи хроники/фото
VOICE_Y = H - 70           # полоса диаграммы голоса — НИЖЕ подписи, не пересекается (ГЕЙТЫ п.4)
ARCHIV = os.environ["KINO_ARCHIV"]
FPS = 25

def apath(*p): return os.path.join(ARCHIV, *p)

# ───────────────────────────────────────── раскадровка: загрузка
def load(path=None):
    path = path or os.path.join(HERE, "raskadrovka.json")
    return sorted(json.load(open(path, encoding="utf-8")), key=lambda f: f["t0"])

def block_frames(frames, block):
    return [f for f in frames if int(f["block"]) == int(block)]

# ───────────────────────────────────────── источники фото (sources.tsv): файл → кто/что, год, сайт, ссылка, реплики
_SRC = None
def sources():
    global _SRC
    if _SRC is None:
        _SRC = {}
        p = os.path.join(HERE, "sources.tsv")
        if os.path.exists(p):
            for ln in open(p, encoding="utf-8"):
                c = ln.rstrip("\n").split("\t")
                if len(c) >= 4:
                    _SRC[c[0]] = {"who": c[1], "year": c[2], "site": c[3], "url": c[4] if len(c) > 4 else "", "repliki": c[5] if len(c) > 5 else ""}
    return _SRC

def auto_caption(file):
    s = sources().get(file)
    if not s: return os.path.splitext(file)[0]
    return "%s · %s · %s" % (s["who"], s["year"], s["site"])

# ───────────────────────────────────────── голоса подлинные (golosa.json) — по номеру реплики n
_GOL = None
def golosa():
    global _GOL
    if _GOL is None:
        p = os.path.join(HERE, "golosa.json")
        _GOL = {g["replika"]: g for g in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else {}
    return _GOL

# ───────────────────────────────────────── видео-декодер (кэш по процессу)
_VIDS = {}
def vid(file, src_start=0.0, cx=0.5, cy=0.5, zoom=1.08):
    key = (file, round(src_start, 2), round(cx, 3), round(cy, 3), round(zoom, 3))
    if key not in _VIDS:
        _VIDS[key] = C.Vid(file, src_start=src_start, size=(W, H), fps=FPS, cx=cx, cy=cy, zoom=zoom)
    return _VIDS[key]
def close_unused(keep_files):
    """закрыть декодеры кусков, которые больше не нужны (его грабли: раннер падает без этого)"""
    for key in list(_VIDS.keys()):
        if key[0] not in keep_files:
            v = _VIDS.pop(key)
            try:
                if v.p is not None: v.p.kill()
            except Exception: pass

CROP_BIAS = {   # угол/край с чужим логотипом/плашкой — куда сместить окно, чтобы его срезало (ГЕЙТЫ п.12)
    "none": (0.5, 0.42, 1.08), "tl": (0.62, 0.58, 1.22), "tr": (0.38, 0.58, 1.22),
    "bl": (0.62, 0.30, 1.22), "br": (0.38, 0.30, 1.22), "bottom": (0.5, 0.22, 1.16),
}

def motion_img(im_or_fn, t, dur, motion, cx0, cy0):
    """Ken Burns по типу движения. im_or_fn — PIL.Image (фото) или callable(tt)->PIL.Image (кадр видео)."""
    dur = max(dur, 0.3)
    rate = {"zoom_in": 0.26, "zoom_out": 0.26, "still_zoom": 0.12, "push": 0.38}.get(motion, 0.16)
    if callable(im_or_fn):
        if motion in ("pan_l", "pan_r"):
            return im_or_fn(t)
        frac = t / dur if motion != "zoom_out" else (dur - t) / dur
        img = im_or_fn(t); s = 1.0 + 0.05 * frac
        if s > 1.001:
            w, h = img.size; nw, nh = int(w * s), int(h * s)
            img = img.resize((nw, nh), Image.LANCZOS)
            x0, y0 = (nw - w) // 2, (nh - h) // 2
            img = img.crop((x0, y0, x0 + w, y0 + h))
        return img
    im = im_or_fn
    if motion in ("pan_l", "pan_r"):
        frac = C.clamp(t / dur)
        cx = (0.74 - 0.48 * frac) if motion == "pan_l" else (0.26 + 0.48 * frac)
        return C.kb(im, dur, zoom=0.20 / dur, cx=cx, cy=cy0)
    tt = (dur - t) if motion == "zoom_out" else t
    return C.kb(im, tt, zoom=rate / dur, cx=cx0, cy=cy0)

def draw_frame_border(img, label=None):
    """рамка с подписью источника для чужого видео (ГЕЙТЫ п.12)"""
    im = img.convert("RGB").copy(); d = ImageDraw.Draw(im)
    d.rectangle([SAFE_X - 30, SAFE_Y - 20, W - SAFE_X + 30, H - SAFE_Y + 20], outline=(236, 236, 240), width=3)
    if label:
        lay = C.text_layer([label.upper()], "head_l", 20, C.GREY, SAFE_X - 10, H - SAFE_Y + 6, "ls", 0.14, a=0.85)
        im = C.over(im, lay).convert("RGB")
    return im

# ───────────────────────────────────────── БАЗА
def render_base(base, t, dur, frame):
    typ = base.get("type")
    if typ == "dark":
        g = C.noise(W, H, seed=int(t * 50) % 97, scale=1.0)
        im = Image.new("RGB", (W, H), (4, 4, 5))
        return Image.blend(im, g.convert("RGB"), 0.025)
    if typ == "photo":
        im = C.foto(base["file"])
        return motion_img(im, t, dur, base.get("motion", "zoom_in"), 0.5, 0.42)
    if typ == "video":
        s, e = float(base["s"]), float(base["e"])
        cx, cy, zb = CROP_BIAS.get(base.get("crop", "none"), CROP_BIAS["none"])
        v = vid(base["file"], src_start=s, cx=cx, cy=cy, zoom=zb)
        img = motion_img(lambda tt: v.at(min(tt, e - s)), t, dur, base.get("motion", "still_zoom"), cx, cy)
        dim = float(base.get("dim", 0.0))
        if dim > 0: img = C.fade(img, 1 - dim)
        if base.get("frame"): img = draw_frame_border(img, base.get("source_label", "чужая съёмка"))
        return img
    if typ == "split":
        half = (W // 2, H)
        L = render_base(base["left"], t, dur, frame).resize(half, Image.LANCZOS)
        R = render_base(base["right"], t, dur, frame).resize(half, Image.LANCZOS)
        im = Image.new("RGB", (W, H), (10, 10, 12)); im.paste(L, (0, 0)); im.paste(R, (W // 2, 0))
        ImageDraw.Draw(im).rectangle([W // 2 - 2, 0, W // 2 + 2, H], fill=(230, 230, 234))
        return im
    if typ == "windows3":
        items = base["items"]; stagger = float(base.get("stagger", 0.3))
        cells = [(60, 60, W // 2 - 30, H // 2 - 30), (W // 2 + 30, 60, W - 60, H // 2 - 30), (W // 4, H // 2 + 30, 3 * W // 4, H - 60)]
        im = Image.new("RGB", (W, H), (8, 8, 10))
        for i, (it, (x0, y0, x1, y1)) in enumerate(zip(items, cells)):
            tt = max(0.0, t - i * stagger); kk = C.clamp(tt / 0.4)
            if kk <= 0: continue
            cw, ch = x1 - x0, y1 - y0
            cell = render_base(it, tt, dur, frame).resize((cw, ch), Image.LANCZOS)
            ox = int((1 - C.out_cubic(kk)) * 60 * (1 if i % 2 else -1))
            im.paste(Image.blend(Image.new("RGB", (cw, ch), (8, 8, 10)), cell, kk), (x0 + ox, y0))
            ImageDraw.Draw(im).rectangle([x0, y0, x1, y1], outline=(200, 200, 204), width=2)
        return im
    raise SystemExit("ДВИЖОК: неизвестный тип базы %r" % typ)

# ───────────────────────────────────────── зоны позиций оверлеев
def pos_xy(pos):
    return {
        "tl": (SAFE_X + 10, SAFE_Y + 10), "tr": (W - SAFE_X - 10, SAFE_Y + 10),
        "bl": (SAFE_X + 10, H - SAFE_Y - 220), "br": (W - SAFE_X - 10, H - SAFE_Y - 220),
        "center": (W // 2, H // 2), "top": (W // 2, SAFE_Y + 120), "bottom": (W // 2, H - SAFE_Y - 180),
        "left": (SAFE_X + 260, H // 2), "right": (W - SAFE_X - 260, H // 2),
    }.get(pos or "center", (W // 2, H // 2))

OV_SIZES = {"plashka": (900, 110), "caption": (820, 90), "year": (520, 220), "number": (560, 260),
            "doc": (640, 440), "checklist": (560, 420), "timeline": (1400, 140), "date_strip": (420, 500),
            "split_label": (300, 70), "clock": (260, 260), "scale": (560, 300), "photo_print": (420, 520)}

def pos_xy_safe(pos, w, h):
    """центр оверлея, зажатый внутрь полей 96/54 с учётом его реального размера (ГЕЙТЫ п.3)"""
    x, y = pos_xy(pos)
    x = min(max(x, SAFE_X + w / 2), W - SAFE_X - w / 2)
    y = min(max(y, SAFE_Y + h / 2), H - SAFE_Y - h / 2)
    return x, y

def zone_rect(ov_type, pos="center"):
    """приближённый прямоугольник, который занимает оверлей — для гейта «текст на текст» (ЗАДАЧА 2)"""
    w, h = OV_SIZES.get(ov_type, (400, 140))
    x, y = pos_xy_safe(pos, w, h)
    return (x - w // 2, y - h // 2, x + w // 2, y + h // 2)

# ───────────────────────────────────────── буквенные позиции (для word-анимаций)
def _char_runs(text, fnt, track):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4))); xs = []; x = 0.0
    for ch in text:
        xs.append(x); x += d.textlength(ch, font=fnt) + track * fnt.size
    return xs, x

def ov_word(ov, t, dur, frame):
    text = ov["text"]; anim = ov.get("anim", "flash"); color = C.WHITE
    px = int(ov.get("px", 120)); y = int(ov.get("y", H * 0.56)); track = 0.08
    k_in = C.clamp(t / 0.35); k_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
    a = min(k_in, k_out)
    if a <= 0: return None
    fnt = C.font("head", px * SS)
    xs, total = _char_runs(text, fnt, track)
    x0 = W / 2 - total / SS / 2
    im = C.layer(); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(abs(hash(text)) % (2**31))
    if anim == "typewriter":
        n = max(1, int(len(text) * C.clamp(t / max(dur * 0.7, 0.2))))
        C.tracked(d, x0 * SS, y * SS, text[:n], fnt, color + (int(255 * a),), track)
    elif anim in ("assemble", "shatter"):
        kk = C.out_back(k_in) if anim == "assemble" else C.clamp(1 - (dur - t) / max(dur, 0.1))
        for i, ch in enumerate(text):
            dx = (1 - kk) * rng.normal(0, 260); dy = (1 - kk) * rng.normal(0, 180)
            d.text(((x0 + xs[i] / SS) * SS + dx, (y + dy) * SS), ch, font=fnt, fill=color + (int(255 * a),), anchor="ls")
    elif anim == "mirror":
        C.tracked(d, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
        refl = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(refl)
        C.tracked(dr, x0 * SS, (y + px * 0.9) * SS, text, fnt, color + (int(90 * a),), track)
        im.alpha_composite(refl.transpose(Image.FLIP_TOP_BOTTOM))
    elif anim == "crack":
        C.tracked(d, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
        split = C.clamp(t / max(dur, 0.1)) * 14
        if split > 0.5:
            bbox = d.textbbox((x0 * SS, y * SS), text, font=fnt)
            d.line([(bbox[0], (y - 4) * SS), (bbox[2], (y - 4) * SS - split * SS)], fill=(236, 236, 240, int(200 * a)), width=2 * SS)
    elif anim == "stamp":
        kk = C.out_back(k_in); ang = -6 * (1 - kk)
        layer2 = Image.new("RGBA", (int(total) + 40 * SS, (px + 60) * SS), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(layer2); C.tracked(d2, 20 * SS, px * SS, text, fnt, (204, 34, 30, int(255 * a)), track)
        layer2 = layer2.rotate(ang, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(layer2, (int(x0 * SS - layer2.size[0] / 2 + total / 2), int(y * SS - layer2.size[1] * 0.7)))
    elif anim == "rise":
        dy = (1 - C.out_cubic(k_in)) * 50
        C.tracked(d, x0 * SS, (y + dy) * SS, text, fnt, color + (int(255 * a),), track)
    else:  # flash
        C.tracked(d, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
    return C.done(im)

def ov_plashka(ov, t, dur, frame):
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    return C.caption(ov["text"], k=k, y=H - SAFE_Y - 160, x=SAFE_X + 10)

def ov_caption(ov, t, dur, frame):
    text = ov.get("text") or (auto_caption(frame["base"]["file"]) if frame["base"].get("type") == "photo" else "")
    parts = [p.strip() for p in text.split("·")]
    place = parts[0]; sub = " · ".join(parts[1:]) if len(parts) > 1 else None
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    return C.caption(place, source=sub, k=k, y=CAP_Y, x=SAFE_X + 10)

def ov_number(ov, t, dur, frame):
    k = C.clamp(t / max(0.55 * min(dur, 1.6), 0.25))
    cf = int(ov.get("from", 0))
    return C.big_number(ov["text"], label_top=ov.get("label_top"), label_bottom=ov.get("label_bottom"), k=min(k, 1.0), count_from=cf)

def ov_year(ov, t, dur, frame):
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head", 150 * SS)
    C.tracked(d, W / 2 * SS, H * 0.4 * SS, ov["text"], f, C.WHITE + (int(255 * k),), 0.06, "ms")
    d.rectangle([(W / 2 - 60) * SS, (H * 0.42) * SS, (W / 2 + 60) * SS, (H * 0.42 + 3) * SS], fill=C.RED + (int(255 * k),))
    return C.done(im)

def ov_date_strip(ov, t, dur, frame):
    items = ov["items"]; im = C.layer(); d = ImageDraw.Draw(im)
    x0, y0 = pos_xy_safe(ov.get("pos", "right"), *OV_SIZES["date_strip"])
    for i, it in enumerate(items):
        tt = t - i * 0.28
        if tt <= 0: continue
        kk = C.out_back(C.clamp(tt / 0.3)); a = int(255 * C.clamp(tt * 3))
        f = C.font("head_r", 36 * SS)
        txt = it.upper() if isinstance(it, str) else it.get("text", "").upper()
        C.tracked(d, x0 * SS, (y0 + i * 52 - (1 - kk) * 46) * SS, txt, f, C.WHITE + (a,), 0.1)
    return C.done(im)

def ov_checklist(ov, t, dur, frame):
    items = ov["items"]; x0, y0 = pos_xy_safe(ov.get("pos", "left"), *OV_SIZES["checklist"])
    return C.overlay_list(items, t, start=0.0, step=float(ov.get("step", 0.5)), x=x0, y=y0 - len(items) * 25, px=34)

def ov_timeline(ov, t, dur, frame):
    marks = ov["marks"]; im = C.layer(); d = ImageDraw.Draw(im)
    y = H - SAFE_Y - 200; x0, x1 = SAFE_X + 200, W - SAFE_X - 200
    d.line([(x0 * SS, y * SS), (x1 * SS, y * SS)], fill=C.GREY2 + (220,), width=2 * SS)
    n = max(1, len(marks) - 1)
    for i, m in enumerate(marks):
        x = x0 + (x1 - x0) * i / n; active = m.get("active") if isinstance(m, dict) else False
        col = C.RED if active else C.GREY
        d.ellipse([(x - 6) * SS, (y - 6) * SS, (x + 6) * SS, (y + 6) * SS], fill=col + (255,))
        lab = m.get("text", "") if isinstance(m, dict) else str(m)
        C.tracked(d, x * SS, (y - 20) * SS, lab, C.font("head_l", 26 * SS), col + (255,), 0.08, "ms")
    return C.done(im)

def ov_clock(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); x, y = pos_xy_safe(ov.get("pos", "tr"), *OV_SIZES["clock"]); r = 90
    d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], outline=C.WHITE + (230,), width=3 * SS)
    ang = (t / max(dur, 1)) * 2 * math.pi * float(ov.get("turns", 1))
    d.line([(x * SS, y * SS), ((x + r * 0.75 * math.sin(ang)) * SS, (y - r * 0.75 * math.cos(ang)) * SS)], fill=C.RED + (255,), width=3 * SS)
    C.tracked(d, x * SS, (y + r + 40) * SS, ov.get("time", ""), C.font("head_r", 34 * SS), C.WHITE + (255,), 0.08, "ms")
    return C.done(im)

def ov_scale(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = pos_xy_safe(ov.get("pos", "center"), *OV_SIZES["scale"])
    kk = C.out_cubic(C.clamp(t / 0.6))
    a, b = ov.get("from", "0"), ov.get("to", "0")
    try: va, vb = float(re.sub(r"[^0-9.]", "", str(a)) or 0), float(re.sub(r"[^0-9.]", "", str(b)) or 0)
    except Exception: va, vb = 0, 1
    mx = max(va, vb, 1)
    for i, (lab, val, col) in enumerate([(a, va, C.GREY), (b, vb, C.RED)]):
        bw = 90 * SS; bh = 220 * (val / mx) * kk * SS; bx = (x0 - 160 + i * 240) * SS
        d.rectangle([bx, (y0 + 110) * SS - bh, bx + bw, (y0 + 110) * SS], fill=col + (230,))
        C.tracked(d, bx + bw / 2, (y0 + 150) * SS, str(lab), C.font("head_l", 30 * SS), C.WHITE + (255,), 0.06, "ms")
    return C.done(im)

def ov_split_label(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head_r", 30 * SS)
    for side, txt in (("l", ov.get("left")), ("r", ov.get("right"))):
        if not txt: continue
        x = (SAFE_X + 20) if side == "l" else (W - SAFE_X - 20)
        C.tracked(d, x * SS, (SAFE_Y + 44) * SS, txt.upper(), f, C.WHITE + (230,), 0.1, "ls" if side == "l" else "rs")
    return C.done(im)

def ov_icon(ov, t, dur, frame):
    name = ov["name"]; anim = ov.get("anim", "drop"); x, y = pos_xy(ov.get("pos", "right")); size = int(ov.get("size", 110))
    k = C.clamp(t / 0.5)
    if anim == "arc":
        p0 = pos_xy(ov.get("from", "left")); p1 = pos_xy(ov.get("to", "right"))
        return I.fly(name, C.clamp(t / max(dur, 0.1)), p0, p1, size=size, trail=True)
    if anim == "march":
        p0 = pos_xy(ov.get("from", "left")); p1 = pos_xy(ov.get("to", "right"))
        return I.column(name, C.clamp(t / max(dur, 0.1)), p0, p1, n=int(ov.get("n", 4)), size=int(size * 0.8))
    if anim == "spin": return I.ikon(name, k, x, y, size=size, ang=(t * 140) % 360, t=t)
    if anim == "pulse": return I.ikon(name, k, x, y, size=size, pulse=1.0, t=t)
    if anim == "bounce": return I.ikon(name, k, x, y, size=size, t=t, drop=140.0)
    if anim == "open": return I.ikon(name, min(1.0, k * 1.6), x, y, size=int(size * (0.3 + 0.7 * k)), t=t)
    if anim == "fall": return I.ikon(name, k, x, y, size=size, t=t, drop=320.0)
    return I.ikon(name, k, x, y, size=size, t=t)

# ── документ (скан/цитата)
def ov_doc(ov, t, dur, frame):
    im = C.layer(); anim = ov.get("anim", "fly_in")
    k = C.clamp(t / 0.45); kk = C.out_cubic(k)
    cw, ch = 640, 440
    card = Image.new("RGB", (cw, ch), (225, 219, 203)); cd = ImageDraw.Draw(card)
    if ov.get("file"):
        scan = C.foto(ov["file"]).resize((cw - 40, ch - 110), Image.LANCZOS); card.paste(scan, (20, 20))
    else:
        f = C.font("serif", 26); lines = C.wrap(ov.get("text", ""), "serif", 26, cw - 80)
        for i, ln in enumerate(lines[:8]): cd.text((40, 30 + i * 34), ln, font=f, fill=(30, 28, 26))
    hl = ov.get("highlight")
    if hl:
        hf = C.font("serif_b", 24); cd.text((40, ch - 80), hl[:60], font=hf, fill=C.RED)
        if anim == "underline": cd.line([(40, ch - 54), (40 + min(560, len(hl) * 14 * kk), ch - 54)], fill=C.RED, width=3)
        if anim == "strike": cd.line([(40, ch - 68), (40 + min(560, len(hl) * 14) * kk, ch - 68)], fill=C.RED, width=3)
    if ov.get("sub"):
        cd.text((40, ch - 34), ov["sub"], font=C.font("serif_i", 18), fill=(90, 86, 78))
    shadow, pad = C.shadow_box((cw, ch), blur=24, a=170)
    x0, y0 = pos_xy_safe(ov.get("pos", "right"), cw, ch); x0 -= cw // 2; y0 -= ch // 2
    if anim == "fly_in": x0 += int((1 - kk) * (W if ov.get("pos") in ("left", "tl", "bl") else -W) * 0.4)
    if anim == "unfold":
        card = card.resize((cw, max(10, int(ch * kk))), Image.LANCZOS); y0 = y0 + (ch - card.size[1]) // 2
        shadow, pad = C.shadow_box(card.size, blur=24, a=170)
    im.alpha_composite(shadow.convert("RGBA"), (x0 - pad, y0 - pad))
    cardc = card.convert("RGBA"); cardc.putalpha(int(255 * C.clamp(k * 3)))
    im.alpha_composite(cardc, (x0, y0))
    return C.done(im)

def ov_photo_print(ov, t, dur, frame):
    im = C.layer(); k = C.clamp(t / 0.4); kk = C.out_cubic(k)
    pw, ph = 420, 520; photo = C.foto(ov["file"]).resize((pw - 30, ph - 90), Image.LANCZOS)
    card = Image.new("RGB", (pw, ph), (244, 242, 236)); card.paste(photo, (15, 15))
    x0, y0 = pos_xy_safe(ov.get("pos", "left"), pw, ph); x0 -= pw // 2; y0 -= ph // 2
    anim = ov.get("anim", "slide_in")
    if anim == "slide_in": x0 += int((1 - kk) * (-W * 0.35 if ov.get("pos", "left") in ("left", "tl", "bl") else W * 0.35))
    shadow, pad = C.shadow_box((pw, ph), blur=20, a=150)
    im.alpha_composite(shadow.convert("RGBA"), (x0 - pad, y0 - pad))
    cardc = card.rotate(-3, expand=True, fillcolor=(0, 0, 0)).convert("RGBA"); cardc.putalpha(int(255 * C.clamp(k * 3)))
    im.alpha_composite(cardc, (x0 - (cardc.size[0] - pw) // 2, y0 - (cardc.size[1] - ph) // 2))
    return C.done(im)

# ── диаграмма подлинного голоса — своя полоса внизу, только на слотах
_ENV_CACHE = {}
def _decode_env(path, start, dur):
    key = (path, round(start, 2), round(dur, 2))
    if key in _ENV_CACHE: return _ENV_CACHE[key]
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % start, "-t", "%.3f" % dur,
           "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    try:
        raw = subprocess.run(cmd, capture_output=True).stdout
        a = np.abs(np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0)
    except Exception:
        a = np.zeros(1, np.float32)
    n = 8000 // 50; m = max(1, len(a) // n)
    env = a[:m * n].reshape(m, n).max(axis=1) if m else np.zeros(1, np.float32)
    _ENV_CACHE[key] = env
    return env

def ov_voice_diagram(ov, t, dur, frame):
    n = frame.get("n"); g = golosa().get(n)
    if not g: return None
    env = _decode_env(apath("clips", g["video"]), g["start"], g["dur"])
    im = C.layer(); d = ImageDraw.Draw(im)
    x0, x1 = SAFE_X + 40, W - SAFE_X - 40; y = VOICE_Y; h = 26
    i = int(C.clamp(t / max(dur, 0.1)) * len(env))
    k_edge = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    d.line([(x0 * SS, y * SS), (x1 * SS, y * SS)], fill=C.RED + (int(90 * k_edge),), width=1 * SS)
    step = max(1, len(env) // 160)
    for j in range(0, len(env), step):
        v = float(env[j]); px = x0 + (x1 - x0) * j / max(1, len(env) - 1)
        hh = max(1.5, (0.15 + 0.85 * v) * h); fade = 1.0 if j <= i else 0.25
        d.rectangle([(px - 1.4) * SS, (y - hh) * SS, (px + 1.4) * SS, (y + hh) * SS], fill=C.RED + (int(220 * k_edge * fade),))
    return C.done(im)

# ── канат (образ 1962, Р24–Р25)
def ov_kanat(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); y = H * 0.5; anim = ov.get("anim", "stretch")
    kk = C.clamp(t / max(dur, 0.1)); wig = 3 * math.sin(t * 14)
    d.line([(0, (y + wig) * 1), (W, (y - wig) * 1)], fill=(70, 55, 35, 255), width=22)
    for i in range(0, W, 26):
        d.line([(i, y + 10 * math.sin(i * 0.3 + t * 2)), (i + 13, y - 10 * math.sin(i * 0.3 + t * 2))], fill=(40, 30, 18, 180), width=4)
    cx = W / 2
    if anim == "tighten":
        r = 46 * (1 - 0.3 * kk)
        d.ellipse([cx - r, y - r, cx + r, y + r], outline=(30, 22, 12, 255), width=10)
        if kk > 0.6:
            nfr = int((kk - 0.6) * 20)
            for i in range(nfr): d.line([(cx - 60 + i * 12, y - 60 + (i % 3) * 20), (cx - 50 + i * 12, y - 40 + (i % 3) * 20)], fill=(20, 15, 8, 230), width=3)
    else:
        r = 30 + 10 * kk
        d.ellipse([cx - r, y - r, cx + r, y + r], outline=(30, 22, 12, 255), width=9)
    return C.done(im)

# ── карта (светлая подложка, вода темнее суши — в отличие от f005/графита; ГЕЙТЫ: «карты живые»)
LAND = (214, 206, 182); SEA = (46, 66, 92); COAST = (140, 128, 100)
def _okno_for(places, pad=6.0):
    lons = [p["lon"] for p in places] or [20, 40]; lats = [p["lat"] for p in places] or [40, 60]
    return K.Okno(lon=(min(lons) - pad, max(lons) + pad), lat=(min(lats) - pad * 0.6, max(lats) + pad * 0.6))

def ov_map(ov, t, dur, frame):
    """карта — полностью заполняет кадр (наш «живой» план на время показа), возвращается как RGBA-слой
    с полной непрозрачностью: технически наложение, по смыслу — замена картинки на время карты."""
    places = ov.get("places", []); routes = ov.get("routes", []); zones = ov.get("zones", [])
    okno = _okno_for(places)
    im = Image.new("RGB", (W, H), SEA); d = ImageDraw.Draw(im)
    kk = C.clamp(t / 1.2)
    for ft in K.feats():
        for ring in K.rings(ft):
            pts = okno.pts(ring)
            if pts: d.polygon(pts, fill=LAND, outline=COAST)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    lay = C.layer(); dl = ImageDraw.Draw(lay)
    for z in zones:
        pts = okno.pts(z["coords"]); dl.polygon([(x * SS, y * SS) for x, y in pts], fill=C.RED + (int(55 * kk),), outline=C.RED + (int(180 * kk),))
    for r in routes:
        pts = okno.pts(r); dash = ov.get("dashed", True)
        for i in range(len(pts) - 1):
            if dash and i % 2 == 1: continue
            dl.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=C.RED + (int(230 * kk),), width=4 * SS)
    for p in places:
        x, y = okno.xy(p["lon"], p["lat"]); pulse = p.get("pulse", True)
        r0 = 8 + (6 * (0.5 + 0.5 * math.sin(t * 2.4)) if pulse else 0)
        for rr, aa in ((r0 + 22, 40), (r0 + 10, 90), (r0, 255)):
            dl.ellipse([(x - rr) * SS, (y - rr) * SS, (x + rr) * SS, (y + rr) * SS], outline=C.RED + (int(aa * kk),), width=3 * SS)
        dl.ellipse([(x - 5) * SS, (y - 5) * SS, (x + 5) * SS, (y + 5) * SS], fill=C.WHITE + (int(255 * kk),))
        C.tracked(dl, (x + 16) * SS, (y - 10) * SS, p.get("name", "").upper(), C.font("head_l", 26 * SS), C.WHITE + (int(230 * kk),), 0.1)
    title = ov.get("title"); date = ov.get("date")
    if title:
        C.tracked(dl, SAFE_X * SS, (SAFE_Y + 40) * SS, title.upper(), C.font("head_r", 34 * SS), C.WHITE + (int(230 * kk),), 0.12)
    sub = " · ".join(v for v in (date, "карта условная") if v)
    C.tracked(dl, (W - SAFE_X) * SS, (H - SAFE_Y - 10) * SS, sub.upper(), C.font("head_l", 22 * SS), C.GREY + (int(210 * kk),), 0.12, "rs")
    return C.over(im.convert("RGB"), lay)  # RGBA, полностью непрозрачно — заменяет кадр целиком на время показа

# ── сквозной образ «кнопка» (ОБРАЗ-КНОПКА.md) — правая треть кадра, поверх притемнённой хроники
def ov_knopka(ov, t, dur, frame):
    state = int(ov.get("state", 1))
    x0, y0, x1, y1 = 1180.0, 180.0, 1824.0, 900.0
    if state == 8:   # финал: образ уменьшен до 40% и сдвинут в угол (ОБРАЗ-КНОПКА.md, показ 8)
        cxr, cyr = (x0 + x1) / 2, (y0 + y1) / 2; sc = 0.4
        x0, x1 = cxr + (x0 - cxr) * sc, cxr + (x1 - cxr) * sc
        y0, y1 = cyr + (y0 - cyr) * sc, cyr + (y1 - cyr) * sc
        dx, dy = (W - SAFE_X - 40) - x1, (H - SAFE_Y - 40) - y1
        x0, x1, y0, y1 = x0 + dx, x1 + dx, y0 + dy, y1 + dy
    im = C.layer(); d = ImageDraw.Draw(im)
    cx, cy = (x0 + x1) / 2, y1 - 160
    def P(x, y): return (x * SS, y * SS)
    d.rectangle([P(x0, cy + 40), P(x1, cy + 90)], fill=(46, 46, 50, 230))
    d.line([P(x0, cy + 40), P(x1, cy + 40)], fill=(90, 90, 96, 255), width=3 * SS)
    if state in (2, 4, 6):
        d.rectangle([P(x0 + 40, cy - 70), P(x0 + 130, cy + 40)], outline=(150, 150, 156, 220), width=4 * SS)
    d.ellipse([P(cx - 90, cy - 50), P(cx + 90, cy + 30)], fill=(60, 10, 10, 200))
    d.ellipse([P(cx - 85, cy - 46), P(cx + 85, cy + 26)], fill=(204, 34, 30, 255))
    d.ellipse([P(cx - 40, cy - 40), P(cx + 10, cy - 10)], fill=(255, 150, 140, 90))
    dome_a = 60 if state < 7 else 20
    dome_lift = 15 if state == 4 else (60 if state == 7 else 0)
    d.ellipse([P(cx - 100, cy - 140 - dome_lift), P(cx + 100, cy + 10 - dome_lift)], outline=(240, 240, 244, int(255 * dome_a / 100)), width=3 * SS)
    if state == 3: d.ellipse([P(cx - 60, cy - 110 - dome_lift), P(cx + 60, cy - 30 - dome_lift)], fill=(230, 240, 250, 90))
    bar_x0, bar_x1 = x0 + 10, x1 - 10; bar_y = y0 + 60
    labels = {2: "ДНИ", 3: "ОДНА НОЧЬ", 4: "6 МИНУТ", 6: "4–5 МИНУТ"}
    lab = labels.get(state, "")
    shrink = {1: 1.0, 2: 1.0, 3: 0.6, 4: 0.28, 5: 0.28, 6: 0.14, 7: 0.0, 8: 0.0}.get(state, 1.0)
    bw = (bar_x1 - bar_x0) * max(0.05, shrink)
    blink = (state == 5 and int(t * 2) % 2 == 0)
    d.rectangle([P(bar_x0, bar_y), (bar_x0 * SS + bw * SS, (bar_y + 14) * SS)], outline=(236, 236, 240, 255 if not blink else 120), width=2 * SS)
    if lab: C.tracked(d, bar_x0 * SS, (bar_y - 14) * SS, lab, C.font("head_r", 40 * SS), C.WHITE + (255,), 0.1)
    if state == 5:
        d.rectangle([P(x1 - 180, y0 + 10), P(x1 - 10, y0 + 70)], outline=(236, 236, 240, 255), width=2 * SS)
        if blink: d.rectangle([P(x1 - 178, y0 + 12), P(x1 - 12, y0 + 68)], fill=(204, 34, 30, 180))
        C.tracked(d, (x1 - 95) * SS, (y0 + 50) * SS, "ПУСК", C.font("head", 30 * SS), C.WHITE + (255,), 0.08, "ms")
    out = C.done(im)
    if state == 4:   # погоны сержанта лежат на стуле (ОБРАЗ-КНОПКА.md, показ 4)
        ep = I.ikon("epaulet", 1.0, x0 + 85, cy, size=70, t=t)
        if ep is not None: out = C.over(out, ep)
    return out

OVERLAY = {
    "plashka": ov_plashka, "caption": ov_caption, "word": ov_word, "number": ov_number, "year": ov_year,
    "date_strip": ov_date_strip, "map": ov_map, "doc": ov_doc, "photo_print": ov_photo_print, "icon": ov_icon,
    "knopka": ov_knopka, "kanat": ov_kanat, "voice_diagram": ov_voice_diagram, "split_label": ov_split_label,
    "checklist": ov_checklist, "timeline": ov_timeline, "clock": ov_clock, "scale": ov_scale,
}

def base_dim_for_knopka(frame):
    for ov in frame.get("overlays", []):
        if ov.get("type") == "knopka": return 0.6
    return None

def compose(frame, t_abs):
    t0 = float(frame["t0"]); dur = max(0.1, float(frame["t1"]) - t0); t = t_abs - t0
    base = dict(frame["base"])
    dk = base_dim_for_knopka(frame)
    if dk is not None and base.get("type") == "video": base["dim"] = max(base.get("dim", 0.0), dk)
    img = render_base(base, t, dur, frame)
    for ov in frame.get("overlays", []):
        at = float(ov.get("at", 0.0)); until = float(ov.get("until", dur))
        if not (at - 0.01 <= t <= until + 0.01): continue
        fn = OVERLAY.get(ov["type"])
        if fn is None: raise SystemExit("ДВИЖОК: неизвестный тип наложения %r (кадр %s)" % (ov.get("type"), frame.get("id")))
        lay = fn(ov, max(0.0, t - at), max(0.05, until - at), frame)
        if lay is not None: img = C.over(img, lay).convert("RGB")
    return C.grain(img, t_abs, 0.03)

def used_files(frame):
    out = []
    b = frame["base"]
    if b.get("type") in ("video", "photo"): out.append(b["file"])
    for side in ("left", "right"):
        if b.get(side): out.append(b[side].get("file"))
    for it in b.get("items", []) or []: out.append(it.get("file"))
    for ov in frame.get("overlays", []):
        if ov.get("file"): out.append(ov["file"])
    return [f for f in out if f]
