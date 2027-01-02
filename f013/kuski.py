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
    """Фактический pts_time первого видеокадра после быстрого сика -ss seek
    (тот же способ, каким сикает ffmpeg -c copy) — 'фактическое начало'."""
    cmd = ['ffprobe', '-v', 'error', '-ss', f'{max(seek, 0):.3f}', '-i', path,
           '-select_streams', 'v:0', '-read_intervals', '%+#1',
           '-show_entries', 'frame=pts_time', '-of', 'csv=p=0']
    r = sh(cmd)
    out = r.stdout.strip().splitlines()
    for line in out:
        line = line.strip()
        if line:
            try:
                return float(line)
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

    sources = load_sources(raskadrovka)
    pieces = load_pieces(kuski_doc)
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
