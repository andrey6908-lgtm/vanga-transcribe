#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 01 «КИНО ВО ВЕСЬ КАДР» (БРИФ-10-ВАРИАНТОВ.md п.1).
Хроника/природа/интервью во весь экран, кинокадр 2.39:1 (чёрные полосы — часть кадра), тёплая
кинокоррекция teal-orange, зерно, виньетка. Текст — крупная кинетическая типографика: слово
вылетает, уступает следующему, янтарный акцент (не красный — это цвет «досье», запрещён брифом).
Упрощение при неоднозначности брифа (простейшее прочтение, см. отчёт координатору): «цитата
пророка по словам» — это флэш-типографика по словам из уже готовой раскадровки K1 (word/pechat/
title/number/narost), а не отдельно подгружаемые цитаты вне окна K1 (их тайминга в первых 70 с
K1 в раскадровке нет — SPEC первых 70 с несёт только короткие метки, не цитаты >=5 слов)."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

C = CM.C
Kn = CM.Kn
W, H = CM.W, CM.H

AMBER = (224, 168, 74)

CAPTION_PX = 96   # кегль крупных слов-вспышек (гейт 3); фраз диктора >=5 слов в первые 70с K1 нет
                  # (раскадровка несёт короткие метки) — условие гейта не возникает, см. gates.py


def _finish(im, t):
    im = CM.teal_orange(im, 0.4)
    im = CM.letterbox(im)
    im = CM.vignette(im, 0.35)
    im = CM.grain(im, t, 0.04)
    return im


def _caption(im, place, sub, tt, d):
    lines = [x for x in (place, sub) if x]
    if not lines:
        return im
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    lay = C.text_layer(lines, "head_l", 34, C.WHITE, 110, H - 150, anchor="ls", track=0.04, a=k)
    return C.over(im, lay)


def _fly_word(text, p, px=170, y=H * 0.56, color=AMBER):
    """одно слово кинетической типографики: попадает крупно (out_back), держится, уступает место."""
    p = C.clamp(p)
    scale = 0.7 + 0.3 * C.out_back(min(p / 0.25, 1.0)) if p < 0.25 else 1.0
    a_in = C.clamp(p / 0.12)
    a_out = C.clamp((1.0 - p) / 0.12)
    a = int(255 * min(a_in, a_out, 1.0))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", max(10, int(px * scale * C.SS)))
    dx = (p - 0.5) * 50
    C.tracked(dd, (W / 2 + dx) * C.SS, y * C.SS, text.upper(), f, color + (a,), 0.03, "ms")
    return C.done(lay)


def _words_of(text):
    parts = [w.strip() for w in text.split("·")] if "·" in text else text.split()
    return [w for w in parts if w]


