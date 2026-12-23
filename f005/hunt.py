#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Поиск свободной хроники/фото на Викискладе под F005 «Дудаев и Лебедь» (в облаке). Выход: hunt/manifest.json + hunt/<тема>_sheet_N.jpg
(миниатюры с номерами — выбирать глазами), потом hunt.py --get <номера> качает оригиналы в hunt/get/."""
import json, os, sys, time, urllib.parse, urllib.request, io
from PIL import Image, ImageDraw

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "f005-kino-dok/1.0 (archival research; contact: github andrey6908-lgtm)"}
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "hunt")
os.makedirs(OUT, exist_ok=True)

Q = {
 "DUD": ["Dzhokhar Dudayev", "Dudayev 1994", "Dudayev press conference", "Chechen President Dudayev", "Grozny 1995 Evstafiev", "Grozny January 1995",
         "Chechnya war 1995 Evstafiev", "Russian soldiers Chechnya 1995", "Grozny presidential palace 1995", "Chechen fighters 1995 Evstafiev", "Grozny ruins 1995"],
 "LEB": ["Alexander Lebed", "Lebed general 1996", "Lebed Khasavyurt", "Lebed Maskhadov Khasavyurt 1996", "Lebed Security Council 1996", "Lebed Krasnoyarsk",
         "Vladimir Putin with Alexander Lebed", "Lebed 1998", "Lebed Yeltsin 1996", "Lebed campaign 1996", "Aleksandr Lebed monument", "Lebed stamp"],
 "ELC": ["Boris Yeltsin 1995", "Yeltsin 1996 RIAN", "Yeltsin Kremlin 1996", "Yeltsin election 1996", "Yeltsin Kuchma 1997", "Yeltsin Kuchma treaty Kyiv",
         "Yeltsin Chernomyrdin 1995", "Yeltsin Grachev 1995", "Kremlin Senate building", "Kremlin night Moscow 1990s"],
 "KOZ": ["Andrei Kozyrev", "Kozyrev 1995", "Kozyrev minister", "Kozyrev Christopher 1995", "Kozyrev Warren Christopher", "Russian Foreign Ministry building Smolenskaya",
         "Yevgeny Primakov 1996", "Primakov Kozyrev"],
 "LUZ": ["Yuri Luzhkov 1996", "Luzhkov 1997", "Luzhkov Sevastopol", "Luzhkov Moscow mayor 1990s", "Luzhkov RIAN archive"],
 "KRM": ["Crimea 1994", "Simferopol 1990s", "Yuriy Meshkov", "Crimean parliament Simferopol", "Supreme Council of Crimea", "Sevastopol 1990s", "Sevastopol bay 1996",
         "Black Sea Fleet 1995", "Black Sea Fleet ships 1990s", "Sevastopol Black Sea Fleet headquarters", "Russian Black Sea Fleet Moskva cruiser", "Sevastopol Grafskaya pier",
         "Ukrainian Navy 1990s", "Ukrainian Verkhovna Rada 1990s", "Leonid Kuchma 1995", "Kuchma 1996", "Kravchuk 1994"],
 "SOV": ["Federation Council Russia 1996", "Russian State Duma 1996 session", "State Duma building Okhotny Ryad", "Russian Duma 1995 RIAN", "Supreme Soviet Russia 1993",
         "Russian parliament 1996 vote", "Kremlin Georgievsky hall 1995"],
 "VID": ["Yeltsin video 1996", "Chechnya 1995 video", "Grozny 1995 footage", "Boris Yeltsin speech webm", "Russia 1996 election footage", "Sevastopol footage",
         "Black Sea Fleet video", "Kremlin footage 1990s", "Yeltsin Clinton 1995 video", "Clinton Yeltsin Hyde Park 1995", "Moscow 1995 footage", "Chechnya footage NARA"],
}


def api(params):
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    for a in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa
            time.sleep(3 + 5 * a)
    return {}


def search(q, n=10):
    r = api(dict(action="query", list="search", srsearch=q + " filetype:bitmap|video", srnamespace=6, srlimit=n))
    return [h["title"] for h in r.get("query", {}).get("search", [])]


def info(titles):
    out = []
    for i in range(0, len(titles), 40):
        r = api(dict(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=480))
        for p in r.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            if not ii:
                continue
            em = ii.get("extmetadata", {})
            out.append(dict(title=p["title"], url=ii.get("url"), thumb=ii.get("thumburl"), w=ii.get("width"), h=ii.get("height"), mime=ii.get("mime"),
                            license=em.get("LicenseShortName", {}).get("value"), date=em.get("DateTimeOriginal", {}).get("value", "")[:40],
                            author=(em.get("Artist", {}).get("value") or "")[:80], desc=(em.get("ImageDescription", {}).get("value") or "")[:160]))
    return out


def thumb(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    except Exception:
        return Image.new("RGB", (480, 270), (40, 40, 40))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--get":
        man = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))
        os.makedirs(os.path.join(OUT, "get"), exist_ok=True)
        for n in sys.argv[2:]:
            it = man[int(n)]
            ext = os.path.splitext(it["url"])[1].lower()
            dst = os.path.join(OUT, "get", "%s_%03d%s" % (it["piece"], int(n), ext))
            req = urllib.request.Request(it["url"], headers=UA)
            with urllib.request.urlopen(req, timeout=600) as r, open(dst, "wb") as f:
                f.write(r.read())
            print("got", dst, os.path.getsize(dst))
        return
    man = []
    seen = set()
    for piece, qs in Q.items():
        titles = []
        for q in qs:
            for t in search(q):
                if t not in seen:
                    seen.add(t)
                    titles.append(t)
            time.sleep(0.5)
        items = info(titles)
        items = [it for it in items if it["url"] and ((it["mime"] or "").startswith("video") or (it["w"] or 0) >= 1400)]
        for it in items:
            it["piece"] = piece
        start = len(man)
        man.extend(items)
        print(piece, "кандидатов:", len(items), flush=True)
        # листы по 40 (8×5), номер в углу
        for s in range(0, len(items), 40):
            chunk = items[s:s + 40]
            W, H = 480, 270
            sheet = Image.new("RGB", (8 * W, 5 * (H + 26)), (0, 0, 0))
            d = ImageDraw.Draw(sheet)
            for j, it in enumerate(chunk):
                im = thumb(it["thumb"] or it["url"]).resize((W, H))
                x, y = (j % 8) * W, (j // 8) * (H + 26)
                sheet.paste(im, (x, y))
                tag = "%d %s %s %s" % (start + s + j, "VID" if (it["mime"] or "").startswith("video") else "%dpx" % (it["w"] or 0), (it["license"] or "")[:12], it["date"][:10])
                d.text((x + 6, y + H + 6), tag, fill=(255, 220, 0))
            sheet.save(os.path.join(OUT, "%s_sheet_%d.jpg" % (piece, s // 40 + 1)), quality=80)
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("всего", len(man))


if __name__ == "__main__":
    main()
