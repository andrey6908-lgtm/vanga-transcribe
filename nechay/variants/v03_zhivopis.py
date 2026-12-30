#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 03 «ЖИВОПИСЬ И ИКОНА» (БРИФ-10-ВАРИАНТОВ.md п.3).
Кадр как старая живопись (постеризация+текстура холста+тёплый золотисто-охряный тон), золотая
рамка-оклад по краю, медленный наезд на «картину», затем короткий резкий удар ЧИСТОЙ хроники без
обработки, и снова живопись. Цитаты/подписи — рукописная строка (имитация пера: буквы проявляются
по порядку), чёрная тушь на золоте.
Упрощение при неоднозначности брифа (простейшее прочтение, отмечено координатору): «перо пишет
строку» — это посимвольное проявление текста по ходу кадра (без построения векторного мазка пера
вдоль формы букв — на 70 с десяти вариантов это несоразмерно дороже и не меняет читаемый результат)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

C = CM.C
Kn = CM.Kn
W, H = CM.W, CM.H

GOLD = (198, 158, 74)
INK = (30, 24, 18)
GOLD_BG_TONE = (214, 178, 96)

CAPTION_PX = 44   # кегль рукописной строки (гейт 3); фраз диктора >=5 слов в первые 70с K1 нет —
                  # условие гейта не возникает (см. gates.py)

_BW = 44


_TEX_CACHE = {}


def _canvas_tex(w, h):
    # круг 2 (full-рендер v03 упал: _paint() вызывается и на карточках документа — размер МЕНЬШЕ
    # полного кадра WxH, не только на фоне во весь экран) — текстура кэшируется по фактическому
    # размеру картинки, а не всегда WxH.
    key = (w, h)
    if key not in _TEX_CACHE:
        _TEX_CACHE[key] = C.noise(w, h, seed=11, scale=max(1.0, 2.4 * w / W))
    return _TEX_CACHE[key]


def _paint(im):
    im = im.filter(ImageFilter.GaussianBlur(1.3))
    im = ImageOps.posterize(im.convert("RGB"), 4)
    arr = np.asarray(im, np.float32)
    g = arr.mean(axis=2, keepdims=True)
    arr = arr * 0.55 + g * 0.45
    tone = np.array([1.06, 0.92, 0.66], np.float32)
    arr = np.clip(arr * tone[None, None, :], 0, 255)
    # круг 1 (проба t=3с показала изображение, целиком съеденное шумом): "128"-центрирование
    # C.noise() верно (0..255, среднее ~127.5), но множитель 9.0 давал размах до +-1140 — холст
    # топил картинку в соль-перец. Текстура должна быть СЛАБОЙ фактурой, не шумом поверх сигнала.
    tex_im = _canvas_tex(im.size[0], im.size[1])
    tex = (np.asarray(tex_im, np.float32) - 128.0) * 0.07
    arr = np.clip(arr + tex[:, :, None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def _oklad(im):
    im = im.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, _BW], fill=GOLD)
    d.rectangle([0, H - _BW - 1, W - 1, H - 1], fill=GOLD)
    d.rectangle([0, 0, _BW, H - 1], fill=GOLD)
    d.rectangle([W - _BW - 1, 0, W - 1, H - 1], fill=GOLD)
    for x in range(_BW, W - _BW, 70):
        d.ellipse([x - 4, 6, x + 4, 14], fill=INK)
        d.ellipse([x - 4, H - _BW + 10, x + 4, H - _BW + 18], fill=INK)
    for y in range(_BW, H - _BW, 70):
        d.ellipse([6, y - 4, 14, y + 4], fill=INK)
        d.ellipse([W - _BW + 10, y - 4, W - _BW + 18, y + 4], fill=INK)
    return im


def _push_in(im, tt, d, zoom=0.14, cx=0.5, cy=0.42):
    k = C.clamp(tt / max(d, 0.1))
    return C.kb(im, k, zoom=zoom, cx=cx, cy=cy)


def _raw_window(d):
    lo = d * 0.62
    hi = min(lo + 0.55, d - 0.05)
    return (lo, hi) if lo < hi else (None, None)


def _processed(raw, tt, d):
    lo, hi = _raw_window(d)
    if lo is not None and lo <= tt <= hi:
        return raw   # резкий удар чистой хроники, без обработки
    im = _paint(raw)
    return _push_in(im, tt, d)


def _gold_bg(seed=7):
    return C.paper(W, H, seed=seed, tone=GOLD_BG_TONE, dark=0.05)


