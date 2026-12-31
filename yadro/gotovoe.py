#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОВЕРКА ГОТОВОГО ФИЛЬМА по файлу, до показа. Отчёт — out/gotovoe.txt, нарушения → код 1.
  python3 -m yadro.gotovoe [файл.mp4] [--slushat]     --slushat — ещё и сверить речь с текстом диктора (долго)"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys

import numpy as np

from yadro import kadr, proverki, risunok as C
from yadro.golos import norm
from yadro.kanal import K
from yadro.proekt import P

KONEC = 30.0        # последние секунды: титры и затемнение могут стоять
SR = 16000
YO = set("еще ее нее мое твое свое трех четырех черный черная черное черные идет придет пойдет найдет живет умрет нашел ушел пришел вошел "
         "ведет везет несет берет дает поет пьет вперед самолет вертолет полет счет отчет расчет зачет партнер актер режиссер шахтер "
         "ребенок теленок орел козел котел костер ковер лед мед легкий тяжелый зеленый желтый твердый темный теплый дешевый ученый "
         "пулемет перелет взлет объем прием подъем заем причем нем чье".split())


def ff(*args):
    r = subprocess.run([C.ffmpeg(), "-nostdin", "-hide_banner", *args], capture_output=True, text=True, errors="replace")
    if r.returncode: raise RuntimeError("ГОТОВОЕ: ffmpeg — %s" % r.stderr[-300:])
    return r.stderr


def metki():
    d = json.load(open(P.timing, encoding="utf-8"))
    return d["entries"] if isinstance(d, dict) else d


def tihie_okna(frames):
    """где тишина задумана: паузы дорожки и планы с пометкой tishina."""
    m = [e for e in metki() if "pause" in (e.get("kind"), e.get("type"))]
    return [(e["start"], e["end"]) for e in m] + [(float(f["t0"]), float(f["t1"])) for f in frames if f.get("tishina")]


def dlitelnosti(video):
    """{поток: секунды} — у видео и звука отдельно."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", video], capture_output=True, text=True, check=True)
    return {a.split(",")[0]: float(a.split(",")[1]) for a in r.stdout.split() if a.split(",")[1] != "N/A"}


def proverit_kartinku(video, dolzhno, bad):
    """чёрное и неподвижное — за один проход по файлу."""
    log = ff("-i", video, "-an", "-vf", "scale=640:-2,blackdetect=d=1.0:pix_th=0.10,freezedetect=n=-60dB:d=2", "-f", "null", "-")
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log):
        if float(a) < dolzhno - KONEC: bad.append("ЧЁРНОЕ: %.1f–%.1f с" % (float(a), float(b)))
    dl = re.findall(r"freeze_duration:\s*([\d.]+)", log)
    for i, a in enumerate(re.findall(r"freeze_start:\s*([\d.]+)", log)):
        if float(a) < dolzhno - KONEC: bad.append("СТОИТ КАДР: с %.1f с, %s с" % (float(a), dl[i] if i < len(dl) else "до конца"))


def proverit_zvuk(video, wav, frames, bad, otchet):
    log = ff("-i", video, "-vn", "-af", "silencedetect=noise=-50dB:d=2,ebur128=peak=true", "-f", "null", "-")
    okna = tihie_okna(frames); konec = max(float(f["t1"]) for f in frames)
    for a, b in zip(re.findall(r"silence_start: (-?[\d.]+)", log), re.findall(r"silence_end: ([\d.]+)", log) + ["1e9"]):
        a, b = float(a), min(float(b), konec)
        if a < konec - KONEC and not any(x - 0.5 <= a and b <= y + 0.5 for x, y in okna): bad.append("ТИШИНА: %.1f–%.1f с" % (a, b))
    itog = log[log.rindex("Summary:"):]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", itog).group(1)); cel = float(P.get("gromkost", K.PASPORT.get("lufs", -14)))
    otchet.append("громкость %.1f LUFS (цель %g), пик %s дБ" % (lufs, cel, re.search(r"Peak:\s+(-?[\d.]+)", itog).group(1)))
    if abs(lufs - cel) > 1.5: bad.append("ГРОМКОСТЬ: %.1f LUFS вместо %g" % (lufs, cel))
    ff("-y", "-i", video, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", wav)
    d = np.fromfile(wav, np.int16).astype(np.float32) / 32768

    def db(e):
        s = d[int(e["start"] * SR):int(e["end"] * SR)]
        return 10 * np.log10(float(np.mean(s ** 2)) + 1e-12) if len(s) else -120.0
    rech = [(e, "golos" in (e.get("kind"), e.get("type"))) for e in metki() if e.get("text") and e["end"] - e["start"] >= 0.5]
    dik = [db(e) for e, g in rech if not g]
    if not dik: return
    med = float(np.median(dik)); otchet.append("диктор: медиана %.1f дБ по %d репликам" % (med, len(dik)))
    for e, g in rech:
        if g and abs(db(e) - med) > 3: bad.append("ВРЕЗКА %s %+.1f дБ к диктору: %.1f с, %s" % (e.get("n"), db(e) - med, e["start"], (e.get("text") or "")[:50]))


def proverit_podpis(video, bad):
    """подпись ffmpeg (Lavf/Lavc/строка ffmpeg) в метаданных готового файла — брак: паспорт канала
    обязан был её снять и подставить свои строки (encoder/comment/title/handler_name)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", video], capture_output=True, text=True, check=True)
    hit = [ln.strip() for ln in r.stdout.splitlines() if re.search(r"(?i)\b(lavf|lavc|ffmpeg)\b", ln)]
    if hit: bad.append("ПОДПИСЬ FFMPEG В МЕТАДАННЫХ: %s" % "; ".join(hit[:5]))


