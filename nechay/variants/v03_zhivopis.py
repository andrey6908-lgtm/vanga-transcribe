#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 03 «ЖИВОПИСЬ И ИКОНА» (БРИФ-10-ВАРИАНТОВ.md п.3 + ДОПОЛНЕНИЕ 31.12 «ПРАВИЛО
МАСШТАБА»). Кадр ЦЕЛИКОМ как старая живопись (постеризация+мазок+текстура холста+тёплый тон) —
хроника и документы обработаны НА ВЕСЬ ЭКРАН, золотой оклад — лёгкая виньетка по самому краю (не
рамка, не уменьшает картинку), медленный наезд на «картину», короткий резкий удар ЧИСТОЙ хроники
без обработки, снова живопись. Цитата/подпись — рукописная строка (посимвольное проявление), чёрная
тушь на золоте; текстовые планы (слово/число/печать/голос/карта) тоже стоят на ПИСАННОМ фоне (та же
хроника, painted), а не на пустом листе бумаги — лист бумаги один в один считался бы «пустым
однотонным фоном» по правилу масштаба.
Круг 2 (его слово 31.12 00:20): (а) документ/картина были МЕЛКОЙ карточкой в толстой золотой рамке —
теперь живопись на весь кадр, золото — только контурная виньетка у края; (б) рукописная строка
проявлялась ПРОПОРЦИОНАЛЬНО длине плана — на коротких планах (1-2 с) текст обрывался ОБРЕЗАННЫМ
ровно в момент пробы («РАЗДЕ», «20», «м») — проявление теперь идёт за ФИКСИРОВАННЫЕ 0.4 с независимо
от длины плана, остаток времени строка стоит целиком; (в) все крупные надписи подняты до >=120 px по
высоте прописной, подписи — >=40 px.
Упрощение при неоднозначности брифа (простейшее прочтение, отмечено координатору): «перо пишет
строку» — это посимвольное проявление текста (без построения векторного мазка пера вдоль формы
букв — несоразмерно дороже для 70 с десяти вариантов и не меняет читаемый результат)."""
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

CAPTION_PX = 150   # кегль рукописных заголовков/цитат (правило масштаба: >=120 px по прописной —
                   # на px=150 "serif_i" даёт сравнимую высоту с "head" (см. калибровку координатора);
                   # фраз диктора >=5 слов в первые 70с K1 нет, см. gates.py

REVEAL_T = 0.4   # круг 2: проявление строки ФИКСИРОВАННОЕ время, не доля длины плана (иначе короткие
                 # планы обрывают текст ровно в момент пробы — гейт 7 «нет обрезанных слов»)

_TEX_CACHE = {}


def _canvas_tex(w, h):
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
    tex_im = _canvas_tex(im.size[0], im.size[1])
    tex = (np.asarray(tex_im, np.float32) - 128.0) * 0.07
    arr = np.clip(arr + tex[:, :, None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def _oklad_vignette(im):
    """круг 2: золотой оклад — КОНТУРНАЯ виньетка у самого края (главный элемент остаётся во весь
    кадр, не уменьшается в рамку)."""
    arr = np.asarray(im.convert("RGB"), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    rx = np.abs((xx - W / 2) / (W / 2))
    ry = np.abs((yy - H / 2) / (H / 2))
    r = np.maximum(rx, ry)
    k = np.clip((r - 0.78) / 0.22, 0.0, 1.0) ** 1.4 * 0.6
    gold = np.array(GOLD, np.float32)
    out = arr * (1 - k[:, :, None]) + gold[None, None, :] * k[:, :, None]
    im2 = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    dd = ImageDraw.Draw(im2)
    dd.rectangle([14, 14, W - 15, H - 15], outline=GOLD, width=3)
    return im2


def _push_in(im, tt, d, zoom=0.14, cx=0.5, cy=0.42):
    k = C.clamp(tt / max(d, 0.1))
    return C.kb(im, k, zoom=zoom, cx=cx, cy=cy)


def _raw_window(d):
    lo = d * 0.62
    hi = min(lo + 0.5, d - 0.05)
    return (lo, hi) if lo < hi else (None, None)


def _processed(raw, tt, d):
    lo, hi = _raw_window(d)
    if lo is not None and lo <= tt <= hi:
        return raw   # резкий удар чистой хроники, без обработки
    im = _paint(raw)
    return _push_in(im, tt, d)


def _cur_idx(t):
    idx = 0
    for i, t0 in enumerate(CM.CUT_TIMES):
        if t0 <= t:
            idx = i
    return idx


def _nearby_painted(t):
    """для karta_ua (нет собственного bg) — ближайший живой план той же раскадровки, живопись."""
    j = max(0, min(len(CM.SPEC70) - 1, _cur_idx(t)))
    when, kind, params = CM.SPEC70[j]
    spec = None
    if kind == "vid":
        spec = ("vid", params["key"], params.get("src", 0.0), params)
    elif params.get("bg"):
        spec = params["bg"]
    elif params.get("bg_face"):
        spec = params["bg_face"]
    if not spec:
        return Image.new("RGB", (W, H), (60, 46, 24))
    try:
        fr = CM.live(spec, 0.6, 3.0)
        return _paint(fr)
    except Exception:
        return Image.new("RGB", (W, H), (60, 46, 24))


def _ink_reveal(text, tt, px=56, y=H * 0.5, color=INK, anchor="ms", x=W / 2, delay=0.0):
    prog = C.clamp((tt - delay) / REVEAL_T)
    n = max(1 if prog > 0 else 0, int(round(len(text) * prog)))
    shown = text[:n]
    if not shown:
        return C.done(C.layer())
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
    lay = C.text_layer(lines, "serif_i", 42, GOLD, W // 2, H - 60, anchor="ms", a=k)
    return C.over(im, lay)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    raw = CM.live(("vid", key, src, p), tt, d)
    im = _processed(raw, tt, d)
    im = _oklad_vignette(im)
    im = _ink_caption(im, place, sub, tt, d)
    return im


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    page_im = Kn.doc_img(page)
    pw, ph = page_im.size
    cover = C.kb(page_im, C.clamp(tt / max(d, 0.1)), zoom=0.10, cx=0.5, cy=0.35, size=(W, H))
    base = _oklad_vignette(_paint(cover))
    base = _ink_caption(base, place, sub, tt, d)
    return base


def word(tt, d, t, bg, text, px=150, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_painted(t)
    base = _oklad_vignette(_push_in(_paint(bgfr) if bg else bgfr, tt, d, zoom=0.08))
    lay = _ink_reveal(text, tt, px=140, y=H * 0.52, color=GOLD)
    return C.over(base, lay)


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    base = _oklad_vignette(_push_in(_paint(bgfr), tt, d, zoom=0.05))
    lay = _ink_reveal(name, tt, px=140, y=H - 140, color=GOLD)
    out = C.over(base, lay)
    if sub:
        lay2 = _ink_reveal(sub, tt, px=44, y=H - 80, color=GOLD, delay=0.3)
        out = C.over(out, lay2)
    return out


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_painted(t)
    base = _oklad_vignette(_push_in(_paint(bgfr) if bg else bgfr, tt, d, zoom=0.08))
    lay = _ink_reveal(str(value), tt, px=150, y=H * 0.48, color=GOLD)
    out = C.over(base, lay)
    if top:
        lay2 = _ink_reveal(top, tt, px=42, y=H * 0.48 + 86, color=GOLD, delay=0.25)
        out = C.over(out, lay2)
    return out


def pechat(tt, d, t, bg, text, year=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_painted(t)
    base = _oklad_vignette(_push_in(_paint(bgfr) if bg else bgfr, tt, d, zoom=0.08))
    lay = _ink_reveal(text, tt, px=130, y=H * 0.5, color=GOLD)
    return C.over(base, lay)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg_face), tt, d)
    base = _oklad_vignette(_push_in(_paint(bgfr), tt, d, zoom=0.06))
    n = len(items)
    y0 = H * 0.76
    for i, it in enumerate(items):
        is_last = i == n - 1
        px = 130 if is_last else 44
        lay = _ink_reveal(it, tt if is_last else REVEAL_T + 1, px=px, y=y0 - i * (px + 20),
                           color=GOLD if is_last else (214, 196, 150))
        base = C.over(base, lay)
    return base


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    base = _oklad_vignette(_push_in(_paint(bgfr), tt, d, zoom=0.06))
    label = (title or "ГОЛОС НЕЧАЯ")
    lay = _ink_reveal(label, tt, px=64, y=H * 0.80, color=GOLD)
    base = C.over(base, lay)
    lay2 = C.layer()
    dd = ImageDraw.Draw(lay2)
    k = C.clamp(tt / max(d, 0.1))
    npts = int(60 * k)
    pts = []
    for i in range(max(2, npts)):
        x = W * 0.25 + i * (W * 0.5) / 60.0
        y = H * 0.88 + np.sin(i * 0.5 + t * 2.0) * 18
        pts.append((x * C.SS, y * C.SS))
    if len(pts) > 1:
        dd.line(pts, fill=GOLD + (255,), width=3 * C.SS)
    return C.over(base, C.done(lay2))


_KUA_NAMES = {"galich": "Галичина", "bukov": "Буковина", "zakarp": "Закарпатье"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    base = _oklad_vignette(_push_in(_nearby_painted(t), tt, d, zoom=0.06))
    txt = ", ".join(_KUA_NAMES.get(x, x) for x in sorted(parts or []))
    lay = _ink_reveal(txt, tt, px=120, y=H * 0.46, color=GOLD)
    out = C.over(base, lay)
    sub = "раздел по областям" if mode == "rezhem" else (mode or "")
    lay2 = _ink_reveal(sub, tt, px=40, y=H * 0.46 + 64, color=GOLD, delay=0.3)
    return C.over(out, lay2)


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_03")
