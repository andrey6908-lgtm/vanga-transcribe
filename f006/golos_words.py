# F006: пословные метки записи Лимонова 1992 (Whisper medium)
import json, whisper
model = whisper.load_model("medium", device="cpu")
r = whisper.transcribe(model, "audio/zapis_1992.mp3", language="ru", word_timestamps=True, condition_on_previous_text=False)
words = [{"start": round(w["start"], 3), "end": round(w["end"], 3), "word": w["word"].strip(), "p": round(w.get("probability", 0), 2)}
         for s in r["segments"] for w in s.get("words", [])]
json.dump(words, open("zapis_1992_words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(r["segments"], open("zapis_1992_segments.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("слов:", len(words), "| текст целиком:", r["text"][:200])
