#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 — сквозной предмет «ТАБЛО ПРИБЫТИЯ» (вокзальное перекидное/split-flap табло конца 1980-х
и зал ожидания), движок кодом: numpy + PIL, БЕЗ Blender/three.js. По заданию docs/БРИФ-06-ТАБЛО.md
и docs/ТАБЛО-ОПИСАНИЕ-ДЛЯ-КОДА.md (02.01.2027). Камера — простой перспективный pinhole (fov),
табло рисуется как плоская панель в 3D (4 угла проецируются на экран), текст ячеек собирается в
ОДНУ плоскую текстуру всей панели (эквивалентно построчному/поячейковому warp — панель плоская,
проективное преобразование плоскости линейно переносится на всю текстуру разом; см. ДОПУЩЕНИЯ),
затем текстура кладётся на экран перспективным преобразованием (Image.transform(..., PERSPECTIVE,
coeffs) — коэффициенты считаются классическим приёмом «4 точки источника → 4 точки назначения»;
технически это то же самое перспективное искажение, которое в задании названо «QUAD», но сам
режим PIL.Image.QUAD делает обратное отображение (прямоугольник источника задаётся как площадка
ВНУТРИ произвольного четырёхугольника), поэтому для переноса текстуры НА произвольный экранный
четырёхугольник используется PERSPECTIVE с посчитанными коэффициентами — см. _find_coeffs).

ДОПУЩЕНИЯ (бриф/описание неоднозначны в этих местах — взят простейший вариант, см. доклад):
 • Вся лицевая панель табло рисуется ОДНОЙ текстурой (не по ячейке отдельно) и переносится на экран
   ОДНИМ перспективным преобразованием — панель плоская, математически эквивалентно поячейковому
   переносу, код проще.
 • Корпус (толщина 0,18 м) показан тонкой тёмной кромкой в экранных пикселях (не полной 3D-экструзией
   объёма) — при толщине 18 см на экране 1920×1080 разница визуально пренебрежима вне камеры C.
 • Камера C (сбоку, механизм) — барабаны/шестерёнки показаны плоской врезкой-окном поверх панели
   (не полная 3D-сцена механизма за решёткой).
 • zal() — не полная 3D-сцена, а отрисованный «под перспективу» плоский задник (арки/столбы света/
   кессоны/скамьи/силуэты/отражение пола) с вариантами по камере A/E (общий дальний план) и B/C/D
   (табло крупно — задник проще, видна в основном стена за табло).
 • gasit(): реализован только вариант «пластины встают ребром и замирают» (первый из двух вариантов
   «либо» в описании), без дублирования вторым вариантом (серый НЕ ПРИБЫЛ) — чтобы не делать за
   режиссёра творческий выбор из двух предложенных.
 • ruka(): плоский 2D-силуэт перчатки (полигоны), без отдельной 3D-модели руки.
 • chemodany(): open — 0..1 (прогресс открытия крышки); «уезжают на верхнюю полку» не анимируется
   отдельным сдвигом (реплики 13/17 в списке проб S1…S39 не запрошены — см. БРИФ-06 «Проба»).
 • Для состояний S21/S22/S31 (доп. колонки «СТРОИЛИ/ПУГАЛИ», «УСЛОВИЕ», «СССР»), не входящих в
   основную сетку ЧТО/СРОК/КТО/СОСТОЯНИЕ, использован тот же модуль пластин как отдельная мелкая
   врезка-«callout» рядом с панелью, а не перестройка всей сетки под нестандартную графу.
 • t в tablo_frame/nabor/gasit/zazheg/ruka — СЕКУНДЫ с начала показа/действия (не доля 0..1).
