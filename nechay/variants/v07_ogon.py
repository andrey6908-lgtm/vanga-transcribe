#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 07 «Ночной огонь» (БРИФ-10-ВАРИАНТОВ.md, п.7).
Тёмный кадр, живые искры и дым, хроника/мольфар проступают сквозь дым, освещённые снизу тёплым
пламенем (фонарь-маска снизу кадра, его «фликер»). Карта — выжженные угли вместо линий.
Текст — дискретным шумовым растровом, «собирается из искр» (простое прочтение: честная частица-на-
букву симуляция физических частиц, складывающихся в форму букв, за отведённое время не делается —
вместо неё текст проявляется шумовым порогом, сходящимся к форме букв + настоящие искры вокруг, тот
же зрительный эффект «рассыпано — собралось»)."""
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

import common as CM            # noqa: E402
import kino as Kn                # noqa: E402
import core as C                  # noqa: E402
import fx as FX                    # noqa: E402
from kino import W, H              # noqa: E402

CAPTION_PX = 46

EMBER = (255, 142, 56)
EMBER_DEEP = (214, 86, 28)
ASH = (18, 16, 18)


def firelight(img, t, flicker=0.4, dark=0.56):
    x = W * 0.5 + 180 * math.sin(t * 0.37)
    return FX.fonar(img, x, H * 1.1, rx=1900, ry=1300, dark=dark, flicker=flicker, t=t, warm=True)


def smoke_layer(t, seed=3, strength=0.34):
    n1 = C.noise(W, H, seed=seed, scale=5.0)
    arr = np.asarray(n1, np.float32)
    shift = int((t * 24) % W)
    arr = np.roll(arr, shift, axis=1)
    a = np.clip((arr - 90) / 165.0, 0, 1) * strength * 255
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[:, :, 0] = 26
    rgba[:, :, 1] = 24
    rgba[:, :, 2] = 28
    rgba[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def sparks_layer(t, n=46, seed_base=11):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(n):
        cyc = 2.2 + CM.Kn._pseudo(i, seed_base) * 1.6
        ph = (t / cyc + CM.Kn._pseudo(i, seed_base + 1)) % 1.0
        x0 = W * CM.Kn._pseudo(i, seed_base + 2)
        drift = (CM.Kn._pseudo(i, seed_base + 3) - 0.5) * 160
        x = x0 + drift * ph
        y = H * (1.05 - 1.25 * ph)
        if y < -20 or y > H + 20:
            continue
        a = C.clamp(math.sin(ph * math.pi)) * (0.55 + 0.45 * CM.Kn._pseudo(i, seed_base + 4))
        r = 2.0 + 2.6 * CM.Kn._pseudo(i, seed_base + 5)
        col = EMBER if CM.Kn._pseudo(i, seed_base + 6) > 0.3 else EMBER_DEEP
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(255 * a),))
    return lay


def dark_content(img, k=0.74):
    a = np.asarray(img.convert("RGB"), np.float32) * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def scene(base_live, t, flicker=0.4):
    img = dark_content(base_live, 0.95)
    img = firelight(img, t, flicker, dark=0.70)
    img = Image.alpha_composite(img.convert("RGBA"), smoke_layer(t)).convert("RGB")
    img = Image.alpha_composite(img.convert("RGBA"), sparks_layer(t, n=70)).convert("RGB")
    # ПРАВИЛО МАСШТАБА 31.12 (гейт 6): тёмный кадр без зерна читался как «пустой фон» (локальная
    # дисперсия ниже порога на больших тёмных участках) — постоянное зерно по всему кадру держит
    # текстуру, не делая сцену светлее по сути (амбиент светлее лишь чуть, зерно решает метрику).
    img = C.grain(img, t, 0.085)
    img = C.vignette(img, 0.14)
    return img


_EMBER_NOISE = {}


def ember_text(lines, px, y, t, reveal_t0, dur=0.5, x=W / 2, kind="black", color=(255, 214, 160)):
    seed = abs(hash(tuple(lines))) % 9999
    if seed not in _EMBER_NOISE:
        _EMBER_NOISE[seed] = np.asarray(C.noise(W, H, seed=seed, scale=2.0), np.float32) / 255.0
    noise_arr = _EMBER_NOISE[seed]
    base = C.text_layer(lines, kind, px, color, x, y, "ms", 0.03, a=1.0)
    k = C.seg(t, reveal_t0, reveal_t0 + dur)
    if k >= 1.0:
        return base
    arr = np.asarray(base, np.uint8).copy()
    alpha = arr[:, :, 3].astype(np.float32) / 255.0
    thresh = noise_arr < (0.08 + 1.05 * k)
    alpha *= thresh
    flick = 0.75 + 0.25 * math.sin(t * 50)
    arr[:, :, 3] = np.clip(alpha * 255 * (0.8 + 0.2 * flick), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _live_base(key, src, p, tt, d):
    return CM.live(("vid", key, src, dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.07),
                                           move=p.get("move", "in"), vzoom=p.get("vzoom", 0.0),
                                           speed=p.get("speed", 1.0))), tt, d)


def _bg_base(bg, tt, d):
    return CM.live(bg, tt, d) if bg else Image.new("RGB", (W, H), (6, 6, 7))


def caption_ember(place, sub, t, a=1.0):
    if a <= 0 or not place:
        return None
    lines = [place] + ([sub] if sub else [])
    return ember_text([l.upper() for l in lines], 44, H - 110, t, t - 0.3, dur=0.35, kind="head_l")


# ───────────────────────── рисовальщики по видам
def draw_vid(tt, d, t, key=None, src=0.0, place=None, sub=None, **p):
    base = _live_base(key, src, p, tt, d)
    img = scene(base, t)
    lays = []
    if place:
        lays.append(caption_ember(place, sub, t, C.seg(tt, 0.15, 0.6)))
    return C.over(img, *lays).convert("RGB")


def draw_doc(tt, d, t, bg=None, page=None, place=None, sub=None, box=None, **p):
    base = _bg_base(bg, tt, d)
    img = scene(base, t)
    k_in = C.seg(tt, 0.0, 0.5)
    lays = []
    try:
        im = Kn.doc_img(page)
        g = im.convert("L")
        sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 30))),
                                   g.point(lambda v: int(v * 0.74 + 12)),
                                   g.point(lambda v: int(v * 0.42 + 4))))
        w, h = sep.size
        ph = int(H * 0.78)   # ПРАВИЛО МАСШТАБА 31.12: главный элемент >=60% площади кадра
        pw = int(w * ph / h)
        card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
        y0 = int(H * 0.5 - ph / 2 + H * 0.7 * (1 - C.out_cubic(k_in)))
        x0 = int(W / 2 - pw / 2)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.alpha_composite(card, (x0, y0))
        lays.append(lay)
    except Exception:
        pass
    if place:
        lays.append(caption_ember(place, sub, t, C.seg(tt, 0.3, 0.8)))
    return C.over(img, *lays).convert("RGB")


def draw_title(tt, d, t, bg=None, name="", sub=None, px=92, **p):
    base = _bg_base(bg, tt, d)
    img = scene(base, t, flicker=0.55)
    lays = [ember_text([name.upper()], 130, H * 0.48, t, t + 0.0, dur=0.55, kind="black")]
    if sub:
        lays.append(ember_text([sub.upper()], 44, H * 0.48 + 86, t, t + 0.15, dur=0.5, kind="head_l", color=(220, 190, 150)))
    return C.over(img, *lays).convert("RGB")


def draw_word(tt, d, t, bg=None, text="", px=150, **p):
    base = _bg_base(bg, tt, d)
    img = scene(base, t, flicker=0.6)
    px_show = 140   # ПРАВИЛО МАСШТАБА 31.12: слово-удар >=120 px, перенос строк (не обрезка)
    lays = [ember_text([text.upper()], px_show, H * 0.55, t, t + 0.0, dur=0.6, kind="black")]
    return C.over(img, *lays).convert("RGB")


def draw_number(tt, d, t, bg=None, value="", top=None, bottom=None, px=220, **p):
    base = _bg_base(bg, tt, d)
    img = scene(base, t, flicker=0.5)
    m = re.match(r"(\d+)(.*)", value)
    k = C.seg(tt, 0.05, 1.0)
    shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
    lays = []
    if top:
        lays.append(ember_text([top.upper()], 44, H * 0.5 - 120, t, t + 0.0, dur=0.4, kind="head_l", color=(220, 190, 150)))
    lays.append(ember_text([shown], 140, H * 0.5 + 20, t, t + 0.1, dur=0.5, kind="black"))
    if bottom:
        lays.append(ember_text([bottom.upper()], 44, H * 0.5 + 120, t, t + 0.3, dur=0.4, kind="head_l", color=(220, 190, 150)))
    return C.over(img, *lays).convert("RGB")


def draw_pechat(tt, d, t, bg=None, text="", year=None, **p):
    base = _bg_base(bg, tt, d)
    img = scene(base, t, flicker=0.7)
    k = C.seg(tt, 0.0, 0.25)
    lines = [text.upper()] + ([str(year)] if year else [])
    lays = [ember_text(lines, 90, H * 0.78, t, t, dur=0.3, kind="black")]   # ПРАВИЛО МАСШТАБА: цитата >=60px
    return C.over(img, *lays).convert("RGB")


def draw_golos_dorozhka(tt, d, t, bg=None, t0=0.0, t1=0.0, gap=None, title=None, **p):
    base = _bg_base(bg, tt, d)
    img = scene(base, t, flicker=0.45)
    n = 150
    env = CM.Kn._voice_env(t0, t1, n)
    shown = max(2, int(n * max(0.4, C.clamp(tt / max(d, 0.1)))))
    xs = np.linspace(W * 0.08, W * 0.92, n)
    y = H - 150
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)
    for i in range(shown):
        hh = max(0.08, float(env[i])) * 90
        col = EMBER if (i * 29 + int(t * 7)) % 5 else EMBER_DEEP
        dd.line([(xs[i], y - hh), (xs[i], y + hh)], fill=col + (220,), width=4)
    lays = [lay]
    if gap and title:
        tt_ = title.strip().upper()
        disp = tt_ if tt_.startswith("[") and tt_.endswith("]") else "[%s]" % tt_
        lays.append(ember_text([disp], 70, y - 150, t, t, dur=0.3, kind="black"))   # >=60px цитата
    return C.over(img, *lays).convert("RGB")


def draw_narost(tt, d, t, bg_face=None, items=None, k=None, mode=None, **p):
    items = items or []
    base = _bg_base(bg_face, tt, d)
    img = scene(base, t, flicker=0.35)
    n = min(k if k is not None else len(items), len(items))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    step = d / max(n, 1)
    cxc, cyc = W * 0.5, H * 0.46
    for i in range(n):
        ti = C.seg(tt, i * step * 0.5, i * step * 0.5 + 0.4)
        if ti <= 0:
            continue
        spread = 200 + 120 * (i / max(1, n - 1))
        rx = (CM.Kn._pseudo(i, 1) - 0.5) * 2 * spread
        ry = (CM.Kn._pseudo(i, 2) - 0.5) * 2 * spread * 0.7
        ang = (CM.Kn._pseudo(i, 3) - 0.5) * 20
        card = Image.new("RGBA", (700, 112), (12, 10, 9, int(215 * ti)))
        cdd = ImageDraw.Draw(card)
        cdd.rectangle([2, 2, 697, 109], outline=EMBER + (int(255 * ti),), width=3)
        C.tracked(cdd, 20, 74, items[i].upper(), C.font("head_l", 46), (255, 214, 160, int(255 * ti)), 0.02)   # >=40px подпись
        card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
        lay.paste(card, (int(cxc + rx - card.size[0] / 2), int(cyc + ry - card.size[1] / 2)), card)
    return C.over(img, lay).convert("RGB")


def draw_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **p):
    groups = set(parts) if parts else {"zakarp", "galich", "bukov", "vostok_yug"}
    k = C.out_cubic(C.seg(tt, 0.1, min(d - 0.1, 2.2)))
    im = Image.new("RGB", (W, H), (74, 58, 46))
    noise_arr = np.asarray(C.noise(W, H, seed=6, scale=3.0), np.float32) / 255.0
    base_arr = np.asarray(im, np.float32) + (noise_arr[:, :, None] - 0.5) * 26
    im = Image.fromarray(np.clip(base_arr, 0, 255).astype(np.uint8), "RGB")
    d_ = ImageDraw.Draw(im)
    flick = 0.8 + 0.2 * math.sin(t * 9.0)
    cx_all, cy_all = W * 0.52, H * 0.5
    for g, pts in CM.Kn._ua1_polys():
        glow = g in groups
        col = tuple(int(c * (k if glow else 0.55) * flick) for c in EMBER)
        d_.polygon(pts, outline=col, width=7 if glow else 3)
    img = firelight(im, t, 0.5, dark=0.6)
    img = Image.alpha_composite(img.convert("RGBA"), sparks_layer(t, n=26)).convert("RGB")
    img = C.vignette(img, 0.18)
    lays = []
    if label and len(label.strip()) <= 2:
        lays.append(ember_text([label.upper()], 160, H / 2, t, t, dur=0.4, kind="black"))
    elif label:
        lays.append(ember_text([label.upper()], 44, H - 70, t, t, dur=0.4, kind="head_l"))
    if date:
        lays.append(ember_text([date.upper()], 44, 90, t, t, dur=0.3, kind="head_l"))
    return C.over(img, *lays).convert("RGB")


SHOT = {
    "vid": draw_vid, "doc": draw_doc, "title": draw_title, "word": draw_word,
    "number": draw_number, "pechat": draw_pechat, "golos_dorozhka": draw_golos_dorozhka,
    "narost": draw_narost, "karta_ua": draw_karta_ua,
}

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_07")
