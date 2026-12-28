#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА — ПЕРЕСБОРКА ЗВУКА готового фильма БЕЗ пересчёта картинки (его слово 28.12:
громкость диктора вдвое, убрать «реверберацию» на голосе Конюховой).

Звук каждого блока собирается той же mix_audio из render.py, блоки склеиваются в одну
дорожку, дорожка муксится с готовым видео: -c:v copy. Клипы хроники не нужны — врезки
подлинного голоса уже внутри voice.mp3, здесь они только задают окна громкости и приглушения
музыки. Запуск:
  python3 rezvuk.py --video out/KONYUHOVA_CELIKOM.mp4 --out out/KONYUHOVA_CELIKOM_v2.mp4
"""
import os, sys, argparse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render as R
import shot as S
import core as C

OUT = os.path.join(HERE, "out")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="готовое целое (видео берётся как есть, -c:v copy)")
    ap.add_argument("--raskadrovka", default=os.path.join(HERE, "raskadrovka.json"))
    ap.add_argument("--voice", default=os.path.join(HERE, "voice", "voice.wav"))
    ap.add_argument("--out", default=os.path.join(OUT, "KONYUHOVA_CELIKOM_v2.mp4"))
    ap.add_argument("--only-audio", action="store_true", help="только собрать дорожку и померить громкость, без видео")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    frames_all = S.load(a.raskadrovka)
    R.SILENCE_WINDOWS = R.silence_windows_from(frames_all)
    R.NO_MUSIC_WINDOWS = R.no_music_windows_from(frames_all)
    timing = S.timing_entries()
    blocks = sorted({int(f["block"]) for f in frames_all if int(f.get("block", 0)) > 0})

    wavs = []
    for b in blocks:
        fr = S.block_frames(frames_all, b)
        t0, t1 = float(fr[0]["t0"]), float(fr[-1]["t1"])
        sfx = R.collect_sfx_events(fr, t0)
        vev = R.collect_voice_events(fr, t0, t1, timing)
        w = os.path.join(OUT, "zvuk_K%d.wav" % b)
        R.mix_audio(b, t0, t1, sfx, vev, a.voice, w)
        wavs.append(w)
        print("блок %d: %.2f–%.2f с, звуков склейки %d, окон её голоса %d" % (b, t0, t1, len(sfx), len(vev)), flush=True)

    lst = os.path.join(OUT, "zvuk_list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for w in wavs: f.write("file '%s'\n" % w)
    allwav = os.path.join(OUT, "zvuk_celikom.wav")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", allwav], check=True)

    if a.only_audio:
        subprocess.run([C.ffmpeg(), "-hide_banner", "-i", allwav, "-af", "ebur128=peak=true", "-f", "null", "-"], check=True)
        subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", allwav, "-b:a", "128k",
                        os.path.join(OUT, "zvuk_celikom.mp3")], check=True)
        print("ДОРОЖКА СОБРАНА (без видео): %s" % allwav)
        return

    def dur_of(p):
        r = subprocess.run([C.ffmpeg().replace("ffmpeg", "ffprobe"), "-v", "error", "-show_entries",
                            "format=duration", "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
        return float(r.stdout.strip())

    subprocess.run([C.ffmpeg(), "-hide_banner", "-i", allwav, "-af", "ebur128=peak=true", "-f", "null", "-"], check=False)
    dv, da = dur_of(a.video), dur_of(allwav)
    print("видео %.2f с, новая дорожка %.2f с" % (dv, da), flush=True)
    if abs(dv - da) > 1.0:
        raise SystemExit("ЗВУК: дорожка (%.2f с) не сходится с видео (%.2f с) — не муксую" % (da, dv))

    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", a.video, "-i", allwav,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", a.out], check=True)
    print("ЗВУК ПЕРЕСОБРАН: %s (%.2f с)" % (a.out, dur_of(a.out)))


if __name__ == "__main__":
    main()
