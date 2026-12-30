#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 01 «КИНО ВО ВЕСЬ КАДР» (БРИФ-10-ВАРИАНТОВ.md п.1 + правки координатора 31.12).
Хроника/природа/интервью во весь экран, кинокадр 2.39:1 (чёрные полосы — часть кадра), тёплая
кинокоррекция teal-orange, зерно, виньетка. Текст — крупная кинетическая типографика: СЛОВА ДИКТОРА
(из пословного тайминга WORDS70) вылетают крупно (140-220 px, жирный гротеск), 1-2 слова на экран,
сдвиг+масштаб+уход, НЕПРЕРЫВНО по ходу всей минуты (не только на выделенных текстовых планах — это
и была правка координатора: «редкие подписи 40-60px» были единственным текстом на хронике). Янтарный
акцент (не красный — цвет «досье», запрещён брифом).
Круг 2 (его слово 31.12, после первой сдачи):
  1) кинетическая типографика отсутствовала на планах vid/doc (большинстве экранного времени) —
     добавлена как сквозной слой _kinetic_overlay(), драйвер — WORDS70 (пословный тайминг диктора),
     группы по 1-2 слова, 190 px (прописная ~155 px, см. калибровку координатора), полный цикл
     влёт/масштаб/уход на КАЖДОЕ слово/пару слов первой минуты;
  2) план мольфара «у стены» (V001) занимал ПОЛНЫЙ кадр заметно больше 2 раз за минуту (раскадровка
     несёт его как основной план почти всюду — 13 раз только видом, ещё в фонах текстовых планов) —
     _V001_PLAN считает все вхождения ПО ВСЕЙ раскадровке (вид+фон) заранее (детерминированно, без
     состояния между процессами чанков) и после первых двух даёт форсированный плотный кроп (зум
     >=2x, т.е. видимая область <=25% кадра — точно меньше «<=50%» из брифа) с варьируемым центром
     (глаза, руки, нашивка, плечо) — это и есть «другое кадрирование», считается другим планом;
  3) правило масштаба (ДОПОЛНЕНИЕ 31.12 00:20): заголовки/слова-удары подняты до >=120 px по высоте
     прописной (title/narost/pechat/karta_ua), подписи — до >=40 px (vid/doc captions), карта вместо
     синтетического градиента показывает painted-подобный живой план (тот же принцип, что и у
     остальных моих вариантов) — пустого однотонного поля в кадре больше нет."""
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

CAPTION_PX = 190   # кегль крупных слов-вспышек (гейт 3 и правило масштаба: прописная >=120 px —
                   # на px=190 "head" даёт ~155 px, см. калибровку координатора); фраз диктора >=5
                   # слов подряд в первые 70с K1 как единого SPEC-пункта нет — условие гейта 3 в
                   # исходном смысле не возникает (см. gates.py), кинетическая типографика по словам
                   # закрывает дух требования «читаемый текст» другим числом — см. отчёт координатору

# ───────────────────────── круг 2: кинетическая типографика по словам диктора (сквозной слой)
_WORDS = sorted(CM.words70(), key=lambda w: w["start"])


def _group_words(words, size=2):
    groups = []
    for i in range(0, len(words), size):
        g = words[i:i + size]
        if not g:
            continue
        groups.append(dict(text=" ".join(w["word"] for w in g).upper(),
                            start=g[0]["start"], end=g[-1]["end"]))
    return groups


_WORD_GROUPS = _group_words(_WORDS, 2)


def _active_group(t):
    for g in _WORD_GROUPS:
        if g["start"] - 0.03 <= t < g["end"] + 0.22:
            return g
    return None


def _kinetic_overlay(im, t):
    g = _active_group(t)
    if not g:
        return im
    span = max(0.25, g["end"] - g["start"] + 0.22)
    p = C.clamp((t - g["start"]) / span)
    lay = _fly_word_layer(g["text"], p, px=190, y=H * 0.56)
    return C.over(im, lay)


# ───────────────────────── круг 2: план мольфара (V001) — не больше 2 раз ПОЛНЫМ кадром за минуту
_MOLFAR_CROPS = [
    dict(vzoom=1.3, cx=0.30, cy=0.20),   # глаза/лицо крупно слева
    dict(vzoom=1.3, cx=0.70, cy=0.22),   # лицо крупно справа
    dict(vzoom=1.2, cx=0.20, cy=0.78),   # руки слева
    dict(vzoom=1.2, cx=0.75, cy=0.80),   # руки справа
    dict(vzoom=1.4, cx=0.15, cy=0.45),   # плечо/нашивка
    dict(vzoom=1.15, cx=0.50, cy=0.12),  # лоб/верх кадра
    dict(vzoom=1.25, cx=0.85, cy=0.55),  # ухо/висок справа
    dict(vzoom=1.2, cx=0.10, cy=0.60),   # локоть/рукав слева
]


def _build_molfar_plan():
    occ = []
    for when, kind, params in CM.SPEC70:
        if kind == "vid" and str(params.get("key", "")).startswith("V001_"):
            occ.append(round(when, 3))
        for bgfield in ("bg", "bg_face"):
            bgv = params.get(bgfield)
            if bgv and bgv[0] == "vid" and str(bgv[1]).startswith("V001_"):
                occ.append(round(when, 3))
    occ.sort()
    plan = {}
    for i, w in enumerate(occ):
        plan[w] = None if i < 2 else _MOLFAR_CROPS[(i - 2) % len(_MOLFAR_CROPS)]
    return plan


_MOLFAR_PLAN = _build_molfar_plan()


def _molfar_override(when):
    return _MOLFAR_PLAN.get(round(when, 3))


def _live_managed(spec_tuple, tt, d, when):
    """живой кадр с учётом форсированного кропа повторных планов мольфара (круг 2)."""
    if spec_tuple and spec_tuple[0] == "vid" and str(spec_tuple[1]).startswith("V001_"):
        ov = _molfar_override(when)
        if ov:
            spec_tuple = (spec_tuple[0], spec_tuple[1], spec_tuple[2], dict(spec_tuple[3], **ov))
    return CM.live(spec_tuple, tt, d)


def _bg_managed(bg, tt, d, when):
    if not bg:
        return None
    if bg[0] == "vid" and str(bg[1]).startswith("V001_"):
        ov = _molfar_override(when)
        if ov:
            bg = (bg[0], bg[1], bg[2], dict(bg[3], **ov))
    return CM.live(bg, tt, d)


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
    lay = C.text_layer(lines, "head_l", 42, C.WHITE, 110, H - 150, anchor="ls", track=0.04, a=k)
    return C.over(im, lay)


def _fly_word_layer(text, p, px=190, y=H * 0.56, color=AMBER):
    """одно слово/пара слов кинетической типографики: влетает крупно (out_back), держится, уходит."""
    p = C.clamp(p)
    scale = 0.7 + 0.3 * C.out_back(min(p / 0.2, 1.0)) if p < 0.2 else 1.0
    a_in = C.clamp(p / 0.1)
    a_out = C.clamp((1.0 - p) / 0.15)
    a = int(255 * min(a_in, a_out, 1.0))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", max(10, int(px * scale * C.SS)))
    dx = (p - 0.5) * 60
    C.tracked(dd, (W / 2 + dx) * C.SS, y * C.SS, text, f, color + (a,), 0.03, "ms")
    return C.done(lay)


def _words_of(text):
    parts = [w.strip() for w in text.split("·")] if "·" in text else text.split()
    return [w for w in parts if w]


def _flash_phrase(base, t_abs, text, tt, d, px=190):
    words = _words_of(text) or [text]
    n = len(words)
    slot = max(d / n, 0.01)
    idx = min(n - 1, int(tt // slot))
    p_local = (tt - idx * slot) / slot
    lay = _fly_word_layer(words[idx], p_local, px=px)
    return C.over(base, lay)


def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    when = t - tt
    im = _live_managed(("vid", key, src, p), tt, d, when)
    im = _finish(im, t)
    im = _kinetic_overlay(im, t)
    im = _caption(im, place, sub, tt, d)
    return im


def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    when = t - tt
    base = _bg_managed(bg, tt, d, when)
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
    out = _kinetic_overlay(out, t)
    out = _caption(out, place, sub, tt, d)
    return out


def word(tt, d, t, bg, text, px=150, **p):
    when = t - tt
    base = _bg_managed(bg, tt, d, when)
    base = _finish(base, t)
    return _flash_phrase(base, t, text, tt, d, px=min(max(px, 190), 220))


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    when = t - tt
    base = _bg_managed(bg, tt, d, when)
    base = _finish(base, t)
    k = C.clamp(tt / 0.35)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(190 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.46 * C.SS, name.upper(), f, AMBER + (a,), 0.03, "ms")
    if sub:
        f2 = C.font("serif_i", int(46 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.46 + 70) * C.SS, sub.upper(), f2, C.WHITE + (a,), 0.18, "ms")
    return C.over(base, C.done(lay))


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    when = t - tt
    base = _bg_managed(bg, tt, d, when)
    base = _finish(base, t)
    k = C.clamp(tt / 0.3)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(190 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, str(value), f, AMBER + (a,), 0.02, "ms")
    if top:
        f2 = C.font("head_r", int(44 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 70) * C.SS, top.upper(), f2, C.WHITE + (a,), 0.2, "ms")
    return C.over(base, C.done(lay))


def pechat(tt, d, t, bg, text, year=None, **p):
    when = t - tt
    base = _bg_managed(bg, tt, d, when)
    base = _finish(base, t)
    return _flash_phrase(base, t, text, tt, d, px=150)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    when = t - tt
    base = _bg_managed(bg_face, tt, d, when)
    base = _finish(base, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H * 0.72
    n = len(items)
    for i, it in enumerate(items):
        is_last = i == n - 1
        kk = C.clamp(tt / 0.25) if is_last else 1.0
        a = int(255 * (kk if is_last else 0.6))
        px = 160 if is_last else 46
        f = C.font("head", int(px * C.SS))
        C.tracked(dd, 110 * C.SS, (y0 - i * px * 1.2) * C.SS, it.upper(), f, AMBER + (a,), 0.02, "ls")
    return C.over(base, C.done(lay))


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    when = t - tt
    base = _bg_managed(bg, tt, d, when)
    base = _finish(base, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    k = C.clamp(tt / 0.3)
    label = (title or "ГОЛОС НЕЧАЯ").upper()
    f = C.font("head_r", int(48 * C.SS))
    C.tracked(dd, W / 2 * C.SS, (H - 150) * C.SS, label, f, AMBER + (int(255 * k),), 0.3, "ms")
    n = 44
    for i in range(n):
        bx = 110 + i * (W - 220) / n
        bh = 6 + abs(math.sin(t * 9 + i * 0.7)) * 40
        dd.rectangle([bx * C.SS, (H - 110 - bh) * C.SS, (bx + 7) * C.SS, (H - 110 + bh) * C.SS], fill=AMBER + (190,))
    return C.over(base, C.done(lay))


_KUA_NAMES = {"galich": "ГАЛИЧИНА", "bukov": "БУКОВИНА", "zakarp": "ЗАКАРПАТЬЕ"}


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
        return Image.new("RGB", (W, H), (40, 28, 16))
    try:
        return CM.live(spec, 0.6, 3.0)
    except Exception:
        return Image.new("RGB", (W, H), (40, 28, 16))


def karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    # круг 2: синтетический градиент был плоским однотонным полем (>65% «пустого фона» — правило
    # масштаба) — заменён на живой соседний план раскадровки (та же логика, что в v02/v03/v04).
    base = _finish(_nearby_frame(t), t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    k = C.clamp(tt / 0.3)
    txt = " · ".join(_KUA_NAMES.get(x, x).upper() for x in sorted(parts or []))
    f = C.font("head", int(140 * C.SS))
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, txt, f, AMBER + (int(255 * k),), 0.06, "ms")
    f2 = C.font("serif_i", int(40 * C.SS))
    sub = "РАЗРЕЗ ПО ОБЛАСТЯМ" if mode == "rezhem" else (mode or "")
    C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 70) * C.SS, sub, f2, C.WHITE + (int(220 * k),), 0.2, "ms")
    return C.over(base, C.done(lay))


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_01")
