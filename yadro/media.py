# -*- coding: utf-8 -*-
"""Материал фильма: поиск файла по имени из раскадровки, чтение видео по кадрам, вписывание в кадр.
Вида канала здесь нет."""
import fnmatch
import os
import re
import subprocess

import numpy as np
from PIL import Image, ImageFilter

from yadro import risunok as C
from yadro.proekt import P

W, H = C.W, C.H
FPS = P.fps

# ───────────────────────────────────────── поиск файла
VIDEO = (".mp4", ".mkv", ".webm", ".mov")
FOTO = (".jpg", ".jpeg", ".png", ".webp")
ZVUK = (".wav", ".mp3", ".m4a", ".ogg")
_INDEX = None
_NAIDENO = {}


def _index():
    """все файлы материала по порядку: порядок обхода диска от машины к машине разный, а файл
    на один и тот же номер обязан находиться один и тот же."""
    global _INDEX
    if _INDEX is None:
        _INDEX = []
        for d in [P.archiv] + [P.path(x) for x in P.get("dop_papki", [])]:
            for root, _d, files in os.walk(d):
                _INDEX += [os.path.join(root, f) for f in files if f.lower().endswith(VIDEO + FOTO + ZVUK)]
        _INDEX.sort()
    return _INDEX


def _ves(path):
    ext = os.path.splitext(path)[1].lower()
    return 0 if ext in VIDEO else 1 if ext in FOTO else 2


def podhodyat(asset, puti):
    """подходящие файлы из списка, лучшие первыми: точное имя → «_<id>» с границей → начало имени с границей.
    Граница обязательна: «golos_1» не должен находить «golos_10», «krym» — «krymG1»."""
    names = [(p, os.path.basename(p)) for p in puti]
    pats = P.get("psevdonimy", {}).get(asset)
    if pats:
        return [p for pat in pats for p, n in names if fnmatch.fnmatch(n, pat)]
    a = re.escape(asset)
    for test in (lambda n: n == asset or os.path.splitext(n)[0] == asset,
                 re.compile("_" + a + r"(?![A-Za-z0-9])").search,
                 re.compile(a + r"(?![A-Za-z0-9])").match):
        hit = sorted((p for p, n in names if test(n)), key=lambda p: (_ves(p), p))
        if hit: return hit
    ima, ext = os.path.splitext(asset)      # «<id>.mp4» в разметке — это «raw5_<id>_название.mp4» в релизе
    return podhodyat(ima, puti) if ext.lower() in VIDEO else []


def kandidaty(asset):
    return podhodyat(asset, _index())


def resolve_asset(asset):
    """путь к файлу или None — заглушки нет, без файла проверки не пускают фильм в рендер."""
    if not asset: return None
    if asset == "голос": return P.golos
    if asset not in _NAIDENO: _NAIDENO[asset] = next(iter(kandidaty(asset)), None)
    return _NAIDENO[asset]


# ───────────────────────────────────────── чтение видео: родной размер, один декодер на кусок
_PROBE = {}


def _probe_video(path):
    if path in _PROBE: return _PROBE[path]
    out = subprocess.run([C.ffmpeg(), "-nostdin", "-i", path], capture_output=True, text=True).stderr
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", out)
    if not m: raise RuntimeError("МАТЕРИАЛ: в файле нет видео — %s" % path)
    md = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", out)
    dur = int(md.group(1)) * 3600 + int(md.group(2)) * 60 + float(md.group(3)) if md else None
    _PROBE[path] = (int(m.group(1)), int(m.group(2)), dur)
    return _PROBE[path]


def razmer(asset):
    """(ширина, высота) исходника."""
    path = resolve_asset(asset)
    if not path: raise RuntimeError("МАТЕРИАЛ: нет файла %r" % asset)
    if path.lower().endswith(FOTO):
        with Image.open(path) as im: return im.size
    return _probe_video(path)[:2]


