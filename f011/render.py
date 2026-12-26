#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F011 «Три генсека» — рендер по раскадровке. Запуск из f011/:
  python3 render.py --block 1 --probe 2          # контактный лист пробных кадров каждые 2с
  python3 render.py --block 1                    # полный рендер блока → out/K1.mp4 (+ out/K1_sheet.jpg)
  python3 render.py --block 0 --raskadrovka raskadrovka_test.json --probe 1   # проба движка (ЗАДАЧА 5)
До рендера ВСЕГДА прогоняются гейты (gates.py)."""
import os, sys, math, json, argparse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw
import shot as S
import gates
import zvuk
import core as C  # уже на sys.path (его подключил shot.py)

OUT = os.path.join(HERE, "out")


def sheet_from_frames(images_with_tc, out_path, cols=6, rows_per_sheet=4, tile_w=320, tile_h=180):
    n = len(images_with_tc)
    per_sheet = cols * rows_per_sheet
    paths = []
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


def frame_at(frames, t):
    return next((f for f in frames if f["t0"] - 1e-6 <= t < f["t1"]), frames[-1])


def do_probe(frames, block, step):
    if not frames: raise SystemExit("ПРОБА: в блоке %s нет кадров" % block)
    t0, t1 = frames[0]["t0"], frames[-1]["t1"]
    imgs = []; t = t0
    while t < t1 - 1e-6:
        im = S.compose(frame_at(frames, t), t)
        imgs.append((im, "%.1fс" % t)); t += step
    os.makedirs(OUT, exist_ok=True)
    out_path = os.path.join(OUT, "probe_b%s.jpg" % block)
    paths = sheet_from_frames(imgs, out_path)
    print("ПРОБА: %d кадров, лист(ы): %s" % (len(imgs), ", ".join(paths)))
    return paths


def collect_sfx_events(frames, block_t0):
    """звук на каждой склейке (его слово 23.12: 40%, 8–10 разных, не раньше чем через два других)"""
    ev = []; last = []; names = zvuk.NAMES
    for i, f in enumerate(frames):
        pool = [n for n in names if n not in last[-2:]] or names
        n = pool[i % len(pool)]; last.append(n)
        ev.append((zvuk.path(n), max(0.0, f["t0"] - block_t0 + 0.02), 0.40))
    return ev


def collect_voice_events(frames, block_t0, block_t1, timing):
    """подлинные голоса в своих слотах: аудио из клипа-источника (golosa.json) в момент диктор-дорожки n"""
    ev = []; gol = S.golosa(); by_n = {e["n"]: e for e in timing}; seen_n = set()
    for f in frames:
        n = f.get("n")
        if n is None or n in seen_n or n not in gol: continue
        e = by_n.get(n)
        if not e or not (block_t0 - 0.01 <= e["start"] < block_t1): continue
        g = gol[n]; seen_n.add(n)
        ev.append({"file": S.apath("clips", g["video"]), "src_start": g["start"], "dur": g["dur"],
                   "at": e["start"] - block_t0, "end": e["end"] - block_t0})
    return ev


def ffmpeg():
    return C.ffmpeg()


def mix_audio(block_t0, block_t1, sfx_ev, voice_ev, base_wav, out_wav):
    dur = block_t1 - block_t0
    inputs = ["-ss", "%.3f" % block_t0, "-t", "%.3f" % dur, "-i", base_wav]
    filters = ["[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono[b0]"]; labels = []; idx = 1
    for v in voice_ev:
        if not os.path.exists(v["file"]): continue
        inputs += ["-ss", "%.3f" % v["src_start"], "-t", "%.3f" % v["dur"], "-i", v["file"]]
        d_ms = max(0, int(v["at"] * 1000))
        filters.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,"
                        "afade=t=in:st=0:d=0.06,afade=t=out:st=%.3f:d=0.06,adelay=%d|%d,volume=1.15[v%d]" %
                        (idx, max(0.0, v["dur"] - 0.06), d_ms, d_ms, idx))
        labels.append("[v%d]" % idx); idx += 1
    for path, at, vol in sfx_ev:
        if not os.path.exists(path): continue
        inputs += ["-i", path]
        d_ms = max(0, int(at * 1000))
        filters.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,adelay=%d|%d,volume=%.2f[s%d]" %
                        (idx, d_ms, d_ms, vol, idx))
        labels.append("[s%d]" % idx); idx += 1
    mix_in = "[b0]" + "".join(labels)
    filters.append("%samix=inputs=%d:duration=first:dropout_transition=0,volume=1.6[mix]" % (mix_in, 1 + len(labels)))
    fc = ";".join(filters)
    cmd = [ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "[mix]", "-ar", "48000", "-ac", "1", out_wav]
    subprocess.run(cmd, check=True)


def do_render(frames, block, voice_wav, out_dir):
    t0, t1 = frames[0]["t0"], frames[-1]["t1"]; dur = t1 - t0
    os.makedirs(out_dir, exist_ok=True)
    raw = os.path.join(out_dir, "K%s_raw.mp4" % block)
    proc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", "%dx%d" % (S.W, S.H), "-r", str(S.FPS), "-i", "-", "-an",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", raw],
                             stdin=subprocess.PIPE)
    n_frames = int(round(dur * S.FPS)); used_now = set()
    for i in range(n_frames):
        t = t0 + i / S.FPS
        fr = frame_at(frames, t)
        used_now |= set(S.used_files(fr))
        img = S.compose(fr, t)
        proc.stdin.write(img.convert("RGB").tobytes())
        if i % (S.FPS * 10) == 0:
            S.close_unused(used_now); used_now = set()
    proc.stdin.close(); proc.wait()
    timing = json.load(open(os.path.join(HERE, "voice", "timing.json"), encoding="utf-8"))
    sfx_ev = collect_sfx_events(frames, t0)
    voice_ev = collect_voice_events(frames, t0, t1, timing)
    wav_out = os.path.join(out_dir, "K%s_audio.wav" % block)
    mix_audio(t0, t1, sfx_ev, voice_ev, voice_wav, wav_out)
    mp4 = os.path.join(out_dir, "K%s.mp4" % block)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", raw, "-i", wav_out,
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", mp4], check=True)
    os.remove(raw); os.remove(wav_out)
    sheet_imgs = []; t = t0
    while t < t1 - 1e-6:
        sheet_imgs.append((S.compose(frame_at(frames, t), t), "%.0fс" % t)); t += 10.0
    sheet_from_frames(sheet_imgs, os.path.join(out_dir, "K%s_sheet.jpg" % block), rows_per_sheet=100)
    print("РЕНДЕР K%s: %s (%.1f с)" % (block, mp4, dur))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", required=True)
    ap.add_argument("--probe", type=float, default=None)
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--voice", default=None)
    a = ap.parse_args()
    path = a.raskadrovka or os.path.join(HERE, "raskadrovka.json")
    block = int(a.block)
    gates.run(path, block=block)
    frames_all = S.load(path)
    frames = S.block_frames(frames_all, block)
    if a.probe:
        do_probe(frames, block, a.probe)
    else:
        voice_wav = a.voice or os.path.join(HERE, "voice", "voice.wav")
        do_render(frames, block, voice_wav, OUT)


if __name__ == "__main__":
    main()
