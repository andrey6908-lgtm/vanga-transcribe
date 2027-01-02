#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОХОТА ЗА МАТЕРИАЛОМ: поиск свободного фото/видео на Викискладе для текущего фильма (в облаке).
Запросы — из <papka>/hunt_zaprosy.json (группы = ключи словаря: строки — это поисковые фразы в
режиме search, названия категорий Викисклада в режиме cat). Выход: hunt/<mode>/manifest.json +
<группа>_sheet_N.jpg — листы миниатюр с номером/размером/лицензией под плиткой (выбирать глазами);
потом `--get <номера>` качает выбранные оригиналы (через кэш миниатюр, как и выбор листов) в
hunt/<mode>/get/. По образцу f001/hunt.py (f001/ не трогать — общий инструмент сделан отдельно).
  KINO_PROEKT=<proekt.json> HUNT_MODE=search|cat python3 -m yadro.hunt [--get <номера>...]"""
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw

from yadro.proekt import P

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "yadro-kino-dok/1.0 (archival research; contact: github andrey6908-lgtm)"}
MODE = os.environ.get("HUNT_MODE", "search")
OUT = P.path("hunt", MODE)
os.makedirs(OUT, exist_ok=True)
MIN_W = int(P.get("hunt_min_px", 1400))          # отсев мелких кадров по ширине
PAUZA = 1.0                                       # Викисклад отвечает 429 на частые запросы
Q = json.load(open(P.path("hunt_zaprosy.json"), encoding="utf-8"))


def api(params):
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    for a in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:  # noqa
            time.sleep(3 + 5 * a)
    return {}


def catfiles(cat, n=40, depth=1):
    out = []
    r = api(dict(action="query", list="categorymembers", cmtitle="Category:" + cat, cmtype="file", cmlimit=n))
    out += [m["title"] for m in r.get("query", {}).get("categorymembers", [])]
    time.sleep(PAUZA)
    if depth > 0 and len(out) < n:
        r2 = api(dict(action="query", list="categorymembers", cmtitle="Category:" + cat, cmtype="subcat", cmlimit=8))
        time.sleep(PAUZA)
        for sc in r2.get("query", {}).get("categorymembers", []):
            out += catfiles(sc["title"].split(":", 1)[1], n=15, depth=depth - 1)
            if len(out) >= n:
                break
    return out[:n]


def search(q, n=10):
    r = api(dict(action="query", list="search", srsearch=q + " filetype:bitmap|video", srnamespace=6, srlimit=n))
    return [h["title"] for h in r.get("query", {}).get("search", [])]


def info(titles):
    out = []
    for i in range(0, len(titles), 40):
        r = api(dict(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=480))
        time.sleep(PAUZA)
        for p in r.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            if not ii:
                continue
            em = ii.get("extmetadata", {})
            out.append(dict(title=p["title"], url=ii.get("url"), thumb=ii.get("thumburl"), w=ii.get("width"), h=ii.get("height"), mime=ii.get("mime"),
                            license=em.get("LicenseShortName", {}).get("value"), date=em.get("DateTimeOriginal", {}).get("value", "")[:40],
                            author=(em.get("Artist", {}).get("value") or "")[:80], desc=(em.get("ImageDescription", {}).get("value") or "")[:160]))
    return out


def svobodna(it):
    """свободная лицензия: короткое имя лицензии есть и не выглядит как несвободное использование."""
    lic = (it.get("license") or "").strip().lower()
    if not lic:
        return False
    return not any(s in lic for s in ("non-free", "fair use", "copyrighted", "all rights reserved"))


def thumb(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    except Exception:
        return Image.new("RGB", (480, 270), (40, 40, 40))


def delat_get(nomera):
    man = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))
    dst_dir = os.path.join(OUT, "get")
    os.makedirs(dst_dir, exist_ok=True)
    for n in nomera:
        it = man[int(n)]
        url = it["url"].split("?")[0]
        ext = os.path.splitext(it["title"])[1].lower() or os.path.splitext(url)[1].lower()
        is_video = (it.get("mime") or "").startswith("video")
        # фото — через кэш миниатюр Викисклада шириной ≤2560 px (оригиналы отдаются медленно и с отказами 429)
        urls = [url]
        m_px = re.search(r"/(\d+)px-", it.get("thumb") or "")
        if not is_video and m_px:      # миниатюра бывает 480px или 500px — берём любую ширину
            wpx = min(2560, int(it.get("w") or 2560))
            urls = [it["thumb"].split("?")[0].replace("/%spx-" % m_px.group(1), "/%dpx-" % wpx), url]
            if ext in (".png", ".tif", ".tiff"):
                urls[0] += "" if urls[0].endswith(".jpg") else ".jpg"
                ext = ".jpg"
        dst = os.path.join(dst_dir, "%s%03d_%s%s" % (MODE[0], int(n), it["piece"], ext))
        if os.path.exists(dst) and os.path.getsize(dst) > 1000:
            continue
        for a in range(4):
            try:
                req = urllib.request.Request(urls[min(a, len(urls) - 1)], headers=UA)
                with urllib.request.urlopen(req, timeout=900) as r, open(dst, "wb") as f:
                    f.write(r.read())
                print("got", os.path.basename(dst), os.path.getsize(dst), flush=True)
                break
            except urllib.error.HTTPError as e:
                print("  retry", n, e.code, flush=True)
                time.sleep(4 * (a + 1))
            except Exception as e:  # noqa
                print("  retry", n, str(e)[:60], flush=True)
                time.sleep(10)
        else:
            print("FAILED", n, it["title"], flush=True)
        time.sleep(PAUZA)
        if os.environ.get("HUNT_FLUSH") and sum(1 for _ in os.listdir(dst_dir)) % 25 == 0:
            os.system(os.environ["HUNT_FLUSH"])


def delat_poisk():
    man = []
    seen = set()
    for piece, qs in Q.items():
        titles = []
        for q in qs:
            for t in (catfiles(q) if MODE == "cat" else search(q)):
                if t not in seen:
                    seen.add(t)
                    titles.append(t)
            time.sleep(PAUZA)
        items = info(titles)
        items = [it for it in items if it["url"] and ((it["mime"] or "").startswith("video") or (it["w"] or 0) >= MIN_W)
                 and (it["mime"] or "") not in ("image/svg+xml", "application/pdf", "image/gif") and svobodna(it)]
        for it in items:
            it["piece"] = piece
        start = len(man)
        man.extend(items)
        print(piece, "кандидатов:", len(items), flush=True)
        # листы по 40 (8×5), номер + размер/лицензия в углу
        for s in range(0, len(items), 40):
            chunk = items[s:s + 40]
            W, H = 480, 270
            sheet = Image.new("RGB", (8 * W, 5 * (H + 26)), (0, 0, 0))
            d = ImageDraw.Draw(sheet)
            for j, it in enumerate(chunk):
                im = thumb(it["thumb"] or it["url"]).resize((W, H))
                x, y = (j % 8) * W, (j // 8) * (H + 26)
                sheet.paste(im, (x, y))
                tag = "%d %s %s %s" % (start + s + j, "VID" if (it["mime"] or "").startswith("video") else "%dpx" % (it["w"] or 0), (it["license"] or "")[:14], it["date"][:10])
                d.text((x + 6, y + H + 6), tag, fill=(255, 220, 0))
            sheet.save(os.path.join(OUT, "%s_sheet_%d.jpg" % (piece, s // 40 + 1)), quality=80)
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("всего", len(man), flush=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--get":
        delat_get(sys.argv[2:])
    else:
        delat_poisk()


if __name__ == "__main__":
    main()
