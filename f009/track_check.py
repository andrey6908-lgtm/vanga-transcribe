#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009, этап Б6: обратная расшифровка ВСЕЙ voice/voice.wav (whisper medium, lang=ru) и сверка слово в слово
с текстом ПЛАНЕТЫ+ОЛЬГИ по voice/timing.json. Английские врезки (их окна по golosa lang=en: n 20,29,34,103,108)
и подлинные русские врезки (golos) из сравнения исключены — целиком. Текст нигде не меняется, это только
проверка. Пишет voice/track_check.tsv [реплика, t0, t1, совпадение_%, расхождения]; список реплик с расхождением
ниже порога 0.9 — кандидаты на перезапись (её делает другой агент через f009_voice.yml --redo, сам не трогаю)."""
import json, os, re, difflib, whisper

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
THRESH = 0.9
MODEL = os.environ.get("MT_MODEL", "medium")


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-я0-9 ]", "", s).strip()


def main():
    timing = json.load(open(os.path.join(V, "timing.json"), encoding="utf-8"))
    m = whisper.load_model(MODEL, device="cpu")
    r = whisper.transcribe(m, os.path.join(V, "voice.wav"), language="ru", word_timestamps=True,
                             condition_on_previous_text=False, fp16=False, verbose=False)
    words = [{"word": w["word"].strip(), "start": w["start"], "end": w["end"]}
             for seg in r["segments"] for w in seg.get("words", [])]

    rows = []
    for e in timing:
        if e["kind"] not in ("planeta", "olga"):
            continue
        t0, t1 = e["start"], e["end"]
        heard = " ".join(w["word"] for w in words if t0 - 0.1 <= w["start"] <= t1 + 0.1)
        ratio = difflib.SequenceMatcher(None, norm(heard), norm(e["text"])).ratio()
        rows.append((e.get("n"), e["kind"], t0, t1, ratio, e["text"], heard))

    bad = [x for x in rows if x[4] <= THRESH]
    lines = ["n\tтип\tt0\tt1\tсовпадение_%\tтекст\tуслышано"]
    for n, typ, t0, t1, ratio, text, heard in rows:
        lines.append("%s\t%s\t%.3f\t%.3f\t%.1f\t%s\t%s" % (n, typ, t0, t1, ratio * 100, text, heard))
    open(os.path.join(V, "track_check.tsv"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    redo = [str(x[0]) for x in bad]
    open(os.path.join(V, "track_check_redo.txt"), "w", encoding="utf-8").write(",".join(redo))
    print("реплик сверено: %d, расхождений (<=%.2f): %d" % (len(rows), THRESH, len(bad)))
    for x in bad:
        print("  n=%s %s: %.1f%% | текст: %s | слышно: %s" % (x[0], x[1], x[4] * 100, x[5], x[6]))


if __name__ == "__main__":
    main()
