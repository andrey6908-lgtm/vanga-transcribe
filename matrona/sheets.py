#!/usr/bin/env python3
import os
import sys
import subprocess
import json
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import tempfile
import shutil

def get_duration_ffprobe(video_path):
    """Get video duration in seconds using ffprobe."""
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

def get_video_list(input_str, done_file, gh_repo):
    """Get list of MP4 files to process."""
    if input_str and input_str.strip():
        return input_str.strip().split()
    
    # Get all MP4 files from release
    cmd = ['gh', 'release', 'view', 'matrona', '--json', 'assets',
           '--jq', '.assets[].name | select(endswith(".mp4"))']
    result = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, 'GH_REPO': gh_repo})
    all_videos = result.stdout.strip().split('\n') if result.stdout.strip() else []
    
    # Read done file
    done = set()
    if os.path.exists(done_file):
        with open(done_file) as f:
            done = {line.strip() for line in f if line.strip()}
    
    return [v for v in all_videos if v not in done]

def extract_frames(video_path, step_sec, temp_dir):
    """Extract frames at regular intervals using fps filter."""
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

def seconds_to_mmss(seconds):
    """Convert seconds to MM:SS format."""
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m:02d}:{s:02d}"

def create_contact_sheets(frames, duration, step_sec, basename, output_dir):
    """Create contact sheets with 6x5 grid (30 frames per sheet)."""
    os.makedirs(output_dir, exist_ok=True)
    
    frames_per_sheet = 30  # 6x5
    cols = 6
    frame_w, frame_h = 480, 360
    label_h = 30
    title_h = 40
    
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
        except:
            font_title = ImageFont.load_default()
            font_label = ImageFont.load_default()
        
        # Draw title
        title = f"{basename} [Sheet {sheet_num}]"
        draw.text((10, 10), title, fill='black', font=font_title)
        
        # Draw frames
        y_offset = title_h
        for idx, frame_idx in enumerate(start_idx + i for i in range(len(sheet_frames))):
            if frame_idx >= len(frames):
                break
            
            row = idx // cols
            col = idx % cols
            x = col * frame_w
            y = y_offset + row * (frame_h + label_h)
            
            try:
                frame_img = Image.open(sheet_frames[idx])
                frame_img = frame_img.resize((frame_w, frame_h), Image.Resampling.LANCZOS)
                sheet.paste(frame_img, (x, y))
            except Exception as e:
                print(f"  Error loading frame {idx}: {e}")
            
            # Draw timestamp
            timestamp = seconds_to_mmss(start_idx + idx) * step_sec)
            label_y = y + frame_h + 5
            
            # Black background for label
            draw.rectangle([x, label_y - 2, x + frame_w, label_y + label_h - 5],
                          fill='black')
            # White text
            draw.text((x + 5, label_y), timestamp, fill='white', font=font_label)
        
        # Save sheet with quality check
        sheet_path = os.path.join(output_dir, f"{basename}__p{sheet_num:02d}.jpg")
        for quality in [80, 75, 70]:
            sheet.save(sheet_path, 'JPEG', quality=quality, optimize=True)
            if os.path.getsize(sheet_path) <= 600_000:
                break
        
        sheets.append(os.path.basename(sheet_path))
        print(f"    Sheet {sheet_num}: {os.path.getsize(sheet_path) / 1024:.1f} KB")
    
    return sheets

def process_video(video_name, gh_repo, output_dir, done_file):
    """Process a single video."""
    print(f"\n{video_name}:")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        in_dir = os.path.join(temp_dir, 'in')
        os.makedirs(in_dir)
        
        # Download video
        cmd = ['gh', 'release', 'download', 'matrona', '-p', video_name, '-D', in_dir]
        result = subprocess.run(cmd, capture_output=True, text=True,
                               env={**os.environ, 'GH_REPO': gh_repo})
        if result.returncode != 0:
            print(f"  Download failed: {result.stderr}")
            return False
        
        video_path = os.path.join(in_dir, video_name)
        if not os.path.exists(video_path):
            print(f"  File not found after download")
            return False
        
        # Get duration
        duration = get_duration_ffprobe(video_path)
        print(f"  Duration: {duration:.1f}s ({duration/60:.1f} min)")
        
        # Calculate frame step
        if duration > 30 * 60:  # > 30 min
            step_sec = max(20, duration / 300)  # max 10 sheets
        else:
            step_sec = 10.0
        print(f"  Frame step: {step_sec:.1f}s")
        
        # Extract frames
        frames = extract_frames(video_path, step_sec, temp_dir)
        print(f"  Frames extracted: {len(frames)}")
        
        if not frames:
            print(f"  No frames extracted")
            return False
        
        # Create sheets
        basename = os.path.splitext(video_name)[0]
        sheets = create_contact_sheets(frames, duration, step_sec, basename, output_dir)
        print(f"  Sheets created: {len(sheets)}")
        
        # Update done file
        with open(done_file, 'a') as f:
            f.write(f"{video_name}\n")
        
        return True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='', help='Space-separated filenames')
    parser.add_argument('--done-file', required=True, help='Path to sheets_done.txt')
    parser.add_argument('--output', required=True, help='Output directory')
    args = parser.parse_args()
    
    gh_repo = os.environ.get('GH_REPO', 'andrey6908-lgtm/vanga-transcribe')
    
    videos = get_video_list(args.input, args.done_file, gh_repo)
    print(f"Videos to process: {len(videos)}")
    
    for video in videos:
        try:
            process_video(video, gh_repo, args.output, args.done_file)
        except Exception as e:
            print(f"  Exception: {e}")

if __name__ == '__main__':
    main()
