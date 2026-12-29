#!/usr/bin/env python3
"""F009 «Ельцин и Олбрайт» — контактные листы одного ассета релиза (ЗАДАЧА 1, 29.12.2026).

Кадр каждые 5,0 с (для длинных роликов — 10,0 с), выжженный таймкод слева внизу
плитки, имя ассета в шапке листа, плитки 320x180, 6 в ряд, до 8 рядов на лист.
Листы sheet_<asset>_<NN>.jpg качество 82 -> релиз f009-sheets.
Пишет --info-out json с (asset, duration, fps, width, height, sheets).
"""
import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ffutil import (ffprobe_info, download_asset, basename_noext, upload_release,
                     build_contact_sheets, sh, extract_id, resolve_asset)

# ролики длиннее 10 минут -> шаг 10 с (имена по заданию, сверяются подстрокой в имени ассета)
LONG_STEP10 = {
    'ipQsnI38pUk', 'sibir_2021_pobeda', 'q0Zb8QqXo0A', 'XptkGHmfIWg',
    '8zVhvfjuGB0', 'WkxX76XAF4I', 'FI5Bb_zSZhE', 'hBBMEV_3hbs',
}


def step_for(video_id, duration):
    if video_id in LONG_STEP10:
        return 10.0
    if duration > 600:
        return 10.0
    return 5.0


def extract_frames(video_path, step, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    fps = 1.0 / step
    cmd = ['ffmpeg', '-y', '-i', video_path, '-vf', f'fps={fps}',
           '-qscale:v', '3', os.path.join(out_dir, 'f_%06d.jpg')]
    r = sh(cmd)
    if r.returncode != 0:
        return []
    return sorted(
        os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.endswith('.jpg')
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--asset', required=True)
    ap.add_argument('--release', default='f009-src')
    ap.add_argument('--out-release', default='f009-sheets')
    ap.add_argument('--info-out', required=True)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        cache = os.path.join(tmp, 'in')
        resolved = resolve_asset(args.asset, args.release)
        video_id = extract_id(resolved)
        video_path = download_asset(resolved, args.release, cache)
        duration, fps, width, height = ffprobe_info(video_path)
        step = step_for(video_id, duration)
        print(f"{video_id} ({resolved}): duration={duration:.1f}s fps={fps:.2f} {width}x{height} step={step}")

        frames_dir = os.path.join(tmp, 'frames')
        frames = extract_frames(video_path, step, frames_dir)
        times = [i * step for i in range(len(frames))]

        out_dir = os.path.join(tmp, 'sheets')
        n_sheets = 0
        if frames:
            n_sheets = build_contact_sheets(
                frames, times, title=video_id, out_dir=out_dir,
                name_prefix=f"sheet_{video_id}",
            )
            sheet_files = [os.path.join(out_dir, f) for f in sorted(os.listdir(out_dir))]
            upload_release(args.out_release, sheet_files)
        else:
            print(f"!! кадры не извлечены для {resolved}")

        info = {
            'id': video_id,
            'asset': resolved,
            'duration_sec': round(duration, 2),
            'fps': round(fps, 3),
            'width': width,
            'height': height,
            'step_sec': step,
            'frames': len(frames),
            'sheets': n_sheets,
        }
        with open(args.info_out, 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=2)
        print(json.dumps(info, ensure_ascii=False))


if __name__ == '__main__':
    main()
