#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сбор фото через Яндекс.Картинки — стандарт «массив фото» 23.12 (см. matrona/sbor_yandex.py,
без изменений в механике, только свой план/реестр). Коммонс (Wikimedia) исключён жёстко."""
import sys, os, re, html, json, time, hashlib, struct, urllib.parse, urllib.request, ssl

ROOT = os.environ.get("FOTO_ROOT", "foto")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "uk,ru;q=0.9,en;q=0.5"}
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
BAN = ("wikimedia.org", "wikipedia.org", "ruwiki.ru", "wikiwand", "upload.wikimedia", "commons.wikimedia.org")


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
            if u not in out and not any(b in u for b in BAN):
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
                    hh, w = struct.unpack(">HH", data[i + 5:i + 9]); return w, hh
                i += 2 + ln
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            w, hh = struct.unpack(">II", data[16:24]); return w, hh
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return (1600, 1600)
    except Exception:
        return None
    return None


def collect(slug, what, queries, need, minw=1200, per_query=15):
    d = os.path.join(ROOT, slug); os.makedirs(d, exist_ok=True)
    have = [f for f in os.listdir(d) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    hashes = set(); n = len(have)
    for f in have:
        hashes.add(hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest())
    if n >= need:
        print(slug, "уже", n); return
    tsv = open(os.path.join(ROOT, "reestr.tsv"), "a", encoding="utf-8")
    for q in queries:
        if n >= need:
            break
        urls = yandex(q)[:per_query]
        print(" ", q, "->", len(urls), "кандидатов")
        for u in urls:
            if n >= need:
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
            hashes.add(hsh); n += 1
            ext = ".png" if data[:4] == b"\x89PNG" else (".webp" if data[:4] == b"RIFF" else ".jpg")
            fn = "%s_%02d%s" % (slug, n, ext)
            open(os.path.join(d, fn), "wb").write(data)
            host = urllib.parse.urlparse(u).netloc
            tsv.write("\t".join([os.path.join(slug, fn), q, u, host, "%dx%d" % sz]) + "\n"); tsv.flush()
            print("   +", fn, sz, host); time.sleep(1.0)
    tsv.close()


if __name__ == "__main__":
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    os.makedirs(ROOT, exist_ok=True)
    tsv_path = os.path.join(ROOT, "reestr.tsv")
    if not os.path.exists(tsv_path):
        open(tsv_path, "w", encoding="utf-8").write("файл\tзапрос\tадрес источника\tстраница-источник (домен)\tширина×высота\n")
    for it in plan:
        print("==", it["slug"], it["what"])
        collect(it["slug"], it["what"], it["q"], it["need"], it.get("minw", 1200), it.get("per_query", 15))
