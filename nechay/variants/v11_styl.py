#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v11 «МИКС» (БРИФ-МИКС.md, раздел 3 «СТИЛЬ-КАДРЫ», 31.12.2026).
Четыре неподвижных кадра T1=3,0с / T2=23,0с / T3=45,0с / T4=52,5с по планам №2, №14, №27, №30
раздела 2 того же брифа. Палитра/шрифт/правило масштаба — раздел 1 БРИФ-МИКС.md: графитово-синий
фон (16,18,30), белый текст (245,245,250), ОДИН акцент — бирюза (64,224,208); шрифт — Arimo-Bold
("sans_b" в движке core.py) — единственный в репозитории широкий современный гротеск без засечек
и без узкого конденса (kind "head"/"head_r" по умолчанию даёт Oswald — узкий конденс, запрещённый
этим брифом; профиль prorok даёт PT Serif — засечки, тоже запрещено; вариативный Arimo-VF.ttf в
репозитории на 31.12.2026 битый — вместо HTML-страницы вместо шрифта, см. отчёт координатору —
поэтому везде используется Arimo-Bold одним начертанием, подписи среднего веса делаются тем же
жирным шрифтом меньшим кеглем, см. отчёт). Каждая надпись — ОДНОЙ строкой (без автопереноса),
под текстом — градиентное затемнение (text_backing_box), а не плашка на весь кадр.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

# ───────────────────────── палитра (раздел 1 БРИФ-МИКС.md)
BG = (16, 18, 30)
WHITE = (245, 245, 250)
TEAL = (64, 224, 208)
CHIP_FILL = (34, 46, 62)   # круг 2 (прогон 53022798937 — гейт T4 «главный элемент» 33.9%<35% БРАК): этот
# цвет был слишком близок к фону BG(16,18,30) — заливка чипа тонула в «пустом поле» measure()
# (расстояние <30 от BG); теперь отличается заметнее (и визуально чип читается на фоне отчётливее)

# ───────────────────────── макет T1 (план №2 «ВЫХОД ГАЗЕТЫ», образец техники — v06_styl._card/paste_rotated)
ARTICLE_BOX = (96, 96, 1824, 880)          # статья ~65% площади кадра, целиком в безопасной зоне 96 px
TEXT_BOX_T1 = (600, 900, 1320, 965)        # подпись-строка под статьёй (не на стыке: ниже ARTICLE_BOX)

# ───────────────────────── макет T2 (план №14 «КИНЕТИЧЕСКИЙ ТЕКСТ (2)»: ЗНАХАРЬ · КОЛДУН справа от лица)
TEXT_BOX_T2 = (1070, 290, 1810, 710)

# ───────────────────────── макет T3 (план №27 «ШТОРКА-ПЕРЕХОД (2) + слово-удар»: верх — Майдан, низ — техника)
TEXT_BOX_T3 = (540, 160, 1380, 420)        # слово ВОЙНА целиком в верхней половине (Майдан), не на стыке (y=540)

# ───────────────────────── макет T4 (план №30 «СТЕК ТЕГОВ»: 2 тега из 4 уже стоят столбиком слева)
CHIP1_BOX = (110, 260, 1050, 580)          # тег «ПУТИН»
VIDEO1_BOX = (1090, 260, 1810, 580)        # его живой фон справа — Путин
CHIP2_BOX = (110, 640, 1050, 960)          # тег «ВОЙНА С РОССИЕЙ»
VIDEO2_BOX = (1090, 640, 1810, 960)        # его живой фон справа — колонна техники
TEXT_BOX_T4 = (110, 260, 1050, 960)        # столбец тегов целиком (для гейта контраста)

# декларации для гейтов (styl_gates.py, ast без импорта модуля)
DECLARED_PX = {
    "T1": {"Украинская правда · 26.07.2026": 44},
    "T2": {"ЗНАХАРЬ": 140, "КОЛДУН": 140},
    "T3": {"ВОЙНА": 220},
    "T4": {"ПУТИН": 80, "ВОЙНА С РОССИЕЙ": 80},
}
LINES = {
    "T1": [("Украинская правда · 26.07.2026", 44)],
    "T2": [("ЗНАХАРЬ", 140), ("КОЛДУН", 140)],
    "T3": [("ВОЙНА", 220)],
    "T4": [("ПУТИН", 80), ("ВОЙНА С РОССИЕЙ", 80)],
}
ELEMENT_BOXES = {
    "T1": [(96, 96, 1824, 880), (600, 900, 1320, 965)],
    "T2": [(1070, 290, 1810, 710)],
    "T3": [(540, 160, 1380, 420)],
    "T4": [(110, 260, 1050, 580), (1090, 260, 1810, 580), (110, 640, 1050, 960), (1090, 640, 1810, 960)],
}
TEXT_COLOR_T1 = WHITE
TEXT_COLOR_T2 = WHITE
TEXT_COLOR_T3 = WHITE
TEXT_COLOR_T4 = WHITE


