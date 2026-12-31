#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 04 «ЛЕНТА ВРЕМЕНИ» (БРИФ-10-ВАРИАНТОВ.md п.4 + ДОПОЛНЕНИЕ 31.12 «ПРАВИЛО
МАСШТАБА»). Горизонтальный рельс через весь кадр (нижняя треть), камера едет вдоль рельса
непрерывно; карточка архива на рельсе — ГЛАВНЫЙ элемент кадра, >=60% площади (была ~24% — круг 2);
года/заголовки >=120 px, подписи >=40 px, цитата-ползунок читаемо (<=2.5 слова/с).
Круг 2 (его слово 31.12 00:20): (а) карточка увеличена с 0.46x0.52 экрана до крупной (~0.86x0.70,
~62% площади); (б) текстовые планы (слово/число/печать/голос/карта) стояли на пустом тёмно-синем
поле (>65% пустого фона) — теперь тоже несут карточку с реальным планом раскадровки за текстом,
просто текст поверх; (в) все заголовки подняты до >=120 px, подписи — до >=40 px.
Упрощение при неоднозначности брифа (простейшее прочтение, отмечено координатору): раскадровка
первых 70 с K1 не несёт по каждому плану точных пар «год записи/год события» (это конструкция всего
фильма целиком) — года на рельсе декоративные (тики ленты), а «предсказано слева/сбылось справа»
несёт сам монтаж карточки по центру рельса (видно, что едем дальше по ленте)."""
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

RAIL_Y = int(H * 0.86)
SPEED = 90.0   # px/с — постоянное движение ленты (камера едет вдоль рельса)
CARD_W, CARD_H = 1780, 700   # ~60% площади кадра (правило масштаба: главный элемент >=60%); высота
                             # уже ПОНИЖЕ, чтобы под рельсом (низ карточки у RAIL_Y) оставался
                             # зазор под заголовки сверху кадра (не упираться в карточку)

CAPTION_PX = 150   # кегль заголовков/годов (правило масштаба >=120 px); фраз диктора >=5 слов в
                   # первые 70с K1 нет — условие гейта 3 не возникает (см. gates.py); титр-ползунок
                   # ограничен <=2.5 слова/с (см. _ticker)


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


def _cur_idx(t):
    idx = 0
    for i, t0 in enumerate(CM.CUT_TIMES):
        if t0 <= t:
            idx = i
    return idx


def _nearby_frame(t):
    j = _cur_idx(t)
    when, kind, params = CM.SPEC70[j]
    spec = None
    if kind == "vid":
        spec = ("vid", params["key"], params.get("src", 0.0), params)
    elif params.get("bg"):
        spec = params["bg"]
    elif params.get("bg_face"):
        spec = params["bg_face"]
    if not spec:
        return Image.new("RGB", (W, H), (20, 24, 40))
    try:
        return CM.live(spec, 0.6, 3.0)
    except Exception:
        return Image.new("RGB", (W, H), (20, 24, 40))


def _rail_with_card(frame_im, t):
    """круг 2: текстовые планы тоже несут карточку архива за надписью — навигация по рельсу не
    превращается в пустое синее поле (>35% правило масштаба)."""
    base = _rail(_night_bg(), t)
    card = _card(frame_im, CARD_W, CARD_H)
    return _place_card(base, card, W / 2, RAIL_Y - 4)


CARD_TOP = RAIL_Y - 4 - CARD_H   # верх карточки на рельсе — круг 3 (подпись над лентой и карточкой
                                  # одновременно не помещалась в 96px безопасную зону сверху: 150px
                                  # заголовок + 44px подпись шире отведённой полосы) — заголовок/года
                                  # теперь тёмная плашка-шторка ВНУТРИ верхней части самой карточки
                                  # (общий документальный приём, не отдельная зона над кадром)


def _card_scrim_header(out, lines_main, lines_sub, tt, d, main_px=150, main_color=WHITE, sub_color=BRASS):
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    band_h = 230
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    for yy in range(band_h):
        a = int(170 * k * (1.0 - yy / band_h))
        dd.line([(0, (CARD_TOP + yy) * C.SS), (W * C.SS, (CARD_TOP + yy) * C.SS)], fill=(5, 6, 10, a))
    out = C.over(out, C.done(lay))
    out = _label(out, lines_main, tt, d, color=main_color, y=CARD_TOP + 150, px=main_px)
    if lines_sub:
        out = _label(out, lines_sub, tt, d, color=sub_color, y=CARD_TOP + 200, px=42)
    return out


def _label(im, lines, tt, d, color=WHITE, y=None, px=44):
    lines = [x for x in lines if x]
    if not lines:
        return im
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    yy = H * 0.12 if y is None else y
    lay = C.text_layer(lines, "head_l", px, color, W // 2, yy, anchor="ms", a=k)
    return C.over(im, lay)


def _ticker(text, t, d, px=60, y=RAIL_Y + 70, speed_words=2.2):
    """бегущий титр-ползунок: скорость <= 2.5 слова/с (брифом задано как ограничение читаемости) —
    время полного прохода строки через кадр растягивается по длине фразы, не по кадру; показывается
    строка целиком (не обрезана по словам/буквам — только уезжает за пределы кадра, это и есть
    «ползунок», как задано в брифе для v04)."""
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
    out = _rail_with_card(fr, t)
    out = _label(out, [place, sub], tt, d, y=150)
    return out


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    page_im = Kn.doc_img(page)
    cw, ch = CARD_W, CARD_H
    pw, ph = page_im.size
    cover = C.kb(page_im, C.clamp(tt / max(d, 0.1)), zoom=0.08, cx=0.5, cy=0.3, size=(cw, ch))
    out = _rail_with_card(cover, t)
    out = _label(out, [place, sub], tt, d, y=150)
    return out


def word(tt, d, t, bg, text, px=150, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_frame(t)
    out = _rail_with_card(bgfr, t)
    lay = _ticker(text, tt, d, px=60)
    return C.over(out, lay)


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d)
    out = _rail_with_card(bgfr, t)
    out = _card_scrim_header(out, [name], [sub.upper()] if sub else None, tt, d)
    return out


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_frame(t)
    out = _rail_with_card(bgfr, t)
    out = _card_scrim_header(out, [str(value)], [top.upper()] if top else None, tt, d, main_px=170)
    return out


def pechat(tt, d, t, bg, text, year=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_frame(t)
    out = _rail_with_card(bgfr, t)
    lay = _ticker(text, tt, d, px=56)
    return C.over(out, lay)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg_face), tt, d)
    out = _rail_with_card(bgfr, t)
    n = len(items)
    y0 = H * 0.10
    for i, it in enumerate(items):
        is_last = i == n - 1
        kk = C.clamp(tt / 0.25) if is_last else 1.0
        a = int(255 * (kk if is_last else 0.6))
        px = 130 if is_last else 44
        lay = C.layer()
        dd = ImageDraw.Draw(lay)
        f = C.font("head_l", int(px * C.SS))
        C.tracked(dd, W / 2 * C.SS, (y0 + i * (px + 16)) * C.SS, it.upper(), f, WHITE + (a,), 0.06, "ms")
        out = C.over(out, C.done(lay))
    return out


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    bgfr = CM.bg_frame(dict(bg=bg), tt, d) if bg else _nearby_frame(t)
    out = _rail_with_card(bgfr, t)
    out = _label(out, [(title or "ГОЛОС НЕЧАЯ").upper()], tt, d, y=150, px=64)
    return out


_KUA_NAMES = {"galich": "Галичина", "bukov": "Буковина", "zakarp": "Закарпатье"}


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    out = _rail_with_card(_nearby_frame(t), t)
    txt = " · ".join(_KUA_NAMES.get(x, x).upper() for x in sorted(parts or []))
    out = _card_scrim_header(out, [txt], ["РАЗДЕЛ ПО ОБЛАСТЯМ" if mode == "rezhem" else (mode or "")], tt, d, main_px=120)
    return out


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_04")
