#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Расслоение кадра на 4 буфера (БРИФ-СЛОИ-CAPCUT.md). Один проход сцены v1 пишет срезу все
четыре буфера (sloi.Buffers) через прокси sloi.SloyDraw — без второго прогона и без изменения
геометрии/анимации. render.py/scenes.py не трогаются; повторяет только ту часть их логики
(выбор активной сцены), что нужна, чтобы не редактировать render.frame()."""
import numpy as np
from PIL import Image

import engine as E
import scenes as SC
import sloi as SL
from engine import W, H, background, finish, blur_glow
from render import frame as original_frame  # истинный кадр основного рендера — эталон сравнения


def _darken_tail(img, t, total):
    """Повторяет затемнение конца ролика из render.frame() (после finish()), чтобы «сумма слоёв»
    и «основной кадр» сравнивались в одинаковых условиях на хвосте."""
    if t > total - 1.1:
        k = (t - (total - 1.1)) / 1.1
        a = np.asarray(img).astype(np.float32) * (1 - k)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return img


def layer_frame(t, tl, total):
    """Как render.frame(), но вместо одного содержимого — 4 буфера сразу.
    Возвращает (layers_finished: dict 01..04 -> PIL.Image RGBA в 1080p,
                sum_img: PIL.Image RGB — «сумма слоёв», для сравнения с original_frame(t))."""
    bufs = SL.Buffers()
    d = SL.SloyDraw(bufs)
    idx = None
    for i, b in enumerate(tl):
        if b["start"] <= t < b["start"] + b["dur"]:
            idx = i
            break
    if idx is None:
        if t < tl[0]["start"]:
            fx = SC.intro(d, t, tl[0]["start"])
        else:
            fx = SC.s23(d, tl[-1]["dur"] - 0.01, tl[-1]["dur"])
            fx["flash"] = 0.0
    else:
        b = tl[idx]
        fx = SC.SCENES[idx](d, t - b["start"], b["dur"]) or {}
        edge = min(t - b["start"], 10.0)
        if edge < 0.09:
            fx["flash"] = max(fx.get("flash", 0.0), 0.16 * (1 - edge / 0.09))
            fx["chroma"] = max(fx.get("chroma", 0.0), 0.5 * (1 - edge / 0.09))

    # свечение — так же, как в render.frame() (im = blur_glow(im, 20, 0.5)), но на каждый
    # буфер контента отдельно (01-доп., 02, 03, 04); фон arr свечения не получает — как в оригинале.
    glowed = {name: blur_glow(bufs.img[name], 20, 0.5) for name in ("fon", "risunok", "okna", "tekst")}

    arr = background(t, fx.get("tone"), fx.get("energy", 1.0))

    # «слой 01» готовый (без альфы) — фон + частицы/полнокадровые вставки, с теми же пост-эффектами,
    # что в оригинале получает ВЕСЬ кадр (finish() зовётся один раз на контент=01-доп.; альфа 01
    # всегда 255, поэтому chroma/shake/vignette/grain на неё ложатся так же, как на оригинал).
    img01 = finish(arr, glowed["fon"], t, fx.get("shake", 0.0), fx.get("chroma", 0.0), fx.get("flash", 0.0), 6.5)
    img01 = _darken_tail(img01, t, total)

    # сумма слоёв = тот же finish(), что в оригинале, но content = alpha-over(01-доп,02,03,04)
    # вместо одного общего im — это и есть approximация «не рендерить 4 раза» (брифа п.2.2).
    merged = glowed["fon"]
    for name in ("risunok", "okna", "tekst"):
        merged = Image.alpha_composite(merged, glowed[name])
    sum_img = finish(arr, merged, t, fx.get("shake", 0.0), fx.get("chroma", 0.0), fx.get("flash", 0.0), 6.5)
    sum_img = _darken_tail(sum_img, t, total)

    layers_1080 = {
        "01_fon": img01.convert("RGB"),
        "02_risunok": glowed["risunok"].resize((W, H), Image.LANCZOS),
        "03_okna": glowed["okna"].resize((W, H), Image.LANCZOS),
        "04_tekst": glowed["tekst"].resize((W, H), Image.LANCZOS),
    }
    return layers_1080, sum_img
