#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — Д3: рендер/пробы по образцу f009/render9.py. ИМПОРТИРУЕТ движок f009 целиком
(shot9/gates9/render9/zvuk9/ikon9), добавляет только профиль f006 (ov6/ikon6/zvuk6 — наложения/
иконки/звуки; gates6 — доп. гейты «не брать»/символика-без-blur). Запуск из f006/ (как у f009):
  python3 render6.py --block 1 --probe 2          # контактный лист пробных кадров каждые 2с
  python3 render6.py --block all --gates-only      # только гейты по всем 12 блокам, без рендера
  python3 render6.py --block 1                     # полный рендер блока
Архив (видео/фото/сканы) — в f006/archiv (как у f009), voice.wav — в f006/voice/voice.wav."""
import os
import sys
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
F009 = os.path.join(HERE, "..", "f009")
sys.path.insert(0, os.path.abspath(F009))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))

import shot9 as S          # noqa: E402
import render9             # noqa: E402
import gates6               # noqa: E402  — сам тянет gates9 + ov6/ikon6/zvuk6 (регистрация наложений)

RASK_PATH = os.path.join(HERE, "raskadrovka.json")
VOICE_PATH = os.path.join(HERE, "voice", "voice.wav")
OUT = os.path.join(HERE, "out")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default=None)
    ap.add_argument("--probe", type=float, default=None)
    ap.add_argument("--probe-big", action="store_true")
    ap.add_argument("--tile", type=int, default=960)
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--voice", default=None)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--chunks", default=None)
    ap.add_argument("--gates-only", action="store_true", help="только гейты (все блоки или --block), без рендера")
    ap.add_argument("--check-overlays", action="store_true",
                     help="ПРОВЕРКА наложений: один кадр (середина плана) на КАЖДЫЙ план всей раскадровки "
                          "(все 12 блоков, 373 плана) -> лист(ы) out/overlays_check*.jpg. Не рендер (без звука/ffmpeg-кодирования видео) — "
                          "только PIL-кадры, как контактный лист. Гейты по всем блокам прогоняются перед этим как обычно.")
    a = ap.parse_args()
    path = a.raskadrovka or RASK_PATH
    if a.check_overlays:
        gates6.run(path, None)
        frames_all = S.close_gaps(S.load(path))
        imgs = []
        dark_hits = []
        used_now = set()
        frames_sorted = sorted(frames_all, key=lambda x: x["t0"])
        for i, fr in enumerate(frames_sorted):
            tmid = (float(fr["t0"]) + float(fr["t1"])) / 2.0
            im = S.compose(fr, tmid)
            used_now |= set(S.used_files(fr))
            if i % 8 == 0:   # держать открытыми декодеры видео на все 373 плана — так уронило
                # раннер по памяти (run 52666690613, 49 мин, упал без явного шага); закрываем
                # неиспользуемые декодеры, как это делает render9._render_range на полном рендере
                S.close_unused(used_now)
                used_now = set()
            br = S.frame_brightness(im)
            if fr["base"].get("type") != "none" and br < 0.08:
                dark_hits.append((fr["id"], round(tmid, 2)))
            # сразу уменьшаем до размера плитки — 373 полных кадра 1920x1080 одновременно в памяти
            # (~2+ ГБ) вперемешку с открытыми видео-декодерами, похоже, и уронили раннер на run
            # 52666690613 (49 мин, без явного шага); плитка всё равно именно такого размера
            im_small = im.resize((320, 180))
            imgs.append((im_small, "%s %.1fс" % (fr["id"], tmid)))
        os.makedirs(OUT, exist_ok=True)
        paths = render9.sheet_from_frames(imgs, os.path.join(OUT, "overlays_check.jpg"), cols=6, rows_per_sheet=6, tile_w=320, tile_h=180)
        print("ПРОВЕРКА НАЛОЖЕНИЙ: %d планов, лист(ы): %s" % (len(imgs), ", ".join(paths)))
        if dark_hits:
            print("ПРЕДУПРЕЖДЕНИЕ: почти чёрные кадры —", dark_hits)
        return
    if a.block is None:
        raise SystemExit("--block обязателен (номер 1..12 или all)")
    block = a.block if a.block == "all" else int(a.block)
    gates6.run(path, None if block == "all" else block)   # падает сам, если есть нарушения
    if a.gates_only:
        print("ГЕЙТЫ F006: только проверка, рендер не запускался")
        return
    frames_all = S.close_gaps(S.load(path))
    frames = S.close_gaps(frames_all) if block == "all" else S.block_frames(frames_all, block)
    voice_wav = a.voice or VOICE_PATH
    render9.OUT = OUT
    if a.probe_big:
        render9.do_probe_big(frames, block, tile=a.tile, out_dir=OUT)
        return
    if a.probe:
        render9.do_probe(frames, block, a.probe, out_dir=OUT)
        return
    if a.chunks:
        n_s, part_s = a.chunks.split(":")
        n = int(n_s)
        t0, t1 = frames[0]["t0"], frames[-1]["t1"]
        os.makedirs(OUT, exist_ok=True)
        if part_s == "assemble":
            parts = [os.path.join(OUT, "K%s_chunk_%02d.mp4" % (block, i)) for i in range(n)]
            for p in parts:
                if not os.path.exists(p):
                    raise SystemExit("ЧАНК не готов: %s" % p)
            lst = os.path.join(OUT, "K%s_chunks.txt" % block)
            open(lst, "w", encoding="utf-8").write("\n".join("file '%s'" % os.path.abspath(p) for p in parts))
            raw = os.path.join(OUT, "K%s_raw.mp4" % block)
            import subprocess
            subprocess.run([render9.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                             "-i", lst, "-c", "copy", raw], check=True)
            for p in parts:
                os.remove(p)
            os.remove(lst)
            render9.finish_block(frames, block, t0, t1, raw, voice_wav, OUT)
        else:
            i = int(part_s)
            c0 = t0 + (t1 - t0) * i / n
            c1 = t0 + (t1 - t0) * (i + 1) / n
            render9._render_range(frames, c0, c1, os.path.join(OUT, "K%s_chunk_%02d.mp4" % (block, i)))
            print("ЧАНК %d/%d готов (%.1f-%.1f с)" % (i, n, c0, c1))
        return
    render9.do_render_full(frames, block, voice_wav, OUT, workers=a.workers)


if __name__ == "__main__":
    main()
