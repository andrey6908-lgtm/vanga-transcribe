#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД — Дело 1 «Перевёрнутая ладья», КОНЦЕПЦИЯ Б «ПАПКА ДЕЛА».
Документальный мир: бумага, печатная машинка, штампы, фото-улики на булавках и красной нити, схемы доски чернилами,
красный маркер, жёлтый маркер. Кадр 1920×1080, 30 к/с, numpy + PIL. Тайминг — по репликам voice/timeline.json.
Запуск: python3 delo1_b.py --out out_b [--smoke]  (smoke: каждый 40-й кадр в контактный лист, без видео)."""
import argparse, hashlib, json, math, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import core as C, fx as FX
from core import W, H, FPS, SS
import chess  # ДЕЛА 3–8 (задание kod п.1): позиции досок из PGN/FEN — pip install chess в workflow

VOICE = os.path.join(HERE, "voice"); FOTO = os.environ.get("SHAH_FOTO", os.path.join(HERE, "sbor_out_delo1"))
# ДЕЛА 2–8: фото могут лежать в любой из папок сбора — ищем по порядку (28.12 Дело 2, 29.12 Дела 3–8)
FOTO_ROOTS = [FOTO] + [os.path.join(HERE, "sbor_out_delo%d" % i) for i in range(2, 9)]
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

_photo_hash_seen = {}

def _photo_dup_check(path, name):
    """ОДНО ФОТО — ОДИН РАЗ НА РОЛИК (задание kod п.6/раскадровка): сверка md5 между всеми sbor_out_* —
    если один и тот же файл (или байт-в-байт копия под другим slug/именем) уже использован под другим именем,
    кричим в stdout лога рендера, чтобы поймать это на smoke-листе (Fable/kod смотрят глазами)."""
    try:
        h = hashlib.md5(open(path, "rb").read()).hexdigest()
    except Exception:
        return
    prev = _photo_hash_seen.get(h)
    if prev and prev != name:
        print("ПОВТОР ФОТО: %s совпадает по md5 с уже использованным %s" % (name, prev), flush=True)
    else:
        _photo_hash_seen[h] = name

def photo_card(name, size=(620, 440), rot=-3.0, label=None, k=1.0, cx=None, cy=None, crop=(0.0, 0.0)):
    """фото-улика на белой подложке, булавка сверху, подпись печатной машинкой; k — выезд.
    crop=(top, bottom) в долях высоты — обрезать калибровочную шкалу/иконку на исходнике (Дело 2, 28.12)."""
    cx = W * 0.3 if cx is None else cx; cy = H * 0.5 if cy is None else cy
    p = None
    for root in FOTO_ROOTS:
        cand = os.path.join(root, name)
        if os.path.exists(cand): p = cand; break
    if p: _photo_dup_check(p, name)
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

def _place(im, cx, cy):
    """готовую RGBA-картинку (не супersampled) центрировать на холсте W×H — для ★-сцен Дел 3–8 (конверт, записка)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))); return lay

# ───────────────────────── доска чернилами
def board_ink(pieces, t=0.0, size=640, cx=W * 0.62, cy=H * 0.53, flip_rook=None, arrows=(), circles=(), hl=(), tilt=0.0,
              marks=(), ghost=(), trail=()):
    """схема доски на бумаге: клетки штриховкой чернил, фигуры — глифы; pieces {'d2':'P',...}; flip_rook ('d1', k) — ладья
    переворачивается на k; arrows [(from,to,k)] или [(from,to,k,double)] (double=True — «двойная насечка», взятие на
    проходе, Дело 4), circles [(sq,k)], hl [sq] (жёлтый маркер). ДЕЛА 3–8 (задание kod п.1):
    marks=[(sq,'x'|'o',k)] — красный крест/зелёный кружок на пустой клетке (Дело 5, пат);
    ghost=[(sq,glyph,k)] — пунктирный контур снятой/переставленной фигуры (Дело 3/4);
    trail=[(sq,glyph,alpha)] — полупрозрачный «шлейф» фигуры по пути (Дело 3)."""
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
    for item in arrows:
        a, b, k = item[0], item[1], item[2]; dbl = item[3] if len(item) > 3 else False
        if k <= 0: continue
        x1, y1 = sq_xy(a); x2, y2 = sq_xy(b); x1 += S2 / 2; y1 += S2 / 2; x2 += S2 / 2; y2 += S2 / 2
        e = C.smoother(C.clamp(k)); xe, ye = x1 + (x2 - x1) * e, y1 + (y2 - y1) * e
        d.line([x1, y1, xe, ye], fill=RED + (235,), width=14)
        ang = math.atan2(ye - y1, xe - x1); L = 34
        d.polygon([(xe + 10 * math.cos(ang), ye + 10 * math.sin(ang)), (xe - L * math.cos(ang - 0.5), ye - L * math.sin(ang - 0.5)), (xe - L * math.cos(ang + 0.5), ye - L * math.sin(ang + 0.5))], fill=RED + (235,))
        if dbl and e > 0.85:  # «двойная насечка» поперёк стрелки — взятие на проходе (Дело 4)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2; perp = ang + math.pi / 2
            for off in (-16, 16):
                ox, oy = mx + off * math.cos(ang), my + off * math.sin(ang)
                d.line([ox - 18 * math.cos(perp), oy - 18 * math.sin(perp), ox + 18 * math.cos(perp), oy + 18 * math.sin(perp)], fill=RED + (235,), width=8)
    for sq, k in circles:
        if k <= 0: continue
        x, y = sq_xy(sq); pts = []
        for i in range(int(90 * C.clamp(k)) + 1):
            a2 = -1.0 + i / 90 * 2 * math.pi * 1.06; pts.append((x + S2 / 2 + S2 * 0.6 * math.cos(a2), y + S2 / 2 + S2 * 0.6 * math.sin(a2)))
        if len(pts) > 1: d.line(pts, fill=RED + (230,), width=12, joint="curve")
    for sq, kind, k in marks:  # ДЕЛО 5 (пат): крест — ход невозможен, кружок — король не под шахом
        if k <= 0: continue
        x, y = sq_xy(sq); e = C.clamp(k); cxp, cyp = x + S2 / 2, y + S2 / 2
        if kind == "x":
            r = S2 * 0.26 * e
            d.line([cxp - r, cyp - r, cxp + r, cyp + r], fill=RED + (230,), width=10); d.line([cxp + r, cyp - r, cxp - r, cyp + r], fill=RED + (230,), width=10)
        else:
            r = S2 * 0.30; pts = []
            for i in range(int(90 * e) + 1):
                a2 = -1.0 + i / 90 * 2 * math.pi * 1.06; pts.append((cxp + r * math.cos(a2), cyp + r * math.sin(a2)))
            if len(pts) > 1: d.line(pts, fill=GREEN + (230,), width=10, joint="curve")
    for sq, glyph, k in ghost:  # ДЕЛА 3/4: пунктирный контур снятой/переставленной фигуры (упрощение — сплошная обводка без заливки)
        if k <= 0: continue
        x, y = sq_xy(sq); tile = Image.new("RGBA", (S2, S2), (0, 0, 0, 0)); dd = ImageDraw.Draw(tile)
        dd.text((S2 / 2, S2 / 2 + S2 * 0.04), PIECE.get(glyph, glyph), font=fp, fill=(0, 0, 0, 0), anchor="mm", stroke_width=4, stroke_fill=RED + (int(210 * C.clamp(k)),))
        im.alpha_composite(tile, (x, y))
    for sq, glyph, a in trail:  # ДЕЛО 3: «шлейф» коня по пути c5→f8 — полупрозрачные отпечатки
        x, y = sq_xy(sq); tile = Image.new("RGBA", (S2, S2), (0, 0, 0, 0)); dd = ImageDraw.Draw(tile)
        dd.text((S2 / 2, S2 / 2 + S2 * 0.04), PIECE.get(glyph, glyph), font=fp, fill=INK + (int(255 * C.clamp(a)),), anchor="mm")
        im.alpha_composite(tile, (x, y))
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
    lay = C.layer(); lay.alpha_composite(im, (int(x * SS), int(y * SS))); return C.done(lay)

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

# ───────────────────────── ДЕЛА 3–8: позиции досок (задание kod п.1)
def fen_to_pieces(fen):
    """доска из FEN (первое поле) → словарь {квадрат: 'PNBRQK'/'pnbrqk'} — формат, как у POS_D2."""
    pieces = {}
    for r, row in enumerate(fen.split()[0].split("/")):
        f = 0
        for ch in row:
            if ch.isdigit(): f += int(ch)
            else: pieces["abcdefgh"[f] + str(8 - r)] = ch; f += 1
    return pieces

def _sans(movetext):
    """строка PGN-ходов («1.e4 c5 2.Nf3 ...») → список SAN без номеров ходов/результата."""
    out = []
    for tok in movetext.split():
        if tok and tok[0].isdigit() and "." in tok:
            tok = tok.split(".")[-1]
            if not tok: continue
        if tok in ("1-0", "0-1", "1/2-1/2", "*"): continue
        out.append(tok)
    return out

def pos_from_pgn(movetext, plies, extra=()):
    """воспроизвести ходы PGN до plies полуходов (python-chess), затем доиграть extra — ходы SAN «руками»
    (напр. гипотетический 36…Nc5 в Деле 3, которого не было в партии) → словарь фигур."""
    board = chess.Board()
    for tok in _sans(movetext)[:plies]: board.push_san(tok)
    for tok in extra: board.push_san(tok)
    return fen_to_pieces(board.fen())

# ДЕЛО 3. Полгар — Каспаров, Линарес 1994 (PGN верифицирован в ПОЗИЦИИ-ДЕЛА-3-8.md, раздел «ДОБОР»).
# ПРАВКИ Fable 29.12: FEN в исходном поиске были битые (7 рядов вместо 8) — считаем кодом из PGN.
PGN3 = ("1.e4 c5 2.Nf3 d6 3.d4 cxd4 4.Nxd4 Nf6 5.Nc3 a6 6.f4 e6 7.Be2 Be7 8.O-O Qc7 "
        "9.Qe1 Nbd7 10.a4 b6 11.Bf3 Bb7 12.Kh1 Rd8 13.Be3 O-O 14.Qg3 Nc5 15.f5 e5 "
        "16.Bh6 Ne8 17.Nb3 Nd7 18.Rad1 Kh8 19.Be3 Nef6 20.Qf2 Rfe8 21.Rfe1 Bf8 22.Bg5 h6 "
        "23.Bh4 Rc8 24.Qf1 Be7 25.Nd2 Qc5 26.Nb3 Qb4 27.Be2 Bxe4 28.Nxe4 Nxe4 29.Bxe7 Rxe7 "
        "30.Bf3 Nef6 31.Qxa6 Ree8 32.Qe2 Kg8 33.Bb7 Rc4 34.Qd2 Qxa4 35.Qxd6 Rxc2 "
        "36.Nd2 Nf8 37.Ne4 N8d7 38.Nxf6+ Nxf6 39.Qxb6 Ng4 40.Rf1 e4 41.Bd5 e3 42.Bb3 Qe4 "
        "43.Bxc2 Qxc2 44.Rd8 Rxd8 45.Qxd8+ Kh7 46.Qe7 Qc4")
