# -*- coding: utf-8 -*-
"""Канал МАТРИЦА ВЛАСТИ — сцены фильма «Алмазы не вечны»: бумага, чернила, бордо, машинопись.
Свой код и свой вид; из yadro/kanaly/politiki/ взяты только сигнатуры (не рисование)."""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

from yadro import risunok as C
from yadro import media as MD
import palitra as PAL

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = C.W, C.H            # 1920×1080 — кадр фильма
SAFE_X, SAFE_Y = 96, 54
clamp = C.clamp

TEMNO_MOZHNO = False    # бумага никогда не уходит в почти-чёрный кадр — переключать некуда
SHKALA_LIFT = 90        # правка 5: окно «srednee» приподнято на столько px, когда в плане shkala_mks


# ───────────────────────────────────────── бумага и зерно (общие приёмы — yadro.risunok)
_BUMAGA_TEX = None


def podgotovit(frames):
    """зерно бумаги запекается один раз на весь процесс рендера (брифа п. podgotovit)."""
    global _BUMAGA_TEX
    if _BUMAGA_TEX is None:
        _BUMAGA_TEX = np.asarray(C.noise(W * C.SS, H * C.SS, seed=7, scale=1.0), np.float32)
    return frames


def _bumaga(w, h):
    tex = _BUMAGA_TEX if _BUMAGA_TEX is not None else np.asarray(C.noise(w, h, seed=7), np.float32)
    if tex.shape[:2] != (h, w):
        tex = np.asarray(Image.fromarray(tex.astype("uint8")).resize((w, h)), np.float32)
    g = (tex - 127.5) / 127.5
    arr = np.empty((h, w, 3), np.float32)
    arr[:] = PAL.BUMAGA
    arr += g[:, :, None] * 255 * 0.025   # зерно бумаги 2,5%
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGB").convert("RGBA")


