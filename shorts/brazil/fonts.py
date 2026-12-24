"""Загрузка шрифтов Montserrat (кириллица)."""
import os
from PIL import ImageFont

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
BOLD = os.path.join(FONT_DIR, "Montserrat-Bold.ttf")
EXTRABOLD = os.path.join(FONT_DIR, "Montserrat-ExtraBold.ttf")

_cache = {}


def bold(size):
    key = ("b", size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(BOLD, size)
    return _cache[key]


def extrabold(size):
    key = ("eb", size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(EXTRABOLD, size)
    return _cache[key]
