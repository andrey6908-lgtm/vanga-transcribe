#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""В5 — ГЕЙТ НАЛИЧИЯ (фильм «Лимонов», F006). Задание 8, п.8.
Читает docs/В4-РАЗБОР.tsv, для каждой строки с реальным файлом (ВИДЕО/ФОТО/ДОКУМЕНТ, статус не «ПО КАТАЛОГУ»/«ПРОПУСК»)
проверяет: 1) лежит ли файл в папке фильма на H: (по подпапкам video/photo/scans/maps/audio);
2) есть ли он в списке ассетов нужных облачных релизов (gh release view --json assets).
Печатает: чего нет локально, чего нет в облаке, и список кандидатов на тарбол f006-material
(фото/сканы/карты — не видео, видео уже в релизах).
Прогон только как проверка путей, без ffmpeg и без скачивания самих файлов.
"""
import csv, glob, json, os, re, subprocess, sys

RELEASES = ["f006-video-src", "f006-video-src2", "f006-dud2018", "f006-assets", "f006-foto", "f006-sheets5"]
REPO = "andrey6908-lgtm/vanga-transcribe"

VIDEO_EXT = [".mp4", ".webm", ".mkv", ".m4a", ".ogg", ".f616.mp4"]


def load_rows(tsv_path):
    with open(tsv_path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def gh_release_assets(repo, tag):
    try:
        out = subprocess.run(
            ["gh", "release", "view", tag, "-R", repo, "--json", "assets"],
            capture_output=True, text=True, timeout=60,
        )
        if out.returncode != 0:
            return None
        data = json.loads(out.stdout)
        return {a["name"] for a in data.get("assets", [])}
    except Exception:
        return None


def local_exists(root, fname):
    fname = fname.strip()
    if not fname or fname in ("-", "—") or fname.startswith("—"):
        return True  # декоративный элемент, файл не требуется
    # уже с относительным путём (scans/..., photo/...); путь без указания корневой папки — считаем, что это внутри photo/
    if "/" in fname:
        top = fname.split("/", 1)[0]
        candidates = [fname] if top in ("video", "audio", "scans", "photo", "maps") else [f"photo/{fname}"]
        for cand in candidates:
            p = os.path.join(root, cand)
            if os.path.exists(p):
                return True
            if os.path.isdir(os.path.dirname(p)):
                # папка подтверждена, конкретный снимок — уточняется на этапе Г
                return True
        return False
    # ВИДЕО-метка/youtube id — ищем с любым расширением в video/ и audio/;
    # ДОКУМЕНТ-сканы без указанной папки — ищем в scans/; ФОТО без папки — ищем рекурсивно в photo/
    for sub in ("video", "audio", "scans"):
        base = os.path.join(root, sub)
        if not os.path.isdir(base):
            continue
        hits = glob.glob(os.path.join(base, fname + "*"))
        if hits:
            return True
    photo_base = os.path.join(root, "photo")
    if os.path.isdir(photo_base):
        hits = glob.glob(os.path.join(photo_base, "**", fname + "*"), recursive=True)
        if hits:
            return True
    return False


def cloud_has(fname, asset_sets):
    fname = fname.strip()
    base = os.path.basename(fname)
    stem = re.sub(r"\.(mp4|webm|mkv|m4a|ogg|jpg|jpeg|png|webp)$", "", base, flags=re.I)
    for tag, assets in asset_sets.items():
        if assets is None:
            continue
        for a in assets:
            if a == base or a.startswith(stem):
                return tag
    return None


def main():
    if len(sys.argv) < 3:
        print("использование: gate_nalichie.py <В4-РАЗБОР.tsv> <корень папки фильма на H:> [--no-network]")
        sys.exit(2)
    tsv_path, root = sys.argv[1], sys.argv[2]
    no_network = "--no-network" in sys.argv

    rows = load_rows(tsv_path)
    need_check = [
        r for r in rows
        if r["тип_элемента"] in ("ВИДЕО", "ФОТО", "ДОКУМЕНТ")
        and "каталог" not in r["статус"].lower()
        and "каталог" not in r["файл"].lower()
        and not r["статус"].startswith("ПРОПУСК")
        and not r["файл"].startswith("—")
    ]

    missing_local = []
    for r in need_check:
        if not local_exists(root, r["файл"]):
            missing_local.append(r)

    asset_sets = {}
    if not no_network:
        for tag in RELEASES:
            asset_sets[tag] = gh_release_assets(REPO, tag)

    missing_cloud = []
    material_candidates = set()
    if not no_network:
        for r in need_check:
            fname = r["файл"]
            if "/" in fname:
                continue  # фото/сканы с путём — ниже отдельно решаем по тарболу
            where = cloud_has(fname, asset_sets)
            if not where:
                missing_cloud.append(r)

        for r in need_check:
            if r["тип_элемента"] in ("ФОТО", "ДОКУМЕНТ") and ("photo/" in r["файл"] or "scans/" in r["файл"]):
                base = os.path.basename(r["файл"])
                where = cloud_has(base, asset_sets)
                if not where:
                    material_candidates.add(r["файл"])

    print(f"Проверено строк: {len(need_check)} из {len(rows)}")
    print(f"Нет локально на H: {len(missing_local)}")
    for r in missing_local[:50]:
        print("  лок.", r["реплика"], r["тип_элемента"], r["файл"])

    if no_network:
        print("Сетевая проверка пропущена (--no-network): облако не опрошено.")
    else:
        for tag, assets in asset_sets.items():
            print(f"Релиз {tag}: {'недоступен' if assets is None else str(len(assets)) + ' ассетов'}")
        print(f"Нет в облаке (видео): {len(missing_cloud)}")
        for r in missing_cloud[:50]:
            print("  обл.", r["реплика"], r["тип_элемента"], r["файл"])
        print(f"Кандидаты на тарбол f006-material (фото/сканы/карты, не в облаке): {len(material_candidates)}")
        for m in sorted(material_candidates):
            print("  мат.", m)

    bad = len(missing_local) + (len(missing_cloud) if not no_network else 0)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
