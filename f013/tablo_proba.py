#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 — проба модуля tablo.py, ВЕРСИЯ 2 (правки режиссёра 02.01.2027: ячейки крупнее/≤26 колонок,
зал с настоящей перспективой, рука видна, шестерёнки зубчатые, 57% крупной строкой справа внизу,
stroka_plastin/плашка по размеру полей). Запуск из f013/ в GitHub Actions (НИКОГДА локально):
  python3 tablo_proba.py
Собирает:
  out/tablo_proba_v2.jpg — контактный лист 4×4 плитки по 480px: те же 12 состояний PROBA_SET (кадр
    на середине показа) + пример stroka_plastin("НЕ ПРИБЫЛ") + пример плашки «кто·где·когда» + 2
    пустые плитки.
  out/tablo_s5_v2.mp4 — 2-секундный клип S5 (набор 2037 и зажигание красного) со звуком.
  out/tablo_s38_v2.mp4 — 3-секундный клип S38 (зал пустеет ряд за рядом, от дальних к ближним).
Требует ffmpeg в PATH (установлен шагом workflow)."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tablo as T

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

TILE_W, TILE_H = 480, 270
GREY_BG = (120, 120, 122)


def _label(img, text):
    im = img.copy()
    d = ImageDraw.Draw(im)
    f = T._font(20, bold=True)
    d.rectangle([0, im.height - 26, im.width, im.height], fill=(0, 0, 0, 160))
    d.text((6, im.height - 24), text, font=f, fill=(255, 230, 40))
    return im


def _tile_for_state(name):
    st = T.STATES[name]
    t_mid = st.get("dur", 3.0) / 2.0
    frame = T.tablo_frame(st, t_mid, st["cam"], T.W, T.H).convert("RGB")
    tile = frame.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "%s — %s" % (name, st.get("desc", "")[:46]))


def _tile_stroka_plastin():
    bg = Image.new("RGB", (T.W, T.H), GREY_BG)
    h = int(T.H * 0.065)   # не менее 6,5% кадра / 70px (его правка v2 п.6)
    strip = T.stroka_plastin("НЕ ПРИБЫЛ", 0, 0, h, t=2.0, t0=0.0)
    bg.paste(strip, (T.W // 2 - strip.width // 2, T.H // 2 - strip.height // 2), strip)
    tile = bg.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "stroka_plastin(\"НЕ ПРИБЫЛ\") 6,5%")


def _tile_plashka():
    bg = T.zal("B", 0.0, lyudi=0.0).convert("RGB")
    h = int(T.H * 0.045)   # плашка — 4,5% кадра / 48px (его правка v2 п.6)
    strip = T.stroka_plastin("ПУТИН·МОСКВА·2025", 0, 0, h, t=2.0, t0=0.0)   # без пробелов вокруг «·»
    x, y = T.SAFE_X, T.H - T.SAFE_Y - 140 - strip.height
    bg.paste(strip, (x, y), strip)
    tile = bg.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "плашка «кто·где·когда» 4,5%")


def build_sheet():
    tiles = [_tile_for_state(n) for n in T.PROBA_SET]
    tiles.append(_tile_stroka_plastin())
    tiles.append(_tile_plashka())
    while len(tiles) < 16:
        tiles.append(Image.new("RGB", (TILE_W, TILE_H), (10, 10, 12)))
    sheet = Image.new("RGB", (4 * TILE_W, 4 * TILE_H), (10, 10, 12))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % 4) * TILE_W, (i // 4) * TILE_H))
    path = os.path.join(OUT, "tablo_proba_v2.jpg")
    sheet.save(path, quality=90)
    print("лист:", path, "— плиток:", len(tiles))
    return path


def _render_clip(state_name, dur, out_name, sound_events_fn=None, state_override=None):
    st = dict(T.STATES[state_name])
    if state_override:
        st.update(state_override)
    frames_dir = os.path.join(OUT, "_%s_frames" % state_name)
    os.makedirs(frames_dir, exist_ok=True)
    n = int(dur * T.FPS)
    for i in range(n):
        t = i / T.FPS
        cur = dict(st)
        if state_override and "extras_fn" in state_override:
            cur["extras"] = dict(cur.get("extras") or {})
            cur["extras"].update(state_override["extras_fn"](t))
        im = T.tablo_frame(cur, t, cur["cam"], T.W, T.H).convert("RGB")
        im.save(os.path.join(frames_dir, "f%04d.png" % i))
    out_mp4 = os.path.join(OUT, out_name)
    cmd = ["ffmpeg", "-y", "-framerate", str(T.FPS), "-i", os.path.join(frames_dir, "f%04d.png")]
    wav_path = None
    if sound_events_fn:
        events = sound_events_fn()
        wav_path = os.path.join(OUT, "_%s_audio.wav" % state_name)
        T.zvuk_tablo_to_wav(wav_path, events, dur=dur + 0.3)
        cmd += ["-i", wav_path, "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", out_mp4]
    subprocess.run(cmd, check=True)
    print("клип:", out_mp4)
    return out_mp4


def build_s5_clip():
    st = T.STATES["S5"]

    def events():
        ev = []
        t0_nabor = st["nabor"]["t0"]
        for cell_i in range(4):
            seq = [" "] + T._char_sequence("2037", cell_i, "2037"[cell_i])
            cell_t0 = t0_nabor + cell_i * T.WAVE_GAP
            for k in range(len(seq) - 1):
                ev.append({"t": cell_t0 + k * T.FLIP_DUR, "type": "shelchok", "cell": cell_i})
        ev.append({"t": st["zazheg"]["t0"], "type": "zazhiganie"})
        return ev

    return _render_clip("S5", 2.0, "tablo_s5_v2.mp4", sound_events_fn=events)


def build_s38_clip():
    """3 с: зал пустеет ряд за рядом (от дальних к ближним — его правка v2 п.2), lyudi 1.0→0.0."""
    dur = 3.0

    def extras_fn(t):
        return {"zal_lyudi": max(0.0, 1.0 - t / dur)}

    return _render_clip("S38", dur, "tablo_s38_v2.mp4",
                         sound_events_fn=lambda: [{"t": 0.0, "type": "glukhoy_udar"}],
                         state_override={"extras_fn": extras_fn})


if __name__ == "__main__":
    build_sheet()
    build_s5_clip()
    build_s38_clip()
