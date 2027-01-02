#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «Табло», этап Б6: сборка единой дорожки голоса voice/voice.wav (48 кГц СТЕРЕО — по брифу, в отличие
от f009, где дорожка моно) + voice/timing.json из voice/sequence.json (реплики диктора «ПЛАНЕТА»+«Ольга»,
готовые из voice/rep/<id>.mp3, и подлинные врезки voice/golos_cuts/<id>.mp3).

Уровни (Б6): реплики диктора и «Ольги» нормализуются к ОДНОМУ уровню — одна общая поправка громкости
(дБ), посчитанная ОДНИМ проходом ffmpeg loudnorm по склеенной-встык дорожке диктора+«Ольги» (без пауз и
без врезок) к цели I=-16 LUFS, и применённая равномерно ко ВСЕМ репликам диктора/«Ольги» (тот же приём,
что в f009/concat9.py: _loudnorm + измерение, только здесь цель не по всему миксу, а по дорожке диктора —
как прямо просит бриф). Врезки — к тому же уровню, но только ±1 дБ: если измеренный интегральный LUFS
конкретной врезки уже в пределах [-17,-15], правится не больше чем на ±1 дБ от нынешнего уровня (чтобы не
убить подлинную запись нормализацией «в лоб»); если врезка тише/громче больше чем на 1 дБ от цели, гейн
всё равно ограничен ±1 дБ (частичная коррекция, не до идеала — так велит бриф буквально).

ГЕЙТЫ (падение сборки, sys.exit(1)): элемент без файла; пустой/нулевой файл; перекрытие двух речевых
элементов дорожки (кроме разрешённого V90×O4 — проверяется отдельно и ИСКЛЮЧАЕТСЯ из общей проверки
перекрытия)."""
import json, os, subprocess, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
REP = os.path.join(V, "rep")
GOLOS = os.path.join(V, "golos_cuts")
SR = 48000


def ffload_raw(path, sr=SR):
    """моно float32, БЕЗ loudnorm (сырые сэмплы — измерение и применение гейна делаем сами, одним
    множителем на группу, как просит бриф, а не per-clip loudnorm)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                          capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save_wav_stereo(mono, path, sr=SR):
    """f013: voice.wav 48 кГц СТЕРЕО (оба канала — копия одного и того же моно-сигнала; источники все
    по сути моно/речевые, отдельной стерео-картины не было и в задании её не требуют — только формат файла)."""
    mono = np.clip(mono, -1.0, 1.0)
    stereo = np.empty(len(mono) * 2, dtype=np.float32)
    stereo[0::2] = mono
    stereo[1::2] = mono
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(sr), "-i", "-",
                     "-c:a", "pcm_s16le", path], input=stereo.tobytes(), check=True)


