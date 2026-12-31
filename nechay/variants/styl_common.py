#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ЭТАП СТИЛЬ-КАДРОВ (БРИФ-10-ВАРИАНТОВ.md, раздел «ЭТАП СТИЛЬ-КАДРОВ», 31.12.2026 01:15).
Три неподвижных кадра по точным макетам (T1=3,0 с / T2=23,0 с / T3=45,0 с) ВМЕСТО полного рендера —
чтобы координатор принял картинку раньше кино. Composиция каждого варианта пишется ЗАНОВО (не через
старый SHOT/kino.build() конвейер vNN_<имя>.py) — здесь только общий инструментарий поверх того же
движка (variants/common.py → kino.py/core.py, та же раскадровка K1, та же архивная база):
  • frame_src(spec, tt, d, size) — живой кадр источника (хроника) через Kn.live(), при нужде
    докроенный под целевой размер (C.cover);
  • ua_map(...) — геометрия Украины по областям из kino._ua1_polys()/UA1_CENTER СВОИМИ цветами (а не
    цветовой схемой sh_karta_ua(), которая по умолчанию несёт запрещённую в этом задании «досье»-
    палитру графит/красный — см. БРИФ-10-ВАРИАНТОВ.md раздел 0: «досье … ЗАПРЕЩЕНЫ во всех десяти»);
  • draw_text/text_glow_layer/shadow_text — текстовые слои (C.font/C.tracked), с тенью/свечением;
  • paste_rotated/vignette_rgb/grain_rgb/letterbox/teal_orange — обёртки над common.py/core.py;
  • run_styl(mod_name, {"T1":fn,"T2":fn,"T3":fn}) — CLI (--out DIR), пишет vNN_T1.png/_T2.png/_T3.png.
