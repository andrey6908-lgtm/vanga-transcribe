#!/usr/bin/env python3
"""Полная сборка «Игры — ШОРТС» движком cinecode: Chrome (capture.mjs, кадр — чистая функция времени)
-> видео без звука -> синтез sfx -> микс с озвучкой -> мастер-трек -14 LUFS, мукс с видео -> контактные листы.
Клон render.py из shorts/brazil_cc (один стиль, без вариантов)."""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, **kw):
    print('>>>', ' '.join(cmd))
    subprocess.run(cmd, cwd=HERE, check=True, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='out')
    ap.add_argument('--workers', default='3')
    args = ap.parse_args()

    outdir = args.out
    os.makedirs(os.path.join(HERE, outdir), exist_ok=True)

    picture = os.path.join(outdir, 'picture.mp4')
    run(['node', os.path.join('tools', 'capture.mjs'),
         '--url', 'shot_games.html',
         '--video', picture,
         '--workers', args.workers,
         '--crf', '18', '--maxrate', '10M'])

    run([sys.executable, 'sfx_synth.py', os.path.join('assets', 'sfx')])
    run([sys.executable, 'audio_build.py'])

    final_mp4 = os.path.join(outdir, 'games_short.mp4')
    run([sys.executable, os.path.join('tools', 'master_audio.py'),
         os.path.join('audio', 'mix.wav'), final_mp4,
         '--video', picture, '--limit'])

    run([sys.executable, 'make_sheets.py', final_mp4, outdir])

    # контрольные кадры 1:1 для проверки планки координатором (не контактный лист, не уменьшено)
    frames_dir = os.path.join(outdir, 'frames')
    os.makedirs(os.path.join(HERE, frames_dir), exist_ok=True)
    for t in (3, 9, 17, 24, 31, 40, 50, 58, 66):
        run(['ffmpeg', '-y', '-ss', str(t), '-i', final_mp4, '-frames:v', '1',
             os.path.join(frames_dir, 'f_%02ds.jpg' % t)])

    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                         '-of', 'csv=p=0', os.path.join(HERE, final_mp4)],
                        capture_output=True, text=True, check=True)
    print('ГОТОВО:', final_mp4, 'длительность', r.stdout.strip(), 'с')


if __name__ == '__main__':
    main()
