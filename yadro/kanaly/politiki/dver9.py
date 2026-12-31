#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт» — сквозной образ «дверь» (п.3 задания, второй круг правок 29.12). Рисуется
кодом, занимает треть кадра по ширине, высота 70-80% кадра, затемняет подложку до 55-65%
(DIM_BY_TYPE в shot9.py). Состояния 1-8 (9 — настоящая съёмка, не в движке). Единственный элемент,
которому разрешено показываться больше двух раз на фильм.

КОНВЕНЦИЯ МАСШТАБА: весь холст `im` в этом файле — НАТИВНЫЙ W×H (без супersampling); рисуем на нём
координатами как есть, без «* SS». Супersampling (SS) используется только ВНУТРИ отдельных вложенных
карточек (_door_leaf, _nato_rose), которые строятся на своём маленьком SS-холсте и потом уменьшаются
до нативного размера перед вклейкой — так же, как C.text_layer()/C.font() делают по всему движку."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C
from core import W, H, SS

WOOD = (92, 62, 38); WOOD_DARK = (62, 40, 24); WOOD_HI = (142, 102, 62)
BRASS = (214, 176, 84); BRASS_HI = (250, 226, 160)
WARM = (255, 196, 120)
NATO_BLUE = (24, 46, 108)

DOOR_W_FRAC = 0.62     # доля своей трети, которую занимает сама створка (остальное — косяк)
DOOR_H = H * 0.76      # высота двери — 70-80% кадра
DOOR_BOTTOM = H * 0.84   # оставляет видимую полосу пола под дверью (его слово 29.12: свет/тени не читались — некуда было их класть)
DOOR_TOP = DOOR_BOTTOM - DOOR_H
JAMB = 26.0            # глубина косяка, px


def _panel_rect(side):
    pw = int(W / 3)
    if side == "right": return (W - pw, 0, W, H)
    return (0, 0, pw, H)


def _door_geom(side):
    x0, _, x1, _ = _panel_rect(side)
    pw = x1 - x0
    leaf_w = pw * DOOR_W_FRAC
    cx = x0 + pw / 2
    return cx - leaf_w / 2, DOOR_TOP, cx + leaf_w / 2, DOOR_BOTTOM


def _jamb(im, fx0, fy0, fx1, fy1):
    """косяк с глубиной 20-30px (светлее/темнее по сторонам — иллюзия объёма) + тень от косяка на
    полотне (тёмная растушёванная полоска у внутреннего края, без отдельного слоя — проще и надёжнее)."""
    d = ImageDraw.Draw(im)
    d.rectangle([fx0 - JAMB, fy0 - JAMB, fx1 + JAMB, fy1], fill=WOOD_DARK + (255,))
    d.rectangle([fx0 - JAMB, fy0 - JAMB, fx0 - JAMB + 10, fy1], fill=(40, 26, 16, 255))
    d.rectangle([fx1 + JAMB - 10, fy0 - JAMB, fx1 + JAMB, fy1], fill=(126, 92, 56, 255))
    for i in range(22):
        a = int(130 * (1 - i / 22))
        d.line([(fx0 + i, fy0), (fx0 + i, fy1)], fill=(0, 0, 0, a))
        d.line([(fx1 - i, fy0), (fx1 - i, fy1)], fill=(0, 0, 0, a))


def _bevel_panel(cd, x0, y0, x1, y1, s):
    """филёнка — прямоугольная панель с фаской (светлый верх-лево, тёмный низ-право), координаты в
    единицах СВОЕЙ SS-карточки (умножаются на s внутри)."""
    cd.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=WOOD_DARK + (255,))
    inset = 6
    cd.rectangle([(x0 + inset) * s, (y0 + inset) * s, (x1 - inset) * s, (y1 - inset) * s], fill=WOOD + (255,))
    lw = max(1, int(3 * s))
    cd.line([(x0 + inset) * s, (y1 - inset) * s, (x0 + inset) * s, (y0 + inset) * s], fill=WOOD_HI + (220,), width=lw)
    cd.line([(x0 + inset) * s, (y0 + inset) * s, (x1 - inset) * s, (y0 + inset) * s], fill=WOOD_HI + (220,), width=lw)
    cd.line([(x1 - inset) * s, (y0 + inset) * s, (x1 - inset) * s, (y1 - inset) * s], fill=(30, 20, 12, 220), width=lw)
    cd.line([(x0 + inset) * s, (y1 - inset) * s, (x1 - inset) * s, (y1 - inset) * s], fill=(30, 20, 12, 220), width=lw)


