# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» — КОНТЕЙНЕРЫ для источников ниже порога (видео <1000px, фото <1600px,
п.1.2.1 брифа ВВП-2). Свой модуль, своя геометрия и подложка — НЕ копия yadro/kanaly/politiki/scena9.py
(там пять раскладок и блюр самого источника под рамкой; здесь — одна раскладка, подложка — отдельная
картинка «стол экономиста» из генерации №2, она же подложка ВСЕХ контейнеров ролика, п.2.20 брифа).

ДОПУЩЕНИЕ (бриф неоднозначен, взято простейшее прочтение, см. доклад агента): пока генерация №2 не
готова (её делает следующий круг), подложкой служит процедурный тёмно-синий градиент — тот же приём,
которым держится фирменный синий фон версии 1 (п.1.2.10: синий остаётся узнаваем ТОЛЬКО в подложке
контейнеров и плашках). Как только ассет появится в архиве, он подставится сам — проверка ниже.
"""
import numpy as np
from PIL import Image, ImageDraw

from yadro import risunok as C
from yadro.media import resolve_asset

PODLOZHKA_ASSET = "podlozhka_stol_ekonomista"   # генерация №2 (п.2.20) — условное имя, заполнит след. круг
SINIY = (10, 16, 36)
SINIY2 = (22, 34, 64)

_bg_cache = {}


def _gradient_fallback(w, h):
    key = (w, h)
    if key in _bg_cache:
        return _bg_cache[key]
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array(SINIY2, dtype=np.float32); bot = np.array(SINIY, dtype=np.float32)
    g = top * y + bot * (1 - y)
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB")
    _bg_cache[key] = im
    return im


def backdrop(out_w, out_h):
    """подложка под все контейнеры фильма — одна и та же картинка «стол экономиста» (генерация №2);
    запасной процедурный градиент, пока ассета нет в архиве."""
    path = resolve_asset(PODLOZHKA_ASSET)
    if path:
        im = Image.open(path).convert("RGB")
        return C.cover(im, (out_w, out_h), 0.5, 0.42)
    return _gradient_fallback(out_w, out_h).resize((out_w, out_h), Image.LANCZOS)


def _rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return m


def okno(src_img_fn, src_size, t, dur, out_w, out_h, dim=0.0):
    """одно окно 16:9, центр чуть правее центра кадра — левая треть кадра остаётся свободной под
    подпись/плашку (своя геометрия, не окно-под-углом politiki). Подложка темнится через dim,
    само окно — всегда в полной яркости (его слово 30.12, то же правило взято и для этого канала);
    лёгкий наезд внутри окна — «движение в каждом кадре» (п.1.2.5)."""
    bg = backdrop(out_w, out_h)
    if dim > 0:
        bg = C.fade(bg, 1 - min(float(dim), 0.7))
    ww = int(out_w * 0.56); wh = int(ww * 9 / 16)
    cx, cy = int(out_w * 0.60), out_h // 2
    frame_img = src_img_fn(0.0)   # одно окно — текущий кадр источника, без доп. смещения по времени
    cropped = C.kb(frame_img, t, zoom=0.08 / max(dur, 0.1), cx=0.5, cy=0.42, size=(ww, wh))
    shadow, pad = C.shadow_box((ww, wh), blur=26, a=150)
    canvas = bg.convert("RGBA")
    canvas.alpha_composite(shadow, (cx - ww // 2 - pad, cy - wh // 2 - pad))
    mask = _rounded_mask(ww, wh, 14)
    card = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
    card.paste(cropped.convert("RGB"), (0, 0))
    card.putalpha(mask)
    canvas.alpha_composite(card, (cx - ww // 2, cy - wh // 2))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([cx - ww // 2, cy - wh // 2, cx + ww // 2, cy + wh // 2], radius=14,
                         outline=(230, 238, 255, 180), width=3)
    return canvas.convert("RGB")
