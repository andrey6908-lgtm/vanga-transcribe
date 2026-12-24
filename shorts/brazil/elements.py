"""Все визуальные элементы ролика — рисуются кодом (numpy + PIL)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import fonts

W, H = 1080, 1920

BG_TOP = (11, 42, 26)
BG_BOT = (22, 63, 35)
GOLD = (242, 193, 78)
GOLD_WARM = (224, 168, 46)
YELLOW_LIGHT = (255, 213, 74)
FLAG_BLUE = (27, 63, 143)
LIME = (126, 217, 87)
RED = (227, 54, 43)
BLUE_LINK = (59, 179, 230)
WHITE_TXT = (245, 241, 230)
GREEN_FLAG = (30, 90, 43)


def new_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- фон/ bg(t)
_rng = random.Random(42)
_particles = [
    (
        _rng.uniform(0, W),
        _rng.uniform(0, H),
        _rng.uniform(6, 22),
        _rng.uniform(0.35, 1.0),
        _rng.uniform(10, 28),
    )
    for _ in range(46)
]

_grad_cache = {}


def _vertical_gradient():
    if "g" in _grad_cache:
        return _grad_cache["g"]
    top = np.array(BG_TOP, dtype=np.float32)
    bot = np.array(BG_BOT, dtype=np.float32)
    ramp = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    row = top[None, :] * (1 - ramp) + bot[None, :] * ramp
    arr = np.repeat(row[:, None, :], W, axis=1).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    _grad_cache["g"] = img
    return img


_vignette_cache = {}


def _vignette_mask():
    if "v" in _vignette_cache:
        return _vignette_cache["v"]
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W / 2, H / 2
    d = np.sqrt(((xx - cx) / (W * 0.72)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
    m = np.clip((d - 0.55) / 0.6, 0, 1)
    m = (m * 160).astype(np.uint8)
    img = Image.fromarray(m, "L")
    _vignette_cache["v"] = img
    return img


def bg(t):
    """Вертикальный градиент, виньетка, плавающие золотые частицы."""
    img = _vertical_gradient().convert("RGBA")
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    vign = _vignette_mask()
    img = Image.composite(black, img, vign)

    layer = new_layer()
    d = ImageDraw.Draw(layer)
    for (x0, y0, size, phase, speed) in _particles:
        y = (y0 - t * speed) % H
        tw = 0.5 + 0.5 * math.sin(t * 1.4 + phase)
        a = int(60 + 90 * tw)
        r = size * (0.6 + 0.4 * tw)
        d.ellipse([x0 - r, y - r, x0 + r, y + r], fill=(*GOLD, a))
    layer = layer.filter(ImageFilter.GaussianBlur(3))
    img = Image.alpha_composite(img, layer)
    return img


# --------------------------------------------------------- brazil_glow(t)
def brazil_glow(img, rings, t, t0, cx, cy, scale, pulse=False):
    """Силуэт Бразилии: заливка зелёным, золотой контур с ореолом, медленный зум."""
    if not rings:
        return img
    glow = new_layer()
    body = new_layer()
    gd = ImageDraw.Draw(glow)
    bd = ImageDraw.Draw(body)
    zoom = scale * (1.0 + 0.04 * math.sin((t - t0) * 0.5))
    pts_all = []
    for ring in rings:
        pts = [(cx + (x - W / 2) * zoom, cy + (y - H / 2) * zoom) for (x, y) in ring]
        pts_all.append(pts)
        bd.polygon(pts, fill=(*GREEN_FLAG, 235))
        gd.line(pts + [pts[0]], fill=(*GOLD, 255), width=6)
    halo_k = 0.55 if not pulse else (0.55 + 0.35 * (0.5 + 0.5 * math.sin((t - t0) * 6)))
    glow_big = glow.filter(ImageFilter.GaussianBlur(18))
    r, g, b, a = glow_big.split()
    a = a.point(lambda p: int(p * halo_k))
    glow_big = Image.merge("RGBA", (r, g, b, a))
    img = Image.alpha_composite(img, glow_big)
    img = Image.alpha_composite(img, body)
    img = Image.alpha_composite(img, glow)
    return img


# --------------------------------------------------------------- globe(t)
CAPITALS = [
    ("Brasilia", -15.8, -47.9),
    ("Washington", 38.9, -77.0),
    ("Beijing", 39.9, 116.4),
    ("Moscow", 55.75, 37.6),
    ("Delhi", 28.6, 77.2),
    ("Pretoria", -25.7, 28.2),
    ("Luanda", -8.8, 13.2),
    ("Maputo", -25.9, 32.6),
    ("Tokyo", 35.7, 139.7),
    ("Seoul", 37.6, 127.0),
    ("Ottawa", 45.4, -75.7),
    ("Buenos Aires", -34.6, -58.4),
]


def _project_sphere(lat, lon, lon0, lat0, R, cx, cy):
    lat_r, lon_r, lon0_r, lat0_r = map(math.radians, (lat, lon, lon0, lat0))
    dlon = lon_r - lon0_r
    cosc = math.sin(lat0_r) * math.sin(lat_r) + math.cos(lat0_r) * math.cos(lat_r) * math.cos(dlon)
    x = R * math.cos(lat_r) * math.sin(dlon)
    y = R * (math.cos(lat0_r) * math.sin(lat_r) - math.sin(lat0_r) * math.cos(lat_r) * math.cos(dlon))
    return cx + x, cy - y, cosc


def globe(img, t, t0, cx, cy, R, speed=10.0, node_names=None, arcs=None):
    """Каркасный глобус: меридианы/параллели, вращение, узлы-столицы, дуги."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    lon0 = (t - t0) * speed
    lat0 = -12
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(*BLUE_LINK, 70), width=2)
    for lon_step in range(-150, 181, 30):
        pts = []
        for lat_step in range(-90, 91, 6):
            x, y, c = _project_sphere(lat_step, lon_step, lon0, lat0, R, cx, cy)
            if c >= -0.05:
                pts.append((x, y))
            else:
                if len(pts) > 1:
                    d.line(pts, fill=(*BLUE_LINK, 60), width=1)
                pts = []
        if len(pts) > 1:
            d.line(pts, fill=(*BLUE_LINK, 60), width=1)
    for lat_step in range(-60, 61, 30):
        pts = []
        for lon_step in range(0, 361, 6):
            x, y, c = _project_sphere(lat_step, lon_step - 180, lon0, lat0, R, cx, cy)
            if c >= -0.05:
                pts.append((x, y))
            else:
                if len(pts) > 1:
                    d.line(pts, fill=(*BLUE_LINK, 60), width=1)
                pts = []
        if len(pts) > 1:
            d.line(pts, fill=(*BLUE_LINK, 60), width=1)

    node_pos = {}
    for name, lat, lon in CAPITALS:
        x, y, c = _project_sphere(lat, lon, lon0, lat0, R, cx, cy)
        node_pos[name] = (x, y, c)

    if arcs:
        for a, b in arcs:
            if a not in node_pos or b not in node_pos:
                continue
            x0, y0, c0 = node_pos[a]
            x1, y1, c1 = node_pos[b]
            if c0 < 0 or c1 < 0:
                continue
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy = x1 - x0, y1 - y0
            dist = math.hypot(dx, dy) + 1e-6
            nx, ny = -dy / dist, dx / dist
            bend = -min(dist * 0.22, 70)
            ctrl = (mx + nx * bend, my + ny * bend)
            pts = []
            for i in range(21):
                s = i / 20
                x = (1 - s) ** 2 * x0 + 2 * (1 - s) * s * ctrl[0] + s ** 2 * x1
                y = (1 - s) ** 2 * y0 + 2 * (1 - s) * s * ctrl[1] + s ** 2 * y1
                pts.append((x, y))
            d.line(pts, fill=(*BLUE_LINK, 170), width=3)

    if node_names is None:
        node_names = [c[0] for c in CAPITALS]
    for name in node_names:
        x, y, c = node_pos.get(name, (0, 0, -1))
        if c < -0.05:
            continue
        glow_a = 255 if c > 0.2 else int(255 * max(0, (c + 0.05) / 0.25))
        r = 7 if name == "Brasilia" else 5
        col = GOLD if name == "Brasilia" else (*BLUE_LINK,)
        d.ellipse([x - r - 4, y - r - 4, x + r + 4, y + r + 4], fill=(*col[:3], glow_a // 3))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col[:3], glow_a))
    layer_blur = layer.filter(ImageFilter.GaussianBlur(1.2))
    img = Image.alpha_composite(img, layer_blur)
    return img


# ----------------------------------------------------------------- flag(code)
def _rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def flag(code, size=(220, 150)):
    w, h = size
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if code == "BRA":
        d.rectangle([0, 0, w, h], fill=(0, 140, 60, 255))
        d.polygon([(w * 0.5, h * 0.08), (w * 0.95, h * 0.5), (w * 0.5, h * 0.92), (w * 0.05, h * 0.5)],
                  fill=(255, 221, 0, 255))
        r = h * 0.26
        d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], fill=(FLAG_BLUE[0], FLAG_BLUE[1], FLAG_BLUE[2], 255))
        d.arc([w / 2 - r * 0.8, h / 2 - r * 0.3, w / 2 + r * 0.8, h / 2 + r * 0.9], 200, 340,
              fill=(255, 255, 255, 255), width=3)
    elif code == "CHN":
        d.rectangle([0, 0, w, h], fill=(222, 41, 16, 255))
        def star(cx, cy, r, rot=0):
            pts = []
            for i in range(10):
                ang = math.pi / 2 + i * math.pi / 5 + rot
                rad = r if i % 2 == 0 else r * 0.4
                pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
            d.polygon(pts, fill=(255, 222, 0, 255))
        star(w * 0.2, h * 0.22, h * 0.17)
        for i, (sx, sy) in enumerate([(0.35, 0.08), (0.42, 0.18), (0.4, 0.30), (0.33, 0.37)]):
            star(w * sx, h * sy, h * 0.05)
    elif code == "IND":
        d.rectangle([0, 0, w, h / 3], fill=(255, 153, 51, 255))
        d.rectangle([0, h / 3, w, 2 * h / 3], fill=(255, 255, 255, 255))
        d.rectangle([0, 2 * h / 3, w, h], fill=(19, 136, 8, 255))
        r = h * 0.13
        d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], outline=(0, 0, 128, 255), width=3)
        for i in range(24):
            ang = i * math.pi / 12
            d.line([(w / 2, h / 2), (w / 2 + r * math.cos(ang), h / 2 + r * math.sin(ang))],
                   fill=(0, 0, 128, 255), width=1)
    elif code == "RUS":
        d.rectangle([0, 0, w, h / 3], fill=(255, 255, 255, 255))
        d.rectangle([0, h / 3, w, 2 * h / 3], fill=(FLAG_BLUE[0], FLAG_BLUE[1], FLAG_BLUE[2], 255))
        d.rectangle([0, 2 * h / 3, w, h], fill=(RED[0], RED[1], RED[2], 255))
    elif code == "ZAF":
        d.rectangle([0, 0, w, h], fill=(0, 100, 55, 255))
        d.polygon([(0, 0), (w * 0.42, h / 2), (0, h)], fill=(0, 0, 0, 255))
        d.polygon([(0, h * 0.12), (w * 0.34, h / 2), (0, h * 0.88)], fill=(255, 255, 255, 255))
        d.polygon([(w * 0.1, 0), (w, h * 0.32), (w, h * 0.0)], fill=(227, 48, 32, 255))
        d.polygon([(w * 0.1, h), (w, h * 0.68), (w, h)], fill=(0, 33, 97, 255))
    elif code == "USA":
        stripe_h = h / 7
        for i in range(7):
            col = (178, 34, 52, 255) if i % 2 == 0 else (255, 255, 255, 255)
            d.rectangle([0, i * stripe_h, w, (i + 1) * stripe_h], fill=col)
        d.rectangle([0, 0, w * 0.42, h * 4 / 7], fill=(60, 59, 110, 255))
        rng = random.Random(7)
        for i in range(10):
            x = rng.uniform(w * 0.05, w * 0.37)
            y = rng.uniform(h * 0.05, h * 0.5)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, 255))
    else:
        d.rectangle([0, 0, w, h], fill=(90, 90, 90, 255))

    mask = _rounded_mask(size, int(h * 0.1))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    shadow = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([20, 24, 20 + w, 24 + h], radius=int(h * 0.1), fill=(0, 0, 0, 140))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    shadow.paste(out, (20, 20), out)
    return shadow


