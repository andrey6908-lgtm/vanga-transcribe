#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пересведение звука готового куска F001 без перерендера картинки: remux.py <N> <F001_KN.mp4 из релиза> <папка out>.
Видео копируется, звук собирается заново тем же кодом куска (voice_KN.mp3 + музыка + sfx)."""
import importlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    n, src, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    silent = os.path.join(out, "silent_K%d.mp4" % n)
    final = os.path.join(out, "F001_K%d.mp4" % n)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-an", "-c:v", "copy", silent], check=True)
    if n <= 3:
        mod = importlib.import_module("render_k%d" % n)
        mod.mix(silent, final)
    else:
        import kn, kn_scenes
        kn.load_full()
        kn.load_piece(n)
        kn_scenes.build(n)
        kn.mix_audio(silent, final, kn.MUSIC, kn.SFX)
    os.remove(silent)
    print("done", final, subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final],
                                        capture_output=True, text=True).stdout.strip())


if __name__ == "__main__":
    main()
