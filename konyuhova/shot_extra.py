#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА — второй механик (27.12.2026): 18 доп. наложений + flip(year)/circle(doc), которых не было
в первой волне. ОТДЕЛЬНЫЙ файл (его правило: shot.py не трогать, кроме одной строки импорта в конце) —
импортирует из shot.py всё нужное и мутирует shot.OVERLAY/shot.OV_SIZES на лету (тот же словарь объект,
compose() в shot.py увидит добавки сразу). Стиль/поля/шрифты/цвета — списаны с уже существующих
ov_* в shot.py, ничего нового не выдумано. Каждое наложение ОБЯЗАНО двигаться непрерывно."""
import math
import numpy as np
from PIL import Image, ImageDraw

import shot as S

C = S.C
I = S.I
W, H, SS = S.W, S.H, S.SS
SAFE_X, SAFE_Y = S.SAFE_X, S.SAFE_Y
pos_xy_safe = S.pos_xy_safe
pos_xy = S.pos_xy

WHITE, RED, GREY, GREY2 = C.WHITE, C.RED, C.GREY, C.GREY2


def _label(d, x, y, text, a, anchor="ms", col=None):
    if not text:
        return
    C.tracked(d, x * SS, y * SS, str(text).upper(), C.font("head_l", 26 * SS), (col or WHITE) + (a,), 0.08, anchor)


# ───────────────────────────────────────── 1. silhouettes
def _fig(d, cx, cy, s, fill):
    """силуэт человека: голова-круг + плечи-трапеция, низ фигуры в cy"""
    r = s * 0.15
    hy = cy - s * 0.82
    d.ellipse([cx - r, hy - r, cx + r, hy + r], fill=fill)
    bw = s * 0.30
    d.polygon([(cx - bw, cy), (cx + bw, cy), (cx + bw * 1.3, hy + r * 1.2), (cx - bw * 1.3, hy + r * 1.2)], fill=fill)


def ov_silhouettes(ov, t, dur, frame):
    n = max(3, min(10, int(ov.get("n", 6))))
    mode = ov.get("mode", "fade")
    light_n = max(1, min(n, int(ov.get("light_n", max(1, n // 3)))))
    fig_h, gap = 260.0, 50.0
    fw = fig_h * 0.6
    total_w = n * fw + (n - 1) * gap
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), total_w, fig_h)
    base_y = y0 + fig_h * 0.5
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.4)
    step = max(0.25, (max(dur, 0.6) * 0.8) / max(n if mode != "light" else light_n, 1))
    for i in range(n):
        cx = x0 - total_w / 2 + i * (fw + gap) + fw / 2
        if mode == "light":
            prog = C.clamp((t - i * step) / 0.5)
            glow = 0.5 + 0.5 * math.sin(t * 3.0 + i) if (i < light_n and prog >= 1.0) else 0.0
            col = C.mix((22, 20, 18), (255, 206, 120), (prog if i < light_n else 0.0) * (0.8 + 0.2 * glow))
        else:
            prog = C.clamp((t - max(dur, 0.6) * 0.35 - i * step) / 0.4)
            col = C.mix((234, 230, 223), (10, 10, 11), prog)
        _fig(d, cx * SS, base_y * SS, fig_h * SS, col + (int(255 * k_in),))
    return C.done(im)


# ───────────────────────────────────────── 2. dots
def ov_dots(ov, t, dur, frame):
    from_n = max(2, int(ov.get("from_n", 15)))
    to_text = ov.get("to_text", "")
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), 520, 420)
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.3)
    spread = C.out_cubic(C.clamp(t / max(dur * 0.6, 0.4)))
    r_max = 170.0
    for i in range(from_n):
        ang = 2 * math.pi * i / from_n + 0.3 * math.sin(i)
        rr = r_max * spread * (0.6 + 0.4 * math.sin(i * 2.1 + t * 0.6))
        px, py = x0 + rr * math.cos(ang), y0 + rr * math.sin(ang)
        rad = 5 + 4 * spread
        a = int(255 * k_in)
        d.ellipse([(px - rad) * SS, (py - rad) * SS, (px + rad) * SS, (py + rad) * SS], fill=(RED if i % 4 == 0 else WHITE) + (a,))
    seed_a = int(255 * k_in * C.clamp(1 - spread * 1.3))
    if seed_a > 0:
        d.ellipse([(x0 - 8) * SS, (y0 - 8) * SS, (x0 + 8) * SS, (y0 + 8) * SS], fill=WHITE + (seed_a,))
    if to_text and t > dur * 0.5:
        a2 = C.clamp((t - dur * 0.5) / 0.3)
        lay = C.text_layer([to_text.upper()], "head_r", 40, WHITE, x0, y0 + r_max + 70, "ms", 0.1, a=a2)
        im = C.over(im, lay)
    return C.done(im)


# ───────────────────────────────────────── 3. keys5
def ov_keys5(ov, t, dur, frame):
    words = (ov.get("words") or [""] * 5)[:5]
    while len(words) < 5:
        words.append("")
    kw, kh, gap = 150, 220, 18
    total_w = 5 * kw + 4 * gap
    x0, y0 = pos_xy_safe(ov.get("pos", "bottom"), total_w, kh)
    step = max(0.3, dur / 5.2)
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.35)
    for i, w in enumerate(words):
        kx = x0 - total_w / 2 + i * (kw + gap)
        lit = C.clamp((t - i * step) / 0.25)
        fade_out = 1.0 if (t - i * step) < step else C.clamp(1 - (t - i * step - step) / 0.6)
        k = max(0.0, min(lit, fade_out))
        col = C.mix((40, 38, 42), (235, 210, 120), k)
        a = int(255 * k_in)
        d.rounded_rectangle([kx * SS, y0 * SS, (kx + kw) * SS, (y0 + kh) * SS], radius=12 * SS,
                             fill=col + (a,), outline=GREY2 + (a,), width=2 * SS)
        if w and k > 0.1:
            px = int(26 + 6 * k)
            C.tracked(d, (kx + kw / 2) * SS, (y0 + kh * 0.56) * SS, w.upper(), C.font("head_r", px * SS),
                       WHITE + (int(255 * min(1.0, k * 1.3) * k_in),), 0.04, "ms")
    return C.done(im)


# ───────────────────────────────────────── 4. text_shrink
def ov_text_shrink(ov, t, dur, frame):
    long_t = ov.get("long", ""); short = ov.get("short") or []
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), 1200, 220)
    half = max(0.5, dur * 0.5)
    if t < half:
        k = C.clamp(t / half)
        scale = 1.0 - 0.35 * C.out_cubic(k)
        a = C.clamp(1 - k * 1.2)
        px = max(18, int(44 * scale))
        lines = C.wrap(long_t, "head_l", px, 1100, 0.04)[:3]
        return C.text_layer(lines, "head_l", px, WHITE, x0, y0 - 40, "ms", 0.04, a=max(0.0, a))
    k = C.clamp((t - half) / max(dur - half, 0.3))
    px = int(66 + 70 * C.out_back(k))
    short_line = "  ·  ".join(w.upper() for w in short[:4])
    return C.text_layer([short_line], "head", px, RED, x0, y0 + 10, "ms", 0.03, a=C.clamp(k * 2))


# ───────────────────────────────────────── 5. words_pair
def ov_words_pair(ov, t, dur, frame):
    keep = ov.get("keep", ""); strike = ov.get("strike", "")
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), 1000, 200)
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.3)
    kk = C.out_back(C.clamp(t / 0.45))
    f1 = C.font("head", int(50 + 60 * kk) * SS)
    f2 = C.font("head_r", 68 * SS)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    w1 = C.text_w(probe, keep.upper(), f1, 0.04) / SS
    w2 = C.text_w(probe, strike.upper(), f2, 0.04) / SS
    gap = 60
    total = w1 + gap + w2
    xl = x0 - total / 2
    C.tracked(d, xl * SS, y0 * SS, keep.upper(), f1, RED + (int(255 * k_in),), 0.04)
    xr = xl + w1 + gap
    C.tracked(d, xr * SS, y0 * SS, strike.upper(), f2, GREY + (int(220 * k_in),), 0.04)
    kstrike = C.clamp((t - 0.35) / max(dur * 0.45, 0.25))
    if kstrike > 0.02:
        lx = xr + w2 * kstrike
        d.line([(xr * SS, (y0 - 22) * SS), (lx * SS, (y0 - 22) * SS)], fill=RED + (int(255 * k_in),), width=6 * SS)
    return C.done(im)


# ───────────────────────────────────────── 6. frames4
def ov_frames4(ov, t, dur, frame):
    labels = (ov.get("labels") or [""] * 4)[:4]
    while len(labels) < 4:
        labels.append("")
    fw, fh, gap = 300, 220, 36
    total_w, total_h = 2 * fw + gap, 2 * fh + gap
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), total_w, total_h)
    cells = [(x0 - total_w / 2, y0 - total_h / 2), (x0 + gap / 2, y0 - total_h / 2),
             (x0 - total_w / 2, y0 + gap / 2), (x0 + gap / 2, y0 + gap / 2)]
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.3)
    step = max(0.3, dur / 5.0)
    for i, ((cx, cy), lab) in enumerate(zip(cells, labels)):
        dark_k = C.clamp((t - i * step) / 0.4)
        col = C.mix(GREY2, (10, 10, 11), dark_k)
        a = int(255 * k_in)
        d.rectangle([cx * SS, cy * SS, (cx + fw) * SS, (cy + fh) * SS], outline=WHITE + (a,), width=3 * SS,
                    fill=col + (int(a * 0.45),))
        lab_a = int(255 * k_in * C.clamp(1 - dark_k * 1.3))
        if lab and lab_a > 4:
            C.tracked(d, (cx + fw / 2) * SS, (cy + fh + 40) * SS, lab.upper(), C.font("head_l", 26 * SS),
                       WHITE + (lab_a,), 0.08, "ms")
    return C.done(im)


# ───────────────────────────────────────── 7. ghost_outline
def _lerp_pt(p0, p1, k):
    return (p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k)


def _draw_partial(d, pts, k, col, width):
    if k <= 0 or len(pts) < 2:
        return
    seglens = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = sum(seglens) or 1.0
    target = total * min(1.0, k)
    acc = 0.0
    out = [pts[0]]
    for i, sl in enumerate(seglens):
        if acc + sl <= target:
            out.append(pts[i + 1]); acc += sl
        else:
            rem = (target - acc) / sl if sl > 0 else 0
            out.append(_lerp_pt(pts[i], pts[i + 1], rem))
            break
    if len(out) >= 2:
        d.line(out, fill=col, width=width, joint="curve")


def _church_lines():
    return [
        [(0.2, 1.0), (0.2, 0.55), (0.5, 0.3), (0.8, 0.55), (0.8, 1.0)],
        [(0.5, 0.3), (0.5, 0.08)],
        [(0.5, 0.08), (0.44, 0.02), (0.5, -0.04), (0.56, 0.02), (0.5, 0.08)],
        [(0.5, -0.04), (0.5, -0.16)],
        [(0.44, -0.11), (0.56, -0.11)],
        [(0.42, 0.75), (0.58, 0.75), (0.58, 0.6), (0.42, 0.6), (0.42, 0.75)],
    ]


def _house_lines():
    return [
        [(0.15, 1.0), (0.15, 0.5), (0.5, 0.22), (0.85, 0.5), (0.85, 1.0), (0.15, 1.0)],
        [(0.44, 1.0), (0.44, 0.72), (0.56, 0.72), (0.56, 1.0)],
        [(0.62, 0.6), (0.76, 0.6), (0.76, 0.78), (0.62, 0.78), (0.62, 0.6)],
    ]


def ov_ghost_outline(ov, t, dur, frame):
    shape = ov.get("shape", "church")
    scale = float(ov.get("scale", 1.0))
    size_w, size_h = 420 * scale, 560 * scale
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), size_w, size_h)
    parts = _church_lines() if shape == "church" else _house_lines()
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.4)
    breathe = 0.78 + 0.12 * math.sin(t * 1.3)
    col = WHITE + (int(165 * k_in * breathe),)
    reveal = C.out_cubic(C.clamp(t / max(dur * 0.6, 0.5)))
    nparts = len(parts)
    for i, pl in enumerate(parts):
        local = C.clamp(reveal * nparts - i)
        if local <= 0:
            continue
        pts = [((x0 - size_w / 2 + px * size_w) * SS, (y0 - size_h / 2 + py * size_h) * SS) for px, py in pl]
        _draw_partial(d, pts, local, col, 4 * SS)
    return C.done(im)


# ───────────────────────────────────────── 8. horizon_dark
def ov_horizon_dark(ov, t, dur, frame):
    k = C.clamp(t / max(dur, 0.3))
    strip_h = 260
    y0 = H * 0.42 - strip_h / 2
    im = C.layer(); d = ImageDraw.Draw(im)
    wline = W * C.out_cubic(k)
    steps = 40
    for i in range(steps):
        x0i, x1i = wline * i / steps, wline * (i + 1) / steps
        frac = i / steps
        a = int(190 * min(1.0, frac * 1.6))
        d.rectangle([x0i * SS, y0 * SS, x1i * SS, (y0 + strip_h) * SS], fill=(5, 5, 6, a))
    if 0 < wline < W:
        glow = int(70 * (0.5 + 0.5 * math.sin(t * 3.0)))
        d.rectangle([(wline - 6) * SS, y0 * SS, (wline + 2) * SS, (y0 + strip_h) * SS], fill=(40, 36, 30, glow))
    return C.done(im)


# ───────────────────────────────────────── 9. cross_row
def _cross(d, cx, cy, s, col, width):
    d.line([(cx - s * 0.32, cy + s * 0.55), (cx + s * 0.32, cy + s * 0.55)], fill=col, width=width)
    d.line([(cx, cy + s * 0.55), (cx, cy - s * 0.2)], fill=col, width=width)
    d.line([(cx - s * 0.22, cy), (cx + s * 0.22, cy)], fill=col, width=width)


def ov_cross_row(ov, t, dur, frame):
    n_filled = max(1, int(ov.get("n_filled", 5)))
    n_empty = max(0, int(ov.get("n_empty", 3)))
    n = n_filled + n_empty
    cell = 150
    total_w = n * cell
    x0, y0 = pos_xy_safe(ov.get("pos", "bottom"), total_w, 260)
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.3)
    step = max(0.2, (dur * 0.75) / max(n_filled, 1))
    for i in range(n_filled):
        kk = C.out_back(C.clamp((t - i * step) / 0.35))
        if kk <= 0:
            continue
        cx = x0 - total_w / 2 + i * cell + cell / 2
        cy = y0 + (1 - kk) * -90
        _cross(d, cx * SS, cy * SS, 90 * SS, WHITE + (int(255 * k_in),), 5 * SS)
    for j in range(n_empty):
        i = n_filled + j
        cx = x0 - total_w / 2 + i * cell + cell / 2
        pulse = 0.35 + 0.25 * abs(math.sin(t * 2.2 + j))
        d.rectangle([(cx - 50) * SS, (y0 - 50) * SS, (cx + 50) * SS, (y0 + 50) * SS],
                    outline=GREY2 + (int(255 * pulse * k_in),), width=3 * SS)
    return C.done(im)


# ───────────────────────────────────────── 10. text_rebuild
def ov_text_rebuild(ov, t, dur, frame):
    from_text = ov.get("from_text", "").upper()
    to_text = ov.get("to_text", "").upper()
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), 1000, 160)
    half = max(0.4, dur * 0.45)
    im = C.layer(); d = ImageDraw.Draw(im)
    px = 76
    f = C.font("head", px * SS)
    rng = np.random.default_rng(7)
    if t < half:
        txt = from_text
        scatter = C.clamp((t - half * 0.5) / max(half * 0.5, 0.05))
    else:
        txt = to_text
        scatter = 1.0 - C.clamp((t - half) / max((dur - half) * 0.5, 0.05))
    xs, total = S._char_runs(txt, f, 0.06)
    x0f = x0 - total / SS / 2
    a = int(255 * C.clamp(t / 0.2))
    for i, ch in enumerate(txt):
        dx = scatter * rng.normal(0, 220); dy = scatter * rng.normal(0, 150)
        d.text(((x0f + xs[i] / SS) * SS + dx, y0 * SS + dy), ch, font=f, fill=WHITE + (a,), anchor="ls")
    return C.done(im)


# ───────────────────────────────────────── 11. haze
def ov_haze(ov, t, dur, frame):
    direction = ov.get("dir", "in")
    k = C.clamp(t / max(dur, 0.3))
    kk = k if direction == "in" else (1 - k)
    n = C.noise(W, H, seed=3, scale=6.0)
    arr = np.asarray(n, np.float32) / 255.0
    arr = 0.5 + 0.5 * np.sin(arr * 6.28 + t * 1.1)
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)).astype(np.float32)
    edge_n = edge / (min(W, H) * 0.5)
    mask = np.clip(1.0 - edge_n / max(0.08, 0.55 * kk + 0.05), 0, 1)
    a = (mask * 0.85 * arr * 255).astype(np.uint8)
    grey = np.full((H, W, 3), 210, np.uint8)
    return Image.fromarray(np.dstack([grey, a]), "RGBA")


# ───────────────────────────────────────── 12. eye_dark
def ov_eye_dark(ov, t, dur, frame):
    scale = float(ov.get("scale", 1.0))
    ew, eh = 560 * scale, 320 * scale
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), ew, eh)
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.3)
    n = 40
    pts = []
    for i in range(n + 1):
        a_ = i / n
        pts.append((x0 - ew / 2 + ew * a_, y0 - (eh / 2) * math.sin(a_ * math.pi)))
    for i in range(n + 1):
        a_ = i / n
        pts.append((x0 + ew / 2 - ew * a_, y0 + (eh / 2) * 0.55 * math.sin(a_ * math.pi)))
    outline_a = int(230 * k_in)
    d.line([(p[0] * SS, p[1] * SS) for p in pts] + [(pts[0][0] * SS, pts[0][1] * SS)], fill=WHITE + (outline_a,), width=3 * SS)
    r_iris = eh * 0.42
    dark_k = C.clamp(t / max(dur * 0.85, 0.5))
    iris_col = C.mix((122, 96, 58), (6, 6, 7), dark_k)
    d.ellipse([(x0 - r_iris) * SS, (y0 - r_iris) * SS, (x0 + r_iris) * SS, (y0 + r_iris) * SS], fill=iris_col + (int(255 * k_in),))
    r_pupil = r_iris * 0.42 * (1.0 - 0.2 * math.sin(t * 3))
    d.ellipse([(x0 - r_pupil) * SS, (y0 - r_pupil) * SS, (x0 + r_pupil) * SS, (y0 + r_pupil) * SS], fill=(2, 2, 2, int(255 * k_in)))
    glint_a = int(140 * k_in * max(0.0, 1 - dark_k * 1.3))
    if glint_a > 0:
        gx, gy = x0 - r_iris * 0.35, y0 - r_iris * 0.35
        d.ellipse([(gx - 6) * SS, (gy - 6) * SS, (gx + 10) * SS, (gy + 10) * SS], fill=WHITE + (glint_a,))
    return C.done(im)


# ───────────────────────────────────────── 13. tracks2
def _wave_line(d, x0, x1, y, amp, freq, phase, color, width):
    pts = []
    n = 60
    for i in range(n + 1):
        xx = x0 + (x1 - x0) * i / n
        yy = y + amp * math.sin(freq * i / n * 2 * math.pi + phase)
        pts.append((xx * SS, yy * SS))
    d.line(pts, fill=color, width=width, joint="curve")


def ov_tracks2(ov, t, dur, frame):
    mode = ov.get("mode", "split")
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), 1400, 260)
    xL, xR = x0 - 700, x0 + 700
    im = C.layer(); d = ImageDraw.Draw(im)
    a = int(255 * C.clamp(t / 0.3))
    if mode == "split":
        sep = C.out_cubic(C.clamp(t / max(dur * 0.7, 0.4))) * 90
        _wave_line(d, xL, xR, y0 - sep, 22, 5, t * 2.4, RED + (a,), 4 * SS)
        _wave_line(d, xL, xR, y0 + sep, 22, 5.3, t * 2.0 + 1, (58, 118, 196, a), 4 * SS)
    else:
        _wave_line(d, xL, xR, y0, 26, 5, t * 2.4, RED + (a,), 4 * SS)
        if int(t * 3.0) % 2 == 0:
            _wave_line(d, xL, xR, y0, 14, 9.0, t * 4.0, (58, 118, 196, a), 3 * SS)
    return C.done(im)


# ───────────────────────────────────────── 14. card_wall
def ov_card_wall(ov, t, dur, frame):
    items = ov.get("items") or []
    light = ov.get("light"); light_text = ov.get("light_text", "")
    n = len(items) or 1
    cols = min(6, max(3, n))
    rows = max(1, math.ceil(n / cols))
    cw, ch, gap = 140, 90, 16
    total_w, total_h = cols * cw + (cols - 1) * gap, rows * ch + (rows - 1) * gap
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), total_w, total_h)
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.3)
    step = max(0.03, min(0.09, dur * 0.5 / max(n, 1)))
    for i, label in enumerate(items):
        r, c = divmod(i, cols)
        cx, cy = x0 - total_w / 2 + c * (cw + gap), y0 - total_h / 2 + r * (ch + gap)
        kk = C.out_back(C.clamp((t - i * step) / 0.3))
        if kk <= 0:
            continue
        is_light = str(label) == str(light)
        glow = 0.6 + 0.4 * math.sin(t * 4) if is_light else 0.0
        col = C.mix((60, 56, 48), (255, 214, 120), glow) if is_light else (62, 58, 50)
        by = cy + (1 - kk) * -40
        a = int(255 * k_in)
        d.rectangle([cx * SS, by * SS, (cx + cw) * SS, (by + ch) * SS], fill=col + (a,), outline=GREY2 + (a,), width=2 * SS)
        C.tracked(d, (cx + cw / 2) * SS, (by + ch * 0.6) * SS, str(label).upper(), C.font("head_r", 24 * SS), WHITE + (a,), 0.04, "ms")
        if is_light and light_text:
            ta = C.clamp((t - 0.5) / 0.4)
            C.tracked(d, (cx + cw / 2) * SS, (by + ch + 26) * SS, light_text.upper(), C.font("head_l", 20 * SS),
                       (255, 214, 120, int(255 * ta)), 0.06, "ms")
    return C.done(im)


# ───────────────────────────────────────── 15. film_frame
def ov_film_frame(ov, t, dur, frame):
    jx = int(3 * math.sin(t * 42) + 1 * math.sin(t * 97))
    jy = int(2 * math.cos(t * 55) + 1 * math.sin(t * 81))
    im = C.layer(); d = ImageDraw.Draw(im)
    bw = 46
    d.rectangle([0, 0, W * SS, bw * SS], fill=(0, 0, 0, 235))
    d.rectangle([0, (H - bw) * SS, W * SS, H * SS], fill=(0, 0, 0, 235))
    d.rectangle([0, 0, bw * SS, H * SS], fill=(0, 0, 0, 235))
    d.rectangle([(W - bw) * SS, 0, W * SS, H * SS], fill=(0, 0, 0, 235))
    hole_w, hole_h, gap = 26, 18, 56
    n = int(W / gap)
    for i in range(n):
        x = i * gap + 20 + jx
        d.rounded_rectangle([x * SS, (bw * 0.3) * SS, (x + hole_w) * SS, (bw * 0.3 + hole_h) * SS], radius=4 * SS, fill=(18, 18, 20, 255))
        d.rounded_rectangle([x * SS, (H - bw * 0.3 - hole_h + jy) * SS, (x + hole_w) * SS, (H - bw * 0.3 + jy) * SS], radius=4 * SS, fill=(18, 18, 20, 255))
    d.rectangle([(bw + jx) * SS, (bw + jy) * SS, (W - bw + jx) * SS, (H - bw + jy) * SS], outline=(0, 0, 0, 255), width=4 * SS)
    return C.done(im)


# ───────────────────────────────────────── 16. board (вокзальное табло)
_FLAP_CHARS = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЭЮЯ0123456789 -—·"


def ov_board(ov, t, dur, frame):
    text = ov.get("text", "").upper()
    px = 54
    f = C.font("head", px * SS)
    xs, total = S._char_runs(text, f, 0.06)
    bw = total / SS + 80
    x0, y0 = pos_xy_safe(ov.get("pos", "top"), bw, 150)
    xstart = x0 - total / SS / 2
    im = C.layer(); d = ImageDraw.Draw(im)
    k_in = C.clamp(t / 0.25)
    a = int(255 * k_in)
    d.rectangle([(xstart - 40) * SS, (y0 - px * 0.9) * SS, (xstart + total / SS + 40) * SS, (y0 + px * 0.5) * SS], fill=(10, 10, 12, int(205 * k_in)))
    d.line([(xstart - 40) * SS, (y0 - px * 0.2) * SS, (xstart + total / SS + 40) * SS, (y0 - px * 0.2) * SS], fill=(0, 0, 0, int(150 * k_in)), width=2 * SS)
    rng = np.random.default_rng(11)
    for i, ch in enumerate(text):
        settle = (t - i * 0.055) / 0.45
        if ch != " " and settle < 1.0:
            idx = int(t * 26 + i * 5) % len(_FLAP_CHARS)
            shown = _FLAP_CHARS[idx]
        else:
            flick = ch != " " and (int(t * 4) + i) % 41 == 0
            shown = rng.choice(list(_FLAP_CHARS)) if flick else ch
        d.text(((xstart + xs[i] / SS) * SS, y0 * SS), shown, font=f, fill=WHITE + (a,), anchor="ls")
    return C.done(im)


# ───────────────────────────────────────── 17. rec_scale
def ov_rec_scale(ov, t, dur, frame):
    direction = ov.get("dir", "fwd"); label = ov.get("label", "СЕЙЧАС")
    x0, x1 = SAFE_X + 120, W - SAFE_X - 120
    _, y1 = pos_xy_safe(ov.get("pos", "bottom"), x1 - x0, 60)
    im = C.layer(); d = ImageDraw.Draw(im)
    a = int(255 * C.clamp(t / 0.3))
    d.line([(x0 * SS, y1 * SS), (x1 * SS, y1 * SS)], fill=GREY2 + (a,), width=2 * SS)
    n_ticks = 24
    for i in range(n_ticks + 1):
        xx = x0 + (x1 - x0) * i / n_ticks
        d.line([(xx * SS, (y1 - 10) * SS), (xx * SS, (y1 + 10) * SS)], fill=GREY2 + (a,), width=1 * SS)
    kk = C.clamp(t / max(dur, 0.3))
    kk = kk if direction == "fwd" else 1 - kk
    mx = x0 + (x1 - x0) * kk
    d.ellipse([(mx - 9) * SS, (y1 - 9) * SS, (mx + 9) * SS, (y1 + 9) * SS], fill=RED + (a,))
    pulse = 0.5 + 0.5 * abs(math.sin(t * 6))
    rr = 16 + 6 * pulse
    d.ellipse([(mx - rr) * SS, (y1 - rr) * SS, (mx + rr) * SS, (y1 + rr) * SS], outline=RED + (int(a * 0.5),), width=2 * SS)
    C.tracked(d, mx * SS, (y1 - 26) * SS, label.upper(), C.font("head_r", 24 * SS), WHITE + (a,), 0.08, "ms")
    return C.done(im)


# ───────────────────────────────────────── 18. scheme
def ov_scheme(ov, t, dur, frame):
    kind = ov.get("kind", "hand"); labels = ov.get("labels") or []
    x0, y0 = pos_xy_safe(ov.get("pos", "center"), 1200, 340)
    im = C.layer(); d = ImageDraw.Draw(im)
    a = int(255 * C.clamp(t / 0.3))
    if kind == "hand":
        hx, wx, sx = x0 - 420, x0, x0 + 420
        if "hand" in I.ICONS:
            hand_img = I.ikon("hand", C.clamp(t / 0.4), hx * SS, y0 * SS, size=170, t=t)
            if hand_img is not None:
                im = C.over(im, hand_img); d = ImageDraw.Draw(im)
        wall_w, wall_h = 70, 220
        d.rectangle([(wx - wall_w / 2) * SS, (y0 - wall_h / 2) * SS, (wx + wall_w / 2) * SS, (y0 + wall_h / 2) * SS],
                    fill=(70, 70, 76, a), outline=WHITE + (a,), width=2 * SS)
        for yy in range(int(y0 - wall_h / 2) + 10, int(y0 + wall_h / 2), 16):
            d.line([(wx - wall_w / 2) * SS, yy * SS, (wx + wall_w / 2) * SS, yy * SS], fill=(40, 40, 44, a), width=1 * SS)
        if "bottle" in I.ICONS:
            bottle_img = I.ikon("bottle", C.clamp(t / 0.5), sx * SS, y0 * SS, size=140, t=t)
            if bottle_img is not None:
                im = C.over(im, bottle_img); d = ImageDraw.Draw(im)
        phase = t * 3.2
        pts = []
        for i in range(60):
            fx = (hx + 60) + ((sx - 60) - (hx + 60)) * i / 59
            fy = y0 + 26 * math.sin(phase + i * 0.35)
            pts.append((fx * SS, fy * SS))
        d.line(pts, fill=RED + (a,), width=4 * SS)
        _label(d, hx, y0 + 150, labels[0] if len(labels) > 0 else "", a)
        _label(d, wx, y0 + 150, labels[1] if len(labels) > 1 else "", a)
        _label(d, sx, y0 + 150, labels[2] if len(labels) > 2 else "", a)
    elif kind == "circle":
        r = 160
        kk = C.clamp(t / max(dur * 0.85, 0.5))
        start_ang = -90
        end_ang = start_ang + 360 * kk
        d.arc([(x0 - r) * SS, (y0 - r) * SS, (x0 + r) * SS, (y0 + r) * SS], start=start_ang, end=end_ang, fill=RED + (a,), width=6 * SS)
        tip = math.radians(end_ang)
        tx, ty = x0 + r * math.cos(tip), y0 + r * math.sin(tip)
        d.polygon([(tx * SS, ty * SS), ((tx - 14 * math.sin(tip)) * SS, (ty + 14 * math.cos(tip)) * SS),
                   ((tx + 10 * math.cos(tip)) * SS, (ty + 10 * math.sin(tip)) * SS)], fill=RED + (a,))
        l0 = labels[0] if len(labels) > 0 else "исчезло"
        l1 = labels[1] if len(labels) > 1 else "началось"
        _label(d, x0, y0 - r - 30, l0, int(a * C.clamp(kk * 3)))
        _label(d, x0, y0 + r + 40, l1, int(a * C.clamp((kk - 0.5) * 3)))
    else:  # chain — звенья, стрелки бегут НАЗАД, последнее звено пустое
        n = max(3, len(labels) or 4)
        lw, gap = 150, 50
        total_w = n * lw + (n - 1) * gap
        xs0 = x0 - total_w / 2
        move = t * 60
        for i in range(n):
            cx = xs0 + i * (lw + gap) + lw / 2
            empty = i == n - 1
            col = GREY2 if empty else WHITE
            d.ellipse([(cx - lw / 2) * SS, (y0 - 40) * SS, (cx + lw / 2) * SS, (y0 + 40) * SS], outline=col + (a,), width=5 * SS)
            if not empty:
                lab = labels[i] if i < len(labels) else ""
                _label(d, cx, y0 + 70, lab, a)
            if i < n - 1:
                for off in range(0, gap, 14):
                    ax = cx + lw / 2 + off - (move % 14)
                    if ax < cx + lw / 2 or ax > cx + lw / 2 + gap:
                        continue
                    d.polygon([(ax * SS, y0 * SS), ((ax + 10) * SS, (y0 - 6) * SS), ((ax + 10) * SS, (y0 + 6) * SS)], fill=RED + (a,))
    return C.done(im)


OVERLAY_EXTRA = {
    "silhouettes": ov_silhouettes, "dots": ov_dots, "keys5": ov_keys5, "text_shrink": ov_text_shrink,
    "words_pair": ov_words_pair, "frames4": ov_frames4, "ghost_outline": ov_ghost_outline,
    "horizon_dark": ov_horizon_dark, "cross_row": ov_cross_row, "text_rebuild": ov_text_rebuild,
    "haze": ov_haze, "eye_dark": ov_eye_dark, "tracks2": ov_tracks2, "card_wall": ov_card_wall,
    "film_frame": ov_film_frame, "board": ov_board, "rec_scale": ov_rec_scale, "scheme": ov_scheme,
}
S.OVERLAY.update(OVERLAY_EXTRA)

# размеры для гейта «текст на текст» (measured_rect → zone_rect → OV_SIZES); приближённо, по факту отрисовки выше
S.OV_SIZES.update({
    "silhouettes": (1200, 260), "dots": (520, 500), "keys5": (786, 220), "text_shrink": (1200, 160),
    "words_pair": (1000, 140), "frames4": (636, 476), "ghost_outline": (420, 560), "horizon_dark": (1920, 260),
    "cross_row": (1200, 260), "text_rebuild": (1000, 160), "haze": (1920, 1080), "eye_dark": (560, 320),
    "tracks2": (1400, 260), "card_wall": (900, 300), "film_frame": (1920, 1080), "board": (900, 150),
    "rec_scale": (1700, 90), "scheme": (1200, 340),
})


# ───────────────────────────────────────── «мелочи»: year flip / doc circle (если первый механик их не сделал)
_orig_year = S.ov_year
_orig_doc = S.ov_doc


def _year_flip(ov, t, dur, frame):
    old, new = str(ov.get("text", "")), str(ov.get("to", ""))
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    px = 150
    f = C.font("head", px * SS)
    flip_dur = min(0.6, max(0.3, dur * 0.3))
    t0 = max(0.1, dur * 0.5 - flip_dur / 2)
    if t < t0:
        txt, sq = old, 1.0
    elif t < t0 + flip_dur / 2:
        txt, sq = old, 1.0 - (t - t0) / (flip_dur / 2)
    elif t < t0 + flip_dur:
        txt, sq = new, (t - (t0 + flip_dur / 2)) / (flip_dur / 2)
    else:
        txt, sq = new, 1.0
    sq = max(0.03, sq)
    im = C.layer()
    a = int(255 * k)
    cw_, ch_ = 380, int(px * 1.3)
    card = Image.new("RGBA", (cw_ * SS, ch_ * SS), (16, 16, 18, int(220 * k)))
    cd = ImageDraw.Draw(card)
    C.tracked(cd, cw_ * SS / 2, ch_ * SS * 0.72, txt, f, WHITE + (a,), 0.06, "ms")
    cd.line([(4 * SS, ch_ * SS / 2), (cw_ * SS - 4 * SS, ch_ * SS / 2)], fill=(0, 0, 0, 160), width=2 * SS)
    nh = max(2, int(card.size[1] * sq))
    card_sq = card.resize((card.size[0], nh), Image.LANCZOS)
    cx, cy = W / 2 * SS, H * 0.4 * SS
    im.alpha_composite(card_sq, (int(cx - card.size[0] / 2), int(cy - nh / 2)))
    d = ImageDraw.Draw(im)
    d.rectangle([(W / 2 - 60) * SS, (H * 0.42) * SS, (W / 2 + 60) * SS, (H * 0.42 + 3) * SS], fill=RED + (a,))
    return C.done(im)


def ov_year_extra(ov, t, dur, frame):
    if ov.get("anim") == "flip" and ov.get("to"):
        return _year_flip(ov, t, dur, frame)
    return _orig_year(ov, t, dur, frame)


def _doc_circle_overlay(img, ov, t, dur, frame):
    hl = ov.get("highlight")
    if not hl:
        return img
    n_docs = sum(1 for o in (frame.get("overlays", []) if frame else []) if o.get("type") == "doc")
    cw = int(W * (0.56 if n_docs <= 1 else 0.38))
    ch = int(cw * 440 / 640)
    has_plashka = any(o.get("type") == "plashka" for o in (frame.get("overlays", []) if frame else []))
    x0, y0 = pos_xy_safe(ov.get("pos", "right"), cw, ch)
    x0 -= cw // 2
    y0 = (SAFE_Y + 40) if has_plashka else (y0 - ch // 2)
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    hf = C.font("serif_b", 34)
    hw = probe.textlength(hl[:60], font=hf)
    mk_y0, mk_y1 = ch - 108, ch - 64
    cx0, cy0, cx1, cy1 = x0 + 46 - 14, y0 + mk_y0 - 8, x0 + 46 + hw + 14, y0 + mk_y1 + 8
    kk = C.out_cubic(C.clamp((t - 0.3) / max(dur - 0.3, 0.3)))
    im = C.layer(); d = ImageDraw.Draw(im)
    a = int(255 * C.clamp(t / 0.25))
    start_ang = -100
    end_ang = start_ang + 380 * kk
    d.arc([cx0 * SS, cy0 * SS, cx1 * SS, cy1 * SS], start=start_ang, end=min(end_ang, start_ang + 380), fill=RED + (a,), width=5 * SS)
    return C.over(img.convert("RGBA"), C.done(im))


def ov_doc_extra(ov, t, dur, frame):
    if ov.get("anim") == "circle" and (ov.get("circle_word") or ov.get("highlight")):
        ov2 = dict(ov); ov2["anim"] = "fly_in"
        img = _orig_doc(ov2, t, dur, frame)
        return _doc_circle_overlay(img, ov, t, dur, frame)
    return _orig_doc(ov, t, dur, frame)


S.OVERLAY["year"] = ov_year_extra
S.OVERLAY["doc"] = ov_doc_extra
