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

# ── геометрия 3D табло и зала (метры), его правка v3 02.01.2027 — ТОЧНЫЕ координаты ──────────
# Мир: x-вправо, y(в коде)=глубина («их z»), z(в коде)=высота («их y») — те же физические оси,
# что в ТЗ v3 (x/y/z, ось y вверх, z вглубь), просто внутри модуля величина глубины хранится во
# 2-м аргументе кортежа (было так с v1), высота — в 3-м; числа — ОДИН В ОДИН из ТЗ, без замены
# смысла осей. Зал 12×30×9 м (x −6..6, глубина 0..30, высота 0..9).
HALL_HALF_W = 6.0
HALL_DEPTH = 30.0
HALL_HEIGHT = 9.0
BOARD_W_M = 8.0
BOARD_H_M = 3.0
BOARD_D_M = 0.18
BOARD_TILT_DEG = 0.0                 # его v3: табло ровно на стене, без наклона (числа без допуска)
Y_WALL = HALL_DEPTH                  # дальняя стена (глубина 30 м), на ней — табло
Z_CENTER = 6.0                       # центр табло по высоте (их y=6,0)
WALL_BASE = (34, 37, 42)             # тон глухих стен (цвет не задан ТЗ — простейшее, см. доклад)
FLOOR_COL = (0x20, 0x23, 0x28)
FLOOR_GRID_COL = (0x2A, 0x2E, 0x34)
CEIL_COL = (0x1A, 0x1C, 0x20)
WINDOW_FILL = (0x4A, 0x50, 0x58)
WINDOW_FRAME = (0x15, 0x17, 0x1A)
PILASTER_COL = (0x26, 0x2A, 0x30)
BENCH_TOP_COL = (0x33, 0x37, 0x3D)
BENCH_FRONT_COL = (0x25, 0x28, 0x2D)
SIL_COL = (0x11, 0x13, 0x16)
# окна — левая стена x=-6: 4 шт, ширина (по глубине) 2,4 м, высота 6 м, низ y=2, центры глубины 5/11/17/23
WINDOW_DEPTHS = (5.0, 11.0, 17.0, 23.0)
WINDOW_HALF_D = 1.2
WINDOW_Y0 = 2.0
WINDOW_CAP_R = 1.2
WINDOW_Y1 = WINDOW_Y0 + 6.0 - WINDOW_CAP_R   # верх прямоугольной части (купол добирает до y=8)
# скамьи: его правка v4 — 7 рядов, глубина 16/18/20/22/24/26/28 (перед камерой A, глубина 14→15,5);
# в ряду 2 скамьи x=-2,5/+2,5
BENCH_DEPTHS = (16.0, 18.0, 20.0, 22.0, 24.0, 26.0, 28.0)
BENCH_XS = (-2.5, 2.5)
SEAT_W, SEAT_D, SEAT_H = 4.0, 0.5, 0.45
BACK_D, BACK_H = 0.08, 0.5           # спинка: верх на y=0,45+0,5=0,95
FIG_SH_W, FIG_SH_H = 0.46, 0.55      # силуэт: плечи (верх на y=1,0)
FIG_HEAD_R = 0.14                    # центр головы y=1,2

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


def _hfov_to_vfov(hfov_deg, w=W, h=H):
    """«fov 45°» у него — ГОРИЗОНТАЛЬНЫЙ (подтверждено числом: его «табло 8 м на 16 м ≈60%
    ширины кадра» сходится только при горизонтальном fov, см. доклад v4); _project ниже строит
    фокусное расстояние по ВЫСОТЕ кадра, поэтому для камер A/E горизонтальный fov пересчитывается
    в эквивалентный вертикальный (только для них — B/C/D/S37 этим словом не затронуты)."""
    half_h = math.tan(math.radians(hfov_deg) / 2.0) / (w / h)
    return 2.0 * math.degrees(math.atan(half_h))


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


# ── камеры, его слово v3 02.01.2027 (координаты заданы в их осях x/y-вверх/z-вглубь; в коде
# глубина хранится 2-м числом кортежа, высота — 3-м — те же физические точки, см. константы выше)
CAM_A_PITCH_DEG = 10.0   # его правка v5: наклон вверх, подобран расчётом — верх табло 8-12%
                         # от верха кадра, низ не ниже 55% (проверено числом на позиции z=14,
                         # см. доклад v5; при наезде к z=15,5 верх чуть уходит к ~4%, это заложено
                         # в сам наезд, отдельного пересчёта не просил)


