#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 02 «ТЁМНЫЙ ЗАЛ С ЭКРАНАМИ» (БРИФ-10-ВАРИАНТОВ.md п.2).
Чёрное пространство, 3 экрана под углом (главный — текущий план раскадровки, 2 боковых —
соседние планы той же раскадровки для плотности зала), отражение на «полу», светящиеся голубые
строки, бирюзовая голо-карта, пыль в лучах.
Упрощение при неоднозначности брифа (простейшее прочтение, отмечено координатору): настоящая
перспектива (гомография) заменена аффинным наклоном (shear+rotate) — читается как «экран под
углом», без решения системы 8 коэффициентов на каждый кадр; геометрически не идеальная проекция,
но визуально держит мир «зала», что и требуется."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

C = CM.C
Kn = CM.Kn
W, H = CM.W, CM.H

CYAN = (150, 215, 230)
GLOW = (170, 225, 235)

CAPTION_PX = 56   # кегль светящихся строк (гейт 3); фраз диктора >=5 слов в первые 70с K1 нет —
                  # условие гейта не возникает (см. gates.py)


def _cur_idx(t):
    idx = 0
    for i, t0 in enumerate(CM.CUT_TIMES):
        if t0 <= t:
            idx = i
    return idx


def _nearby_frame(t, shift):
    j = max(0, min(len(CM.SPEC70) - 1, _cur_idx(t) + shift))
    when, kind, params = CM.SPEC70[j]
    spec = None
    if kind == "vid":
        spec = ("vid", params["key"], params.get("src", 0.0), params)
    elif params.get("bg"):
        spec = params["bg"]
    elif params.get("bg_face"):
        spec = params["bg_face"]
    if not spec:
        return None
    try:
        return CM.live(spec, 0.6, 3.0)
    except Exception:
        return None


def _void():
    a = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W * 0.5) / 980.0) ** 2 + ((yy - H * 0.40) / 700.0) ** 2)
    glow = np.clip(1.0 - r, 0.0, 1.0) ** 2.2 * 24.0
    a[:, :, 0] = 5 + glow * 0.55
    a[:, :, 1] = 5 + glow * 0.85
    a[:, :, 2] = 8 + glow * 1.05
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _dust(img, t, n=55, seed=5):
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    for i in range(n):
        phase = (t * 0.045 + (i + seed) / float(n)) % 1.0
        bx = (i * 53 + seed * 17) % W
        by = H - phase * H
        a = int(55 * math.sin(phase * math.pi))
        if a <= 0:
            continue
        r = (1 + (i % 3)) * C.SS
        dd.ellipse([bx * C.SS - r, by * C.SS - r, bx * C.SS + r, by * C.SS + r], fill=(180, 220, 230, a))
    return C.over(img, C.done(lay))


def _bezel(frame_im, w, h):
    """экран с тонкой рамкой и лёгкими сканлайнами."""
    im = frame_im.resize((w, h), Image.LANCZOS).convert("RGB")
    a = np.asarray(im, np.float32)
    rows = np.arange(h)
    sl = (1.0 - 0.05 * (rows % 3 == 0)).astype(np.float32)[:, None, None]
    a = a * sl
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    canvas = Image.new("RGB", (w + 16, h + 16), (40, 46, 50))
    canvas.paste(im, (8, 8))
    return canvas


def _screen(frame_im, w, h, t, seed, shear=0.0, rot=0.0, alpha_mul=1.0):
    if frame_im is None:
        frame_im = Image.new("RGB", (w, h), (10, 12, 14))
    scr = _bezel(frame_im, w, h).convert("RGBA")
    sway = math.sin(t * 0.25 + seed) * 1.6
    scr = scr.rotate(rot + sway, expand=True, resample=Image.BICUBIC)
    if shear:
        sw, sh = scr.size
        scr = scr.transform((int(sw + abs(shear) * sh), sh), Image.AFFINE,
                             (1, shear, (-shear * sh if shear > 0 else 0), 0, 1, 0),
                             resample=Image.BICUBIC)
    if alpha_mul < 1.0:
        r, g, b, al = scr.split()
        al = al.point(lambda v: int(v * alpha_mul))
        scr = Image.merge("RGBA", (r, g, b, al))
    return scr


def _reflection(scr_rgba, alpha_k=0.22):
    flip = scr_rgba.transpose(Image.FLIP_TOP_BOTTOM)
    flip = flip.filter(ImageFilter.GaussianBlur(6))
    r, g, b, al = flip.split()
    al = al.point(lambda v: int(v * alpha_k))
    return Image.merge("RGBA", (r, g, b, al))


def _place(base, scr_rgba, cx, cy, with_reflection=True):
    out = base.convert("RGBA")
    x0, y0 = int(cx - scr_rgba.width / 2), int(cy - scr_rgba.height / 2)
    out.alpha_composite(scr_rgba, (x0, y0))
    if with_reflection:
        refl = _reflection(scr_rgba)
        out.alpha_composite(refl, (x0, y0 + scr_rgba.height))
    return out


def _hall(main_frame, t, zoom_in=None):
    base = _void()
    left = _nearby_frame(t, -2)
    right = _nearby_frame(t, 2)
    out = base
    if left is not None:
        s = _screen(left, 560, 320, t, 1, shear=0.22, rot=-6, alpha_mul=0.55)
        out = _place(out, s, W * 0.17, H * 0.40, with_reflection=True)
    if right is not None:
        s = _screen(right, 560, 320, t, 2, shear=-0.22, rot=6, alpha_mul=0.55)
        out = _place(out, s, W * 0.83, H * 0.40, with_reflection=True)
    k = 1.0 if zoom_in is None else zoom_in
    mw, mh = int(760 * k), int(430 * k)
    main = _screen(main_frame, min(mw, 1860), min(mh, 1040), t, 0, shear=0.0, rot=math.sin(t * 0.2) * 1.0, alpha_mul=1.0)
    out = _place(out, main, W * 0.5, H * 0.46, with_reflection=True)
    out = out.convert("RGB")
    out = _dust(out, t)
    return out


