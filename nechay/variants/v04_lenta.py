#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 04 «ЛЕНТА ВРЕМЕНИ» (БРИФ-10-ВАРИАНТОВ.md п.4).
Горизонтальный рельс через весь кадр (нижняя треть), по нему едут метки и кадры архива встают на
рельс карточками; рельс и метки всё время в движении (камера едет вдоль ленты). Цитата — бегущий
титр-ползунок вдоль рельса. Палитра: тёмно-синяя ночь, рельс — латунь, метки — белые.
Упрощение при неоднозначности брифа (простейшее прочтение, отмечено координатору): раскадровка
первых 70 с K1 не несёт по каждому плану точных пар «год записи/год события» (это конструкция всего
фильма целиком, не этого окна) — года на рельсе декоративные (тики ленты, не подписанные конкретными
числами), а функцию «предсказано слева / сбылось справа» на этом материале несёт САМ монтаж карточки
по центру рельса (видно, что едем дальше по ленте)."""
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

BRASS = (189, 154, 84)
WHITE = (238, 238, 232)
NAVY_HI = (26, 34, 58)
NAVY_LO = (8, 11, 22)

RAIL_Y = int(H * 0.80)
SPEED = 90.0   # px/с — постоянное движение ленты (камера едет вдоль рельса)

CAPTION_PX = 40   # кегль бегущего титра-ползунка (гейт 3); фраз диктора >=5 слов в первые 70с K1
                  # нет — условие гейта не возникает (см. gates.py); скорость ползунка ограничена
                  # <=2.5 слова/с (см. _ticker)


def _night_bg():
    arr = np.zeros((H, W, 3), np.float32)
    yy = np.mgrid[0:H, 0:1][0].astype(np.float32)
    g = 1.0 - 0.55 * (yy / H)
    arr[:, :, 0] = NAVY_HI[0] * g + NAVY_LO[0] * (1 - g)
    arr[:, :, 1] = NAVY_HI[1] * g + NAVY_LO[1] * (1 - g)
    arr[:, :, 2] = NAVY_HI[2] * g + NAVY_LO[2] * (1 - g)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _rail(base, t):
    im = base.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    d.rectangle([0, RAIL_Y - 5, W, RAIL_Y + 5], fill=BRASS)
    off = (t * SPEED) % 170.0
    x = -170 + off
    while x < W + 170:
        d.line([(x, RAIL_Y - 22), (x, RAIL_Y + 22)], fill=(150, 122, 60), width=4)
        x += 170
    return im


def _card(im_src, w, h):
    card = im_src.resize((w, h), Image.LANCZOS).convert("RGB")
    canvas = Image.new("RGB", (w + 14, h + 14), BRASS)
    canvas.paste(card, (7, 7))
    shadow = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([30, 30, 30 + w + 14, 30 + h + 14], fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", shadow.size, (0, 0, 0, 0))
    out.alpha_composite(shadow)
    out.alpha_composite(canvas.convert("RGBA"), (30 - 7, 30 - 7))
    return out


def _place_card(base, card_rgba, cx, cy_bottom):
    out = base.convert("RGBA")
    x0 = int(cx - card_rgba.width / 2)
    y0 = int(cy_bottom - card_rgba.height)
    out.alpha_composite(card_rgba, (x0, y0))
    return out.convert("RGB")


def _label(im, lines, tt, d, color=WHITE, y=None):
    lines = [x for x in lines if x]
    if not lines:
        return im
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    yy = H * 0.28 if y is None else y
    lay = C.text_layer(lines, "head_l", 34, color, W // 2, yy, anchor="ms", a=k)
    return C.over(im, lay)


def _ticker(text, t, d, px=40, y=RAIL_Y + 60, speed_words=2.2):
    """бегущий титр-ползунок: скорость <= 2.5 слова/с (брифом задано как ограничение читаемости) —
    время полного прохода строки через кадр растягивается по длине фразы, не по кадру."""
    n_words = max(1, len(text.split()))
    dur_needed = max(d, n_words / speed_words)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head_r", int(px * C.SS))
    tw = C.text_w(dd, text, f, 0.04) / C.SS
    x = W - (W + tw) * C.clamp(t / dur_needed)
    C.tracked(dd, x * C.SS, y * C.SS, text, f, WHITE + (255,), 0.04, "ls")
    return C.done(lay)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    fr = CM.live(("vid", key, src, p), tt, d)
    base = _rail(_night_bg(), t)
    cw, ch = int(W * 0.46), int(H * 0.52)
    card = _card(fr, cw, ch)
    out = _place_card(base, card, W / 2, RAIL_Y - 4)
    out = _label(out, [place, sub], tt, d)
    return out


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    page_im = Kn.doc_img(page)
    base = _rail(_night_bg(), t)
    cw = int(W * 0.30)
    ch = int(cw * page_im.size[1] / page_im.size[0])
    card = _card(page_im, cw, ch)
    out = _place_card(base, card, W / 2, RAIL_Y - 4)
    out = _label(out, [place, sub], tt, d)
    return out


def word(tt, d, t, bg, text, px=150, **p):
    base = _rail(_night_bg(), t)
    lay = _ticker(text, tt, d, px=46)
    return C.over(base, lay)


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    base = _rail(_night_bg(), t)
    out = _label(base, [name], tt, d, y=H * 0.40)
    if sub:
        out = _label(out, [sub.upper()], tt, d, color=BRASS, y=H * 0.40 + 54)
    return out


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    base = _rail(_night_bg(), t)
    k = C.clamp(tt / 0.3)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(min(px, 180) * C.SS))
    C.tracked(dd, W / 2 * C.SS, H * 0.40 * C.SS, str(value), f, WHITE + (int(255 * k),), 0.02, "ms")
    out = C.over(base, C.done(lay))
    if top:
        out = _label(out, [top.upper()], tt, d, color=BRASS, y=H * 0.40 + 48)
    return out


def pechat(tt, d, t, bg, text, year=None, **p):
    base = _rail(_night_bg(), t)
    lay = _ticker(text, tt, d, px=42)
    return C.over(base, lay)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    base = _rail(_night_bg(), t)
    n = len(items)
    y0 = H * 0.30
    for i, it in enumerate(items):
        is_last = i == n - 1
        kk = C.clamp(tt / 0.25) if is_last else 1.0
        a = int(255 * (kk if is_last else 0.5))
        px = 46 if is_last else 30
        lay = C.layer()
        dd = ImageDraw.Draw(lay)
        f = C.font("head_l", int(px * C.SS))
        C.tracked(dd, W / 2 * C.SS, (y0 + i * (px + 14)) * C.SS, it.upper(), f, WHITE + (a,), 0.06, "ms")
        base = C.over(base, C.done(lay))
    return base


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    base = _rail(_night_bg(), t)
    out = _label(base, [(title or "ГОЛОС НЕЧАЯ").upper()], tt, d, y=H * 0.36)
    return out


_KUA_NAMES = {"galich": "Галичина", "bukov": "Буковина", "zakarp": "Закарпатье"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    base = _rail(_night_bg(), t)
    txt = " · ".join(_KUA_NAMES.get(x, x).upper() for x in sorted(parts or []))
    out = _label(base, [txt], tt, d, y=H * 0.38)
    out = _label(out, ["РАЗДЕЛ ПО ОБЛАСТЯМ" if mode == "rezhem" else (mode or "")], tt, d, color=BRASS, y=H * 0.38 + 50)
    return out


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_04")