def _cam_A(t):
    """его правка v5: (0; 1,6; 14), смотрит в +z с наклоном вверх +10°, fov 45° (горизонтальный),
    наезд z 14→15,5 за план."""
    th = math.radians(CAM_A_PITCH_DEG)
    ez = 14.0 + 1.5 * min(1.0, t)
    return (0.0, ez, 1.6), (0.0, ez + 10.0 * math.cos(th), 1.6 + 10.0 * math.sin(th)), _hfov_to_vfov(45.0)


def _cam_B(t, row=None):
    # дистанции/смещения — старые (v2), пересчитаны на новый размер панели (8×3 м вместо 4,2×1,6 —
    # коэффициент ×8/4.2≈1,905), чтобы сохранить принятое кадрирование (ширина/строка ≥7%), без
    # самодеятельности по новой геометрии: B/C/D этим ТЗ не переданы явно, «остальное не трогать»
    dz = 0.0 if row is None else (BOARD_H_M / 2.0 - (row + 0.5) * (BOARD_H_M / 7.0))
    dist = 7.0 - 0.19 * min(1.0, t)
    return (0.0, Y_WALL - dist, Z_CENTER + 0.56 + dz * 0.0), \
        (0.0, Y_WALL, Z_CENTER - 0.09), 40.0


def _cam_C(t):
    return (5.9, Y_WALL - 3.9, Z_CENTER + 0.09), (0.0, Y_WALL, Z_CENTER), 42.0


def _cam_D(t, row=0):
    rr = row if row is not None else min(6.0, t * 3.0)
    z = Z_CENTER + BOARD_H_M / 2.0 - (rr + 0.5) * (BOARD_H_M / 7.0)
    return (0.0, Y_WALL - 2.85 - 0.095 * min(1.0, t), z + 0.09), (0.0, Y_WALL, z), 32.0


def _cam_E(t):
    """его правка v5: (0; 1,7; −2), наклон вверх +6°, fov 45° (горизонтальный), все ряды пустые —
    статична (наезд не указан)."""
    th = math.radians(6.0)
    return (0.0, -2.0, 1.7), (0.0, -2.0 + 10.0 * math.cos(th), 1.7 + 10.0 * math.sin(th)), _hfov_to_vfov(45.0)


def _cam_S37(t):
    """(0; 11; −6), наклон вниз 25°, чтобы были видны все ряды — отдельная камера только для S37."""
    th = math.radians(25.0)
    return (0.0, -6.0, 11.0), (0.0, -6.0 + 10.0 * math.cos(th), 11.0 - 10.0 * math.sin(th)), 45.0


_CAMS = {"A": _cam_A, "B": _cam_B, "C": _cam_C, "D": _cam_D, "E": _cam_E, "S37": _cam_S37}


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
GLYPH_SIZE_FACTOR = 1.05  # его правка v4: «буквы заметно меньше ячейки» — поднято с 0,95 (проверено
                          # измерением контура буквы без рендера кадра: cap-height Oswald Bold ≈0,81
                          # кегля; на 76px ячейке даёт букву ≈64px=84%, на 48px ≈40px=84% — с запасом
                          # выше порога «≥53px/≥34px» (70%) из его слова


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
LETTERS_ALPHABET = list("АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЭЮЯ")
DIGITS_ALPHABET = list("0123456789")
NO_CYCLE_CHARS = set(" ·")   # ПРАВКИ-1 А.2: пробел и «·» не перебираются
WAVE_GAP = 0.025    # задержка волны на ячейку, с (ПРАВКИ-1 А.2: было 0,04 — слишком долго)
FLIP_DUR = 0.06     # один переворот, с
NABOR_BUDGET = 0.45  # вся волна набора укладывается в это время от начала плана (ПРАВКИ-1 А.2)


def _rng_for(word, i):
    return random.Random(hash((word, i)) & 0xFFFFFFFF)


def _char_sequence(word, i, target):
    """ПРАВКИ-1 А.2: ≤4 промежуточных знака; пробел и «·» не перебираются (сразу целевой);
    буквенная ячейка перебирает только буквы, цифровая — только цифры."""
    if target in NO_CYCLE_CHARS or target == "":
        return [target]
    rng = _rng_for(word, i)
    pool = DIGITS_ALPHABET if target.isdigit() else LETTERS_ALPHABET
    n_rand = rng.randint(2, 4)
    seq = [rng.choice(pool) for _ in range(n_rand)]
    seq.append(target)
    return seq


