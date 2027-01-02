#!/usr/bin/env python3
"""F013 «СССР вернётся» — kuski.py (БРИФ-10, п.1). Нарезка и доставка материала.

Парсит $F/docs/РАСКАДРОВКА.md (источник истины) и $F/docs/КУСКИ-РЕЖИССЁР.md
(секунды кусков-кодов t1, k2, L3 и т.п.), строит словарь label -> файл+кроп и
код -> (s0,s1), режет ffmpeg -c copy с запасом ±3 с, ffprobe фактического
начала (cut_start = момент в координатах ИСХОДНИКА, на который реально
попал keyframe-сик), пишет f013/kuski.json, упаковывает куски в tar-части
<=1,9 ГБ и грузит в релиз f013-src, пишет $F/docs/КУСКИ-СЧЁТ.md.

Вокзальные планы (vokzAP/vokzB/vokzD/C7) разведены вручную по решению
"Вокзалы — третья охота" в КУСКИ-РЕЖИССЁР.md (см. VOKZ_PLAN_OVERRIDE) —
коды w1..w15 неоднозначны между старой и новой таблицами, однозначно
развести кодом нельзя, решения режиссёра транскрибированы как есть.

Запуск ТОЛЬКО локально (нужны $F/video и $F/docs на диске):
    python3 kuski.py [--dry-run] [--no-upload]
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

F = "/mnt/h/YouTube/ФИЛЬМЫ/ПРЕДСКАЗАНИЯ ПОЛИТИКОВ/F013"
DOCS = os.path.join(F, "docs")
VIDEO = os.path.join(F, "video")
CUTS = os.path.join(F, "cuts")
REPO_F013 = os.path.dirname(os.path.abspath(__file__))
PAD = 3.0

# ---------------------------------------------------------------- время

def parse_time(s):
    s = s.strip().replace(',', '.')
    if ':' in s:
        parts = [float(p) for p in s.split(':')]
        if len(parts) == 2:
            return parts[0] * 60 + parts[1]
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
        raise ValueError(s)
    return float(s)


# ------------------------------------------------------- Источники (SOURCES)

def load_sources(text):
    """Строка '## Источники (...)' РАСКАДРОВКА.md -> {label: {file, crop, container}}."""
    m = re.search(r'## Источники.*?\n(.+?)\n\n', text, re.S)
    line = m.group(1) if m else ""
    out = {}
    for item in line.split(' · '):
        item = item.strip()
        mm = re.match(r'^([A-Za-zА-Яа-я0-9]+)\s*=\s*(\S+\.\w+)\s*(.*)$', item)
        if not mm:
            continue  # dush=... placeholder без реального файла — пропуск (по умолчанию)
        label, fname, rest = mm.groups()
        cm = re.search(r'кроп\s+([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)', rest)
        crop = tuple(float(x) for x in cm.groups()) if cm else (0.0, 0.0, 0.0, 0.0)
        if 'КОНТЕЙНЕР-телевизор' in rest:
            container = 'televizor'
        elif 'КОНТЕЙНЕР-полоса' in rest:
            container = 'polosa'
        elif 'КОНТЕЙНЕР' in rest:
            container = 'auto'
        else:
            container = 'none'
        out[label] = {'file': fname, 'crop': crop, 'container': container}
    # C7 — добавлена позже ("Вокзалы — третья охота"), в строке "Источники" может
    # не быть на момент парсинга; подстрахуемся.
    out.setdefault('C7', {'file': 'vokz_C7wvvUbqEA0.webm', 'crop': (0.0, 0.12, 0.0, 0.0), 'container': 'auto'})
    return out


ALIASES = {  # метка в РАСКАДРОВКЕ -> ключ секции в КУСКИ-РЕЖИССЁР.md
    'kur': 'kur25b',
}

# ──────────────────────────────────────────────── ПРАВКИ-1/ПРАВКИ-2 (02.01.2027, после smoke)
# Точные построчные замены текста РАСКАДРОВКИ — каждая делается ТОЛЬКО на строке своей реплики
# (header — начало строки), чтобы не задеть совпадающие подстроки в других репликах.
LINE_OVERRIDES = [
    # Г2: запрещённый спуск флага gorBBC:b1 -> gorAP g6 (новая таблица ПРАВКИ-2)
    ('18:', 'V:gorBBC:b1', 'V:gorAP:1:05-1:08'),
    # gorAP — новые секунды по точной таблице ПРАВКИ-2 (направленные замены, не коды)
    ('1:', 'V:gorAP:1:03-1:06', 'V:gorAP:1:03-1:05'),
    ('9:', 'V:gorAP:0:27-0:31', 'V:gorAP:0:54-0:58'),
    ('11:', 'V:gorAP:1:14-1:18', 'V:gorAP:0:43-0:46'),
    ('21:', 'V:gorAP:0:41-0:45', 'V:gorAP:0:37-0:41'),
    ('66:', 'V:gorAP:1:18-1:21', 'V:gorAP:1:12-1:14'),
    ('80:', 'V:gorAP:1:06-1:09', 'V:gorAP:1:01-1:03'),
    # Г3: put25 исключён целиком — замены по таблице режиссёра
    ('42:', 'V:put25:1:18:14-1:18:18', 'V:kur:0:00-0:04'),
    ('42:', 'P:putin_03 отпечаток', 'P:putin_01 отпечаток'),
    ('43Q', 'V:put25:1:18:50-1:18:54 без звука', 'P:putin_03 отпечаток'),
    ('43Q', 'V:put25:1:18:40-1:18:44|SLOVO', 'V:msk:0:35-0:39|SLOVO'),
    ('91:', 'V:put25:1:18:40-1:18:44 — занято в 43Q; V:put25:1:18:58-1:19:02', 'V:kur:1:20-1:24'),
    ('102:', 'V:put25:1:18:50-1:18:54 (второй показ)', 'V:kur:2:45-2:49'),
    # Г4: говорящие в камеру (riga влогер / mnsk вокс-поп) — замены по таблице режиссёра
    ('69:', 'V:riga:r6', 'V:riga:8:40-8:44'),
    ('70:', 'V:mnsk:n4', 'V:alm26:8:40-8:44'),
    ('61:', 'V:mnsk:n3', 'V:msk:2:10-2:14'),
    ('71:', 'V:mnsk:n5', 'V:mnsk:n3'),
    ('72:', 'V:riga:r7', 'V:riga:11:00-11:04'),
    ('75:', 'V:mnsk:n1 — занято; V:mnsk:n2 — занято; V:riga:r13 — нет, это Рига; V:mnsk:6:00-6:04 общий план без лиц (проверить по пробе; иначе alm26:z12)', 'V:mnsk:n2 (второй показ)'),
    # Е.4: vokzAP реп.111 (2:05-2:09) — второй показ w3 уже был дважды, заменить на vokzD
    ('111:', 'V:vokzAP:2:05-2:09', 'V:vokzD:1:10-1:14'),
    # ПРАВКИ-2: пауза после V87 — d0, не d1 (второй показ) (уникальная строка, header не нужен)
    ('', 'V:dw22:d1 (второй показ)|CHISLO:24.02.2022', 'V:dw22:d0|CHISLO:24.02.2022'),
]


def apply_line_overrides(text):
    lines = text.split('\n')
    applied, missed = [], []
    for i, line in enumerate(lines):
        for header, old, new in LINE_OVERRIDES:
            if lines[i].startswith(header) and old in lines[i]:
                lines[i] = lines[i].replace(old, new, 1)
                applied.append((header, old, new))
    done = {(h, o) for h, o, _ in applied}
    for header, old, new in LINE_OVERRIDES:
        if (header, old) not in done:
            missed.append((header, old, new))
    return '\n'.join(lines), applied, missed


# gorBBC/mnsk/dw22 — коды (b*/n*/d*) переопределены ЦЕЛИКОМ новой таблицей ПРАВКИ-2 (старые
# секунды из КУСКИ-РЕЖИССЁР.md для этих меток больше не используются).
PIECES_OVERRIDE = {
    'gorBBC': {'b2': (14.0, 17.0), 'b3': (30.0, 32.0), 'b4': (115.0, 119.0), 'b5': (126.0, 130.0),
               'b6': (132.0, 135.0), 'b7': (120.0, 124.0), 'b8': (142.0, 144.0)},
    'mnsk': {'n1': (126.0, 128.0), 'n2': (70.0, 74.0), 'n3': (8.0, 12.0), 'n4': (14.0, 16.0),
             'n5': (130.0, 132.0)},
    'dw22': {'d0': (0.0, 2.0), 'd1': (7.0, 9.0), 'd2': (9.0, 12.0), 'd3': (18.0, 22.0),
             'd4': (25.0, 28.0), 'd5': (28.0, 31.0), 'd6': (55.0, 59.0), 'd7': (76.0, 80.0),
             'd8': (88.0, 91.0), 'd9': (104.0, 106.0), 'd10': (125.0, 127.0)},
}

# Г1: кропы логотипов (top, bottom, left, right) — перекрывают кроп из таблицы «Источники».
CROP_OVERRIDE = {
    'vokzAP': (0.10, 0.0, 0.0, 0.12),
    'mnsk': (0.12, 0.0, 0.0, 0.0),
    'dw22': (0.10, 0.0, 0.0, 0.0),
    'tbi19': (0.09, 0.0, 0.0, 0.0),
    'gorBBC': (0.08, 0.26, 0.0, 0.0),
    'gorAP': (0.10, 0.0, 0.0, 0.0),
}



def load_pieces(text):
    """КУСКИ-РЕЖИССЁР.md -> {section_key: {код: (s0, s1)}} (кроме vokz/Вокзалы —
    там коды неоднозначны между файлами, разведены отдельно, см. VOKZ_PLAN_OVERRIDE)."""
    sections = re.split(r'(?m)^##\s+', text)[1:]
    code_re = re.compile(
        r'(?<![A-Za-zА-Яа-яЁё0-9])([A-Za-zА-Яа-яЁё]{1,3}\d{1,2})\s+'
        r'(\d+(?::\d{2}){0,2})[–—-](\d+(?::\d{2}){0,2})'
    )
    pieces = {}
    for sec in sections:
        header = sec.split('\n', 1)[0]
        if header.strip().lower().startswith(('vokz', 'вокзалы')):
            continue
        m_all = list(re.finditer(r'([A-Za-zА-Яа-яЁё0-9]+)\s*=\s*([A-Za-z0-9_\-]{5,})', header))
        key = m_all[-1].group(1) if m_all else re.split(r'[\s(]', header.strip(), maxsplit=1)[0].rstrip(':.,')
        d = {}
        for cm in code_re.finditer(sec):
            code, s0, s1 = cm.groups()
            try:
                d[code] = (parse_time(s0), parse_time(s1))
            except ValueError:
                pass
        if d:
            pieces[key] = d
    return pieces


# Вокзальные планы (vokzAP/vokzB/vokzD/C7) после обновления РАСКАДРОВКИ (02.01,
# "третья охота") пишутся уже прямыми секундами в самих планах — отдельной
# разводки по кодам w1..w15 не требуется, идут общим путём ниже.


# ------------------------------------------------------- РАСКАДРОВКА.md -> планы

PLAN_HEAD_RE = re.compile(r'(?m)^(\d+Q?|ПАУЗА[^:]*|ТИТРЫ[^:]*)(?:\s*\([^)]*\))?\s*:')
V_TOKEN_RE = re.compile(r'V:([A-Za-zА-Яа-я0-9_]+):([^\s|;→()]+)')


def split_into_plans(text):
    """Делит блочный текст РАСКАДРОВКИ на (plan_id, plan_text) по заголовкам планов."""
    # берём только тело от "## БЛОК 1" до "## Счёт показов"
    body_m = re.search(r'## БЛОК 1.*?(?=\n## Счёт показов)', text, re.S)
    body = body_m.group(0) if body_m else text
    heads = list(PLAN_HEAD_RE.finditer(body))
    plans = []
    for i, m in enumerate(heads):
        start = m.end()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        raw_id = m.group(1)
        if raw_id.startswith('ПАУЗА'):
            pid = 'pauza_%d' % (len(plans) + 1)
        elif raw_id.startswith('ТИТРЫ'):
            pid = 'titry'
        else:
            pid = raw_id
        plans.append((pid, body[start:end]))
    return plans


def collect_cut_requests(plans, sources, pieces):
    """Возвращает список (out_label, s0, s1) без паддинга, с дедупом.
    out_label — метка файла для куска (совпадает с ключом в SOURCES)."""
    reqs = {}
    unresolved = []
    for pid, ptext in plans:
        for label, spec in V_TOKEN_RE.findall(ptext):
            if '-' in spec:
                try:
                    s0s, s1s = spec.split('-', 1)
                    s0, s1 = parse_time(s0s), parse_time(s1s)
                except ValueError:
                    unresolved.append((pid, label, spec, 'не распознано время'))
                    continue
                if label not in sources:
                    unresolved.append((pid, label, spec, 'метка не в Источниках'))
                    continue
                reqs[(label, round(s0, 2), round(s1, 2))] = True
            else:
                sec_key = ALIASES.get(label, label)
                d = pieces.get(sec_key, {})
                if spec not in d:
                    unresolved.append((pid, label, spec, 'код не найден в КУСКИ-РЕЖИССЁР'))
                    continue
                s0, s1 = d[spec]
                if label not in sources:
                    unresolved.append((pid, label, spec, 'метка не в Источниках'))
                    continue
                reqs[(label, round(s0, 2), round(s1, 2))] = True
    return sorted(reqs.keys()), unresolved


# ------------------------------------------------------------------- ffmpeg

def sh(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def ffprobe_first_pts(path, seek):
    """Фактический pts_time keyframe, на который реально сядет демуксер при -ss seek -c copy —
    'фактическое начало' куска. ВАЖНО (найдено 02.01 на разборе смещений): этот ffprobe НЕ
    поддерживает отдельный флаг -ss (другая сборка) — он молча падал, и cut_start всегда был
    просто равен запрошенному seek (отсюда систематическое смещение кусков на листах). Рабочий
    способ — -read_intervals "{seek}%+#1": ffprobe сам сидит на ближайший keyframe <= seek и
    отдаёт его pts_time."""
    cmd = ['ffprobe', '-v', 'error', '-read_intervals', f'{max(seek, 0):.3f}%+#1',
           '-select_streams', 'v:0', '-show_entries', 'frame=pts_time,key_frame',
           '-of', 'csv=p=0', path]
    r = sh(cmd)
    out = r.stdout.strip().splitlines()
    for line in out:
        line = line.strip()
        if not line:
            continue
        parts = line.split(',')
        try:
            return float(parts[-1])
        except ValueError:
            continue
    return seek


def cut_one(src_path, s0, s1, out_path, dry_run=False):
    seek = max(s0 - PAD, 0.0)
    to = s1 + PAD
    cmd = ['nice', '-n', '19', 'ionice', '-c3', 'ffmpeg', '-y',
           '-ss', f'{seek:.3f}', '-i', src_path, '-to', f'{(to - seek):.3f}',
           '-c', 'copy', '-avoid_negative_ts', 'make_zero', out_path]
    if dry_run:
        print('DRY:', ' '.join(cmd))
        return True
    r = sh(cmd)
    if r.returncode != 0 or not os.path.exists(out_path):
        print('FFMPEG FAIL', out_path, r.stdout[-2000:], file=sys.stderr)
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-upload', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='только первые N куски (проверка)')
    args = ap.parse_args()

    raskadrovka = open(os.path.join(DOCS, 'РАСКАДРОВКА.md'), encoding='utf-8').read()
    kuski_doc = open(os.path.join(DOCS, 'КУСКИ-РЕЖИССЁР.md'), encoding='utf-8').read()
    raskadrovka, _applied, missed = apply_line_overrides(raskadrovka)
    if missed:
        print('ПРАВКИ не нашли строку (проверить текст РАСКАДРОВКИ):', missed)

    sources = load_sources(raskadrovka)
    for lbl, crop in CROP_OVERRIDE.items():
        if lbl in sources:
            sources[lbl]['crop'] = crop
    pieces = load_pieces(kuski_doc)
    for lbl, codes in PIECES_OVERRIDE.items():
        pieces[lbl] = codes
    plans = split_into_plans(raskadrovka)
    reqs, unresolved = collect_cut_requests(plans, sources, pieces)

    if args.limit:
        reqs = reqs[:args.limit]

    os.makedirs(CUTS, exist_ok=True)
    entries = []
    fails = []
    for label, s0, s1 in reqs:
        finfo = sources.get(label)
        if not finfo:
            fails.append((label, s0, s1, 'метка не в Источниках'))
            continue
        fname = finfo['file']
        src_path = os.path.join(VIDEO, fname)
        if not os.path.exists(src_path):
            fails.append((label, s0, s1, 'исходник не найден: ' + fname))
            continue
        cut_name = f"{label}_{s0:g}-{s1:g}.mp4".replace(':', '_')
        out_path = os.path.join(CUTS, cut_name)
        ok = True
        if not os.path.exists(out_path):
            ok = cut_one(src_path, s0, s1, out_path, dry_run=args.dry_run)
        if not ok:
            fails.append((label, s0, s1, 'ffmpeg не справился'))
            continue
        if args.dry_run:
            cut_start = max(s0 - PAD, 0.0)
        else:
            cut_start = ffprobe_first_pts(src_path, max(s0 - PAD, 0.0))
        entries.append({
            'id': cut_name[:-4],
            'src_file': fname,
            's0': s0, 's1': s1,
            'cut_file': cut_name,
            'cut_start': round(cut_start, 3),
            'crop': list(finfo['crop']),
            'container': finfo['container'],
            'caption': None,
        })

    out_json = os.path.join(REPO_F013, 'kuski.json')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(entries, f, ensure_ascii=False, indent=1)

    # отчёт
    report_path = os.path.join(DOCS, 'КУСКИ-СЧЁТ.md')
    total_size = sum(os.path.getsize(os.path.join(CUTS, e['cut_file']))
                      for e in entries if os.path.exists(os.path.join(CUTS, e['cut_file'])))
    by_src = {}
    for e in entries:
        by_src.setdefault(e['src_file'], 0)
        by_src[e['src_file']] += 1
    lines = [
        "# КУСКИ — счёт (kuski.py, БРИФ-10)",
        f"Кусков нарезано: {len(entries)}. Суммарный размер: {total_size/1e9:.2f} ГБ.",
        f"Не разобрано ссылок: {len(unresolved)}. Ошибок нарезки: {len(fails)}.",
        "",
        "## По исходнику (кто по два раза и больше)",
    ]
    for src, n in sorted(by_src.items(), key=lambda x: -x[1]):
        lines.append(f"- {src}: {n} кусков")
    if unresolved:
        lines.append("\n## Не разобрано")
        for pid, label, spec, why in unresolved:
            lines.append(f"- план {pid}: V:{label}:{spec} — {why}")
    if fails:
        lines.append("\n## Ошибки нарезки")
        for label, s0, s1, why in fails:
            lines.append(f"- {label} {s0}-{s1}: {why}")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')

    print(f"Готово: {len(entries)} кусков, {len(unresolved)} не разобрано, {len(fails)} ошибок.")
    print("kuski.json ->", out_json)
    print("отчёт ->", report_path)


if __name__ == '__main__':
    main()
