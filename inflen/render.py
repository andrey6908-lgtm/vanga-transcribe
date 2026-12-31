#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Рендер куска ролика: python3 render.py K3  (или --probe 47.5 — один кадр в probe_47.5.jpg).
Кадр считается в 2x и уменьшается — поэтому фигуры PIL выходят сглаженными.
Видео пишется напрямую в ffmpeg через pipe, без промежуточных png (диск и время)."""
import os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw
import engine as E
from engine import W, H, FPS, background, finish, layer, blur_glow
import scenes as SC
from timeline import build, chunk_range

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def frame(t, tl, total):
    """Один кадр общего таймлайна."""
    # активная сцена
    idx = None
    for i, b in enumerate(tl):
        if b["start"] <= t < b["start"] + b["dur"]:
            idx = i
            break
    if E.GLYPH:
        if idx is None:
            E.set_scene(None, 0.0, 1.0)
        else:
            E.set_scene(idx, t - tl[idx]["start"], tl[idx]["dur"])
    im, d = layer()
    if E.GLYPH:   # знак канала: постоянный элемент кадра английской линии
        f = E.font(15, 700, mono=True)
        d.text((46 * E.S, 44 * E.S), "PLAIN WORDS", font=f, anchor="lm", fill=E.MINT + (205,))
        d.text((46 * E.S, 70 * E.S), "INFLATION", font=f, anchor="lm", fill=E.GREY + (190,))
        d.text((E.W * E.S - 46 * E.S, 44 * E.S), "%05.1f" % t, font=f, anchor="rm", fill=E.GREY + (170,))
    if idx is None:
        if t < tl[0]["start"]:
            fx = SC.intro(d, t, tl[0]["start"])
        else:
            fx = SC.SCENES[-1](d, tl[-1]["dur"] - 0.01, tl[-1]["dur"]) or {}
            fx["flash"] = 0.0
    else:
        b = tl[idx]
        fx = SC.SCENES[idx](d, t - b["start"], b["dur"]) or {}
        # вспышка-склейка на стыке сцен
        edge = min(t - b["start"], 10.0)
        if edge < 0.09:
            fx["flash"] = max(fx.get("flash", 0.0), 0.16 * (1 - edge / 0.09))
            fx["chroma"] = max(fx.get("chroma", 0.0), 0.5 * (1 - edge / 0.09))
    im = blur_glow(im, 20, 0.5)
    arr = background(t, fx.get("tone"), fx.get("energy", 1.0))
    img = finish(arr, im, t, fx.get("shake", 0.0), fx.get("chroma", 0.0), fx.get("flash", 0.0), 6.5)
    # затемнение на самом конце
    if t > total - 1.1:
        k = (t - (total - 1.1)) / 1.1
        a = np.asarray(img).astype(np.float32) * (1 - k)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return img


def main():
    tl, total = build()
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "--probe":
        for ts in sys.argv[2].split(","):
            t = float(ts)
            frame(t, tl, total).save(os.path.join(OUT, "probe_%s.jpg" % ts), quality=92)
            print("проба", ts)
        return
    if sys.argv[1] == "--sheet":
        # контактный лист куска: 12 кадров плиткой
        name = sys.argv[2]
        t0, t1, a, b = chunk_range(name)
        sheet = Image.new("RGB", (4 * 480, 3 * 270), (0, 0, 0))
        for i in range(12):
            t = t0 + (t1 - t0) * (i + 0.5) / 12.0
            sheet.paste(frame(t, tl, total).resize((480, 270), Image.LANCZOS), (480 * (i % 4), 270 * (i // 4)))
            d = ImageDraw.Draw(sheet)
            d.text((480 * (i % 4) + 8, 270 * (i // 4) + 6), "%.1f s" % t, fill=(255, 220, 90))
        sheet.save(os.path.join(OUT, "sheet_%s.jpg" % name), quality=86)
        print("лист готов")
        return
    name = sys.argv[1]
    t0, t1, a, b = chunk_range(name)
    n = int(round((t1 - t0) * FPS))
    dst = os.path.join(OUT, "%s.mp4" % name)
    print("%s: сцены %d..%d, %.2f → %.2f, кадров %d" % (name, a + 1, b + 1, t0, t1, n), flush=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-an",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-x264-params", "keyint=60", dst], stdin=subprocess.PIPE)
    t_start = time.time()
    for i in range(n):
        t = t0 + i / float(FPS)
        p.stdin.write(frame(t, tl, total).tobytes())
        if i % 60 == 0:
            el = time.time() - t_start
            print("  %d/%d  %.1f с прошло, ~%.0f с осталось" % (i, n, el, el / max(1, i) * (n - i)), flush=True)
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg упал")
    print("готово: %s (%.1f МБ, %.0f с)" % (dst, os.path.getsize(dst) / 1e6, time.time() - t_start))


if __name__ == "__main__":
    main()
