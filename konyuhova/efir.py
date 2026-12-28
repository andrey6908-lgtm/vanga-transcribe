#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«ЭФИР» (28.12.2026) — модуль эфирного оформления «Конюховой». Закон — ЭФИР.md, задание — ДВИЖОК-2.md.
8 разрешённых наложений (lower_third/title/quote/doc/map/wave/stamp/caption, подключаются в
shot.OVERLAY), пять «карточных» баз (doc/map/quote/title/wave — сами себе кадр, без видео под
собой, вызываются из shot.render_base через render_card_base), новые движения базы (parallax/
freeze/pan_up/rewind_plain/cuts — реализованы прямо в shot.render_base, см. shot.py) и грейд
modern/film (apply_grade — вызывается из shot.render_base для типов video/photo).

Белый список наложений — гейт в gates.py (ALLOWED_OVERLAYS); здесь ничего не проверяем, только
рисуем. Шрифты — только engine/fonts (core.font: head/head_r/head_l — Oswald, serif* — PTSerif,
arimo/arimo_b — Arimo, sans_b — Arimo-Bold, black — ArialBlack)."""
import os
import re
import math
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import shot as S
import core as C
import karta as K
from core import W, H, SS

# ─────────────────────────────────────────────────────────── ГРЕЙД (ЭФИР §4 / ДВИЖОК-2 §3)
_FILM_MARK_RE = re.compile(r"АРХИВ|ПЛЁНКА|ЗАПИСЬ\s*\d{4}", re.IGNORECASE)
_YEAR_RE = re.compile(r"(1[6-9]\d{2}|20\d{2})")


def _frame_overlay_texts(frame):
    out = []
    for ov in (frame.get("overlays", []) if frame else []):
        for k in ("text", "title"):
            v = ov.get(k)
            if v:
                out.append(str(v))
    return out


def apply_grade(img, base, frame, t=0.0):
    """вызывается из shot.render_base для КАЖДОГО кадра video/photo. grade='modern' (по умолчанию)
    или 'film' — явно полем base['grade'], иначе авто по штампам АРХИВ/ПЛЁНКА/год на этом же кадре
    (ЭФИР §4: «год берётся из stamp/источника; строки с «АРХИВ»/«ПЛЁНКА»/1941/1980 → film»)."""
    grade = base.get("grade")
    joined = " ".join(_frame_overlay_texts(frame))
    if grade is None:
        grade = "film" if _FILM_MARK_RE.search(joined) else "modern"
    if grade == "film":
        m = _YEAR_RE.search(joined)
        year = int(m.group(1)) if m else None
        out = _grade_film(img, t, year)
    else:
        out = _grade_modern(img)
    if base.get("letterbox"):
        out = _letterbox(out)
    return out


def _grade_modern(img):
    """контраст +8%, насыщенность −10%, тени чуть синее, света чуть теплее."""
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    a = (a - 0.5) * 1.08 + 0.5
    lum = (a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114)[..., None]
    a = lum + (a - lum) * 0.90
    shadow = np.clip(1.0 - lum, 0.0, 1.0)
    highlight = np.clip(lum, 0.0, 1.0)
    a[..., 2:3] += 0.035 * shadow
    a[..., 0:1] += 0.030 * highlight
    return Image.fromarray((np.clip(a, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB")


def _grade_film(img, t, year=None):
    """зерно 2.5% люма (крупное), виньетка 18%, чуть ниже контраст, тёплый/холодный сдвиг по году —
    до 1960 сепия ~12%, 1960-89 холодный (переиспользуем core.film_look, k=0.55 — он сам даёт зерно+
    виньетку+царапины+мерцание; k меньше 1.0, чтобы не было ПЕРЕбора поверх собственного грейда)."""
    out = C.film_look(img, t, k=0.55, scratches=True)
    a = np.asarray(out.convert("RGB"), np.float32)
    if year is not None:
        if year < 1960:
            a[..., 0] += 11; a[..., 1] += 4; a[..., 2] -= 15
        elif year < 1990:
            a[..., 2] += 9; a[..., 0] -= 4
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _letterbox(img):
    """чёрные поля 2.35:1 на ключевых архивных планах (флаг base['letterbox'])."""
    bar = max(0, int(round((H - W / 2.35) / 2)))
    if bar <= 0:
        return img
    im = img.copy()
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, bar], fill=(0, 0, 0))
    d.rectangle([0, H - bar, W, H], fill=(0, 0, 0))
    return im


# ─────────────────────────────────────────────────────────── PARALLAX (фото, 2.5D)
def parallax_photo(im, t, dur, cy0=0.33):
    """2.5D без разделения фона/переднего плана: два Ken-Burns с разным зумом (фон 1.06, центр 1.02),
    сведённые вертикальным градиентом-маской (ЭФИР §4 / ДВИЖОК-2 §3)."""
    tt = min(t, max(dur, 0.1))
    bg = C.kb(im, tt, zoom=0.06 / max(dur, 0.1), cx=0.5, cy=cy0)
    fg = C.kb(im, tt, zoom=0.02 / max(dur, 0.1), cx=0.5, cy=cy0)
    grad = np.tile(np.linspace(0, 255, H, dtype=np.uint8)[:, None], (1, W))
    mask = Image.fromarray(grad, "L")
    return Image.composite(fg, bg, mask)


# ─────────────────────────────────────────────────────────── карточные базы (doc/map/quote/title/wave)
def _dark_surface(seed=7):
    """тёмная поверхность (40,42,46) с виньеткой — «стол», на котором лежат doc/quote/title/wave,
    когда под ними нет живого видео (ДВИЖОК-2 §2 «doc»). Поднято с (28,28,30) координатором 28.12
    (пробы блоков 2-4-6 показали «почти чёрные» doc/title-плашки на гейте яркости)."""
    im = Image.new("RGB", (W, H), (40, 42, 46))
    n = C.noise(W, H, seed=seed, scale=1.0)
    im = Image.blend(im, n.convert("RGB"), 0.02)
    return C.vignette(im, 0.45)


def render_card_base(typ, base, t, dur, frame):
    if typ == "map":
        return render_map(base, t, dur)
    if typ == "title" and base.get("bg"):
        # координатор 28.12 (п.7): под титром — затемнённая хроника, не пустой чёрный
        bg_img = S.render_base(dict(base["bg"]), t, dur, frame)
        bg_img = C.fade(bg_img, 1 - 0.45)   # координатор 28.12: затемнение до 45%, не 65% (был «почти чёрный» на пробе)
        bg_img = C.ensure_min_brightness(bg_img)   # координатор 28.12 (G028 «СНЫ»): база и так тёмная — поднять, не полагаться на фикс. dim
        lay = title_layer(base, t, dur)
        out = bg_img.convert("RGBA")
        if lay is not None:
            out = C.over(out, lay)
        return out.convert("RGB")
    bg = _dark_surface()
    if typ == "doc":
        lay = doc_layer(base, t, dur)
    elif typ == "quote":
        lay = quote_layer(base, t, dur, frame)
    elif typ == "title":
        lay = title_layer(base, t, dur)
    elif typ == "wave":
        lay = wave_layer(base, t, dur, frame)
    else:
        lay = None
    out = bg.convert("RGBA")
    if lay is not None:
        out = C.over(out, lay)
    return out.convert("RGB")


def _measure(text, kind, px):
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    return probe.textlength(text, font=C.font(kind, px))


def _fit_lines(lines, kind, max_w, start_px, min_px, step=2):
    """координатор 28.12 (00:25, «БЕЛОРУССКАЯ ВАНГА» вылезла за край кадра): уменьшаем размер шрифта,
    пока САМАЯ ДЛИННАЯ строка не влезет в max_w, не ниже min_px; если не влезает даже на min_px и
    строка всего одна — переносим на две по ближайшему к середине пробелу."""
    px = start_px
    while px > min_px and max(_measure(ln, kind, px) for ln in lines) > max_w:
        px -= step
    px = max(px, min_px)
    if len(lines) == 1 and _measure(lines[0], kind, px) > max_w:
        words = lines[0].split(" ")
        if len(words) > 1:
            best = None
            for i in range(1, len(words)):
                l1, l2 = " ".join(words[:i]), " ".join(words[i:])
                wmax = max(_measure(l1, kind, px), _measure(l2, kind, px))
                if best is None or wmax < best[0]:
                    best = (wmax, [l1, l2])
            if best:
                lines = best[1]
    return lines, px


# ─────────────────────────────────────────────────────────── TITLE (ЭФИР §2 / ДВИЖОК-2 §2)
def title_layer(spec, t, dur):
    anim = spec.get("anim", "naezd")
    if anim == "scroll":
        return _title_scroll(spec, t, dur)
    raw_lines = [ln.upper() for ln in str(spec.get("text", "")).split("\n") if ln][:2]
    if not raw_lines:
        return None
    # координатор 28.12: автоподгон размера, строка ≤1600 px, минимум 56 px, перенос на 2 строки
    lines, px = _fit_lines(raw_lines, "head", 1600, 112, 56)
    sub = spec.get("sub")
    k_in = 1.0 if anim == "fade" else C.clamp(t / 0.4)
    k_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
    a = min(k_in, k_out)
    if a <= 0:
        return None
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = C.font("head", px)
    y0 = H * 0.40
    total_chars = sum(len(ln) for ln in lines)
    nshow = total_chars if anim == "fade" else int(C.clamp(t / 0.4) * total_chars)
    shown = 0
    for i, ln in enumerate(lines):
        remaining = max(0, nshow - shown)
        part = ln[:remaining]
        shown += len(ln)
        C.tracked(d, W / 2, y0 + i * px * 1.15, part, f, C.WHITE + (int(255 * a),), 0.06, "ms")
    if sub:
        subf = C.font("arimo", 36)
        yy = y0 + len(lines) * px * 1.15 + 24
        C.tracked(d, W / 2, yy, sub.upper(), subf, C.GREY + (int(220 * a),), 0.10, "ms")
    scale = 1.03 - 0.03 * C.clamp(t / max(dur, 0.1))
    if abs(scale - 1.0) > 0.001:
        nw, nh = int(W * scale), int(H * scale)
        big = im.resize((nw, nh), Image.LANCZOS)
        x0, y0c = (nw - W) // 2, (nh - H) // 2
        im = big.crop((x0, y0c, x0 + W, y0c + H))
    return im


def _title_scroll(spec, t, dur):
    """титры источников — две колонки, снизу вверх (бывший ov_credits, теперь часть title)."""
    items = spec.get("items") or [ln for ln in str(spec.get("text", "")).split("\n") if ln.strip()]
    if not items:
        return None
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = C.font("arimo", 30)
    half = (len(items) + 1) // 2
    col_l, col_r = items[:half], items[half:]
    step = 58.0
    total = max(len(col_l), len(col_r)) * step
    frac = C.clamp(t / max(dur, 0.1))
    y = (H + 40) - frac * (total + H + 80)
    for cx, col in ((W * 0.30, col_l), (W * 0.70, col_r)):
        for i, ln in enumerate(col):
            yy = y + i * step
            if -step < yy < H + step:
                for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    C.tracked(d, cx + ox, yy + oy, ln, f, (10, 10, 12, 190), 0.04, "ms")
                C.tracked(d, cx, yy, ln, f, C.WHITE + (220,), 0.04, "ms")
    return im


def ov_title(ov, t, dur, frame):
    return title_layer(ov, t, dur)


# ─────────────────────────────────────────────────────────── QUOTE (главный приём фильма)
QUOTE_PX = 80
QUOTE_LINE_H = QUOTE_PX * 1.25
QUOTE_MARGIN = 200


def quote_layer(spec, t, dur, frame=None):
    """координатор 28.12 (перепроба блока 0, п.1): PTSerif-Bold 80px, межстрочный 1,25, отступ 200px,
    подпись 34px; появление ПО СЛОВАМ — либо по настоящему пословному таймингу врезки (spec['words'],
    когда build_rask2.py его соберёт из golosa.json[n]['words'] — на 28.12 это поле везде пустое,
    whisper-пас ещё не делан, см. vrezki_words.py), либо, за неимением реальных данных, равномерно
    синтетическим тайпингом по длине слова на весь dur кадра — вместо старого «вся строка разом»."""
    words = spec.get("words")
    lines_in = spec.get("lines")
    lines_seq = spec.get("lines_seq")
    sign = spec.get("sign")
    f = C.font("serif_b", QUOTE_PX)
    signf = C.font("arimo", 34)
    maxw = W - 2 * QUOTE_MARGIN
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if lines_seq:
        # координатор 28.12 (71/3): «A» / «B» — ДВЕ строки ПО ОЧЕРЕДИ, не слитно словами.
        return _quote_sequence(lines_seq, t, dur)
    if not words and not lines_in:
        return None
    if not words and not sign:
        # координатор 28.12 (типографская карточка-вердикт): без подписи — текст появляется
        # ЦЕЛИКОМ с мягким входом 0,4 с, без пословного тайминга (не «вся строка разом» по буквам).
        full_text = "«" + " ".join(str(l) for l in lines_in if l) + "»"
        wrapped = C.wrap(full_text, "serif_b", QUOTE_PX, maxw, track=0.0)
        n_lines = len(wrapped)
        if n_lines == 0:
            return None
        y0 = H * 0.5 - (n_lines * QUOTE_LINE_H) / 2
        k_in = C.clamp(t / 0.4)
        k_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
        a = min(k_in, k_out)
        if a <= 0:
            return None
        for li, wline in enumerate(wrapped):
            C.tracked(d, W / 2, y0 + li * QUOTE_LINE_H, wline, f, C.WHITE + (int(255 * a),), 0.0, "ms")
        return im
    if words:
        toks = [(str(w["text"]), float(w.get("t0", 0.0))) for w in words]
    else:
        lines_in = [str(l) for l in (lines_in or []) if l]
        if not lines_in:
            return None
        full = "«" + " ".join(lines_in) + "»"
        raw_toks = full.split(" ")
        weights = [max(1, len(w)) for w in raw_toks]
        total_w = sum(weights)
        acc = 0.0
        toks = []
        for w, wt in zip(raw_toks, weights):
            toks.append((w, dur * (acc / total_w) * 0.85))
            acc += wt
    full_text = " ".join(tok for tok, _ in toks)
    wrapped = C.wrap(full_text, "serif_b", QUOTE_PX, maxw, track=0.0)
    n_lines = len(wrapped)
    if n_lines == 0:
        return None
    y0 = H * 0.5 - (n_lines * QUOTE_LINE_H) / 2
    idx = 0
    for li, wline in enumerate(wrapped):
        shown_words = []
        for w in wline.split(" "):
            if idx < len(toks) and t + 1e-6 >= toks[idx][1]:
                shown_words.append(w)
            idx += 1
        if shown_words:
            C.tracked(d, W / 2, y0 + li * QUOTE_LINE_H, " ".join(shown_words), f, C.WHITE + (255,), 0.0, "ms")
    if sign:
        ky = C.clamp((t - max(dur - 1.0, 0.3)) / 0.4)
        C.tracked(d, W / 2, y0 + n_lines * QUOTE_LINE_H + 54, sign, signf, (200, 200, 200, int(255 * ky)), 0.04, "ms")
    return im


def _quote_sequence(lines_seq, t, dur):
    """координатор 28.12 (строка 71/3): «A» / «B» — ДВЕ строки ПО ОЧЕРЕДИ на один кадр (не вместе,
    не пословно) — каждая получает свою долю dur, мягкий вход/выход 0,3 с."""
    lines_seq = [str(l) for l in lines_seq if l]
    if not lines_seq:
        return None
    f = C.font("serif_b", QUOTE_PX)
    maxw = W - 2 * QUOTE_MARGIN
    half = max(0.1, dur / len(lines_seq))
    idx = min(len(lines_seq) - 1, int(t / half))
    local_t = t - idx * half
    text = "«" + lines_seq[idx] + "»"
    wrapped = C.wrap(text, "serif_b", QUOTE_PX, maxw, track=0.0)
    n_lines = len(wrapped)
    if n_lines == 0:
        return None
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y0 = H * 0.5 - (n_lines * QUOTE_LINE_H) / 2
    k_in = C.clamp(local_t / 0.3)
    k_out = C.clamp((half - local_t) / 0.3) if half > 0.3 else 1.0
    a = min(k_in, k_out)
    if a <= 0:
        return None
    for li, wline in enumerate(wrapped):
        C.tracked(d, W / 2, y0 + li * QUOTE_LINE_H, wline, f, C.WHITE + (int(255 * a),), 0.0, "ms")
    return im


def ov_quote(ov, t, dur, frame):
    return quote_layer(ov, t, dur, frame)


# ─────────────────────────────────────────────────────────── DOC (документ/страница/заголовок сайта)
def _autodetect_text_band(img):
    """координатор 28.12 (п.5): без crop_box — ищем самый крупный текстовый блок. Первая попытка
    (горизонтальная проекция ТЁМНЫХ пикселей) ловила сплошной чёрный плеер/рекламный блок — он темнее
    любой строки текста, но у него нет текстуры. Берём энергию ГОРИЗОНТАЛЬНЫХ ПЕРЕПАДОВ яркости по
    строке (|gx|) вместо средней тьмы: ровная заливка (чёрный плеер, логотип) даёт низкий edge-score,
    настоящая строка текста (много границ букв) — высокий. Возвращает доли (x0,y0,x1,y1)."""
    gray = np.asarray(img.convert("L"), dtype=np.float32)
    h, w = gray.shape
    gx = np.abs(np.diff(gray, axis=1))
    row_edge = gx.sum(axis=1)
    k = max(3, h // 70)
    kernel = np.ones(k) / k
    smoothed = np.convolve(row_edge, kernel, mode="same")
    peak = int(np.argmax(smoothed))
    thresh = smoothed[peak] * 0.5
    top, bot = peak, peak
    while top > 0 and smoothed[top - 1] >= thresh:
        top -= 1
    while bot < h - 1 and smoothed[bot + 1] >= thresh:
        bot += 1
    col_edge = gx[top:bot + 1].sum(axis=0) if bot > top else np.zeros(w - 1)
    peak_c = float(col_edge.max()) if col_edge.size else 0.0
    cols = np.where(col_edge >= peak_c * 0.08)[0] if peak_c > 0 else np.array([])
    x0, x1 = (int(cols.min()), int(cols.max())) if len(cols) else (0, w)
    pad_y = max(4, int((bot - top) * 1.4))
    y0b, y1b = max(0, top - pad_y), min(h, bot + pad_y + 1)
    pad_x = max(4, int((x1 - x0) * 0.06))
    x0b, x1b = max(0, x0 - pad_x), min(w, x1 + pad_x)
    return (x0b / w, y0b / h, x1b / w, y1b / h)


def doc_layer(spec, t, dur):
    file_ = spec.get("file")
    hl = spec.get("highlight")
    if file_:
        full = C.foto(file_)
        crop_box = spec.get("crop_box")
        if crop_box:
            iw, ih = full.size
            bx0, by0, bx1, by1 = crop_box
            region = full.crop((int(bx0 * iw), int(by0 * ih), int(bx1 * iw), int(by1 * ih)))
        else:
            iw, ih = full.size
            top = int(ih * 0.10)   # рамка браузера — верх 10%
            stripped = full.crop((0, top, iw, ih))
            sw, sh = stripped.size
            bx0, by0, bx1, by1 = _autodetect_text_band(stripped)
            region = stripped.crop((int(bx0 * sw), int(by0 * sh), int(bx1 * sw), int(by1 * sh)))
        # координатор 28.12 (п.2 повторной правки): зум — чтобы строка заголовка заняла ≥65% ШИРИНЫ
        # КАДРА (не листа) — лист при этом может выходить за края кадра, это нормально («камера
        # наехала на документ»). Поэтому сам лист здесь НЕ фиксированного размера 0.56W — он подгоняется
        # под уже отмасштабированную строку + отступы, а не наоборот.
        rw, rh = region.size
        scale = (W * 0.65) / max(1, rw)
        nw, nh = max(1, int(rw * scale)), max(1, int(rh * scale))
        scan = region.resize((nw, nh), Image.LANCZOS)
        pad_x, pad_top, pad_bot = 50, 50, 140
        cw, ch = nw + pad_x * 2, nh + pad_top + pad_bot
        card = Image.new("RGB", (cw, ch), (225, 219, 203))
        cd = ImageDraw.Draw(card)
        card.paste(scan, (pad_x, pad_top))
        if hl:
            hf = C.font("serif_b", 34)
            hw = cd.textlength(hl[:70], font=hf)
            mk_y0, mk_y1 = ch - 108, ch - 64
            cd.rectangle([40, mk_y0, 50 + hw, mk_y1], fill=(255, 221, 64))
            cd.text((46, ch - 100), hl[:70], font=hf, fill=(140, 20, 16))
            # координатор: подчёркивание 8px красным, рисуется за 0,5с
            k = C.clamp((t - 1.2) / 0.5)
            cd.line([(46, ch - 56), (46 + min(cw - 90, hw * k), ch - 56)], fill=C.RED, width=8)
        if spec.get("sub"):
            subf = C.font("arimo", 26)
            for i, sl in enumerate(C.wrap(spec["sub"], "arimo", 26, cw - 90)[:2]):
                cd.text((45, ch - 44 + i * 28), sl, font=subf, fill=(90, 86, 78))
    else:
        # координатор 28.12 (повторная правка, п.1): карточка 70% кадра, первая строка Arimo-Bold
        # 76px, остальные Arimo 60px, межстрочный 1,4, по центру ВСЕГДА (даже 1-2 строки — крупно
        # и по центру, не мелко в углу).
        cw, ch = int(W * 0.70), int(H * 0.70)
        card = Image.new("RGB", (cw, ch), (225, 219, 203))
        cd = ImageDraw.Draw(card)
        lines = spec.get("text_lines") or [l for l in str(spec.get("text", "")).split("\n") if l]
        f0, f1 = C.font("arimo_b", 76), C.font("arimo", 60)
        line_hs = [76 * 1.4] + [60 * 1.4] * max(0, len(lines) - 1)
        total_h = sum(line_hs[:len(lines)])
        y = (ch - total_h) / 2
        for i, ln in enumerate(lines[:7]):
            fnt = f0 if i == 0 else f1
            probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
            tw = probe.textlength(ln, font=fnt)
            cd.text(((cw - tw) / 2, y), ln, font=fnt, fill=(30, 28, 26))
            y += line_hs[i]
    card = card.rotate(-1.5, expand=True, resample=Image.BICUBIC, fillcolor=(28, 28, 30))
    sc = 1.00 + 0.08 * C.clamp(t / max(dur, 0.1))
    cw2, ch2 = max(1, int(card.size[0] * sc)), max(1, int(card.size[1] * sc))
    card = card.resize((cw2, ch2), Image.LANCZOS)
    # координатор 28.12 (п.4): тень глубже — смещение (0,24), блюр 60, альфа 60%
    shadow, pad = C.shadow_box(card.size, blur=60, a=153)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = (W - cw2) // 2, (H - ch2) // 2
    k_in = C.clamp(t / 0.45)
    shadow.putalpha(Image.eval(shadow.split()[3], lambda v: int(v * k_in)))
    im.alpha_composite(shadow.convert("RGBA"), (x0 - pad, y0 - pad + 24))
    cardc = card.convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k_in * 3)))
    im.alpha_composite(cardc, (x0, y0))
    return im


def ov_doc(ov, t, dur, frame):
    return doc_layer(ov, t, dur)


# ─────────────────────────────────────────────────────────── MAP (карта эфирного вида)
def _map_bg(okno):
    """подложка (18,22,28), суша (52,56,62), границы (120,124,130) 2px, лёгкий рельеф — палитра ровно
    по правке координатора 28.12 (п.3; НЕ палитра военной карты Украины из karta.base — та красит
    иначе и мультяшнее)."""
    w, h, s = W, H, 2
    im = Image.new("RGB", (w * s, h * s), (18, 22, 28))
    d = ImageDraw.Draw(im)
    o = K.Okno(okno.lon, okno.lat, w, h)
    for ft in K.feats():
        for ring in K.rings(ft):
            pts = o.pts(ring, s)
            if len(pts) > 2:
                d.polygon(pts, fill=(52, 56, 62))
    for ft in K.feats():
        for ring in K.rings(ft):
            pts = o.pts(ring, s)
            if len(pts) > 2:
                d.line(pts + [pts[0]], fill=(120, 124, 130), width=2 * s)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    mask = (a[:, :, 0] > 30).astype(np.float32)
    sh = K._relief(w, h, seed=11)
    a += (sh * mask)[:, :, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return C.vignette(im, 0.30)


# координатор 28.12 (п.3): заливка/подпись страны — по умолчанию алая (168,22,32) 40% + свечение
# 24px для «горячей» страны и светлая (235,235,235) 18% без свечения для остальных (не мультяшный
# жёлтый); build_rask2.py может переопределить через item['color']/item['fill_a']/item['glow_px'].
_MAP_HOT_DEFAULT = {"color": (168, 22, 32), "fill_a": 102, "glow_px": 24, "glow": True}
_MAP_COLD_DEFAULT = {"color": (235, 235, 235), "fill_a": 46, "glow_px": 0, "glow": False}


def render_map(base, t, dur):
    win_key = base.get("center", "belarus_ukraine")
    win = K.WINDOWS.get(win_key, K.UA)
    okno = K.Okno(lon=win.lon, lat=win.lat, w=W, h=H)
    out = _map_bg(okno).convert("RGBA")
    hi = base.get("highlight")
    if hi:
        items = hi if isinstance(hi, list) else [hi]
        probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        labf = C.font("arimo", 40)
        for i, it in enumerate(items):
            d = it if isinstance(it, dict) else {"name": it}
            nm = d.get("name")
            if not nm:
                continue
            defaults = _MAP_HOT_DEFAULT if i == 0 else _MAP_COLD_DEFAULT
            col = tuple(d.get("color", defaults["color"]))
            fill_a = int(d.get("fill_a", defaults["fill_a"]))
            glow_px = int(d.get("glow_px", defaults["glow_px"]))
            lay = K.country_layer(nm, color=col, fill_a=fill_a, k=C.clamp(t / 0.8), okno=okno,
                                   glow=glow_px > 0, glow_px=max(1, glow_px))
            out = Image.alpha_composite(out, lay)
            label = d.get("label")
            if label:
                cen = K.country_centroid(nm, okno)
                if cen:
                    cx, cy = cen
                    dd = ImageDraw.Draw(out)
                    a = int(255 * 0.85 * C.clamp(t / 0.8))
                    tw = probe.textlength(label, font=labf)
                    dd.text((cx - tw / 2, cy - 20), label, font=labf, fill=C.WHITE + (a,))
    route = base.get("route")
    if route:
        pts = [K.CITIES[p] if isinstance(p, str) else (p["lon"], p["lat"]) for p in route]
        lay = K.line_layer(pts, k=C.clamp(t / 1.2), okno=okno, color=C.WHITE, width=5, head=True)
        out = Image.alpha_composite(out, lay)
    cities = base.get("cities") or (route if route else None)
    if cities:
        names = [c if isinstance(c, str) else c.get("name") for c in cities]
        names = [n for n in names if n in K.CITIES]
        if names:
            lay = K.city_layer(names, k=C.clamp(t / 0.5), okno=okno, px=34, color=C.WHITE)
            out = Image.alpha_composite(out, lay)
    return out.convert("RGB")


def ov_map(ov, t, dur, frame):
    """инсет-вариант (ДВИЖОК-2 §2) — на деле в РАСКАДРОВКА-2.tsv map всегда база (своя подложка),
    инсета ни разу не нужно; оставлено для полноты белого списка, рисует ту же карту на полный кадр."""
    return render_map(ov, t, dur).convert("RGBA")


# ─────────────────────────────────────────────────────────── WAVE (осциллограмма/спектрограмма)
_ENV_CACHE2 = {}


def _read_env(path, start, dur_):
    key = (path, round(start, 2), round(dur_, 2))
    if key in _ENV_CACHE2:
        return _ENV_CACHE2[key]
    env = np.zeros(1, np.float32)
    if path and os.path.exists(path):
        cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % start, "-t", "%.3f" % max(0.05, dur_),
               "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
        try:
            raw = subprocess.run(cmd, capture_output=True).stdout
            a = np.abs(np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0)
            n = 8000 // 50
            m = max(1, len(a) // n)
            if m and len(a) >= n:
                env = a[:m * n].reshape(m, n).max(axis=1)
        except Exception:
            pass
    _ENV_CACHE2[key] = env
    return env


def _spectrogram_img(path, start, dur_, w, h):
    """STFT численно (numpy, без сторонних либ) — 256 полос, серый→белый (ЭФИР §2 «wave»)."""
    a = np.zeros(1600, np.float32)
    if path and os.path.exists(path):
        cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % start, "-t", "%.3f" % max(0.05, dur_),
               "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        try:
            raw = subprocess.run(cmd, capture_output=True).stdout
            a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
        except Exception:
            pass
    nwin, nband = 512, 256
    if len(a) < nwin:
        a = np.pad(a, (0, nwin - len(a)))
    hop = max(1, len(a) // max(1, w))
    win = np.hanning(nwin)
    cols = []
    for i in range(w):
        st = i * hop
        seg = a[st:st + nwin]
        if len(seg) < nwin:
            seg = np.pad(seg, (0, nwin - len(seg)))
        spec = np.abs(np.fft.rfft(seg * win))[:nband]
        cols.append(spec)
    m = np.array(cols).T
    m = np.log1p(m)
    peak = float(m.max()) if m.size else 0.0
    m = m / peak if peak > 1e-6 else m
    img = np.flipud((m * 255).astype(np.uint8))
    return Image.fromarray(img, "L").resize((w, h), Image.BILINEAR)


WAVE_GREY = (200, 200, 200)
WAVE_PANEL_BG = (14, 16, 20)
WAVE_GRID = (30, 32, 36)


def wave_layer(spec, t, dur, frame=None):
    """координатор 28.12 (п.6): обе дорожки светло-серые (не красная/синяя), метка красная 3px,
    подписи Oswald 44px, дорожки выше (220px), тёмная панель с сеткой под ними."""
    tracks = spec.get("tracks") or []
    if not tracks:
        return None
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n_tr = len(tracks)
    band_h = 220
    y0_base = H / 2 - (n_tr * band_h) / 2
    x0, x1 = 240, W - 240
    pad = 40
    panel = [x0 - pad, y0_base - pad, x1 + pad, y0_base + n_tr * band_h + pad]
    d.rectangle(panel, fill=WAVE_PANEL_BG + (235,))
    for gx in range(int(panel[0]), int(panel[2]), 110):
        d.line([(gx, panel[1]), (gx, panel[3])], fill=WAVE_GRID + (255,), width=1)
    for gy in range(int(panel[1]), int(panel[3]), 60):
        d.line([(panel[0], gy), (panel[2], gy)], fill=WAVE_GRID + (255,), width=1)
    frac = C.clamp(t / max(dur, 0.1))
    marker_x = x0 + (x1 - x0) * frac
    for ti, tr in enumerate(tracks):
        label = str(tr.get("label", "?")).upper()
        file_ = tr.get("file")
        path = S.apath("clips", file_) if file_ else None
        s_ = float(tr.get("s", 0.0))
        e_ = float(tr.get("e", s_ + max(dur, 0.1)))
        yc = y0_base + ti * band_h + band_h / 2
        hmax = band_h * 0.38
        f = C.font("head", 44)
        C.tracked(d, x0 - 20, yc - band_h * 0.30, label, f, C.WHITE + (220,), 0.06, "ls")
        d.line([(x0, yc), (x1, yc)], fill=WAVE_GREY + (70,), width=1)
        if tr.get("spectrogram"):
            simg = _spectrogram_img(path, s_, e_ - s_, int(x1 - x0), int(hmax * 2))
            rgb = Image.merge("RGBA", (simg, simg, simg, Image.new("L", simg.size, 200)))
            im.alpha_composite(rgb, (int(x0), int(yc - hmax)))
        else:
            env = _read_env(path, s_, e_ - s_)
            step = max(1, len(env) // 220)
            for j in range(0, len(env), step):
                v = float(env[j])
                px = x0 + (x1 - x0) * j / max(1, len(env) - 1)
                hh = max(1.5, (0.12 + 0.88 * v) * hmax)
                a_fade = 1.0 if px <= marker_x else 0.25
                d.rectangle([px - 1.6, yc - hh, px + 1.6, yc + hh], fill=WAVE_GREY + (int(230 * a_fade),))
    d.line([(marker_x, panel[1]), (marker_x, panel[3])], fill=(220, 30, 26, 235), width=3)
    return im


def ov_wave(ov, t, dur, frame):
    return wave_layer(ov, t, dur, frame)


# ─────────────────────────────────────────────────────────── LOWER_THIRD / CAPTION (CNN/НТВ-«шапка»)
def _chrome_block(bw, bh, a, grad_frac=0.6, bg_alpha=0.75, stripe_w=10):
    """общая «подложка» lower_third/caption: градиент слева-направо чёрный (bg_alpha)→0% в пределах
    grad_frac ширины (дальше прозрачно), красная полоса stripe_w px — координатор 28.12 (п.2):
    «сейчас еле видно» — подложка плотнее (0,70→0,75) и падает круче (на 60% ширины, не на всю)."""
    xs = np.arange(bw)
    frac = np.clip(xs / max(1, bw * grad_frac), 0, 1)
    row = (255 * bg_alpha * (1 - frac) * a).astype(np.uint8)
    base_black = np.zeros((bh, bw, 4), np.uint8)
    base_black[:, :, 0:3] = 6
    base_black[:, :, 3] = np.tile(row, (bh, 1))
    im = Image.fromarray(base_black, "RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, stripe_w, bh], fill=C.RED + (int(255 * a),))
    return im


def ov_lower_third(ov, t, dur, frame):
    """координатор 28.12 (правка #2): имя Oswald-Bold 68px на ПЕРВОЙ строке, подстрока Arimo 34px на
    ОТДЕЛЬНОЙ строке НИЖЕ (отступ 8px) — раньше подстрока рисовалась на y0+96, что было ВНУТРИ
    вертикального пятна самого имени (68px шрифт занимает примерно 78px по высоте от своего top-anchor
    y0+48 до ~y0+126) — отсюда «призрак сквозь имя». Высота подложки 150px (было 140 — не хватало
    места под обе строки с отступом)."""
    name = str(ov.get("name", ""))
    sub = ov.get("sub")
    k_in = C.out_cubic(C.clamp(t / 0.3))
    k_out = C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0
    a = min(1.0, k_out)
    if a <= 0 or not name:
        return None
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    # координатор 28.12: автоподгон размера, строка ≤1600 px, минимум 40 px, перенос на 2 строки
    name_lines, px = _fit_lines([name], "head", 1600, 68, 40)
    namef = C.font("head", px)
    tw = max(probe.textlength(ln, font=namef) for ln in name_lines)
    bw = int(min(1600, max(480, tw + 240)))
    line_h = int(px * 1.15)
    bh = 150 + (len(name_lines) - 1) * line_h
    x0 = S.SAFE_X + int((1 - k_in) * -260)
    y0 = H - 96 - bh
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(_chrome_block(bw, bh, a), (x0, y0))
    d = ImageDraw.Draw(im)
    name_top = y0 + 20
    for i, ln in enumerate(name_lines):
        d.text((x0 + 34, name_top + i * line_h), ln, font=namef, fill=C.WHITE + (int(255 * a),))
    if sub:
        subf = C.font("arimo", 34)
        name_bottom = name_top + len(name_lines) * line_h   # «la»-anchor: верх + полная высота строк(и)
        sub_top = name_bottom + 8
        d.text((x0 + 34, sub_top), str(sub), font=subf, fill=(220, 220, 220, int(230 * a)))
    return im


def ov_caption(ov, t, dur, frame):
    """как lower_third, но без «имени» — одна строка (ЭФИР §2 «caption — в стиле lower_third без
    имени»). Текст — явный ov['text'] или auto_caption(file) фото; имени файла никогда (28.12)."""
    text = ov.get("text")
    if not text and frame and frame.get("base", {}).get("type") == "photo":
        text = S.auto_caption(frame["base"]["file"])
    if not text or not str(text).strip():
        return None
    k_in = C.out_cubic(C.clamp(t / 0.3))
    k_out = C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0
    a = min(1.0, k_out)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    f = C.font("head_r", 36)
    tw = probe.textlength(str(text), font=f)
    bw = int(min(960, max(400, tw + 180)))
    bh = 96
    x0 = S.SAFE_X + int((1 - k_in) * -260)
    y0 = H - 96 - bh
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(_chrome_block(bw, bh, a), (x0, y0))
    d = ImageDraw.Draw(im)
    d.text((x0 + 30, y0 + 30), str(text), font=f, fill=C.WHITE + (int(255 * a),))
    return im


# ─────────────────────────────────────────────────────────── STAMP (угловая отметка)
def ov_stamp(ov, t, dur, frame):
    """координатор 28.12 (п.8): ТОЛЬКО верхний правый угол (у штампа, в отличие от lower_third, нет
    красной полосы — она признак нижней трети), 32px."""
    text = str(ov.get("text", "")).upper()
    if not text:
        return None
    k = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.2) if dur > 0.2 else 1.0)
    if k <= 0:
        return None
    x, y = W - S.SAFE_X - 10, S.SAFE_Y + 40
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = C.font("arimo", 32)
    a = int(255 * 0.85 * k)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = probe.textlength(text, font=f)
    tx = x - tw
    d.text((tx, y), text, font=f, fill=C.WHITE + (a,))
    d.line([(tx, y + 40), (tx + tw, y + 40)], fill=C.WHITE + (int(a * 0.6),), width=1)
    return im


# ─────────────────────────────────────────────────────────── регистрация (как shot_extra.py)
S.OVERLAY.update({
    "lower_third": ov_lower_third,
    "title": ov_title,
    "quote": ov_quote,
    "doc": ov_doc,
    "map": ov_map,
    "wave": ov_wave,
    "stamp": ov_stamp,
    "caption": ov_caption,
})
