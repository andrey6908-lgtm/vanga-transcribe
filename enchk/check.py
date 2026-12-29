#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверка английского произношения озвучки без ушей.
Каждую реплику слушает распознавание речи (whisper) и сравнивает с тем, что было написано.
Где услышано не то слово — там движок произнёс невнятно или неверно.
Запуск: python3 enchk/check.py <тема>   (тема = имя папки, напр. inflen)"""
import difflib, json, os, re, subprocess, sys

PROJ = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLIPS = os.path.join(ROOT, PROJ, "voice", "clips")


def norm(s):
    s = s.lower().replace("—", " ").replace("’", "'")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return [w for w in s.split() if w]


def replicas():
    out = []
    for line in open(os.path.join(ROOT, PROJ, "voice", "src", "SCENARIO.md"), encoding="utf-8"):
        m = re.match(r"^(\d+)\.\s+(.*\S)\s*$", line)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def main():
    import whisper
    model = whisper.load_model(os.environ.get("ASR_MODEL", "medium.en"))
    MONO = model.is_multilingual is False
    report, bad_total, word_total = [], 0, 0
    en_p, ru_p = [], []
    for n, text in replicas():
        mp3 = os.path.join(CLIPS, "seg_%03d.mp3" % n)
        if not os.path.exists(mp3):
            report.append("seg %d: НЕТ ФАЙЛА" % n)
            continue
        # замер акцента: на что похожа речь для модели, не подсказывая ей язык
        audio = whisper.pad_or_trim(whisper.load_audio(mp3))
        mel = whisper.log_mel_spectrogram(audio, model.dims.n_mels).to(model.device)
        probs = model.detect_language(mel)[1] if not MONO else {"en": 1.0}
        en_p.append(probs.get("en", 0.0)); ru_p.append(probs.get("ru", 0.0))
        heard = model.transcribe(mp3, language="en", fp16=False)["text"]
        a, b = norm(text), norm(heard)
        word_total += len(a)
        sm = difflib.SequenceMatcher(None, a, b)
        diffs = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            was, got = " ".join(a[i1:i2]), " ".join(b[j1:j2])
            diffs.append("написано «%s» → услышано «%s»" % (was or "—", got or "—"))
            bad_total += max(i2 - i1, j2 - j1)
        ratio = sm.ratio()
        mark = "OK " if ratio >= 0.97 and not diffs else ("~  " if ratio >= 0.90 else "!! ")
        report.append("%s seg %2d  совпадение %.0f%%" % (mark, n, ratio * 100))
        for d in diffs:
            report.append("        %s" % d)
        print(report[-1 - len(diffs)], flush=True)
    acc = 100.0 * (1 - bad_total / max(1, word_total))
    accent = ""
    if en_p:
        accent = ("акцент: модель слышит английский на %.0f%%, русский на %.0f%%\n"
                  "(90%%+ английского — акцент слабый; ниже 70%% или заметный русский — акцент сильный)\n"
                  % (100 * sum(en_p) / len(en_p), 100 * sum(ru_p) / len(ru_p)))
    head = "ПРОВЕРКА ПРОИЗНОШЕНИЯ: %s\nсловарное совпадение %.1f%% (%d расхождений на %d слов)\n%s" % (
        PROJ, acc, bad_total, word_total, accent)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    open(os.path.join(HERE, "out", "%s_prononce.txt" % PROJ), "w", encoding="utf-8").write(
        head + "\n".join(report) + "\n")
    print(head)
    print("\n".join(report))


if __name__ == "__main__":
    main()
