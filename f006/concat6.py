#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — Д4: склейка готовых блоков K1..K12 в целое, контрольный лист целого (каждые
5с, 6х4), проверка громкости (ebur128, цель -14 LUFS). Склейка — просто concat демуксер (каждый
блок уже несёт свой смешанный звук, как в f009); отдельного музыкального прохода на целое НЕТ —
у F006 музыка ещё не назначена по блокам (решение режиссёра, см. доклад), это другой фильм, не
подключаем задним числом. ТОЛЬКО в облаке (ffmpeg concat/decode видео, тяжёлая операция)."""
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
import shot9 as S  # noqa: E402 — только за S.C.ffmpeg()/render9.sheet_from_frames style


def ffmpeg():
    return S.C.ffmpeg()


def concat_blocks(parts, out_path):
    lst = os.path.join(OUT, "celoe_parts.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '%s'\n" % os.path.abspath(p))
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", out_path], check=True)
    os.remove(lst)


def ffprobe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0.0)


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
    r = subprocess.run([ffmpeg(), "-i", path, "-af", "ebur128=framelog=verbose", "-f", "null", "-"],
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


TARGET_LUFS = -14.0


def apply_gain(path, gain_db):
    """видео копией, звук заново: volume + alimiter (лимитер держит пик <= -1 dBTP), затем
    заменяет исходный файл результатом (os.replace)."""
    tmp = path + ".loud_tmp.mp4"
    af = "volume=%.2fdB,alimiter=limit=0.891:attack=5:release=50:level=false" % gain_db
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", path,
                    "-c:v", "copy", "-af", af,
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", tmp], check=True)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default="1,2,3,4,5,6,7,8,9,10,11,12")
    ap.add_argument("--out", default=os.path.join(OUT, "Limonov_CELIKOM.mp4"))
    ap.add_argument("--step", type=float, default=5.0)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    blocks = [b.strip() for b in a.blocks.split(",") if b.strip()]
    parts = [os.path.join(OUT, "K%s.mp4" % b) for b in blocks]
    missing = [p for p in parts if not os.path.exists(p)]
    if missing:
        raise SystemExit("СКЛЕЙКА: не хватает кусков: %s" % missing)
    print("СКЛЕЙКА: %d кусков -> %s" % (len(parts), a.out))
    concat_blocks(parts, a.out)
    dur = ffprobe_duration(a.out)
    print("ЦЕЛОЕ: %.1f с" % dur)

    loud_before = check_loudness(a.out)
    print("ГРОМКОСТЬ ДО: integrated=%s LUFS, LRA=%s, true_peak=%s dBFS" %
          (loud_before["integrated_lufs"], loud_before["lra"], loud_before["true_peak_dbfs"]))
    gain_db = TARGET_LUFS - float(loud_before["integrated_lufs"])
    gain_db = max(-20.0, min(20.0, gain_db))
    print("ГРОМКОСТЬ: цель %.1f LUFS, gain=%.2f дБ" % (TARGET_LUFS, gain_db))
    apply_gain(a.out, gain_db)
    size = os.path.getsize(a.out)
    loud_after = check_loudness(a.out)
    print("ГРОМКОСТЬ ПОСЛЕ: integrated=%s LUFS, LRA=%s, true_peak=%s dBFS" %
          (loud_after["integrated_lufs"], loud_after["lra"], loud_after["true_peak_dbfs"]))
    out_of_norm = abs(float(loud_after["integrated_lufs"]) - TARGET_LUFS) > 1.0

    sheets = make_sheet(a.out, os.path.join(OUT, "celoe"), step=a.step)
    print("ЛИСТ ЦЕЛОГО: %d листов -> %s" % (len(sheets), ", ".join(sheets)))

    report = {"duration_s": dur, "size_bytes": size, "sheets": sheets,
              "loudness_before": loud_before, "gain_db": round(gain_db, 2), "loudness": loud_after}
    json.dump(report, open(os.path.join(OUT, "celoe_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if out_of_norm:
        print("ГРОМКОСТЬ: вне нормы")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
