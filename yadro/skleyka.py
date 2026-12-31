#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗВУК ФИЛЬМА И СКЛЕЙКА. Дорожка строится ОДИН РАЗ на весь фильм: голос + музыка по плану (тише под
подлинными врезками) + звуки планов, затем одна общая громкость. Кусок для показа берёт вырезку из
этой же дорожки, поэтому звучит ровно как целое.
  python3 -m yadro.skleyka --zvuk              # только дорожка → out/zvuk.wav и таблица уровней
  python3 -m yadro.skleyka --chastey N         # out/CHAST_00…N-1.mp4 + дорожка → out/CELIKOM.mp4 и лист"""
import argparse
import json
import math
import os
import re
import subprocess
import wave

import numpy as np

from yadro import kadr
from yadro import risunok as C
from yadro.kanal import K, Z
from yadro.proekt import P

SR = int(K.PASPORT.get("audio_sr", 48000))     # частота финальной дорожки — из паспорта канала
XFADE_BLOCK = 1.0       # кроссфейд музыки на границах блоков (кроме hard_cut_end)
LOOP_XFADE = 2.0        # кроссфейд петли короткого трека
DUCK_T = 0.3            # переход громкости музыки под подлинными врезками
MAX_GAP_SFX = 2         # один звук не чаще, чем через два других
_EBUR_T_RE = re.compile(r"\bt:\s*([\d.]+)")
_EBUR_M_RE = re.compile(r"\bM:\s*(-?[\d.]+)")


def dlina(path):
    """длина файла в секундах."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    if r.returncode or not r.stdout.strip(): raise RuntimeError("СКЛЕЙКА: не читается %s — %s" % (path, r.stderr[-300:]))
    return float(r.stdout.strip())


# ───────────────────────────────────────── музыка (моно, float32)
def _decode_mono(path, start=0.0, dur=None, sr=SR):
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error"]
    if start: cmd += ["-ss", "%.3f" % start]
    if dur is not None: cmd += ["-t", "%.3f" % max(0.01, dur)]
    cmd += ["-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode or not r.stdout: raise RuntimeError("ЗВУК: не читается %s — %s" % (path, r.stderr.decode("utf-8", "replace")[-300:]))
    raw = r.stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _write_wav(path, arr, sr=SR):
    arr = np.clip(arr, -1.0, 1.0)
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((arr * 32767.0).astype(np.int16).tobytes())


_TRACK_CACHE = {}


def _track(name):
    if name not in _TRACK_CACHE:
        path = os.path.join(P.muzyka, "%s.mp3" % name)
        if not os.path.exists(path): raise RuntimeError("МУЗЫКА: нет трека %r (%s)" % (name, path))
        _TRACK_CACHE[name] = _decode_mono(path)
    return _TRACK_CACHE[name]


def _span_with_loop(name, offset, n_samples, loop=False, sr=SR):
    """n_samples сэмплов трека `name`, начиная с секунды `offset`; если трек короче нужного и loop —
    зациклить с конца в начало кроссфейдом LOOP_XFADE."""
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
    резкий обрыв+тишина (cut), подъём на N дБ за M с перед точкой (boost);
    повышенный уровень держится до конца сегмента."""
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


# ───────────────────────────────────────── уровни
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


def _ebur128_momentary(wav_path):
    """(время, momentary LUFS) по всему файлу — для таблицы уровней по блокам/окнам."""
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
    if not pts: raise RuntimeError("ЗВУК: замер громкости не дал точек — %s" % out[-600:])
    return pts


def levels_table(wav_path, plan_blocks, golos_windows, silence_windows, music_only=None, sr=SR):
    pts = _ebur128_momentary(wav_path)
    lines = []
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


# ───────────────────────────────────────── дорожка целиком
def zvuki_planov(frames):
    """[(файл, секунда фильма, громкость)] по полю sounds раскадровки."""
    vol = float(P.get("zvuk_gromkost", 0.20)); ev = []; last = []
    for f in frames:
        for s in f.get("sounds", []) or []:
            name = s["name"]; fn = name if name.endswith(".wav") else name + ".wav"
            if fn not in Z.NAMES: raise RuntimeError("ЗВУК: у канала нет звука %r (план %s)" % (name, f["id"]))
            if name in last[-MAX_GAP_SFX:]:
                print("ПРЕДУПРЕЖДЕНИЕ: звук %r на плане %s повторяется раньше, чем через %d других" % (name, f["id"], MAX_GAP_SFX))
            last.append(name); ev.append((Z.path(fn), max(0.0, float(f["t0"]) + float(s["t"])), vol))
    return ev


def dorozhka(frames):
    """(микс, только музыка, план музыки, окна врезок) на всю длину фильма, до общей громкости."""
    total = max(float(f["t1"]) for f in frames); n = int(round(total * SR))
    golos = [(float(e["start"]), float(e["end"])) for e in kadr.vrezki()]
    voice = _decode_mono(P.golos)[:n]
    if abs(len(voice) / SR + P.hvost - total) > 1.5:
        print("ПРЕДУПРЕЖДЕНИЕ: раскадровка %.1f с, а голос с хвостом титров %.1f с" % (total, len(voice) / SR + P.hvost))
    mix = np.zeros(n, dtype=np.float32); mix[:len(voice)] = voice
    music = np.zeros(n, dtype=np.float32); plan = []
    if os.path.exists(P.plan_muzyki):
        d = json.load(open(P.plan_muzyki, encoding="utf-8")); plan = d["blocks"]; lv = d.get("levels", {})
        vol = lv.get("music_vol", 0.08); duck = lv.get("duck_vol", 0.04) / vol if vol else 1.0
        m = build_music_track(plan, total, SR)[:n]
        music[:len(m)] = m * vol
        music *= duck + (1.0 - duck) * _duck_envelope(n, golos, SR)
    mix += music
    for path, at, vol in zvuki_planov(frames):
        snd = _decode_mono(path) * vol; i0 = int(round(at * SR)); i1 = min(n, i0 + len(snd))
        if i1 > i0: mix[i0:i1] += snd[:i1 - i0]
    return mix, music, plan, golos