def _flash_phrase(base, t_abs, text, tt, d, px=170):
    words = _words_of(text) or [text]
    n = len(words)
    slot = max(d / n, 0.01)
    idx = min(n - 1, int(tt // slot))
    p_local = (tt - idx * slot) / slot
    lay = _fly_word(words[idx], p_local, px=px)
    return C.over(base, lay)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    im = CM.live(("vid", key, src, p), tt, d)
    im = _finish(im, t)
    im = _caption(im, place, sub, tt, d)
    return im


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d)
    base = _finish(base, t)
    page_im = Kn.doc_img(page)
    pw, ph = page_im.size
    cardw = int(W * 0.5)
    cardh = int(cardw * ph / pw)
    card = page_im.resize((cardw, cardh), Image.LANCZOS)
    if box:
        sx, sy = cardw / 1600.0, cardh / 900.0
        x0, y0, x1, y1 = box
        dd = ImageDraw.Draw(card)
        for wdt in range(6):
            dd.rectangle([x0 * sx - wdt, y0 * sy - wdt, x1 * sx + wdt, y1 * sy + wdt], outline=AMBER)
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    rot_deg = -4 + 6 * C.clamp(tt / max(d, 0.1))
    card_rgba = card.convert("RGBA")
    r, g, b, al = card_rgba.split()
    al = al.point(lambda v: int(v * k))
    card_rgba = Image.merge("RGBA", (r, g, b, al))
    rot = card_rgba.rotate(rot_deg, expand=True, resample=Image.BICUBIC)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cxp, cyp = int(W * 0.5), int(H * 0.42)
    canvas.alpha_composite(rot, (cxp - rot.width // 2, cyp - rot.height // 2))
    out = C.over(base, canvas)
    out = _caption(out, place, sub, tt, d)
    return out


def word(tt, d, t, bg, text, px=150, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d)
    base = _finish(base, t)
    return _flash_phrase(base, t, text, tt, d, px=min(px, 200))


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d)
    base = _finish(base, t)
    k = C.clamp(tt / 0.35)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(px * 1.1 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.46 * C.SS, name, f, AMBER + (a,), 0.04, "ms")
    if sub:
        f2 = C.font("serif_i", int(px * 0.42 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.46 + px * 0.75) * C.SS, sub.upper(), f2, C.WHITE + (a,), 0.18, "ms")
    return C.over(base, C.done(lay))


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d)
    base = _finish(base, t)
    k = C.clamp(tt / 0.3)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(min(px, 180) * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, str(value), f, AMBER + (a,), 0.02, "ms")
    if top:
        f2 = C.font("head_r", int(34 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 60) * C.SS, top.upper(), f2, C.WHITE + (a,), 0.22, "ms")
    return C.over(base, C.done(lay))


def pechat(tt, d, t, bg, text, year=None, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d)
    base = _finish(base, t)
    return _flash_phrase(base, t, text, tt, d, px=130)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    base = CM.bg_frame(dict(bg=bg_face), tt, d)
    base = _finish(base, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H * 0.70
    n = len(items)
    for i, it in enumerate(items):
        is_last = i == n - 1
        kk = C.clamp(tt / 0.25) if is_last else 1.0
        a = int(255 * (kk if is_last else 0.55))
        px = 104 if is_last else 62
        f = C.font("head", int(px * C.SS))
        C.tracked(dd, 110 * C.SS, (y0 - i * px * 1.15) * C.SS, it.upper(), f, AMBER + (a,), 0.02, "ls")
    return C.over(base, C.done(lay))


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d)
    base = _finish(base, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    k = C.clamp(tt / 0.3)
    label = (title or "ГОЛОС НЕЧАЯ").upper()
    f = C.font("head_r", int(40 * C.SS))
    C.tracked(dd, W / 2 * C.SS, (H - 150) * C.SS, label, f, AMBER + (int(255 * k),), 0.3, "ms")
    n = 44
    for i in range(n):
        bx = 110 + i * (W - 220) / n
        bh = 6 + abs(math.sin(t * 9 + i * 0.7)) * 40
        dd.rectangle([bx * C.SS, (H - 110 - bh) * C.SS, (bx + 7) * C.SS, (H - 110 + bh) * C.SS], fill=AMBER + (190,))
    return C.over(base, C.done(lay))


_KUA_NAMES = {"galich": "ГАЛИЧИНА", "bukov": "БУКОВИНА", "zakarp": "ЗАКАРПАТЬЕ"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    # у карты нет собственного живого фона (KUA() не несёт bg) — тёплый градиент вместо «чёрной
    # карты с красным» (запрещено брифом для всех десяти вариантов).
    arr = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    g = 1.0 - 0.3 * (yy / H)
    arr[:, :, 0] = 46 * g * 1.3
    arr[:, :, 1] = 30 * g
    arr[:, :, 2] = 16 * g * 0.6
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    base = _finish(base, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    k = C.clamp(tt / 0.3)
    txt = " · ".join(_KUA_NAMES.get(x, x).upper() for x in sorted(parts or []))
    f = C.font("head", int(60 * C.SS))
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, txt, f, AMBER + (int(255 * k),), 0.08, "ms")
    f2 = C.font("serif_i", int(30 * C.SS))
    sub = "РАЗРЕЗ ПО ОБЛАСТЯМ" if mode == "rezhem" else (mode or "")
    C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 56) * C.SS, sub, f2, C.WHITE + (int(220 * k),), 0.2, "ms")
    return C.over(base, C.done(lay))


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_01")
