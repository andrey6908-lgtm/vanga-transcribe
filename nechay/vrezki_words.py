#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ: пословный тайминг ИСХОДНИКОВ врезок (не готовой дорожки, а сырых записей),
чтобы поставить точные окна в vrezki.json. Whisper (large-v3 если поместится, иначе medium),
language=uk, word_timestamps=True, initial_prompt подсказкой по нужным словам.
Вырезает три окна:
  V001 (nechai-audio-v1) 01:36:30-01:38:45
  V011 (nechai-audio-v1) 00:03:00-00:05:00
  film2 moliar_1992_JmhCntzcJCA.mp4 (nechay) 01:16:00-01:18:00
Слова в выходе -- с АБСОЛЮТНЫМИ секундами исходного файла (не окна).
Выход: nechay/results/vrezki_words.json [{src, file, word, start, end, p}]."""
import json, os, subprocess, sys
import whisper

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "voice", "raw")
OUT = os.path.join(HERE, "results")

PROMPT = ("панування, тимчасове явище, збудується, збудована, два табори, третя сторона, "
          "третинка, третя світова, знаю, нічого так не вчить людину як біда, держави нема, "
          "апогея біди, справжня")

WINDOWS = [
    {"src": "V001", "file": "V001_Mudrist_karpatskogo_molfara_FULL_2007.audio.mp3",
     "ws": "01:36:30", "we": "01:38:45"},
    {"src": "V011", "file": "V011_Mudrist_karpatskogo_molfara_film1_seriya5.audio.mp3",
     "ws": "00:03:00", "we": "00:05:00"},
    {"src": "film2", "file": "moliar_1992_JmhCntzcJCA.mp4",
     "ws": "01:16:00", "we": "01:18:00"},
]


def hms_to_s(hms):
    parts = hms.split(":")
    h, m, s = (0,) + tuple(parts) if len(parts) == 2 else parts
    return int(h) * 3600 + int(m) * 60 + float(s)


def cut(path, ws, we, out):
    ss = hms_to_s(ws); to = hms_to_s(we) - ss
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % ss, "-i", path,
                     "-t", "%.3f" % to, "-vn", "-ar", "16000", "-ac", "1", out], check=True)
    return ss


def main():
    os.makedirs(OUT, exist_ok=True)
    model_name = sys.argv[1] if len(sys.argv) > 1 else "medium"
    m = whisper.load_model(model_name, device="cpu")
    all_words = []
    for w in WINDOWS:
        path = os.path.join(RAW, w["file"])
        clip = os.path.join(OUT, "win_%s.wav" % w["src"])
        off = cut(path, w["ws"], w["we"], clip)
        r = m.transcribe(clip, language="uk", word_timestamps=True,
                          condition_on_previous_text=False, initial_prompt=PROMPT)
        text = " ".join(seg["text"].strip() for seg in r["segments"])
        print("=== %s (%s) окно %s-%s ===" % (w["src"], w["file"], w["ws"], w["we"]))
        print(text)
        for seg in r["segments"]:
            for wd in seg.get("words", []):
                all_words.append({"src": w["src"], "file": w["file"],
                                   "word": wd["word"].strip(),
                                   "start": round(off + wd["start"], 2),
                                   "end": round(off + wd["end"], 2),
                                   "p": round(wd.get("probability", 0), 2)})
    json.dump(all_words, open(os.path.join(OUT, "vrezki_words.json"), "w", encoding="utf-8"),
               ensure_ascii=False, indent=1)
    print("слов всего:", len(all_words))


if __name__ == "__main__":
    main()
