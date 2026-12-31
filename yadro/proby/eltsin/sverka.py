#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сверка ядра со старым кодом на готовом фильме (f009). Порядок кадров одинаковый у обоих:
старый выбор раскладки зависел от предыдущего плана.
  python3 yadro/proby/eltsin/sverka.py staroe|novoe|itog"""
import json
import os
import subprocess
import sys

import numpy as np

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
KUDA = os.path.join(KOREN, "sverka")
F = os.path.join(KOREN, "f009")


def sekundy(frames):
    """первая минута через полсекунды + середина каждого плана фильма."""
    ts = {k * 0.5 for k in range(120)} | {round((float(f["t0"]) + float(f["t1"])) / 2 * 25) / 25 for f in frames}
    return sorted(ts)


def snyat(kadr_na, frames, assets, papka):
    os.makedirs(papka, exist_ok=True)
    json.dump(assets, open(papka + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, t in enumerate(sekundy(frames)):
        if k % 25 == 0: print("КАДР %d, %.1f с фильма" % (k, t), flush=True)
        try: kadr_na(t).convert("RGB").save(os.path.join(papka, "%09.3f.png" % t), compress_level=1)
        except (Exception, SystemExit) as e: open(os.path.join(papka, "%09.3f.txt" % t), "w").write(repr(e))


def vse_assety(frames):
    out = set()
    for f in frames:
        for s in [f.get("base", {})] + [f["base"].get(k) or {} for k in ("left", "right")] + f.get("overlays", []):
            for it in [s] + [x for x in (s.get("items") or []) if isinstance(x, dict)]:
                if it.get("asset"): out.add(it["asset"])
    return sorted(out)


def staroe():
    sys.path.insert(0, F); os.chdir(F)
    import shot9 as S
    import concat9
    import render9
    frames = S.close_gaps(S.load(os.path.join(F, "raskadrovka.json")))
    mix, _d, _g, _m = concat9.build_full_audio(sfx_events=render9.collect_sfx_events(sorted(frames, key=lambda f: float(f["t0"])), 0.0),
                                               total_dur=max(float(f["t1"]) for f in frames))
    os.makedirs(KUDA, exist_ok=True)
    concat9._write_wav(os.path.join(KUDA, "_s.wav"), mix); concat9._loudnorm(os.path.join(KUDA, "_s.wav"), os.path.join(KUDA, "staroe.wav"))
    del mix, _d, _g, _m; os.remove(os.path.join(KUDA, "_s.wav"))

    def kadr_na(t):
        fr = render9.frame_at(frames, t)
        try: return S.compose(fr, t)
        finally: S.close_unused(set(S.used_files(fr)))
    snyat(kadr_na, frames, {a: S.resolve_asset(a) for a in vse_assety(frames)}, os.path.join(KUDA, "staroe"))


def novoe():
    sys.path.insert(0, KOREN)
    from yadro import kadr, media
    from yadro.kanal import S
    frames = kadr.close_gaps(kadr.load()); S.podgotovit(frames)

    def kadr_na(t):
        fr = kadr.frame_at(frames, t)
        try: return kadr.sobrat(S, fr, t)
        finally: media.close_unused(kadr.used_files(fr))
    snyat(kadr_na, frames, {a: media.resolve_asset(a) for a in vse_assety(frames)}, os.path.join(KUDA, "novoe"))


def itog():
    from PIL import Image, ImageDraw
    a, b = os.path.join(KUDA, "staroe"), os.path.join(KUDA, "novoe"); out = []; raz = []
    A, B = json.load(open(a + ".json", encoding="utf-8")), json.load(open(b + ".json", encoding="utf-8"))
    d = [(k, A[k], B.get(k)) for k in A if os.path.normpath(A[k] or "-") != os.path.normpath(B.get(k) or "-")]
    out.append("МАТЕРИАЛ: %d имён, другой файл у %d" % (len(A), len(d))); out += ["  %s: %s → %s" % x for x in d]
    names = sorted(set(os.listdir(a)) | set(os.listdir(b))); rovno = 0
    for n in names:
        pa, pb = os.path.join(a, n), os.path.join(b, n)
        if n.endswith(".txt"): out.append("  ОШИБКА %s: %s" % (pa if os.path.exists(pa) else pb, open(pa if os.path.exists(pa) else pb).read()[:300])); continue
        if not (os.path.exists(pa) and os.path.exists(pb)): continue
        x, y = (np.asarray(Image.open(p), dtype=np.int16) for p in (pa, pb)); r = np.abs(x - y)
        if r.max() == 0: rovno += 1
        else: raz.append((float(r.mean()), int(r.max()), n))
    out.append("КАДРЫ: %d, совпали до точки %d, отличаются %d" % (len(names), rovno, len(raz)))
    raz.sort(reverse=True); out += ["  %s: в среднем %.3f, наибольшее %d из 255" % (n, m, mx) for m, mx, n in raz[:60]]
    if raz:
        im = Image.new("RGB", (1280, 360 * min(12, len(raz))))
        for i, (m, mx, n) in enumerate(raz[:12]):
            for j, p in enumerate((a, b)): im.paste(Image.open(os.path.join(p, n)).resize((640, 360)), (640 * j, 360 * i))
            ImageDraw.Draw(im).text((6, 360 * i + 4), "%s staroe | novoe  %.2f" % (n, m), fill=(255, 230, 40))
        im.save(os.path.join(KUDA, "otlichiya.jpg"), quality=88)
    zv = []
    for p in (os.path.join(KUDA, "staroe.wav"), os.path.join(F, "out", "zvuk.wav")):
        raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", p, "-ac", "1", "-ar", "48000", "-f", "s16le", "-"], capture_output=True).stdout
        zv.append(np.frombuffer(raw, dtype=np.int16).astype(np.int32))
    n = min(map(len, zv))
    out.append("ЗВУК: %.2f с и %.2f с, наибольшая разница %d из 32767" % (len(zv[0]) / 48000, len(zv[1]) / 48000, int(np.abs(zv[0][:n] - zv[1][:n]).max())))
    open(os.path.join(KUDA, "itog.txt"), "w", encoding="utf-8").write("\n".join(out)); print("\n".join(out))


{"staroe": staroe, "novoe": novoe, "itog": itog}[sys.argv[1]]()
