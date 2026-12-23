#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004: снимки страниц сайтов (playwright, полный размер) и страницы PDF → PNG. Список адресов — f004/docs_urls.txt (имя<TAB>url). PDF — из релиза f004-docs."""
import os, sys, subprocess, glob
os.makedirs("out_docs", exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1600, "height": 1000}, locale="ru-RU", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36")
    for line in open("f004/docs_urls.txt", encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        name, url = line.split("\t")[:2]
        try:
            pg = ctx.new_page(); pg.goto(url, timeout=60000, wait_until="domcontentloaded"); pg.wait_for_timeout(3000)
            pg.screenshot(path="out_docs/%s_full.png" % name, full_page=True); pg.screenshot(path="out_docs/%s_top.png" % name)
            print("ok", name, url)
        except Exception as e: print("FAIL", name, url, str(e)[:200])
    br.close()
for pdf in glob.glob("*.pdf"):
    base = os.path.splitext(os.path.basename(pdf))[0]
    subprocess.run(["pdftoppm", "-r", "200", "-png", pdf, "out_docs/" + base]); print("pdf", base)
print(sorted(os.listdir("out_docs")))
