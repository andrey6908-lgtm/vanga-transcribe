#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов»: нарезка подлинных голосов (Немцов, Горбачёв) по f008/voice/src/golosa.tsv
(колонки: replika, file, start_s, end_s, dur_s, text_po_zapisi, kto_data, sovpalo, primechanie; TSV, Excel-
совместимый, UTF-8). Таблицу готовит параллельный поток «А1 ГОЛОСА» (с H:\\…\\sborka\\golosa.tsv) — перед
запуском этого шага её нужно скопировать/закоммитить в f008/voice/src/golosa.tsv. file — видео из video/
или video/dobor/ внутри f008/ (имя без расширения, его workflow распаковывает из релиза f008-video),
как в ROLIKI.tsv), звук вырезается прямо из него ffmpeg'ом. Запас PAD=0,15 с с каждой стороны, fade 0,05 с,
громкость выравнивается под диктора (EBU R128 LUFS). Выход voice/golos/golos_<replika>.mp3 и
voice/golos/golos_report.json. Текст не меняется — звук идёт как в записи (задание А1/«ПРАВИЛА» п.6)."""
import csv, glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")
CLIPS = os.path.join(HERE, "voice", "clips")
GOLOS = os.path.join(HERE, "voice", "golos")
VIDEO_DIRS = [os.path.join(HERE, "video"), os.path.join(HERE, "video", "dobor")]
PAD = 0.15
FADE = 0.05


def find_video(name):
    """golosa.tsv «file» на практике приходит то с расширением (N8_sgavVwQLRKc.mkv), то без — пробуем как есть
    первым делом, затем перебор расширений, затем glob по основе без расширения (Sonnet-Д1, 26.12)"""
    base, ext0 = os.path.splitext(name)
    candidates = [name] if ext0 else []
    for d in VIDEO_DIRS:
        for c in candidates:
            p = os.path.join(d, c)
            if os.path.exists(p): return p
        for ext in (".mp4", ".mkv", ".webm", ".mov"):
            p = os.path.join(d, base + ext)
            if os.path.exists(p): return p
        m = glob.glob(os.path.join(d, base + ".*"))
        if m: return m[0]
    raise FileNotFoundError("нет видео для подлинного голоса: %s (искал в %s)" % (name, VIDEO_DIRS))


def measure_lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    err = r.stderr; brace = err.rfind("{")
    if brace < 0: raise RuntimeError("не удалось измерить громкость: %s" % path)
    data = json.loads(err[brace:err.rfind("}") + 1])
    return float(data["input_i"])


def diktor_target_lufs():
    vals = []
    if not os.path.isdir(CLIPS): return None
    for f in sorted(os.listdir(CLIPS)):
        if f.endswith(".mp3"):
            try: vals.append(measure_lufs(os.path.join(CLIPS, f)))
            except Exception as e: print("пропуск при замере диктора:", f, e)
    return sum(vals) / len(vals) if vals else None


def read_golosa_tsv(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        rd = csv.DictReader(f, delimiter="\t")
        for r in rd:
            rows.append(r)
    return rows


def main():
    os.makedirs(GOLOS, exist_ok=True)
    tsv_path = os.path.join(SRC, "golosa.tsv")
    if not os.path.exists(tsv_path):
        sys.exit("нет f008/voice/src/golosa.tsv — его готовит поток «А1 ГОЛОСА» (на H: sborka/golosa.tsv), скопировать и закоммитить сюда; дорожку собирать рано")
    rows = read_golosa_tsv(tsv_path)
    target = diktor_target_lufs()
    if target is None:
        sys.exit("нет клипов диктора для замера целевой громкости — сначала voice_gen.py")
    print("цель (средняя LUFS диктора): %.2f" % target)

    report = []
    for row in rows:
        n = int(row["replika"]); start = float(row["start_s"]); end = float(row["end_s"])
        video = find_video(row["file"])
        a0 = max(0.0, start - PAD); dur = (end + PAD) - a0
        raw_cut = os.path.join(GOLOS, "_raw_%03d.mp3" % n)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % a0, "-t", "%.3f" % dur, "-i", video,
                         "-af", "afade=t=in:st=0:d=%.3f,afade=t=out:st=%.3f:d=%.3f" % (FADE, max(0.01, dur - FADE), FADE),
                         "-ar", "48000", "-ac", "1", raw_cut], check=True)
        before = measure_lufs(raw_cut); gain = target - before
        out_mp3 = os.path.join(GOLOS, "golos_%03d.mp3" % n)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_cut, "-af", "volume=%.2fdB" % gain,
                         "-ar", "48000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "192k", out_mp3], check=True)
        after = measure_lufs(out_mp3); os.remove(raw_cut)
        diff = after - target; flag = "" if abs(diff) <= 1.5 else "  <-- ВНЕ ДОПУСКА ±1.5 LU"
        print("golos %d (%s): до %.2f LUFS, сдвиг %.2f дБ, после %.2f, цель %.2f, разница %.2f%s" % (n, row.get("kto_data", ""), before, gain, after, target, diff, flag))
        report.append({"n": n, "file": row["file"], "start": start, "end": end, "kto_data": row.get("kto_data", ""),
                        "before_lufs": round(before, 2), "gain_db": round(gain, 2), "after_lufs": round(after, 2),
                        "target_lufs": round(target, 2), "diff_lu": round(diff, 2), "ok": abs(diff) <= 1.5})
    json.dump(report, open(os.path.join(GOLOS, "golos_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = [r for r in report if not r["ok"]]
    if bad: print("ВНИМАНИЕ: вне допуска ±1.5 LU:", [r["n"] for r in bad])


if __name__ == "__main__":
    main()
