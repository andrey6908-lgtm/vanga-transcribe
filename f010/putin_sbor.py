import os, subprocess, urllib.parse, json

OUT = "putin_out"
os.makedirs(OUT, exist_ok=True)

FNAME = "Обращение Президента Российской Федерации 2022-02-21.webm"
url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(FNAME)
dest = os.path.join(OUT, "putin_2022-02-21.webm")

r = subprocess.run(["curl", "-L", "-sS", "-o", dest, url, "-A", "F010StalinFilm/1.0 (contact: cptand@gmail.com)"])
print("curl_exit", r.returncode, "size", os.path.getsize(dest) if os.path.exists(dest) else -1)

wav = os.path.join(OUT, "putin.wav")
subprocess.run(["ffmpeg", "-y", "-i", dest, "-ar", "16000", "-ac", "1", wav], check=True)

import whisper
m = whisper.load_model("small", device="cpu")
res = whisper.transcribe(m, wav, language="ru", word_timestamps=True)

with open(os.path.join(OUT, "putin_segments.txt"), "w", encoding="utf-8") as f:
    for s in res["segments"]:
        t0, t1 = s["start"], s["end"]
        f.write(f"[{t0:.1f}-{t1:.1f}] {s['text'].strip()}\n")

words = []
for s in res["segments"]:
    for w in s.get("words", []):
        words.append((w["start"], w["end"], w["word"].strip()))

with open(os.path.join(OUT, "putin_words.json"), "w", encoding="utf-8") as f:
    json.dump(words, f, ensure_ascii=False, indent=1)

full_text = " ".join(w[2] for w in words)
with open(os.path.join(OUT, "putin_full_text.txt"), "w", encoding="utf-8") as f:
    f.write(full_text)

print("DONE")