_ROSE_CACHE = {}
def _nato_rose(r):
    """компасная роза НАТО: синий круг, 4 длинных + 4 коротких белых луча — читается на 960px плитке."""
    key = round(r)
    if key in _ROSE_CACHE: return _ROSE_CACHE[key]
    s = SS; d_ = max(2, int(r * 2 * s)); im = Image.new("RGBA", (d_, d_), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    cx = cy = d_ / 2; R = r * s
    dd.ellipse([cx - R, cy - R, cx + R, cy + R], fill=NATO_BLUE + (255,), outline=(240, 240, 244, 255), width=max(1, int(3 * s)))
    for i in range(8):
        ang = i * math.pi / 4; long_ = (i % 2 == 0)
        L = R * (0.82 if long_ else 0.46); w = R * (0.14 if long_ else 0.09)
        bx, by = cx + L * math.cos(ang), cy + L * math.sin(ang)
        px, py = -math.sin(ang) * w, math.cos(ang) * w
        dd.polygon([(cx, cy), (bx + px, by + py), (bx, by), (bx - px, by - py)], fill=(240, 240, 244, 255))
    im = im.resize((max(1, int(d_ / s)), max(1, int(d_ / s))), Image.LANCZOS)
    _ROSE_CACHE[key] = im
    return im


def _door_leaf(im, x0, y0, x1, y1, open_deg=0.0, hinge="left", nato=False):
    """одна створка: ширина сокращается по cos(угла) при открывании (перспективное сокращение), две
    филёнки с фаской, латунная ручка с бликом, эмблема НАТО опционально. Строится на своей SS-карточке
    и уменьшается до нативного размера перед вклейкой в `im`."""
    s = SS
    w = x1 - x0; k = math.cos(math.radians(open_deg))
    nw = max(4, w * max(0.04, k))
    x0l = x0 if hinge == "left" else x1 - nw
    cw_px, ch_px = max(2, int(nw)), max(2, int(y1 - y0))
    card = Image.new("RGBA", (cw_px * s, ch_px * s), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rectangle([0, 0, cw_px * s, ch_px * s], fill=WOOD + (255,))
    # створка почти рёбром к камере (сильно распахнута) — слишком узко для филёнок/ручки, оставляем
    # просто доску дерева (иначе фаска даёт x1<x0: pad/inset не помещаются в cw_px)
    narrow = cw_px < 46
    pad = min(max(10, int(cw_px * 0.12)), max(2, cw_px // 2 - 8)) if not narrow else 0
    gap = max(8, int(ch_px * 0.04)); panel_h = (ch_px - 3 * gap) * 0.5
    if not narrow:
        _bevel_panel(cd, pad, gap, cw_px - pad, gap + panel_h, s)
        _bevel_panel(cd, pad, gap * 2 + panel_h, cw_px - pad, gap * 2 + panel_h * 2, s)
        hx = (cw_px - 20) if hinge == "left" else 20; hy = ch_px * 0.52
        cd.ellipse([(hx - 11) * s, (hy - 15) * s, (hx + 11) * s, (hy + 15) * s], fill=BRASS + (255,))
        cd.ellipse([(hx - 4) * s, (hy - 9) * s, (hx + 2) * s, (hy - 3) * s], fill=BRASS_HI + (255,))
    if nato and not narrow:
        rose = _nato_rose(min(cw_px, ch_px) * 0.42)
        card.alpha_composite(rose.resize((rose.size[0] * s, rose.size[1] * s), Image.LANCZOS),
                              (int(cw_px * s / 2 - rose.size[0] * s / 2), int(ch_px * s * 0.3 - rose.size[1] * s / 2)))
    card = card.resize((cw_px, ch_px), Image.LANCZOS)
    im.alpha_composite(card, (int(x0l), int(y0)))
    return nw


def _floor_and_light(im, fx0, fy0, fx1, fy1, leak, long_shadow=False):
    """пол (горизонт на 2/3 высоты зоны) + тёплый свет из-под двери конусом ~40°, затухающий; две
    вытянутые тени людей по обе стороны полосы света (видны, когда leak > 0). Полоса пола под дверью
    (fy1..H) узкая — свет/тени считаются в ЕЁ реальных границах, а не фиксированным шагом (его слово
    29.12: «свет/тени не читались» — раньше они почти целиком уезжали за нижний край кадра)."""
    horizon_y = H * (2.0 / 3.0)
    floor = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(floor)
    fd.polygon([(fx0 - 60, horizon_y), (fx1 + 60, horizon_y), (fx1 + 140, H), (fx0 - 140, H)], fill=(34, 30, 28, 120))
    im.alpha_composite(floor)
    avail = max(24.0, H - fy1)   # сколько пола реально видно под дверью
    if leak <= 0.01: return
    cx = (fx0 + fx1) / 2; cy = fy1; nsteps = 5; step = avail / nsteps
    cone = Image.new("RGBA", im.size, (0, 0, 0, 0)); cdd = ImageDraw.Draw(cone)
    for i in range(nsteps):   # конус ~40° раскрытия (spread растёт), затухает с удалением от двери
        frac = 1 - i / nsteps
        spread = (fx1 - fx0) * (0.42 + 0.22 * i / nsteps)
        yy = cy + i * step
        hh = max(10.0, step * 0.9)
        cdd.ellipse([cx - spread, yy - hh * 0.4, cx + spread, yy + hh], fill=WARM + (int(205 * frac * leak),))
    im.alpha_composite(cone.filter(ImageFilter.GaussianBlur(10)))
    # прямо у порога — яркая узкая полоса без блюра (жёсткая кромка света из-под двери)
    strip = Image.new("RGBA", im.size, (0, 0, 0, 0)); std = ImageDraw.Draw(strip)
    std.rectangle([cx - (fx1 - fx0) * 0.46, cy - 3, cx + (fx1 - fx0) * 0.46, cy + 10], fill=WARM + (int(230 * leak),))
    im.alpha_composite(strip.filter(ImageFilter.GaussianBlur(2)))
    # тени людей перед дверью: длиннее/темнее на zakryta_svet — до 45% высоты зоны (п.8, 29.12, 3-й
    # круг); зона = вся высота кадра (дверь на всю треть по ширине), поэтому длина меряется от H, а
    # не от узкой полосы пола (тень лежит плашмя, вертикальная глубина ей не нужна).
    shadow_a = 235 if long_shadow else 200
    for sgn in (-1, 1):
        ox = cx + sgn * (fx1 - fx0) * 0.5
        by = cy + min(avail * 0.35, 18)
        L = H * 0.45 if long_shadow else min(avail * 0.75, 95)
        depth = max(16.0, avail * 0.5) if not long_shadow else max(30.0, avail * 0.9)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sdd = ImageDraw.Draw(sh)
        body = [(ox, by), (ox + sgn * L * 0.55, by + depth * 0.36), (ox + sgn * L, by + depth * 0.24),
                (ox + sgn * L, by + depth), (ox, by + depth * 0.84)]
        sdd.polygon(body, fill=(8, 6, 6, int(shadow_a * leak)))
        sdd.ellipse([ox + sgn * L - 20, by - depth * 0.1, ox + sgn * L + 20, by + depth * 0.56], fill=(8, 6, 6, int(shadow_a * leak)))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))


def _flash_disc(im, x, y, r, a):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(220 * a)))
    for i in range(8):
        ang = i * math.pi / 4
        d.line([(x, y), (x + math.cos(ang) * r * 2.2, y + math.sin(ang) * r * 2.2)], fill=(255, 255, 255, int(160 * a)), width=2)
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))


