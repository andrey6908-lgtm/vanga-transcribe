#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009, этап Б7 (черновик, решение режиссёра не принимается здесь): music_plan.json — границы 14 блоков
по voice/timing.json (t0/t1 блока = начало первого и конец последнего речевого элемента блока) и список
НАЙДЕННЫХ в репозитории треков библиотеки музыки (f011/music/*.mp3, f001/zvuk/*.mp3 — пересечение по sha,
т.е. одна и та же библиотека лежит в обеих папках) с их реальной длительностью (ffprobe, в облаке, тут же).
Треки на блоки НЕ назначает (track: null везде) — это решение режиссёра.

Схема подключения (его слово 29.12, по образцу f005/f5.py run(frame_fn, sfx, music, music_start=0.0,
music_vol=0.08, duck_vol=0.03)): один трек (с произвольным стартовым смещением music_start внутри файла)
через atrim+afade(in 1.5с/out 1.2с), громкость по формуле volume='if(ducking_windows, duck_vol, music_vol)'
eval=frame — то есть НЕ константная громкость, а дакинг: duck_vol=0.03 во время окон подлинных врезок
(golos — оригинальная историческая запись, её не нужно глушить музыкой), music_vol=0.08 всё остальное время
(в т.ч. под диктором «Планета»/«Ольга» — там музыка и так тихая по основному уровню). Сама музыка здесь не
подключается и не сводится — это делает другой код (render9.py), это только опись + план границ блоков."""
import json, os, glob, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
V = os.path.join(HERE, "voice")
MUSIC_DIRS = [os.path.join(REPO, "f011", "music"), os.path.join(REPO, "f001", "zvuk")]

CHARACTER_BY_NAME = {
    "calm": "спокойный, лирический — для тихих/личных сцен",
    "eyes": "«Eyes of Glory» — триумфальный, героический подъём",
    "inception": "эпический, нарастающий, тревожно-масштабный",
    "mystery": "загадочный, напряжённый, для расследования/архивов",
    "tense": "тревожный, саспенс, для нарастающей угрозы",
    "topass": "«To Pass» — движение вперёд, решительный марш",
}


def ffprobe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 2)
    except ValueError:
        return None


def main():
    timing = json.load(open(os.path.join(V, "timing.json"), encoding="utf-8"))
    speak = [e for e in timing if e["kind"] in ("planeta", "olga", "golos")]
    seq = json.load(open(os.path.join(V, "sequence.json"), encoding="utf-8"))
    block_of_n = {e["n"]: e["block"] for e in seq if e.get("n") is not None}
    blocks = {}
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

    # опись треков: по sha256 содержимого, чтобы поймать дубли между f011/music и f001/zvuk (и среди самих
    # треков — calm/mystery/tense одного байтового размера 2 502 045, но это НЕ один и тот же файл: sha256
    # у всех трёх разный, проверено заранее по git blob sha репозитория)
    import hashlib
    seen_by_hash = {}
    tracks = []
    for d in MUSIC_DIRS:
        if not os.path.isdir(d):
            continue
        for p in sorted(glob.glob(os.path.join(d, "*.mp3"))):
            name = os.path.basename(p)
            key = name.rsplit(".", 1)[0].lower()
            if key not in CHARACTER_BY_NAME:
                continue  # короткие звуки склеек (click/scribble/swoosh/thud/tick/whoosh) — не музыка
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            rel = os.path.relpath(p, REPO)
            dup_of = seen_by_hash.get(h)
            if dup_of:
                # уже встречали этот же файл (та же библиотека лежит в двух папках) — не дублируем в описи,
                # только фиксируем второе место, где он лежит
                for t in tracks:
                    if t["sha256"] == h:
                        t["also_at"].append(rel)
                continue
            seen_by_hash[h] = rel
            size = os.path.getsize(p)
            dur = ffprobe_duration(p)
            tracks.append({"name": key, "path": rel, "size_bytes": size, "duration_s": dur,
                            "sha256": h, "also_at": [], "character_guess_by_name": CHARACTER_BY_NAME.get(key, "?")})

    same_size = {}
    for t in tracks:
        same_size.setdefault(t["size_bytes"], []).append(t["name"])
    size_note = "; ".join("%d байт: %s — разные файлы (sha256 разный), совпадение размера случайно" % (sz, ", ".join(names))
                            for sz, names in same_size.items() if len(names) > 1) or "совпадений размера нет"

    plan = {
        "blocks": out_blocks,
        "available_tracks": tracks,
        "note": "треки НЕ назначены на блоки — решение режиссёра. Найдено уникальных треков: %d (библиотека одна и та же в f011/music и f001/zvuk, по sha256; f001/zvuk дополнительно содержит короткие звуки склеек click/scribble/swoosh/thud/tick/whoosh, 2-12 КБ — это не музыка, в опись не включены). Проверка на дубль по байтовому размеру: %s. Схема подключения — f005/f5.py run(music, music_start, music_vol=0.08, duck_vol=0.03): музыка одна на всё, с дакингом (duck_vol во время подлинных врезок golos, music_vol — везде ещё, включая под диктором)." % (
            len(tracks), size_note),
    }
    json.dump(plan, open(os.path.join(V, "music_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("music_plan.json: блоков %d, уникальных треков %d" % (len(out_blocks), len(tracks)))
    for t in tracks:
        print("  %-10s %6.1f с  %s  %s" % (t["name"], t["duration_s"] or -1, t["path"], t["character_guess_by_name"]))


if __name__ == "__main__":
    main()
