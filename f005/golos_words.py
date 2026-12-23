# F005: пословные метки голоса ПЛАНЕТЫ (Whisper medium) — чтобы резать реплики по словам, а не по srt сервиса
import json, whisper, sys
model = whisper.load_model("medium", device="cpu")
for name in ("planeta", "zapas"):
    r = whisper.transcribe(model, f"voice/src/{name}.mp3", language="ru", word_timestamps=True, condition_on_previous_text=False)
    words = [{"start": round(w["start"], 3), "end": round(w["end"], 3), "word": w["word"].strip(), "p": round(w.get("probability", 0), 2)}
             for s in r["segments"] for w in s.get("words", [])]
    json.dump(words, open(f"voice/src/{name}_words.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(name, "слов:", len(words), "| первые:", " ".join(w["word"] for w in words[:12]))
