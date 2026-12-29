#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов», этап Б3: пословная разметка готовых реплик диктора (voice/rep/<id>.mp3) для сборки дорожки —
только чтение, текст нигде не меняется. Если words.py (другой агент) уже где-то положил пословные тайминги,
этот скрипт их не трогает, просто использует отсутствие файла как сигнал посчитать. Время — ЛОКАЛЬНОЕ
к файлу rep/<id>.mp3 (с учётом штатного LEAD=0,30 с, который уже есть внутри файла) — смещение в дорожку
делает voice_build9.py. Пишет voice/rep_words/<id>.json [{word,start,end}]."""
import json, os, sys, whisper

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
REP = os.path.join(V, "rep")
OUT = os.path.join(V, "rep_words")
MODEL = os.environ.get("MT_MODEL", "medium")


def main():
    os.makedirs(OUT, exist_ok=True)
    segs = json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
    only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None
    m = whisper.load_model(MODEL, device="cpu")
    done = 0
    for s in segs:
        sid = s["id"]
        if only and sid not in only:
            continue
        outp = os.path.join(OUT, "%s.json" % sid)
        if os.path.exists(outp) and not only:
            continue
        clip = os.path.join(REP, "%s.mp3" % sid)
        if not os.path.exists(clip):
            print("нет реплики (words_track):", sid)
            continue
        r = whisper.transcribe(m, clip, language="ru", word_timestamps=True, condition_on_previous_text=False, fp16=False, verbose=False)
        words = [{"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)}
                 for seg in r["segments"] for w in seg.get("words", [])]
        json.dump(words, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        done += 1
        print(sid, "слов:", len(words))
    print("посчитано реплик:", done)


if __name__ == "__main__":
    main()
