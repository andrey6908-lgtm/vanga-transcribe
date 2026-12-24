#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010: пословная разметка Whisper в облаке. WHAT=sources — Путин (Commons, два окна, large-v3, подсказка обоих вариантов),
записи Сталина 1941 и 1952 (large-v3); WHAT=planeta — голос ПЛАНЕТЫ (medium, как в F005) для разреза реплик по словам."""
import os, json, subprocess, urllib.parse, whisper
WHAT = os.environ.get("WHAT", "sources")
os.makedirs("words", exist_ok=True); os.makedirs("w", exist_ok=True)
UA = "F010StalinFilm/1.0 (contact: cptand@gmail.com)"
def cut(src, a, b, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-to", str(b), "-i", src, "-ac", "1", "-ar", "16000", out], check=True)
def run(model, wav, tag, offset=0.0, prompt=None):
    r = whisper.transcribe(model, wav, language="ru", word_timestamps=True, initial_prompt=prompt, condition_on_previous_text=False)
    words = [{"start": round(offset + w["start"], 3), "end": round(offset + w["end"], 3), "word": w["word"].strip(), "p": round(w.get("probability", 0), 2)}
             for s in r["segments"] for w in s.get("words", [])]
    json.dump(words, open("words/%s.json" % tag, "w", encoding="utf-8"), ensure_ascii=False)
    txt = "\n".join("[%7.2f–%7.2f] %s" % (offset + s["start"], offset + s["end"], s["text"].strip()) for s in r["segments"])
    open("words/%s.txt" % tag, "w", encoding="utf-8").write(txt + "\n\nСЛОВА:\n" + " ".join("%s|%.2f" % (w["word"], w["start"]) for w in words))
    print("=== %s (%d слов)\n%s" % (tag, len(words), txt), flush=True)
if WHAT == "sources":
    subprocess.run(["tar", "xf", "f010_material.tar", "audio/CUT_1941-07-03_pervye_slova_0-20s.mp3", "audio/a1952_staroeradio.mp3"], check=True)
    m = whisper.load_model("large-v3", device="cpu")
    cut("audio/CUT_1941-07-03_pervye_slova_0-20s.mp3", 0, 20, "w/s1941.wav"); run(m, "w/s1941.wav", "stalin_1941_07_03", 0.0, "Товарищи! Граждане! Братья и сёстры! Бойцы нашей армии и флота! К вам обращаюсь я, друзья мои!")
    cut("audio/a1952_staroeradio.mp3", 0, 240, "w/s1952.wav"); run(m, "w/s1952.wav", "stalin_1952_10_14", 0.0, "Речь И. В. Сталина на XIX съезде КПСС, 14 октября 1952 года. Товарищи! Разрешите выразить благодарность от имени нашего съезда всем братским партиям и группам.")
    fn = "Обращение Президента Российской Федерации 2022-02-21.webm"
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(fn)
    subprocess.run(["curl", "-L", "-sS", "-o", "w/putin.webm", url, "-A", UA], check=True); print("putin.webm", os.path.getsize("w/putin.webm"))
    cut("w/putin.webm", 100, 135, "w/p1.wav"); run(m, "w/p1.wav", "putin_okno1", 100.0, "Обращение Президента России 21 февраля 2022 года. Современная Украина целиком и полностью была создана Россией, точнее, большевистской, коммунистической Россией.")
    cut("w/putin.webm", 200, 250, "w/p2.wav"); run(m, "w/p2.wav", "putin_okno2", 200.0, "Сталин, который в 1922 году совмещал посты Генерального секретаря ЦК РКП(б) и Народного комиссара по делам национальностей, предложил строить страну на принципах автономизации. Другой вариант: предложил строить всё равно на принципах автономизации.")
    # второй прогон окна 2 без подсказки — честная проверка слова «страну»/«всё равно»
    r2 = whisper.transcribe(m, "w/p2.wav", language="ru", word_timestamps=True, condition_on_previous_text=False)
    open("words/putin_okno2_bez_podskazki.txt", "w", encoding="utf-8").write("\n".join("[%7.2f–%7.2f] %s" % (200 + s["start"], 200 + s["end"], s["text"].strip()) for s in r2["segments"]))
    print("=== okno2 без подсказки:\n" + open("words/putin_okno2_bez_podskazki.txt", encoding="utf-8").read())
elif WHAT == "check":
    # п. 5.4: спорные места голоса ПЛАНЕТЫ (medium пропустил слова) — large-v3 без подсказки, окна ±8 с вокруг якорных слов; Ольга целиком
    subprocess.run(["tar", "xf", "f010_voice_src.tar", "planeta.mp3", "olga.mp3"], check=True)
    pw = json.load(open("words/planeta.json", encoding="utf-8")); m = whisper.load_model("large-v3", device="cpu")
    for anchor in ["гадает", "игрой", "особой", "культуры", "Советский", "поджигателям", "латышским", "Балицкого", "Цзывэнь", "Боднэраша", "Джилас", "Жокс", "Косиора", "Меркулова", "опет"]:
        hit = [x for x in pw if anchor.lower()[:5] in x["word"].lower()]
        if not hit: print("якорь не найден:", anchor); continue
        a = max(0, hit[0]["start"] - 8); cut("planeta.mp3", a, a + 16, "w/chk.wav")
        r = whisper.transcribe(m, "w/chk.wav", language="ru", word_timestamps=False, condition_on_previous_text=False)
        print("=== %s (%.1f–%.1f): %s" % (anchor, a, a + 16, " ".join(s_["text"].strip() for s_ in r["segments"])), flush=True)
    r = whisper.transcribe(m, "olga.mp3", language="ru", condition_on_previous_text=False); print("=== ОЛЬГА large-v3:", " ".join(s_["text"].strip() for s_ in r["segments"]))
else:
    subprocess.run(["tar", "xf", "f010_voice_src.tar", "planeta.mp3", "olga.mp3"], check=True)
    m = whisper.load_model("medium", device="cpu")
    run(m, "planeta.mp3", "planeta", 0.0, None)
    run(m, "olga.mp3", "olga", 0.0, "Пока все трое живы, никто из них не втянет свою страну в агрессию.")
