#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v01 «КИНО ВО ВЕСЬ КАДР» (БРИФ-10-ВАРИАНТОВ.md, «ЭТАП СТИЛЬ-КАДРОВ», макет v01).
Три неподвижных кадра T1/T2/T3 по точному макету — см. docstring styl_common.py."""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

WHITE = (240, 238, 234)
BLACK = (10, 10, 10)
AMBER = (235, 180, 70)

# декларация кеглей (гейт «кегль по макету ±10%», styl_gates.py)
DECLARED_PX = {"T1": {"ИЮЛЬ 2026": 220, "конец": 70}, "T2": {"цитата (3 строки)": 150},
               "T3": {"РАЗДЕЛ": 260}}
# гейт контраста T2 (его слово 31.12 круг 2 — ОБЯЗАТЕЛЕН для всех вариантов, styl_gates.py)
TEXT_BOX_T2 = (300, 230, 1620, 800)
TEXT_COLOR_T2 = AMBER


def _finish(im):
    """общая кинокоррекция v01: teal-orange + кинокадр 2.39 (чёрные полосы) + виньетка + зерно."""
    im = S.teal_orange(im, 0.4)
    im = S.letterbox(im)
    im = S.vignette_rgb(im, 0.25)
    im = S.grain_rgb(im, 0.5, 0.04)
    return im


def frame_T1():
    bg = S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)
    canvas = _finish(bg).convert("RGBA")
    lay_main = S.text_layer_px("ИЮЛЬ 2026", "head", 220, WHITE, 120, 760, anchor="ls", track=0.01)
    lay_main = S.rotate_about(lay_main, -2.0, (120, 760))
    lay_main_sh = S.text_layer_px("ИЮЛЬ 2026", "head", 220, BLACK, 128, 768, anchor="ls", track=0.01)
    lay_main_sh = S.rotate_about(lay_main_sh, -2.0, (128, 768))
    sub_text = "конец"
    lay_sub = S.text_layer_px(sub_text, "head_r", 70, WHITE, 120, 845, anchor="ls", track=0.02)
    lay_sub = S.rotate_about(lay_sub, -2.0, (120, 845))
    lay_sub_sh = S.text_layer_px(sub_text, "head_r", 70, BLACK, 124, 849, anchor="ls", track=0.02)
    lay_sub_sh = S.rotate_about(lay_sub_sh, -2.0, (124, 849))
    out = C.over(canvas, lay_main_sh, lay_main, lay_sub_sh, lay_sub)
    return out.convert("RGB")


def frame_T2():
    # круг 3 (его слово 31.12 — лицо всё ещё не крупно): круг 2 (vzoom=1.3,cx=0.66,cy=0.08) ушёл мимо
    # лица в стену — перезум МЕНЬШЕ (риск промаха при экстремальном зуме без возможности смотреть кадр
    # на ПК), от координат круга 1 (vzoom=0.45,cx=0.5,cy=0.18 — лицо было видно, но некрупно).
    bg = S.frame_src(S.MOLFAR_A, tt=1.0, d=3.0, vzoom=0.7, cx=0.58, cy=0.15)
    canvas = _finish(bg).convert("RGBA")
    xs = (-60, 0, 60)
    ys = (390, 570, 750)   # круг 1: строки 150px накладывались друг на друга при шаге 70px — разнесены на 180px
    backing = S.text_backing_box(TEXT_BOX_T2, alpha=0.72, pad=40)   # круг 3: 0.55 давал 4.3:1 — мало (его слово 31.12: нужно >=4.5:1)
    lays = [backing]
    for (ln, dx, y) in zip(S.QUOTE_T2_LINES, xs, ys):
        lays.append(S.text_layer_px(ln.upper(), "head", 150 if len(ln) < 18 else 118, AMBER,
                                     W / 2 + dx, y, anchor="ms", track=0.015))
    out = C.over(canvas, *lays)
    return out.convert("RGB")


def frame_T3():
    base = S.ua_map(size=(W, H), west_fill=(70, 60, 24), west_outline=(214, 170, 70),
                     other_fill=(18, 26, 48), other_outline=(214, 170, 70), sea_fill=(10, 16, 34))
    canvas = _finish(base).convert("RGBA")
    word_layer = S.text_layer_px(S.WORD_T3, "head", 260, WHITE, W / 2, H * 0.5, anchor="ms", track=0.02)
    y_split = int(H * 0.5 - 90)
    word_layer = S.split_shift(word_layer, shift=18, y_split=y_split)
    seam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    from PIL import ImageDraw as _ID
    _ID.Draw(seam).rectangle([0, y_split - 2, W, y_split + 2], fill=(0, 0, 0, 160))   # круг 2: сделать разрез заметнее (его слово 31.12 — «разрез отсутствует»)
    out = C.over(canvas, seam, word_layer)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v01", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3})
