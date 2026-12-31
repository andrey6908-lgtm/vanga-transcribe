#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v02 «ТЁМНЫЙ ЗАЛ С ЭКРАНАМИ» (БРИФ-10-ВАРИАНТОВ.md, макет v02; круг 6, его слово
31.12 — точные размеры макета, не раздутый под гейт центральный экран: для v02/v04/v06/v08 порог
площади 35%, см. styl_gates.MAIN_FRAC_MIN).
Упрощение (см. styl_common.py docstring): перспектива всех трёх экранов — трапеция (не поворот: поворот
с expand=True раздувал бы бокс за край кадра при центрах макета, см. LEFT_BOX/RIGHT_BOX) и не полная
проекция; частицы пыли — один мягкий световой конус, не система частиц."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

BLACK = (6, 6, 8)
WHITE = (240, 240, 244)
BLUE_GLOW = (120, 200, 255)
TURQ = (0, 220, 230)

# круг 7 (его слово 31.12: «боковые легли ПОВЕРХ центрального, перспективы нет, пол — пятно»; в
# брифе раздел «ИСПРАВЛЕНИЕ МАКЕТА v02» — новые числа БЕЗ пересечений): центр 1000x560 центр
# (960,470); боковые 380x215, разнесены по краям так, чтобы боксы геометрически НЕ пересекались
# (круги 3-6 — другие размеры/позиции — ОТМЕНЕНЫ).
CENTER_BOX = (460, 190, 1460, 750)     # 1000x560 центр (960,470)
LEFT_BOX = (40, 363, 420, 577)         # 380x215 центр (230,470) — без пересечения с центром (x<460)
RIGHT_BOX = (1500, 363, 1880, 577)     # 380x215 центр (1690,470) — без пересечения (x>1460)

DECLARED_PX = {"T1": 46, "T2": 96, "T3": 180}
TEXT_BOX_T2 = (260, 420, 1660, 740)
TEXT_COLOR_T2 = WHITE


def _box_size(box):
    x0, y0, x1, y1 = box
    return (x1 - x0, y1 - y0)


def _floor_reflect(im, split_y=760, blur=12, fade=0.4):
    top = im.crop((0, 0, W, split_y)).transpose(Image.FLIP_TOP_BOTTOM)
    refl = top.resize((W, H - split_y)).filter(ImageFilter.GaussianBlur(blur))
    blend = Image.blend(Image.new("RGB", refl.size, BLACK), refl.convert("RGB"), fade)
    out = im.copy()
    out.paste(blend, (0, split_y))
    return out


