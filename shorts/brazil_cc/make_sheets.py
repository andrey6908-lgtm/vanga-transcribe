#!/usr/bin/env python3
"""Контактные листы готового MP4: sheet.jpg (1 кадр/сек, 6 в ряд) и sheet_big_NN.jpg (3x4, крупнее)."""
import math
import subprocess
import sys


def ffprobe_duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                         '-of', 'csv=p=0', path], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def main():
    mp4, outdir = sys.argv[1], sys.argv[2]
    dur = ffprobe_duration(mp4)
    secs = max(1, math.floor(dur))

    cols = 6
    rows = math.ceil(secs / cols)
    subprocess.run(['ffmpeg', '-y', '-i', mp4, '-vf',
                     'fps=1,scale=176:-1,tile=%dx%d' % (cols, rows),
                     '-frames:v', '1', outdir + '/sheet.jpg'], check=True)
    print('sheet.jpg:', cols, 'x', rows, '=', secs, 'c')

    per_sheet = 12
    n_sheets = math.ceil(secs / per_sheet)
    for i in range(n_sheets):
        start = i * per_sheet
        length = min(per_sheet, secs - start)
        r3 = 3
        c3 = math.ceil(length / r3) if length < per_sheet else 4
        rows3 = math.ceil(length / 3)
        subprocess.run(['ffmpeg', '-y', '-ss', str(start), '-i', mp4, '-t', str(length),
                         '-vf', 'fps=1,scale=342:-1,tile=3x%d' % rows3,
                         '-frames:v', '1', '%s/sheet_big_%02d.jpg' % (outdir, i + 1)], check=True)
    print('sheet_big_*:', n_sheets, 'шт., по', per_sheet, 'c')


if __name__ == '__main__':
    main()
