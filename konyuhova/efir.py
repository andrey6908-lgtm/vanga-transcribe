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
    """тёмная поверхность (28,28,30) с виньеткой — «стол», на котором лежат doc/quote/title/wave,
    когда под ними нет живого видео (ДВИЖОК-2 §2 «doc»)."""
    im = Image.new("RGB", (W, H), (28, 28, 30))
    n = C.noise(W, H, seed=seed, scale=1.0)
    im = Image.blend(im, n.convert("RGB"), 0.02)
    return C.vignette(im, 0.45)


def render_card_base(typ, base, t, dur, frame):
    if typ == "map":
        return render_map(base, t, dur)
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


# ─────────────────────────────────────────────────────────── TITLE (ЭФИР §2 / ДВИЖОК-2 §2)
def title_layer(spec, t, dur):
    anim = spec.get("anim", "naezd")
    if anim == "scroll":
        return _title_scroll(spec, t, dur)
    lines = [ln.upper() for ln in str(spec.get("text", "")).split("\n") if ln][:2]
    if not lines:
        return None
    sub = spec.get("sub")
    k_in = 1.0 if anim == "fade" else C.clamp(t / 0.4)
    k_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
    a = min(k_in, k_out)
    if a <= 0:
        return None
    px = 112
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
def quote_layer(spec, t, dur, frame=None):
    words = spec.get("words")
    lines = spec.get("lines")
    sign = spec.get("sign")
    f = C.font("serif", 64)
    signf = C.font("arimo", 30)
    margin = 160
    maxw = W - 2 * margin
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n_lines = 0
    if words:
        # пословный тайминг врезки (ЭФИР §2: «по строкам... или по пословному таймингу врезки, если
        # в кадре есть n»). words — [{"text":w,"t0":сек-ЛОКАЛЬНО-от-at}], собирает build_rask2.py из
        # golosa.json[n]["words"] — на 28.12 это поле у всех врезок ПУСТОЕ (whisper-пас ещё не делан,
        # см. vrezki_words.py), поэтому путь ниже сейчас не исполняется ни на одном кадре; оставлен
        # готовым — заполнится словами сам, без правки кода, когда results/words_*.json появятся.
        full = " ".join(w["text"] for w in words)
        acc = ""
        for w in words:
            if t + 1e-6 >= float(w.get("t0", 0.0)):
                acc = (acc + " " + w["text"]).strip()
        shown = acc if acc else ""
        wrapped = C.wrap("«" + shown + ("»" if shown == full else ""), "serif", 64, maxw) if shown else []
        total_wrapped = C.wrap("«" + full + "»", "serif", 64, maxw)
        n_lines = len(total_wrapped)
        y0 = H * 0.5 - (n_lines * 78) / 2
        for j, wl in enumerate(wrapped):
            C.tracked(d, W / 2, y0 + j * 78, wl, f, C.WHITE + (255,), 0.0, "ms")
    else:
        lines = [str(l) for l in (lines or []) if l]
        if not lines:
            return None
        quoted = list(lines)
        quoted[0] = "«" + quoted[0]
        quoted[-1] = quoted[-1] + "»"
        n_lines = len(quoted)
        y0 = H * 0.5 - (n_lines * 78) / 2
        for i, ln in enumerate(quoted):
            k = C.clamp((t - i * 0.9) / 0.35)
            if k <= 0:
                continue
            for wl in C.wrap(ln, "serif", 64, maxw):
                C.tracked(d, W / 2, y0 + i * 78, wl, f, C.WHITE + (int(255 * k),), 0.0, "ms")
    if sign and n_lines:
        ky = C.clamp((t - max(dur - 1.2, 0.3)) / 0.4)
        C.tracked(d, W / 2, y0 + n_lines * 78 + 50, sign, signf, (200, 200, 200, int(255 * ky)), 0.04, "ms")
    return im


def ov_quote(ov, t, dur, frame):
    return quote_layer(ov, t, dur, frame)