def paste_flag(img, code, cx, cy, size=(220, 150), t=0, t0=0, grow=0.35):
    tile = flag(code, size)
    k = ease_out((t - t0) / grow) if grow > 0 else 1.0
    if k <= 0:
        return img
    sw, sh = int(tile.width * k), int(tile.height * k)
    if sw < 2 or sh < 2:
        return img
    tile_r = tile.resize((sw, sh), Image.LANCZOS)
    x = int(cx - tile.width / 2 * k - 20 * k)
    y = int(cy - tile.height / 2 * k - 20 * k)
    img.alpha_composite(tile_r, (x, y))
    return img


# ----------------------------------------------------------------- arrow()
def arrow(img, p0, p1, color, t, t0, grow=0.4, curve=0.25, width=14, light=True, speed=1.1):
    x0, y0 = p0
    x1, y1 = p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy) + 1e-6
    nx, ny = -dy / dist, dx / dist
    ctrl = (mx + nx * dist * curve, my + ny * dist * curve)
    n = 40
    pts = []
    for i in range(n + 1):
        s = i / n
        x = (1 - s) ** 2 * x0 + 2 * (1 - s) * s * ctrl[0] + s ** 2 * x1
        y = (1 - s) ** 2 * y0 + 2 * (1 - s) * s * ctrl[1] + s ** 2 * y1
        pts.append((x, y))
    k = ease_out((t - t0) / grow) if grow > 0 else 1.0
    k = max(0.0, min(1.0, k))
    cut = max(2, int(len(pts) * k))
    pts = pts[:cut]
    if len(pts) < 2:
        return img
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.line(pts, fill=(*color, 235), width=width, joint="curve")
    for (px, py) in (pts[0], pts[-1]):
        d.ellipse([px - width / 2, py - width / 2, px + width / 2, py + width / 2], fill=(*color, 235))
    if k >= 0.98:
        ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
        hl = width * 1.8
        tipx, tipy = pts[-1]
        p_a = (tipx + hl * math.cos(ang), tipy + hl * math.sin(ang))
        p_b = (tipx + hl * math.cos(ang + 2.5), tipy + hl * math.sin(ang + 2.5))
        p_c = (tipx + hl * math.cos(ang - 2.5), tipy + hl * math.sin(ang - 2.5))
        d.polygon([p_a, p_b, p_c], fill=(*color, 245))
        if light:
            phase = ((t - t0 - grow) * speed) % 1.0
            idx = int(phase * (len(pts) - 1))
            lx, ly = pts[idx]
            d.ellipse([lx - 10, ly - 10, lx + 10, ly + 10], fill=(255, 255, 255, 230))
    glow = layer.filter(ImageFilter.GaussianBlur(6))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


