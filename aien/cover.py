#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Три обложки 1280x720 тем же движком, что и ролик (единый стиль канала)."""
import os
import numpy as np
from PIL import Image
from engine import (W, H, S, CYAN, GOLD, RED, MINT, WHITE, GREY, font, layer, background, finish,
                    blur_glow, rr, circle, line, money, fit_font)
import scenes as SC

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def save(im, name):
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, name), quality=94)
    print("обложка", name)


def plate(d, txt=u"IN PLAIN WORDS", y=640, col=CYAN, size=42):
    f = fit_font(d, txt, 1500, size, 800)
    w = d.textlength(txt, font=f) / S + 96
    rr(d, (960 - w / 2, y - 46, 960 + w / 2, y + 46), 20, fill=col + (240,))
    d.text((960 * S, y * S), txt, font=f, anchor="mm", fill=(8, 30, 23, 255))


def render(fn, name, tone=(14, 50, 38)):
    im, d = layer()
    fn(d)
    im = blur_glow(im, 22, 0.6)
    arr = background(2.0, tone, 1.0)
    save(finish(arr, im, 2.0, 0.0, 0.0, 0.0, 4.0), name)


def cover_a():
    """Главный крючок: она не считала."""
    def draw(d):
        d.text((960 * S, 190 * S), u"ASK IT: HOW MUCH IS", font=font(56, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 318 * S), u"2 + 2 = 4", font=font(150, 800, True), anchor="mm", fill=GOLD + (255,))
        f = font(80, 800)
        txt = u"BUT IT NEVER COUNTED"
        w = d.textlength(txt, font=f) / S
        rr(d, (960 - w / 2 - 42, 440, 960 + w / 2 + 42, 560), 16, outline=RED + (230,), width=7)
        d.text((960 * S, 500 * S), txt, font=f, anchor="mm", fill=RED + (255,))
        SC.net(d, 300, 760, 1620, 980, 1.2, (4, 7, 7, 4), 235, 1.0, 0.5)
        plate(d, u"IN PLAIN WORDS", 660)
    render(draw, "oblozhka_A.jpg")


def cover_b():
    """Масштаб: сотни миллиардов настроек."""
    def draw(d):
        d.text((960 * S, 170 * S), u"INSIDE A NEURAL NETWORK", font=font(58, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 320 * S), money(400000000000), font=font(104, 800, True), anchor="mm", fill=GOLD + (255,))
        d.text((960 * S, 430 * S), u"SETTINGS AND NOT ONE RULE", font=font(52, 800), anchor="mm",
               fill=CYAN + (255,))
        for i in range(13):
            SC.knob(d, 300 + i * 110, 790, 42, 0.6 + i * 0.5, 235, (120, 230, 190), 1.0 if i % 4 == 0 else 0.0)
        plate(d, u"HOW IT WORKS — IN PLAIN WORDS", 630, GOLD)
    render(draw, "oblozhka_B.jpg", (18, 62, 48))


def cover_c():
    """Болезнь: уверена и неправа."""
    def draw(d):
        d.text((960 * S, 160 * S), u"IT DOES NOT KNOW", font=font(76, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 260 * S), u"WHAT IT DOES NOT KNOW", font=font(76, 800), anchor="mm", fill=RED + (255,))
        SC.gauge(d, 960, 600, 250, 0.98, 1.0, u"CONFIDENCE", 255, GOLD)
        plate(d, u"WHY AI LIES WITH CONFIDENCE", 900, CYAN)
    render(draw, "oblozhka_C.jpg", (20, 48, 43))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover_a()
    cover_b()
    cover_c()