"""
import os
import sys
import math
import random
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "f009", "engine", "fonts"))

W, H = 1920, 1080
FPS = 25
SAFE_X, SAFE_Y = 96, 54
SR = 44100

# ── палитра канала (не менять) ───────────────────────────────────────────────
GRAPHITE = (0x1C, 0x1E, 0x22)
WHITE = (0xF2, 0xF2, 0xF2)
RED = (0xC8, 0x10, 0x2E)
PLATE_BG = (10, 10, 11)
PLATE_BG_DARK = (4, 4, 5)           # ячейка не загоревшаяся (зал ожидания до появления строки)
EDGE = (58, 58, 62)                 # тёмно-серая кромка рамок пластин
CORPUS = (40, 41, 46)
CORPUS_DARK = (22, 23, 26)
GREY60 = tuple(int(c * 0.6) for c in WHITE)

# ── геометрия 3D табло (метры) ───────────────────────────────────────────────
BOARD_W_M = 4.2
BOARD_H_M = 1.6
BOARD_D_M = 0.18
BOARD_TILT_DEG = 6.0                # 5-7°, наклон к зрителю (верх ближе к камере)
Y_WALL = 9.0                        # глубина стены с табло от условного центра зала
Z_CENTER = 2.5                      # высота центра табло над полом (над проходом)

_fc = {}


def _font(size, bold=True):
    size = max(4, int(round(size)))
    key = (size, bold)
    if key in _fc:
        return _fc[key]
    f = ImageFont.truetype(os.path.join(FONT_DIR, "Oswald-VF.ttf"), size)
    try:
        f.set_variation_by_name("Bold" if bold else "Regular")
    except Exception:
        pass
    _fc[key] = f
    return f


# ── камера: перспективная проекция (pinhole), мир: x-право, y-вглубь, z-вверх ──
def _project(points, eye, target, fov_deg, w=W, h=H, up=(0.0, 0.0, 1.0)):
    eye = np.asarray(eye, dtype=float)
    target = np.asarray(target, dtype=float)
    up = np.asarray(up, dtype=float)
    f = target - eye
    f = f / (np.linalg.norm(f) or 1.0)
    r = np.cross(f, up)
    if np.linalg.norm(r) < 1e-6:
        up = np.array([1.0, 0.0, 0.0])
        r = np.cross(f, up)
    r = r / (np.linalg.norm(r) or 1.0)
    u = np.cross(r, f)
    pts = np.atleast_2d(np.asarray(points, dtype=float))
    rel = pts - eye
    cx = rel @ r
    cy = rel @ u
    cz = rel @ f
    cz = np.where(np.abs(cz) < 1e-6, 1e-6, cz)
    fl = (h / 2.0) / math.tan(math.radians(fov_deg) / 2.0)
    sx = w / 2.0 + fl * cx / cz
    sy = h / 2.0 - fl * cy / cz
    return np.stack([sx, sy], axis=-1), cz


def _panel_to_world(u, v, tilt_deg=BOARD_TILT_DEG, y_wall=Y_WALL, z_center=Z_CENTER):
    """(u,v) — локальные координаты на панели, метры: u — вправо от центра, v — вверх от центра."""
    th = math.radians(tilt_deg)
    wy = y_wall - v * math.sin(th)
    wz = z_center + v * math.cos(th)
    return (u, wy, wz)


def _panel_corners():
    hw, hh = BOARD_W_M / 2.0, BOARD_H_M / 2.0
    return [_panel_to_world(-hw, hh), _panel_to_world(hw, hh),
            _panel_to_world(hw, -hh), _panel_to_world(-hw, -hh)]   # TL, TR, BR, BL


# ── пять положений камеры A..E (его слово: «больше не надо») ───────────────────
def _cam_A(t):
    return (0.0, -15.0 + 1.6 * min(1.0, t), 1.65), (0.0, Y_WALL, Z_CENTER), 45.0


def _cam_B(t, row=None):
    dz = 0.0 if row is None else (BOARD_H_M / 2.0 - (row + 0.5) * (BOARD_H_M / 7.0))
    return (0.0, Y_WALL - 3.3 + 0.12 * min(1.0, t), Z_CENTER + 0.30 + dz * 0.0), \
        (0.0, Y_WALL, Z_CENTER - 0.05), 40.0


def _cam_C(t):
    return (3.1, Y_WALL - 2.1, Z_CENTER + 0.05), (0.0, Y_WALL, Z_CENTER), 42.0


def _cam_D(t, row=0):
    rr = row if row is not None else min(6.0, t * 3.0)
    z = Z_CENTER + BOARD_H_M / 2.0 - (rr + 0.5) * (BOARD_H_M / 7.0)
    return (0.0, Y_WALL - 1.5 - 0.05 * min(1.0, t), z + 0.05), (0.0, Y_WALL, z), 32.0


def _cam_E(t):
    return (0.0, -24.0 + 0.5 * min(1.0, t), 1.6), (0.0, Y_WALL, Z_CENTER), 30.0


_CAMS = {"A": _cam_A, "B": _cam_B, "C": _cam_C, "D": _cam_D, "E": _cam_E}


def _cam_resolve(cam, t, row=None):
    fn = _CAMS.get(cam, _cam_B)
    try:
        return fn(t, row=row)
    except TypeError:
        return fn(t)


# ── перенос прямоугольной текстуры на произвольный экранный четырёхугольник ────
def _find_coeffs(source_coords, target_coords):
    matrix = []
    for s, t_ in zip(source_coords, target_coords):
        matrix.append([t_[0], t_[1], 1, 0, 0, 0, -s[0] * t_[0], -s[0] * t_[1]])
        matrix.append([0, 0, 0, t_[0], t_[1], 1, -s[1] * t_[0], -s[1] * t_[1]])
    a_mat = np.array(matrix, dtype=float)
    b_vec = np.array(source_coords, dtype=float).reshape(8)
    res = np.linalg.solve(a_mat, b_vec)
    return tuple(res.tolist())


def _warp_quad_onto(canvas, texture, quad_screen):
    """texture — прямоугольник (RGBA); quad_screen — 4 экранные точки [TL,TR,BR,BL] (пиксели,
    могут быть float/за кадром). Кладёт перспективно искажённую текстуру на canvas (alpha_composite)."""
    xs = [p[0] for p in quad_screen]
    ys = [p[1] for p in quad_screen]
    minx, maxx = max(0, int(math.floor(min(xs)))), min(canvas.width, int(math.ceil(max(xs))))
    miny, maxy = max(0, int(math.floor(min(ys)))), min(canvas.height, int(math.ceil(max(ys))))
    out_w, out_h = maxx - minx, maxy - miny
    if out_w <= 1 or out_h <= 1:
        return
    target = [(p[0] - minx, p[1] - miny) for p in quad_screen]
    tw, th = texture.size
    source = [(0, 0), (tw, 0), (tw, th), (0, th)]
    coeffs = _find_coeffs(source, target)
    warped = texture.transform((out_w, out_h), Image.PERSPECTIVE, coeffs,
                                Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    canvas.alpha_composite(warped, (minx, miny))


# ── шрифт пластин: узкий гротеск (Oswald Bold) + сжатие по ширине 0,8 ──────────
def _glyph_cell(ch, cell_w, cell_h, color):
    """Символ, вписанный в ячейку (капс, сжатие по ширине 0,8 — его узкое начертание недоступно
    напрямую в Oswald-VF, см. допущение в БРИФ-06 п.3)."""
    size = max(2, int(cell_h * 0.80))
    f = _font(size)
    pad = cell_w
    im = Image.new("RGBA", (cell_w + 2 * pad, cell_h + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ch = ch if ch and ch != " " else ""
    if ch:
        bbox = d.textbbox((0, 0), ch, font=f)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text((pad + cell_w / 2 - tw / 2 - bbox[0], pad + cell_h / 2 - th / 2 - bbox[1]),
               ch, font=f, fill=color)
    im = im.crop((pad, pad, pad + cell_w, pad + cell_h))
    narrow_w = max(1, int(round(cell_w * 0.8)))
    im = im.resize((narrow_w, cell_h), Image.BILINEAR)
    out = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    out.alpha_composite(im, ((cell_w - narrow_w) // 2, 0))
    return out


def _half(img, half):
    w, h = img.size
    mid = h // 2
    return img.crop((0, 0, w, mid)) if half == "top" else img.crop((0, mid, w, h))


def _tint(img, factor):
    if factor >= 0.999:
        return img
    arr = np.array(img).astype(np.float32)
    arr[..., :3] *= max(0.0, factor)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _cell_img(ch_a, ch_b, frac, cell_w, cell_h, color=WHITE, lit=True):
    """Одна пластина-ячейка. frac 0..1 — доля переворота (0 — показан ch_a неподвижно, 1 — ch_b
    неподвижно, между — верхняя половинка падает вокруг горизонтальной оси: 0..0,5 — ещё старый
    знак сверху, сжимается к ребру; 0,5..1 — уже новый знак, разжимается от ребра)."""
    im = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    bg = PLATE_BG if lit else PLATE_BG_DARK
    ImageDraw.Draw(im).rectangle([0, 0, cell_w - 1, cell_h - 1], fill=bg)
    if not lit:
        ImageDraw.Draw(im).rectangle([0, 0, cell_w - 1, cell_h - 1], outline=EDGE, width=1)
        return im
    mid = cell_h // 2
    frac = max(0.0, min(1.0, frac))
    glyph_a = _glyph_cell(ch_a, cell_w, cell_h, color)
    glyph_b = _glyph_cell(ch_b, cell_w, cell_h, color) if ch_b != ch_a else glyph_a
    bottom_src = glyph_a if frac < 0.5 else glyph_b
    im.alpha_composite(_half(bottom_src, "bottom"), (0, mid))
    angle = frac * 180.0
    shrink = abs(math.cos(math.radians(angle)))
    flap_src = glyph_a if angle <= 90.0 else glyph_b
    flap_top = _half(flap_src, "top")
    shade = 0.45 + 0.55 * shrink
    flap_h = max(1, int(round(mid * shrink)))
    flap = flap_top.resize((cell_w, flap_h), Image.BILINEAR)
    flap = _tint(flap, shade)
    im.alpha_composite(flap, (0, mid - flap_h))
    d = ImageDraw.Draw(im)
    d.line([(0, mid), (cell_w, mid)], fill=EDGE, width=1)
    d.rectangle([0, 0, cell_w - 1, cell_h - 1], outline=EDGE, width=1)
    return im


# ── волна набора / гашение / зажигание ──────────────────────────────────────
ALPHABET = list("АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЭЮЯ0123456789 ·-")
WAVE_GAP = 0.04     # задержка волны на ячейку, с
FLIP_DUR = 0.10     # один переворот, с (в диапазоне 0,08-0,12 — середина)


def _rng_for(word, i):
    return random.Random(hash((word, i)) & 0xFFFFFFFF)


def _char_sequence(word, i, target):
    rng = _rng_for(word, i)
    n_rand = rng.randint(3, 8)
    seq = [rng.choice(ALPHABET) for _ in range(n_rand)]
    seq.append(target)
    return seq


def nabor(word, t0, t, cells):
    """Анимация набора волной: word — целевой текст (дополняется пробелами/обрезается до cells
    ячеек), t0 — момент начала волны (с), t — текущее время (с). Возвращает список длиной cells:
    (ch_a, ch_b, frac) — вход для _cell_img."""
    text = (word or "")[:cells].ljust(cells, " ")
    out = []
    for i in range(cells):
        target = text[i]
        cell_t0 = t0 + i * WAVE_GAP
        local = t - cell_t0
        if local < 0:
            out.append((" ", " ", 0.0))
            continue
        seq = [" "] + _char_sequence(word or "", i, target)   # начинает с пустой ячейки
        total = (len(seq) - 1) * FLIP_DUR
        if local >= total:
            out.append((target, target, 0.0))
            continue
        idx = min(len(seq) - 2, int(local // FLIP_DUR))
        frac = (local - idx * FLIP_DUR) / FLIP_DUR
        out.append((seq[idx], seq[idx + 1], frac))
    return out


def gasit(row_cells, t, dur=0.30):
    """Гашение строки: все ячейки одновременно встают ребром (90°) и замирают (первый из двух
    вариантов описания — см. ДОПУЩЕНИЯ). row_cells — список текущих символов строки; t — время
    с начала гашения (с). Возвращает список (ch, ch, frac_edge) — frac_edge=0,5 соответствует
    ровно 90° (ребро)."""
    frac = min(0.5, max(0.0, (t / dur) * 0.5))
    return [(ch, ch, frac) for ch in row_cells]


def zazheg(row_cells, t, blink=False, dur=0.30):
    """Зажигание красной строки: буквы уже набраны белыми (см. nabor), эта функция только
    отдаёт интенсивность красного света 0..1 на момент t (с начала зажигания). blink=True —
    состояние S35, мигает дважды за ~0,6с."""
    if not blink:
        return min(1.0, max(0.0, t / dur))
    cycle = 0.30
    phase = (t % cycle) / cycle
    return 1.0 if phase < 0.5 else 0.15


# ── звук: щелчки/удар/зажигание кодом (numpy), громкость ≤40% ─────────────────
def _click(sr=SR, pitch=1.0):
    n = int(0.006 * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(int(abs(pitch) * 100000) % (2 ** 31))
    x = np.sin(2 * np.pi * 2600 * pitch * t) + 0.5 * rng.normal(0, 1, n)
    env = np.minimum(t / 0.0008, 1.0) * np.exp(-t / 0.006)
    return x * env * 0.8


def _udar(sr=SR):
    n = int(0.30 * sr)
    t = np.arange(n) / sr
    env = np.minimum(t / 0.004, 1.0) * np.exp(-t / 0.12)
    return np.sin(2 * np.pi * 55 * t) * env * 0.9


def _zazhig_tone(sr=SR):
    n = int(0.60 * sr)
    t = np.arange(n) / sr
    env = np.minimum(t / 0.05, 1.0) * np.exp(-t / 0.35)
    return (np.sin(2 * np.pi * 70 * t) + 0.3 * np.sin(2 * np.pi * 140 * t)) * env * 0.7


def zvuk_tablo(events, sr=SR, dur=None):
    """events: [{"t":сек, "type":"shelchok"|"glukhoy_udar"|"zazhiganie", "cell":int}], cell — для
    высоты щелчка ±6%. Возвращает numpy float32 (-1..1), пик нормализован к 0,40 (громкость ≤40%)."""
    if not events:
        return np.zeros(int(sr * 0.1), dtype=np.float32)
    dur = dur or (max(e["t"] for e in events) + 0.8)
    n = int(dur * sr)
    out = np.zeros(n, dtype=np.float64)
    for e in events:
        i0 = int(e["t"] * sr)
        kind = e.get("type", "shelchok")
        if kind == "shelchok":
            cell = e.get("cell", 0)
            pitch = 1.0 + 0.06 * math.sin(cell * 0.7)
            snd = _click(sr, pitch)
        elif kind == "glukhoy_udar":
            snd = _udar(sr)
        elif kind == "zazhiganie":
            snd = _zazhig_tone(sr)
        else:
            continue
        i1 = min(n, i0 + len(snd))
        if i1 > i0:
            out[i0:i1] += snd[: i1 - i0]
    peak = float(np.max(np.abs(out))) or 1.0
    out = out / peak * 0.40
    return out.astype(np.float32)


def zvuk_tablo_to_wav(path, events, sr=SR, dur=None):
    x = np.clip(zvuk_tablo(events, sr=sr, dur=dur), -1, 1)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((x * 32767).astype(np.int16).tobytes())


# ── строка пластин — плоский 2D-приём для СЛОВО/ЧИСЛО/ПЛАШКА (shot-модуль) ─────
def stroka_plastin(text, x, y, h, t, red=False, t0=0.0, max_cells=22):
    """Строка пластин поверх любого кадра (не 3D-табло — плоская графика). Возвращает RGBA-картинку
    строго по размеру строки (ширина = число_ячеек*cell_w, высота=h); caller кладёт её в (x,y)."""
    n_cells = min(max_cells, max(1, len(text)))
    cell_h = max(8, int(h))
    cell_w = max(6, int(round(cell_h * 0.66)))
    color = RED if red else WHITE
    states = nabor(text, t0, t, n_cells)
    im = Image.new("RGBA", (n_cells * cell_w, cell_h), (0, 0, 0, 0))
    for i, (ca, cb, frac) in enumerate(states):
        im.alpha_composite(_cell_img(ca, cb, frac, cell_w, cell_h, color=color, lit=True), (i * cell_w, 0))
    return im


# ── зал ожидания (фон, тоже кодом) ─────────────────────────────────────────────
def _floor_reflection(canvas, floor_y0):
    top = canvas.crop((0, 0, canvas.width, floor_y0))
    flipped = top.transpose(Image.FLIP_TOP_BOTTOM)
    flipped = flipped.resize((canvas.width, canvas.height - floor_y0))
    flipped.putalpha(int(255 * 0.15))
    canvas.alpha_composite(flipped, (0, floor_y0))


def _silhouette(draw, x, y, s, with_case=False):
    # силуэт сидящего человека без лица — простая фигура из прямоугольника+овала
    draw.ellipse([x - 0.28 * s, y - 0.95 * s, x + 0.28 * s, y - 0.45 * s], fill=(8, 8, 9))
    draw.rectangle([x - 0.32 * s, y - 0.55 * s, x + 0.32 * s, y], fill=(8, 8, 9))
    if with_case:
        draw.rectangle([x + 0.30 * s, y - 0.28 * s, x + 0.58 * s, y], fill=(6, 6, 7))


def zal(cam, t, lyudi=1.0, w=W, h=H):
    """Зал ожидания — фон под/вокруг табло. cam A/E — дальний общий план (видны окна/скамьи/люди
    целиком), B/C/D — табло крупно, зал виден только как стена/свет за ним (упрощение, см.
    ДОПУЩЕНИЯ). lyudi 0..1 — доля занятых мест; ряды силуэтов пропадают рядами."""
    im = Image.new("RGBA", (w, h), (*GRAPHITE, 255))
    d = ImageDraw.Draw(im)
    wide = cam in ("A", "E")
    # градиент графит: темнее сверху (свод), светлее к полу
    grad = np.linspace(0.78, 1.08, h).reshape(h, 1)
    base = (np.array(GRAPHITE, dtype=np.float32).reshape(1, 1, 3) * grad[..., None])
    arr = np.clip(base, 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([arr, np.full((h, w, 1), 255, np.uint8)]), "RGBA")
    d = ImageDraw.Draw(im)
    floor_y0 = int(h * (0.72 if wide else 0.86))
    # кессонный потолок (верхняя полоса, сетка прямоугольников)
    ceil_h = int(h * (0.16 if wide else 0.08))
    cols = 10
    for i in range(cols):
        x0 = int(i * w / cols)
        x1 = int((i + 1) * w / cols) - 4
        d.rectangle([x0, 4, x1, ceil_h], outline=(52, 53, 58), width=2)
    if wide:
        # высокие арочные окна слева + прямые столбы света
        for wi in range(3):
            wx = int(w * (0.04 + wi * 0.085))
            ww = int(w * 0.05)
            wy0, wy1 = ceil_h + 6, floor_y0 - int(h * 0.02)
            d.rounded_rectangle([wx, wy0, wx + ww, wy1], radius=ww // 2, fill=(132, 140, 150))
            beam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            bd = ImageDraw.Draw(beam)
            bd.polygon([(wx, wy1), (wx + ww, wy1), (wx + ww + int(w * 0.22), floor_y0),
                        (wx - int(w * 0.05), floor_y0)], fill=(210, 212, 210, 30))
            beam = beam.filter(ImageFilter.GaussianBlur(6))
            im.alpha_composite(beam)
        d = ImageDraw.Draw(im)
        # скамьи-коробки с высокими спинками, ряды, и силуэты (убывают рядами по lyudi)
        n_rows = 7
        for ri in range(n_rows):
            frac = ri / n_rows
            bw = int(w * (0.52 - 0.30 * frac))
            bx = (w - bw) // 2
            by = int(floor_y0 - h * 0.015 - frac * h * 0.015) - ri * int(h * 0.018)
            bh = max(6, int(h * 0.05 * (1.0 - 0.5 * frac)))
            d.rectangle([bx, by, bx + bw, by + bh], fill=(36, 37, 41), outline=(54, 55, 60))
            d.rectangle([bx, by - int(bh * 0.9), bx + int(bw * 0.04), by], fill=(30, 31, 34))
            d.rectangle([bx + bw - int(bw * 0.04), by - int(bh * 0.9), bx + bw, by], fill=(30, 31, 34))
            rows_visible = int(round(lyudi * n_rows))
            if ri < rows_visible:
                n_people = max(2, int(bw / (bh * 1.6)))
                for pi in range(n_people):
                    px = bx + bw * (pi + 0.5) / n_people
                    _silhouette(d, px, by, bh * 1.4, with_case=(pi == 0 and ri == 0))
        d.line([(0, floor_y0), (w, floor_y0)], fill=(60, 61, 66), width=2)
        for i in range(-4, 5):
            d.line([(w / 2, floor_y0), (w / 2 + i * w * 0.12, h)], fill=(40, 41, 45), width=1)
    else:
        d.rectangle([0, ceil_h, w, floor_y0], fill=tuple(int(c * 0.92) for c in GRAPHITE))
    _floor_reflection(im, floor_y0)
    return im


def chemodany(t, open=0.0, w=W, h=H):
    """Три фанерных чемодана на скамье (для реплик 13/17). open 0..1 — прогресс открытия крышек."""
    im = zal("B", t, lyudi=0.0, w=w, h=h)
    d = ImageDraw.Draw(im)
    bench_y = int(h * 0.74)
    bench_w = int(w * 0.30)
    bx = (w - bench_w) // 2
    d.rectangle([bx, bench_y, bx + bench_w, bench_y + int(h * 0.03)], fill=(34, 35, 39))
    case_w, case_h = int(bench_w * 0.26), int(h * 0.09)
    for i in range(3):
        cx = bx + int(bench_w * (0.18 + i * 0.32))
        cy = bench_y - case_h
        col = (120, 96, 62)
        d.rectangle([cx, cy, cx + case_w, cy + case_h], fill=col, outline=(70, 56, 36))
        for cxx in (cx, cx + case_w - 10):
            d.rectangle([cxx, cy + 4, cxx + 10, cy + 20], fill=(150, 150, 154))
        lid_h = int(case_h * 0.5 * max(0.0, min(1.0, open)))
        if lid_h > 0:
            d.rectangle([cx, cy - lid_h, cx + case_w, cy], fill=tuple(int(c * 0.85) for c in col),
                        outline=(70, 56, 36))
    return im


def ruka(t, w=W, h=H, x_enter=0.0):
    """Силуэт руки в чёрной перчатке, входит справа (t 0..1 — доля входа/выхода), меняет «5» на
    «6» (сама замена символа делается вызывающим кодом через nabor на столбце СРОК строки 3 —
    ruka() отдаёт только 2D-слой перчатки с тенью поверх 3D-кадра)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    prog = max(0.0, min(1.0, t))
    glove_w, glove_h = int(w * 0.16), int(h * 0.10)
    gx = int(w * (1.05 - 0.55 * math.sin(prog * math.pi))) + x_enter
    gy = int(h * 0.42)
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([gx - 10, gy + glove_h - 14, gx + glove_w + 10, gy + glove_h + 14],
                                    fill=(0, 0, 0, 90))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([gx, gy, gx + int(glove_w * 0.55), gy + glove_h], radius=int(glove_h * 0.3),
                         fill=(14, 14, 16))
    palm_x0 = gx + int(glove_w * 0.45)
    d.rounded_rectangle([palm_x0, gy - int(glove_h * 0.1), palm_x0 + int(glove_w * 0.55),
                          gy + int(glove_h * 1.05)], radius=int(glove_h * 0.35), fill=(16, 16, 18))
    for fi in range(4):
        fx = palm_x0 + int(glove_w * (0.08 + fi * 0.12))
        d.rounded_rectangle([fx, gy - int(glove_h * 0.45), fx + int(glove_w * 0.09),
                              gy + int(glove_h * 0.15)], radius=int(glove_h * 0.06), fill=(16, 16, 18))
    return im


