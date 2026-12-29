#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт» — сквозной образ «дверь» (п.3 задания). Рисуется кодом, занимает правую
или левую треть кадра, живёт 3–4 с, движется в каждом кадре. Состояния 1–8 (9 — настоящая съёмка,
в движке не используется). Единственный элемент, которому разрешено показываться больше двух раз
на фильм (гейт gates9.gate_repeat делает для type=obraz_dver исключение)."""
import math
from PIL import Image, ImageDraw, ImageFilter
import core as C
from core import W, H, SS

WOOD = (92, 62, 38); WOOD_HI = (142, 102, 62); BRASS = (214, 176, 84); WARM = (255, 196, 120)
NATO_BLUE = (18, 38, 92)


def _panel_rect(side):
    pw = int(W / 3)
    if side == "right": return (W - pw, 0, W, H)
    return (0, 0, pw, H)


def _door_leaf(d, x0, y0, x1, y1, open_deg=0.0, hinge="left"):
    """одна створка под углом open_deg (0 — закрыта вровень с проёмом, >0 — распахнута); рисуется как
    трапеция, сужающаяся в сторону открытия (простая иллюзия поворота по вертикальной оси)."""
    w = x1 - x0; k = math.cos(math.radians(open_deg))
    nw = max(4, w * max(0.05, k))
    if hinge == "left":
        pts = [(x0, y0), (x0 + nw, y0), (x0 + nw, y1), (x0, y1)]
    else:
        pts = [(x1 - nw, y0), (x1, y0), (x1, y1), (x1 - nw, y1)]
    d.polygon([(px * SS, py * SS) for px, py in pts], fill=WOOD + (255,))
    d.rectangle([(pts[0][0] + 6) * SS, (pts[0][1] + 10) * SS, (pts[1][0] - 6) * SS, (pts[3][1] - 10) * SS], outline=WOOD_HI + (255,), width=4 * SS)
    # ручка латунь — на свободном (не петлевом) крае
    hx = pts[1][0] - 18 if hinge == "left" else pts[0][0] + 18
    hy = (y0 + y1) / 2
    d.ellipse([(hx - 7) * SS, (hy - 7) * SS, (hx + 7) * SS, (hy + 7) * SS], fill=BRASS + (255,))
    return nw


def dver(state, side, t, dur, word=None, text=None, ang_ps=None):
    """слой W×H (RGBA) с дверью в своей трети кадра; t — секунда внутри показа (0..dur)."""
    x0, y0, x1, y1 = _panel_rect(side)
    # холст в SS (супersampling) — координаты ниже уже умножаются на SS везде по файлу;
    # I.ikon()/C.text_layer() отдают слой (W,H) — C.over() сам подгонит размер при компоновке.
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    k = C.clamp(t / max(dur, 0.1))
    frame_in = (x0 + (x1 - x0) * 0.1, y0 + H * 0.06, x1 - (x1 - x0) * 0.1, y1 - H * 0.04)
    fx0, fy0, fx1, fy1 = frame_in
    d.rectangle([fx0 * SS - 10 * SS, fy0 * SS - 10 * SS, fx1 * SS + 10 * SS, fy1 * SS + 10 * SS], outline=(20, 14, 8, 255), width=14 * SS)
    # ровный ключевой свет на весь проём всегда (не только в состояниях с явной подсветкой) — без
    # него тёмное дерево на тёмном фоне типа none/darken почти сливалось в чёрное (проба 29.12)
    key = Image.new("RGBA", im.size, (0, 0, 0, 0)); kd = ImageDraw.Draw(key)
    kd.ellipse([(fx0 - 60) * SS, (fy0 - 120) * SS, (fx1 + 60) * SS, (fy0 + 420) * SS], fill=(255, 238, 205, 60))
    im.alpha_composite(key.filter(ImageFilter.GaussianBlur(40 * SS)))
    d = ImageDraw.Draw(im)

    if state == 1:   # zakryta_svet — закрыта, из-под неё полоса тёплого света, две тени на полу
        _door_leaf(d, fx0, fy0, fx1, fy1, 0.0)
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.rectangle([fx0 * SS, (fy1 - 4) * SS, fx1 * SS, (fy1 + 10) * SS], fill=WARM + (220,))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10 * SS)))
        sway = 18 * math.sin(t * 1.4)
        for sgn, ox in ((-1, -40), (1, 60)):
            tw = 70 + 20 * math.sin(t * 1.1 + sgn)
            d.polygon([((fx0 + fx1) / 2 + ox * SS, (fy1 + 6) * SS), ((fx0 + fx1) / 2 + (ox + sgn * tw + sway) * SS, (fy1 + 60) * SS),
                       ((fx0 + fx1) / 2 + (ox + sgn * 18) * SS, (fy1 + 60) * SS)], fill=(10, 8, 6, 140))
    elif state == 2:   # palata — больничная палата, приоткрыта на 20°, лампа внутри, свет растёт
        _door_leaf(d, fx0, fy0, fx1, fy1, 20.0)
        gap_w = (fx1 - fx0) * 0.35
        lamp = C.clamp(t / max(dur, 0.1))
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse([(fx1 - gap_w) * SS, fy0 * SS, (fx1 + 10) * SS, fy1 * SS], fill=(255, 240, 210, int(200 * lamp)))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26 * SS)))
    elif state == 3:   # nato_vostok — двустворчатая, эмблема НАТО, расходится на восток (вправо)
        ang = 55.0 * C.out_cubic(k)
        midx = (fx0 + fx1) / 2
        _door_leaf(d, fx0, fy0, midx, fy1, ang, hinge="left")
        _door_leaf(d, midx, fy0, fx1, fy1, ang, hinge="right")
        import ikon9 as I
        lay = I.ikon("nato_star", 1.0, (fx0 + midx) / 2, (fy0 + fy1) / 2, size=90, color=C.WHITE, accent=C.RED, t=t, anim="puls")
        if lay is not None: im = C.over(im, lay)
        d = ImageDraw.Draw(im)
        if ang > 25:
            glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.rectangle([midx * SS, fy0 * SS, (midx + (ang - 25) * 3) * SS, fy1 * SS], fill=(230, 232, 240, 160))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14 * SS)))
    elif state == 4:   # helsinki_zakryta — двустворчатая закрыта, силуэты журналистов, вспышки
        _door_leaf(d, fx0, fy0, (fx0 + fx1) / 2, fy1, 0.0, hinge="left")
        _door_leaf(d, (fx0 + fx1) / 2, fy0, fx1, fy1, 0.0, hinge="right")
        for i in range(4):
            cx = fx0 - 30 + i * 22; cy = fy1 - 10
            d.ellipse([(cx - 7) * SS, (cy - 60) * SS, (cx + 7) * SS, (cy - 46) * SS], fill=(10, 10, 12, 230))
            d.polygon([(cx - 12) * SS, cy * SS, (cx + 12) * SS, cy * SS, (cx + 8) * SS, (cy - 46) * SS, (cx - 8) * SS, (cy - 46) * SS], fill=(10, 10, 12, 230))
        if int(t * 3) % 2 == 0:
            fl = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
            fd.ellipse([(fx0 - 50) * SS, (fy1 - 90) * SS, (fx0 - 20) * SS, (fy1 - 60) * SS], fill=(255, 255, 255, 220))
            im.alpha_composite(fl.filter(ImageFilter.GaussianBlur(6 * SS)))
    elif state == 5:   # helsinki_otkryta — створки расходятся, вспышки бьют в зал, слово остаётся за порогом
        ang = 70.0 * C.out_cubic(k)
        midx = (fx0 + fx1) / 2
        _door_leaf(d, fx0, fy0, midx, fy1, ang, hinge="left")
        _door_leaf(d, midx, fy0, fx1, fy1, ang, hinge="right")
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.rectangle([midx * SS - 30 * SS, fy0 * SS, midx * SS + 30 * SS, fy1 * SS], fill=(255, 255, 255, int(160 * k)))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(20 * SS)))
        if word:
            fall = C.clamp((t - dur * 0.5) / max(dur * 0.45, 0.1))
            fy = fy1 - 40 - fall * 10
            lay = C.text_layer([word.upper()], "head", 60, C.WHITE, midx, fy, "ms", 0.06, a=C.clamp(t / 0.3))
            im = C.over(im, lay); d = ImageDraw.Draw(im)
            d.rectangle([(midx - 90) * SS, (fy + 20) * SS, (midx + 90) * SS, (fy + 26) * SS], fill=C.RED + (int(220 * C.clamp(t / 0.3)),))
    elif state == 6:   # kiev_raspahnuta — распахнута, на пороге знак вопроса/слово
        _door_leaf(d, fx0, fy0, (fx0 + fx1) / 2, fy1, 85.0, hinge="left")
        txt = (word or text or "?")
        lay = C.text_layer([txt.upper()], "head", 100, C.RED, (fx0 + fx1) / 2, (fy0 + fy1) / 2, "mm", 0.04, a=C.clamp(t / 0.3))
        im = C.over(im, lay); d = ImageDraw.Draw(im)
    elif state == 7:   # istanbul_schel — закрыта, в узкой щели видны край стола и два стакана
        _door_leaf(d, fx0, fy0, fx1, fy1, 6.0 + 1.0 * math.sin(t * 1.0))
        gap_x = fx1 - 10
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.rectangle([gap_x * SS, (fy1 - 140) * SS, (gap_x + 18) * SS, fy1 * SS], fill=(210, 190, 150, 200))
        im.alpha_composite(glow)
        import ikon9 as I
        lay = I.ikon("glass_whole", 1.0, gap_x + 10, fy1 - 60, size=50, t=t, anim="puls")
        if lay is not None: im = C.over(im, lay)
        d = ImageDraw.Draw(im)
    elif state == 8:   # zahlop — дверь захлопывается (поворот 40°→0 за 0,6с), дата проступает, удар
        ang = max(0.0, 40.0 * (1 - C.clamp(t / 0.6)))
        _door_leaf(d, fx0, fy0, fx1, fy1, ang)
        if t > 0.55:
            flash = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(flash)
            fd.rectangle([fx0 * SS, fy0 * SS, fx1 * SS, fy1 * SS], fill=(255, 255, 255, int(120 * C.clamp((0.75 - t) / 0.2))))
            im.alpha_composite(flash)
        if text and t > 0.5:
            a = C.clamp((t - 0.5) / 0.4)
            lay = C.text_layer([text], "head", 46, C.WHITE, (fx0 + fx1) / 2, (fy0 + fy1) / 2, "mm", 0.04, a=a)
            im = C.over(im, lay)
    else:
        raise SystemExit("DVER9: неизвестное состояние двери %r (допустимо 1..8)" % state)

    im = im.resize((W, H), Image.LANCZOS)   # вниз с SS к нативному W×H (иначе compose() падает:
    # alpha_composite требует одинаковый размер у базы и наложения)
    a_in = C.clamp(t / 0.3); a_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
    return C.alpha(im, min(a_in, a_out))


STATES = {1: "zakryta_svet", 2: "palata", 3: "nato_vostok", 4: "helsinki_zakryta", 5: "helsinki_otkryta",
          6: "kiev_raspahnuta", 7: "istanbul_schel", 8: "zahlop"}
