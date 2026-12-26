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
ZVUK = os.path.join(HERE, "..", "f001", "zvuk")
INK = (28, 26, 30); RED = (190, 36, 30); RED2 = (214, 60, 48); GREY = (105, 100, 95); YEL = (250, 222, 60); GREEN = (40, 120, 70)
PAPER = (236, 228, 208); PAPER2 = (222, 212, 188); MANILA = (214, 186, 130); WOOD = (74, 50, 32)
GLYPH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PIECE = {"K": "♔", "Q": "♕", "R": "♖", "B": "♗", "N": "♘", "P": "♙",
         "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟"}
rng = random.Random(7)

# ───────────────────────── тайминг реплик
def load_timeline():
    tl = json.load(open(os.path.join(VOICE, "timeline.json"), encoding="utf-8"))
    return {s["n"]: s for s in tl}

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

def photo_card(name, size=(620, 440), rot=-3.0, label=None, k=1.0, cx=None, cy=None):
    """фото-улика на белой подложке, булавка сверху, подпись печатной машинкой; k — выезд"""
    cx = W * 0.3 if cx is None else cx; cy = H * 0.5 if cy is None else cy
    p = os.path.join(FOTO, name); im = Image.open(p).convert("RGB") if os.path.exists(p) else C.placeholder(name, size)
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

def tab_hud(text="ДЕЛО 1 / 8"):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = 96 * SS, 54 * SS
    d.rounded_rectangle([x0, y0, x0 + 250 * SS, y0 + 60 * SS], radius=8 * SS, fill=MANILA + (240,), outline=(150, 120, 70, 255), width=3 * SS)
    d.text((x0 + 125 * SS, y0 + 31 * SS), text, font=C.font("head", 30 * SS), fill=INK + (255,), anchor="mm")
    return C.done(im)

def timer_ring(k, cx=W * 0.5, cy=H * 0.62, r=120, secs=3):
    """секундомер «законно или нет?»: кольцо убывает, цифра в центре"""
    im = C.layer(); d = ImageDraw.Draw(im); kk = C.clamp(k)
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], outline=INK + (255,), width=6 * SS, fill=(248, 246, 240, 240))
    d.arc([(cx - r + 14) * SS, (cy - r + 14) * SS, (cx + r - 14) * SS, (cy + r - 14) * SS], -90, -90 + 360 * (1 - kk), fill=RED + (255,), width=16 * SS)
    n = max(1, int(math.ceil(secs * (1 - kk) - 1e-6))); d.text((cx * SS, (cy + 4) * SS), str(n), font=C.font("head", 110 * SS), fill=INK + (255,), anchor="mm")
    return C.done(im)

def checkbox_form(k, cx=W * 0.5, y=H * 0.80, mark=None):
    """два окошка: ЗАКОННО / НЕЗАКОННО; mark — какое отметить крестом маркера"""
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head", 46 * SS)
    for i, (txt, dx) in enumerate((("ЗАКОННО", -330), ("НЕЗАКОННО", 150))):
        x = (cx + dx) * SS; d.rectangle([x, y * SS, x + 54 * SS, (y + 54) * SS], outline=INK + (255,), width=4 * SS, fill=(248, 246, 240, 230))
        d.text((x + 76 * SS, (y + 27) * SS), txt, font=f, fill=INK + (255,), anchor="lm")
        if mark == txt and k > 0:
            e = C.clamp(k); d.line([x + 8 * SS, (y + 8) * SS, x + (8 + 38 * e) * SS, (y + 8 + 38 * e) * SS], fill=RED + (255,), width=9 * SS)
            if e > 0.5: d.line([x + 46 * SS, (y + 8) * SS, x + (46 - 38 * (e - 0.5) * 2) * SS, (y + 8 + 38 * (e - 0.5) * 2) * SS], fill=RED + (255,), width=9 * SS)
    return C.done(im)

