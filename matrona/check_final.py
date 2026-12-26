#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — машинная проверка ЦЕЛОГО файла фильма (по образцу .github/workflows/f010_final_check.yml,
перенесено в отдельный скрипт по заданию 25.12). Запускается только в облаке (avel_check.yml),
локально НЕ запускать (openai-whisper medium + ffmpeg на полный файл — тяжёлое).
Вход: путь к собранному full.mp4 (воркфлоу сам качает части из релиза и делает `cat` до запуска).
Выход: check_report.txt рядом с видео — одним файлом все проверки, плюс лист кадров раз в 5 с.

Проверки:
 1) длительность против voice/voice.mp3 (расхождение > 1,5 с — ошибка)
 2) тишина дольше 2 с (ffmpeg silencedetect -50dB), КРОМЕ заложенных HUSH-окон (п. hush_windows())
 3) чёрные кадры дольше 1,0 с (blackdetect), КРОМЕ финального затемнения (последние CREDITS_DUR+3 с куска K12)
 4) громкость: ebur128 (integrated LUFS, true peak) — цель ~-16,5 LUFS (как у прежних фильмов линии)
 5) рассинхрон: длительность видеопотока против аудиопотока (ffprobe по отдельности)
 6) буква «ё»: grep по render_k*.py и credits.py на слова, где вместо «ё» написано «е»
 7) Whisper (medium) по звуку готового файла — сверка с полным текстом (voice/src/tekst.txt)
