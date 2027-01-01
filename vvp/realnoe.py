#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОМБИ: реальные вставки поверх рисованных сцен v1. Движение в окне/фоне — ТОЛЬКО
лёгкий наезд 1,00→1,06 (пирог — 1,00→1,10) за план, без проигрывания видео (брифа п.2),
поэтому из каждого клипа берётся ОДИН стоп-кадр.

yadro/media.py не подходит без переделки ядра (завязан на yadro.proekt.P и yadro.risunok
другого движка) — свой простой ффмпег-ридер с кэшем по секундам, как допускает брифа п.4.1.

Материал качает шаг workflow (gh release download vvp2-archiv) в vvp/realnoe_raw/; здесь —
только извлечение стоп-кадра (кэш в vvp/realnoe_material/), кроп, приглушение/тон в палитре v1,
наезд и вклейка в текущий кадр сцены через d._image (тот же Image, что рисует scenes.py —
ImageDraw.Draw хранит ссылку на него в _image, так что paste() сразу уходит в общий слой)."""
import os
import subprocess

import numpy as np
from PIL import Image

from engine import S, W, H, GOLD, clamp

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "realnoe_raw")
CACHE = os.path.join(HERE, "realnoe_material")
os.makedirs(CACHE, exist_ok=True)

# имя файла в vvp2-archiv (без расширения) → (тип, секунда стоп-кадра | None = середина клипа,
# кроп-доли (слева, сверху, справа, снизу) | None). Секунды для pekarnya/uragan_* выбраны по
# контактным листам vvp2-kontakt (лист 1 — руки с тестом, листы 3/4 — ветер и крыша без провала).
MATERIAL = {
    "hronika_nyu_york": ("video", None, None),
    "foto_shanhay": ("photo", None, None),
    "hronika_berlin": ("video", None, None),
    "foto_san_paulu": ("photo", None, None),
    "foto_dubay": ("photo", None, None),
    "hronika_pekarnya": ("video", 13.0, None),
    "hronika_rynok_grinvich": ("video", None, None),
    "hronika_parikmakher": ("video", None, None),
    "foto_vrach_stetoskop": ("photo", None, None),
    "hronika_programmist": ("video", None, None),
    "hronika_zavod": ("video", None, None),
    "foto_staryy_velosiped": ("photo", None, None),
    "foto_kuhnya_1952": ("photo", None, None),
    "hronika_uragan_krysha": ("video", 2.0, (0.10, 0.0, 0.10, 0.0)),  # VOA — 10% по краям
    "hronika_uragan_navodnenie": ("video", 11.0, None),
    "hronika_stroyka_krany": ("video", None, None),
    "hronika_tysyachi_rabochih": ("video", None, None),
    "generation_pirog": ("photo_png", None, None),
    "foto_shanhay_ulica": ("photo", None, None),
    "foto_lyuksemburg_ulica": ("photo", None, None),
    "foto_polki_magazina": ("photo", None, None),
    "foto_gorod_zakat": ("photo", None, None),
}
EXT = {"photo": ".jpg", "photo_png": ".png", "video": ".mp4"}


def _raw_path(name):
    return os.path.join(RAW, name + EXT[MATERIAL[name][0]])


def _dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 6.0


def _still(name):
    """Стоп-кадр: для фото — сам файл, для видео — один кадр ffmpeg (кэш на диске)."""
    kind, tstamp, _ = MATERIAL[name]
    src = _raw_path(name)
    if kind != "video":
        return Image.open(src).convert("RGB")
    t = tstamp if tstamp is not None else max(0.5, _dur(src) * 0.5)
    # PNG, не mjpeg: у части клипов mjpeg-энкодер падает на "non full-range YUV" (odd width/range)
    dst = os.path.join(CACHE, "%s_%.1f.png" % (name, t))
    if not os.path.exists(dst):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                        "-frames:v", "1", "-pix_fmt", "rgb24", dst], check=True)
    return Image.open(dst).convert("RGB")


_loaded = {}


def _load(name):
    if name not in _loaded:
        im = _still(name)
        crop = MATERIAL[name][2]
        if crop:
            l, t, r, b = crop
            w, h = im.size
            im = im.crop((int(w * l), int(h * t), int(w * (1 - r)), int(h * (1 - b))))
        _loaded[name] = im
    return _loaded[name]


def _cover(im, w, h):
    """Масштаб с обрезкой под прямоугольник (без чёрных полей)."""
    w, h = max(2, int(w)), max(2, int(h))
    sw, sh = im.size
    k = max(w / sw, h / sh)
    nw, nh = max(1, int(sw * k) + 1), max(1, int(sh * k) + 1)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def _dim_tone(im, dim, tone):
    a = np.asarray(im).astype(np.float32) * dim
    if tone:
        a = a * 0.8 + np.array(tone, dtype=np.float32) * 0.2
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _naezd(t, dur, k1=1.06):
    p = clamp(t / max(0.15, dur))
    return 1.00 + (k1 - 1.00) * p


def okno(d, name, cx, cy, w, h, t, dur, border=GOLD, r=0, k1=1.06):
    """Окно в свободной зоне рисованной сцены: стоп-кадр с наездом + тонкая рамка v1 (2 px)."""
    frame = _cover(_load(name), w * _naezd(t, dur, k1), h * _naezd(t, dur, k1)).convert("RGBA")
    base = d._image
    x0, y0 = int(cx - frame.size[0] / 2), int(cy - frame.size[1] / 2)
    base.paste(frame, (x0, y0))
    d.rounded_rectangle([int((cx - w / 2) * S), int((cy - h / 2) * S),
                        int((cx + w / 2) * S), int((cy + h / 2) * S)],
                        radius=int(r * S), outline=border + (255,), width=int(2 * S))


def fon(d, name, t, dur, dim=0.45, tone=(20, 60, 120)):
    """Полный кадр ПОД рисованными элементами сцены — приглушён и тонирован в палитре v1."""
    frame = _cover(_load(name), W * _naezd(t, dur), H * _naezd(t, dur))
    frame = _dim_tone(frame, dim, tone).convert("RGBA")
    d._image.paste(frame, (0, 0))


def fon_polny(d, name, t, dur):
    """Полный кадр БЕЗ приглушения — замена «серого прямоугольника» (ловушка 3/стройка)."""
    frame = _cover(_load(name), W * _naezd(t, dur), H * _naezd(t, dur)).convert("RGBA")
    d._image.paste(frame, (0, 0))