def _loudnorm(in_wav, out_wav):
    tsel = float(P.get("gromkost", K.PASPORT.get("lufs", -14)))
    tp = float(K.PASPORT.get("true_peak", -1.0))
    subprocess.run([C.ffmpeg(), "-nostdin", "-y", "-loglevel", "error", "-i", in_wav,
                    "-af", "loudnorm=I=%g:TP=%g:LRA=11" % (tsel, tp),
                    "-ar", str(SR), "-ac", "1", out_wav], check=True)


def zvuk_filma(frames):
    """готовая дорожка фильма out/zvuk.wav (второй раз в том же прогоне не считается)."""
    out = os.path.join(P.out, "zvuk.wav")
    if os.path.exists(out): return out
    os.makedirs(P.out, exist_ok=True)
    mix, music, plan, golos = dorozhka(frames)
    raw = os.path.join(P.out, "_syroy.wav"); tmp = os.path.join(P.out, "_gotov.wav")
    _write_wav(raw, mix); _loudnorm(raw, tmp); os.remove(raw)
    table = levels_table(tmp, plan, golos, collect_silence_windows(plan), music_only=music)
    open(os.path.join(P.out, "urovni.txt"), "w", encoding="utf-8").write(table)
    os.replace(tmp, out)
    print("ЗВУК: %s, %.1f с" % (out, len(mix) / SR))
    return out


# ───────────────────────────────────────── склейка
def sostavit(parts, out):
    """куски без звука → один файл без перекодирования."""
    for p in parts:
        if not os.path.exists(p): raise RuntimeError("СКЛЕЙКА: нет куска %s — рендер не доехал" % p)
    lst = out + ".txt"
    open(lst, "w", encoding="utf-8").write("\n".join("file '%s'" % os.path.abspath(p) for p in parts))
    subprocess.run([C.ffmpeg(), "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-an", "-c", "copy", out], check=True)
    os.remove(lst)


def _metadata_flags():
    """-metadata из паспорта канала + снятие подписи ffmpeg (Lavf/Lavc) с финального файла."""
    meta = dict(K.PASPORT.get("metadata", {}))
    hv = meta.pop("handler_name_video", None); ha = meta.pop("handler_name_audio", None)
    flags = ["-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1"]
    for k, v in meta.items(): flags += ["-metadata", "%s=%s" % (k, v)]
    if hv: flags += ["-metadata:s:v:0", "handler_name=%s" % hv]
    if ha: flags += ["-metadata:s:a:0", "handler_name=%s" % ha]
    return flags


def ozvuchit(video, frames, out, t0=0.0):
    """видео + вырезка готовой дорожки, начиная с секунды фильма t0; на выходе — подпись канала из
    паспорта кодирования, без следов ffmpeg (Lavf/Lavc) в метаданных."""
    d = dlina(video)
    ac = K.PASPORT.get("audio_codec", "aac"); ab = K.PASPORT.get("audio_bitrate", "192k")
    subprocess.run([C.ffmpeg(), "-nostdin", "-y", "-loglevel", "error", "-i", video, "-ss", "%.3f" % t0, "-t", "%.3f" % d, "-i", zvuk_filma(frames),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", ac, "-b:a", ab, *_metadata_flags(), out], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zvuk", action="store_true", help="только дорожка")
    ap.add_argument("--chastey", type=int, default=None, help="сколько кусков CHAST_NN.mp4 склеить")
    a = ap.parse_args()
    frames = kadr.load()
    if a.zvuk: zvuk_filma(frames); return
    if not a.chastey: raise SystemExit("нужно --zvuk или --chastey N")
    video = os.path.join(P.out, "_video.mp4"); out = os.path.join(P.out, "CELIKOM.mp4")
    chasti = [os.path.join(P.out, "CHAST_%02d.mp4" % i) for i in range(a.chastey)]
    sostavit(chasti, video)
    for p in chasti: os.remove(p)       # фильм — 6 ГБ, тройной запас на диске не помещается
    ozvuchit(video, frames, out); os.remove(video)
    dur = dlina(out); total = max(float(f["t1"]) for f in frames)
    if abs(dur - total) > 1.0: raise RuntimeError("СКЛЕЙКА: вышло %.1f с вместо %.1f с" % (dur, total))
    subprocess.run([C.ffmpeg(), "-nostdin", "-y", "-loglevel", "error", "-i", out, "-vf",
                    "fps=1/10,scale=320:-1,tile=10x%d" % max(1, math.ceil(dur / 100)), "-frames:v", "1", "-update", "1",
                    os.path.join(P.out, "list_celogo.jpg")], check=True)
    print("ЦЕЛОЕ: %s, %.1f с" % (out, dur))


if __name__ == "__main__":
    main()
