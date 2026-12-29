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
        d.text((960 * S, 170 * S), u"ОДНО ЧИСЛО", font=font(62, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 320 * S), u"16,00 %", font=font(160, 800, True), anchor="mm", fill=GOLD + (255,))
        boxed(d, u"И У ТЕБЯ ДОРОЖАЕТ ВСЁ", 500, 72, RED)
        SC.thermo(d, 320, 560, 420, 0.72, 1.0, 235)
        SC.thermo(d, 1600, 560, 420, 0.38, 1.0, 235)
        plate(d, u"КЛЮЧЕВАЯ СТАВКА ПРОСТЫМИ СЛОВАМИ", 660)
    render(draw, "oblozhka_A.jpg")


def cover_b():
    def draw(d):
        d.text((960 * S, 180 * S), u"ПОЧЕМУ СТАВКУ ПОДНИМАЮТ", font=font(58, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 300 * S), u"СПЕЦИАЛЬНО", font=font(96, 800), anchor="mm", fill=GOLD + (255,))
        d.text((960 * S, 420 * S), u"ЧТОБЫ ТЕБЕ СТАЛО ДОРОЖЕ", font=font(56, 800), anchor="mm", fill=RED + (255,))
        SC.valve(d, 960, 700, 150, 1.2, 245, (150, 180, 230), 1.0)
        plate(d, u"ПРОСТЫМИ СЛОВАМИ", 960, GOLD)
    render(draw, "oblozhka_B.jpg", (24, 24, 56))


def cover_c():
    def draw(d):
        d.text((960 * S, 160 * S), u"КТО ПЛАТИТ ЗА ВЫСОКУЮ СТАВКУ", font=fit_font(d, u"КТО ПЛАТИТ ЗА ВЫСОКУЮ СТАВКУ", 1700, 62, 800), anchor="mm", fill=WHITE + (255,))
        SC.scales(d, 960, 420, 0.5, u"КТО ДОЛЖЕН", u"КТО КОПИТ", 1.0, 245)
        plate(d, u"КЛЮЧЕВАЯ СТАВКА — ПРОСТЫМИ СЛОВАМИ", 1000, CYAN)
    render(draw, "oblozhka_C.jpg", (18, 28, 60))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover_a()
    cover_b()
    cover_c()
