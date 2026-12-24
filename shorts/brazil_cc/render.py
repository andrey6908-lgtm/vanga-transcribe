#!/usr/bin/env python3
"""Полная сборка одного варианта («iso» или «deco») движком cinecode: Chrome (capture.mjs,
кадр — чистая функция времени) -> видео без звука -> синтез sfx -> микс с озвучкой ->
мастер-трек -14 LUFS, мукс с видео -> контактные листы."""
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
    ap.add_argument('--variant', required=True, choices=['iso', 'deco'])
    ap.add_argument('--out', default='out')
    ap.add_argument('--workers', default='3')
    args = ap.parse_args()

    outdir = os.path.join(args.out, args.variant)
    os.makedirs(outdir, exist_ok=True)

    picture = os.path.join(outdir, 'picture.mp4')
    run(['node', os.path.join('tools', 'capture.mjs'),
         '--url', 'shot_%s.html' % args.variant,
         '--video', picture,
         '--workers', args.workers,
         '--crf', '18', '--maxrate', '10M'])

    run([sys.executable, 'sfx_synth.py', os.path.join('assets', 'sfx')])
    run([sys.executable, 'audio_build.py'])

    final_mp4 = os.path.join(outdir, 'brazil_%s.mp4' % args.variant)
    run([sys.executable, os.path.join('tools', 'master_audio.py'),
         os.path.join('audio', 'mix.wav'), final_mp4,
         '--video', picture, '--limit'])

    run([sys.executable, 'make_sheets.py', final_mp4, outdir])

    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                         '-of', 'csv=p=0', os.path.join(HERE, final_mp4)],
                        capture_output=True, text=True, check=True)
    print('ГОТОВО:', final_mp4, 'длительность', r.stdout.strip(), 'с')


if __name__ == '__main__':
    main()
