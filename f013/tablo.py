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
ZAL_TARGET_Z = 1.5                  # точка прицела камер A/E по высоте — ниже центра табло, чтобы
                                     # в кадр попадали скамьи и окна (его правка v2 п.2, числом)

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
# Дистанции подобраны числом (проекция посчитана заранее, без рендера кадров) так, чтобы в
# камере A табло занимало 55–65% ширины кадра, в камере E — около 25% (его правки v2, 02.01).
def _cam_A(t):
    dist = 4.9 - 0.3 * min(1.0, t)
    return (0.0, Y_WALL - dist, 1.65), (0.0, Y_WALL, ZAL_TARGET_Z), 45.0


def _cam_B(t, row=None):
    dz = 0.0 if row is None else (BOARD_H_M / 2.0 - (row + 0.5) * (BOARD_H_M / 7.0))
    dist = 3.75 - 0.1 * min(1.0, t)
    return (0.0, Y_WALL - dist, Z_CENTER + 0.30 + dz * 0.0), \
        (0.0, Y_WALL, Z_CENTER - 0.05), 40.0


def _cam_C(t):
    return (3.1, Y_WALL - 2.1, Z_CENTER + 0.05), (0.0, Y_WALL, Z_CENTER), 42.0


def _cam_D(t, row=0):
    rr = row if row is not None else min(6.0, t * 3.0)
    z = Z_CENTER + BOARD_H_M / 2.0 - (rr + 0.5) * (BOARD_H_M / 7.0)
    return (0.0, Y_WALL - 1.5 - 0.05 * min(1.0, t), z + 0.05), (0.0, Y_WALL, z), 32.0


def _cam_E(t):
    dist = 18.3 - 0.3 * min(1.0, t)
    return (0.0, Y_WALL - dist, 1.6), (0.0, Y_WALL, ZAL_TARGET_Z), 30.0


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
GLYPH_SIZE_FACTOR = 0.95   # подобрано числом (без рендера кадров) под «буква = 70% высоты ячейки»
                           # для капса Oswald Bold (высота прописных ≈0,73 от номинального кегля);
                           # точную цифру см. по кадрам пробы v2 — см. допущения


def _glyph_cell(ch, cell_w, cell_h, color):
    """Символ, вписанный в ячейку (капс, сжатие по ширине 0,8 — его узкое начертание недоступно
    напрямую в Oswald-VF, см. допущение в БРИФ-06 п.3)."""
    size = max(2, int(cell_h * GLYPH_SIZE_FACTOR))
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
# ── зал: реальная 3D-геометрия (окна/скамьи/потолок проецируются той же камерой, что и табло —
# его правка v2 п.2: «скамьи по законам перспективы, НЕ дуга», «четыре окна», «без размытия») ───
HALL_HALF_W = 1.5
CEIL_H = 4.4
WINDOW_YS = (6.8, 7.4, 8.0, 8.6)
WINDOW_HALF_D = 0.35
WINDOW_Z0, WINDOW_Z1, WINDOW_CAP_R = 1.2, 2.3, 0.3
BENCH_YS = (6.6, 7.0, 7.4, 7.8, 8.2, 8.6)
BENCH_HALF_W = 1.3
SEAT_H, BACK_H = 0.80, 1.40
BEAM_REACH_X = 0.9
BEAM_Y_SPREAD = 0.55


def _floor_reflection(canvas, floor_y0):
    floor_y0 = max(0, min(canvas.height - 2, int(floor_y0)))
    top = canvas.crop((0, 0, canvas.width, floor_y0 + 1))
    flipped = top.transpose(Image.FLIP_TOP_BOTTOM)
    flipped = flipped.resize((canvas.width, canvas.height - floor_y0))
    flipped.putalpha(int(255 * 0.15))
    canvas.alpha_composite(flipped, (0, floor_y0))


