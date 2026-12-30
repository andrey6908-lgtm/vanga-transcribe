#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 05 «Сказано / Сбылось — диптих» (БРИФ-10-ВАРИАНТОВ.md, п.5).
Экран всё время рассечён вертикальной линией света: слева — тёплая зернистая «запись» (сказано),
справа — холодная чистая «событие» (сбылось). Линия дрейфует и временами отдаёт весь кадр одной
стороне на 1-2 с, затем возвращается; на документе с parametром plate=(год, год) половины
«схлопываются» в подпись-плашку.

Простое прочтение (раскадровка K1 — один материал на план, не два): обе половины рисуют ОДИН и
тот же живой кадр, но разной грейдировкой (сепия/зерно слева, холодный дуотон без зерна справа) —
это и есть «сказано»/«сбылось» как состояние, а не два разных источника. Та же пара цветов красит
карту, плашки и счётчики."""
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, NECHAY)
sys.path.insert(0, os.path.join(NECHAY, "engine"))

import common as CM           # noqa: E402
import kino as Kn              # noqa: E402
import core as C                # noqa: E402
import fx as FX                  # noqa: E402
from kino import W, H           # noqa: E402

AMBER_LO, AMBER_HI = (18, 13, 8), (255, 221, 164)      # сепия «сказано»
STEEL_LO, STEEL_HI = (6, 11, 15), (198, 224, 232)      # холодный дуотон «сбылось»
LINE_COL = (246, 243, 234)

CAPTION_PX = 44


# ───────────────────────── грейдировка половин
def warm_half(im):
    g = im.convert("L")
    out = ImageOps.colorize(g, black=AMBER_LO, white=AMBER_HI)
    out = Image.blend(im.convert("RGB"), out, 0.68)
    return out


def cool_half(im):
    g = im.convert("L")
    out = ImageOps.colorize(g, black=STEEL_LO, white=STEEL_HI)
    out = Image.blend(im.convert("RGB"), out, 0.62)
    return out


def divider_frac(t):
    """доля ширины кадра, где проходит линия: дрейф + редкие уходы на одну сторону целиком."""
    base = 0.5 + 0.11 * math.sin(t * 0.5)
    cyc = 7.3
    ph = t % cyc
    if ph < 1.5:
        k = C.clamp(1.0 - abs(ph - 0.75) / 0.75)
        k = C.smoother(k)
        side_right = (int(t // cyc) % 2 == 0)   # чередуем, какая сторона съедает экран
        target = 0.965 if side_right else 0.035
        base = base * (1 - k) + target * k
    return C.clamp(base, 0.03, 0.97)


def split_compose(base_img, t, line_w=5):
    left = warm_half(base_img)
    left = C.grain(left, t, 0.045)
    right = cool_half(base_img)
    x = divider_frac(t) * W
    a_left = np.asarray(left.convert("RGB"), np.uint8)
    a_right = np.asarray(right.convert("RGB"), np.uint8)
    xs = np.arange(W)[None, :, None]
    out = np.where(xs < x, a_left, a_right).astype(np.uint8)
    im = Image.fromarray(out, "RGB")
    d = ImageDraw.Draw(im)
    xi = int(C.clamp(x, 2, W - 2))
    d.line([(xi, 0), (xi, H)], fill=LINE_COL, width=line_w)
    d.line([(xi - line_w, 0), (xi - line_w, H)], fill=tuple(int(c * 0.4) for c in LINE_COL), width=2)
    return im


def plate(lines, px, y, color=(246, 243, 234), sub=None, sub_px=28, a=1.0, x=W / 2, kind="head"):
    """тёмная плашка с текстом по центру — читаема на любой половине диптиха."""
    if a <= 0 or not lines:
        return None
    dd = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widest = max(C.text_w(dd, ln.upper(), C.font(kind, px), 0.04) for ln in lines)
    cw = widest + 90
    ch = px * 1.35 * len(lines) + (sub_px * 1.4 if sub else 0) + 40
    card = Image.new("RGBA", (int(cw), int(ch)), (12, 12, 14, int(168 * a)))
    dc = ImageDraw.Draw(card)
    yy = 20
    for ln in lines:
        C.tracked(dc, cw / 2, yy + px * 0.85, ln.upper(), C.font(kind, px), color + (int(255 * a),), 0.04, "ms")
        yy += px * 1.35
    if sub:
        C.tracked(dc, cw / 2, yy + sub_px * 0.8, sub.upper(), C.font("head_l", sub_px), (205, 205, 210, int(230 * a)), 0.14, "ms")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(card, (int(x - cw / 2), int(y - ch / 2)), card)
    return lay


def _live_base(key, src, p, tt, d):
    return CM.live(("vid", key, src, dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.07),
                                           move=p.get("move", "in"), vzoom=p.get("vzoom", 0.0),
                                           speed=p.get("speed", 1.0))), tt, d)


def _bg_base(bg, tt, d):
    return CM.live(bg, tt, d) if bg else Image.new("RGB", (W, H), (10, 10, 12))


# ───────────────────────── рисовальщики по видам
def draw_vid(tt, d, t, key=None, src=0.0, place=None, sub=None, **p):
    base = _live_base(key, src, p, tt, d)
    img = split_compose(base, t)
    lays = []
    if place:
        lays.append(plate([place], 38, H - 110, sub=sub, a=C.seg(tt, 0.15, 0.6), kind="head_r"))
    return C.over(img, *lays).convert("RGB")


def draw_doc(tt, d, t, bg=None, page=None, place=None, sub=None, box=None, plate=None, **p):
    base = _bg_base(bg, tt, d)
    img = split_compose(base, t)
    k_in = C.seg(tt, 0.0, 0.5)
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = None
    lays = []
    if im is not None:
        w, h = im.size
        ph = int(H * 0.56)
        pw = int(w * ph / h)
        card = im.resize((pw, ph), Image.LANCZOS).convert("RGBA")
        y0 = int(H * 0.5 - ph / 2 + H * 0.8 * (1 - C.out_cubic(k_in)))
        x0 = int(W / 2 - pw / 2)
        sh, pad = C.shadow_box(card.size, 24, 160)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(sh, (x0 - pad, y0 - pad))
        lay.alpha_composite(card, (x0, y0))
        lays.append(lay)
    if place:
        lays.append(globals()["plate"]([place], 32, H - 90, sub=sub, a=C.seg(tt, 0.3, 0.8), kind="head_r"))
    if plate:
        kpl = C.seg(tt, 0.45, 0.85)
        if kpl > 0:
            lays.append(FX.skazano_sbylos(kpl, left=plate[0], right=plate[1], y=H * 0.14, px=46, gap=220))
    return C.over(img, *lays).convert("RGB")


def draw_title(tt, d, t, bg=None, name="", sub=None, px=92, **p):
    base = _bg_base(bg, tt, d)
    img = split_compose(base, t)
    k = C.seg(tt, 0.0, 0.6)
    lays = [plate([name], 48, H * 0.5, sub=sub, a=k, kind="serif_b")]
    return C.over(img, *lays).convert("RGB")


def draw_word(tt, d, t, bg=None, text="", px=150, **p):
    base = _bg_base(bg, tt, d)
    img = split_compose(base, t)
    k = C.seg(tt, 0.05, 0.6)
    px_show = max(44, min(64, int(900 / max(6, len(text)))))
    lays = [plate([text], px_show, H * 0.56, a=k)]
    return C.over(img, *lays).convert("RGB")


def draw_number(tt, d, t, bg=None, value="", top=None, bottom=None, px=220, **p):
    base = _bg_base(bg, tt, d)
    img = split_compose(base, t)
    k = C.seg(tt, 0.05, 1.0)
    m = re.match(r"(\d+)(.*)", value)
    shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
    lines = ([top] if top else []) + [shown] + ([bottom] if bottom else [])
    lays = [plate(lines, 56, H * 0.5, a=C.seg(tt, 0.0, 0.3), kind="serif_b")]
    return C.over(img, *lays).convert("RGB")


def draw_pechat(tt, d, t, bg=None, text="", year=None, **p):
    base = _bg_base(bg, tt, d)
    img = split_compose(base, t)
    k = C.seg(tt, 0.0, 0.25)
    px_punch = int(42 * (1.0 + 0.35 * (1 - C.out_back(min(1.0, k)))))
    lay = plate([text] + ([str(year)] if year else []), px_punch, H * 0.78, a=C.clamp(k * 3), kind="head")
    return C.over(img, lay).convert("RGB")


def draw_golos_dorozhka(tt, d, t, bg=None, t0=0.0, t1=0.0, gap=None, title=None, **p):
    base = _bg_base(bg, tt, d)
    img = split_compose(base, t)
    n = 150
    env = CM.Kn._voice_env(t0, t1, n)
    shown = max(2, int(n * max(0.4, C.clamp(tt / max(d, 0.1)))))
    y = H - 150
    xs = np.linspace(W * 0.08, W * 0.92, n)
    top_pts, bot_pts = [], []
    for i in range(shown):
        h = max(0.08, float(env[i])) * 90
        top_pts.append((xs[i], y - h))
        bot_pts.append((xs[i], y + h))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)
    if len(top_pts) >= 2:
        mid = len(top_pts) // 2
        dd.line(top_pts[:mid + 1], fill=AMBER_HI + (235,), width=5)
        dd.line(bot_pts[:mid + 1], fill=AMBER_HI + (235,), width=5)
        dd.line(top_pts[mid:], fill=STEEL_HI + (235,), width=5)
        dd.line(bot_pts[mid:], fill=STEEL_HI + (235,), width=5)
    lays = [lay]
    if gap and title:
        tt_ = title.strip().upper()
        disp = tt_ if tt_.startswith("[") and tt_.endswith("]") else "[%s]" % tt_
        lays.append(plate([disp], 44, y - 150, a=0.9))
    return C.over(img, *lays).convert("RGB")


def draw_narost(tt, d, t, bg_face=None, items=None, k=None, mode=None, **p):
    items = items or []
    base = _bg_base(bg_face, tt, d)
    img = split_compose(base, t)
    n = min(k if k is not None else len(items), len(items))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    step = d / max(n, 1)
    cxc, cyc = W * 0.5, H * 0.46
    for i in range(n):
        ti = C.seg(tt, i * step * 0.5, i * step * 0.5 + 0.4)
        if ti <= 0:
            continue
        warm = (i % 2 == 0)
        col = AMBER_HI if warm else STEEL_HI
        spread = 210 + 110 * (i / max(1, n - 1))
        rx = (CM.Kn._pseudo(i, 1) - 0.5) * 2 * spread
        ry = (CM.Kn._pseudo(i, 2) - 0.5) * 2 * spread * 0.7
        ang = (CM.Kn._pseudo(i, 3) - 0.5) * 24
        card = Image.new("RGBA", (560, 84), (14, 14, 16, int(220 * ti)))
        cdd = ImageDraw.Draw(card)
        cdd.rectangle([2, 2, 557, 81], outline=col + (int(255 * ti),), width=3)
        txt = items[i].upper()
        C.tracked(cdd, 18, 52, txt, C.font("head_l", 34), col + (int(255 * ti),), 0.02)
        card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
        lay.paste(card, (int(cxc + rx - card.size[0] / 2), int(cyc + ry - card.size[1] / 2)), card)
    return C.over(img, lay).convert("RGB")


def draw_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    groups = set(parts) if parts else {"zakarp", "galich", "bukov", "vostok_yug"}
    k = C.out_cubic(C.seg(tt, 0.1, min(d - 0.1, 2.2)))
    im = Image.new("RGB", (W, H), (20, 24, 26))
    dd = ImageDraw.Draw(im)
    cx_all, cy_all = W * 0.52, H * 0.5
    for g, pts in CM.Kn._ua1_polys():
        cx = sum(p_[0] for p_ in pts) / len(pts)
        cy = sum(p_[1] for p_ in pts) / len(pts)
        warm = cx < cx_all
        base_col = AMBER_HI if warm else STEEL_HI
        if g in groups:
            amp = 110.0 * k
            vx, vy = cx - cx_all, cy - cy_all
            n_ = math.hypot(vx, vy) or 1.0
            off = (vx / n_ * amp, vy / n_ * amp)
            pts2 = [(x_ + off[0], y_ + off[1]) for x_, y_ in pts]
            dd.polygon(pts2, fill=tuple(int(c * 0.9) for c in base_col), outline=(246, 243, 234))
        else:
            dd.polygon(pts, fill=tuple(int(c * 0.25) for c in base_col), outline=(90, 90, 92))
    xi = int(W * divider_frac(t))
    dd.line([(xi, 0), (xi, H)], fill=LINE_COL, width=5)
    img = C.vignette(im, 0.3)
    lays = []
    if label and len(label.strip()) <= 2:
        lays.append(plate([label.upper()], 140, H / 2, a=C.seg(tt, 0.2, 0.7), kind="serif_b"))
    elif label:
        lays.append(plate([label.upper()], 30, H - 70, a=C.seg(tt, 0.2, 0.7), kind="head_l"))
    if date:
        lays.append(plate([date.upper()], 30, 90, a=C.seg(tt, 0.05, 0.5), kind="head_l"))
    return C.over(img, *lays).convert("RGB")


SHOT = {
    "vid": draw_vid, "doc": draw_doc, "title": draw_title, "word": draw_word,
    "number": draw_number, "pechat": draw_pechat, "golos_dorozhka": draw_golos_dorozhka,
    "narost": draw_narost, "karta_ua": draw_karta_ua,
}

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_05")
