#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт» — добор фото/документов (В1-В2).
Сбор через Яндекс.Картинки + Bing Images по списку запросов (ru+en) → оригиналы
≥ minw px → photo/<slug>/ + sources_dobor.tsv. Сток-банки и водяные знаки режутся.
Решений «какой снимок лучше» не принимает — только сбор с реестром, отбор режиссёром по листам.
"""
import sys, os, re, html, json, time, hashlib, struct, urllib.parse, urllib.request, ssl

ROOT = os.environ.get("SBOR_ROOT", "sbor_out")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "ru,en;q=0.8"}
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE

# Викисклад — запрещённый источник (его слово: фото — любые из Яндекса, Викисклад исключён)
BAN_HOST = ("wikimedia.org", "wikipedia.org", "ruwiki.ru", "wikiwand", "upload.wikimedia")
# фотобанки — запрещены (сток)
STOCK_HOST = ("shutterstock", "gettyimages", "alamy", "depositphotos", "istock", "dreamstime", "123rf")
# водяной знак виден по имени/URL
WATERMARK_HINT = ("watermark", "preview", "comp_", "wm_", "stock-photo", "image-id")


def banned(u: str) -> bool:
    ul = u.lower()
    if any(b in ul for b in BAN_HOST):
        return True
    if any(b in ul for b in STOCK_HOST):
        return True
    if any(w in ul for w in WATERMARK_HINT):
        return True
    return False


def get(url, timeout=25, limit=25_000_000):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read(limit), r.headers.get("Content-Type", "")


def yandex(q, pages=2):
    out = []
    for p in range(pages):
        url = "https://yandex.ru/images/search?text=%s&isize=large&p=%d" % (urllib.parse.quote(q), p)
        try:
            body, _ = get(url)
        except Exception as e:
            print("  yandex:", e); break
        h = html.unescape(body.decode("utf-8", "ignore"))
        if "captcha" in h.lower()[:20000] and "origUrl" not in h:
            print("  yandex: капча"); break
        for m in re.finditer(r'"origUrl":"([^"]+)"', h):
            u = m.group(1).replace("\\/", "/")
            if u not in out and not banned(u):
                out.append(u)
        time.sleep(2.0)
    return out


def bing(q, pages=1):
    """резервный движок, если Яндекс отдал капчу/пусто"""
    out = []
    for p in range(pages):
        url = "https://www.bing.com/images/search?q=%s&first=%d&qft=+filterui:imagesize-large" % (urllib.parse.quote(q), p * 35 + 1)
        try:
            body, _ = get(url)
        except Exception as e:
            print("  bing:", e); break
        h = html.unescape(body.decode("utf-8", "ignore"))
        for m in re.finditer(r'"murl":"([^"]+)"', h):
            u = m.group(1).replace("\\/", "/")
            if u not in out and not banned(u):
                out.append(u)
        time.sleep(2.0)
    return out


def size_of(data):
    try:
        if data[:2] == b"\xff\xd8":
            i = 2
            while i < len(data):
                if data[i] != 0xFF:
                    return None
                mk = data[i + 1]; ln = struct.unpack(">H", data[i + 2:i + 4])[0]
                if mk in (0xC0, 0xC1, 0xC2):
                    h2, w2 = struct.unpack(">HH", data[i + 5:i + 9]); return w2, h2
                i += 2 + ln
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            w2, h2 = struct.unpack(">II", data[16:24]); return w2, h2
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return (1200, 1200)
    except Exception:
        return None
    return None


def collect(it):
    slug, who, year, reps, queries, need, minw = (
        it["slug"], it["who"], it.get("year", ""), it.get("reps", ""), it["q"], it["need"], it.get("minw", 1000))
    d = os.path.join(ROOT, slug); os.makedirs(d, exist_ok=True)
    have = [f for f in os.listdir(d) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    hashes = set(); n = len(have)
    for f in have:
        hashes.add(hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest())
    tsv = open(os.path.join(ROOT, "sources_dobor.tsv"), "a", encoding="utf-8")
    searched = []
    if n >= need:
        print(slug, "уже", n); tsv.close(); return
    for q in queries:
        if n >= need:
            break
        got_this_q = 0
        urls = yandex(q)
        engine = "Яндекс.Картинки"
        if not urls:
            urls = bing(q); engine = "Bing Images"
        searched.append(q)
        print(" ", q, "(%s)" % engine, "→", len(urls), "ссылок")
        for u in urls:
            if n >= need or got_this_q >= 8:
                break
            try:
                data, ct = get(u, 20)
            except Exception:
                continue
            if len(data) < 40000:
                continue
            sz = size_of(data)
            if not sz or max(sz) < minw:
                continue
            hsh = hashlib.sha256(data).hexdigest()
            if hsh in hashes:
                continue
            hashes.add(hsh); n += 1; got_this_q += 1
            ext = ".png" if data[:4] == b"\x89PNG" else (".webp" if data[:4] == b"RIFF" else ".jpg")
            fn = "%s_%02d%s" % (slug, n, ext)
            open(os.path.join(d, fn), "wb").write(data)
            host = urllib.parse.urlparse(u).netloc
            tsv.write("\t".join([
                os.path.join(slug, fn), who, year, host, u, str(reps), engine, "%dx%d" % sz, q,
            ]) + "\n")
            tsv.flush()
            print("   +", fn, sz, host); time.sleep(1.0)
    if n < need:
        with open(os.path.join(ROOT, "ne_naideno.tsv"), "a", encoding="utf-8") as miss:
            miss.write("\t".join([slug, who, year, str(reps), "нашлось %d из %d" % (n, need), " | ".join(searched)]) + "\n")
        print(slug, "НЕ ДОБРАНО:", n, "из", need)
    tsv.close()


if __name__ == "__main__":
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    for it in plan:
        print("==", it["slug"], it["who"])
        collect(it)


def sheets(root):
    """контактные листы по папкам: root/_sheets/<slug>.jpg (5 в ряд, подпись — имя файла + размер)"""
    from PIL import Image, ImageDraw
    out = os.path.join(root, "_sheets"); os.makedirs(out, exist_ok=True)
    for slug in sorted(os.listdir(root)):
        d = os.path.join(root, slug)
        if not os.path.isdir(d) or slug.startswith("_"):
            continue
        fs = sorted(f for f in os.listdir(d) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
        if not fs:
            continue
        tw, th, cols = 420, 280, 5
        rows = (len(fs) + cols - 1) // cols
        sh = Image.new("RGB", (cols * tw, rows * (th + 28)), (20, 20, 20)); dr = ImageDraw.Draw(sh)
        for i, f in enumerate(fs):
            try:
                im = Image.open(os.path.join(d, f)).convert("RGB")
            except Exception:
                continue
            w0, h0 = im.size
            im.thumbnail((tw - 8, th - 8))
            x = (i % cols) * tw; y = (i // cols) * (th + 28)
            sh.paste(im, (x + 4, y + 4))
            dr.text((x + 6, y + th + 6), "%s  %dx%d" % (f, w0, h0), fill=(230, 230, 230))
        sh.save(os.path.join(out, slug + ".jpg"), quality=82)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "--sheets":
    sheets(ROOT)