# ------------------------------------------------------------- icon_strip()
ICON_NAMES = ["leaf", "network", "handshake", "mountains", "people"]


def _draw_icon(d, name, cx, cy, r, color):
    if name == "leaf":
        d.polygon([(cx, cy - r), (cx + r * 0.8, cy), (cx, cy + r), (cx - r * 0.8, cy)], fill=color)
        d.line([(cx, cy - r * 0.8), (cx, cy + r * 0.8)], fill=(20, 40, 25, 255), width=2)
    elif name == "network":
        pts = [(cx, cy - r), (cx - r, cy + r * 0.6), (cx + r, cy + r * 0.6)]
        for p in pts:
            d.line([p, (cx, cy)], fill=color, width=3)
            d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=color)
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=color)
    elif name == "handshake":
        d.ellipse([cx - r, cy - r * 0.3, cx, cy + r * 0.3], outline=color, width=4)
        d.ellipse([cx, cy - r * 0.3, cx + r, cy + r * 0.3], outline=color, width=4)
        d.line([(cx - r * 0.3, cy), (cx + r * 0.3, cy)], fill=color, width=5)
    elif name == "mountains":
        d.polygon([(cx - r, cy + r * 0.6), (cx - r * 0.2, cy - r * 0.7), (cx + r * 0.3, cy + r * 0.6)], fill=color)
        d.polygon([(cx - r * 0.1, cy + r * 0.6), (cx + r * 0.4, cy - r * 0.5), (cx + r, cy + r * 0.6)], fill=color)
    elif name == "people":
        for off in (-r * 0.4, r * 0.4):
            d.ellipse([cx + off - r * 0.22, cy - r * 0.6, cx + off + r * 0.22, cy - r * 0.16], fill=color)
            d.pieslice([cx + off - r * 0.35, cy - r * 0.1, cx + off + r * 0.35, cy + r * 0.6], 180, 360, fill=color)


