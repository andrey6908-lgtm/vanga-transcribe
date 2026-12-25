#!/usr/bin/env python3
import json
import os
import sys
import requests
from PIL import Image
from io import BytesIO
import time

MIN_SIZE = 1000
OUTPUT_DIR = "sbor_out"
REGISTRY_FILE = "foto_registry.txt"

def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)

def try_download(url, timeout=10):
    """Скачать фото и вернуть PIL Image или None"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, timeout=timeout, headers=headers, allow_redirects=True)
        response.raise_for_status()
        return Image.open(BytesIO(response.content))
    except Exception as e:
        print(f"❌ Ошибка скачивания {url}: {e}", file=sys.stderr)
        return None

def check_size(img):
    """Проверить, что размер ≥1000 по большей стороне"""
    if not img:
        return False
    w, h = img.size
    return max(w, h) >= MIN_SIZE

def main():
    ensure_dir(OUTPUT_DIR)
    
    plan_file = sys.argv[1] if len(sys.argv) > 1 else "matrona_foto_plan_full.json"
    
    with open(plan_file, 'r', encoding='utf-8') as f:
        plan = json.load(f)
    
    registry = []
    success_count = 0
    fail_count = 0
    
    for item in plan:
        item_id = item.get('id')
        item_name = item.get('name', f'item_{item_id}')
        description = item.get('description', '')
        source = item.get('source', '')
        year = item.get('year', '')
        note = item.get('note', '')
        urls = item.get('urls', [])
        
        print(f"\n[{item_id}] {item_name}")
        print(f"    Описание: {description}")
        print(f"    Источник: {source}")
        
        if not urls:
            msg = f"не_найдено: нет ссылок"
            print(f"    ❌ {msg}")
            registry.append({
                'id': item_id,
                'name': item_name,
                'status': 'не_найдено',
                'file': '',
                'description': description,
                'source': source,
                'year': year,
                'note': note + ' | ' + msg if note else msg
            })
            fail_count += 1
            continue
        
        downloaded = False
        for url in urls:
            print(f"    Пытаюсь: {url[:80]}...")
            img = try_download(url)
            
            if not img:
                continue
            
            if not check_size(img):
                w, h = img.size
                print(f"    ⚠️  Размер слишком маленький: {w}x{h} пикс")
                continue
            
            # Расширение из URL
            ext = url.split('.')[-1].split('?')[0].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'gif']:
                ext = 'jpg'
            if ext == 'jpeg':
                ext = 'jpg'
            
            # Сохранить файл
            filename = f"{item_name}.{ext}"
            filepath = os.path.join(OUTPUT_DIR, filename)
            
            try:
                img.save(filepath, quality=95)
                w, h = img.size
                file_size = os.path.getsize(filepath)
                print(f"    ✅ Сохранено: {filename} ({w}x{h}, {file_size} bytes)")
                
                registry.append({
                    'id': item_id,
                    'name': item_name,
                    'status': 'успешно',
                    'file': filename,
                    'size': f"{w}x{h}",
                    'description': description,
                    'source': source,
                    'year': year,
                    'note': note,
                    'url': url
                })
                success_count += 1
                downloaded = True
                break
            except Exception as e:
                print(f"    ❌ Ошибка сохранения: {e}", file=sys.stderr)
                continue
        
        if not downloaded:
            registry.append({
                'id': item_id,
                'name': item_name,
                'status': 'ошибка_или_маленький_размер',
                'file': '',
                'description': description,
                'source': source,
                'year': year,
                'note': note + ' | ' + 'все попытки скачивания не удались' if note else 'все попытки скачивания не удались'
            })
            fail_count += 1
    
    # Записать реестр
    with open(os.path.join(OUTPUT_DIR, REGISTRY_FILE), 'w', encoding='utf-8') as f:
        f.write("# РЕЕСТР ФОТОГРАФИЙ — МАТРОНА МОСКОВСКАЯ\n\n")
        for item in registry:
            f.write(f"[{item['id']}] {item['name']}\n")
            f.write(f"  Статус: {item['status']}\n")
            if item.get('file'):
                f.write(f"  Файл: {item['file']}\n")
                f.write(f"  Размер: {item.get('size', 'н/о')}\n")
            f.write(f"  Описание: {item['description']}\n")
            f.write(f"  Источник: {item['source']}\n")
            if item.get('year'):
                f.write(f"  Год: {item['year']}\n")
            if item.get('note'):
                f.write(f"  Примечание: {item['note']}\n")
            if item.get('url'):
                f.write(f"  URL: {item['url']}\n")
            f.write("\n")
    
    print(f"\n{'='*60}")
    print(f"Результат: {success_count} успешно, {fail_count} не найдено/ошибка")
    print(f"Реестр сохранён в {os.path.join(OUTPUT_DIR, REGISTRY_FILE)}")
    
    return 0 if fail_count == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
