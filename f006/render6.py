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
import ov6                  # noqa: E402  — уже в sys.modules через gates6, нужен для blur-check (_orig_render_base)

RASK_PATH = os.path.join(HERE, "raskadrovka.json")
VOICE_PATH = os.path.join(HERE, "voice", "voice.wav")
OUT = os.path.join(HERE, "out")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default=None)
    ap.add_argument("--probe", type=float, default=None)
    ap.add_argument("--probe-big", action="store_true")
    ap.add_argument("--probe-big-filtered", action="store_true",
                     help="крупная проба ТОЛЬКО для планов с karta/dokument/konvert/plenka (разбор v2, финал) -> out/bigN.jpg")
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
    ap.add_argument("--icon-sheet", action="store_true", help="лист всех иконок ikon9+ikon6 -> out/ikonki.jpg")
    ap.add_argument("--blur-check", action="store_true",
                     help="план Р5: лист ДО/ПОСЛЕ размытия для всех планов с base.blur -> out/blur_sheet.jpg")
    ap.add_argument("--karta-sheet", action="store_true",
                     help="план П8: один кадр (последняя секунда плана) на каждый план с наложением karta -> out/karty_sheet.jpg")
    a = ap.parse_args()
    path = a.raskadrovka or RASK_PATH
    if a.icon_sheet:
        render9.OUT = OUT
        render9.do_icon_sheet(out_dir=OUT)
        return
    if a.blur_check:
        gates6.run(path, None)
        frames_all = S.close_gaps(S.load(path))
        candidates = [f for f in sorted(frames_all, key=lambda x: x["t0"]) if (f.get("base") or {}).get("blur")]
        if not candidates:
            print("ПРОВЕРКА РАЗМЫТИЯ: ни одного плана с base.blur не найдено")
            return
        imgs = []
        used_now = set()
        for i, fr in enumerate(candidates):
            tmid = (float(fr["t0"]) + float(fr["t1"])) / 2.0
            trel, durrel = tmid - float(fr["t0"]), float(fr["t1"]) - float(fr["t0"])
            before = ov6._orig_render_base(fr["base"], trel, durrel, fr)
            after = S.render_base(fr["base"], trel, durrel, fr)
            used_now |= set(S.used_files(fr))
            if i % 8 == 0:
                S.close_unused(used_now)
                used_now = set()
            imgs.append((before.resize((480, 270)), "%s ДО" % fr["id"]))
            imgs.append((after.resize((480, 270)), "%s ПОСЛЕ" % fr["id"]))
        os.makedirs(OUT, exist_ok=True)
        paths = render9.sheet_from_frames(imgs, os.path.join(OUT, "blur_sheet.jpg"), cols=4, rows_per_sheet=4, tile_w=480, tile_h=270)
        print("ПРОВЕРКА РАЗМЫТИЯ: %d планов (x2 до/после), лист(ы): %s" % (len(candidates), ", ".join(paths)))
        return
    if a.karta_sheet:
        gates6.run(path, None)
        frames_all = S.close_gaps(S.load(path))
        candidates = [f for f in sorted(frames_all, key=lambda x: x["t0"])
                      if any(o.get("type") == "karta" for o in f.get("overlays", []))]
        if not candidates:
            print("ПРОВЕРКА КАРТ: ни одного плана с karta не найдено")
            return
        imgs = []
        used_now = set()
        for i, fr in enumerate(candidates):
            tlast = max(0.0, float(fr["t1"]) - float(fr["t0"]) - 0.08)   # последняя секунда плана — всё уже загорелось
            im = S.compose(fr, float(fr["t0"]) + tlast)
            used_now |= set(S.used_files(fr))
            if i % 8 == 0:
                S.close_unused(used_now)
                used_now = set()
            imgs.append((im.resize((320, 180)), "%s" % fr["id"]))
        os.makedirs(OUT, exist_ok=True)
        paths = render9.sheet_from_frames(imgs, os.path.join(OUT, "karty_sheet.jpg"), cols=6, rows_per_sheet=6, tile_w=320, tile_h=180)
        print("ПРОВЕРКА КАРТ: %d планов, лист(ы): %s" % (len(candidates), ", ".join(paths)))
        return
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
    if a.probe_big_filtered:
        BIG_TYPES = {"karta", "dokument", "konvert", "plenka"}
        filtered = [f for f in frames if any(o.get("type") in BIG_TYPES for o in f.get("overlays", []))]
        if not filtered:
            print("БОЛЬШАЯ ПРОБА (фильтр): в блоке %s нет планов с karta/dokument/konvert/plenka" % block)
            return
        tile_h = int(a.tile * 9 / 16)
        imgs = []
        for fr in sorted(filtered, key=lambda f: f["t0"]):
            tmid = (float(fr["t0"]) + float(fr["t1"])) / 2.0
            im = S.compose(fr, tmid)
            imgs.append((im, "%s %.1fс" % (fr["id"], tmid)))
        os.makedirs(OUT, exist_ok=True)
        out_path = os.path.join(OUT, "big%s.jpg" % block)
        paths = render9.sheet_from_frames(imgs, out_path, cols=2, rows_per_sheet=2, tile_w=a.tile, tile_h=tile_h)
        print("БОЛЬШАЯ ПРОБА (фильтр karta/dokument/konvert/plenka): %d из %d планов блока, лист(ы): %s"
              % (len(filtered), len(frames), ", ".join(paths)))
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
