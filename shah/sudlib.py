#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД — общая механика концепций: тайминг реплик → планы, рендер кадров в ffmpeg, звук (голос + подложка + звук на склейке)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw
import core as C
from core import W, H, FPS
VOICE = os.path.join(HERE, "voice"); ZVUK = os.path.join(HERE, "..", "f001", "zvuk")

def load_timeline():
    tl = json.load(open(os.path.join(VOICE, "timeline.json"), encoding="utf-8"))
    return {s["n"]: s for s in tl}

def build_shots(tl, plan, question_fn, question_kw_by_seg, fallback):
    """абсолютные планы [(t0, t1, fn, kw, is_pause)]. Для ЛЮБОГО дела: если у реплики n в timeline поле
    pre ≥ 2.5 (явная пауза сценария [ПАУЗА N], см. voice_build.py) — план предыдущей реплики заканчивается
    в start(n) − pre(n), и на отрезке [start(n) − pre(n), start(n)] ставится план-пауза
    question_fn(**question_kw_by_seg.get(n, {})) (секундомер и т.п.). question_kw_by_seg — словарь {n: kwargs}
    по номеру реплики, на которую падает пауза."""
    shots = []; ns = sorted(tl); end = tl[ns[-1]]["end"] + 1.0
    for i, n in enumerate(ns):
        s = tl[n]; t0 = s["start"]; t1 = tl[ns[i + 1]]["start"] if i + 1 < len(ns) else end
        nxt_pre = tl[ns[i + 1]].get("pre", 0.0) if i + 1 < len(ns) else 0.0
        if nxt_pre >= 2.5: t1 -= nxt_pre
        pre = s.get("pre", 0.0)
        if pre >= 2.5: shots.append((t0 - pre, t0, question_fn, dict(question_kw_by_seg.get(n, {})), True))
        parts = plan.get(n, [(1.0, fallback, dict(lines=[s["text"][:40]]))]); total = sum(p[0] for p in parts); tt = t0
        for frac, fn, kw in parts:
            d = (t1 - t0) * frac / total; shots.append((tt, tt + d, fn, kw, False)); tt += d
    return shots

def render(shots, out, name, sfx, music="mystery.mp3", music_gain=0.16, smoke_name="smoke.jpg", post=None):
    os.makedirs(out, exist_ok=True); total = shots[-1][1]; nfr = int(total * FPS)
    print("планов", len(shots), "длительность %.1f с, %d кадров" % (total, nfr))
    for a, b, fn, kw, _ in shots:
        if b - a > 5.2: print("ВНИМАНИЕ: план длиннее 5 с: %s %.1f–%.1f" % (fn.__name__, a, b))
    return total, nfr