def nabor(word, t0, t, cells):
    """Анимация набора волной: word — целевой текст (дополняется пробелами/обрезается до cells
    ячеек), t0 — момент начала волны (с), t — текущее время (с). Возвращает список длиной cells:
    (ch_a, ch_b, frac) — вход для _cell_img. ПРАВКИ-1 А.2: вся волна укладывается в NABOR_BUDGET
    от t0 (задержка на ячейку ужимается для длинных строк, чтобы не вылезать за бюджет)."""
    text = (word or "")[:cells].ljust(cells, " ")
    n = max(1, cells)
    gap = WAVE_GAP if (n - 1) * WAVE_GAP + FLIP_DUR <= NABOR_BUDGET else max(0.0, (NABOR_BUDGET - FLIP_DUR) / max(1, n - 1))
    out = []
    for i in range(cells):
        target = text[i]
        cell_t0 = t0 + i * gap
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


# ── зал ожидания — его слово v3 02.01.2027, ТОЧНЫЕ координаты (не принята версия v2: «окно —
# серый ком», «скамьи — глыбы», «силуэты — гиганты»). Всё — настоящие 3D-полигоны (не спрайты),
# painter's algorithm от дальнего к ближнему. Оси см. константы выше (depth=2-й элемент кортежа,
# высота=3-й). Числа — см. константы HALL_*/WINDOW_*/BENCH_*/FIG_* выше, взяты из ТЗ без изменений.
def _floor_reflection(canvas, floor_y0, amount=0.15):
    floor_y0 = max(0, min(canvas.height - 2, int(floor_y0)))
    top = canvas.crop((0, 0, canvas.width, floor_y0 + 1))
    flipped = top.transpose(Image.FLIP_TOP_BOTTOM)
    flipped = flipped.resize((canvas.width, canvas.height - floor_y0))
    flipped.putalpha(int(255 * amount))
    canvas.alpha_composite(flipped, (0, floor_y0))