def proverit_yo(frames, bad):
    """«е» вместо «ё» в надписях: общий список + слова, которые в тексте диктора стоят с «ё»."""
    slova = lambda s: re.findall(r"[а-яё]+", s.lower())
    dik = {w for e in metki() for w in slova(e.get("text") or "")}
    yo = YO | ({w.replace("ё", "е") for w in dik if "ё" in w} - {w for w in dik if "ё" not in w} - {"все"})
    for f in frames:
        for typ, t in proverki._ov_texts(f):
            hit = sorted(set(slova(t)) & yo)
            if hit: bad.append("БУКВА Ё: план %s (%s) — %s: %r" % (f["id"], typ, ", ".join(hit), t[:60]))


CHISLO = re.compile(r"(тысяч|миллион|миллиард|сто$|ста$|сот|двест|трист|четырест|пятьс|шестьс|семьс|восемьс|девятьс|сорок|девяност|перв|втор|трет|"
                    r"четверт|четыр|пят|шест|седьм|семь|сем|восьм|восем|девят|десят|один|одн|два|две|дву|три|тре|двадцат|тридцат)")


def poslushat(wav, bad, otchet):
    import whisper
    a = np.fromfile(wav, np.int16).astype(np.float32) / 32768; m = [e for e in metki() if e.get("text")]
    dik = [e for e in m if "golos" not in (e.get("kind"), e.get("type"))]
    for e in m:                                 # чужая речь из сверки убрана
        if e not in dik: a[int(e["start"] * SR):int(e["end"] * SR)] = 0
    r = whisper.transcribe(whisper.load_model("small", device="cpu"), a, language="ru", condition_on_previous_text=False, fp16=False)
    t = norm(" ".join(e["text"] for e in dik)).split(); h = norm(" ".join(s["text"] for s in r["segments"])).split()
    sm = difflib.SequenceMatcher(None, t, h, autojunk=False)
    otchet.append("речь: слов в тексте %d, услышано %d, совпало %.3f" % (len(t), len(h), sm.ratio()))
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "delete" and i2 - i1 >= 3: bad.append("НЕ СЛЫШНО: «%s»" % " ".join(t[i1:i2]))
        elif op == "replace" and any(re.search(r"\d", w) for w in h[j1:j2]) and 2 * sum(bool(CHISLO.match(w)) for w in t[i1:i2]) >= i2 - i1:
            continue                            # число: в тексте прописью, в расшифровке цифрами
        elif op == "replace" and i2 - i1 >= 3 and j2 - j1 < (i2 - i1) / 2: bad.append("НЕ СЛЫШНО: «%s», слышно «%s»" % (" ".join(t[i1:i2]), " ".join(h[j1:j2])))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video", nargs="?", default=os.path.join(P.out, "CELIKOM.mp4")); ap.add_argument("--slushat", action="store_true")
    a = ap.parse_args(); os.makedirs(P.out, exist_ok=True)
    frames = kadr.close_gaps(kadr.load()); dolzhno = max(float(f["t1"]) for f in frames); bad = []; otchet = []
    d = dlitelnosti(a.video); otchet.append("длина: видео %.2f, звук %.2f, по раскадровке %.2f с" % (d["video"], d["audio"], dolzhno))
    if abs(d["video"] - dolzhno) > 1.5: bad.append("ДЛИНА: %.2f с вместо %.2f" % (d["video"], dolzhno))
    if abs(d["video"] - d["audio"]) > 0.1: bad.append("РАССИНХРОН: видео %.2f, звук %.2f с" % (d["video"], d["audio"]))
    wav = os.path.join(P.out, "_16k.raw")
    proverit_kartinku(a.video, dolzhno, bad); proverit_zvuk(a.video, wav, frames, bad, otchet); proverit_yo(frames, bad)
    proverit_podpis(a.video, bad)
    if a.slushat: poslushat(wav, bad, otchet)
    os.remove(wav)
    t = "\n".join(["ГОТОВЫЙ ФИЛЬМ: %s" % ("%d замечаний" % len(bad) if bad else "чисто")] + otchet + ["  - " + b for b in bad])
    open(os.path.join(P.out, "gotovoe.txt"), "w", encoding="utf-8").write(t); print(t)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