def icon_strip(img, t, lit, cy=1680, r=34):
    n = len(ICON_NAMES)
    margin = 110
    step = (W - 2 * margin) / (n - 1)
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    for i, name in enumerate(ICON_NAMES):
        cx = margin + step * i
        on = lit[i] if i < len(lit) else 0.0
        bg_col = tuple(int(30 + (GOLD[j] - 30) * on) for j in range(3))
        ring_a = int(90 + 120 * on)
        d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], outline=(*GOLD, ring_a), width=3)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*bg_col, 220))
        icon_col = (20, 40, 25, 255) if on > 0.5 else (*WHITE_TXT, 230)
        _draw_icon(d, name, cx, cy, r * 0.55, icon_col)
    img = Image.alpha_composite(img, layer)
    return img


# ----------------------------------------------------------------- counter()
def counter(img, cx, cy, kind, t, t0, dur=0.8, size=86):
    k = ease_out((t - t0) / dur)
    f = fonts.extrabold(size)
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    if kind == "parliament_265_513":
        a = int(265 * k)
        txt = f"{a} / 513"
    elif kind == "debt_87":
        a = 87 * k
        txt = f"{a:.0f} % ВВП"
    elif kind == "years_2030":
        a = 2027 + int(3 * k)
        txt = f"{a} →"
    else:
        txt = str(kind)
    bbox = d.textbbox((0, 0), txt, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = cx - tw / 2, cy - th / 2
    for ox, oy in [(-3, -3), (3, -3), (-3, 3), (3, 3), (0, 4)]:
        d.text((x + ox, y + oy), txt, font=f, fill=(20, 40, 25, 230))
    d.text((x, y), txt, font=f, fill=(*GOLD, 255))
    glow = layer.filter(ImageFilter.GaussianBlur(4))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


# ------------------------------------------------------------------- crack()
def _crack_points(cx, cy, length, seed=11):
    rng = random.Random(seed)
    pts = [(cx, cy - length / 2)]
    y = cy - length / 2
    x = cx
    steps = 9
    for i in range(steps):
        y += length / steps
        x += rng.uniform(-36, 36)
        pts.append((x, y))
    return pts


def crack(img, t, t0, cx, cy, length=900, dur=0.5):
    pts = _crack_points(cx, cy, length)
    k = ease_out((t - t0) / dur)
    cut = max(2, int(len(pts) * k))
    shown = pts[:cut]
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.line(shown, fill=(*GOLD, 255), width=7, joint="curve")
    if (t - t0) < dur + 0.15:
        flash_a = int(max(0, 1 - (t - t0 - dur) / 0.15) * 160) if (t - t0) > dur else 0
        if flash_a > 0:
            d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], fill=(255, 255, 255, flash_a))
    glow = layer.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