def _journalist(im, x, y, h, flip=False):
    """простой силуэт журналиста (голова+плечи+корпус) с камерой на плече."""
    d = ImageDraw.Draw(im); sgn = -1 if flip else 1
    hd_r = h * 0.11
    d.ellipse([x - hd_r, y - h, x + hd_r, y - h + 2 * hd_r], fill=(10, 10, 12, 235))
    body = [(x - h * 0.16, y - h + 2 * hd_r), (x + h * 0.16, y - h + 2 * hd_r), (x + h * 0.20, y), (x - h * 0.20, y)]
    d.polygon(body, fill=(10, 10, 12, 235))
    cam_x = x + sgn * h * 0.22; cam_y = y - h + 2 * hd_r + h * 0.1
    d.rectangle([cam_x - h * 0.1, cam_y - h * 0.06, cam_x + h * 0.1, cam_y + h * 0.06], fill=(16, 16, 18, 235))


def _key_light(im, fx0, fy0, fx1, fy1):
    """ровный ключевой свет на весь проём всегда — тёмное дерево на тёмном фоне иначе сливается в
    чёрное (его слово 29.12: «ПУСТОЙ КАДР»)."""
    key = Image.new("RGBA", im.size, (0, 0, 0, 0)); kd = ImageDraw.Draw(key)
    kd.ellipse([fx0 - 60, fy0 - 120, fx1 + 60, fy0 + 420], fill=(255, 238, 205, 55))
    im.alpha_composite(key.filter(ImageFilter.GaussianBlur(40)))


