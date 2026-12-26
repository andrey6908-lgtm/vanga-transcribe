#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008: двухмодельная расшифровка врезок (openai-whisper medium и large-v3).
Скачивает клипы из релиза f008-video, режет по временным меткам (ffmpeg),
прогоняет через две модели с пословным таймингом. Результат: JSON для каждой
модели + сводная таблица с меткой расхождений."""

import json
import os
import subprocess
import sys
from pathlib import Path

# Загрузим clips.json
CLIPS_FILE = Path(__file__).parent / "clips.json"
with open(CLIPS_FILE, encoding="utf-8") as f:
    CONFIG = json.load(f)
CLIPS = CONFIG["clips"]

# Директории
REPO_ROOT = Path(__file__).parent.parent.parent
SRC_DIR = Path("f008/src")
WAV_DIR = Path("f008/wav")
RESULTS_DIR = Path("f008/results")

for d in [SRC_DIR, WAV_DIR, RESULTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

def download_sources():
    """Скачивает нужные ассеты из релиза f008-video в src/"""
    print(">>> Скачивание ассетов из f008-video...")
    sources = set(clip["source"] for clip in CLIPS)
    for src in sources:
        dst = SRC_DIR / src
        if dst.exists():
            print(f"  {src} уже есть")
        else:
            print(f"  скачиваю {src}...")
            subprocess.run(
                ["gh", "release", "download", "f008-video", "-p", src, "-D", str(SRC_DIR), "--clobber"],
                env={**os.environ, "GH_TOKEN": os.environ.get("GH_TOKEN", "")},
                check=True
            )

def cut_clip(source: str, start: float, end: float, out_wav: Path):
    """Режет фрагмент ffmpeg (-ss/-to), извлекает аудио моно 16кГц"""
    src_path = SRC_DIR / source
    if not src_path.exists():
        raise FileNotFoundError(f"{src_path}")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-to", str(end),
         "-i", str(src_path), "-ac", "1", "-ar", "16000", str(out_wav)],
        check=True
    )

def transcribe_clip(wav: Path, model, model_name: str, tag: str) -> dict:
    """Расшифровывает WAV уже загруженной моделью с пословным таймингом"""
    result = model.transcribe(
        str(wav),
        language="ru",
        word_timestamps=True,
        condition_on_previous_text=False
    )
    
    words = []
    for segment in result["segments"]:
        for w in segment.get("words", []):
            words.append({
                "word": w["word"].strip(),
                "start": round(w["start"], 3),
                "end": round(w["end"], 3),
                "confidence": round(w.get("probability", 0), 2)
            })
    
    return {
        "model": model_name,
        "tag": tag,
        "words": words,
        "text": " ".join(s["text"].strip() for s in result["segments"]),
        "word_count": len(words),
        "segment_count": len(result["segments"])
    }

def compare_transcripts(tag: str, r_medium: dict, r_large: dict, clip: dict) -> dict:
    """Сравнивает две расшифровки и создаёт сводку с меткой расхождений.
    words[*].start/end — СЕКУНДЫ ВНУТРИ ВЫРЕЗАННОГО КЛИПА (0 = clip_start_abs).
    Абсолютное время в исходнике = clip_start_abs + start."""
    words_m = r_medium["words"]
    words_l = r_large["words"]
    text_m = r_medium["text"]
    text_l = r_large["text"]

    # Простое сравнение текста
    diverged = text_m.lower() != text_l.lower()

    return {
        "tag": tag,
        "source": clip["source"],
        "clip_start_abs": clip["start"],
        "clip_end_abs": clip["end"],
        "medium": {
            "text": text_m,
            "word_count": len(words_m),
            "words": words_m
        },
        "large_v3": {
            "text": text_l,
            "word_count": len(words_l),
            "words": words_l
        },
        "diverged": diverged,
        "divergence_note": "МОДЕЛИ РАЗОШЛИСЬ" if diverged else "совпадают"
    }

def main():
    # Шаг 1: скачивание источников
    download_sources()

    # Шаг 2: загружаю обе модели один раз
    try:
        import whisper
    except ImportError:
        print("ERROR: openai-whisper не установлен", file=sys.stderr)
        sys.exit(1)
    print("\n>>> Загрузка моделей (medium, large-v3)...")
    model_medium = whisper.load_model("medium", device="cpu")
    model_large = whisper.load_model("large-v3", device="cpu")

    # Шаг 3: режу клипы и расшифровываю
    print("\n>>> Расшифровка клипов (medium и large-v3)...")
    all_results = []

    for i, clip in enumerate(CLIPS, 1):
        tag = clip["tag"]
        source = clip["source"]
        start = clip["start"]
        end = clip["end"]

        wav_file = WAV_DIR / f"{tag}.wav"
        print(f"  [{i}/{len(CLIPS)}] {tag} ({source} {start}-{end}s)")

        try:
            cut_clip(source, start, end, wav_file)
            r_m = transcribe_clip(wav_file, model_medium, "medium", tag)
            r_l = transcribe_clip(wav_file, model_large, "large-v3", tag)
            comp = compare_transcripts(tag, r_m, r_l, clip)
            all_results.append(comp)
        except Exception as e:
            print(f"    ОШИБКА: {e}", file=sys.stderr)
            all_results.append({
                "tag": tag,
                "error": str(e)
            })
    
    # Шаг 3: сохраняю результаты
    print("\n>>> Сохранение результатов...")
    
    # Сводная таблица со сравнением
    summary_file = RESULTS_DIR / "summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"  → {summary_file}")
    
    # Текстовый отчёт с расхождениями
    report = []
    diverged_count = 0
    for res in all_results:
        if "error" in res:
            report.append(f"{res['tag']}: ОШИБКА: {res['error']}")
        else:
            status = res["divergence_note"]
            if res["diverged"]:
                diverged_count += 1
                report.append(f"\n{res['tag']}: {status}")
                report.append(f"  medium:   {res['medium']['text'][:100]}...")
                report.append(f"  large-v3: {res['large_v3']['text'][:100]}...")
            else:
                report.append(f"{res['tag']}: {status}")
    
    report_file = RESULTS_DIR / "report.txt"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(report))
        f.write(f"\n\nИТОГО расхождений: {diverged_count}/{len(all_results)}\n")
    print(f"  → {report_file}")
    
    print(f"\nРасхождений между моделями: {diverged_count}/{len(all_results)}")

if __name__ == "__main__":
    main()
