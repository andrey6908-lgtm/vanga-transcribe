#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Три обложки 1280x720 тем же движком, что и ролик (единый стиль канала)."""
import os
from PIL import Image
from engine import (W, H, S, CYAN, GOLD, RED, MINT, WHITE, GREY, font, layer, background, finish,
                    blur_glow, rr, circle, line, money, fit_font, coin, human)
import scenes as SC

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def save(im, name):
    im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, name), quality=94)
    print("обложка", name)


def plate(d, txt, y=640, col=CYAN, size=42):
    f = fit_font(d, txt, 1500, size, 800)
    w = d.textlength(txt, font=f) / S + 96
    rr(d, (960 - w / 2, y - 46, 960 + w / 2, y + 46), 20, fill=col + (240,))
    d.text((960 * S, y * S), txt, font=f, anchor="mm", fill=(8, 14, 30, 255))


def boxed(d, txt, y, size=80, col=RED):
    f = font(size, 800)
    w = d.textlength(txt, font=f) / S
    rr(d, (960 - w / 2 - 42, y - size * 0.78, 960 + w / 2 + 42, y + size * 0.78), 16, outline=col + (230,), width=7)
    d.text((960 * S, y * S), txt, font=f, anchor="mm", fill=col + (255,))


def render(fn, name, tone=(14, 22, 50)):
    im, d = layer()
    fn(d)
    im = blur_glow(im, 22, 0.6)
    arr = background(2.0, tone, 1.0)
    save(finish(arr, im, 2.0, 0.0, 0.0, 0.0, 4.0), name)


def cover_a():
    def draw(d):
        d.text((960 * S, 150 * S), u"НЕФТЬ ДЕШЕВЕЕТ", font=font(60, 800), anchor="mm", fill=CYAN + (255,))
        d.text((960 * S, 260 * S), u"А БЕНЗИН ДОРОЖАЕТ", font=font(78, 800), anchor="mm", fill=RED + (255,))
        SC.layered_litre(d, 700, 640, 300, 460, 10.0, 2, 245)
        SC.nozzle(d, 1560, 560, 1.6, 245, 0.4)
        plate(d, u"ПОЧЕМУ — ПРОСТЫМИ СЛОВАМИ", 1000, GOLD)
    render(draw, "oblozhka_A.jpg")


def cover_b():
    def draw(d):
        d.text((960 * S, 170 * S), u"В ЛИТРЕ БЕНЗИНА", font=font(60, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 330 * S), u"НЕФТИ — 29 %", font=font(120, 800, True), anchor="mm", fill=CYAN + (255,))
        d.text((960 * S, 470 * S), u"НАЛОГОВ — БОЛЬШЕ ПОЛОВИНЫ", font=font(62, 800), anchor="mm", fill=GOLD + (255,))
        SC.layered_litre(d, 400, 760, 220, 300, 10.0, 5, 235, None, False)
        SC.layered_litre(d, 1520, 760, 220, 300, 10.0, 5, 235, None, False)
        plate(d, u"ЗА ЧТО ТЫ ПЛАТИШЬ НА ЗАПРАВКЕ", 1010, CYAN)
    render(draw, "oblozhka_B.jpg", (22, 26, 56))


def cover_c():
    def draw(d):
        d.text((960 * S, 180 * S), u"ЦЕНА НА ЗАПРАВКЕ", font=font(62, 800), anchor="mm", fill=WHITE + (255,))
        d.text((760 * S, 330 * S), u"ВВЕРХ — РАКЕТОЙ", font=font(58, 800), anchor="mm", fill=RED + (255,))
        d.text((760 * S, 420 * S), u"ВНИЗ — ПЁРЫШКОМ", font=font(58, 800), anchor="mm", fill=CYAN + (255,))
        SC.rocket(d, 1480, 420, 1.4, 245, RED, 1.0)
        SC.feather(d, 1700, 640, 235, 0.3, 1.3)
        plate(d, u"ПОЧЕМУ ДОРОЖАЕТ БЕНЗИН", 940, GOLD)
    render(draw, "oblozhka_C.jpg", (26, 22, 50))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover_a()
    cover_b()
    cover_c()
