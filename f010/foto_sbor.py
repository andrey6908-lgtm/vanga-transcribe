import json, os, re, sys, time, urllib.request, urllib.parse

UA = "F010StalinFilm/1.0 (research; contact: cptand@gmail.com)"

def http_get(url, headers=None, retries=4):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            time.sleep(1.5)
            return data, None
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                time.sleep(15 * (i + 1))
                continue
            raise
    raise last

def og_image(url):
    data, ctype = http_get(url)
    html = data.decode("utf-8", "ignore")
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', html, re.I)
    return m.group(1) if m else None

def commons_category_files(cat, count):
    api = "https://commons.wikimedia.org/w/api.php?action=query&list=categorymembers&cmtitle=Category:%s&cmtype=file&cmlimit=50&format=json" % urllib.parse.quote(cat)
    data, _ = http_get(api)
    j = json.loads(data)
    names = [m["title"][5:] for m in j.get("query", {}).get("categorymembers", [])]
    out = []
    for n in names:
        if len(out) >= count:
            break
        low = n.lower()
        if "doctored" in low or "fake" in low:
            continue
        out.append("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(n))
    return out

def img_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception as e:
        return (0, 0)

def save(url, dest):
    data, ctype = http_get(url)
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)

def main():
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    outdir = "foto_out"
    os.makedirs(outdir, exist_ok=True)
    log = []
    for item in plan["items"]:
        iid = item["id"]
        subj = item.get("subject", "")
        try:
            urls = []
            if item["type"] == "file":
                urls = [(iid, item["url"])]
            elif item["type"] == "og_image":
                real = og_image(item["url"])
                if real:
                    if real.startswith("//"):
                        real = "https:" + real
                    urls = [(iid, real)]
                else:
                    log.append({"id": iid, "subject": subj, "status": "no_og_image", "page": item["url"]})
                    continue
            elif item["type"] == "category":
                files = commons_category_files(item["category"], item.get("count", 1) * 3)
                urls = [(iid + "_" + str(i), u) for i, u in enumerate(files)]
            for name, url in urls:
                ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".jpg"
                dest = os.path.join(outdir, re.sub(r"[^A-Za-z0-9_.-]", "_", name) + ext)
                try:
                    size_bytes = save(url, dest)
                    w, h = img_size(dest)
                    long_side = max(w, h)
                    ok = long_side >= 1000
                    log.append({"id": name, "subject": subj, "status": "ok" if ok else "too_small",
                                 "url": url, "w": w, "h": h, "bytes": size_bytes})
                    if not ok:
                        os.remove(dest)
                    if item["type"] == "category" and ok:
                        pass
                except Exception as e:
                    log.append({"id": name, "subject": subj, "status": "error", "url": url, "error": str(e)})
        except Exception as e:
            log.append({"id": iid, "subject": subj, "status": "error", "error": str(e)})

    # trim category downloads to requested count per original item, keep only ok ones in order
    with open(os.path.join(outdir, "log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print(json.dumps(log, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
