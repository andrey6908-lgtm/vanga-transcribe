#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v03 «ЖИВОПИСЬ И ИКОНА» (БРИФ-10-ВАРИАНТОВ.md, макет v03).
Упрощение: «мазки» — медианный фильтр + постеризация (не полная имитация кисти), кракелюр — тонкая
сетка шума по градиенту (не рисованные трещины), «рукописный курсив» — PT Serif Italic (serif_i,
уже в engine/fonts — макет сам допускает «обычный серифный болд» для устава на T3, курсив для T2
читается ближайшим штатным начертанием без докачки отдельного прописного шрифта)."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

GOLD = (205, 160, 60)
GOLD_DARK = (150, 112, 36)
BROWN = (58, 40, 24)
BORDER = 110

DECLARED_PX = {"T1": 44, "T2": 110, "T3": 170}
# круг 2 (найдено при гейте-проверке готового кадра, не координатором): полная фраза на 110px курсивом
# в ОДНУ строку (как в макете) — 2220px шириной, вдвое шире холста (1920) — буквально не влезает ни
# при каком разумном запасе полей; реальный гейт «текст целиком, без обрезки» важнее дословного «одна
# строка» — разбито на две строки ТЕМ ЖЕ кеглем 110px (макет по px выполнен буквально).
TEXT_BOX_T2 = (310, 395, 1610, 650)
TEXT_COLOR_T2 = (18, 14, 10)
# круг 2 (его слово 31.12): контраст подписи T1 и слова T3 тоже проверяется (не только обязательный T2)
TEXT_BOX_T1 = (760, 978, 1160, 1042)
TEXT_COLOR_T1 = (245, 235, 210)
TEXT_BOX_T3 = (660, 410, 1260, 575)
TEXT_COLOR_T3 = (205, 160, 60)


def _oil_paint(im):
    im = im.filter(ImageFilter.MedianFilter(7))
    im = ImageOps.posterize(im.convert("RGB"), 3)
    return im


def _canvas_texture(im, alpha=0.18):
    n = S.perlin_bands(seed=11, scale=1.0)   # мелкая сетка ~1px — текстура холста
    a = np.asarray(im, np.float32)
    mul = 1.0 + (n - 0.5) * 2 * alpha
    a = np.clip(a * mul[:, :, None], 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


def _craquelure(im, alpha=0.12):
    n = S.perlin_bands(seed=23, scale=3.0)
    gy, gx = np.gradient(n)
    edge = np.clip((np.abs(gx) + np.abs(gy)) * 40.0, 0, 1)
    a = np.asarray(im, np.float32)
    a *= (1.0 - edge * alpha)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _gold_frame(im, width=BORDER, steps=4):
    """круг 2 (его слово 31.12 — не плоская жёлтая рамка, а оклад): N гранёных ступеней золота
    (градиент (205,160,60)->(150,105,30) по ступеням), на каждой — светлая грань сверху-слева
    (блик) и тёмная грань снизу-справа (тень), тиснёный орнамент (дуги) по центру полосы альфа
    0.35, внутренняя тень на картину 24 px."""
    w, h = im.size
    out = im.copy()
    frame = Image.new("RGB", (w, h), (0, 0, 0))
    fd = ImageDraw.Draw(frame)
    gold_hi = np.array(GOLD, np.float32)
    gold_lo = np.array((150, 105, 30), np.float32)
    step = width / steps
    for i in range(steps):
        t = i / max(1, steps - 1)
        base = tuple(int(c) for c in (gold_hi * (1 - t) + gold_lo * t))
        bright = tuple(min(255, int(c * 1.3) + 25) for c in base)
        dark = tuple(int(c * 0.5) for c in base)
        inset = i * step
        x0, y0, x1, y1 = inset, inset, w - inset, h - inset
        fd.rectangle([x0, y0, x1, y1], outline=base, width=int(step) + 2)
        lw = max(2, int(step * 0.4))
        fd.line([(x0, y1), (x0, y0), (x1, y0)], fill=bright, width=lw)   # грань сверху-слева — блик
        fd.line([(x0, y1), (x1, y1), (x1, y0)], fill=dark, width=lw)     # грань снизу-справа — тень
    # тиснёный орнамент — повторяющиеся дуги по центру полосы рамки (альфа ~0.35)
    orn = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(orn)
    mid = width / 2.0
    period = 46
    for x in range(0, w, period):
        od.ellipse([x, mid - 14, x + period * 0.7, mid + 14], outline=(255, 235, 180, 90), width=3)
        od.ellipse([x, h - mid - 14, x + period * 0.7, h - mid + 14], outline=(70, 45, 10, 90), width=3)
    for y in range(0, h, period):
        od.ellipse([mid - 14, y, mid + 14, y + period * 0.7], outline=(255, 235, 180, 90), width=3)
        od.ellipse([w - mid - 14, y, w - mid + 14, y + period * 0.7], outline=(70, 45, 10, 90), width=3)
    frame_rgba = Image.alpha_composite(frame.convert("RGBA"), orn)
    mask = Image.new("L", (w, h), 255)
    md = ImageDraw.Draw(mask)
    md.rectangle([width, width, w - width, h - width], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(3))
    out.paste(frame_rgba.convert("RGB"), (0, 0), mask)
    # внутренняя тень на картину — 24px градиент внутрь от края выреза
    shadow = Image.new("L", (w, h), 0)
    sd = ImageDraw.Draw(shadow)
    sd.rectangle([width, width, w - width, h - width], outline=255, width=24)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    a = np.asarray(out, np.float32)
    sh = np.asarray(shadow, np.float32) / 255.0 * 0.55
    a *= (1.0 - sh[:, :, None])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _finish(im):
    im = _oil_paint(im)
    im = _canvas_texture(im, 0.18)
    im = _craquelure(im, 0.12)
    im = _gold_frame(im)
    return im


def frame_T1():
    bg = S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)
    canvas = _finish(bg).convert("RGBA")
    # круг 2 (его слово 31.12): подпись тёмно-коричневым ПО КАРТИНЕ не читалась — перенесена на нижнее
    # поле ОКЛАДА (не на картину), 56px кремовым + тёмная тень 4px
    y = H - BORDER / 2
    sh = S.text_layer_px("конец июля 2026", "head_r", 56, (20, 14, 6), W / 2 + 4, y + 4, anchor="ms", track=0.05)
    cap = S.text_layer_px("конец июля 2026", "head_r", 56, (245, 235, 210), W / 2, y, anchor="ms", track=0.05)
    out = C.over(canvas, sh, cap)
    return out.convert("RGB")


