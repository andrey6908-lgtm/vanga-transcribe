#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (этап Б5): обратная расшифровка дорожки диктора и сверка слово в слово с text.json.
По образцу nechay/words.py. Работает и по черновой (voice_preview.mp3/timing_preview.json),
и по итоговой дорожке (voice.mp3/timing.json) -- путь передаётся аргументом.
Имена/топонимы -- initial_prompt для Whisper, чтобы не перевирал их с ходу.
WATCH -- список мест из его задания, которые проверяются СТРОЖЕ обычного порога (ударение
само Whisper не слышит, но проглоченный слог/подмену слова -- слышит; это и ловим)."""
import difflib, json, os, re, sys, subprocess, whisper

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
NAMES = ["Федора", "Конюхова", "Пильшичи", "Беларусь", "Алма-Ата", "Инюшин", "Береговой",
         "Терешкова", "Николаев", "Спиркин", "Фомин", "Кулагина", "Джуна", "Олендер",
         "Фролов", "Радонежский", "Зеленский", "Лукашенко", "НТВ", "КГБ"]
PROMPT = ", ".join(NAMES)
WATCH = ["федора", "конюхова", "пильшичи", "инюшин", "береговой", "спиркин", "олендер",
         "радонежский", "навряд ли", "её слова", "записи её голоса"]


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-яa-z0-9]", "", s)


def main():
    voice_name = sys.argv[1] if len(sys.argv) > 1 else "voice_preview"
    voice = os.path.join(V, voice_name + ".mp3")
    timing_path = os.path.join(V, ("timing_preview.json" if voice_name == "voice_preview" else "timing.json"))
    tl = json.load(open(timing_path, encoding="utf-8"))

    m = whisper.load_model("medium", device="cpu")
    r = m.transcribe(voice, language="ru", word_timestamps=True,
                      condition_on_previous_text=False, initial_prompt=PROMPT)
    words = []
    for seg in r["segments"]:
        for w in seg.get("words", []):
            words.append({"word": w["word"].strip(), "start": round(w["start"], 2),
                           "end": round(w["end"], 2), "p": round(w.get("probability", 0), 2)})
    json.dump(words, open(os.path.join(V, "words_" + voice_name + ".json"), "w", encoding="utf-8"),
               ensure_ascii=False, indent=0)

    check = []
    bad = []
    for s in tl:
        if "text" not in s or not s["text"]:
            continue
        heard = " ".join(w["word"] for w in words if s["start"] - 0.05 <= w["start"] <= s["end"] + 0.05)
        ratio = difflib.SequenceMatcher(None, norm(heard), norm(s["text"])).ratio()
        watch_hit = [w for w in WATCH if norm(w) in norm(s["text"])]
        thr = 0.93 if watch_hit else 0.88
        flag = "" if ratio >= thr else "  <-- ПРОВЕРИТЬ" + (" [WATCH: %s]" % ", ".join(watch_hit) if watch_hit else "")
        line = "%3d %.2f%s\n    текст:  %s\n    слышно: %s" % (s["n"], ratio, flag, s["text"], heard)
        check.append(line)
        if "ПРОВЕРИТЬ" in flag:
            bad.append((s["n"], ratio, watch_hit))

    open(os.path.join(V, "words_check_" + voice_name + ".txt"), "w", encoding="utf-8").write("\n".join(check))
    print("слов: %d | реплик сверено: %d | к переозвучке: %d" % (len(words), len(check), len(bad)))
    for n, ratio, watch_hit in bad:
        print("  seg %3d ratio=%.2f%s" % (n, ratio, (" WATCH:" + ",".join(watch_hit)) if watch_hit else ""))


if __name__ == "__main__":
    main()
