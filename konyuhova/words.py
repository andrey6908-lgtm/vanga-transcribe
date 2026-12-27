#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (этап Б5): обратная расшифровка дорожки диктора и сверка слово в слово с text.json.
v2 -- сверка ПО ПОРЯДКУ СЛОВ (глобальное выравнивание), а не по временным окнам: у Whisper
таймкод первого слова после долгой паузы часто уезжает на 0.3-0.8 с раньше реального места
(слово распознано верно, но его start приписан соседней тишине) -- оконная сверка по времени
на этом даёт ложные «ПРОВЕРИТЬ» (слово как бы «потерялось» из окна, хотя оно есть в дорожке).
Выравнивание по порядку слов от этого не зависит: весь услышанный текст выравнивается с
эталонным текстом (все реплики подряд) целиком, потом разрезается обратно по номерам реплик.
Имена/топонимы -- initial_prompt для Whisper. WATCH -- места из его задания под более строгий
порог (само ударение Whisper не слышит, но подмену слова/буквы -- слышит; это и ловим)."""
import difflib, json, os, re, sys, whisper

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
NAMES = ["Федора", "Конюхова", "Пильшичи", "Беларусь", "Алма-Ата", "Инюшин", "Береговой",
         "Терешкова", "Николаев", "Спиркин", "Фомин", "Кулагина", "Джуна", "Олендер",
         "Фролов", "Радонежский", "Зеленский", "Лукашенко", "НТВ", "КГБ"]
PROMPT = ", ".join(NAMES)
WATCH = ["федора", "конюхова", "пильшичи", "инюшин", "береговой", "спиркин", "олендер",
         "радонежский", "навряд", "родник"]


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-яa-z0-9]", "", s)


def main():
    voice_name = sys.argv[1] if len(sys.argv) > 1 else "voice_preview"
    voice = os.path.join(V, voice_name + ".mp3")
    timing_path = os.path.join(V, ("timing_preview.json" if voice_name == "voice_preview" else "timing.json"))
    tl = json.load(open(timing_path, encoding="utf-8"))
    tl = [s for s in tl if s.get("text")]

    m = whisper.load_model("medium", device="cpu")
    r = m.transcribe(voice, language="ru", word_timestamps=True,
                      condition_on_previous_text=False, initial_prompt=PROMPT)
    heard_words = []
    for seg in r["segments"]:
        for w in seg.get("words", []):
            heard_words.append({"word": w["word"].strip(), "start": round(w["start"], 2),
                                  "end": round(w["end"], 2), "p": round(w.get("probability", 0), 2)})
    json.dump(heard_words, open(os.path.join(V, "words_" + voice_name + ".json"), "w", encoding="utf-8"),
               ensure_ascii=False, indent=0)

    # эталон: (n, слово) для каждого слова каждой реплики, по порядку
    ref = []
    for s in tl:
        for w in s["text"].split():
            ref.append((s["n"], w))
    ref_norm = [norm(w) for _, w in ref]
    heard_norm = [norm(w["word"]) for w in heard_words]

    sm = difflib.SequenceMatcher(None, ref_norm, heard_norm, autojunk=False)
    matched = [False] * len(ref)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i1, i2):
                matched[k] = True

    by_n = {}
    for idx, (n, w) in enumerate(ref):
        by_n.setdefault(n, []).append((w, matched[idx]))

    check = []
    bad = []
    for s in tl:
        pairs = by_n.get(s["n"], [])
        total = len(pairs)
        ok = sum(1 for _, m_ in pairs if m_)
        ratio = ok / total if total else 1.0
        missed = [w for w, m_ in pairs if not m_]
        tnorm = norm(s["text"])
        watch_hit = [w for w in WATCH if w in tnorm]
        thr = 0.95 if watch_hit else 0.85
        flag = "" if ratio >= thr else "  <-- ПРОВЕРИТЬ" + (" [WATCH: %s]" % ", ".join(watch_hit) if watch_hit else "")
        line = "%3d %.2f%s\n    текст:     %s\n    не нашлось: %s" % (
            s["n"], ratio, flag, s["text"], (", ".join(missed) if missed else "-"))
        check.append(line)
        if "ПРОВЕРИТЬ" in flag:
            bad.append((s["n"], ratio, watch_hit, missed))

    open(os.path.join(V, "words_check_" + voice_name + ".txt"), "w", encoding="utf-8").write("\n".join(check))
    print("слов услышано: %d | реплик сверено: %d | к переозвучке: %d" % (len(heard_words), len(check), len(bad)))
    for n, ratio, watch_hit, missed in bad:
        print("  seg %3d ratio=%.2f не нашлось: %s%s" % (n, ratio, ", ".join(missed),
              (" WATCH:" + ",".join(watch_hit)) if watch_hit else ""))


if __name__ == "__main__":
    main()
