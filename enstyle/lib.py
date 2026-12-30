#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Песочница стилей английского канала. Общая основа для трёх проб.
Боевой код (inflen/aien/vvpen) здесь не трогается: это отдельная папка."""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
S = 2
WS, HS = W * S, H * S
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
_fc = {}


def font(size, weight=700, family="sans"):
    key = (size, weight, family)
    if key in _fc:
        return _fc[key]
    files = {"sans": "Montserrat.ttf", "mono": "Mono.ttf", "serif": "Serif.ttf", "narrow": "Oswald.ttf"}
    cands = [os.path.join(FONTS, files.get(family, "Montserrat.ttf")),
             os.path.join(FONTS, "Montserrat.ttf"),
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    f = None
    for p in cands:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, max(1, int(size * S)))
                try:
                    f.set_variation_by_axes([float(weight)])
                except Exception:
                    pass
                break
            except Exception:
                continue
    if f is None:
        f = ImageFont.load_default()
    _fc[key] = f
    return f


def layer():
    im = Image.new("RGBA", (WS, HS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def seg(t, a, b):
    return clamp((t - a) / max(1e-6, b - a))


def ease_out(t, p=3):
    return 1 - (1 - clamp(t)) ** p


def ease_io(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def text(d, xy, txt, f, fill, anchor="mm", alpha=255):
    col = fill if len(fill) == 4 else fill + (alpha,)
    d.text((xy[0] * S, xy[1] * S), txt, font=f, anchor=anchor, fill=col)


def rr(d, box, r, fill=None, outline=None, width=3):
    b = [box[0] * S, box[1] * S, box[2] * S, box[3] * S]
    if b[2] < b[0] or b[3] < b[1]:
        return
    d.rounded_rectangle(b, radius=r * S, fill=fill, outline=outline, width=int(width * S))


def line(d, p0, p1, fill, width=3):
    d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S], fill=fill, width=int(width * S))


def circle(d, cx, cy, r, fill=None, outline=None, width=3):
    if r <= 0:
        return
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
              fill=fill, outline=outline, width=int(width * S))


def grain(arr, amount=5.0, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amount, (H // 3 + 1, W // 3 + 1, 1)).astype(np.float32)
    n = np.repeat(np.repeat(n, 3, axis=0), 3, axis=1)[:H, :W]
    return arr + n


def vignette(arr, strength=0.45):
    y = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    r = np.sqrt(x * x + y * y) / 1.42
    return arr * (1 - strength * (r ** 2.2))[..., None]


def finish(arr, im=None):
    if im is not None:
        small = im.resize((W, H), Image.LANCZOS)
        fg = np.asarray(small, dtype=np.float32)
        a = fg[..., 3:4] / 255.0
        arr = arr * (1 - a) + fg[..., :3] * a
    return np.clip(arr, 0, 255).astype(np.uint8)


class Writer:
    """Пишем кадры прямо в ffmpeg, без промежуточных png."""

    def __init__(self, path, fps=FPS):
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", "%dx%d" % (W, H), "-r", str(fps), "-i", "-",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
            stdin=subprocess.PIPE)

    def add(self, frame):
        self.p.stdin.write(frame.tobytes())

    def close(self):
        self.p.stdin.close()
        self.p.wait()