"""
import glob
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def ff(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path, entries):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entries, "-of", "csv=p=0", path],
                        capture_output=True, text=True)
    return r.stdout.strip()


def duration_of(path):
    try:
        return float(probe(path, "format=duration"))
    except Exception:
        return 0.0


def hush_windows():
    """абсолютные (секунда, длительность) окна HUSH по всем кускам (1..11, по числу блоков в
    voice/timeline.json) — через последовательный импорт render_k1..N (каждый пишет Kn.HUSH и
    зовёт plan.init(), общий модуль kino — читаем сразу после импорта каждого куска, пока T0/HUSH
    ещё его)."""
    import plan
    import kino
    import check_assets as ca
    out = []
    for k in ca.kuski():
        kino.HUSH = []   # сбросить перед импортом — иначе HUSH предыдущего куска читается повторно
        mod_name = "render_k%d" % k
        sys.modules.pop(mod_name, None)
        m = __import__(mod_name)
        t0, _ = plan.bounds(k)
        for h0, hd in getattr(m.Kn, "HUSH", []):
            out.append((t0 + h0, hd))
    return out


CREDITS_TAIL_S = 25.0   # его слово 25.12: K12 держит титры после конца voice.mp3 — это не брак,
                        # сравнивать длительность видео надо с (voice + титры), а не с голой voice


def check_duration(video, report):
    vd = duration_of(video)
    ad = duration_of(os.path.join(HERE, "voice", "voice.mp3"))
    expect = ad + CREDITS_TAIL_S
    diff = vd - expect
    report.append("1) ДЛИТЕЛЬНОСТЬ: видео %.2f с, voice.mp3 %.2f с, + титры %.1f с = ожидание %.2f с, "
                   "разница %.2f с — %s" %
                   (vd, ad, CREDITS_TAIL_S, expect, diff, "ОШИБКА (> 1,5 с)" if abs(diff) > 1.5 else "ок"))
    return vd


def check_silence(video, hush, report):
    r = ff(["ffmpeg", "-i", video, "-af", "silencedetect=noise=-50dB:d=2", "-f", "null", "-"])
    lines = [l for l in r.stderr.splitlines() if "silence_start" in l or "silence_end" in l]
    starts = [float(re.search(r"silence_start: ([\d.]+)", l).group(1)) for l in lines if "silence_start" in l]
    ends_d = [(float(m.group(1)), float(m.group(2))) for l in lines if "silence_end" in l
              for m in [re.search(r"silence_end: ([\d.]+).*silence_duration: ([\d.]+)", l)] if m]
    bad = []
    for (end, dur), start in zip(ends_d, starts):
        covered = any(h0 - 0.5 <= start and end <= h0 + hd + 0.5 for h0, hd in hush)
        if not covered:
            bad.append((start, end, dur))
    report.append("2) ТИШИНА > 2 с (вне HUSH-окон): %d случаев из %d найденных ffmpeg'ом" % (len(bad), len(starts)))
    for start, end, dur in bad:
        report.append("   %8.2f - %8.2f (%.2f с)" % (start, end, dur))


def check_black(video, report):
    tail_start = duration_of(video) - 30.0  # финальное затемнение K12 — не считаем браком
    r = ff(["ffmpeg", "-i", video, "-vf", "blackdetect=d=1.0:pix_th=0.10", "-f", "null", "-"])
    lines = [l for l in r.stderr.splitlines() if "black_start" in l]
    bad = []
    for l in lines:
        m = re.search(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", l)
        if not m:
            continue
        s, e, d = (float(x) for x in m.groups())
        if s < tail_start:
            bad.append((s, e, d))
    report.append("3) ЧЁРНЫЕ КАДРЫ > 1,0 с (кроме финального затемнения, последние ~30 с): %d случаев" % len(bad))
    for s, e, d in bad:
        report.append("   %8.2f - %8.2f (%.2f с)" % (s, e, d))


def check_loudness(video, report):
    r = ff(["ffmpeg", "-i", video, "-af", "loudnorm=print_format=summary", "-f", "null", "-"])
    out = [l.strip() for l in r.stderr.splitlines() if re.search(r"Input (Integrated|True Peak|LRA)", l)]
    report.append("4) ГРОМКОСТЬ (цель ~-16,5 LUFS integrated, как у прежних фильмов линии):")
    report += ["   " + l for l in out]


def check_sync(video, report):
    vd = float(probe(video, "stream=duration").split("\n")[0] or 0)
    ad_lines = probe(video, "stream=duration").split("\n")
    report.append("5) РАССИНХРОН (потоки video/audio): %s" % " / ".join(ad_lines))


YO_WORDS = ["ещ", "потемкин", "федоровн", "семен", "трех", "черн", "идет", "придет", "живет",
            "проживет", "умрет", "вскрыл", "нашел", "ушел", "пришел", "ведет", "везет", "несет",
            "берет", "дает", "поет", "пьет", "льет"]


def check_yo(report):
    bad = []
    for f in sorted(glob.glob(os.path.join(HERE, "render_k*.py"))) + [os.path.join(HERE, "credits.py")]:
        for i, line in enumerate(open(f, encoding="utf-8"), 1):
            low = line.lower()
            for w in YO_WORDS:
                if w in low and "ё" not in low[max(0, low.find(w) - 2):low.find(w) + len(w) + 2]:
                    bad.append("%s:%d: %s (%s)" % (os.path.basename(f), i, line.strip()[:90], w))
    report.append("6) БУКВА «Ё»: %d подозрительных мест" % len(bad))
    report += ["   " + b for b in bad]


def check_insert_volume(video, report):
    """его слово 26.12: громкость вставок/щелчков-эффектов против диктора — выборочно (volumedetect
    по коротким сэмплам: середина нескольких реплик диктора vs паузы между репликами, где кладутся
    щелчки/sfx-эффекты движка). Не точная замена ручного прослушивания, но ловит явный перекос."""
    try:
        import plan as P
        import random
        tl = P.TL
        narrator = [e for e in tl if e.get("end", 0) - e.get("start", 0) > 2.0]

        def sample_db(t0, dur):
            if dur <= 0.2:
                return None
            r = ff(["ffmpeg", "-ss", "%.2f" % t0, "-t", "%.2f" % dur, "-i", video,
                    "-af", "volumedetect", "-vn", "-f", "null", "-"])
            m = re.search(r"mean_volume: ([\-\d.]+) dB", r.stderr)
            return float(m.group(1)) if m else None

        rng = random.Random(7)
        nar_pts = rng.sample(narrator, min(12, len(narrator)))
        nar_db = [v for e in nar_pts
                  for v in [sample_db(e["start"] + 0.3, min(1.5, e["end"] - e["start"] - 0.3))] if v is not None]
        gaps = []
        for i in range(len(tl) - 1):
            g0, g1 = tl[i]["end"], tl[i + 1]["start"]
            if g1 - g0 > 0.6:
                gaps.append((g0 + 0.1, min(1.2, g1 - g0 - 0.2)))
        gap_pts = rng.sample(gaps, min(12, len(gaps))) if gaps else []
        gap_db = [v for (t0, dur) in gap_pts for v in [sample_db(t0, dur)] if v is not None]
        report.append("8) ГРОМКОСТЬ ВСТАВОК/ЭФФЕКТОВ ПРОТИВ ДИКТОРА (mean_volume, выборочно по сэмплам):")
        if nar_db:
            report.append("   диктор: среднее %.1f dB (%d сэмплов)" % (sum(nar_db) / len(nar_db), len(nar_db)))
        if gap_db:
            report.append("   щелчки/эффекты в паузах: среднее %.1f dB (%d сэмплов)" % (sum(gap_db) / len(gap_db), len(gap_db)))
        if nar_db and gap_db:
            delta = sum(gap_db) / len(gap_db) - sum(nar_db) / len(nar_db)
            report.append("   разница: %+.1f dB — %s" % (delta, "ВСТАВКИ ГРОМЧЕ ДИКТОРА, возможный брак" if delta > 3 else "ок"))
        if not nar_db or not gap_db:
            report.append("   (мало сэмплов для сравнения — смотреть вручную)")
    except Exception as e:
        report.append("8) ГРОМКОСТЬ ВСТАВОК/ЭФФЕКТОВ: не посчитано (%s)" % e)


def check_whisper(wav, report):
    import whisper
    import difflib
    model = whisper.load_model("medium", device="cpu")
    result = whisper.transcribe(model, wav, language="ru", word_timestamps=True, condition_on_previous_text=False)
    heard = " ".join(s["text"].strip() for s in result["segments"])
    open(os.path.join(HERE, "full_whisper.txt"), "w", encoding="utf-8").write(
        "\n".join("[%7.1f] %s" % (s["start"], s["text"].strip()) for s in result["segments"]))
    norm = lambda s: re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))
    text = open(os.path.join(HERE, "voice", "src", "tekst.txt"), encoding="utf-8").read()
    tw = [norm(x) for x in text.split() if norm(x)]
    ww = [norm(x) for x in heard.split() if norm(x)]
    sm = difflib.SequenceMatcher(None, tw, ww, autojunk=False)
    bad = [(t, " ".join(tw[i1:i2]), " ".join(ww[j1:j2])) for t, i1, i2, j1, j2 in sm.get_opcodes() if t != "equal"]
    dropped = [b for b in bad if b[0] in ("delete", "replace") and len(b[1].split()) >= 3]
    ratio = sm.ratio()
    report.append("7) WHISPER: слов в тексте %d, услышано %d, ratio %.3f, расхождений %d, пропусков >=3 слов: %d" %
                   (len(tw), len(ww), ratio, len(bad), len(dropped)))
    for b in dropped[:60]:
        report.append("   %s | текст: %s | слышно: %s" % b)

    # его слово 26.12: тот же Whisper, но сверка ПО РЕПЛИКАМ (как words.py — там по отдельным
    # seg_NNN.mp3 сразу после озвучки; здесь — по готовому смикшированному звуку целого фильма,
    # слова приписываются реплике по таймстампу попадания в [start,end) из timeline.json)
    try:
        import plan as P
        words_heard = []
        for seg in result["segments"]:
            ws = seg.get("words") or [{"word": seg["text"], "start": seg["start"], "end": seg["end"]}]
            for w in ws:
                words_heard.append((w.get("start", seg["start"]), w.get("word", "").strip()))
        rows = []
        for e in P.TL:
            n, t0, t1 = e["n"], e["start"], e["end"]
            txt = e.get("text", "")
            if not txt:
                continue
            heard_n = " ".join(w for (ts, w) in words_heard if t0 - 0.3 <= ts < t1 + 0.3)
            r = difflib.SequenceMatcher(None, norm(txt), norm(heard_n)).ratio()
            rows.append((n, e.get("block"), txt, heard_n, r))
        bad_rows = [r for r in rows if r[4] < 0.75]
        avg = sum(r[4] for r in rows) / max(1, len(rows))
        report.append("")
        report.append("7б) WHISPER ПО РЕПЛИКАМ (готовый звук против timeline.json): реплик %d, среднее "
                       "совпадение %.0f%%, расхождений (<75%%) %d" % (len(rows), avg * 100, len(bad_rows)))
        for n, blk, txt, heard_n, r in bad_rows:
            report.append("   реплика %3d (блок %s) совпадение %.0f%%" % (n, blk, r * 100))
            report.append("       текст:   %s" % txt[:140])
            report.append("       слышно:  %s" % heard_n[:140])
    except Exception as e:
        report.append("7б) WHISPER ПО РЕПЛИКАМ: не посчитано (%s)" % e)


def main():
    video = sys.argv[1]
    report = ["МАТРОНА — ПРОВЕРКА ЦЕЛОГО: %s" % os.path.basename(video), ""]
    check_duration(video, report)
    report.append("")
    hush = hush_windows()
    report.append("HUSH-окна (абсолютные секунды фильма): " + ", ".join("%.1f+%.1f" % h for h in hush))
    check_silence(video, hush, report)
    report.append("")
    check_black(video, report)
    report.append("")
    check_loudness(video, report)
    report.append("")
    check_sync(video, report)
    report.append("")
    check_yo(report)
    report.append("")
    wav = os.path.join(HERE, "full.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    check_whisper(wav, report)
    report.append("")
    check_insert_volume(video, report)
    out = os.path.join(HERE, "check_report.txt")
    open(out, "w", encoding="utf-8").write("\n".join(report))
    print("\n".join(report)[:4000])
    print("\nОТЧЁТ:", out)


if __name__ == "__main__":
    main()