def _journalists_and_flashes(im, side, fx0, fx1, fy1, t):
    """5-7 силуэтов журналистов разного роста (высота 35-40% высоты двери, п.8, 29.12, 3-й круг) с
    камерой на плече, СНАРУЖИ у косяка; мягкий свет на кучке, иначе чёрным по чёрному."""
    rng_seed = 0 if side == "right" else 1
    n = 7
    h_min, h_max = DOOR_H * 0.35, DOOR_H * 0.40
    outside_x = fx0 - JAMB - 30 if side == "right" else fx1 + JAMB + 30
    step = -42 if side == "right" else 42
    lit = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lit)
    cx = outside_x + step * n / 2
    ld.ellipse([cx - 260, fy1 - h_max - 40, cx + 260, fy1 + 30], fill=(210, 200, 190, 46))
    im.alpha_composite(lit.filter(ImageFilter.GaussianBlur(28)))
    for i in range(n):
        hh = h_min + (h_max - h_min) * ((i % 3) / 2.0)
        jx = outside_x + i * step
        if -40 < jx < W + 40: _journalist(im, jx, fy1 + 4, hh, flip=(side == "right"))
    frame_i = int(t * 25)
    for i in range(n):
        seed = (frame_i // 3 + i * 17 + rng_seed * 5) % 17   # по 2-3 кадра, случайно, не слишком редко
        if seed == 0:
            jx = outside_x + i * step + 12
            _flash_disc(im, jx, fy1 - h_min * 0.75 - (i % 3) * 20, 16, 1.0)


def dver(state, side, t, dur, word=None, text=None):
    """слой W×H (RGBA) с дверью в своей трети кадра; t — секунда внутри показа (0..dur)."""
    fx0, fy0, fx1, fy1 = _door_geom(side)
    hinge = "left" if side == "right" else "right"
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    k = C.clamp(t / max(dur, 0.1))

    word_show = None; text_show = None; shake = 0.0; journal = None

    if state == 1:   # zakryta_svet
        _floor_and_light(im, fx0, fy0, fx1, fy1, 1.0, long_shadow=True)
        _jamb(im, fx0, fy0, fx1, fy1)
        _door_leaf(im, fx0, fy0, fx1, fy1, 0.0, hinge)
    elif state == 2:   # palata — приоткрыта на 20°, лампа внутри, свет растёт
        leak = 0.4 + 0.5 * k
        _floor_and_light(im, fx0, fy0, fx1, fy1, leak)
        _jamb(im, fx0, fy0, fx1, fy1)
        gap_w = (fx1 - fx0) * 0.35
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse([fx1 - gap_w, fy0, fx1 + 10, fy1], fill=(255, 240, 210, int(170 * leak)))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26)))
        _door_leaf(im, fx0, fy0, fx1, fy1, 20.0, hinge)
    elif state == 3:   # nato_vostok — двустворчатая, эмблема НАТО, расходится на восток
        ang = 62.0 * C.out_cubic(k)
        _floor_and_light(im, fx0, fy0, fx1, fy1, 0.3 + 0.5 * k)
        _jamb(im, fx0, fy0, fx1, fy1)
        midx = (fx0 + fx1) / 2
        _door_leaf(im, fx0, fy0, midx, fy1, ang, "left", nato=True)
        _door_leaf(im, midx, fy0, fx1, fy1, ang, "right", nato=True)
        if ang > 20:
            glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.rectangle([midx, fy0, midx + (ang - 20) * 4, fy1], fill=(235, 238, 248, 150))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(16)))
    elif state == 4:   # helsinki_zakryta — двустворчатая закрыта, журналисты, вспышки
        _floor_and_light(im, fx0, fy0, fx1, fy1, 0.15)
        _jamb(im, fx0, fy0, fx1, fy1)
        midx = (fx0 + fx1) / 2
        _door_leaf(im, fx0, fy0, midx, fy1, 0.0, "left", nato=True)
        _door_leaf(im, midx, fy0, fx1, fy1, 0.0, "right", nato=True)
        journal = True
    elif state == 5:   # helsinki_otkryta — створки расходятся, вспышки, слово остаётся за порогом
        ang = 70.0 * C.out_cubic(k); leak = 0.4 + 0.6 * k
        _floor_and_light(im, fx0, fy0, fx1, fy1, leak)
        _jamb(im, fx0, fy0, fx1, fy1)
        midx = (fx0 + fx1) / 2
        _door_leaf(im, fx0, fy0, midx, fy1, ang, "left")
        _door_leaf(im, midx, fy0, fx1, fy1, ang, "right")
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.rectangle([midx - 30, fy0, midx + 30, fy1], fill=(255, 255, 255, int(170 * k)))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(20)))
        journal = True
        if word: word_show = word
    elif state == 6:   # kiev_raspahnuta — распахнута, на пороге знак вопроса/слово
        _floor_and_light(im, fx0, fy0, fx1, fy1, 0.5)
        _jamb(im, fx0, fy0, fx1, fy1)
        _door_leaf(im, fx0, fy0, (fx0 + fx1) / 2, fy1, 85.0, "left")
        text_show = word or text or "?"
    elif state == 7:   # istanbul_schel — закрыта, в щели край стола и стакан
        _jamb(im, fx0, fy0, fx1, fy1)
        _door_leaf(im, fx0, fy0, fx1, fy1, 7.0 + 1.0 * math.sin(t * 1.0), hinge)
        gap_x = fx1 - 8
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.rectangle([gap_x, fy1 - 150, gap_x + 22, fy1], fill=(200, 178, 140, 190))
        im.alpha_composite(glow)
        import ikon9 as I
        lay = I.ikon("glass_whole", 1.0, gap_x + 14, fy1 - 60, size=56, t=t, anim="puls")
        if lay is not None: im = C.over(im, lay).convert("RGBA")
    elif state == 8:   # zahlop — захлопывается, дата проступает, удар, дрожание кадра
        ang = max(0.0, 40.0 * (1 - C.clamp(t / 0.6))); leak = 0.3 * C.clamp(1 - t / 0.6)
        _floor_and_light(im, fx0, fy0, fx1, fy1, leak)
        _jamb(im, fx0, fy0, fx1, fy1)
        _door_leaf(im, fx0, fy0, fx1, fy1, ang, hinge)
        if t > 0.55:
            flash = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(flash)
            fd.rectangle([fx0, fy0, fx1, fy1], fill=(255, 255, 255, int(130 * C.clamp((0.75 - t) / 0.2))))
            im.alpha_composite(flash)
        if text and t > 0.55:
            shake = max(0.0, 1 - (t - 0.55) / 0.3)
            text_show = text
    else:
        raise RuntimeError("DVER9: неизвестное состояние двери %r (допустимо 1..8)" % state)

    _key_light(im, fx0, fy0, fx1, fy1)

    if journal:
        _journalists_and_flashes(im, side, fx0, fx1, fy1, t)

    if word_show:   # «УКРАИНА» — крупно (≥56px), отрывается от листа и остаётся ПО ЭТУ сторону порога
        midx = (fx0 + fx1) / 2
        fall = C.clamp((t - dur * 0.5) / max(dur * 0.45, 0.1))
        fy = fy1 - 50 - fall * 12
        lay = C.text_layer([word_show.upper()], "head", 60, C.WHITE, midx, fy, "ms", 0.06, a=C.clamp(t / 0.3))
        im = C.over(im, lay).convert("RGBA")
        d2 = ImageDraw.Draw(im)
        d2.rectangle([midx - 100, fy + 20, midx + 100, fy + 26], fill=C.RED + (int(220 * C.clamp(t / 0.3)),))

    if text_show:
        midx = (fx0 + fx1) / 2; midy = (fy0 + fy1) / 2
        is_q = (text_show == "?")
        px = 150 if is_q else 70   # знак вопроса ≥120px высотой, дата ≥64px
        pulse = (1.0 + 0.05 * math.sin(t * 3.0)) if is_q else 1.0
        jx = float(np.random.default_rng(int(t * 97) + 1).normal(0, shake * 3)) if shake > 0 else 0.0
        jy = float(np.random.default_rng(int(t * 131) + 2).normal(0, shake * 3)) if shake > 0 else 0.0
        lay = C.text_layer([text_show.upper()], "head", int(px * pulse), C.RED if is_q else C.WHITE,
                            midx + jx, midy + jy, "mm", 0.04, a=C.clamp(t / 0.3))
        im = C.over(im, lay).convert("RGBA")

    a_in = C.clamp(t / 0.3); a_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
    return C.alpha(im, min(a_in, a_out))


STATES = {1: "zakryta_svet", 2: "palata", 3: "nato_vostok", 4: "helsinki_zakryta", 5: "helsinki_otkryta",
          6: "kiev_raspahnuta", 7: "istanbul_schel", 8: "zahlop"}
