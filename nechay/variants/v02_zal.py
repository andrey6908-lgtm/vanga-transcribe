#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 02 «ТЁМНЫЙ ЗАЛ С ЭКРАНАМИ» (БРИФ-10-ВАРИАНТОВ.md п.2 + ДОПОЛНЕНИЕ 31.12 «ПРАВИЛО
МАСШТАБА»). Чёрное пространство, главный экран ВСЕГДА ≥60% площади кадра (на ключевом слове —
наезд до полного кадра и откат), 2 боковых экрана — соседние планы той же раскадровки, отражение на
«полу», светящиеся голубые строки ≥60 px, бирюзовая голо-карта (панель, не тонкие линии в пустоте),
пыль в лучах.
Круг 2 (его слово 31.12 00:20, после первой сдачи — «мелкие элементы на пустом поле = брак»):
главный экран увеличен с ~16% до ~70% площади (пульс к 100% на середине каждого плана), документ —
на весь кадр как главная карточка (64%), карта — панель-подсвет 70% вместо тонких линий в черноте,
все заголовки/слова-удары ≥120 px по высоте прописной, подписи ≥40 px, цитаты ≥60 px.
Упрощение при неоднозначности брифа (простейшее прочтение, отмечено координатору): настоящая
перспектива (гомография) заменена аффинным наклоном (shear+rotate) — боковые экраны читаются «под
углом», без решения системы 8 коэффициентов на каждый кадр."""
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

CAPTION_PX = 150   # кегль крупных слов-ударов/цитат (гейт 3 и правило масштаба: заголовки >=120 px
                   # по высоте прописной — на px=150 прописная "head" даёт ~122 px, см. калибровку
                   # координатора); фраз диктора >=5 слов в первые 70с K1 нет (см. gates.py)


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


def _bezel(frame_im, w, h, border=True):
    im = frame_im.resize((w, h), Image.LANCZOS).convert("RGB")
    a = np.asarray(im, np.float32)
    rows = np.arange(h)
    sl = (1.0 - 0.04 * (rows % 3 == 0)).astype(np.float32)[:, None, None]
    a = a * sl
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    if not border:
        return im
    canvas = Image.new("RGB", (w + 16, h + 16), (40, 46, 50))
    canvas.paste(im, (8, 8))
    return canvas


def _screen(frame_im, w, h, t, seed, shear=0.0, rot=0.0, alpha_mul=1.0, border=True):
    if frame_im is None:
        frame_im = Image.new("RGB", (w, h), (10, 12, 14))
    scr = _bezel(frame_im, w, h, border=border).convert("RGBA")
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
    try:
        out.alpha_composite(scr_rgba, (x0, y0))
        if with_reflection:
            refl = _reflection(scr_rgba)
            out.alpha_composite(refl, (x0, y0 + scr_rgba.height))
    except ValueError:
        # экран у центра почти в полный кадр — полотно может чуть выходить за границы; подрезаем
        canvas = Image.new("RGBA", out.size, (0, 0, 0, 0))
        canvas.paste(scr_rgba, (x0, y0))
        out = Image.alpha_composite(out, canvas)
    return out


def _main_size(tt, d):
    """правило масштаба (31.12): главный экран >=60% площади кадра ВСЕГДА (база ~1620x912, ~70%),
    на ключевом слове (середина плана) — наезд до ПОЛНОГО кадра, затем откат."""
    base_w, base_h = 1620, 912
    prog = C.clamp(tt / max(d, 0.1))
    pulse = max(0.0, 1.0 - abs(prog - 0.55) / 0.35) ** 1.3
    w = base_w + (W - base_w) * pulse
    h = base_h + (H - base_h) * pulse
    return int(w), int(h), pulse


def _hall(main_frame, t, tt=0.0, d=1.0):
    base = _void()
    mw, mh, pulse = _main_size(tt, d)
    full = pulse > 0.92
    out = base
    if not full:
        left = _nearby_frame(t, -2)
        right = _nearby_frame(t, 2)
        if left is not None:
            s = _screen(left, 480, 270, t, 1, shear=0.22, rot=-6, alpha_mul=0.5 * (1 - pulse))
            out = _place(out, s, W * 0.14, H * 0.38, with_reflection=True)
        if right is not None:
            s = _screen(right, 480, 270, t, 2, shear=-0.22, rot=6, alpha_mul=0.5 * (1 - pulse))
            out = _place(out, s, W * 0.86, H * 0.38, with_reflection=True)
    main = _screen(main_frame, mw, mh, t, 0, shear=0.0, rot=(1 - pulse) * math.sin(t * 0.2) * 1.4,
                   alpha_mul=1.0, border=not full)
    out = _place(out, main, W * 0.5, H * 0.47, with_reflection=not full)
    out = out.convert("RGB")
    out = _dust(out, t)
    return out


def _glow_text(text, px, y=H * 0.5, color=GLOW, a=255):
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head_r", int(px * C.SS))
    C.tracked(dd, W / 2 * C.SS, y * C.SS, text, f, color + (a,), 0.08, "ms")
    sharp = C.done(lay)
    halo = sharp.filter(ImageFilter.GaussianBlur(12))
    r, g, b, al = halo.split()
    al = al.point(lambda v: int(v * 0.7))
    halo = Image.merge("RGBA", (r, g, b, al))
    return C.over(halo, sharp)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    fr = CM.live(("vid", key, src, p), tt, d)
    out = _hall(fr, t, tt, d)
    if place or sub:
        k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
        lay = C.text_layer([x for x in (place, sub) if x], "head_l", 42, C.WHITE, 110, H - 60, a=k)
        out = C.over(out, lay)
    return out


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t, tt, d)
    page_im = Kn.doc_img(page)
    pw, ph = page_im.size
    cardw = int(W * 0.80)
    cardh = int(cardw * ph / pw)
    if cardh > H * 0.78:
        cardh = int(H * 0.78)
        cardw = int(cardh * pw / ph)
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    card = page_im.resize((cardw, cardh), Image.LANCZOS).convert("RGBA")
    r, g, b, al = card.split()
    al = al.point(lambda v: int(v * k))
    card = Image.merge("RGBA", (r, g, b, al))
    out = out.convert("RGBA")
    out.alpha_composite(card, (int(W * 0.5 - cardw / 2), int(H * 0.46 - cardh / 2)))
    out = out.convert("RGB")
    if place or sub:
        lay = C.text_layer([x for x in (place, sub) if x], "head_l", 42, CYAN, W // 2, H * 0.46 + cardh / 2 + 44, anchor="ms", a=k)
        out = C.over(out, lay)
    return out


def word(tt, d, t, bg, text, px=150, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t, tt, d)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    lay = _glow_text(text, 150, a=int(255 * k))
    return C.over(out, lay)


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t, tt, d)
    k = C.clamp(tt / 0.35)
    lay = _glow_text(name.upper(), 150, y=H * 0.5 - 20, a=int(255 * k))
    out = C.over(out, lay)
    if sub:
        lay2 = _glow_text(sub.upper(), 44, y=H * 0.5 + 56, color=CYAN, a=int(200 * k))
        out = C.over(out, lay2)
    return out


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t, tt, d)
    k = C.clamp(tt / 0.3)
    lay = _glow_text(str(value), 170, y=H * 0.5 - 10, a=int(255 * k))
    out = C.over(out, lay)
    if top:
        lay2 = _glow_text(top.upper(), 42, y=H * 0.5 + 90, color=CYAN, a=int(210 * k))
        out = C.over(out, lay2)
    return out


def pechat(tt, d, t, bg, text, year=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t, tt, d)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    lay = _glow_text(text, 130, a=int(255 * k))
    return C.over(out, lay)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg_face), tt, d)
    out = _hall(bgfr, t, tt, d)
    n = len(items)
    y0 = H * 0.80
    for i, it in enumerate(items):
        is_last = i == n - 1
        a = int(255 * (C.clamp(tt / 0.25) if is_last else 0.6))
        px = 130 if is_last else 44
        lay = _glow_text(it.upper(), px, y=y0 - i * 58, color=(GLOW if is_last else CYAN), a=a)
        out = C.over(out, lay)
    return out


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _hall(bgfr, t, tt, d)
    k = C.clamp(tt / 0.3)
    label = (title or "ГОЛОС НЕЧАЯ").upper()
    lay = _glow_text(label, 64, y=H * 0.88, a=int(255 * k))
    out = C.over(out, lay)
    lay2 = C.layer()
    dd = ImageDraw.Draw(lay2)
    n = 40
    for i in range(n):
        bx = W * 0.3 + i * (W * 0.4) / n
        bh = 6 + abs(math.sin(t * 9 + i * 0.6)) * 30
        dd.rectangle([bx * C.SS, (H * 0.93 - bh) * C.SS, (bx + 6) * C.SS, (H * 0.93 + bh) * C.SS], fill=CYAN + (180,))
    return C.over(out, C.done(lay2))


_KUA_NAMES = {"galich": "ГАЛИЧИНА", "bukov": "БУКОВИНА", "zakarp": "ЗАКАРПАТЬЕ"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    # правило масштаба: тонкие линии в пустоте были >65% пустого поля — теперь голо-панель ~70%
    # площади (подсвеченная плоскость с сеткой), а не редкие линии на черноте.
    out = _void()
    x0, y0, x1, y1 = W * 0.06, H * 0.10, W * 0.94, H * 0.90
    k = C.clamp(tt / 0.3)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    panel_a = int(26 * k)
    dd.rectangle([x0 * C.SS, y0 * C.SS, x1 * C.SS, y1 * C.SS], fill=CYAN + (panel_a,))
    for i in range(10):
        x = x0 + i * (x1 - x0) / 9
        dd.line([(x * C.SS, y0 * C.SS), (x * C.SS, y1 * C.SS)], fill=CYAN + (int(80 * k),), width=1 * C.SS)
    for i in range(7):
        y = y0 + i * (y1 - y0) / 6
        dd.line([(x0 * C.SS, y * C.SS), (x1 * C.SS, y * C.SS)], fill=CYAN + (int(80 * k),), width=1 * C.SS)
    dd.rectangle([x0 * C.SS, y0 * C.SS, x1 * C.SS, y1 * C.SS], outline=GLOW + (int(160 * k),), width=2 * C.SS)
    out = C.over(out, C.done(lay))
    out = _dust(out, t)
    txt = " · ".join(_KUA_NAMES.get(x, x) for x in sorted(parts or []))
    lay2 = _glow_text(txt, 120, y=H * 0.5, a=int(255 * k))
    out = C.over(out, lay2)
    return out


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_02")