def faktura(img, t):
    """плёночное зерно последним слоем — общий приём, своя амплитуда (лист бумаги, не плёнка)."""
    arr = np.asarray(img.convert("RGB"), np.float32)
    rng = np.random.default_rng(int(t * 1000) % 99991)
    gh, gw = max(1, arr.shape[0] // 2), max(1, arr.shape[1] // 2)
    g = rng.normal(0, 1, (gh, gw)).astype(np.float32)
    g = np.kron(g, np.ones((2, 2), np.float32))[:arr.shape[0], :arr.shape[1]]
    arr += g[:, :, None] * 0.012 * 255
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGB")


def _darken_toward_paper(img, dk):
    """«живой кадр уходит под маску бумаги X» — блёнд к цвету бумаги, не к чёрному."""
    dk = min(max(dk, 0.0), 0.88)
    arr = np.asarray(img.convert("RGB"), np.float32)
    paper = np.array(PAL.BUMAGA, np.float32)
    arr = arr * (1 - dk) + paper * dk
    return Image.fromarray(arr.astype("uint8"), "RGB")


# ───────────────────────────────────────── окна раскадровки
def _okno_rect_bolshoe():
    w, h = 1824, 1026
    return ((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h)


def _okno_rect_srednee(lift=0):
    w, h = int(W * 0.6), int(H * 0.6)
    y0 = (H - h) // 2 - lift
    return ((W - w) // 2, y0, (W - w) // 2 + w, y0 + h)


def _okna(base, lift=0):
    """[(rect, base-для-этого-окна)] — «para»/«troyka» берут второй/третий кадр из asset2/asset3
    (тот же тип и motion, что основной, если не заданы motion2/motion3/crop2/crop3 — буквальное
    прочтение брифа: «para» называет только base["asset2"]). lift — правка 5: окно «srednee» выше
    обычного, когда в плане линейка shkala_mks (чтобы подпись+линейка уместились в полях 96/54)."""
    okno = base.get("okno", "bolshoe")
    if okno == "srednee":
        return [(_okno_rect_srednee(lift), base)]
    if okno == "para":
        b2 = dict(base); b2["asset"] = base.get("asset2")
        if "motion2" in base: b2["motion"] = base["motion2"]
        if "crop2" in base: b2["crop"] = base["crop2"]
        w, h, gap = 888, 500, 48
        y0 = (H - h) // 2; x0 = 48
        return [((x0, y0, x0 + w, y0 + h), base), ((x0 + w + gap, y0, x0 + 2 * w + gap, y0 + h), b2)]
    if okno == "troyka":
        b2 = dict(base); b2["asset"] = base.get("asset2")
        if "motion2" in base: b2["motion"] = base["motion2"]
        b3 = dict(base); b3["asset"] = base.get("asset3")
        if "motion3" in base: b3["motion"] = base["motion3"]
        w, h, gap = 586, 330, 32
        y0 = (H - h) // 2; x0 = 48
        return [((x0, y0, x0 + w, y0 + h), base),
                ((x0 + w + gap, y0, x0 + 2 * w + gap, y0 + h), b2),
                ((x0 + 2 * (w + gap), y0, x0 + 2 * (w + gap) + w, y0 + h), b3)]
    return [(_okno_rect_bolshoe(), base)]


def _cover_exact(im, w, h, crop_y=0.5):
    sw, sh = im.size
    scale = max(w / sw, h / sh)
    nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
    im2 = im.resize((nw, nh), Image.LANCZOS)
    x0 = max(0, min(nw - w, (nw - w) // 2)); y0 = max(0, min(nh - h, int((nh - h) * crop_y)))
    return im2.crop((x0, y0, x0 + w, y0 + h))


def _drift_window(raw, t, w, h):
    sw, sh = raw.size
    scale = max(w / sw, h / sh) * 1.07
    nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
    big = raw.resize((nw, nh), Image.LANCZOS)
    fx = 0.5 + 0.02 * math.sin(t * 2 * math.pi * 0.12)
    fy = 0.5 + 0.015 * math.sin(t * 2 * math.pi * 0.09 + 1.1)
    x0 = max(0, min(nw - w, int((nw - w) * fx))); y0 = max(0, min(nh - h, int((nh - h) * fy)))
    return big.crop((x0, y0, x0 + w, y0 + h))


def _obrez(raw, obrez):
    """правка 13: base["obrez"]=[верх,низ,лево,право] в долях 0..0,3 — обрезка вшитых титров/субтитров
    исходника (ролики NASA про X-43 идут с подписями внизу на каждом кадре) до вписывания в окно."""
    if not obrez: return raw
    def fr(v): return min(0.3, max(0.0, float(v)))
    top, bottom, left, right = (fr(v) for v in obrez)
    w, h = raw.size
    l, r = int(w * left), int(w * right)
    tt, bb = int(h * top), int(h * bottom)
    x0, y0 = l, tt
    x1, y1 = max(x0 + 1, w - r), max(y0 + 1, h - bb)
    return raw.crop((x0, y0, x1, y1))


def _window_image(base, t, dur, w, h):
    """содержимое одного окна раскадровки (видео/фото/пусто) — вписано, с движением base["motion"]."""
    typ = base.get("type", "none")
    if typ == "video":
        asset = base.get("asset")
        path = MD.resolve_asset(asset)
        if not path: raise RuntimeError("МАТРИЦА: нет куска хроники %r" % asset)
        s0 = float(base.get("s0", 0.0))
        v = MD.vid(asset, path, src_start=s0, fps_read=MD.FPS)
        raw = v.at(t)
    elif typ == "photo":
        asset = base.get("asset")
        path = MD.resolve_asset(asset)
        if not path: raise RuntimeError("МАТРИЦА: нет фото %r" % asset)
        raw = Image.open(path).convert("RGB")
    else:
        return Image.new("RGB", (w, h), PAL.BUMAGA_TEN)
    raw = _obrez(raw, base.get("obrez"))
    raw = MD._crop_src(raw, base.get("crop"))
    motion = base.get("motion") or "drift"
    if motion == "drift":
        return _drift_window(raw, t, w, h)
    covered = _cover_exact(raw, w, h)
    return MD.motion_img(lambda tt: covered, t, dur, motion, 0.5, 0.5, size=(w, h))


def _paste_window(canvas, content, x0, y0, w, h):
    d = ImageDraw.Draw(canvas)
    sh = int(6 * C.SS)
    d.rectangle([x0 + sh, y0 + sh, x0 + w + sh, y0 + h + sh], fill=(0, 0, 0, 70))
    canvas.paste(content.convert("RGB"), (int(x0), int(y0)))
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=PAL.CHERNILA + (255,), width=max(1, int(3 * C.SS)))


def _draw_caption(canvas, base, cap, lift=0):
    """подпись под окном; если полей внизу не хватает (большое окно почти во весь кадр) — мелкой
    строкой внутри нижнего края окна, на плашке бумаги."""
    okna = _okna(base, lift)
    y_win1 = max(r[3] for r, _ in okna) * C.SS
    x0 = min(r[0] for r, _ in okna) * C.SS
    x1 = max(r[2] for r, _ in okna) * C.SS
    d = ImageDraw.Draw(canvas)
    f = PAL.font("mono", 28 * C.SS)
    if y_win1 + 44 * C.SS + 30 * C.SS <= H * C.SS:
        C.tracked(d, (x0 + x1) / 2, y_win1 + 44 * C.SS, cap, f, PAL.SERYY_PODPIS + (255,), anchor="ms", track=0.03)
    else:
        y0 = y_win1 - 38 * C.SS
        d.rectangle([x0 + 3 * C.SS, y0 - 6 * C.SS, x1 - 3 * C.SS, y_win1 - 3 * C.SS], fill=PAL.BUMAGA + (210,))
        C.tracked(d, (x0 + x1) / 2, y_win1 - 12 * C.SS, cap, f, PAL.SERYY_PODPIS + (255,), anchor="ms", track=0.03)


def render_base(base, t, dur, frame):
    """бумага на весь кадр, поверх — окно(а) раскадровки с живым материалом, ниже — подпись."""
    canvas = _bumaga(W * C.SS, H * C.SS)
    typ = base.get("type", "none")
    dk = float(base.get("darken", 0.0))
    lift = SHKALA_LIFT if any(ov.get("type") == "shkala_mks" for ov in frame.get("overlays", [])) else 0
    if typ != "none":
        for rect, b in _okna(base, lift):
            x0, y0, x1, y1 = (v * C.SS for v in rect)
            w, h = int(round(x1 - x0)), int(round(y1 - y0))
            if b.get("type", "none") == "none" or not b.get("asset"):
                continue
            content = _window_image(b, t, dur, w, h)
            if dk > 0:
                content = _darken_toward_paper(content, dk)
            _paste_window(canvas, content, x0, y0, w, h)
    cap = frame.get("caption") or base.get("podpis")
    if cap:
        _draw_caption(canvas, base, cap, lift)
    return C.done(canvas)


DIM_BY_TYPE = {"roli": 0.6, "chislo": 0.5, "shema": 0.8, "citata": 0.5, "prizyv": 0.55, "titry": 0.35,
               "oblozhka": 0.85, "akt": 0.0}
MAX_BASE_DIM = 0.85


# ───────────────────────────────────────── общие мелочи наложений
def _letters(text, frac):
    frac = clamp(frac)
    n = int(round(len(text) * frac))
    if frac > 0 and n == 0 and text: n = 1
    return text[:n]


def _words_upto(text, frac):
    words = text.split(" ")
    frac = clamp(frac)
    n = int(round(len(words) * frac))
    if frac > 0 and n == 0 and words: n = 1
    return " ".join(words[:n])


def _wrap(text, font, d, maxw):
    words = text.split(" "); lines = []; cur = ""
    for wd in words:
        test = (cur + " " + wd).strip()
        if not cur or C.text_w(d, test, font) <= maxw:
            cur = test
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines


def _chislo_display(value, t, nabor=0.6):
    """«крутятся» до значения ~0,6 с — случайные цифры, вероятность убывает к концу."""
    if t >= nabor: return value
    rng = random.Random(int(t * 97))
    p = 1.0 - t / nabor
    return "".join(str(rng.randint(0, 9)) if ch.isdigit() and rng.random() < p else ch for ch in value)


def _shkala_pos(t_mks, maks):
    """правка 5: реальная линейная шкала 0..maks (а не равные интервалы по номеру деления)."""
    return clamp(t_mks / maks) if maks else 0.0


def _lattice_points(rect, rows, cols, stagger=0.0):
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    pts = []
    for r in range(rows):
        for c in range(cols):
            x = x0 + (c + 0.5 + (stagger if r % 2 else 0.0)) * w / cols
            y = y0 + (r + 0.5) * h / rows
            pts.append((x, y))
    return pts


def _edges_near(pts, maxd):
    edges = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
            if (dx * dx + dy * dy) ** 0.5 < maxd: edges.append((i, j))
    return edges


def _cell(rect, rows, cols):
    x0, y0, x1, y1 = rect
    return min((x1 - x0) / cols, (y1 - y0) / rows)


def _draw_lattice(d, pts, edges, k=1.0):
    col = PAL.CHERNILA + (int(200 * k),)
    for i, j in edges:
        d.line([pts[i], pts[j]], fill=col, width=max(1, int(2 * C.SS)))
    r = 7 * C.SS
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], outline=PAL.CHERNILA + (int(230 * k),),
                  width=max(1, int(2 * C.SS)), fill=PAL.BUMAGA + (int(255 * k),))


# ───────────────────────────────────────── правка 3: решётка алмаза/графита — изометрия, не плоская сетка
def _diamond_atoms():
    """базис алмазной кубической решётки (8 атомов на ячейку), 2×2×2 ячейки — тетраэдрические связи."""
    basis = [(0, 0, 0), (0.5, 0.5, 0), (0.5, 0, 0.5), (0, 0.5, 0.5),
              (0.25, 0.25, 0.25), (0.75, 0.75, 0.25), (0.75, 0.25, 0.75), (0.25, 0.75, 0.75)]
    atoms = []
    for i in range(2):
        for j in range(2):
            for k in range(2):
                for bx, by, bz in basis:
                    atoms.append((bx + i - 0.5, by + j - 0.5, bz + k - 0.5))
    return atoms


def _diamond_bonds(atoms, maxd=0.46):
    edges = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            dx = atoms[i][0] - atoms[j][0]; dy = atoms[i][1] - atoms[j][1]; dz = atoms[i][2] - atoms[j][2]
            if (dx * dx + dy * dy + dz * dz) ** 0.5 < maxd: edges.append((i, j))
    return edges


_DIAMOND_ATOMS = _diamond_atoms()
_DIAMOND_EDGES = _diamond_bonds(_DIAMOND_ATOMS)


def _iso_raw(pt):
    x, y, z = pt
    return (x - z) * 0.866, (x + z) * 0.5 - y * 0.9, x + y + z


_DIAMOND_RAW = [_iso_raw(a) for a in _DIAMOND_ATOMS]
_DIAMOND_BBOX = (min(p[0] for p in _DIAMOND_RAW), max(p[0] for p in _DIAMOND_RAW),
                  min(p[1] for p in _DIAMOND_RAW), max(p[1] for p in _DIAMOND_RAW))


def _iso(pt, rect):
    """изометрическая проекция точки куба в rect, вписанная по общей рамке решётки (ПРАВКИ-2 п.2:
    раньше центр считался от симметричного [-1,1], а решётка на деле смещена — отсюда «almaz»
    занимал ~15 % кадра вместо ≥55 % высоты). Возвращает (sx,sy,depth)."""
    x0, y0, x1, y1 = rect
    bx0, bx1, by0, by1 = _DIAMOND_BBOX
    bw, bh = bx1 - bx0, by1 - by0
    scale = min((x1 - x0) * 0.92 / bw, (y1 - y0) * 0.92 / bh)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
    sx0, sy0, depth = _iso_raw(pt)
    return cx + (sx0 - bcx) * scale, cy + (sy0 - bcy) * scale, depth


def _draw_iso(d, atoms, edges, rect):
    """ближние атомы/связи крупнее и темнее, дальние — тоньше и светлее; ПРАВКИ-2 п.2 — атомы
    крупнее (радиус ~18 px на ближнем плане)."""
    proj = [_iso(a, rect) for a in atoms]
    depths = [p[2] for p in proj]
    dmin, dmax = min(depths), max(depths); span = max(1e-6, dmax - dmin)
    for i, j in edges:
        k = ((depths[i] + depths[j]) / 2 - dmin) / span
        w = max(1, int((1.4 + 1.8 * k) * C.SS))
        d.line([proj[i][:2], proj[j][:2]], fill=PAL.CHERNILA + (int(90 + 130 * k),), width=w)
    for idx in sorted(range(len(proj)), key=lambda i: depths[i]):
        x, y, dz = proj[idx]
        k = (dz - dmin) / span
        r = (12 + 14 * k) * C.SS
        d.ellipse([x - r, y - r, x + r, y + r], outline=PAL.CHERNILA + (int(170 + 70 * k),),
                  width=max(1, int((1.6 + 1.4 * k) * C.SS)), fill=PAL.BUMAGA + (int(190 + 60 * k),))


def _hex_grid(rect, cols, rows, s):
    """соты: центры шестиугольников (плоская «крыша»), вершины дедуплицируются — рёбра настоящие
    (не треугольная сетка!)."""
    x0, y0, x1, y1 = rect
    dx, dy = 1.5 * s, math.sqrt(3) * s
    idx_of = {}; pts = []; edges = set()

    def idx(x, y):
        key = (round(x, 1), round(y, 1))
        if key not in idx_of: idx_of[key] = len(pts); pts.append((x, y))
        return idx_of[key]

    i = 0
    while x0 + i * dx <= x1 + s:
        j = 0
        while y0 + j * dy + (dy / 2 if i % 2 else 0) <= y1 + s:
            cx, cy = x0 + i * dx, y0 + j * dy + (dy / 2 if i % 2 else 0)
            verts = [(cx + s * math.cos(math.radians(60 * k)), cy + s * math.sin(math.radians(60 * k))) for k in range(6)]
            ids = [idx(x, y) for x, y in verts]
            for k in range(6):
                a, b = ids[k], ids[(k + 1) % 6]
                edges.add((min(a, b), max(a, b)))
            j += 1
        i += 1
    return pts, sorted(edges)


def _grafit_layer(rect, t, li, cols, rows, s):
    """один слой сот графита (li=0 — ближний/чернила, li=2 — дальний/серее): общая сетка, сдвинутая
    и слегка наклонённая (наклон 20° — сжатие по вертикали cos20°) — ПРАВКИ-2 п.2: три слоя
    внахлёст, не сплошная плитка на весь кадр и не отдельные полосы."""
    x0, y0, x1, y1 = rect
    tilt = math.cos(math.radians(20))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pts, edges = _hex_grid(rect, cols, rows, s)
    dx = (li - 1) * 46 * C.SS + 10 * C.SS * math.sin(t * 0.2 + li * 1.3)
    dy = li * 30 * C.SS
    pts = [(cx + (x - cx) + dx, cy + (y - cy) * tilt + dy) for x, y in pts]
    return pts, edges


def _dashed(d, p0, p1, fill, width=1, dash=7, gap=6):
    x0, y0 = p0; x1, y1 = p1
    length = math.hypot(x1 - x0, y1 - y0)
    if length < 1: return
    n = max(1, int(length / (dash + gap)))
    for i in range(n):
        t0 = i * (dash + gap) / length; t1 = min(1.0, (i * (dash + gap) + dash) / length)
        d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)], fill=fill, width=width)


