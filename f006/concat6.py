#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — Д4 (пятая правка, 31.12, ГЛАВНАЯ): звук целого строится ОДИН РАЗ на всю длину,
по образцу f009/concat9.py (build_full_audio) — блоки K1..K12 отдают ТОЛЬКО видео (обратная
расшифровка целого показала: в K2..K12 voice.wav брался с нуля в каждом блоке, правильным был
только K1; перерендер блоков не нужен — звук строится заново здесь).

Схема: 1) склейка только видео (concat demuxer, -an, -c:v copy) -> video_only.mp4; 2) кадры
раскадровки грузятся тем же способом, что render6.py (через gates6 — монки-патч zvuk6 на
zvuk9.NAMES/path), sfx = render9.collect_sfx_events по ВСЕЙ раскадровке, смещение 0; 3) микс —
concat9.build_full_audio(voice.wav с нуля + sfx + музыка по music_plan.json с дакингом под
подлинными врезками) -> loudnorm в -14 LUFS/-1 dBTP (у F006 цель громче, чем у F009: -14, не -16);
4) мукс видео+звук, лист целого каждые 5с, отчёт с гейтом громкости. ТОЛЬКО в облаке (ffmpeg
concat/decode видео, whisper, тяжёлые операции)."""
import os
import sys
import glob
import json
import math
import subprocess
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
F009 = os.path.join(HERE, "..", "f009")
sys.path.insert(0, os.path.abspath(F009))
sys.path.insert(0, HERE)
import shot9 as S          # noqa: E402
import render9              # noqa: E402 — collect_sfx_events
import concat9               # noqa: E402 — build_full_audio/_write_wav/levels_table
import gates6                 # noqa: E402 — тянет gates9 + ov6/ikon6/zvuk6 (монки-патч звуков F006 в zvuk9)
import zvuk6                   # noqa: E402 — ensure() генерирует zvuk_gen6/*.wav заранее

RASK_PATH = os.path.join(HERE, "raskadrovka.json")
VOICE_WAV = os.path.join(HERE, "voice", "voice.wav")
MUSIC_PLAN_PATH = os.path.join(HERE, "voice", "music_plan.json")
TIMING_PATH = os.path.join(HERE, "voice", "timing.json")
TARGET_LUFS = -14.0
GAIN_LIMIT_DB = 6.0


def _load_golos_windows_f006(timing_path):
    """в f006/voice/timing.json подлинные врезки помечены полем "type":"golos" (не "kind", как у
    f009) — обёртка поверх concat9.load_golos_windows с тем же интерфейсом."""
    d = json.load(open(timing_path, encoding="utf-8"))
    entries = d["entries"] if isinstance(d, dict) else d
    return [(float(e["start"]), float(e["end"])) for e in entries
            if e.get("kind") == "golos" or e.get("type") == "golos"]


concat9.load_golos_windows = _load_golos_windows_f006  # build_full_audio зовёт по имени модуля в момент вызова


def ffmpeg():
    return S.C.ffmpeg()


def ffprobe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0.0)


def concat_video_only(parts, out_path):
    """только видео: каждый блок отдаёт видеопоток, звук собирается заново ниже."""
    lst = os.path.join(OUT, "celoe_parts.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '%s'\n" % os.path.abspath(p))
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lst, "-map", "0:v", "-an", "-c:v", "copy", out_path], check=True)
    os.remove(lst)


def make_sheet(path, out_prefix, step=5.0, cols=6, rows=4, tile_w=320, tile_h=180):
    """один проход ffmpeg -vf fps=1/step -> кадры на диск, затем сборка в листы PIL (без повторного
    декодирования видео на каждый тайл — один проход извлечения, дальше только тайлинг картинок)."""
    from PIL import Image, ImageDraw
    tmp_dir = os.path.join(OUT, "_sheet_frames")
    os.makedirs(tmp_dir, exist_ok=True)
    for f in glob.glob(os.path.join(tmp_dir, "*.jpg")):
        os.remove(f)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", path,
                    "-vf", "fps=1/%s,scale=%d:%d" % (step, tile_w, tile_h),
                    os.path.join(tmp_dir, "f_%05d.jpg")], check=True)
    frames = sorted(glob.glob(os.path.join(tmp_dir, "*.jpg")))
    per_sheet = cols * rows
    paths = []
    for s0 in range(0, len(frames), per_sheet):
        chunk = frames[s0:s0 + per_sheet]
        n_rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * tile_w, n_rows * tile_h), (10, 10, 12))
        d = ImageDraw.Draw(sheet)
        for i, fp in enumerate(chunk):
            im = Image.open(fp)
            x, y = (i % cols) * tile_w, (i // cols) * tile_h
            sheet.paste(im, (x, y))
            tsec = (s0 + i) * step
            d.text((x + 6, y + 4), "%d:%02d" % (int(tsec) // 60, int(tsec) % 60), fill=(255, 230, 40))
        out_p = "%s_%d.jpg" % (out_prefix, s0 // per_sheet + 1)
        sheet.save(out_p, quality=88)
        paths.append(out_p)
    for f in frames:
        os.remove(f)
    return paths


def check_loudness(path):
    r = subprocess.run([ffmpeg(), "-i", path, "-af", "ebur128=framelog=verbose:peak=true", "-f", "null", "-"],
                        capture_output=True, text=True)
    log = r.stderr
    integrated = true_peak = lra = None
    for line in log.splitlines():
        line = line.strip()
        if line.startswith("I:") and "LUFS" in line:
            integrated = line.split()[1]
        elif line.startswith("LRA:") and "LU" in line:
            lra = line.split()[1]
        elif line.startswith("Peak:") and "dBFS" in line:
            true_peak = line.split()[1]
    return {"integrated_lufs": integrated, "lra": lra, "true_peak_dbfs": true_peak}


def loudnorm14(in_wav, out_wav):
    """как concat9._loudnorm, но цель F006 громче: I=-14 (не -16), LRA=11, TP=-1."""
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", in_wav,
                     "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=summary",
                     "-ar", "48000", "-ac", "1", out_wav], check=True)


def apply_gain(in_mp4, out_mp4, gain_db):
    """добивка статическим усилением после loudnorm (loudnorm — одним проходом, без второго
    замера, иногда недобирает/перебирает цель): видео копией, звук заново (volume+alimiter,
    лимитер держит пик <= -1 dBTP), на уже смуксованном mp4."""
    af = "volume=%.2fdB,alimiter=limit=0.891:attack=5:release=50:level=false" % gain_db
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", in_mp4,
                     "-c:v", "copy", "-af", af,
                     "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out_mp4], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default="1,2,3,4,5,6,7,8,9,10,11,12")
    ap.add_argument("--out", default=os.path.join(OUT, "Limonov_CELIKOM.mp4"))
    ap.add_argument("--step", type=float, default=5.0)
    ap.add_argument("--raskadrovka", default=RASK_PATH)
    ap.add_argument("--voice", default=VOICE_WAV)
    ap.add_argument("--music-plan", default=MUSIC_PLAN_PATH)
    ap.add_argument("--timing", default=TIMING_PATH)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    blocks = [b.strip() for b in a.blocks.split(",") if b.strip()]
    parts = [os.path.join(OUT, "K%s.mp4" % b) for b in blocks]
    missing = [p for p in parts if not os.path.exists(p)]
    if missing:
        raise SystemExit("СКЛЕЙКА: не хватает кусков: %s" % missing)

    zvuk6.ensure()

    print("СКЛЕЙКА (видео): %d кусков -> video_only.mp4" % len(parts))
    video_only = os.path.join(OUT, "video_only.mp4")
    concat_video_only(parts, video_only)
    vdur = ffprobe_duration(video_only)
    print("ЦЕЛОЕ (видео): %.1f с" % vdur)

    frames_all = S.close_gaps(S.load(a.raskadrovka))
    sfx = render9.collect_sfx_events(frames_all, 0.0)
    print("ЗВУКИ ПЛАНОВ В ЦЕЛОЕ: %d" % len(sfx))

    mix, total_dur, golos, music_only = concat9.build_full_audio(
        music_plan_path=a.music_plan, timing_path=a.timing, voice_wav=a.voice,
        sfx_events=sfx, total_dur=vdur)
    if abs(total_dur - vdur) > 0.01:
        print("ПРЕДУПРЕЖДЕНИЕ: total_dur микса (%.2f) != vdur видео (%.2f)" % (total_dur, vdur))

    raw_wav = os.path.join(OUT, "_mix_raw.wav")
    concat9._write_wav(raw_wav, mix)
    mix_wav = os.path.join(OUT, "mix.wav")
    loudnorm14(raw_wav, mix_wav)
    os.remove(raw_wav)

    print("МУКС: видео + звук -> %s" % a.out)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", video_only, "-i", mix_wav,
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                     "-shortest", a.out], check=True)

    loud_after_loudnorm = check_loudness(a.out)
    print("ГРОМКОСТЬ (после loudnorm14): integrated=%s LUFS, LRA=%s, true_peak=%s dBFS" %
          (loud_after_loudnorm["integrated_lufs"], loud_after_loudnorm["lra"], loud_after_loudnorm["true_peak_dbfs"]))
    gain_db = TARGET_LUFS - float(loud_after_loudnorm["integrated_lufs"])
    gain_db = max(-GAIN_LIMIT_DB, min(GAIN_LIMIT_DB, gain_db))
    print("ДОБИВКА: gain=%.2f дБ" % gain_db)
    out_gain = a.out + ".gain_tmp.mp4"
    apply_gain(a.out, out_gain, gain_db)
    os.replace(out_gain, a.out)

    loud = check_loudness(a.out)
    print("ГРОМКОСТЬ (итог): integrated=%s LUFS, LRA=%s, true_peak=%s dBFS" %
          (loud["integrated_lufs"], loud["lra"], loud["true_peak_dbfs"]))
    out_of_norm = abs(float(loud["integrated_lufs"]) - TARGET_LUFS) > 1.0

    dur = ffprobe_duration(a.out)
    size = os.path.getsize(a.out)
    print("ЦЕЛОЕ: %.1f с, %d байт" % (dur, size))
    if abs(dur - vdur) > 0.1:
        print("ДЛИНА: вне нормы (%.2f с != видео %.2f с)" % (dur, vdur))
        raise SystemExit(1)

    sheets = make_sheet(a.out, os.path.join(OUT, "celoe"), step=a.step)
    print("ЛИСТ ЦЕЛОГО: %d листов -> %s" % (len(sheets), ", ".join(sheets)))

    plan = json.load(open(a.music_plan, encoding="utf-8"))
    music_plan_summary = [{"block": b.get("block"), "t0": b.get("t0"), "t1": b.get("t1"), "track": b.get("track")}
                           for b in plan.get("blocks", [])]
    try:
        silence_windows = concat9.collect_silence_windows(plan["blocks"])
        levels = concat9.levels_table(mix_wav, plan["blocks"], golos, silence_windows, music_only=music_only)
    except Exception as e:
        levels = "(таблица уровней не построена: %r)" % e

    report = {
        "duration_s": dur, "size_bytes": size, "sheets": sheets,
        "loudness_after_loudnorm": loud_after_loudnorm, "gain_db": round(gain_db, 2),
        "loudness": loud, "music_plan": music_plan_summary,
        "sfx_events": len(sfx), "golos_windows": len(golos),
        "levels": levels,
    }
    json.dump(report, open(os.path.join(OUT, "celoe_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if out_of_norm:
        print("ГРОМКОСТЬ: вне нормы")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
