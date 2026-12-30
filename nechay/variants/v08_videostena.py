#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 08 «ВИДЕОСТЕНА» (БРИФ-10-ВАРИАНТОВ.md, п.8). Механик В, 30.12.2026.

Мир: сетка мониторов 3×3 во весь кадр (тонкие рамки, сканлайны, таймкод в углу каждого), на
восьми «чужих» мониторах — ДРУГИЕ кадры архива Нечая (не тот же план, что сейчас играет по
раскадровке K1), на одном — то, что сейчас по сценарию; на слове диктора этот монитор «вырывается»
на весь экран наездом 0,3 с (зум+резкость), после смены кадра сетка снова на экране (следующий кадр
опять начинает свой наезд) — ритм пульсации держится сам собой на монтажных склейках K1 (раскадровка
общая для всех десяти вариантов, common.CUTS_60).
ИСПРАВЛЕНИЕ (первый full-прогон упал за 51 мин — см. отчёт координатору): «другие мониторы» сперва
тянули ЛЮБОЙ ключ архива из всего окна через CM.live() — это лениво докачивало ПОЛНЫЕ исходники
(cut_cache.fetch_src, десятки/сотни МБ на id) для ключей, которых у этого воркера/чанка иначе не было
бы, плюс давило кэш archiv/_src (лимит 12 файлов) до перескачки по кругу. Чинится без новых скачиваний
вообще: «чужие мониторы» показывают кадры, которые и БЕЗ decor уже декодируются настоящими vid-планами
этого же куска (sh_vid кладёт каждый свой кадр в маленький кольцевой кэш _RECENT) — ни одного лишнего
ffmpeg/gh release download сверх того, что и так нужно основному монтажу. Движение на чужих мониторах —
синтетический Кен-Бёрнс + мерцание по уже декодированному кадру."""
import math
import os
import sys
from collections import OrderedDict

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM          # noqa: E402
import core as C              # noqa: E402
from kino import W, H         # noqa: E402

CAPTION_PX = 32   # самая мелкая строчная буква подписи в этом варианте (гейт 3)

GC, GR = 3, 3
CW, CH = W // GC, H // GR
NAEZD = 0.3
RECENT_MAX = 10


def _cell_rect(i):
    r, c = divmod(i, GC)
    return c * CW, r * CH, (c + 1) * CW, (r + 1) * CH


def _cell_center(i):
    x0, y0, x1, y1 = _cell_rect(i)
    return (x0 + x1) / 2.0, (y0 + y1) / 2.0


_RECENT = OrderedDict()   # key -> последний РЕАЛЬНО декодированный кадр sh_vid (ничего нового не качаем)


def _remember(key, img):
    _RECENT[key] = img.copy()
    _RECENT.move_to_end(key)
    while len(_RECENT) > RECENT_MAX:
        _RECENT.popitem(last=False)


def _decor_keys(exclude, n=8):
    pool = [k for k in _RECENT if k != exclude]
    if not pool:
        return []
    off = len(_RECENT)
    return [pool[(off + i) % len(pool)] for i in range(n)]


def _decor_tile(key, t, idx):
    base = _RECENT.get(key)
    if base is None:
        # пусто (самое начало чанка — ещё ни одного vid-плана не декодировано в этом процессе):
        # не качаем ничего нового — просто тихий «нет сигнала», это доли секунды на старте чанка
        return Image.new("RGB", (CW, CH), (14, 16, 20))
    z = 0.03 + 0.02 * math.sin(t * 0.6 + idx * 1.1)
    cx = 0.5 + 0.05 * math.sin(t * 0.3 + idx * 1.3)
    cy = 0.5 + 0.05 * math.cos(t * 0.25 + idx * 1.7)
    im = C.kb(base, 1.0, z, C.clamp(cx), C.clamp(cy), size=(CW, CH))
    fl = 1.0 + 0.04 * math.sin(t * 9.0 + idx * 2.2)
    a = np.asarray(im, np.float32) * fl
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _tc(t, idx):
    s = t + idx * 11.3
    return "REC %02d:%02d:%02d" % (int(s) // 60 % 60, int(s) % 60, int((s % 1) * 25))


def _chrome(canvas, t, grid):
    a = np.asarray(canvas.convert("RGB"), np.float32)
    a[1::3, :, :] *= 0.90
    a[:, :, 2] = np.clip(a[:, :, 2] * 1.03, 0, 255)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)
    if grid:
        for i in range(1, GC):
            d.line([(i * CW, 0), (i * CW, H)], fill=(58, 66, 76), width=2)
        for i in range(1, GR):
            d.line([(0, i * CH), (W, i * CH)], fill=(58, 66, 76), width=2)
        for i in range(GC * GR):
            x0, y0, _, _ = _cell_rect(i)
            C.tracked(d, x0 + 10, y0 + 22, _tc(t, i), C.font("head_l", 14), (120, 190, 170, 200), 0.06)
    else:
        d.rectangle([3, 3, W - 4, H - 4], outline=(70, 110, 120), width=2)
        C.tracked(d, W - 16, 34, _tc(t, 0), C.font("head_l", 18), (150, 220, 195, 220), 0.08, "rs")
    return im


def _caption(full, text):
    if not text:
        return full
    lay = C.text_layer([text.upper()], "head_l", 30, (210, 235, 225), 96, H - 70, "ls", 0.10)
    return C.over(full, lay).convert("RGB")


def _show(tt, d, t, main_img, seed, corner=None):
    full = main_img.convert("RGB")
    if corner:
        full = _caption(full, corner)
    full_chrome = _chrome(full, t, grid=False)
    if tt >= NAEZD or d <= NAEZD * 1.4:
        return full_chrome
    idx = abs(hash(seed)) % (GC * GR) if seed else int(t * 3) % (GC * GR)
    k = C.out_cubic(C.clamp(tt / NAEZD))
    decor = _decor_keys(seed if isinstance(seed, str) else None)
    grid = Image.new("RGB", (W, H), (8, 10, 14))
    for i in range(GC * GR):
        x0, y0, _, _ = _cell_rect(i)
        dk = decor[i % len(decor)] if decor else None
        tile = full.resize((CW, CH), Image.LANCZOS) if i == idx else _decor_tile(dk, t, i)
        grid.paste(tile, (x0, y0))
    grid = _chrome(grid, t, grid=True)
    ccx, ccy = _cell_center(idx)
    s = 1.0 + k * (max(W / CW, H / CH) - 1.0)
    big = grid.resize((max(1, int(W * s)), max(1, int(H * s))), Image.LANCZOS)
    bx, by = ccx * s, ccy * s
    x0 = int(C.clamp(bx - W / 2.0, 0, max(0, big.size[0] - W)))
    y0 = int(C.clamp(by - H / 2.0, 0, max(0, big.size[1] - H)))
    crop = big.crop((x0, y0, x0 + W, y0 + H)).convert("RGB")
    return Image.blend(crop, full_chrome, k)


def _bg(p, tt, d):
    img = CM.bg_frame(p, tt, d)
    return img.convert("RGB") if img else Image.new("RGB", (W, H), (12, 14, 18))


def sh_vid(tt, d, t, key, src=0.0, place=None, sub=None, move="in", vzoom=0.0, cx=0.5, cy=0.5, **kw):
    img = CM.live(("vid", key, src, dict(move=move, vzoom=vzoom, cx=cx, cy=cy)), tt, d)
    _remember(key, img)
    return _show(tt, d, t, img, key, corner=place)


def sh_doc(tt, d, t, bg, page, place, sub=None, box=None, plate=None, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg), tt, d), top=0, bottom=H)
    try:
        page_im = CM.Kn.doc_img(page).convert("RGB")
    except Exception:
        page_im = Image.new("RGB", (1200, 700), (40, 42, 46))
    cw = int(W * 0.52)
    ch = int(cw * page_im.size[1] / max(1, page_im.size[0]))
    card = page_im.resize((cw, ch), Image.LANCZOS)
    canvas = bgimg.copy()
    px0, py0 = (W - cw) // 2, int(H * 0.5 - ch / 2) - 20
    canvas.paste(card, (px0, py0))
    d_ = ImageDraw.Draw(canvas)
    d_.rectangle([px0 - 3, py0 - 3, px0 + cw + 3, py0 + ch + 3], outline=(110, 200, 190), width=3)
    if box:
        x0, y0, x1, y1 = box
        sx, sy = cw / max(1, page_im.size[0]), ch / max(1, page_im.size[1])
        bl = 0.5 + 0.5 * math.sin(t * 6.0)
        d_.rectangle([px0 + x0 * sx, py0 + y0 * sy, px0 + x1 * sx, py0 + y1 * sy],
                     outline=(int(220 * bl + 30), int(60 * bl + 30), 40), width=3)
    sub_txt = " · ".join(v for v in (place, sub) if v)
    canvas = _caption(canvas, sub_txt) if sub_txt else canvas
    if plate:
        was, now = plate
        lay = C.text_layer(["%s → %s" % (was, now)], "head_l", 26, (150, 220, 205), W - 96, 70, "rs", 0.10)
        canvas = C.over(canvas, lay).convert("RGB")
    return _show(tt, d, t, canvas, page, corner=None)


def sh_title(tt, d, t, bg, name, sub=None, px=92, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg), tt, d), bottom=H)
    lay = C.text_layer([name.upper()], "head", 56, (205, 235, 225), W / 2, H * 0.47, "ms", 0.06)
    canvas = C.over(bgimg, lay).convert("RGB")
    if sub:
        lay2 = C.text_layer([sub.upper()], "head_l", 32, (140, 185, 175), W / 2, H * 0.47 + 58, "ms", 0.10)
        canvas = C.over(canvas, lay2).convert("RGB")
    return _show(tt, d, t, canvas, name, corner=None)


def sh_word(tt, d, t, bg, text, px=150, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg), tt, d), top=H, bottom=H)
    txt = text.upper()
    reveal = C.clamp(tt / 0.35)
    n = max(1, int(round(len(txt) * reveal)))
    shown = txt[:n] + ("▌" if reveal < 1.0 else "")
    sz = min(px, 92)
    lay = C.text_layer([shown], "head", sz, (130, 255, 180), W / 2, H * 0.55, "ms", 0.10)
    canvas = C.over(bgimg, lay).convert("RGB")
    return _show(tt, d, t, canvas, text, corner=None)


def sh_number(tt, d, t, bg, value, top=None, bottom=None, px=220, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg), tt, d), top=H, bottom=H)
    lay = C.text_layer([str(value).upper()], "head", min(px, 160), (255, 205, 120), W / 2, H * 0.52, "ms", 0.04)
    canvas = C.over(bgimg, lay).convert("RGB")
    if top:
        lay2 = C.text_layer([top.upper()], "head_l", 34, (205, 205, 210), W / 2, H * 0.52 - 150, "ms", 0.08)
        canvas = C.over(canvas, lay2).convert("RGB")
    if bottom:
        lay3 = C.text_layer([bottom.upper()], "head_l", 34, (205, 205, 210), W / 2, H * 0.52 + 70, "ms", 0.08)
        canvas = C.over(canvas, lay3).convert("RGB")
    return _show(tt, d, t, canvas, str(value), corner=None)


def sh_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, **kw):
    canvas = Image.new("RGB", (W, H), (10, 13, 16))
    parts = sorted(parts or [])
    names = {"galich": "ГАЛИЧИНА", "bukov": "БУКОВИНА", "zakarp": "ЗАКАРПАТЬЕ"}
    cols = [(70, 150, 150), (150, 110, 70), (110, 150, 90)]
    n = max(1, len(parts))
    seg_w = int(W * 0.6 / n)
    x0 = int(W * 0.2)
    k = C.clamp(tt / max(0.6, d * 0.6))
    gap = int(40 * k)
    d_ = ImageDraw.Draw(canvas)
    for i, p in enumerate(parts):
        off = gap * (i - (n - 1) / 2.0)
        x = x0 + i * seg_w + int(off)
        d_.rectangle([x, int(H * 0.3), x + seg_w - 10, int(H * 0.7)], fill=cols[i % len(cols)])
        C.tracked(d_, x + seg_w // 2, int(H * 0.52), names.get(p, p.upper()), C.font("head_l", 26), (18, 20, 22, 255), 0.04, "ms")
    title = "РАЗДЕЛ ПО ОБЛАСТЯМ" if mode == "rezhem" else "КАРТА"
    lay = C.text_layer([title], "head_l", 34, (160, 220, 205), W / 2, int(H * 0.24), "ms", 0.12)
    canvas = C.over(canvas, lay).convert("RGB")
    return _show(tt, d, t, canvas, "karta_ua", corner=None)


def sh_narost(tt, d, t, bg_face, items, k=None, mode=None, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg_face), tt, d), top=int(H * 0.5))
    lines = []
    for it in items:
        lines.append("> " + str(it).upper())
    lay = C.text_layer(lines, "head_l", 32, (150, 230, 190), W - 96, 150, "rs", 0.08, lead=1.5)
    canvas = C.over(bgimg, lay).convert("RGB")
    return _show(tt, d, t, canvas, "narost", corner=None)


def _wave(w, h, seed, k):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, 10 * math.pi, w)
    y = np.sin(xs) * 0.4 + np.sin(xs * 2.7 + seed) * 0.25 * k + rng.normal(0, 0.03, w)
    return (h / 2 - y * h * 0.35).astype(np.int32)


def sh_golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg), tt, d), top=H, bottom=H)
    canvas = bgimg.copy()
    dr = ImageDraw.Draw(canvas)
    for row, (y0, col) in enumerate([(int(H * 0.42), (110, 230, 210)), (int(H * 0.58), (230, 190, 110))]):
        ys = _wave(W - 192, 90, 3 + row, min(1.0, tt / 0.6 + 0.3))
        pts = [(96 + i, y0 + yy) for i, yy in enumerate(ys)]
        dr.line(pts, fill=col, width=2)
    if gap:
        g0, g1 = gap
        span = max(0.01, t1 - t0)
        x0 = 96 + int((g0 - t0) / span * (W - 192))
        x1 = 96 + int((g1 - t0) / span * (W - 192))
        dr.rectangle([x0, int(H * 0.36), x1, int(H * 0.64)], outline=(230, 90, 70), width=3)
        if title:
            lay = C.text_layer([title.upper()], "head_l", 30, (230, 120, 100), (x0 + x1) / 2, int(H * 0.64) + 44, "ms", 0.10)
            canvas = C.over(canvas, lay).convert("RGB")
    lay2 = C.text_layer(["СВЕРКА ДОРОЖЕК ПО СЕКУНДАМ"], "head_l", 32, (150, 190, 185), 96, int(H * 0.24), "ls", 0.10)
    canvas = C.over(canvas, lay2).convert("RGB")
    return _show(tt, d, t, canvas, "golos", corner=None)


def sh_pechat(tt, d, t, bg, text, year=None, **kw):
    bgimg = CM.Kn.shade(_bg(dict(bg=bg), tt, d), top=H, bottom=H)
    flash = max(0.0, 0.16 - tt) / 0.16
    lay = C.text_layer([text.upper()], "head", 56, (255, 140, 110), W / 2, H * 0.52, "ms", 0.06)
    canvas = C.over(bgimg, lay).convert("RGB")
    if flash > 0:
        a = np.asarray(canvas, np.float32) + flash * 160
        canvas = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    if year:
        lay2 = C.text_layer([str(year)], "head_l", 32, (200, 200, 205), W / 2, H * 0.52 + 60, "ms", 0.10)
        canvas = C.over(canvas, lay2).convert("RGB")
    return _show(tt, d, t, canvas, "pechat", corner=None)


SHOT = {"vid": sh_vid, "doc": sh_doc, "title": sh_title, "word": sh_word, "number": sh_number,
        "karta_ua": sh_karta_ua, "narost": sh_narost, "golos_dorozhka": sh_golos_dorozhka, "pechat": sh_pechat}

if __name__ == "__main__":
    CM.install_shot(SHOT)
    CM.run_variant("NECHAY_VAR_08")