# ── сетка табло: шапка + 4 графы + до 6 строк ─────────────────────────────────
COL_ORDER = ("chto", "srok", "kto", "sost")
COL_TITLE = {"chto": "ЧТО ПРИБЫВАЕТ", "srok": "СРОК", "kto": "КТО ОБЪЯВИЛ", "sost": "СОСТОЯНИЕ"}

ROWS = {
    "r1": dict(chto="КОНФЕДЕРАЦИЯ · ГУБЕРНИЯ", srok="ВЕСНОЙ", kto="ПОЛИТИК БЕЗ ВЛАСТИ", sost="НЕ ПРИБЫЛ"),
    "r2": dict(chto="СОВЕТСКИЙ СОЮЗ", srok="2024", kto="СО СЛОВ ПРОТИВНИКА", sost="НЕ ПРИБЫЛ"),
    "r3": dict(chto="РУССКИЙ МИР", srok="2025", kto="ЛИСТОК БЕЗ ДАТЫ", sost="НЕ ПРИБЫЛ"),
    "r3b": dict(chto="РУССКИЙ МИР", srok="2026", kto="ЛИСТОК БЕЗ ДАТЫ", sost="НЕ ПРИБЫЛ"),
    "r4": dict(chto="СОЮЗНОЕ ГОСУДАРСТВО · С УКРАИНОЙ", srok="2037", kto="СТРОИТЕЛЬ", sost="ОЖИДАЕТСЯ",
               red=True, note="ЕСЛИ НЕ НАДЕЛАЕМ ОШИБОК"),
    "r5": dict(chto="ЕВРАЗИЙСКИЙ ЭКОНОМИЧЕСКИЙ СОЮЗ", srok="2015", kto="НАЗАРБАЕВ", sost="ПРИБЫЛ"),
    "r6": dict(chto="СОЮЗНОЕ ГОСУДАРСТВО", srok="1999", kto="ЛУКАШЕНКО", sost="ПРИБЫЛ"),
}
COL_W = {c: max(4, max(len(v[c]) for v in ROWS.values())) + 1 for c in COL_ORDER}
N_ROW_SLOTS = 6
GAP_CELLS = 1


