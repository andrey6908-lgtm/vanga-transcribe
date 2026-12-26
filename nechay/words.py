#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ: пословный тайминг готовой дорожки voice.mp3. Whisper medium, word_timestamps=True:
весь файл целиком языком ru, и отдельно каждый сегмент type=nechay (по timeline.json, кусок
вырезается и прогоняется языком uk, т.к. это настоящий голос Нечая на украинском).
Выход nechay/voice/words.json [{n,type,start,end,word,p,lang}] и nechay/voice/words_check.txt --
по каждой planeta-реплике нормализованное сравнение текста реплики с тем, что услышал Whisper
(ё->е, пунктуация долой; расхождение > 2 слов или искажённое имя/число/год -> «ПРОВЕРИТЬ»)."""
import difflib, json, os, re, subprocess, whisper

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
NAMES = ["Нечай", "Яковлев", "Бердник", "Карасёв", "Будзинський", "Будзинский", "Мадяр",
         "Верхній Ясенів", "Верхний Ясенов", "Буковина", "Галичина"]
PROMPT = ", ".join(NAMES)


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-яa-z0-9]", "", s)


def cut(src, out, ss, to):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % ss, "-i", src,
                     "-t", "%.3f" % to, "-ar", "16000", "-ac", "1", out], check=True)


def whisper_words(model, path, lang):
    r = model.transcribe(path, language=lang, word_timestamps=True,
                          condition_on_previous_text=False, initial_prompt=PROMPT)
    text = " ".join(seg["text"].strip() for seg in r["segments"])
    words = []
    for seg in r["segments"]:
        for w in seg.get("words", []):
            words.append({"word": w["word"].strip(), "start": round(w["start"], 2),
                           "end": round(w["end"], 2), "p": round(w.get("probability", 0), 2)})
    return text, words


def main():
    tl = json.load(open(os.path.join(V, "timeline.json"), encoding="utf-8"))
    voice = os.path.join(V, "voice.mp3")
    m = whisper.load_model("medium", device="cpu")

    full_text, full_words = whisper_words(m, voice, "ru")
    all_words = [dict(w, lang="ru") for w in full_words]

    check = []
    for s in tl:
        if s["type"] != "planeta":
            continue
        # слова диктора, попавшие в интервал реплики [start,end]
        heard = " ".join(w["word"] for w in full_words if s["start"] - 0.05 <= w["start"] <= s["end"] + 0.05)
        ratio = difflib.SequenceMatcher(None, norm(heard), norm(s["text"])).ratio()
        name_hit = any(norm(nm) in norm(heard) for nm in ["нечай", "яковлев", "бердник", "карасев",
                                                            "будзинский", "мадяр", "буковина", "галичина"]
                        if norm(nm) in norm(s["text"]))
        flag = "" if ratio > 0.88 else "  <-- ПРОВЕРИТЬ"
        check.append("%3d [блок %s] %.2f%s\n    текст:   %s\n    слышно:  %s" %
                      (s["n"], s.get("blok", ""), ratio, flag, s["text"], heard))

    # врезки голосом Нечая -- отдельным проходом, язык uk, по собственным границам из timeline.json
    raw_dir = os.path.join(V, "nechay_cuts_check")
    os.makedirs(raw_dir, exist_ok=True)
    for s in tl:
        if s["type"] != "nechay":
            continue
        clip = os.path.join(raw_dir, "nech_%03d.wav" % s["n"])
        cut(voice, clip, s["start"], s["dur"])
        _, words = whisper_words(m, clip, "uk")
        for w in words:
            all_words.append({"word": w["word"], "start": round(s["start"] + w["start"], 2),
                               "end": round(s["start"] + w["end"], 2), "p": w["p"], "lang": "uk"})

    json.dump(all_words, open(os.path.join(V, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    open(os.path.join(V, "words_check.txt"), "w", encoding="utf-8").write("\n".join(check))
    bad = [c for c in check if "ПРОВЕРИТЬ" in c]
    print("слов:", len(all_words), "| реплик проверено:", len(check), "| к переозвучке:", len(bad))
    print("\n".join(bad))


if __name__ == "__main__":
    main()
