#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v09 «РВАНЫЙ КОЛЛАЖ» (БРИФ-10-ВАРИАНТОВ.md, макет v09).
Упрощение: рваный край — жёсткий зазубренный контур (полигон со случайным смещением узлов), не
истинная бумажная фактура волокон — для неподвижного кадра разницы в гейтах нет."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

PAPER = (225, 218, 200)
BLACK = (18, 16, 14)
RED = (220, 60, 30)

DECLARED_PX = {"T1": 190, "T2": 95, "T3": 240}
TEXT_BOX_T2 = (1200, 310, 1900, 830)   # доп. круг: 3 строки/>=5 слов вместо 2 слов (правка координатора)
TEXT_COLOR_T2 = BLACK

FONTS_CYCLE = [("head", BLACK), ("serif_b", BLACK), ("sans_b", RED), ("black", BLACK)]


def _newsprint_bg():
    im = Image.new("RGB", (W, H), PAPER)
    rng = np.random.default_rng(3)
    d = ImageDraw.Draw(im)
    for y in range(40, H, 26):
        x = 0
        while x < W - 40:
            lw = int(rng.integers(40, 180))
            d.line([(x, y), (x + lw, y)], fill=(170, 164, 150), width=2)
            x += lw + int(rng.integers(10, 30))
    return im


def _torn_mask(w, h, seed=1, jag=16, step=26):
    rng = np.random.default_rng(seed)
    pts = []
    for x in range(0, w + 1, step):
        pts.append((x, rng.integers(0, jag)))
    for y in range(step, h + 1, step):
        pts.append((w - rng.integers(0, jag), y))
    for x in range(w - step, -1, -step):
        pts.append((x, h - rng.integers(0, jag)))
    for y in range(h - step, -1, -step):
        pts.append((rng.integers(0, jag), y))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    return mask.filter(ImageFilter.GaussianBlur(1))


def _fragment(canvas, content, box, angle=0.0, seed=1):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    im = content.resize((w, h), Image.LANCZOS).convert("RGBA")
    mask = _torn_mask(w, h, seed)
    im.putalpha(mask)
    sh, pad = C.shadow_box((w, h), blur=16, a=140)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    canvas.paste(sh, (int(cx - sh.size[0] / 2 + 10), int(cy - sh.size[1] / 2 + 14)), sh)
    rot = im.rotate(angle, expand=True, resample=Image.BICUBIC)
    canvas.paste(rot, (int(cx - rot.size[0] / 2), int(cy - rot.size[1] / 2)), rot)
    return canvas


def _scrap_token(token, kind, px, color, tone, angle):
    f = C.font(kind, px)
    tmp = ImageDraw.Draw(Image.new("L", (4, 4)))
    bbox = tmp.textbbox((0, 0), token, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = 16
    paper = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), tone + (255,))
    dd = ImageDraw.Draw(paper)
    dd.text((pad - bbox[0], pad - bbox[1]), token, font=f, fill=color + (255,))
    return paper.rotate(angle, expand=True, resample=Image.BICUBIC)


def _silhouette_mask(w, h, seed=7):
    """правка координатора (доп. круг): мольфар вырезан ПО КОНТУРУ ФИГУРЫ, не прямоугольником с
    обоями. Нет сегментации/маттинга в движке — грубая рваная обводка силуэта (координатор это
    явно разрешил): фигура в полный рост/по пояс, в шапке, с поднятой левой рукой (держит оберег/
    палку) — полигон построен руками по композиции кадра (кроп cx=0.6,cy=0.48,vzoom=0.12), затем
    край размыт и подёрган шумом (тот же приём, что в окне тумана v10 — рвано, не геометрически)."""
    # «грубая» обводка — чуть шире тела (плечи/рукав/полы кожуха), не впритык по коже, чтобы
    # оставалась узнаваемая силуэт-масса, а не тонкая полоска (координатор прямо разрешил грубость)
    pts_frac = [
        (0.55, 0.0), (0.95, 0.0), (1.00, 0.15), (1.00, 1.00), (0.35, 1.00),
        (0.30, 0.65), (0.22, 0.50), (0.22, 0.35), (0.35, 0.25), (0.42, 0.12),
    ]
    # круг 2 (на рендере видно «призрак» обоев слева от фигуры — шум ±0,6 добавлялся ПО ВСЕМУ полю,
    # включая дальний экстерьер, где база была строго 0; теперь шум подмешивается ТОЛЬКО в полосе
    # перехода блюра (не в чисто-внутренней и не в чисто-внешней зоне) — вне силуэта остаётся
    # честный 0 (прозрачно), внутри — честные 255 (непрозрачно), рвано только на самой кромке
    pts = [(x * w, y * h) for x, y in pts_frac]
    base = Image.new("L", (w, h), 0)
    ImageDraw.Draw(base).polygon(pts, fill=255)
    blurred = base.filter(ImageFilter.GaussianBlur(22))
    bn = np.asarray(blurred, np.float32) / 255.0
    noise = S.perlin_bands(seed=seed, scale=30.0, w=w, h=h)
    edge = (bn > 0.03) & (bn < 0.97)
    out = bn.copy()
    out[edge] = np.clip(out[edge] + (noise[edge] - 0.5) * 1.1, 0, 1)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "L")


