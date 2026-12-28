#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: ДУБЛИ + АВТООТБОР ПО УДАРЕНИЮ (его упрёк 28.12 «а ты сам проверить не мог?»; движок недетерминирован —
одна надпись ложится по-разному). Для каждой реплики из TAKE_SEGS делаем T дублей с пословными метками движка, вырезаем
слово на «лад…», меряем Praat'ом (parselmouth) высоту тона и длительность первой и второй половины слова: при верном
«ладьЯ» тон и длительность второго слога выше/длиннее. Лучший дубль → voice/clips/seg_NNN.mp3(+.srt); вырезки всех
дублей → voice/takes/word_segNNN_tK.wav; таблица → voice/takes/takes.txt. Калибровка — на эталонах proba_1 (лАдья) и proba_3 (ладьЯ)."""
import os, re, sys, json, glob, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import voice_gen as vg
import parselmouth
V = os.path.join(HERE, "voice"); SRC = os.path.join(V, "src"); CLIPS = os.path.join(V, "clips"); TK = os.path.join(V, "takes"); SR = 16000
TAKE_SEGS = [int(x) for x in os.environ.get("TAKE_SEGS", "3,9,13,14,15,16").split(",")]; T = int(os.environ.get("TAKES", "5"))
os.makedirs(TK, exist_ok=True); os.makedirs(CLIPS, exist_ok=True)

def srt_words(srt):
    out = []
    for blk in re.split(r"\n\s*\n", srt.strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", blk)
        if not m: continue
        g = [int(x) for x in m.groups()]; s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000; e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        txt = blk[m.end():].strip().replace("\n", " "); out.append((s, e, txt))
    return out

def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def measure(a):
    """score > 0 — ударение на втором слоге (ладьЯ): тон и длительность второй половины выше"""
    snd = parselmouth.Sound(a.astype(np.float64), SR); pitch = snd.to_pitch(time_step=0.005, pitch_floor=60, pitch_ceiling=400)
    f0 = pitch.selected_array["frequency"]; f0[f0 == 0] = np.nan; n = len(f0); half = int(n * 0.45)
    inten = snd.to_intensity(time_step=0.005).values[0]; m = len(inten); hi = int(m * 0.45)
    f1, f2 = np.nanmean(f0[:half]) if half else np.nan, np.nanmean(f0[half:]) if n - half else np.nan
    i1, i2 = np.mean(inten[:hi]) if hi else 0, np.mean(inten[hi:]) if m - hi else 0
    v1 = np.sum(~np.isnan(f0[:half])); v2 = np.sum(~np.isnan(f0[half:]))  # озвонченность = длина гласных
    f_rel = (f2 - f1) / max(1e-6, np.nanmean(f0)) if not (np.isnan(f1) or np.isnan(f2)) else 0.0
    v_rel = (v2 - v1) / max(1, v1 + v2); i_rel = (i2 - i1) / 60.0
    return dict(score=round(float(2 * f_rel + v_rel + i_rel), 3), f1=round(float(f1), 0) if not np.isnan(f1) else 0, f2=round(float(f2), 0) if not np.isnan(f2) else 0, v1=int(v1), v2=int(v2), i1=round(float(i1), 0), i2=round(float(i2), 0), dur=round(len(a) / SR, 2))

def cut_word(mp3, srt_text, out_wav, whisper_model=None):
    a = load(mp3); ws = [w for w in srt_words(srt_text) if re.search(r"лад", w[2].lower())]
    if not ws and whisper_model is not None:
        r = whisper_model.transcribe(mp3, language="ru", word_timestamps=True, fp16=False)
        ws = [(w["start"], w["end"], w["word"]) for sg in r["segments"] for w in sg.get("words", []) if "лад" in w["word"].lower()]
    if not ws: return None
    s, e, _ = ws[0]; cut = a[int(max(0, s - 0.03) * SR):int((e + 0.03) * SR)]
    pad = np.zeros(int(0.12 * SR), np.float32)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", out_wav], input=np.concatenate([pad, cut, pad]).tobytes(), check=True)
    return cut

def main():
    segs = {s["n"]: s for s in json.load(open(os.path.join(SRC, "segments.json"), encoding="utf-8"))}
    tpls = {t["name"]: t["id"] for t in vg.req("GET", "/api/v1/client/templates")}; tpl = tpls["ПЛАНЕТА"]
    lines = []; wm = None
    # калибровка на эталонах (режем Whisper'ом — у них метки по фразам)
    import whisper; wm = whisper.load_model("small")
    for ref, lab in (("proba_1.mp3", "ЭТАЛОН НЕВЕРНО лАдья"), ("proba_3.mp3", "ЭТАЛОН ВЕРНО ладьЯ")):
        p = os.path.join(V, "proba", ref)
        if os.path.exists(p):
            c = cut_word(p, "", os.path.join(TK, "word_%s.wav" % ref[:-4]), wm)
            if c is not None: lines.append("%-24s %s" % (lab, measure(c)))
    vg.CLIPS = TK
    for n in TAKE_SEGS:
        text = segs[n]["text"]; best = None
        for k in range(1, T + 1):
            i, msg = vg.one(1000 * n + k, text, tpl, force=True); mp3 = os.path.join(TK, "seg_%03d.mp3" % (1000 * n + k))
            if not os.path.exists(mp3): lines.append("seg %d дубль %d: %s" % (n, k, msg)); continue
            srt = open(mp3[:-4] + ".srt", encoding="utf-8", errors="replace").read()
            c = cut_word(mp3, srt, os.path.join(TK, "word_seg%03d_t%d.wav" % (n, k)), wm)
            if c is None: lines.append("seg %d дубль %d: слово не найдено" % (n, k)); continue
            f = measure(c); lines.append("seg %3d дубль %d: %s" % (n, k, f))
            if best is None or f["score"] > best[0]: best = (f["score"], k, mp3)
        if best:
            sc, k, mp3 = best; lines.append("seg %3d → ВЫБРАН дубль %d (score %.3f)" % (n, k, sc))
            for ext in (".mp3", ".srt"):
                os.replace(mp3[:-4] + ext, os.path.join(CLIPS, "seg_%03d" % n + ext))
            os.replace(os.path.join(TK, "word_seg%03d_t%d.wav" % (n, k)), os.path.join(TK, "WORD_seg%03d_VYBRAN.wav" % n))
    for p in glob.glob(os.path.join(TK, "seg_*.mp3")) + glob.glob(os.path.join(TK, "seg_*.srt")): os.remove(p)
    open(os.path.join(TK, "takes.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))
if __name__ == "__main__": main()
