#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010: обложка 1280×720 из подлинного фото Сталина (1950) — ч/б, зерно, красное слово; без нейросетевых лиц. Три варианта текста (задание 24.12, п. 9.3)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "engine"))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
from PIL import Image, ImageDraw, ImageFilter
import core as C
W, H = 1920, 1080   # считаем в полном кадре (зерно движка рассчитано на 1920×1080), сохраняем 1280×720
VARIANTS = [("a", "СРОК СОВПАЛ.", "ДАЛЬШЕ — «СНОВА»"), ("b", "ЧТО ОН ЗНАЛ", "НА САМОМ ДЕЛЕ?"), ("c", "ПЯТАЯ ФРАЗА —", "ПОДДЕЛКА")]
im = C.foto("stalin_1950_a.jpg").convert("L").convert("RGB")   # подлинная фотография 1950 года (warheroes.ru), не плакат
# портрет справа (лицо открыто), слева тёмное поле под текст
ph = im.resize((int(H * im.size[0] / im.size[1]), H), Image.LANCZOS)
base = Image.new("RGB", (W, H), (22, 22, 25)); px0 = W - ph.size[0] - 60; base.paste(ph, (px0, 0))
a = base.copy(); d = ImageDraw.Draw(a, "RGBA")
for x in range(px0, px0 + 260): d.line([(x, 0), (x, H)], fill=(22, 22, 25, int(255 * (1 - (x - px0) / 260) ** 1.5)))
for y in range(H): d.line([(0, y), (W, y)], fill=(0, 0, 0, int(120 * (y / H) ** 2)))
base = C.grain(a.convert("RGB"), 0.0, 0.03)
os.makedirs("out", exist_ok=True)
for tag, l1, l2 in VARIANTS:
    img = base.copy(); d = ImageDraw.Draw(img, "RGBA")
    f1 = C.font("head", 177); f2 = C.font("head", 177); f3 = C.font("head_l", 51)
    d.rectangle([96, 225, 114, 780], fill=C.RED + (255,))
    d.text((150, 345), l1, font=f1, fill=C.WHITE, anchor="ls"); d.text((150, 540), l2, font=f2, fill=C.RED, anchor="ls")
    d.text((150, 660), "СТАЛИН ПРЕДСКАЗАЛ. А ПОТОМ СНОВА", font=f3, fill=C.GREY, anchor="ls")
    d.text((150, 735), "ТОЛЬКО ПО ДОКУМЕНТАМ · 1921 · 1931 · 1941 · 1945", font=C.font("head_l", 39), fill=C.GREY2, anchor="ls")
    img.resize((1280, 720), Image.LANCZOS).save("out/Сталин — обложка %s.jpg" % tag, quality=92)
    print("обложка", tag)