def _map_with_torn_west(size, west_fill=(205, 70, 40), west_outline=(90, 30, 20),
                         other_fill=(205, 175, 130), other_outline=(110, 85, 55),
                         sea_fill=(150, 160, 150), offset=40.0, seed=15):
    """правка координатора (доп. круг): западные области не просто закрашены — вырваны ОТДЕЛЬНЫМ
    куском (своя рваная обводка + тень) и сдвинуты на offset px от центра карты; на их прежнем месте
    остаётся дыра цвета моря (эффект «вытащили кусок»). Геометрия — та же kino._ua1_polys(), что и
    в S.ua_map(), здесь только разложена на два слоя вместо одной заливки offset_west."""
    natW, natH = S.W, S.H
    sx, sy = size[0] / natW, size[1] / natH
    base = Image.new("RGB", size, sea_fill)
    d = ImageDraw.Draw(base)
    west_polys = []
    for g, pts in S.Kn._ua1_polys():
        pts_s = [(x * sx, y * sy) for x, y in pts]
        if g in S.WEST_GROUPS:
            west_polys.append(pts_s)
        else:
            d.polygon(pts_s, fill=other_fill, outline=other_outline, width=2)
    west_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    dw = ImageDraw.Draw(west_layer)
    for poly in west_polys:
        dw.polygon(poly, fill=west_fill, outline=west_outline, width=3)
    allx = [p[0] for poly in west_polys for p in poly]
    ally = [p[1] for poly in west_polys for p in poly]
    pad = 20
    bbox = (max(0, int(min(allx) - pad)), max(0, int(min(ally) - pad)),
            min(size[0], int(max(allx) + pad)), min(size[1], int(max(ally) + pad)))
    crop = west_layer.crop(bbox)
    cw, ch = crop.size
    alpha = crop.split()[3]
    blurred = alpha.filter(ImageFilter.GaussianBlur(8))
    noise = S.perlin_bands(seed=seed, scale=30.0, w=cw, h=ch)
    ragged = np.clip(np.asarray(blurred, np.float32) / 255.0 + (noise - 0.5) * 0.55, 0, 1)
    crop.putalpha(Image.fromarray((ragged * 255).astype(np.uint8), "L"))
    sh, shp = C.shadow_box(crop.size, blur=14, a=150)
    cxw, cyw = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
    vx, vy = cxw - size[0] / 2, cyw - size[1] / 2
    n = (vx ** 2 + vy ** 2) ** 0.5 or 1.0
    ox, oy = vx / n * offset, vy / n * offset
    out = base.convert("RGBA")
    px0, py0 = int(bbox[0] + ox), int(bbox[1] + oy)
    out.paste(sh, (px0 - shp + 8, py0 - shp + 10), sh)
    out.paste(crop, (px0, py0), crop)
    return out.convert("RGB")


def _glue_row(canvas, tokens, cx, cy, seed=1, px_range=(160, 200)):
    """круг 2 (гейты поймали: кегль квот T2 брифу 90px, а не 160-200 заголовка — та же функция
    использовалась для headline И quote с одним диапазоном; плюс правый край уезжал за безопасную
    зону — теперь px_range параметризован на вызов)."""
    rng = np.random.default_rng(seed)
    scraps = []
    total_w = 0
    for i, token in enumerate(tokens):
        kind, color = FONTS_CYCLE[i % len(FONTS_CYCLE)]
        px = int(rng.integers(px_range[0], px_range[1] + 1))
        ang = float(rng.uniform(-8, 8))
        tone = (238, 232, 216) if i % 2 == 0 else (224, 216, 196)
        sc = _scrap_token(token, kind, px, color, tone, ang)
        scraps.append(sc)
        total_w += sc.size[0] - 10
    x = cx - total_w / 2
    for sc in scraps:
        y = cy - sc.size[1] / 2 + float(rng.uniform(-10, 10))
        canvas.paste(sc, (int(x), int(y)), sc)
        x += sc.size[0] - 10
    return canvas