def _ink_reveal(text, progress, px=56, y=H * 0.5, color=INK, anchor="ms", x=W / 2):
    n = max(1, int(round(len(text) * C.clamp(progress * 1.2))))
    shown = text[:n]
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("serif_i", int(px * C.SS))
    C.tracked(dd, x * C.SS, y * C.SS, shown, f, color + (255,), 0.02, anchor)
    return C.done(lay)


def _ink_caption(im, place, sub, tt, d):
    lines = [x for x in (place, sub) if x]
    if not lines:
        return im
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    lay = C.text_layer(lines, "serif_i", 30, GOLD, W // 2, H - _BW - 24, anchor="ms", a=k)
    return C.over(im, lay)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    raw = CM.live(("vid", key, src, p), tt, d)
    im = _processed(raw, tt, d)
    im = _oklad(im)
    im = _ink_caption(im, place, sub, tt, d)
    return im


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    base = _oklad(_push_in(_paint(bgfr), tt, d))
    page_im = Kn.doc_img(page)
    pw, ph = page_im.size
    cardw = int(W * 0.34)
    cardh = int(cardw * ph / pw)
    card = _paint(page_im.resize((cardw, cardh), Image.LANCZOS))
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    card = card.convert("RGBA")
    r, g, b, al = card.split()
    al = al.point(lambda v: int(v * k))
    card = Image.merge("RGBA", (r, g, b, al))
    base = base.convert("RGBA")
    base.alpha_composite(card, (int(W * 0.5 - cardw / 2), int(H * 0.58 - cardh / 2)))
    base = base.convert("RGB")
    base = _ink_caption(base, place, sub, tt, d)
    return base


def word(tt, d, t, bg, text, px=150, **p):
    base = _gold_bg(3)
    k = C.clamp(min(tt / 0.6, 1.0))
    lay = _ink_reveal(text, tt / max(d, 0.1), px=52, y=H * 0.52)
    return C.over(base, lay)


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    base = _oklad(_push_in(_paint(bgfr), tt, d, zoom=0.05))
    lay = _ink_reveal(name, tt / max(d, 0.1), px=58, y=H - _BW - 70, color=GOLD)
    out = C.over(base, lay)
    if sub:
        lay2 = _ink_reveal(sub, max(0.0, tt / max(d, 0.1) - 0.3), px=30, y=H - _BW - 26, color=GOLD)
        out = C.over(out, lay2)
    return out


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    base = _gold_bg(4)
    lay = _ink_reveal(str(value), tt / max(d, 0.1), px=96, y=H * 0.48)
    out = C.over(base, lay)
    if top:
        lay2 = _ink_reveal(top, max(0.0, tt / max(d, 0.1) - 0.25), px=30, y=H * 0.48 + 70)
        out = C.over(out, lay2)
    return out


def pechat(tt, d, t, bg, text, year=None, **p):
    base = _gold_bg(5)
    lay = _ink_reveal(text, tt / max(d, 0.1), px=48, y=H * 0.5)
    return C.over(base, lay)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    base = _gold_bg(6)
    n = len(items)
    y0 = H * 0.70
    for i, it in enumerate(items):
        is_last = i == n - 1
        prog = C.clamp(tt / 0.35) if is_last else 1.0
        px = 50 if is_last else 32
        lay = _ink_reveal(it, prog, px=px, y=y0 - i * (px + 18), color=(INK if is_last else (90, 72, 50)))
        base = C.over(base, lay)
    return base


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    base = _gold_bg(8)
    label = (title or "ГОЛОС НЕЧАЯ")
    lay = _ink_reveal(label, tt / max(d, 0.1), px=36, y=H * 0.4)
    base = C.over(base, lay)
    k = C.clamp(tt / max(d, 0.1))
    lay2 = C.layer()
    dd = ImageDraw.Draw(lay2)
    npts = int(60 * k)
    pts = []
    for i in range(max(2, npts)):
        x = W * 0.25 + i * (W * 0.5) / 60.0
        y = H * 0.6 + np.sin(i * 0.5 + t * 2.0) * 22
        pts.append((x * C.SS, y * C.SS))
    if len(pts) > 1:
        dd.line(pts, fill=INK + (255,), width=3 * C.SS)
    return C.over(base, C.done(lay2))


_KUA_NAMES = {"galich": "Галичина", "bukov": "Буковина", "zakarp": "Закарпатье"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    base = _gold_bg(9)
    txt = ", ".join(_KUA_NAMES.get(x, x) for x in sorted(parts or []))
    lay = _ink_reveal(txt, tt / max(d, 0.1), px=48, y=H * 0.46)
    out = C.over(base, lay)
    sub = "раздел по областям" if mode == "rezhem" else (mode or "")
    lay2 = _ink_reveal(sub, max(0.0, tt / max(d, 0.1) - 0.3), px=28, y=H * 0.52)
    return C.over(out, lay2)


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_03")
