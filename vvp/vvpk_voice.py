#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОМБИ, раздел 1: подменить реплики 3 и 19 на версию «без рублей» (долларовую).
Готовых отдельных клипов planeta_003.mp3/planeta_019.mp3 в релизе vvp2-voice НЕТ (там
только voice.wav — вся озвучка v2 одним файлом + timing.json с границами реплик) —
вырезаем эти два куска из voice.wav по timing.json (sverka.json подтверждает текст,
ball 0.937/1.0) и подставляем вместо старых seg_003.mp3/seg_019.mp3 из релиза v1 vvp-voice.

Вход:  релиз vvp-voice (v1: voice_clips.tar, replicas.json), релиз vvp2-voice (voice.wav, timing.json).
Выход: vvp/voice/replicas.json (текст+dur для №3,19 обновлены, остальное как в v1),
       релиз vvpk-voice (voice_clips.tar с заменёнными seg_003.mp3/seg_019.mp3 + replicas.json)."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, "voice")
CLIPS = os.path.join(VOICE, "clips")
REPO = os.environ.get("GITHUB_REPOSITORY", "")

NEW_TEXT = {
    3: "Представь пекаря. Он испёк хлеб и продал его за сто долларов. Всё. Эти сто долларов уже внутри ВВП.",
    19: "В деньгах ВВП подскочит. Но это не рост. Это надутый воздух. Поэтому из цифры вычищают инфляцию — и только тогда видно правду.",
}


def sh(*a, **kw):
    print("+", " ".join(a), flush=True)
    subprocess.run(a, check=True, **kw)


def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return round(float(out), 3)


def main():
    os.makedirs(CLIPS, exist_ok=True)
    # 1) клипы и replicas.json v1
    sh("gh", "release", "download", "vvp-voice", "-R", REPO, "-p", "voice_clips.tar", "-p", "replicas.json",
       "--clobber", "-D", VOICE)
    # ВАЖНО: тар v1 уже содержит путь "voice/clips/..." (собран как `tar cf ... voice/clips` из vvp/) —
    # распаковывать его нужно в vvp/ (HERE), а не в vvp/voice/ (VOICE), иначе двойная вложенность
    # vvp/voice/voice/clips/... и sound.py не находит клипы (круг правок после «нет озвучки»).
    sh("tar", "xf", os.path.join(VOICE, "voice_clips.tar"), "-C", HERE)
    reps = json.load(open(os.path.join(VOICE, "replicas.json"), encoding="utf-8"))
    # 2) материал vvp2-voice (voice.wav + timing.json) и вырезка реплик 3,19
    tmp = os.path.join(HERE, "vvp2voice_tmp")
    os.makedirs(tmp, exist_ok=True)
    sh("gh", "release", "download", "vvp2-voice", "-R", REPO, "-p", "voice.wav", "-p", "timing.json",
       "--clobber", "-D", tmp)
    timing = {r["n"]: r for r in json.load(open(os.path.join(tmp, "timing.json"), encoding="utf-8"))}
    wav = os.path.join(tmp, "voice.wav")
    for n in (3, 19):
        r = timing[n]
        t0 = max(0.0, r["start"] - 0.04)
        t1 = r["end"] + 0.04
        dst = os.path.join(CLIPS, "seg_%03d.mp3" % n)
        sh("ffmpeg", "-y", "-v", "error", "-ss", str(t0), "-to", str(t1), "-i", wav,
           "-c:a", "libmp3lame", "-q:a", "2", dst)
        for rep in reps:
            if rep["n"] == n:
                rep["text"] = NEW_TEXT[n]
                rep["dur"] = dur(dst)
    json.dump(reps, open(os.path.join(VOICE, "replicas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("реплики 3,19 заменены: дл. %.2f с / %.2f с" % (
        next(r["dur"] for r in reps if r["n"] == 3), next(r["dur"] for r in reps if r["n"] == 19)))
    # 3) релиз vvpk-voice
    tarpath = os.path.join(VOICE, "voice_clips.tar")
    # тот же путь в архиве, что у v1 ("voice/clips/..."), иначе concat.yml снова не найдёт клипы
    sh("tar", "cf", tarpath, "-C", HERE, "voice/clips")
    sh("bash", "-c",
       'gh release view vvpk-voice -R "%s" >/dev/null 2>&1 || '
       'gh release create vvpk-voice -R "%s" -t "ВВП КОМБИ — голос" -n "реплики 3,19 без рублей"' % (REPO, REPO))
    sh("gh", "release", "upload", "vvpk-voice", tarpath, os.path.join(VOICE, "replicas.json"), "-R", REPO, "--clobber")


if __name__ == "__main__":
    main()
