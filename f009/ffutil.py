#!/usr/bin/env python3
"""Общие мелочи для f009: ffprobe, скачивание ассетов релиза, сборка контактных листов.
F009 «Ельцин и Олбрайт» — инструменты контактных листов и вырезки (29.12.2026)."""
import functools
import json
import os
import re
import subprocess

GH_REPO = os.environ.get('GH_REPO', 'andrey6908-lgtm/vanga-transcribe')

_RAW_PREFIX_RE = re.compile(r'^raw\d+_')

# Псевдонимы «особых» ассетов — реальное имя в релизе f009-src отличается от
# ключей, которыми их называют в golosa.json и в задании (координатор 29.12).
ASSET_ALIASES = {
    'sibir_2021_pobeda': 'kremlin_2021_pobeda_committee.mp4',
    'sibir_2021_pobeda.mp4': 'kremlin_2021_pobeda_committee.mp4',
    'sib21': 'kremlin_2021_pobeda_committee.mp4',
    'crimea1': 'hronika_crimea2014_1.mkv',
    'crimea2014_1': 'hronika_crimea2014_1.mkv',
    'crimea2014_1.mkv': 'hronika_crimea2014_1.mkv',
    'krymG1': 'hronika_crimea2014_1.mkv',
    'crimea2': 'hronika_crimea2014_2.mkv',
    'crimea2014_2': 'hronika_crimea2014_2.mkv',
    'crimea2014_2.mkv': 'hronika_crimea2014_2.mkv',
    'krymG2': 'hronika_crimea2014_2.mkv',
    'crimea3': 'hronika_crimea2014_3.mkv',
    'crimea2014_3': 'hronika_crimea2014_3.mkv',
    'crimea2014_3.mkv': 'hronika_crimea2014_3.mkv',
    'krymG3': 'hronika_crimea2014_3.mkv',
}


def sh(cmd, **kw):
    print('+', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:])
    return r


def ffprobe_info(path):
    """Возвращает (duration_sec, fps, width, height)."""
    cmd = [
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,r_frame_rate',
        '-show_entries', 'format=duration',
        '-of', 'json', path,
    ]
    r = sh(cmd)
    try:
        data = json.loads(r.stdout or '{}')
    except Exception:
        data = {}
    streams = data.get('streams') or [{}]
    st = streams[0] if streams else {}
    fmt = data.get('format') or {}
    duration = 0.0
    try:
        duration = float(fmt.get('duration') or 0.0)
    except Exception:
        duration = 0.0
    width = int(st.get('width') or 0)
    height = int(st.get('height') or 0)
    fps = 0.0
    rfr = st.get('r_frame_rate') or '0/1'
    try:
        n, d = rfr.split('/')
        fps = float(n) / float(d) if float(d) else 0.0
    except Exception:
        fps = 0.0
    return duration, fps, width, height


def basename_noext(name):
    for ext in ('.mp4', '.mkv', '.mov', '.ts', '.webm'):
        if name.lower().endswith(ext):
            return name[: -len(ext)]
    return name


def extract_id(asset_name):
    """YouTube id (11 симв.) из имени ассета вида rawN_<id>.ext или rawN_<id>_Title.ext
    (координатор 29.12: загрузка идёт с исходными именами, не <id>.mp4).
    Для не-YouTube роликов (sibir_2021_pobeda, crimea2014_1, kremlin_...) id = имя без расширения."""
    base = basename_noext(asset_name)
    m = _RAW_PREFIX_RE.match(base)
    if not m:
        return base
    rest = base[m.end():]
    if len(rest) >= 11:
        candidate = rest[:11]
        after = rest[11:12]
        if after in ('', '_'):
            return candidate
    return rest or base


@functools.lru_cache(maxsize=16)
def list_release_assets(release, repo=None):
    repo = repo or GH_REPO
    r = sh(['gh', 'release', 'view', release, '-R', repo, '--json', 'assets',
            '--jq', '.assets[].name'])
    names = tuple(n for n in (r.stdout or '').splitlines() if n.strip())
    return names


