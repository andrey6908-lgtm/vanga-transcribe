#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП-2: скачать материал из vvp2/assets.json (Commons + 2 находки агента kod, круг 2) в
vvp2/archiv/, перекодировать webm→mp4 1080p25, измерить, собрать katalog_video.json; гейт качества
п.1.2.1 брифа — асcет ниже порога (фото <1600px, видео <1000px) обязан быть помечен kontejner/
force_container в assets.json, иначе стоп. Генерации (pirog.png/podlozhka.png) сюда не входят —
их кладёт gh release upload отдельно (они лежат на H:, не в Commons).
  python3 vvp2/fetch.py"""
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIV = os.path.join(HERE, "archiv")
PORTRET_FOTO, PORTRET_VIDEO = 1600, 1000


def ffprobe_size(path):
    out = subprocess.run(["ffmpeg", "-nostdin", "-i", path], capture_output=True, text=True).stderr
    import re
    m = re.search(r"(?:Video:|Stream.*Video:).*?(\d{2,5})x(\d{2,5})", out)
    if m:
        return int(m.group(1)), int(m.group(2))
    raise RuntimeError("FETCH: ffmpeg не видит размер у %s" % path)


def ffprobe_duration(path):
    """длительность исходника в секундах (для гейта «длинный ролик — резать фрагмент»)."""
    out = subprocess.run(["ffmpeg", "-nostdin", "-i", path], capture_output=True, text=True).stderr
    import re
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out)
    if not m:
        return None
    hh, mm, ss = m.groups()
    return int(hh) * 3600 + int(mm) * 60 + float(ss)


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "vvp2-fetch/1.0 (kod agent; contact: cptand@gmail.com)"})
    with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
        f.write(r.read())


def main():
    os.makedirs(ARCHIV, exist_ok=True)
    assets = json.load(open(os.path.join(HERE, "assets.json"), encoding="utf-8"))
    katalog = []
    bad = []
    for a in assets:
        aid, typ, url = a["id"], a["type"], a["url"]
        tmp = os.path.join(ARCHIV, aid + ".src")
        print("СКАЧИВАЮ", aid, url)
        download(url, tmp)
        if typ == "video":
            out = os.path.join(ARCHIV, aid + ".mp4")
            # гейт «длинный исходник не перекодировать целиком» (круг 5, после падения hronika_rynok_
            # london: релиз GitHub не берёт ассет ≥2 ГБ, а полное перекодирование многоминутного 4K-
            # ролика в 1080p25 легко превышает лимит): длиннее 120 с — режем фрагмент ДО кодирования
            # (-ss/-t перед -i, быстрый seek); фрагмент берётся из assets.json "fragment": [старт,
            # длительность], без него — первые 60 с.
            dur0 = ffprobe_duration(tmp)
            frag = a.get("fragment")
            trim = []
            if frag:
                trim = ["-ss", str(frag[0]), "-t", str(frag[1])]
            elif dur0 is not None and dur0 > 120:
                trim = ["-ss", "0", "-t", "60"]
            # перекодировать в mp4 1080p25 (п.4а брифа): даже если источник уже mp4 — приводим к
            # единому fps/масштабу, декодер ядра читает любой контейнер, который понимает ffmpeg,
            # но ровный 1080p25 меньше весит и ведёт себя предсказуемо на всех воркерах рендера.
            subprocess.run(["ffmpeg", "-y", "-nostdin", "-loglevel", "error"] + trim + ["-i", tmp,
                            "-vf", "scale=-2:min(1080\\,ih):flags=lanczos", "-r", "25",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", out], check=True)
            os.remove(tmp)
        else:
            out = os.path.join(ARCHIV, aid + ".jpg")
            os.rename(tmp, out)
        w, h = ffprobe_size(out)
        porog = PORTRET_VIDEO if typ == "video" else PORTRET_FOTO
        nizko = w < porog
        razresheno = bool(a.get("kontejner") or a.get("force_container"))
        if nizko and not razresheno:
            bad.append("%s: %dx%d < %dpx, не помечен kontejner/force_container" % (aid, w, h, porog))
        katalog.append({"id": aid, "scena": a.get("scena"), "type": typ, "width": w, "height": h,
                        "kontejner": nizko, "istochnik": a.get("istochnik"), "licenziya": a.get("licenziya")})
        print("  %s: %dx%d%s" % (aid, w, h, " (контейнер)" if nizko else ""))
    json.dump(katalog, open(os.path.join(HERE, "katalog_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if bad:
        print("ГЕЙТ КАЧЕСТВА (п.1.2.1): %d нарушений" % len(bad))
        print("\n".join(bad))
        sys.exit(1)
    print("FETCH: %d файлов, гейт качества чист" % len(katalog))


if __name__ == "__main__":
    main()
