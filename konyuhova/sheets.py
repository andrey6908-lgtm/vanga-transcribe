#!/usr/bin/env python3
import os
import subprocess
import argparse
import tempfile
from PIL import Image, ImageDraw, ImageFont

STEP_SEC = 5.0  # по умолчанию кадр каждые 5 секунд (задание 26.12); для длинных роликов шаг растёт, см. auto_step()

def auto_step(duration, requested_step):
    if requested_step:
        return requested_step
    # не больше ~25 листов (750 кадров) на ролик, иначе шаг крупнее
    for step in (5.0, 10.0, 15.0, 20.0, 30.0, 60.0, 120.0):
        if duration / step <= 750:
            return step
    return 180.0

def get_duration_ffprobe(video_path):
    cmd = [
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1:novalue=1',
        video_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(result.stdout.strip())
    except (ValueError, AttributeError):
        return 0.0

def extract_frames(video_path, step_sec, temp_dir):
    frames_dir = os.path.join(temp_dir, 'frames')
    os.makedirs(frames_dir, exist_ok=True)
    fps = 1.0 / step_sec
    cmd = [
        'ffmpeg', '-i', video_path,
        '-vf', f'fps={fps},scale=480:-2',
        '-q:v', '4',
        os.path.join(frames_dir, 'f_%05d.jpg')
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ffmpeg error: {result.stderr}")
        return []
    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith('.jpg')])
    return [os.path.join(frames_dir, f) for f in frames]

def seconds_to_hhmmss(seconds):
    h = int(seconds) // 3600
    m = (int(seconds) % 3600) // 60
    s = int(seconds) % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def create_contact_sheets(frames, step_sec, basename, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    frames_per_sheet = 30
    cols = 6
    frame_w, frame_h = 320, 180
    label_h = 24
    title_h = 32
    sheet_w = cols * frame_w
    sheet_h = title_h + (frames_per_sheet // cols) * (frame_h + label_h)

    sheets = []
    sheet_num = 0
    for start_idx in range(0, len(frames), frames_per_sheet):
        sheet_num += 1
        sheet_frames = frames[start_idx:start_idx + frames_per_sheet]
        sheet = Image.new('RGB', (sheet_w, sheet_h), color='white')
        draw = ImageDraw.Draw(sheet)
        try:
            font_title = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
            font_label = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
        except Exception:
            font_title = ImageFont.load_default()
            font_label = ImageFont.load_default()

        title = f"{basename} [Sheet {sheet_num}]"
        draw.text((10, 10), title, fill='black', font=font_title)

        y_offset = title_h
        for idx, frame_path in enumerate(sheet_frames):
            row = idx // cols
            col = idx % cols
            x = col * frame_w
            y = y_offset + row * (frame_h + label_h)
            try:
                frame_img = Image.open(frame_path)
                frame_img = frame_img.resize((frame_w, frame_h), Image.Resampling.LANCZOS)
                sheet.paste(frame_img, (x, y))
            except Exception as e:
                print(f"  Error loading frame {idx}: {e}")

            frame_time_sec = (start_idx + idx) * step_sec
            timestamp = seconds_to_hhmmss(frame_time_sec)
            label_y = y + frame_h + 5
            draw.rectangle([x, label_y - 2, x + frame_w, label_y + label_h - 5], fill='black')
            draw.text((x + 5, label_y), timestamp, fill='white', font=font_label)

        sheet_path = os.path.join(output_dir, f"{basename}__p{sheet_num:03d}.jpg")
        for quality in [80, 75, 70]:
            sheet.save(sheet_path, 'JPEG', quality=quality, optimize=True)
            if os.path.getsize(sheet_path) <= 600_000:
                break
        sheets.append(os.path.basename(sheet_path))
        print(f"    Sheet {sheet_num}: {os.path.getsize(sheet_path) / 1024:.1f} KB")
    return sheets

def process_video(video_name, release_tag, gh_repo, output_dir, requested_step):
    print(f"\n{video_name}:")
    with tempfile.TemporaryDirectory() as temp_dir:
        in_dir = os.path.join(temp_dir, 'in')
        os.makedirs(in_dir)

        cmd = ['gh', 'release', 'download', release_tag, '-p', video_name, '-D', in_dir]
        result = subprocess.run(cmd, capture_output=True, text=True,
                                 env={**os.environ, 'GH_REPO': gh_repo})
        if result.returncode != 0:
            print(f"  Download failed: {result.stderr}")
            return False

        video_path = os.path.join(in_dir, video_name)
        if not os.path.exists(video_path):
            print("  File not found after download")
            return False

        duration = get_duration_ffprobe(video_path)
        step = auto_step(duration, requested_step)
        print(f"  Duration: {duration:.1f}s ({duration/60:.1f} min)")
        print(f"  Frame step: {step:.1f}s")

        frames = extract_frames(video_path, step, temp_dir)
        print(f"  Frames extracted: {len(frames)}")
        if not frames:
            print("  No frames extracted")
            return False

        basename = os.path.splitext(video_name)[0]
        sheets = create_contact_sheets(frames, step, basename, output_dir)
        print(f"  Sheets created: {len(sheets)}")
        return True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--video', required=True, help='Filename of asset in the release')
    parser.add_argument('--release', default='konyuhova-src', help='Release tag holding the video asset')
    parser.add_argument('--output', required=True, help='Output directory')
    parser.add_argument('--step', type=float, default=0.0, help='Frame step seconds (0 = auto by duration)')
    args = parser.parse_args()

    gh_repo = os.environ.get('GH_REPO', 'andrey6908-lgtm/vanga-transcribe')
    process_video(args.video, args.release, gh_repo, args.output, args.step or None)

if __name__ == '__main__':
    main()
