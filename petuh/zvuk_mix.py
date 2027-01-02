"""Звуковая дорожка первой минуты: голос + звук кусков хроники (тихо) + звуки сервиса + фортепианные ноты кодом + низкий фон."""
import json, os, subprocess, numpy as np
SR = 48000; J = json.load(open("minuta_run.json", encoding="utf-8")); T = J["konec"]; N = int(T * SR); mix = np.zeros(N, np.float32)
def dec(p): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
def put(a, t, g=1.0, fade=0.01):
    i = int(t * SR); n = min(len(a), N - i)
    if n <= 0 or i < 0: return
    a = a[:n].astype(np.float32) * g; f = max(1, min(int(fade * SR), n // 2)); a[:f] *= np.linspace(0, 1, f, dtype=np.float32); a[-f:] *= np.linspace(1, 0, f, dtype=np.float32); mix[i:i + n] += a
put(dec("proba_planeta.mp3"), 0, 1.0)
for k in J["kadry"]:
    p = "a/%s.f32" % k["id"]
    if k.get("audio") and os.path.exists(p): put(np.fromfile(p, np.float32), k["t0"], k["audio"], 0.05)
net = []
for z in J["zvuki"]:
    p = "zvuk/%s.mp3" % z["f"]
    if os.path.exists(p): put(dec(p), z["t"], z["g"], 0.005)
    else: net.append(z["f"])
if net: print("НЕТ ЗВУКОВ СЕРВИСА:", sorted(set(net)))
def piano(midi, dur=3.2):
    f = 440 * 2 ** ((midi - 69) / 12); t = np.arange(int(dur * SR)) / SR; x = np.zeros_like(t)
    for h, amp in ((1, 1), (2, .45), (3, .22), (4, .1), (5, .05)): x += amp * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.0 + h * 0.9))
    x *= (1 - np.exp(-t * 400)); return (x / np.max(np.abs(x))).astype(np.float32)
for n in J["noty"]: put(piano(n["n"]), n["t"], 0.15)
pad = dec("zvuk/fon_struny.mp3") if os.path.exists("zvuk/fon_struny.mp3") else None
for f in J["fon"]:
    n = int((f["t1"] - f["t0"]) * SR)
    if pad is not None and len(pad) > SR: a = np.resize(pad, n)
    else:
        t = np.arange(n) / SR; a = (np.sin(2 * np.pi * 55 * t) + .6 * np.sin(2 * np.pi * 82.4 * t + .3) + .35 * np.sin(2 * np.pi * 110.3 * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.09 * t)); a = (a / np.max(np.abs(a))).astype(np.float32)
    put(a, f["t0"], f["g"], 1.4)
pk = float(np.max(np.abs(mix))); mix = mix / pk * 0.95 if pk > 0.95 else mix
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", "mix.wav"], input=mix.tobytes(), check=True)
print("дорожка: %.1f с, пик %.2f" % (T, pk))
