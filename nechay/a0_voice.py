#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
НЕЧАЙ — А0: кто говорит список богатств и фразу про рубеж 2012 года —
корреспондент или сам Нечай. Сравнение тона/тембра librosa (pyin F0, MFCC)
между известными репликами Нечая, известными репликами корреспондента и
спорными отрезками. Копии: V001, V004, V011.

Запускается в GitHub Actions (nechay_a0.yml). На ПК пользователя не запускать.
"""
import glob
import json
import os
import subprocess
import sys

import librosa
import numpy as np

AUDIO_DIR = "nechay/audio_raw"
CUT_DIR = "nechay/audio_cut"
RESULT_PATH = "nechay/results/A0_golos.txt"

# Секунды найдены по сырым расшифровкам с таймкодами (raspoznavaniya_3,
# V001_FULL_sklejeno_part13of13.txt, V004_forensics.txt, V011_forensics.txt).
# NEC_* — заведомо реплики Нечая (длинные развёрнутые ответы, не вопросы).
# COR_* — заведомо реплики корреспондента (короткие вопросы).
# DISPUTED — спорные отрезки: список богатств и фраза о рубеже 2012 года.
SEGMENTS = {
    "V001": {
        "prefix": "V001",
        "NEC_A_razdel": (5810.98, 5827.98),   # "Половина...панування таке"
        "NEC_B_tretinka": (5899.98, 5908.98),  # "Третінка. Двічі в парі..."
        "NEC_C_beda": (5908.98, 5927.98),      # "Обов'язково. Нічого так не вчить..."
        "COR_A_tilky": (5803.98, 5805.98),     # "Це тільки Україна?"
        "COR_B_rozkolytsya": (5827.98, 5831.98),  # "А що ви вважаєте, що розколиться Україна?"
        "COR_C_ne_znayete": (5881.98, 5883.98),   # "Ви про це нічого не знаєте?"
        "DISPUTED_bogatstva": (5853.98, 5864.98),  # список богатств
        "DISPUTED_2012": (5870.98, 5881.98),       # рубеж 2012
    },
    "V004": {
        "prefix": "V004",
        "NEC_A_razdel": (1761.0, 1779.0),
        "NEC_B_tretinka": (1852.0, 1856.0),
        "NEC_C_beda": (1860.0, 1879.0),
        "COR_A_tilky": (1755.0, 1757.0),
        "COR_B_rozkolytsya": (1780.0, 1782.0),
        "COR_C_ne_znayete": (1833.0, 1835.0),
        "DISPUTED_bogatstva": (1804.0, 1814.0),
        "DISPUTED_2012": (1824.0, 1833.0),
    },
    "V011": {
        "prefix": "V011",
        "NEC_A_razdel": (188.78, 206.30),
        "NEC_B_tretinka": (279.36, 283.36),
        "NEC_C_beda": (287.36, 306.36),
        "COR_A_tilky": (182.68, 183.82),
        "COR_B_rozkolytsya": (207.60, 209.82),
        "COR_C_ne_znayete": (259.46, 261.46),
        "DISPUTED_bogatstva": (230.92, 242.46),
        "DISPUTED_2012": (249.46, 259.46),
    },
}


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def find_source(prefix):
    cands = sorted(glob.glob(os.path.join(AUDIO_DIR, prefix + "*.mp3")))
    if not cands:
        return None
    return cands[0]


def cut_segment(src, start, end, out_path):
    dur = max(0.3, end - start)
    run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", src,
        "-ar", "16000", "-ac", "1", out_path,
    ])


def analyze(wav_path):
    y, sr = librosa.load(wav_path, sr=16000, mono=True)
    if y.size < sr * 0.2:
        return None
    f0, voiced_flag, _ = librosa.pyin(
        y, fmin=librosa.note_to_hz("C2"), fmax=librosa.note_to_hz("C6"), sr=sr
    )
    voiced = f0[~np.isnan(f0)] if f0 is not None else np.array([])
    f0_mean = float(np.mean(voiced)) if voiced.size else float("nan")
    f0_median = float(np.median(voiced)) if voiced.size else float("nan")
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
    mfcc_mean = mfcc.mean(axis=1)
    return {
        "f0_mean": f0_mean,
        "f0_median": f0_median,
        "voiced_frac": float(voiced.size) / float(f0.size) if f0 is not None and f0.size else 0.0,
        "mfcc_mean": mfcc_mean.tolist(),
        "dur_s": float(y.size) / sr,
    }


def cos_dist(a, b):
    a = np.array(a)
    b = np.array(b)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 1.0
    return 1.0 - float(np.dot(a, b) / (na * nb))


def classify_copy(copy_name, seg_times):
    src = find_source(seg_times["prefix"])
    report_lines = []
    if src is None:
        report_lines.append(f"{copy_name}: файл не найден в релизе (ожидался префикс {seg_times['prefix']}) — копия ПРОПУЩЕНА")
        return report_lines, None

    os.makedirs(CUT_DIR, exist_ok=True)
    feats = {}
    for name, val in seg_times.items():
        if name == "prefix":
            continue
        st, en = val
        out_wav = os.path.join(CUT_DIR, f"{copy_name}_{name}.wav")
        cut_segment(src, st, en, out_wav)
        feats[name] = analyze(out_wav)

    nec_names = [k for k in feats if k.startswith("NEC_")]
    cor_names = [k for k in feats if k.startswith("COR_")]
    dis_names = [k for k in feats if k.startswith("DISPUTED_")]

    nec_ok = [n for n in nec_names if feats[n] is not None]
    cor_ok = [n for n in cor_names if feats[n] is not None]
    if len(nec_ok) < 2 or len(cor_ok) < 2:
        report_lines.append(f"{copy_name}: недостаточно чистых опорных реплик (Нечай {len(nec_ok)}/3, корреспондент {len(cor_ok)}/3) — копия НЕ ОПРЕДЕЛЯЕТСЯ")
        return report_lines, None

    nec_centroid = np.mean([feats[n]["mfcc_mean"] for n in nec_ok], axis=0)
    cor_centroid = np.mean([feats[n]["mfcc_mean"] for n in cor_ok], axis=0)
    nec_f0 = np.median([feats[n]["f0_median"] for n in nec_ok if not np.isnan(feats[n]["f0_median"])])
    cor_f0 = np.median([feats[n]["f0_median"] for n in cor_ok if not np.isnan(feats[n]["f0_median"])])

    report_lines.append(f"{copy_name}: опора Нечай F0_median~{nec_f0:.1f}Гц ({len(nec_ok)} реплик), корреспондент F0_median~{cor_f0:.1f}Гц ({len(cor_ok)} реплик)")

    verdicts = {}
    for d in dis_names:
        f = feats[d]
        if f is None or np.isnan(f["f0_median"]):
            verdicts[d] = "не определяется (пустой/нечистый отрезок)"
            report_lines.append(f"  {d}: пустой или нечистый отрезок звука — не определяется")
            continue
        d_mfcc = cos_dist(f["mfcc_mean"], nec_centroid) - cos_dist(f["mfcc_mean"], cor_centroid)
        mfcc_say = "Нечай" if d_mfcc < 0 else "корреспондент"
        f0_say = "Нечай" if abs(f["f0_median"] - nec_f0) < abs(f["f0_median"] - cor_f0) else "корреспондент"
        if mfcc_say == f0_say:
            verdict = mfcc_say
        else:
            verdict = "не определяется"
        verdicts[d] = verdict
        report_lines.append(
            f"  {d}: F0_median={f['f0_median']:.1f}Гц (ближе к {f0_say}), MFCC-расстояние говорит за {mfcc_say} → {verdict}"
        )

    vals = set(verdicts.values())
    if len(vals) == 1:
        copy_verdict = vals.pop()
    else:
        copy_verdict = "не определяется (спорные отрезки разошлись между собой)"
    report_lines.append(f"{copy_name} ИТОГ: {copy_verdict}")
    return report_lines, copy_verdict


def main():
    os.makedirs(os.path.dirname(RESULT_PATH), exist_ok=True)
    all_lines = [
        "НЕЧАЙ — А0: кто говорит список богатств и фразу про рубеж 2012 (librosa F0+MFCC)",
        "Метод: pyin F0 (среднее/медиана по озвученным кадрам) + MFCC(13), центроиды двух говорящих",
        "по трём известным репликам каждого, спорные отрезки классифицируются расстоянием до центроидов.",
        "",
    ]
    copy_verdicts = {}
    for copy_name, seg_times in SEGMENTS.items():
        lines, verdict = classify_copy(copy_name, seg_times)
        all_lines.extend(lines)
        all_lines.append("")
        if verdict is not None:
            copy_verdicts[copy_name] = verdict

    nechay_count = sum(1 for v in copy_verdicts.values() if v == "Нечай")
    corr_count = sum(1 for v in copy_verdicts.values() if v == "корреспондент")

    all_lines.append("=" * 40)
    all_lines.append("ОБЩИЙ ИТОГ ПО КОПИЯМ:")
    for c, v in copy_verdicts.items():
        all_lines.append(f"  {c}: {v}")
    if nechay_count >= 2:
        all_lines.append("ОБЩИЙ ВЫВОД: Нечай — подтверждено минимум двумя копиями (по правилу задания — строка Андрею).")
    elif corr_count >= 2:
        all_lines.append("ОБЩИЙ ВЫВОД: корреспондент — подтверждено минимум двумя копиями.")
    else:
        all_lines.append("ОБЩИЙ ВЫВОД: не определяется уверенно — пометка «вероятно», метод не даёт согласия двух копий.")

    text = "\n".join(all_lines)
    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    sys.exit(main())
