#!/usr/bin/env python3
"""F009 «Ельцин и Олбрайт» — вырезка кусков и выдёргивание кадров (ЗАДАЧА 2/3, 29.12.2026).

Режим cut: спецификация — список {asset, start, end, name, audio: true/false, speed: 1.0}.
  Вырезает -ss точный (seek до -i + реэнкод = кадрово точно), перекодирует в h264
  1920x1080 25fps, звук aac 48k (если audio=true), иначе без звука.
  Для каждого куска — лист кадров с шагом 1,0 с, таймкод ИСХОДНИКА (start + локальное время).
  Результат (<name>.mp4 + sheet_<name>_NN.jpg) -> релиз f009-cuts.

Режим frames: список {asset, sec, name}. Полноразмерный PNG кадр на точной секунде
  исходника -> <name>.png -> релиз f009-cuts.
"""
import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ffutil import (ffprobe_info, download_asset, upload_release, build_contact_sheets,
                     sh, resolve_asset)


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

    resolved = resolve_asset(asset, release_src)
    src = download_asset(resolved, release_src, cache_dir)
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
    resolved = resolve_asset(asset, release_src)
    src = download_asset(resolved, release_src, cache_dir)
    out_png = os.path.join(work_dir, f"{name}.png")
    cmd = ['ffmpeg', '-y', '-ss', f'{sec:.3f}', '-i', src,
           '-frames:v', '1', '-q:v', '2', out_png]
    r = sh(cmd)
    if r.returncode != 0 or not os.path.exists(out_png):
        raise RuntimeError(f"ffmpeg frame failed for {name}")
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', required=True, help='JSON-строка, @путь или путь к файлу в репо')
    ap.add_argument('--mode', choices=['cut', 'frames'], default='cut')
    ap.add_argument('--release-src', default='f009-src')
    ap.add_argument('--release-out', default='f009-cuts')
    args = ap.parse_args()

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