def smoke(shots, out, smoke_name, post=None):
    os.makedirs(out, exist_ok=True); tiles = []
    for a, b, fn, kw, _ in shots:
        t = a + min(0.9, (b - a) * 0.6); im = fn(t - a, b - a, t, **kw).convert("RGB")
        if post: im = post(im, t)
        tiles.append((t, im))
    cols = 4; tw, th = 480, 270; rows = (len(tiles) + cols - 1) // cols; sh = Image.new("RGB", (cols * tw, rows * (th + 24)), (20, 20, 20)); d = ImageDraw.Draw(sh)
    for i, (t, im) in enumerate(tiles):
        sh.paste(im.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * (th + 24))); d.text(((i % cols) * tw + 6, (i // cols) * (th + 24) + th + 4), "%.1f с" % t, fill=(230, 230, 230))
    p = os.path.join(out, smoke_name); sh.save(p, quality=85); print("smoke →", p)

def encode(shots, out, name, sfx, music="mystery.mp3", music_gain=0.16, sheet_name="sheet.jpg", post=None, blend_prev=True):
    total, nfr = render(shots, out, name, sfx)
    vpath = os.path.join(out, "video_tmp.mp4")
    p = subprocess.Popen([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vpath], stdin=subprocess.PIPE)
    si = 0
    for f in range(nfr):
        t = f / FPS
        while si + 1 < len(shots) and t >= shots[si][1]: si += 1
        a, b, fn, kw, _ = shots[si]; im = fn(t - a, b - a, t, **kw).convert("RGB")
        if blend_prev and t - a < 4 / FPS and si > 0:
            pa, pb, pfn, pkw, _ = shots[si - 1]; prev = pfn(pb - pa - 1 / FPS, pb - pa, t, **pkw).convert("RGB"); im = Image.blend(prev, im, (t - a) * FPS / 4 + 0.25)
        if post: im = post(im, t)
        p.stdin.write(np.asarray(im, np.uint8).tobytes())
        if f % 300 == 0: print("кадр", f, "/", nfr, flush=True)
    p.stdin.close(); p.wait()
    SR = 48000
    def load(path, dur=None):
        cmd = [C.ffmpeg(), "-v", "error", "-i", path] + (["-t", "%.3f" % dur] if dur else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    mix = np.zeros(int(total * SR) + SR, np.float32); v = load(os.path.join(VOICE, "voice.mp3")); mix[:len(v)] += v
    if music:
        try:
            m = load(os.path.join(ZVUK, music))
            if len(m) < len(mix): m = np.tile(m, int(len(mix) / len(m)) + 1)
            m = m[:len(mix)].copy(); m[-2 * SR:] *= np.linspace(1, 0, 2 * SR); mix += m * music_gain
        except Exception as e: print("подложка:", e)
    for a, b, fn, kw, _ in shots:
        nm = sfx.get(fn, "click.mp3")
        if not nm: continue
        try:
            s = load(os.path.join(ZVUK, nm), 1.6); i0 = int(a * SR); g = 0.42 if nm == "thud.mp3" else 0.3
            mix[i0:i0 + len(s)] += s[:len(mix) - i0] * g
        except Exception as e: print("sfx", nm, e)
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.98: mix *= 0.98 / pk
    wav = os.path.join(out, "mix.wav"); subprocess.run([C.ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", wav], input=mix[:int(total * SR)].astype(np.float32).tobytes(), check=True)
    final = os.path.join(out, name)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", vpath, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1,scale=384:-1,tile=5x%d" % (int(total) // 5 + 1), "-frames:v", "1", os.path.join(out, sheet_name)], check=True)
    os.remove(vpath); print("готово:", final)

def encode_frames(frames_dir, total, overlay, out, name, sfx_events, music="tense.mp3", music_gain=0.14, sheet_name="sheet.jpg"):
    """видео из готовых кадров NNNNN.jpg (3D) + 2D-накладка overlay(im, t) + звук; sfx_events [(t, имя.mp3, усиление)]"""
    os.makedirs(out, exist_ok=True); nfr = int(total * FPS); vpath = os.path.join(out, "video_tmp.mp4")
    p = subprocess.Popen([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vpath], stdin=subprocess.PIPE)
    last = None
    for f in range(nfr):
        fp = os.path.join(frames_dir, "%05d.jpg" % f)
        if os.path.exists(fp): last = Image.open(fp).convert("RGB")
        im = last if last is not None else Image.new("RGB", (W, H), (0, 0, 0))
        if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
        im = overlay(im, f / FPS); p.stdin.write(np.asarray(im, np.uint8).tobytes())
        if f % 300 == 0: print("кадр", f, "/", nfr, flush=True)
    p.stdin.close(); p.wait()
    SR = 48000
    def load(path, dur=None):
        cmd = [C.ffmpeg(), "-v", "error", "-i", path] + (["-t", "%.3f" % dur] if dur else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    mix = np.zeros(int(total * SR) + SR, np.float32); v = load(os.path.join(VOICE, "voice.mp3")); mix[:len(v)] += v
    if music:
        try:
            m = load(os.path.join(ZVUK, music))
            if len(m) < len(mix): m = np.tile(m, int(len(mix) / len(m)) + 1)
            m = m[:len(mix)].copy(); m[-2 * SR:] *= np.linspace(1, 0, 2 * SR); mix += m * music_gain
        except Exception as e: print("подложка:", e)
    for t, nm, g in sfx_events:
        try:
            s = load(os.path.join(ZVUK, nm), 1.6); i0 = int(t * SR); mix[i0:i0 + len(s)] += s[:len(mix) - i0] * g
        except Exception as e: print("sfx", nm, e)
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.98: mix *= 0.98 / pk
    wav = os.path.join(out, "mix.wav"); subprocess.run([C.ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", wav], input=mix[:int(total * SR)].astype(np.float32).tobytes(), check=True)
    final = os.path.join(out, name)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", vpath, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1,scale=384:-1,tile=5x%d" % (int(total) // 5 + 1), "-frames:v", "1", os.path.join(out, sheet_name)], check=True)
    os.remove(vpath); print("готово:", final)
