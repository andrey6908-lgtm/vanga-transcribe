#!/usr/bin/env python3
"""F009 «Ельцин и Олбрайт» — вырезка кусков и выдёргивание кадров (ЗАДАЧА 2/3, 29.12.2026).

Режим cut: спецификация — список {asset, start, end, name, audio: true/false, speed: 1.0}.
  Вырезает -ss точный (seek до -i + реэнкод = кадрово точно), перекодирует в h264
  1920x1080 25fps, звук aac 48k (если audio=true), иначе без звука.
  Для каждого куска — лист кадров с шагом 1,0 с, таймкод ИСХОДНИКА (start + локальное время).
  Результат (<name>.mp4 + sheet_<name>_NN.jpg) -> релиз f009-cuts.

Режим frames: список {asset, sec, name}. Полноразмерный PNG кадр на точной секунде
  исходника -> <name>.png -> релиз f009-cuts.

Режим sheet_from_frames: спецификация — список имён уже готовых кадров в релизе
  (строки или {name, label}), собирает их в ОДИН лист --out-name (плитки 480x270,
  6 в ряд, подпись крупно ПОД плиткой) -> релиз f009-cuts (координатор 29.12).
"""
import argparse
import json
import os
import sys
import tempfile

import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ffutil import (ffprobe_info, upload_release, build_contact_sheets,
                     sh, get_asset_path, download_asset, build_sheet_labels_below)


def load_spec(spec_arg):
    s = spec_arg.strip()
    if s.startswith('@'):
        s = s[1:]
    if os.path.exists(s):
        with open(s, encoding='utf-8') as f:
            return json.load(f)
    return json.loads(s)


def cut_one(item, release_src, cache_dir, work_dir):
    asset = item['asset']
    start = float(item['start'])
    end = float(item['end'])
    name = item['name']
    audio = bool(item.get('audio', False))
    speed = float(item.get('speed', 1.0) or 1.0)
    dur = max(0.04, end - start)

    src, resolved = get_asset_path(asset, release_src, cache_dir)
    out_mp4 = os.path.join(work_dir, f"{name}.mp4")

    vf = 'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,fps=25'
    if speed != 1.0:
        vf = f"setpts={1.0/speed}*PTS," + vf

    cmd = ['ffmpeg', '-y', '-ss', f'{start:.3f}', '-i', src, '-t', f'{dur:.3f}',
           '-vf', vf, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
           '-pix_fmt', 'yuv420p']
    if audio:
        af = []
        if speed != 1.0:
            af.append(f'atempo={speed}')
        if af:
            cmd += ['-af', ','.join(af)]
        cmd += ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000']
    else:
        cmd += ['-an']
    cmd += [out_mp4]
    r = sh(cmd)
    if r.returncode != 0 or not os.path.exists(out_mp4):
        raise RuntimeError(f"ffmpeg cut failed for {name}")

    # лист кадров куска, шаг 1.0с, таймкод = таймкод ИСХОДНИКА
    frames_dir = os.path.join(work_dir, f"frames_{name}")
    os.makedirs(frames_dir, exist_ok=True)
    fcmd = ['ffmpeg', '-y', '-ss', f'{start:.3f}', '-i', src, '-t', f'{dur:.3f}',
            '-vf', 'fps=1.0', '-qscale:v', '3',
            os.path.join(frames_dir, 'f_%05d.jpg')]
    sh(fcmd)
    frame_files = sorted(
        os.path.join(frames_dir, f) for f in os.listdir(frames_dir) if f.endswith('.jpg')
    )
    sheets = []
    if frame_files:
        times = [start + i * 1.0 for i in range(len(frame_files))]
        sheet_dir = os.path.join(work_dir, f"sheets_{name}")
        build_contact_sheets(frame_files, times, title=f"{name} ({asset})",
                              out_dir=sheet_dir, name_prefix=f"sheet_{name}")
        sheets = [os.path.join(sheet_dir, f) for f in sorted(os.listdir(sheet_dir))]
    return out_mp4, sheets


def frame_one(item, release_src, cache_dir, work_dir):
    asset = item['asset']
    sec = float(item['sec'])
    name = item['name']
    src, resolved = get_asset_path(asset, release_src, cache_dir)
    out_png = os.path.join(work_dir, f"{name}.png")
    cmd = ['ffmpeg', '-y', '-ss', f'{sec:.3f}', '-i', src,
           '-frames:v', '1', '-q:v', '2', out_png]
    r = sh(cmd)
    if r.returncode != 0 or not os.path.exists(out_png):
        raise RuntimeError(f"ffmpeg frame failed for {name}")
    return out_png


def sheet_from_frames(items, release_src, cache_dir, out_name):
    """Координатор 29.12: один лист из уже готовых кадров релиза (имена точные,
    напр. ruk_12.0.png...ruk_17.0.png) — плитки 480x270, 6 в ряд, подпись
    (секунда) крупно ПОД плиткой, не поверх кадра."""
    paths, labels = [], []
    for it in items:
        if isinstance(it, str):
            name, label = it, None
        else:
            name, label = it['name'], it.get('label')
        if label is None:
            m = re.search(r'(-?\d+(?:\.\d+)?)', os.path.splitext(name)[0])
            label = m.group(1) if m else os.path.splitext(name)[0]
        path = download_asset(name, release_src, cache_dir)
        paths.append(path)
        labels.append(label)
    out_path = os.path.join(cache_dir, out_name)
    build_sheet_labels_below(paths, labels, out_path, cols=6, tile_w=480, tile_h=270,
                              font_size=34)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', required=True, help='JSON-строка, @путь или путь к файлу в репо')
    ap.add_argument('--mode', choices=['cut', 'frames', 'sheet_from_frames'], default='cut')
    ap.add_argument('--release-src', default='f009-src')
    ap.add_argument('--release-out', default='f009-cuts')
    ap.add_argument('--out-name', default='sheet.jpg',
                     help='имя файла для режима sheet_from_frames')
    args = ap.parse_args()

    if args.mode == 'sheet_from_frames':
        items = load_spec(args.spec)
        if not isinstance(items, list):
            raise SystemExit('spec должен быть списком имён/объектов')
        with tempfile.TemporaryDirectory() as tmp:
            out_path = sheet_from_frames(items, args.release_src, tmp, args.out_name)
            upload_release(args.release_out, [out_path])
        print(json.dumps({'ok': True, 'out': args.out_name}, ensure_ascii=False))
        return

    items = load_spec(args.spec)
    if not isinstance(items, list):
        raise SystemExit('spec должен быть списком объектов')

    with tempfile.TemporaryDirectory() as tmp:
        cache = os.path.join(tmp, 'in')
        work = os.path.join(tmp, 'out')
        os.makedirs(work, exist_ok=True)
        to_upload = []
        report = []
        for item in items:
            try:
                if args.mode == 'cut':
                    out_mp4, sheets = cut_one(item, args.release_src, cache, work)
                    to_upload.append(out_mp4)
                    to_upload.extend(sheets)
                    report.append({'name': item['name'], 'ok': True, 'sheets': len(sheets)})
                else:
                    out_png = frame_one(item, args.release_src, cache, work)
                    to_upload.append(out_png)
                    report.append({'name': item['name'], 'ok': True})
            except Exception as e:
                print(f"!! {item.get('name')}: {e}")
                report.append({'name': item.get('name'), 'ok': False, 'error': str(e)})

        if to_upload:
            upload_release(args.release_out, to_upload)

        print(json.dumps(report, ensure_ascii=False, indent=2))
        if any(not r['ok'] for r in report):
            raise SystemExit(1)


if __name__ == '__main__':
    main()
