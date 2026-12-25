#!/usr/bin/env python3
import asyncio
import json
import os
import re
import sys
import time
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
    ("vostok_2019_grimuar", "https://grimuar.ru/mediums/predskazaniya-matronyi.html", "25.01.2019"),
    ("vostok_2021_riafan", "https://riafan.ru/23060260-opublikovano_predskazanie_svyatoi_matroni_moskovskoi_o_buduschem_rossii", "18.11.2021"),
    ("ikona_2008_grani", "https://graniru.org/Society/m.144646.html", "27.11.2008"),
]

ARCHIVE_SEARCHES_CDX = [
    ("es_2019_argumenti", ["argumenti.ru"], 2019, "matron"),
    ("lider_2023_78ru", ["78.ru"], 2023, "matron"),
    ("god2027", ["ura.news", "ria.ru", "kp.ru"], 2027, "matron"),
]

registry = []

async def find_wayback_snapshot(url, year, month_day=None):
    """Запросить ближайший снимок через Wayback API"""
    if month_day:
        timestamp = f"{year}{month_day.replace('.', '')}"
    else:
        timestamp = f"{year}0101"
    
    try:
        api_url = f"https://archive.org/wayback/available?url={url}&timestamp={timestamp}"
        resp = requests.get(api_url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if data.get("archived_snapshots"):
            snap = data["archived_snapshots"]["closest"]
            ts = snap["timestamp"]
            snap_url = f"https://archive.org/web/{ts}id_/{url}"
            return snap_url, ts[:4] + "-" + ts[4:6] + "-" + ts[6:8]
    except Exception as e:
        print(f"Wayback API error for {url}: {e}", file=sys.stderr)
    return None, None

async def find_archive_cdx_simple(domain, year, filter_text="matron"):
    """CDX запрос с простым фильтром"""
    try:
        cdx_url = f"https://web.archive.org/cdx/search/cdx?url={domain}/*&filter=original:.*{filter_text}.*&output=json&limit=20&fl=timestamp,original&from={year}0101&to={year}1231"
        resp = requests.get(cdx_url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if len(data) > 1:
            for row in data[1:]:
                ts = row[0]
                orig = row[1]
                full_url = f"https://web.archive.org/web/{ts}/{orig}"
                return full_url, f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
    except Exception as e:
        print(f"CDX error for {domain}: {e}", file=sys.stderr)
    return None, None

async def fetch_page(url, name, date_str, is_archive_fallback=False):
    """Загрузить страницу Chromium и снять скриншот"""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        is_archive = is_archive_fallback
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
            print(f"Live fetch failed for {name}: {e}", file=sys.stderr)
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
        success, actual_url, title = await fetch_page(url, name, date_str, is_archive_fallback=False)
        
        if success:
            registry.append((name, url, date_str, "live", title))
        else:
            # Попробовать архив через Wayback API (3 попытки с ожиданием)
            archive_url = None
            archive_date = None
            
            # Извлечь год и дату
            parts = date_str.split('.')
            if len(parts) >= 2:
                day_month = f"{parts[0]}.{parts[1]}"
                year = parts[2] if len(parts) > 2 else "2019"
            else:
                day_month = "01.01"
                year = date_str if date_str.isdigit() and len(date_str) == 4 else "2019"
            
            for attempt in range(3):
                print(f"Wayback attempt {attempt+1} for {name}...", file=sys.stderr)
                archive_url, archive_date = await find_wayback_snapshot(url, year, day_month)
                if archive_url:
                    break
                if attempt < 2:
                    print(f"Waiting 180s before retry...", file=sys.stderr)
                    await asyncio.sleep(180)
            
            if archive_url:
                success, actual_url, title = await fetch_page(archive_url, name, archive_date or date_str, is_archive_fallback=True)
                if success:
                    registry.append((name, archive_url, archive_date or date_str, "archive", title))
                else:
                    registry.append((name, "", "", "FAILED", ""))
            else:
                registry.append((name, "", "", "NOT_FOUND", ""))
    
    # Обработать архивные CDX поиски (по разу)
    for name, domains, year, filter_text in ARCHIVE_SEARCHES_CDX:
        print(f"CDX search for {name}...", file=sys.stderr)
        for domain in domains:
            archive_url, archive_date = await find_archive_cdx_simple(domain, year, filter_text)
            if archive_url:
                success, actual_url, title = await fetch_page(archive_url, name, archive_date or str(year), is_archive_fallback=True)
                if success:
                    registry.append((name, archive_url, archive_date or str(year), "archive", title))
                else:
                    registry.append((name, "", "", "FAILED", ""))
                break
        else:
            registry.append((name, "", "", "NOT_FOUND", ""))
    
    # Записать reestr.txt
    with open(SCANS_DIR / "reestr.txt", "w", encoding="utf-8") as f:
        for name, url, date_str, source, title in registry:
            f.write(f"{name} | {url} | {date_str} | {source} | {title}\n")
    
    success_count = len([r for r in registry if r[3] not in ['FAILED', 'NOT_FOUND']])
    print(f"Done. {success_count} scans completed.", file=sys.stderr)

if __name__ == "__main__":
    asyncio.run(main())