def ink_note(text, x, y, k=1.0, px=40, color=RED, rot=-4.0):
    """пометка «от руки» красным — курсив, с лёгким наклоном"""
    lines, px2 = C.fit_lines([text], "serif_i", px, x, "ls"); f = C.font("serif_i", px2 * SS)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = int(d0.textlength(lines[0], font=f)) + 20 * SS
    im = Image.new("RGBA", (tw, int(px2 * 1.5 * SS)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); n = int(len(lines[0]) * C.clamp(k))
    d.text((10 * SS, px2 * 0.1 * SS), lines[0][:n], font=f, fill=color + (240,)); im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    lay = C.layer(); lay.alpha_composite(im, (x * SS, y * SS)); return C.done(lay)

def dark_veil(a=0.35):
    k = ("veil", a)
    if k not in _cache: _cache[k] = Image.new("RGBA", (W, H), (10, 8, 8, int(255 * a)))
    return _cache[k]

# ───────────────────────── кадры (shots). Каждый: fn(tl, dur, t_abs) → RGB
POS_START = {"e1": "K", "a1": "R", "h2": "P", "g2": "P", "f2": "P", "d2": "P", "e8": "k", "a8": "r", "h7": "p", "g7": "p", "b5": "b", "c6": "n"}
POS_PROMO = {"e1": "K", "a1": "R", "h2": "P", "g2": "P", "f2": "P", "e8": "k", "a8": "r", "h7": "p", "g7": "p", "b5": "b", "c6": "n"}

def S_cover(tl, dur, ta, text1="МОНРЕАЛЬ · 2017", text2=None):
    bg = drift(paper_bg(2, PAPER2), ta, 10, 1.0); lay = [folder(min(1, tl / 0.5), "ДЕЛО № 1", None, rot=-2.5)]
    lay.append(typed_ink(text1, tl / 0.9, 64, 560, 380, INK, "head", t=ta))
    if text2: lay.append(typed_ink(text2, (tl - 0.6) / 1.1, 44, 560, 470, GREY, "head_r", t=ta))
    return C.over(bg, *lay)

def S_clock(tl, dur, ta, seq=("0:06", "0:05", "0:04"), press_at=None, note=None):
    bg = drift(desk_bg(), ta, 6, 2.0); i = min(len(seq) - 1, int(tl / max(0.4, dur / len(seq)))); press = 0.0
    if press_at is not None and tl > press_at: press = 1 - C.out_expo(min(1, (tl - press_at) / 0.25)) * 0.0 + (1.0 if tl - press_at < 0.3 else 0.3)
    lay = [clock_card(seq[i], min(1, tl / 0.45), press=press)]
    if note and tl > 0.8: lay.append(ink_note(note, 1180, 260, (tl - 0.8) / 0.8, 48))
    return C.over(bg, *lay)

def S_board(tl, dur, ta, pieces, arrows=(), circles=(), hl=(), flip=None, note=None, note_xy=(150, 220), cx=W * 0.6, zoom=0.0, size=620):
    bg = drift(paper_bg(3, PAPER), ta, 10, 3.0)
    ar = [(a, b, (tl - t0) / 0.5) for a, b, t0 in arrows]; ci = [(sq, (tl - t0) / 0.5) for sq, t0 in circles]
    fl = (flip[0], (tl - flip[1]) / 0.6) if flip else None
    sz = int(size * (1 + zoom * tl / max(dur, 0.1)))
    lay = [board_ink(pieces, tl, sz, cx, H * 0.53, fl, ar, ci, hl, tilt=-1.5)]
    if note: lay.append(ink_note(note, note_xy[0], note_xy[1], (tl - 0.3) / 0.9, 50))
    return C.over(bg, *lay)

def S_box(tl, dur, ta, note="ВТОРОГО ФЕРЗЯ НЕТ"):
    bg = drift(desk_bg(), ta, 6, 4.0); lay = [box_card(min(1, tl / 0.5))]
    if tl > 0.5: lay.append(marker_circle(W * 0.5 - 300, H * 0.42, 70, 90, (tl - 0.5) / 0.6))
    if tl > 0.9: lay.append(ink_note(note, 1150, 180, (tl - 0.9) / 0.8, 52))
    return C.over(bg, *lay)

def S_photo(tl, dur, ta, name, label, note=None, cx=W * 0.36, circle=None, big=False):
    bg = drift(paper_bg(4, PAPER2), ta, 8, 5.0); size = (1000, 640) if big else (680, 470)
    lay = [photo_card(name, size, -2.5 if cx < W / 2 else 2.5, label, min(1, tl / 0.55), cx, H * 0.52)]
    if circle and tl > 0.6: lay.append(marker_circle(circle[0], circle[1], circle[2], circle[3], (tl - 0.6) / 0.7))
    if note and tl > 0.7: lay.append(ink_note(note, int(cx + 420) if cx < W / 2 else 120, 300, (tl - 0.7) / 0.9, 48))
    return C.over(bg, *lay)

def S_two_photos(tl, dur, ta, a, la, b, lb, tag=None):
    bg = drift(paper_bg(4, PAPER2), ta, 8, 5.0)
    lay = [photo_card(a, (560, 420), -3.0, la, min(1, tl / 0.5), W * 0.27, H * 0.5), photo_card(b, (560, 420), 3.0, lb, min(1, (tl - 0.35) / 0.5), W * 0.73, H * 0.5)]
    if tl > 0.9:
        s = C.layer(); d = ImageDraw.Draw(s); k = min(1, (tl - 0.9) / 0.5); x2 = W * 0.27 + (W * 0.46) * k
        red_string(d, [(W * 0.27 * SS, (H * 0.5 - 230) * SS), (x2 * SS, (H * 0.5 - 230) * SS)], 40 * SS, 3 * SS); lay.append(C.done(s))
        if tag and tl > 1.3: lay.append(ink_note(tag, int(W * 0.5 - 260), int(H * 0.5 - 330), (tl - 1.3) / 0.8, 46, RED, 0))
    return C.over(bg, *lay)

def S_type(tl, dur, ta, lines, px=66, y=300, color=INK, kind="head", bg_dark=False, stamp_text=None, stamp_at=0.0):
    bg = drift(paper_bg(5, PAPER), ta, 10, 6.0); lay = []
    if bg_dark: lay.append(dark_veil(0.2))
    per = max(0.5, dur * 0.7 / max(1, len(lines)))
    for i, ln in enumerate(lines): lay.append(typed_ink(ln, (tl - i * per) / per, px, 120, y + i * int(px * 1.45), color, kind, t=ta))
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
    bg = drift(desk_bg(), ta, 4, 11.0); lay = [folder(min(1, tl / 0.5), "ДЕЛО № 1", "ПЕРЕВЁРНУТАЯ ЛАДЬЯ", rot=-1.0)]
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

def S_verdict(tl, dur, ta):
    bg = drift(paper_bg(6, PAPER), ta, 6, 12.0); lay = [typed_ink("ВОПРОС ПРИСЯЖНЫМ", 1, 40, 120, 120, GREY, "head_r"), typed_ink("ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", 1, 78, 120, 190, INK, "head")]
    lay.append(checkbox_form((tl - 0.1) / 0.4, W * 0.5, H * 0.84, mark="НЕЗАКОННО"))
    lay.append(stamp("НЕЗАКОННО", tl / 0.35, W * 0.5, H * 0.52, 190, RED, -12, True, "АРБИТР: ПЬЕР ДЕНОНМЕ · ФИДЕ"))
    lay.append(elo_hud(100 if tl > 0.6 else 0, (tl - 0.6) / 1.0 if 0.6 < tl < 1.6 else 0.0, ta))
    return C.over(bg, *lay)

def S_rule(tl, dur, ta):
    bg = drift(paper_bg(7, PAPER), ta, 6, 13.0)
    lines = ["ПРАВИЛА ШАХМАТ ФИДЕ · СТАТЬЯ 4.4(d)", "Если игрок ставит на поле превращения фигуру,", "выбор фигуры считается сделанным.", "«Перевёрнутая ладья» в правилах не существует:", "какую фигуру поставили — той и ходите."]
    lay = [typed_ink(lines[0], min(1, tl / 0.8), 36, 120, 130, GREY, "head_r", t=ta)]
    for i, ln in enumerate(lines[1:]): lay.append(typed_ink(ln, (tl - 0.5 - i * 0.75) / 0.75, 48, 120, 230 + i * 88, INK, "serif", t=ta))
    if tl > 3.2: lay.insert(1, marker_hl(110, 230 + 2 * 88 - 6, 1380, 62, (tl - 3.2) / 0.6))
    if tl > 4.0: lay.insert(1, marker_hl(110, 230 + 3 * 88 - 6, 1300, 62, (tl - 4.0) / 0.6))
    lay.append(elo_hud(100)); lay.append(tab_hud()); return C.over(bg, *lay)

def S_scoresheet(tl, dur, ta):
    bg = drift(paper_bg(8, PAPER), ta, 6, 14.0)
    lay = [typed_ink("ПРОТОКОЛ · ПЛЕЙ-ОФФ · БЛИЦ", min(1, tl / 0.6), 36, 120, 130, GREY, "head_r", t=ta)]
    rows = [("НОРИЦЫН — САМБУЕВ", "0 : 1"), ("ТИТУЛ ЧЕМПИОНА КАНАДЫ", "САМБУЕВ"), ("АПЕЛЛЯЦИЯ", "ОТКЛОНЕНА")]
    for i, (a, b) in enumerate(rows):
        k = (tl - 0.4 - i * 0.9) / 0.8; lay.append(typed_ink(a, k, 54, 120, 230 + i * 120, INK, "head", t=ta)); lay.append(typed_ink(b, k - 0.3, 54, 1180, 230 + i * 120, RED, "head", t=ta))
    if tl > 3.0: lay.append(stamp("ОТКЛОНЕНО", (tl - 3.0) / 0.4, W * 0.72, H * 0.72, 120, RED, -14))
    lay.append(elo_hud(100)); lay.append(tab_hud()); return C.over(bg, *lay)

def S_memo(tl, dur, ta):
    bg = drift(paper_bg(9, PAPER2), ta, 6, 15.0); lay = [typed_ink("ПАМЯТКА · ДЕЛО № 1", min(1, tl / 0.6), 36, 120, 130, GREY, "head_r", t=ta)]
    rows = [("ОСТАНОВИТЬ ЧАСЫ", True), ("ПОТРЕБОВАТЬ ФЕРЗЯ", True), ("ПЕРЕВОРАЧИВАТЬ ЛАДЬЮ", False)]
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
    if tl > dur - 1.2: lay.append(stamp("ДЕЛО № 1 ЗАКРЫТО", (tl - (dur - 1.2)) / 0.4, W * 0.62, H * 0.78, 100, INK, -8))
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

# ───────────────────────── план: реплика → кадры (доли длительности). Звук на каждой склейке.
def plan():
    P = {}
    P[1] = [(0.32, S_cover, dict(text1="МОНРЕАЛЬ · 2017")), (0.30, S_cover, dict(text1="ФИНАЛ ЧЕМПИОНАТА КАНАДЫ", text2="БЛИЦ · ПЛЕЙ-ОФФ ЗА ТИТУЛ")), (0.38, S_clock, dict(seq=("0:08", "0:07", "0:06"), note="У НОРИЦЫНА — СЕКУНДЫ"))]
    P[2] = [(0.4, S_board, dict(pieces=POS_START, arrows=[("d2", "d1", 0.2)], hl=["d1"], note="ПЕШКА — НА ПОСЛЕДНЮЮ ЛИНИЮ")), (0.3, S_box, dict(note="ФЕРЗЯ НЕТ")), (0.3, S_photo, dict(name="sambuev/sambuev_01.jpg", label="Батор Самбуев", note="ФЕРЗЬ — В ЕГО КУЛАКЕ", cx=W * 0.34))]
    P[3] = [(0.55, S_board, dict(pieces=dict(POS_PROMO, d1="R"), flip=("d1", 0.1), circles=[("d1", 0.5)], note="СНЯТАЯ ЛАДЬЯ — ВВЕРХ НОГАМИ")), (0.45, S_type, dict(lines=["«ФЕРЗЬ!»"], px=220, y=380, color=RED, kind="head"))]
    P[4] = [(0.36, S_photo, dict(name="blitz_clock/blitz_clock_01.jpg", label="Часы нажаты", note="0:04", cx=W * 0.38, big=True)), (0.34, S_type, dict(lines=["СОПЕРНИК ЗОВЁТ АРБИТРА"], px=72, y=380)), (0.30, S_type, dict(lines=["И ВОТ ЗДЕСЬ —", "САМОЕ ИНТЕРЕСНОЕ"], px=84, y=330, color=RED))]
    P[5] = [(1.0, S_title, {})]
    P[6] = [(1.0, S_question_demo, {})]
    P[7] = [(1.0, S_elo_demo, {})]
    P[8] = [(1.0, S_gavel, {})]
    P[9] = [(1.0, S_case_cover, {})]
    P[10] = [(0.35, S_type, dict(lines=["2017"], px=260, y=300)), (0.65, S_two_photos, dict(a="noritsyn/noritsyn_06.jpg", la="Николай Норицын · IM", b="sambuev/sambuev_02.jpg", lb="Батор Самбуев · GM", tag="НА КОНУ — ТИТУЛ ЧЕМПИОНА КАНАДЫ"))]
    P[11] = [(0.55, S_board, dict(pieces=POS_START, arrows=[("d2", "d1", 0.2)], hl=["d1"], note="ДОШЛА ДО КРАЯ — ЛЮБАЯ ФИГУРА")), (0.45, S_board, dict(pieces=dict(POS_PROMO, d1="Q"), circles=[("d1", 0.2)], note="ОБЫЧНО — ФЕРЗЬ", cx=W * 0.6))]
    P[12] = [(0.45, S_box, dict(note="ВТОРОГО ФЕРЗЯ НЕТ")), (0.55, S_clock, dict(seq=("0:06", "0:05", "0:04", "0:03"), note="ОСТАНОВИТЬ ЧАСЫ = ПОТЕРЯТЬ СЕКУНДЫ"))]
    P[13] = [(1.0, S_yard, {})]
    P[14] = [(1.0, S_question, dict(timer_from=None))]
    P[15] = [(1.0, S_verdict, {})]
    P[16] = [(1.0, S_rule, {})]
    P[17] = [(1.0, S_scoresheet, {})]
    P[18] = [(1.0, S_memo, {})]
    return P

SFX = {S_cover: "swoosh.mp3", S_clock: "tick.mp3", S_board: "scribble.mp3", S_box: "thud.mp3", S_photo: "click.mp3", S_two_photos: "click.mp3",
       S_type: "whoosh.mp3", S_title: "thud.mp3", S_question_demo: "tick.mp3", S_elo_demo: "click.mp3", S_gavel: "thud.mp3", S_case_cover: "swoosh.mp3",
       S_question: "tick.mp3", S_verdict: "thud.mp3", S_rule: "scribble.mp3", S_scoresheet: "scribble.mp3", S_memo: "click.mp3", S_yard: "scribble.mp3"}

def build_shots(tl):
    """абсолютные кадры: [(t0, t1, fn, kw)]; пауза перед репликой 15 — вопрос с секундомером"""
    P = plan(); shots = []; ns = sorted(tl); end = tl[ns[-1]]["end"] + 1.0
    for i, n in enumerate(ns):
        s = tl[n]; t0 = s["start"]; t1 = tl[ns[i + 1]]["start"] if i + 1 < len(ns) else end
        if n == 14: t1 = tl[15]["start"] - 3.0          # вопрос идёт до начала паузы
        if n == 15:                                     # пауза 3 с: секундомер, потом вердикт
            shots.append((t0 - 3.0, t0, S_question, dict(timer_from=0.0), True))
        parts = P.get(n, [(1.0, S_type, dict(lines=[s["text"][:40]]))]); total = sum(p[0] for p in parts); tt = t0
        for frac, fn, kw in parts:
            d = (t1 - t0) * frac / total; shots.append((tt, tt + d, fn, kw, False)); tt += d
    return shots

def render(out, smoke=False):
    os.makedirs(out, exist_ok=True); tl = load_timeline(); shots = build_shots(tl)
    total = shots[-1][1]; nfr = int(total * FPS); print("реплик", len(tl), "кадров-планов", len(shots), "длительность %.1f с, %d кадров" % (total, nfr))
    for a, b, fn, kw, _ in shots:
        if b - a > 5.2: print("ВНИМАНИЕ: план длиннее 5 с: %s %.1f–%.1f" % (fn.__name__, a, b))
    if smoke:
        tiles = []
        for a, b, fn, kw, _ in shots:
            t = a + min(0.9, (b - a) * 0.6); im = fn(t - a, b - a, t, **kw).convert("RGB"); tiles.append((t, im))
        cols = 4; tw, th = 480, 270; rows = (len(tiles) + cols - 1) // cols; sh = Image.new("RGB", (cols * tw, rows * (th + 24)), (20, 20, 20)); d = ImageDraw.Draw(sh)
        for i, (t, im) in enumerate(tiles):
            sh.paste(im.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * (th + 24))); d.text(((i % cols) * tw + 6, (i // cols) * (th + 24) + th + 4), "%.1f с" % t, fill=(230, 230, 230))
        sh.save(os.path.join(out, "smoke_b.jpg"), quality=85); print("smoke →", os.path.join(out, "smoke_b.jpg")); return
    vpath = os.path.join(out, "delo1_b_video.mp4")
    p = subprocess.Popen([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vpath], stdin=subprocess.PIPE)
    si = 0
    for f in range(nfr):
        t = f / FPS
        while si + 1 < len(shots) and t >= shots[si][1]: si += 1
        a, b, fn, kw, _ = shots[si]; im = fn(t - a, b - a, t, **kw).convert("RGB")
        # склейка: короткий наплыв 4 кадра
        if t - a < 4 / FPS and si > 0:
            pa, pb, pfn, pkw, _ = shots[si - 1]; prev = pfn(pb - pa - 1 / FPS, pb - pa, t, **pkw).convert("RGB"); im = Image.blend(prev, im, (t - a) * FPS / 4 + 0.25)
        im = C.grain(im, t, 0.03); p.stdin.write(np.asarray(im, np.uint8).tobytes())
        if f % 300 == 0: print("кадр", f, "/", nfr, flush=True)
    p.stdin.close(); p.wait()
    # ── звук: голос + подложка + звук на каждой склейке
    SR = 48000
    def load(path, dur=None):
        cmd = [C.ffmpeg(), "-v", "error", "-i", path] + (["-t", "%.3f" % dur] if dur else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    mix = np.zeros(int(total * SR) + SR, np.float32); v = load(os.path.join(VOICE, "voice.mp3")); mix[:len(v)] += v
    try:
        m = load(os.path.join(ZVUK, "mystery.mp3"))
        if len(m) < len(mix): m = np.tile(m, int(len(mix) / len(m)) + 1)
        m = m[:len(mix)].copy(); fade = np.linspace(1, 0, 2 * SR); m[-2 * SR:] *= fade; mix += m * 0.16
    except Exception as e: print("подложка:", e)
    last = {}
    for a, b, fn, kw, _ in shots:
        name = SFX.get(fn, "click.mp3")
        try:
            s = load(os.path.join(ZVUK, name), 1.6); i0 = int(a * SR); g = 0.42 if name in ("thud.mp3",) else 0.3
            mix[i0:i0 + len(s)] += s[:len(mix) - i0] * g
        except Exception as e: print("sfx", name, e)
    pk = np.max(np.abs(mix)) or 1.0
    if pk > 0.98: mix *= 0.98 / pk
    wav = os.path.join(out, "mix.wav"); subprocess.run([C.ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", wav], input=mix[:int(total * SR)].astype(np.float32).tobytes(), check=True)
    final = os.path.join(out, "ДЕЛО-1 — концепция Б ПАПКА ДЕЛА.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", vpath, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1,scale=384:-1,tile=5x%d" % (int(total) // 5 + 1), "-frames:v", "1", os.path.join(out, "sheet_b.jpg")], check=True)
    print("готово:", final)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out_b"); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args()
    render(a.out, a.smoke)
