#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 06 «Карта-путь» (БРИФ-10-ВАРИАНТОВ.md, п.6).
Весь кадр — рельефная карта Карпат/Украины/соседей (Польша, Венгрия, Румыния, Словакия, Молдова),
камера летит над ней всю минуту (панорама + зум + лёгкий поворот, рельеф — шумовой хилл-шейд вместо
честного 3D-перспективного варпа — проще и без артефактов в оставшееся время, это и есть упрощение
при неоднозначности брифа). Хроника и документы «втыкаются» в карту булавками-карточками, цитаты —
как таблички-указатели. Для karta_ua используется ТА ЖЕ проекция — тот же мир, просто ближе к Украине
с подсвеченными областями.

Материал (какой план что показывает) — из раскадровки K1, НЕ меняется; этот файл меняет только
рисовальщика."""
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, NECHAY)
sys.path.insert(0, os.path.join(NECHAY, "engine"))

import common as CM           # noqa: E402
import kino as Kn               # noqa: E402
import core as C                 # noqa: E402
import karta as K                 # noqa: E402
from kino import W, H            # noqa: E402

CAPTION_PX = 34

SEA = (24, 42, 48)
LAND_UA = (64, 92, 58)
LAND_OTHER = (58, 72, 52)
BORDER = (224, 214, 176)
CREAM = (236, 226, 196)
ORANGE = (224, 140, 54)

BIGW, BIGH = 3200, 1800
MAPWIN = K.Okno(lon=(17.5, 31.5), lat=(43.8, 52.2), w=BIGW, h=BIGH)
UA_CENTER_LL = (24.6, 48.0)

NEIGHBOR_NAMES = {"Poland": "ПОЛЬШЕ", "Hungary": "ВЕНГРИИ", "Romania": "РУМЫНИИ",
                  "Slovakia": "СЛОВАКИИ", "Moldova": "МОЛДОВЕ", "Ukraine": "УКРАИНЕ"}

ROUTE_LL = [(22.30, 48.62), (22.71, 48.44), (23.59, 48.11), (24.71, 48.33),
            (25.59, 48.14), (25.93, 47.99), (26.00, 47.60)]   # Ужгород-Мукачево-Ив.Франковск-Черновцы (ориентировочно, не картография)


# ───────────────────────── большая карта (кэш, строится один раз)
_BASE = {}


def _country_polys():
    out = []
    for ft in K.feats():
        name = K.name_of(ft)
        for ring in K.rings(ft):
            pts = MAPWIN.pts(ring)
            if len(pts) > 2:
                out.append((name, pts))
    return out


def _ua1_polys_big():
    out = []
    for ft in K.feats_ua1():
        g = K.group_of(ft)
        for ring in K.rings(ft):
            pts = MAPWIN.pts(ring)
            if len(pts) > 2:
                out.append((g, pts))
    return out


def base_map():
    if "im" not in _BASE:
        im = Image.new("RGB", (BIGW, BIGH), SEA)
        d = ImageDraw.Draw(im)
        countries = _country_polys()
        for name, pts in countries:
            fill = LAND_UA if name == "Ukraine" else LAND_OTHER
            d.polygon(pts, fill=fill, outline=BORDER)
        # рельеф: шумовой хилл-шейд, умножаем на landmass
        noise_im = C.noise(BIGW, BIGH, seed=4, scale=2.4)
        noise_arr = np.asarray(noise_im, np.float32) / 255.0
        shade = Image.fromarray(np.clip(128 + (noise_arr - 0.5) * 140, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(3))
        base_arr = np.asarray(im, np.float32)
        sh_arr = np.asarray(shade, np.float32)[:, :, None] / 128.0
        im = Image.fromarray(np.clip(base_arr * sh_arr, 0, 255).astype(np.uint8), "RGB")
        d = ImageDraw.Draw(im)
        for g, pts in _ua1_polys_big():
            d.polygon(pts, outline=(150, 170, 132), width=2)
        rp = MAPWIN.pts(ROUTE_LL)
        d.line(rp, fill=(196, 168, 108), width=5, joint="curve")
        _BASE["im"] = im
        _BASE["countries"] = countries
        _BASE["ua1"] = _ua1_polys_big()
        _BASE["route"] = rp
    return _BASE["im"], _BASE["countries"], _BASE["ua1"], _BASE["route"]


def _cam_center(t, focus=None):
    if focus:
        return focus
    cx = BIGW * 0.5 + math.sin(t * 0.11) * BIGW * 0.14
    cy = BIGH * 0.52 + math.cos(t * 0.08) * BIGH * 0.08
    return cx, cy


def camera_crop(t, zoom=1.0, focus=None, ang=None):
    """вырезает и поворачивает окно BIGW×BIGH -> W×H; zoom>1 — ближе"""
    im, *_ = base_map()
    cw, ch = W / zoom, H / zoom
    cx, cy = _cam_center(t, focus)
    cw = min(cw, BIGW - 4)
    ch = min(ch, BIGH - 4)
    x0 = C.clamp(cx - cw / 2, 0, BIGW - cw)
    y0 = C.clamp(cy - ch / 2, 0, BIGH - ch)
    crop = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
    a = ang if ang is not None else math.sin(t * 0.14) * 2.2
    if abs(a) > 0.1:
        crop = crop.rotate(a, resample=Image.BICUBIC, expand=False)
    return crop.resize((W, H), Image.LANCZOS), (x0, y0, cw, ch)


def world_to_screen(ll, window):
    x0, y0, cw, ch = window
    px, py = MAPWIN.xy(ll[0], ll[1])
    return (px - x0) * W / cw, (py - y0) * H / ch


def vignette_map(img, t):
    img = C.vignette(img, 0.42)
    return C.grain(img, t, 0.02)


# ───────────────────────── карточка-булавка
def pin_card(img, screen_xy, content, label, tt, d, w=520, h=300, accent=CREAM, seed=0):
    k_in = C.seg(tt, 0.0, 0.45)
    k_out = C.seg(tt, max(0.0, d - 0.6), d)
    rise = C.out_back(k_in) * (1 - k_out)
    if rise <= 0.01 and k_out <= 0.0:
        return img
    ang = (CM.Kn._pseudo(seed, 5) - 0.5) * 10
    sx, sy = screen_xy
    ground_y = sy
    card_y = sy - 170 - 220 * rise + 260 * C.out_cubic(k_out)
    scale = 0.3 + 0.7 * C.clamp(rise) * (1 - 0.7 * k_out)
    if scale <= 0.02:
        return img
    cw, ch = int(w * scale), int(h * scale)
    if content is not None:
        thumb = content.resize((cw, int(cw * h / w)), Image.LANCZOS)
        card = Image.new("RGBA", (cw + 16, thumb.size[1] + 16), (14, 14, 14, 235))
        card.paste(thumb.convert("RGBA"), (8, 8))
        dcd = ImageDraw.Draw(card)
        dcd.rectangle([2, 2, card.size[0] - 3, card.size[1] - 3], outline=accent, width=4)
    else:
        card = Image.new("RGBA", (cw, int(ch * 0.5)), (0, 0, 0, 0))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    a_line = int(220 * C.clamp(rise))
    dl.line([(sx, ground_y), (sx, card_y + card.size[1] / 2)], fill=accent + (a_line,), width=3)
    dl.ellipse([sx - 7, ground_y - 7, sx + 7, ground_y + 7], fill=ORANGE + (a_line,))
    card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
    lay.alpha_composite(card, (int(sx - card.size[0] / 2), int(card_y - card.size[1] / 2)))
    if label:
        lbl_a = int(230 * C.clamp(rise) * (1 - k_out))
        if lbl_a > 0:
            tl = C.text_layer([label.upper()], "head_l", 30, (24, 20, 14), sx, card_y + card.size[1] / 2 + 36, "ms", 0.06, a=lbl_a / 255.0)
            pw = max(1, int(C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), label.upper(), C.font("head_l", 30), 0.06)))
            plate = Image.new("RGBA", (pw + 56, 54), accent + (lbl_a,))
            lay.alpha_composite(plate, (int(sx - plate.size[0] / 2), int(card_y + card.size[1] / 2 + 10)))
            lay = C.over(lay, tl)
    return C.over(img, lay).convert("RGB")


def road_sign(img, lines, tt, d, y=H * 0.56, px=46):
    k = C.seg(tt, 0.0, 0.4) * (1 - C.seg(tt, max(0.0, d - 0.5), d))
    if k <= 0:
        return img
    dd = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widest = max(C.text_w(dd, ln.upper(), C.font("head_l", px), 0.04) for ln in lines)
    cw, ch = widest + 110, px * 1.4 * len(lines) + 46
    sign = Image.new("RGBA", (int(cw), int(ch)), CREAM + (int(235 * k),))
    dsg = ImageDraw.Draw(sign)
    dsg.rectangle([4, 4, cw - 5, ch - 5], outline=(30, 26, 18, int(235 * k)), width=5)
    yy = 20
    for ln in lines:
        C.tracked(dsg, cw / 2, yy + px * 0.85, ln.upper(), C.font("head_l", px), (30, 26, 18, int(255 * k)), 0.04, "ms")
        yy += px * 1.4
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    lay.paste(sign, (int(W / 2 - cw / 2), int(y - ch / 2)), sign)
    return C.over(img, lay).convert("RGB")


def _live_base(key, src, p, tt, d):
    return CM.live(("vid", key, src, dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.07),
                                           move=p.get("move", "in"), vzoom=p.get("vzoom", 0.0),
                                           speed=p.get("speed", 1.0))), tt, d)


def _bg_base(bg, tt, d):
    return CM.live(bg, tt, d) if bg else Image.new("RGB", (W, H), (10, 10, 12))


def _pin_xy(t, window, seed):
    jitter_x = (CM.Kn._pseudo(seed, 11) - 0.5) * BIGW * 0.1
    jitter_y = (CM.Kn._pseudo(seed, 12) - 0.5) * BIGH * 0.06
    cx, cy = UA_CENTER_LL
    px, py = MAPWIN.xy(cx, cy)
    px += jitter_x
    py += jitter_y
    x0, y0, cw, ch = window
    return (px - x0) * W / cw, (py - y0) * H / ch


# ───────────────────────── рисовальщики по видам
def draw_vid(tt, d, t, key=None, src=0.0, place=None, sub=None, **p):
    base, window = camera_crop(t, zoom=1.0)
    base = vignette_map(base, t)
    content = _live_base(key, src, p, tt, d)
    seed = int(abs(hash((key, round(src, 1)))) % 97)
    xy = _pin_xy(t, window, seed)
    img = pin_card(base, xy, content, place, tt, d, seed=seed)
    return img


def draw_doc(tt, d, t, bg=None, page=None, place=None, sub=None, box=None, **p):
    base, window = camera_crop(t, zoom=1.15)
    base = vignette_map(base, t)
    try:
        content = Kn.doc_img(page)
    except Exception:
        content = None
    seed = int(abs(hash(page)) % 97) if page else 1
    xy = _pin_xy(t, window, seed)
    img = pin_card(base, xy, content, place or "документ", tt, d, seed=seed)
    return img


def draw_title(tt, d, t, bg=None, name="", sub=None, px=92, **p):
    base, window = camera_crop(t, zoom=0.92)
    base = vignette_map(base, t)
    lines = [name] + ([sub] if sub else [])
    return road_sign(base, lines, tt, d, px=50)


def draw_word(tt, d, t, bg=None, text="", px=150, **p):
    base, window = camera_crop(t, zoom=0.92)
    base = vignette_map(base, t)
    img = road_sign(base, [text], tt, d, px=52)
    # границы, которые называет диктор, — загораются (контур страны оранжевым поверх карты)
    up = text.upper()
    countries = _BASE.get("countries", [])
    hits = [name for name, ru in NEIGHBOR_NAMES.items() if ru in up]
    if hits:
        x0, y0, cw, ch = window
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        a = int(200 * C.seg(tt, 0.1, 0.6))
        for cname, pts in countries:
            if cname in hits:
                scr_pts = [((px_ - x0) * W / cw, (py_ - y0) * H / ch) for px_, py_ in pts]
                dl.polygon(scr_pts, outline=ORANGE + (a,), width=6)
        img = C.over(img, C.done(lay) if lay.size != img.size else lay).convert("RGB")
    return img


def draw_number(tt, d, t, bg=None, value="", top=None, bottom=None, px=220, **p):
    base, window = camera_crop(t, zoom=1.3)
    base = vignette_map(base, t)
    m = re.match(r"(\d+)(.*)", value)
    k = C.seg(tt, 0.05, 1.0)
    shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
    lines = ([top] if top else []) + [shown] + ([bottom] if bottom else [])
    return road_sign(base, lines, tt, d, px=46)


def draw_pechat(tt, d, t, bg=None, text="", year=None, **p):
    base, window = camera_crop(t, zoom=1.08)
    base = vignette_map(base, t)
    lines = [text] + ([str(year)] if year else [])
    return road_sign(base, lines, tt, d, y=H * 0.78, px=42)


def draw_golos_dorozhka(tt, d, t, bg=None, t0=0.0, t1=0.0, gap=None, title=None, **p):
    base, window = camera_crop(t, zoom=1.0)
    base = vignette_map(base, t)
    rp = _BASE.get("route", [])
    env = CM.Kn._voice_env(t0, t1, max(2, len(rp)))
    x0, y0, cw, ch = window
    pts = [((px_ - x0) * W / cw, (py_ - y0) * H / ch) for px_, py_ in rp]
    shown = max(2, int(len(pts) * max(0.4, C.clamp(tt / max(d, 0.1)))))
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    for i in range(shown - 1):
        amp = max(0.1, float(env[min(i, len(env) - 1)]))
        wline = int(5 + amp * 16)
        dl.line([pts[i], pts[i + 1]], fill=ORANGE + (235,), width=wline)
    img = C.over(base, C.done(lay) if lay.size != base.size else lay).convert("RGB")
    if gap and title:
        tt_ = title.strip().upper()
        disp = tt_ if tt_.startswith("[") and tt_.endswith("]") else "[%s]" % tt_
        img = road_sign(img, [disp], tt, d, y=H * 0.2, px=42)
    return img


def draw_narost(tt, d, t, bg_face=None, items=None, k=None, mode=None, **p):
    items = items or []
    base, window = camera_crop(t, zoom=1.1)
    base = vignette_map(base, t)
    content = _bg_base(bg_face, tt, d)
    seed = int(abs(hash(str(bg_face))) % 97)
    xy = _pin_xy(t, window, seed)
    img = pin_card(base, xy, content, None, tt, d, seed=seed, w=460, h=300)
    n = min(k if k is not None else len(items), len(items))
    for i in range(n):
        ti = C.seg(tt, i * 0.5, i * 0.5 + 0.4)
        if ti <= 0:
            continue
        lx = xy[0] + 260 + i * 40
        ly = xy[1] - 260 - i * 46
        img = road_sign(img, [items[i]], tt, d, y=ly if 60 < ly < H - 60 else H * 0.2 + i * 60, px=30)
    return img


def draw_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    groups = set(parts) if parts else {"zakarp", "galich", "bukov", "vostok_yug"}
    k = C.out_cubic(C.seg(tt, 0.1, min(d - 0.1, 2.2)))
    cx, cy = UA_CENTER_LL
    focus = MAPWIN.xy(cx, cy)
    base, window = camera_crop(t, zoom=1.8, focus=focus, ang=0.0)
    base = vignette_map(base, t)
    x0, y0, cw, ch = window
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    a_glow = int(210 * k)
    for g, pts in _BASE.get("ua1", []):
        scr = [((px_ - x0) * W / cw, (py_ - y0) * H / ch) for px_, py_ in pts]
        if g in groups:
            dl.polygon(scr, fill=ORANGE + (int(110 * k),), outline=ORANGE + (a_glow,), width=6)
        else:
            dl.polygon(scr, outline=(150, 170, 132, 140), width=2)
    img = C.over(base, C.done(lay) if lay.size != base.size else lay).convert("RGB")
    if label and len(label.strip()) <= 2:
        img = road_sign(img, [label], tt, d, px=140)
    elif label:
        img = road_sign(img, [label], tt, d, y=H - 90, px=32)
    if date:
        img = road_sign(img, [date], tt, d, y=100, px=28)
    return img


SHOT = {
    "vid": draw_vid, "doc": draw_doc, "title": draw_title, "word": draw_word,
    "number": draw_number, "pechat": draw_pechat, "golos_dorozhka": draw_golos_dorozhka,
    "narost": draw_narost, "karta_ua": draw_karta_ua,
}

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_06")
