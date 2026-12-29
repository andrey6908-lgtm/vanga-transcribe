#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт», этап Б5–Б7: сборка единой дорожки голоса из готовых реплик (f009/voice/rep/*.mp3,
диктор «ПЛАНЕТА»+«ОЛЬГА», уже с запасом 0,30 с перед первым словом и коротким хвостом — делает voice_trim.py)
и подлинных врезок (golos_N.mp4 из релиза f009-cuts) по порядку f009/voice/sequence.json.

Правила зазоров уже посчитаны в sequence.json (поле gap_before) — этот скрипт их не придумывает заново,
только применяет. Исключение — два случая, которые нельзя решить на уровне данных, т.к. зависят от РЕАЛЬНОГО
аудио реплики:
  1) врезки с переводом Ольги (поле overlay): оригинал первые 1,5 с чисто, дальше ×0.4; Ольга накладывается
     (сложением, не заменой) с 1,5 с, её собственный штатный LEAD 0,30 с перед этим срезается, чтобы голос
     начинался ровно на 1,5 с, а не на 1,8 с. Если Ольга короче оригинала — хвост слота = конец оригинала;
     если длиннее — хвост слота = конец Ольги (кусок оригинала после 1,5 с просто кончается, дальше тишина
     под оставшуюся Ольгу — это не второй голос, оригинал там уже не звучит).
  2) стык 117→118 и 127→128 (flags: "стык_с_предыдущей<=0.2_trim_olga_lead"): штатный LEAD реплики Ольги
     тоже срезается почти до нуля (оставляем 0,03 с), иначе 0,30 с одни перекрыли бы требуемые ≤0,2 с паузы.

