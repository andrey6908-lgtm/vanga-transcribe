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
        d.text((960 * S, 170 * S), u"ЗАРПЛАТУ ПОДНЯЛИ НА 10 %", font=fit_font(d, u"ЗАРПЛАТУ ПОДНЯЛИ НА 10 %", 1700, 62, 800), anchor="mm", fill=WHITE + (255,))
        boxed(d, u"А ТЫ СТАЛ БЕДНЕЕ", 320, 86, RED)
        SC.escalator(d, 380, 880, 1540, 480, 2.0, 235)
        human(d, 960, 700, 220, WHITE, 245, 0.3)
        plate(d, u"ПОЧЕМУ ТАК — ПРОСТЫМИ СЛОВАМИ", 1000, CYAN)
    render(draw, "oblozhka_A.jpg")


def cover_b():
    def draw(d):
        d.text((960 * S, 160 * S), u"ЦЕНЫ ЕДУТ КАЖДЫЙ ДЕНЬ", font=font(58, 800), anchor="mm", fill=RED + (255,))
        d.text((960 * S, 250 * S), u"ЗАРПЛАТА — РАЗ В ГОД", font=font(58, 800), anchor="mm", fill=CYAN + (255,))
        SC.smooth_line(d, 300, 820, 620, 420, 1.0, 245, RED, 8)
        SC.steps_fig(d, 1060, 820, 540, 420, 4, 10.0, 245, (90, 160, 230))
        plate(d, u"ПОЧЕМУ ЗАРПЛАТА НЕ УСПЕВАЕТ", 950, GOLD)
    render(draw, "oblozhka_B.jpg", (22, 26, 56))


def cover_c():
    def draw(d):
        d.text((960 * S, 200 * S), u"ЧЕМ МЕНЬШЕ ДОХОД —", font=font(66, 800), anchor="mm", fill=WHITE + (255,))
        d.text((960 * S, 300 * S), u"ТЕМ БЫСТРЕЕ ОН ТАЕТ", font=font(66, 800), anchor="mm", fill=RED + (255,))
        SC.basket(d, 620, 620, 1.8, 245, 5, 0.9)
        SC.basket(d, 1340, 620, 1.8, 245, 5, 0.3)
        plate(d, u"ЛИЧНАЯ ИНФЛЯЦИЯ — ПРОСТЫМИ СЛОВАМИ", 960, CYAN)
    render(draw, "oblozhka_C.jpg", (26, 22, 50))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover_a()
    cover_b()
    cover_c()
