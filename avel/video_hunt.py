#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ: скачивание хроники в облаке по списку avel/video_list.tsv (перенесено из irl/video_hunt.py) (id<TAB>url<TAB>источник<TAB>что<TAB>блок).
Выход: video_out/<id>.mp4 (1080p30, без звука, до MAXLEN с), video_out/_sheets/<id>.jpg — лист кадров каждые N секунд с таймкодом (отбор глазами).
Режим --cut <id> <start> <dur> — вырезать кусок в video_out/cut/<id>_<start>.mp4 со звуком."""
import os, sys, subprocess, csv, math
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get("VIDEO_OUT", os.path.join(HERE, "video_out"))
MAXLEN = int(os.environ.get("MAXLEN", "1800")); STEP = float(os.environ.get("SHEET_STEP", "4")); MAXFR = int(os.environ.get("MAXFR", "120"))
os.makedirs(os.path.join(OUT, "_sheets"), exist_ok=True); os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)
def run(cmd, **kw): return subprocess.run(cmd, capture_output=True, text=True, **kw)
def dur_of(p):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]); 
    try: return float(r.stdout.strip())
    except Exception: return 0.0
def fetch(vid, url):
    raw = os.path.join(OUT, "raw", vid)
    if any(f.startswith(vid + ".") for f in os.listdir(os.path.join(OUT, "raw"))): return True
    cmd = ["yt-dlp", "-q", "--no-warnings", "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4", "-o", raw + ".%(ext)s", "--socket-timeout", "60", "--retries", "3"]
    if os.path.exists(os.path.join(HERE, "cookies.txt")): cmd += ["--cookies", os.path.join(HERE, "cookies.txt")]
    r = run(cmd + [url]); ok = any(f.startswith(vid + ".") for f in os.listdir(os.path.join(OUT, "raw")))
    if not ok:
        r2 = run(["curl", "-fsSL", "--retry", "2", "--max-time", "1500", "-o", raw + ".bin", url])
        ok = os.path.exists(raw + ".bin") and os.path.getsize(raw + ".bin") > 100000
        if not ok and os.path.exists(raw + ".bin"): os.remove(raw + ".bin")
    print(("ok " if ok else "FAIL ") + vid, (r.stderr or "")[-300:].replace("\n", " "), flush=True); return ok
def rawpath(vid):
    for f in os.listdir(os.path.join(OUT, "raw")):
        if f.startswith(vid + "."): return os.path.join(OUT, "raw", f)
def sheet(vid):
    src = rawpath(vid); d = dur_of(src); n = min(int(d // STEP) + 1, MAXFR); cols = 6; rows = math.ceil(n / cols)
    vf = "fps=1/%g,scale=320:180,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='%%{pts\\:hms}':x=6:y=4:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.5,tile=%dx%d" % (STEP, cols, rows)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-t", str(min(d, n * STEP)), "-vf", vf, "-frames:v", "1", "-q:v", "4", os.path.join(OUT, "_sheets", vid + ".jpg")])
    print("лист", vid, "%.0f с, %d кадров" % (d, n), flush=True)
def cut(vid, start, dur, sound=True):
    src = rawpath(vid); os.makedirs(os.path.join(OUT, "cut"), exist_ok=True); dst = os.path.join(OUT, "cut", "%s_%s.mp4" % (vid, str(start).replace(".", "p")))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", src, "-t", str(dur), "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", "aac", "-b:a", "160k"] if sound else ["-an"]
    run(cmd + [dst]); print("cut", dst, os.path.getsize(dst) if os.path.exists(dst) else -1, flush=True)
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cut":
        for row in csv.reader(open(sys.argv[2], encoding="utf-8"), delimiter="\t"):
            if len(row) >= 3 and not row[0].startswith("#"): cut(row[0], float(row[1]), float(row[2]))
        sys.exit()
    only = set(sys.argv[2:]) if len(sys.argv) > 2 else None
    for row in csv.reader(open(sys.argv[1], encoding="utf-8"), delimiter="\t"):
        if len(row) < 2 or row[0].startswith("#") or (only and row[0] not in only): continue
        if fetch(row[0], row[1]): sheet(row[0])