Нормализация: все клипы (диктор и подлинные врезки) приводятся к -16 LUFS (ffmpeg loudnorm, однопроходный).
Дорожка: 48 кГц, моно. Выход: f009/voice/voice.wav, f009/voice/timing.json, f009/voice/track_report.tsv.
ГЕЙТЫ (падение сборки, sys.exit(1)): элемент без файла; пустой/нулевой файл; реплика обрезана без запаса в
хвосте (последнее слово Whisper заканчивается впритык к концу файла); перекрытие двух речевых элементов дорожки
(кроме явно разрешённого оригинал×0.4 + Ольга внутри одного слота)."""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
REP = os.path.join(V, "rep")
REP_WORDS = os.path.join(V, "rep_words")
RESULTS = os.path.join(HERE, "results")
GOLOS_DIR = os.path.join(HERE, "golos_cuts")
GOLOS_WORDS_MAP_PATH = os.path.join(V, "golos_words_map.json")
SR = 48000
LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"
HEAD_THR = 0.004


def ffload(path, extra_af=None):
    af = [LOUDNORM] if extra_af is None else extra_af
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save_wav(a, path):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "pcm_s16le", path], input=a.astype(np.float32).tobytes(), check=True)


def strip_lead(a, keep=0.03, thr=HEAD_THR):
    """срезает начальную тишину (штатный LEAD клипа диктора), оставляя keep секунд запаса перед первым звуком."""
    env = np.abs(a)
    idx = np.where(env > thr)[0]
    if len(idx) == 0:
        return a
    s = max(0, idx[0] - int(keep * SR))
    return a[s:]


def onset_offset(a, thr=HEAD_THR):
    env = np.abs(a)
    idx = np.where(env > thr)[0]
    if len(idx) == 0:
        return 0.0, len(a) / SR
    return idx[0] / SR, idx[-1] / SR


def rep_words(sid):
    """пословная разметка реплики диктора (voice/rep_words/<id>.json, локально к файлу rep/<id>.mp3),
    если words_track.py уже её посчитал; иначе None (запись в timing.json будет без words)."""
    p = os.path.join(REP_WORDS, "%s.json" % sid)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8"))


GOLOS_WORDS_MAP = json.load(open(GOLOS_WORDS_MAP_PATH, encoding="utf-8")) if os.path.exists(GOLOS_WORDS_MAP_PATH) else {}


def golos_words(n, src_start, src_end, clip_offset):
    """слова подлинной врезки из f009/results/<...>_words.json (whisper по исходнику, время абсолютное),
    вырезанные по окну [src_start,src_end] и пересчитанные в координаты дорожки через clip_offset."""
    m = GOLOS_WORDS_MAP.get(str(n))
    if not m:
        return None
    p = os.path.join(RESULTS, m["file"])
    if not os.path.exists(p):
        return None
    words = json.load(open(p, encoding="utf-8"))
    out = []
    for w in words:
        if w["end"] <= src_start - 0.05 or w["start"] >= src_end + 0.05:
            continue
        out.append({"word": w["word"], "start": round(w["start"] - src_start + clip_offset, 3),
                     "end": round(w["end"] - src_start + clip_offset, 3)})
    return out or None


def main():
    seq_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(V, "sequence.json")
    seq = json.load(open(seq_path, encoding="utf-8"))

    out = []
    t = 0.0
    timing = []
    report = []
    missing = []
    empty = []
    clipped = []

    for el in seq:
        typ = el["type"]
        gap = float(el.get("gap_before", 0.0))
        out.append(np.zeros(int(round(gap * SR)), np.float32))
        t += gap

        if typ == "pause":
            d = float(el["dur_hint"])
            out.append(np.zeros(int(round(d * SR)), np.float32))
            st = t; t += d
            timing.append({"kind": "pause", "n": el.get("n"), "label": "[БЕЗ ГОЛОСА %.1fс]" % d,
                            "start": round(st, 3), "end": round(t, 3)})
            report.append((el.get("n"), "pause", st, t, d, 0.0, "-"))
            continue

        if typ in ("planeta", "olga") and not el.get("overlay"):
            path = os.path.join(REP, el["file"])
            if not os.path.exists(path):
                missing.append(el["file"]); continue
            if os.path.getsize(path) == 0:
                empty.append(el["file"]); continue
            a = ffload(path)
            removed = 0.0
            if "стык_с_предыдущей<=0.2_trim_olga_lead" in (el.get("flags") or []):
                before = len(a)
                a = strip_lead(a, keep=0.03)
                removed = (before - len(a)) / SR
            if len(a) < int(0.05 * SR):
                empty.append(el["file"]); continue
            st = t
            out.append(a); t += len(a) / SR
            sid = el["file"].rsplit(".", 1)[0]
            rw = rep_words(sid)
            words = None
            if rw:
                clip_offset = st - removed
                words = [{"word": w["word"], "start": round(w["start"] + clip_offset, 3),
                          "end": round(w["end"] + clip_offset, 3)} for w in rw]
                last_end = words[-1]["end"] if words else None
                if last_end is not None and last_end > t - 0.02:
                    clipped.append(el["file"])
            timing.append({"kind": typ, "n": el["n"], "label": el["text"][:60], "text": el["text"],
                            "start": round(st, 3), "end": round(t, 3), "words": words, "src_file": el["file"]})
            report.append((el["n"], typ, st, t, len(a) / SR, gap, "-"))
            continue

        if typ == "golos":
            gpath = os.path.join(GOLOS_DIR, el["file"])
            if not os.path.exists(gpath):
                missing.append(el["file"]); continue
            orig = ffload(gpath)
            if len(orig) < int(0.1 * SR):
                empty.append(el["file"]); continue
            overlay = el.get("overlay")
            if not overlay:
                st = t
                out.append(orig); t += len(orig) / SR
                words = golos_words(el["n"], el["src_start"], el["src_end"], st)
                timing.append({"kind": "golos", "n": el["n"], "who": el["who"], "label": el["text"][:60],
                                "text": el["text"], "start": round(st, 3), "end": round(t, 3), "words": words,
                                "src_file": el["src_asset"], "src_start": el["src_start"], "src_end": el["src_end"]})
                report.append((el["n"], "golos", st, t, len(orig) / SR, gap, "-"))
                continue

            # врезка с переводом Ольги: оригинал полным голосом 1,5 с, затем ×0.4; Ольга внахлёст с 1,5 с
            opath = os.path.join(REP, overlay["olga_file"])
            if not os.path.exists(opath):
                missing.append(overlay["olga_file"]); continue
            ov = ffload(opath)
            ov = strip_lead(ov, keep=0.03)
            lead_full = int(1.5 * SR)
            env = np.ones(len(orig), dtype=np.float32)
            if len(env) > lead_full:
                env[lead_full:] = 0.4
            orig_mixed = orig * env
            slot_len = max(len(orig_mixed), lead_full + len(ov))
            buf = np.zeros(slot_len, dtype=np.float32)
            buf[:len(orig_mixed)] += orig_mixed
            buf[lead_full:lead_full + len(ov)] += ov
            peak = float(np.abs(buf).max())
            if peak > 0.98:
                buf = buf / peak * 0.98
            st = t
            out.append(buf); t += len(buf) / SR
            timing.append({"kind": "golos", "n": el["n"], "who": el["who"], "label": el["text"][:60],
                            "text": el["text"], "start": round(st, 3), "end": round(t, 3),
                            "src_file": el["src_asset"], "src_start": el["src_start"], "src_end": el["src_end"],
                            "overlay": {"text": overlay["text"], "start": round(st + 1.5, 3), "end": round(t, 3)}})
            report.append((el["n"], "golos+olga", st, t, len(buf) / SR, gap,
                            "slot=%.2fс (ориг %.2fс + олья с 1,5с %.2fс)" % (len(buf) / SR, len(orig) / SR, len(ov) / SR)))
            continue

    if missing:
        sys.exit("ГЕЙТ: нет файла для элементов: %s" % ", ".join(missing))
    if empty:
        sys.exit("ГЕЙТ: пустой/слишком короткий файл: %s" % ", ".join(empty))
    if clipped:
        sys.exit("ГЕЙТ: реплика обрезана без запаса в хвосте (последнее слово Whisper впритык к концу файла): %s" % ", ".join(clipped))

    track = np.concatenate(out) if out else np.zeros(0, np.float32)
    peak = float(np.abs(track).max())
    if peak > 0.98:
        track = track / peak * 0.98

    # перекрытие речевых элементов (кроме оригинал×0.4 + Ольга внутри одного golos-слота — там overlay уже учтён одним timing-элементом)
    speak = [e for e in timing if e["kind"] in ("planeta", "olga", "golos")]
    for i in range(1, len(speak)):
        if speak[i]["start"] < speak[i - 1]["end"] - 1e-3:
            sys.exit("ГЕЙТ: перекрытие речевых элементов: %s (%.3f) и %s (%.3f)" % (
                speak[i - 1].get("n"), speak[i - 1]["end"], speak[i].get("n"), speak[i]["start"]))

    os.makedirs(V, exist_ok=True)
    save_wav(track, os.path.join(V, "voice.wav"))
    json.dump(timing, open(os.path.join(V, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # zazor_do_sleduyushchego[i] = gap_before следующего элемента (своё gap_before — это зазор ДО него самого,
    # т.е. зазор ПОСЛЕ предыдущего; в отчёте нужна колонка «зазор до следующего», поэтому сдвиг на 1)
    lines = ["n\ttip\tt0\tt1\tdlina_s\tzazor_do_sleduyushchego\tfleg"]
    for i, (n, typ, st, en, dur, gap, flag) in enumerate(report):
        zazor_next = report[i + 1][5] if i + 1 < len(report) else None
        lines.append("%s\t%s\t%.3f\t%.3f\t%.3f\t%s\t%s" % (
            n, typ, st, en, dur, ("%.3f" % zazor_next) if zazor_next is not None else "-", flag))
    open(os.path.join(V, "track_report.tsv"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    total = len(track) / SR
    print("voice.wav: %.1f с = %d:%04.1f, элементов: %d" % (total, total // 60, total % 60, len(timing)))


if __name__ == "__main__":
    main()