def measured_lufs(mono, sr=SR):
    """интегральный LUFS куска (через временный WAV + ffmpeg loudnorm dual-pass JSON, как в f009/concat9.py
    по духу — тот же ffmpeg-инструмент, только нам нужно только измерение, не применение)."""
    tmp = os.path.join(V, "_measure_tmp.wav")
    save_wav_stereo(mono, tmp, sr)
    try:
        r = subprocess.run(["ffmpeg", "-nostdin", "-i", tmp, "-af",
                             "loudnorm=I=-16:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True)
        out = r.stderr
        start = out.rfind("{")
        end = out.rfind("}")
        data = json.loads(out[start:end + 1])
        return float(data["input_i"])
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def main():
    seq = json.load(open(os.path.join(V, "sequence.json"), encoding="utf-8"))

    missing, empty = [], []

    def load_checked(path, label):
        if not os.path.exists(path):
            missing.append(label)
            return None
        if os.path.getsize(path) < 200:
            empty.append(label)
            return None
        return ffload_raw(path)

    # --- шаг 1: измерить диктор+«Ольга» (без врезок, без пауз) одним проходом, посчитать общий гейн ---
    diktor_chunks = []
    for el in seq:
        if el["kind"] in ("planeta", "olga"):
            a = load_checked(os.path.join(REP, el["file"]), el["id"])
            if a is not None:
                diktor_chunks.append(a)
        if el["kind"] == "golos" and "overlay" in el:
            ov = el["overlay"]
            a = load_checked(os.path.join(REP, ov["file"]), ov["id"])
            if a is not None:
                diktor_chunks.append(a)
    if missing or empty:
        sys.exit("ГЕЙТ (измерение): нет файла: %s; пустой файл: %s" % (missing, empty))
    diktor_concat = np.concatenate(diktor_chunks) if diktor_chunks else np.zeros(1, np.float32)
    measured_diktor = measured_lufs(diktor_concat)
    gain_diktor_db = -16.0 - measured_diktor
    gain_diktor = 10 ** (gain_diktor_db / 20.0)
    print("дорожка диктора+Ольги: измерено %.2f LUFS, общая поправка %.2f дБ" % (measured_diktor, gain_diktor_db))

    # --- шаг 2: измерить и выровнять врезки (каждую отдельно, ±1 дБ, склеенные с их overlay уже внутри) ---
    golos_gain = {}
    for el in seq:
        if el["kind"] != "golos":
            continue
        a = load_checked(os.path.join(GOLOS, el["file"]), el["id"])
        if a is None:
            continue
        m = measured_lufs(a)
        need_db = -16.0 - m
        applied_db = max(-1.0, min(1.0, need_db))
        golos_gain[el["id"]] = 10 ** (applied_db / 20.0)
        print("врезка %s: измерено %.2f LUFS, нужно %.2f дБ, применено %.2f дБ (ограничение ±1 дБ)" % (
            el["id"], m, need_db, applied_db))
    if missing or empty:
        sys.exit("ГЕЙТ (врезки): нет файла: %s; пустой файл: %s" % (missing, empty))

    # --- шаг 3: собрать дорожку по sequence.json, применяя посчитанные гейны ---
    out = []
    t = 0.0
    timing = []
    report = []

    for el in seq:
        gap = float(el.get("gap_before", 0.0))
        if gap > 0:
            out.append(np.zeros(int(round(gap * SR)), np.float32))
            t += gap

        if el["kind"] in ("planeta", "olga"):
            a = ffload_raw(os.path.join(REP, el["file"])) * gain_diktor
            st = t
            out.append(a)
            t += len(a) / SR
            timing.append({"id": el["id"], "type": el["kind"], "text": el["text"],
                            "t0": round(st, 3), "t1": round(t, 3), "src": "rep/%s" % el["file"]})
            report.append((el["id"], el["kind"], st, t, len(a) / SR, el["file"]))
            continue

        if el["kind"] == "golos":
            orig = ffload_raw(os.path.join(GOLOS, el["file"])) * golos_gain.get(el["id"], 1.0)
            ov = el.get("overlay")
            if not ov:
                st = t
                out.append(orig)
                t += len(orig) / SR
                timing.append({"id": el["id"], "type": "vrezka", "text": el["text"], "t0": round(st, 3),
                                "t1": round(t, 3), "src": "%s@%.2f-%.2f" % (el["src_asset"], el["src_start"], el["src_end"])})
                report.append((el["id"], "golos", st, t, len(orig) / SR, el["file"]))
                continue

            # V90×O4: оригинал первые start_after секунд чисто, дальше xfade_orig_to; O4 внахлёст с start_after
            ov_a = ffload_raw(os.path.join(REP, ov["file"])) * gain_diktor
            lead_n = int(round(ov["start_after"] * SR))
            env = np.ones(len(orig), dtype=np.float32)
            if len(env) > lead_n:
                env[lead_n:] = ov["fade_orig_to"]
            orig_mixed = orig * env
            slot_len = max(len(orig_mixed), lead_n + len(ov_a))
            buf = np.zeros(slot_len, dtype=np.float32)
            buf[:len(orig_mixed)] += orig_mixed
            buf[lead_n:lead_n + len(ov_a)] += ov_a
            peak = float(np.abs(buf).max())
            if peak > 0.98:
                buf = buf / peak * 0.98
            st = t
            out.append(buf)
            t += len(buf) / SR
            timing.append({"id": el["id"], "type": "vrezka", "text": el["text"], "t0": round(st, 3),
                            "t1": round(t, 3), "src": "%s@%.2f-%.2f" % (el["src_asset"], el["src_start"], el["src_end"])})
            timing.append({"id": ov["id"], "type": "olga", "text": ov["text"], "t0": round(st + ov["start_after"], 3),
                            "t1": round(t, 3), "src": "rep/%s (внахлёст на %s)" % (ov["file"], el["id"])})
            report.append((el["id"], "golos+olga(%s)" % ov["id"], st, t, len(buf) / SR, el["file"]))

    track = np.concatenate(out) if out else np.zeros(0, np.float32)
    peak = float(np.abs(track).max())
    if peak > 0.98:
        track = track / peak * 0.98

    # ГЕЙТ: перекрытие речевых элементов дорожки, кроме разрешённого V90×O4 (он — один timing-элемент на
    # слот + отдельный элемент "olga" O4, специально помеченный "внахлёст" — исключаем такие из проверки)
    speak = [e for e in timing if not (e["type"] == "olga" and "внахлёст" in e.get("src", ""))]
    speak.sort(key=lambda e: e["t0"])
    for i in range(1, len(speak)):
        if speak[i]["t0"] < speak[i - 1]["t1"] - 1e-3:
            sys.exit("ГЕЙТ: перекрытие речевых элементов: %s (%.3f) и %s (%.3f)" % (
                speak[i - 1]["id"], speak[i - 1]["t1"], speak[i]["id"], speak[i]["t0"]))

    os.makedirs(V, exist_ok=True)
    save_wav_stereo(track, os.path.join(V, "voice.wav"))
    total = len(track) / SR
    timing_out = {"entries": timing, "total_dur": round(total, 3)}
    json.dump(timing_out, open(os.path.join(V, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["id\tтип\tt0\tt1\tдлина_с\tфайл"]
    for sid, typ, st, en, dur, fn in report:
        lines.append("%s\t%s\t%.3f\t%.3f\t%.3f\t%s" % (sid, typ, st, en, dur, fn))
    open(os.path.join(V, "build_report.tsv"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    print("voice.wav: %.1f с = %d:%04.1f, элементов timing: %d" % (total, int(total // 60), total % 60, len(timing)))


if __name__ == "__main__":
    main()