def _rrect_poly(cx, depth, y0, y1, half_w, corner_frac=0.28):
    c = min(half_w, (y1 - y0) / 2.0) * corner_frac
    x0, x1 = cx - half_w, cx + half_w
    pts2d = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
             (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    return [(px, depth, py) for (px, py) in pts2d]


def _circle_poly(cx, depth, cy, r, n=10):
    return [(cx + r * math.cos(2 * math.pi * k / n), depth, cy + r * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def _box_faces(x0, x1, d0, d1, h0, h1):
    """(верхняя грань, передняя грань к камере — грань на d0) — 2 плоские грани для скамьи."""
    top = [(x0, d0, h1), (x1, d0, h1), (x1, d1, h1), (x0, d1, h1)]
    front = [(x0, d0, h0), (x1, d0, h0), (x1, d0, h1), (x0, d0, h1)]
    return top, front


def _draw_figure(d, P, cx, depth, scale=1.0):
    y0 = SEAT_H
    y1 = SEAT_H + FIG_SH_H * scale
    d.polygon([P(p) for p in _rrect_poly(cx, depth, y0, y1, FIG_SH_W * scale / 2.0)], fill=SIL_COL)
    head_cy = y1 + 0.2 * scale
    d.polygon([P(p) for p in _circle_poly(cx, depth, head_cy, FIG_HEAD_R * scale)], fill=SIL_COL)


def _bench_seat_xs(n, half_w=SEAT_W / 2.0, margin=0.35):
    usable = half_w - margin
    if n <= 1:
        return [0.0]
    return [-usable + 2 * usable * i / (n - 1) for i in range(n)]


# ёмкости скамей для «крёда» S37 (12 скамей = 6 рядов × 2), сумма ровно 100 («из 100 мест»)
S37_CAPACITY = [8, 8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7]   # 14 скамей (7 рядов×2), сумма 100


def zal(cam, t, lyudi=1.0, w=W, h=H, s37_crowd=False):
    """Зал ожидания. cam A/E/S37 — полный зал (пол/стены/окна/потолок/скамьи/силуэты — все объекты
    проецируются по-настоящему, painter's algorithm дальний→ближний), B/C/D — табло крупно, зал —
    только стена за ним (не трогается этим ТЗ). lyudi 0..1 — доля занятых мест, ряды пустеют от
    дальних (глубина 24, у табло) к ближним (глубина 4). s37_crowd — спец-режим S37: сетка 100
    фигур-точек (r=0,10), 57 заняты."""
    wide = cam in ("A", "E", "S37")
    eye, target, fov = _cam_resolve(cam, t)
    grad = np.linspace(0.78, 1.08, h).reshape(h, 1, 1)
    col = np.array(GRAPHITE, dtype=np.float32).reshape(1, 1, 3)
    base = np.broadcast_to(grad * col, (h, w, 3))
    arr = np.clip(base, 0, 255).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, np.uint8)
    im = Image.fromarray(np.dstack([arr, alpha]), "RGBA")
    d = ImageDraw.Draw(im)

    def P(pt):
        return tuple(_project([pt], eye, target, fov, w=w, h=h)[0][0])

    if not wide:
        d.rectangle([0, 0, w, h], fill=WALL_BASE)
        _floor_reflection(im, h * 0.86)
        return im

    # правая глухая стена x=+6 + пилястры через 6 м
    d.polygon([P(p) for p in [(HALL_HALF_W, 0.0, 0.0), (HALL_HALF_W, HALL_DEPTH, 0.0),
                               (HALL_HALF_W, HALL_DEPTH, HALL_HEIGHT), (HALL_HALF_W, 0.0, HALL_HEIGHT)]],
               fill=WALL_BASE)
    for pd in np.linspace(0.0, HALL_DEPTH, 6):
        d.polygon([P(p) for p in [(HALL_HALF_W, pd - 0.15, 0.0), (HALL_HALF_W, pd + 0.15, 0.0),
                                   (HALL_HALF_W, pd + 0.15, HALL_HEIGHT), (HALL_HALF_W, pd - 0.15, HALL_HEIGHT)]],
                   fill=PILASTER_COL)
    # левая стена x=-6 (база) + четыре арочных окна + столбы света на полу
    d.polygon([P(p) for p in [(-HALL_HALF_W, 0.0, 0.0), (-HALL_HALF_W, HALL_DEPTH, 0.0),
                               (-HALL_HALF_W, HALL_DEPTH, HALL_HEIGHT), (-HALL_HALF_W, 0.0, HALL_HEIGHT)]],
               fill=WALL_BASE)
    for wd in WINDOW_DEPTHS:
        d0, d1 = wd - WINDOW_HALF_D, wd + WINDOW_HALF_D
        base_pts = [(-HALL_HALF_W, d0, WINDOW_Y0), (-HALL_HALF_W, d1, WINDOW_Y0)]
        arch = [(-HALL_HALF_W, d0 + (d1 - d0) * (0.5 + 0.5 * math.cos(a)), WINDOW_Y1 + WINDOW_CAP_R * math.sin(a))
                for a in np.linspace(0, math.pi, 9)]
        d.polygon([P(p) for p in base_pts + arch], fill=WINDOW_FILL, outline=WINDOW_FRAME)
        beam3d = [(-HALL_HALF_W, d0, 0.0), (-HALL_HALF_W, d1, 0.0), (0.0, d1 + 3.0, 0.0), (0.0, d0 + 3.0, 0.0)]
        beam = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(beam).polygon([P(p) for p in beam3d], fill=(255, 255, 255, 26))
        im.alpha_composite(beam)
    d = ImageDraw.Draw(im)
    # потолок y=9 — кессоны, сетка балок 3×3 м
    for xl in np.linspace(-HALL_HALF_W, HALL_HALF_W, 5):
        d.line([P((xl, 0.0, HALL_HEIGHT)), P((xl, HALL_DEPTH, HALL_HEIGHT))], fill=CEIL_COL, width=2)
    for pd in np.linspace(0.0, HALL_DEPTH, 11):
        d.line([P((-HALL_HALF_W, pd, HALL_HEIGHT)), P((HALL_HALF_W, pd, HALL_HEIGHT))], fill=CEIL_COL, width=2)
    # пол y=0 — заливка + перспективная сетка через 2 м
    d.polygon([P(p) for p in [(-HALL_HALF_W, 0.0, 0.0), (HALL_HALF_W, 0.0, 0.0),
                               (HALL_HALF_W, HALL_DEPTH, 0.0), (-HALL_HALF_W, HALL_DEPTH, 0.0)]], fill=FLOOR_COL)
    for xl in np.linspace(-HALL_HALF_W, HALL_HALF_W, 7):
        d.line([P((xl, 0.0, 0.0)), P((xl, HALL_DEPTH, 0.0))], fill=FLOOR_GRID_COL, width=1)
    for pd in np.linspace(0.0, HALL_DEPTH, 16):
        d.line([P((-HALL_HALF_W, pd, 0.0)), P((HALL_HALF_W, pd, 0.0))], fill=FLOOR_GRID_COL, width=1)
    floor_y0 = P((0.0, HALL_DEPTH, 0.0))[1]

    # скамьи — 6 рядов × 2, painter's algorithm: дальние (глубина 24, у табло) → ближние (глубина 4)
    n_rows = len(BENCH_DEPTHS)
    occupied_n = int(round(max(0.0, min(1.0, lyudi)) * n_rows))
    bench_order = list(range(n_rows - 1, -1, -1))   # индекс 5 (depth=24, дальше) первым
    cap_iter = iter(S37_CAPACITY) if s37_crowd else None
    filled = 0
    for ri in bench_order:
        bd = BENCH_DEPTHS[ri]
        for cx in BENCH_XS:
            x0, x1 = cx - SEAT_W / 2.0, cx + SEAT_W / 2.0
            top, front = _box_faces(x0, x1, bd - SEAT_D / 2.0, bd + SEAT_D / 2.0, 0.0, SEAT_H)
            d.polygon([P(p) for p in top], fill=BENCH_TOP_COL)
            d.polygon([P(p) for p in front], fill=BENCH_FRONT_COL)
            bk_d0, bk_d1 = bd + SEAT_D / 2.0, bd + SEAT_D / 2.0 + BACK_D
            btop, bfront = _box_faces(x0, x1, bk_d0, bk_d1, SEAT_H, SEAT_H + BACK_H)
            d.polygon([P(p) for p in btop], fill=BENCH_TOP_COL)
            d.polygon([P(p) for p in bfront], fill=BENCH_FRONT_COL)
            if s37_crowd:
                n = next(cap_iter)
                for sx in _bench_seat_xs(n):
                    if filled < 57:
                        _draw_figure(d, P, cx + sx, bd, scale=0.10 / FIG_HEAD_R)
                        filled += 1
            elif ri < occupied_n:
                for sx in _bench_seat_xs(4):
                    _draw_figure(d, P, cx + sx, bd)
    _floor_reflection(im, floor_y0)
    return im


def chemodany(t, open=0.0, w=W, h=H):
    """Три фанерных чемодана 0,6×0,35×0,18 м на скамье первого ряда (его v3 слово, камера
    на 2,5 м ближе скамьи по глубине — тот же отступ сохранён и после переноса рядов в v4),
    крышки открываются поворотом на 70° вокруг дальнего (заднего) ребра."""
    eye = (-1.0, BENCH_DEPTHS[0] - 2.5, 1.2)
    target, fov = (BENCH_XS[0], BENCH_DEPTHS[0], 0.6), 40.0
    grad = np.linspace(0.78, 1.08, h).reshape(h, 1, 1)
    arr = np.clip(np.broadcast_to(grad * np.array(GRAPHITE, dtype=np.float32).reshape(1, 1, 3), (h, w, 3)), 0, 255)
    im = Image.fromarray(np.dstack([arr.astype(np.uint8), np.full((h, w, 1), 255, np.uint8)]), "RGBA")
    d = ImageDraw.Draw(im)

    def P(pt):
        return tuple(_project([pt], eye, target, fov, w=w, h=h)[0][0])

    bd = BENCH_DEPTHS[0]
    cx0 = BENCH_XS[0]
    top, front = _box_faces(cx0 - SEAT_W / 2.0, cx0 + SEAT_W / 2.0, bd - SEAT_D / 2.0, bd + SEAT_D / 2.0, 0.0, SEAT_H)
    d.polygon([P(p) for p in top], fill=BENCH_TOP_COL)
    d.polygon([P(p) for p in front], fill=BENCH_FRONT_COL)
    theta = math.radians(70.0 * max(0.0, min(1.0, open)))
    case_w, case_d, case_h = 0.6, 0.35, 0.18
    col = (120, 96, 62)
    for i, dx in enumerate((-0.9, 0.0, 0.9)):
        ccx = cx0 + dx
        x0, x1 = ccx - case_w / 2.0, ccx + case_w / 2.0
        d0b, d1b = bd - case_d / 2.0, bd + case_d / 2.0
        y0b, y1b = SEAT_H, SEAT_H + case_h
        box_top, box_front = _box_faces(x0, x1, d0b, d1b, y0b, y1b)
        d.polygon([P(p) for p in box_front], fill=tuple(int(c * 0.85) for c in col), outline=(70, 56, 36))
        d.polygon([P(p) for p in box_top], fill=col, outline=(70, 56, 36))
        hinge_d, hinge_y = d1b, y1b
        front_d = hinge_d - case_d * math.cos(theta)
        front_y = hinge_y + case_d * math.sin(theta)
        lid = [(x0, hinge_d, hinge_y), (x1, hinge_d, hinge_y), (x1, front_d, front_y), (x0, front_d, front_y)]
        d.polygon([P(p) for p in lid], fill=tuple(int(c * 0.9) for c in col), outline=(70, 56, 36))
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
    row_y0 = {}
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
        row_y0[idx] = y0
        y0 += units * unit_h
    # мигающая надпись ВНУТРИ табло, справа от графы СОСТОЯНИЕ той же строки (его правка v3 —
    # S28: «3-4 ДНЯ · НЕ ПРИБЫЛ» не над шапкой, а внутри, графа СОСТОЯНИЕ мигает вместе с ней)
    flash = state.get("flash")
    if flash:
        period = flash.get("period", 0.6)
        on = int(t / (period / 2.0)) % 2 == 0
        fy0 = row_y0.get(flash["slot"], header_h)
        if on:
            cell_w, _ = _row_layout(tex_w)
            # своего места справа от графы СОСТОЯНИЕ в сетке нет (она и так доходит до правого края
            # панели) — поэтому при миге перекрывает правую часть строки (кто+состояние), это и
            # значит «внутри табло, справа» (см. допущение в докладе)
            fx = int(tex_w * 0.58)
            ImageDraw.Draw(tex).rectangle([fx, fy0, tex_w - 4, fy0 + unit_h - 2], fill=(6, 6, 7))
            n_f = max(1, (tex_w - 4 - fx) // cell_w)
            ftext = (flash.get("text", "")).ljust(n_f, " ")[:n_f]
            for i, ch in enumerate(ftext):
                tex.alpha_composite(_cell_img(ch, ch, 0.0, cell_w, unit_h - 2, color=WHITE, lit=True),
                                     (fx + i * cell_w, fy0))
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
    extras = state.get("extras") or {}
    if extras.get("chemodany") is not None:
        return chemodany(t, open=extras["chemodany"], w=w, h=h)
    lyudi = extras.get("zal_lyudi", 1.0)
    im = zal(cam, t, lyudi=lyudi, w=w, h=h, s37_crowd=extras.get("s37_crowd", False))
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
    "S28": dict(cam="B", dur=2.0, desc="внутри строки 4 справа вспыхивает и гаснет 3–4 ДНЯ · НЕ ПРИБЫЛ",
                slots=[None] * 3 + ["r4"] + [None] * 2,
                flash=dict(slot=3, text="3-4 ДНЯ НЕ ПРИБЫЛ", period=0.6)),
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
    "S37": dict(cam="S37", dur=3.0, desc="из каждых ста мест заняты 57, число 57% пластинами",
                slots=[None] * 6,
                extras=dict(s37_crowd=True,
                            callout={"text": "57%", "pos": "bottom_right", "h_frac": 0.065})),
    "S38": dict(cam="A", dur=4.0, desc="скамьи пустеют ряд за рядом, горит одна строка; пластины неподвижны",
                slots=[None] * 3 + ["r4"] + [None] * 2, extras=dict(zal_lyudi=0.20)),
    "S39": dict(cam="E", dur=2.5, desc="табло издалека из дверей, одна строчка, ни звука",
                slots=[None] * 3 + ["r4"] + [None] * 2),
}

PROBA_SET = ["S1", "S2", "S5", "S6", "S7", "S17", "S19", "S23", "S28", "S37", "S38", "S39"]


if __name__ == "__main__":
    print("состояний:", len(STATES), "— проверка проб:", PROBA_SET)