def wash(im, color=BG, k=0.55):
    """затемнение/заливка фона в графитово-синий — палитра брифа, без тёплой киногрейдировки и без
    зерна/сепии (их слово раздела 1: «без зерна, без сепии, без кино 90-х»)."""
    solid = Image.new("RGB", im.size, color)
    return Image.blend(im.convert("RGB"), solid, k)


def desepia(im, hue_lo=20.0, hue_hi=65.0, sat_min=0.35, keep=0.35):
    """круг 2 (прогон 53022798937 — гейт T2 «доля сепии» 46%>5% БРАК): реальная архивная VHS-плёнка
    (жёлтые обои/освещение интерьера мольфара) тёплая не из-за НАШЕГО фильтра, а из-за самой плёнки —
    в коде T2 никакой сепии/тёплой грейдировки не применялось. «Вымывание» всего кадра к общему BG
    (как в frame_T1.wash()) здесь не годится: оно снижает ЛОКАЛЬНУЮ дисперсию и ломает гейты главного
    элемента/пустого фона (измерено локально на прогоне 53022798937 — пустой фон вырастал до 43-58%).
    Поэтому снижается ТОЛЬКО насыщенность «жёлтых» пикселей (hue 20-65°) — яркость/структура кадра не
    трогается, см. отчёт координатору."""
    hsv = im.convert("HSV")
    a = np.asarray(hsv).astype(np.float32)
    hue = a[:, :, 0] * 360.0 / 255.0
    sat = a[:, :, 1] / 255.0
    mask = (hue >= hue_lo) & (hue <= hue_hi) & (sat > sat_min)
    s = a[:, :, 1]
    s[mask] = s[mask] * keep
    a[:, :, 1] = s
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "HSV").convert("RGB")


def _rect_layer(box, color, alpha=255, blur=0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle(list(box), fill=tuple(color) + (int(alpha),))
    if blur:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    return lay


def _chip(box, radius=26, fill=CHIP_FILL, outline=TEAL, width=3):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(list(box), radius=radius, fill=tuple(fill) + (235,),
                                           outline=tuple(outline) + (255,), width=width)
    return lay


def _panel_outline(box, width=2, color=TEAL):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle(list(box), outline=tuple(color) + (255,), width=width)
    return lay


def _teal_dot(xy, r=7):
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    x, y = xy
    d.ellipse([(x - r) * S.SS, (y - r) * S.SS, (x + r) * S.SS, (y + r) * S.SS], fill=TEAL + (255,))
    return C.done(lay)


def _panel_layer(spec, box, tt=1.0, d=3.0, **override):
    x0, y0, x1, y1 = box
    im = S.frame_src(spec, tt=tt, d=d, size=(x1 - x0, y1 - y0), **override)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(im.convert("RGBA"), (int(x0), int(y0)))
    return lay


def frame_T1():
    """план №2 — ВЫХОД ГАЗЕТЫ: статья «Украинская правда» ≥60% кадра, лёгкий наклон, тень; фон — Путин
    затемнённый в графитово-синий (не сепия)."""
    bg = S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)
    bg = wash(bg, BG, 0.55)
    canvas = bg.convert("RGBA")
    art = S.Kn.doc_img("putin_ukrpravda_2026_view.png")
    x0, y0, x1, y1 = ARTICLE_BOX
    art_im = art.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    canvas = S.paste_rotated(canvas, art_im.convert("RGBA"), ((x0 + x1) / 2, (y0 + y1) / 2), angle=-2.0,
                              shadow_offset=(20, 26), shadow_blur=28, shadow_alpha=170)
    canvas = canvas.convert("RGBA")
    backing = S.text_backing_box(TEXT_BOX_T1, alpha=0.6, pad=0, radius=18, blur=22, color=BG)
    cx = (TEXT_BOX_T1[0] + TEXT_BOX_T1[2]) / 2
    cap = S.text_layer_px("Украинская правда · 26.07.2026", "sans_b", 44, WHITE, cx, 942, anchor="ms", track=0.01)
    dot = _teal_dot((TEXT_BOX_T1[0] - 24, 936))
    out = C.over(canvas, backing, dot, cap)
    return out.convert("RGB")


