#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Поиск свободной хроники/фото на Викискладе под К4–К9 (в облаке). Выход: hunt/manifest.json + hunt/K4..K9_sheet_N.jpg
(миниатюры с номерами — выбирать глазами), потом hunt.py --get <номера> качает оригиналы в hunt/get/."""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error, io
from PIL import Image, ImageDraw

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "f001-kino-dok/1.0 (archival research; contact: github andrey6908-lgtm)"}
HERE = os.path.dirname(os.path.abspath(__file__))
MODE = os.environ.get("HUNT_MODE", "search")
OUT = os.path.join(HERE, "hunt", MODE)
os.makedirs(OUT, exist_ok=True)

Q = {
 "K4": ["Boris Yeltsin 1992", "Leonid Kravchuk 1992", "Yeltsin Kravchuk Dagomys", "Black Sea Fleet 1992", "RIAN archive Sevastopol fleet",
        "RIAN archive Supreme Soviet 1992", "Vladimir Lukin ambassador", "Kissinger 1992", "RIAN archive Kissinger", "Belavezha Accords",
        "Soviet flag lowered Kremlin 1991", "RIAN archive Yeltsin Kravchuk", "Crimea 1992", "RIAN archive Crimea Simferopol 1992", "Ukrainian Weekly 1992"],
 "K5": ["Brzezinski 2009", "Brzezinski 2013", "Brzezinski speech", "nuclear briefcase Cheget", "Russian oligarch yacht London", "Moscow City skyscrapers night",
        "Echo of Moscow studio", "Courchevel ski resort", "Mayfair London mansion", "Bank vault gold bars"],
 "K6": ["Kissinger 2014", "Kissinger Munich Security Conference", "Kissinger 2016", "Donetsk 2014", "Sloviansk 2014", "Donbass checkpoint 2014",
        "Kissinger Davos 2022", "Kyiv 2022 destroyed", "Kharkiv 2022 shelling", "The Atlantic magazine cover", "Mariupol 2022"],
 "K7": ["Ukraine Congress hearing 2015", "Brzezinski Senate hearing", "Obama Brussels 2014", "Poroshenko Congress 2014", "Javelin Ukraine 2018",
        "Trump Tower November 2016", "Kissinger Trump 2017", "Jared Kushner 2017", "Witkoff Putin", "Witkoff Kremlin 2025", "Time magazine cover Kushner",
        "Obama Situation Room 2014", "Capitol Hill night"],
 "K8": ["Istanbul talks 2022 Ukraine Russia", "Dolmabahce 2022 negotiations", "Zelensky Paris 2025 Macron", "Rubio Witkoff Paris 2025",
        "Geneva talks November 2025 Ukraine", "Berlin December 2025 Zelensky", "Witkoff Kushner Putin Kremlin", "Donbas front line 2025",
        "Pokrovsk 2025", "Zaporizhzhia nuclear plant", "Kherson 2023", "peace plan document signing", "Dmitriev Witkoff"],
 "K9": ["Kissinger 2023 100th birthday", "Kissinger Beijing 2023", "Sevastopol bay warships", "Sevastopol Black Sea Fleet 2014", "Brzezinski 2016",
        "Brzezinski funeral 2017", "Kissinger funeral", "Crimea bridge", "Kerch bridge opening 2018", "balance scales engraving"],
}

CAT = {
 "K4": ["Boris Yeltsin in 1992", "Leonid Kravchuk in 1992", "Boris Yeltsin in 1991", "Vladimir Lukin", "Black Sea Fleet", "Dissolution of the Soviet Union",
        "Belovezha Accords", "Henry Kissinger in 1992", "Henry Kissinger in the 1990s", "Supreme Soviet of Russia", "Leonid Kravchuk", "Sevastopol in 1992"],
 "K5": ["Zbigniew Brzezinski", "Zbigniew Brzezinski in 2014", "Zbigniew Brzezinski in 2010", "Zbigniew Brzezinski in 2009", "Cheget", "Moscow International Business Center at night",
        "Echo of Moscow", "Yachts in Monaco", "Courchevel", "Belgravia", "Gold bars"],
 "K6": ["Henry Kissinger in 2014", "Henry Kissinger in 2015", "Henry Kissinger in 2016", "Henry Kissinger in 2022", "Munich Security Conference 2014",
        "War in Donbass in 2014", "Donetsk in 2014", "Sloviansk in 2014", "Donetsk People's Republic in 2014", "Destroyed buildings in Kharkiv", "Kyiv in 2022",
        "Irpin in 2022", "Siege of Mariupol", "The Atlantic (magazine)", "The Spectator"],
 "K7": ["United States Congress in 2015", "Petro Poroshenko in the United States", "Zbigniew Brzezinski in 2011", "Donald Trump in November 2016",
        "Henry Kissinger in 2017", "Jared Kushner in 2017", "Steve Witkoff", "Kirill Dmitriev", "Barack Obama in Brussels", "Barack Obama in March 2014",
        "United States Capitol at night", "FGM-148 Javelin in Ukrainian service"],
 "K8": ["Russia–Ukraine peace negotiations (2022)", "Dolmabahçe Palace", "Russia–Ukraine peace negotiations (2025)", "Volodymyr Zelenskyy in April 2025",
        "Volodymyr Zelenskyy in November 2025", "Volodymyr Zelenskyy in December 2025", "Marco Rubio in 2025", "Steve Witkoff in 2025", "Vladimir Putin in December 2025",
        "Battle of Pokrovsk", "Zaporizhzhia Nuclear Power Plant", "Kramatorsk", "Sloviansk", "Donbas"],
 "K9": ["Henry Kissinger in 2023", "Death of Henry Kissinger", "Henry Kissinger in 2018", "Zbigniew Brzezinski in 2016", "Death of Zbigniew Brzezinski",
        "Sevastopol Bay", "Crimean Bridge", "Balance scales in art", "Zbigniew Brzezinski in 2015"],
}


def catfiles(cat, n=40, depth=1):
    out = []
    r = api(dict(action="query", list="categorymembers", cmtitle="Category:" + cat, cmtype="file", cmlimit=n))
    out += [m["title"] for m in r.get("query", {}).get("categorymembers", [])]
    if depth > 0 and len(out) < n:
        r2 = api(dict(action="query", list="categorymembers", cmtitle="Category:" + cat, cmtype="subcat", cmlimit=8))
        for sc in r2.get("query", {}).get("categorymembers", []):
            out += catfiles(sc["title"].split(":", 1)[1], n=15, depth=depth - 1)
            if len(out) >= n:
                break
    return out[:n]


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
            url = it["url"].split("?")[0]
            ext = os.path.splitext(it["title"])[1].lower() or os.path.splitext(url)[1].lower()
            is_video = (it.get("mime") or "").startswith("video")
            # фото — через кэш миниатюр Викисклада шириной ≤2560 px (оригиналы отдаются медленно и с отказами 429)
            urls = [url]
            if not is_video and it.get("thumb") and "/480px-" in it["thumb"]:
                wpx = min(2048, int(it.get("w") or 2048))
                urls = [it["thumb"].split("?")[0].replace("/480px-", "/%dpx-" % wpx), url]
                if ext in (".png", ".tif", ".tiff"):
                    urls[0] += ".jpg" if not urls[0].endswith(".jpg") else ""
                    ext = ".jpg"
            dst = os.path.join(OUT, "get", "%s%03d_%s%s" % (MODE[0], int(n), it["piece"], ext))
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
            time.sleep(0.5)
            got = sum(1 for f in os.listdir(os.path.join(OUT, "get")))
            if got % 25 == 0 and os.environ.get("HUNT_FLUSH"):
                os.system(os.environ["HUNT_FLUSH"])
        return
    man = []
    seen = set()
    for piece, qs in (CAT if MODE == "cat" else Q).items():
        titles = []
        for q in qs:
            for t in (catfiles(q) if MODE == "cat" else search(q)):
                if t not in seen:
                    seen.add(t)
                    titles.append(t)
            time.sleep(0.5)
        items = info(titles)
        items = [it for it in items if it["url"] and ((it["mime"] or "").startswith("video") or (it["w"] or 0) >= 1400) and (it["mime"] or "") not in ("image/svg+xml", "application/pdf", "image/gif")]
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