# ───────────────────────────────────────── наложения
def ov_akt(ov, t, dur, frame):
    n = int(ov.get("n", 1))
    full = " · ".join("АКТ %d" % i for i in range(1, 5))
    animate = ov.get("pechat", True)
    shown = _letters(full, clamp(t / 0.3)) if animate else full
    im = C.layer(); d = ImageDraw.Draw(im)
    f = PAL.font("mono", 36 * C.SS)
    x1, y = (W - SAFE_X) * C.SS, (SAFE_Y + 36) * C.SS
    full_w = C.text_w(d, full, f, 0.04)
    d.rectangle([x1 - full_w - 16 * C.SS, y - 46 * C.SS, x1 + 12 * C.SS, y + 16 * C.SS], fill=PAL.BUMAGA + (215,))
    tw = C.tracked(d, x1, y, shown, f, PAL.CHERNILA + (255,), anchor="rs", track=0.04)
    if shown == full:
        cur = "АКТ %d" % n
        idx = full.index(cur)
        pre_w = C.text_w(d, full[:idx], f, 0.04)
        cur_w = C.text_w(d, cur, f, 0.04)
        ux0 = x1 - tw + pre_w
        d.line([(ux0, y + 8 * C.SS), (ux0 + cur_w, y + 8 * C.SS)], fill=PAL.BORDO + (255,), width=max(2, int(3 * C.SS)))
    return C.done(im)


def ov_roli(ov, t, dur, frame):
    stroki = ov.get("stroki", []); gotovo = int(ov.get("gotovo", 0))
    rx0, ry0 = W * 0.16 * C.SS, H * 0.22 * C.SS
    rowh = 86 * C.SS
    im = C.layer(); d = ImageDraw.Draw(im)
    fl = PAL.font("mono", 40 * C.SS); fr = PAL.font("serif", 36 * C.SS)
    remaining = stroki[gotovo:]
    per = dur / max(1, len(remaining)) if remaining else dur
    for i, (left, right) in enumerate(stroki):
        y = ry0 + i * rowh
        if i < gotovo:
            lf = rf = 1.0
        else:
            idx = i - gotovo
            row_frac = clamp((t - idx * per) / max(0.2, per))
            lf = clamp(row_frac * 2); rf = clamp(row_frac * 2 - 1)
        if lf <= 0: continue
        lt = _letters(str(left).upper(), lf); rt = _letters(str(right), rf)
        C.tracked(d, rx0, y, lt, fl, PAL.CHERNILA + (255,), track=0.04)
        C.tracked(d, rx0 + 420 * C.SS, y, rt, fr, PAL.CHERNILA + (255,))
    return C.done(im)


