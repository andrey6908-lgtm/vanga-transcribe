# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» — НАСТОЯЩАЯ карта мира (решение режиссёра п.2, круг 2): страны по
данным Natural Earth 1:50m (data/ne50.geojson — те же исходные данные, что у karta-brifing/
politiki/engine/karta.py, но код здесь СВОЙ: проекция, палитра, лупа Люксембурга — ничего не
скопировано). Страна подсвечивается заливкой по ISO_A3; крошечные страны (Люксембург) получают
выноску-лупу — увеличенный кружок с границей страны и линией-указателем к точке на карте."""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ne50.geojson")
LAT_TOP, LAT_BOTTOM = 78.0, -56.0   # обрезаем полярные области — так делает большинство плоских карт мира

_COUNTRIES = None


def _load():
    global _COUNTRIES
    if _COUNTRIES is None:
        raw = json.load(open(DATA, encoding="utf-8"))
        out = {}
        for f in raw["features"]:
            iso = f["properties"].get("ISO_A3")
            if not iso or iso == "-99":
                continue
            geom = f["geometry"]
            polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            # берём только внешний контур каждого кольца (дырки на масштабе мира не видны)
            rings = [poly[0] for poly in polys if poly]
            out.setdefault(iso, []).extend(rings)
        _COUNTRIES = out
    return _COUNTRIES


def _proj(lon, lat, w, h):
    x = (lon + 180.0) / 360.0 * w
    y = (LAT_TOP - lat) / (LAT_TOP - LAT_BOTTOM) * h
    return x, y


def _bbox(iso):
    rings = _load().get(iso, [])
    lons = [p[0] for r in rings for p in r]
    lats = [p[1] for r in rings for p in r]
    if not lons:
        return None
    return min(lons), min(lats), max(lons), max(lats)


def world_base(w, h, sea, land, border=None):
    """силуэт всех стран мира (одна заливка «суша», проекция ровно как у world()/zoom())."""
    im = Image.new("RGB", (w, h), sea)
    d = ImageDraw.Draw(im)
    for rings in _load().values():
        for ring in rings:
            pts = [_proj(lo, la, w, h) for lo, la in ring]
            if len(pts) >= 3:
                d.polygon(pts, fill=land, outline=border)
    return im


def highlight(im, iso, fill, outline=None, width=2):
    """закрасить одну страну поверх готовой карты — возвращает ту же картинку."""
    w, h = im.size
    d = ImageDraw.Draw(im)
    for ring in _load().get(iso, []):
        pts = [_proj(lo, la, w, h) for lo, la in ring]
        if len(pts) >= 3:
            d.polygon(pts, fill=fill, outline=outline or fill, width=width)
    return im


def marker_xy(iso, w, h):
    """точка-метка страны на карте размера w×h — центр её bbox (не центроид полигона, но для
    маленькой подписанной точки на карте мира этого достаточно)."""
    bb = _bbox(iso)
    if not bb:
        return w / 2, h / 2
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    return _proj(cx, cy, w, h)


def lupa(iso, size, pad_deg=1.4, bg=(255, 255, 255), fill=(255, 197, 61), outline=(20, 20, 24)):
    """кружок-лупа: увеличенный контур страны, обрезанный по кругу диаметром size."""
    bb = _bbox(iso)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size - 1, size - 1], fill=bg + (255,))
    if bb:
        x0, y0, x1, y1 = bb
        x0 -= pad_deg; x1 += pad_deg; y0 -= pad_deg; y1 += pad_deg
        sx = size / max(1e-6, x1 - x0); sy = size / max(1e-6, y1 - y0)
        for ring in _load().get(iso, []):
            pts = [((lo - x0) * sx, size - (la - y0) * sy) for lo, la in ring]
            if len(pts) >= 3:
                d.polygon(pts, fill=fill + (255,), outline=outline + (255,), width=3)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    im.putalpha(mask)
    ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([2, 2, size - 3, size - 3], outline=(240, 246, 255, 255), width=5)
    out = Image.alpha_composite(im, ring)
    return out
