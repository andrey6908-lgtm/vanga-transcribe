# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» — МОЗАИКА (решение режиссёра п.3, круг 2): 24–40 плиток-стоп-кадров из
уже скачанных клипов сцены 4. Плитка — ОДИН замороженный кадр источника (разные секунды одного и
того же клипа — не повтор по гейту «кадры»), кэш на процесс рендера: иначе декодер открывался бы
на каждый кадр видео заново."""
import random

from PIL import Image

from yadro.media import resolve_asset, vid, FPS

_TILES = {}


def _tile_src(asset, offset, size):
    """круг 3 п.Б.5: среди плиток сцены 4 теперь есть и ФОТО (foto_vrach_stetoskop — видео врача
    нигде не нашлось, п. материалы-дОбор) — не только видео, как в круге 2; по расширению файла."""
    key = (asset, offset, size)
    if key not in _TILES:
        path = resolve_asset(asset)
        if path.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            raw = Image.open(path).convert("RGB")
        else:
            v = vid(asset, path, src_start=offset, fps_read=FPS)
            raw = v.at(0.0)
        w, h = raw.size
        s = min(w, h)
        crop = raw.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
        _TILES[key] = crop.resize((size, size), Image.LANCZOS).convert("RGBA")
    return _TILES[key]


def build(assets, n, size):
    return [_tile_src(assets[i % len(assets)], 1.0 + 0.6 * (i // max(1, len(assets))), size) for i in range(n)]


def grid_positions(n, cell, cols=None):
    cols = cols or max(1, round(n ** 0.5 * 1.25))
    rows = (n + cols - 1) // cols
    tw, th = cols * cell, rows * cell
    return [((i % cols) * cell - tw / 2 + cell / 2, (i // cols) * cell - th / 2 + cell / 2) for i in range(n)]


def scatter_positions(n, spread, seed=7):
    rng = random.Random(seed)
    return [(rng.uniform(-spread, spread), rng.uniform(-spread, spread)) for _ in range(n)]
