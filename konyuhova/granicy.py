#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА — пословные границы фраз в записи НТВ. Нужно, чтобы врезки подлинного голоса резались
по началу и концу фразы, а не наугад (его слово 28.12: первая фраза обрезана с первой секунды,
последняя обрывается). Запуск: python3 granicy.py <видео> 2820-2840 2870-2890"""
import sys, subprocess, whisper

def main():
    src = sys.argv[1]
    m = whisper.load_model("large-v3", device="cpu")
    for w in sys.argv[2:]:
        a, b = [float(x) for x in w.split("-")]
        wav = "okno_%d.wav" % int(a)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ss", "%.2f" % a,
                        "-t", "%.2f" % (b - a), "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
        print("=== ОКНО %.0f–%.0f с ===" % (a, b), flush=True)
        r = m.transcribe(wav, language="ru", word_timestamps=True, condition_on_previous_text=False)
        for seg in r["segments"]:
            print("  [%.2f–%.2f] %s" % (a + seg["start"], a + seg["end"], seg["text"].strip()), flush=True)
            for x in seg.get("words", []):
                print("      %.2f–%.2f  %s" % (a + x["start"], a + x["end"], x["word"].strip()), flush=True)

if __name__ == "__main__":
    main()
