#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 05 «Сказано / Сбылось — диптих» (БРИФ-10-ВАРИАНТОВ.md, п.5; правка координатора
30.12.2026 после просмотра листа v1: «в обеих половинах одно и то же видео — каша, запрещено»).

v2: половины — РАЗНЫЕ источники архива. ЛЕВАЯ — «сказано» (архив мольфара V001, запись до 2008,
сепия/зерно), ПРАВАЯ — «сбылось» (вся остальная хроника K1: Путин-2026, дрон Ужгорода/Львова/Карпат,
смерть мольфара 2011, Майдан, военная колонна — холодный чистый дуотон). Пары строятся по раскадровке
K1: каждый план этого окна (по его собственному «ключу» видео) садится на СВОЮ половину, а для другой
половины берётся БЛИЖАЙШИЙ по времени план ПРОТИВОПОЛОЖНОЙ категории из той же раскадровки (функции
nearest()/classify() ниже) — одинаковый источник в обеих половинах одновременно исключён структурно.
Текст плана — крупно на СВОЕЙ половине (там, где его источник), не поперёк всего кадра."""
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
import kino as Kn               # noqa: E402
import core as C                 # noqa: E402
import fx as FX                   # noqa: E402
from kino import W, H           # noqa: E402

AMBER_LO, AMBER_HI = (18, 13, 8), (255, 221, 164)      # сепия «сказано»
STEEL_LO, STEEL_HI = (6, 11, 15), (198, 224, 232)      # холодный дуотон «сбылось»
LINE_COL = (246, 243, 234)

CAPTION_PX = 44

SKAZANO_PREFIX = {"V001"}   # архив мольфара, запись до 2008 (render_k1.py: «свидетель один: плёнка»)


# ───────────────────────── пары «сказано»/«сбылось» по раскадровке K1 (один материал на план —
# правка координатора: для чужой половины берём БЛИЖАЙШИЙ по времени план своей же раскадровки из
# противоположного пула, а не повторяем план текущей половины)
def _vid_refs(params):
    out = []
    key = params.get("key")
    if isinstance(key, str):
        out.append((key, params.get("src", 0.0)))
    for field in ("bg", "bg_face"):
        v = params.get(field)
        if isinstance(v, tuple) and len(v) >= 3 and v[0] == "vid":
            out.append((v[1], v[2]))
    return out


def classify(key):
    return "S" if key.split("_")[0] in SKAZANO_PREFIX else "E"


_POOL_S, _POOL_E = [], []
for _t, _kind, _p in CM.SPEC70:
    for _key, _src in _vid_refs(_p):
        (_POOL_S if classify(_key) == "S" else _POOL_E).append((_t, _key, _src))
_POOL_S.sort()
_POOL_E.sort()


def nearest(pool, t, exclude_key=None):
    if not pool:
        return None
    cand = [e for e in pool if e[1] != exclude_key] or pool
    return min(cand, key=lambda e: abs(e[0] - t))


# ───────────────────────── грейдировка половин
def warm_half(im):
    g = im.convert("L")
    out = ImageOps.colorize(g, black=AMBER_LO, white=AMBER_HI)
    return Image.blend(im.convert("RGB"), out, 0.68)


def cool_half(im):
    g = im.convert("L")
    out = ImageOps.colorize(g, black=STEEL_LO, white=STEEL_HI)
    return Image.blend(im.convert("RGB"), out, 0.62)


def divider_frac(t):
    """доля ширины кадра, где проходит линия: дрейф + редкие уходы на одну сторону целиком."""
    base = 0.5 + 0.11 * math.sin(t * 0.5)
    cyc = 7.3
    ph = t % cyc
    if ph < 1.5:
        k = C.clamp(1.0 - abs(ph - 0.75) / 0.75)
        k = C.smoother(k)
        side_right = (int(t // cyc) % 2 == 0)
        target = 0.965 if side_right else 0.035
        base = base * (1 - k) + target * k
    return C.clamp(base, 0.03, 0.97)


def _live_of(key, src, t_local, p=None):
    p = p or {}
    return CM.live(("vid", key, src, dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.08),
                                           move=p.get("move", "in"), vzoom=p.get("vzoom", 0.0))), t_local, p.get("d", 4.0))


def sides_for(t, self_key, self_src, self_params):
    """вернуть (img_left, img_right): self-материал на своей половине, ближайший противоположный —
    на чужой. tt/d для своей половины — настоящие (self_params несёт cx/cy/zoom плана); для чужой —
    короткий зацикленный Кен-Бёрнс вокруг найденного плана (точная длительность того плана здесь не
    нужна — такая же малая панорама, как у любой фоновой вставки)."""
    self_side = classify(self_key)
    if self_side == "S":
        left_img = _live_of(self_key, self_src, self_params.get("_tt", 0.0), self_params)
        alt = nearest(_POOL_E, t, exclude_key=self_key)
    else:
        right_img = _live_of(self_key, self_src, self_params.get("_tt", 0.0), self_params)
        alt = nearest(_POOL_S, t, exclude_key=self_key)
    if alt:
        at, akey, asrc = alt
        alt_img = _live_of(akey, asrc, (t - at + 2.0) % 4.0)
    else:
        alt_img = Image.new("RGB", (W, H), (10, 10, 12))
    if self_side == "S":
        right_img = alt_img
    else:
        left_img = alt_img
    return left_img, right_img


def split_compose(left_src, right_src, t, line_w=5):
    left = warm_half(left_src)
    left = C.grain(left, t, 0.045)
    right = cool_half(right_src)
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


def plate_half(lines, side, px, y, color=(246, 243, 234), sub=None, sub_px=26, a=1.0, kind="head"):
    """плашка на СВОЕЙ половине (side: 'S' — левая четверть, 'E' — правая), не пересекает линию.
    ПРАВИЛО МАСШТАБА 31.12 (координатор): кегль НЕ уменьшается ниже заявленного px — длинная фраза
    переносится на несколько строк (C.wrap), а не ужимается и не обрезается по словам/буквам."""
    if a <= 0 or not lines:
        return None
    maxw = W * 0.40
    wrapped = []
    for ln in lines:
        wrapped.extend(C.wrap(ln.upper(), kind, px, maxw, 0.04))
    if not wrapped:
        return None
    dd = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widest = max(C.text_w(dd, ln, C.font(kind, px), 0.04) for ln in wrapped)
    cw = widest + 70
    ch = px * 1.3 * len(wrapped) + (sub_px * 1.4 if sub else 0) + 34
    card = Image.new("RGBA", (int(cw), int(ch)), (12, 12, 14, int(168 * a)))
    dc = ImageDraw.Draw(card)
    yy = 16
    for ln in wrapped:
        C.tracked(dc, cw / 2, yy + px * 0.85, ln, C.font(kind, px), color + (int(255 * a),), 0.04, "ms")
        yy += px * 1.3
    if sub:
        C.tracked(dc, cw / 2, yy + sub_px * 0.8, sub.upper(), C.font("head_l", sub_px), (205, 205, 210, int(230 * a)), 0.14, "ms")
    x = W * 0.25 if side == "S" else W * 0.75
    x = C.clamp(x, cw / 2 + 10, W - cw / 2 - 10)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(card, (int(x - cw / 2), int(y - ch / 2)), card)
    return lay


def _bg_key_src(bg):
    if isinstance(bg, tuple) and len(bg) >= 3 and bg[0] == "vid":
        return bg[1], bg[2]
    return None, 0.0


# ───────────────────────── рисовальщики по видам
def draw_vid(tt, d, t, key=None, src=0.0, place=None, sub=None, **p):
    left_img, right_img = sides_for(t, key, src, dict(p, _tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    lays = []
    if place:
        lays.append(plate_half([place], classify(key), 44, H - 110, sub=sub, a=C.seg(tt, 0.15, 0.6), kind="head_r"))
    return C.over(img, *lays).convert("RGB")


def draw_doc(tt, d, t, bg=None, page=None, place=None, sub=None, box=None, plate=None, **p):
    bg_key, bg_src = _bg_key_src(bg)
    left_img, right_img = sides_for(t, bg_key or "carpathians_drone_cf4IBzeZO3g", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    k_in = C.seg(tt, 0.0, 0.5)
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = None
    lays = []
    side = classify(bg_key) if bg_key else "E"
    cx_side = W * 0.75 if side == "E" else W * 0.25
    if im is not None:
        w, h = im.size
        ph = int(H * 0.5)
        pw = int(w * ph / h)
        card = im.resize((pw, ph), Image.LANCZOS).convert("RGBA")
        y0 = int(H * 0.5 - ph / 2 + H * 0.8 * (1 - C.out_cubic(k_in)))
        x0 = int(cx_side - pw / 2)
        sh, pad = C.shadow_box(card.size, 24, 160)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(sh, (x0 - pad, y0 - pad))
        lay.alpha_composite(card, (x0, y0))
        lays.append(lay)
    if place:
        lays.append(plate_half([place], side, 44, H - 90, sub=sub, a=C.seg(tt, 0.3, 0.8), kind="head_r"))
    if plate:
        kpl = C.seg(tt, 0.45, 0.85)
        if kpl > 0:
            lays.append(FX.skazano_sbylos(kpl, left=plate[0], right=plate[1], y=H * 0.14, px=60, gap=220))
    return C.over(img, *lays).convert("RGB")


def draw_title(tt, d, t, bg=None, name="", sub=None, px=92, **p):
    bg_key, bg_src = _bg_key_src(bg)
    left_img, right_img = sides_for(t, bg_key or "V001", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    k = C.seg(tt, 0.0, 0.6)
    side = classify(bg_key) if bg_key else "S"
    lays = [plate_half([name], side, 120, H * 0.5, sub=sub, a=k, kind="serif_b")]   # ПРАВИЛО МАСШТАБА: заголовок >=120px
    return C.over(img, *lays).convert("RGB")


def draw_word(tt, d, t, bg=None, text="", px=150, **p):
    bg_key, bg_src = _bg_key_src(bg)
    left_img, right_img = sides_for(t, bg_key or "V001", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    k = C.seg(tt, 0.05, 0.6)
    side = classify(bg_key) if bg_key else "S"
    lays = [plate_half([text], side, 120, H * 0.56, a=k)]   # ПРАВИЛО МАСШТАБА: слово-удар >=120px
    return C.over(img, *lays).convert("RGB")


def draw_number(tt, d, t, bg=None, value="", top=None, bottom=None, px=220, **p):
    bg_key, bg_src = _bg_key_src(bg)
    left_img, right_img = sides_for(t, bg_key or "V001", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    k = C.seg(tt, 0.05, 1.0)
    m = re.match(r"(\d+)(.*)", value)
    shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
    side = classify(bg_key) if bg_key else "S"
    a0 = C.seg(tt, 0.0, 0.3)
    lays = []
    if top:
        lays.append(plate_half([top], side, 44, H * 0.5 - 130, a=a0, kind="serif_b"))
    lays.append(plate_half([shown], side, 120, H * 0.5, a=a0, kind="serif_b"))   # ПРАВИЛО МАСШТАБА: число-удар >=120px
    if bottom:
        lays.append(plate_half([bottom], side, 44, H * 0.5 + 130, a=a0, kind="serif_b"))
    return C.over(img, *lays).convert("RGB")


def draw_pechat(tt, d, t, bg=None, text="", year=None, **p):
    bg_key, bg_src = _bg_key_src(bg)
    left_img, right_img = sides_for(t, bg_key or "carpathians_drone_cf4IBzeZO3g", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    k = C.seg(tt, 0.0, 0.25)
    side = classify(bg_key) if bg_key else "E"
    lay = plate_half([text] + ([str(year)] if year else []), side, 64, H * 0.78, a=C.clamp(k * 3), kind="head")   # ПРАВИЛО МАСШТАБА: цитата/штамп >=60px
    return C.over(img, lay).convert("RGB")


def draw_golos_dorozhka(tt, d, t, bg=None, t0=0.0, t1=0.0, gap=None, title=None, **p):
    bg_key, bg_src = _bg_key_src(bg)
    left_img, right_img = sides_for(t, bg_key or "V001", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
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
        lays.append(plate_half([disp], "S", 64, y - 150, a=0.9))   # >=60px
    return C.over(img, *lays).convert("RGB")


def draw_narost(tt, d, t, bg_face=None, items=None, k=None, mode=None, **p):
    items = items or []
    bg_key, bg_src = _bg_key_src(bg_face)
    left_img, right_img = sides_for(t, bg_key or "V001", bg_src, dict(_tt=tt, d=d))
    img = split_compose(left_img, right_img, t)
    side = classify(bg_key) if bg_key else "S"
    cxc = W * 0.25 if side == "S" else W * 0.75
    cyc = H * 0.46
    n = min(k if k is not None else len(items), len(items))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    step = d / max(n, 1)
    for i in range(n):
        ti = C.seg(tt, i * step * 0.5, i * step * 0.5 + 0.4)
        if ti <= 0:
            continue
        col = AMBER_HI if side == "S" else STEEL_HI
        spread = 150 + 70 * (i / max(1, n - 1))
        rx = (CM.Kn._pseudo(i, 1) - 0.5) * 2 * spread
        ry = (CM.Kn._pseudo(i, 2) - 0.5) * 2 * spread * 0.7
        ang = (CM.Kn._pseudo(i, 3) - 0.5) * 24
        card = Image.new("RGBA", (520, 100), (14, 14, 16, int(220 * ti)))
        cdd = ImageDraw.Draw(card)
        cdd.rectangle([2, 2, 517, 97], outline=col + (int(255 * ti),), width=3)
        txt = items[i].upper()
        C.tracked(cdd, 18, 64, txt, C.font("head_l", 44), col + (int(255 * ti),), 0.02)   # >=40px подпись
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
        lays.append(plate_half([label.upper()], "S", 120, H / 2, a=C.seg(tt, 0.2, 0.7), kind="serif_b"))
    elif label:
        lays.append(plate_half([label.upper()], "S", 44, H - 70, a=C.seg(tt, 0.2, 0.7), kind="head_l"))
    if date:
        lays.append(plate_half([date.upper()], "E", 44, 90, a=C.seg(tt, 0.05, 0.5), kind="head_l"))
    return C.over(img, *lays).convert("RGB")


SHOT = {
    "vid": draw_vid, "doc": draw_doc, "title": draw_title, "word": draw_word,
    "number": draw_number, "pechat": draw_pechat, "golos_dorozhka": draw_golos_dorozhka,
    "narost": draw_narost, "karta_ua": draw_karta_ua,
}

CM.install_shot(SHOT)

if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_05")