def frame_T1():
    # круг 2 (гейты поймали: пустой фон 39,2% > 35% — угловые фрагменты увеличены, придвинуты к краям)
    canvas = _newsprint_bg().convert("RGBA")
    canvas = _fragment(canvas, S.frame_src(S.LVIV, size=(700, 420)), (20, 20, 720, 440), angle=-6, seed=2)
    canvas = _fragment(canvas, S.frame_src(S.UZHHOROD, size=(700, 396)), (1200, 20, 1900, 416), angle=5, seed=3)
    canvas = _fragment(canvas, S.frame_src(S.CARPATHIANS, size=(700, 372)), (20, 650, 720, 1022), angle=4, seed=4)
    canvas = _fragment(canvas, S.frame_src(S.PUTIN_B, size=(1100, 650)), (410, 230, 1510, 880), angle=-2, seed=1)
    canvas = _glue_row(canvas, ["ИЮЛЬ", "2026"], W / 2, 900, seed=9)   # круг 2: запас снизу (кегль 160-200px мог уходить за нижний край при 980)
    return canvas.convert("RGB")


def frame_T2():
    # круг 2 (гейты): кроп укрупнён на 1220x1040 (~61% кадра), сдвинут к мольфару (cx=0.6).
    # доп. круг (координатор): вырез теперь ПО КОНТУРУ ФИГУРЫ (_silhouette_mask), не прямоугольником
    # с обоями; цитата расширена до 3 строк/>=5 слов (было 2 слова) — при узкой полосе справа
    # (1220..1824px, безопасная зона 96px) кегль уменьшен до 65-80px, иначе самая длинная строка
    # не помещается (замер: «именем мольфара» на 95px — 585px, впритык; полный оригинал «сети под
    # именем совсем другого человека карпатского мольфара» туда не ложится ни при каком разумном
    # кегле — слова отобраны по смыслу так, чтобы было ровно 5, короче, чем полная цитата).
    canvas = _newsprint_bg().convert("RGBA")
    figure = S.frame_src(S.MOLFAR_A, size=(1220, 1040), vzoom=0.12, cx=0.6, cy=0.48)
    mask = _silhouette_mask(1220, 1040, seed=5)
    figure = figure.convert("RGBA")
    figure.putalpha(mask)
    # круг 2 (на рендере — «призрак» прямоугольника за фигурой): тень раньше была ПРЯМОУГОЛЬНОЙ
    # (C.shadow_box по figure.size), т.е. занимала всю старую рамку независимо от формы силуэта —
    # теперь тень построена ПО ТОЙ ЖЕ маске (размыта/затемнена), повторяет контур
    sh_alpha = mask.filter(ImageFilter.GaussianBlur(14))
    sh_arr = np.zeros((*sh_alpha.size[::-1], 4), np.uint8)
    sh_arr[:, :, 3] = (np.asarray(sh_alpha, np.float32) * (140 / 255.0)).astype(np.uint8)
    sh = Image.fromarray(sh_arr, "RGBA")
    canvas.paste(sh, (10, 34), sh)
    canvas.paste(figure, (0, 20), figure)
    canvas = _glue_row(canvas, ["…СЕТИ", "ПОД"], 1500, 400, seed=11, px_range=(68, 80))
    canvas = _glue_row(canvas, ["ИМЕНЕМ", "МОЛЬФАРА"], 1500, 570, seed=12, px_range=(62, 72))
    canvas = _glue_row(canvas, ["КАРПАТСКОГО"], 1500, 740, seed=13, px_range=(68, 78))
    return canvas.convert("RGB")


def frame_T3():
    # круг 2 (гейты поймали: пустой фон 69,7%, главный элемент 30,3% — карта была мелкой, 1200x700
    # на холсте 1920x1080 оставляла огромные поля бумаги); карта увеличена до 1500x880 (~61% кадра).
    # круг 3 (ещё БРАК после укрупнения: 53,7%/46,3% — other_fill (238,230,212) оказался В ПРЕДЕЛАХ
    # порога гейта «похож на фон бумаги» (225,218,200), гейт засчитал всю не-западную Украину как
    # пустое поле; цвет области сменён на песочный, заведомо далёкий от тона бумаги), offset_west
    # сохранён («западные области вырваны»)
    # доп. круг (координатор): запад не просто залит другим цветом — вырван отдельным куском со
    # сдвигом 40px и тенью (_map_with_torn_west), прежняя заливка offset_west заменена
    canvas = _newsprint_bg().convert("RGBA")
    base_map = _map_with_torn_west((1500, 880), offset=40.0)
    canvas = _fragment(canvas, base_map, (210, 100, 1710, 980), angle=0, seed=6)
    canvas = _glue_row(canvas, ["РАЗДЕЛ"], W / 2, 210, seed=20, px_range=(230, 250))   # круг 2: запас от верхнего края (кегль ~240px, безопасная зона 96px)
    return canvas.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v09", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