def ov_pometka(ov, t, dur, frame):
    vid = ov.get("vid", "podcherk")
    x, y = float(ov.get("x", 0.5)) * W * C.SS, float(ov.get("y", 0.5)) * H * C.SS
    wlen = float(ov.get("w", 0.2)) * W * C.SS
    prog = clamp(t / 0.4)
    im = C.layer(); d = ImageDraw.Draw(im)

    def jit(i): return math.sin(i * 1.7 + t * 40) * 2 * C.SS

    col = PAL.BORDO + (255,)
    halo = PAL.BUMAGA + (170,)
    width = max(2, int(3 * C.SS))
    halo_w = width + int(5 * C.SS)

    def line2(pts, w=width):
        d.line(pts, fill=halo, width=w + int(5 * C.SS), joint="curve")   # ореол бумаги — видно на любом фоне
        d.line(pts, fill=col, width=w, joint="curve")

    if vid == "podcherk":
        n = max(2, int(22 * prog))
        pts = [(x - wlen / 2 + wlen * prog * (i / (n - 1)), y + jit(i)) for i in range(n)]
        line2(pts)
    elif vid == "krug":
        rx, ry = wlen / 2, wlen / 2 * 0.45
        bbox = [x - rx, y - ry, x + rx, y + ry]
        d.arc(bbox, start=-90, end=-90 + 360 * prog, fill=halo, width=halo_w)
        d.arc(bbox, start=-90, end=-90 + 360 * prog, fill=col, width=width)
    elif vid == "strelka":
        n = max(2, int(18 * prog))
        pts = [(x - wlen / 2 + wlen * prog * (i / (n - 1)),
                y - wlen * 0.3 * prog * (i / (n - 1)) + jit(i)) for i in range(n)]
        line2(pts)
        if prog > 0.85:
            hx, hy = pts[-1]
            line2([(hx, hy), (hx - 10 * C.SS, hy - 4 * C.SS)])
            line2([(hx, hy), (hx - 4 * C.SS, hy - 10 * C.SS)])
    else:   # skobka
        rx = wlen / 2
        bbox = [x - rx * 0.3, y - rx, x + rx * 0.3, y + rx]
        d.arc(bbox, start=90, end=90 + 270 * prog, fill=halo, width=halo_w)
        d.arc(bbox, start=90, end=90 + 270 * prog, fill=col, width=width)
    slovo = ov.get("slovo")
    if slovo and prog >= 0.5:
        f = PAL.font("mono", 28 * C.SS)
        lx, ly = x + wlen / 2 + 14 * C.SS, y + 10 * C.SS
        tw_ = C.text_w(d, slovo, f)
        # правка 6: слово — вне окна раскадровки (ближе к свободной бумаге); нет места — без слова
        label_rect = (lx, ly - 22 * C.SS, lx + tw_, ly + 8 * C.SS)
        base_f = frame.get("base", {}) or {}
        free = True
        for rect, _ in (_okna(base_f) if base_f.get("type", "none") != "none" else []):
            rx0, ry0, rx1, ry1 = (v * C.SS for v in rect)
            if not (label_rect[2] < rx0 or label_rect[0] > rx1 or label_rect[3] < ry0 or label_rect[1] > ry1):
                free = False; break
        if free:
            C.tracked(d, lx, ly, slovo, f, PAL.CHERNILA + (255,),
                      stroke_width=max(1, int(3 * C.SS)), stroke_fill=PAL.BUMAGA + (200,))
    return C.done(im)


def ov_remarka(ov, t, dur, frame):
    text = (ov.get("text") or "").upper()
    im = C.layer(); d = ImageDraw.Draw(im)
    f = PAL.font("mono", 40 * C.SS)
    x, y = SAFE_X * C.SS, (SAFE_Y + 40) * C.SS
    prog = clamp(t / 0.9)
    shown = _letters(text, prog)
    full_w = C.text_w(d, text, f, 0.05)
    d.rectangle([x - 12 * C.SS, y - 50 * C.SS, x + full_w + 16 * C.SS, y + 16 * C.SS], fill=PAL.BUMAGA + (215,))
    C.tracked(d, x, y, shown, f, PAL.CHERNILA + (255,), track=0.05)
    if prog >= 1.0:
        tail = t - 0.9; period = 0.25
        if tail < period * 4 and int(tail / period) % 2 == 0:
            cx = x + C.text_w(d, shown, f, 0.05)
            d.line([(cx + 6 * C.SS, y - 34 * C.SS), (cx + 6 * C.SS, y + 6 * C.SS)], fill=PAL.CHERNILA + (255,), width=max(1, int(3 * C.SS)))
    return C.done(im)


def ov_chislo(ov, t, dur, frame):
    znach, ed, podpis = str(ov.get("znach", "")), ov.get("ed", ""), ov.get("podpis", "")
    im = C.layer(); d = ImageDraw.Draw(im)
    pos = ov.get("pos", "center")
    cx = (SAFE_X + 350) * C.SS if pos == "left" else (W / 2) * C.SS
    cy = (H * 0.30 + 160) * C.SS
    disp = _chislo_display(znach, t)
    f = PAL.font("mono", int(ov.get("px", 180)) * C.SS)
    C.tracked(d, cx, cy, disp, f, PAL.CHERNILA + (255,), anchor="ms", track=0.02)
    if t >= 0.6:
        w_line = C.text_w(d, disp, f, 0.02)
        d.line([(cx - w_line / 2, cy + 14 * C.SS), (cx + w_line / 2, cy + 14 * C.SS)], fill=PAL.BORDO + (255,), width=max(2, int(4 * C.SS)))
    if ed:
        fe = PAL.font("mono", 64 * C.SS)
        C.tracked(d, cx, cy + 70 * C.SS, ed, fe, PAL.CHERNILA + (255,), anchor="ms", track=0.02)
    if podpis:
        fp = PAL.font("serif", 36 * C.SS)
        C.tracked(d, cx, cy + 130 * C.SS, podpis, fp, PAL.CHERNILA + (255,), anchor="ms")
    return C.done(im)


# ПРАВКИ-2 п.3: расположение узлов схемы — по координатам из раскадровки (x,y доли); по умолчанию
# (когда раскадровка коорд. не даёт) — ВВС сверху по центру, Texas A&M и Rice по бокам ниже,
# Materials Today ниже, три выхода (гиперзвук · спутники · броня) внизу в ряд.
_SHEMA_POZ_PO_UMOLCHANIYU = (
    (("ввс",), (0.5, 0.18)),
    (("texas a&m", "texas a & m", "техас"), (0.24, 0.46)),
    (("rice", "райс"), (0.76, 0.46)),
    (("materials today",), (0.5, 0.64)),
    (("гиперзвук",), (0.22, 0.86)),
    (("спутник",), (0.5, 0.86)),
    (("брон",), (0.78, 0.86)),
)


def _shema_poz_po_umolchaniyu(text):
    t = (text or "").strip().lower()
    for klyuchi, poz in _SHEMA_POZ_PO_UMOLCHANIYU:
        if any(k in t for k in klyuchi):
            return poz
    return (0.5, 0.5)


def ov_shema(ov, t, dur, frame):
    uzly, strelki, shag = ov.get("uzly", []), ov.get("strelki", []), int(ov.get("shag", 0))
    rx0, ry0, rx1, ry1 = W * 0.10 * C.SS, H * 0.16 * C.SS, W * 0.90 * C.SS, H * 0.84 * C.SS
    pos = {}
    for u in uzly:
        dx, dy = _shema_poz_po_umolchaniyu(u.get("text", ""))
        pos[u["id"]] = (rx0 + (rx1 - rx0) * float(u.get("x", dx)), ry0 + (ry1 - ry0) * float(u.get("y", dy)))
    im = C.layer(); d = ImageDraw.Draw(im)
    remaining = strelki[shag:]
    per = dur / max(1, len(remaining)) if remaining else dur
    for i, arr in enumerate(strelki):
        a, b = arr[0], arr[1]; label = arr[2] if len(arr) > 2 else None
        if a not in pos or b not in pos: continue
        xa, ya = pos[a]; xb, yb = pos[b]
        if i < shag: frac = 1.0
        else:
            idx = i - shag
            frac = clamp((t - idx * per) / max(0.2, min(0.5, per)))
        if frac <= 0: continue
        xe, ye = xa + (xb - xa) * frac, ya + (yb - ya) * frac
        d.line([(xa, ya), (xe, ye)], fill=PAL.BORDO + (255,), width=max(1, int(5 * C.SS)))   # ПРАВКИ-2 п.3: заметнее — 5px
        if frac >= 0.98:
            ang = math.atan2(yb - ya, xb - xa); hl = 16 * C.SS   # наконечник 16 px
            d.line([(xb, yb), (xb - hl * math.cos(ang - 0.4), yb - hl * math.sin(ang - 0.4))], fill=PAL.BORDO + (255,), width=max(1, int(5 * C.SS)))
            d.line([(xb, yb), (xb - hl * math.cos(ang + 0.4), yb - hl * math.sin(ang + 0.4))], fill=PAL.BORDO + (255,), width=max(1, int(5 * C.SS)))
            if label:
                fl = PAL.font("mono", 30 * C.SS)   # подпись стрелки кеглем 30, над серединой
                C.tracked(d, (xa + xb) / 2, (ya + yb) / 2 - 12 * C.SS, label, fl, PAL.SERYY_PODPIS + (255,), anchor="ms")
    fN = PAL.font("mono", int(ov.get("px", 44)) * C.SS)   # кегль узлов ≥44
    for u in uzly:
        x, y = pos[u["id"]]
        text = u.get("text", "")
        tw_ = C.text_w(d, text, fN, 0.02)
        otstup = 14 * C.SS   # ПРАВКИ-2 п.3: внутренний отступ рамки 14 px
        bw = max(300 * C.SS, tw_ + 2 * otstup)
        bh = int(ov.get("px", 44)) * C.SS * 1.2 + 2 * otstup
        d.rectangle([x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2], outline=PAL.CHERNILA + (255,), width=max(1, int(2 * C.SS)), fill=PAL.BUMAGA + (235,))
        C.tracked(d, x, y + 14 * C.SS, text, fN, PAL.CHERNILA + (255,), anchor="ms", track=0.02)
    return C.done(im)