# ─────────────────────────────────────────────────────────── DOC (документ/страница/заголовок сайта)
def doc_layer(spec, t, dur):
    cw = int(W * 0.56)
    ch = int(cw * 440 / 640)
    card = Image.new("RGB", (cw, ch), (225, 219, 203))
    cd = ImageDraw.Draw(card)
    file_ = spec.get("file")
    if file_:
        full = C.foto(file_)
        iw, ih = full.size
        if spec.get("screenshot", True):
            top = int(ih * 0.10)   # рамка браузера — верх 10%
            full = full.crop((0, top, iw, ih))
        hl_y = spec.get("hl_y", 0.30)
        scan = C.kb(full, 1.0, 0.85, 0.5, hl_y, (cw - 50, ch - 140))
        card.paste(scan, (25, 25))
    else:
        f = C.font("arimo", 40)
        lines = spec.get("text_lines") or [l for l in str(spec.get("text", "")).split("\n") if l]
        for i, ln in enumerate(lines[:9]):
            cd.text((45, 36 + i * 52), ln, font=f, fill=(30, 28, 26))
    hl = spec.get("highlight")
    hw = 0
    if hl:
        hf = C.font("serif_b", 34)
        hw = cd.textlength(hl[:70], font=hf)
        mk_y0, mk_y1 = ch - 108, ch - 64
        cd.rectangle([40, mk_y0, 50 + hw, mk_y1], fill=(255, 221, 64))
        cd.text((46, ch - 100), hl[:70], font=hf, fill=(140, 20, 16))
        k = C.clamp((t - 1.2) / 0.5)
        cd.line([(46, ch - 60), (46 + min(cw - 90, hw * k), ch - 60)], fill=C.RED, width=4)
    if spec.get("sub"):
        subf = C.font("arimo", 26)
        for i, sl in enumerate(C.wrap(spec["sub"], "arimo", 26, cw - 90)[:2]):
            cd.text((45, ch - 44 + i * 28), sl, font=subf, fill=(90, 86, 78))
    card = card.rotate(-1.5, expand=True, resample=Image.BICUBIC, fillcolor=(28, 28, 30))
    sc = 1.00 + 0.08 * C.clamp(t / max(dur, 0.1))
    cw2, ch2 = max(1, int(card.size[0] * sc)), max(1, int(card.size[1] * sc))
    card = card.resize((cw2, ch2), Image.LANCZOS)
    shadow, pad = C.shadow_box(card.size, blur=24, a=170)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = (W - cw2) // 2, (H - ch2) // 2
    k_in = C.clamp(t / 0.45)
    shadow.putalpha(Image.eval(shadow.split()[3], lambda v: int(v * k_in)))
    im.alpha_composite(shadow.convert("RGBA"), (x0 - pad, y0 - pad))
    cardc = card.convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k_in * 3)))
    im.alpha_composite(cardc, (x0, y0))
    return im


def ov_doc(ov, t, dur, frame):
    return doc_layer(ov, t, dur)