def _glow_text(text, px, y=H * 0.5, color=GLOW, a=255):
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head_r", int(px * C.SS))
    C.tracked(dd, W / 2 * C.SS, y * C.SS, text, f, color + (a,), 0.1, "ms")
    sharp = C.done(lay)
    halo = sharp.filter(ImageFilter.GaussianBlur(12))
    r, g, b, al = halo.split()
    al = al.point(lambda v: int(v * 0.7))
    halo = Image.merge("RGBA", (r, g, b, al))
    return C.over(halo, sharp)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    fr = CM.live(("vid", key, src, p), tt, d)
    zoom = 1.0 + 0.12 * C.clamp(tt / max(d, 0.1))
    out = _hall(fr, t, zoom_in=zoom)
    if place or sub:
        k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
        lay = C.text_layer([x for x in (place, sub) if x], "head_l", 32, C.WHITE, 110, H - 70, a=k)
        out = C.over(out, lay)
    return out


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t)
    page_im = Kn.doc_img(page)
    pw, ph = page_im.size
    cardw, cardh = int(W * 0.30), int(W * 0.30 * ph / pw)
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    card = page_im.resize((cardw, cardh), Image.LANCZOS).convert("RGBA")
    r, g, b, al = card.split()
    al = al.point(lambda v: int(v * k))
    card = Image.merge("RGBA", (r, g, b, al))
    out = out.convert("RGBA")
    out.alpha_composite(card, (int(W * 0.5 - cardw / 2), int(H * 0.72 - cardh / 2)))
    out = out.convert("RGB")
    if place or sub:
        lay = C.text_layer([x for x in (place, sub) if x], "head_l", 30, CYAN, W // 2, H * 0.72 + cardh / 2 + 36, anchor="ms", a=k)
        out = C.over(out, lay)
    return out


def word(tt, d, t, bg, text, px=150, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    lay = _glow_text(text, min(px, 64), a=int(255 * k))
    return C.over(out, lay)


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t)
    k = C.clamp(tt / 0.35)
    lay = _glow_text(name.upper(), 62, y=H * 0.5 - 20, a=int(255 * k))
    out = C.over(out, lay)
    if sub:
        lay2 = _glow_text(sub.upper(), 30, y=H * 0.5 + 40, color=CYAN, a=int(200 * k))
        out = C.over(out, lay2)
    return out


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t)
    k = C.clamp(tt / 0.3)
    lay = _glow_text(str(value), 110, y=H * 0.5 - 10, a=int(255 * k))
    out = C.over(out, lay)
    if top:
        lay2 = _glow_text(top.upper(), 28, y=H * 0.5 + 70, color=CYAN, a=int(210 * k))
        out = C.over(out, lay2)
    return out


def pechat(tt, d, t, bg, text, year=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    lay = _glow_text(text, 48, a=int(255 * k))
    return C.over(out, lay)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg_face), tt, d)
    out = _hall(bgfr, t)
    n = len(items)
    y0 = H * 0.78
    for i, it in enumerate(items):
        is_last = i == n - 1
        a = int(255 * (C.clamp(tt / 0.25) if is_last else 0.5))
        px = 44 if is_last else 30
        lay = _glow_text(it.upper(), px, y=y0 - i * 52, color=(GLOW if is_last else CYAN), a=a)
        out = C.over(out, lay)
    return out


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t)
    k = C.clamp(tt / 0.3)
    label = (title or "ГОЛОС НЕЧАЯ").upper()
    lay = _glow_text(label, 34, y=H * 0.85, a=int(255 * k))
    out = C.over(out, lay)
    lay2 = C.layer()
    dd = ImageDraw.Draw(lay2)
    n = 40
    for i in range(n):
        bx = W * 0.3 + i * (W * 0.4) / n
        bh = 6 + abs(math.sin(t * 9 + i * 0.6)) * 30
        dd.rectangle([bx * C.SS, (H * 0.9 - bh) * C.SS, (bx + 6) * C.SS, (H * 0.9 + bh) * C.SS], fill=CYAN + (180,))
    return C.over(out, C.done(lay2))


_KUA_NAMES = {"galich": "ГАЛИЧИНА", "bukov": "БУКОВИНА", "zakarp": "ЗАКАРПАТЬЕ"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    out = _void()
    out = _dust(out, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    k = C.clamp(tt / 0.3)
    # голо-линии карты: тонкая бирюзовая сетка-контур
    for i in range(9):
        x = W * 0.15 + i * (W * 0.7) / 8
        a = int(60 * k)
        dd.line([(x * C.SS, H * 0.25 * C.SS), (x * C.SS, H * 0.70 * C.SS)], fill=CYAN + (a,), width=1 * C.SS)
    for i in range(6):
        y = H * 0.25 + i * (H * 0.45) / 5
        a = int(60 * k)
        dd.line([(W * 0.15 * C.SS, y * C.SS), (W * 0.85 * C.SS, y * C.SS)], fill=CYAN + (a,), width=1 * C.SS)
    out = C.over(out, C.done(lay))
    txt = " · ".join(_KUA_NAMES.get(x, x) for x in sorted(parts or []))
    lay2 = _glow_text(txt, 46, y=H * 0.5, a=int(255 * k))
    out = C.over(out, lay2)
    return out


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_02")
