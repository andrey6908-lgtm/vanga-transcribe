#!/usr/bin/env python3
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin, urlparse
import requests
from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

SCANS_DIR = Path("scans")
SCANS_DIR.mkdir(exist_ok=True)

SCANS_DATA = [
    ("god2017_2019_ezoterik", "https://ezoterik-page.com/matrona-moskovskaya-god-2017/", "27.10.2016"),
    ("god2017_kp", "https://kp.ua/life/562743-prorochestvo-matrony-na-2017-hod-bez-voiny-vse-umrete", "04.01.2017"),
    ("god2020_fedpress", "https://fedpress.ru/news/77/society/2359630", "ноябрь 2019"),
    ("god2022_ura", "https://ura.news/articles/1053142729", "2022"),
    ("god2025_ria", "https://ria.ru/20250228/matrona-2002191625.html", "28.02.2025"),
    ("ikona_2008_kommersant", "https://www.kommersant.ru/doc/1086264", "28.11.2008"),
]

ARCHIVE_SEARCHES = [
    ("god2027", ["dzen.ru", "ura.news", "ria.ru", "kp.ru"], 2027),
    ("vostok_2019_grimuar", ["grimuar.ru"], 2019),
    ("vostok_2021_riafan", ["riafan.ru"], 2021),
    ("es_2019_argumenti", ["argumenti.ru", "dzen.ru"], 2019),
    ("lider_2023_78ru", ["78.ru"], 2023),
    ("ikona_2008_grani", ["graniru.org"], 2008),
]

registry = []

async def find_archive_url(name, domains, year):
    """CDX поиск для страницы"""
    for domain in domains:
        cdx_url = f"https://web.archive.org/cdx/search/cdx?url={domain}/*&filter=original:.*matron.*&output=json&limit=50&from={year}0101&to={year}1231"
        try:
            resp = requests.get(cdx_url, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            if len(data) > 1:
                for row in data[1:]:
                    if row[1] and "matron" in row[1].lower():
                        ts = row[1]
                        full_url = f"https://web.archive.org/web/{ts}/{row[2]}"
                        return full_url, f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
        except Exception as e:
            print(f"CDX error for {domain}: {e}", file=sys.stderr)
            continue
    return None, None

async def fetch_page(url, name, date_str):
    """Загрузить страницу Chromium и снять скриншот"""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        is_archive = False
        actual_url = url
        title = ""
        
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(3000)
            
            content_size = len(await page.content())
            if content_size < 20480:
                raise Exception("Content too small")
            
            title = await page.title()
            screenshot = await page.screenshot(full_page=False)
            
        except Exception as e:
            print(f"Live fetch failed for {name}: {e}. Trying archive...", file=sys.stderr)
            
            # Try archive - attempt multiple years
            for try_year in [2024, 2023, 2022, 2021, 2020]:
                try:
                    archive_url = f"https://web.archive.org/web/{try_year}0101000000*/{url}"
                    await page.goto(archive_url, wait_until="domcontentloaded", timeout=60000)
                    await page.wait_for_timeout(3000)
                    title = await page.title()
                    screenshot = await page.screenshot(full_page=False)
                    is_archive = True
                    actual_url = archive_url
                    break
                except:
                    continue
            
            if not is_archive:
                print(f"Archive also failed", file=sys.stderr)
                await browser.close()
                return False, None, None
        
        await browser.close()
        
        # Обработка скриншота PIL
        import io
        img = Image.open(io.BytesIO(screenshot))
        
        # Добавляем полосу сверху если нужно
        if img.height <= 1080:
            new_img = Image.new("RGB", (1920, 1150), color=(220, 220, 220))
            new_img.paste(img, (0, 70))
            img = new_img
        else:
            # Вставляем полосу сверху
            top_bar = Image.new("RGB", (1920, 70), color=(220, 220, 220))
            new_img = Image.new("RGB", (1920, img.height + 70), color=(220, 220, 220))
            new_img.paste(top_bar, (0, 0))
            new_img.paste(img, (0, 70))
            img = new_img
        
        # Рисуем текст
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
        except:
            font = ImageFont.load_default()
        
        text = actual_url[:90]
        if is_archive:
            text += " (копия web.archive.org)"
        text += f" | {date_str}"
        
        draw.text((20, 20), text, fill=(0, 0, 0), font=font)
        
        # Сохранить
        output_path = SCANS_DIR / f"{name}.png"
        img.save(output_path)
        
        return True, actual_url, title

async def main():
    # Обработать живые ссылки
    for name, url, date_str in SCANS_DATA:
        print(f"Processing {name}...", file=sys.stderr)
        success, actual_url, title = await fetch_page(url, name, date_str)
        if success:
            registry.append((name, url, date_str, "live", title))
        else:
            registry.append((name, url, date_str, "FAILED", ""))
    
    # Обработать архивные поиски
    for name, domains, year in ARCHIVE_SEARCHES:
        print(f"Searching archive for {name}...", file=sys.stderr)
        archive_url, archive_date = await find_archive_url(name, domains, year)
        if archive_url:
            success, actual_url, title = await fetch_page(archive_url, name, archive_date or str(year))
            if success:
                registry.append((name, archive_url, archive_date or str(year), "archive", title))
            else:
                registry.append((name, "", "", "FAILED", ""))
        else:
            print(f"Archive URL not found for {name}", file=sys.stderr)
            registry.append((name, "", "", "NOT_FOUND", ""))
    
    # Записать reestr.txt
    with open(SCANS_DIR / "reestr.txt", "w", encoding="utf-8") as f:
        for name, url, date_str, source, title in registry:
            f.write(f"{name} | {url} | {date_str} | {source} | {title}\n")
    
    success_count = len([r for r in registry if r[3] not in ['FAILED', 'NOT_FOUND']])
    print(f"Done. {success_count} scans completed.", file=sys.stderr)

if __name__ == "__main__":
    asyncio.run(main())
