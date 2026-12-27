#!/usr/bin/env python3
"""КОНЮХОВА — сканы страниц: PDF первая страница -> PNG, скриншот веб-страницы -> PNG.
Копия f008/sbor_docs.py + опциональное поле "find_text": скроллит страницу к первому
вхождению этого текста перед снимком (для длинных таблиц вроде таблицы затмений NASA).
Запускается только в GitHub Actions (playwright тяжёлый, на ПК его нет).
"""
import json, os, subprocess, sys, time
from urllib.request import Request, urlopen

ROOT = os.environ.get("SBOR_ROOT", "./sbor_out_docs")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36"

def fetch(url, dest):
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        f.write(r.read())

def pdf_to_png(pdf_path, out_png_prefix):
    subprocess.run(["pdftoppm", "-png", "-r", "220", "-f", "1", "-l", "1", pdf_path, out_png_prefix], check=True)
    produced = out_png_prefix + "-1.png"
    if not os.path.exists(produced):
        for f in os.listdir(os.path.dirname(out_png_prefix) or "."):
            if f.startswith(os.path.basename(out_png_prefix)):
                produced = os.path.join(os.path.dirname(out_png_prefix), f)
                break
    return produced

PW_SCRIPT = r"""
import sys, asyncio, json
from playwright.async_api import async_playwright

async def main(url, out, w, h, find_text):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": w, "height": h})
        try:
            await page.goto(url, timeout=45000, wait_until="load")
        except Exception as e:
            print("goto warn:", e, file=sys.stderr)
        await page.wait_for_timeout(2500)
        if find_text:
            try:
                loc = page.get_by_text(find_text, exact=False).first
                await loc.scroll_into_view_if_needed(timeout=10000)
                await page.wait_for_timeout(500)
            except Exception as e:
                print("find_text warn:", e, file=sys.stderr)
        await page.screenshot(path=out, full_page=False)
        await browser.close()

if __name__ == "__main__":
    url, out, w, h, find_text = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), (sys.argv[5] if len(sys.argv) > 5 else "")
    asyncio.run(main(url, out, w, h, find_text))
"""

def webpage_shot(url, out_png, w, h, find_text=""):
    script_path = "/tmp/_pw_shot.py"
    with open(script_path, "w") as f:
        f.write(PW_SCRIPT)
    args = [sys.executable, script_path, url, out_png, str(w), str(h)]
    if find_text:
        args.append(find_text)
    subprocess.run(args, check=True)

def main():
    plan_path = sys.argv[1] if len(sys.argv) > 1 else "docs_plan.json"
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    os.makedirs(ROOT, exist_ok=True)
    report = []
    for item in plan:
        slug = item["slug"]
        typ = item["type"]
        url = item["url"]
        what = item.get("what", slug)
        out_png = os.path.join(ROOT, f"doc_{slug}.png")
        status = "OK"
        err = ""
        try:
            if typ == "pdf":
                pdf_path = os.path.join(ROOT, f"{slug}.pdf")
                fetch(url, pdf_path)
                produced = pdf_to_png(pdf_path, os.path.join(ROOT, f"doc_{slug}"))
                if produced != out_png and os.path.exists(produced):
                    os.replace(produced, out_png)
                os.remove(pdf_path)
            elif typ == "webpage":
                w = item.get("width", 1600)
                h = item.get("height", 1600)
                webpage_shot(url, out_png, w, h, item.get("find_text", ""))
            else:
                status = "SKIP"; err = f"unknown type {typ}"
        except Exception as e:
            status = "FAIL"; err = str(e)
        report.append({"slug": slug, "what": what, "url": url, "type": typ, "status": status, "error": err})
        time.sleep(1)
    with open(os.path.join(ROOT, "_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    for r in report:
        print(r["slug"], r["status"], r.get("error", ""))

if __name__ == "__main__":
    main()
