#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РЕНДЕР ПО РАСКАДРОВКЕ (только в облаке). Проверки идут всегда до него.
  python3 -m yadro.render --proba 2 [--blok N | --okno a:b]     # лист: кадр каждые 2 с
  python3 -m yadro.render --krupno [--blok N | --okno a:b]      # лист: середина каждого плана, крупно
  python3 -m yadro.render --chast i:N                           # часть i из N всего фильма → out/CHAST_ii.mp4
  python3 -m yadro.render --blok N  или  --okno a:b [--zvuk]    # кусок → out/KUSOK_….mp4
Все части стоят на одной сетке кадров фильма, поэтому склейка не копит рассинхрон."""
import argparse
import math
import multiprocessing
import os
import subprocess
import time

from PIL import Image, ImageDraw

from yadro import kadr, media, proverki, skleyka
from yadro import risunok as C
from yadro.kanal import K, S
from yadro.proekt import P

FPS = P.fps
PASP = K.PASPORT


def list_kadrov(imgs, out_path, cols=6, rows=4, tile_w=320):
    """контактные листы из [(кадр, подпись)]."""
    tile_h = tile_w * 9 // 16; per = cols * rows; paths = []
    for k in range(0, len(imgs), per):
        part = imgs[k:k + per]
        sheet = Image.new("RGB", (cols * tile_w, math.ceil(len(part) / cols) * tile_h), (10, 10, 12))
        for i, (im, tc) in enumerate(part):
            t = im.resize((tile_w, tile_h), Image.LANCZOS)
            ImageDraw.Draw(t).text((6, 4), tc, fill=(255, 230, 40))
            sheet.paste(t, ((i % cols) * tile_w, (i // cols) * tile_h))
        p = out_path if len(imgs) <= per else out_path.replace(".jpg", "_%d.jpg" % (k // per + 1))
        sheet.save(p, quality=88); paths.append(p)
    print("ЛИСТ: %d кадров — %s" % (len(imgs), ", ".join(paths)))
    return paths


def temno(fr, img):
    """почти чёрный кадр там, где он не задуман."""
    if fr["base"].get("type") == "none" or fr.get("final_black"): return False
    titry = fr.get("kind") in ("titry", "credits") or any(ov["type"] == "titry" for ov in fr.get("overlays", []))
    return kadr.frame_brightness(img) < (0.025 if S.TEMNO_MOZHNO or titry else 0.08)


def proba(frames, sekundy, out_path, **kw):
    imgs = []; dark = []
    for t in sekundy:
        fr = kadr.frame_at(frames, t); im = kadr.sobrat(S, fr, t)
        if temno(fr, im): dark.append("%s@%.1f" % (fr["id"], t))
        imgs.append((im, "%s %.1fс" % (fr["id"], t)))
        media.close_unused(kadr.used_files(fr))
    if dark: print("ПРЕДУПРЕЖДЕНИЕ: почти чёрные кадры — %s" % ", ".join(dark))
    return list_kadrov(imgs, out_path, **kw)


def render_range(frames, i0, i1, raw_path):
    """кадры фильма [i0, i1) → видео без звука."""
    proc = subprocess.Popen([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", "%dx%d" % (media.W, media.H), "-r", str(FPS), "-i", "-", "-an",
                             "-c:v", PASP["video_codec"], "-preset", PASP["preset"], "-crf", str(PASP["crf"]),
                             "-profile:v", PASP["video_profile"], "-g", str(PASP["g"]),
                             "-pix_fmt", PASP["pix_fmt"], raw_path],
                            stdin=subprocess.PIPE)
    used = set(); dark = 0
    for i in range(i0, i1):
        t = i / FPS; fr = kadr.frame_at(frames, t)
        used |= set(kadr.used_files(fr))
        img = kadr.sobrat(S, fr, t)
        dark = dark + 1 if temno(fr, img) else 0
        if dark > FPS * 0.5:
            proc.kill()
            raise RuntimeError("РЕНДЕР: почти чёрный кадр дольше 0,5 с — план %s, %.2f с" % (fr["id"], t))
        proc.stdin.write(img.convert("RGB").tobytes())
        if (i - i0) % (FPS * 10) == 0: media.close_unused(used); used = set()
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("РЕНДЕР: ffmpeg упал на %s" % raw_path)


def render(frames, t0, t1, out, workers):
    """[t0, t1) в несколько процессов; упал один — останавливаются все."""
    a, b = int(round(t0 * FPS)), int(round(t1 * FPS)); workers = max(1, min(workers, b - a))
    ctx = multiprocessing.get_context("fork"); procs = []; parts = []
    for k in range(workers):
        parts.append("%s.%02d.mp4" % (out, k))
        procs.append(ctx.Process(target=render_range, args=(frames, a + (b - a) * k // workers, a + (b - a) * (k + 1) // workers, parts[k])))
        procs[-1].start()
    while any(p.is_alive() for p in procs):
        if any(p.exitcode for p in procs):
            for p in procs: p.terminate()
            break
        time.sleep(0.5)
    for p in procs: p.join()
    if any(p.exitcode for p in procs): raise RuntimeError("РЕНДЕР: процесс упал, коды %s" % [p.exitcode for p in procs])
    skleyka.sostavit(parts, out)
    for p in parts: os.remove(p)
    print("РЕНДЕР: %s (%.1f–%.1f с)" % (out, t0, t1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blok", type=int); ap.add_argument("--okno", help="a:b, секунды фильма")
    ap.add_argument("--chast", help="i:N"); ap.add_argument("--proba", type=float); ap.add_argument("--krupno", action="store_true")
    ap.add_argument("--zvuk", action="store_true"); ap.add_argument("--potokov", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--kadr", help="SID:offset — один PNG кадр плана SID на +offset с от t0 плана (круг 5 п.1.3, полный размер, не лист)")
    ap.add_argument("--plany-png", action="store_true",
                     help="проба набора сцен канала: PNG каждого плана куска на 40%% его длительности (полный размер) + общий лист 4 в ряд")
    a = ap.parse_args()
    os.makedirs(P.out, exist_ok=True)
    vse = kadr.close_gaps(kadr.load()); konec = max(float(f["t1"]) for f in vse)
    t0, t1, imya = 0.0, konec, "film"
    if a.blok is not None:
        bl = [f for f in vse if int(f.get("block", 0)) == a.blok]
        if not bl: raise SystemExit("в раскадровке нет блока %d" % a.blok)
        t0, t1, imya = float(bl[0]["t0"]), float(bl[-1]["t1"]), "b%d" % a.blok
    elif a.okno:
        t0, t1 = (float(x) for x in a.okno.split(":")); t1 = min(t1, konec); imya = "%d-%d" % (t0, t1)
    elif a.chast:
        i, n = (int(x) for x in a.chast.split(":")); t0, t1 = konec * i / n, konec * (i + 1) / n
    kusok = [f for f in vse if float(f["t1"]) > t0 and float(f["t0"]) < t1]
    if proverki.proverit(vse, kusok): raise SystemExit(1)
    S.podgotovit(vse)      # выбор вида — один на весь фильм, до разбивки на части
    if a.krupno:
        proba(vse, [(float(f["t0"]) + float(f["t1"])) / 2 for f in kusok], os.path.join(P.out, "krupno_%s.jpg" % imya), cols=2, rows=2, tile_w=960)
    elif a.proba:
        proba(vse, [t0 + k * a.proba for k in range(math.ceil((t1 - t0) / a.proba))], os.path.join(P.out, "proba_%s.jpg" % imya))
    elif a.kadr:
        sid, off_s = a.kadr.split(":"); off = float(off_s)
        fr0 = next((f for f in vse if f["id"] == sid), None)
        if fr0 is None: raise SystemExit("КАДР: нет плана с id %r в раскадровке" % sid)
        tk = float(fr0["t0"]) + off
        frk = kadr.frame_at(vse, tk)
        img = kadr.sobrat(S, frk, tk)
        out_png = os.path.join(P.out, "KADR_%s_t+%s.png" % (sid, off_s))
        img.convert("RGB").save(out_png)
        print("КАДР: %s (план %s, t=%.2fс)" % (out_png, frk["id"], tk))
    elif a.plany_png:
        imgs = []
        for f in sorted(kusok, key=lambda f: float(f["t0"])):
            dur_f = float(f["t1"]) - float(f["t0"]); tk = float(f["t0"]) + dur_f * 0.4
            frk = kadr.frame_at(vse, tk)
            img = kadr.sobrat(S, frk, tk).convert("RGB")
            img.save(os.path.join(P.out, "PLAN_%s.png" % f["id"]))
            imgs.append((img, f["id"]))
            media.close_unused(kadr.used_files(frk))
        list_kadrov(imgs, os.path.join(P.out, "plany_%s.jpg" % imya), cols=4, rows=math.ceil(len(imgs) / 4), tile_w=480)
        print("ПЛАНЫ: %d PNG (40%% длительности каждого) + общий лист — %s" % (len(imgs), P.out))
    elif a.chast:
        render(vse, t0, t1, os.path.join(P.out, "CHAST_%02d.mp4" % i), a.potokov)
    else:
        out = os.path.join(P.out, "KUSOK_%s.mp4" % imya)
        if a.zvuk:
            tiho = os.path.join(P.out, "_%s.mp4" % imya)
            render(vse, t0, t1, tiho, a.potokov); skleyka.ozvuchit(tiho, vse, out, t0); os.remove(tiho)
        else: render(vse, t0, t1, out, a.potokov)


if __name__ == "__main__":
    main()
