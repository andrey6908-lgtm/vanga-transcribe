#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009, этап Б7 (черновик, решение режиссёра не принимается здесь): music_plan.json — границы 14 блоков
по voice/timing.json (t0/t1 блока = начало первого и конец последнего речевого элемента блока + стык к
соседнему блоку по середине обычного межблочного зазора) и список НАЙДЕННЫХ в репозитории аудиотреков,
подходящих на роль фоновой музыки (f009/music/*, если есть). Треки на блоки НЕ назначает (track: null везде).
Уровень/обрыв на выводе — уже зашиты в render9.mix_audio (volume=0.15 на всю дорожку, afade=in; под голос
звучит общий микс amix) — здесь это не меняется, только фиксируется как есть на сейчас."""
import json, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
MUSIC_DIR = os.path.join(HERE, "music")


def main():
    timing = json.load(open(os.path.join(V, "timing.json"), encoding="utf-8"))
    speak = [e for e in timing if e["kind"] in ("planeta", "olga", "golos")]
    blocks = {}
    # блок у элемента timing.json не хранится напрямую — берём из sequence.json по полю n
    seq = json.load(open(os.path.join(V, "sequence.json"), encoding="utf-8"))
    block_of_n = {e["n"]: e["block"] for e in seq if e.get("n") is not None}
    for e in speak:
        b = block_of_n.get(e["n"])
        if b is None:
            continue
        blocks.setdefault(b, []).append(e)
    out_blocks = []
    for b in sorted(blocks):
        els = blocks[b]
        t0 = min(e["start"] for e in els)
        t1 = max(e["end"] for e in els)
        out_blocks.append({"block": b, "t0": round(t0, 3), "t1": round(t1, 3), "track": None})

    tracks = []
    if os.path.isdir(MUSIC_DIR):
        for p in sorted(glob.glob(os.path.join(MUSIC_DIR, "*"))):
            name = os.path.basename(p)
            tracks.append({"file": name, "character_guess_by_name": name.rsplit(".", 1)[0]})

    plan = {"blocks": out_blocks, "available_tracks": tracks,
            "note": "треки НЕ назначены — решение режиссёра. Папка f009/music/ %s; уровень/fade — см. render9.mix_audio (volume=0.15, afade in=1.0с), это НЕ менялось." % (
                "найдена, треков: %d" % len(tracks) if tracks else "НЕ найдена в репозитории — библиотеки музыки для F009 пока нет")}
    json.dump(plan, open(os.path.join(V, "music_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("music_plan.json: блоков %d, треков найдено %d" % (len(out_blocks), len(tracks)))


if __name__ == "__main__":
    main()
