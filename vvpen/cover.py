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
    d.text((960 * S, 300 * S), "$29 TRILLION", font=font(170, 800, True), anchor="mm", fill=GOLD + (255,))
    d.text((960 * S, 430 * S), "WHAT THIS NUMBER REALLY IS", font=font(86, 800), anchor="mm", fill=WHITE + (255,))
    d.text((960 * S, 530 * S), "AND WHY IT LIES TO YOU", font=font(86, 800), anchor="mm", fill=RED + (255,))
    rr(d, (660, 600, 1260, 690), 20, fill=CYAN + (240,))
    d.text((960 * S, 645 * S), "GDP IN PLAIN WORDS", font=font(42, 800), anchor="mm", fill=(8, 14, 30, 255))
    for i in range(7):
        coin(d, 240 + i * 36, 820 + (i % 3) * 30, 26, 220)
    im = blur_glow(im, 24, 0.6)
    return finish(background(1.2, (10, 18, 40), 1.1), im, 1.2, 0, 0, 0, 4)


def cover_b():
    im, d = layer()
    d.text((960 * S, 180 * S), "GDP IN PLAIN WORDS", font=font(64, 800), anchor="mm", fill=CYAN + (255,))
    d.text((960 * S, 330 * S), "3 TRAPS", font=font(120, 800), anchor="mm", fill=WHITE + (255,))
    d.text((960 * S, 460 * S), "NOBODY EXPLAINS", font=font(100, 800), anchor="mm", fill=GOLD + (255,))
    for i, (txt, col) in enumerate((("ONLY NEW THINGS", RED), ("ONLY WHAT IS SOLD", GOLD), ("DISASTER = GROWTH", MINT))):
        x = 360 + i * 600
        rr(d, (x - 260, 580, x + 260, 700), 18, fill=(14, 24, 48, 240))
        rr(d, (x - 260, 580, x - 252, 700), 4, fill=col + (255,))
        d.text((x * S, 620 * S), "%d" % (i + 1), font=font(44, 800, True), anchor="mm", fill=col + (255,))
        f = E.fit_font(d, txt, 480, 40, 800)
        d.text((x * S, 672 * S), txt, font=f, anchor="mm", fill=WHITE + (255,))
    house(d, 420, 1000, 300, (54, 78, 128), 255)
    crane(d, 1500, 1000, 300, 255)
    im = blur_glow(im, 22, 0.55)
    return finish(background(3.4, (12, 16, 38), 1.0), im, 3.4, 0, 0, 0, 4)


def cover_c():
    im, d = layer()
    d.text((960 * S, 250 * S), "A HURRICANE WIPED OUT A CITY —", font=font(84, 800), anchor="mm", fill=WHITE + (255,))
    d.text((960 * S, 360 * S), "AND THE ECONOMY GREW", font=font(84, 800), anchor="mm", fill=MINT + (255,))
    d.text((960 * S, 480 * S), "HOW?", font=font(130, 800), anchor="mm", fill=GOLD + (255,))
    SC.graph(d, 1120, 950, 640, 330, [(i / 12.0, 0.12 + 0.8 * (i / 12.0) ** 1.5) for i in range(13)], 1.0, MINT, "ВВП")
    for i, (x, w) in enumerate(((300, 230), (520, 180))):
        rr(d, (x - w / 2, 950 - w * 0.5, x + w / 2, 950), 6, fill=(70, 80, 116, 255))
    crane(d, 700, 950, 300, 255)
    rr(d, (560, 110, 1360, 190), 18, fill=RED + (240,))
    d.text((960 * S, 150 * S), "GDP IN PLAIN WORDS", font=font(44, 800), anchor="mm", fill=(255, 255, 255, 255))
    im = blur_glow(im, 22, 0.55)
    return finish(background(5.0, (14, 20, 36), 1.0), im, 5.0, 0, 0, 0, 4)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save(cover_a(), "oblozhka_A.jpg")
    save(cover_b(), "oblozhka_B.jpg")
    save(cover_c(), "oblozhka_C.jpg")