# ── карта: geojson Natural Earth 1:110m, упрощённый (dannye/)
_GEO = {}
BBOX = {"mir": (-170, -58, 185, 82), "usa": (-125, 24, -66, 50), "texas": (-107, 25, -93, 37)}


def _load_geo(name):
    if name not in _GEO:
        fn = "admin0_110m.geojson" if name == "admin0" else "admin1_110m_usa.geojson"
        _GEO[name] = json.load(open(os.path.join(HERE, "dannye", fn), encoding="utf-8"))
    return _GEO[name]


def _proj(lon, lat, bbox, w, h, pad):
    lon0, lat0, lon1, lat1 = bbox
    x = pad + (lon - lon0) / (lon1 - lon0) * (w - 2 * pad)
    y = pad + (lat1 - lat) / (lat1 - lat0) * (h - 2 * pad)
    return x, y


def _rings(geom):
    if not geom: return []
    t, coords = geom.get("type"), geom.get("coordinates") or []
    if t == "Polygon": return [coords[0]] if coords else []
    if t == "MultiPolygon": return [poly[0] for poly in coords if poly]
    return []


_HATCH = None
# правка 2: внутри выделенного штата/страны — какое имя региона считать «выделенным» (штрихуется)
VYDELENO = {"texas": "Texas", "usa": "Texas"}


def _hatch(w, h):
    """штриховка 45°, шаг 14px, линия 1px, прозрачность 0,35 (правка 2)."""
    global _HATCH
    if _HATCH is None or _HATCH.size != (w, h):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        step = int(14 * C.SS); col = PAL.CHERNILA + (89,)
        for off in range(-h, w, step):
            d.line([(off, 0), (off + h, h)], fill=col, width=max(1, int(1 * C.SS)))
        _HATCH = im
    return _HATCH


