#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА: врезки подлинных голосов. Режет matrona/audio/<file>.mp3 по секундам из voice/src/vrezki.json
(запас 0,15 с с каждой стороны, fade 0,05 с), выравнивает громкость под уровень диктора (измеренный gain по
интегральной громкости EBU R128: средняя LUFS реплик ПЛАНЕТЫ минус LUFS врезки = сдвиг в дБ), пишет
voice/golos/golos_NN.mp3 (NN = номер врезки) и voice/golos/golos_report.json — измеримый отчёт по каждой врезке:
LUFS врезки до/после, LUFS диктора (цель), разница после выравнивания (допуск ±1,5 LU)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")
AUDIO = os.path.join(HERE, "audio")
CLIPS = os.path.join(HERE, "voice", "clips")
GOLOS = os.path.join(HERE, "voice", "golos")
PAD = 0.15
FADE = 0.05


def measure_lufs(path):
    """Интегральная громкость (LUFS) файла через ffmpeg loudnorm (однопроходный замер)."""
    r = subprocess.run(
        ["ffmpeg", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    err = r.stderr
    brace = err.rfind("{")
    if brace < 0:
        raise RuntimeError("не удалось измерить громкость: %s" % path)
    data = json.loads(err[brace:err.rfind("}") + 1])
    return float(data["input_i"])


def diktor_target_lufs():
    vals = []
    if not os.path.isdir(CLIPS):
        return None
    for f in sorted(os.listdir(CLIPS)):
        if f.endswith(".mp3"):
            try:
                vals.append(measure_lufs(os.path.join(CLIPS, f)))
            except Exception as e:
                print("пропуск при замере диктора:", f, e)
    if not vals:
        return None
    return sum(vals) / len(vals)


def main():
    os.makedirs(GOLOS, exist_ok=True)
    vrezki = json.load(open(os.path.join(SRC, "vrezki.json"), encoding="utf-8"))
    target = diktor_target_lufs()
    if target is None:
        sys.exit("нет клипов диктора для замера целевой громкости — сначала voice_gen.py")
    print("цель (средняя LUFS диктора): %.2f" % target)

    report = []
    for v in vrezki:
        n = v["n"]
        src_audio = os.path.join(AUDIO, v["file"] + ".mp3")
        if not os.path.exists(src_audio):
            sys.exit("нет аудио врезки: %s" % src_audio)
        start = max(0.0, v["start"] - PAD)
        dur = (v["end"] + PAD) - start
        raw_cut = os.path.join(GOLOS, "_raw_%02d.mp3" % n)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % start, "-t", "%.3f" % dur, "-i", src_audio,
             "-af", "afade=t=in:st=0:d=%.3f,afade=t=out:st=%.3f:d=%.3f" % (FADE, dur - FADE, FADE),
             "-ar", "48000", "-ac", "1", raw_cut],
            check=True,
        )
        before = measure_lufs(raw_cut)
        gain = target - before
        out_mp3 = os.path.join(GOLOS, "golos_%02d.mp3" % n)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", raw_cut, "-af", "volume=%.2fdB" % gain,
             "-ar", "48000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "192k", out_mp3],
            check=True,
        )
        after = measure_lufs(out_mp3)
        os.remove(raw_cut)
        diff = after - target
        flag = "" if abs(diff) <= 1.5 else "  <-- ВНЕ ДОПУСКА ±1.5 LU"
        print("golos %d: до %.2f LUFS, сдвиг %.2f дБ, после %.2f LUFS, цель %.2f, разница %.2f%s" % (n, before, gain, after, target, diff, flag))
        report.append({"n": n, "file": v["file"], "start": v["start"], "end": v["end"],
                        "before_lufs": round(before, 2), "gain_db": round(gain, 2),
                        "after_lufs": round(after, 2), "target_lufs": round(target, 2),
                        "diff_lu": round(diff, 2), "ok": abs(diff) <= 1.5})

    json.dump(report, open(os.path.join(GOLOS, "golos_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = [r for r in report if not r["ok"]]
    if bad:
        print("ВНИМАНИЕ: вне допуска ±1.5 LU:", [r["n"] for r in bad])


if __name__ == "__main__":
    main()
