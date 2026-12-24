"""Все визуальные элементы ролика v2 — плотная композиция слоями (numpy + PIL)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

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
DARK_OUTLINE = (10, 30, 18)


def new_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out_back(x, overshoot=1.7):
    x = max(0.0, min(1.0, x))
    c = overshoot
    x -= 1
    return 1 + (c + 1) * x ** 3 + c * x ** 2


def punch(x):
    """0..1 -> масштаб с ударом 1.15 -> 1.0 (для роста счётчиков)."""
    x = max(0.0, min(1.0, x))
    if x < 0.7:
        return 1.15 * ease_out(x / 0.7)
    return 1.15 + (1.0 - 1.15) * ease_out((x - 0.7) / 0.3)


def alpha_scale(layer, k):
    if k >= 0.999:
        return layer
    r, g, b, a = layer.split()
    a = a.point(lambda p: int(p * max(0.0, k)))
    return Image.merge("RGBA", (r, g, b, a))


def additive(base, layer):
    """Аддитивное наложение RGB (для бум-свечения), альфа layer используется как вес."""
    r, g, b, a = layer.split()
    rgb = Image.merge("RGB", (r, g, b))
    base_rgb = base.convert("RGB")
    weighted = Image.composite(rgb, Image.new("RGB", base.size, (0, 0, 0)), a)
    added = ImageChops.add(base_rgb, weighted)
    out = added.convert("RGBA")
    out.putalpha(255)
    return out


def _fit_font(draw, text, size, max_width, bold=True, min_size=22):
    f = (fonts.extrabold if bold else fonts.bold)(size)
    while size > min_size:
        bbox = draw.textbbox((0, 0), text, font=f)
        if bbox[2] - bbox[0] <= max_width:
            break
        size = int(size * 0.92)
        f = (fonts.extrabold if bold else fonts.bold)(size)
    return f


def draw_text_glow(img, text, cx, cy, size, color=GOLD, bold=True, max_width=1000,
                    glow_blur=25, outline=2, anchor_mid=True):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    f = _fit_font(d, text, size, max_width, bold=bold)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = cx - tw / 2 - bbox[0] if anchor_mid else cx
    y = cy - th / 2 - bbox[1] if anchor_mid else cy
    d.text((x, y), text, font=f, fill=(*color, 255), stroke_width=outline, stroke_fill=(*DARK_OUTLINE, 255))
    glow = layer.filter(ImageFilter.GaussianBlur(glow_blur))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


# ---------------------------------------------------------------- частицы/фон
_rng = random.Random(42)


def _make_particles():
    out = []
    specs = [(6, 24, (8, 16)), (12, 16, (16, 28)), (20, 8, (26, 42))]
    for size, n, speed_rng in specs:
        for _ in range(n):
            out.append((
                _rng.uniform(0, W), _rng.uniform(0, H), size,
                _rng.uniform(0, 6.28), _rng.uniform(*speed_rng),
            ))
    return out


_particles = _make_particles()

_grad_cache = {}
_vignette_cache = {}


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
    """Вертикальный градиент, виньетка, плавающие золотые частицы трёх размеров."""
    img = _vertical_gradient().convert("RGBA")
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    vign = _vignette_mask()
    img = Image.composite(black, img, vign)

    layer = new_layer()
    d = ImageDraw.Draw(layer)
    for (x0, y0, size, phase, speed) in _particles:
        y = (y0 - t * speed) % H
        tw = 0.5 + 0.5 * math.sin(t * 1.4 + phase)
        a = int(50 + 80 * tw)
        r = size * (0.7 + 0.3 * tw) / 2
        d.ellipse([x0 - r, y - r, x0 + r, y + r], fill=(*GOLD, a))
    layer = layer.filter(ImageFilter.GaussianBlur(2.5))
    img = Image.alpha_composite(img, layer)
    return img


def light_sweep(img, t, period=4.0, width=260, alpha=0.08):
    """Медленная диагональная золотая полоса, проходит по кадру каждые period секунд."""
    phase = (t % period) / period
    diag = W + H
    pos = -width + phase * (diag + width * 2)
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    a = int(255 * alpha)
    d.polygon([
        (pos, 0), (pos + width, 0),
        (pos + width - H, H), (pos - H, H),
    ], fill=(*YELLOW_LIGHT, a))
    img = Image.alpha_composite(img, layer)
    return img


# --------------------------------------------------------- brazil_glow(t) — бум-слой
def brazil_glow(img, rings, t, t0, cx, cy, scale, pulse=False, breathe=True):
    """Силуэт Бразилии: тёмно-зелёная заливка с градиентом, золотой контур 6px,
    двухслойное аддитивное свечение (blur 18 + blur 60), дыхание."""
    if not rings:
        return img
    zoom = scale * (1.0 + (0.04 * math.sin((t - t0) * 0.5) if breathe else 0))
    pts_all = [[(cx + (x - W / 2) * zoom, cy + (y - H / 2) * zoom) for (x, y) in ring] for ring in rings]

    fill_layer = new_layer()
    fd = ImageDraw.Draw(fill_layer)
    for pts in pts_all:
        fd.polygon(pts, fill=(*GREEN_FLAG, 235))
    # лёгкий светлый градиент внутри (верх светлее)
    grad = Image.new("L", (W, H), 0)
    ga = np.tile(np.linspace(70, 0, H, dtype=np.uint8)[:, None], (1, W))
    grad = Image.fromarray(ga, "L")
    light = Image.new("RGBA", (W, H), (*YELLOW_LIGHT, 0))
    light.putalpha(grad)
    mask = fill_layer.split()[3]
    light_masked = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    light_masked.paste(light, (0, 0), mask)
    fill_layer = Image.alpha_composite(fill_layer, light_masked)

    outline_layer = new_layer()
    od = ImageDraw.Draw(outline_layer)
    for pts in pts_all:
        od.line(pts + [pts[0]], fill=(*GOLD, 255), width=6)

    breathe_k = 0.75 if not pulse else (0.75 + 0.35 * (0.5 + 0.5 * math.sin((t - t0) * 6)))
    glow60 = alpha_scale(outline_layer.filter(ImageFilter.GaussianBlur(60)), breathe_k * 0.8)
    glow18 = alpha_scale(outline_layer.filter(ImageFilter.GaussianBlur(18)), breathe_k)

    img = additive(img, glow60)
    img = additive(img, glow18)
    img = Image.alpha_composite(img, fill_layer)
    img = Image.alpha_composite(img, outline_layer)
    return img


# --------------------------------------------------------------- globe(t) — задний слой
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


def globe(img, t, cx=820, cy=1150, R=820, speed=6.0, node_names=None, arcs=None,
          line_alpha=0.45, t0_anim=0.0):
    """Каркасный глобус — задний слой, виден почти всегда. Освещённая половина светлее."""
    lon0 = t * speed
    lat0 = -12
    light_lon = lon0 + 35  # источник света смещён от центра камеры

    layer = new_layer()
    d = ImageDraw.Draw(layer)

    def lit_k(lon_mid):
        _, _, c_light = _project_sphere(0, lon_mid, light_lon, 0, 1, 0, 0)
        return 0.45 + 0.55 * max(0.0, c_light)

    base_a = int(255 * line_alpha)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(*BLUE_LINK, int(base_a * 0.5)), width=2)
    for lon_step in range(-150, 181, 30):
        pts = []
        k = lit_k(lon_step)
        for lat_step in range(-90, 91, 6):
            x, y, c = _project_sphere(lat_step, lon_step, lon0, lat0, R, cx, cy)
            if c >= -0.05:
                pts.append((x, y))
            else:
                if len(pts) > 1:
                    d.line(pts, fill=(*BLUE_LINK, int(base_a * k)), width=2)
                pts = []
        if len(pts) > 1:
            d.line(pts, fill=(*BLUE_LINK, int(base_a * k)), width=2)
    for lat_step in range(-60, 61, 30):
        pts = []
        for lon_step in range(0, 361, 6):
            x, y, c = _project_sphere(lat_step, lon_step - 180, lon0, lat0, R, cx, cy)
            if c >= -0.05:
                pts.append((x, y))
            else:
                if len(pts) > 1:
                    k = lit_k(lon_step - 180)
                    d.line(pts, fill=(*BLUE_LINK, int(base_a * k)), width=2)
                pts = []
        if len(pts) > 1:
            k = lit_k(0)
            d.line(pts, fill=(*BLUE_LINK, int(base_a * k)), width=2)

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
            bend = -min(dist * 0.22, 140)
            ctrl = (mx + nx * bend, my + ny * bend)
            pts = []
            for i in range(26):
                s = i / 25
                x = (1 - s) ** 2 * x0 + 2 * (1 - s) * s * ctrl[0] + s ** 2 * x1
                y = (1 - s) ** 2 * y0 + 2 * (1 - s) * s * ctrl[1] + s ** 2 * y1
                pts.append((x, y))
            d.line(pts, fill=(*BLUE_LINK, 190), width=3)
            phase = (t * 0.45 + hash((a, b)) % 10 / 10.0) % 1.0
            idx = int(phase * (len(pts) - 1))
            sx, sy = pts[idx]
            d.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(255, 255, 255, 235))
            d.ellipse([sx - 16, sy - 16, sx + 16, sy + 16], fill=(255, 255, 255, 90))

    if node_names is None:
        node_names = [c[0] for c in CAPITALS]
    for name in node_names:
        x, y, c = node_pos.get(name, (0, 0, -1))
        if c < -0.1:
            continue
        r = 10 if name != "Brasilia" else 13
        glow_a = 230
        d.ellipse([x - r - 10, y - r - 10, x + r + 10, y + r + 10], fill=(*GOLD, 60))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*GOLD, glow_a))
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    img = Image.alpha_composite(img, layer)
    return img


# ----------------------------------------------------------------- flag(code)
def _rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def flag(code, size=(460, 300)):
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
              fill=(255, 255, 255, 255), width=4)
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
        for sx, sy in [(0.35, 0.08), (0.42, 0.18), (0.4, 0.30), (0.33, 0.37)]:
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
        rr = random.Random(7)
        for i in range(10):
            x = rr.uniform(w * 0.05, w * 0.37)
            y = rr.uniform(h * 0.05, h * 0.5)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255, 255))
    elif code == "JPN":
        d.rectangle([0, 0, w, h], fill=(255, 255, 255, 255))
        r = h * 0.3
        d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], fill=(220, 30, 40, 255))
    elif code == "KOR":
        d.rectangle([0, 0, w, h], fill=(255, 255, 255, 255))
        r = h * 0.24
        d.pieslice([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], 200, 20, fill=(205, 40, 40, 255))
        d.pieslice([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], 20, 200, fill=(30, 60, 150, 255))
        for corner in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            bx = w / 2 + corner[0] * r * 1.7
            by = h / 2 + corner[1] * r * 1.7
            for k in range(3):
                d.line([(bx - 22, by + (k - 1) * 10), (bx + 22, by + (k - 1) * 10)], fill=(10, 10, 10, 255), width=5)
    elif code == "CAN":
        third = w / 3
        d.rectangle([0, 0, third, h], fill=(210, 20, 40, 255))
        d.rectangle([third, 0, 2 * third, h], fill=(255, 255, 255, 255))
        d.rectangle([2 * third, 0, w, h], fill=(210, 20, 40, 255))
        cx0, cy0, r = w / 2, h / 2, h * 0.22
        d.polygon([(cx0, cy0 - r), (cx0 + r * 0.25, cy0 - r * 0.3), (cx0 + r * 0.7, cy0 - r * 0.35),
                   (cx0 + r * 0.35, cy0), (cx0 + r * 0.6, cy0 + r * 0.45), (cx0, cy0 + r * 0.2),
                   (cx0 - r * 0.6, cy0 + r * 0.45), (cx0 - r * 0.35, cy0), (cx0 - r * 0.7, cy0 - r * 0.35),
                   (cx0 - r * 0.25, cy0 - r * 0.3)], fill=(210, 20, 40, 255))
    else:
        d.rectangle([0, 0, w, h], fill=(90, 90, 90, 255))

    # диагональный блик
    sheen = Image.new("L", size, 0)
    sd = ImageDraw.Draw(sheen)
    sd.polygon([(0, 0), (w * 0.4, 0), (w * 0.1, h), (-w * 0.1, h)], fill=90)
    sheen = sheen.filter(ImageFilter.GaussianBlur(10))
    white = Image.new("RGBA", size, (255, 255, 255, 255))
    im = Image.composite(white, im, sheen)

    mask = _rounded_mask(size, 24)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    shadow = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sdd = ImageDraw.Draw(shadow)
    sdd.rounded_rectangle([30, 36, 30 + w, 36 + h], radius=24, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    shadow.paste(out, (30, 30), out)
    return shadow


def paste_flag(img, code, cx, cy, size=(460, 300), t=0, t0=0, grow=0.5, from_edge=None):
    """Плитка флага 'влетает' с небольшим перелётом (overshoot)."""
    tile = flag(code, size)
    prog = (t - t0) / grow if grow > 0 else 1.0
    prog = max(0.0, min(1.0, prog))
    k = ease_out_back(prog)
    if k <= 0.01:
        return img
    sw, sh = max(2, int(tile.width * max(k, 0.05))), max(2, int(tile.height * max(k, 0.05)))
    tile_r = tile.resize((sw, sh), Image.LANCZOS)
    offset = (1 - ease_out(prog)) * 220
    ox, oy = 0, 0
    if from_edge == "top":
        oy = -offset
    elif from_edge == "left":
        ox = -offset
    elif from_edge == "right":
        ox = offset
    x = int(cx - tile.width / 2 * k - 30 * k + ox)
    y = int(cy - tile.height / 2 * k - 36 * k + oy)
    img.alpha_composite(tile_r, (x, y))
    return img


# ----------------------------------------------------------------- arrow()
def arrow(img, p0, p1, color, t, t0, grow=0.4, curve=0.25, width=26, light=True, speed=1.0):
    x0, y0 = p0
    x1, y1 = p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy) + 1e-6
    nx, ny = -dy / dist, dx / dist
    ctrl = (mx + nx * dist * curve, my + ny * dist * curve)
    n = 50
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
    d.line(pts, fill=(*color, 240), width=width, joint="curve")
    for (px, py) in (pts[0], pts[-1]):
        d.ellipse([px - width / 2, py - width / 2, px + width / 2, py + width / 2], fill=(*color, 240))
    if k >= 0.98:
        ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
        hl = width * 2.2
        tipx, tipy = pts[-1]
        p_a = (tipx + hl * math.cos(ang), tipy + hl * math.sin(ang))
        p_b = (tipx + hl * math.cos(ang + 2.5), tipy + hl * math.sin(ang + 2.5))
        p_c = (tipx + hl * math.cos(ang - 2.5), tipy + hl * math.sin(ang - 2.5))
        d.polygon([p_a, p_b, p_c], fill=(*color, 250))
        if light:
            phase = ((t - t0 - grow) * speed) % 1.0
            idx = int(phase * (len(pts) - 1))
            lx, ly = pts[idx]
            d.ellipse([lx - 12, ly - 12, lx + 12, ly + 12], fill=(255, 255, 255, 235))
            d.ellipse([lx - 22, ly - 22, lx + 22, ly + 22], fill=(255, 255, 255, 90))
    glow = layer.filter(ImageFilter.GaussianBlur(9))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


def crystal_icon(img, cx, cy, t, t0, size=300):
    """Крупная иконка кристалла (редкоземельные металлы) с бликом."""
    r = size / 2
    pulse = 1.0 + 0.05 * math.sin((t - t0) * 4)
    r *= pulse
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    pts = [(cx, cy - r), (cx + r * 0.65, cy - r * 0.25), (cx + r * 0.4, cy + r),
           (cx - r * 0.4, cy + r), (cx - r * 0.65, cy - r * 0.25)]
    d.polygon(pts, fill=(201, 168, 120, 240), outline=(*GOLD, 255))
    d.line([(cx, cy - r), (cx, cy + r * 0.3)], fill=(*GOLD, 180), width=3)
    d.line([(cx - r * 0.5, cy - r * 0.1), (cx + r * 0.3, cy + r * 0.3)], fill=(*GOLD, 140), width=2)
    d.polygon([(cx - r * 0.1, cy - r * 0.7), (cx + r * 0.15, cy - r * 0.5), (cx - r * 0.05, cy - r * 0.2)],
              fill=(255, 255, 255, 180))
    glow = layer.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


# ------------------------------------------------------------- icon_strip()
ICON_NAMES = ["leaf", "network", "handshake", "mountains", "people"]


def _draw_icon(d, name, cx, cy, r, color):
    if name == "leaf":
        d.polygon([(cx, cy - r), (cx + r * 0.8, cy), (cx, cy + r), (cx - r * 0.8, cy)], fill=color)
        d.line([(cx, cy - r * 0.8), (cx, cy + r * 0.8)], fill=(20, 40, 25, 255), width=3)
    elif name == "network":
        pts = [(cx, cy - r), (cx - r, cy + r * 0.6), (cx + r, cy + r * 0.6)]
        for p in pts:
            d.line([p, (cx, cy)], fill=color, width=4)
            d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=color)
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=color)
    elif name == "handshake":
        d.ellipse([cx - r, cy - r * 0.3, cx, cy + r * 0.3], outline=color, width=5)
        d.ellipse([cx, cy - r * 0.3, cx + r, cy + r * 0.3], outline=color, width=5)
        d.line([(cx - r * 0.3, cy), (cx + r * 0.3, cy)], fill=color, width=6)
    elif name == "mountains":
        d.polygon([(cx - r, cy + r * 0.6), (cx - r * 0.2, cy - r * 0.7), (cx + r * 0.3, cy + r * 0.6)], fill=color)
        d.polygon([(cx - r * 0.1, cy + r * 0.6), (cx + r * 0.4, cy - r * 0.5), (cx + r, cy + r * 0.6)], fill=color)
    elif name == "people":
        for off in (-r * 0.4, r * 0.4):
            d.ellipse([cx + off - r * 0.22, cy - r * 0.6, cx + off + r * 0.22, cy - r * 0.16], fill=color)
            d.pieslice([cx + off - r * 0.35, cy - r * 0.1, cx + off + r * 0.35, cy + r * 0.6], 180, 360, fill=color)


def icon_strip(img, t, lit, cy=1655, r=55):
    n = len(ICON_NAMES)
    margin = 120
    step = (W - 2 * margin) / (n - 1)
    glow_layer = new_layer()
    gd = ImageDraw.Draw(glow_layer)
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    for i, name in enumerate(ICON_NAMES):
        cx = margin + step * i
        on = lit[i] if i < len(lit) else 0.0
        bg_col = tuple(int(30 + (GOLD[j] - 30) * on) for j in range(3))
        ring_a = int(90 + 140 * on)
        if on > 0.05:
            gd.ellipse([cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14], fill=(*GOLD, int(120 * on)))
        d.ellipse([cx - r - 7, cy - r - 7, cx + r + 7, cy + r + 7], outline=(*GOLD, ring_a), width=4)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*bg_col, 225))
        icon_col = (20, 40, 25, 255) if on > 0.5 else (*WHITE_TXT, 230)
        _draw_icon(d, name, cx, cy, r * 0.55, icon_col)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img, glow_layer)
    img = Image.alpha_composite(img, layer)
    return img


# ----------------------------------------------------------------- counter()
def counter(img, cx, cy, kind, t, t0, dur=0.8, size=240, max_width=1000):
    prog = (t - t0) / dur
    k = ease_out(prog)
    sc = punch(prog)
    if kind == "parliament_265_513":
        a = int(265 * k)
        txt = f"{a}/513"
    elif kind == "debt_87":
        a = 87 * k
        txt = f"{a:.0f}% ВВП"
    elif kind == "years_2030":
        a = 2027 + int(3 * k)
        txt = f"{a} →"
    else:
        txt = str(kind)
    eff_size = max(28, int(size * sc))
    img = draw_text_glow(img, txt, cx, cy, eff_size, color=YELLOW_LIGHT, max_width=max_width, glow_blur=25)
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
        x += rng.uniform(-40, 40)
        pts.append((x, y))
    return pts


def crack(img, t, t0, cx, cy, length=900, dur=0.5):
    pts = _crack_points(cx, cy, length)
    k = ease_out((t - t0) / dur)
    cut = max(2, int(len(pts) * k))
    shown = pts[:cut]
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.line(shown, fill=(*GOLD, 255), width=8, joint="curve")
    if 0 <= (t - t0) < dur + 0.15:
        flash_a = int(max(0, 1 - (t - t0 - dur) / 0.15) * 180) if (t - t0) > dur else 0
        if flash_a > 0:
            d.ellipse([cx - 140, cy - 140, cx + 140, cy + 140], fill=(255, 255, 255, flash_a))
    glow = layer.filter(ImageFilter.GaussianBlur(9))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


# -------------------------------------------------------------- parliament()
def parliament(img, t, t0, cx, cy, radius=480, total=513, highlighted=265, dur=4.0, dot_r=14):
    """Точки упорядочены строго слева направо по углу — заполнение «тикает» красным."""
    prog = ease_in_out((t - t0) / dur)
    n_shown = max(1, int(total * min(1.0, prog + 0.02)))
    rows = 7
    seats = []
    for row in range(rows):
        r = radius * (0.32 + 0.68 * row / (rows - 1))
        seats_in_row = max(10, int(total / rows * (0.55 + row / rows)))
        for s in range(seats_in_row):
            frac = s / max(1, seats_in_row - 1)
            ang = math.pi * frac
            seats.append((ang, r))
    # x = cx - r*cos(ang): ang=0 -> крайний левый, ang=pi -> крайний правый.
    # сортировка по возрастанию угла даёт порядок заполнения строго слева направо.
    seats.sort(key=lambda s: s[0])
    if len(seats) >= total:
        seats = seats[:total]
    else:
        seats = seats + seats[: total - len(seats)]
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    for i, (ang, r) in enumerate(seats):
        if i >= n_shown:
            break
        x = cx - r * math.cos(ang)
        y = cy - r * math.sin(ang)
        col = RED if i < highlighted else LIME
        appear = ease_out(min(1.0, (n_shown - i) * 0.4))
        rad = dot_r * appear
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(*col, 240))
    img = Image.alpha_composite(img, layer)
    return img


# ------------------------------------------------------------------ scales()
def scales(img, t, t0, cx, cy, dur=4.5, scale=1.0):
    swing = 10 * math.sin((t - t0) * 1.3)
    tilt = -6 * ease_in_out(min(1.0, (t - t0) / dur))
    ang = math.radians(swing + tilt)
    beam_len = 300 * scale
    x0 = cx - beam_len * math.cos(ang)
    x1 = cx + beam_len * math.cos(ang)
    y0 = cy - beam_len * math.sin(ang)
    y1 = cy + beam_len * math.sin(ang)
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.polygon([(cx - 14 * scale, cy + 60 * scale), (cx + 14 * scale, cy + 60 * scale), (cx, cy - 10 * scale)],
              fill=(*GOLD_WARM, 230))
    d.line([(x0, y0), (x1, y1)], fill=(*GOLD, 240), width=int(10 * scale))
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(*GOLD, 255))
    pan_r = 70 * scale
    for (px, py) in [(x0, y0 + 90 * scale), (x1, y1 + 90 * scale)]:
        d.line([(px, py - 90 * scale), (px - pan_r * 0.8, py - 6)], fill=(*GOLD, 200), width=max(2, int(4 * scale)))
        d.line([(px, py - 90 * scale), (px + pan_r * 0.8, py - 6)], fill=(*GOLD, 200), width=max(2, int(4 * scale)))
        d.ellipse([px - pan_r, py - 18, px + pan_r, py + 18], outline=(*GOLD, 230), width=max(2, int(5 * scale)))
    f = fonts.bold(int(34 * scale))
    d.text((x0 - 90 * scale, y0 + 100 * scale), "БРИКС", font=f, fill=(*WHITE_TXT, 255))
    d.text((x1 - 140 * scale, y1 + 100 * scale), "Вашингтон / Брюссель", font=fonts.bold(int(26 * scale)),
           fill=(*WHITE_TXT, 255))
    glow = layer.filter(ImageFilter.GaussianBlur(3))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


def shockwave_ring(img, t, t0, cx, cy, dur=0.6, max_r=520):
    k = ease_out((t - t0) / dur)
    if k <= 0 or k >= 1:
        return img
    r = max_r * k
    a = int(220 * (1 - k))
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*GOLD, a), width=max(2, int(14 * (1 - k))))
    glow = layer.filter(ImageFilter.GaussianBlur(4))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


def palace(img, t, t0, cx=540, cy=1150, width=700, grow_dur=0.4):
    """Силуэт дворца (геометрия в духе Планалту): плоская крыша-плита, 6 колонн-парабол,
    внутри — пустое кресло-трон контуром с пульсирующим «?» (v3 п.2)."""
    rel = t - t0
    grow = ease_out(min(1.0, max(0.0, rel / grow_dur)))
    if grow <= 0.01:
        return img
    w = width * grow
    h = w * 0.62
    roof_y = cy - h * 0.55
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    slab_h = h * 0.11
    d.rectangle([cx - w / 2, roof_y, cx + w / 2, roof_y + slab_h], fill=(*GOLD_WARM, 60),
                outline=(*GOLD, 255), width=5)
    n = 6
    col_w = w / (n * 1.7)
    top_y = roof_y + slab_h
    bot_y = cy + h * 0.46
    steps = 10
    for i in range(n):
        ccx = cx - w / 2 + w * (i + 0.5) / n
        bulge = col_w * 0.85
        left = []
        right = []
        for s in range(steps + 1):
            f = s / steps
            yy = top_y + (bot_y - top_y) * f
            xx_l = ccx - col_w / 2 - bulge * math.sin(math.pi * f)
            xx_r = ccx + col_w / 2 + bulge * math.sin(math.pi * f)
            left.append((xx_l, yy))
            right.append((xx_r, yy))
        d.line(left, fill=(*GOLD, 235), width=4)
        d.line(right, fill=(*GOLD, 235), width=4)
    d.line([(cx - w / 2, bot_y), (cx + w / 2, bot_y)], fill=(*GOLD, 200), width=4)
    # кресло-трон контуром
    tw, th = w * 0.17, h * 0.3
    tx, ty = cx, bot_y - 6
    d.rectangle([tx - tw / 2, ty - th, tx + tw / 2, ty], outline=(*GOLD, 235), width=4)
    d.line([(tx - tw / 2, ty - th), (tx - tw / 2 - 16, ty - th * 0.3), (tx - tw / 2, ty - th * 0.2)],
           fill=(*GOLD, 220), width=4)
    d.line([(tx + tw / 2, ty - th), (tx + tw / 2 + 16, ty - th * 0.3), (tx + tw / 2, ty - th * 0.2)],
           fill=(*GOLD, 220), width=4)
    glow = layer.filter(ImageFilter.GaussianBlur(12))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    pulse = 0.85 + 0.15 * math.sin(rel * 4)
    qsize = max(10, int(90 * pulse * grow))
    img = draw_text_glow(img, "?", tx, ty - th * 0.55, qsize, color=YELLOW_LIGHT, max_width=260, glow_blur=14)
    return img
