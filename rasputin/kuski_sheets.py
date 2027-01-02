#!/usr/bin/env python3
"""
Генерирует посекундные контактные листы для видеокусков (1 кадр каждые 1.5 сек).
Группирует файлы по префиксу до __, обрабатывает каждый видеофайл отдельно.
"""

import os
import re
import subprocess
import tempfile
from pathlib import Path
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont

def get_output_root():
    """Возвращает корневую папку для вывода из переменной окружения или параметра."""
    root = os.environ.get("SBOR_ROOT")
    if not root:
        root = os.path.join(os.path.dirname(__file__), "kuski_out")
    return Path(root)

def seconds_to_timecode(seconds):
    """Конвертирует секунды в формат мм:сс."""
    minutes = int(seconds) // 60
    secs = int(seconds) % 60
    return f"{minutes:02d}:{secs:02d}"

def get_video_duration(video_path):
    """Получает длительность видео в секундах."""
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return float(result.stdout.strip())
    except:
        return 0

def extract_frames_from_video(video_path, output_dir, duration):
    """
    Извлекает кадры из видео: 1 кадр каждые 1.5 сек.
    Возвращает список кортежей (path, seconds).
    """
    frames = []

    with tempfile.TemporaryDirectory() as tmpdir:
        # Извлекаем кадры в файлы
        cmd = [
            "ffmpeg", "-i", str(video_path),
            "-vf", "fps=1/1.5",
            "-f", "image2",
            os.path.join(tmpdir, "frame_%04d.jpg")
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

            # Собираем список извлечённых кадров
            frame_files = sorted(Path(tmpdir).glob("frame_*.jpg"))
            for i, frame_file in enumerate(frame_files):
                timestamp = i * 1.5
                if timestamp <= duration + 0.5:  # Небольшой допуск
                    out_frame = output_dir / f"frame_{i+1:04d}.jpg"
                    import shutil
                    shutil.copy(str(frame_file), str(out_frame))
                    frames.append((out_frame, timestamp))
        except Exception as e:
            print(f"Error extracting frames: {e}")

    return frames

def add_timecode_to_frame(frame_path, timestamp, output_path):
    """Добавляет таймкод мм:сс в угол кадра."""
    try:
        img = Image.open(frame_path)
        draw = ImageDraw.Draw(img)

        timecode = seconds_to_timecode(timestamp)

        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        except:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), timecode, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        margin = 10
        x = img.width - text_width - margin
        y = img.height - text_height - margin

        draw.rectangle(
            [(x - 5, y - 5), (x + text_width + 5, y + text_height + 5)],
            fill=(0, 0, 0)
        )
        draw.text((x, y), timecode, fill=(255, 255, 255), font=font)

        img.save(output_path, quality=95)
    except Exception as e:
        print(f"Error adding timecode: {e}")

def create_contact_sheet(frames_data, video_id, folder_name, output_dir):
    """Создаёт контактные листы из кадров (4×6 = 24 кадра на лист)."""
    if not frames_data:
        return

    frames_per_sheet = 24
    cell_width, cell_height = 320, 180
    sheet_width = 4 * cell_width
    sheet_height = 6 * cell_height

    sheet_num = 1
    for i in range(0, len(frames_data), frames_per_sheet):
        frames_chunk = frames_data[i:i + frames_per_sheet]

        sheet = Image.new('RGB', (sheet_width, sheet_height), color=(255, 255, 255))

        for j, frame_path in enumerate(frames_chunk):
            col = j % 4
            row = j // 4

            try:
                img = Image.open(frame_path)
                img.thumbnail((cell_width, cell_height), Image.Resampling.LANCZOS)

                x_offset = (cell_width - img.width) // 2
                y_offset = (cell_height - img.height) // 2

                x = col * cell_width + x_offset
                y = row * cell_height + y_offset
                sheet.paste(img, (x, y))
            except Exception as e:
                print(f"Error processing frame: {e}")

        sheet_output_dir = output_dir / folder_name
        sheet_output_dir.mkdir(parents=True, exist_ok=True)

        sheet_path = sheet_output_dir / f"{video_id}_sheet_{sheet_num:02d}.jpg"
        sheet.save(sheet_path, quality=95)
        print(f"Created {sheet_path}")

        sheet_num += 1

def process_videos(src_dir, output_root):
    """Обрабатывает все видео в src_dir."""
    src_path = Path(src_dir)

    groups = defaultdict(list)

    for video_file in src_path.glob("*"):
        if video_file.is_file() and video_file.suffix.lower() in ['.mp4', '.mkv', '.webm']:
            # имена папок часто сами содержат "_" (petrograd_1917_hleb,
            # yusupovskiy_dvorec и т.д.) — резать нужно по ПЕРВОМУ "__",
            # а не по regex "[^_]+", который для таких имён не совпадает вообще
            if '__' in video_file.stem:
                folder_name, video_id = video_file.stem.split('__', 1)
                groups[folder_name].append((video_file, video_id))

    temp_frames_dir = output_root / ".tmp_frames"
    temp_frames_dir.mkdir(parents=True, exist_ok=True)

    for folder_name, videos in sorted(groups.items()):
        for video_path, video_id in videos:
            print(f"\nProcessing {video_id} from {folder_name}...")

            work_dir = temp_frames_dir / f"{folder_name}_{video_id}"
            work_dir.mkdir(parents=True, exist_ok=True)

            try:
                duration = get_video_duration(video_path)
                print(f"Duration: {duration:.1f}s")

                frames = extract_frames_from_video(video_path, work_dir, duration)
                print(f"Extracted {len(frames)} frames")

                frames_with_tc = []
                for frame_path, timestamp in frames:
                    output_frame = work_dir / f"tc_{frame_path.name}"
                    add_timecode_to_frame(frame_path, timestamp, output_frame)
                    frames_with_tc.append(output_frame)

                create_contact_sheet(frames_with_tc, video_id, folder_name, output_root)

                import shutil
                shutil.rmtree(work_dir)

            except Exception as e:
                print(f"Error processing {video_id}: {e}")

def main():
    """Главная функция."""
    output_root = get_output_root()
    output_root.mkdir(parents=True, exist_ok=True)

    src_dir = Path(os.environ.get("KUSKI_SRC_DIR", str(Path.cwd())))

    process_videos(src_dir, output_root)
    print(f"\nDone! Sheets saved to {output_root}")

if __name__ == "__main__":
    main()
