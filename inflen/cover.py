#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Три обложки 1280x720 тем же движком, что и ролик (единый стиль канала)."""
import os
import numpy as np
from PIL import Image
import engine as E
from engine import (W, H, S, CYAN, GOLD, RED, MINT, WHITE, GREY, font, layer, background, finish,
                    blur_glow, rr, circle, line)
from engine import coin, human, house, crane
import scenes as SC

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def save(im, name):
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, name), quality=94)
    print("обложка", name)


def cover_a():
    im, d = layer()
    d.text((960 * S, 230 * S), "В 1923 ГОДУ БУХАНКА ХЛЕБА", font=font(62, 800), anchor="mm", fill=WHITE + (255,))
    d.text((960 * S, 360 * S), "СТОИЛА 200 000 000 000", font=font(96, 800, True), anchor="mm", fill=GOLD + (255,))
    d.text((960 * S, 470 * S), "И ЭТО КАСАЕТСЯ ТЕБЯ", font=font(78, 800), anchor="mm", fill=RED + (255,))
    rr(d, (620, 560, 1300, 650), 20, fill=CYAN + (240,))
    d.text((960 * S, 605 * S), "ИНФЛЯЦИЯ ПРОСТЫМИ СЛОВАМИ", font=font(42, 800), anchor="mm", fill=(8, 14, 30, 255))
    cx, cy = 960, 840
    d.ellipse([(cx - 230) * S, (cy - 110) * S, (cx + 230) * S, (cy + 110) * S], fill=(196, 146, 76, 255))
    d.ellipse([(cx - 230) * S, (cy - 110) * S, (cx + 230) * S, (cy + 40) * S], fill=(236, 196, 126, 255))
    im = blur_glow(im, 22, 0.55)
    return finish(background(1.2, (28, 18, 8), 1.0), im, 1.2, 0, 0, 0, 4)


def cover_b():
    im, d = layer()
    d.text((960 * S, 190 * S), "ФОКУС, КОТОРЫЙ ОТ ТЕБЯ ПРЯЧУТ", font=font(58, 800), anchor="mm", fill=CYAN + (255,))
    d.text((960 * S, 330 * S), "БЫЛО 1 КГ", font=font(104, 800), anchor="mm", fill=WHITE + (255,))
    d.text((960 * S, 460 * S), "СТАЛО 900 Г", font=font(104, 800), anchor="mm", fill=RED + (255,))
    d.text((960 * S, 580 * S), "ЦЕНА ТА ЖЕ", font=font(74, 800), anchor="mm", fill=GOLD + (255,))
    for i, (x, sh) in enumerate(((620, 0.0), (1300, 1.0))):
        w = 230 * (1 - 0.18 * sh)
        h = 280 * (1 - 0.14 * sh)
        rr(d, (x - w / 2, 900 - h / 2, x + w / 2, 900 + h / 2), 12, fill=(62, 110, 180, 255))
        rr(d, (x - w / 2 + 10, 900 - h * 0.1, x + w / 2 - 10, 900 + h * 0.26), 8, fill=(240, 245, 255, 240))
        d.text((x * S, (900 + h * 0.08) * S), "1 КГ" if sh == 0 else "900 Г", font=font(32, 800), anchor="mm",
               fill=(20, 30, 54, 255))
    im = blur_glow(im, 22, 0.55)
    return finish(background(3.4, (20, 14, 34), 1.0), im, 3.4, 0, 0, 0, 4)


def cover_c():
    im, d = layer()
    rr(d, (560, 110, 1360, 196), 18, fill=RED + (240,))
    d.text((960 * S, 153 * S), "ИНФЛЯЦИЯ ПРОСТЫМИ СЛОВАМИ", font=font(44, 800), anchor="mm", fill=(255, 255, 255, 255))
    d.text((960 * S, 320 * S), "НАЛОГ, КОТОРЫЙ", font=font(92, 800), anchor="mm", fill=WHITE + (255,))
    d.text((960 * S, 440 * S), "НИКТО НЕ ОБЪЯВЛЯЛ", font=font(92, 800), anchor="mm", fill=GOLD + (255,))
    d.text((960 * S, 560 * S), "а ты платишь его каждый день", font=font(44, 700), anchor="mm", fill=GREY + (255,))
    for i in range(5):
        k = i / 4.0
        w = 420 * (1 - 0.42 * k)
        h = 190 * (1 - 0.42 * k)
        x = 500 + i * 230
        rr(d, (x - w / 2, 860 - h / 2, x + w / 2, 860 + h / 2), 10, fill=(206, 188, 142, 255))
        d.ellipse([(x - w * 0.16) * S, (860 - h * 0.26) * S, (x + w * 0.02) * S, (860 + h * 0.26) * S],
                  outline=(120, 100, 60, 255), width=int(3 * S))
    im = blur_glow(im, 22, 0.55)
    return finish(background(5.0, (26, 16, 20), 1.0), im, 5.0, 0, 0, 0, 4)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save(cover_a(), "oblozhka_A.jpg")
    save(cover_b(), "oblozhka_B.jpg")
    save(cover_c(), "oblozhka_C.jpg")