def _row_layout(tex_w):
    total_cells = sum(COL_W.values()) + GAP_CELLS * (len(COL_ORDER) - 1)
    cell_w = max(4, tex_w // total_cells)
    x = 0
    starts = {}
    for i, c in enumerate(COL_ORDER):
        starts[c] = x
        x += COL_W[c] * cell_w + GAP_CELLS * cell_w
    return cell_w, starts


def _row_cells_final(row):
    """итоговые символы каждой ячейки строки (без анимации) — для gasit()."""
    out = []
    for c in COL_ORDER:
        out += list((row.get(c) or "").ljust(COL_W[c], " ")[: COL_W[c]])
    return out


def _draw_row_strip(tex, y0, cell_h, row, lit, nabor_spec, t, gasit_spec, red_amt):
    tex_w = tex.width
    cell_w, starts = _row_layout(tex_w)
    color = WHITE
    if red_amt > 0.001:
        color = tuple(int(WHITE[i] * (1 - red_amt) + RED[i] * red_amt) for i in range(3))
    for c in COL_ORDER:
        text = (row.get(c) if row else "") or ""
        n = COL_W[c]
        if nabor_spec and nabor_spec.get("col") in (c, "row"):
            states = nabor(text, nabor_spec.get("t0", 0.0), t, n)
        else:
            padded = text.ljust(n, " ")[:n]
            states = [(ch, ch, 0.0) for ch in padded]
        # гасит — по всей строке (col не указан) либо только по одной графе (col = c)
        if gasit_spec is not None and (gasit_spec.get("col") is None or gasit_spec.get("col") == c):
            states = gasit([s[0] for s in states], t)
        x = starts[c]
        for i, (ca, cb, frac) in enumerate(states):
            cell_im = _cell_img(ca, cb, frac, cell_w, cell_h, color=color, lit=lit)
            tex.alpha_composite(cell_im, (x + i * cell_w, y0))


def _tablo_texture(state, t, tex_w=2400, tex_h=900):
    tex = Image.new("RGBA", (tex_w, tex_h), (0, 0, 0, 0))
    ImageDraw.Draw(tex).rectangle([0, 0, tex_w - 1, tex_h - 1], fill=(6, 6, 7))
    header_h = int(tex_h * 0.13)
    cell_w, _ = _row_layout(tex_w)
    # шапка (не переворачивается)
    if state.get("nabor_shapka"):
        hd_states = nabor("ПРИБЫТИЕ", state["nabor_shapka"].get("t0", 0.0), t, 9)
    else:
        hd_states = [(ch, ch, 0.0) for ch in "ПРИБЫТИЕ".ljust(9, " ")]
    hd_cell_w = tex_w // 9
    hd_x = 0
    for ca, cb, frac in hd_states:
        tex.alpha_composite(_cell_img(ca, cb, frac, hd_cell_w, header_h, color=WHITE, lit=True), (hd_x, 0))
        hd_x += hd_cell_w
    row_area_h = tex_h - header_h
    row_h = row_area_h // N_ROW_SLOTS
    slots = state.get("slots") or [None] * N_ROW_SLOTS
    nabor_spec = state.get("nabor")
    ext = state.get("gasit")
    zazh = state.get("zazheg")
    for idx in range(N_ROW_SLOTS):
        y0 = header_h + idx * row_h
        entry = slots[idx] if idx < len(slots) else None
        row = ROWS.get(entry) if isinstance(entry, str) else entry
        lit = row is not None
        this_nabor = nabor_spec if (nabor_spec and nabor_spec.get("slot") == idx) else None
        this_gasit = ext if (ext and ext.get("slot") == idx) else None
        red_amt = 0.0
        if row and row.get("red") and zazh and zazh.get("slot") == idx:
            red_amt = zazheg(_row_cells_final(row), max(0.0, t - zazh.get("t0", 0.0)),
                              blink=zazh.get("blink", False))
        elif row and row.get("red") and not zazh:
            red_amt = 1.0 if not this_nabor else 0.0
        _draw_row_strip(tex, y0, row_h - 2, row or {}, lit, this_nabor, t, this_gasit, red_amt)
    return tex


def _gears_overlay(canvas, t, stopped=False):
    """камера C: барабаны/шестерёнки механизма — плоская врезка-окно (см. ДОПУЩЕНИЯ)."""
    w, h = canvas.size
    ox, oy, ow, oh = int(w * 0.66), int(h * 0.30), int(w * 0.18), int(h * 0.30)
    win = Image.new("RGBA", (ow, oh), (8, 8, 9, 235))
    d = ImageDraw.Draw(win)
    ang = 0.0 if stopped else (t * 140.0) % 360.0
    for gi in range(3):
        cx, cy, r = int(ow * (0.25 + gi * 0.28)), int(oh * 0.5), int(oh * 0.22)
        teeth = 10
        for k in range(teeth):
            a = math.radians(ang * (1 if gi % 2 == 0 else -1) + k * 360.0 / teeth)
            x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
            x2, y2 = cx + (r + 6) * math.cos(a), cy + (r + 6) * math.sin(a)
            d.line([(x1, y1), (x2, y2)], fill=(120, 122, 128), width=3)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(140, 142, 148), width=2)
    ImageDraw.Draw(win).rectangle([0, 0, ow - 1, oh - 1], outline=EDGE, width=2)
    canvas.alpha_composite(win, (ox, oy))


