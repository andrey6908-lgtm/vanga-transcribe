#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД — Дело 1, КОНЦЕПЦИЯ А «ЗАЛ СУДА»: 2D-слой поверх 3D-кадров (zal/frames/NNNNN.jpg) + звук.
Типографика кино: латунная линия, белый Oswald с разрядкой, красный штамп вердикта, тёмный счётчик Эло, секундомер.
Запуск: python3 delo1_a_post.py --out out_a [--smoke] (smoke: контактный лист из имеющихся кадров с накладками)."""
import argparse, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C
from core import W, H, FPS, SS
import sudlib as L
from delo1_b import stamp

BRASS = (201, 162, 74); WHITE = (244, 240, 232); RED = (214, 48, 40); GREEN = (70, 170, 110); INK = (18, 14, 16)
FRAMES = os.path.join(HERE, "zal", "frames")

def vignette_grain(im, t):
    a = np.asarray(im, np.float32); yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2); a *= (1 - 0.35 * np.clip(r - 0.55, 0, 1) ** 1.4)[:, :, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); return C.grain(im, t, 0.035)

def line_text(text, k, px=46, x=96, y=H - 120, color=WHITE, track=0.14, kind="head_r", sub=None):
    """латунная черта слева растёт, текст появляется с разрядкой"""
    if k <= 0: return None
    e = C.smoother(C.clamp(k)); im = C.layer(); d = ImageDraw.Draw(im); hh = int((px * 1.5) * e * SS)
    d.rectangle([x * SS, (y - px * 1.1) * SS, (x + 3) * SS, (y - px * 1.1) * SS + hh], fill=BRASS + (255,))
    lines, px2 = C.fit_lines([text], kind, px, x + 24, "ls", track); C.tracked(d, (x + 24) * SS, y * SS, lines[0], C.font(kind, px2 * SS), color + (int(255 * e),), track)
    if sub: C.tracked(d, (x + 24) * SS, (y + px * 0.75) * SS, sub, C.font("head_l", int(px * 0.55) * SS), BRASS + (int(255 * e),), 0.16)
    return C.done(im)

def big_center(text, k, px=120, cy=H * 0.5, color=WHITE, track=0.18, rule=True, sub=None):
    if k <= 0: return None
    e = C.out_expo(C.clamp(k)); im = C.layer(); d = ImageDraw.Draw(im); lines, px2 = C.fit_lines([text], "head", px, W // 2, "ms", track)
    f = C.font("head", int(px2 * SS)); C.tracked(d, W / 2 * SS, cy * SS, lines[0], f, color + (int(255 * e),), track, "ms")
    if rule:
        tw = C.text_w(d, lines[0], f, track) / SS; ww = tw * e
        d.rectangle([(W / 2 - ww / 2) * SS, (cy + 22) * SS, (W / 2 + ww / 2) * SS, (cy + 25) * SS], fill=BRASS + (255,))
        d.rectangle([(W / 2 - ww / 2) * SS, (cy - px2 - 36) * SS, (W / 2 + ww / 2) * SS, (cy - px2 - 33) * SS], fill=BRASS + (255,))
    if sub: C.tracked(d, W / 2 * SS, (cy + 70) * SS, sub, C.font("head_l", int(px2 * 0.3) * SS), BRASS + (int(255 * e),), 0.22, "ms")
    return C.done(im)

def elo_hud(value, pop=0.0):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = (W - 96 - 320) * SS, 54 * SS
    d.rectangle([x0, y0, x0 + 320 * SS, y0 + 84 * SS], fill=(10, 8, 9, 200)); d.rectangle([x0, y0, x0 + 3 * SS, y0 + 84 * SS], fill=BRASS + (255,))
    C.tracked(d, x0 + 20 * SS, y0 + 30 * SS, "ЭЛО ЗНАНИЙ", C.font("head_l", 20 * SS), BRASS + (255,), 0.2)
    d.text((x0 + 300 * SS, y0 + 74 * SS), "%04d" % value, font=C.font("head", 44 * SS), fill=WHITE + (255,), anchor="rs")
    if pop > 0:
        e = C.out_back(min(1.0, pop)); a = int(255 * (1 - max(0.0, pop - 0.7) / 0.3))
        d.text((x0 + 160 * SS, y0 - (6 + 50 * e) * SS), "+100", font=C.font("head", int(52 * SS * (0.6 + 0.4 * e))), fill=GREEN + (max(0, a),), anchor="ms")
    return C.done(im)

def tab_hud():
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = 96 * SS, 54 * SS
    d.rectangle([x0, y0, x0 + 230 * SS, y0 + 56 * SS], fill=(10, 8, 9, 200)); d.rectangle([x0, y0, x0 + 3 * SS, y0 + 56 * SS], fill=BRASS + (255,))
    C.tracked(d, x0 + 20 * SS, y0 + 40 * SS, "ДЕЛО 1 / 8", C.font("head_r", 28 * SS), WHITE + (255,), 0.16); return C.done(im)

def timer_ring(k, cx=W * 0.5, cy=H * 0.5, r=110):
    im = C.layer(); d = ImageDraw.Draw(im); kk = C.clamp(k)
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=(8, 6, 7, 150), outline=BRASS + (255,), width=3 * SS)
    d.arc([(cx - r + 12) * SS, (cy - r + 12) * SS, (cx + r - 12) * SS, (cy + r - 12) * SS], -90, -90 + 360 * (1 - kk), fill=WHITE + (255,), width=10 * SS)
    n = max(1, int(math.ceil(3 * (1 - kk) - 1e-6))); d.text((cx * SS, (cy + 4) * SS), str(n), font=C.font("head", 100 * SS), fill=WHITE + (255,), anchor="mm"); return C.done(im)

def choices(mark=None, k=0.0, y=H * 0.80):
    im = C.layer(); d = ImageDraw.Draw(im)
    for txt, dx, col in (("ЗАКОННО", -470, GREEN), ("НЕЗАКОННО", 70, RED)):
        x = (W / 2 + dx) * SS; on = mark == txt and k > 0
        d.rectangle([x, y * SS, x + 400 * SS, (y + 72) * SS], fill=(8, 6, 7, 190), outline=(col if on else BRASS) + (255,), width=(5 if on else 2) * SS)
        C.tracked(d, x + 200 * SS, (y + 50) * SS, txt, C.font("head", 40 * SS), (col if on else WHITE) + (255,), 0.14, "ms")
    return C.done(im)

def ruled_block(title, lines, k, x=120, y=200, px=44, hl=()):
    if k <= 0: return None
    im = C.layer(); d = ImageDraw.Draw(im); e = C.clamp(k)
    d.rectangle([(x - 24) * SS, (y - 70) * SS, (x + 1200) * SS, (y + len(lines) * px * 1.7 + 20) * SS], fill=(8, 6, 7, 170))
    d.rectangle([(x - 24) * SS, (y - 70) * SS, (x - 20) * SS, (y + len(lines) * px * 1.7 + 20) * SS], fill=BRASS + (255,))
    C.tracked(d, x * SS, (y - 20) * SS, title, C.font("head_l", 26 * SS), BRASS + (255,), 0.2)
    for i, ln in enumerate(lines):
        kk = C.clamp((e * (len(lines) + 1) - i)); n = int(len(ln) * kk)
        if n <= 0: break
        col = WHITE if i not in hl else BRASS
        d.text((x * SS, (y + 20 + i * px * 1.7) * SS), ln[:n], font=C.font("serif", px * SS), fill=col + (255,))
    return C.done(im)

class Overlay:
    def __init__(self, tl):
        self.tl = tl; self.shots = L.build_shots(tl, {}, lambda *a, **k: None, {}, None)
        self.t_q = tl[15]["start"] - 3.0 if 15 in tl else 1e9; self.t_v = tl[15]["start"] if 15 in tl else 1e9
    def n_at(self, t):
        cur = 0
        for n in sorted(self.tl):
            if t >= self.tl[n]["start"]: cur = n
        return cur
    def __call__(self, im, t):
        tl = self.tl; n = self.n_at(t); lay = []; st = lambda m: t - tl[m]["start"]
        if n == 1: lay.append(line_text("МОНРЕАЛЬ · 2017", st(1) / 0.8, 54, sub="ЧЕМПИОНАТ КАНАДЫ · ПЛЕЙ-ОФФ · БЛИЦ"))
        if n == 2: lay.append(line_text("ФЕРЗЯ НЕТ. ОН В КУЛАКЕ СОПЕРНИКА", st(2) / 0.8, 44))
        if n == 3 and st(3) > 1.2: lay.append(big_center("«ФЕРЗЬ!»", (st(3) - 1.2) / 0.4, 200, H * 0.42, RED, 0.1, False))
        if n == 4: lay.append(line_text("ЧАСЫ НАЖАТЫ · 0:04", st(4) / 0.6, 44, sub="СОПЕРНИК ЗОВЁТ АРБИТРА"))
        if n == 5: lay.append(big_center("ШАХМАТНЫЙ СУД", st(5) / 0.6, 150, H * 0.5, WHITE, 0.22, True, "ВОСЕМЬ ДЕЛ · ВОСЕМЬ ПРАВИЛ · ВЫ — ПРИСЯЖНЫЕ"))
        if n == 6:
            lay.append(big_center("ПЕРЕД ВЕРДИКТОМ — СТОП", st(6) / 0.6, 84, H * 0.2, WHITE, 0.2, False)); lay.append(timer_ring((st(6) % 3) / 3, W * 0.5, H * 0.5, 110)); lay.append(choices())
        if n == 7:
            val = 0 if st(7) < 0.9 else 100; pop = (st(7) - 0.6) if 0.6 < st(7) < 1.6 else 0
            lay.append(big_center("УГАДАЛИ — ПЛЮС СТО", st(7) / 0.6, 100, H * 0.42, WHITE, 0.2, False)); lay.append(elo_hud(val, pop))
            if st(7) > 2.4: lay.append(line_text("СЧЁТ — В УГЛУ ЭКРАНА. В КОНЦЕ ПОСМОТРИМ, КТО ВЫ", (st(7) - 2.4) / 0.6, 40))
        if n == 8: lay.append(big_center("ВСТАТЬ. СУД ИДЁТ.", st(8) / 0.5, 120, H * 0.22, WHITE, 0.24))
        if n == 9: lay.append(big_center("ДЕЛО № 1", st(9) / 0.5, 80, H * 0.18, BRASS, 0.3, False)); lay.append(big_center("ПЕРЕВЁРНУТАЯ ЛАДЬЯ", (st(9) - 0.3) / 0.6, 130, H * 0.32, WHITE, 0.2))
        if n == 10:
            lay.append(line_text("НИКОЛАЙ НОРИЦЫН · IM", (st(10) - 0.3) / 0.6, 40, 96, H - 150)); lay.append(line_text("БАТОР САМБУЕВ · GM", (st(10) - 0.7) / 0.6, 40, W - 96 - 560, H - 150))
            if st(10) > 1.3: lay.append(big_center("НА КОНУ — ТИТУЛ ЧЕМПИОНА КАНАДЫ", (st(10) - 1.3) / 0.5, 60, H * 0.16, BRASS, 0.2, False))
        if n == 11: lay.append(line_text("ДОШЛА ДО КРАЯ — ЛЮБАЯ ФИГУРА. ОБЫЧНО ФЕРЗЬ", st(11) / 0.8, 44))
        if n == 12: lay.append(line_text("ВТОРОГО ФЕРЗЯ НЕТ · ОСТАНОВИТЬ ЧАСЫ = ПОТЕРЯТЬ СЕКУНДЫ", st(12) / 0.8, 40))
        if n == 13: lay.append(line_text("ДВОР · КЛУБ · ТУРНИР — ВСЕ ПОНИМАЮТ: ЭТО ФЕРЗЬ", st(13) / 0.8, 42))
        if n == 14 or (self.t_q <= t < self.t_v):
            k0 = (t - tl[14]["start"]) / 0.6; lay.append(big_center("ВОПРОС ПРИСЯЖНЫМ", k0, 40, H * 0.14, BRASS, 0.3, False))
            lay.append(big_center("ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", k0 - 0.3, 84, H * 0.26, WHITE, 0.16, False)); lay.append(big_center("ЗАКОННО ИЛИ НЕТ?", k0 - 0.9, 120, H * 0.42, RED, 0.18, False))
            if t >= self.t_q: lay.append(timer_ring((t - self.t_q) / 3.0, W * 0.5, H * 0.62, 110))
            lay.append(choices())
        if n == 15:
            k = st(15); lay.append(big_center("ПЕРЕВЁРНУТАЯ ЛАДЬЯ — ЭТО ФЕРЗЬ?", 1, 60, H * 0.14, WHITE, 0.16, False)); lay.append(choices("НЕЗАКОННО", k / 0.4))
            lay.append(stamp("НЕЗАКОННО", k / 0.35, W * 0.5, H * 0.48, 190, RED, -10, True, "АРБИТР ПЬЕР ДЕНОНМЕ · ФИДЕ, СТ. 4.4(d)"))
            lay.append(elo_hud(100 if k > 0.7 else 0, (k - 0.7) if 0.7 < k < 1.7 else 0))
        if n == 16:
            lay.append(ruled_block("ПРАВИЛА ШАХМАТ ФИДЕ · СТАТЬЯ 4.4(d)", ["Поставили фигуру на поле превращения — выбор сделан.", "«Перевёрнутой ладьи» в правилах нет.", "Какую фигуру поставили — той и ходите."], st(16) / 4.0, 120, 220, 44, hl=(2,)))
            lay.append(elo_hud(100)); lay.append(tab_hud())
        if n == 17:
            lay.append(ruled_block("ПРОТОКОЛ · ПЛЕЙ-ОФФ · БЛИЦ", ["Норицын — Самбуев   0 : 1", "Титул чемпиона Канады — Самбуев", "Апелляция отклонена"], st(17) / 3.5, 120, 220, 46, hl=(2,)))
            if st(17) > 3.0: lay.append(stamp("ОТКЛОНЕНО", (st(17) - 3.0) / 0.4, W * 0.7, H * 0.7, 110, RED, -14))
            lay.append(elo_hud(100)); lay.append(tab_hud())
        if n == 18:
            lay.append(ruled_block("ПАМЯТКА · ДЕЛО № 1", ["✓  Остановить часы", "✓  Потребовать ферзя", "✗  Переворачивать ладью"], st(18) / 3.5, 120, 220, 48, hl=(2,)))
            d_end = self.shots[-1][1]
            if t > d_end - 1.3: lay.append(stamp("ДЕЛО № 1 ЗАКРЫТО", (t - (d_end - 1.3)) / 0.4, W * 0.62, H * 0.76, 100, BRASS, -8))
            lay.append(elo_hud(100)); lay.append(tab_hud())
        im = vignette_grain(im, t)
        if lay: im = C.over(im, *[l for l in lay if l is not None]).convert("RGB")
        return im

def sfx_events(tl, shots):
    ev = [(a, "click.mp3", 0.22) for a, b, *_ in shots]
    # удары молотка — по реплике
    for n, dt in ((5, 0.5), (8, 0.6), (8, 1.3), (15, 0.5)):
        if n in tl: ev.append((tl[n]["start"] + dt, "thud.mp3", 0.5))
    if 3 in tl: ev.append((tl[3]["start"] + 1.0, "thud.mp3", 0.35))
    return ev

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out_a"); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args()
    tl = L.load_timeline(); ov = Overlay(tl); total = ov.shots[-1][1]
    if a.smoke:
        os.makedirs(a.out, exist_ok=True); fs = sorted(f for f in os.listdir(FRAMES) if f.endswith(".jpg")); tiles = []
        for f in fs:
            n = int(f[:5]); im = Image.open(os.path.join(FRAMES, f)).convert("RGB"); tiles.append((n / FPS, ov(im, n / FPS)))
        cols = 4; tw, th = 480, 270; rows = (len(tiles) + cols - 1) // cols; sh = Image.new("RGB", (cols * tw, rows * (th + 24)), (20, 20, 20)); d = ImageDraw.Draw(sh)
        for i, (t, im) in enumerate(tiles):
            sh.paste(im.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * (th + 24))); d.text(((i % cols) * tw + 6, (i // cols) * (th + 24) + th + 4), "%.1f с" % t, fill=(230, 230, 230))
        sh.save(os.path.join(a.out, "smoke_a.jpg"), quality=85); print("smoke →", len(tiles), "кадров"); return
    L.encode_frames(FRAMES, total, ov, a.out, "ДЕЛО-1 — концепция А ЗАЛ СУДА.mp4", sfx_events(tl, ov.shots), "tense.mp3", 0.12, "sheet_a.jpg")

if __name__ == "__main__":
    main()