POS_D3_BEFORE36 = pos_from_pgn(PGN3, 71)                    # после 36.Nd2, ход чёрных (конь ещё на d7)
POS_D3_NC5 = pos_from_pgn(PGN3, 71, extra=["Nc5"])          # гипотетически отпущен на c5 (видео-улика)
POS_D3_NF8 = pos_from_pgn(PGN3, 72)                         # фактически сыгран 36…Nf8
POS_D3_FINAL = pos_from_pgn(PGN3, 92)                       # финал партии, после 46…Qc4

# ДЕЛО 4. Гундерсен — Фаул, Мельбурн 1928 (мат взятием на проходе). КОРРЕКЦИЯ координатора 29.12: ход 15 —
# 15.hxg6# (белая пешка h5 бьёт g5 на проходе, становится на g6), а не «15.exf6» из текста раскадровки.
PGN4 = "1.e4 e6 2.d4 d5 3.e5 c5 4.c3 cxd4 5.cxd4 Bb4+ 6.Nc3 Nc6 7.Nf3 Nge7 8.Bd3 O-O 9.Bxh7+ Kxh7 10.Ng5+ Kg6 11.h4 Nxd4 12.Qg4 f5 13.h5+ Kh6 14.Nxe6+ g5 15.hxg6#"
POS_D4_PREMATE = pos_from_pgn(PGN4, 28)   # после 14…g5 — пешка чёрных только что прыгнула на два поля
POS_D4_MATE = pos_from_pgn(PGN4, 29)      # после 15.hxg6# — мат

# ДЕЛО 5. Корчной — Карпов, Багио 1978 (пат). ПРАВКИ Fable 29.12 — готовые FEN (найденные в поиске были неверны).
POS_D5_PRE124 = fen_to_pieces("8/5K1k/8/8/p7/P1B5/8/8 w - -")   # перед 124.Bg7 (Кf7, Сc3, крh7, пп a3/a4)
POS_D5_PAT = fen_to_pieces("8/5KBk/8/8/p7/P7/8/8 b - -")        # после 124.Bg7 — ПАТ

# ДЕЛО 6. Спасский — Фишер, Рейкьявик 1972 (сдача по телефону). ПРАВКИ Fable: партия по памяти, сверена по
# балансу материала; FEN после 40…h5 (отложена, записан 41.Bd7).
POS_D6_SEALED = fen_to_pieces("8/8/4B3/5P1p/P4k2/1P6/r4PK1/8 w - -")

# ДЕЛО 7. Со — Акопян, Сент-Луис 2015 (записка себе). ПРАВКИ Fable: FEN после 6.dxc5.
POS_D7_FORFEIT = fen_to_pieces("r1bqkbnr/pp3ppp/2n5/2Pp4/8/2N2N2/PP2PPPP/R1BQKB1R b KQkq - 0 6")

# ДЕЛО 8. Карлсен — Инаркиев, Эр-Рияд 2017 (блиц). PGN полностью не найден (ПРАВКИ Fable) — СХЕМА эпизода,
# только известные фигуры; на доске рисуется мелкая подпись «СХЕМА ЭПИЗОДА» (единственное место без полной доски).
POS_D8_SCHEMA_SHAH = {"c2": "K", "b7": "R", "b6": "k"}                 # 27.Л:b7+ — шах чёрному королю
POS_D8_SCHEMA_ILLEGAL = {"c2": "K", "b7": "R", "b6": "k", "e3": "n"}   # 27…Кe3+ (незаконно: Крc2 всё ещё под шахом)
POS_D8_SCHEMA_KD3 = {"d3": "K", "b7": "R", "b6": "k", "e3": "n"}       # 28.Крd3 — выход из шаха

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

def S_board(tl, dur, ta, pieces, arrows=(), circles=(), hl=(), flip=None, note=None, note_xy=(150, 220), cx=W * 0.6, zoom=0.0, size=620, stamp2=None,
            marks=(), ghost=(), trail=(), dark=0.0, schema=False):
    """stamp2 — второй штамп на свободном месте (Дело 2): dict(text, cx, cy, px, color, rot, t0, ring, sub, rise).
    ДЕЛА 3–8 (задание kod п.1): marks/ghost/trail — см. board_ink; dark=0.35 — ночной полумрак поверх (Дело 6);
    schema=True — доска неполная (Дело 8), подпись «СХЕМА ЭПИЗОДА» серым."""
    bg = drift(paper_bg(3, PAPER), ta, 10, 3.0)
    ar = [((a[0], a[1], (tl - a[2]) / 0.5, a[3]) if len(a) > 3 else (a[0], a[1], (tl - a[2]) / 0.5)) for a in arrows]
    ci = [(sq, (tl - t0) / 0.5) for sq, t0 in circles]
    mk = [(sq, kind, (tl - t0) / 0.5) for sq, kind, t0 in marks]
    gh = [(sq, g, (tl - t0) / 0.5) for sq, g, t0 in ghost]
    fl = (flip[0], (tl - flip[1]) / 0.6) if flip else None
    sz = int(size * (1 + zoom * tl / max(dur, 0.1)))
    lay = [board_ink(pieces, tl, sz, cx, H * 0.53, fl, ar, ci, hl, tilt=-1.5, marks=mk, ghost=gh, trail=trail)]
    if note: lay.append(ink_note(note, note_xy[0], note_xy[1], (tl - 0.3) / 0.9, 50, maxw=int(cx - size * (1 + zoom) / 2 - note_xy[0] - 40)))
    if stamp2:
        t0 = stamp2.get("t0", 0.5); rise = stamp2.get("rise", 0.4)
        lay.append(stamp(stamp2["text"], (tl - t0) / rise, stamp2.get("cx", cx), stamp2.get("cy", H * 0.3),
                         stamp2.get("px", 90), stamp2.get("color", RED), stamp2.get("rot", -6), stamp2.get("ring", False), stamp2.get("sub")))
    if dark: lay.append(dark_veil(dark))
    if schema and tl > 0.4: lay.append(ink_note("СХЕМА ЭПИЗОДА", int(cx - size * 0.3), int(H * 0.53 + size * 0.56), (tl - 0.4) / 0.5, 28, GREY, 0, maxw=300))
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

def S_type(tl, dur, ta, lines, px=66, y=300, color=INK, kind="head", bg_dark=False, stamp_text=None, stamp_at=0.0, prop=("♜", "♛"), prop_y=None, strike=False):
    """текст машинкой слева; справа — предметы дела (фигуры), появляются волнами, чтобы правая половина не пустовала.
    ДЕЛО 7 (задание kod п.1): strike=True — серое зачёркивание строки целиком вскоре после того, как она допечаталась
    (упрощение «по словам» из раскадровки — зачёркивание по строке, ближайший существующий приём typed_ink)."""
    bg = drift(paper_bg(5, PAPER), ta, 10, 6.0); lay = []
    if bg_dark: lay.append(dark_veil(0.2))
    per = max(0.4, dur * 0.55 / max(1, len(lines)))
    for i, ln in enumerate(lines):
        lay.append(typed_ink(ln, (tl - i * per) / per, px, 120, y + i * int(px * 1.45), color, kind, t=ta))
        if strike:
            sk = C.clamp((tl - (i * per + per + 0.25)) / 0.35)
            if sk > 0:
                f = C.font(kind, px * SS); d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = d0.textlength(ln, font=f)
                s = C.layer(); dd = ImageDraw.Draw(s); yy = (y + i * int(px * 1.45) + px * 0.42) * SS
                dd.line([120 * SS, yy, 120 * SS + tw * sk, yy], fill=GREY + (235,), width=max(2, int(px * 0.09 * SS)))
                lay.append(C.done(s))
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

def S_gavel(tl, dur, ta, label="ДЕЛО № 1", stamp_text="СУД ИДЁТ"):
    """удар молотка/штамп по папке. ФИНАЛ (задание kod п.2): S_gavel(label=«ШАХМАТНЫЙ СУД», stamp_text=«ЗАСЕДАНИЕ
    ЗАКРЫТО») — без kwargs рисуется ТОЧНО как раньше (Дело 1, открытие)."""
    bg = drift(desk_bg(), ta, 4, 10.0); lay = [folder(1.0, label, None, rot=-1.5)]
    lay.append(stamp(stamp_text, (tl - 0.15) / 0.35, W * 0.5, H * 0.5, 200, RED, -7))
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

def S_scoresheet(tl, dur, ta, header="ПРОТОКОЛ · ПЛЕЙ-ОФФ · БЛИЦ", rows=None, stamp_text="ОТКЛОНЕНО", stamp_color=RED, stamp_at=3.0, strike_row=None):
    """протокол партии; rows=[(строка, счёт/текст)]. ДЕЛА 3–8 (задание kod п.1) — параметризовано содержимое;
    без kwargs рисуется ТОЧНО как раньше (Дело 1). strike_row — индекс строки, где счёт зачёркивается красным
    (Дело 8, репл. 90 — старый счёт поверх нового)."""
    if rows is None:
        rows = [("НОРИЦЫН — САМБУЕВ", "0 : 1"), ("ТИТУЛ ЧЕМПИОНА КАНАДЫ", "САМБУЕВ"), ("АПЕЛЛЯЦИЯ", "ОТКЛОНЕНА")]
    bg = drift(paper_bg(8, PAPER), ta, 6, 14.0)
    lay = [typed_ink(header, min(1, tl / 0.6), 36, 120, 130, GREY, "head_r", t=ta)]
    for i, (a, b) in enumerate(rows):
        k = (tl - 0.4 - i * 0.9) / 0.8; lay.append(typed_ink(a, k, 54, 120, 230 + i * 120, INK, "head", t=ta)); lay.append(typed_ink(b, k - 0.3, 54, 1180, 230 + i * 120, RED, "head", t=ta))
        if strike_row == i and tl > 0.4 + i * 0.9 + 1.0:
            sk = C.clamp((tl - (0.4 + i * 0.9 + 1.0)) / 0.35)
            s = C.layer(); d = ImageDraw.Draw(s); yy = (230 + i * 120 + 27) * SS
            d.line([1178 * SS, yy, (1178 + 220 * sk) * SS, yy], fill=RED + (235,), width=8 * SS); lay.append(C.done(s))
    if stamp_text and tl > stamp_at: lay.append(stamp(stamp_text, (tl - stamp_at) / 0.4, W * 0.72, H * 0.72, 120, stamp_color, -14))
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

def _stack_folders(n, cx=W * 0.14, cy=H * 0.92, scale=0.26):
    """силуэт стопки из n уже закрытых папок слева внизу (декоративный фон для S_case_switch, Дела 3–8/финал)."""
    if n <= 0: return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i in range(n):
        im = _folder_img("ДЕЛО № %d" % (i + 1), None, rot=-9 + (i % 3) * 3)
        im2 = im.resize((max(2, int(im.width * scale)), max(2, int(im.height * scale))), Image.LANCZOS)
        x = cx + (i % 4) * 5; y = cy - i * 6
        lay.alpha_composite(im2, (int(x - im2.width / 2), int(y - im2.height / 2)))
    return lay

