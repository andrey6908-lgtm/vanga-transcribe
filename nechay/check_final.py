#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — машинная проверка ЦЕЛОГО файла фильма (по образцу avel/check_final.py, задание 26.12).
Запускается только в облаке (nechay_check.yml), локально НЕ запускать (whisper + ffmpeg на полный
файл ~23 мин — тяжёлое). Вход: путь к собранному full.mp4 (воркфлоу сам качает части из релиза nechay
и делает `cat` до запуска, плюс timeline.json/words.json/voice.mp3 из релиза nechay-voice в voice/).
Выход: check_report.txt рядом с видео — одним файлом все проверки, плюс лист кадров раз в 5 с.

Отличия от Авеля (у Нечая, в отличие от Авеля, в timeline.json ЕСТЬ записи type=pause/титр — заложенные
паузы под цитаты, и type=nechay — врезки настоящего голоса Нечая из архивных плёнок, подмешанные в
готовый звук рядом с голосом ПЛАНЕТЫ):
 1) длительность против voice/voice.mp3 (+ хвост титров CREDITS_TAIL_S) — расхождение > 1,5 с — ошибка
 2) тишина дольше 2 с (ffmpeg silencedetect -50dB), КРОМЕ HUSH-окон (как у Авеля, п. hush_windows())
    И КРОМЕ окон type=pause/титр из timeline.json (заложенные тихие титры-цитаты)
 3) чёрные кадры дольше 1,0 с (blackdetect), КРОМЕ финального затемнения (последние ~30 с)
 4) неподвижный кадр дольше 2,0 с (ffmpeg freezedetect — одинаковые соседние кадры), КРОМЕ финального
    затемнения (последние ~30 с, тот же фрагмент, что и п.3)
 5) громкость целиком: ebur128/loudnorm (integrated LUFS) — цель ~-16,5 LUFS, как у прежних фильмов линии
 6) громкость ВРЕЗОК ГОЛОСА НЕЧАЯ (type=nechay в timeline.json): RMS каждой врезки против медианы RMS
    реплик ПЛАНЕТЫ (type=planeta) — расхождение > ±3 дБ — ошибка (врезка потерялась/перекрыта музыкой или,
    наоборот, торчит громче диктора)
 7) рассинхрон: длительность видеопотока против аудиопотока (ffprobe по отдельности)
 8) буква «ё»: grep по render_k*.py на слова, где вместо «ё» написано «е» (у Нечая нет credits.py —
    титры CR()/CTA() собираются прямо внутри render_k10.py, туда же смотрит grep)
 9) Whisper (small — фильм ~23 мин, раннер без GPU, модель не больше small) по звуку готового файла —
    сверка с полным текстом диктора (voice/src/tekst.txt, только реплики ПЛАНЕТЫ — украинские врезки
    голоса Нечая туда не входят и намеренно не сверяются)