# -------------------------------------------------------------- parliament()
def parliament(img, t, t0, cx, cy, radius=420, total=513, highlighted=265, dur=4.0):
    prog = ease_in_out((t - t0) / dur)
    n_shown = max(1, int(total * min(1.0, prog + 0.02)))
    rows = 9
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    idx = 0
    order = []
    for row in range(rows):
        r = radius * (0.35 + 0.65 * row / (rows - 1))
        seats_in_row = max(6, int(total / rows * (0.6 + row / rows)))
        for s in range(seats_in_row):
            frac = s / max(1, seats_in_row - 1)
            ang = math.pi * frac
            order.append((r, ang))
    order = order[:total] if len(order) >= total else order + order[: total - len(order)]
    for i, (r, ang) in enumerate(order):
        if i >= n_shown:
            break
        x = cx - r * math.cos(ang)
        y = cy - r * math.sin(ang)
        col = RED if i < highlighted else LIME
        appear = ease_out(min(1.0, (n_shown - i) * 0.3))
        rad = 7 * appear
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(*col, 235))
    img = Image.alpha_composite(img, layer)
    return img


# ------------------------------------------------------------------ scales()
def scales(img, t, t0, cx, cy, dur=4.5):
    swing = 10 * math.sin((t - t0) * 1.3)
    tilt = -6 * ease_in_out(min(1.0, (t - t0) / dur))
    ang = math.radians(swing + tilt)
    beam_len = 300
    x0 = cx - beam_len * math.cos(ang)
    y0 = cy - beam_len * math.sin(ang) * 0.3 - 40 * math.sin(ang)
    x1 = cx + beam_len * math.cos(ang)
    y1 = cy + beam_len * math.sin(ang) * 0.3 + 40 * math.sin(ang)
    y0 = cy - beam_len * math.sin(ang)
    y1 = cy + beam_len * math.sin(ang)
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.polygon([(cx - 14, cy + 60), (cx + 14, cy + 60), (cx, cy - 10)], fill=(*GOLD_WARM, 230))
    d.line([(x0, y0), (x1, y1)], fill=(*GOLD, 240), width=10)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(*GOLD, 255))
    pan_r = 70
    for (px, py) in [(x0, y0 + 90), (x1, y1 + 90)]:
        d.line([(px, py - 90), (px - pan_r * 0.8, py - 6)], fill=(*GOLD, 200), width=4)
        d.line([(px, py - 90), (px + pan_r * 0.8, py - 6)], fill=(*GOLD, 200), width=4)
        d.ellipse([px - pan_r, py - 18, px + pan_r, py + 18], outline=(*GOLD, 230), width=5)
    f = fonts.bold(34)
    d.text((x0 - 90, y0 + 100), "БРИКС", font=f, fill=(*WHITE_TXT, 255))
    d.text((x1 - 140, y1 + 100), "Вашингтон / Брюссель", font=fonts.bold(26), fill=(*WHITE_TXT, 255))
    glow = layer.filter(ImageFilter.GaussianBlur(3))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img