def _scale_at_m(eye, target, fov, w, h, pt, meters=1.0):
    """px на метр в точке pt (проекция короткого вертикального отрезка) — для масштаба силуэтов
    по глубине (дальше — меньше), настоящая перспектива, не ручной «frac»-хак."""
    p0 = (pt[0], pt[1], pt[2])
    p1 = (pt[0], pt[1], pt[2] + meters)
    pts, _ = _project([p0, p1], eye, target, fov, w=w, h=h)
    return abs(pts[1][1] - pts[0][1]) / meters


def _silhouette(im, eye, target, fov, w, h, x, y_row, z0, px_per_m, with_case=False):
    sx, sy = _project([(x, y_row, z0)], eye, target, fov, w=w, h=h)[0][0]
    s = px_per_m
    d = ImageDraw.Draw(im)
    d.ellipse([sx - 0.26 * s, sy - 0.95 * s, sx + 0.26 * s, sy - 0.45 * s], fill=(8, 8, 9))
    d.rectangle([sx - 0.30 * s, sy - 0.55 * s, sx + 0.30 * s, sy], fill=(8, 8, 9))
    if with_case:
        d.rectangle([sx + 0.28 * s, sy - 0.26 * s, sx + 0.52 * s, sy], fill=(6, 6, 7))


def zal(cam, t, lyudi=1.0, w=W, h=H):
    """Зал ожидания — фон под/вокруг табло. cam A/E — дальний общий план (окна/потолок/скамьи/
    силуэты — настоящая перспектива той же камерой, что и табло), B/C/D — табло крупно, зал виден
    только как стена за ним (упрощение, см. ДОПУЩЕНИЯ). lyudi 0..1 — доля занятых мест; ряды
    силуэтов пропадают рядами — от дальних (у табло) к ближним (его правка v2)."""
    wide = cam in ("A", "E")
    eye, target, fov = _cam_resolve(cam, t)
    # градиент графит: темнее сверху (свод), светлее к полу
    grad = np.linspace(0.78, 1.08, h).reshape(h, 1, 1)
    col = np.array(GRAPHITE, dtype=np.float32).reshape(1, 1, 3)
    base = np.broadcast_to(grad * col, (h, w, 3))
    arr = np.clip(base, 0, 255).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, np.uint8)
    im = Image.fromarray(np.dstack([arr, alpha]), "RGBA")
    d = ImageDraw.Draw(im)

    def P(pt):
        return tuple(_project([pt], eye, target, fov, w=w, h=h)[0][0])

    floor_y0 = P((0.0, Y_WALL, 0.0))[1]
    if not wide:
        d.rectangle([0, 0, w, h], fill=tuple(int(c * 0.92) for c in GRAPHITE))
        _floor_reflection(im, h * 0.86)
        return im

    # кессонный потолок — сетка балок в перспективе (те же 3D-точки, что и пол/окна)
    for xl in np.linspace(-HALL_HALF_W, HALL_HALF_W, 7):
        d.line([P((xl, 1.0, CEIL_H)), P((xl, Y_WALL, CEIL_H))], fill=(50, 51, 56), width=2)
    for yl in np.linspace(1.0, Y_WALL, 6):
        d.line([P((-HALL_HALF_W, yl, CEIL_H)), P((HALL_HALF_W, yl, CEIL_H))], fill=(50, 51, 56), width=2)

    # четыре арочных окна на левой стене (прямоугольник + полукруглый верх), в перспективе
    for wy in WINDOW_YS:
        y0, y1 = wy - WINDOW_HALF_D, wy + WINDOW_HALF_D
        # низ (2 точки) → дуга СВЕРХУ от y1 к y0 (замыкает контур без самопересечения)
        base = [(-HALL_HALF_W, y0, WINDOW_Z0), (-HALL_HALF_W, y1, WINDOW_Z0)]
        arch = [(-HALL_HALF_W, y0 + (y1 - y0) * (0.5 + 0.5 * math.cos(a)), WINDOW_Z1 + WINDOW_CAP_R * math.sin(a))
                for a in np.linspace(0, math.pi, 9)]
        poly = [P(p) for p in base] + [P(p) for p in arch]
        d.polygon(poly, fill=(120, 128, 138))
        # косой столб света на полу — плоская полупрозрачная трапеция, БЕЗ размытия (его правка v2)
        beam3d = [(-HALL_HALF_W, y0, 0.0), (-HALL_HALF_W, y1, 0.0),
                  (BEAM_REACH_X, wy + BEAM_Y_SPREAD, 0.0), (BEAM_REACH_X, wy - BEAM_Y_SPREAD, 0.0)]
        beam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(beam).polygon([P(p) for p in beam3d], fill=(210, 212, 210, 34))
        im.alpha_composite(beam)
    d = ImageDraw.Draw(im)

    # скамьи — 6 рядов прямоугольных коробок, сходящихся к дальней стене (НЕ дуга); силуэты
    # пропадают рядами от дальних (близко к табло) к ближним, по мере убывания lyudi
    n_rows = len(BENCH_YS)
    occupied_n = int(round(max(0.0, min(1.0, lyudi)) * n_rows))
    # рисуем от ДАЛЬНИХ к БЛИЖНИМ (большой y — дальше от камеры A/E — первый), иначе ближняя
    # (большая) скамья рисуется раньше и дальняя перекрывает её центр — ложная occlusion
    for ri in range(n_rows - 1, -1, -1):
        by = BENCH_YS[ri]
        seat = [(-BENCH_HALF_W, by, 0.0), (BENCH_HALF_W, by, 0.0),
                (BENCH_HALF_W, by, SEAT_H), (-BENCH_HALF_W, by, SEAT_H)]
        d.polygon([P(p) for p in seat], fill=(36, 37, 41), outline=(54, 55, 60))
        back = [(-BENCH_HALF_W, by + 0.08, SEAT_H), (BENCH_HALF_W, by + 0.08, SEAT_H),
                (BENCH_HALF_W, by + 0.08, BACK_H), (-BENCH_HALF_W, by + 0.08, BACK_H)]
        d.polygon([P(p) for p in back], fill=(30, 31, 34), outline=(52, 53, 58))
        if ri < occupied_n:
            px_per_m = _scale_at_m(eye, target, fov, w, h, (0.0, by, SEAT_H))
            n_people = 3
            for pi in range(n_people):
                px_x = -BENCH_HALF_W * 0.7 + BENCH_HALF_W * 1.4 * (pi + 0.5) / n_people
                _silhouette(im, eye, target, fov, w, h, px_x, by, SEAT_H, px_per_m,
                            with_case=(pi == 0 and ri == 0))
            d = ImageDraw.Draw(im)
    # пол с отражением 15%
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