"""
import glob
import json
import math
import os
import re
import subprocess
import sys
import wave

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


def load_timeline():
    return json.load(open(os.path.join(HERE, "voice", "timeline.json"), encoding="utf-8"))


def hush_windows(tl):
    """абсолютные (секунда, длительность) окна тишины по всему фильму:
    1) HUSH, заложенный в render_k1..10 (через последовательный импорт — каждый пишет Kn.HUSH и зовёт
       plan.init(), общий модуль kino читаем сразу после импорта каждого куска, пока T0/HUSH ещё его,
       как у Авеля);
    2) окна type=pause/титр прямо из timeline.json (цитаты-титры без голоса — у Авеля таких записей нет,
       у Нечая — есть)."""
    import plan
    import kino
    out = []
    for k in range(1, 11):
        kino.HUSH = []   # сбросить перед импортом — иначе HUSH предыдущего куска читается повторно
        mod_name = "render_k%d" % k
        sys.modules.pop(mod_name, None)
        m = __import__(mod_name)
        t0, _ = plan.bounds(k)
        for h0, hd in getattr(m.Kn, "HUSH", []):
            out.append((t0 + h0, hd))
    for e in tl:
        if e.get("type") in ("pause", "титр"):
            out.append((e["start"], max(0.0, e["end"] - e["start"])))
    return out


CREDITS_TAIL_S = 25.0   # nechay/plan.py: CREDITS_DUR = 25.0 — K10 держит титры после конца voice.mp3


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
    report.append("2) ТИШИНА > 2 с (вне HUSH-окон и пауз-титров): %d случаев из %d найденных ffmpeg'ом" %
                   (len(bad), len(starts)))
    for start, end, dur in bad:
        report.append("   %8.2f - %8.2f (%.2f с)" % (start, end, dur))


def check_black(video, report):
    tail_start = duration_of(video) - 30.0  # финальное затемнение K10 — не считаем браком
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


def check_freeze(video, report):
    tail_start = duration_of(video) - 30.0  # то же финальное затемнение — застывший чёрный кадр не брак
    r = ff(["ffmpeg", "-i", video, "-vf", "freezedetect=n=-60dB:d=2", "-f", "null", "-"])
    err = r.stderr
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", err)]
    durs = [float(x) for x in re.findall(r"freeze_duration:\s*([\d.]+)", err)]
    bad = [(s, d) for s, d in zip(starts, durs) if s < tail_start]
    report.append("4) НЕПОДВИЖНЫЙ КАДР > 2,0 с (одинаковые соседние кадры, кроме финального затемнения): "
                   "%d случаев" % len(bad))
    for s, d in bad:
        report.append("   %8.2f  (%.2f с)" % (s, d))


def check_loudness(video, report):
    r = ff(["ffmpeg", "-i", video, "-af", "loudnorm=print_format=summary", "-f", "null", "-"])
    out = [l.strip() for l in r.stderr.splitlines() if re.search(r"Input (Integrated|True Peak|LRA)", l)]
    report.append("5) ГРОМКОСТЬ ЦЕЛИКОМ (цель ~-16,5 LUFS integrated, как у прежних фильмов линии):")
    report += ["   " + l for l in out]


def _rms_db(samples):
    if samples.size == 0:
        return None
    import numpy as np
    rms = math.sqrt(float(np.mean(samples.astype(np.float64) ** 2)))
    if rms <= 0:
        return -120.0
    return 20 * math.log10(rms / 32768.0)


def check_nechay_insert_volume(wav, tl, report):
    """RMS врезок настоящего голоса Нечая (type=nechay) против медианы RMS реплик диктора (type=planeta),
    по тем же секундам готового звука (wav — полный файл, 16 кГц моно, тот же, что идёт в Whisper)."""
    import numpy as np
    report.append("6) ГРОМКОСТЬ ВРЕЗОК ГОЛОСА НЕЧАЯ (RMS, type=nechay) против диктора (±3 дБ):")
    try:
        wf = wave.open(wav, "rb")
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
        data = np.frombuffer(raw, dtype=np.int16)
    except Exception as exc:
        report.append("   не удалось прочитать wav: %s" % exc)
        return

    def seg_db(e):
        i0 = max(0, int(e["start"] * sr))
        i1 = min(len(data), int(e["end"] * sr))
        return _rms_db(data[i0:i1]) if i1 > i0 else None

    plan_db = [d for d in (seg_db(e) for e in tl if e.get("type") == "planeta" and e.get("dur", 0) >= 0.5)
               if d is not None]
    if not plan_db:
        report.append("   нет реплик диктора (type=planeta) для базовой громкости — проверка пропущена")
        return
    base = sorted(plan_db)[len(plan_db) // 2]
    report.append("   медиана диктора: %.1f дБFS по %d репликам" % (base, len(plan_db)))
    nech = [e for e in tl if e.get("type") == "nechay"]
    bad = 0
    for e in nech:
        db = seg_db(e)
        if db is None:
            report.append("   n%-4s %7.2f-%7.2f с  нет сигнала  ОШИБКА" % (e["n"], e["start"], e["end"]))
            bad += 1
            continue
        diff = db - base
        flag = "ОШИБКА (> ±3 дБ)" if abs(diff) > 3.0 else "ок"
        if flag.startswith("ОШИБКА"):
            bad += 1
        report.append("   n%-4s %7.2f-%7.2f с  %6.1f дБFS  разница %+5.1f дБ  %-18s «%s»" %
                       (e["n"], e["start"], e["end"], db, diff, flag, e.get("text", "")[:50]))
    report.append("   итог: %d из %d врезок вне ±3 дБ" % (bad, len(nech)))


def check_sync(video, report):
    vd = float(probe(video, "stream=duration").split("\n")[0] or 0)
    ad_lines = probe(video, "stream=duration").split("\n")
    report.append("7) РАССИНХРОН (потоки video/audio): %s" % " / ".join(ad_lines))


YO_WORDS = ["ещ", "трех", "четырех", "черн", "идет", "придет", "живет", "проживет", "умрет",
            "нашел", "ушел", "пришел", "ведет", "везет", "несет", "берет", "дает", "поет",
            "пьет", "льет", "вскрыл", "вперед", "разделся"]


def check_yo(report):
    bad = []
    for f in sorted(glob.glob(os.path.join(HERE, "render_k*.py"))):
        for i, line in enumerate(open(f, encoding="utf-8"), 1):
            low = line.lower()
            for w in YO_WORDS:
                if w in low and "ё" not in low[max(0, low.find(w) - 2):low.find(w) + len(w) + 2]:
                    bad.append("%s:%d: %s (%s)" % (os.path.basename(f), i, line.strip()[:90], w))
    report.append("8) БУКВА «Ё»: %d подозрительных мест" % len(bad))
    report += ["   " + b for b in bad]


def check_whisper(wav, report):
    import whisper
    import difflib
    model = whisper.load_model("small", device="cpu")   # его слово: не больше small (без GPU, фильм ~23 мин)
    result = whisper.transcribe(model, wav, language="ru", condition_on_previous_text=False)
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
    report.append("9) WHISPER (small): слов в тексте диктора %d, услышано %d, ratio %.3f, расхождений %d, "
                   "пропусков >=3 слов: %d" % (len(tw), len(ww), ratio, len(bad), len(dropped)))
    for b in dropped[:60]:
        report.append("   %s | текст: %s | слышно: %s" % b)


def main():
    video = sys.argv[1]
    report = ["НЕЧАЙ — ПРОВЕРКА ЦЕЛОГО: %s" % os.path.basename(video), ""]
    check_duration(video, report)
    report.append("")
    tl = load_timeline()
    hush = hush_windows(tl)
    report.append("HUSH-окна/паузы-титры (абсолютные секунды фильма): " +
                   ", ".join("%.1f+%.1f" % h for h in hush))
    check_silence(video, hush, report)
    report.append("")
    check_black(video, report)
    report.append("")
    check_freeze(video, report)
    report.append("")
    check_loudness(video, report)
    report.append("")
    wav = os.path.join(HERE, "full.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav],
                        check=True)
    check_nechay_insert_volume(wav, tl, report)
    report.append("")
    check_sync(video, report)
    report.append("")
    check_yo(report)
    report.append("")
    check_whisper(wav, report)
    out = os.path.join(HERE, "check_report.txt")
    open(out, "w", encoding="utf-8").write("\n".join(report))
    print("\n".join(report)[:4000])
    print("\nОТЧЁТ:", out)


if __name__ == "__main__":
    main()