def _dust_rays(cx, top_y, height=420, width=760, alpha=0.10, color=(200, 212, 232)):
    grad = np.tile(np.linspace(255, 0, height).astype(np.uint8)[:, None], (1, width))
    col = Image.new("RGBA", (width, height), color + (0,))
    col.putalpha(Image.fromarray(grad, "L").point(lambda v: int(v * alpha)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(col, (int(cx - width / 2), int(top_y - height)), col)
    return lay


def _screen_glow(box, color, blur=40, alpha=90):
    x0, y0, x1, y1 = box
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([max(0, x0), max(0, y0), min(W, x1), min(H, y1)], fill=color + (alpha,))
    return glow.filter(ImageFilter.GaussianBlur(blur))


def _place_screen(canvas, box, content, trapezoid=False, angle=0.0, dim=0.0, frame=True):
    w, h = _box_size(box)
    im = content.resize((max(1, w), max(1, h)), Image.LANCZOS)
    if dim:
        im = Image.blend(im, Image.new("RGB", im.size, BLACK), dim)
    if trapezoid:
        im = S.trapezoid(im.convert("RGBA"), top_scale=0.94, bottom_scale=1.0)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    canvas = S.paste_rotated(canvas, im.convert("RGBA"), (cx, cy), angle=angle, shadow=False)
    if frame:
        d = ImageDraw.Draw(canvas)
        x0, y0, x1, y1 = box
        d.rectangle([max(0, x0), max(0, y0), min(W, x1), min(H, y1)], outline=(60, 62, 68), width=4)
        for yy in range(int(max(0, y0)), int(min(H, y1)), 5):
            d.line([(max(0, x0), yy), (min(W, x1), yy)], fill=(0, 0, 0, 30))
    return canvas


def _base_room():
    return Image.new("RGBA", (W, H), BLACK + (255,))


def frame_T1():
    # круг 7 (его слово 31.12: «z-порядок — боковые ПОЗАДИ»): сначала боковые экраны, центр — последним
    canvas = _base_room()
    canvas = C.over(canvas, _dust_rays(960, 190))
    canvas = canvas.convert("RGB")
    canvas = _place_screen(canvas, LEFT_BOX, S.frame_src(S.UZHHOROD, size=_box_size(LEFT_BOX)), trapezoid=True)
    canvas = _place_screen(canvas, RIGHT_BOX, S.frame_src(S.LVIV, size=_box_size(RIGHT_BOX)), trapezoid=True)
    canvas = _place_screen(canvas, CENTER_BOX, S.frame_src(S.PUTIN_B, size=_box_size(CENTER_BOX)), trapezoid=True)
    canvas = _floor_reflect(canvas, split_y=CENTER_BOX[3])
    canvas = canvas.convert("RGBA")
    backing = S.text_backing_box((640, 790, 1280, 850), alpha=0.5, pad=20)
    cap = S.text_layer_px("конец июля 2026", "head_r", 46, WHITE, W / 2, 845, anchor="ms", track=0.08)
    out = C.over(canvas, backing, cap)
    return out.convert("RGB")


def frame_T2():
    canvas = _base_room()
    canvas = canvas.convert("RGB")
    # круг 2 (гейт контраста) + круг 7 (z-порядок: боковые позади, центр поверх): «экраны за текстом
    # притемнены на 40%» — относится ко всем трём экранам.
    canvas = _place_screen(canvas, LEFT_BOX, S.frame_src(S.MOLFAR_B, size=_box_size(LEFT_BOX)), trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, RIGHT_BOX, S.frame_src(S.YASENOV, size=_box_size(RIGHT_BOX)), trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, CENTER_BOX, S.frame_src(S.MOLFAR_A, size=_box_size(CENTER_BOX), vzoom=0.25, cy=0.3),
                            trapezoid=True, dim=0.4)
    canvas = _floor_reflect(canvas, split_y=CENTER_BOX[3])
    canvas = canvas.convert("RGBA")
    lines = ["…сети под именем совсем другого", "человека. карпатского мольфара…"]
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.5, pad=36)
    glow1w, sharp1w = S.glow_pair(lines[0].upper(), "head_l", 96, WHITE, W / 2, 470, anchor="ms", track=0.01, radius=16)
    glow2w, sharp2w = S.glow_pair(lines[1].upper(), "head_l", 96, WHITE, W / 2, 640, anchor="ms", track=0.01, radius=16)
    out = C.over(canvas, backing, glow1w, glow2w, sharp1w, sharp2w)
    return out.convert("RGB")


def frame_T3():
    canvas = _base_room().convert("RGB")
    hologram = S.ua_map(size=_box_size(CENTER_BOX), west_fill=(0, 90, 95), west_outline=TURQ,
                         other_fill=(4, 4, 6), other_outline=TURQ, sea_fill=(2, 2, 4))
    canvas = _place_screen(canvas, LEFT_BOX, S.frame_src(S.CARPATHIANS, size=_box_size(LEFT_BOX)), trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, RIGHT_BOX, S.frame_src(S.DEATH, size=_box_size(RIGHT_BOX)), trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, CENTER_BOX, hologram, trapezoid=True)
    canvas = C.over(canvas.convert("RGBA"), _screen_glow(CENTER_BOX, TURQ, blur=60, alpha=70))
    # физически у 180px слова (капхайт ~148px) и экрана с верхом y=190 при безопасной зоне 96px нет
    # позиции целиком «над» и целиком в поле — верх буквы на границе безопасной зоны (96px)
    word = S.text_layer_px(S.WORD_T3, "head", 180, TURQ, W / 2, 244, anchor="ms", track=0.03)
    out = C.over(canvas, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v02", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