def _ease(p):
    return p * p * (3.0 - 2.0 * p)


def ruka(t, w=W, h=H, target=None):
    """Чёрный силуэт кисти с предплечьем входит СПРАВА и закрывает ячейку (его правка v2 п.4 —
    не «перчатка-клякса», которую не видно). t: 0 — кисти в кадре нет (за правым краем), 1 —
    кисть полностью накрыла target=(sx,sy) (экранные пиксели; по умолчанию — правая треть кадра)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    prog = _ease(max(0.0, min(1.0, t)))
    tx, ty = target if target else (w * 0.60, h * 0.50)
    hand_w, hand_h = w * 0.085, h * 0.135
    arm_w, arm_h = w * 0.20, h * 0.075
    start_x = w + hand_w
    cx = start_x + (tx - start_x) * prog   # центр кисти движется к target
    cy = ty
    # перчатка — тёмно-графитовая кожа (НЕ черная, как пластины — иначе сливается с табло, его
    # правка v2 п.4 «не видна»), с более светлым контуром и зазорами между пальцами
    GLOVE = (52, 51, 57)
    GLOVE_EDGE = (92, 91, 98)
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([cx - hand_w * 0.7, cy + hand_h * 0.35,
                                     cx + hand_w * 0.9, cy + hand_h * 0.7], fill=(0, 0, 0, 90))
    im.alpha_composite(shadow)
    d = ImageDraw.Draw(im)
    # предплечье/рукав — тянется от кисти вправо, за кадр
    d.rounded_rectangle([cx - hand_w * 0.15, cy - arm_h * 0.5, cx + arm_w, cy + arm_h * 0.5],
                         radius=int(arm_h * 0.35), fill=GLOVE, outline=GLOVE_EDGE, width=2)
    # кисть — ладонь
    d.rounded_rectangle([cx - hand_w * 0.55, cy - hand_h * 0.45, cx + hand_w * 0.20, cy + hand_h * 0.45],
                         radius=int(hand_h * 0.28), fill=GLOVE, outline=GLOVE_EDGE, width=2)
    # четыре пальца (с зазорами между ними — читаются по отдельности, не слипаются в кляксу)
    for fi in range(4):
        fy = cy - hand_h * 0.44 + fi * hand_h * 0.26
        d.rounded_rectangle([cx - hand_w * 0.95, fy, cx - hand_w * 0.35, fy + hand_h * 0.19],
                             radius=int(hand_h * 0.07), fill=GLOVE, outline=GLOVE_EDGE, width=2)
    # большой палец
    d.rounded_rectangle([cx - hand_w * 0.45, cy + hand_h * 0.30, cx + hand_w * 0.05, cy + hand_h * 0.60],
                         radius=int(hand_h * 0.08), fill=GLOVE, outline=GLOVE_EDGE, width=2)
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
COL_MAX = 26   # «не больше 26 колонок» (его правка v2, 02.01) — максимум ячеек в ОДНОЙ графе-строке
RAW_COL_LEN = {c: max(4, max(len(v.get(c) or "") for v in ROWS.values())) for c in COL_ORDER}
COL_W = {c: min(COL_MAX, RAW_COL_LEN[c]) for c in COL_ORDER}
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


def _wrap_text(text, width):
    """Если text длиннее width — переносит на вторую строку пластин (по ближайшему пробелу к
    границе width, без уменьшения шрифта — его правка v2 п.1). Возвращает (line1, line2|None)."""
    if len(text) <= width:
        return text, None
    cut = text.rfind(" ", 0, width + 1)
    if cut <= 0:
        cut = width
    line1 = text[:cut].rstrip()
    line2 = text[cut:].strip()
    return line1, line2


def _col_lines(text, width):
    """1 или 2 строки пластин для графы (каждая уже дополнена пробелами/обрезана до width)."""
    line1, line2 = _wrap_text(text or "", width)
    lines = [line1.ljust(width, " ")[:width]]
    if line2:
        lines.append(line2.ljust(width, " ")[:width])
    return lines


def _slot_units(row):
    """1 — обычная строка, 2 — хотя бы одна графа переносится на вторую строку пластин (берёт
    «запасную» 8-ю строку сетки, его правка v2 п.1)."""
    if not row:
        return 1
    units = 1
    for c in COL_ORDER:
        if len(_wrap_text(row.get(c) or "", COL_W[c])[1] or "") > 0:
            units = 2
    return units


def _row_cells_final(row):
    """итоговые символы графы (первая строка пластин) — для gasit()."""
    out = []
    for c in COL_ORDER:
        out += list(_col_lines(row.get(c) or "", COL_W[c])[0])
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
        n_lines = len(_col_lines(text, n))
        n_total = n * n_lines
        if nabor_spec and nabor_spec.get("col") in (c, "row"):
            states = nabor(text, nabor_spec.get("t0", 0.0), t, n_total)
        else:
            flat = "".join(_col_lines(text, n))
            states = [(ch, ch, 0.0) for ch in flat]
        # гасит — по всей строке (col не указан) либо только по одной графе (col = c)
        if gasit_spec is not None and (gasit_spec.get("col") is None or gasit_spec.get("col") == c):
            states = gasit([s[0] for s in states], t)
        x = starts[c]
        for i, (ca, cb, frac) in enumerate(states):
            line_no, col_i = divmod(i, n)
            yy = y0 if line_no == 0 else y0 + cell_h
            cell_im = _cell_img(ca, cb, frac, cell_w, cell_h, color=color, lit=lit)
            tex.alpha_composite(cell_im, (x + col_i * cell_w, yy))


def _tablo_texture(state, t, tex_w=2400, tex_h=1100):
    tex = Image.new("RGBA", (tex_w, tex_h), (0, 0, 0, 0))
    ImageDraw.Draw(tex).rectangle([0, 0, tex_w - 1, tex_h - 1], fill=(6, 6, 7))
    header_h = int(tex_h * 0.12)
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
    slots = state.get("slots") or [None] * N_ROW_SLOTS
    rows_resolved = []
    total_units = 0
    for idx in range(N_ROW_SLOTS):
        entry = slots[idx] if idx < len(slots) else None
        row = ROWS.get(entry) if isinstance(entry, str) else entry
        units = _slot_units(row)
        rows_resolved.append((row, units))
        total_units += units
    unit_h = row_area_h // max(1, total_units)
    nabor_spec = state.get("nabor")
    ext = state.get("gasit")
    zazh = state.get("zazheg")
    y0 = header_h
    for idx, (row, units) in enumerate(rows_resolved):
        lit = row is not None
        this_nabor = nabor_spec if (nabor_spec and nabor_spec.get("slot") == idx) else None
        this_gasit = ext if (ext and ext.get("slot") == idx) else None
        red_amt = 0.0
        if row and row.get("red") and zazh and zazh.get("slot") == idx:
            red_amt = zazheg(_row_cells_final(row), max(0.0, t - zazh.get("t0", 0.0)),
                              blink=zazh.get("blink", False))
        elif row and row.get("red") and not zazh:
            red_amt = 1.0 if not this_nabor else 0.0
        _draw_row_strip(tex, y0, unit_h - 2, row or {}, lit, this_nabor, t, this_gasit, red_amt)
        y0 += units * unit_h
    return tex


def _gear(d, cx, cy, r, teeth, ang_deg, fill, outline):
    """Зубчатая шестерня — полигон (не окружность): его правка v2 п.5."""
    pts = []
    tooth_h = r * 0.16
    for k in range(teeth * 2):
        a = math.radians(ang_deg + k * 360.0 / (teeth * 2))
        rr = r + tooth_h if k % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)
    d.ellipse([cx - r * 0.32, cy - r * 0.32, cx + r * 0.32, cy + r * 0.32], fill=tuple(int(c * 0.7) for c in fill))


def _gears_overlay(canvas, t, stopped=False):
    """камера C: 4 зубчатые шестерни разного радиуса, тёмный металл, за тёмной решёткой (его
    правка v2 п.5 — не три окружности)."""
    w, h = canvas.size
    ox, oy, ow, oh = int(w * 0.63), int(h * 0.26), int(w * 0.22), int(h * 0.36)
    win = Image.new("RGBA", (ow, oh), (8, 8, 9, 235))
    d = ImageDraw.Draw(win)
    ang = 0.0 if stopped else (t * 130.0) % 360.0
    gears = [
        dict(cx=0.24, cy=0.42, r=0.16, teeth=12, dirn=1, fill=(78, 80, 86)),
        dict(cx=0.52, cy=0.30, r=0.22, teeth=16, dirn=-1, fill=(66, 68, 74)),
        dict(cx=0.78, cy=0.46, r=0.13, teeth=13, dirn=1, fill=(84, 86, 92)),
        dict(cx=0.55, cy=0.74, r=0.18, teeth=14, dirn=-1, fill=(72, 74, 80)),
    ]
    for g in gears:
        _gear(d, ow * g["cx"], oh * g["cy"], oh * g["r"], g["teeth"], ang * g["dirn"],
              g["fill"], (116, 118, 124))
    # тёмная решётка поверх механизма
    for gx in range(0, ow, max(6, ow // 9)):
        d.line([(gx, 0), (gx, oh)], fill=(4, 4, 5, 210), width=3)
    for gy in range(0, oh, max(6, oh // 6)):
        d.line([(0, gy), (ow, gy)], fill=(4, 4, 5, 210), width=3)
    ImageDraw.Draw(win).rectangle([0, 0, ow - 1, oh - 1], outline=EDGE, width=3)
    canvas.alpha_composite(win, (ox, oy))


def _cell_center_px(state, slot_idx, col, cell_index, tex_w=2400, tex_h=1100, line_no=0):
    """Координата центра конкретной ячейки в ПИКСЕЛЯХ текстуры табло (для позиционирования
    2D-слоёв поверх конкретной пластины — напр. ruka())."""
    header_h = int(tex_h * 0.12)
    slots = state.get("slots") or [None] * N_ROW_SLOTS
    row_area_h = tex_h - header_h
    total_units, start_units = 0, 0
    for idx in range(N_ROW_SLOTS):
        entry = slots[idx] if idx < len(slots) else None
        row = ROWS.get(entry) if isinstance(entry, str) else entry
        units = _slot_units(row)
        if idx == slot_idx:
            start_units = total_units
        total_units += units
    unit_h = row_area_h // max(1, total_units)
    y0 = header_h + start_units * unit_h + line_no * unit_h
    cell_w, starts = _row_layout(tex_w)
    cx = starts[col] + (cell_index + 0.5) * cell_w
    cy = y0 + unit_h / 2.0
    return cx, cy


def _bilinear_quad(quad, u, v):
    """quad — [TL,TR,BR,BL] на экране; (u,v) — доля 0..1 внутри прямоугольной текстуры. Панель
    плоская, билинейная интерполяция по её 4 углам даёт корректную экранную точку."""
    tl, tr, br, bl = quad
    top = (tl[0] + (tr[0] - tl[0]) * u, tl[1] + (tr[1] - tl[1]) * u)
    bot = (bl[0] + (br[0] - bl[0]) * u, bl[1] + (br[1] - bl[1]) * u)
    return (top[0] + (bot[0] - top[0]) * v, top[1] + (bot[1] - top[1]) * v)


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
        nb = state.get("nabor") or {}
        slot_idx = nb.get("slot", 2)
        cell_i = extras.get("ruka_cell", 3)   # «2025»/«2026» — 4-й знак, индекс 3
        cx, cy = _cell_center_px(state, slot_idx, "srok", cell_i)
        target = _bilinear_quad(quad2d, cx / 2400.0, cy / 1100.0)
        im.alpha_composite(ruka(min(1.0, t / 1.2), w=w, h=h, target=target))
    callout = extras.get("callout")
    if callout:
        pos = callout.get("pos", "top")
        ch_ = int(h * callout.get("h_frac", 0.065))
        strip = stroka_plastin(callout.get("text", ""), 0, 0, ch_, t, red=callout.get("red", False))
        if pos == "bottom_right":
            xy = (w - SAFE_X - strip.width, h - SAFE_Y - 140 - strip.height)
        else:
            xy = (w // 2 - strip.width // 2, int(h * 0.10))
        im.alpha_composite(strip, xy)
    sub = extras.get("sub_label")
    if sub:
        strip = stroka_plastin(sub, 0, 0, int(h * 0.045), t)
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
                slots=["r1", "r2", "r3b", "r4", "r5", "r6"], nabor=dict(slot=2, col="srok", t0=0.2),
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
                slots=[None] * 6,
                extras=dict(zal_lyudi=0.57, callout={"text": "57%", "pos": "bottom_right", "h_frac": 0.065})),
    "S38": dict(cam="A", dur=4.0, desc="скамьи пустеют ряд за рядом, горит одна строка; пластины неподвижны",
                slots=[None] * 3 + ["r4"] + [None] * 2, extras=dict(zal_lyudi=0.20)),
    "S39": dict(cam="E", dur=2.5, desc="табло издалека из дверей, одна строчка, ни звука",
                slots=[None] * 3 + ["r4"] + [None] * 2),
}

PROBA_SET = ["S1", "S2", "S5", "S6", "S7", "S17", "S19", "S23", "S28", "S37", "S38", "S39"]


if __name__ == "__main__":
    print("состояний:", len(STATES), "— проверка проб:", PROBA_SET)