def resolve_asset(asset_or_id, release, repo=None):
    """Находит реальное имя файла ассета в релизе: псевдоним -> точное имя -> id -> подстрока."""
    if asset_or_id in ASSET_ALIASES:
        asset_or_id = ASSET_ALIASES[asset_or_id]
    names = list_release_assets(release, repo)
    if asset_or_id in names:
        return asset_or_id
    key = extract_id(asset_or_id)
    for n in names:
        if extract_id(n) == asset_or_id or extract_id(n) == key:
            return n
    for n in names:
        if asset_or_id in n or key in n:
            return n
    raise RuntimeError(f"ассет/id '{asset_or_id}' не найден в релизе {release}: {names}")


def download_asset(asset, release, cache_dir):
    """Качает ассет релиза в cache_dir, если ещё не скачан. Возвращает путь к файлу."""
    os.makedirs(cache_dir, exist_ok=True)
    dest = os.path.join(cache_dir, asset)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return dest
    r = sh(['gh', 'release', 'download', release, '-R', GH_REPO,
            '-p', asset, '-D', cache_dir, '--clobber'])
    if r.returncode != 0 or not os.path.exists(dest):
        raise RuntimeError(f"не удалось скачать ассет {asset} из релиза {release}")
    return dest


BATCH_TAR = 'f009_src_batch1.tar'


def get_asset_path(asset_or_id, release, cache_dir, batch_tar=BATCH_TAR):
    """Путь к ролику: сначала пробует resolve_asset+download_asset (отдельный
    ассет релиза), если не найден — вытаскивает тот же ролик из старого
    батч-тарбола f009_src_batch1.tar (резерв, как написано в задании).
    Возвращает (путь_к_файлу, имя_ассета/члена_тарбола)."""
    try:
        resolved = resolve_asset(asset_or_id, release)
        return download_asset(resolved, release, cache_dir), resolved
    except RuntimeError:
        pass

    os.makedirs(cache_dir, exist_ok=True)
    batch_path = os.path.join(cache_dir, batch_tar)
    if not (os.path.exists(batch_path) and os.path.getsize(batch_path) > 0):
        r = sh(['gh', 'release', 'download', release, '-R', GH_REPO,
                '-p', batch_tar, '-D', cache_dir, '--clobber'])
        if r.returncode != 0 or not os.path.exists(batch_path):
            raise RuntimeError(f"ассет {asset_or_id} не найден отдельно, и {batch_tar} недоступен")

    members = sh(['tar', '-tf', batch_path]).stdout.splitlines()
    key = extract_id(asset_or_id)
    match = None
    for m in members:
        base = os.path.basename(m.strip())
        if not base:
            continue
        if base == asset_or_id or extract_id(base) == key or key in base:
            match = m.strip()
            break
    if not match:
        raise RuntimeError(f"ассет {asset_or_id} (id {key}) не найден ни отдельно, ни в {batch_tar}")

    extract_dir = os.path.join(cache_dir, '_batch_extract')
    os.makedirs(extract_dir, exist_ok=True)
    sh(['tar', '-xf', batch_path, '-C', extract_dir, match])
    extracted = os.path.join(extract_dir, match)
    dest = os.path.join(cache_dir, os.path.basename(match))
    if os.path.exists(extracted) and not os.path.exists(dest):
        import shutil
        shutil.copy(extracted, dest)
    if not os.path.exists(dest):
        raise RuntimeError(f"не удалось извлечь {match} из {batch_tar}")
    return dest, os.path.basename(match)


def upload_release(release, files, repo=None):
    """Загружает файлы в релиз (создаёт его при отсутствии), --clobber."""
    repo = repo or GH_REPO
    if not files:
        return
    r = sh(['gh', 'release', 'view', release, '-R', repo])
    if r.returncode != 0:
        sh(['gh', 'release', 'create', release, '-R', repo,
            '--title', release, '--notes', 'f009 auto'])
    sh(['gh', 'release', 'upload', release, '-R', repo, '--clobber', *files])


def seconds_label(t):
    return f"{t:.1f}"