def frame_T2():
    bg = S.frame_src(S.MOLFAR_A, tt=1.0, d=3.0, vzoom=0.2, cy=0.35)
    canvas = _finish(bg).convert("RGBA")
    lines = ["…сети под именем", "карпатского мольфара…"]
    # гейт контраста (его слово 31.12 — обязателен для T2): чёрная тушь на непредсказуемо светлом/
    # тёмном видео-полотне — подложка-пергамент светлым тоном ПОД строками гарантирует контраст в обе стороны
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.6, pad=30, color=(228, 214, 180))
    t1 = S.text_layer_px(lines[0], "serif_i", 110, (18, 14, 10), W / 2, 485, anchor="ms", track=0.0)
    t2 = S.text_layer_px(lines[1], "serif_i", 110, (18, 14, 10), W / 2, 625, anchor="ms", track=0.0)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.line([(W * 0.22) * S.SS, 655 * S.SS, (W * 0.78) * S.SS, 655 * S.SS], fill=GOLD + (230,), width=3 * S.SS)
    out = C.over(canvas, backing, t1, t2, C.done(lay))
    return out.convert("RGB")


def _plaster_extra(im, alpha=0.24):
    """круг 2 (его слово 31.12 — «фреска слишком блёклая»): дополнительная крупная фактура штукатурки
    + усиленные трещины, ТОЛЬКО на T3 (T1/«картина» — его слово «хороша, оставить» — не трогаем)."""
    n = S.perlin_bands(seed=77, scale=18.0)
    a = np.asarray(im, np.float32)
    mul = 1.0 + (n - 0.5) * 2 * alpha
    out = Image.fromarray(np.clip(a * mul[:, :, None], 0, 255).astype(np.uint8), "RGB")
    return _craquelure(out, alpha=0.22)


def _stroked_word(text, kind, px, fill, stroke_color, stroke_w, x, y, anchor="ms", track=0.01):
    layers = []
    for dx in (-stroke_w, 0, stroke_w):
        for dy in (-stroke_w, 0, stroke_w):
            if dx == 0 and dy == 0:
                continue
            layers.append(S.text_layer_px(text, kind, px, stroke_color, x + dx, y + dy, anchor, track))
    shadow = S.text_layer_px(text, kind, px, (10, 8, 4), x + stroke_w * 2, y + stroke_w * 2, anchor, track)
    main = S.text_layer_px(text, kind, px, fill, x, y, anchor, track)
    return [shadow] + layers + [main]


def frame_T3():
    # круг 2: охра западных областей насыщеннее + контур толще/темнее (его слово 31.12)
    fresco = S.ua_map(size=(W, H), west_fill=(199, 108, 34), west_outline=(45, 26, 10),
                       other_fill=(214, 198, 160), other_outline=(55, 34, 16), sea_fill=(188, 176, 142),
                       outline_w_west=6, outline_w_other=4)
    canvas = _finish(fresco)
    canvas = _plaster_extra(canvas).convert("RGBA")
    word_layers = _stroked_word("Раздел", "serif_b", 170, GOLD, (40, 26, 10), 5, W / 2, H * 0.5)
    out = C.over(canvas, *word_layers)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v03", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
