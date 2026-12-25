#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА: скачивание видео и нарезка листов кадров.
Формат входного TSV: id<TAB>url
Выход:
  - video_out/raw/<id>.mp4 (видео)
  - video_out/_sheets/<id>.jpg (лист кадров каждые N секунд)
  - video_out/_frames/<id>_key_*.jpg (ключевые кадры: 0%, 25%, 50%, 75%, 100%)
  - video_out/карта_<id>.txt (текстовая карта с размерами кадров и базовой информацией)
"""

import os, sys, subprocess, csv, math, json
from datetime import timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "video_out")
MAXLEN = int(os.environ.get("MAXLEN", "3600"))  # 1 час макс
STEP = float(os.environ.get("SHEET_STEP", "5"))  # лист каждые 5 сек
MAXFR = int(os.environ.get("MAXFR", "100"))

os.makedirs(os.path.join(OUT, "_sheets"), exist_ok=True)
os.makedirs(os.path.join(OUT, "_frames"), exist_ok=True)
os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def dur_of(p):
    """Получить длительность видео."""
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p])
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0

def seconds_to_hms(secs):
    """Конвертировать секунды в HH:MM:SS."""
    return str(timedelta(seconds=int(secs)))

def fetch(vid, url):
    """Скачать видео через yt-dlp."""
    raw = os.path.join(OUT, "raw", vid)
    # Проверить, существует ли уже скачанное видео
    if any(f.startswith(vid + ".") for f in os.listdir(os.path.join(OUT, "raw"))):
        print(f"✓ {vid} уже скачано", flush=True)
        return True

    cmd = [
        "yt-dlp", "-q", "--no-warnings",
        "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
        "--merge-output-format", "mp4",
        "-o", raw + ".%(ext)s",
        "--socket-timeout", "60",
        "--retries", "3"
    ]

    # Если есть cookies, использовать их
    if os.path.exists(os.path.join(HERE, "cookies.txt")):
        cmd += ["--cookies", os.path.join(HERE, "cookies.txt")]

    r = run(cmd + [url])
    ok = any(f.startswith(vid + ".") for f in os.listdir(os.path.join(OUT, "raw")))

    if ok:
        print(f"✓ {vid} скачано", flush=True)
    else:
        print(f"✗ FAIL {vid}: {(r.stderr or '')[-300:]}", flush=True)

    return ok

def rawpath(vid):
    """Получить путь к скачанному видео."""
    for f in os.listdir(os.path.join(OUT, "raw")):
        if f.startswith(vid + "."):
            return os.path.join(OUT, "raw", f)
    return None

def sheet(vid):
    """Нарезать лист кадров каждые N секунд."""
    src = rawpath(vid)
    if not src:
        print(f"✗ Нет видео для {vid}", flush=True)
        return

    d = dur_of(src)
    if d == 0:
        print(f"✗ Не удалось получить длительность {vid}", flush=True)
        return

    n = min(int(d // STEP) + 1, MAXFR)
    cols = 6
    rows = math.ceil(n / cols)

    # Нарезать лист с таймкодами
    vf = (
        f"fps=1/{STEP},"
        "scale=320:180,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        "text='%%{pts\\:hms}':x=6:y=4:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.5,"
        f"tile={cols}x{rows}"
    )

    out_sheet = os.path.join(OUT, "_sheets", vid + ".jpg")
    run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", src,
        "-t", str(min(d, n * STEP)),
        "-vf", vf,
        "-frames:v", "1",
        "-q:v", "4",
        out_sheet
    ])

    print(f"  → лист {vid}: {d:.0f}с, {n} кадров", flush=True)
    return d

def key_frames(vid):
    """Нарезать ключевые кадры: 0%, 25%, 50%, 75%, 100%."""
    src = rawpath(vid)
    if not src:
        return

    d = dur_of(src)
    if d == 0:
        return

    percents = [0, 0.25, 0.5, 0.75, 1.0]
    out_frames = []

    for pct in percents:
        time_sec = d * pct
        frame_name = f"{vid}_key_{int(pct*100):03d}.jpg"
        out_path = os.path.join(OUT, "_frames", frame_name)

        run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-ss", str(time_sec),
            "-i", src,
            "-frames:v", "1",
            "-q:v", "5",
            out_path
        ])

        if os.path.exists(out_path):
            size_mb = os.path.getsize(out_path) / 1024 / 1024
            print(f"  → {frame_name} ({seconds_to_hms(time_sec)}) {size_mb:.1f}MB", flush=True)
            out_frames.append((int(pct*100), time_sec, frame_name))

def write_map(vid):
    """Создать текстовую карту с информацией о видео."""
    src = rawpath(vid)
    if not src:
        return

    d = dur_of(src)
    if d == 0:
        return

    size_mb = os.path.getsize(src) / 1024 / 1024

    map_text = f"""ВИДЕО: {vid}
Длительность: {seconds_to_hms(d)} ({d:.1f} сек)
Размер: {size_mb:.1f} MB

Ключевые кадры:
  - 0% ({seconds_to_hms(0)})
  - 25% ({seconds_to_hms(d*0.25)})
  - 50% ({seconds_to_hms(d*0.5)})
  - 75% ({seconds_to_hms(d*0.75)})
  - 100% ({seconds_to_hms(d)})

Лист кадров (каждые {STEP} сек): _sheets/{vid}.jpg

СОДЕРЖАНИЕ ПО ТАЙМКОДАМ:
(смотрите листы и заполняйте таймкоды интересных моментов)

"""

    map_path = os.path.join(OUT, f"карта_{vid}.txt")
    with open(map_path, 'w', encoding='utf-8') as f:
        f.write(map_text)

    print(f"  → карта {vid}", flush=True)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python3 matrona_video_process.py <tsv_file> [только_id1 только_id2 ...]")
        sys.exit(1)

    tsv_file = sys.argv[1]
    only = set(sys.argv[2:]) if len(sys.argv) > 2 else None

    with open(tsv_file, encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) < 2 or row[0].startswith("#"):
                continue

            vid, url = row[0], row[1]

            if only and vid not in only:
                continue

            print(f"\n▶ Обработка {vid}", flush=True)

            if fetch(vid, url):
                sheet(vid)
                key_frames(vid)
                write_map(vid)
            else:
                print(f"✗ Не удалось скачать {vid}", flush=True)
