"""Бразилия — ШОРТС «Четвёртый срок Лулы». Рендер только в GitHub Actions."""
import argparse
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import captions
import elements as el
import scenes
import sfx

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
IN_DIR = os.path.join(HERE, "in")


def scene_for_t(t):
    for i, (s0, s1, _label) in enumerate(scenes.SCENES):
        if s0 <= t < s1:
            return i, s0, s1
    if t < scenes.SCENES[0][0]:
        # сцена 0 стартует визуально с самого начала видео (без паузы/мусора на 0 с)
        return 0, 0.0, scenes.SCENES[0][1]
    i = len(scenes.SCENES) - 1
    return i, scenes.SCENES[i][0], scenes.SCENES[i][1]


GLOBE_ARCS = [
    ("Brasilia", "Washington"), ("Brasilia", "Beijing"), ("Brasilia", "Moscow"),
    ("Brasilia", "Delhi"), ("Brasilia", "Pretoria"), ("Brasilia", "Tokyo"),
]


def _camera(img, t, t0, t1):
    """Лёгкое движение камеры всего слоя — свой зум на каждую сцену."""
    dur = max(0.4, t1 - t0)
    prog = el.ease_in_out(min(1.0, max(0.0, (t - t0) / dur)))
    z = 1.00 + 0.035 * prog
    nw, nh = int(round(W * z)), int(round(H * z))
    big = img.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - W) // 2
    y0 = (nh - H) // 2
    return big.crop((x0, y0, x0 + W, y0 + H))


ICON_START = {
    "network": scenes.SCENES[8][0],
    "leaf": scenes.SCENES[10][0],
    "handshake": scenes.SCENES[11][0],
    "mountains": scenes.SCENES[13][0],
    "people": scenes.SCENES[5][0],
}


def icon_lit(t):
    out = []
    for name in el.ICON_NAMES:
        start = ICON_START.get(name, 9999)
        out.append(max(0.0, min(1.0, (t - start) / 0.5)))
    return out


def build_frame(t, idx, s0, s1, srt_entries):
    img = el.bg(t)
    if idx != scenes.PHOTO_SCENE_IDX:
        img = el.globe(img, t, cx=820, cy=1150, R=820, speed=6.0, arcs=GLOBE_ARCS)
        show, scx, scy, sscale = scenes.base_silhouette(idx, t, s0, s1)
        if show:
            img = el.brazil_glow(img, scenes.rings(), t, s0, scx, scy, sscale, pulse=(idx == 3))
    img = scenes.draw_scene(img, idx, t, s0, s1)
    img = el.light_sweep(img, t)
    img = _camera(img, t, s0, s1)
    img = el.icon_strip(img, t, icon_lit(t))
    if idx != 18:
        text = captions.current_caption(srt_entries, t)
        img = captions.draw_caption(img, text)
    return img.convert("RGB")


def render_full(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    srt_entries = captions.parse_srt(os.path.join(IN_DIR, "ТЕКСТ.srt"))
    total_frames = int(round(scenes.DURATION * FPS))
    video_tmp = os.path.join(out_dir, "video_noaudio.mp4")

    ff_cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-pix_fmt", "yuv420p", video_tmp,
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

    small_thumbs = []  # (second, Image 180x320)
    big_thumbs = []  # (second, Image 360x640)
    last_second = -1

    for i in range(total_frames):
        t = i / FPS
        idx, s0, s1 = scene_for_t(t)
        frame = build_frame(t, idx, s0, s1, srt_entries)
        proc.stdin.write(frame.tobytes())

        sec = int(t)
        if sec != last_second:
            last_second = sec
            small_thumbs.append((sec, frame.resize((180, 320), Image.LANCZOS)))
            big_thumbs.append((sec, frame.resize((360, 640), Image.LANCZOS)))

        if i % 300 == 0:
            print(f"frame {i}/{total_frames} t={t:.2f}s scene={idx}", flush=True)

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        print("ffmpeg (видео) завершился с ошибкой", file=sys.stderr)
        sys.exit(1)

    # --- звук: синтез sfx + сведение с голосом ---
    sfx_wav = os.path.join(out_dir, "sfx.wav")
    track = sfx.build_track(scenes.DURATION, scenes.SFX_EVENTS)
    sfx.write_wav(sfx_wav, track)

    voice_mp3 = os.path.join(IN_DIR, "ТЕКСТ.mp3")
    final_mp4 = os.path.join(out_dir, "brazil_short.mp4")
    mix_cmd = [
        "ffmpeg", "-y",
        "-i", video_tmp,
        "-i", voice_mp3,
        "-i", sfx_wav,
        "-filter_complex",
        "[2:a]volume=0.2[sfx];[1:a][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", final_mp4,
    ]
    subprocess.run(mix_cmd, check=True)
    os.remove(video_tmp)

    build_sheet(small_thumbs, os.path.join(out_dir, "sheet.jpg"), cols=6, tile=(180, 320))
    build_big_sheets(big_thumbs, out_dir, per_sheet=12, cols=3, tile=(360, 640))

    print(f"готово: {final_mp4}")


def _label_tile(im, text):
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default()
    d.rectangle([0, 0, 46, 20], fill=(0, 0, 0, 180))
    d.text((3, 2), text, font=f, fill=(255, 255, 0))
    return im


def build_sheet(thumbs, out_path, cols, tile):
    if not thumbs:
        return
    tw, th = tile
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for i, (sec, im) in enumerate(thumbs):
        im = _label_tile(im.copy(), f"{sec}s")
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet.save(out_path, quality=88)


def build_big_sheets(thumbs, out_dir, per_sheet, cols, tile):
    tw, th = tile
    n_sheets = math.ceil(len(thumbs) / per_sheet) if thumbs else 0
    for s in range(n_sheets):
        chunk = thumbs[s * per_sheet:(s + 1) * per_sheet]
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
        for i, (sec, im) in enumerate(chunk):
            im2 = _label_tile(im.copy(), f"{sec}s")
            sheet.paste(im2, ((i % cols) * tw, (i // cols) * th))
        sheet.save(os.path.join(out_dir, f"sheet_big_{s + 1}.jpg"), quality=90)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    args = ap.parse_args()
    render_full(args.out)
