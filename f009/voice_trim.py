#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009, этап Б: из сырых клипов voice/clips/<id>.mp3 (ответ сервиса как есть) делает voice/rep/<id>.mp3 —
отдельная готовая реплика с запасом LEAD=0,30 с тишины перед первым словом (его правило, как в shah/voice_build.py
и f005) и коротким хвостом после последнего звука (TAIL_KEEP<=0,15 с — этого достаточно и для обычных реплик,
и для реплик, которые кончаются двоеточием перед репликой «Ольги» (по тексту это planeta_098 «…Это может
вызвать:» и planeta_107 «…Россия останется:» — в брифе они названы planeta_117/127, но под такими номерами в
тексте другие фразы; номер здесь определён ПО ТЕКСТУ реплики, он точнее случайно указанного номера строки) и
не должны иметь длинную тишину в хвосте. Дорожка целиком (voice.mp3/timeline.json) здесь НЕ собирается — только
отдельные реплики. Пишет voice/trim_report.json [{id, raw_dur, tail_silence_raw, final_dur}] — сколько тишины
было в хвосте сырого клипа у КАЖДОЙ реплики (отдельно отмечены planeta_098 и planeta_107)."""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
CLIPS = os.path.join(V, "clips")
REP = os.path.join(V, "rep")
SR = 48000
LEAD = 0.30
TAIL_KEEP = 0.15
HEAD_THR = 0.004


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                          capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save_mp3(a, path):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "libmp3lame", "-b:a", "192k", path], input=a.astype(np.float32).tobytes(), check=True)


def main():
    os.makedirs(REP, exist_ok=True)
    segs = json.load(open(os.path.join(V, "src", "segments.json"), encoding="utf-8"))
    report = []
    only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None
    for s in segs:
        sid = s["id"]
        if only and sid not in only:
            continue
        src = os.path.join(CLIPS, "%s.mp3" % sid)
        if not os.path.exists(src):
            print("нет клипа:", sid)
            continue
        a = load(src)
        raw_dur = len(a) / SR
        env = np.abs(a)
        idx = np.where(env > HEAD_THR)[0]
        if len(idx) == 0:
            tail_silence = raw_dur
            core = a
        else:
            last = idx[-1]
            tail_silence = raw_dur - last / SR
            s0 = idx[0]
            core = a[s0:min(len(a), last + int(TAIL_KEEP * SR))]
        fi = min(len(core), int(0.01 * SR))
        fo = min(len(core), int(0.03 * SR))
        core = core.copy()
        if fi:
            core[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
        if fo:
            core[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
        out = np.concatenate([np.zeros(int(LEAD * SR), np.float32), core])
        save_mp3(out, os.path.join(REP, "%s.mp3" % sid))
        final_dur = len(out) / SR
        report.append({"id": sid, "raw_dur": round(raw_dur, 3), "tail_silence_raw": round(tail_silence, 3), "final_dur": round(final_dur, 3)})
        print("%s: сырой %.2f с, тишины в хвосте было %.2f с, итог %.2f с" % (sid, raw_dur, tail_silence, final_dur))
    path = os.path.join(V, "trim_report.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for r in report:
        old[r["id"]] = r
    json.dump(old, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