def _meridiany(w, h, bbox, pad):
    """правка 2: карта без «пустых» углов — тонкая сетка меридианов/параллелей по всему кадру."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = PAL.CHERNILA + (26,); wd = max(1, int(1 * C.SS))
    lon0, lat0, lon1, lat1 = bbox
    shag_lon = 10 if (lon1 - lon0) > 40 else 2
    shag_lat = 10 if (lat1 - lat0) > 40 else 2
    lon = shag_lon * (int(lon0 / shag_lon) - 1)
    while lon <= lon1 + shag_lon:
        x, _ = _proj(lon, lat0, bbox, w, h, pad)
        if -pad <= x <= w + pad: d.line([(x, 0), (x, h)], fill=col, width=wd)
        lon += shag_lon
    lat = shag_lat * (int(lat0 / shag_lat) - 1)
    while lat <= lat1 + shag_lat:
        _, y = _proj(lon0, lat, bbox, w, h, pad)
        if -pad <= y <= h + pad: d.line([(0, y), (w, y)], fill=col, width=wd)
        lat += shag_lat
    return im


_MAP_BASE = {}


def _map_base(ramka):
    if ramka not in _MAP_BASE:
        w, h = W * C.SS, H * C.SS
        feats = _load_geo("admin0")["features"] if ramka == "mir" else _load_geo("admin1")["features"]
        bbox = BBOX.get(ramka, BBOX["mir"]); pad = int(60 * C.SS)
        vydeleno = VYDELENO.get(ramka)
        grid = _meridiany(w, h, bbox, pad)
        mask = Image.new("L", (w, h), 0); dm = ImageDraw.Draw(mask)   # только выделенный регион — штрих
        outline = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(outline)
        for feat in feats:
            vyd = vydeleno is not None and feat.get("properties", {}).get("name") == vydeleno
            for ring in _rings(feat.get("geometry")):
                pts = [_proj(lon, lat, bbox, w, h, pad) for lon, lat in ring]
                if len(pts) >= 3:
                    if vyd: dm.polygon(pts, fill=255)
                    thick = max(1, int((3 if vyd else 1) * C.SS))
                    d.line(pts + [pts[0]], fill=PAL.CHERNILA + (255,), width=thick)
        hatched = Image.composite(_hatch(w, h), Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask)
        _MAP_BASE[ramka] = (Image.alpha_composite(Image.alpha_composite(grid, hatched), outline), bbox, pad)
    return _MAP_BASE[ramka]


def ov_karta(ov, t, dur, frame):
    ramka = ov.get("ramka", "mir")
    base_im, bbox, pad = _map_base(ramka)
    im = base_im.copy(); d = ImageDraw.Draw(im)
    w, h = im.size
    f = PAL.font("mono", 36 * C.SS)   # правка 2: имя места кеглем 36
    for tc in ov.get("tochki", []):
        x, y = _proj(float(tc["lon"]), float(tc["lat"]), bbox, w, h, pad)
        ring_t = clamp(t / 1.0)
        if tc.get("kolco", True):
            r = 8 * C.SS + ring_t * 34 * C.SS
            a = int(200 * (1 - ring_t) + 40)
            d.ellipse([x - r, y - r, x + r, y + r], outline=PAL.BORDO + (a,), width=max(1, int(3 * C.SS)))
        d.ellipse([x - 5 * C.SS, y - 5 * C.SS, x + 5 * C.SS, y + 5 * C.SS], fill=PAL.BORDO + (255,))   # кружок 10px
        name = tc.get("name", "")
        if name:
            C.tracked(d, x + 14 * C.SS, y - 10 * C.SS, name, f, PAL.CHERNILA + (255,))
    return C.done(im)


def ov_shkala_mks(ov, t, dur, frame):
    """правка 5: реальные метки съёмки — {"t_mks":N,"maks":170,"delenia":[0,8,28,50,170]}; линейка
    на 36px ниже подписи окна, окно «srednee» при этом приподнято (render_base)."""
    t_mks = float(ov.get("t_mks", 0.0))
    maks = float(ov.get("maks", 170))
    delenia = ov.get("delenia", [0, 8, 28, 50, 170])
    base = frame.get("base", {}) or {}
    okna = _okna(base, SHKALA_LIFT)
    y_win1 = max(r[3] for r, _ in okna) * C.SS
    cap = frame.get("caption") or base.get("podpis")
    y_cap = y_win1 + 44 * C.SS if cap else y_win1 + 10 * C.SS
    # «36px ниже подписи» — от подписи до верхней строки линейки (та сидит на 40px выше линии y)
    y = y_cap + 34 * C.SS + 36 * C.SS + 40 * C.SS
    im = C.layer(); d = ImageDraw.Draw(im)
    x0, x1 = (SAFE_X + 60) * C.SS, (W - SAFE_X - 60) * C.SS
    d.line([(x0, y), (x1, y)], fill=PAL.CHERNILA + (255,), width=max(1, int(2 * C.SS)))
    f = PAL.font("mono", 28 * C.SS)

    def fmt(v): return str(int(v)) if float(v).is_integer() else str(v)

    for v in delenia:
        px = x0 + (x1 - x0) * (float(v) / maks if maks else 0.0)
        d.line([(px, y - 10 * C.SS), (px, y + 10 * C.SS)], fill=PAL.CHERNILA + (255,), width=max(1, int(2 * C.SS)))
        C.tracked(d, px, y + 40 * C.SS, fmt(v), f, PAL.CHERNILA + (255,), anchor="ms")
    label = " · ".join(fmt(v) for v in delenia) + " мкс"
    C.tracked(d, (x0 + x1) / 2, y - 40 * C.SS, label, f, PAL.SERYY_PODPIS + (255,), anchor="ms")
    bx = x0 + (x1 - x0) * _shkala_pos(t_mks, maks)
    d.ellipse([bx - 10 * C.SS, y - 10 * C.SS, bx + 10 * C.SS, y + 10 * C.SS], fill=PAL.BORDO + (255,))
    return C.done(im)


def ov_reshetka(ov, t, dur, frame):
    """ПРАВКИ-2 п.2: «almaz» — изометрическая решётка алмаза, вписанная в рект так, чтобы занимать
    ≥55 % высоты кадра (раньше — ~15 %, см. _iso), атомы крупнее/темнее у ближнего плана; «grafit» —
    три слоя сот ВНАХЛЁСТ в лёгкой перспективе (наклон 20°, сдвиг между слоями, ближний — чернила,
    дальние — серее, между слоями пунктир) — не сплошная плитка на весь кадр; «perehod» — те же узлы
    алмаза плавно (по faza) переезжают в позиции БЛИЖНЕГО слоя сот (не «клубок» в общий центр),
    дрожание ±3 px, связи пересчитываются по ходу движения."""
    vid = ov.get("vid", "almaz")
    faza = clamp(float(ov.get("faza", 0.0)))
    sprava = (frame.get("base", {}).get("okno") == "srednee")   # окно занято — решётка справа
    rect = ((W * 0.53 * C.SS, H * 0.18 * C.SS, W * 0.97 * C.SS, H * 0.80 * C.SS) if sprava
            else (W * 0.5 * C.SS - 436 * C.SS, H * 0.5 * C.SS - 336 * C.SS, W * 0.5 * C.SS + 436 * C.SS, H * 0.5 * C.SS + 336 * C.SS))
    im = C.layer(); d = ImageDraw.Draw(im)
    s_hex = _cell(rect, 6, 7) * 0.95
    if vid == "almaz":
        _draw_iso(d, _DIAMOND_ATOMS, _DIAMOND_EDGES, rect)
    elif vid == "grafit":
        layers = {}
        for li in (2, 1, 0):   # дальний → ближний, чтобы ближний слой лёг поверх остальных
            pts, edges = _grafit_layer(rect, t, li, 6, 7, s_hex)
            _draw_lattice(d, pts, edges, 1.0 - 0.32 * li)   # ближний (li=0) — чернила, дальние серее
            layers[li] = pts
        for li in (1, 2):
            a_pts, b_pts = layers[li - 1], layers[li]
            for idx in range(0, len(a_pts), 3):
                _dashed(d, a_pts[idx], b_pts[idx], PAL.CHERNILA + (70,), width=max(1, int(1 * C.SS)))
    else:   # perehod: узлы алмаза — в позиции ближнего слоя сот (не общий «клубок»)
        dia = [_iso(a, rect)[:2] for a in _DIAMOND_ATOMS]
        blizhniy, _ = _grafit_layer(rect, t, 0, 6, 7, s_hex)
        n = min(len(dia), len(blizhniy))
        pts = []
        for i in range(n):
            xa, ya = dia[i]; xb, yb = blizhniy[i]
            jx = 3 * C.SS * math.sin(faza * math.pi) * math.sin(i * 1.3 + t * 3)
            jy = 3 * C.SS * math.sin(faza * math.pi) * math.cos(i * 1.7 + t * 3)
            pts.append((xa + (xb - xa) * faza + jx, ya + (yb - ya) * faza + jy))
        edges = _edges_near(pts, s_hex * 0.7)   # связи по текущим расстояниям — пересчитываются по ходу
        _draw_lattice(d, pts, edges, 1.0)
    return C.done(im)


def ov_citata(ov, t, dur, frame):
    text, kto, dolzhnost = ov.get("text", ""), ov.get("kto", ""), ov.get("dolzhnost", "")
    ot = clamp(float(ov.get("ot", 0.0)))
    prog = ot + (1.0 - ot) * clamp(t / max(0.1, 0.8 * dur))
    full = "«%s»" % text
    shown = _words_upto(full, prog)
    im = C.layer(); d = ImageDraw.Draw(im)
    f = PAL.font("serif", 56 * C.SS)
    lines = _wrap(shown, f, d, (W - 260) * C.SS)
    y0 = H * 0.60 * C.SS
    max_w = max([C.text_w(d, ln, f) for ln in lines], default=0)
    lx = W / 2 * C.SS - max_w / 2 - 34 * C.SS
    d.line([(lx, y0 - 46 * C.SS), (lx, y0 + max(0, len(lines) - 1) * 64 * C.SS + 18 * C.SS)],
           fill=PAL.BORDO + (255,), width=max(2, int(3 * C.SS)))
    for i, ln in enumerate(lines):
        C.tracked(d, W / 2 * C.SS, y0 + i * 64 * C.SS, ln, f, PAL.CHERNILA + (255,), anchor="ms")
    if prog >= 0.999:
        fk = PAL.font("mono", 32 * C.SS)
        podp = " — ".join(x for x in (kto, dolzhnost) if x)
        C.tracked(d, W / 2 * C.SS, y0 + len(lines) * 64 * C.SS + 40 * C.SS, podp, fk, PAL.SERYY_PODPIS + (255,), anchor="ms")
    return C.done(im)


def ov_oblozhka(ov, t, dur, frame):
    zagolovok = (ov.get("zagolovok") or "").lower()
    nomer = ov.get("nomer", "")
    im = C.layer(); d = ImageDraw.Draw(im)
    tw, th = 560 * C.SS, 360 * C.SS
    thumb = _window_image(frame.get("base", {}) or {"type": "none"}, t, dur, tw, th).convert("RGBA")
    thumb = thumb.rotate(-3, expand=True, resample=Image.BICUBIC)
    shadow, pad = C.shadow_box(thumb.size, blur=int(14 * C.SS), a=120)
    px, py = W * C.SS - thumb.size[0] - 140 * C.SS, H * C.SS * 0.16
    im.paste(shadow, (int(px - pad + 10 * C.SS), int(py - pad + 14 * C.SS)), shadow)
    im.paste(thumb, (int(px), int(py)), thumb)
    bx, by, br = px + thumb.size[0] / 2, py, 8 * C.SS
    d.ellipse([bx - br + 4 * C.SS, by - br + 4 * C.SS, bx + br + 4 * C.SS, by + br + 4 * C.SS], fill=(0, 0, 0, 110))
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=PAL.BORDO + (255,))
    fn = PAL.font("mono", 36 * C.SS)
    C.tracked(d, SAFE_X * C.SS, H * 0.30 * C.SS, nomer, fn, PAL.SERYY_PODPIS + (255,), track=0.05)
    ff = PAL.font("serif", 140 * C.SS)
    lines = _wrap(zagolovok, ff, d, W * 0.58 * C.SS)
    y0 = H * 0.42 * C.SS; w_ = 0
    for i, ln in enumerate(lines):
        w_ = C.tracked(d, SAFE_X * C.SS, y0 + i * 150 * C.SS, ln, ff, PAL.CHERNILA + (255,))
    uy = y0 + max(0, len(lines) - 1) * 150 * C.SS + 20 * C.SS
    d.line([(SAFE_X * C.SS, uy), (SAFE_X * C.SS + min(600 * C.SS, w_), uy)], fill=PAL.BORDO + (255,), width=max(2, int(5 * C.SS)))
    return C.done(im)


def ov_prizyv(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    l1 = "ЧТО ВЫ ДУМАЕТЕ? НАПИШИТЕ В КОММЕНТАРИЯХ"
    l2 = "ПОДПИШИТЕСЬ — МЫ ПОКАЖЕМ, КТО ПИШЕТ СЛЕДУЮЩИЕ"
    prog = clamp(t / 1.6)
    shown1 = _letters(l1, clamp(prog * 2)); shown2 = _letters(l2, clamp(prog * 2 - 1))
    f = PAL.font("mono", 72 * C.SS); f2 = PAL.font("mono", 44 * C.SS)
    y0 = H * 0.5 * C.SS
    C.tracked(d, W / 2 * C.SS, y0, shown1, f, PAL.CHERNILA + (255,), anchor="ms", track=0.02)
    if shown1 == l1:
        w1 = C.text_w(d, l1, f, 0.02)
        d.line([(W / 2 * C.SS - w1 / 2, y0 + 16 * C.SS), (W / 2 * C.SS + w1 / 2, y0 + 16 * C.SS)], fill=PAL.BORDO + (255,), width=max(2, int(4 * C.SS)))
    C.tracked(d, W / 2 * C.SS, y0 + 90 * C.SS, shown2, f2, PAL.CHERNILA + (255,), anchor="ms", track=0.02)
    return C.done(im)


def ov_titry(ov, t, dur, frame):
    stroki = ov.get("stroki", [])
    f = PAL.font("mono", 40 * C.SS)
    im = C.layer(); d = ImageDraw.Draw(im)
    speed = 46 * C.SS
    start_y = H * C.SS + 20 * C.SS
    y = start_y - speed * t
    for i, s in enumerate(stroki):
        yy = y + i * 70 * C.SS
        if -80 * C.SS < yy < (H + 80) * C.SS:
            C.tracked(d, W / 2 * C.SS, yy, str(s), f, PAL.CHERNILA + (255,), anchor="ms")
    if t > dur - 2.0:
        k = clamp((t - (dur - 2.0)) / 2.0)
        d.rectangle([0, 0, W * C.SS, H * C.SS], fill=PAL.CHERNILA + (int(255 * k),))
    return C.done(im)


# ───────────────────────────────────────── pushka_shema: чертёж пушки чернилами, камера едет вдоль
# БРИФ-ПУШКА-СХЕМА.md: двухступенчатая легкогазовая пушка в разрезе; «vse» — длинный чертёж
# (≈1,6 ширины кадра), камера едет слева направо за время плана; fragment — наезд камеры на часть
# (зум на объект: вертикаль масштабируется тем же коэффициентом, что и горизонталь — настоящий наезд,
# не растяжение). Части слева направо: заряд → поршень/насосная труба с газом → конус с мембраной →
# ствол → вакуумная камера с мишенью и окошками. Бордо — только для движущегося (вспышка/фронт/снаряд).
_PUSHKA_L = W * 1.6   # общая длина чертежа в «объект-px при зуме=1» (брифа: ширина ≈1,6 ширины кадра)
_PUSHKA_SEG = {   # физические границы частей (доли _PUSHKA_L)
    "zaryad": (0.00 * _PUSHKA_L, 0.16 * _PUSHKA_L),
    "truba": (0.16 * _PUSHKA_L, 0.54 * _PUSHKA_L),
    "konus": (0.54 * _PUSHKA_L, 0.60 * _PUSHKA_L),
    "stvol": (0.60 * _PUSHKA_L, 0.86 * _PUSHKA_L),
    "mishen": (0.86 * _PUSHKA_L, 1.00 * _PUSHKA_L),
}
_PUSHKA_VIEW = {   # окна наезда камеры по fragment (брифа: "vse"|"zaryad"|"porshen"|"gaz"|"stvol"|"mishen")
    "zaryad": (0.00 * _PUSHKA_L, 0.20 * _PUSHKA_L),
    "porshen": (0.14 * _PUSHKA_L, 0.40 * _PUSHKA_L),
    "gaz": (0.36 * _PUSHKA_L, 0.58 * _PUSHKA_L),
    "stvol": (0.56 * _PUSHKA_L, 0.90 * _PUSHKA_L),
    "mishen": (0.82 * _PUSHKA_L, 1.00 * _PUSHKA_L),
}
_PUSHKA_PROFIL = [   # (x px, радиус px) — контур корпуса, кусочно-линейно между точками
    (0.00 * _PUSHKA_L, 130), (0.16 * _PUSHKA_L, 96), (0.165 * _PUSHKA_L, 84),
    (0.54 * _PUSHKA_L, 84), (0.545 * _PUSHKA_L, 36), (0.60 * _PUSHKA_L, 28),
    (0.86 * _PUSHKA_L, 28),
]


def _pushka_radius(x):
    pts = _PUSHKA_PROFIL
    if x <= pts[0][0]: return pts[0][1]
    if x >= pts[-1][0]: return pts[-1][1]
    for (x0, r0), (x1, r1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            f = (x - x0) / max(1e-6, x1 - x0)
            return r0 + (r1 - r0) * f
    return pts[-1][1]


def _pushka_view(fragment, t, dur):
    """окно камеры в «объект-px при зуме=1»: (x0,x1) — видимый участок чертежа."""
    if fragment in (None, "vse"):
        vw = W   # «vse» — зум=1 (объект шире кадра в 1,6 раза), окно едет по всей длине
        x0 = clamp((t / max(0.01, dur)) * (_PUSHKA_L - vw), 0, _PUSHKA_L - vw)
        return x0, x0 + vw
    a, b = _PUSHKA_VIEW.get(fragment, (0, _PUSHKA_L))
    return a, b


def ov_pushka_shema(ov, t, dur, frame):
    """Двухступенчатая легкогазовая пушка в разрезе чернилами на бумаге (БРИФ-ПУШКА-СХЕМА.md).
    faza 0..1 — фазы выстрела: 0–0,2 статика, 0,2–0,3 вспышка заряда, 0,3–0,55 ход поршня (газ
    уплотняется к конусу), 0,55–0,65 разрыв мембраны, 0,65–0,9 снаряд летит по стволу, 0,9–1,0 удар
    в камере мишени. fragment — "vse" (камера едет вдоль) или часть (камера наезжает, не едет)."""
    faza = clamp(float(ov.get("faza", 0.0)))
    fragment = ov.get("fragment") or "vse"
    podpisi = ov.get("podpisi", True)
    v0, v1 = _pushka_view(fragment, t, dur)
    scale = W / max(1.0, v1 - v0)
    y0 = H * 0.54 * C.SS   # ось пушки — фикс. экранная точка, масштаб растёт при наезде

    def sx(x_obj): return (x_obj - v0) * scale * C.SS
    def sy(y_rel): return y0 + y_rel * scale * C.SS
    def sr(r): return r * scale * C.SS

    zx0, zx1 = _PUSHKA_SEG["zaryad"]; tr0, tr1 = _PUSHKA_SEG["truba"]
    kx0, kx1 = _PUSHKA_SEG["konus"]; st0, st1 = _PUSHKA_SEG["stvol"]; mx0, mx1 = _PUSHKA_SEG["mishen"]

    im = C.layer(); d = ImageDraw.Draw(im)
    lw = max(1, int(3 * C.SS))
    ft = PAL.font("mono", 30 * C.SS)
    C.tracked(d, SAFE_X * C.SS, (SAFE_Y + 30) * C.SS,
              "ДВУХСТУПЕНЧАТАЯ ЛЕГКОГАЗОВАЯ ПУШКА · РАЗРЕЗ", ft, PAL.CHERNILA + (255,), track=0.02)

    # ── контур корпуса (верх/низ), только видимый участок
    n = 48
    top_pts = [(sx(v0 + (v1 - v0) * i / n), sy(-_pushka_radius(clamp(v0 + (v1 - v0) * i / n, 0, _PUSHKA_L)))) for i in range(n + 1)]
    bot_pts = [(sx(v0 + (v1 - v0) * i / n), sy(_pushka_radius(clamp(v0 + (v1 - v0) * i / n, 0, _PUSHKA_L)))) for i in range(n + 1)]
    d.line(top_pts, fill=PAL.CHERNILA + (255,), width=lw, joint="curve")
    d.line(bot_pts, fill=PAL.CHERNILA + (255,), width=lw, joint="curve")

    # ── вакуумная камера: прямоугольник, мишень-плитка, 2 окошка высокоскоростных камер
    if v1 > mx0 and v0 < mx1 + 40:
        mr = 105
        bx0, by0, bx1, by1 = sx(mx0), sy(-mr), sx(mx1), sy(mr)
        d.rectangle([bx0, by0, bx1, by1], outline=PAL.CHERNILA + (255,), width=lw)
        tx = sx(mx0 + (mx1 - mx0) * 0.78)
        d.line([(tx, by0 + 6 * C.SS), (tx, by1 - 6 * C.SS)], fill=PAL.CHERNILA + (255,), width=max(lw, int(5 * C.SS)))
        for wy in (-0.5, 0.5):
            wx, wyy, wr = sx(mx0 + (mx1 - mx0) * 0.28), sy(mr * wy), sr(18)
            d.ellipse([wx - wr, wyy - wr, wx + wr, wyy + wr], outline=PAL.CHERNILA + (255,), width=lw)
        if podpisi:
            fw = PAL.font("mono", 24 * C.SS)
            C.tracked(d, sx(mx0 + (mx1 - mx0) * 0.28), sy(mr) + 34 * C.SS, "КАМЕРЫ", fw, PAL.SERYY_PODPIS + (255,), anchor="ms")

    # ── штриховка порохового заряда, 45°
    if v1 > zx0 and v0 < zx1:
        step = max(6, int(14 * scale))
        for xo in range(int(max(zx0, v0)), int(min(zx1, v1)) + step, step):
            r = _pushka_radius(xo)
            d.line([(sx(xo), sy(-r)), (sx(xo + r * 2), sy(r))], fill=PAL.CHERNILA + (110,), width=max(1, int(C.SS)))

    # ── поршень (ход вправо по faza) + газ перед ним (уплотняется) + мембрана в конусе
    piston_w = (tr1 - tr0) * 0.05
    p_prog = clamp((faza - 0.30) / 0.25)
    piston_x0 = tr0 + (tr1 - tr0 - piston_w) * p_prog * 0.92
    if v1 > tr0 and v0 < tr1:
        r_p = _pushka_radius(piston_x0)
        d.rectangle([sx(piston_x0), sy(-r_p * 0.88), sx(piston_x0 + piston_w), sy(r_p * 0.88)],
                    outline=PAL.CHERNILA + (255,), fill=PAL.BUMAGA_TEN + (255,), width=lw)
        gas_x0 = piston_x0 + piston_w if faza >= 0.30 else tr0 + 8
        if kx0 > gas_x0:
            rng = random.Random(7)
            for _ in range(14):
                xo = gas_x0 + (kx0 - gas_x0) * rng.random()
                r = _pushka_radius(xo) * 0.75
                yo = (rng.random() * 2 - 1) * r
                rr = sr(3)
                gx, gy = sx(xo), sy(yo)
                d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=PAL.CHERNILA + (170,))
    if faza < 0.55 and v1 > kx0 and v0 < kx0 + 6:
        r = _pushka_radius(kx0)
        _dashed(d, (sx(kx0), sy(-r)), (sx(kx0), sy(r)), PAL.CHERNILA + (220,), width=lw)

    # ── вспышки/фронт газа/снаряд — бордо, только движущееся (брифа)
    def vspyshka(cx_obj, k):
        if k <= 0: return
        r = sr(26) * (0.6 + 0.6 * math.sin(k * math.pi))
        a = int(220 * math.sin(k * math.pi))
        px, py = sx(cx_obj), sy(0)
        d.ellipse([px - r, py - r, px + r, py + r], outline=PAL.BORDO + (max(0, a),), width=max(1, int(4 * C.SS)))

    if 0.20 <= faza <= 0.30:
        vspyshka((zx0 + zx1) / 2, clamp((faza - 0.20) / 0.10))
    if 0.55 <= faza <= 0.65:
        fr = clamp((faza - 0.55) / 0.10)
        vspyshka(kx0 + (kx1 - kx0) * 0.5, fr)
        r = _pushka_radius(kx1)
        d.line([(sx(kx1), sy(-r * fr)), (sx(kx1), sy(r * fr))], fill=PAL.BORDO + (int(200 * fr),), width=max(lw, int(6 * C.SS)))
    if 0.65 <= faza <= 0.90:
        sprog = clamp((faza - 0.65) / 0.25)
        snx = st0 + (st1 - st0) * sprog
        r = sr(10)
        px, py = sx(snx), sy(0)
        d.ellipse([px - r, py - r, px + r, py + r], fill=PAL.BORDO + (255,))
        tail = sr(34)
        d.line([(px - tail, py), (px - r, py)], fill=PAL.BORDO + (200,), width=max(1, int(3 * C.SS)))
    if faza >= 0.90:
        vspyshka((mx0 + mx1) / 2, clamp((faza - 0.90) / 0.10))

    # ── подписи частей — машинопись кегль 30, короткая выноска к стенке корпуса (поля 96/54)
    if podpisi:
        fl = PAL.font("mono", 30 * C.SS)

        def podpis(cx, text, above):
            if cx < v0 - 20 or cx > v1 + 20: return
            r = _pushka_radius(clamp(cx, 0, _PUSHKA_L))
            px = sx(cx)
            wall = sy(-r) if above else sy(r)
            ty = wall + (-48 * C.SS if above else 48 * C.SS)
            d.line([(px, wall), (px, ty + (10 * C.SS if above else -10 * C.SS))],
                   fill=PAL.CHERNILA + (170,), width=max(1, int(C.SS)))
            C.tracked(d, px, ty, text, fl, PAL.CHERNILA + (255,), anchor="ms", track=0.02)

        podpis((zx0 + zx1) / 2, "КАМЕРА СГОРАНИЯ", True)
        podpis(piston_x0 + piston_w / 2, "ПОРШЕНЬ", False)
        podpis((tr0 + tr1) / 2, "НАСОСНАЯ ТРУБА, ЛЁГКИЙ ГАЗ", True)
        podpis((kx0 + kx1) / 2, "ПЕРЕХОДНЫЙ КОНУС", False)
        podpis((st0 + st1) / 2, "СТВОЛ", True)
        podpis((mx0 + mx1) / 2, "ВАКУУМНАЯ КАМЕРА", False)
    return C.done(im)


OVERLAY = {
    "akt": ov_akt, "roli": ov_roli, "pometka": ov_pometka, "remarka": ov_remarka, "chislo": ov_chislo,
    "shema": ov_shema, "karta": ov_karta, "shkala_mks": ov_shkala_mks, "reshetka": ov_reshetka,
    "citata": ov_citata, "oblozhka": ov_oblozhka, "prizyv": ov_prizyv, "titry": ov_titry,
    "pushka_shema": ov_pushka_shema,
}
