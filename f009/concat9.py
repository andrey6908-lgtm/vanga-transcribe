#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт» — склейка K1…Kn в целое + МУЗЫКА В СКЛЕЙКЕ (задание 29.12, «пятый круг»):
вся музыкальная дорожка фильма строится ОДИН РАЗ, на всю длину (voice.wav + 7,1с хвоста титров), по
f009/voice/music_plan.json — а не по кускам, как раньше. Перед склейкой видео — гейты на всю
раскадровку (повтор элементов — только по целому); проверка длины целого = длине voice.wav.

Схема по слову режиссёра: music_vol=0,08 (~ -22дБ к голосу -16 LUFS), duck_vol=0,04 (~ -28дБ) под
подлинными врезками (kind=golos в timing.json), переход дакинга 0,3с, кроссфейд блоков 1,0с (кроме
ОБРЫВ), петля короткого трека — кроссфейд 2,0с. Финал — loudnorm в -16 LUFS / -1 dBTP.
"""
import os, sys, math, json, wave, subprocess, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot9 as S
import core as C
import gates9

VOICE_DIR = os.path.join(HERE, "voice")
MUSIC_DIR = os.path.join(os.path.dirname(HERE), "f011", "music")
MUSIC_PLAN_PATH = os.path.join(VOICE_DIR, "music_plan.json")
TIMING_PATH = os.path.join(VOICE_DIR, "timing.json")
VOICE_WAV = os.path.join(VOICE_DIR, "voice.wav")
TAIL_SEC = 7.1          # хвост титров/черноты после конца voice.wav (его слово 29.12)
SR = 48000
XFADE_BLOCK = 1.0       # кроссфейд музыки на границах блоков (кроме ОБРЫВ)
LOOP_XFADE = 2.0        # кроссфейд петли короткого трека
DUCK_T = 0.3            # переход дакинга под подлинными врезками


def ffprobe_dur(path):
    if not os.path.exists(path): return None
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


# ───────────────────────────────────────── декодирование/запись WAV (моно, float32 внутри, 16-бит на диске)
def _decode_mono(path, start=0.0, dur=None, sr=SR):
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error"]
    if start: cmd += ["-ss", "%.3f" % start]
    if dur is not None: cmd += ["-t", "%.3f" % max(0.01, dur)]
    cmd += ["-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _write_wav(path, arr, sr=SR):
    arr = np.clip(arr, -1.0, 1.0)
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((arr * 32767.0).astype(np.int16).tobytes())


# ───────────────────────────────────────── библиотека треков (f011/music) — читаем один раз, целиком
_TRACK_CACHE = {}
def _track(name):
    if name not in _TRACK_CACHE:
        path = os.path.join(MUSIC_DIR, "%s.mp3" % name)
        if not os.path.exists(path): raise SystemExit("МУЗЫКА: нет трека %r (%s)" % (name, path))
        _TRACK_CACHE[name] = _decode_mono(path)
    return _TRACK_CACHE[name]


def _span_with_loop(name, offset, n_samples, loop=False, sr=SR):
    """n_samples сэмплов трека `name`, начиная с секунды `offset`; если трек короче нужного и loop —
    зациклить с конца в начало кроссфейдом LOOP_XFADE (его слово 29.12: «если трек кончается раньше
    конца блока — зациклить с кроссфейдом 2с» — применено как общее правило, не только к block13,
    т.к. такая же нехватка есть и в block9, см. ДОКЛАД)."""
    arr = _track(name)
    if offset < 0:
        pad = min(n_samples, int(round(-offset * sr)))
        rest = _span_with_loop(name, 0.0, n_samples - pad, loop=loop, sr=sr)
        return np.concatenate([np.zeros(pad, dtype=np.float32), rest])
    s0 = min(len(arr), int(round(offset * sr)))
    first = arr[s0:]
    if len(first) >= n_samples or not loop:
        out = np.zeros(n_samples, dtype=np.float32)
        take = min(n_samples, len(first))
        out[:take] = first[:take]
        return out
    out = first.copy()
    xf = int(round(LOOP_XFADE * sr))
    guard = 0
    while len(out) < n_samples and guard < 20:
        xf_eff = min(xf, len(out), len(arr))
        if xf_eff > 0:
            t_ = np.linspace(0.0, 1.0, xf_eff, dtype=np.float32)
            blended = out[-xf_eff:] * (1 - t_) + arr[:xf_eff] * t_
            out = np.concatenate([out[:-xf_eff], blended, arr[xf_eff:]])
        else:
            out = np.concatenate([out, arr])
        guard += 1
    return out[:n_samples]


def _raw_block_audio(block, g0, g1, sr=SR):
    """сырой сигнал (трек+offset, БЕЗ огибающих) для глобального окна [g0,g1) дорожки."""
    n = int(round((g1 - g0) * sr))
    if n <= 0: return np.zeros(0, dtype=np.float32)
    local_t0 = block["offset"] + (g0 - block["t0"])
    return _span_with_loop(block["track"], local_t0, n, loop=bool(block.get("loop")), sr=sr)


def _gain_ramp(seg, g0, t0, t1, g_from, g_to, sr=SR):
    """линейная огибающая громкости на [t0,t1) внутри seg (который начинается с g0); вне диапазона
    seg не трогается."""
    i0 = max(0, int(round((t0 - g0) * sr))); i1 = min(len(seg), int(round((t1 - g0) * sr)))
    if i1 <= i0: return
    t_ = np.linspace(g_from, g_to, i1 - i0, dtype=np.float32)
    seg[i0:i1] *= t_
    if i1 < len(seg): seg[i1:] *= g_to
    if i0 > 0: seg[:i0] *= g_from


def _apply_envelope(seg, block, g0, sr=SR):
    """огибающие блока: вход с задержкой (entry_delay_abs), окна тишины (silence, с фейдами),
    резкий обрыв+тишина (cut), подъём на N дБ за M с перед точкой (boost) — держит повышенный
    уровень до конца сегмента (это неявное допущение — в задании сказано «подъём перед X», про
    возврат обратно не сказано, см. ДОКЛАД)."""
    seg = seg.copy()
    if "entry_delay_abs" in block:
        at = block["entry_delay_abs"]; fade = block.get("entry_fade", 0.3)
        _gain_ramp(seg, g0, at, at + fade, 0.0, 1.0, sr)
        i_mute = max(0, int(round((at - g0) * sr)))
        if i_mute > 0: seg[:i_mute] = 0.0
    for ev in block.get("envelope", []):
        if ev["type"] == "silence":
            fo, fi = ev.get("fade_out", 0.3), ev.get("fade_in", 0.3)
            _gain_ramp(seg, g0, ev["t0"] - fo, ev["t0"], 1.0, 0.0, sr)
            i0 = max(0, int(round((ev["t0"] - g0) * sr))); i1 = min(len(seg), int(round((ev["t1"] - g0) * sr)))
            if i1 > i0: seg[i0:i1] = 0.0
            _gain_ramp(seg, g0, ev["t1"], ev["t1"] + fi, 0.0, 1.0, sr)
        elif ev["type"] == "boost":
            gto = 10 ** (ev["db"] / 20.0)
            _gain_ramp(seg, g0, ev["at"] - ev["dur"], ev["at"], 1.0, gto, sr)
        elif ev["type"] == "cut":
            at = ev["at"]; resume = ev.get("resume")
            i0 = max(0, int(round((at - g0) * sr)))
            i1 = min(len(seg), int(round((resume - g0) * sr))) if resume is not None else len(seg)
            if i1 > i0: seg[i0:i1] = 0.0
            elif i0 < len(seg): seg[i0:] = 0.0
    if "fade_out" in block:
        fo = block["fade_out"]
        _gain_ramp(seg, g0, fo["at"], fo["at"] + fo["dur"], 1.0, 0.0, sr)
    return seg


def _flatten_blocks(plan_blocks):
    flat = []
    for b in plan_blocks:
        if b.get("segments"): flat.extend(b["segments"])
        else: flat.append(b)
    flat.sort(key=lambda b: b["t0"])
    return flat


def build_music_track(plan_blocks, total_dur, sr=SR):
    """вся музыкальная дорожка фильма, одним проходом: блоки кладутся в свои окна [t0,t1), на
    границах — кроссфейд XFADE_BLOCK (кроме hard_cut_end), особенности блока — через _apply_envelope."""
    total_n = int(round(total_dur * sr))
    buf = np.zeros(total_n, dtype=np.float32)
    flat = _flatten_blocks(plan_blocks)
    cache = []
    for b in flat:
        g0 = max(0.0, b["t0"] - XFADE_BLOCK); g1 = min(total_dur, b["t1"] + XFADE_BLOCK)
        seg = _raw_block_audio(b, g0, g1, sr)
        seg = _apply_envelope(seg, b, g0, sr)
        seg = seg * float(b.get("vol_mult", 1.0))
        cache.append((b, g0, seg))
    for b, g0, seg in cache:
        i0 = int(round(b["t0"] * sr)); i1 = int(round(b["t1"] * sr))
        off = i0 - int(round(g0 * sr))
        n = i1 - i0
        if off < 0 or off + n > len(seg): continue
        buf[i0:i1] = seg[off:off + n]
    xf = int(round(XFADE_BLOCK * sr))
    for k in range(len(cache) - 1):
        b, g0, seg = cache[k]
        if b.get("hard_cut_end"): continue
        nb, ng0, nseg = cache[k + 1]
        boundary = int(round(b["t1"] * sr))
        tail = seg[-xf:] if len(seg) >= xf else seg
        head = nseg[:xf] if len(nseg) >= xf else nseg
        L = min(len(tail), len(head))
        if L <= 0: continue
        t_ = np.linspace(0.0, 1.0, L, dtype=np.float32)
        buf[boundary:boundary + L] = tail[:L] * (1 - t_) + head[:L] * t_
    return buf


def _duck_envelope(total_n, golos_windows, sr=SR):
    """множитель 1.0 everywhere, duck_ratio (duck_vol/music_vol) под подлинными врезками kind=golos,
    переход DUCK_T."""
    env = np.ones(total_n, dtype=np.float32)
    fade = int(round(DUCK_T * sr))
    for a, bnd in golos_windows:
        i0 = int(round(a * sr)); i1 = int(round(bnd * sr))
        f0 = max(0, i0 - fade); f1 = min(total_n, i1 + fade)
        if f1 <= f0: continue
        seg = env[f0:f1]
        n = len(seg); ramp_in = min(fade, i0 - f0); ramp_out = min(fade, f1 - i1)
        if ramp_in > 0: seg[:ramp_in] = np.linspace(1.0, 0.0, ramp_in, dtype=np.float32)
        seg[ramp_in:n - ramp_out] = 0.0
        if ramp_out > 0: seg[n - ramp_out:] = np.linspace(0.0, 1.0, ramp_out, dtype=np.float32)
        env[f0:f1] = np.minimum(env[f0:f1], seg)
    return env


def load_golos_windows(timing_path):
    d = json.load(open(timing_path, encoding="utf-8"))
    entries = d["entries"] if isinstance(d, dict) else d
    return [(float(e["start"]), float(e["end"])) for e in entries if e.get("kind") == "golos"]


def build_full_audio(music_plan_path=MUSIC_PLAN_PATH, timing_path=TIMING_PATH, voice_wav=VOICE_WAV,
                      sfx_events=None, total_dur=None, music_vol=None, duck_vol=None):
    """голос + музыка (с дакингом под подлинными врезками) [+ звуки планов, если переданы] — вся
    дорожка фильма, НАТИВНАЯ длина = voice.wav + TAIL_SEC (если total_dur не задан явно)."""
    plan = json.load(open(music_plan_path, encoding="utf-8"))
    levels = plan.get("levels", {})
    music_vol = music_vol if music_vol is not None else levels.get("music_vol", 0.08)
    duck_vol = duck_vol if duck_vol is not None else levels.get("duck_vol", 0.04)
    vdur = ffprobe_dur(voice_wav) or 0.0
    if total_dur is None: total_dur = (vdur or (plan.get("total_dur_plan", 1134.0) - TAIL_SEC)) + TAIL_SEC
    total_n = int(round(total_dur * SR))

    music = build_music_track(plan["blocks"], total_dur, SR)
    golos = load_golos_windows(timing_path)
    duck_env = _duck_envelope(total_n, golos, SR)
    duck_ratio = duck_vol / music_vol if music_vol else 1.0
    gain_env = duck_ratio + (1.0 - duck_ratio) * duck_env   # 1.0 вне врезок, duck_ratio внутри
    music = music[:total_n] * music_vol
    if len(music) < total_n: music = np.concatenate([music, np.zeros(total_n - len(music), np.float32)])
    music = music * gain_env

    voice = _decode_mono(voice_wav) if voice_wav and os.path.exists(voice_wav) else np.zeros(0, np.float32)
    voice_buf = np.zeros(total_n, dtype=np.float32)
    voice_buf[:min(total_n, len(voice))] = voice[:total_n]

    mix = voice_buf + music
    for path, at, vol in (sfx_events or []):
        if not os.path.exists(path): continue
        snd = _decode_mono(path) * vol
        i0 = max(0, int(round(at * SR))); i1 = min(total_n, i0 + len(snd))
        if i1 > i0: mix[i0:i1] += snd[:i1 - i0]
    return mix, total_dur, golos, music


def music_silence_check(music_only, windows, sr=SR):
    """проверка «окна тишины» — ПО ИЗОЛИРОВАННОЙ музыке, не по общему миксу (в эти моменты диктор, как
    правило, говорит — это и есть смысл окна: музыка уходит под его реплику, а не под тишину вообще;
    гейт по общему mix ebur128 там всегда покажет голос, а не −60 LUFS — проверено, другое не годится)."""
    out = []
    for a, b in windows:
        i0 = max(0, int(round(a * sr))); i1 = min(len(music_only), int(round(b * sr)))
        if i1 <= i0:
            out.append((a, b, None, "OK"))
            continue
        peak = float(np.max(np.abs(music_only[i0:i1])))
        dbfs = 20 * math.log10(peak) if peak > 1e-9 else -120.0
        out.append((a, b, dbfs, "OK" if dbfs <= -60 else "ПРЕВЫШЕНО"))
    return out


def _loudnorm(in_wav, out_wav):
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", in_wav,
                     "-af", "loudnorm=I=-16:TP=-1:LRA=11:print_format=summary",
                     "-ar", "48000", "-ac", "1", out_wav], check=True)


_EBUR_T_RE = __import__("re").compile(r"\bt:\s*([0-9.]+)")
_EBUR_M_RE = __import__("re").compile(r"\bM:\s*(-?[0-9.]+)")


def _ebur128_momentary(wav_path):
    """(время, momentary LUFS) по всему файлу — для таблицы уровней по блокам/окнам. Строки ffmpeg
    вида «[Parsed_ebur128_0 @ ...] t: 1.8 TARGET:... M: -20.3 S: ... I: ... LRA: ...» — «t:»/«M:» не в
    начале строки, искать по всей строке, не по префиксу (это и не сработало при первой попытке)."""
    res = subprocess.run([C.ffmpeg(), "-nostdin", "-loglevel", "verbose", "-i", wav_path,
                           "-af", "ebur128=metadata=1:framelog=verbose:peak=true",
                           "-f", "null", "-"], capture_output=True, text=True)
    out = res.stderr
    pts = []
    for ln in out.splitlines():
        mt = _EBUR_T_RE.search(ln); mm = _EBUR_M_RE.search(ln)
        if mt and mm:
            try: pts.append((float(mt.group(1)), float(mm.group(1))))
            except Exception: pass
    if not pts:
        # диагностика на будущее — несколько строк реального вывода ffmpeg в отчёт, не падать
        sample = "\n".join(out.splitlines()[-25:])
        open(os.path.join(os.path.dirname(wav_path), "ebur128_debug.txt"), "w", encoding="utf-8").write(out)
        print("ПРЕДУПРЕЖДЕНИЕ: ebur128 не дал точек, хвост вывода ffmpeg:\n%s" % sample)
    return pts


def levels_table(wav_path, plan_blocks, golos_windows, silence_windows, music_only=None, sr=SR):
    pts = _ebur128_momentary(wav_path)
    lines = []
    if not pts:
        lines.append("(ebur128 по общему миксу: нет точек — ffmpeg не выдал метаданные)")
    else:
        def window_minmax(t0, t1):
            vs = [v for t, v in pts if t0 <= t <= t1 and v > -120]
            return (min(vs), max(vs)) if vs else (None, None)
        lines.append("=== уровни по блокам (momentary LUFS, общий микс голос+музыка) ===")
        for b in _flatten_blocks(plan_blocks):
            lo, hi = window_minmax(b["t0"] + 1.0, b["t1"] - 1.0)
            lines.append("блок t=%.1f-%.1f трек=%s: M min=%s max=%s" % (b["t0"], b["t1"], b.get("track"), lo, hi))
        lines.append("=== под подлинными врезками (общий микс — тут и голос врезки, это нормально) ===")
        for a, bnd in golos_windows:
            lo, hi = window_minmax(a + 0.3, bnd - 0.3)
            lines.append("golos %.1f-%.1f: M min=%s max=%s" % (a, bnd, lo, hi))
    lines.append("=== окна тишины МУЗЫКИ (по изолированной дорожке музыки, не по миксу — в эти секунды,"
                  " как правило, говорит диктор, так что в общем миксе тишины не будет и не должно быть) ===")
    if music_only is not None:
        for a, bnd, dbfs, ok in music_silence_check(music_only, silence_windows, sr):
            lines.append("тишина музыки %.1f-%.1f: пик=%s дБFS [%s]" % (a, bnd, ("%.1f" % dbfs) if dbfs is not None else "?", ok))
    else:
        lines.append("(музыка отдельно не передана — пропущено)")
    return "\n".join(lines)


def collect_silence_windows(plan_blocks):
    out = []
    for b in _flatten_blocks(plan_blocks):
        for ev in b.get("envelope", []):
            if ev["type"] == "silence": out.append((ev["t0"], ev["t1"]))
            elif ev["type"] == "cut" and ev.get("resume") is not None: out.append((ev["at"], ev["resume"]))
    return out


# ───────────────────────────────────────── CLI: только звук (проверка) и видео+звук (целое)
def cmd_audio_only(a):
    plan = json.load(open(a.music_plan, encoding="utf-8"))
    mix, total_dur, golos, music_only = build_full_audio(a.music_plan, a.timing, a.voice, sfx_events=None, total_dur=a.dur)
    tmp = os.path.join(a.indir, "_mix_raw.wav"); os.makedirs(a.indir, exist_ok=True)
    _write_wav(tmp, mix)
    out_wav = os.path.join(a.indir, "mix_test.wav")
    _loudnorm(tmp, out_wav)
    os.remove(tmp)
    print("ЗВУК (без видео): %s, %.1f с" % (out_wav, total_dur))
    table = levels_table(out_wav, plan["blocks"], golos, collect_silence_windows(plan["blocks"]), music_only=music_only)
    table_path = os.path.join(a.indir, "mix_test_levels.txt")
    open(table_path, "w", encoding="utf-8").write(table)
    print(table)
    print("ТАБЛИЦА УРОВНЕЙ: %s" % table_path)


def cmd_concat(a):
    gates9.run(a.raskadrovka, block=None)
    pieces = a.pieces.split(",")
    lst = os.path.join(a.indir, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in pieces:
            mp4 = os.path.join(a.indir, "%s.mp4" % p)
            if not os.path.exists(mp4): raise SystemExit("СКЛЕЙКА: нет файла %s — рендер блока не доехал" % mp4)
            f.write("file '%s'\n" % os.path.abspath(mp4))
    video_only = os.path.join(a.indir, "video_only.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-an", "-c", "copy", video_only], check=True)
    vdur = ffprobe_dur(video_only)
    plan = json.load(open(a.music_plan, encoding="utf-8"))
    import render9   # звуки планов — в дорожку целого (7-й круг: склейка их теряла)
    frames_all = sorted(S.load(a.raskadrovka), key=lambda f: float(f["t0"]))
    sfx = render9.collect_sfx_events(frames_all, 0.0)
    print("ЗВУКИ ПЛАНОВ В ЦЕЛОЕ: %d" % len(sfx))
    mix, total_dur, golos, music_only = build_full_audio(a.music_plan, a.timing, a.voice, sfx_events=sfx, total_dur=vdur)
    tmp = os.path.join(a.indir, "_mix_raw.wav")
    _write_wav(tmp, mix)
    mix_wav = os.path.join(a.indir, "mix.wav")
    _loudnorm(tmp, mix_wav)
    os.remove(tmp)
    out = os.path.join(a.indir, a.out)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", video_only, "-i", mix_wav,
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    dur = ffprobe_dur(out); vdur2 = ffprobe_dur(a.voice)
    if vdur2 is not None and abs(dur - vdur2 - TAIL_SEC) > 1.5:
        print("ПРЕДУПРЕЖДЕНИЕ: длина целого %.1f с не совпадает с дорожкой голоса+хвоста %.1f с" % (dur, vdur2 + TAIL_SEC))
    print("СКЛЕЙКА: %s, %.1f с" % (out, dur))
    sheet = os.path.join(a.indir, "F009_sheet.jpg")
    cols, step = 10, 10
    rows = max(1, math.ceil(dur / step / cols))
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", out, "-vf",
                     "fps=1/%d,scale=320:-1,tile=%dx%d" % (step, cols, rows), "-frames:v", "1", "-update", "1", sheet], check=True)
    print("ЛИСТ ЦЕЛОГО: %s" % sheet)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", default=None, help="K1,K2,... по порядку (видео+звук)")
    ap.add_argument("--audio-only", action="store_true", help="только звук: голос+музыка(+тишина вместо планов) → out/mix_test.wav")
    ap.add_argument("--dur", type=float, default=None, help="длина для --audio-only (по умолчанию voice.wav + 7.1с хвоста)")
    ap.add_argument("--indir", default=os.path.join(HERE, "out"))
    ap.add_argument("--raskadrovka", default=os.path.join(HERE, "raskadrovka.json"))
    ap.add_argument("--voice", default=VOICE_WAV)
    ap.add_argument("--music-plan", default=MUSIC_PLAN_PATH)
    ap.add_argument("--timing", default=TIMING_PATH)
    ap.add_argument("--out", default="F009_CELIKOM.mp4")
    a = ap.parse_args()
    if a.audio_only:
        cmd_audio_only(a)
        return
    if not a.pieces: raise SystemExit("--pieces обязателен (или --audio-only для проверки звука)")
    cmd_concat(a)


if __name__ == "__main__":
    main()
