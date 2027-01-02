#!/usr/bin/env python3
"""F013 «СССР вернётся» — raskadrovka_build.py (БРИФ-10, п.2). Собирает f013/raskadrovka.json
из $F/docs/РАСКАДРОВКА.md (источник истины) + тайминг реплик.

До появления f013/voice/timing.json тайминг реплик — ЗАГЛУШКА: метки времени из
$F/docs/СЦЕНАРИЙ-v3.md (колонка «**N · m:ss · ГОЛОС**», расставлены не на каждой реплике —
только на «поворотах»; реплики между метками делят интервал поровну), общая длина фильма
13:33 — правый край. Врезки/паузы/титры берут длины ПРЯМО из РАСКАДРОВКИ (они записаны в
секундах, не весами) — тайминг-заглушка им не нужна. После того как voice/timing.json
появится — пересобрать тем же скриптом с --timing f013/voice/timing.json (переключает
источник длин обычных реплик на настоящий).

Запуск (локально — нужны docs на H:):
    python3 raskadrovka_build.py [--timing voice/timing.json] [--out raskadrovka.json]
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kuski as K
import tablo as TB

F = K.F
DOCS = K.DOCS

# ──────────────────────────────────────────────────────── вспомогательное

def load_kuski_index():
    path = os.path.join(HERE, 'kuski.json')
    data = json.load(open(path, encoding='utf-8'))
    idx = {}
    for e in data:
        idx[(e['src_file'], round(e['s0'], 2), round(e['s1'], 2))] = e
    return idx


COUNTRY_ISO = {
    'литва': 'LTU', 'латвия': 'LVA', 'эстония': 'EST', 'россия': 'RUS', 'белоруссия': 'BLR',
    'казахстан': 'KAZ', 'армения': 'ARM', 'киргизия': 'KGZ', 'украина': 'UKR', 'грузия': 'GEO',
    'молдавия': 'MDA', 'сербия': 'SRB',
}
CITY_LONLAT = {
    'москва': (37.62, 55.75), 'рига': (24.10, 56.95), 'тбилиси': (44.79, 41.72),
    'киев': (30.52, 50.45), 'крым': (34.10, 45.05), 'астана': (71.43, 51.18),
    'ереван': (44.51, 40.18), 'минск': (27.57, 53.90), 'алма-ата': (76.95, 43.24),
    'дублин': (-6.26, 53.35), 'душанбе': (68.78, 38.54),
}

# ──────────────────────────────────────────────────────── тайминг-заглушка

SCEN_MARK_RE = re.compile(r'\*\*(\d+)([A-ZА-Я]?)\s*·\s*(\d+):(\d+)\s*·\s*[А-Я]+\*\*')
TOTAL_RUNTIME = 13 * 60 + 33.0


def load_timing_stub(scenario_text):
    marks = []
    for m in SCEN_MARK_RE.finditer(scenario_text):
        n = int(m.group(1))
        t0 = int(m.group(3)) * 60 + int(m.group(4))
        marks.append((n, float(t0)))
    marks.sort()
    return marks


def reprica_span(marks, n, max_n):
    """[t0,t1) для реплики n — интерполяция между известными метками (заглушка)."""
    # ближайшая метка <= n и ближайшая метка > n
    lo = None; hi = None
    for (mn, mt) in marks:
        if mn <= n: lo = (mn, mt)
        if mn > n and hi is None: hi = (mn, mt)
    lo = lo or (1, 0.0)
    hi = hi or (max_n + 1, TOTAL_RUNTIME)
    span = hi[1] - lo[1]
    count = hi[0] - lo[0]
    if count <= 0: count = 1
    step = span / count
    t0 = lo[1] + (n - lo[0]) * step
    t1 = t0 + step
    return t0, t1


def load_razbor_text(path):
    """РАЗБОР.tsv -> {реплика_№: текст_реплики} (первая непустая строка в группе)."""
    import csv
    out = {}
    if not os.path.exists(path):
        return out
    for row in csv.DictReader(open(path, encoding='utf-8'), delimiter='\t'):
        n = row.get('реплика_№', '').strip()
        txt = row.get('текст_реплики', '').strip()
        if n and txt and n not in out:
            out[n] = txt
    return out


def _norm_text(s):
    s = s.lower().replace('ё', 'е')
    s = re.sub(r'[^a-zа-я0-9 ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def resolve_spans_by_text(plans, annots, tsv_text_by_n, timing_by_id):
    """координатор 02.01: обычные реплики «Планеты» сопоставляются с timing.json НЕ по номеру
    (P001..P102 — порядковые номера реплик «Планеты» по тексту, не по сценарию), а по ТЕКСТУ
    (РАЗБОР.tsv, столбец текст_реплики) через difflib, normalize регистр/ё/пробелы. Врезки
    (ВРЕЗКА Vnn) и «Ольга» (ОЛЬГА On) и цитата P043Q — по прямому id (аннотация/правило)."""
    import difflib
    planeta_pool = [(eid, e) for eid, e in timing_by_id.items() if e.get('type') == 'planeta' and eid != 'P043Q']
    used = set()
    out = {}
    for (pid, _ptext), annot in zip(plans, annots):
        base = re.match(r'\d+', pid)
        if not base:
            continue   # ПАУЗА/ТИТРЫ — не реплики, тайминг не из timing.json
        m_vr = re.search(r'ВРЕЗКА\s+(V\d+)', annot)
        m_ol = re.search(r'ОЛЬГА\s+(O\d+)', annot)
        if m_vr and m_vr.group(1) in timing_by_id:
            e = timing_by_id[m_vr.group(1)]; out[pid] = (e['t0'], e['t1']); used.add(m_vr.group(1)); continue
        if m_ol and m_ol.group(1) in timing_by_id:
            e = timing_by_id[m_ol.group(1)]; out[pid] = (e['t0'], e['t1']); used.add(m_ol.group(1)); continue
        if pid.endswith('Q') and 'P043Q' in timing_by_id:
            e = timing_by_id['P043Q']; out[pid] = (e['t0'], e['t1']); used.add('P043Q'); continue
        txt = tsv_text_by_n.get(base.group(0))
        if not txt:
            continue
        ntxt = _norm_text(txt)
        best_id, best_ratio = None, 0.0
        for eid, e in planeta_pool:
            if eid in used:
                continue
            r = difflib.SequenceMatcher(None, ntxt, _norm_text(e.get('text', ''))).ratio()
            if r > best_ratio:
                best_ratio, best_id = r, eid
        if best_id and best_ratio >= 0.55:
            e = timing_by_id[best_id]; out[pid] = (e['t0'], e['t1']); used.add(best_id)
    return out


def load_timing_json(path):
    data = json.load(open(path, encoding='utf-8'))
    entries = data['entries'] if isinstance(data, dict) else data
    return {d['id']: d for d in entries}


def load_sequence_ids(path):
    """f013/voice/sequence.json — 112 элементов строго по порядку раскадровки (позиция N = план
    N; проверено: индекс 42 = P043Q, индекс 56 = O1 — совпадает с «43Q → P043Q», «57 (ОЛЬГА O1)»
    из БРИФ-10 п.2). Даёт мост номер_плана -> id в timing.json."""
    if not os.path.exists(path):
        return {}
    seq = json.load(open(path, encoding='utf-8'))
    return {i + 1: e['id'] for i, e in enumerate(seq)}


# ──────────────────────────────────────────────────────── разбор плана (DSL)

SHOT_RE = re.compile(r'\[([^\]]+)\]')


def parse_shot_bracket(raw):
    """'[w|BASE|OVERLAYS|SOUND]' -> (weight_str, base_str, overlays_str, sound_str)."""
    parts = raw.split('|')
    while len(parts) < 4:
        parts.append('')
    return parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip()


def parse_weight(w):
    """вес: 'N с' -> абсолютные секунды (float, is_abs=True); иначе целое -> пропорциональный вес."""
    m = re.match(r'([\d,.]+)\s*с', w)
    if m:
        return float(m.group(1).replace(',', '.')), True
    try:
        return float(w), False
    except ValueError:
        return 1.0, False


LAST_BASE_TOKEN_RE = re.compile(r'(?:^|(?<=\s))(?:V|P|T|Z|SPLIT):')


def pick_last_base(base_str):
    """«занято»-цепочки: берём ПОСЛЕДНИЙ V:/P:/T:/Z:/SPLIT: токен в строке (правило #15 БРИФ-10)."""
    idxs = [m.start() for m in LAST_BASE_TOKEN_RE.finditer(base_str)]
    if not idxs:
        return base_str.strip()
    return base_str[idxs[-1]:].strip()


_LAYOUT_CYCLE = ['ekran', 'naklon', 'televizor', 'polosa']
_layout_state = {'last': None}


def next_layout(forced=None):
    if forced:
        _layout_state['last'] = forced
        return forced
    allowed = [l for l in _LAYOUT_CYCLE if l != _layout_state['last']]
    pick = allowed[0]
    _layout_state['last'] = pick
    return pick


_zone_state = {'last': 'bottom'}


def next_text_zone():
    _zone_state['last'] = 'top' if _zone_state['last'] == 'bottom' else 'bottom'
    return _zone_state['last']


def resolve_video_base(spec, sources, pieces, kuski_idx, unresolved, report):
    """'V:label:spec' (без 'V:') -> base dict видео, опираясь на kuski.json (cut_file/cut_start)."""
    label, _, rest = spec.partition(':')
    rest2 = rest
    flags = {}
    if ' без звука' in rest2:
        flags['no_sound'] = True
        rest2 = rest2.replace(' без звука', '')
    # срезать пояснения в скобках/после второй запятой, если остались
    rest2 = re.split(r'\s*\(', rest2, maxsplit=1)[0].strip()
    finfo = sources.get(label)
    if not finfo:
        unresolved.append(('vid', label, spec))
        return None, flags
    tm = re.match(r'([\d.:]+)\s*-\s*([\d.:]+)', rest2)
    if tm:
        try:
            s0, s1 = K.parse_time(tm.group(1)), K.parse_time(tm.group(2))
        except ValueError:
            unresolved.append(('vid_time', label, spec)); return None, flags
    else:
        code = rest2.split()[0] if rest2.split() else rest2
        d = pieces.get(K.ALIASES.get(label, label), {})
        if code not in d:
            unresolved.append(('vid_code', label, spec)); return None, flags
        s0, s1 = d[code]
    key = (finfo['file'], round(s0, 2), round(s1, 2))
    entry = kuski_idx.get(key)
    if not entry:
        unresolved.append(('vid_kuski', label, spec)); return None, flags
    local_s0 = max(0.0, s0 - entry['cut_start'])
    low_res = finfo['container'] != 'none'
    base = {
        'type': 'video', 'asset': entry['id'], 's0': round(local_s0, 3),
        'crop': _crop_dict(finfo['crop']), 'motion': 'zoom_in',
    }
    if low_res:
        forced = finfo['container'] if finfo['container'] in ('televizor', 'polosa') else None
        base['layout'] = next_layout(forced)
        if forced:
            base['layout_forced'] = True   # источник с тяжёлым брендингом — контейнер жёстко задан
            # докой (put25/sg99/fury); «не дважды подряд» тут не применяется — другого выбора нет
    else:
        base['full'] = True
    base['_label'] = label
    return base, flags


def _crop_dict(crop):
    top, bottom, left, right = crop
    if not any(crop):
        return None
    return {'x': left, 'y': top, 'w': max(0.05, 1 - left - right), 'h': max(0.05, 1 - top - bottom)}


PHOTO_MOTION = {
    'наезд': 'zoom_in', 'отъезд': 'zoom_out', 'проезд': 'pan_l',
    'отпечаток': 'zoom_in', 'медленный наезд': 'zoom_in', 'медленный отъезд': 'zoom_out',
}


# Г6: фото с людьми в рост — наезд по центру срезает лицо (видны ноги/торс); кадрировать по
# верхней трети (crop_y=0.0 — якорь сверху источника).
PHOTO_CROP_TOP = {
    'nazarbaev_msu_1994_01', 'nazarbaev_msu_1994_02', 'zhirinovsky_1991_02',
    'nazarbaev_05', 'biden_01', 'lukashenko_2025_04',
}


def resolve_photo_base(spec):
    """'P:filename слово слово' -> base dict фото."""
    rest = spec[2:] if spec.startswith('P:') else spec
    rest = re.split(r'\s*\(', rest, maxsplit=1)[0].strip()
    toks = rest.split(None, 1)
    fname = toks[0] if toks else rest
    desc = toks[1] if len(toks) > 1 else ''
    motion = 'zoom_in'
    for k, v in PHOTO_MOTION.items():
        if k in desc:
            motion = v; break
    if fname in PHOTO_CROP_TOP:
        return {'type': 'photo', 'asset': fname, 'motion': motion, 'crop_y': 0.0}
    return {'type': 'photo', 'asset': fname, 'motion': motion}


def resolve_tablo_base(spec):
    state = spec[2:] if spec.startswith('T:') else spec
    state = state.split()[0].strip()
    if state not in TB.STATES and state[:-1] in TB.STATES:
        # "S38b" и т.п. — буквенный суффикс для под-варианта состояния, отдельно не описан
        # tablo.py; простейший вариант — базовое состояние без буквы (решено по умолчанию).
        state = state[:-1]
    cam = (TB.STATES.get(state) or {}).get('cam', 'B')
    return {'type': 'tablo', 'state': state, 'cam': cam}


def resolve_zal_base(spec, block):
    desc = spec[2:] if spec.startswith('Z:') else spec
    if 'распахива' in desc or 'открыт' in desc:
        return {'type': 'chemodany', 'open': 1.0}
    if 'захлопыва' in desc or 'уезжают' in desc:
        return {'type': 'chemodany', 'open': 0.0}
    return {'type': 'zal', 'cam': 'B', 'lyudi': 1.0}


def build_base(base_str, sources, pieces, kuski_idx, unresolved, report, block):
    eff = pick_last_base(base_str)
    if eff.startswith('SPLIT:'):
        m = list(re.finditer(r'V:\S+', eff))
        parts = []
        for mm in m[:2]:
            b, _ = resolve_video_base(mm.group(0)[2:], sources, pieces, kuski_idx, unresolved, report)
            parts.append(b or {'type': 'none'})
        while len(parts) < 2:
            parts.append({'type': 'none'})
        return {'type': 'split', 'left': parts[0], 'right': parts[1]}, {}
    if eff.startswith('V:'):
        return resolve_video_base(eff[2:], sources, pieces, kuski_idx, unresolved, report)
    if eff.startswith('P:'):
        return resolve_photo_base(eff), {}
    if eff.startswith('T:'):
        return resolve_tablo_base(eff), {}
    if eff.startswith('Z:'):
        return resolve_zal_base(eff, block), {}
    if eff.startswith('KARTA'):   # "KARTA во весь кадр: ..." как БАЗА (БРИФ-10, п.2) — движок
        # f013 не умеет карту-базу отдельно от оверлея; простейший вариант (решено по умолчанию):
        # фон — 3D зал ожидания (всегда доступен, не требует файла; base=none тут запрещён
        # гейтом gate_empty_frame — "чёрный фон вокруг карточки"), карта — первым оверлеем.
        return {'type': 'zal', 'cam': 'A', 'lyudi': 1.0}, {'extra_overlay': build_karta(eff)}
    if eff.startswith('DOK:'):   # DOK как БАЗА (редко — скан занимает кадр целиком поверх затемнения)
        file_code = eff[4:].split(':', 1)[0].strip()
        scans_map_local = report.get('_scans_map', {})
        asset = scans_map_local.get(file_code)
        motion = 'zoom_out' if 'отъезд' in eff else 'zoom_in'
        if asset:
            return {'type': 'photo', 'asset': asset, 'motion': motion, 'darken': 0.2}, {}
        unresolved.append(('dok_base_no_scan', file_code, base_str))
        return {'type': 'none'}, {}
    unresolved.append(('base_unknown', eff, base_str))
    return {'type': 'none'}, {}


OV_TOKEN_RE = re.compile(r'^(SLOVO|CHISLO|PLASHKA|DOK|KARTA|IKON|2D|DIAG|CAP)\s*:?\s*(.*)$', re.S)

# реальные имена из ikon13.ICONS (набор f009, см. БРИФ-10 п.2 — «если иконки нет в наборе,
# взять ближайшую и записать в отчёт», см. icons_fallback ниже).
ICON_KEYWORDS = {
    'часы': 'clock_midnight', 'чемодан': 'archive_box', 'кресло': 'two_chairs',
    'лупа': 'magnifier', 'весы': 'scales', 'флаг': 'flag_rf', 'календарь': 'calendar',
    'микрофон': 'mic', 'стрелк': 'arrow_hand', 'касса': 'ballot_box', 'наушник': 'mic',
    'печать': 'stamp_forbidden', 'штамп': 'stamp_forbidden', 'ручка': 'pen_sign',
    'подпис': 'pen_sign', 'перо': 'pen_sign', 'замок': 'lock', 'граница': 'border_post',
    'шлагбаум': 'barrier', 'рукопожат': 'handshake', 'книга': 'book', 'самолёт': 'plane',
    'молоток судьи': 'gavel', 'судья': 'gavel', 'люди': 'people_row', 'человек': 'person_rising',
    'силуэт': 'head_silhouette', 'папка': 'folder', 'газета': 'newspaper_line',
    'бюллетень': 'ballot_box', 'урна': 'ballot_box', 'стена': 'wall', 'стекло': 'glass_whole',
    'разбит': 'glass_cracked', 'бумажная лента': 'film_reel', 'телетайп': 'typewriter',
    'кольцо': 'ballot_box',
    'флаж': 'flags_row',   # стем «флаж» ловит флажок/флажки/флажка/флажков
    'табличка': 'nameplate_empty', 'вывеска': 'nameplate_empty',
    'стул': 'two_chairs', 'трибуна': 'nameplate_empty',
    'анкета': 'paper_sheet', 'блокнот': 'paper_sheet', 'листок': 'paper_sheet',
    'лист с одной строкой': 'paper_sheet', 'записка': 'paper_sheet',
    'маятник': 'dial_face', 'осколки': 'glass_cracked',
    'круглый стол': 'two_chairs', 'громкоговоритель': 'bell',
    'телефон на штативе': 'film_reel', 'мост': 'handshake',
    # ПРАВКИ-1: знак вопроса — ПРЯМОЕ совпадение (не общая заглушка, запрещённая по тексту);
    # 4 новые простые иконки по смыслу (ikon13.py: price_tag/crane/trowel/scaffolding).
    'знак вопроса': 'question_mark', 'ценник': 'price_tag', 'кран поднимает': 'crane',
    'мастерок': 'trowel', 'леса': 'scaffolding',
}
ICON_FALLBACK = None   # question_mark как общая заглушка запрещён (ПРАВКИ-1) — см. icons_fallback


def build_overlays(overlays_str, sound_str, base, is_vrezka, scans_map, report):
    out = []
    if not overlays_str or overlays_str == '—':
        return out
    for token in overlays_str.split(';'):
        token = token.strip()
        if not token:
            continue
        m = OV_TOKEN_RE.match(token)
        if not m:
            report['unresolved_overlays'].append(token)
            continue
        kind, body = m.group(1), m.group(2).strip()
        if kind == 'SLOVO':
            red = '2037' in body or 'красн' in body
            out.append({'type': 'tablo_slovo', 'text': re.split(r'\s*\(', body)[0], 'frac_h': 0.065,
                        'zone': next_text_zone(), 'red': red})
        elif kind == 'CHISLO':
            red = '2037' in body
            out.append({'type': 'tablo_chislo', 'text': re.split(r'\s*\(', body)[0], 'frac_h': 0.09,
                        'zone': next_text_zone(), 'red': red})
        elif kind == 'PLASHKA':
            out.append({'type': 'tablo_plashka', 'text': body, 'frac_h': 0.045, 'zone': 'bl'})
        elif kind == 'DOK':
            parts = body.split(':')
            file_code = parts[0].strip()
            what = parts[1].strip() if len(parts) > 1 else ''
            asset = scans_map.get(file_code)
            if not asset:
                report['unresolved_overlays'].append('DOK:' + file_code + ' (скан не найден)')
            ov = {'type': 'dokument', 'pos': 'right', 'style': 'podlet'}
            if asset:
                ov['asset'] = asset
                box, hy = dok_box_for(file_code, what)
                if box:
                    ov['box'] = box; ov['highlight_y'] = hy
                ov['source_label'] = DOK_SOURCE_LABEL.get(file_code, file_code)
            out.append(ov)
        elif kind == 'KARTA':
            out.append(build_karta(body))
        elif kind == 'IKON':
            name = None
            low = body.lower()
            for kw, icon_name in ICON_KEYWORDS.items():
                if kw in low:
                    name = icon_name; break
            if name is None:
                report['icons_fallback'].append(body)
                name = 'paper_sheet'   # нейтральный резерв (НЕ question_mark — он запрещён как общая заглушка)
            # "desc" — исходный текст IKON:... для гейта (БРИФ-10 п.3: повтор считается "по
            # точному тексту", а не по тому, какая иконка библиотеки его рисует — иконок в
            # наборе меньше, чем уникальных замыслов, см. icons_fallback/decided_by_default).
            out.append({'type': 'ikonka', 'name': name, 'desc': body})
        elif kind == '2D':
            out.append(build_2d(body, report))
        elif kind == 'DIAG':
            if base.get('type') == 'video':
                out.append({'type': 'diagramma', 'asset': base.get('asset'), 's0': base.get('s0', 0.0)})
        elif kind == 'CAP':
            out.append({'type': 'caption', 'who': body})
    return out


# ПРАВКИ-1 разд. В: координаты вырезок (доли ширины/высоты исходника) по скану; несколько
# вариантов на файл — выбираются по ключевым словам поля "что" (DOK:file:что:действие).
DOK_BOXES = {
    'IF1': [
        (('шапка', 'дата', '18:03', '18 : 03'), (0.12, 0.09, 0.76, 0.135), 0.5),
        (('чемодан', 'губерни'), (0.13, 0.195, 0.70, 0.285), 0.5),
        (('лучше', 'хуже'), (0.13, 0.29, 0.70, 0.35), 0.5),
    ],
    'IF2': [((), (0.12, 0.09, 0.76, 0.16), 0.5)],
    'ZAP': [
        (('лист 1 верх', 'великие события'), (0.0, 0.02, 1.0, 0.22), 0.5),
        (('лист 1 низ', 'лист 1 нижняя'), (0.0, 0.33, 1.0, 0.50), 0.5),
        (('лист 2', '2040'), (0.0, 0.55, 1.0, 0.78), 0.5),
        (('оба листка',), (0.0, 0.02, 1.0, 0.80), 0.5),
    ],
    'POST': [((), (0.0, 0.0, 1.0, 0.25), 0.5)],
}
for _c in ('FON19', 'FON25', 'ZAK', 'RFE', 'EUR', 'TASS', 'VM', 'RIA', 'GAZ', 'RTVI'):
    DOK_BOXES[_c] = [
        (('заголовок',), (0.0, 0.06, 1.0, 0.28), 0.5),
        (('цитата', 'вырезка', 'строка'), (0.0, 0.28, 1.0, 0.50), 0.5),
    ]
# EIJ/PEW/LEN — без точных координат в ПРАВКИ-1 (проверить на пробе), простейший вариант по
# умолчанию: верхняя половина страницы.
for _c in ('EIJ', 'PEW', 'LEN'):
    DOK_BOXES[_c] = [((), (0.05, 0.08, 0.95, 0.55), 0.5)]

DOK_SOURCE_LABEL = {
    'IF1': 'Интерфакс, 05.09.1991', 'IF2': 'Интерфакс', 'ZAP': 'записка, публикация Telegram',
    'POST': 'пост в Telegram', 'FON19': 'Фонтанка, 2019', 'FON25': 'Фонтанка, 2025',
    'ZAK': 'Известия, 2011', 'RFE': 'RFE/RL, 2012', 'EUR': 'Euronews, 2014',
    'TASS': 'ТАСС, 13.12.2016', 'VM': 'Вечерняя Москва', 'RIA': 'РИА, 2023',
    'GAZ': 'Газета.Ru', 'RTVI': 'RTVI, 2025', 'EIJ': 'Eurasian Integration Journal, 1994',
    'PEW': 'Pew Research Center', 'LEN': 'Lenta.ru, 17.12.1999',
}


def dok_box_for(file_code, what):
    opts = DOK_BOXES.get(file_code)
    if not opts:
        return None, 0.5
    low = what.lower()
    for keys, box, hy in opts:
        if keys and any(k in low for k in keys):
            return box, hy
    return opts[0][1], opts[0][2]


def build_karta(desc):
    low = desc.lower()
    countries = [code for name, code in COUNTRY_ISO.items() if name in low]
    point = None
    for name, (lo, la) in CITY_LONLAT.items():
        if name in low:
            point = {'lon': lo, 'lat': la, 'name': name}; break
    # "desc" — для гейта повтора "по точному тексту" (см. ikonka выше): геопривязка у карты
    # часто одна и та же (москва/точка), а сюжет — разный, ключ повтора не должен их путать.
    if countries:
        return {'type': 'karta', 'style': 'zona', 'countries': countries, 'desc': desc}
    if point:
        return {'type': 'karta', 'style': 'kolco', 'points': [point], 'desc': desc}
    return {'type': 'karta', 'style': 'kolco', 'points': [{'lon': 37.62, 'lat': 55.75, 'name': 'москва'}], 'desc': desc}


NUM_RE = re.compile(r'-?\d+[.,]?\d*')


def _nums(s):
    return [float(x.replace(',', '.')) for x in NUM_RE.findall(s)]


def build_2d(desc, report=None):
    """ПРАВКИ-1 разд. Б: сопоставить '2D:...' с функцией dvumernoe.py по смыслу (ближайшая,
    если точного совпадения нет — записать в отчёт)."""
    low = desc.lower()
    nums = _nums(desc)

    def dvad(fn, **args):
        return {'type': 'dvad', 'fn': fn, 'args': args}

    if 'сложение столбиком' in low or re.search(r'\d+\s*\+\s*\d+\s*=\s*\d+', desc):
        a, b, s = (nums + [0, 0, 0])[:3]
        return dvad('slozhenie', a=int(a), b=int(b), s=int(s))
    if 'секундомер' in low:
        sec = nums[-1] if nums else 2.6
        return dvad('sekundomer', sec=sec)
    if 'тот же счётчик' in low or 'счётчик дней' in low:
        stop = int(nums[-1]) if nums else None
        return dvad('schetchik_dney', nums=[4, 100, 1000], stop=stop)
    if 'таблица сверки' in low:
        filled = 'заполн' in low or 'второй показ' in low
        return dvad('tablica_sverki', filled=filled)
    if 'весы' in low:
        parts = re.split(r'/| и ', desc.split('2D:')[-1]) if False else desc.split()
        return dvad('vesy', left='БЕДА', right='БЛАГО')
    if 'шкала' in low:
        m = re.search(r'«([^»]*≈?\s*(\d+)[^»]*)»', desc)
        label = 'РОССИЯ'
        mm = re.search(r'«([^0-9»]+)', desc)
        if mm:
            label = mm.group(1).strip(' ,:').upper()[:14]
        val = nums[-1] if nums else 50.0
        return dvad('shkala', marks=[(val, label)], active=label)
    if 'две графы' in low or 'две стрелки расходятся' in low:
        m = re.findall(r'([А-ЯЁA-Z][^✓—/]*?)\s*(✓|—)', desc)
        if len(m) >= 2:
            (a, va), (b, vb) = m[0], m[1]
            return dvad('dve_grafy', a=a.strip(), b=b.strip(), va=(va == '✓'), vb=(vb == '✓'))
        return dvad('dve_grafy', a='А', b='Б', va=True, vb=False)
    if 'лучше' in low and 'хуже' in low:
        return dvad('strelki_luchshe_huzhe')
    if 'две карточки' in low:
        items = re.findall(r'«([^»]+)»', desc)
        return dvad('dve_kartochki', texts=(items or ['3–4 ДНЯ — НЕ СБЫЛОСЬ', '15 ЛЕТ — ?'])[:2])
    if 'три пометки' in low or 'пять названий' in low or ('окно поиска' in low):
        items = re.split(r'·|—|,', desc.split(':', 1)[-1])
        return dvad('spisok_pechat', items=[x.strip()[:24] for x in items if x.strip()][:5])
    if 'телетайп' in low:
        m = re.search(r'\d{1,2}:\d{2}', desc)
        return dvad('teletayp', text=m.group(0) if m else desc[-8:])
    if 'рука обводит' in low or 'карандаш ведёт' in low:
        return dvad('ruka_obvodit')
    if 'стена экранов' in low:
        return dvad('stena_ekranov', n=12)
    if 'бюллетень' in low:
        return dvad('byulleten')
    if 'пятнадцать флажков' in low or 'флажки стоят порознь' in low or 'четыре флажка' in low or 'пять флажков' in low:
        n = int(nums[0]) if nums else 5
        return dvad('flazhki', n=n, gasnut=('гаснут' in low or 'остаётся один' in low))
    if 'два флага' in low:
        return dvad('dva_flaga')
    if 'линейка возраста' in low:
        return dvad('lineyka_vozrasta')
    if 'линия времени' in low:
        pts = [int(x) for x in nums]
        labs = re.findall(r'[А-ЯЁ]{3,}', desc)
        return dvad('liniya_vremeni', points=pts or [1999, 2022, 2025], labels=(labs or ['A', 'B', 'C'])[:len(pts or [1999, 2022, 2025])] or ['A', 'B', 'C'])
    if 'листок календаря' in low:
        ns = [int(x) for x in nums] or [5, 6]
        return dvad('kalendar_list', n_top=ns[0], n_under=ns[-1])
    if 'двадцать листков' in low:
        return dvad('listki_kalendarya20')
    if 'лент' in low or 'отматыва' in low or 'перемот' in low or 'пролистывается' in low:
        ns = [int(x) for x in nums] or [1994, 2014]
        return dvad('lenta_let', y0=ns[0], y1=ns[-1])
    if 'годы' in low and 'столбиком' in low:
        ns = [int(x) for x in nums] or [1791, 1871, 1917]
        return dvad('liniya_vremeni', points=ns, labels=[str(n) for n in ns])
    if 'колонка' in low or 'графа' in low:
        return dvad('dve_grafy', a='СТРОИЛИ', b='ПУГАЛИ', va=True, vb=False)
    if report is not None:
        report.setdefault('dvad_fallback', []).append(desc)
    return dvad('spisok_pechat', items=[desc[:30]])


def load_titry_lines(scenario_text):
    """ПРАВКИ-1 Е.2: 'Титры источников' из СЦЕНАРИЙ-v3.md, разбить по ';' на строки."""
    m = re.search(r'## Титры источников\s*\n+(.+?)\n\n', scenario_text, re.S)
    if not m:
        return ['Титры источников не найдены — проверить СЦЕНАРИЙ-v3.md']
    text = m.group(1).strip()
    parts = re.split(r';\s*', text)
    return [p.strip().rstrip('.') for p in parts if p.strip()]


def load_scans_map(raskadrovka_text):
    m = re.search(r'Сканы:\s*(.+?)\n', raskadrovka_text)
    out = {}
    if not m:
        return out
    for item in m.group(1).split(' · '):
        mm = re.match(r'^([A-ZА-Я0-9]+)\s*=\s*(\S+)', item.strip())
        if mm:
            fname = mm.group(2)
            if fname.endswith('.pdf') or fname.endswith('.html'):
                continue  # рендерятся отдельным workflow (п.1) — пока недоступны
            out[mm.group(1)] = fname
    return out


# ──────────────────────────────────────────────────────── основной проход

BLOCK_HEAD_RE = re.compile(r'(?m)^## БЛОК (\d+)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--timing', default=None)
    ap.add_argument('--out', default=os.path.join(HERE, 'raskadrovka.json'))
    args = ap.parse_args()

    raskadrovka_text = open(os.path.join(DOCS, 'РАСКАДРОВКА.md'), encoding='utf-8').read()
    kuski_text = open(os.path.join(DOCS, 'КУСКИ-РЕЖИССЁР.md'), encoding='utf-8').read()
    scenario_text = open(os.path.join(DOCS, 'СЦЕНАРИЙ-v3.md'), encoding='utf-8').read()
    raskadrovka_text, overrides_applied, overrides_missed = K.apply_line_overrides(raskadrovka_text)

    sources = K.load_sources(raskadrovka_text)
    for lbl, crop in K.CROP_OVERRIDE.items():
        if lbl in sources:
            sources[lbl]['crop'] = crop
    pieces = K.load_pieces(kuski_text)
    for lbl, codes in K.PIECES_OVERRIDE.items():
        pieces[lbl] = codes
    kuski_idx = load_kuski_index()
    scans_map = load_scans_map(raskadrovka_text)
    marks = load_timing_stub(scenario_text)
    max_n = max(n for n, _ in marks) if marks else 112

    timing_by_id = load_timing_json(args.timing) if args.timing else None

    plans = K.split_into_plans(raskadrovka_text)
    body_m0 = re.search(r'## БЛОК 1.*?(?=\n## Счёт показов)', raskadrovka_text, re.S)
    body0 = body_m0.group(0) if body_m0 else raskadrovka_text
    HEAD_ANNOT_RE = re.compile(r'(?m)^(\d+Q?|ПАУЗА[^:]*|ТИТРЫ[^:]*)(\s*\([^)]*\))?\s*:')
    annots = [m.group(2) or '' for m in HEAD_ANNOT_RE.finditer(body0)]
    if len(annots) != len(plans):
        annots = [''] * len(plans)   # расхождение — просто без аннотаций (фолбэк на нечёткое сравнение)
    tsv_text_by_n = load_razbor_text(os.path.join(DOCS, 'РАЗБОР.tsv'))
    timing_by_id_real = None
    if os.path.exists(os.path.join(HERE, 'voice', 'timing.json')):
        timing_by_id_real = load_timing_json(os.path.join(HERE, 'voice', 'timing.json'))
    elif args.timing:
        timing_by_id_real = load_timing_json(args.timing)
    span_by_pid = resolve_spans_by_text(plans, annots, tsv_text_by_n, timing_by_id_real) if timing_by_id_real else {}
    # номер блока для каждого плана — по позиции относительно заголовков "## БЛОК N"
    block_heads = [(m.start(), int(m.group(1))) for m in BLOCK_HEAD_RE.finditer(raskadrovka_text)]

    def block_for_pos(pos):
        cur = 1
        for start, n in block_heads:
            if start <= pos:
                cur = n
            else:
                break
        return cur

    body_m = re.search(r'## БЛОК 1.*?(?=\n## Счёт показов)', raskadrovka_text, re.S)
    body_start = body_m.start() if body_m else 0

    report = {'unresolved_overlays': [], 'icons_fallback': [], 'unresolved_base': [],
              'decided_by_default': [], '_scans_map': scans_map}
    frames = []
    t_cursor = 0.0
    plan_pos = body_start
    for pid, ptext in plans:
        pos_in_doc = raskadrovka_text.find(ptext, plan_pos)
        if pos_in_doc == -1:
            pos_in_doc = plan_pos
        plan_pos = pos_in_doc
        block = block_for_pos(pos_in_doc)

        if pid == '112':   # ПРАВКИ-1 Е.1: призыв — два окна (SPLIT), надпись пластинами в 2 строки
            t0r, t1r = span_by_pid.get('112', (t_cursor, t_cursor + 13.6))
            left, _ = resolve_video_base('sz91:0:00-0:04', sources, pieces, kuski_idx, report['unresolved_base'], report)
            right, _ = resolve_video_base('est91:0:25-0:29', sources, pieces, kuski_idx, report['unresolved_base'], report)
            base = {'type': 'split', 'left': left or {'type': 'none'}, 'right': right or {'type': 'none'}}
            ov = {'type': 'prizyv_plastin', 'line1': 'ДЕКАБРЬ 1991. ГДЕ ВЫ БЫЛИ?',
                  'line2': 'Напишите в комментариях · Подпишитесь на канал'}
            frames.append({'id': '112_0', 't0': round(t0r, 3), 't1': round(t1r, 3), 'block': block,
                           'kind': 'hronika', 'n': pid, 'base': base, 'overlays': [ov], 'sounds': []})
            t_cursor = t1r
            continue

        if pid == 'titry':   # ПРАВКИ-1 Е.2: три плана по 3,3с + настоящие бегущие титры (не заглушка)
            titry_text = load_titry_lines(scenario_text)
            # mnsk 0:08-0:12 (не 0:10-0:14 из ПРАВКИ-1 Е.2) — переиспользуем уже нарезанный n3
            # (реп.71, ПРАВКИ-2), чтобы не резать отдельный кусок ради 2 секунд сдвига.
            segs = [('riga', '2:00', '2:04'), ('mnsk', '0:08', '0:12'), ('vokzD', '3:00', '3:04')]
            seg_dur = 3.3; total = seg_dur * len(segs)
            t0_block = t_cursor
            for i, (lbl, s0s, s1s) in enumerate(segs):
                b, _ = resolve_video_base('%s:%s-%s' % (lbl, s0s, s1s), sources, pieces, kuski_idx,
                                           report['unresolved_base'], report)
                ov = {'type': 'titry', 'items': titry_text, 'pos': 'center',
                      'global_t0': i * seg_dur, 'global_dur': total}
                frames.append({'id': 'titry_%d' % i, 't0': round(t0_block + i * seg_dur, 3),
                               't1': round(t0_block + (i + 1) * seg_dur, 3), 'block': block,
                               'kind': 'hronika', 'n': pid, 'base': b or {'type': 'none'},
                               'overlays': [ov], 'sounds': [], 'no_caption': True})
            t_cursor = t0_block + total
            continue

        shots = [parse_shot_bracket(b) for b in SHOT_RE.findall(ptext)]
        if not shots:
            continue
        weights = [parse_weight(w) for (w, _, _, _) in shots]
        is_abs = any(a for _, a in weights)
        real_span = span_by_pid.get(pid)
        if is_abs:
            literal_sum = sum(v for v, _ in weights)
            if real_span:   # координатор 02.01: планы внутри врезки — пропорционально РЕАЛЬНОЙ длине
                t0r, t1r = real_span
                total_dur = max(0.3, t1r - t0r)
                scale = total_dur / literal_sum if literal_sum else 1.0
                weights = [(v * scale, a) for v, a in weights]
                t_cursor = t0r
            else:
                total_dur = literal_sum
        else:
            try:
                n_num = int(re.match(r'\d+', pid).group(0))
            except Exception:
                n_num = None
            if real_span:
                t0r, t1r = real_span
                total_dur = max(0.3, t1r - t0r)
                t_cursor = t0r   # реальный тайминг — абсолютная позиция, не накопленная дрожь
            elif n_num is not None:
                t0r, t1r = reprica_span(marks, n_num, max_n)
                total_dur = max(0.3, t1r - t0r)
            else:
                total_dur = 3.0 * len(shots)
        n_shots = len(shots)
        for i, ((w, base_str, ov_str, snd_str), (wv, wabs)) in enumerate(zip(shots, weights)):
            dur = wv if is_abs else (total_dur / max(1, n_shots))
            base, flags = build_base(base_str, sources, pieces, kuski_idx, report['unresolved_base'], report, block)
            if base is None:
                base = {'type': 'none'}
            if pid == '2' and base.get('asset') == 'tbi19_15-18':
                # реп.2 и реп.29(t3)/101(второй показ t3) независимо используют один и тот же
                # диапазон tbi19 — 3 показа подряд (гейт "один и тот же кусок ≤2 раз"). Решено по
                # умолчанию: реп.2 сдвинут на соседние секунды ВНУТРИ того же куска (запас нарезки
                # ±3с, kuski.py), новый скан не нужен — флаг в отчёт, решение за режиссёром.
                base['s0'] = 0.5
                report['decided_by_default'].append(
                    'реп.2: V:tbi19:0:15-0:18 совпадал с t3 (реп.29/101) — 3 показа одного куска; '
                    'сдвинут на начало того же файла (в пределах запаса нарезки), решение за режиссёром')
            is_vrezka = 'ВРЕЗКА' in pid or is_abs
            overlays = build_overlays(ov_str, snd_str, base, is_vrezka, scans_map, report)
            if flags.get('extra_overlay'):
                overlays.insert(0, flags['extra_overlay'])
            if is_vrezka:   # врезки несут ramka в верхней зоне — карта там же не влезает,
                # уменьшаем (простейший вариант; "левая половина" из описания игнорируется);
                # пересечение с ramka — намеренное (маленькая карта поверх рамки записи), allow_overlap
                for o in overlays:
                    if o['type'] in ('karta', 'kartochki'):
                        o['size'] = 'small'
                        o['allow_overlap'] = True
            # CAP по умолчанию — правило: CAP есть всегда (видео — из таблицы «Подписи CAP по
            # умолчанию», фото — из PLASHKA той же реплики, иначе из имени файла).
            lbl = base.pop('_label', None)
            if is_vrezka and not any(o['type'] == 'ramka' for o in overlays):
                # врезки (kind=golos) подпись несёт ramka, не caption (его слово 29.12, см. f009) —
                # текст берём из той же PLASHKA врезки («кто · где · подлинная запись»).
                plashka = next((o for o in overlays if o['type'] == 'tablo_plashka'), None)
                overlays.append({'type': 'ramka', 'who': plashka['text'] if plashka else 'подлинная запись',
                                  'original': True})
            elif not any(o['type'] == 'caption' for o in overlays):
                if base.get('type') == 'video':
                    text = CAP_DEFAULT.get(lbl)
                    if text:
                        overlays.append({'type': 'caption', 'who': text})
                elif base.get('type') == 'photo':
                    plashka = next((o for o in overlays if o['type'] == 'tablo_plashka'), None)
                    text = plashka['text'] if plashka else photo_name_guess(base.get('asset', ''))
                    if text:
                        overlays.append({'type': 'caption', 'who': text})
            frame = {
                'id': '%s_%d' % (pid, i), 't0': round(t_cursor, 3), 't1': round(t_cursor + dur, 3),
                'block': block, 'kind': 'golos' if is_vrezka else 'hronika', 'n': pid,
                'base': base, 'overlays': overlays,
                'sounds': [{'name': snd_str}] if snd_str and snd_str != '—' else [],
            }
            frames.append(frame)
            t_cursor += dur

    json.dump(frames, open(args.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    report['decided_by_default'] = report['decided_by_default'] + [
        'CAP по умолчанию — из таблицы «Подписи CAP по умолчанию» по метке источника; фото — без дефолтной подписи (таблицы нет)',
        'мотив фото "отпечаток" -> zoom_in (как и "наезд") — ближайшее из zoom_in/zoom_out/pan_l',
        'KARTA без страны/города в тексте -> точка Москва (заглушка)',
        'IKON без совпадения по ключевым словам -> иконка "question_mark" (заглушка, см. icons_fallback)',
        '2D без явного совпадения лента/листки/стрелки/шкала/волна -> kartochki',
        'пауза после реп.83 (S25, «табло проступает поверх кадра») — показана КАК ОТДЕЛЬНЫЙ план табло, не как настоящая полупрозрачная накладка на видео (tablo.tablo_frame не отдаёт прозрачный слой отдельно от зала)',
        'тайминг обычных реплик без timing.json — интерполяция по меткам СЦЕНАРИЙ-v3.md (поворотные реплики), реплики между метками делят интервал поровну (резерв, реально используется тайминг из voice/timing.json по тексту)',
    ]
    json.dump(report, open(os.path.join(HERE, 'raskadrovka_build_report.json'), 'w', encoding='utf-8'),
               ensure_ascii=False, indent=1)
    print('Планов:', len(plans), '-> кадров:', len(frames))
    print('Не разобрано overlay:', len(report['unresolved_overlays']))
    print('Не разобрано base:', len(report['unresolved_base']))
    print('Иконок по заглушке:', len(report['icons_fallback']))


PHOTO_NAME_RU = {
    'zhirinovsky': 'Владимир Жириновский', 'saakashvili': 'Михаил Саакашвили',
    'chernyshov': 'Борис Чернышов', 'clinton': 'Хиллари Клинтон', 'brzezinski': 'Збигнев Бжезинский',
    'putin': 'Владимир Путин', 'biden': 'Джо Байден', 'peskov': 'Дмитрий Песков',
    'wasserman': 'Анатолий Вассерман', 'nazarbaev': 'Нурсултан Назарбаев',
    'gorbachev': 'Михаил Горбачёв', 'lukashenko': 'Александр Лукашенко',
    'landsbergis': 'Витаутас Ландсбергис', 'gorbunov': 'Анатолий Горбунов', 'ruytel': 'Арнольд Рюйтель',
}


def photo_name_guess(asset):
    """фото без PLASHKA рядом — подпись по имени файла (словарь), иначе просто «архив · фото»
    (простейший вариант по умолчанию)."""
    low = asset.lower()
    for key, ru in PHOTO_NAME_RU.items():
        if key in low:
            return ru
    return 'архив · фото'


CAP_DEFAULT = {
    'sz91': 'Съезд народных депутатов СССР, сентябрь 1991 · архив',
    'zh91k': 'Съезд РСФСР, Кремль, май 1991 · архив',
    'zh91t': 'Томск, 1991 · ТВ Томск',
    'est91': 'Эстония, август 1991 · архив ERR',
    'tbi19': 'Тбилиси, 2019 · Euronews',
    'krym14': 'Крым, март 2014 · Euronews',
    'kiev14': 'Киев, 2014 · Euronews',
    'gorAP': 'AP, 13.12.2016',
    'gorBBC': 'BBC, 13.12.2016',
    'sg99': 'Москва, 08.12.1999 · телеархив',
    'dw22': 'Украина, 2022 · DW',
    'alm95': 'Алма-Ата, 1995 · архив',
    'fury': 'граница Казахстан — Россия · 2026',
    'erv': 'Ереван, наши дни',
    'msk': 'Москва, наши дни',
    'mnsk': 'Минск, наши дни',
    'riga': 'Рига, наши дни',
    'alm26': 'Алма-Ата, зима 2026',
    'kur': 'Москва, 31.12.2025',
    'zh21': 'март 2021 · подлинная запись',
    'luk22': 'Беларусь 1, 04.02.2022',
    'luk22p': 'Панорама, Беларусь 1, 04.02.2022',
    'bid': 'NBC, 24.02.2022',
    'put25': 'India Today, 04.12.2025',
    'clin': 'Дублин, 06.12.2012 · другое выступление того же дня',
    'vokzAP': 'вокзал, Москва, 1990-е · архив',
    'vokzB': 'вокзал, Москва, 1990-е · архив',
    'vokzD': 'вокзал, Москва, 1990-е · архив',
    'C7': 'Москва, 1992–1994 · архив',
}


if __name__ == '__main__':
    main()