def build_contact_sheets(frame_paths, times, title, out_dir, name_prefix,
                          cols=6, rows_max=8, fw=320, fh=180, quality=82):
    """frame_paths[i] -> изображение, times[i] -> подпись времени (сек, таймкод источника).
    Возвращает список имён созданных файлов (name_prefix_NN.jpg)."""
    from PIL import Image, ImageDraw, ImageFont

    os.makedirs(out_dir, exist_ok=True)
    per_sheet = cols * rows_max
    header_h = 36
    sheet_w = cols * fw
    try:
        font_h = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
        font_tc = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    except Exception:
        font_h = font_tc = ImageFont.load_default()

    names = []
    sheet_num = 0
    total = len(frame_paths)
    for start in range(0, total, per_sheet):
        sheet_num += 1
        chunk_paths = frame_paths[start:start + per_sheet]
        chunk_times = times[start:start + per_sheet]
        rows = (len(chunk_paths) + cols - 1) // cols
        sheet_h = header_h + rows * fh
        sheet = Image.new('RGB', (sheet_w, sheet_h), 'black')
        draw = ImageDraw.Draw(sheet)
        draw.text((8, 6), f"{title}  [{sheet_num}]", fill='white', font=font_h)
        for i, (fpath, t) in enumerate(zip(chunk_paths, chunk_times)):
            row, col = divmod(i, cols)
            x = col * fw
            y = header_h + row * fh
            try:
                img = Image.open(fpath).convert('RGB').resize((fw, fh), Image.LANCZOS)
                sheet.paste(img, (x, y))
            except Exception as e:
                print(f"  кадр {fpath} не вставлен: {e}")
            label = seconds_label(t)
            lx, ly = x + 6, y + fh - 28
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    draw.text((lx + dx, ly + dy), label, fill='black', font=font_tc)
            draw.text((lx, ly), label, fill='white', font=font_tc)
        out_name = f"{name_prefix}_{sheet_num:02d}.jpg"
        out_path = os.path.join(out_dir, out_name)
        sheet.save(out_path, 'JPEG', quality=quality)
        names.append(out_name)
        print(f"  лист {out_name}: {os.path.getsize(out_path)/1024:.0f} КБ, кадров {len(chunk_paths)}")
    return sheet_num


def build_sheet_labels_below(image_paths, labels, out_path, cols=6, tile_w=480,
                              tile_h=270, font_size=34, quality=90):
    """Один лист: плитки tile_w x tile_h, cols в ряд, подпись КРУПНО ПОД плиткой
    (белым с чёрной обводкой), не поверх кадра. Для координаторского запроса
    (29.12): ruk_sheet.jpg — 480x270, 6 в ряд, секунда под плиткой >=28px."""
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', font_size)
    except Exception:
        font = ImageFont.load_default()

    label_h = font_size + 20
    n = len(image_paths)
    rows = (n + cols - 1) // cols
    sheet_w = cols * tile_w
    sheet_h = rows * (tile_h + label_h)
    sheet = Image.new('RGB', (sheet_w, sheet_h), 'black')
    draw = ImageDraw.Draw(sheet)

    for i, (path, label) in enumerate(zip(image_paths, labels)):
        row, col = divmod(i, cols)
        x = col * tile_w
        y = row * (tile_h + label_h)
        try:
            img = Image.open(path).convert('RGB').resize((tile_w, tile_h), Image.LANCZOS)
            sheet.paste(img, (x, y))
        except Exception as e:
            print(f"  кадр {path} не вставлен: {e}")

        text = str(label)
        tb = draw.textbbox((0, 0), text, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        tx = x + (tile_w - tw) // 2
        ty = y + tile_h + (label_h - th) // 2 - tb[1]
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                draw.text((tx + dx, ty + dy), text, fill='black', font=font)
        draw.text((tx, ty), text, fill='white', font=font)

    sheet.save(out_path, 'JPEG', quality=quality)
    print(f"  {out_path}: {os.path.getsize(out_path)/1024:.0f} КБ, плиток {n}")
    return out_path
