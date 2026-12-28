#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД — Дело 1 «Перевёрнутая ладья», КОНЦЕПЦИЯ Б «ПАПКА ДЕЛА».
Документальный мир: бумага, печатная машинка, штампы, фото-улики на булавках и красной нити, схемы доски чернилами,
красный маркер, жёлтый маркер. Кадр 1920×1080, 30 к/с, numpy + PIL. Тайминг — по репликам voice/timeline.json.
Запуск: python3 delo1_b.py --out out_b [--smoke]  (smoke: каждый 40-й кадр в контактный лист, без видео)."""
import argparse, json, math, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import core as C, fx as FX
from core import W, H, FPS, SS

VOICE = os.path.join(HERE, "voice"); FOTO = os.environ.get("SHAH_FOTO", os.path.join(HERE, "sbor_out_delo1"))
# ДЕЛО 2: фото могут лежать в любой из папок сбора — ищем по порядку (28.12, раскадровка Дело 2)
FOTO_ROOTS = [FOTO, os.path.join(HERE, "sbor_out_delo2")]
ZVUK = os.path.join(HERE, "..", "f001", "zvuk")
INK = (28, 26, 30); RED = (190, 36, 30); RED2 = (214, 60, 48); GREY = (105, 100, 95); YEL = (250, 222, 60); GREEN = (40, 120, 70)
PAPER = (236, 228, 208); PAPER2 = (222, 212, 188); MANILA = (214, 186, 130); WOOD = (74, 50, 32)
GLYPH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PIECE = {"K": "♔", "Q": "♕", "R": "♖", "B": "♗", "N": "♘", "P": "♙",
         "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟"}
rng = random.Random(7)

# ───────────────────────── тайминг реплик

# ───────────────────────── базовые элементы бумажного мира
_cache = {}
def paper_bg(seed=2, tone=PAPER, dark=0.0):
    k = ("paper", seed, tone, dark)
    if k not in _cache: _cache[k] = C.paper(W + 160, H + 120, seed, tone, dark)
    return _cache[k]

def desk_bg():
    """тёмный стол, на нём лист — для планов «сверху»"""
    k = "desk"
    if k not in _cache:
        im = Image.new("RGB", (W, H), WOOD); a = np.asarray(im, np.float32)
        n = np.asarray(C.noise(W, H, 11, 3.0), np.float32) / 255.0 - 0.5
        a += (n * 18)[:, :, None]; yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2); a *= (1 - 0.45 * np.clip(r - 0.3, 0, 1))[:, :, None]
        _cache[k] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return _cache[k]

def drift(im, t, amp=14.0, seed=0.0):
    """лист живёт: медленный дрейф + дрожь руки; im больше кадра на 160×120"""
    x, y = FX.handheld(t, amp * 0.35, seed); dx = 80 + amp * math.sin(t * 0.37 + seed) + x; dy = 60 + amp * math.cos(t * 0.29 + seed) + y
    return im.crop((int(dx), int(dy), int(dx) + W, int(dy) + H))

def mono_font(px): return ImageFont.truetype(os.path.join(HERE, "engine", "fonts", "PTSerif-Regular.ttf"), px)

def typed_ink(text, k, px=54, x=96, y=200, color=INK, kind="serif", cur=True, t=0.0, track=0.0):
    """печатная машинка: буквы по одной, лёгкий разнобой по вертикали, за последней — каретка"""
    n = int(round(len(text) * C.clamp(k))); s = text[:n]
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font(kind, px * SS); xx = x * SS
    for i, ch in enumerate(s):
        jy = int((((i * 7919) % 13) - 6) * 0.35 * SS); d.text((xx, y * SS + jy), ch, font=f, fill=color + (255,))
        xx += d.textlength(ch, font=f) + track * px * SS
    if cur and n < len(text):
        d.rectangle([xx + 4, (y + px * 0.1) * SS, xx + 4 + 3 * SS, (y + px * 0.95) * SS], fill=color + (200,))
    return C.done(im)

def stamp(text, k, cx, cy, px=120, color=RED, rot=-11.0, ring=True, sub=None):
    """резиновый штамп: падает сверху с масштабом 1.6→1, с лёгким перекосом; k 0…1"""
    if k <= 0: return None
    e = C.out_expo(min(1.0, k * 1.6)); s = 1.0 + 0.6 * (1 - e)
    lines, px2 = C.fit_lines([text], "head", px, W // 2, "ms")
    f = C.font("head", int(px2 * SS * s)); d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = int(d0.textlength(lines[0], font=f)); th = int(px2 * SS * s * 1.15); pad = int(px2 * SS * 0.35 * s)
    im = Image.new("RGBA", (tw + pad * 2 + 40, th + pad * 2 + (int(px2 * 0.5 * SS) if sub else 0)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    a = int(235 * min(1.0, k * 3))
    if ring: d.rounded_rectangle([6, 6, im.width - 7, th + pad * 2 - 6], radius=int(18 * SS), outline=color + (a,), width=int(5 * SS * s))
    d.text((pad + 20, pad * 0.55), lines[0], font=f, fill=color + (a,))
    if sub:
        f2 = C.font("head_r", int(px2 * 0.3 * SS)); d.text((pad + 20, th + pad * 1.6), sub, font=f2, fill=color + (a,))
    # неровность чернил: шум по альфе
    al = np.asarray(im.split()[3], np.float32); nz = np.asarray(C.noise(im.width, im.height, 5, 1.2).resize(im.size), np.float32) / 255.0
    al *= np.clip(0.55 + nz * 0.8, 0, 1); im.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8)))
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    out = C.layer(); out.alpha_composite(im, (int(cx * SS - im.width / 2), int(cy * SS - im.height / 2)))
    return C.done(out)

def pin(d, x, y, color=RED2):
    d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(40, 40, 40, 70)); d.ellipse([x - 11, y - 15, x + 11, y + 7], fill=color + (255,))
    d.ellipse([x - 5, y - 12, x + 1, y - 6], fill=(255, 255, 255, 170))

def photo_card(name, size=(620, 440), rot=-3.0, label=None, k=1.0, cx=None, cy=None, crop=(0.0, 0.0)):
    """фото-улика на белой подложке, булавка сверху, подпись печатной машинкой; k — выезд.
    crop=(top, bottom) в долях высоты — обрезать калибровочную шкалу/иконку на исходнике (Дело 2, 28.12)."""
    cx = W * 0.3 if cx is None else cx; cy = H * 0.5 if cy is None else cy
    p = None
    for root in FOTO_ROOTS:
        cand = os.path.join(root, name)
        if os.path.exists(cand): p = cand; break
    im = Image.open(p).convert("RGB") if p else C.placeholder(name, size)
    if crop and (crop[0] > 0 or crop[1] > 0):
        iw, ih = im.size; t = int(ih * C.clamp(crop[0])); b = int(ih * (1 - C.clamp(crop[1])))
        if b > t + 10: im = im.crop((0, t, iw, b))
    im = ImageOps.fit(im, size, Image.LANCZOS, centering=(0.5, 0.35)); im = ImageOps.autocontrast(im, cutoff=1)
    bw = size[0] + 48; bh = size[1] + 48 + (54 if label else 0)
    card = Image.new("RGBA", (bw, bh), (248, 246, 240, 255)); card.paste(im, (24, 24))
    if label:
        d = ImageDraw.Draw(card); f = C.font("serif", 28); d.text((26, size[1] + 36), label, font=f, fill=INK)
    card = card.rotate(rot, resample=Image.BICUBIC, expand=True)
    sh, pad = C.shadow_box(card.size, 22, 120); e = C.out_back(C.clamp(k))
    x = int(cx - card.width / 2); y = int(cy - card.height / 2 + (1 - e) * 260)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(sh, (x - pad + 10, y - pad + 16)); lay.alpha_composite(card, (x, y))
    d = ImageDraw.Draw(lay); pin(d, int(cx), y + 18)
    return C.alpha(lay, min(1.0, k * 4))

def red_string(d, pts, sag=26, width=3):
    """красная нить между булавками, с провисом"""
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg = []
        for i in range(25):
            u = i / 24; seg.append((x1 + (x2 - x1) * u, y1 + (y2 - y1) * u + sag * math.sin(u * math.pi)))
        d.line(seg, fill=RED2 + (230,), width=width)

def marker_circle(cx, cy, rx, ry, k, color=RED, width=9):
    """круг красным маркером, рисуется по дуге"""
    if k <= 0: return None
    im = C.layer(); d = ImageDraw.Draw(im); pts = []
    for i in range(int(120 * C.clamp(k)) + 1):
        a = -1.2 + i / 120 * 2 * math.pi * 1.08; wob = 1 + 0.03 * math.sin(a * 5)
        pts.append(((cx + rx * wob * math.cos(a)) * SS, (cy + ry * wob * math.sin(a)) * SS))
    if len(pts) > 1: d.line(pts, fill=color + (220,), width=width * SS, joint="curve")
    return C.done(im)

def marker_hl(x, y, w, h, k, color=YEL):
    if k <= 0: return None
    im = C.layer(); d = ImageDraw.Draw(im); d.rounded_rectangle([x * SS, y * SS, (x + w * C.clamp(k)) * SS, (y + h) * SS], radius=6 * SS, fill=color + (120,))
    return C.done(im)

# ───────────────────────── доска чернилами
def board_ink(pieces, t=0.0, size=640, cx=W * 0.62, cy=H * 0.53, flip_rook=None, arrows=(), circles=(), hl=(), tilt=0.0):
    """схема доски на бумаге: клетки штриховкой чернил, фигуры — глифы; pieces {'d2':'P',...}; flip_rook ('d1', k) — ладья
    переворачивается на k; arrows [(from,to,k)], circles [(sq,k)], hl [sq] (жёлтый маркер)"""
    s = size // 8; bw = size + 2 * s // 2
    im = Image.new("RGBA", (bw * 2, bw * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = s // 2 * 2; S2 = s * 2
    def sq_xy(sq):
        f = "abcdefgh".index(sq[0]); r = 8 - int(sq[1]); return o + f * S2, o + r * S2
    for r in range(8):
        for f in range(8):
            x, y = o + f * S2, o + r * S2
            if (r + f) % 2 == 1:
                d.rectangle([x, y, x + S2, y + S2], fill=(70, 62, 60, 210))
                for i in range(0, S2, 10): d.line([x, y + i, x + i, y], fill=(30, 28, 30, 90), width=2)
    for sq in hl:
        x, y = sq_xy(sq); d.rectangle([x + 4, y + 4, x + S2 - 4, y + S2 - 4], fill=YEL + (110,))
    d.rectangle([o - 6, o - 6, o + 8 * S2 + 6, o + 8 * S2 + 6], outline=INK + (255,), width=8)
    fl = ImageFont.truetype(GLYPH, int(S2 * 0.46))
    for i, ch in enumerate("abcdefgh"):
        d.text((o + i * S2 + S2 * 0.5, o + 8 * S2 + S2 * 0.32), ch, font=fl, fill=INK + (200,), anchor="mm")
        d.text((o - S2 * 0.32, o + i * S2 + S2 * 0.5), str(8 - i), font=fl, fill=INK + (200,), anchor="mm")
    fp = ImageFont.truetype(GLYPH, int(S2 * 0.86))
    for sq, pc in pieces.items():
        x, y = sq_xy(sq); g = PIECE[pc]; white = pc.isupper()
        if flip_rook and sq == flip_rook[0]:
            k = C.clamp(flip_rook[1]); ang = 180 * C.smoother(k)
            tile = Image.new("RGBA", (S2, S2), (0, 0, 0, 0)); dd = ImageDraw.Draw(tile)
            dd.text((S2 / 2, S2 / 2 + S2 * 0.04), g, font=fp, fill=(INK if not white else (245, 240, 230)) + (255,), anchor="mm", stroke_width=3, stroke_fill=INK + (255,))
            tile = tile.rotate(ang, resample=Image.BICUBIC); im.alpha_composite(tile, (x, y - int(S2 * 0.35 * math.sin(math.pi * k))))
        else:
            d.text((x + S2 / 2, y + S2 / 2 + S2 * 0.04), g, font=fp, fill=((245, 240, 230) if white else INK) + (255,), anchor="mm", stroke_width=3, stroke_fill=INK + (255,))
    for a, b, k in arrows:
        if k <= 0: continue
        x1, y1 = sq_xy(a); x2, y2 = sq_xy(b); x1 += S2 / 2; y1 += S2 / 2; x2 += S2 / 2; y2 += S2 / 2
        e = C.smoother(C.clamp(k)); xe, ye = x1 + (x2 - x1) * e, y1 + (y2 - y1) * e
        d.line([x1, y1, xe, ye], fill=RED + (235,), width=14)
        ang = math.atan2(ye - y1, xe - x1); L = 34
        d.polygon([(xe + 10 * math.cos(ang), ye + 10 * math.sin(ang)), (xe - L * math.cos(ang - 0.5), ye - L * math.sin(ang - 0.5)), (xe - L * math.cos(ang + 0.5), ye - L * math.sin(ang + 0.5))], fill=RED + (235,))
    for sq, k in circles:
        if k <= 0: continue
        x, y = sq_xy(sq); pts = []
        for i in range(int(90 * C.clamp(k)) + 1):
            a2 = -1.0 + i / 90 * 2 * math.pi * 1.06; pts.append((x + S2 / 2 + S2 * 0.6 * math.cos(a2), y + S2 / 2 + S2 * 0.6 * math.sin(a2)))
        if len(pts) > 1: d.line(pts, fill=RED + (230,), width=12, joint="curve")
    im = im.resize((bw, bw), Image.LANCZOS)
    if tilt: im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh, pad = C.shadow_box(im.size, 18, 70)
    lay.alpha_composite(sh, (int(cx - im.width / 2) - pad + 8, int(cy - im.height / 2) - pad + 12)); lay.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return lay

def clock_card(sec, k=1.0, cx=W * 0.5, cy=H * 0.5, w=760, press=0.0):
    """шахматные часы чернилами: два окна, цифры, кнопка; sec — строка на правом окне; press — кнопка утоплена"""
    h = int(w * 0.46); im = Image.new("RGBA", (w + 80, h + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 80, 40 + w, 80 + h], radius=26, fill=(238, 232, 214, 255), outline=INK + (255,), width=7)
    for i, (x0, txt) in enumerate(((40 + w * 0.08, "0:31"), (40 + w * 0.54, sec))):
        d.rounded_rectangle([x0, 80 + h * 0.22, x0 + w * 0.38, 80 + h * 0.78], radius=14, fill=(34, 32, 36, 255), outline=INK + (255,), width=5)
        f = C.font("head", int(h * 0.36)); col = (235, 235, 230) if i == 0 else (255, 70, 60)
        d.text((x0 + w * 0.19, 80 + h * 0.5), txt, font=f, fill=col, anchor="mm")
    bx = 40 + w * 0.73; by = 80 - 26 + 22 * press
    d.rounded_rectangle([bx - 46, by, bx + 46, 84], radius=10, fill=INK + (255,))
    d.rounded_rectangle([40 + w * 0.27 - 46, 80 - 26, 40 + w * 0.27 + 46, 84], radius=10, fill=INK + (255,))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); e = C.out_back(C.clamp(k)); y = int(cy - im.height / 2 + (1 - e) * 200)
    sh, pad = C.shadow_box(im.size, 20, 90); lay.alpha_composite(sh, (int(cx - im.width / 2) - pad + 8, y - pad + 14)); lay.alpha_composite(im, (int(cx - im.width / 2), y))
    return C.alpha(lay, min(1.0, k * 4))

def box_card(k=1.0, cx=W * 0.5, cy=H * 0.52, w=820, missing=("q",)):
    """коробка фигур сверху: ячейки, в ячейке ферзя — пусто (красный крест)"""
    h = int(w * 0.42); im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, 30 + w, 30 + h], radius=16, fill=(118, 84, 52, 255), outline=INK + (255,), width=7)
    d.rounded_rectangle([48, 48, 12 + w, 12 + h], radius=10, fill=(92, 62, 38, 255))
    cells = ["k", "q", "r", "r", "b", "b", "n", "n"]; cw = (w - 60) / 8; fp = ImageFont.truetype(GLYPH, int(cw * 0.7))
    for i, pc in enumerate(cells):
        x = 60 + i * cw; d.rounded_rectangle([x + 6, 70, x + cw - 6, 30 + h * 0.55], radius=8, fill=(60, 40, 24, 255))
        if pc in missing and i == 1:
            d.line([x + 22, 90, x + cw - 22, 30 + h * 0.55 - 20], fill=RED + (240,), width=9); d.line([x + cw - 22, 90, x + 22, 30 + h * 0.55 - 20], fill=RED + (240,), width=9)
        else:
            d.text((x + cw / 2, 30 + h * 0.3), PIECE[pc], font=fp, fill=(20, 18, 20, 255), anchor="mm")
    for i in range(8):
        x = 60 + i * cw; d.rounded_rectangle([x + 6, 30 + h * 0.62, x + cw - 6, 30 + h - 16], radius=8, fill=(60, 40, 24, 255))
        d.text((x + cw / 2, 30 + h * 0.8), PIECE["p"], font=fp, fill=(20, 18, 20, 255), anchor="mm")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); e = C.out_back(C.clamp(k)); y = int(cy - im.height / 2 + (1 - e) * 220)
    sh, pad = C.shadow_box(im.size, 20, 90); lay.alpha_composite(sh, (int(cx - im.width / 2) - pad + 8, y - pad + 14)); lay.alpha_composite(im, (int(cx - im.width / 2), y))
    return C.alpha(lay, min(1.0, k * 4))

def folder(k=1.0, label="ДЕЛО № 1", sub=None, cx=W * 0.5, cy=H * 0.5, w=1180, h=820, rot=-2.0):
    """папка-скоросшиватель из манильской бумаги с ярлыком"""
    im = Image.new("RGBA", (w + 60, h + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 90, 30 + w, 90 + h], radius=18, fill=MANILA + (255,), outline=(150, 120, 70, 255), width=4)
    d.rounded_rectangle([30 + w * 0.06, 42, 30 + w * 0.36, 110], radius=10, fill=MANILA + (255,), outline=(150, 120, 70, 255), width=4)
    f = C.font("head", 44); d.text((30 + w * 0.21, 76), label, font=f, fill=INK, anchor="mm")
    if sub:
        f2 = C.font("head", 78); d.text((30 + w / 2, 90 + h * 0.46), sub, font=f2, fill=INK, anchor="mm")
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); e = C.out_expo(C.clamp(k)); y = int(cy - im.height / 2 + (1 - e) * 300)
    sh, pad = C.shadow_box(im.size, 26, 130); lay.alpha_composite(sh, (int(cx - im.width / 2) - pad + 10, y - pad + 18)); lay.alpha_composite(im, (int(cx - im.width / 2), y))
    return C.alpha(lay, min(1.0, k * 4))

def elo_hud(value, pop=0.0, t=0.0):
    """счётчик «ЭЛО ЗНАНИЙ» в правом верхнем углу — штамп-бланк; pop — всплеск +100"""
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = (W - 96 - 330) * SS, 54 * SS
    d.rounded_rectangle([x0, y0, x0 + 330 * SS, y0 + 96 * SS], radius=8 * SS, fill=(248, 246, 240, 235), outline=INK + (255,), width=3 * SS)
    d.text((x0 + 18 * SS, y0 + 14 * SS), "ЭЛО ЗНАНИЙ", font=C.font("head_r", 22 * SS), fill=GREY + (255,))
    d.text((x0 + 312 * SS, y0 + 86 * SS), "%04d" % value, font=C.font("head", 48 * SS), fill=INK + (255,), anchor="rs")
    if pop > 0:
        e = C.out_back(min(1.0, pop)); a = int(255 * (1 - max(0.0, pop - 0.7) / 0.3))
        d.text((x0 + 165 * SS, y0 - (10 + 50 * e) * SS), "+100", font=C.font("head", int(54 * SS * (0.6 + 0.4 * e))), fill=RED + (max(0, a),), anchor="ms")
    return C.done(im)

TAB_X, TAB_Y, TAB_W, TAB_H = 96, 54, 250, 60  # геометрия ярлыка HUD в пикселях кадра (для tab_hud_switch)

def tab_hud(text="ДЕЛО 1 / 8"):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = TAB_X * SS, TAB_Y * SS
    d.rounded_rectangle([x0, y0, x0 + TAB_W * SS, y0 + TAB_H * SS], radius=8 * SS, fill=MANILA + (240,), outline=(150, 120, 70, 255), width=3 * SS)
    d.text((x0 + TAB_W / 2 * SS, y0 + TAB_H / 2 * SS), text, font=C.font("head", 30 * SS), fill=INK + (255,), anchor="mm")
    return C.done(im)

def tab_hud_switch(flip_k, before="ДЕЛО 1 / 8", after="ДЕЛО 2 / 8"):
    """ярлык HUD «перекидное табло»: на середине перещёлкивания текст меняется, ширина ярлыка схлопывается до нуля и снова раскрывается"""
    text = before if flip_k < 0.5 else after; im = tab_hud(text)
    sx = abs(math.cos(math.pi * C.clamp(flip_k)))
    if sx >= 0.999: return im
    pad = 6; box = im.crop((TAB_X - pad, TAB_Y - pad, TAB_X + TAB_W + pad, TAB_Y + TAB_H + pad))
    neww = max(2, int(box.width * sx)); box2 = box.resize((neww, box.height), Image.BILINEAR)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); cx = TAB_X + TAB_W // 2
    out.alpha_composite(box2, (cx - neww // 2, TAB_Y - pad)); return out

def typed_center(text, k, cx, cy, px=78, color=INK, kind="head"):
    """печатная машинка с центровкой по cx (ширина считается по полному тексту, чтобы буквы не «гуляли»)"""
    f = C.font(kind, px * SS); d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); full_w = d0.textlength(text, font=f)
    n = int(round(len(text) * C.clamp(k))); s = text[:n]; x0 = cx * SS - full_w / 2
    im = C.layer(); d = ImageDraw.Draw(im); d.text((x0, cy * SS), s, font=f, fill=color + (255,), anchor="lm")
    return C.done(im)

def _folder_img(label, sub=None, w=1180, h=820, rot=-2.0):
    """картинка папки без позиционирования/тени — для сцены перехода, где папка движется и меняет масштаб кадр за кадром"""
    im = Image.new("RGBA", (w + 60, h + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 90, 30 + w, 90 + h], radius=18, fill=MANILA + (255,), outline=(150, 120, 70, 255), width=4)
    d.rounded_rectangle([30 + w * 0.06, 42, 30 + w * 0.36, 110], radius=10, fill=MANILA + (255,), outline=(150, 120, 70, 255), width=4)
    f = C.font("head", 44); d.text((30 + w * 0.21, 76), label, font=f, fill=INK, anchor="mm")
    if sub:
        f2 = C.font("head", 78); d.text((30 + w / 2, 90 + h * 0.46), sub, font=f2, fill=INK, anchor="mm")
    return im.rotate(rot, resample=Image.BICUBIC, expand=True)

def timer_ring(k, cx=W * 0.5, cy=H * 0.62, r=120, secs=3):
    """секундомер «законно или нет?»: кольцо убывает, цифра в центре"""
    im = C.layer(); d = ImageDraw.Draw(im); kk = C.clamp(k)
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], outline=INK + (255,), width=6 * SS, fill=(248, 246, 240, 240))
    d.arc([(cx - r + 14) * SS, (cy - r + 14) * SS, (cx + r - 14) * SS, (cy + r - 14) * SS], -90, -90 + 360 * (1 - kk), fill=RED + (255,), width=16 * SS)
    n = max(1, int(math.ceil(secs * (1 - kk) - 1e-6))); d.text((cx * SS, (cy + 4) * SS), str(n), font=C.font("head", 110 * SS), fill=INK + (255,), anchor="mm")
    return C.done(im)

def checkbox_form(k, cx=W * 0.5, y=H * 0.80, mark=None, shape="cross"):
    """два окошка: ЗАКОННО / НЕЗАКОННО; mark — какое отметить; shape «cross» (как в Деле 1) или «check» — зелёная галочка (Дело 2)"""
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head", 46 * SS)
    for i, (txt, dx) in enumerate((("ЗАКОННО", -330), ("НЕЗАКОННО", 150))):
        x = (cx + dx) * SS; d.rectangle([x, y * SS, x + 54 * SS, (y + 54) * SS], outline=INK + (255,), width=4 * SS, fill=(248, 246, 240, 230))
        d.text((x + 76 * SS, (y + 27) * SS), txt, font=f, fill=INK + (255,), anchor="lm")
        if mark == txt and k > 0:
            e = C.clamp(k)
            if shape == "check":
                d.line([x + 10 * SS, y * SS + 30 * SS, x + (10 + 16 * e) * SS, y * SS + (30 + 18 * e) * SS, x + (10 + 44 * e) * SS, y * SS + (48 - 36 * e) * SS], fill=GREEN + (255,), width=9 * SS, joint="curve")
            else:
                d.line([x + 8 * SS, (y + 8) * SS, x + (8 + 38 * e) * SS, (y + 8 + 38 * e) * SS], fill=RED + (255,), width=9 * SS)
                if e > 0.5: d.line([x + 46 * SS, (y + 8) * SS, x + (46 - 38 * (e - 0.5) * 2) * SS, (y + 8 + 38 * (e - 0.5) * 2) * SS], fill=RED + (255,), width=9 * SS)
    return C.done(im)

def _wrap(text, f, maxw):
    """перенос по словам, чтобы строка не шире maxw (в пикселях SS)"""
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); out = []; cur = ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and d0.textlength(t, font=f) > maxw: out.append(cur); cur = w
        else: cur = t
    if cur: out.append(cur)
    return out

def ink_note(text, x, y, k=1.0, px=40, color=RED, rot=-4.0, maxw=None):
    """пометка «от руки» красным — курсив, с лёгким наклоном. ЕГО СЛОВО 28.12: не наезжать на доску (maxw — ширина
    свободного поля, текст переносится по словам) и не бледнить (полная непрозрачность + обводка)."""
    if maxw is None: maxw = W - 100 - x
    f = C.font("serif_i", px * SS); lines = _wrap(text, f, maxw * SS)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = int(max(d0.textlength(ln, font=f) for ln in lines)) + 24 * SS
    lh = int(px * 1.25 * SS); im = Image.new("RGBA", (tw, lh * len(lines) + int(px * 0.5 * SS)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    total = sum(len(ln) for ln in lines); n = int(total * C.clamp(k))
    for j, ln in enumerate(lines):
        if n <= 0: break
        d.text((12 * SS, px * 0.1 * SS + j * lh), ln[:n], font=f, fill=color + (255,), stroke_width=max(1, int(0.6 * SS)), stroke_fill=color + (255,)); n -= len(ln)
    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    lay = C.layer(); lay.alpha_composite(im, (x * SS, y * SS)); return C.done(lay)

def box_cell_xy(i, cx=W * 0.5, cy=H * 0.52, w=820):
    """центр ячейки i верхнего ряда коробки (та же геометрия, что в box_card) → (x, y, rx, ry) для кружка-маркера"""
    h = int(w * 0.42); cw = (w - 60) / 8
    left = int(cx - (w + 60) / 2); top = int(cy - (h + 60) / 2)
    x = left + 60 + i * cw + cw / 2; y = top + (70 + 30 + h * 0.55) / 2
    return int(x), int(y), int(cw * 0.62), int((30 + h * 0.55 - 70) * 0.6)

def dark_veil(a=0.35):
    k = ("veil", a)
    if k not in _cache: _cache[k] = Image.new("RGBA", (W, H), (10, 8, 8, int(255 * a)))
    return _cache[k]

# ───────────────────────── кадры (shots). Каждый: fn(tl, dur, t_abs) → RGB
POS_START = {"e1": "K", "a1": "R", "h2": "P", "g2": "P", "f2": "P", "d2": "P", "e8": "k", "a8": "r", "h7": "p", "g7": "p", "b5": "b", "c6": "n"}
POS_PROMO = {"e1": "K", "a1": "R", "h2": "P", "g2": "P", "f2": "P", "e8": "k", "a8": "r", "h7": "p", "g7": "p", "b5": "b", "c6": "n"}

# ───────────────────────── Дело 2 «Рокировка под огнём»: позиция после 17…Bxd5 (FEN 1r2r1k1/p2p1p2/1p4p1/2pbn1Q1/2P5/6P1/PP2PP1P/R3K2R)
POS_D2 = {"e1": "K", "a1": "R", "h1": "R", "g5": "Q", "a2": "P", "b2": "P", "e2": "P", "f2": "P", "h2": "P", "g3": "P", "c4": "P",
          "g8": "k", "b8": "r", "e8": "r", "e5": "n", "d5": "b", "a7": "p", "d7": "p", "f7": "p", "b6": "p", "g6": "p", "c5": "p"}
POS_D2_CASTLED = dict(POS_D2); del POS_D2_CASTLED["e1"]; del POS_D2_CASTLED["h1"]
POS_D2_CASTLED.update({"g1": "K", "f1": "R"})
# учебная позиция для реплики 26 (не из партии): ладья h1 атакована тремя фигурами сразу
POS_D2_THREE = {"e1": "K", "h1": "R", "g2": "P", "h2": "P", "d5": "b", "f2": "n", "h8": "r"}

def S_cover(tl, dur, ta, text1="МОНРЕАЛЬ · 2017", text2=None, case_label="ДЕЛО № 1"):
    bg = drift(paper_bg(2, PAPER2), ta, 10, 1.0); lay = [folder(min(1, tl / 0.35), case_label, None, rot=-2.5)]
    lay.append(typed_ink(text1, tl / 0.9, 64, 560, 380, INK, "head", t=ta))
    if text2: lay.append(typed_ink(text2, (tl - 0.6) / 1.1, 44, 560, 470, GREY, "head_r", t=ta))
    return C.over(bg, *lay)

def S_clock(tl, dur, ta, seq=("0:06", "0:05", "0:04"), press_at=None, note=None):
    bg = drift(desk_bg(), ta, 6, 2.0); i = min(len(seq) - 1, int(tl / max(0.4, dur / len(seq)))); press = 0.0
    if press_at is not None and tl > press_at: press = 1 - C.out_expo(min(1, (tl - press_at) / 0.25)) * 0.0 + (1.0 if tl - press_at < 0.3 else 0.3)
    lay = [clock_card(seq[i], min(1, tl / 0.32), press=press)]
    if note and tl > 0.5: lay.append(ink_note(note, 1180, 260, (tl - 0.5) / 0.6, 48))
    return C.over(bg, *lay)

def S_board(tl, dur, ta, pieces, arrows=(), circles=(), hl=(), flip=None, note=None, note_xy=(150, 220), cx=W * 0.6, zoom=0.0, size=620, stamp2=None):
    """stamp2 — второй штамп на свободном месте (Дело 2): dict(text, cx, cy, px, color, rot, t0, ring, sub, rise)"""
    bg = drift(paper_bg(3, PAPER), ta, 10, 3.0)
    ar = [(a, b, (tl - t0) / 0.5) for a, b, t0 in arrows]; ci = [(sq, (tl - t0) / 0.5) for sq, t0 in circles]
    fl = (flip[0], (tl - flip[1]) / 0.6) if flip else None
    sz = int(size * (1 + zoom * tl / max(dur, 0.1)))
    lay = [board_ink(pieces, tl, sz, cx, H * 0.53, fl, ar, ci, hl, tilt=-1.5)]
    if note: lay.append(ink_note(note, note_xy[0], note_xy[1], (tl - 0.3) / 0.9, 50, maxw=int(cx - size * (1 + zoom) / 2 - note_xy[0] - 40)))
    if stamp2:
        t0 = stamp2.get("t0", 0.5); rise = stamp2.get("rise", 0.4)
        lay.append(stamp(stamp2["text"], (tl - t0) / rise, stamp2.get("cx", cx), stamp2.get("cy", H * 0.3),
                         stamp2.get("px", 90), stamp2.get("color", RED), stamp2.get("rot", -6), stamp2.get("ring", False), stamp2.get("sub")))
    return C.over(bg, *lay)

def S_box(tl, dur, ta, note="ВТОРОГО ФЕРЗЯ НЕТ"):
    bg = drift(desk_bg(), ta, 6, 4.0); lay = [box_card(min(1, tl / 0.35))]
    if tl > 0.5:
        qx, qy, qrx, qry = box_cell_xy(1); lay.append(marker_circle(qx, qy, qrx, qry, (tl - 0.5) / 0.6))
    if tl > 0.9: lay.append(ink_note(note, 1150, 180, (tl - 0.9) / 0.8, 52))
    return C.over(bg, *lay)

def S_photo(tl, dur, ta, name, label, note=None, cx=W * 0.36, circle=None, big=False, crop=(0.0, 0.0)):
    bg = drift(paper_bg(4, PAPER2), ta, 8, 5.0); size = (1000, 640) if big else (680, 470)
    lay = [photo_card(name, size, -2.5 if cx < W / 2 else 2.5, label, min(1, tl / 0.38), cx, H * 0.52, crop=crop)]
    if circle and tl > 0.6: lay.append(marker_circle(circle[0], circle[1], circle[2], circle[3], (tl - 0.6) / 0.7))
    # отступ под заметку = половина ширины карточки + 80 px свободного поля (при size по умолчанию это ровно 420 — как было)
    if note and tl > 0.45: lay.append(ink_note(note, int(cx + size[0] / 2 + 80) if cx < W / 2 else 120, 300, (tl - 0.7) / 0.9, 48))
    return C.over(bg, *lay)

def S_two_photos(tl, dur, ta, a, la, b, lb, tag=None):
    bg = drift(paper_bg(4, PAPER2), ta, 8, 5.0)
    lay = [photo_card(a, (560, 420), -3.0, la, min(1, tl / 0.35), W * 0.27, H * 0.5), photo_card(b, (560, 420), 3.0, lb, min(1, (tl - 0.25) / 0.35), W * 0.73, H * 0.5)]
    if tl > 0.6:
        s = C.layer(); d = ImageDraw.Draw(s); k = min(1, (tl - 0.9) / 0.5); x2 = W * 0.27 + (W * 0.46) * k
        red_string(d, [(W * 0.27 * SS, (H * 0.5 - 230) * SS), (x2 * SS, (H * 0.5 - 230) * SS)], 40 * SS, 3 * SS); lay.append(C.done(s))
        if tag and tl > 1.3: lay.append(ink_note(tag, int(W * 0.5 - 260), int(H * 0.5 - 330), (tl - 1.3) / 0.8, 46, RED, 0))
    return C.over(bg, *lay)

def ink_piece(glyph, cx, cy, px, k, color=INK, rot=0.0, flip=0.0):
    """крупная фигура чернилами: падает на лист с лёгким поворотом; flip — доля переворота (0→1 = 180°)"""
    f = ImageFont.truetype(GLYPH, int(px * SS)); im = Image.new("RGBA", (int(px * 1.4 * SS), int(px * 1.4 * SS)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((im.width / 2, im.height / 2), glyph, font=f, fill=color + (235,), anchor="mm")
    e = C.out_back(C.clamp(k)); im = im.rotate(rot + 180 * C.clamp(flip) + (1 - e) * 25, resample=Image.BICUBIC)
    sc = 0.6 + 0.4 * e; im = im.resize((max(2, int(im.width * sc)), max(2, int(im.height * sc))), Image.LANCZOS)
    lay = C.layer(); lay.alpha_composite(im, (int(cx * SS - im.width / 2), int(cy * SS - im.height / 2 - (1 - e) * 140 * SS)))
    return C.alpha(C.done(lay), min(1.0, k * 3))

def S_type(tl, dur, ta, lines, px=66, y=300, color=INK, kind="head", bg_dark=False, stamp_text=None, stamp_at=0.0, prop=("♜", "♛"), prop_y=None):
    """текст машинкой слева; справа — предметы дела (фигуры), появляются волнами, чтобы правая половина не пустовала"""
    bg = drift(paper_bg(5, PAPER), ta, 10, 6.0); lay = []
    if bg_dark: lay.append(dark_veil(0.2))
    per = max(0.4, dur * 0.55 / max(1, len(lines)))
    for i, ln in enumerate(lines): lay.append(typed_ink(ln, (tl - i * per) / per, px, 120, y + i * int(px * 1.45), color, kind, t=ta))
    if prop:
        n = len(prop); py = H * 0.50 if prop_y is None else prop_y
        for j, g in enumerate(prop):
            t0 = 0.25 + j * max(0.5, (dur - 0.8) / max(1, n)); k = (tl - t0) / 0.45
            if k <= 0: continue
            cx = W * 0.80 - (j - (n - 1) / 2) * 190 if n > 1 else W * 0.80
            lay.append(ink_piece(g, cx, py + (j % 2) * 60, 300, k, INK, -8 + 9 * j, flip=0.0))
            # переворот только когда фигура одна — иначе красная ладья наезжала на ферзя (лист v3, «2017»)
            if n == 1 and j == 0 and g == "♜" and tl > t0 + 0.9: lay.append(ink_piece(g, cx, py, 300, 1.0, RED, -8, flip=(tl - t0 - 0.9) / 0.6))
    if stamp_text and tl > stamp_at: lay.append(stamp(stamp_text, (tl - stamp_at) / 0.4, W * 0.5, H * 0.52, 150))
    return C.over(bg, *lay)

def S_title(tl, dur, ta):
    """титул «ШАХМАТНЫЙ СУД»: штамп бьёт по папке, потом 8 ярлыков дел"""
    bg = drift(desk_bg(), ta, 5, 7.0); lay = [folder(1.0, "ДЕЛО", None, rot=-1.5, h=760)]
    lay.append(stamp("ШАХМАТНЫЙ СУД", tl / 0.45, W * 0.5, H * 0.46, 170, RED, -9, True, "8 ДЕЛ · 8 ПРАВИЛ · ВЫ — ПРИСЯЖНЫЕ"))
    if tl > 1.2:
        s = C.layer(); d = ImageDraw.Draw(s); f = C.font("head", 30 * SS)
        for i in range(8):
            kk = C.clamp((tl - 1.2 - i * 0.14) / 0.2)
            if kk <= 0: break
            x = (240 + i * 185) * SS; y = int((H * 0.84 + (1 - C.out_back(kk)) * 120) * SS)
            d.rounded_rectangle([x, y, x + 160 * SS, y + 64 * SS], radius=8 * SS, fill=MANILA + (245,), outline=(150, 120, 70, 255), width=3 * SS)
            d.text((x + 80 * SS, y + 32 * SS), "ДЕЛО %d" % (i + 1), font=f, fill=INK + (255,), anchor="mm")
        lay.append(C.done(s))
    return C.over(bg, *lay)

def S_question_demo(tl, dur, ta):
    bg = drift(paper_bg(6, PAPER), ta, 8, 8.0); lay = [typed_ink("ПЕРЕД КАЖДЫМ ВЕРДИКТОМ — СТОП", min(1, tl / 0.9), 54, 120, 150, INK, "head", t=ta)]
    lay.append(timer_ring((tl % 3.0) / 3.0, W * 0.5, H * 0.52, 130)); lay.append(checkbox_form(0, W * 0.5, H * 0.82))
    return C.over(bg, *lay)

def S_elo_demo(tl, dur, ta):
    bg = drift(paper_bg(6, PAPER), ta, 8, 9.0); pop = (tl - 0.6) / 1.0 if 0.6 < tl < 1.6 else 0.0; val = 0 if tl < 0.9 else 100
    lay = [typed_ink("УГАДАЛИ — ПЛЮС СТО", min(1, tl / 0.8), 72, 120, 300, INK, "head", t=ta), elo_hud(val, pop, ta)]
    if tl > 1.4:
        s = C.layer(); d = ImageDraw.Draw(s); k = C.clamp((tl - 1.4) / 0.5)
        x1, y1 = 820, 420; x2, y2 = W - 96 - 340, 150; xe, ye = x1 + (x2 - x1) * k, y1 + (y2 - y1) * k
        d.line([x1 * SS, y1 * SS, xe * SS, ye * SS], fill=RED + (230,), width=10 * SS); lay.append(C.done(s))
        lay.append(ink_note("СЧЁТ — В УГЛУ", 980, 470, (tl - 1.6) / 0.6, 46))
    if tl > 2.6: lay.append(typed_ink("В КОНЦЕ ПОСМОТРИМ, КТО ВЫ", (tl - 2.6) / 1.0, 50, 120, 420, GREY, "head_r", t=ta))
    return C.over(bg, *lay)

def S_gavel(tl, dur, ta):
    bg = drift(desk_bg(), ta, 4, 10.0); lay = [folder(1.0, "ДЕЛО № 1", None, rot=-1.5)]
    lay.append(stamp("СУД ИДЁТ", (tl - 0.15) / 0.35, W * 0.5, H * 0.5, 200, RED, -7))
    if tl > dur - 0.5: lay.append(dark_veil((tl - (dur - 0.5)) / 0.5 * 0.9))
    return C.over(bg, *lay)

def S_case_cover(tl, dur, ta):
    bg = drift(desk_bg(), ta, 4, 11.0); lay = [folder(min(1, tl / 0.35), "ДЕЛО № 1", "ПЕРЕВЁРНУТАЯ ЛАДЬЯ", rot=-1.0)]
    if tl > 0.9:
        s = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(s); fp = ImageFont.truetype(GLYPH, 230)
        d.text((130, 140), PIECE["r"], font=fp, fill=INK + (255,), anchor="mm"); s = s.rotate(180 * C.smoother(min(1, (tl - 0.9) / 0.7)), resample=Image.BICUBIC)
        l2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l2.alpha_composite(s, (int(W * 0.5 - 130), int(H * 0.66))); lay.append(l2)
    return C.over(bg, *lay)

def S_question(tl, dur, ta, title="ВОПРОС ПРИСЯЖНЫМ", q="ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", timer_from=None):
    bg = drift(paper_bg(6, PAPER), ta, 6, 12.0); lay = [typed_ink(title, min(1, tl / 0.6), 40, 120, 120, GREY, "head_r", t=ta)]
    lay.append(typed_ink(q, (tl - 0.3) / 1.2, 78, 120, 190, INK, "head", t=ta))
    lay.append(typed_ink("ЗАКОННО ИЛИ НЕТ?", (tl - 1.6) / 0.6, 96, 120, 300, RED, "head", t=ta))
    if timer_from is not None and tl >= timer_from: lay.append(timer_ring((tl - timer_from) / 3.0, W * 0.5, H * 0.62, 130))
    lay.append(checkbox_form(0, W * 0.5, H * 0.84))
    return C.over(bg, *lay)

def S_verdict(tl, dur, ta, title="ВОПРОС ПРИСЯЖНЫМ", q="ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", stamp_text="НЕЗАКОННО",
              color=RED, mark="НЕЗАКОННО", mark_shape="cross", sub="АРБИТР: ПЬЕР ДЕНОНМЕ · ФИДЕ", elo_before=0, elo_after=100):
    """вердикт: вопрос+штамп+чекбокс+Эло. Параметризовано для Дела 2 (case=2): цвет/текст штампа, форма отметки,
    подпись арбитра, значения Эло «до/после». Без kwargs рисуется ТОЧНО как раньше (Дело 1)."""
    bg = drift(paper_bg(6, PAPER), ta, 6, 12.0); lay = [typed_ink(title, 1, 40, 120, 120, GREY, "head_r"), typed_ink(q, 1, 78, 120, 190, INK, "head")]
    lay.append(checkbox_form((tl - 0.1) / 0.4, W * 0.5, H * 0.84, mark=mark, shape=mark_shape))
    lay.append(stamp(stamp_text, tl / 0.35, W * 0.5, H * 0.52, 190, color, -12, True, sub))
    lay.append(elo_hud(elo_after if tl > 0.6 else elo_before, (tl - 0.6) / 1.0 if 0.6 < tl < 1.6 else 0.0, ta))
    return C.over(bg, *lay)

def S_rule(tl, dur, ta, header="ПРАВИЛА ШАХМАТ ФИДЕ · СТАТЬЯ 4.4(d)", lines=None, hl_word=None, note=None, note_xy=None):
    """правило статьи: шапка + строки машинкой. hl_word=None — поведение Дела 1 без изменений (маркер по целым строкам 3–4);
    hl_word задан (Дело 2) — жёлтый маркер считается по самому слову во всех строках, где оно встречается."""
    if lines is None:
        lines = ["Если игрок ставит на поле превращения фигуру,", "выбор фигуры считается сделанным.", "«Перевёрнутая ладья» в правилах не существует:", "какую фигуру поставили — той и ходите."]
    bg = drift(paper_bg(7, PAPER), ta, 6, 13.0)
    lay = [typed_ink(header, min(1, tl / 0.8), 36, 120, 130, GREY, "head_r", t=ta)]
    for i, ln in enumerate(lines): lay.append(typed_ink(ln, (tl - 0.5 - i * 0.75) / 0.75, 48, 120, 230 + i * 88, INK, "serif", t=ta))
    if hl_word is None:
        if tl > 3.2: lay.insert(1, marker_hl(110, 230 + 2 * 88 - 6, 1380, 62, (tl - 3.2) / 0.6))
        if tl > 4.0: lay.insert(1, marker_hl(110, 230 + 3 * 88 - 6, 1300, 62, (tl - 4.0) / 0.6))
    else:
        f_serif = C.font("serif", 48 * SS); d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        for i, ln in enumerate(lines):
            if hl_word not in ln: continue
            idx = ln.find(hl_word); pre = ln[:idx]
            x0 = 120 + d0.textlength(pre, font=f_serif) / SS; w = d0.textlength(hl_word, font=f_serif) / SS
            thl = 0.5 + i * 0.75 + 0.55
            lay.insert(1, marker_hl(int(x0) - 4, 230 + i * 88 - 6, int(w) + 10, 62, (tl - thl) / 0.5))
    if note:
        nx, ny = note_xy or (120, 230 + len(lines) * 88 + 24)
        lay.append(ink_note(note, nx, ny, (tl - (0.5 + len(lines) * 0.75 + 0.6)) / 0.6, 46, INK, -3))
    lay.append(elo_hud(100)); lay.append(tab_hud()); return C.over(bg, *lay)

def S_scoresheet(tl, dur, ta):
    bg = drift(paper_bg(8, PAPER), ta, 6, 14.0)
    lay = [typed_ink("ПРОТОКОЛ · ПЛЕЙ-ОФФ · БЛИЦ", min(1, tl / 0.6), 36, 120, 130, GREY, "head_r", t=ta)]
    rows = [("НОРИЦЫН — САМБУЕВ", "0 : 1"), ("ТИТУЛ ЧЕМПИОНА КАНАДЫ", "САМБУЕВ"), ("АПЕЛЛЯЦИЯ", "ОТКЛОНЕНА")]
    for i, (a, b) in enumerate(rows):
        k = (tl - 0.4 - i * 0.9) / 0.8; lay.append(typed_ink(a, k, 54, 120, 230 + i * 120, INK, "head", t=ta)); lay.append(typed_ink(b, k - 0.3, 54, 1180, 230 + i * 120, RED, "head", t=ta))
    if tl > 3.0: lay.append(stamp("ОТКЛОНЕНО", (tl - 3.0) / 0.4, W * 0.72, H * 0.72, 120, RED, -14))
    lay.append(elo_hud(100)); lay.append(tab_hud()); return C.over(bg, *lay)

def S_memo(tl, dur, ta, header="ПАМЯТКА · ДЕЛО № 1", rows=None, stamp_text="ДЕЛО № 1 ЗАКРЫТО"):
    """памятка-чеклист + штамп «закрыто». Без kwargs — Дело 1 без изменений; rows/header/stamp_text — для Дела 2."""
    if rows is None:
        rows = [("ОСТАНОВИТЬ ЧАСЫ", True), ("ПОТРЕБОВАТЬ ФЕРЗЯ", True), ("ПЕРЕВОРАЧИВАТЬ ЛАДЬЮ", False)]
    bg = drift(paper_bg(9, PAPER2), ta, 6, 15.0); lay = [typed_ink(header, min(1, tl / 0.6), 36, 120, 130, GREY, "head_r", t=ta)]
    for i, (txt, ok) in enumerate(rows):
        k = (tl - 0.5 - i * 1.0) / 0.8
        if k <= 0: break
        lay.append(typed_ink(txt, k, 62, 220, 240 + i * 130, INK, "head", t=ta))
        s = C.layer(); d = ImageDraw.Draw(s); x, y = 120 * SS, (255 + i * 130) * SS; e = C.clamp(k * 1.5)
        d.rectangle([x, y, x + 60 * SS, y + 60 * SS], outline=INK + (255,), width=4 * SS)
        if ok: d.line([x + 10 * SS, y + 30 * SS, x + (10 + 16 * e) * SS, y + (30 + 18 * e) * SS, x + (10 + 44 * e) * SS, y + (48 - 36 * e) * SS], fill=GREEN + (255,), width=8 * SS, joint="curve")
        else:
            d.line([x + 8 * SS, y + 8 * SS, x + (8 + 44 * e) * SS, y + (8 + 44 * e) * SS], fill=RED + (255,), width=8 * SS); d.line([x + 52 * SS, y + 8 * SS, x + (52 - 44 * e) * SS, y + (8 + 44 * e) * SS], fill=RED + (255,), width=8 * SS)
        lay.append(C.done(s))
    if tl > dur - 1.2: lay.append(stamp(stamp_text, (tl - (dur - 1.2)) / 0.4, W * 0.62, H * 0.78, 100, INK, -8))
    lay.append(elo_hud(100)); lay.append(tab_hud()); return C.over(bg, *lay)

def S_yard(tl, dur, ta):
    """«так делают в каждом дворе, в каждом клубе» — три быстрых наброска доски с перевёрнутой ладьёй и штампы"""
    bg = drift(paper_bg(10, PAPER2), ta, 8, 16.0); lay = []
    tags = ["ДВОР", "КЛУБ", "ТУРНИР"]
    for i in range(3):
        k = (tl - i * 0.7) / 0.5
        if k <= 0: break
        cx = 380 + i * 580; b = board_ink({"d1": "r", "e1": "K", "e8": "k", "f2": "P"}, 0, 300, cx, H * 0.5, ("d1", 1.0), (), [("d1", k)], tilt=(-4, 3, -2)[i])
        lay.append(C.alpha(b, min(1, k * 3))); lay.append(stamp(tags[i], k, cx, H * 0.5 + 250, 70, INK, (-9, 6, -4)[i], False))
    if tl > 2.3: lay.append(ink_note("ВСЕ ПОНИМАЮТ: ЭТО ФЕРЗЬ", 560, 120, (tl - 2.3) / 0.9, 56, RED, -2))
    return C.over(bg, *lay)

def S_case_switch(tl, dur, ta):
    """ПЕРЕХОД Дело 1 → Дело 2 (вся реплика 19, ~2,6 с): закрытая папка №1 уменьшается и падает в стопку закрытых
    дел внизу слева; новая папка №2 влетает из верхнего правого угла с хлопком, на ней печатается «РОКИРОВКА ПОД
    ОГНЁМ»; ярлык HUD перещёлкивается «ДЕЛО 1/8»→«ДЕЛО 2/8»; счётчик Эло остаётся 0100."""
    bg = drift(desk_bg(), ta, 4, 17.0); lay = []
    # папка №1 — уже закрыта (стоит на столе со штампом), едет вниз в стопку и уменьшается
    k1 = C.out_expo(C.clamp((tl - 0.1) / 0.75))
    cx1 = C.lerp(W * 0.52, W * 0.14, k1); cy1 = C.lerp(H * 0.50, H * 0.90, k1); sc1 = C.lerp(1.0, 0.30, k1); rot1 = C.lerp(-1.5, -7.0, k1)
    im1 = _folder_img("ДЕЛО № 1", None, rot=rot1)
    if sc1 < 0.999: im1 = im1.resize((max(2, int(im1.width * sc1)), max(2, int(im1.height * sc1))), Image.LANCZOS)
    # _folder_img рисуется в обычном (не супersampled) масштабе — композитим на холст W×H напрямую, без *SS (как в folder())
    f1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f1.alpha_composite(im1, (int(cx1 - im1.width / 2), int(cy1 - im1.height / 2))); lay.append(f1)
    lay.append(stamp("ДЕЛО № 1 ЗАКРЫТО", 1.0, cx1, cy1 - 40 * sc1, max(34, int(74 * sc1)), INK, -8, True))
    # папка №2 — влетает из верхнего правого угла и ложится в центр стола
    if tl > 0.55:
        e2 = C.out_expo(C.clamp((tl - 0.55) / 0.85))
        cx2 = C.lerp(W * 1.22, W * 0.5, e2); cy2 = C.lerp(-H * 0.35, H * 0.48, e2); rot2 = C.lerp(11.0, -1.0, e2)
        im2 = _folder_img("ДЕЛО № 2", None, rot=rot2)
        f2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f2.alpha_composite(im2, (int(cx2 - im2.width / 2), int(cy2 - im2.height / 2))); lay.append(f2)
        if tl > 1.35: lay.append(typed_center("РОКИРОВКА ПОД ОГНЁМ", (tl - 1.35) / 0.9, W * 0.5, H * 0.70, 70, INK))
    # HUD: ярлык «перекидывается», Эло остаётся на месте
    lay.append(tab_hud_switch(C.clamp((tl - 1.6) / 0.5)))
    lay.append(elo_hud(100))
    return C.over(bg, *lay)

# ───────────────────────── вопросы присяжным: один текст на реплику-вопрос И на план-паузу перед вердиктом,
# ключ словаря — номер реплики ВЕРДИКТА (той, перед которой стоит пауза [ПАУЗА N] в сценарии)
QUESTIONS = {15: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?"),
             24: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ЛАДЬЯ АТАКОВАНА. РОКИРОВКА ЗАКОННА?")}

# ───────────────────────── план: реплика → кадры (доли длительности). Звук на каждой склейке.
def plan():
    P = {}
    P[1] = [(0.32, S_cover, dict(text1="МОНРЕАЛЬ · 2017")), (0.30, S_cover, dict(text1="ФИНАЛ ЧЕМПИОНАТА КАНАДЫ", text2="БЛИЦ · ПЛЕЙ-ОФФ ЗА ТИТУЛ")), (0.38, S_clock, dict(seq=("0:08", "0:07", "0:06"), note="У НОРИЦЫНА — СЕКУНДЫ"))]
    P[2] = [(0.4, S_board, dict(pieces=POS_START, arrows=[("d2", "d1", 0.2)], hl=["d1"], note="ПЕШКА — НА ПОСЛЕДНЮЮ ЛИНИЮ")), (0.3, S_box, dict(note="ФЕРЗЯ НЕТ")), (0.3, S_photo, dict(name="sambuev/sambuev_01.jpg", label="Батор Самбуев", note="ФЕРЗЬ — В ЕГО КУЛАКЕ", cx=W * 0.34))]
    P[3] = [(0.55, S_board, dict(pieces=dict(POS_PROMO, d1="R"), flip=("d1", 0.1), circles=[("d1", 0.5)], note="СНЯТАЯ ЛАДЬЯ — ВВЕРХ НОГАМИ")), (0.45, S_type, dict(lines=["«ФЕРЗЬ!»"], px=220, y=380, color=RED, kind="head", prop=("♜",)))]
    P[4] = [(0.36, S_photo, dict(name="blitz_clock/blitz_clock_01.jpg", label="Часы нажаты", note="0:04", cx=W * 0.38, big=True)), (0.34, S_type, dict(lines=["СОПЕРНИК ЗОВЁТ АРБИТРА"], px=72, y=380, prop=("♚", "♔"))), (0.30, S_type, dict(lines=["И ВОТ ЗДЕСЬ —", "САМОЕ ИНТЕРЕСНОЕ"], px=84, y=330, color=RED, prop=("♜",)))]
    P[5] = [(1.0, S_title, {})]
    P[6] = [(1.0, S_question_demo, {})]
    P[7] = [(1.0, S_elo_demo, {})]
    P[8] = [(1.0, S_gavel, {})]
    P[9] = [(1.0, S_case_cover, {})]
    P[10] = [(0.35, S_type, dict(lines=["2017"], px=260, y=300)), (0.65, S_two_photos, dict(a="noritsyn/noritsyn_06.jpg", la="Николай Норицын · IM", b="sambuev/sambuev_02.jpg", lb="Батор Самбуев · GM", tag="НА КОНУ — ТИТУЛ ЧЕМПИОНА КАНАДЫ"))]
    P[11] = [(0.55, S_board, dict(pieces=POS_START, arrows=[("d2", "d1", 0.2)], hl=["d1"], note="ДОШЛА ДО КРАЯ — ЛЮБАЯ ФИГУРА")), (0.45, S_board, dict(pieces=dict(POS_PROMO, d1="Q"), circles=[("d1", 0.2)], note="ОБЫЧНО — ФЕРЗЬ", cx=W * 0.6))]
    P[12] = [(0.45, S_box, dict(note="ВТОРОГО ФЕРЗЯ НЕТ")), (0.55, S_clock, dict(seq=("0:06", "0:05", "0:04", "0:03"), note="ОСТАНОВИТЬ ЧАСЫ = ПОТЕРЯТЬ СЕКУНДЫ"))]
    P[13] = [(1.0, S_yard, {})]
    P[14] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[15]))]
    P[15] = [(1.0, S_verdict, {})]
    P[16] = [(1.0, S_rule, {})]
    P[17] = [(1.0, S_scoresheet, {})]
    P[18] = [(1.0, S_memo, {})]
    # ───────────────────────── ДЕЛО 2 «Рокировка под огнём» (реплики 19–27, раскадровка Fable 28.12.2026)
    P[19] = [(1.0, S_case_switch, {})]
    P[20] = [(0.30, S_cover, dict(text1="МОСКВА · 1974", text2="ФИНАЛ ПРЕТЕНДЕНТОВ", case_label="ДЕЛО № 2")),
              (0.45, S_photo, dict(name="korchnoi1974/korchnoi1974_07.jpg", label="Карпов — Корчной · Москва, 1974", note="21-Я ПАРТИЯ", cx=W * 0.34, big=True)),
              (0.25, S_photo, dict(name="match1974/match1974_05.jpg", label="Афиша матча", note="КОЛОННЫЙ ЗАЛ ДОМА СОЮЗОВ", crop=(0.33, 0.0)))]
    P[21] = [(0.55, S_board, dict(pieces=POS_D2, arrows=[("d5", "h1", 0.3)], hl=["e1", "h1"], circles=[("h1", 0.9)], note="ЛАДЬЯ h1 — ПОД УДАРОМ")),
              (0.45, S_board, dict(pieces=POS_D2, arrows=[("e1", "g1", 0.25), ("h1", "f1", 0.25)], note="МОЖНО ЛИ?", zoom=0.08,
                                    stamp2=dict(text="?", cx=W * 0.17, cy=H * 0.74, px=130, color=RED, rot=-6, t0=0.5, rise=0.4, ring=False)))]
    P[22] = [(0.35, S_type, dict(lines=["2 500 ПАРТИЙ"], px=200, y=360, prop=("♔",))),
              (0.35, S_photo, dict(name="korchnoi1974/korchnoi1974_12.webp", label="Виктор Корчной", note="ВСТАЁТ. ИДЁТ К АРБИТРУ", cx=W * 0.36)),
              (0.30, S_photo, dict(name="arbiter1974/arbiter1974_04.jpg", label="Сало Флор · арбитр матча", note="ВОПРОС НОВИЧКА", cx=W * 0.36))]
    P[23] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[24]))]
    P[24] = [(0.50, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ЛАДЬЯ АТАКОВАНА. РОКИРОВКА ЗАКОННА?", stamp_text="ЗАКОННО",
                                      color=GREEN, mark="ЗАКОННО", mark_shape="check", sub="АРБИТР САЛО ФЛОР · 1974", elo_before=100, elo_after=200)),
              (0.50, S_board, dict(pieces=POS_D2_CASTLED, arrows=[("e1", "g1", 0.2), ("h1", "f1", 0.2)], note="18. О-О. КАРПОВ СДАЛСЯ",
                                    stamp2=dict(text="1 : 0", cx=300, cy=430, px=56, color=INK, rot=-4, t0=1.0, rise=0.4, ring=False)))]
    P[25] = [(0.55, S_rule, dict(header="ПРАВИЛА ФИДЕ · СТАТЬЯ 3.8",
                                   lines=["Рокировка невозможна, если король под шахом,", "…если король проходит через битое поле,", "…если король встаёт под бой."],
                                   hl_word="король", note="ВСЁ.")),
              (0.45, S_board, dict(pieces=POS_D2, circles=[("e1", 0.2), ("f1", 0.4), ("g1", 0.6)], hl=["e1", "f1", "g1"], note="СМОТРИМ ТОЛЬКО НА КОРОЛЯ"))]
    P[26] = [(0.60, S_board, dict(pieces=POS_D2_THREE, arrows=[("d5", "h1", 0.2), ("f2", "h1", 0.5), ("h8", "h1", 0.8)], circles=[("h1", 1.0)], note="ХОТЬ ТРИ СРАЗУ", size=760)),
              (0.40, S_type, dict(lines=["ЛАДЬЯ — НЕ В СЧЁТ", "ПРАВИЛАМ БЕЗРАЗЛИЧНО"], px=84, y=330, color=RED, prop=("♖",)))]
    P[27] = [(0.35, S_photo, dict(name="korchnoi1974/korchnoi1974_02.png", label="Виктор Корчной", note="ЗА ВСЮ КАРЬЕРУ — НИ РАЗУ", cx=W * 0.36, crop=(0.0, 0.08))),
              (0.30, S_type, dict(lines=["ПОНАДОБИЛОСЬ —", "В МАТЧЕ ЗА ПРАВО ИГРАТЬ С ЧЕМПИОНОМ МИРА"], px=72, y=330, prop=("♔", "♚"), prop_y=H * 0.74)),
              (0.35, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 2",
                                    rows=[("СМОТРЕТЬ ТОЛЬКО НА КОРОЛЯ", True), ("ЛАДЬЮ ПОД БОЕМ — РОКИРОВАТЬ", True), ("КОРОЛЯ — ЧЕРЕЗ БИТОЕ ПОЛЕ", False)],
                                    stamp_text="ДЕЛО № 2 ЗАКРЫТО"))]
    return P

SFX = {S_cover: "swoosh.mp3", S_clock: "tick.mp3", S_board: "scribble.mp3", S_box: "thud.mp3", S_photo: "click.mp3", S_two_photos: "click.mp3",
       S_type: "whoosh.mp3", S_title: "thud.mp3", S_question_demo: "tick.mp3", S_elo_demo: "click.mp3", S_gavel: "thud.mp3", S_case_cover: "swoosh.mp3",
       S_question: "tick.mp3", S_verdict: "thud.mp3", S_rule: "scribble.mp3", S_scoresheet: "scribble.mp3", S_memo: "click.mp3", S_yard: "scribble.mp3",
       S_case_switch: "thud.mp3"}

DETAILS = [("♙", 0.08, 0.86, 120), ("27.08.2017", 0.84, 0.08, 46), ("✎", 0.93, 0.80, 100), ("№ 1", 0.07, 0.09, 60), ("♘", 0.92, 0.14, 120),
           ("ФИДЕ 4.4", 0.09, 0.93, 46), ("♗", 0.06, 0.52, 110), ("✓", 0.94, 0.50, 96), ("0:04", 0.90, 0.92, 54), ("♕", 0.50, 0.94, 110)]

def details(im, t, shots):
    """медленный наезд 1,00→1,035 внутри каждого плана (его слово 28.12 «чуть динамичнее»). Сыпавшиеся по полям детали убраны по его слову 28.12 ~15:50 (налезали на фигуры и фразы)."""
    a = b = None
    for sa, sb, *_ in shots:
        if sa <= t < sb: a, b = sa, sb; break
    if a is not None and b > a:
        z = 1 + 0.035 * (t - a) / (b - a); w, h = int(W / z), int(H / z)
        im = im.crop(((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h)).resize((W, H), Image.BILINEAR)
    return im  # ЕГО СЛОВО 28.12 ~15:50: «фигурки налазят друг на друга, на фразы, на квадратики» — слой сыпавшихся деталей СНЯТ; остаётся только наезд

def _case2_wrap(fn, tab_text, elo_val):
    """оборачивает готовый кадр сцены ярлыком HUD + счётчиком Эло — так HUD для Дела 2 ставится ОДНИМ механизмом
    (не литералом в каждой сцене). elo_val=None — не трогать Эло (сцена уже рисует его сама, напр. вердикт с всплеском)."""
    def _f(tl_, dur_, ta_, **kw):
        im = fn(tl_, dur_, ta_, **kw); over = [tab_hud(tab_text)]
        if elo_val is not None: over.append(elo_hud(elo_val))
        return C.over(im, *over)
    return _f

def apply_case2_hud(shots, tl, sfx):
    """HUD «ДЕЛО 2 / 8» + Эло для всех планов реплик ≥20 (реплика 19 — сама сцена перехода, со своей анимацией
    HUD); Эло 0100 до вердикта (реплика 24), 0200 после; на самом вердикте (S_verdict) Эло не трогаем — он
    анимирует всплеск «+100» сам, добавляем только ярлык."""
    ns = sorted(tl)
    def n_at(t):
        best = ns[0]
        for n in ns:
            if tl[n]["start"] <= t + 1e-6: best = n
            else: break
        return best
    out = []
    for a, b, fn, kw, isp in shots:
        n = n_at(a)
        if 20 <= n <= 27:
            elo = None if fn is S_verdict else (100 if n < 24 else 200)
            fn2 = _case2_wrap(fn, "ДЕЛО 2 / 8", elo); sfx[fn2] = sfx.get(fn, "click.mp3")
            out.append((a, b, fn2, kw, isp))
        else:
            out.append((a, b, fn, kw, isp))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out_b"); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args()
    import sudlib as L
    tl = L.load_timeline()
    question_kw_by_seg = {n: dict(timer_from=0.0, **q) for n, q in QUESTIONS.items()}
    shots = L.build_shots(tl, plan(), S_question, question_kw_by_seg, S_type)
    shots = apply_case2_hud(shots, tl, SFX)
    if a.smoke: L.smoke(shots, a.out, "smoke_b.jpg", post=lambda im, t: details(im, t, shots)); return
    L.encode(shots, a.out, "delo1_B_papka.mp4", SFX, "mystery.mp3", 0.16, "sheet_b.jpg", post=lambda im, t: C.grain(details(im, t, shots), t, 0.03))

if __name__ == "__main__":
    main()