def tablo_frame(state, t, cam, w=W, h=H):
    """Кадр табло (3D-панель) + зал. state — запись из STATES (или совместимый словарь); t — секунды
    с начала показа; cam — 'A'..'E'."""
    lyudi = (state.get("extras") or {}).get("zal_lyudi", 1.0)
    im = zal(cam, t, lyudi=lyudi, w=w, h=h)
    extras = state.get("extras") or {}
    if extras.get("chemodany") is not None:
        return chemodany(t, open=extras["chemodany"], w=w, h=h)
    eye, target, fov = _cam_resolve(cam, t, row=extras.get("row_hint"))
    quad3d = _panel_corners()
    quad2d, _ = _project(quad3d, eye, target, fov, w=w, h=h)
    quad2d = [tuple(p) for p in quad2d]
    # тонкая тёмная кромка корпуса (правый/нижний край панели — упрощённо, см. ДОПУЩЕНИЯ)
    edge_off = max(2, int(0.01 * w))
    corpus_quad = [quad2d[0], (quad2d[1][0] + edge_off, quad2d[1][1]),
                   (quad2d[2][0] + edge_off, quad2d[2][1] + edge_off), (quad2d[3][0], quad2d[3][1] + edge_off)]
    d = ImageDraw.Draw(im)
    d.polygon(corpus_quad, fill=CORPUS_DARK)
    tex = _tablo_texture(state, t)
    ghost = state.get("ghost")
    if ghost is not None:
        tex.putalpha(Image.eval(tex.split()[3], lambda a: int(a * ghost)))
    _warp_quad_onto(im, tex, quad2d)
    if cam == "C":
        _gears_overlay(im, t, stopped=extras.get("gears_stopped", False))
    if extras.get("ruka"):
        im.alpha_composite(ruka(min(1.0, t / 1.2), w=w, h=h))
    callout = extras.get("callout")
    if callout:
        strip = stroka_plastin(callout.get("text", ""), 0, 0, int(h * 0.05), t,
                                red=callout.get("red", False))
        im.alpha_composite(strip, (w // 2 - strip.width // 2, int(h * 0.10)))
    sub = extras.get("sub_label")
    if sub:
        strip = stroka_plastin(sub, 0, 0, int(h * 0.035), t)
        im.alpha_composite(strip, (w // 2 - strip.width // 2, int(h * 0.92)))
    return im


# ── состояния S1…S39 (номер = реплика сценария, см. docs/ТАБЛО-ОПИСАНИЕ-ДЛЯ-КОДА.md) ───────────
STATES = {
    "S1": dict(cam="A", dur=3.0, desc="пустое табло, шапка набирает ПРИБЫТИЕ волной",
               slots=[None] * 6, nabor_shapka={"t0": 0.5}),
    "S2": dict(cam="B", dur=2.5, desc="три пустые строки загораются белым разом",
               slots=[{"chto": "", "srok": "", "kto": "", "sost": ""}] * 3 + [None] * 3),
    "S3": dict(cam="B", dur=3.0, desc="крупно строка 1: ВЕСНОЙ → НЕ ПРИБЫЛ", extras=dict(row_hint=0),
               slots=["r1"] + [None] * 5, nabor=dict(slot=0, col="srok", t0=0.3)),
    "S4": dict(cam="B", dur=3.5, desc="три строки одна за другой → НЕ ПРИБЫЛ, последний удар, тишина",
               slots=["r1", "r2", "r3"] + [None] * 3, nabor=dict(slot=2, col="sost", t0=0.8)),
    "S5": dict(cam="B", dur=3.0, desc="наезд на строку 4: набирается 2037, включается красный",
               extras=dict(row_hint=3), slots=[None] * 3 + ["r4"] + [None] * 2,
               nabor=dict(slot=3, col="srok", t0=0.2), zazheg=dict(slot=3, t0=1.0)),
    "S6": dict(cam="C", dur=2.5, desc="сбоку, шестерёнки", slots=[None, None, None, "r4", None, None]),
    "S7": dict(cam="D", dur=2.5, desc="скольжение сверху, ВЕСНОЙ во весь кадр", extras=dict(row_hint=0),
               slots=["r1"] + [None] * 5),
    "S8": dict(cam="B", dur=3.0, desc="3D-чемоданы на скамье: крышки распахиваются/захлопываются",
               slots=[None] * 6, extras=dict(chemodany=0.6)),
    "S9": dict(cam="B", dur=2.5, desc="строка 1 гаснет, пластины ребром", slots=["r1"] + [None] * 5,
               gasit=dict(slot=0)),
    "S10": dict(cam="B", dur=3.0, desc="графа ЧТО ПРИБЫВАЕТ строки 1: набирается ГУБЕРНИЯ",
                slots=["r1"] + [None] * 5, nabor=dict(slot=0, col="chto", t0=0.2)),
    "S11": dict(cam="B", dur=3.0, desc="пустые строки листаются, графа СРОК мелькает годами 1992…2019",
                slots=[{"chto": "", "srok": "", "kto": "", "sost": ""}] * 3 + [None] * 3,
                nabor=dict(slot=0, col="srok", t0=0.1)),
    "S12": dict(cam="B", dur=2.5, desc="строка 2: 2024 · СО СЛОВ ПРОТИВНИКА", slots=[None, "r2"] + [None] * 4,
                nabor=dict(slot=1, col="row", t0=0.2)),
    "S13": dict(cam="B", dur=2.0, desc="над строкой 2 загорается пометка ОБЪЯВИЛ ПРОТИВНИК",
                slots=[None, "r2"] + [None] * 4, extras=dict(sub_label="ОБЪЯВИЛ ПРОТИВНИК")),
    "S14": dict(cam="B", dur=2.5, desc="2024 → НЕ ПРИБЫЛ", slots=[None, "r2"] + [None] * 4,
                nabor=dict(slot=1, col="sost", t0=0.2)),
    "S15": dict(cam="B", dur=2.5, desc="строка 3: 2025 · РУССКИЙ МИР", slots=[None, None, "r3"] + [None] * 3,
                nabor=dict(slot=2, col="row", t0=0.2)),
    "S16": dict(cam="B", dur=2.0, desc="крупно: пластины «2025» начинают поворот и замирают на ребре",
                slots=[None, None, "r3"] + [None] * 3, gasit=dict(slot=2, col="srok")),
    "S17": dict(cam="B", dur=2.5, desc="рука в перчатке меняет «5» на «6»",
                slots=[None, None, "r3b"] + [None] * 3, nabor=dict(slot=2, col="srok", t0=0.2),
                extras=dict(ruka=True)),
    "S18": dict(cam="B", dur=3.0, desc="табло целиком: три НЕ ПРИБЫЛ, графа КТО ОБЪЯВИЛ заполнена",
                slots=["r1", "r2", "r3b"] + [None] * 3),
    "S19": dict(cam="B", dur=3.0, desc="новая строка ЕЭС · 2015 · ПРИБЫЛ набирается снизу",
                slots=["r1", "r2", "r3b", None, "r5", None], nabor=dict(slot=4, col="row", t0=0.2)),
    "S20": dict(cam="B", dur=2.5, desc="напротив НАЗАРБАЕВ графа СРОК пустая", slots=[None] * 4 + ["r5", None],
                nabor=dict(slot=4, col="srok", t0=0.2)),
    "S21": dict(cam="B", dur=2.5, desc="две колонки СТРОИЛИ/ПУГАЛИ, графа СРОК пустая у обеих",
                slots=[None] * 6, extras=dict(callout={"text": "СТРОИЛИ · ПУГАЛИ"})),
    "S22": dict(cam="B", dur=2.5, desc="напротив ГОРБАЧЁВ СРОК пустой, графа УСЛОВИЕ набирает ДОБРОВОЛЬНО",
                slots=[None] * 6, extras=dict(callout={"text": "ГОРБАЧЁВ · ДОБРОВОЛЬНО"})),
    "S23": dict(cam="A", dur=3.0, desc="три тёмные строки, одна красная",
                slots=["r1", "r2", "r3b", "r4", None, None], zazheg=dict(slot=3)),
    "S24": dict(cam="B", dur=2.5, desc="строка СОЮЗНОЕ ГОСУДАРСТВО · 1999 · ПРИБЫЛ",
                slots=[None] * 5 + ["r6"], nabor=dict(slot=5, col="row", t0=0.2)),
    "S25": dict(cam="B", dur=1.0, desc="поверх кадра Лукашенко: строка табло проступает полупрозрачно — 2037",
                slots=[None, None, None, "r4", None, None], ghost=0.35),
    "S26": dict(cam="B", dur=3.0, desc="строка 4: 2037 · СОЮЗНОЕ ГОСУДАРСТВО · С УКРАИНОЙ набирается",
                slots=[None] * 3 + ["r4"] + [None] * 2, nabor=dict(slot=3, col="row", t0=0.2)),
    "S27": dict(cam="B", dur=2.0, desc="под строкой 4 вспыхивает приписка ЕСЛИ НЕ НАДЕЛАЕМ ОШИБОК",
                slots=[None] * 3 + ["r4"] + [None] * 2, extras=dict(sub_label="ЕСЛИ НЕ НАДЕЛАЕМ ОШИБОК")),
    "S28": dict(cam="B", dur=2.0, desc="рядом со строкой 4 вспыхивает и гаснет 3–4 ДНЯ · НЕ ПРИБЫЛ",
                slots=[None] * 3 + ["r4"] + [None] * 2, extras=dict(callout={"text": "3-4 ДНЯ · НЕ ПРИБЫЛ"})),
    "S29": dict(cam="A", dur=2.5, desc="строка 4 горит одна, остальные тёмные", slots=[None] * 3 + ["r4"] + [None] * 2),
    "S30": dict(cam="B", dur=2.5, desc="у строки СОЮЗНОЕ ГОСУДАРСТВО · 1999 сноска НЕ СССР · СЛОВА СТРОИТЕЛЯ",
                slots=[None] * 5 + ["r6"], extras=dict(sub_label="НЕ СССР · СЛОВА СТРОИТЕЛЯ")),
    "S31": dict(cam="B", dur=2.0, desc="графа СССР напротив ЛУКАШЕНКО: НЕВОЗМОЖНО",
                slots=[None] * 5 + ["r6"], extras=dict(callout={"text": "СССР: НЕВОЗМОЖНО"})),
    "S32": dict(cam="B", dur=2.5, desc="крупно строка 4: графа ЧТО ПРИБЫВАЕТ перебирает и складывает СОЮЗНОЕ ГОСУДАРСТВО",
                extras=dict(row_hint=3), slots=[None] * 3 + ["r4"] + [None] * 2,
                nabor=dict(slot=3, col="chto", t0=0.2)),
    "S33": dict(cam="C", dur=2.0, desc="шестерёнки останавливаются", slots=[None] * 3 + ["r4"] + [None] * 2,
                extras=dict(gears_stopped=True)),
    "S34": dict(cam="B", dur=2.5, desc="две строки ПРИБЫЛ горят рядом, 2015 и 1999", slots=[None] * 4 + ["r5", "r6"]),
    "S35": dict(cam="B", dur=2.0, desc="строка 4 мигает дважды", slots=[None] * 3 + ["r4"] + [None] * 2,
                zazheg=dict(slot=3, blink=True)),
    "S36": dict(cam="B", dur=2.5, desc="погасшая строка сама перелистывается в новую пустую",
                slots=["r1"] + [None] * 5, gasit=dict(slot=0)),
    "S37": dict(cam="A", dur=3.0, desc="из каждых ста мест заняты 57, число 57% пластинами",
                slots=[None] * 6, extras=dict(zal_lyudi=0.57, callout={"text": "57 %"})),
    "S38": dict(cam="A", dur=4.0, desc="скамьи пустеют ряд за рядом, горит одна строка; пластины неподвижны",
                slots=[None] * 3 + ["r4"] + [None] * 2, extras=dict(zal_lyudi=0.20)),
    "S39": dict(cam="E", dur=2.5, desc="табло издалека из дверей, одна строчка, ни звука",
                slots=[None] * 3 + ["r4"] + [None] * 2),
}

PROBA_SET = ["S1", "S2", "S5", "S6", "S7", "S17", "S19", "S23", "S28", "S37", "S38", "S39"]


if __name__ == "__main__":
    print("состояний:", len(STATES), "— проверка проб:", PROBA_SET)