def frame_T2():
    """план №14 — КИНЕТИЧЕСКИЙ ТЕКСТ (2): мольфар крупно + два слова-удара ЗНАХАРЬ · КОЛДУН справа от
    лица, каждое ОДНОЙ строкой 140 px."""
    bg = S.frame_src(S.MOLFAR_A, tt=1.0, d=3.0, vzoom=0.55, cx=0.32, cy=0.22)
    bg = desepia(bg)   # архивная плёнка этого интерьера сама по себе жёлтая — палитра брифа (графит/
    # бирюза) не допускает сепию даже «естественную», см. desepia()
    canvas = bg.convert("RGBA")
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.55, pad=0, radius=24, blur=26, color=BG)
    rule = _rect_layer((TEXT_BOX_T2[0] - 16, TEXT_BOX_T2[1], TEXT_BOX_T2[0] - 10, TEXT_BOX_T2[3]), TEAL, 220)
    w1 = S.text_layer_px("ЗНАХАРЬ", "sans_b", 140, WHITE, 1430, 460, anchor="ms", track=0.02)
    w2 = S.text_layer_px("КОЛДУН", "sans_b", 140, WHITE, 1430, 640, anchor="ms", track=0.02)
    out = C.over(canvas, backing, rule, w1, w2)
    return out.convert("RGB")


def frame_T3():
    """план №27 — ШТОРКА-ПЕРЕХОД (2) + слово-удар: верхняя половина кадра ещё Майдан, нижняя уже
    колонна техники, линия раздела бирюзовая; слово ВОЙНА 220 px целиком в верхней половине (не на
    стыке)."""
    # круг 2 (прогон 53022798937 — контраст T3 3.9:1<4.5 БРАК): баковый vzoom=0.8/cy=0.22 в MAIDAN
    # рассчитан на кадр 1920x1080 этого же плана внутри K1 — на половинном по высоте окне (1920x540)
    # C.cover с тем же vzoom давал экстремальный крупный план нечитаемого розового пятна (почти без
    # контраста под текстом); здесь override — нейтральный кадр (без лишнего зума), центр кадра
    top = S.frame_src(S.MAIDAN, tt=1.2, d=3.0, size=(W, H // 2), vzoom=1.0, cx=0.5, cy=0.5)
    bottom = S.frame_src(S.WARTECH, tt=1.0, d=3.0, size=(W, H - H // 2))
    canvas = Image.new("RGB", (W, H))
    canvas.paste(top, (0, 0))
    canvas.paste(bottom, (0, H // 2))
    canvas = canvas.convert("RGBA")
    glow = _rect_layer((0, H // 2 - 22, W, H // 2 + 22), TEAL, 70, blur=18)
    line = _rect_layer((0, H // 2 - 3, W, H // 2 + 3), TEAL, 255)
    backing = S.text_backing_box(TEXT_BOX_T3, alpha=0.7, pad=0, radius=24, blur=26, color=BG)   # круг 2:
    # 0.55 не хватало (контраст 3.9:1) — поднято, как в v01 T2 (его слово 31.12 круг 2 про контраст)
    word = S.text_layer_px("ВОЙНА", "sans_b", 220, WHITE, 960, 340, anchor="ms", track=0.02)
    out = C.over(canvas, glow, line, backing, word)
    return out.convert("RGB")


def frame_T4():
    """план №30 — СТЕК ТЕГОВ: на момент T4=52,5с (1,4 с из 4,4 с плана) успели встать два тега из
    четырёх — ПУТИН и ВОЙНА С РОССИЕЙ, каждый ОДНОЙ строкой (80 px), столбиком слева, у каждого свой
    живой фон справа в той же строке."""
    canvas = Image.new("RGB", (W, H), BG).convert("RGBA")
    vid1 = _panel_layer(S.PUTIN_A, VIDEO1_BOX, tt=1.0, d=3.0)
    vid2 = _panel_layer(S.WARTECH, VIDEO2_BOX, tt=1.0, d=3.0)
    out1 = _panel_outline(VIDEO1_BOX)
    out2 = _panel_outline(VIDEO2_BOX)
    chip1 = _chip(CHIP1_BOX)
    chip2 = _chip(CHIP2_BOX)
    cx1 = (CHIP1_BOX[0] + CHIP1_BOX[2]) / 2
    cy1 = (CHIP1_BOX[1] + CHIP1_BOX[3]) / 2
    cx2 = (CHIP2_BOX[0] + CHIP2_BOX[2]) / 2
    cy2 = (CHIP2_BOX[1] + CHIP2_BOX[3]) / 2
    t1 = S.text_layer_px("ПУТИН", "sans_b", 80, WHITE, cx1, cy1 + 28, anchor="ms", track=0.02)
    t2 = S.text_layer_px("ВОЙНА С РОССИЕЙ", "sans_b", 80, WHITE, cx2, cy2 + 28, anchor="ms", track=0.01)
    out = C.over(canvas, vid1, vid2, out1, out2, chip1, chip2, t1, t2)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v11", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3, "T4": frame_T4})
