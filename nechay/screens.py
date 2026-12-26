#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Снимки экрана публикаций о мольфаре Нечае (блок 9) — по образцу matrona/scans.py.
Для каждого адреса: 1) full_page 1600px, 2) viewport 1600x900 со сдвигом к заголовку.
Если страница недоступна — ближайший снимок web.archive.org (CDX). В углу — плашка
PIL с адресом и датой публикации (буква ё обязательна). Итог: scans/ + reestr.tsv."""
import asyncio, io, json, re, sys, time
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

SCANS_DIR = Path("scans")
SCANS_DIR.mkdir(exist_ok=True)
WIDTH = 1600

# Прямые адреса из вкладки «Источники» и списка задания А1 (name, url, что в кадре, дата публикации)
SCANS_DATA = [
    ("S001_unian_2008", "https://www.unian.ua/politics/109512-biliy-mag-nechay-cherez-miy-kabinet-proyshla-vsya-derjavna-elita.html", "УНІАН, інтерв'ю «Білий маг Нечай»", "12.04.2008"),
    ("S002_report_2010", "https://report.if.ua/polityka/Molfar-Nechaj-Z-dopomogoyu-slova-mozhu-keruvaty-lyudynoyu/", "«Репортер», інтерв'ю", "09.02.2010"),
    ("S003_pravdaif_2008zapis", "https://pravda.if.ua/molfar-nechaj-na-ukrayinskomu-narodovi-lezhyt-rodova-karma/", "pravda.if.ua, запис листопад 2008", "24.02.2020 (публікація; запис листопад 2008)"),
    ("S004_tsn_2026", "https://tsn.ua/astrologiya/iak-zakinchytsia-viyna-v-ukrayini-tsilytel-rozpoviv-pro-zahadkove-prorotstvo-molfara-nechaia-3072317.html", "ТСН, переказ Прудка", "29.04.2026"),
    ("S007_fakty_ictv_2022", "https://life.fakty.com.ua/ua/astrolohiia/vorogy-hochut-znyshhyty-narod-molfar-nechaj-peredbachyv-vijnu-v-ukrayini/", "Факти ICTV", "16.03.2022"),
    ("S008_100m_if_2023", "https://100m.if.ua/p-yat-prorotstv-najvidomishyh-karpatskyh-molfariv/58145/", "100m.if.ua, добірка", "16.01.2023"),
    ("S009_proza_kochneva_2020", "https://proza.ru/2020/07/05/1882", "Проза.ру, Тамара Кочнєва — зведення версій", "05.07.2020"),
    ("S010_unian_2023", "https://www.unian.ua/lite/astrology/molfar-nechay-pro-viynu-v-ukrajini-koli-nastane-peremoga-amp-12140406.html", "УНІАН, прогноз на 2023", "10.02.2023"),
    ("S013_360ru_2025", "https://360.ru/tekst/mir/razdeljat-po-sosedski-karpatskij-molfar-predskazal-komu-otojdut-kiev-i-galichina/", "360.ru", "07.10.2025"),
    ("S014_360ru_2026", "https://360.ru/tekst/mir/eto-budet-sovsem-drugaja-strana/", "360.ru", "01.02.2026"),
    ("S015_lb_ua_2010", "https://lb.ua/news/2010/06/10/49755_yanukovichu_karpatskiy_koldun_otve.html", "lb.ua", "10.06.2010"),
    ("S043_proza_karasev_2009zapis", "https://proza.ru/2020/07/05/1882", "Проза.ру — текст Карасьова, запис 29.08.2009", "05.07.2020 (публікація; запис 29.08.2009)"),
    ("putin_ukrpravda_2026", "https://www.pravda.com.ua/eng/news/2026/07/26/8045999/", "Українська правда, заголовок про промову Путіна", "26.07.2026"),
    ("putin_espreso_2026", "https://espreso.tv/poglyad-putin-sformulyuvav-doktrinu-likvidatsii-ukraini", "Еспресо, заголовок про промову Путіна", "26.07.2026"),
    ("putin_polskieradio_2026", "https://polskieradio24.pl/swiat/wladimir-putin-mowi-o-polsce-przedstawil-swoja-wizje-granic-ukrainy", "Polskie Radio, заголовок про промову Путіна", "26.07.2026"),
    ("ugkc_2014", "https://archives.ugcc.ua/ru/news/prorochestvo_grekokatolicheskogo_svyashchennika_o_maydane_i_yanukovicht_ne_imeet_nikakogo_otnosheniya_k_ierm_germanu_budzinskomu_69051.html", "Архів УГКЦ, офіційне спростування (отримувач — ієром. Герман Будзінський, в народі відоме як «о. Григорій»)", "30.01.2014"),
    # ЗАПАС (26.12.2026): точных адресов Ukr-Life 29.11.2019 и Знай.ua 02.07.2020 не нашли; это
    # БЛИЗКИЕ по теме живые статьи znaj.ua с Торонто/разделом Украины, своя дата — не те публикации из текста.
    ("znaj_2019_11_29", "https://znaj.ua/society/229411-ostannye-peredbachennya-dlya-ukrajini-legendarnij-molfar-zalishiv-prorotstvo-yake-vzhe-pochalo-zbuvatisya", "znaj.ua, запас — не та публикация, что в тексте, дата своя", "28.04.2019 (факт.)"),
    ("znaj_2019_03_30", "https://znaj.ua/popcorn/222611-karpatski-molfari-naprorokuvali-ukrajini-strashnu-dolyu-pislya-viboriv-rozpadetsya-na-dribni-chastinki", "znaj.ua, запас с Торонто — не та публикация, что в тексте, дата своя", "30.03.2019"),
]

# Адреса не найдены напрямую (известны только «через S009» — Т020/Т024/Т025 в «Хронологии»):
# пробуем ближайший снимок в архиве по домену и ключевому слову.
ARCHIVE_SEARCHES_CDX = [
    # ugkc_2014 перенесён в SCANS_DATA — прямой адрес найден (archives.ugcc.ua) 26.12.2026.
    ("ukrlife_2019", ["ukr-life.in.ua", "ukrlife.org", "ukr-life.com.ua", "ukr-life.ua"], 2019, "nechaj", "Ukr-Life, переказ", "29.11.2019"),
    ("znajua_2020", ["znaj.ua"], 2020, "nechaj", "Знай.ua, переказ", "02.07.2020"),
]

registry = []

async def find_wayback_snapshot(url, year, month_day=None):
    timestamp = f"{year}{month_day.replace('.', '')}" if month_day else f"{year}0101"
    try:
        api_url = f"https://archive.org/wayback/available?url={url}&timestamp={timestamp}"
        resp = requests.get(api_url, timeout=30); resp.raise_for_status()
        data = resp.json()
        if data.get("archived_snapshots"):
            snap = data["archived_snapshots"]["closest"]; ts = snap["timestamp"]
            return f"https://web.archive.org/web/{ts}id_/{url}", ts[:4] + "-" + ts[4:6] + "-" + ts[6:8]
    except Exception as e:
        print(f"Wayback API error for {url}: {e}", file=sys.stderr)
    return None, None

async def find_archive_cdx(domain, year, filter_text):
    try:
        cdx_url = (f"https://web.archive.org/cdx/search/cdx?url={domain}/*&filter=original:.*{filter_text}.*"
                   f"&output=json&limit=10&fl=timestamp,original&from={year}0101&to={year}1231")
        resp = requests.get(cdx_url, timeout=40); resp.raise_for_status()
        data = resp.json()
        if len(data) > 1:
            ts, orig = data[1][0], data[1][1]
            return f"https://web.archive.org/web/{ts}/{orig}", f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
    except Exception as e:
        print(f"CDX error for {domain}: {e}", file=sys.stderr)
    return None, None

def draw_plashka(img, text):
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    except Exception:
        font = ImageFont.load_default()
    pad = 10
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rectangle([0, img.height - h - 2 * pad, min(img.width, w + 2 * pad + 20), img.height], fill=(20, 20, 20))
    draw.text((pad, img.height - h - pad - bbox[1]), text, fill=(255, 255, 255), font=font)
    return img

async def fetch_page(url, name, what, date_str, is_archive=False):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={"width": WIDTH, "height": 900},
            device_scale_factor=1,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )
        page = await context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(2500)
            if len(await page.content()) < 15000:
                raise Exception("контент слишком мал (похоже на заглушку/404)")

            caption = url[:100] + ((" (копія web.archive.org)" if is_archive else "")) + f" | {date_str}"

            # 1) полный скрин страницы
            full_bytes = await page.screenshot(full_page=True)
            img_full = Image.open(io.BytesIO(full_bytes)).convert("RGB")
            if img_full.width != WIDTH:
                k = WIDTH / img_full.width
                img_full = img_full.resize((WIDTH, int(img_full.height * k)))
            draw_plashka(img_full, caption)
            full_path = SCANS_DIR / f"{name}_full.png"
            img_full.save(full_path)
            size_full = img_full.size

            # 2) снимок 1600x900 со сдвигом к заголовку
            try:
                heading = page.locator("h1, h2").first
                await heading.scroll_into_view_if_needed(timeout=5000)
                await page.wait_for_timeout(400)
            except Exception:
                pass
            view_bytes = await page.screenshot(full_page=False)
            img_view = Image.open(io.BytesIO(view_bytes)).convert("RGB")
            draw_plashka(img_view, caption)
            view_path = SCANS_DIR / f"{name}_view.png"
            img_view.save(view_path)
            size_view = img_view.size

            await browser.close()
            return True, size_full, size_view
        except Exception as e:
            print(f"Live fetch failed for {name}: {e}", file=sys.stderr)
            await browser.close()
            return False, None, None

async def process_direct(name, url, what, date_str):
    ok, sf, sv = await fetch_page(url, name, what, date_str, is_archive=False)
    if ok:
        registry.append((name, url, date_str, "live", f"{sf[0]}x{sf[1]} / {sv[0]}x{sv[1]}"))
        return
    # fallback — архив
    parts = date_str.split(".")
    day_month, year = ("01.01", "2020")
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", date_str)
    if m:
        day_month, year = f"{m.group(1)}.{m.group(2)}", m.group(3)
    archive_url, archive_date = None, None
    for attempt in range(2):
        archive_url, archive_date = await find_wayback_snapshot(url, year, day_month)
        if archive_url:
            break
        time.sleep(5)
    if archive_url:
        ok, sf, sv = await fetch_page(archive_url, name, what, archive_date or date_str, is_archive=True)
        if ok:
            registry.append((name, archive_url, archive_date or date_str, "archive", f"{sf[0]}x{sf[1]} / {sv[0]}x{sv[1]}"))
            return
    registry.append((name, url, date_str, "НЕ ОТКРЫЛАСЬ (и в архиве не нашлась)", ""))

async def process_cdx(name, domains, year, filter_text, what, date_str):
    for domain in domains:
        archive_url, archive_date = await find_archive_cdx(domain, year, filter_text)
        if archive_url:
            ok, sf, sv = await fetch_page(archive_url, name, what, archive_date or str(year), is_archive=True)
            if ok:
                registry.append((name, archive_url, archive_date or date_str, "archive (неточный адрес, через S009)", f"{sf[0]}x{sf[1]} / {sv[0]}x{sv[1]}"))
                return
    registry.append((name, "", date_str, "НЕ НАЙДЕНО (адрес известен только через S009, см. Т020/Т024/Т025)", ""))

async def main():
    for name, url, what, date_str in SCANS_DATA:
        print(f"== {name} ==", file=sys.stderr)
        await process_direct(name, url, what, date_str)
    for name, domains, year, filt, what, date_str in ARCHIVE_SEARCHES_CDX:
        print(f"== CDX {name} ==", file=sys.stderr)
        await process_cdx(name, domains, year, filt, what, date_str)

    with open(SCANS_DIR / "reestr.tsv", "w", encoding="utf-8") as f:
        f.write("файл\tадрес\tдата\tстатус\tширина×высота\n")
        for name, url, date_str, status, size in registry:
            f.write(f"{name}\t{url}\t{date_str}\t{status}\t{size}\n")

    ok_count = len([r for r in registry if "НЕ" not in r[3]])
    print(f"Готово. {ok_count} из {len(registry)} снято.", file=sys.stderr)

if __name__ == "__main__":
    asyncio.run(main())
