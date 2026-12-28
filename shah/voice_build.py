#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: дорожка из клипов диктора (voice/clips/seg_NNN.mp3) и врезок подлинных голосов (voice/golos/golos_NN.mp3)
по порядку сегментов. Перед репликой диктора — запас LEAD=0,30 с (его правило 19) + межрепличный зазор GAP=0,45 с
(как в «Авеле») или GAP_BLOCK=0,55 с на границе блока (вместе с LEAD даёт 0,85 с между блоками, его цифра); перед
врезкой и после неё — ровно GOLOS_PAD=0,40 с тишины (врезка звучит сама, диктор поверх неё не идёт). Сверху —
явная пауза сценария [ПАУЗА N] (поле pre). Тишина в начале и конце клипа срезается до 0,05 с.
Выход: voice/voice.mp3 (48 кГц) и voice/timeline.json [{n, block, type, text, start, end, dur, pre, src_file, src_start, src_end}]
(pre — явная пауза сценария [ПАУЗА N] из segments.json, без gap/lead; sudlib.build_shots ставит на ней план-паузу).
Падает, если обнаружено перекрытие реплик (сверка после сборки). Текст реплик нигде не меняется.
Если есть voice/zameny.json ({"20": "dubl_20_3.mp3", …}) — для этих номеров реплик берётся указанный файл
из voice/dubli/ (выбранный дубль) вместо штатного voice/clips/seg_NNN.mp3; тайминг считается от его реальной
длины, остальное без изменений."""
import json, os, subprocess, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); SR = 48000
LEAD = 0.22; GAP = 0.34; GAP_BLOCK = 0.45;  # ЕГО СЛОВО 28.12 «динамичнее, чуть быстрее»: паузы короче
TEMPO = float(os.environ.get("VOICE_TEMPO", "1.07"))  # его слово 28.12: речь диктора чуть быстрее (atempo без смены тона)
GOLOS_PAD = 0.40; TAIL = 0.05; END_SILENCE = 1.0
ZAMENY_PATH = os.path.join(V, "zameny.json")


def load(p, tempo=1.0):
    af = ["-af", "atempo=%.3f" % tempo] if abs(tempo - 1.0) > 1e-3 else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p] + af + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(a, thr=0.004):
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(TAIL * SR)); e = min(len(a), idx[-1] + int(0.12 * SR)); return a[s:e]


def main():
    segs = json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
    vrezki = {v["n"]: v for v in json.load(open(os.path.join(V, "src", "vrezki.json"), encoding="utf-8"))}
    zameny = json.load(open(ZAMENY_PATH, encoding="utf-8")) if os.path.exists(ZAMENY_PATH) else {}

    out = []; t = 0.0; tl = []; prev = None
    for s in segs:
        is_golos = s["type"] == "golos"
        if is_golos:
            clip_path = os.path.join(V, "golos", "golos_%02d.mp3" % s["golos_n"])
        elif str(s["n"]) in zameny:
            clip_path = os.path.join(V, "dubli", zameny[str(s["n"])])
        else:
            clip_path = os.path.join(V, "clips", "seg_%03d.mp3" % s["n"])
        if not os.path.exists(clip_path):
            sys.exit("нет клипа: %s" % clip_path)
        a = load(clip_path, 1.0 if is_golos else TEMPO)
        if not is_golos:
            a = trim(a)

        if out:
            if is_golos or (prev and prev["type"] == "golos"):
                gap = GOLOS_PAD
                lead = 0.0
            elif prev and prev["block"] != s["block"]:
                gap = GAP_BLOCK; lead = LEAD
            else:
                gap = GAP; lead = LEAD
        else:
            gap = 0.0; lead = 0.0

        pre = float(s.get("pre", 0.0)) + gap + lead
        out.append(np.zeros(int(round(pre * SR)), np.float32)); t += pre
        st = t; out.append(a); t += len(a) / SR

        entry = {"n": s["n"], "block": s["block"], "type": s["type"], "text": s["text"],
                  "start": round(st, 3), "end": round(t, 3), "dur": round(len(a) / SR, 3),
                  "pre": float(s.get("pre", 0.0))}
        if is_golos:
            v = vrezki[s["golos_n"]]
            entry["golos_n"] = s["golos_n"]
            entry["src_file"] = v["file"]
            entry["src_start"] = v["start"]
            entry["src_end"] = v["end"]
        tl.append(entry)
        prev = s

    out.append(np.zeros(int(END_SILENCE * SR), np.float32))
    a = np.concatenate(out); peak = float(np.abs(a).max()); a = a / peak * 0.89 if peak > 0 else a

    for i in range(1, len(tl)):
        if tl[i]["start"] < tl[i - 1]["end"] - 1e-6:
            sys.exit("ПЕРЕКРЫТИЕ реплик: %d (%.3f) и %d (%.3f)" % (tl[i - 1]["n"], tl[i - 1]["end"], tl[i]["n"], tl[i]["start"]))

    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(V, "voice.mp3")],
                    input=a.astype(np.float32).tobytes(), check=True)
    json.dump(tl, open(os.path.join(V, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("дорожка: %.1f с, реплик+врезок: %d, перекрытий нет" % (t, len(tl)))


if __name__ == "__main__":
    main()
