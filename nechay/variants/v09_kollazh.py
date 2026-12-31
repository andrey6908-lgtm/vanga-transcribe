#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 09 «РВАНЫЙ КОЛЛАЖ» (БРИФ-10-ВАРИАНТОВ.md, п.9). Механик В, 31.12.2026.

Мир: кадр собран из рваных бумажных фрагментов (хроника/документ/карта/мольфар) поверх газетной
бумаги (текстура — engine/core.py paper(), не плоская заливка — волокна+пятна, сама по себе не
«пустое поле»); фрагменты рваные по краю (шумный полигон), с тенью, слегка повёрнуты, разного
масштаба, едут с лёгким параллаксом. Буквы слов диктора — «вырезаны из газет» (разные гарнитуры на
каждую букву, лёгкий наклон) на крупной диагональной заливке (красно-оранжевая, с растровым
полутоном — ПРАВИЛО МАСШТАБА 31.12 держит это заливкой-и-буквами, не «цифрами/линиями досье»).
Правило масштаба (координатор 31.12 00:20): главный фрагмент >=60% кадра (почти во весь кадр, с
рваным краем и небольшим поворотом — открытая бумага по краям <=35%); вырезанные буквы >=120px.
Декор-фрагменты (мелкие «обрывки» по углам) берутся из common._RECENT — кольцевого кэша уже
декодированных кадров sh_vid этого же процесса (см. v08: ни одного лишнего скачивания архива)."""
import math
import os
import random
import sys
from collections import OrderedDict

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM          # noqa: E402
import core as C              # noqa: E402
from kino import W, H         # noqa: E402

CAPTION_PX = 44   # самая мелкая подпись-ярлык в этом варианте (гейт 3; «правило масштаба» >=40px)

RED = (198, 62, 36)
INK = (24, 22, 20)
RECENT_MAX = 10
_RECENT = OrderedDict()


def _remember(key, img):
    _RECENT[key] = img.copy()
    _RECENT.move_to_end(key)
    while len(_RECENT) > RECENT_MAX:
        _RECENT.popitem(last=False)


def _other_recent(exclude):
    pool = [k for k in _RECENT if k != exclude]
    return _RECENT[pool[-1]] if pool else None


def _bg(p, tt, d):
    img = CM.bg_frame(p, tt, d)
    return img.convert("RGB") if img else Image.new("RGB", (W, H), (70, 64, 56))


_PAPER = {}


def _paper(seed=2):
    if seed not in _PAPER:
        _PAPER[seed] = C.paper(W, H, seed=seed, tone=(224, 214, 192))
    return _PAPER[seed].copy()


def _torn_mask(w, h, seed, jag=24, n=9):
    """рваный край: шумный полигон по периметру прямоугольника w×h (margin включён в w,h)"""
    rng = random.Random(seed)
    pts = []
    for (x0, y0, x1, y1, horiz) in ((0, 0, w, 0, True), (w, 0, w, h, False), (w, h, 0, h, True), (0, h, 0, 0, False)):
        for i in range(n):
            k = i / n
            x = x0 + (x1 - x0) * k
            y = y0 + (y1 - y0) * k
            if horiz:
                y += rng.uniform(-jag, jag)
            else:
                x += rng.uniform(-jag, jag)
            pts.append((x, y))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.filter(ImageFilter.GaussianBlur(1.2))


def _halftone(w, h, color, scale=7, seed=1):
    """печатный растр: точки разного размера по яркости — вместо плоской заливки (текстура, не «пустое поле»)"""
    rng = np.random.default_rng(seed)
    small = (max(2, w // scale), max(2, h // scale))
    noise = rng.uniform(0.75, 1.0, (small[1], small[0]))
    dots = Image.fromarray((noise * 255).astype(np.uint8), "L").resize((w, h), Image.NEAREST)
    base = Image.new("RGB", (w, h), color)
    dark = Image.new("RGB", (w, h), tuple(max(0, c - 40) for c in color))
    return Image.composite(base, dark, dots)


def _shadow(mask, dx=14, dy=18, blur=16, a=140):
    sh = Image.new("L", mask.size, 0)
    sh.paste(mask, (dx, dy))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(a, v))
    return sh


def _paste_torn(canvas, content_rgb, box, angle, seed, jag=24):
    """content_rgb уже под размер box (w,h); рваный край + поворот + тень; box=(x,y,w,h)"""
    x, y, w, h = box
    mask = _torn_mask(w, h, seed, jag)
    frag = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    frag.paste(content_rgb.convert("RGB"), (0, 0))
    frag.putalpha(mask)
    frag = frag.rotate(angle, resample=Image.BICUBIC, expand=True)
    sh = _shadow(frag.split()[-1])
    big = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px, py = x - (frag.width - w) // 2, y - (frag.height - h) // 2
    shadow_layer = Image.new("L", (W, H), 0)
    shadow_layer.paste(sh, (px, py), sh)
    canvas = canvas.convert("RGB")
    shimg = Image.new("RGB", (W, H), (0, 0, 0))
    canvas = Image.composite(shimg, canvas, shadow_layer)
    big.paste(frag, (px, py), frag)
    return C.over(canvas.convert("RGBA"), big).convert("RGB")


def _decor_corners(canvas, t, exclude_key):
    """мелкие рваные обрывки в углах — параллакс (ближе/быстрее), из уже декодированных кадров"""
    others = [v for k, v in _RECENT.items() if k != exclude_key]
    if not others:
        return canvas
    specs = [(0.07, 0.10, 0.22, 0.20, -9, 0.4), (0.90, 0.80, 0.20, 0.24, 7, 0.6), (0.90, 0.12, 0.18, 0.18, 12, 0.3)]
    for i, (fx, fy, fw, fh, ang, speed) in enumerate(specs):
        src = others[i % len(others)]
        w, h = int(W * fw), int(H * fh)
        drift = math.sin(t * 0.5 + i * 2.1) * 10 * speed
        x, y = int(W * fx - w / 2 + drift), int(H * fy - h / 2)
        tile = src.resize((w, h), Image.LANCZOS)
        canvas = _paste_torn(canvas, tile, (x, y, w, h), ang + math.sin(t * 0.3 + i) * 2, seed=7 + i, jag=16)
    return canvas


PX_FLOOR = 134   # ИСПРАВЛЕНИЕ (круг 1, замер по реальному рендеру — см. отчёт координатору): первая
# версия мерила ширину строки через core.fit_lines() одним шрифтом "head", а рисовала cut_text()
# РАЗНЫМИ гарнитурами/случайным масштабом букв (0.92..1.12) — оценка ширины и факт расходились,
# длинная фраза вылезала за ОБА края кадра (гейт 7, обрезанные буквы). Теперь ширина меряется ТЕМ
# ЖЕ кодом, что рисует (детерминированно по seed), и строка либо ужимается (не ниже PX_FLOOR —
# 134*0.92=123 > 120px, правило масштаба), либо переносится по словам (без обрезки слова/буквы).


def _measure_cut(text, px, seed):
    fonts = ["head", "serif_b", "sans_b", "black"]
    rng = random.Random(seed)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    chosen, widths = [], []
    for ch in text:
        fk = rng.choice(fonts) if ch != " " else "head"
        sc = rng.uniform(0.92, 1.12)
        p = max(60, int(px * sc))
        f = C.font(fk, p)
        w = probe.textlength(ch, font=f) if ch != " " else p * 0.42
        chosen.append((ch, f, p))
        widths.append(w)
    return chosen, widths, sum(widths) * 1.06


def _fit_cut(text, px, seed, avail, px_floor=PX_FLOOR):
    px_try = float(px)
    chosen, widths, total_w = _measure_cut(text, px_try, seed)
    for _ in range(6):
        if total_w <= avail or px_try <= px_floor:
            break
        px_try = max(px_floor, px_try * (avail / total_w) * 0.985)
        chosen, widths, total_w = _measure_cut(text, px_try, seed)
    return chosen, widths, total_w, px_try


def _wrap_cut(text, px, seed, avail, px_floor=PX_FLOOR, depth=0):
    chosen, widths, total_w, px_used = _fit_cut(text, px, seed, avail, px_floor)
    words = text.split(" ")
    if total_w <= avail or depth >= 3 or len(words) < 2:
        return [(chosen, widths, total_w, px_used)]
    lens = [len(w) for w in words]
    totallen = sum(lens)
    best_i, best_diff = 1, None
    for i in range(1, len(words)):
        diff = abs(sum(lens[:i]) - (totallen - sum(lens[:i])))
        if best_diff is None or diff < best_diff:
            best_diff, best_i = diff, i
    left = " ".join(words[:best_i])
    right = " ".join(words[best_i:])
    return (_wrap_cut(left, px, seed, avail, px_floor, depth + 1) +
            _wrap_cut(right, px, seed + 1, avail, px_floor, depth + 1))


def _draw_cut_line(base, chosen, widths, total_w, cx, cy, fill):
    rng_seed = sum(ord(c) for c, _, _ in chosen) or 1
    rng = random.Random(rng_seed)
    out = base.convert("RGBA")
    x = cx - total_w / 2
    for (ch, f, p), w in zip(chosen, widths):
        if ch != " ":
            ang = rng.uniform(-6, 6)
            pad = 30
            layer = Image.new("RGBA", (int(w) + pad * 2, int(p * 1.5)), (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((pad, int(p * 0.95)), ch, font=f, fill=fill + (255,), anchor="ls")
            layer = layer.rotate(ang, resample=Image.BICUBIC, expand=False)
            out.alpha_composite(layer, (int(x - pad), int(cy - p * 0.95)))
        else:
            rng.uniform(-6, 6)
        x += w * 1.06
    return out.convert("RGB")


def cut_text(base, text, cx, cy, px, seed, fill=(250, 244, 230), avail=None, px_floor=PX_FLOOR):
    """буквы «вырезаны из газет»: у каждой буквы своя гарнитура/кегль/лёгкий наклон — целиком, без
    обрезки (гейт 7, см. PX_FLOOR выше): строка меряется и, если не влезает в безопасную ширину —
    ужимается (не ниже px_floor) либо переносится по словам."""
    avail = avail if avail is not None else W - 2 * 110
    lines = _wrap_cut(text, px, seed, avail, px_floor)
    line_h = max(pu for *_, pu in lines) * 1.3
    yy = cy - (len(lines) - 1) * line_h / 2
    out = base
    max_w = 0
    for chosen, widths, total_w, px_used in lines:
        out = _draw_cut_line(out, chosen, widths, total_w, cx, yy, fill)
        max_w = max(max_w, total_w)
        yy += line_h
    return out, max_w


def _headline_band(canvas, text, px, cy, angle=-3.5, seed=1, band_color=RED):
    """рисует диагональную заливку-полутон с «вырезанными» буквами. Возвращает (canvas, top_y,
    bottom_y) — реальные вертикальные границы полосы (с учётом поворота), чтобы вызывающий код мог
    поставить доп. подписи СНАРУЖИ неё (правило «ни одного наложения текста на текст», бриф п.0)."""
    avail = int(W * 0.84)
    lines = _wrap_cut(text.upper(), px, seed, avail)
    px2 = max(pu for *_, pu in lines)
    line_h = px2 * 1.35
    band_w = int(W * 1.15)
    band_h = int(line_h * len(lines) + px2 * 1.3)
    band = _halftone(band_w, band_h, band_color, scale=6, seed=seed)
    mask = _torn_mask(band_w, band_h, seed * 3 + 1, jag=20, n=14)
    frag = Image.new("RGBA", (band_w, band_h), (0, 0, 0, 0))
    frag.paste(band, (0, 0))
    frag.putalpha(mask)
    frag = frag.rotate(angle, resample=Image.BICUBIC, expand=True)
    px0 = W // 2 - frag.width // 2
    py0 = int(cy - frag.height / 2)
    sh = _shadow(frag.split()[-1], dx=10, dy=14, blur=18, a=130)
    shadow_layer = Image.new("L", (W, H), 0)
    shadow_layer.paste(sh, (px0, py0), sh)
    canvas = canvas.convert("RGB")
    canvas = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), canvas, shadow_layer)
    canvas = canvas.convert("RGBA")
    canvas.alpha_composite(frag, (px0, py0))
    canvas = canvas.convert("RGB")
    yy = cy - (len(lines) - 1) * line_h / 2
    for chosen, widths, total_w, px_used in lines:
        canvas = _draw_cut_line(canvas, chosen, widths, total_w, W / 2, yy, (250, 244, 230))
        yy += line_h
    return canvas, py0, py0 + frag.height


def sh_vid(tt, d, t, key, src=0.0, place=None, sub=None, move="in", vzoom=0.0, cx=0.5, cy=0.5, **kw):
    img = CM.live(("vid", key, src, dict(move=move, vzoom=vzoom, cx=cx, cy=cy)), tt, d)
    _remember(key, img)
    ang = (abs(hash(key)) % 90 - 45) / 10.0   # -4.5..4.5
    margin = 34
    canvas = _paper(seed=2)
    canvas = _decor_corners(canvas, t, key)
    canvas = _paste_torn(canvas, img, (margin, margin, W - 2 * margin, H - 2 * margin), ang, seed=abs(hash(key)) % 9973, jag=26)
    if place:
        canvas = _label(canvas, place)
    return canvas


def _label(canvas, text, x=120, y=None):
    y = y or H - 86
    lay = C.text_layer([text.upper()], "head_l", 44, (250, 244, 230), x, y, "ls", 0.08)
    plate_w = int(C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), text.upper(), C.font("head_l", int(44 * C.SS)), 0.08) / C.SS) + 60
    band = _halftone(plate_w, 70, INK, scale=5, seed=3)
    canvas = canvas.copy()
    canvas.paste(band, (x - 30, y - 56))
    return C.over(canvas, lay).convert("RGB")


def sh_doc(tt, d, t, bg, page, place, sub=None, box=None, plate=None, **kw):
    canvas = _paper(seed=4)
    canvas = _decor_corners(canvas, t, None)
    try:
        page_im = CM.Kn.doc_img(page).convert("RGB")
    except Exception:
        page_im = Image.new("RGB", (1200, 700), (235, 230, 215))
    maxw, maxh = int(W * 0.82), int(H * 0.72)
    s = min(maxw / max(1, page_im.size[0]), maxh / max(1, page_im.size[1]))
    pw, ph = max(1, int(page_im.size[0] * s)), max(1, int(page_im.size[1] * s))
    card = page_im.resize((pw, ph), Image.LANCZOS)
    x0, y0 = (W - pw) // 2, int(H * 0.5 - ph / 2)
    canvas = _paste_torn(canvas, card, (x0, y0, pw, ph), -2.5, seed=abs(hash(page)) % 9973, jag=20)
    sub_txt = " · ".join(v for v in (place, sub) if v)
    if sub_txt:
        canvas = _label(canvas, sub_txt)
    if plate:
        was, now = plate
        canvas, _ = cut_text(canvas, ("%s -> %s" % (was, now)).upper(), int(W * 0.84), 110, 44, seed=11)
    return canvas


def sh_title(tt, d, t, bg, name, sub=None, px=92, **kw):
    canvas = _paper(seed=5)
    canvas = _decor_corners(canvas, t, None)
    canvas, top_y, bot_y = _headline_band(canvas, name, 150, H * 0.40, angle=-3.0, seed=13)
    if sub:
        canvas, _ = cut_text(canvas, sub.upper(), W / 2, min(H - 70, bot_y + 70), 48, seed=17)
    return canvas


def sh_word(tt, d, t, bg, text, px=150, **kw):
    canvas = _paper(seed=6)
    canvas = _decor_corners(canvas, t, None)
    canvas, _, _ = _headline_band(canvas, text, max(px, 160), H * 0.5, angle=-4.0 if len(text) % 2 else 3.0, seed=23 + abs(hash(text)) % 97)
    return canvas


def sh_number(tt, d, t, bg, value, top=None, bottom=None, px=220, **kw):
    canvas = _paper(seed=8)
    canvas = _decor_corners(canvas, t, None)
    canvas, top_y, bot_y = _headline_band(canvas, str(value), max(px, 170), H * 0.5, angle=-3.0, seed=31)
    if top:
        canvas, _ = cut_text(canvas, top.upper(), W / 2, max(90, top_y - 46), 46, seed=33)
    if bottom:
        canvas, _ = cut_text(canvas, bottom.upper(), W / 2, min(H - 60, bot_y + 70), 46, seed=37)
    return canvas


def sh_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **kw):
    canvas = _paper(seed=9)
    parts = sorted(parts or [])
    names = {"galich": "ГАЛИЧИНА", "bukov": "БУКОВИНА", "zakarp": "ЗАКАРПАТЬЕ"}
    cols = [(60, 110, 100), (150, 90, 50), RED]
    n = max(1, len(parts))
    k = C.clamp(tt / max(0.4, d * 0.5))
    margin = 40
    seg_w = int((W - 2 * margin - 16 * (n - 1)) / n)
    for i, p in enumerate(parts):
        x = margin + i * (seg_w + 16) + int(20 * k * (i - (n - 1) / 2.0))
        band = _halftone(seg_w, int(H * 0.62), cols[i % len(cols)], scale=7, seed=40 + i)
        canvas = _paste_torn(canvas, band, (x, int(H * 0.2), seg_w, int(H * 0.62)), (-1) ** i * 2.5, seed=50 + i, jag=22)
        canvas, _ = cut_text(canvas, names.get(p, p.upper()), x + seg_w // 2, int(H * 0.5), 60, seed=60 + i)
    title = "РАЗДЕЛ ПО ОБЛАСТЯМ" if mode == "rezhem" else "КАРТА"
    canvas, _ = cut_text(canvas, title, W / 2, int(H * 0.12), 50, seed=70)
    return canvas


def sh_narost(tt, d, t, bg_face, items, k=None, mode=None, **kw):
    canvas = _paper(seed=14)
    bgimg = _bg(dict(bg=bg_face), tt, d)
    fw, fh = int(W * 0.46), int(H * 0.78)
    canvas = _paste_torn(canvas, bgimg.resize((fw, fh)), (int(W * 0.06), int(H * 0.11), fw, fh), -3.0, seed=81, jag=24)
    y = int(H * 0.2)
    for i, it in enumerate(items):
        band = _halftone(int(W * 0.42), 90, RED if i == len(items) - 1 else INK, scale=6, seed=90 + i)
        canvas = _paste_torn(canvas, band, (int(W * 0.5), y, int(W * 0.42), 90), 2.0 if i % 2 else -2.0, seed=95 + i, jag=14)
        canvas, _ = cut_text(canvas, str(it).upper(), int(W * 0.71), y + 58, 46, seed=99 + i,
                              fill=(250, 244, 230) if i == len(items) - 1 else (235, 225, 205))
        y += 118
    return canvas


def _wave(w, seed, k):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, 9 * math.pi, w)
    y = np.sin(xs) * 0.4 + np.sin(xs * 2.3 + seed) * 0.25 * k + rng.normal(0, 0.03, w)
    return y


def sh_golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **kw):
    canvas = _paper(seed=16)
    canvas = _decor_corners(canvas, t, None)
    for row, (cy_f, col, seedv) in enumerate([(0.38, INK, 101), (0.58, RED, 102)]):
        bw, bh = int(W * 0.78), 150
        band = _halftone(bw, bh, (224, 214, 192), scale=6, seed=200 + row)
        bd = ImageDraw.Draw(band)
        ys = _wave(bw - 20, seedv, min(1.0, tt / 0.6 + 0.3))
        pts = [(10 + i, bh / 2 + yy * bh * 0.38) for i, yy in enumerate(ys)]
        bd.line(pts, fill=col, width=5)
        canvas = _paste_torn(canvas, band, (int(W * 0.11), int(H * cy_f) - bh // 2, bw, bh), (-1) ** row * 2.0, seed=210 + row, jag=18)
    if gap and title:
        canvas, _ = cut_text(canvas, title.upper(), W / 2, int(H * 0.82), 48, seed=120, fill=RED)
    canvas, _ = cut_text(canvas, "СВЕРКА ДОРОЖЕК", W / 2, int(H * 0.16), 50, seed=121)
    return canvas


def sh_pechat(tt, d, t, bg, text, year=None, **kw):
    canvas = _paper(seed=18)
    canvas = _decor_corners(canvas, t, None)
    canvas, top_y, bot_y = _headline_band(canvas, text, 150, H * 0.5, angle=-5.0, seed=131)
    if year:
        canvas, _ = cut_text(canvas, str(year), W / 2, min(H - 60, bot_y + 70), 46, seed=135)
    return canvas


SHOT = {"vid": sh_vid, "doc": sh_doc, "title": sh_title, "word": sh_word, "number": sh_number,
        "karta_ua": sh_karta_ua, "narost": sh_narost, "golos_dorozhka": sh_golos_dorozhka, "pechat": sh_pechat}

if __name__ == "__main__":
    CM.install_shot(SHOT)
    CM.run_variant("NECHAY_VAR_09")