# ─────────────────────────────────────────────────────────── MAP (карта эфирного вида)
def _map_bg(okno):
    """подложка (18,22,28), суша (44,48,54), границы (90,94,100) 2px, лёгкий рельеф — палитра ровно
    по ЭФИР §2 «map» (НЕ палитра военной карты Украины из karta.base — та красит по-другому)."""
    w, h, s = W, H, 2
    im = Image.new("RGB", (w * s, h * s), (18, 22, 28))
    d = ImageDraw.Draw(im)
    o = K.Okno(okno.lon, okno.lat, w, h)
    for ft in K.feats():
        for ring in K.rings(ft):
            pts = o.pts(ring, s)
            if len(pts) > 2:
                d.polygon(pts, fill=(44, 48, 54))
    for ft in K.feats():
        for ring in K.rings(ft):
            pts = o.pts(ring, s)
            if len(pts) > 2:
                d.line(pts + [pts[0]], fill=(90, 94, 100), width=2 * s)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    mask = (a[:, :, 0] > 30).astype(np.float32)
    sh = K._relief(w, h, seed=11)
    a += (sh * mask)[:, :, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return C.vignette(im, 0.30)


def render_map(base, t, dur):
    win_key = base.get("center", "belarus_ukraine")
    win = K.WINDOWS.get(win_key, K.UA)
    okno = K.Okno(lon=win.lon, lat=win.lat, w=W, h=H)
    out = _map_bg(okno).convert("RGBA")
    hi = base.get("highlight")
    if hi:
        items = hi if isinstance(hi, list) else [hi]
        for it in items:
            if isinstance(it, dict):
                nm, col = it.get("name"), tuple(it.get("color", C.RED))
            else:
                nm, col = it, C.RED
            if not nm:
                continue
            lay = K.country_layer(nm, color=col, fill_a=95, k=C.clamp(t / 0.8), okno=okno)
            out = Image.alpha_composite(out, lay)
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


def wave_layer(spec, t, dur, frame=None):
    tracks = spec.get("tracks") or []
    if not tracks:
        return None
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n_tr = len(tracks)
    band_h = 180
    y0_base = H / 2 - (n_tr * band_h) / 2
    x0, x1 = 240, W - 240
    frac = C.clamp(t / max(dur, 0.1))
    marker_x = x0 + (x1 - x0) * frac
    for ti, tr in enumerate(tracks):
        label = str(tr.get("label", "?")).upper()
        color = S.BLUE if tr.get("color") == "blue" else C.RED
        file_ = tr.get("file")
        path = S.apath("clips", file_) if file_ else None
        s_ = float(tr.get("s", 0.0))
        e_ = float(tr.get("e", s_ + max(dur, 0.1)))
        yc = y0_base + ti * band_h + band_h / 2
        hmax = band_h * 0.38
        f = C.font("head", 40)
        C.tracked(d, x0 - 20, yc - band_h * 0.30, label, f, C.WHITE + (220,), 0.06, "ls")
        d.line([(x0, yc), (x1, yc)], fill=color + (80,), width=1)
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
                d.rectangle([px - 1.6, yc - hh, px + 1.6, yc + hh], fill=color + (int(230 * a_fade),))
        d.line([(marker_x, yc - band_h * 0.42), (marker_x, yc + band_h * 0.42)], fill=C.WHITE + (200,), width=2)
    return im


def ov_wave(ov, t, dur, frame):
    return wave_layer(ov, t, dur, frame)


# ─────────────────────────────────────────────────────────── LOWER_THIRD / CAPTION (CNN/НТВ-«шапка»)
def _chrome_block(bw, bh, a):
    """общая «подложка» lower_third/caption: градиент слева-направо чёрный 70%→0%, красная полоса 8px."""
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    grad = np.zeros((bh, bw), np.uint8)
    xs = np.arange(bw)
    row = (255 * 0.70 * (1 - xs / max(1, bw)) * a).astype(np.uint8)
    grad[:, :] = row
    base_black = np.zeros((bh, bw, 4), np.uint8)
    base_black[:, :, 0:3] = 6
    base_black[:, :, 3] = grad
    im = Image.fromarray(base_black, "RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8, bh], fill=C.RED + (int(255 * a),))
    return im


def ov_lower_third(ov, t, dur, frame):
    name = str(ov.get("name", ""))
    sub = ov.get("sub")
    k_in = C.out_cubic(C.clamp(t / 0.3))
    k_out = C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0
    a = min(1.0, k_out)
    if a <= 0 or not name:
        return None
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    namef = C.font("head", 54)
    tw = probe.textlength(name, font=namef)
    bw = int(min(900, max(420, tw + 220)))
    bh = 120
    x0 = S.SAFE_X + int((1 - k_in) * -260)
    y0 = H - 96 - bh
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(_chrome_block(bw, bh, a), (x0, y0))
    d = ImageDraw.Draw(im)
    d.text((x0 + 30, y0 + 40), name, font=namef, fill=C.WHITE + (int(255 * a),))
    if sub:
        subf = C.font("arimo", 30)
        d.text((x0 + 30, y0 + 80), str(sub), font=subf, fill=C.GREY + (int(230 * a),))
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
    f = C.font("head_r", 34)
    tw = probe.textlength(str(text), font=f)
    bw = int(min(900, max(380, tw + 160)))
    bh = 86
    x0 = S.SAFE_X + int((1 - k_in) * -260)
    y0 = H - 96 - bh
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(_chrome_block(bw, bh, a), (x0, y0))
    d = ImageDraw.Draw(im)
    d.text((x0 + 26, y0 + 26), str(text), font=f, fill=C.WHITE + (int(255 * a),))
    return im


# ─────────────────────────────────────────────────────────── STAMP (угловая отметка)
_CORNERS = {
    "tl": lambda w, h: (S.SAFE_X + 10, S.SAFE_Y + 30, "la"),
    "tr": lambda w, h: (W - S.SAFE_X - 10, S.SAFE_Y + 30, "ra"),
    "bl": lambda w, h: (S.SAFE_X + 10, H - S.SAFE_Y - 60, "la"),
    "br": lambda w, h: (W - S.SAFE_X - 10, H - S.SAFE_Y - 60, "ra"),
}


def ov_stamp(ov, t, dur, frame):
    text = str(ov.get("text", "")).upper()
    if not text:
        return None
    corner = ov.get("corner", "tr")
    k = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.2) if dur > 0.2 else 1.0)
    if k <= 0:
        return None
    x, y, anchor = _CORNERS.get(corner, _CORNERS["tr"])(W, H)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = C.font("arimo", 28)
    a = int(255 * 0.85 * k)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = probe.textlength(text, font=f)
    tx = x - tw if anchor == "ra" else x
    d.text((tx, y), text, font=f, fill=C.WHITE + (a,))
    d.line([(tx, y + 34), (tx + tw, y + 34)], fill=C.WHITE + (int(a * 0.6),), width=1)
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