Упрощение (самое простое прочтение при неоднозначности макетов, см. отчёт координатору): «перспектива»
экранов/карточек (v02/v06/v08) сделана лёгким поворотом+трапециевидным масштабом, а не полной
проективной трансформацией — на неподвижном кадре разница не гейтуется (гейты брифа: площадь
главного элемента, доля пустого фона, кегль, читаемость, разные источники в разных областях)."""
import argparse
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
SS = C.SS

T_MOMENTS = {"T1": 3.0, "T2": 23.0, "T3": 45.0, "T4": 52.5}   # T4 добавлен 31.12.2026 для v11_miks
# (БРИФ-МИКС.md, раздел 3) — builders остальных vNN_styl.py несут только T1..T3, цикл run_styl() ниже
# идёт по ключам builders, а не по --only, так что для них ничего не меняется.

# ───────────────────────── текстовое содержание, общее для всех десяти (брифу важен СМЫСЛ момента,
# не секунда другого плана раскадровки — см. docstring выше): T1 — подпись «конец июля 2026»;
# T2 — цитата диктора про мольфара (слова 20.68-25.16с words.json, 8 токенов, разбиты по 2-3 на
# строку); T3 — слово «РАЗДЕЛ».
CAPTION_T1_MAIN = "ИЮЛЬ 2026"
CAPTION_T1_SUB = "конец"
QUOTE_T2_LINES = ["…сети под именем", "совсем другого человека.", "карпатского мольфара…"]
WORD_T3 = "РАЗДЕЛ"

FONTS_DIR = os.path.join(os.path.dirname(HERE), "engine", "fonts")
_mono_cache = {}


def mono_font(size, bold=False):
    """PT Mono (докачан 31.12.2026 для v08 «терминальный шрифт» — в engine/fonts не было моноширинного;
    OFL, Google Fonts, кириллица есть)."""
    name = "PTMono-Regular.ttf"
    k = (name, int(size))
    if k not in _mono_cache:
        from PIL import ImageFont
        _mono_cache[k] = ImageFont.truetype(os.path.join(FONTS_DIR, name), max(4, int(size)))
    return _mono_cache[k]


# ───────────────────────── источники (совпадают с реальной раскадровкой K1 в эти секунды, где это
# прямо даёт нужный план; см. отчёт координатору — render_k1.SPEC: putin_july_2026_..._20p0.mp4
# активен 2.14-3.97с, V001_1400p0.mp4 активен 22.42-24.04с).
def _k(vid_id, start):
    return Kn.clip(vid_id, start)


PUTIN_A = ("vid", _k("putin_july_2026_Zo5h2GkFr2g", 2), 0.0, {})     # Путин — та же камера, с подписью в SPEC
PUTIN_B = ("vid", _k("putin_july_2026_Zo5h2GkFr2g", 20), 0.0, {})    # Путин — активен ровно на t=3,0с
MOLFAR_A = ("vid", _k("V001", 1400), 0.0, {})                        # мольфар — активен ровно на t=23,0с
MOLFAR_B = ("vid", _k("V001", 1805), 0.0, {})                        # мольфар, другой момент той же записи
MOLFAR_C = ("vid", _k("V001", 740), 0.0, {})
LVIV = ("vid", _k("lviv_drone_ZPACtYooz0Q", 40), 0.0, {})            # дрон Львова — другой источник (разные области кадра, гейт v02/v05/v08)
UZHHOROD = ("vid", _k("uzhhorod_drone_INYiFNM5BTQ", 5), 0.0, {})
YASENOV = ("vid", _k("verkhniy_yasenov_PJLunPfyVB8", 10), 0.0, {})
MAIDAN = ("vid", _k("maidan_2014_OhWa4SW-prY", 135), 0.0, dict(vzoom=0.8, cy=0.22))
WARTECH = ("vid", _k("war_tech_column_Q9I0RlxaqhA", 10), 0.0, dict(vzoom=0.5, cx=0.6, cy=0.35))
DEATH = ("vid", _k("nechay_death_2011_e8b4vifVbKQ", 20), 0.0, {})
CARPATHIANS = ("vid", _k("carpathians_drone_cf4IBzeZO3g", 8), 0.0, {})


def frame_src(spec, tt=1.4, d=3.0, size=None, **override):
    """живой кадр источника на момент tt из клипа длиной d (просто точка «в движении» Кен-Бёрнса —
    кадр статичный, любая tt внутри [0,d) даёт осмысленный кроп); size — опционально докроить/
    отресайзить под целевой прямоугольник (C.cover, тот же центр cx,cy)."""
    kind, key, src, p0 = spec
    p = dict(p0, **override)
    im = Kn.live((kind, key, src, p), tt, d)
    if size and size != (W, H):
        im = C.cover(im, size, p.get("cx", 0.5), p.get("cy", 0.5))
    return im


# ───────────────────────── карта Украины по областям — ГЕОМЕТРИЯ kino.py, ЦВЕТА свои (не sh_karta_ua:
# её палитра по умолчанию — графит/красный, запрещённая брифом «досье»-палитра).
WEST_GROUPS = {"zakarp", "galich", "bukov"}


def ua_map(size=(W, H), west_fill=(205, 70, 40), west_outline=(70, 30, 18), other_fill=(226, 219, 203),
           other_outline=(165, 158, 145), sea_fill=(120, 138, 156), offset_west=0.0, rotate_west=0.0,
           blur=0.0, outline_w_west=3, outline_w_other=2):
    """полная карта на холсте WxH (геометрия полигонов kino._ua1_polys() уже в координатах 1920×1080),
    потом при нужде ресайз в size. offset_west — сдвиг западных областей от центра (разрыв/«выжигание»);
    rotate_west — поворот каждого западного полигона вокруг своего центра (±градусы)."""
    im = Image.new("RGB", (W, H), sea_fill)
    d = ImageDraw.Draw(im)
    for g, pts in Kn._ua1_polys():
        if g in WEST_GROUPS:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            pts2 = pts
            if rotate_west:
                pts2 = Kn._rotate_pts(pts2, cx, cy, rotate_west)
            if offset_west:
                vx, vy = cx - Kn.UA1_CENTER[0], cy - Kn.UA1_CENTER[1]
                n = math.hypot(vx, vy) or 1.0
                pts2 = [(x + vx / n * offset_west, y + vy / n * offset_west) for x, y in pts2]
            d.polygon(pts2, fill=west_fill, outline=west_outline, width=outline_w_west)
        else:
            d.polygon(pts, fill=other_fill, outline=other_outline, width=outline_w_other)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if size != (W, H):
        im = im.resize(size, Image.LANCZOS)
    return im


# ───────────────────────── текст
def text_layer_px(text, kind, px, color, x, y, anchor="ms", track=0.02, a=1.0):
    """один слой со строкой (без ограничения полей fit_lines — макеты брифа уже заданы в пикселях
    и проверены руками на безопасную зону; fit_lines() общего движка иногда сам уменьшает кегль,
    что здесь нежелательно — в стиль-кадре кегль ДОЛЖЕН совпасть с макетом ±10%, см. гейт)."""
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font(kind, int(px * SS))
    col = tuple(color) + (int(255 * C.clamp(a)),)
    C.tracked(dd, x * SS, y * SS, text, f, col, track, anchor)
    return C.done(lay)


def mono_layer(text, px, color, x, y, anchor="ls", bold=False, a=1.0):
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = mono_font(px * SS, bold=bold)
    tw = sum(dd.textlength(ch, font=f) for ch in text)
    xx = x * SS
    if anchor[0] == "m":
        xx -= tw / 2
    elif anchor[0] == "r":
        xx -= tw
    col = tuple(color) + (int(255 * C.clamp(a)),)
    dd.text((xx, y * SS), text, font=f, fill=col, anchor="l" + anchor[1])
    return C.done(lay)


def glow_pair(text, kind, px, color, x, y, anchor="ms", track=0.02, radius=18, glow_boost=1.0):
    """(подложка-свечение размытая, резкий текст поверх) — отдать оба C.over(canvas, glow, sharp)."""
    sharp = text_layer_px(text, kind, px, color, x, y, anchor, track)
    glow = sharp.filter(ImageFilter.GaussianBlur(radius))
    if glow_boost != 1.0:
        a = np.asarray(glow, np.float32)
        a[:, :, 3] = np.clip(a[:, :, 3] * glow_boost, 0, 255)
        glow = Image.fromarray(a.astype(np.uint8), "RGBA")
    return glow, sharp


def shadow_text(text, kind, px, color, shadow_color, shadow_off, x, y, anchor="ms", track=0.02):
    sh = text_layer_px(text, kind, px, shadow_color, x + shadow_off[0], y + shadow_off[1], anchor, track)
    sharp = text_layer_px(text, kind, px, color, x, y, anchor, track)
    return sh, sharp


# ───────────────────────── композиция/эффекты общего назначения
def paste_rotated(canvas, img, center, angle=0.0, shadow=True, shadow_offset=(10, 14), shadow_blur=18,
                   shadow_alpha=150):
    """вставить прямоугольный img с лёгким поворотом (приближение перспективы «карточки под углом» —
    упрощение, см. docstring модуля) + мягкая тень под ним; center — (x,y) целевой центр на canvas."""
    rgba = img.convert("RGBA")
    if shadow:
        sh, pad = C.shadow_box(rgba.size, blur=shadow_blur, a=shadow_alpha)
        sx = int(center[0] - sh.size[0] / 2 + shadow_offset[0])
        sy = int(center[1] - sh.size[1] / 2 + shadow_offset[1])
        canvas.paste(sh, (sx, sy), sh)
    rot = rgba.rotate(angle, resample=Image.BICUBIC, expand=True) if angle else rgba
    x0 = int(center[0] - rot.size[0] / 2)
    y0 = int(center[1] - rot.size[1] / 2)
    canvas.paste(rot, (x0, y0), rot)
    return canvas


def trapezoid(img, top_scale=0.92, bottom_scale=1.0):
    """лёгкая трапеция (верх уже/шире низа) — приближение перспективы экрана без полной проекции:
    построчный ресайз по ширине, линейная интерполяция масштаба сверху вниз."""
    w, h = img.size
    a = np.asarray(img.convert("RGBA"))
    out = np.zeros_like(a)
    for y in range(h):
        k = y / max(1, h - 1)
        sc = top_scale + (bottom_scale - top_scale) * k
        nw = max(1, int(w * sc))
        row = Image.fromarray(a[y:y + 1]).resize((nw, 1), Image.BILINEAR)
        row_a = np.asarray(row)[0]
        x0 = (w - nw) // 2
        if x0 >= 0:
            out[y, x0:x0 + nw] = row_a
        else:
            out[y, :] = np.asarray(Image.fromarray(row_a).resize((w, 1), Image.BILINEAR))[0]
    return Image.fromarray(out, "RGBA")


def rotate_about(layer, angle, point):
    """повернуть RGBA-слой WxH на angle градусов вокруг точки point (в пикселях кадра), не сдвигая её."""
    return layer.rotate(angle, resample=Image.BICUBIC, center=point)


def split_shift(layer, shift=18, y_split=None):
    """разрезать RGBA-слой WxH пополам по горизонтали (y_split, по умолчанию середина кадра) и
    сдвинуть половины в разные стороны по x на shift/2 каждую (итоговый сдвиг половин друг
    относительно друга = shift) — «буквы разрезаны … со сдвигом половин на N px» (v01 T3)."""
    y0 = int(y_split if y_split is not None else H / 2)
    arr = np.asarray(layer)
    top = arr[:y0].copy()
    bottom = arr[y0:].copy()
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(Image.fromarray(top, "RGBA"), (-shift // 2, 0))
    out.paste(Image.fromarray(bottom, "RGBA"), (shift // 2, y0))
    return out


def text_backing_box(box, alpha=0.55, pad=40, radius=28, blur=24, color=(0, 0, 0)):
    """мягкая тёмная подложка под блок текста — его замечание 31.12 круг 2 (v01 T2: «текст не
    читается — янтарный на светло-жёлтом интерьере почти без контраста»): box — (x0,y0,x1,y1) зоны
    ТЕКСТА (без отступа), подложка больше на pad с каждой стороны, край мягкий (blur)."""
    x0, y0, x1, y1 = box
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], radius=radius, fill=color + (int(255 * alpha),))
    if blur:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    return lay


def over_rgb(base, *layers):
    return C.over(base, *layers).convert("RGB")


def letterbox(im, ratio=None):
    return CM.letterbox(im) if ratio is None else CM.letterbox(im, ratio)


def teal_orange(im, strength=0.35):
    return CM.teal_orange(im, strength)


def vignette_rgb(im, k=0.5):
    return CM.vignette(im, k)


def grain_rgb(im, t, amount=0.035):
    return CM.grain(im, t, amount)


def fog_layer(seed=1, scale=140.0, alpha=0.6, color=(180, 192, 204)):
    """слой тумана/дыма/пыли — тот же C.noise() движка (размытый шум), один канал альфы."""
    n = C.noise(W, H, seed, scale)
    a = np.asarray(n, np.float32) / 255.0
    lay = Image.new("RGBA", (W, H), color + (0,))
    arr = np.asarray(lay.convert("RGBA")).copy()
    arr[:, :, 3] = np.clip(a * 255 * alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def sparks(n=140, seed=3, color=(240, 160, 60), color2=(255, 230, 190), ymin=0, ymax=H):
    """частицы-искры (неподвижный кадр — точки разного размера/яркости, без траекторий)."""
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    rng = np.random.default_rng(seed)
    for i in range(n):
        x = rng.random() * W
        y = ymin + rng.random() * (ymax - ymin)
        r = (1.4 + rng.random() * 2.6)
        col = color2 if rng.random() < 0.28 else color
        a = int(140 + rng.random() * 115)
        dd.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=col + (a,))
    return C.done(lay)


def perlin_bands(seed, scale, w=W, h=H):
    return np.asarray(C.noise(w, h, seed, scale), np.float32) / 255.0


# ───────────────────────── CLI общий для всех vNN_styl.py
def run_styl(variant_tag, builders):
    """variant_tag — 'v01'…'v10'; builders — {'T1':fn()->PIL.Image, 'T2':fn, 'T3':fn}."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    ap.add_argument("--only", default="T1,T2,T3,T4")   # T4 добавлен для v11_miks; для v01..v10 builders
    # несёт только T1..T3, так что T4 в этом списке на них не влияет (см. T_MOMENTS выше)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    only = set(x.strip() for x in args.only.split(","))
    for tag, fn in builders.items():
        if tag not in only:
            continue
        im = fn()
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        p = os.path.join(args.out, "%s_%s.png" % (variant_tag, tag))
        im.convert("RGB").save(p)
        print("стиль-кадр записан: %s" % p)
