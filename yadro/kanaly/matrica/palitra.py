# -*- coding: utf-8 -*-
"""Стиль канала МАТРИЦА ВЛАСТИ (фильм «Алмазы не вечны»): бумага, чернила, бордо, машинопись.
Палитра и шрифты — здесь; рисование — в sceny.py. Два канала не делят ни то, ни другое."""
import os

from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

BUMAGA = (246, 241, 230)          # бумага (лист)
BUMAGA_TEN = (224, 217, 201)      # чуть темнее — тень сгиба/поля
CHERNILA = (24, 22, 20)           # чернила (основной текст)
BORDO = (122, 28, 38)             # бордовые пометки/подчёркивания/печать
BORDO_TEMNO = (86, 18, 26)
SERYY_PODPIS = (90, 86, 80)       # подпись окна, мелкая машинопись

_FC = {}

_FILES = {
    "mono": "PTMono-Regular.ttf",       # машинопись — PT Mono
    "serif": "PTSerif-Regular.ttf",     # антиква — PT Serif
    "serif_b": "PTSerif-Bold.ttf",
    "serif_i": "PTSerif-Italic.ttf",
}


def font(kind, size):
    """kind: mono · serif · serif_b · serif_i"""
    size = max(4, int(round(size)))
    k = (kind, size)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(os.path.join(FONTS, _FILES[kind]), size)
    return _FC[k]
