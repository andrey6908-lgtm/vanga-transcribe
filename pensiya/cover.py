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
        d.text((960 * S, 170 * S), u"ТЫ ПЛАТИШЬ 40 ЛЕТ", font=font(66, 800), anchor="mm", fill=WHITE + (255,))
        boxed(d, u"ЭТИХ ДЕНЕГ УЖЕ НЕТ", 320, 80, RED)
        rr(d, (620, 430, 1300, 740), 18, fill=(16, 26, 54, 245), outline=(90, 120, 180, 235), width=5)
        d.text((960 * S, 500 * S), u"ТВОЙ ПЕНСИОННЫЙ СЧЁТ", font=font(36, 800), anchor="mm", fill=GREY + (235,))
        # валюта нейтральная (БРИФ-КОМБИ.md «Валюта») — обложка вне реплик, знак ₽ не ставим.
        d.text((960 * S, 620 * S), u"0 $", font=font(120, 800, True), anchor="mm", fill=RED + (255,))
        plate(d, u"КАК УСТРОЕНА ПЕНСИЯ — ПРОСТЫМИ СЛОВАМИ", 960, CYAN)
    render(draw, "oblozhka_A.jpg", (22, 22, 50))


def cover_b():
    def draw(d):
        d.text((960 * S, 160 * S), u"РАНЬШЕ НА ОДНОГО ПЕНСИОНЕРА", font=fit_font(d, u"РАНЬШЕ НА ОДНОГО ПЕНСИОНЕРА", 1700, 56, 800), anchor="mm", fill=WHITE + (255,))
        d.text((640 * S, 300 * S), u"БЫЛО 5", font=font(96, 800, True), anchor="mm", fill=MINT + (255,))
        d.text((1300 * S, 300 * S), u"СТАЛО 2", font=font(96, 800, True), anchor="mm", fill=RED + (255,))
        SC.ratio_group(d, 620, 700, 5, 10.0, 235)
        SC.ratio_group(d, 1340, 700, 2, 10.0, 235)
        plate(d, u"ПОЧЕМУ ПЕНСИЯ НЕ РАСТЁТ", 1010, GOLD)
    render(draw, "oblozhka_B.jpg", (20, 26, 54))


def cover_c():
    def draw(d):
        d.text((960 * S, 200 * S), u"ТРИ СПОСОБА ПОДНЯТЬ ПЕНСИЮ", font=fit_font(d, u"ТРИ СПОСОБА ПОДНЯТЬ ПЕНСИЮ", 1700, 62, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 300 * S), u"И ПОЧЕМУ КАЖДЫЙ УПИРАЕТСЯ", font=font(50, 800), anchor="mm", fill=RED + (255,))
        for i, ic in enumerate(("coin", "clock", "press")):
            SC.door(d, 480 + i * 480, 860, 300, 420, 245, (56, 84, 142), "", False, ic, 0.0)
        plate(d, u"ПЕНСИЯ — ПРОСТЫМИ СЛОВАМИ", 1000, CYAN)
    render(draw, "oblozhka_C.jpg", (18, 28, 58))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover_a()
    cover_b()
    cover_c()