PIECE_ICON = {3: ("♞", "rise"), 4: ("♟", "step"), 5: ("♚", "tremble"), 6: ("✉", "seal"), 7: (None, "slip"), 8: ("♔", "fall")}

def _case_piece(n, k, cx, cy, px=230):
    """фигурка-символ дела на ярлыке папки — простая трансформация (сдвиг/дрожь/поворот), задание kod п.1.
    3 — конь ♞ «поднимается»; 4 — пешка ♟ «шаг вправо»; 5 — король ♚ «дрожь-стоп»; 6 — конверт ✉ + сургуч;
    7 — листок с тремя штрихами «подсовывается»; 8 — король ♔ «падает набок» (поворот 90°)."""
    if k <= 0: return None
    e = C.clamp(k); glyph, kind = PIECE_ICON.get(n, (None, None))
    if kind == "slip":  # Дело 7: маленький листок с тремя штрихами
        w2, h2 = 260, 170; oy = int(70 * (1 - C.smoother(e)))
        im2 = Image.new("RGBA", (w2, h2), (248, 246, 240, 255)); d2 = ImageDraw.Draw(im2)
        d2.rectangle([0, 0, w2 - 1, h2 - 1], outline=INK + (255,), width=3)
        for i in range(3): d2.line([w2 * 0.15, h2 * (0.28 + i * 0.22), w2 * 0.72, h2 * (0.28 + i * 0.22)], fill=INK + (220,), width=3)
        return C.alpha(_place(im2, cx, cy + oy), min(1.0, k * 3))
    ox = oy = 0.0; rot = 0.0
    if kind == "rise": oy = -40 * (C.out_back(min(1, e * 2)) if e < 0.5 else (1 - (e - 0.5) * 2))
    elif kind == "step": ox = 90 * C.smoother(min(1, e))
    elif kind == "tremble": oy = 6 * math.sin(e * 46) * max(0.0, 1 - e)
    elif kind == "fall": rot = 90 * C.smoother(min(1, e))
    im = Image.new("RGBA", (int(px * 1.6), int(px * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(GLYPH, px); d.text((im.width / 2 + ox, im.height / 2 + oy), glyph, font=f, fill=INK + (235,), anchor="mm")
    if kind == "seal" and e > 0.55:
        r = int(px * 0.20); d.ellipse([im.width / 2 - r, im.height / 2 - r + 6, im.width / 2 + r, im.height / 2 + r + 6], fill=RED2 + (min(255, int(255 * (e - 0.55) / 0.45)),))
    if rot: im = im.rotate(rot, resample=Image.BICUBIC)
    return C.alpha(_place(im, cx, cy), min(1.0, k * 3))

def S_case_switch(tl, dur, ta, n=2, title="РОКИРОВКА ПОД ОГНЁМ"):
    """ПЕРЕХОД между делами (обобщение задания kod п.1): закрытая папка «ДЕЛО №(n−1)» падает в стопку из (n−2)
    уже закрытых дел; новая папка «ДЕЛО №n» влетает, на ней печатается title, затем (для n≥3) фигурка-символ
    дела (_case_piece) заменяет типографскую подпись — так одна реплика несёт и переход, и «объявление дела»
    (раскадровка даёт case_cover только как описание этого же момента, отдельного плана на него нет).
    n=2 (без kwargs) — ТОЧНО как раньше (Дело 1→2, байт-в-байт)."""
    bg = drift(desk_bg(), ta, 4, 17.0 + n); lay = []
    if n > 2: lay.append(_stack_folders(n - 2))
    k1 = C.out_expo(C.clamp((tl - 0.1) / 0.75))
    cx1 = C.lerp(W * 0.52, W * 0.14, k1); cy1 = C.lerp(H * 0.50, H * 0.90, k1); sc1 = C.lerp(1.0, 0.30, k1); rot1 = C.lerp(-1.5, -7.0, k1)
    im1 = _folder_img("ДЕЛО № %d" % (n - 1), None, rot=rot1)
    if sc1 < 0.999: im1 = im1.resize((max(2, int(im1.width * sc1)), max(2, int(im1.height * sc1))), Image.LANCZOS)
    f1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f1.alpha_composite(im1, (int(cx1 - im1.width / 2), int(cy1 - im1.height / 2))); lay.append(f1)
    lay.append(stamp("ДЕЛО № %d ЗАКРЫТО" % (n - 1), 1.0, cx1, cy1 - 40 * sc1, max(34, int(74 * sc1)), INK, -8, True))
    if tl > 0.55:
        e2 = C.out_expo(C.clamp((tl - 0.55) / 0.85))
        cx2 = C.lerp(W * 1.22, W * 0.5, e2); cy2 = C.lerp(-H * 0.35, H * 0.48, e2); rot2 = C.lerp(11.0, -1.0, e2)
        im2 = _folder_img("ДЕЛО № %d" % n, None, rot=rot2)
        f2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f2.alpha_composite(im2, (int(cx2 - im2.width / 2), int(cy2 - im2.height / 2))); lay.append(f2)
        if tl > 1.35: lay.append(typed_center(title, (tl - 1.35) / 0.9, W * 0.5, H * 0.70, 70, INK))
        if n > 2 and tl > 1.9: lay.append(_case_piece(n, (tl - 1.9) / 0.5, W * 0.5, H * 0.33))
    lay.append(tab_hud_switch(C.clamp((tl - 1.6) / 0.5), before="ДЕЛО %d / 8" % (n - 1), after="ДЕЛО %d / 8" % n))
    lay.append(elo_hud((n - 1) * 100))
    return C.over(bg, *lay)

def S_case_switch_final(tl, dur, ta):
    """ПЕРЕХОД Дело 8 → ФИНАЛ: 8-я папка падает в стопку из 7 (итого 8), новой папки дела нет — вместо неё
    влетает лист «ИТОГ ЗАСЕДАНИЯ» (задание kod п.1/раскадровка, блок 9)."""
    bg = drift(desk_bg(), ta, 4, 26.0); lay = [_stack_folders(7)]
    k1 = C.out_expo(C.clamp((tl - 0.1) / 0.75))
    cx1 = C.lerp(W * 0.52, W * 0.14, k1); cy1 = C.lerp(H * 0.50, H * 0.90, k1); sc1 = C.lerp(1.0, 0.30, k1); rot1 = C.lerp(-1.5, -7.0, k1)
    im1 = _folder_img("ДЕЛО № 8", None, rot=rot1)
    if sc1 < 0.999: im1 = im1.resize((max(2, int(im1.width * sc1)), max(2, int(im1.height * sc1))), Image.LANCZOS)
    f1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f1.alpha_composite(im1, (int(cx1 - im1.width / 2), int(cy1 - im1.height / 2))); lay.append(f1)
    lay.append(stamp("ДЕЛО № 8 ЗАКРЫТО", 1.0, cx1, cy1 - 40 * sc1, max(34, int(74 * sc1)), INK, -8, True))
    if tl > 0.55:
        e2 = C.out_expo(C.clamp((tl - 0.55) / 0.85))
        cx2 = C.lerp(W * 1.22, W * 0.5, e2); cy2 = C.lerp(-H * 0.35, H * 0.48, e2); rot2 = C.lerp(11.0, -1.0, e2)
        im2 = _folder_img("ИТОГ ЗАСЕДАНИЯ", None, rot=rot2)
        f2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); f2.alpha_composite(im2, (int(cx2 - im2.width / 2), int(cy2 - im2.height / 2))); lay.append(f2)
    lay.append(tab_hud("ДЕЛО 8 / 8")); lay.append(elo_hud(800))
    return C.over(bg, *lay)

# ───────────────────────── НОВЫЕ ПРИЁМЫ ★ — Дела 3–8 (задание kod п.2), numpy+PIL, в стиле Дел 1–2

def S_versus(tl, dur, ta, a, la, b, lb, top="СЛОВО ПРОТИВ СЛОВА"):
    """★ ДЕЛО 3 (репл. 33): два фото лицом к лицу, между ними весы ⚖ из глифа."""
    bg = drift(paper_bg(4, PAPER2), ta, 8, 30.0)
    lay = [photo_card(a, (520, 420), -3.0, la, min(1, tl / 0.35), W * 0.26, H * 0.52), photo_card(b, (520, 420), 3.0, lb, min(1, (tl - 0.25) / 0.35), W * 0.74, H * 0.52)]
    if tl > 0.7:
        k = C.clamp((tl - 0.7) / 0.6); s = C.layer(); d = ImageDraw.Draw(s); cx, cy = W * 0.5, H * 0.30
        f = ImageFont.truetype(GLYPH, int(120 * SS * max(0.08, k)))
        d.text((cx * SS, cy * SS), "⚖", font=f, fill=INK + (255,), anchor="mm"); lay.append(C.done(s))
    if tl > 1.0: lay.append(stamp(top, (tl - 1.0) / 0.4, W * 0.5, H * 0.14, 56, RED, 0, False))
    return C.over(bg, *lay)

def S_tape(tl, dur, ta, name, timecode="00:36:14", caption="ИСПАНСКОЕ ТВ · ЛИНАРЕС 1994", crop=(0.0, 0.0)):
    """★ ДЕЛО 3 (репл. 35/36): кадр «с плёнки» — ч/б фото в телевизионной рамке 4:3, REC мигает, таймкод, помехи."""
    bg = drift(desk_bg(), ta, 4, 31.0); size = (760, 560)
    p = None
    for root in FOTO_ROOTS:
        cand = os.path.join(root, name)
        if os.path.exists(cand): p = cand; break
    if p: _photo_dup_check(p, name)
    im = Image.open(p).convert("L").convert("RGB") if p else C.placeholder(name, size)
    if crop and (crop[0] > 0 or crop[1] > 0):
        iw, ih = im.size; t = int(ih * C.clamp(crop[0])); b = int(ih * (1 - C.clamp(crop[1])))
        if b > t + 10: im = im.crop((0, t, iw, b))
    im = ImageOps.fit(im, size, Image.LANCZOS, centering=(0.5, 0.35)); im = ImageOps.autocontrast(im, cutoff=1)
    frame = Image.new("RGB", (size[0] + 70, size[1] + 70), (14, 14, 14)); frame.paste(im, (35, 35))
    arr = np.asarray(frame, np.float32); rows = np.arange(arr.shape[0])
    arr *= (1 - 0.12 * ((rows % 6 == 0)[:, None, None])).astype(np.float32)
    frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    e = C.out_back(C.clamp(tl / 0.4)); x = int(W * 0.5 - frame.width / 2); y = int(H * 0.47 - frame.height / 2 + (1 - e) * 160)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh, pad = C.shadow_box(frame.size, 22, 120)
    lay.alpha_composite(sh, (x - pad + 8, y - pad + 12))
    fr_a = frame.convert("RGBA"); fr_a.putalpha(int(255 * min(1, tl * 4))); lay.alpha_composite(fr_a, (x, y))
    out = [lay]
    if tl > 0.5:
        s = C.layer(); d = ImageDraw.Draw(s)
        if int(tl * 2) % 2 == 0: d.ellipse([(x + 30) * SS, (y + 24) * SS, (x + 54) * SS, (y + 48) * SS], fill=RED + (255,))
        d.text(((x + 64) * SS, (y + 20) * SS), "REC", font=C.font("head", 26 * SS), fill=RED + (255,))
        d.text(((x + frame.width - 160) * SS, (y + 20) * SS), timecode, font=C.font("head_r", 26 * SS), fill=(230, 230, 225, 255))
        out.append(C.done(s))
    if tl > 0.6: out.append(stamp(caption, min(1, (tl - 0.6) / 0.4), W * 0.5, H * 0.86, 42, INK, 0, False))
    return C.over(bg, *out)

def S_quote(tl, dur, ta, text, author, rot=-2.5, cx=W * 0.5, cy=H * 0.5):
    """★ ДЕЛО 3 (репл. 38; переиспользуется в Делах 5/7): карточка-цитата, машинкой, с подписью."""
    bg = drift(paper_bg(5, PAPER2), ta, 8, 32.0); w, h = 1100, 440
    card = Image.new("RGBA", (w, h), (248, 246, 240, 255)); d = ImageDraw.Draw(card)
    d.text((60, 30), "«", font=C.font("head", 140), fill=GREY + (255,))
    f = C.font("serif_i", 58); lines = C.wrap(text, "serif_i", 58, w - 160)
    total = max(1, sum(len(ln) for ln in lines)); n = int(total * min(1, tl / 0.9)); yy = 170
    for ln in lines:
        if n <= 0: break
        d.text((110, yy), ln[:n], font=f, fill=INK + (255,)); n -= len(ln); yy += 72
    if tl > 1.0:
        nn = max(0, int(len(author) * C.clamp((tl - 1.0) / 0.6))); d.text((110, h - 90), ("— " + author)[:nn + 2], font=C.font("head_r", 34), fill=GREY + (255,))
    card = card.rotate(rot, resample=Image.BICUBIC, expand=True)
    e = C.out_back(C.clamp(tl / 0.35)); x = int(cx - card.width / 2); y = int(cy - card.height / 2 + (1 - e) * 220)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh, pad = C.shadow_box(card.size, 22, 120)
    lay.alpha_composite(sh, (x - pad + 8, y - pad + 14)); lay.alpha_composite(card, (x, y))
    return C.over(bg, C.alpha(lay, min(1.0, tl * 4)))

def S_timeline(tl, dur, ta, milestones, note=None):
    """★ ДЕЛО 4 (репл. 50; переиспользуется в Деле 6, репл. 68): лента лет на бумаге, вехи вбиваются штампом,
    бегунок едет слева направо. milestones=[(label, t_появления)]."""
    bg = drift(paper_bg(6, PAPER), ta, 6, 33.0); lay = []
    x0, x1, y = 160, W - 160, H * 0.5; s = C.layer(); d = ImageDraw.Draw(s)
    d.line([x0 * SS, y * SS, x1 * SS, y * SS], fill=INK + (220,), width=6 * SS)
    n = len(milestones)
    for i, (label, t0) in enumerate(milestones):
        k = C.clamp((tl - t0) / 0.4)
        if k <= 0: continue
        mx = x0 + (x1 - x0) * i / max(1, n - 1); r = 14 * C.out_back(k)
        d.ellipse([(mx - r) * SS, (y - r) * SS, (mx + r) * SS, (y + r) * SS], fill=RED + (230,))
        lay.append(stamp(label, k, mx, y - 90 if i % 2 == 0 else y + 120, 34, INK, -3 + i * 2, False))
    runner_k = C.clamp(tl / max(0.1, dur * 0.85)); rx = x0 + (x1 - x0) * runner_k
    d.ellipse([(rx - 10) * SS, (y - 10) * SS, (rx + 10) * SS, (y + 10) * SS], outline=RED + (255,), width=4 * SS)
    lay.insert(0, C.done(s))
    if note: lay.append(ink_note(note, 160, int(H * 0.80), (tl - 0.3) / 0.6, 42))
    return C.over(bg, *lay)

def S_counter(tl, dur, ta, start=1, end=124, label="ХОДА"):
    """★ ДЕЛО 5 (репл. 53): барабан-счётчик ходов крутится до конечного значения."""
    bg = drift(desk_bg(), ta, 4, 34.0); k = C.clamp(tl / 1.5); val = int(start + (end - start) * C.out_cubic(k))
    s = C.layer(); d = ImageDraw.Draw(s)
    d.rounded_rectangle([(W * 0.5 - 220) * SS, (H * 0.5 - 110) * SS, (W * 0.5 + 220) * SS, (H * 0.5 + 110) * SS], radius=18 * SS, fill=(34, 32, 36, 255), outline=INK + (255,), width=6 * SS)
    d.text((W * 0.5 * SS, H * 0.5 * SS), "%03d" % val, font=C.font("head", 150 * SS), fill=(235, 235, 230, 255), anchor="mm")
    d.text((W * 0.5 * SS, (H * 0.5 + 150) * SS), label, font=C.font("head_r", 34 * SS), fill=INK + (255,), anchor="mm")
    return C.over(bg, C.done(s))

def S_envelope(tl, dur, ta, move_text="41. Сd7", final=False):
    """★ ДЕЛО 6 (репл. 62/68): бланк печатается → складывается в конверт → красная сургучная печать;
    final=True — конверт перечёркивается, штамп «ОТМЕНЕНО» (репл. 68, правило умерло в 90-е)."""
    bg = drift(paper_bg(7, PAPER2), ta, 6, 35.0); lay = []
    if final:
        w, h = 460, 320; env = Image.new("RGBA", (w, h), (224, 214, 186, 255)); d = ImageDraw.Draw(env)
        d.rectangle([0, 0, w - 1, h - 1], outline=INK + (255,), width=5); d.polygon([(0, 0), (w, 0), (w // 2, h * 0.55)], fill=(214, 200, 166, 255), outline=INK + (255,))
        lay.append(C.alpha(_place(env, W * 0.5, H * 0.5), min(1, tl * 4)))
        if tl > 0.4:
            k = C.clamp((tl - 0.4) / 0.4); d2 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
            s = C.layer(); dd = ImageDraw.Draw(s); x1, y1 = (W * 0.5 - 200) * SS, (H * 0.5 - 140) * SS; x2, y2 = (W * 0.5 + 200) * SS, (H * 0.5 + 140) * SS
            dd.line([x1, y1, x1 + (x2 - x1) * k, y1 + (y2 - y1) * k], fill=RED + (235,), width=10 * SS); lay.append(C.done(s))
        if tl > 0.8: lay.append(stamp("ОТМЕНЕНО", (tl - 0.8) / 0.35, W * 0.5, H * 0.72, 110, RED, -10, True))
        return C.over(bg, *lay)
    lay.append(typed_ink(move_text, min(1, tl / 0.7), 68, W * 0.5 - 220, H * 0.30, INK, "head", t=ta))
    if tl > 0.9:
        k = C.clamp((tl - 0.9) / 0.9); w, h = 480, 330
        env = Image.new("RGBA", (w, h), (224, 214, 186, 255)); d = ImageDraw.Draw(env)
        d.rectangle([0, 0, w - 1, h - 1], outline=INK + (255,), width=5)
        fold_k = C.smoother(min(1, k * 1.6)); d.polygon([(0, 0), (w, 0), (w / 2, h * 0.55 * fold_k)], fill=(214, 200, 166, 255), outline=INK + (255,))
        e = C.out_back(min(1, k * 1.3)); yy = H * 0.64 - (1 - e) * 140
        lay.append(C.alpha(_place(env, W * 0.5, yy), min(1, k * 3)))
        if tl > 1.9:
            kk = C.clamp((tl - 1.9) / 0.35); lay.append(stamp("●", kk, W * 0.5, yy + 6, 70, RED2, 0, False))
    return C.over(bg, *lay)

def S_note(tl, dur, ta, en="Double check. Triple check. Use your time.", ru="ПЕРЕПРОВЕРЬ ДВАЖДЫ. ТРИЖДЫ. ИСПОЛЬЗУЙ ВРЕМЯ"):
    """★ ДЕЛО 7 (репл. 73): листок выезжает из-под бланка, рукописная английская строка, ниже перевод машинкой."""
    bg = drift(desk_bg(), ta, 4, 36.0)
    w, h = 820, 280; paper = Image.new("RGBA", (w, h), (252, 250, 244, 255)); d = ImageDraw.Draw(paper)
    f = ImageFont.truetype(os.path.join(HERE, "engine", "fonts", "PTSerif-Italic.ttf"), 42)
    k = C.clamp((tl - 0.3) / 1.0); n = max(0, int(len(en) * k)); d.text((40, 40), en[:n], font=f, fill=INK + (255,))
    if tl > 1.4:
        f2 = C.font("head_r", 30); nn = max(0, int(len(ru) * C.clamp((tl - 1.4) / 1.0))); d.text((40, 150), ru[:nn], font=f2, fill=GREY + (255,))
    yy = H * 0.5 - 40 * (1 - C.out_expo(min(1, tl / 0.5)))
    lay = [_place(paper, W * 0.5, yy)]
    if tl > 0.0: lay[-1] = C.alpha(lay[-1], min(1, tl * 4))
    return C.over(bg, *lay)

def S_warnings(tl, dur, ta):
    """★ ДЕЛО 7 (репл. 78): на бумагу один за другим падают три штампа «ПРЕДУПРЕЖДЕНИЕ 1/2» и красное «ПОРАЖЕНИЕ»."""
    bg = drift(paper_bg(8, PAPER), ta, 6, 37.0); lay = []
    items = [("ПРЕДУПРЕЖДЕНИЕ 1", (190, 150, 40), 0.0), ("ПРЕДУПРЕЖДЕНИЕ 2", (190, 150, 40), 0.6), ("ПОРАЖЕНИЕ", RED, 1.2)]
    for i, (txt, col, t0) in enumerate(items):
        k = (tl - t0) / 0.35
        if k <= 0: continue
        lay.append(stamp(txt, k, W * 0.5, H * 0.32 + i * 140, 64, col, -6 + i * 4, True))
    return C.over(bg, *lay)

def S_ladder(tl, dur, ta, steps, note=None):
    """★ ДЕЛО 8 (репл. 86/88/91): лестница инстанций — ступени-папки, на которые падают штампы решений.
    steps=[(label, stamp_text_или_None, t_появления, color)]."""
    bg = drift(desk_bg(), ta, 4, 38.0); lay = []
    for i, (label, st, t0, col) in enumerate(steps):
        k = C.clamp((tl - t0) / 0.4)
        if k <= 0: continue
        x = W * 0.22 + i * (W * 0.28); y = H * 0.68 - i * 90
        s = C.layer(); d = ImageDraw.Draw(s)
        d.rounded_rectangle([(x - 170) * SS, (y - 50) * SS, (x + 170) * SS, (y + 50) * SS], radius=10 * SS, fill=MANILA + (235,), outline=(150, 120, 70, 255), width=3 * SS)
        d.text((x * SS, y * SS), label, font=C.font("head", 30 * SS), fill=INK + (255,), anchor="mm")
        lay.append(C.done(s))
        if st and k > 0.5: lay.append(stamp(st, (k - 0.5) * 2, x, y - 70, 46, col, -6 + i * 3, False))
    if note: lay.append(ink_note(note, 140, int(H * 0.16), C.clamp((tl - 0.8) / 0.6), 42))
    return C.over(bg, *lay)

def S_type_phone(*a, **kw):
    """ДЕЛО 6 (репл. 65): та же S_type (☎ глифом), но со своим звуком «звонок телефона 0,4 с» в SFX —
    отдельная функция-обёртка нужна, потому что SFX привязан к функции, а не к номеру реплики."""
    return S_type(*a, **kw)

def S_elo_ladder(tl, dur, ta):
    """★ ФИНАЛ (репл. 94): вертикальная шкала-бланк — три строки оценки Эло сверху вниз, скрепка-бегунок."""
    bg = drift(paper_bg(9, PAPER2), ta, 6, 39.0)
    rows = [("0800 · КАК К СЕБЕ ДОМОЙ", GREEN, True), ("0500 · КРЕПКИЙ КЛУБНЫЙ ИГРОК", INK, False), ("0200 И МЕНЬШЕ · ИГРАЕТЕ ЧЕСТНО, НЕ ЗНАЯ ВО ЧТО", RED, False)]
    lay = []
    for i, (txt, col, stampit) in enumerate(rows):
        t0 = 0.3 + i * 1.3; k = (tl - t0) / 0.9
        if k <= 0: break
        lay.append(typed_ink(txt, k, 42, 160, 220 + i * 170, col, "head", t=ta))
        if stampit and k > 0.8: lay.append(stamp("✓", min(1, (k - 0.8) * 3), 120, 220 + i * 170 + 6, 44, GREEN, 0, False))
    if tl > 4.2:
        kk = C.clamp((tl - 4.2) / 1.0); yy = 220 + kk * 340
        s = C.layer(); d = ImageDraw.Draw(s)
        d.ellipse([90 * SS, (yy - 16) * SS, 130 * SS, (yy + 16) * SS], fill=(210, 210, 210, 255), outline=INK + (255,), width=3 * SS)
        lay.append(C.done(s))
    return C.over(bg, *lay)

# ───────────────────────── вопросы присяжным: один текст на реплику-вопрос И на план-паузу перед вердиктом,
# ключ словаря — номер реплики ВЕРДИКТА (той, перед которой стоит пауза [ПАУЗА N] в сценарии)
QUESTIONS = {15: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?"),
             24: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ЛАДЬЯ АТАКОВАНА. РОКИРОВКА ЗАКОННА?"),
             35: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ОТПУСТИЛ — И ПЕРЕСТАВИЛ. ЗАКОННО?"),
             48: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="МАТ ПЕШКОЙ, КОТОРОЙ НЕ БЫЛО НА ПОЛЕ. ЗАСЧИТАН?"),
             57: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="УМЫШЛЕННЫЙ ПАТ В НИЧЕЙНОЙ ПОЗИЦИИ. ЗАКОННО?"),
             67: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="СДАТЬСЯ ПО ТЕЛЕФОНУ, НЕ ПРИДЯ В ЗАЛ. ЗАКОННО?"),
             76: dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ЗАПИСКА САМОМУ СЕБЕ ВО ВРЕМЯ ПАРТИИ. ЗАКОННО?"),
             88: dict(title="ВОПРОС ПРИСЯЖНЫМ · САМОЕ СЛОЖНОЕ", q="РЕШЕНИЕ АРБИТРА: ПОБЕДА ИНАРКИЕВУ. ЗАКОННО?")}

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
    # ───────────────────────── ДЕЛО 3 «Тронул — ходи» (реплики 28–39, раскадровка Fable 29.12.2026)
    P[28] = [(1.0, S_case_switch, dict(n=3, title="ТРОНУЛ — ХОДИ"))]
    P[29] = [(0.30, S_cover, dict(text1="ЛИНАРЕС · 1994", text2="5-Й ТУР", case_label="ДЕЛО № 3")),
              (0.45, S_two_photos, dict(a="kasparov1994/kasparov1994_10.jpg", la="Гарри Каспаров · чемпион мира", b="polgar1994/polgar1994_02.jpg", lb="Юдит Полгар · 17 лет", tag="ЛИНАРЕС, 5-Й ТУР")),
              (0.25, S_photo, dict(name="linares1994/linares1994_01.jpg", label="Линарес, 1994", note="САМЫЙ СИЛЬНЫЙ ТУРНИР ГОДА", big=True, cx=W * 0.5))]
    P[30] = [(0.25, S_type, dict(lines=["36-Й ХОД"], px=220, y=360, prop=("♞",))),
              (0.45, S_board, dict(pieces=POS_D3_BEFORE36, arrows=[("d7", "c5", 0.5)], hl=["c5"], note="КОНЬ — НА c5. ПАЛЬЦЫ РАЗЖАТЫ")),
              (0.30, S_board, dict(pieces=POS_D3_NC5, arrows=[("b7", "c6", 0.6)], circles=[("c5", 0.7)], note="ОШИБКА. КОНЬ ТЕРЯЕТСЯ",
                                    stamp2=dict(text="!", cx=W * 0.18, cy=H * 0.72, px=130, color=RED, rot=-6, t0=0.4, rise=0.3, ring=False)))]
    P[31] = [(0.40, S_board, dict(pieces=POS_D3_NF8, ghost=[("c5", "n", 0.5)], arrows=[("c5", "f8", 0.5)], note="ПЕРЕСТАВЛЕН НА f8")),
              (0.30, S_photo, dict(name="polgar1994/polgar1994_07.jpg", label="Юдит Полгар", note="СМОТРИТ НА АРБИТРА", cx=W * 0.36)),
              (0.30, S_type, dict(lines=["АРБИТР НИЧЕГО НЕ ВИДЕЛ"], px=72, y=int(H * 0.68), prop=("♔",)))]
    P[32] = [(0.55, S_rule, dict(header="ПРАВИЛА ФИДЕ · СТАТЬЯ 4.3/4.6",
                                   lines=["Если игрок намеренно коснулся фигуры —", "он обязан ею ходить.", "Отпустил фигуру на поле — ход сделан.", "Вернуть нельзя."],
                                   hl_word="Отпустил")),
              (0.45, S_board, dict(pieces=POS_D3_NC5, note="ВЕРНУТЬ НЕЛЬЗЯ",
                                    stamp2=dict(text="ХОД СДЕЛАН", cx=W * 0.30, cy=H * 0.30, px=50, color=INK, rot=-3, t0=0.3, rise=0.3, ring=False)))]
    P[33] = [(1.0, S_versus, dict(a="kasparov1994/kasparov1994_04.jpg", la="ЧЕМПИОН МИРА", b="polgar1994/polgar1994_05.jpg", lb="17 ЛЕТ"))]
    P[34] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[35]))]
    P[35] = [(0.55, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ОТПУСТИЛ — И ПЕРЕСТАВИЛ. ЗАКОННО?", stamp_text="НЕЗАКОННО", color=RED, mark="НЕЗАКОННО",
                                      mark_shape="cross", sub="ПРАВИЛО 4.6 ФИДЕ · ДОКАЗАНО ПЛЁНКОЙ", elo_before=200, elo_after=300)),
              (0.45, S_tape, dict(name="kasparov_polgar/kasparov_polgar_01.jpg", timecode="00:36:14", caption="ИСПАНСКОЕ ТВ · ЛИНАРЕС 1994"))]
    P[36] = [(0.35, S_photo, dict(name="tv1994/tv1994_05.jpg", label="Телекамера", note="КАМЕРА СНИМАЛА ВСЁ", cx=W * 0.36)),
              (0.35, S_tape, dict(name="kasparov1994/kasparov1994_01.jpg", timecode="00:36:15", caption="ПАЛЬЦЫ ОТОРВАЛИСЬ")),
              (0.30, S_board, dict(pieces=POS_D3_NF8, note="ХОД СДЕЛАН",
                                    stamp2=dict(text="ХОД СДЕЛАН", cx=W * 0.25, cy=H * 0.28, px=42, color=GREEN, rot=-2, t0=0.2, rise=0.3, ring=False)))]
    P[37] = [(0.35, S_type, dict(lines=["КАРЛОС ФАЛЬКОН", "ДИРЕКТОР ТУРНИРА"], px=58, y=320, prop=("♔",))),
              (0.35, S_scoresheet, dict(header="ПРОТОКОЛ · ЛИНАРЕС 1994", rows=[("КАСПАРОВ — ПОЛГАР", "1 : 0")], stamp_text="БЕЗ ИЗМЕНЕНИЙ", stamp_color=GREY)),
              (0.30, S_type, dict(lines=["ЗАДНИМ ЧИСЛОМ —", "НЕ РАБОТАЕТ"], px=84, y=330, color=RED, prop=("♜",), prop_y=H * 0.74))]
    P[38] = [(0.30, S_board, dict(pieces=POS_D3_FINAL, note="КАСПАРОВ ВЫИГРАЛ",
                                    stamp2=dict(text="1 : 0", cx=300, cy=430, px=56, color=INK, rot=-4, t0=0.3, rise=0.3, ring=False))),
              (0.35, S_quote, dict(text="Как ты мог?", author="ЮДИТ ПОЛГАР", rot=-3)),
              (0.35, S_quote, dict(text="Тебе стоит поучиться манерам", author="ГАРРИ КАСПАРОВ", rot=3))]
    P[39] = [(0.55, S_clock, dict(seq=("0:12", "0:11", "0:10"), note="СТОП. ПРЕТЕНЗИЯ — СЕЙЧАС")),
              (0.45, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 3", rows=[("ОСТАНОВИТЬ ЧАСЫ", True), ("ЗАЯВИТЬ СРАЗУ", True), ("ЖДАТЬ ЗАПИСЬ", False)], stamp_text="ДЕЛО № 3 ЗАКРЫТО"))]
    # ───────────────────────── ДЕЛО 4 «Взятие на проходе» (реплики 40–50); КОРРЕКЦИЯ координатора 29.12: ход 15 — 15.hxg6# (не exf6)
    P[40] = [(1.0, S_case_switch, dict(n=4, title="ВЗЯТИЕ НА ПРОХОДЕ"))]
    P[41] = [(0.35, S_type, dict(lines=["САМОЕ СТРАННОЕ", "ПРАВИЛО ШАХМАТ"], px=72, y=320, prop=("♟",))),
              (0.65, S_board, dict(pieces={"e5": "P", "d5": "p"}, ghost=[("d6", "p", 0.7)], arrows=[("d7", "d5", 0.2, True), ("e5", "d6", 0.6)], note="ЗДЕСЬ НИКОГО"))]
    P[42] = [(0.50, S_board, dict(pieces={"e5": "P", "d5": "p"}, arrows=[("d7", "d5", 0.9, True)], zoom=0.08, note="ПРОСКОЧИЛА МИМО")),
              (0.50, S_board, dict(pieces={"e5": "P", "d5": "p"}, ghost=[("d6", "p", 0.6)], arrows=[("e5", "d6", 0.9)], note="КАК БУДТО ШАГНУЛА НА ОДНО"))]
    P[43] = [(0.50, S_clock, dict(seq=("0:05", "0:04", "0:03"), note="ТОЛЬКО СЛЕДУЮЩИМ ХОДОМ")),
              (0.50, S_type, dict(lines=["ПЕРЕДУМАЛИ —", "ПРАВО СГОРЕЛО"], px=84, y=330, color=RED, prop=("♟",), prop_y=H * 0.74, stamp_text="СГОРЕЛО", stamp_at=0.6))]
    P[44] = [(0.35, S_cover, dict(text1="МЕЛЬБУРН · 1928", text2="РОЖДЕСТВЕНСКИЙ ТУРНИР", case_label="ДЕЛО № 4")),
              (0.35, S_photo, dict(name="melbourne1920s/melbourne1920s_01.jpg", label="Мельбурн, 1928", big=True, cx=W * 0.5)),
              (0.30, S_type, dict(lines=["ГУНДЕРСЕН — ФАУЛ"], px=96, y=360, prop=("♙", "♟")))]
    P[45] = [(0.30, S_board, dict(pieces=POS_D4_PREMATE, hl=["h6"], note="КОРОЛЬ ЗА ПЕШКАМИ")),
              (0.40, S_board, dict(pieces=POS_D4_PREMATE, arrows=[("h5", "g6", 0.7, True)], marks=[("g5", "x", 0.8)], note="ВЗЯТИЕ НА ПРОХОДЕ")),
              (0.30, S_board, dict(pieces=POS_D4_MATE, circles=[("h6", 0.5)],
                                    stamp2=dict(text="МАТ", cx=W * 0.72, cy=H * 0.30, px=120, color=RED, rot=-8, t0=0.2, rise=0.3, ring=True)))]
    P[46] = [(0.55, S_type, dict(lines=["САМЫЙ ИЗВЕСТНЫЙ МАТ", "ВЗЯТИЕМ НА ПРОХОДЕ"], px=84, y=300, prop=("♟", "♚"), prop_y=H * 0.74)),
              (0.45, S_photo, dict(name="old_chess/old_chess_01.jpg", label="Старинные шахматы", note="ПАРТИЯ ВОШЛА В УЧЕБНИКИ"))]
    P[47] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[48]))]
    P[48] = [(0.55, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ", q="МАТ ПЕШКОЙ, КОТОРОЙ НЕ БЫЛО НА ПОЛЕ. ЗАСЧИТАН?", stamp_text="ЗАСЧИТАН", color=GREEN,
                                      mark="ЗАКОННО", mark_shape="check", sub="ПРАВИЛА ФИДЕ · СТАТЬЯ 3.7(d)", elo_before=300, elo_after=400)),
              (0.45, S_board, dict(pieces=POS_D4_MATE, stamp2=dict(text="1 : 0", cx=300, cy=430, px=56, color=GREEN, rot=-4, t0=0.3, rise=0.3, ring=False)))]
    P[49] = [(0.50, S_photo, dict(name="en_passant/en_passant_03.jpg", label="Взятие на проходе", note="ОСПАРИВАЮТ ЧАЩЕ ДРУГИХ", cx=W * 0.36)),
              (0.50, S_rule, dict(header="ПРАВИЛА ФИДЕ · СТАТЬЯ 3.7(d)",
                                    lines=["Пешка, атакующая поле, пересечённое пешкой соперника,", "сделавшей ход на два поля,", "может взять её, как если бы та", "сделала ход только на одно поле."],
                                    hl_word="как если бы"))]
    P[50] = [(0.60, S_timeline, dict(milestones=[("XV ВЕК · ПЕШКЕ РАЗРЕШИЛИ ДВОЙНОЙ ШАГ", 0.2), ("1928 · МАТ ГУНДЕРСЕНА", 1.6), ("СЕГОДНЯ", 3.0)])),
              (0.40, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 4", rows=[("БИТЬ ТОЛЬКО СЛЕДУЮЩИМ ХОДОМ", True), ("ПЕШКА СНИМАЕТСЯ С d5, А НЕ С d6", True), ("ВЗЯТЬ ЧЕРЕЗ ХОД", False)],
                                    stamp_text="ДЕЛО № 4 ЗАКРЫТО"))]
    # ───────────────────────── ДЕЛО 5 «Пат как оскорбление» (реплики 51–59)
    P[51] = [(1.0, S_case_switch, dict(n=5, title="ПАТ КАК ОСКОРБЛЕНИЕ"))]
    P[52] = [(0.30, S_cover, dict(text1="БАГИО · 1978", text2="МАТЧ НА ПЕРВЕНСТВО МИРА", case_label="ДЕЛО № 5")),
              (0.40, S_two_photos, dict(a="karpov1978/karpov1978_01.jpg", la="Анатолий Карпов · чемпион мира", b="korchnoi1978/korchnoi1978_02.webp", lb="Виктор Корчной · претендент", tag="5-Я ПАРТИЯ")),
              (0.30, S_photo, dict(name="baguio1978/baguio1978_01.jpg", label="Багио, Филиппины, 1978", note="СНОВА ОНИ", big=True, cx=W * 0.5))]
    P[53] = [(0.45, S_counter, dict(start=1, end=124, label="ХОДА")),
              (0.25, S_type, dict(lines=["ДВА ОТКЛАДЫВАНИЯ"], px=84, y=360, prop=("✉", "✉"))),
              (0.30, S_type, dict(lines=["САМАЯ ДЛИННАЯ ПАРТИЯ", "В ИСТОРИИ МАТЧЕЙ ЗА КОРОНУ"], px=72, y=330, prop=("♔",), prop_y=H * 0.74))]
    P[54] = [(0.45, S_board, dict(pieces=POS_D5_PRE124, note="НИЧЬЯ ДАВНО",
                                    stamp2=dict(text="½ : ½", cx=W * 0.72, cy=H * 0.30, px=70, color=GREY, rot=-4, t0=0.2, rise=0.3, ring=False))),
              (0.55, S_photo, dict(name="korchnoi1978/korchnoi1978_04.png", label="Виктор Корчной", note="РУКУ НЕ ПОЖАЛ", cx=W * 0.36))]
    P[55] = [(0.45, S_board, dict(pieces=POS_D5_PRE124, arrows=[("c3", "g7", 0.9)], hl=["g7"], note="124.Cg7")),
              (0.55, S_board, dict(pieces=POS_D5_PAT, marks=[("g8", "x", 0.3), ("g6", "x", 0.5), ("h8", "x", 0.6), ("h6", "x", 0.7), ("h7", "o", 0.9)],
                                    stamp2=dict(text="ПАТ", cx=W * 0.5, cy=H * 0.28, px=140, color=INK, rot=-6, t0=0.75, rise=0.3, ring=True)))]
    P[56] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[57]))]
    P[57] = [(0.55, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ", q="УМЫШЛЕННЫЙ ПАТ В НИЧЕЙНОЙ ПОЗИЦИИ. ЗАКОННО?", stamp_text="ЗАКОННО", color=GREEN,
                                      mark="ЗАКОННО", mark_shape="check", sub="ПРАВИЛА ФИДЕ · СТАТЬЯ 5.2(a)", elo_before=400, elo_after=500)),
              (0.25, S_scoresheet, dict(header="ПРОТОКОЛ · БАГИО 1978", rows=[("КОРЧНОЙ — КАРПОВ", "½ : ½")], stamp_text=None)),
              (0.20, S_type, dict(lines=["«УНИЗИТЕЛЬНО» —", "СЛОВА НЕТ В ПРАВИЛАХ"], px=58, y=330, color=RED, prop=("♚",), strike=True))]
    P[58] = [(0.50, S_rule, dict(header="ПРАВИЛА ФИДЕ · СТАТЬЯ 5.2(a)",
                                   lines=["Партия заканчивается вничью,", "если у игрока, чья очередь хода,", "нет ни одного легального хода", "и его король не под шахом."], hl_word="вничью")),
              (0.50, S_photo, dict(name="old_chess/old_chess_06.jpg", label="Старые правила", note="В СТАРЫХ ПРАВИЛАХ — ПОБЕДА"))]
    P[59] = [(0.35, S_quote, dict(text="Ради удовольствия", author="ВИКТОР КОРЧНОЙ", rot=-2)),
              (0.30, S_photo, dict(name="karpov1978/karpov1978_06.jpg", label="Анатолий Карпов", note="НАРУШЕНИЕ ПРИЛИЧИЙ", cx=W * 0.36)),
              (0.35, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 5", rows=[("НЕТ ХОДОВ + НЕТ ШАХА = ПАТ", True), ("ПАТ = НИЧЬЯ", True), ("ПРИЛИЧИЯ", False)], stamp_text="ДЕЛО № 5 ЗАКРЫТО"))]
    # ───────────────────────── ДЕЛО 6 «Ход в конверте» (реплики 60–69)
    P[60] = [(1.0, S_case_switch, dict(n=6, title="ХОД В КОНВЕРТЕ"))]
    P[61] = [(0.30, S_cover, dict(text1="РЕЙКЬЯВИК · 1972", text2="МАТЧ ВЕКА", case_label="ДЕЛО № 6")),
              (0.40, S_two_photos, dict(a="spassky1972/spassky1972_04.jpg", la="Борис Спасский · чемпион мира", b="fischer1972/fischer1972_06.jpg", lb="Бобби Фишер · претендент", tag="21-Я ПАРТИЯ")),
              (0.30, S_photo, dict(name="reykjavik1972/reykjavik1972_02.jpg", label="Рейкьявик, 1972", big=True, cx=W * 0.5))]
    P[62] = [(0.60, S_envelope, dict(move_text="41. Сd7")),
              (0.40, S_board, dict(pieces=POS_D6_SEALED, note="ОТЛОЖЕНА"))]
    P[63] = [(0.50, S_type, dict(lines=["ЛОТАР ШМИД", "ГЛАВНЫЙ АРБИТР"], px=58, y=330, prop=("♔",))),
              (0.50, S_photo, dict(name="sealed_move/sealed_move_01.jpg", label="Отложенная партия", note="УТРОМ — ВСКРЫВАЕТ"))]
    P[64] = [(0.50, S_board, dict(pieces=POS_D6_SEALED, dark=0.35, note="НОЧЬ. АНАЛИЗ")),
              (0.50, S_board, dict(pieces=POS_D6_SEALED, dark=0.35, arrows=[("a2", "a1", 0.3), ("f4", "e3", 0.5), ("h5", "h4", 0.7)],
                                    stamp2=dict(text="БЕЗНАДЁЖНО", cx=W * 0.30, cy=H * 0.28, px=42, color=GREY, rot=-3, t0=0.6, rise=0.3, ring=False)))]
    P[65] = [(0.35, S_type, dict(lines=["УТРОМ ЗАЛ ПУСТ"], px=96, y=340, prop=("♔",))),
              (0.30, S_type_phone, dict(lines=["ЗВОНОК АРБИТРУ"], px=70, y=330, prop=("☎",), prop_y=H * 0.45)),
              (0.35, S_quote, dict(text="Я сдаю двадцать первую партию", author="БОРИС СПАССКИЙ · ПО ТЕЛЕФОНУ", rot=-2))]
    P[66] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[67]))]
    P[67] = [(0.45, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ", q="СДАТЬСЯ ПО ТЕЛЕФОНУ, НЕ ПРИДЯ В ЗАЛ. ЗАКОННО?", stamp_text="ЗАКОННО", color=GREEN,
                                      mark="ЗАКОННО", mark_shape="check", sub="СДАЧА ПРИНЯТА · 1 СЕНТЯБРЯ 1972", elo_before=500, elo_after=600)),
              (0.30, S_scoresheet, dict(header="ПРОТОКОЛ · МАТЧ ВЕКА", rows=[("СПАССКИЙ — ФИШЕР", "8½ : 12½")], stamp_text="МАТЧ ОКОНЧЕН")),
              (0.25, S_photo, dict(name="fischer1972/fischer1972_09.png", label="Бобби Фишер", note="ПЕРВЫЙ АМЕРИКАНЕЦ — ЧЕМПИОН МИРА", cx=W * 0.36))]
    P[68] = [(0.40, S_timeline, dict(milestones=[("1972 · КОНВЕРТ", 0.2), ("1990-е · КОМПЬЮТЕР", 1.2), ("СЕГОДНЯ · БЕЗ ОТКЛАДЫВАНИЙ", 2.2)])),
              (0.30, S_type, dict(lines=["НОЧЬ АНАЛИЗА →", "НОЧЬ С МАШИНОЙ"], px=84, y=330, prop=("♟",), prop_y=H * 0.74)),
              (0.30, S_envelope, dict(final=True))]
    P[69] = [(0.50, S_photo, dict(name="sealed_move/sealed_move_02.jpg", label="Конверт отложенной партии", note="МУЗЕЙ")),
              (0.50, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 6", rows=[("СДАЧА — В ЛЮБОЙ ЯСНОЙ ФОРМЕ", True), ("ОТЛОЖЕННЫХ ПАРТИЙ БОЛЬШЕ НЕТ", True), ("КОНВЕРТ", False)],
                                    stamp_text="ДЕЛО № 6 ЗАКРЫТО"))]
    # ───────────────────────── ДЕЛО 7 «Три слова на бумаге» (реплики 70–79)
    P[70] = [(1.0, S_case_switch, dict(n=7, title="ТРИ СЛОВА НА БУМАГЕ"))]
    P[71] = [(0.30, S_cover, dict(text1="СЕНТ-ЛУИС · 2015", text2="ЧЕМПИОНАТ США", case_label="ДЕЛО № 7")),
              (0.40, S_two_photos, dict(a="so2015/so2015_03.jpg", la="Весли Со · № 8 в мире", b="akobian/akobian_03.jpg", lb="Варужан Акопян", tag="9-Й ТУР")),
              (0.30, S_photo, dict(name="stlouis2015/stlouis2015_01.jpg", label="Шахматный клуб Сент-Луиса, 2015", big=True, cx=W * 0.5))]
    P[72] = [(0.35, S_board, dict(pieces=POS_D7_FORFEIT, note="6-Й ХОД. ВСЁ ТОЛЬКО НАЧАЛОСЬ")),
              (0.35, S_type, dict(lines=["РУКА ПОДНЯТА"], px=96, y=int(H * 0.68), prop=("♔", "♚"))),
              (0.30, S_photo, dict(name="akobian/akobian_06.jpg", label="Варужан Акопян", note="ЗОВЁТ АРБИТРА"))]
    P[73] = [(1.0, S_note, {})]
    P[74] = [(0.50, S_type, dict(lines=["НЕ ПОДСКАЗКА.", "НЕ АНАЛИЗ."], px=96, y=320, prop=("♟",), strike=True)),
              (0.50, S_type, dict(lines=["НАПОМИНАНИЕ СЕБЕ: УСПОКОИТЬСЯ"], px=60, y=int(H * 0.68), prop=("♔",)))]
    P[75] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[76]))]
    P[76] = [(0.55, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ", q="ЗАПИСКА САМОМУ СЕБЕ ВО ВРЕМЯ ПАРТИИ. ЗАКОННО?", stamp_text="НЕЗАКОННО", color=RED,
                                      mark="НЕЗАКОННО", mark_shape="cross", sub="ПРАВИЛА ФИДЕ · СТАТЬИ 8.1 И 11.3", elo_before=600, elo_after=700)),
              (0.45, S_scoresheet, dict(header="ПРОТОКОЛ · ЧЕМПИОНАТ США 2015", rows=[("СО — АКОПЯН", "0 : 1")], stamp_text="ПОРАЖЕНИЕ"))]
    P[77] = [(0.55, S_rule, dict(header="ПРАВИЛА ФИДЕ · СТАТЬИ 8.1(b), 11.3(a)",
                                   lines=["Во время партии игроку запрещено", "пользоваться любыми заметками.", "Бланк — только для записи ходов,", "времени и предложений ничьей."],
                                   hl_word="любыми заметками")),
              (0.45, S_photo, dict(name="scoresheet/scoresheet_07.jpg", label="Бланк партии", note="ТОЛЬКО ХОДЫ. ТОЛЬКО ВРЕМЯ"))]
    P[78] = [(0.60, S_warnings, {}),
              (0.40, S_photo, dict(name="so2015/so2015_07.jpg", label="Весли Со", note="ТРЕТЬЕ — ПОСЛЕДНЕЕ"))]
    P[79] = [(0.50, S_quote, dict(text="Не торопись", author="СОВЕТ САМОМУ СЕБЕ · НАКАЗУЕМ", rot=-2)),
              (0.50, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 7", rows=[("ПИСАТЬ ТОЛЬКО ХОДЫ", True), ("ЗАМЕТКИ — ДОМА", True), ("ЗАПИСКА СЕБЕ", False)], stamp_text="ДЕЛО № 7 ЗАКРЫТО"))]
    # ───────────────────────── ДЕЛО 8 «Когда ошибается чемпион мира» (реплики 80–92; PGN не найден — СХЕМА)
    P[80] = [(1.0, S_case_switch, dict(n=8, title="КОГДА ОШИБАЕТСЯ ЧЕМПИОН"))]
    P[81] = [(0.30, S_cover, dict(text1="ЭР-РИЯД · 29.12.2017", text2="ЧЕМПИОНАТ МИРА ПО БЛИЦУ · 1-Й ТУР", case_label="ДЕЛО № 8")),
              (0.40, S_two_photos, dict(a="carlsen2017/carlsen2017_01.webp", la="Магнус Карлсен · чемпион мира", b="inarkiev/inarkiev_05.jpg", lb="Эрнесто Инаркиев", tag="БЛИЦ · 3 МИНУТЫ")),
              (0.30, S_photo, dict(name="riyadh2017/riyadh2017_02.jpg", label="Эр-Рияд, 2017", big=True, cx=W * 0.5))]
    P[82] = [(0.35, S_board, dict(pieces=POS_D8_SCHEMA_SHAH, schema=True, note="ШАХ",
                                    stamp2=dict(text="ШАХ", cx=W * 0.72, cy=H * 0.26, px=70, color=RED, rot=-6, t0=0.2, rise=0.3, ring=False))),
              (0.30, S_board, dict(pieces=POS_D8_SCHEMA_SHAH, hl=["c7", "a7", "a6", "b6"], schema=True, note="ОБЯЗАН ЗАЩИЩАТЬ")),
              (0.35, S_board, dict(pieces=POS_D8_SCHEMA_ILLEGAL, arrows=[("d5", "e3", 0.6)], schema=True, note="ШАХ?"))]
    P[83] = [(0.35, S_board, dict(pieces=POS_D8_SCHEMA_ILLEGAL, marks=[("e3", "x", 0.5)], schema=True,
                                    stamp2=dict(text="НЕЗАКОННЫЙ ХОД", cx=W * 0.5, cy=H * 0.26, px=48, color=RED, rot=-4, t0=0.2, rise=0.3, ring=True))),
              (0.30, S_clock, dict(seq=("1:42", "1:42", "1:42"), note="ОСТАНОВИ ЧАСЫ — И ПОБЕДА")),
              (0.35, S_type, dict(lines=["ДОСТАТОЧНО СКАЗАТЬ:", "«НЕЗАКОННЫЙ ХОД»"], px=66, y=320, color=RED, prop=("♔",), prop_y=H * 0.74))]
    P[84] = [(0.45, S_photo, dict(name="carlsen2017/carlsen2017_04.jpg", label="Магнус Карлсен", note="НЕ ГОВОРИТ", cx=W * 0.36)),
              (0.55, S_board, dict(pieces=POS_D8_SCHEMA_KD3, schema=True, arrows=[("c2", "d3", 0.8)], note="ИНСТИНКТ БЫСТРЕЕ МЫСЛИ", zoom=0.08))]
    P[85] = [(0.35, S_clock, dict(seq=("1:40", "1:40", "1:40"), note="СТОП — ИНАРКИЕВ")),
              (0.35, S_photo, dict(name="inarkiev/inarkiev_01.jpg", label="Эрнесто Инаркиев", note="ТРЕБУЕТ ПОБЕДУ")),
              (0.30, S_board, dict(pieces=POS_D8_SCHEMA_KD3, schema=True, arrows=[("e3", "d3", 0.6)], note="ШАХ НЕ ОТРАЖЁН?",
                                    stamp2=dict(text="?", cx=W * 0.72, cy=H * 0.26, px=100, color=RED, rot=-6, t0=0.3, rise=0.3, ring=False)))]
    P[86] = [(0.55, S_ladder, dict(steps=[("АРБИТР", "ПОБЕДА ИНАРКИЕВУ", 0.2, RED), ("ГЛАВНЫЙ АРБИТР", None, 10.0, INK), ("АПЕЛЛЯЦИОННЫЙ КОМИТЕТ", None, 10.0, INK)])),
              (0.45, S_scoresheet, dict(header="ПРОТОКОЛ · БЛИЦ", rows=[("КАРЛСЕН — ИНАРКИЕВ", "0 : 1"), ("НАРУШИЛ — СОПЕРНИК", "ПРОИГРАЛ — ЧЕМПИОН")], stamp_text=None))]
    P[87] = [(1.0, S_question, dict(timer_from=None, **QUESTIONS[88]))]
    P[88] = [(0.55, S_verdict, dict(title="ВОПРОС ПРИСЯЖНЫМ · САМОЕ СЛОЖНОЕ", q="РЕШЕНИЕ АРБИТРА: ПОБЕДА ИНАРКИЕВУ. ЗАКОННО?", stamp_text="НЕЗАКОННО", color=RED,
                                      mark="НЕЗАКОННО", mark_shape="cross", sub="ГЛАВНЫЙ АРБИТР ТАКИС НИКОЛОПУЛОС", elo_before=700, elo_after=800)),
              (0.45, S_ladder, dict(steps=[("АРБИТР", "ПОБЕДА ИНАРКИЕВУ", 0.0, RED), ("ГЛАВНЫЙ АРБИТР", "ОТМЕНЕНО", 0.1, RED), ("АПЕЛЛЯЦИОННЫЙ КОМИТЕТ", None, 10.0, INK)]))]
    P[89] = [(0.30, S_board, dict(pieces=POS_D8_SCHEMA_ILLEGAL, schema=True, marks=[("e3", "o", 0.5)], note="НИКТО НЕ ЗАЯВИЛ — ОСТАЛСЯ")),
              (0.35, S_board, dict(pieces=POS_D8_SCHEMA_ILLEGAL, schema=True, zoom=-0.04,
                                    stamp2=dict(text="НОВАЯ РЕАЛЬНОСТЬ", cx=W * 0.5, cy=H * 0.26, px=40, color=GREY, rot=-2, t0=0.2, rise=0.3, ring=False))),
              (0.35, S_board, dict(pieces=POS_D8_SCHEMA_KD3, schema=True, marks=[("d3", "o", 0.6)], note="ЗАКОНЕН"))]
    P[90] = [(0.35, S_type, dict(lines=["ДОИГРАТЬ?"], px=180, y=360, prop=("♚",))),
              (0.30, S_type, dict(lines=["ОТКАЗ"], px=200, y=380, color=RED, prop=("♚",))),
              (0.35, S_scoresheet, dict(header="ПРОТОКОЛ · БЛИЦ", rows=[("КАРЛСЕН — ИНАРКИЕВ", "0 : 1"), ("КАРЛСЕН — ИНАРКИЕВ", "1 : 0")], stamp_text=None, strike_row=0))]
    P[91] = [(0.55, S_ladder, dict(steps=[("АРБИТР", None, 10.0, INK), ("ГЛАВНЫЙ АРБИТР", None, 10.0, INK), ("АПЕЛЛЯЦИОННЫЙ КОМИТЕТ", "ОТКЛОНЕНО", 0.2, GREY)],
                                     note="ВЗНОС ВОЗВРАЩЁН")),
              (0.45, S_photo, dict(name="carlsen_inarkiev/carlsen_inarkiev_01.jpg", label="Карлсен и Инаркиев", note="ВОПРОС БЫЛ НЕ ПУСТОЙ"))]
    P[92] = [(0.35, S_rule, dict(header="ПРАВИЛА ФИДЕ · ПРИЛОЖЕНИЕ B (БЛИЦ)",
                                   lines=["Незаконный ход считается завершённым,", "когда игрок нажал часы.", "Соперник вправе заявить о нём", "до того, как сделает свой ход."], hl_word="до того")),
              (0.30, S_type, dict(lines=["НЕ ТО, ЧТО НАРУШАЕТ.", "ТО, ЧТО УСПЕЛИ ЗАЯВИТЬ."], px=60, y=330, color=RED, prop=("♔", "♚"), prop_y=H * 0.74)),
              (0.35, S_memo, dict(header="ПАМЯТКА · ДЕЛО № 8",
                                    rows=[("УВИДЕЛ НЕЗАКОННЫЙ ХОД — СТОП ЧАСЫ", True), ("ЗАЯВИТЬ ДО СВОЕГО ХОДА", True), ("СНАЧАЛА ОТВЕТИТЬ", False)], stamp_text="ДЕЛО № 8 ЗАКРЫТО"))]
    # ───────────────────────── ФИНАЛ (реплики 93–96)
    P[93] = [(0.50, S_case_switch_final, {}),
              (0.50, S_type, dict(lines=["ЭЛО ЗНАНИЙ 0800", "А ВАШ?"], px=76, y=300, prop=()))]
    P[94] = [(1.0, S_elo_ladder, {})]
    P[95] = [(0.50, S_type, dict(lines=["ВАШ СЧЁТ —", "В КОММЕНТАРИИ"], px=84, y=330, prop=("♟",))),
              (0.50, S_cover, dict(text1="ВАШЕ ДЕЛО", text2="ПРИСЫЛАЙТЕ СПОР", case_label="ДЕЛО № 9"))]
    P[96] = [(0.50, S_type, dict(lines=["ПОДПИШИТЕСЬ —", "СЛЕДУЮЩЕЕ ЗАСЕДАНИЕ СКОРО"], px=66, y=330, color=RED, prop=("♔", "♚"), prop_y=H * 0.74)),
              (0.50, S_gavel, dict(label="ШАХМАТНЫЙ СУД", stamp_text="ЗАСЕДАНИЕ ЗАКРЫТО"))]
    return P

SFX = {S_cover: "swoosh.mp3", S_clock: "tick.mp3", S_board: "scribble.mp3", S_box: "thud.mp3", S_photo: "click.mp3", S_two_photos: "click.mp3",
       S_type: "whoosh.mp3", S_title: "thud.mp3", S_question_demo: "tick.mp3", S_elo_demo: "click.mp3", S_gavel: "thud.mp3", S_case_cover: "swoosh.mp3",
       S_question: "tick.mp3", S_verdict: "thud.mp3", S_rule: "scribble.mp3", S_scoresheet: "scribble.mp3", S_memo: "click.mp3", S_yard: "scribble.mp3",
       S_case_switch: "thud.mp3",
       # ДЕЛА 3–8 (задание kod п.4): новые приёмы — звук как в Делах 1–2, плюс синтетические (см. sudlib.synth_sfx)
       S_case_switch_final: "thud.mp3", S_versus: "thud.mp3", S_tape: "synth:film_whirr", S_quote: "click.mp3",
       S_timeline: "thud.mp3", S_counter: "synth:drum_tick", S_envelope: "synth:paper_rustle", S_note: "synth:paper_rustle",
       S_warnings: "synth:three_knocks", S_ladder: "thud.mp3", S_elo_ladder: "click.mp3", S_type_phone: "synth:phone_ring"}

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

def _case_wrap(fn, tab_text, elo_val):
    """оборачивает готовый кадр сцены ярлыком HUD + счётчиком Эло — так HUD для любого дела ставится ОДНИМ
    механизмом (не литералом в каждой сцене). elo_val=None — не трогать Эло (сцена уже рисует его сама, напр.
    вердикт с всплеском)."""
    def _f(tl_, dur_, ta_, **kw):
        im = fn(tl_, dur_, ta_, **kw); over = [tab_hud(tab_text)]
        if elo_val is not None: over.append(elo_hud(elo_val))
        return C.over(im, *over)
    return _f

def apply_case_hud(shots, tl, sfx, case_n, lo, hi, verdict_n, elo_before, elo_after):
    """apply_case2_hud → ОБОБЩЕНИЕ (задание kod п.1): HUD «ДЕЛО case_n / 8» + Эло для всех планов реплик
    lo..hi (первая реплика диапазона — сама сцена перехода S_case_switch, со своей анимацией HUD, но всё равно
    попадает в диапазон — на ней это просто не видно, т.к. она рисует ярлык сама). Эло elo_before до вердикта
    (реплика verdict_n), elo_after после; на самом вердикте (S_verdict) Эло не трогаем — он анимирует всплеск
    сам, добавляем только ярлык. apply_case_hud(SFX-набор, 2, 20, 27, 24, 100, 200) — ТОЧНО как было
    (apply_case2_hud), байт-в-байт для Дела 2."""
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
        if lo <= n <= hi:
            elo = None if fn is S_verdict else (elo_before if n < verdict_n else elo_after)
            fn2 = _case_wrap(fn, "ДЕЛО %d / 8" % case_n, elo); sfx[fn2] = sfx.get(fn, "click.mp3")
            out.append((a, b, fn2, kw, isp))
        else:
            out.append((a, b, fn, kw, isp))
    return out

# (дело, первая реплика, последняя, реплика вердикта, Эло до, Эло после) — раскадровки Дел 2–8
CASES = [(2, 20, 27, 24, 100, 200), (3, 28, 39, 35, 200, 300), (4, 40, 50, 48, 300, 400), (5, 51, 59, 57, 400, 500),
         (6, 60, 69, 67, 500, 600), (7, 70, 79, 76, 600, 700), (8, 80, 92, 88, 700, 800)]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out_b"); ap.add_argument("--smoke", action="store_true")
    # ДЕЛА 3–8 (задание kod п.5): параллельный рендер по кускам — --piece from,to (номера реплик, куда конец не
    # входит; -1 = до самого конца) рендерит ТОЛЬКО видео этого куска без звука; --mux склеивает звук один раз
    # на весь таймлайн и накладывает на уже сконкатенированное (без перекодирования) видео из кусков.
    ap.add_argument("--piece", default=None, help="номера реплик 'from,to' (to=-1 — до конца)")
    ap.add_argument("--piece-name", default="piece.mp4")
    ap.add_argument("--mux", action="store_true")
    ap.add_argument("--mux-video", default=None)
    a = ap.parse_args()
    import sudlib as L
    tl = L.load_timeline()
    question_kw_by_seg = {n: dict(timer_from=0.0, **q) for n, q in QUESTIONS.items()}
    shots = L.build_shots(tl, plan(), S_question, question_kw_by_seg, S_type)
    for case_n, lo, hi, verdict_n, elo_before, elo_after in CASES:
        shots = apply_case_hud(shots, tl, SFX, case_n, lo, hi, verdict_n, elo_before, elo_after)
    if a.mux:
        os.makedirs(a.out, exist_ok=True)
        L.mux_audio_for_shots(shots, os.path.join(L.VOICE, "voice.mp3"), os.path.join(L.ZVUK, "mystery.mp3"), 0.16, SFX,
                               a.mux_video, os.path.join(a.out, "delo1_B_papka.mp4"), os.path.join(a.out, "sheet_b.jpg"))
        return
    if a.piece:
        lo_n, hi_n = (int(x) for x in a.piece.split(","))
        t_from = tl[lo_n]["start"] if lo_n in tl else 0.0
        t_to = None if hi_n == -1 else (tl[hi_n]["start"] if hi_n in tl else None)
        os.makedirs(a.out, exist_ok=True)
        L.encode_video_only(shots, a.out, a.piece_name, t_from, t_to, post=lambda im, t: C.grain(details(im, t, shots), t, 0.03))
        return
    if a.smoke: L.smoke(shots, a.out, "smoke_b.jpg", post=lambda im, t: details(im, t, shots)); return
    L.encode(shots, a.out, "delo1_B_papka.mp4", SFX, "mystery.mp3", 0.16, "sheet_b.jpg", post=lambda im, t: C.grain(details(im, t, shots), t, 0.03))

if __name__ == "__main__":
    main()