class Video:
    def __init__(self, path, src_start=0.0, fps=FPS):
        self.path = path; self.src_start = src_start; self.fps = max(1.0, fps)
        self.w, self.h, self.dur = _probe_video(path)
        self.p = None; self.i = -1; self.t_open = None; self.last = None; self.eof = False

    def _open(self, t):
        self.kill()
        ss = self.src_start + t
        if self.dur: ss = min(ss, max(0.0, self.dur - 0.6))
        self.p = subprocess.Popen([C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % ss,
                                   "-i", self.path, "-vf", "fps=%.3f" % self.fps,
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 7)
        self.t_open = t; self.i = -1; self.eof = False

    def at(self, t):
        want = int(round((t - (self.t_open or 0.0)) * self.fps)) if self.t_open is not None else 0
        if self.p is None or want < self.i or want - self.i > self.fps * 3:
            self._open(t); want = 0
        n = self.w * self.h * 3
        while self.i < want and not self.eof:
            raw = self.p.stdout.read(n)
            if len(raw) < n: self.eof = True; break
            self.last = Image.frombytes("RGB", (self.w, self.h), raw); self.i += 1
        if self.last is None:
            raise RuntimeError("МАТЕРИАЛ: видео не отдаёт кадры — %s, с %.2f" % (self.path, self.src_start + t))
        return self.last

    def kill(self):
        if self.p is not None:
            self.p.kill(); self.p.stdout.close(); self.p.wait()
            self.p = None


_VIDS = {}


def vid(asset, path, src_start=0.0, fps_read=FPS):
    """ключ — имя материала (как в kadr.used_files): по нему же close_unused решает, что закрыть."""
    key = (asset, round(src_start, 2), round(fps_read, 2))
    if key not in _VIDS: _VIDS[key] = Video(path, src_start=src_start, fps=fps_read)
    return _VIDS[key]


def close_unused(keep):
    """закрыть декодеры кусков, которых больше нет в кадре: иначе память облачной машины кончается."""
    for key in [k for k in _VIDS if k[0] not in keep]:
        _VIDS.pop(key).kill()


# ───────────────────────────────────────── вписывание и движение
def _trim_bars(im, thresh=14):
    """снять леттербокс/пиллербокс, запечённый в исходнике, по почти-чёрным полям у краёв; защита от
    перебора — не режем больше половины любой стороны (чтобы не съесть реально тёмный кадр)."""
    arr = np.asarray(im.convert("L"), dtype=np.float32)
    colmean = arr.mean(axis=0); rowmean = arr.mean(axis=1)
    cols = np.where(colmean > thresh)[0]; rows = np.where(rowmean > thresh)[0]
    if len(cols) < 10 or len(rows) < 10: return im
    x0, x1 = int(cols[0]), int(cols[-1]) + 1; y0, y1 = int(rows[0]), int(rows[-1]) + 1
    w, h = im.size
    if x1 - x0 < w * 0.5 or y1 - y0 < h * 0.5: return im
    if x0 == 0 and y0 == 0 and x1 == w and y1 == h: return im
    return im.crop((x0, y0, x1, y1))


def _frame_grain(im, seed, amount=0.02):
    rng = np.random.default_rng(int(seed * 1000) % 99991)
    w, h = im.size
    g = rng.normal(0, 1, (max(1, h // 2), max(1, w // 2))).astype(np.float32)
    g = np.kron(g, np.ones((2, 2), np.float32))[:h, :w]
    a = np.asarray(im.convert("RGB"), np.float32)
    a += g[:, :, None] * amount * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def cover_fit(im, out_w, out_h, crop_y=0.35, t_seed=0.0, trim=True, sharpen=True, grain_amt=0.02, zoom_extra=1.0):
    """режим cover «целиком» (п.1, 29.12): срезать запечённый леттербокс/пиллербокс → масштаб по
    бОльшей стороне (lanczos) → центр по ширине, кроп по высоте со сдвигом crop_y (0 — верх, 1 — низ;
    по умолчанию 0,35 — чуть выше центра, чтобы не резать головы) → лёгкий unsharp → зерно 2%.
    zoom_extra>1 — доп. зум для cut_logo (выгнать чужой знак за край кадра, 29.12, 4-й круг)."""
    if trim: im = _trim_bars(im)
    sw, sh = im.size
    scale = max(out_w / sw, out_h / sh) * zoom_extra
    nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
    im2 = im.resize((nw, nh), Image.LANCZOS)
    x0 = max(0, min(nw - out_w, (nw - out_w) // 2))
    y0 = max(0, min(nh - out_h, int((nh - out_h) * crop_y)))
    im2 = im2.crop((x0, y0, x0 + out_w, y0 + out_h))
    if sharpen: im2 = im2.filter(ImageFilter.UnsharpMask(radius=2, percent=50, threshold=3))
    if grain_amt > 0: im2 = _frame_grain(im2, t_seed, grain_amt)
    return im2


def _parse_motion(motion):
    """"zoom_in"/"zoom_out"/"pan_l"/"pan_r"/"slow"/"slow:0.5" → (вид, параметр замедления либо None)"""
    motion = motion or "zoom_in"
    if motion.startswith("slow"):
        parts = motion.split(":")
        factor = float(parts[1]) if len(parts) > 1 else 0.5
        return "slow", factor
    return motion, None


def _crop_src(im, crop):
    if not crop: return im
    w, h = im.size
    x0 = int(crop.get("x", 0.0) * w); y0 = int(crop.get("y", 0.0) * h)
    cw = max(2, int(crop.get("w", 1.0) * w)); ch = max(2, int(crop.get("h", 1.0) * h))
    x0 = min(max(0, x0), w - 2); y0 = min(max(0, y0), h - 2)
    return im.crop((x0, y0, min(w, x0 + cw), min(h, y0 + ch)))


def motion_img(base_img_fn, t, dur, motion, cx0=0.5, cy0=0.5, size=None):
    """Ken Burns по типу движения (zoom_in/zoom_out/pan_l/pan_r) ПОВЕРХ уже честно залитого (cover)
    изображения; base_img_fn(tt)->PIL.Image размера `size` целиком (для видео и фото интерфейс одинаков)."""
    size = size or (W, H)
    kind, _ = _parse_motion(motion)
    im = base_img_fn(t)
    if kind == "pan_l": return C.kb(im, dur, zoom=0.22 / max(dur, 0.1), cx=0.74 - 0.48 * C.clamp(t / max(dur, 0.1)), cy=cy0, size=size)
    if kind == "pan_r": return C.kb(im, dur, zoom=0.22 / max(dur, 0.1), cx=0.26 + 0.48 * C.clamp(t / max(dur, 0.1)), cy=cy0, size=size)
    if kind == "zoom_out": return C.kb(im, dur - t, zoom=0.14 / max(dur, 0.1), cx=cx0, cy=cy0, size=size)
    return C.kb(im, t, zoom=0.14 / max(dur, 0.1), cx=cx0, cy=cy0, size=size)   # zoom_in / slow (замедление — в выборке кадра источника)
