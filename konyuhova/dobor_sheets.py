#!/usr/bin/env python3
"""Contact sheets for КОНЮХОВА dobor review.
Downloads ALL video assets from a release, cuts a frame every STEP seconds
at 1280x720, tiles 12 frames per sheet (4 cols x 3 rows), labels each tile
with mm:ss, uploads sheets back to the release.

For very long source files (so we don't produce hundreds of sheets) the
step is auto-enlarged to keep the sheet count reasonable; short dobor clips
keep the requested 5s step.
"""
import os
import subprocess
import tempfile
import math
from PIL import Image, ImageDraw, ImageFont

TILE_W, TILE_H = 1280, 720
COLS, ROWS = 4, 3
PER_SHEET = COLS * ROWS
LABEL_H = 40
MAX_SHEETS_PER_VIDEO = 30  # keep review load sane for very long documentaries


def sh(cmd, **kw):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def ffprobe_duration(path):
    r = sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1:novalue=1', path])
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def pick_step(duration, requested=5.0):
    if duration <= 0:
        return requested
    n_at_requested = duration / requested
    max_frames = MAX_SHEETS_PER_VIDEO * PER_SHEET
    if n_at_requested <= max_frames:
        return requested
    step = math.ceil((duration / max_frames) / requested) * requested
    return step


def extract_frames(video_path, step, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    fps = 1.0 / step
    sh(['ffmpeg', '-y', '-i', video_path, '-vf', f'fps={fps},scale={TILE_W}:{TILE_H}',
        '-q:v', '3', os.path.join(out_dir, 'f_%05d.jpg')])
    files = sorted(f for f in os.listdir(out_dir) if f.endswith('.jpg'))
    return [os.path.join(out_dir, f) for f in files]


def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def make_sheets(frames, step, basename, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
    except Exception:
        font = ImageFont.load_default()
    sheet_w = COLS * TILE_W
    sheet_h = ROWS * (TILE_H + LABEL_H)
    out = []
    n_sheets = math.ceil(len(frames) / PER_SHEET)
    for si in range(n_sheets):
        chunk = frames[si * PER_SHEET:(si + 1) * PER_SHEET]
        sheet = Image.new('RGB', (sheet_w, sheet_h), (15, 15, 15))
        draw = ImageDraw.Draw(sheet)
        for i, fpath in enumerate(chunk):
            idx = si * PER_SHEET + i
            t = idx * step
            r, c = divmod(i, COLS)
            x, y = c * TILE_W, r * (TILE_H + LABEL_H)
            img = Image.open(fpath).convert('RGB').resize((TILE_W, TILE_H))
            sheet.paste(img, (x, y))
            draw.rectangle([x, y + TILE_H, x + TILE_W, y + TILE_H + LABEL_H], fill=(0, 0, 0))
            draw.text((x + 10, y + TILE_H + 5), mmss(t), fill=(255, 255, 0), font=font)
        name = f"{basename}__sheet{si + 1:02d}.jpg"
        path = os.path.join(out_dir, name)
        for q in (70, 60, 50, 40):
            sheet.save(path, 'JPEG', quality=q, optimize=True)
            if os.path.getsize(path) <= 3_000_000:
                break
        out.append(name)
        print(f"  {name}: {os.path.getsize(path)/1024:.0f} KB")
    return out


def main():
    release = os.environ.get('RELEASE', 'konyuhova-src')
    gh_repo = os.environ.get('GH_REPO', 'andrey6908-lgtm/vanga-transcribe')
    out_dir = 'sheets'
    os.makedirs(out_dir, exist_ok=True)

    r = sh(['gh', 'release', 'view', release, '--json', 'assets', '-R', gh_repo])
    import json
    assets = json.loads(r.stdout)['assets']
    videos = [a['name'] for a in assets if a['name'].lower().endswith(('.mp4', '.mkv', '.webm'))]
    only = os.environ.get('ONLY_FILES', '').strip()
    if only:
        wanted = [x.strip() for x in only.split(',') if x.strip()]
        videos = [v for v in videos if v in wanted]
    print(f"Found {len(videos)} video assets in {release}: {videos}")

    # тарболы добора (dobor2_part*.tar): скачать, распаковать, листы по каждому видео внутри (28.12)
    tars = [a['name'] for a in assets if a['name'].lower().endswith('.tar') and (not only or a['name'] in [x.strip() for x in only.split(',')])]
    with tempfile.TemporaryDirectory() as tmp:
        queue = [(v, None) for v in videos]
        for t in tars:
            sh(['gh', 'release', 'download', release, '-p', t, '-D', tmp, '--clobber'], env={**os.environ, 'GH_REPO': gh_repo})
            tdir = os.path.join(tmp, 'tar_' + t.replace('.', '_')); os.makedirs(tdir, exist_ok=True)
            sh(['tar', 'xf', os.path.join(tmp, t), '-C', tdir]); os.remove(os.path.join(tmp, t))
            for root, _, files in os.walk(tdir):
                for f in sorted(files):
                    if f.lower().endswith(('.mp4', '.mkv', '.webm')): queue.append((f, os.path.join(root, f)))
            print(f"tar {t}: {sum(1 for q in queue if q[1] and q[1].startswith(tdir))} video(s)")
        for v, pre in queue:
            print(f"\n=== {v} ===")
            vpath = pre or os.path.join(tmp, v)
            if not pre:
                dl = sh(['gh', 'release', 'download', release, '-p', v, '-D', tmp, '--clobber'],
                        env={**os.environ, 'GH_REPO': gh_repo})
            if not os.path.exists(vpath):
                print(f"  download failed")
                continue
            duration = ffprobe_duration(vpath)
            step = pick_step(duration, 5.0)
            print(f"  duration={duration:.1f}s step={step:.1f}s")
            frames_dir = os.path.join(tmp, 'frames_' + v.replace('/', '_'))
            frames = extract_frames(vpath, step, frames_dir)
            print(f"  frames: {len(frames)}")
            if not frames:
                continue
            basename = os.path.splitext(v)[0]
            make_sheets(frames, step, basename, out_dir)
            os.remove(vpath)

    print("\nDone.")


if __name__ == '__main__':
    main()
