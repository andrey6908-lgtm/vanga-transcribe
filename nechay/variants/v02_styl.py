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

# круг 6 (его слово 31.12, НЕ ПРИНЯТ: «гейт заставил раздуть экран, зал пропал»; в брифе теперь явно:
# «для v02/v04/v06/v08 порог площади 35%, макет главнее гейта» — ВОЗВРАТ к точным числам макета):
# центральный 1180x660 центр (960,470); боковые 620x350 центры (280,430)/(1640,430) — круги 3-5 (раздутый
# экран на 60-77% кадра) ОТМЕНЕНЫ.
CENTER_BOX = (370, 140, 1550, 800)     # 1180x660 центр (960,470)
# его слово 31.12 круг 6: «боковые ЦЕЛИКОМ в кадре» — у буквальных центров макета (280,430)/(1640,430)
# при ширине 620 половина (310) больше расстояния центра до края (280) — 30px среза ПО САМИМ ЧИСЛАМ
# макета; центры сдвинуты на эти же 30px внутрь (310/1610), чтобы требование «целиком видно» было
# выполнено буквально, размер и всё остальное — как в макете.
LEFT_BOX = (0, 255, 620, 605)          # 620x350 центр (310,430)
RIGHT_BOX = (1300, 255, 1920, 605)     # 620x350 центр (1610,430)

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
    canvas = _base_room()
    canvas = C.over(canvas, _dust_rays(960, 120))
    canvas = canvas.convert("RGB")
    canvas = _place_screen(canvas, CENTER_BOX, S.frame_src(S.PUTIN_B, size=_box_size(CENTER_BOX)), trapezoid=True)
    canvas = _place_screen(canvas, LEFT_BOX, S.frame_src(S.UZHHOROD, size=_box_size(LEFT_BOX)), trapezoid=True)
    canvas = _place_screen(canvas, RIGHT_BOX, S.frame_src(S.LVIV, size=_box_size(RIGHT_BOX)), trapezoid=True)
    canvas = _floor_reflect(canvas)   # круг 6: вернуть (пропало при раздутом экране кругов 3-5)
    canvas = canvas.convert("RGBA")
    backing = S.text_backing_box((640, 900, 1280, 960), alpha=0.5, pad=20)
    cap = S.text_layer_px("конец июля 2026", "head_r", 46, WHITE, W / 2, 955, anchor="ms", track=0.08)
    out = C.over(canvas, backing, cap)
    return out.convert("RGB")


def frame_T2():
    canvas = _base_room()
    canvas = canvas.convert("RGB")
    # круг 2 (гейт контраста, его слово 31.12 — обязателен для T2 всех вариантов) + круг 6 (его слово:
    # «сохранить» контраст T2, порог площади для v02 теперь 35% — можно вернуть ровно 40%, как в макете):
    # «экраны за текстом притемнены на 40%» — относится ко всем трём экранам, не только боковым.
    canvas = _place_screen(canvas, CENTER_BOX, S.frame_src(S.MOLFAR_A, size=_box_size(CENTER_BOX), vzoom=0.25, cy=0.3),
                            trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, LEFT_BOX, S.frame_src(S.MOLFAR_B, size=_box_size(LEFT_BOX)), trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, RIGHT_BOX, S.frame_src(S.YASENOV, size=_box_size(RIGHT_BOX)), trapezoid=True, dim=0.4)
    canvas = _floor_reflect(canvas)   # круг 6: вернуть
    canvas = canvas.convert("RGBA")
    lines = ["…сети под именем совсем другого", "человека. карпатского мольфара…"]
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.5, pad=36)
    glow1w, sharp1w = S.glow_pair(lines[0].upper(), "head_l", 96, WHITE, W / 2, 500, anchor="ms", track=0.01, radius=16)
    glow2w, sharp2w = S.glow_pair(lines[1].upper(), "head_l", 96, WHITE, W / 2, 670, anchor="ms", track=0.01, radius=16)
    out = C.over(canvas, backing, glow1w, glow2w, sharp1w, sharp2w)
    return out.convert("RGB")


def frame_T3():
    canvas = _base_room().convert("RGB")
    hologram = S.ua_map(size=_box_size(CENTER_BOX), west_fill=(0, 90, 95), west_outline=TURQ,
                         other_fill=(4, 4, 6), other_outline=TURQ, sea_fill=(2, 2, 4))
    canvas = _place_screen(canvas, CENTER_BOX, hologram, trapezoid=True)
    canvas = _place_screen(canvas, LEFT_BOX, S.frame_src(S.CARPATHIANS, size=_box_size(LEFT_BOX)), trapezoid=True, dim=0.4)
    canvas = _place_screen(canvas, RIGHT_BOX, S.frame_src(S.DEATH, size=_box_size(RIGHT_BOX)), trapezoid=True, dim=0.4)
    canvas = C.over(canvas.convert("RGBA"), _screen_glow(CENTER_BOX, TURQ, blur=60, alpha=70))
    # круг 6 (его слово: «РАЗДЕЛ» НАД экраном, не внутри): физически у 180px слова (капхайт ~148px) и
    # экрана с верхом на y=140 при безопасной зоне 96px нет позиции, где слово целиком НАД экраном И
    # целиком внутри поля — ближе к «над», с минимальным заходом на верхнюю кромку экрана: верх буквы
    # ровно на границе безопасной зоны (y=244, верх=96), а не в середине экрана, как было (y=270).
    word = S.text_layer_px(S.WORD_T3, "head", 180, TURQ, W / 2, 244, anchor="ms", track=0.03)
    out = C.over(canvas, word)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v02", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
