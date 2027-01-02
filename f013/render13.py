#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «СССР вернётся» — рендер по раскадровке (по образцу f011/render.py). Запуск из f013/:
  python3 render13.py --block 1 --probe 2                 # контактный лист пробных кадров каждые 2с
  python3 render13.py --block 1                            # полный рендер блока → out/K1.mp4 (+ out/K1_sheet.jpg)
  python3 render13.py --block 1 --chunks 2:0                # рендер чанка 0 из 2 (видео без звука)
  python3 render13.py --block 1 --chunks 2:assemble         # склейка чанков + звук + лист
  python3 render13.py --block 0 --raskadrovka raskadrovka_test.json --probe 1   # проба движка (п.7)
До рендера ВСЕГДА прогоняются гейты (gates13.py)."""
import os, sys, math, json, argparse, subprocess, multiprocessing
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw
import shot13 as S
import gates13
import zvuk13

OUT = os.path.join(HERE, "out")
MUSIC_DIR = os.path.join(HERE, "music")
MAX_GAP_SFX = 2   # один и тот же звук не чаще чем через два других (п.4 задания)


def frame_at(frames, t):
    return next((f for f in frames if f["t0"] - 1e-6 <= t < f["t1"]), frames[-1])


def sheet_from_frames(images_with_tc, out_path, cols=6, rows_per_sheet=4, tile_w=320, tile_h=180):
    n = len(images_with_tc); per_sheet = cols * rows_per_sheet; paths = []
    for s0 in range(0, n, per_sheet):
        chunk = images_with_tc[s0:s0 + per_sheet]
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), (10, 10, 12))
        for i, (im, tc) in enumerate(chunk):
            t = im.resize((tile_w, tile_h), Image.LANCZOS).copy()
            ImageDraw.Draw(t).text((6, 4), tc, fill=(255, 230, 40))
            sheet.paste(t, ((i % cols) * tile_w, (i // cols) * tile_h))
        p = out_path if n <= per_sheet else out_path.replace(".jpg", "_%d.jpg" % (s0 // per_sheet + 1))
        sheet.save(p, quality=88); paths.append(p)
    return paths


def do_probe(frames, block, step, out_dir=OUT):
    if not frames: raise SystemExit("ПРОБА: в блоке %s нет планов" % block)
    t0, t1 = frames[0]["t0"], frames[-1]["t1"]
    imgs = []; t = t0; dark_hits = []
    while t < t1 - 1e-6:
        fr = frame_at(frames, t)
        im = S.compose(fr, t)
        if fr["base"].get("type") != "none" and S.frame_brightness(im) < 0.08:
            dark_hits.append((fr["id"], round(t, 2)))
        imgs.append((im, "%s %.1fс" % (fr["id"], t))); t += step
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "probe_b%s.jpg" % block)
    paths = sheet_from_frames(imgs, out_path)
    print("ПРОБА: %d кадров, лист(ы): %s" % (len(imgs), ", ".join(paths)))
    if dark_hits: print("ПРЕДУПРЕЖДЕНИЕ: почти чёрные кадры вне none — %s" % dark_hits)
    return paths


def do_icon_sheet(out_dir=OUT):
    """лист всех иконок (п.9, 29.12, 3-й круг): сетка, 300×300 на тёмно-сером (под size=200, с
    запасом на тень/свечение), имя под ней 28px → out/ikonki.jpg. Плюс таблица в лог: имя →
    реальная ширина/высота спрайта (bbox непрозрачных пикселей) при size=200 — проверка, что
    каждая иконка действительно ≥180px (решение режиссёра 29.12, 6-й круг, проверка после фикса
    авто-масштаба)."""
    import ikon13 as I
    names = sorted(I.ICONS.keys())
    cols, cell, lab_h = 6, 300, 44
    rows = math.ceil(len(names) / cols)
    sheet = Image.new("RGB", (cols * cell, rows * (cell + lab_h)), (28, 28, 30))
    print("ТАБЛИЦА РАЗМЕРОВ ИКОНОК (size=200, измерено по bbox непрозрачных пикселей):")
    bad = []
    for i, name in enumerate(names):
        r, c = divmod(i, cols)
        sp = I.sprite(name, 200)
        bbox = sp.split()[3].getbbox()
        bw, bh = (bbox[2] - bbox[0], bbox[3] - bbox[1]) if bbox else (0, 0)
        mark = "" if min(bw, bh) >= 180 else "  <-- МЕЛКО"
        if min(bw, bh) < 180: bad.append(name)
        print("  %-20s %dx%d%s" % (name, bw, bh, mark))
        x0 = c * cell + (cell - sp.size[0]) // 2; y0 = r * (cell + lab_h) + (cell - sp.size[1]) // 2
        sheet.paste(sp, (x0, y0), sp)
        d = ImageDraw.Draw(sheet)
        f = S.C.font("head_l", 28 * S.SS)
        tw = S.C.text_w(d, name, f, 0.02) / S.SS
        d.text((c * cell + cell / 2 - tw / 2, r * (cell + lab_h) + cell + 6), name, font=S.C.font("head_l", 28), fill=(220, 220, 224))
    print("ИТОГО мельче 180px: %d из %d: %s" % (len(bad), len(names), bad))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "ikonki.jpg")
    sheet.save(out_path, quality=92)
    print("ЛИСТ ИКОНОК: %d штук, %s" % (len(names), out_path))
    return out_path


def do_probe_big(frames, block, tile=960, out_dir=OUT):
    """проба КРУПНЕЕ (его слово 29.12, второй круг — «по мелким плиткам судить нельзя»): одна плитка
    tile×tile*9/16 на КАЖДЫЙ план (не через равный шаг времени), в середине плана; 2 плитки в ряд ×
    2 ряда = 4 плана на лист. Лист — out/probe_big_b{block}.jpg (+ _2, _3…)."""
    if not frames: raise SystemExit("ПРОБА: в блоке %s нет планов" % block)
    tile_h = int(tile * 9 / 16)
    frames_sorted = sorted(frames, key=lambda f: f["t0"])
    imgs = []; dark_hits = []
    for fr in frames_sorted:
        tmid = (float(fr["t0"]) + float(fr["t1"])) / 2.0
        im = S.compose(fr, tmid)
        br = S.frame_brightness(im)
        if fr["base"].get("type") != "none" and br < 0.08: dark_hits.append((fr["id"], round(tmid, 2)))
        imgs.append((im, "%s %.1fс" % (fr["id"], tmid)))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "probe_big_b%s.jpg" % block)
    paths = sheet_from_frames(imgs, out_path, cols=2, rows_per_sheet=2, tile_w=tile, tile_h=tile_h)
    print("ПРОБА КРУПНАЯ: %d планов, плитка %dx%d, лист(ы): %s" % (len(imgs), tile, tile_h, ", ".join(paths)))
    if dark_hits: print("ПРЕДУПРЕЖДЕНИЕ: почти тёмные планы (середина) вне none — %s" % dark_hits)
    return paths


def collect_sfx_events(frames, block_t0):
    """звук по списку sounds у каждого плана {t,name}; гейт очерёдности — тот же не раньше чем через
    MAX_GAP_SFX других (п.4 задания)."""
    ev = []; last = []
    for f in frames:
        for s in f.get("sounds", []) or []:
            name = s["name"]
            fn = name if name.endswith(".wav") else name + ".wav"  # имена в раскадровке без .wav, в NAMES — с .wav (7-й круг)
            if fn not in zvuk13.NAMES: raise SystemExit("РЕНДЕР: неизвестный звук %r (план %s) — см. zvuk13.NAMES" % (name, f["id"]))
            if last[-MAX_GAP_SFX:].count(name) > 0:
                print("ПРЕДУПРЕЖДЕНИЕ: звук %r на плане %s повторяется раньше, чем через %d других" % (name, f["id"], MAX_GAP_SFX))
            last.append(name)
            ev.append((zvuk13.path(fn), max(0.0, float(f["t0"]) + float(s["t"]) - block_t0), 0.20))  # 0.20: его слово 30.12 — звуки вдвое тише
    return ev


def ffmpeg():
    return S.C.ffmpeg()


def mix_audio(sfx_ev, dur, voice_wav, music_path, out_wav):
    inputs = []; filters = []; labels = []; idx = 0
    if voice_wav and os.path.exists(voice_wav):
        inputs += ["-i", voice_wav]; filters.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono[b0]" % idx); base_lab = "[b0]"; idx += 1
    else:
        inputs += ["-f", "lavfi", "-t", "%.3f" % dur, "-i", "anullsrc=r=48000:cl=mono"]; filters.append("[%d:a]anull[b0]" % idx); base_lab = "[b0]"; idx += 1
    for path, at, vol in sfx_ev:
        if not os.path.exists(path): continue
        inputs += ["-i", path]; d_ms = max(0, int(at * 1000))
        filters.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,adelay=%d|%d,volume=%.2f[s%d]" % (idx, d_ms, d_ms, vol, idx))
        labels.append("[s%d]" % idx); idx += 1
    if music_path and os.path.exists(music_path):
        inputs += ["-stream_loop", "-1", "-t", "%.3f" % dur, "-i", music_path]
        filters.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,afade=t=in:st=0:d=1.0,volume=0.15[mus]" % idx)
        labels.append("[mus]"); idx += 1
    mix_in = base_lab + "".join(labels)
    filters.append("%samix=inputs=%d:duration=first:dropout_transition=0,volume=1.4[mix]" % (mix_in, 1 + len(labels)))
    fc = ";".join(filters)
    cmd = [ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "[mix]", "-ar", "48000", "-ac", "1", out_wav]
    subprocess.run(cmd, check=True)


def _render_range(frames, t0, t1, raw_path):
    proc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", "%dx%d" % (S.W, S.H), "-r", str(S.FPS), "-i", "-", "-an",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", raw_path],
                             stdin=subprocess.PIPE)
    n_frames = int(round((t1 - t0) * S.FPS)); used_now = set(); dark_streak = 0.0
    for i in range(n_frames):
        t = t0 + i / S.FPS
        fr = frame_at(frames, t)
        used_now |= set(S.used_files(fr))
        img = S.compose(fr, t)
        if fr["base"].get("type") != "none":
            # сцена: окно на тёмной подложке — средняя яркость законно низкая (7-й круг, 30.12)
            is_titry = fr.get("kind") in ("titry", "credits") or str(fr["id"]).startswith("B14_titry")
            dark_thresh = 0.025 if (getattr(S, "SCENE_LAST", False) or is_titry) else 0.08
            if S.frame_brightness(img) < dark_thresh:
                dark_streak += 1.0 / S.FPS
                if dark_streak > 0.5:
                    proc.stdin.close(); proc.kill()
                    raise SystemExit("ГЕЙТ: ПОЧТИ ЧЁРНЫЙ КАДР дольше 0,5с вне none — план %s, t=%.2f" % (fr["id"], t))
            else:
                dark_streak = 0.0
        proc.stdin.write(img.convert("RGB").tobytes())
        if i % (S.FPS * 10) == 0: S.close_unused(used_now); used_now = set()
    proc.stdin.close(); proc.wait()
    if proc.returncode: raise SystemExit("РЕНДЕР: ffmpeg упал на %s" % raw_path)


def do_render_full(frames, block, voice_wav, out_dir, workers=2):
    """полный рендер в N потоков (по умолчанию 2 — п.6 задания): диапазон времени режется на N частей,
    каждая — отдельный процесс (свой набор декодеров, закрываются после каждого кадра своей частью —
    грабли Собчака: 7 ГБ раннер падал без close_unused)."""
    t0, t1 = frames[0]["t0"], frames[-1]["t1"]; os.makedirs(out_dir, exist_ok=True)
    parts = [os.path.join(out_dir, "K%s_chunk_%02d.mp4" % (block, i)) for i in range(workers)]
    procs = []
    for i in range(workers):
        c0 = t0 + (t1 - t0) * i / workers; c1 = t0 + (t1 - t0) * (i + 1) / workers
        p = multiprocessing.Process(target=_render_range, args=(frames, c0, c1, parts[i]))
        p.start(); procs.append(p)
    for p in procs:
        p.join()
        if p.exitcode: raise SystemExit("РЕНДЕР: процесс чанка упал (код %s)" % p.exitcode)
    lst = os.path.join(out_dir, "K%s_chunks.txt" % block)
    open(lst, "w", encoding="utf-8").write("\n".join("file '%s'" % os.path.abspath(p) for p in parts))
    raw = os.path.join(out_dir, "K%s_raw.mp4" % block)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw], check=True)
    for p in parts: os.remove(p)
    os.remove(lst)
    finish_block(frames, block, t0, t1, raw, voice_wav, out_dir)


def finish_block(frames, block, t0, t1, raw, voice_wav, out_dir):
    dur = t1 - t0
    sfx_ev = collect_sfx_events(frames, t0)
    music_path = None
    if os.path.isdir(MUSIC_DIR):
        cands = sorted(os.listdir(MUSIC_DIR))
        music_path = os.path.join(MUSIC_DIR, cands[0]) if cands else None
    wav_out = os.path.join(out_dir, "K%s_audio.wav" % block)
    mix_audio(sfx_ev, dur, voice_wav, music_path, wav_out)
    mp4 = os.path.join(out_dir, "K%s.mp4" % block)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", raw, "-i", wav_out, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", mp4], check=True)
    os.remove(raw); os.remove(wav_out)
    if isinstance(block, int) or (isinstance(block, str) and block.isdigit()):   # полный рендер
        # блока по его номеру — отдельное имя BLOCK_NN.mp4 для сдачи в f013-out (его слово 29.12,
        # 6-й круг), K{block}.mp4 остаётся для внутренней склейки (f013_concat.yml ждёт это имя)
        block_mp4 = os.path.join(out_dir, "BLOCK_%02d.mp4" % int(block))
        import shutil; shutil.copyfile(mp4, block_mp4)
    sheet_imgs = []; t = t0
    while t < t1 - 1e-6:
        sheet_imgs.append((S.compose(frame_at(frames, t), t), "%.0fс" % t)); t += 3.0   # лист каждые
        # 3с (было 10с), имя full_bN — доклад/контроль полного рендера (6-й круг)
    sheet_from_frames(sheet_imgs, os.path.join(out_dir, "full_b%s.jpg" % block), rows_per_sheet=24)
    print("РЕНДЕР K%s: %s (%.1f с)" % (block, mp4, dur))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default=None)
    ap.add_argument("--icon-sheet", action="store_true", help="лист всех иконок → out/ikonki.jpg (без гейтов/раскадровки)")
    ap.add_argument("--probe", type=float, default=None)
    ap.add_argument("--probe-big", action="store_true", help="один кадр на КАЖДЫЙ план (середина), крупные плитки (--tile)")
    ap.add_argument("--tile", type=int, default=960)
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--voice", default=None)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--chunks", default=None, help="N:i (рендер чанка i из N) или N:assemble (склейка+звук+лист)")
    a = ap.parse_args()
    if a.icon_sheet:
        do_icon_sheet()
        return
    path = a.raskadrovka or os.path.join(HERE, "raskadrovka.json")
    if a.block is None: raise SystemExit("--block обязателен")
    block = a.block if a.block == "all" else int(a.block)
    gates13.run(path, block=None if block == "all" else block)
    frames_all = S.close_gaps(S.load(path))
    frames = S.close_gaps(frames_all) if block == "all" else S.block_frames(frames_all, block)
    voice_wav = a.voice or os.path.join(HERE, "voice", "voice.wav")
    if a.probe_big:
        do_probe_big(frames, block, tile=a.tile)
        return
    if a.probe:
        do_probe(frames, block, a.probe)
        return
    out_dir = OUT
    if a.chunks:
        n_s, part_s = a.chunks.split(":")
        n = int(n_s)
        t0, t1 = frames[0]["t0"], frames[-1]["t1"]; os.makedirs(out_dir, exist_ok=True)
        if part_s == "assemble":
            parts = [os.path.join(out_dir, "K%s_chunk_%02d.mp4" % (block, i)) for i in range(n)]
            for p in parts:
                if not os.path.exists(p): raise SystemExit("ЧАНК не готов: %s" % p)
            lst = os.path.join(out_dir, "K%s_chunks.txt" % block)
            open(lst, "w", encoding="utf-8").write("\n".join("file '%s'" % os.path.abspath(p) for p in parts))
            raw = os.path.join(out_dir, "K%s_raw.mp4" % block)
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw], check=True)
            for p in parts: os.remove(p)
            os.remove(lst)
            finish_block(frames, block, t0, t1, raw, voice_wav, out_dir)
        else:
            i = int(part_s)
            c0 = t0 + (t1 - t0) * i / n; c1 = t0 + (t1 - t0) * (i + 1) / n
            _render_range(frames, c0, c1, os.path.join(out_dir, "K%s_chunk_%02d.mp4" % (block, i)))
            print("ЧАНК %d/%d готов (%.1f–%.1f с)" % (i, n, c0, c1))
        return
    do_render_full(frames, block, voice_wav, out_dir, workers=a.workers)


if __name__ == "__main__":
    main()
