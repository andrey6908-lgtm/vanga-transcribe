#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (А1): пословный тайминг окон 20 врезок подлинного голоса.
Одна невызываемая модель на весь процесс, по одному источнику за job (матрица NTV/LTV/VNG) --
чтобы скачать исходный mp4 из релиза konyukhova только один раз на job.
Внутри каждого источника окна смежных/близких врезок объединены в более крупные непрерывные
блоки (чтобы видеть контекст -- соседние фразы, посторонние вставки -- и не резать по живому),
whisper large-v3, language=ru, word_timestamps=True. Слова в выходе -- с АБСОЛЮТНЫМИ секундами
исходного файла. Выход: konyuhova/results/words_<src>.json [{block, file, word, start, end, p}]."""
import json, os, subprocess, sys
import whisper

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(HERE, "results")

PROMPT = ("Федора Даниловна Конюхова, белорусская Ванга, бабушка Рентген, вирус, живая вода, "
          "дедушка, деревня, Москва, Беларусь, Белоруссия, Сергий Радонежский, американцы, "
          "Зеленский, режим, Украина, Киев, Порошенко, собака, глазное дно, пятнадцать человек, "
          "конец света, товарняк, Алматы")

# src -> (файл в релизе konyukhova, список блоков {ws,we,note})
SOURCES = {
    "NTV": {
        "file": "NTV_Zhivaya_Vanga_20231008.mp4",
        "blocks": [
            {"note": "в42", "ws": 1715, "we": 1735},
            {"note": "в3+в52", "ws": 2580, "we": 2610},
            {"note": "в39", "ws": 2707, "we": 2731},
            {"note": "в55", "ws": 2640, "we": 2669},
            {"note": "в59+в89", "ws": 2677, "we": 2699},
            {"note": "в97+в65(+вставка-искл.)", "ws": 2745, "we": 2797},
            {"note": "в77+в78+в1+в70+в73+в119", "ws": 2815, "we": 2884},
        ],
    },
    "LTV": {
        "file": "YT_LhTTpdRV1YA.mp4",
        "blocks": [
            {"note": "в16", "ws": 494, "we": 519},
            {"note": "в20", "ws": 556, "we": 582},
            {"note": "в100", "ws": 1371, "we": 1418},
        ],
    },
    "VNG": {
        "file": "YT_VNgKJYxvVzU.mp4",
        "blocks": [
            # начало строго с 12:16=736 (без левого запаса -- кусок с 12:08 не брать)
            {"note": "в6+в105", "ws": 736, "we": 756},
        ],
    },
}


def cut(path, ws, we, out):
    dur = we - ws
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % ws, "-i", path,
                     "-t", "%.3f" % dur, "-vn", "-ar", "16000", "-ac", "1", out], check=True)


def main():
    src = sys.argv[1]
    cfg = SOURCES[src]
    os.makedirs(OUT, exist_ok=True)
    m = whisper.load_model("large-v3", device="cpu")
    all_words = []
    path = os.path.join(RAW, cfg["file"])
    for i, b in enumerate(cfg["blocks"]):
        clip = os.path.join(OUT, "blk_%s_%d.wav" % (src, i))
        cut(path, b["ws"], b["we"], clip)
        r = m.transcribe(clip, language="ru", word_timestamps=True,
                          condition_on_previous_text=False, initial_prompt=PROMPT)
        text = " ".join(seg["text"].strip() for seg in r["segments"])
        print("=== %s %s (%s) окно %.1f-%.1f ===" % (src, cfg["file"], b["note"], b["ws"], b["we"]))
        print(text)
        for seg in r["segments"]:
            for wd in seg.get("words", []):
                all_words.append({"src": src, "block": b["note"], "file": cfg["file"],
                                   "word": wd["word"].strip(),
                                   "start": round(b["ws"] + wd["start"], 2),
                                   "end": round(b["ws"] + wd["end"], 2),
                                   "p": round(wd.get("probability", 0), 2)})
    out_json = os.path.join(OUT, "words_%s.json" % src)
    json.dump(all_words, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("слов всего (%s):" % src, len(all_words))


if __name__ == "__main__":
    main()
