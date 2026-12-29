#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (движок по образцу F011) — ГЕНЕРИК-ДВИЖОК раскадровки (26.12.2026).
Читает f011/raskadrovka.json: список кадров {id, block, n, t0, t1, base, overlays, sfx, note} —
секунды ОТНОСИТЕЛЬНО дорожки voice.wav. Каждый кадр = база (видео/фото/сплит/три окна/тёмный) +
список наложений со своим at/until. Низкоуровневые кирпичи — из общей библиотеки engine/ (core.py,
karta.py, fx.py — те же, что у f005/f004) и из f011/ikon.py. Формат целиком описан в sborka/ДВИЖОК.md.
Звуки — f011/zvuk.py. Гейты — f011/gates.py (вызываются из render.py ДО рендера)."""
import os, sys, math, json, glob, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(HERE, "engine"))
import core as C
import karta as K
import fx
import ikon as I
import zvuk
from core import W, H, SS

def _apath_f011(name):
    """core.apath ищет foto/video/dokumenty (конвенция f004/f005) — у нас clips/foto/scans; доращиваем список"""
    for sub in ("", "clips", "foto", "scans", "foto_sbor", "video", "dokumenty"):
        p = os.path.join(C.ARCHIV, sub, name)
        if os.path.exists(p): return p
    return os.path.join(C.ARCHIV, name)
C.apath = _apath_f011

SAFE_X, SAFE_Y = 96, 54
BLUE = (58, 118, 196)   # голос НТВ (ov_voice_diagram color="blue") — больше нигде не красить этим
CAP_Y = H - 230            # полоса подписи хроники/фото — выше полосы диаграммы с запасом (не пересекаются, ГЕЙТЫ п.4)
VOICE_Y = H - 60           # полоса диаграммы голоса — отдельно, ниже подписи
ARCHIV = os.environ["KINO_ARCHIV"]
FPS = 25

def apath(*p): return os.path.join(ARCHIV, *p)

# ───────────────────────────────────────── раскадровка: загрузка
def load(path=None):
    path = path or os.path.join(HERE, "raskadrovka.json")
    return sorted(json.load(open(path, encoding="utf-8")), key=lambda f: f["t0"])

def block_frames(frames, block):
    return [f for f in frames if int(f["block"]) == int(block)]

# ───────────────────────────────────────── источники фото (sources.tsv): файл → кто/что, год, сайт, ссылка, реплики
_SRC = None
def sources():
    global _SRC
    if _SRC is None:
        _SRC = {}
        p = os.path.join(HERE, "sources.tsv")
        if os.path.exists(p):
            for ln in open(p, encoding="utf-8"):
                c = ln.rstrip("\n").split("\t")
                if len(c) >= 4:
                    _SRC[c[0]] = {"who": c[1], "year": c[2], "site": c[3], "url": c[4] if len(c) > 4 else "", "repliki": c[5] if len(c) > 5 else ""}
    return _SRC

def auto_caption(file):
    """координатор 28.12: НИКОГДА не показывать техническое имя файла как подпись — если записи в
    sources.tsv нет, или поле «кто/что» пусто/само похоже на имя файла, подписи не будет вовсе
    (ov_caption ниже отменяет весь оверлей, если auto_caption вернула None)."""
    s = sources().get(os.path.basename(file))
    if not s or not s.get("who") or s["who"].strip() == os.path.splitext(os.path.basename(file))[0]:
        return None
    return "%s · %s · %s" % (s["who"], s["year"], s["site"])
# ───────────────────────────────────────── голоса подлинные (golosa.json) — по номеру реплики n
def timing_entries():
    """f011/voice/timing.json: либо плоский список реплик, либо {"words_source":..., "entries":[...]} — отдаём список"""
    d = json.load(open(os.path.join(HERE, "voice", "timing.json"), encoding="utf-8"))
    return d["entries"] if isinstance(d, dict) else d

_GOL = None
def golosa():
    global _GOL
    if _GOL is None:
        p = os.path.join(HERE, "golosa.json")
        _GOL = {g["replika"]: g for g in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else {}
    return _GOL

# ───────────────────────────────────────── видео-декодер (кэш по процессу)
_VIDS = {}
def vid(file, src_start=0.0, cx=0.5, cy=0.5, zoom=1.08, size=None):
    key = (file, round(src_start, 2), round(cx, 3), round(cy, 3), round(zoom, 3), size)
    if key not in _VIDS:
        _VIDS[key] = C.Vid(file, src_start=src_start, size=size or (W, H), fps=FPS, cx=cx, cy=cy, zoom=zoom)
    return _VIDS[key]
_REWIND = {}     # (file, s, e, crop) -> список декодированных кадров (base "rewind")
_FREEZE = {}     # (file, round(t,2), crop) -> один стоп-кадр (base "split_freeze")

def close_unused(keep_files):
    """закрыть декодеры кусков, которые больше не нужны (его грабли: раннер падает без этого) —
    и отпустить буферы rewind/split_freeze того же файла (иначе декодированные кадры копятся в памяти)"""
    for key in list(_VIDS.keys()):
        if key[0] not in keep_files:
            v = _VIDS.pop(key)
            try:
                if v.p is not None: v.p.kill()
            except Exception: pass
    for key in list(_REWIND.keys()):
        if key[0] not in keep_files: _REWIND.pop(key, None)
    for key in list(_FREEZE.keys()):
        if key[0] not in keep_files: _FREEZE.pop(key, None)

CROP_BIAS = {   # угол/край с чужим логотипом — куда сместить окно и насколько увеличить, чтобы ЗОНА ЗНАКА
    # физически не попадала в кадр (его команда 27.12: зона знака 24% ширины × 14% высоты у угла, зум ×1,4;
    # «bottom» — отрезать нижние 11%, зум ×1,25). Расчёт: при зуме z видимая доля вдоль оси = 1/z, окно начинается
    # с cx*(1-1/z) (по x) / cy*(1-1/z) (по y) — отсюда cx/cy, чтобы видимый диапазон не заходил в зону знака.
    "none": (0.5, 0.42, 1.08),
    "tl": (0.87, 0.52, 1.4), "tr": (0.13, 0.52, 1.4),
    # "bl" — ТОЛЬКО угловой значок слева внизу (пример: YT_4C0b5tzLysw). Возвращено к исходным
    # значениям 28.12 — NTV_Zhivaya_Vanga переведён на отдельный режим "zoom" (центральный кроп,
    # его команда 28.12, п.1): у NTV не угловой знак, а полноширинные титр сверху и подпись снизу,
    # для которых нужен симметричный центральный зум, а не угловой сдвиг.
    "bl": (0.87, 0.48, 1.4), "br": (0.13, 0.48, 1.4),
    # "zoom" — центральный кроп (без сдвига), проверено пробой K1 28.12: даже на потолке 28%
    # нижняя плашка НТВ («КОГДА НАСТУПИТ КРАХ...») не убирается — она намного шире верхнего титра.
    # Оставлено для прочих источников, для NTV_Zhivaya_Vanga_20231008 больше НЕ используется.
    "zoom": (0.5, 0.5, 1.28),
    # "ntv" — точное пиксельное окно по его команде 28.12 (редакционный вопрос НТВ в нижней плашке —
    # блокер, убрать полностью). Вариант A: окно 1536×864, x=192,y=60 из 1920×1080 → zoom=1.25,
    # cx=0.5 (бока поровну по 192), cy=75/270=0.2778 (сверху режется 60px, снизу 156px).
    "ntv_a": (0.5, 0.2778, 1.25),
    # Вариант B (запасной, если A не добивает низ): окно 1440×810, x=240,y=70 → zoom=1.3333,
    # cx=0.5, cy=93.33/360=0.2593 (сверху 70px, снизу 200px). Потолок его слова — не больше ×1.33.
    "ntv_b": (0.5, 0.2593, 1.3333),
    # "ntv_hq" — настоящий исходник 1920×1080 подвезён 28.12 (был перекодирован в 640×360, отсюда и
    # вся история с ntv_a/ntv_b/src_top). Первая версия (1280×720,y=176,zoom=1.5) промеряна ТОЛЬКО на
    # одной секунде — на других секундах низ плашки всё равно вылезал. Промерил по пикселям на пяти
    # разных секундах (06:23, 28:45, 44:26, 46:33, 47:00, его команда 28.12): титр сверху стабильно
    # y≈95–180, плашка снизу стабильно начинается y≈865–880 — позиция в эфире фиксированная, не
    # «гуляет», но прежний крой подходил впритык. Новое окно 1200×675, x=360,y=185 → zoom=1.6, cx=0.5,
    # cy=296/648=0.4568 (сверху 185px — чуть больше запаса над титром, снизу 220px — с запасом под
    # плашку на всех пяти проверенных секундах).
    "ntv_hq": (0.5, 0.4568, 1.6),
    # "bottom" 1.25/0.42 было недостаточно — таймкод karib (PF# XD31251) остался виден на пробе
    # (его слово 27.12: «проверь, что crop реально применяется»); усилено — бюджет кропа сильнее
    # смещён вниз (cy=0.30) и увеличен зум, снимает заметно больше низа кадра
    "bottom": (0.5, 0.30, 1.4),
    # "ntv_plate" — координатор 28.12 (перепроба блока 0, п.9): окна НТВ с вшитой заставкой/плашкой
    # вопроса/титрами съёмочной группы режутся сильнее, чем обычный "ntv_hq" — верх 12%, низ 24%
    # (остаётся 64% высоты), по той же формуле cy=top/(1-1/z): z=1/0.64=1.5625, cy=0.12/0.36=0.3333.
    "ntv_plate": (0.5, 0.3333, 1.5625),
    # "half_l" — координатор 28.12 (проба 52356508024, кадр t=16с): 43:05–43:20 эфира — это СПЛИТ-ЭКРАН
    # самой передачи (она зимой слева / операция справа, правая половина — запретная «больница»), не
    # баг движка. Левая половина кадра, зум по высоте ×2 с лёгким увеличением (cx=0.25 — окно внутри
    # удвоенного по обеим осям канваса стоит так, что видна примерно левая половина оригинала).
    "half_l": (0.25, 0.5, 2.15),
    # 29.12 (режиссёр): прямая трансляция NASA 14.10.2023 — кроп внутрь кольца, вся эфирная
    # оболочка NASA за кадром.
    # 29.12: cy 0.47 — низ значка LIVE у верхнего края был виден до наезда.
    "nasa_ring": (0.863, 0.47, 1.9),
}

# та же пара top/bottom-долей, но для ФОТО (стоп-кадров) — там нет Vid/cover-зума, кроп делается
# прямо из PIL-изображения перед motion_img (координатор 28.12, п.9: лого «ЖИВАЯ ВАНГА» и плашка
# остаются на стоп-кадрах YT_P0lVzwv4L1c_*.jpg — им тоже нужен верх+низ крой, тот же ключ "crop").
PHOTO_CROP = {"none": (0.0, 0.0), "ntv_plate": (0.12, 0.24)}

PHOTO_CROP["ntv_plate"] = (0.16, 0.22)   # проба 52340764864: 12/24 не добило верх («ЖИВАЯ В…» ещё виден
# на YT_P0lVzwv4L1c_*.jpg) — те же доли, что уже проверены на _NTV_STILL_RE (16/20), чуть больше снизу

# ЭФИР 28.12 (п.9): окна НТВ, где по NTV_KADRY.tsv заставка/плашка/титры — приблизительные секунды
# (буфер ±5-10с вокруг наблюдённой точки, как и NTV_DANGER_WINDOWS ниже по тому же принципу)
NTV_PLATE_WINDOWS = [
    (855.0, 868.0, "заставка «ЖИВАЯ ВАНГА» (14:21)"),
    (2298.0, 2314.0, "заставка «ЖИВАЯ ВАНГА» (38:26)"),
    (2865.0, 2884.0, "титры съёмочной группы (47:55-47:58)"),
]

# ЭФИР 28.12 (координатор, проба 52356508024, п.1): 43:05-43:20 эфира — сплит-экран САМОЙ передачи
# (она слева/операция справа) — окно НТВ в этом диапазоне обязано идти с crop="half_l" (иначе видна
# запретная правая половина «больница»); иначе — предупреждение.
NTV_HALF_WINDOWS = [(2585.0, 2600.0, "сплит-экран передачи (43:05-43:20) — нужен crop=half_l")]

# координатор 28.12 (п.2): окна НТВ РАНЬШЕ 00:40 эфира запрещены совсем — это заставка/титры
# программы «Новые русские сенсации» (франшиза НТВ), не содержание интервью.
NTV_MIN_START = 40.0
# координатор 28.12 (п.3): запись НТВ длится ровно до 48:02 — дальше начинается чужой материал
# (промо следующего выпуска и т.п.), разрешённый диапазон окна — 00:40-48:02.
NTV_MAX_END = 2882.0

def motion_img(im_or_fn, t, dur, motion, cx0, cy0):
    """Ken Burns по типу движения. im_or_fn — PIL.Image (фото) или callable(tt)->PIL.Image (кадр видео)."""
    dur = max(dur, 0.3)
    rate = {"zoom_in": 0.26, "zoom_out": 0.26, "still_zoom": 0.12, "push": 0.38}.get(motion, 0.16)
    if callable(im_or_fn):
        if motion in ("pan_l", "pan_r"):
            return im_or_fn(t)
        img = im_or_fn(t)
        if motion == "shake":   # резкая ручная тряска (рекомендация НЕХВАТАЕТ-В-ДВИЖКЕ.md §4)
            amp = 11; dx = int(amp * math.sin(t * 9.0) + amp * 0.5 * math.sin(t * 5.3 + 1))
            dy = int(amp * math.cos(t * 7.0) + amp * 0.4 * math.sin(t * 6.1 + 2))
            w, h = img.size; s = 1.045; nw, nh = int(w * s), int(h * s)
            big = img.resize((nw, nh), Image.LANCZOS)
            x0 = max(0, min(nw - w, (nw - w) // 2 + dx)); y0 = max(0, min(nh - h, (nh - h) // 2 + dy))
            return big.crop((x0, y0, x0 + w, y0 + h))
        frac = t / dur if motion != "zoom_out" else (dur - t) / dur
        s = 1.0 + 0.05 * frac
        if s > 1.001:
            w, h = img.size; nw, nh = int(w * s), int(h * s)
            img = img.resize((nw, nh), Image.LANCZOS)
            x0, y0 = (nw - w) // 2, (nh - h) // 2
            img = img.crop((x0, y0, x0 + w, y0 + h))
        return img
    im = im_or_fn
    if motion in ("pan_l", "pan_r"):
        frac = C.clamp(t / dur)
        cx = (0.74 - 0.48 * frac) if motion == "pan_l" else (0.26 + 0.48 * frac)
        return C.kb(im, dur, zoom=0.20 / dur, cx=cx, cy=cy0)
    if motion == "shake":
        cx = cx0 + 0.016 * math.sin(t * 9.0) + 0.008 * math.sin(t * 5.3 + 1)
        cy = cy0 + 0.016 * math.cos(t * 7.0) + 0.008 * math.sin(t * 6.1 + 2)
        return C.kb(im, t, zoom=0.16 / dur, cx=C.clamp(cx, 0.15, 0.85), cy=C.clamp(cy, 0.15, 0.85))
    tt = (dur - t) if motion == "zoom_out" else t
    return C.kb(im, tt, zoom=rate / dur, cx=cx0, cy=cy0)

def draw_frame_border(img, label=None, frame=None):
    """рамка с подписью источника для чужого видео (ГЕЙТЫ п.12) — 26px, один раз внизу слева; если на
    кадре есть plashka (она тоже внизу слева), подпись уходит вправо-вниз, чтобы не наезжать (его
    команда 27.12, п.6)."""
    im = img.convert("RGB").copy(); d = ImageDraw.Draw(im)
    d.rectangle([SAFE_X - 30, SAFE_Y - 20, W - SAFE_X + 30, H - SAFE_Y + 20], outline=(236, 236, 240), width=3)
    if label:
        has_plashka = any(o.get("type") == "plashka" for o in (frame.get("overlays", []) if frame else []))
        x, anchor = (W - SAFE_X - 10, "rs") if has_plashka else (SAFE_X - 10, "ls")
        lay = C.text_layer([label.upper()], "head_l", 26, C.GREY, x, H - SAFE_Y + 10, anchor, 0.14, a=0.9)
        im = C.over(im, lay).convert("RGB")
    return im


def _rewind_frames(file, s, e, crop):
    """декодирует [s,e] файла ОДИН раз по порядку (прямо), отдаёт список PIL-кадров (RGB) — перестановка
    задом наперёд и ускорение делает render_base по времени кадра (base "rewind").
    Декодируется и кэшируется в ПОЛОВИННОМ разрешении (W/2×H/2), не W×H — после замены НТВ на
    1920×1080 полное разрешение держало в памяти ~550 кадров по 6+ МБ (≈3,4 ГБ на одно окно 22с),
    раннер уходил в своп и 2-3-минутная проба растягивалась на 25-30+ минут без падения и без ошибки
    (его находка 28.12, K5 висел трижды). В половинном разрешении то же окно — ~0,8 ГБ; апскейл до
    W×H — в render_base, на ОДНОМ кадре за раз, не на всех 550."""
    key = (file, round(float(s), 2), round(float(e), 2), crop)
    if key in _REWIND: return _REWIND[key]
    cx, cy, zb = CROP_BIAS.get(crop, CROP_BIAS["none"])
    hw, hh = W // 2, H // 2
    v = C.Vid(file, src_start=s, size=(hw, hh), fps=FPS, cx=cx, cy=cy, zoom=zb)
    n = max(1, int(round((e - s) * FPS)))
    frames = [v.at(i / FPS).convert("RGB") for i in range(n)]
    try:
        if v.p is not None: v.p.kill()
    except Exception: pass
    _REWIND[key] = frames
    return frames

def _freeze_frame(file, tt, crop):
    """один стоп-кадр файла на секунде tt (base "split_freeze" — две половины одного источника)"""
    key = (file, round(float(tt), 2), crop)
    if key in _FREEZE: return _FREEZE[key]
    cx, cy, zb = CROP_BIAS.get(crop, CROP_BIAS["none"])
    v = C.Vid(file, src_start=tt, size=(W, H), fps=FPS, cx=cx, cy=cy, zoom=zb)
    img = v.at(0.0).convert("RGB")
    try:
        if v.p is not None: v.p.kill()
    except Exception: pass
    _FREEZE[key] = img
    return img

# ───────────────────────────────────────── БАЗА
def render_base(base, t, dur, frame):
    typ = base.get("type")
    if typ in ("doc", "map", "quote", "title", "wave"):
        # карточные базы «ЭФИР» (28.12) — сами себе кадр (тёмная подложка + содержимое), код в efir.py
        return efir.render_card_base(typ, base, t, dur, frame)
    if typ == "dark":
        g = C.noise(W, H, seed=int(t * 50) % 97, scale=1.0)
        im = Image.new("RGB", (W, H), (4, 4, 5))
        return Image.blend(im, g.convert("RGB"), 0.025)
    if typ == "photo":
        im = C.foto(base["file"])
        if _NTV_STILL_RE.match(base["file"]):   # тот же стоп-кадр эфира НТВ с вшитым титром/плашкой, что и в photo_print (F014/F306, 28.12)
            iw, ih = im.size
            top, bot = int(ih * 0.16), int(ih * 0.20)
            im = im.crop((0, top, iw, max(top + 1, ih - bot)))
        elif base.get("crop") in PHOTO_CROP and PHOTO_CROP[base["crop"]] != (0.0, 0.0):
            # лого/плашка на стоп-кадре другого источника (не _NTV_STILL_RE) — координатор 28.12 п.9
            top_f, bot_f = PHOTO_CROP[base["crop"]]
            iw, ih = im.size
            top, bot = int(ih * top_f), int(ih * bot_f)
            im = im.crop((0, top, iw, max(top + 1, ih - bot)))
        # cy=0.33 (не 0.5) — приоритет верхней трети кадра, лица не обрезаются наездом (его команда 27.12, п.7)
        motion = base.get("motion", "zoom_in"); cy0 = float(base.get("cy", 0.33))
        if motion == "parallax":   # ЭФИР §4/ДВИЖОК-2 §3: 2.5D — фон 1.06, центр 1.02, маска-градиент
            img = efir.parallax_photo(im, t, dur, cy0)
        else:
            img = motion_img(im, t, dur, motion, 0.5, cy0)
        dim = float(base.get("dim", 0.0))
        if dim > 0:
            img = C.fade(img, 1 - dim)
            img = C.ensure_min_brightness(img)   # координатор 28.12: типографская карточка-вердикт — не полагаться на фикс. dim
        br = float(base.get("brighten", 1.0))
        if br != 1.0: img = C.brighten(img, br)
        img = efir.apply_grade(img, base, frame, t)
        return img
    if typ == "video":
        s, e = float(base["s"]), float(base["e"])
        motion = base.get("motion", "still_zoom")
        cx, cy, zb = CROP_BIAS.get(base.get("crop", "none"), CROP_BIAS["none"])
        cuts = base.get("cuts")   # ЭФИР §3 «cut»: несколько окон базы внутри одного кадра
        if cuts:
            bounds = [0.0] + [float(c["at"]) for c in cuts] + [dur]
            segs = [{"type": "video", "file": base["file"], "s": s, "e": e, "crop": base.get("crop", "none")}]
            for c in cuts:
                if c.get("type") == "foto":
                    # координатор 28.12: вставка внутри составного cut-кадра фото-материалом
                    # (parallax на отрезке) — закрывает дырки, где позиция закрыта только фото.
                    segs.append({"type": "foto", "file": c["file"], "crop": c.get("crop", "none")})
                else:
                    segs.append({"type": "video", "file": c["file"], "s": float(c["s"]), "e": float(c["e"]), "crop": c.get("crop", "none")})
            idx = len(segs) - 1
            for i in range(len(segs)):
                if t < bounds[i + 1]:
                    idx = i; break
            seg, seg_t0 = segs[idx], bounds[idx]
            seg_dur = max(0.1, bounds[idx + 1] - seg_t0)
            # кроп — СВОЙ на каждый сегмент (разные источники внутри cuts часто требуют разный кроп,
            # например YT_VNgKJYxvVzU всегда "tr", а НТВ — "ntv_hq"/"ntv_plate"; раньше весь cuts-кадр
            # использовал только внешний base['crop'] — БАГ, его команда 28.12)
            if seg["type"] == "foto":
                im = C.foto(seg["file"])
                img = efir.parallax_photo(im, t - seg_t0, seg_dur, 0.33)
            else:
                seg_cx, seg_cy, seg_zb = CROP_BIAS.get(seg["crop"], CROP_BIAS["none"])
                v = vid(seg["file"], src_start=seg["s"], cx=seg_cx, cy=seg_cy, zoom=seg_zb)
                mo = motion if motion != "cut" else "still_zoom"
                img = motion_img(lambda tt: v.at(min(tt, seg["e"] - seg["s"])), t - seg_t0, seg_dur, mo, seg_cx, seg_cy)
        elif motion == "rewind_plain":
            # обратный ход БЕЗ полос/таймера/дрожания (ЭФИР §1: старый «rewind с таймером» запрещён)
            speed = float(base.get("speed", 4))
            frames = _rewind_frames(base["file"], s, e, base.get("crop", "none"))
            n = len(frames); span = max(0.05, e - s)
            pos = max(0.0, span - speed * t)
            idxf = min(n - 1, max(0, int(pos * FPS)))
            img = frames[idxf].resize((W, H), Image.LANCZOS)
        elif motion == "freeze":
            # стоп-кадр (последняя секунда окна) с медленным наездом — мотив базы video, НЕ база split_freeze
            v = vid(base["file"], src_start=s, cx=cx, cy=cy, zoom=zb)
            still = v.at(max(0.0, e - s - 0.04))
            frac = C.clamp(t / max(dur, 0.1)); sc = 1.0 + 0.06 * frac
            w0, h0 = still.size; nw, nh = int(w0 * sc), int(h0 * sc)
            big = still.resize((nw, nh), Image.LANCZOS)
            x0, y0 = (nw - w0) // 2, (nh - h0) // 2
            img = big.crop((x0, y0, x0 + w0, y0 + h0))
        elif motion == "pan_up":
            # настоящий вертикальный проезд по видео — декодируем с запасом 22% и сами двигаем окно
            # 28.12 (режиссёр): декодер pan_up кэшируется в _VIDS — раньше новый ffmpeg на каждый кадр, раннер K8 падал по памяти
            vb = vid(base["file"], src_start=s, cx=cx, cy=cy, zoom=zb, size=(int(W * 1.22), int(H * 1.22)))
            raw = vb.at(min(t, e - s))
            frac = C.clamp(t / max(dur, 0.1))
            bw, bh = raw.size
            y0 = int((bh - H) * (0.78 - 0.56 * frac)); x0 = (bw - W) // 2
            y0 = max(0, min(bh - H, y0))
            img = raw.crop((x0, y0, x0 + W, y0 + H))
        else:
            v = vid(base["file"], src_start=s, cx=cx, cy=cy, zoom=zb)
            img = motion_img(lambda tt: v.at(min(tt, e - s)), t, dur, motion, cx, cy)
        dim = float(base.get("dim", 0.0))
        if dim > 0: img = C.fade(img, 1 - dim)
        br = float(base.get("brighten", 1.0))   # подлинная тёмная съёмка — поднять яркость, не трогая dim (ГЕЙТ «чёрный кадр»)
        if br != 1.0: img = C.brighten(img, br)
        img = efir.apply_grade(img, base, frame, t)
        if base.get("mirror"): img = ImageOps.mirror(img)   # координатор 28.12: разрешённый второй показ окна — зеркально
        if base.get("frame"): img = draw_frame_border(img, base.get("source_label", "чужая съёмка"), frame)
        return img
    if typ == "split":
        half = (W // 2, H)
        L = render_base(base["left"], t, dur, frame).resize(half, Image.LANCZOS)
        R = render_base(base["right"], t, dur, frame).resize(half, Image.LANCZOS)
        im = Image.new("RGB", (W, H), (10, 10, 12)); im.paste(L, (0, 0)); im.paste(R, (W // 2, 0))
        ImageDraw.Draw(im).rectangle([W // 2 - 2, 0, W // 2 + 2, H], fill=(230, 230, 234))
        return im
    if typ == "rewind":
        """обратный ход куска хроники: проигрывается ОТ e К s с ускорением speed× (его заказ 27.12),
        поверх — горизонтальные полосы перемотки (сдвинутые полоски кадра) и дрожание по вертикали 2-3px"""
        s, e = float(base["s"]), float(base["e"])
        crop = base.get("crop", "none"); speed = float(base.get("speed", 6))
        frames = _rewind_frames(base["file"], s, e, crop)
        n = len(frames); span = max(0.05, e - s)
        pos = max(0.0, span - speed * t)
        idx = min(n - 1, max(0, int(pos * FPS)))
        img = frames[idx].resize((W, H), Image.LANCZOS)   # кэш в половинном разрешении — апскейл ОДНОГО кадра, не всех
        jy = int(round(2.5 * math.sin(t * 37.0) + 0.6 * math.sin(t * 71.0)))   # дрожание 2-3px
        if jy:
            shifted = Image.new("RGB", img.size, (4, 4, 5)); shifted.paste(img, (0, jy)); img = shifted
        rngb = np.random.default_rng(int(t * 13) % 997)
        for _ in range(int(rngb.integers(2, 4))):   # полосы перемотки — сдвинутая горизонтальная полоска
            y0 = int(rngb.uniform(0, H - 20)); bh = int(rngb.uniform(4, 16)); xo = int(rngb.uniform(-50, 50))
            strip = img.crop((0, y0, W, y0 + bh)); canvas = Image.new("RGB", strip.size, (6, 6, 7))
            canvas.paste(strip, (xo, 0)); img.paste(canvas, (0, y0))
        d = ImageDraw.Draw(img)
        for _ in range(int(rngb.integers(3, 7))):
            yy = int(rngb.uniform(0, H)); d.line([(0, yy), (W, yy)], fill=(230, 230, 236), width=1)
        dim = float(base.get("dim", 0.0))
        if dim > 0: img = C.fade(img, 1 - dim)
        return img
    if typ == "split_freeze":
        """деление ОДНОГО источника пополам по вертикали — стоп-кадры t_left/t_right, белый шов, в
        начале половины схлопываются к шву за 0,3с, дальше лёгкий наезд в разные стороны (его заказ 27.12)"""
        half_w = W // 2; seam = int(base.get("seam", 2)); crop = base.get("crop", "none")
        L0 = _freeze_frame(base["file"], float(base["t_left"]), crop)
        R0 = _freeze_frame(base["file"], float(base["t_right"]), crop)
        k = C.out_cubic(C.clamp(t / 0.3))
        zk = C.clamp((t - 0.3) / max(dur - 0.3, 0.1)) if dur > 0.3 else 0.0
        def _half(img, cx_bias):
            z = 1.0 + 0.05 * zk; w0, h0 = img.size
            nw, nh = int(w0 * z), int(h0 * z); big = img.resize((nw, nh), Image.LANCZOS)
            x0 = int((nw - w0) * cx_bias); y0 = (nh - h0) // 2
            return big.crop((x0, y0, x0 + w0, y0 + h0))
        Lz = _half(L0, 0.62).resize((half_w, H), Image.LANCZOS)   # наезд вправо
        Rz = _half(R0, 0.38).resize((half_w, H), Image.LANCZOS)   # наезд влево — в разные стороны
        im = Image.new("RGB", (W, H), (10, 10, 12))
        off = int((1 - k) * half_w * 0.5)
        im.paste(Lz, (-off, 0)); im.paste(Rz, (half_w + off, 0))
        ImageDraw.Draw(im).rectangle([W // 2 - seam // 2 - 1, 0, W // 2 + seam // 2, H], fill=(245, 245, 248))
        dim = float(base.get("dim", 0.0))
        if dim > 0: im = C.fade(im, 1 - dim)
        return im
    if typ == "windows3":
        items = base["items"]; stagger = float(base.get("stagger", 0.3))
        cells = [(60, 60, W // 2 - 30, H // 2 - 30), (W // 2 + 30, 60, W - 60, H // 2 - 30), (W // 4, H // 2 + 30, 3 * W // 4, H - 60)]
        im = Image.new("RGB", (W, H), (8, 8, 10))
        for i, (it, (x0, y0, x1, y1)) in enumerate(zip(items, cells)):
            tt = max(0.0, t - i * stagger); kk = C.clamp(tt / 0.4)
            if kk <= 0: continue
            cw, ch = x1 - x0, y1 - y0
            cell = render_base(it, tt, dur, frame).resize((cw, ch), Image.LANCZOS)
            ox = int((1 - C.out_cubic(kk)) * 60 * (1 if i % 2 else -1))
            im.paste(Image.blend(Image.new("RGB", (cw, ch), (8, 8, 10)), cell, kk), (x0 + ox, y0))
            ImageDraw.Draw(im).rectangle([x0, y0, x1, y1], outline=(200, 200, 204), width=2)
        return im
    raise SystemExit("ДВИЖОК: неизвестный тип базы %r" % typ)

# ───────────────────────────────────────── зоны позиций оверлеев
def pos_xy(pos):
    return {
        "tl": (SAFE_X + 10, SAFE_Y + 10), "tr": (W - SAFE_X - 10, SAFE_Y + 10),
        "bl": (SAFE_X + 10, H - SAFE_Y - 220), "br": (W - SAFE_X - 10, H - SAFE_Y - 220),
        "center": (W // 2, H // 2), "top": (W // 2, SAFE_Y + 120), "bottom": (W // 2, H - SAFE_Y - 180),
        "left": (SAFE_X + 260, H // 2), "right": (W - SAFE_X - 260, H // 2),
    }.get(pos or "center", (W // 2, H // 2))

OV_SIZES = {"plashka": (900, 110), "caption": (820, 90), "year": (520, 220), "number": (560, 260),
            "doc": (1075, 739), "checklist": (560, 420), "timeline": (1400, 140), "date_strip": (1400, 160),
            "split_label": (300, 70), "clock": (260, 260), "scale": (560, 300), "photo_print": (600, 740),
            "title": (1200, 220), "q": (260, 260),
            "lower_third": (900, 120), "quote": (1600, 420), "wave": (1680, 420), "stamp": (460, 50)}

def pos_xy_safe(pos, w, h):
    """центр оверлея, зажатый внутрь полей 96/54 с учётом его реального размера (ГЕЙТЫ п.3)"""
    x, y = pos_xy(pos)
    x = min(max(x, SAFE_X + w / 2), W - SAFE_X - w / 2)
    y = min(max(y, SAFE_Y + h / 2), H - SAFE_Y - h / 2)
    return int(round(x)), int(round(y))

DEFAULT_POS = {"doc": "right", "photo_print": "left", "date_strip": "center", "checklist": "left", "clock": "tr", "lower_third": "bl", "stamp": "tr", "wave": "center", "quote": "center"}

def zone_rect(ov_type, pos=None):
    """приближённый прямоугольник, который занимает оверлей — для гейта «текст на текст» (ЗАДАЧА 2).
    pos=None — берём тот же дефолт, что и сам рендерер (DEFAULT_POS), иначе гейт и картинка разойдутся."""
    pos = pos or DEFAULT_POS.get(ov_type, "center")
    w, h = OV_SIZES.get(ov_type, (400, 140))
    x, y = pos_xy_safe(pos, w, h)
    return (x - w // 2, y - h // 2, x + w // 2, y + h // 2)

def _text_width(text, kind, px, track):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    return C.text_w(d, text, C.font(kind, px * SS), track) / SS

def measured_rect(ov, frame=None):
    """прямоугольник оверлея по РЕАЛЬНОЙ ширине текста (шрифтом), не по таблице размеров — его команда
    26.12, п.4. Структурные типы (doc/checklist/timeline/date_strip/scale) — остаются по zone_rect
    (их геометрия не текстовая, а карточная/списочная, уже точная по факту)."""
    t = ov["type"]
    if t == "plashka":
        x, y0 = SAFE_X, H - SAFE_Y - 160
        w = min(W - 2 * SAFE_X, _text_width(ov.get("text", "").upper(), "head_r", 44, 0.08) + 60)
        return (x, y0, x + w, y0 + 90)
    if t == "caption":
        x, y = SAFE_X + 10, _caption_y(ov, frame)
        text = ov.get("text") or ""
        parts = [p.strip() for p in text.split("·")]
        place = parts[0] if parts else ""
        w = _text_width(place.upper(), "head_r", 28, 0.1) + 44
        h = 50 + 24 * max(0, len(parts) - 1)
        return (x, y - 36, x + w + 20, y + h)
    if t == "year":
        w = _text_width(ov.get("text", ""), "head", 150, 0.06)
        return (W / 2 - w / 2 - 10, H * 0.4 - 120, W / 2 + w / 2 + 10, H * 0.42 + 60)
    if t == "number":
        text = ov.get("text", ""); parts = text.split(" ", 1)
        short_counter = len(text) <= 14 and parts[0].replace(" ", "").isdigit()
        if short_counter:
            w = _text_width(text, "head", 260, 0.02) + 60
            return (W / 2 - w / 2, H / 2 - 220, W / 2 + w / 2, H / 2 + 170)
        px = 150 if len(text) > 26 else (190 if len(text) > 16 else 230)
        return (SAFE_X + 40, H / 2 - px * 0.9, W - SAFE_X - 40, H / 2 + px * 0.9)  # text_layer сам ужимает по fit_lines — ширина гарантированно в поле
    if t == "title":
        # ov_title рисует через C.text_layer (fit_lines сам ужимает кегль/переносит по ширине) —
        # по факту ширина всегда в безопасной зоне; меряем только высоту (может вырасти строками при переносе)
        lines = [ln for ln in ov.get("text", "").split("\n") if ln][:2] or [""]
        y0 = {"center": H * 0.40, "bottom": H - SAFE_Y - 240, "top": SAFE_Y + 100}.get(ov.get("pos", "center"), H * 0.40)
        h = 100 * (max(1, len(lines)) + 1) + 40   # +1 строка запасом на перенос длинной фразы
        return (SAFE_X + 20, y0 - 70, W - SAFE_X - 20, y0 + h)
    if t == "doc":
        ovs_frame = frame.get("overlays", []) if frame else []
        n_docs = sum(1 for o in ovs_frame if o.get("type") == "doc")
        has_plashka = any(o.get("type") == "plashka" for o in ovs_frame)
        cw = int(W * (0.56 if n_docs <= 1 else 0.38)); ch = int(cw * 440 / 640)
        x, y = pos_xy_safe(ov.get("pos") or DEFAULT_POS["doc"], cw, ch)
        y0 = (SAFE_Y + 40) if has_plashka else (y - ch // 2)
        return (x - cw // 2, y0, x + cw // 2, y0 + ch)
    if t == "date_strip":   # зеркалит геометрию ov_date_strip: ряд плиток 160×100, центр/лево/право
        n = max(1, len(ov.get("items", [])))
        total_w = n * 160 + (n - 1) * 14; pos = ov.get("pos", "center")
        if pos == "left": x0 = SAFE_X + 20
        elif pos == "right": x0 = max(SAFE_X + 20, W - SAFE_X - 20 - total_w)
        else: x0 = max(SAFE_X + 20, (W - total_w) / 2)
        y_mid = H * 0.42
        return (x0, y_mid - 130, x0 + total_w, y_mid + 130)
    return zone_rect(t, ov.get("pos"))

# ───────────────────────────────────────── буквенные позиции (для word-анимаций)
def _char_runs(text, fnt, track):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4))); xs = []; x = 0.0
    for ch in text:
        xs.append(x); x += d.textlength(ch, font=fnt) + track * fnt.size
    return xs, x

def ov_word(ov, t, dur, frame):
    text = ov["text"]; anim = ov.get("anim", "flash"); color = C.WHITE
    if anim == "type": anim = "typewriter"
    px = int(ov.get("px", 120)); y = int(ov.get("y", H * 0.56)); track = 0.08
    k_in = C.clamp(t / 0.35); k_out = C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0
    a = min(k_in, k_out)
    if a <= 0: return None
    fnt = C.font("head", px * SS)
    xs, total = _char_runs(text, fnt, track)
    x0 = W / 2 - total / SS / 2
    im = C.layer(); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(abs(hash(text)) % (2**31))
    if anim == "typewriter":
        n = max(1, int(len(text) * C.clamp(t / max(dur * 0.7, 0.2))))
        C.tracked(d, x0 * SS, y * SS, text[:n], fnt, color + (int(255 * a),), track)
    elif anim == "fall":
        kk = C.out_back(k_in)
        for i, ch in enumerate(text):
            dy = (1 - kk) * -340
            d.text(((x0 + xs[i] / SS) * SS, (y + dy) * SS), ch, font=fnt, fill=color + (int(255 * a),), anchor="ls")
    elif anim == "tremble":
        for i, ch in enumerate(text):
            seed = int(t * 24) * 97 + i * 13 + (abs(hash(text)) % 1000)
            rngt = np.random.default_rng(seed)
            jx, jy = rngt.normal(0, 2.2), rngt.normal(0, 2.2)
            d.text(((x0 + xs[i] / SS) * SS + jx * SS, y * SS + jy * SS), ch, font=fnt, fill=color + (int(255 * a),), anchor="ls")
    elif anim == "grow":
        tmp = C.layer(); dt = ImageDraw.Draw(tmp)
        C.tracked(dt, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
        tmp_img = C.done(tmp); sc = 0.25 + 0.75 * C.out_back(k_in)
        nw, nh = max(1, int(W * sc)), max(1, int(H * sc))
        small = tmp_img.resize((nw, nh), Image.LANCZOS)
        im2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im2.alpha_composite(small, ((W - nw) // 2, (H - nh) // 2))
        return im2
    elif anim in ("assemble", "shatter"):
        kk = C.out_back(k_in) if anim == "assemble" else C.clamp(1 - (dur - t) / max(dur, 0.1))
        for i, ch in enumerate(text):
            dx = (1 - kk) * rng.normal(0, 260); dy = (1 - kk) * rng.normal(0, 180)
            d.text(((x0 + xs[i] / SS) * SS + dx, (y + dy) * SS), ch, font=fnt, fill=color + (int(255 * a),), anchor="ls")
    elif anim == "mirror":
        C.tracked(d, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
        refl = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(refl)
        C.tracked(dr, x0 * SS, (y + px * 0.9) * SS, text, fnt, color + (int(90 * a),), track)
        im.alpha_composite(refl.transpose(Image.FLIP_TOP_BOTTOM))
    elif anim == "crack":
        # красная черта реально прочерчивается через весь кадр (его команда 27.12, п.5), слово — над ней
        C.tracked(d, x0 * SS, (y - 30) * SS, text, fnt, color + (int(255 * a),), track)
        kk = C.out_cubic(C.clamp((t - 0.15) / max(dur * 0.5, 0.2)))
        lx = W * C.clamp(kk)
        d.line([(0, (y + 12) * SS), (lx * SS, (y + 12) * SS)], fill=C.RED + (int(255 * a),), width=6 * SS)
        if kk > 0.03:
            d.ellipse([(lx - 10) * SS, (y + 2) * SS, (lx + 10) * SS, (y + 22) * SS], fill=C.RED + (int(255 * a),))
    elif anim == "stamp":
        # красный штамп виден только на нейтральном фоне; на красном/ярком фоне — белый + тёмная
        # подложка (его команда 27.12: «красный на красном» — B12-02 «НИ ОДИН» на Спасской башне)
        kk = C.out_back(k_in); ang = -6 * (1 - kk)
        stamp_rgb = C.WHITE if ov.get("color") == "white" else (204, 34, 30)
        layer2 = Image.new("RGBA", (int(total) + 40 * SS, (px + 60) * SS), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(layer2)
        if ov.get("backing"):
            d2.rounded_rectangle([6 * SS, int(px * 0.22) * SS, layer2.size[0] - 6 * SS, int(px * 1.18) * SS],
                                  radius=10 * SS, fill=(18, 16, 15, int(165 * a)))
        C.tracked(d2, 20 * SS, px * SS, text, fnt, stamp_rgb + (int(255 * a),), track)
        layer2 = layer2.rotate(ang, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(layer2, (int(x0 * SS - layer2.size[0] / 2 + total / 2), int(y * SS - layer2.size[1] * 0.7)))
    elif anim == "rise":
        dy = (1 - C.out_cubic(k_in)) * 50
        C.tracked(d, x0 * SS, (y + dy) * SS, text, fnt, color + (int(255 * a),), track)
    elif anim == "underline":
        C.tracked(d, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
        lw = (total / SS) * C.clamp(t / max(dur * 0.6, 0.2))
        d.rectangle([x0 * SS, (y + 12) * SS, (x0 + lw) * SS, (y + 16) * SS], fill=C.RED + (int(255 * a),))
    else:  # flash
        C.tracked(d, x0 * SS, y * SS, text, fnt, color + (int(255 * a),), track)
    return C.done(im)

def ov_plashka(ov, t, dur, frame):
    """нижняя треть: кегль 44, тёмная подложка 60%, высота ~90, ширина по тексту (его команда 27.12, п.2)"""
    text = ov.get("text", "").upper()
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    pad_x, bh = 30, 90; x0 = SAFE_X; y0 = H - SAFE_Y - 160   # запас над полосой диаграммы голоса (ГЕЙТЫ п.4)
    lines, px = C.fit_lines([text], "head_r", 44, x0 + pad_x, "ls", 0.08)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = C.text_w(d0, lines[0], C.font("head_r", px * SS), 0.08) / SS
    bw = min(W - 2 * SAFE_X, tw + 2 * pad_x)
    im = C.layer(); d = ImageDraw.Draw(im)
    d.rectangle([x0 * SS, y0 * SS, (x0 + bw) * SS, (y0 + bh) * SS], fill=(8, 8, 10, int(255 * 0.6 * k)))
    d.rectangle([x0 * SS, y0 * SS, (x0 + 6) * SS, (y0 + bh) * SS], fill=C.RED + (int(255 * k),))
    C.tracked(d, (x0 + pad_x) * SS, (y0 + bh * 0.66) * SS, lines[0], C.font("head_r", px * SS), C.WHITE + (int(255 * k),), 0.08)
    return C.done(im)

def _caption_y(ov, frame):
    if ov.get("pos") == "top": return SAFE_Y + 140
    has_plashka = any(o.get("type") == "plashka" for o in (frame.get("overlays", []) if frame else []))
    return CAP_Y - 150 if has_plashka else CAP_Y   # выше полосы plashka, если оба на одном кадре (ГЕЙТЫ п.4)

def ov_caption(ov, t, dur, frame):
    """подпись хроники/фото: кегль 28, лёгкая тёмная подложка 45% (его команда 27.12, п.2).
    Координатор 28.12: если нет явного текста и auto_caption не нашла честной подписи в
    sources.tsv — подписи НЕ РИСУЕМ вовсе (никогда не техническое имя файла)."""
    text = ov.get("text") or (auto_caption(frame["base"]["file"]) if frame["base"].get("type") == "photo" else "")
    if not text or not text.strip():
        return None
    parts = [p.strip() for p in text.split("·")]
    place = parts[0].upper(); sub = " · ".join(parts[1:]).upper() if len(parts) > 1 else None
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    x = SAFE_X + 10; y = _caption_y(ov, frame)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    lines, px = C.fit_lines([place], "head_r", 28, x + 24, "ls", 0.1)
    tw = C.text_w(d0, lines[0], C.font("head_r", px * SS), 0.1) / SS
    sub_lines, sub_px = ([], 20)
    if sub: sub_lines, sub_px = C.fit_lines([sub], "head_l", 20, x + 24, "ls", 0.12)
    sub_w = max([C.text_w(d0, sl, C.font("head_l", sub_px * SS), 0.12) / SS for sl in sub_lines], default=0)
    bw = min(W - 2 * SAFE_X, max(tw, sub_w) + 44)
    bh = 50 + (24 * len(sub_lines) if sub_lines else 0)
    im = C.layer(); d = ImageDraw.Draw(im)
    d.rectangle([x * SS, (y - 34) * SS, (x + bw) * SS, (y - 34 + bh) * SS], fill=(8, 8, 10, int(255 * 0.45 * k)))
    d.rectangle([x * SS, (y - 34) * SS, (x + 4) * SS, (y - 34 + bh) * SS], fill=C.RED + (int(255 * k),))
    C.tracked(d, (x + 24) * SS, (y - 4) * SS, lines[0], C.font("head_r", px * SS), C.WHITE + (int(255 * k),), 0.1)
    for i, sl in enumerate(sub_lines):
        C.tracked(d, (x + 24) * SS, (y + 22 + i * 24) * SS, sl, C.font("head_l", sub_px * SS), C.GREY + (int(220 * k),), 0.12)
    return C.done(im)

_NUM_SAFE_W = None
def ov_number(ov, t, dur, frame):
    """«number» в раскадровке держит не только короткие счётчики («269»), но и целые даты/фразы
    («от сотен тысяч до 2 000 000 · оценки») — безопасная ширина ОБЯЗАТЕЛЬНА для любого текста (ГЕЙТЫ
    п.3): короткая «ЦИФРА + слово» идёт через C.big_number (бегущий счётчик, кольца), всё остальное —
    через C.text_layer (fit_lines сам ужимает кегль/переносит строки — не вылезет за поля)."""
    anim = ov.get("anim", "count"); text = ov["text"]; cf = int(ov.get("from", 0))
    anim = {"type": "typewriter", "cnt": "count"}.get(anim, anim)
    global _NUM_SAFE_W
    if _NUM_SAFE_W is None: _NUM_SAFE_W = W - 2 * (SAFE_X + 60)
    rng = re.match(r"^\s*(-?\d+)\s*[\u2014\u2013-]\s*(-?\d+)\s*$", text)
    if rng and anim == "count":
        # «0 — 127» и т.п. — ЖИВОЙ счётчик от первого числа ко второму (его команда 27.12: «на 42,0с должно быть ≈44»)
        v0, v1 = int(rng.group(1)), int(rng.group(2))
        kk = C.clamp(t / max(dur * 0.92, 0.3))   # линейно — реально «бежит» на глаз (его команда 27.12: «на 42,0с ≈44»)
        cur = int(round(v0 + (v1 - v0) * kk))
        a = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
        return C.text_layer([str(cur)], "head", 220, C.RED, W / 2, H / 2 + 70, "ms", 0.02, a=a)
    parts = text.split(" ", 1); short_counter = len(text) <= 14 and parts[0].replace(" ", "").isdigit()
    k = min(C.clamp(t / 0.35), C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0)
    if short_counter and anim in ("count", "grow"):
        kk = C.clamp(t / max(0.55 * min(dur, 1.6), 0.25)) if anim == "count" else 1.0
        base = C.big_number(text, label_top=ov.get("label_top"), label_bottom=ov.get("label_bottom"), k=min(kk, 1.0), count_from=cf)
        if anim == "grow":
            sc = 0.3 + 0.7 * C.out_back(C.clamp(t / max(0.7, dur * 0.6)))
            if sc < 0.999:
                nw, nh = max(1, int(W * sc)), max(1, int(H * sc))
                small = base.resize((nw, nh), Image.LANCZOS)
                big = Image.new("RGBA", (W, H), (0, 0, 0, 0)); big.alpha_composite(small, ((W - nw) // 2, (H - nh) // 2)); return big
        return base
    # фраза/дата (не короткий счётчик) — БЕЛЫЙ текст на тёмной подложке 50%, не красный (его команда
    # 27.12, п.6: красный только для чисел на нейтральном фоне, иначе на любом фоне — белый+подложка)
    px = 150 if len(text) > 26 else (190 if len(text) > 16 else 230)
    y = H / 2 + px * 0.28
    shown = text[:max(1, int(len(text) * C.clamp(t / max(dur * 0.7, 0.3))))] if anim == "typewriter" else text
    a = k if anim not in ("stamp",) else C.clamp(t / 0.15)
    lines, px2 = C.fit_lines([shown], "head", px, W / 2, "ms", 0.02)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widest = max((C.text_w(d0, ln, C.font("head", px2 * SS), 0.02) / SS for ln in lines), default=0)
    bg = C.layer(); bd = ImageDraw.Draw(bg)
    bw = widest + 70; bh = (px2 * 1.25) * max(1, len(lines)) + 30
    bd.rounded_rectangle([(W / 2 - bw / 2) * SS, (y - px2 * 0.85) * SS, (W / 2 + bw / 2) * SS, (y - px2 * 0.85 + bh) * SS],
                          radius=14 * SS, fill=(8, 8, 10, int(255 * 0.5 * a)))
    lay = C.text_layer(lines, "head", px2, C.WHITE, W / 2, y, "ms", 0.02, a=a)
    out = C.over(C.done(bg), lay)
    if anim == "stamp":
        ang = -4 * (1 - C.out_back(C.clamp(t / 0.25)))
        return out.rotate(ang, resample=Image.BICUBIC)
    return out

def ov_year(ov, t, dur, frame):
    anim = ov.get("anim", "fade")
    k = min(C.clamp(t / 0.3), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    im = C.layer(); d = ImageDraw.Draw(im)
    px = 150
    if anim == "grow": px = int(90 + 70 * C.out_back(C.clamp(t / 0.4)))
    f = C.font("head", px * SS)
    a = int(255 * (k if anim != "stamp" else C.clamp(t / 0.15)))
    ang = -4 * (1 - C.out_back(C.clamp(t / 0.25))) if anim == "stamp" else 0.0
    if abs(ang) > 0.05:
        lay2 = Image.new("RGBA", (int(W * 0.5) * SS, int(H * 0.25) * SS), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay2)
        C.tracked(d2, lay2.size[0] / 2, lay2.size[1] * 0.6, ov["text"], f, C.WHITE + (a,), 0.06, "ms")
        lay2 = lay2.rotate(ang, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(lay2, (int(W / 2 * SS - lay2.size[0] / 2), int(H * 0.4 * SS - lay2.size[1] / 2)))
    else:
        C.tracked(d, W / 2 * SS, H * 0.4 * SS, ov["text"], f, C.WHITE + (a,), 0.06, "ms")
        d.rectangle([(W / 2 - 60) * SS, (H * 0.42) * SS, (W / 2 + 60) * SS, (H * 0.42 + 3) * SS], fill=C.RED + (a,))
    return C.done(im)

def ov_date_strip(ov, t, dur, frame):
    """листки-карточки ≥120×80, кегль 30, срываются по одному, в РЯД (веером), не выше половины кадра
    (его команда 27.12, доп.)"""
    items = ov["items"]; n = max(1, len(items))
    tile_w, tile_h, gap = 160, 100, 14
    total_w = n * tile_w + (n - 1) * gap
    pos = ov.get("pos", "center")
    if pos == "left": x_start = SAFE_X + 20
    elif pos == "right": x_start = max(SAFE_X + 20, W - SAFE_X - 20 - total_w)
    else: x_start = max(SAFE_X + 20, (W - total_w) / 2)
    y_mid = H * 0.42   # не ниже половины кадра
    im = C.layer(); d = ImageDraw.Draw(im)
    step = float(ov.get("stagger", min(0.22, max(0.06, dur / (n + 1)))))
    for i, it in enumerate(items):
        tt = t - i * step
        if tt <= 0: continue
        kk = C.out_back(C.clamp(tt / 0.35)); a = int(255 * C.clamp(tt * 3))
        drop = (1 - kk) * -220   # срывается сверху
        rot = (1 - kk) * (-10 if i % 2 else 10)
        x = x_start + i * (tile_w + gap); y = y_mid + drop
        tile = Image.new("RGBA", (tile_w * SS, tile_h * SS), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        td.rectangle([2 * SS, 2 * SS, (tile_w - 2) * SS, (tile_h - 2) * SS], fill=(235, 230, 214, a), outline=(60, 55, 40, a), width=2 * SS)
        txt = it.upper() if isinstance(it, str) else it.get("text", "").upper()
        lines, px = C.fit_lines([txt], "head_r", 30, tile_w * SS // 2, "ms", 0.04)
        C.tracked(td, tile_w * SS // 2, tile_h * SS // 2 + px * SS * 0.35, lines[0], C.font("head_r", px * SS), (30, 26, 18, a), 0.04, "ms")
        tile = tile.rotate(rot, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(tile, (int(x * SS - tile.size[0] / 2), int(y * SS - tile.size[1] / 2)))
    return C.done(im)

def ov_checklist(ov, t, dur, frame):
    items = ov["items"]; x0, y0 = pos_xy_safe(ov.get("pos", "left"), *OV_SIZES["checklist"])
    return C.overlay_list(items, t, start=0.0, step=float(ov.get("step", 0.5)), x=x0, y=y0 - len(items) * 25, px=34)

def ov_timeline(ov, t, dur, frame):
    marks = ov["marks"]; im = C.layer(); d = ImageDraw.Draw(im)
    y = H - SAFE_Y - 200; x0, x1 = SAFE_X + 200, W - SAFE_X - 200
    d.line([(x0 * SS, y * SS), (x1 * SS, y * SS)], fill=C.GREY2 + (220,), width=2 * SS)
    n = max(1, len(marks) - 1)
    for i, m in enumerate(marks):
        x = x0 + (x1 - x0) * i / n; active = m.get("active") if isinstance(m, dict) else False
        col = C.RED if active else C.GREY
        d.ellipse([(x - 6) * SS, (y - 6) * SS, (x + 6) * SS, (y + 6) * SS], fill=col + (255,))
        lab = m.get("text", "") if isinstance(m, dict) else str(m)
        C.tracked(d, x * SS, (y - 20) * SS, lab, C.font("head_l", 26 * SS), col + (255,), 0.08, "ms")
    return C.done(im)

def ov_clock(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); x, y = pos_xy_safe(ov.get("pos", "tr"), *OV_SIZES["clock"]); r = 90
    d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], outline=C.WHITE + (230,), width=3 * SS)
    ang = (t / max(dur, 1)) * 2 * math.pi * float(ov.get("turns", 1))
    d.line([(x * SS, y * SS), ((x + r * 0.75 * math.sin(ang)) * SS, (y - r * 0.75 * math.cos(ang)) * SS)], fill=C.RED + (255,), width=3 * SS)
    C.tracked(d, x * SS, (y + r + 40) * SS, ov.get("time", ""), C.font("head_r", 34 * SS), C.WHITE + (255,), 0.08, "ms")
    return C.done(im)

def ov_scale(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); x0, y0 = pos_xy_safe(ov.get("pos", "center"), *OV_SIZES["scale"])
    kk = C.out_cubic(C.clamp(t / 0.6))
    a, b = ov.get("from", "0"), ov.get("to", "0")
    try: va, vb = float(re.sub(r"[^0-9.]", "", str(a)) or 0), float(re.sub(r"[^0-9.]", "", str(b)) or 0)
    except Exception: va, vb = 0, 1
    mx = max(va, vb, 1)
    for i, (lab, val, col) in enumerate([(a, va, C.GREY), (b, vb, C.RED)]):
        bw = 90 * SS; bh = 220 * (val / mx) * kk * SS; bx = (x0 - 160 + i * 240) * SS
        d.rectangle([bx, (y0 + 110) * SS - bh, bx + bw, (y0 + 110) * SS], fill=col + (230,))
        C.tracked(d, bx + bw / 2, (y0 + 150) * SS, str(lab), C.font("head_l", 30 * SS), C.WHITE + (255,), 0.06, "ms")
    return C.done(im)

def ov_split_label(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head_r", 30 * SS)
    for side, txt in (("l", ov.get("left")), ("r", ov.get("right"))):
        if not txt: continue
        x = (SAFE_X + 20) if side == "l" else (W - SAFE_X - 20)
        C.tracked(d, x * SS, (SAFE_Y + 44) * SS, txt.upper(), f, C.WHITE + (230,), 0.1, "ls" if side == "l" else "rs")
    return C.done(im)

def ov_title(ov, t, dur, frame):
    """крупный заголовок, одна-две строки, центр/низ (под окнами windows3); поля — через fit_lines (text_layer)"""
    lines = [ln.upper() for ln in ov.get("text", "").split("\n") if ln][:2]
    k = min(C.clamp(t / 0.4), C.clamp((dur - t) / 0.3) if dur > 0.3 else 1.0)
    y0 = {"center": H * 0.40, "bottom": H - SAFE_Y - 240, "top": SAFE_Y + 100}.get(ov.get("pos", "center"), H * 0.40)
    return C.text_layer(lines, "head", 86, C.WHITE, W / 2, y0, "ms", 0.06, lead=1.15, a=k)

def ov_q(ov, t, dur, frame):
    """растущий знак вопроса"""
    kk = C.out_back(C.clamp(t / 0.5)); a = int(255 * C.clamp(t / 0.3))
    x, y = pos_xy_safe(ov.get("pos", "center"), 260, 260)
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head", max(10, int(240 * kk)) * SS)
    C.tracked(d, x * SS, (y + 90) * SS, "?", f, C.RED + (a,), 0.0, "ms")
    return C.done(im)

def ov_credits(ov, t, dur, frame):
    """титры источников бегут снизу вверх поверх живого кадра, 30px, ДВЕ колонки, за ~9с проходят весь
    список; на последней секунде — затемнение (его команда 27.12, п.10)"""
    items = ov.get("items") or [ln for ln in ov.get("text", "").split("\n") if ln.strip()]
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head_r", 30 * SS)
    half = (len(items) + 1) // 2
    col_l, col_r = items[:half], items[half:]
    step = 58.0; total = max(len(col_l), len(col_r)) * step
    seq_t0 = ov.get("seq_t0")   # сквозной прогон через несколько кадров-плиток (24a+24b), не рестарт с 0
    frac = C.clamp((frame["t0"] + t - seq_t0) / float(ov.get("seq_dur", dur))) if seq_t0 is not None else C.clamp(t / max(dur, 0.1))
    y = (H + 40) - frac * (total + H + 80)
    cx_l, cx_r = W * 0.30, W * 0.70
    for cx, col in ((cx_l, col_l), (cx_r, col_r)):
        for i, ln in enumerate(col):
            yy = y + i * step
            if -step < yy < H + step:
                # тёмная обводка — на светлой/зелёной хронике белый текст без неё терялся (его
                # находка 28.12, F318); тот же приём, что и у подписи «карта условная»
                for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    C.tracked(d, cx * SS + ox * SS, yy * SS + oy * SS, ln, f, (10, 10, 12, 190), 0.04, "ms")
                C.tracked(d, cx * SS, yy * SS, ln, f, C.WHITE + (220,), 0.04, "ms")
    out = C.done(im)
    if ov.get("final") and dur > 1.0 and t > dur - 1.0:   # затемнение на последней секунде — ТОЛЬКО на самом финальном кадре (flag "final")
        kdark = C.clamp((t - (dur - 1.0)) / 1.0)
        black = Image.new("RGBA", (W, H), (0, 0, 0, int(255 * kdark)))
        out = C.over(out.convert("RGBA"), black)
    return out

STATIC_ICON_ANIMS = {"spin", "pulse", "bounce", "open", "fall"}

def ov_icon(ov, t, dur, frame):
    name = ov["name"]; anim = ov.get("anim", "drop"); size = int(ov.get("size", 220))   # ≥180px (его команда 27.12, п.2)
    anim = {"flash": "bounce", "erase": "fall", "strike": "bounce"}.get(anim, anim)
    pos = ov.get("pos", "br")
    if anim in STATIC_ICON_ANIMS and pos not in ("tl", "tr", "bl", "br"):
        # свободная зона: НИКОГДА центр/верх-центр поверх лица — угол (его команда 27.12, п.2)
        pos = "br" if pos in (None, "center", "left", "bottom") else "tr"
    x, y = pos_xy_safe(pos, size, size)
    k = C.clamp(t / 0.5)
    if anim == "arc":
        base_type = (frame or {}).get("base", {}).get("type")
        if base_type == "photo" and "from" not in ov and "to" not in ov:
            # на фото-портрете путь по умолчанию (left→right через H/2) пересекает лицо; первая правка
            # (увести ниже, H-180) тоже не хватило — у тесного портрета (плечи+голова на весь кадр)
            # лицо достаёт почти до низа (найдено на листе K3: спутник лёг на нос/губы, F075, 28.12).
            # Портрет обычно по центру КАДРА ПО ГОРИЗОНТАЛИ — уводим полёт вертикально вдоль правого
            # края, там лица не бывает ни при какой компоновке кадра.
            fx = W - SAFE_X - 120
            p0, p1 = (fx, SAFE_Y + 140), (fx, H - SAFE_Y - 140)
        else:
            p0 = pos_xy(ov.get("from", "left")); p1 = pos_xy(ov.get("to", "right"))
        return I.fly(name, C.clamp(t / max(dur, 0.1)), p0, p1, size=size, trail=True)
    if anim == "march":
        p0 = pos_xy(ov.get("from", "left")); p1 = pos_xy(ov.get("to", "right"))
        return I.column(name, C.clamp(t / max(dur, 0.1)), p0, p1, n=int(ov.get("n", 4)), size=int(size * 0.8))
    if anim == "spin": return I.ikon(name, k, x, y, size=size, ang=(t * 140) % 360, t=t)
    if anim == "pulse": return I.ikon(name, k, x, y, size=size, pulse=1.0, t=t)
    if anim == "bounce": return I.ikon(name, k, x, y, size=size, t=t, drop=140.0)
    if anim == "open": return I.ikon(name, min(1.0, k * 1.6), x, y, size=int(size * (0.3 + 0.7 * k)), t=t)
    if anim == "fall": return I.ikon(name, k, x, y, size=size, t=t, drop=320.0)
    return I.ikon(name, k, x, y, size=size, t=t)

# ── документ (скан/цитата)
def ov_doc(ov, t, dur, frame):
    """карточка-документ: ≥55% ширины кадра, строки 34–38px, подсвеченная строка — на жёлтом/красном
    маркере, скан — читаемый кропнутый фрагмент, не вся страница мелко (его команда 27.12, п.2)"""
    im = C.layer(); anim = ov.get("anim", "fly_in")
    anim = {"fly": "fly_in", "type": "underline", "lamp": "unfold"}.get(anim, anim)   # алиасы из раскадровки (НЕХВАТАЕТ-В-ДВИЖКЕ.md §1)
    k = C.clamp(t / 0.45); kk = C.out_cubic(k)
    n_docs = sum(1 for o in (frame.get("overlays", []) if frame else []) if o.get("type") == "doc")
    cw = int(W * (0.56 if n_docs <= 1 else 0.38))   # два doc рядом (сверка оригинал/перевод) — уже, чтобы не наехали
    ch = int(cw * 440 / 640)
    card = Image.new("RGB", (cw, ch), (225, 219, 203)); cd = ImageDraw.Draw(card)
    if ov.get("file"):
        full = C.foto(ov["file"])
        hl_y = ov.get("hl_y")   # доля высоты страницы, где подсвеченная строка — её команда 27.12, п.1
        if hl_y is not None:
            scan = C.kb(full, 1.0, 0.8, 0.5, float(hl_y), (cw - 50, ch - 140))   # увеличенный фрагмент нужной строки
        else:
            scan = C.cover(full, (cw - 50, ch - 140), cx=0.5, cy=0.32)   # без известной строки — верх листа, не вся страница
        card.paste(scan, (25, 25))
    else:
        f = C.font("serif", 36); lines = C.wrap(ov.get("text", ""), "serif", 36, cw - 90)
        for i, ln in enumerate(lines[:7]): cd.text((45, 36 + i * 46), ln, font=f, fill=(30, 28, 26))
    hl = ov.get("highlight")
    if hl:
        hf = C.font("serif_b", 34); hw = cd.textlength(hl[:60], font=hf)
        mk_y0, mk_y1 = ch - 108, ch - 64
        cd.rectangle([40, mk_y0, 50 + hw, mk_y1], fill=(255, 221, 64))   # жёлтый маркер под строкой
        cd.text((46, ch - 100), hl[:60], font=hf, fill=(140, 20, 16))
        if anim == "underline": cd.line([(46, ch - 60), (46 + min(cw - 90, len(hl) * 19 * kk), ch - 60)], fill=C.RED, width=4)
        if anim == "strike": cd.line([(46, ch - 84), (46 + min(cw - 90, len(hl) * 19) * kk, ch - 84)], fill=C.RED, width=4)
    if ov.get("sub"):
        subf = C.font("serif_i", 26); sub_lines = C.wrap(ov["sub"], "serif_i", 26, cw - 90)   # подпись sub 26px (его команда 27.12, п.1)
        for i, sl in enumerate(sub_lines[:2]): cd.text((45, ch - 44 + i * 28), sl, font=subf, fill=(90, 86, 78))
    shadow, pad = C.shadow_box((cw, ch), blur=24, a=170)
    has_plashka = any(o.get("type") == "plashka" for o in (frame.get("overlays", []) if frame else []))
    x0, y0 = pos_xy_safe(ov.get("pos", "right"), cw, ch)
    x0 -= cw // 2
    y0 = (SAFE_Y + 40) if has_plashka else (y0 - ch // 2)   # не наезжать на plashka снизу (его команда 27.12, п.6)
    if anim == "fly_in": x0 += int((1 - kk) * (W if ov.get("pos") in ("left", "tl", "bl") else -W) * 0.4)
    if anim == "unfold":
        card = card.resize((cw, max(10, int(ch * kk))), Image.LANCZOS); y0 = y0 + (ch - card.size[1]) // 2
        shadow, pad = C.shadow_box(card.size, blur=24, a=170)
    # im — холст C.layer() размером W*SS×H*SS; card/shadow построены в НАТИВНОМ масштабе (cw×ch) —
    # без апскейла на SS карточка после финального C.done() ужималась в SS раз (56% ширины JSON
    # оборачивались ~28% на экране — его слово 27.12: «доведи до 55-60%», баг был именно здесь)
    shadow_ss = shadow.resize((shadow.size[0] * SS, shadow.size[1] * SS), Image.LANCZOS)
    im.alpha_composite(shadow_ss.convert("RGBA"), ((x0 - pad) * SS, (y0 - pad) * SS))
    cardc = card.resize((card.size[0] * SS, card.size[1] * SS), Image.LANCZOS).convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k * 3)))
    im.alpha_composite(cardc, (x0 * SS, y0 * SS))
    if hl and anim == "unfold" and t > 0.5:   # лупа реально ДВИЖЕТСЯ по подсвеченной строке (его команда 27.12, п.1)
        sweep = C.clamp((t - 0.5) / max(dur - 0.5, 0.3))
        hx0, hx1 = x0 + 40, x0 + 50 + min(cw - 90, hw if hl else 0)
        lx = hx0 + (hx1 - hx0) * (0.5 - 0.5 * math.cos(sweep * math.pi * 2.4))
        ly = y0 + ch - 86
        mag = I.ikon("magnifier", 1.0, lx, ly, size=120, t=t)
        if mag is not None: im = C.over(im, mag)
    return C.done(im)

_NTV_STILL_RE = re.compile(r"NTV_Zhivaya_Vanga_20231008_\d+s\.")

def ov_photo_print(ov, t, dur, frame):
    """отпечаток ≥30% ширины кадра — не «почтовая марка» (его команда 27.12, п.2)"""
    im = C.layer(); k = C.clamp(t / 0.4); kk = C.out_cubic(k)
    pw, ph = 600, 740
    photo_src = C.foto(ov["file"])
    if _NTV_STILL_RE.match(ov["file"]):
        # стоп-кадр из эфира НТВ — в самом файле вшиты титр сверху и плашка снизу (та же история,
        # что с видео-источником, F014 на листе K1, 28.12); обрезаем те же доли, что и crop=ntv_b
        iw, ih = photo_src.size
        top, bot = int(ih * 0.16), int(ih * 0.20)
        photo_src = photo_src.crop((0, top, iw, max(top + 1, ih - bot)))
    photo = photo_src.resize((pw - 40, ph - 120), Image.LANCZOS)
    card = Image.new("RGB", (pw, ph), (244, 242, 236)); card.paste(photo, (15, 15))
    x0, y0 = pos_xy_safe(ov.get("pos", "left"), pw, ph); x0 -= pw // 2; y0 -= ph // 2
    anim = ov.get("anim", "slide_in")
    if anim == "slide_in": x0 += int((1 - kk) * (-W * 0.35 if ov.get("pos", "left") in ("left", "tl", "bl") else W * 0.35))
    shadow, pad = C.shadow_box((pw, ph), blur=20, a=150)
    # та же правка SS, что и в ov_doc — иначе отпечаток был вдвое мельче заданных 600px (его слово 27.12,
    # «по-прежнему марка 8%»)
    shadow_ss = shadow.resize((shadow.size[0] * SS, shadow.size[1] * SS), Image.LANCZOS)
    im.alpha_composite(shadow_ss.convert("RGBA"), ((x0 - pad) * SS, (y0 - pad) * SS))
    cardc = card.rotate(-3, expand=True, fillcolor=(0, 0, 0))
    cardc = cardc.resize((cardc.size[0] * SS, cardc.size[1] * SS), Image.LANCZOS).convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k * 3)))
    im.alpha_composite(cardc, ((x0 - (cardc.size[0] // SS - pw) // 2) * SS, (y0 - (cardc.size[1] // SS - ph) // 2) * SS))
    return C.done(im)

# ── диаграмма подлинного голоса — своя полоса внизу, только на слотах
_ENV_CACHE = {}
def _decode_env(path, start, dur):
    key = (path, round(start, 2), round(dur, 2))
    if key in _ENV_CACHE: return _ENV_CACHE[key]
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % start, "-t", "%.3f" % dur,
           "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    try:
        raw = subprocess.run(cmd, capture_output=True).stdout
        a = np.abs(np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0)
    except Exception:
        a = np.zeros(1, np.float32)
    n = 8000 // 50; m = max(1, len(a) // n)
    env = a[:m * n].reshape(m, n).max(axis=1) if m else np.zeros(1, np.float32)
    _ENV_CACHE[key] = env
    return env

def ov_voice_diagram(ov, t, dur, frame):
    """полоса подлинного голоса: красная — Фёдора (по умолчанию), синяя — color="blue" (напр. диктор НТВ);
    label — мелкая подпись слева от полосы (его заказ 27.12). Больше в функции ничего не меняли."""
    n = frame.get("n"); g = golosa().get(n)
    if not g: return None
    env = _decode_env(apath("clips", g["video"]), g["start"], g["dur"])
    col = BLUE if ov.get("color") == "blue" else C.RED
    im = C.layer(); d = ImageDraw.Draw(im)
    x0, x1 = SAFE_X + 40, W - SAFE_X - 40; y = VOICE_Y; h = 26
    i = int(C.clamp(t / max(dur, 0.1)) * len(env))
    k_edge = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    if ov.get("label"):
        C.tracked(d, (x0 - 18) * SS, (y + 8) * SS, ov["label"].upper(), C.font("head_l", 22 * SS), C.WHITE + (int(200 * k_edge),), 0.08, "rs")
    d.line([(x0 * SS, y * SS), (x1 * SS, y * SS)], fill=col + (int(90 * k_edge),), width=1 * SS)
    step = max(1, len(env) // 160)
    for j in range(0, len(env), step):
        v = float(env[j]); px = x0 + (x1 - x0) * j / max(1, len(env) - 1)
        hh = max(1.5, (0.15 + 0.85 * v) * h); fade = 1.0 if j <= i else 0.25
        d.rectangle([(px - 1.4) * SS, (y - hh) * SS, (px + 1.4) * SS, (y + hh) * SS], fill=col + (int(220 * k_edge * fade),))
    return C.done(im)

# ── бегущая строка слов по пословному таймингу (его заказ 27.12). words[].t0/t1 — секунды ЛОКАЛЬНО
# от начала самого наложения (at), как и у t/dur остальных оверлеев этого движка.
RUN_PPS = 230.0   # пикселей в секунду хода строки

def ov_words_run(ov, t, dur, frame):
    words = ov.get("words") or []
    if not words: return None
    col = BLUE if ov.get("color") == "blue" else C.RED
    px = int(ov.get("px", 36))
    pos = ov.get("pos")
    y = pos_xy(pos)[1] if pos else (VOICE_Y - 86)   # по умолчанию — над полосой диаграммы, не пересекается с ней
    k_edge = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.25) if dur > 0.25 else 1.0)
    im = C.layer(); d = ImageDraw.Draw(im)
    for w in words:
        w0, w1 = float(w["t0"]), float(w["t1"]); mid = (w0 + w1) / 2.0
        x = W / 2 + (mid - t) * RUN_PPS
        current = w0 - 0.02 <= t <= w1 + 0.02
        kind, wpx = ("head", int(px * 1.18)) if current else ("head_r", px)
        tw = _text_width(w["w"], kind, wpx, 0.03)
        if x - tw / 2 < SAFE_X or x + tw / 2 > W - SAFE_X: continue   # поля 96/54 — слово целиком или не рисуем
        a = (1.0 if current else (0.45 if t > w1 else 0.60)) * k_edge
        fill = col if current else C.WHITE
        C.tracked(d, x * SS, y * SS, w["w"], C.font(kind, wpx * SS), fill + (int(255 * a),), 0.03, "ms")
    return C.done(im)

# ── таймер обратного отсчёта (его заказ 27.12). Моношрифта в движке нет — каждый символ своей ячейкой
# фиксированной ширины, чтобы цифры не «прыгали»; десятые — случайная цифра каждый раз (мелькают).
def _parse_timer(v):
    if isinstance(v, (int, float)): return float(v)
    s = str(v)
    if ":" in s:
        m, s2 = s.split(":"); return float(m) * 60 + float(s2)
    return float(s)

def _fmt_timer(total):
    neg = total < 0; total = abs(total); m = int(total // 60); s = int(total % 60)
    return "%s%02d:%02d" % ("-" if neg else "", m, s)

def ov_timer(ov, t, dur, frame):
    v0, v1 = _parse_timer(ov.get("from", "0:00")), _parse_timer(ov.get("to", "0:00"))
    frac = C.clamp(t / max(dur, 0.1)); cur = v0 + (v1 - v0) * frac
    rng = np.random.default_rng(int(t * 24) % 97 + (abs(hash(frame.get("id", ""))) % 991))
    full = _fmt_timer(cur) + "." + str(int(rng.integers(0, 10)))
    px = int(ov.get("px", 56))
    cellw = max(_text_width(ch, "head", px, 0.0) for ch in "0123456789:.-") + 4
    box_w, box_h = cellw * 8, px * 1.3
    cx, cy = pos_xy_safe(ov.get("pos", "tr"), box_w, box_h)
    k = min(C.clamp(t / 0.25), C.clamp((dur - t) / 0.2) if dur > 0.2 else 1.0)
    im = C.layer(); d = ImageDraw.Draw(im); f = C.font("head", px * SS)
    x = cx - cellw * len(full) / 2
    for ch in full:
        C.tracked(d, (x + cellw / 2) * SS, cy * SS, ch, f, C.WHITE + (int(255 * k),), 0.0, "ms")
        x += cellw
    return C.done(im)

# ── две шкалы сходства без единой цифры на экране (его заказ 27.12)
def ov_similarity(ov, t, dur, frame):
    rows = (ov.get("rows") or [])[:2]
    bw, bh, gap_row = 320, 30, 56
    cx, cy = pos_xy_safe(ov.get("pos", "center"), bw + 220, gap_row * 2)
    k = C.out_cubic(C.clamp(t / 0.6))
    im = C.layer(); d = ImageDraw.Draw(im)
    top_y = cy - gap_row / 2
    for i, row in enumerate(rows):
        yy = top_y + i * gap_row
        col = {"red": C.RED, "blue": BLUE, "grey": C.GREY2}.get(row.get("color", "red"), C.RED)
        fill = C.clamp(float(row.get("fill", 0.0)))
        bx0, bx1 = cx - bw / 2, cx + bw / 2
        C.tracked(d, (bx0 - 20) * SS, (yy + 8) * SS, str(row.get("label", "")).upper(), C.font("head_l", 24 * SS), C.WHITE + (230,), 0.08, "rs")
        d.rounded_rectangle([bx0 * SS, (yy - bh / 2) * SS, bx1 * SS, (yy + bh / 2) * SS], radius=int(bh / 2 * SS), outline=C.GREY2 + (220,), width=2 * SS)
        fw = bw * fill * k
        if fw > 2:
            d.rounded_rectangle([bx0 * SS, (yy - bh / 2) * SS, (bx0 + fw) * SS, (yy + bh / 2) * SS], radius=int(bh / 2 * SS), fill=col + (230,))
    return C.done(im)

# ── полоса записи из цветных отрезков, срастающихся в сплошную белую (его заказ 27.12)
def ov_segments(ov, t, dur, frame):
    items = ov.get("items") or []
    if not items: return None
    merge_at = float(ov.get("merge_at", 0.6))
    bw, bh = 760, 22
    cx, cy = pos_xy_safe(ov.get("pos", "bottom"), bw + 40, bh + 60)
    bx0 = cx - bw / 2
    total_w = sum(max(0.02, it.get("w", 0.1)) for it in items) or 1.0
    k_merge = C.clamp((t - dur * merge_at) / max(0.3, dur * (1 - merge_at))) if merge_at < 0.999 else 0.0
    im = C.layer(); d = ImageDraw.Draw(im)
    if k_merge >= 0.999:
        d.rounded_rectangle([bx0 * SS, (cy - bh / 2) * SS, (bx0 + bw) * SS, (cy + bh / 2) * SS], radius=int(bh / 2 * SS), fill=C.WHITE + (240,))
    else:
        gap = 10.0 * (1 - k_merge); n = len(items); avail = bw - gap * max(0, n - 1); x = bx0
        for it in items:
            frac = max(0.02, it.get("w", 0.1)) / total_w; seg_w = avail * frac
            col = {"red": C.RED, "white": C.WHITE, "grey": C.GREY2, "blue": BLUE}.get(it.get("color", "grey"), C.GREY2)
            d.rounded_rectangle([x * SS, (cy - bh / 2) * SS, (x + seg_w) * SS, (cy + bh / 2) * SS], radius=int(bh * 0.3 * SS), fill=col + (235,))
            x += seg_w + gap
    if ov.get("sub"):
        C.tracked(d, cx * SS, (cy + bh / 2 + 30) * SS, ov["sub"].upper(), C.font("head_l", 24 * SS), C.GREY + (220,), 0.1, "ms")
    return C.done(im)

# ── метка склейки: белая вспышка на 2 кадра + крупная надпись, уходит вверх и гаснет (его заказ 27.12)
def ov_splice_mark(ov, t, dur, frame):
    at_t = dur * float(ov.get("at", 0.5)); text = ov.get("text", "СКЛЕЙКА"); hold = 0.6
    flash_dur = 2.0 / FPS
    im = C.layer()
    if at_t <= t <= at_t + flash_dur:
        im = Image.new("RGBA", im.size, C.WHITE + (255,))
    if at_t <= t <= at_t + hold:
        kk = C.clamp((t - at_t) / hold); dy = -kk * 140
        a = C.clamp(1.0 - max(0.0, kk - 0.55) / 0.45)
        d = ImageDraw.Draw(im)
        C.tracked(d, W / 2 * SS, (H / 2 + dy) * SS, text.upper(), C.font("head", 90 * SS), C.WHITE + (int(255 * a),), 0.04, "ms")
    return C.done(im)

# ── колодец и живая вода — сквозной образ фильма (его заказ 27.12), по образцу ov_kanat/ov_knopka.
# Всегда поверх живого кадра, полупрозрачно, не больше половины площади; гейт повторов — до 6 показов.
KOLODEC_BOX = (640, 640)
def _log_square(d, cx, cy, half, rows, seed=0):
    for r in range(max(1, rows)):
        yy = cy - (r + 0.5) * (2 * half * 1.1 / 8)
        th = (2 * half * 1.1 / 8) * 0.82
        d.rectangle([(cx - half) * SS, (yy - th / 2) * SS, (cx + half) * SS, (yy + th / 2) * SS], fill=(120, 86, 46, 255), outline=(70, 48, 24, 255), width=2 * SS)

def ov_kolodec(ov, t, dur, frame):
    state = int(ov.get("state", 1))
    bw, bh = KOLODEC_BOX
    cx, cy = pos_xy_safe(ov.get("pos", "right"), bw, bh)
    a_edge = min(C.clamp(t / 0.4), C.clamp((dur - t) / 0.4) if dur > 0.4 else 1.0)
    half = bw * 0.30; base_y = cy + bh * 0.22; top = base_y - half * 1.1
    im = C.layer(); d = ImageDraw.Draw(im)
    if state == 1:   # тёмная вода в срубе, круги от одной капли
        d.rectangle([(cx - half) * SS, top * SS, (cx + half) * SS, base_y * SS], fill=(8, 14, 16, 235))
        _log_square(d, cx, base_y, half, 4, seed=1)
        for i in range(3):
            rr = (t * 55 + i * 45) % 160
            d.ellipse([(cx - rr) * SS, (base_y - half * 0.55 - rr * 0.4) * SS, (cx + rr) * SS, (base_y - half * 0.55 + rr * 0.4) * SS],
                      outline=(150, 180, 200, int(max(0, 150 - rr))), width=2 * SS)
    elif state == 2:   # вода поднимается к краю
        lvl = C.clamp(t / max(dur, 0.1)); wy0 = top + (base_y - top) * (1 - lvl)
        d.rectangle([(cx - half) * SS, wy0 * SS, (cx + half) * SS, base_y * SS], fill=(10, 18, 22, 235))
        _log_square(d, cx, base_y, half, 4, seed=2)
    elif state == 3:   # сруб растёт венец за венцом
        rows = 1 + int(C.clamp(t / max(dur, 0.1)) * 7)
        d.rectangle([(cx - half) * SS, top * SS, (cx + half) * SS, base_y * SS], fill=(8, 14, 16, 200))
        _log_square(d, cx, base_y, half, rows, seed=3)
    elif state == 4:   # один сруб → рядом ещё → зарастают травой → тропинки снова
        ph = C.clamp(t / max(dur, 0.1))
        for i in range(5):
            if ph < 0.4 and i > int(ph / 0.4 * 4): continue
            ang = -0.7 + i * 0.35; ex = cx + math.cos(ang) * half * 2.1 * (i / 4.0); ey = base_y - 30 - 20 * i
            hh = half * (1.0 if i == 0 else 0.5)
            _log_square(d, ex, ey, hh, 4, seed=10 + i)
            d.rectangle([(ex - hh) * SS, (ey - hh * 1.1) * SS, (ex + hh) * SS, ey * SS], outline=(160, 140, 100, 220), width=2 * SS)
            if ph >= 0.55:
                grow = C.clamp((ph - 0.55) / 0.25)
                for gx in range(int(-hh), int(hh), 14):
                    d.line([(ex + gx) * SS, (ey + 3) * SS, (ex + gx + 4) * SS, (ey + 3 - 20 * grow) * SS], fill=(60, 130, 50, int(220 * grow)), width=3 * SS)
            if ph >= 0.8 and i:
                tr = C.clamp((ph - 0.8) / 0.2)
                d.line([(cx) * SS, (base_y + half * 0.2) * SS, (ex) * SS, (ey + hh * 0.5) * SS], fill=(150, 130, 96, int(200 * tr)), width=int(6 * SS))
    elif state == 5:   # гладь воды, отражение неба, одна капля идёт по отражению
        sky = Image.new("RGBA", (int(bw * SS), int(bh * 0.7 * SS)), (0, 0, 0, 0)); skyd = ImageDraw.Draw(sky)
        for yy in range(0, sky.size[1], 4):
            fr = yy / sky.size[1]; skyd.line([(0, yy), (sky.size[0], yy)], fill=(int(60 + 70 * fr), int(90 + 90 * fr), int(120 + 100 * fr), 230))
        im.alpha_composite(sky, (int((cx - half) * SS), int(top * SS)))
        d = ImageDraw.Draw(im); rr = (t * 70) % 200
        d.ellipse([(cx - rr) * SS, (base_y - half * 0.4 - rr * 0.3) * SS, (cx + rr) * SS, (base_y - half * 0.4 + rr * 0.3) * SS],
                  outline=(230, 235, 240, int(max(0, 170 - rr))), width=2 * SS)
    if state != 5:
        d.rectangle([(cx - half) * SS, top * SS, (cx + half) * SS, base_y * SS], outline=(160, 140, 100, 220), width=3 * SS)
    out = C.done(im)
    return C.alpha(out, 0.82 * a_edge)

# ── канат (образ 1962, Р24–Р25) — толстый (≈60px), через весь кадр, узел в центре, тень, волокна дрожат,
# рвётся по одному при tighten (его команда 27.12, п.9)
def ov_kanat(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im); y = H * 0.5; anim = ov.get("anim", "stretch")
    kk = C.clamp(t / max(dur, 0.1)); wig = 5 * math.sin(t * 11)
    ROPE_W = 60
    # тень под канатом (чуть ниже и темнее, смещена)
    d.line([(0 * SS, (y + wig + 10) * SS), (W * SS, (y - wig + 10) * SS)], fill=(0, 0, 0, 140), width=int(ROPE_W * 1.1 * SS))
    d.line([(0 * SS, (y + wig) * SS), (W * SS, (y - wig) * SS)], fill=(92, 72, 44, 255), width=ROPE_W * SS)
    # витые пряди — дрожат заметнее
    for i in range(0, W, 22):
        jx = 5 * math.sin(i * 0.25 + t * 9) + (0 if anim != "tighten" else 3 * math.sin(t * 30 + i))
        yy = y + 22 * math.sin(i * 0.3 + t * 2.2) + jx
        d.line([(i * SS, (yy - ROPE_W * 0.32) * SS), ((i + 11) * SS, (yy + ROPE_W * 0.32) * SS)], fill=(58, 42, 22, 210), width=int(10 * SS))
    cx = W / 2
    if anim == "tighten":
        r = 70 * (1 - 0.3 * kk)
        d.ellipse([(cx - r) * SS, (y - r) * SS, (cx + r) * SS, (y + r) * SS], outline=(26, 18, 10, 255), width=int(ROPE_W * 0.4 * SS))
        if kk > 0.55:   # лопаются по одному
            n_broken = int((kk - 0.55) / 0.45 * 9)
            rng = np.random.default_rng(7)
            for i in range(n_broken):
                ang = rng.uniform(0, 2 * math.pi); L = rng.uniform(40, 130)
                bx, by = cx + math.cos(ang) * r * 0.9, y + math.sin(ang) * r * 0.5
                d.line([(bx * SS, by * SS), ((bx + math.cos(ang) * L) * SS, (by + math.sin(ang) * L) * SS)],
                       fill=(30, 20, 10, 235), width=int(5 * SS))
    else:
        r = 46 + 16 * kk
        d.ellipse([(cx - r) * SS, (y - r) * SS, (cx + r) * SS, (y + r) * SS], outline=(26, 18, 10, 255), width=int(ROPE_W * 0.35 * SS))
    return C.done(im)

# ── карта (светлая подложка, вода темнее суши — в отличие от f005/графита; ГЕЙТЫ: «карты живые»)
LAND = (214, 206, 182); SEA = (46, 66, 92); COAST = (96, 82, 58)   # граница темнее — иначе не видна после супер-сэмплинга
# моря по имени — подписываются 30px, только если видны внутри окна (его команда 27.12, п.5)
NAMED_SEAS = [("ЧЁРНОЕ МОРЕ", 34.5, 43.0), ("КАСПИЙСКОЕ МОРЕ", 50.5, 42.0),
              ("БАЛТИЙСКОЕ МОРЕ", 19.0, 58.5), ("БАРЕНЦЕВО МОРЕ", 40.0, 73.0),
              ("СЕВЕРНЫЙ ЛЕДОВИТЫЙ ОКЕАН", 90.0, 78.5)]
# «вся страна»-масштаб (title содержит «Советский Союз») — окно подогнано РУКАМИ под реальную форму
# бывшего СССР (Балтика—Чукотка, Кавказ—Таймыр), а не авто-центрируется на одной точке «СССР» в центре
# Сибири: там, где бы мы её ни поставили, window вокруг одной точки почти всегда остаётся сплошной
# Россией с границей-«расчёской» в углу — его слово 27.12/28.12, «разберись по-настоящему».
UNION_OKNO = K.Okno(lon=(19.0, 180.0), lat=(34.0, 78.0))

def _window_countries(okno):
    """множество ADMIN-имён admin_0-полигонов, у которых РЕАЛЬНЫЕ точки контура (не просто bbox —
    у огромных стран типа Китая bbox пересекается почти со всем, а сам контур внутри окна не
    показывается ни одним пикселем) лежат внутри окна, и таких точек не одна-две на краю."""
    names = set()
    for ft in K.feats():
        for ring in K.rings(ft):
            if not ring: continue
            rlons = [p[0] for p in ring]; rlats = [p[1] for p in ring]
            if max(rlons) < okno.lon[0] or min(rlons) > okno.lon[1]: continue
            if max(rlats) < okno.lat[0] or min(rlats) > okno.lat[1]: continue
            inside = sum(1 for lo, la in ring if okno.lon[0] <= lo <= okno.lon[1] and okno.lat[0] <= la <= okno.lat[1])
            if inside >= 3:
                names.add(K.name_of(ft))
    return names

def _window_has_context(okno):
    """хотя бы граница другой страны ИЛИ край моря физически внутри окна — иначе панель будет сплошной
    сушей без единой линии (его слово 27.12, п.5: «рисуй границы государств как условные линии республик,
    моря тёмные»)."""
    if len(_window_countries(okno)) >= 2: return True
    return any(okno.lon[0] <= slon <= okno.lon[1] and okno.lat[0] <= slat <= okno.lat[1] for _, slon, slat in NAMED_SEAS)

_OKNO_CACHE = {}
def _okno_for(places, pad=6.0):
    """окно карты: точка/набор точек + отступ pad. Если на пробном окне нет ни одной границы соседней
    страны, ни края моря (вся панель — суша одного государства, например Сибирь или Подмосковье при
    масштабе «СССР»/города) — раздвигаем окно шагами, пока не появится хоть один ориентир, не дальше
    разумного предела (его слово 27.12, п.5)."""
    key = (tuple((round(p["lon"], 3), round(p["lat"], 3)) for p in places), round(pad, 2))
    if key in _OKNO_CACHE: return _OKNO_CACHE[key]
    lons = [p["lon"] for p in places] or [20, 40]; lats = [p["lat"] for p in places] or [40, 60]
    lon0, lon1 = min(lons), max(lons); lat0, lat1 = min(lats), max(lats)
    okno = None
    for p in (pad, pad * 2.4, pad * 4.2, pad * 7.0):
        okno = K.Okno(lon=(lon0 - p, lon1 + p), lat=(lat0 - p * 0.6, lat1 + p * 0.6))
        if _window_has_context(okno): break
    _OKNO_CACHE[key] = okno
    return okno

def _rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return m

def ov_map(ov, t, dur, frame):
    """ПАНЕЛЬ карты поверх живого кадра (его команда 26.12: карта НЕ заменяет кадр) — ≤60% площади,
    левая/правая половина, скруглённые углы, тень; живая база продолжает двигаться под панелью
    (сам кадр темнит compose() через overlay_dim). anim различает поведение: ring·arrow·dashed·arc·
    crack·erase·grid41·pulse."""
    places = ov.get("places", []); routes = ov.get("routes", []); zones = ov.get("zones", [])
    anim = ov.get("anim", "ring"); side = ov.get("pos", "right")
    if not routes and len(places) >= 2 and anim in ("dashed", "arrow", "arc"):
        # контент задаёт маршрут через anim без явного "routes" (ожидая, что точки свяжутся сами) —
        # раньше без явного routes линия вообще не рисовалась (его находка на листе K2: «маршрута не
        # видно», F040 Москва—Алма-Ата). Соединяем places по порядку.
        routes = [[(p["lon"], p["lat"]) for p in places]]
    pw, ph = int(W * 0.58), H - 2 * (SAFE_Y + 50)   # 55–60% ширины (его команда 27.12, п.3)
    _ok = UNION_OKNO if ov.get("scale") == "union" else _okno_for(places)
    okno = K.Okno(lon=_ok.lon, lat=_ok.lat, w=pw, h=ph)
    panel = Image.new("RGB", (pw, ph), SEA); d = ImageDraw.Draw(panel)
    kk = C.clamp(t / 0.6)
    lon_pad, lat_pad = (_ok.lon[1] - _ok.lon[0]) * 0.6, (_ok.lat[1] - _ok.lat[0]) * 0.6
    wide_scale = len(_window_countries(_ok)) >= 2   # окно раздвинулось на несколько стран (п.5)
    # на «вся суша» масштабе граница между похожими по цвету странами иначе пропадает после сжатия
    # панели в превью-плитку контактного листа (его слово 27.12 — лист, не полный кадр, был пустым)
    border_w, border_col = (9, (46, 38, 28)) if wide_scale else (3, COAST)
    feat_pts = {}   # имя страны → все видимые точки (для подписи, если панель оказалась «вся суша»)
    for ft in K.feats():
        name = K.name_of(ft)
        for ring in K.rings(ft):
            if not ring: continue
            rlons = [p[0] for p in ring]; rlats = [p[1] for p in ring]
            if max(rlons) < _ok.lon[0] - lon_pad or min(rlons) > _ok.lon[1] + lon_pad: continue
            if max(rlats) < _ok.lat[0] - lat_pad or min(rlats) > _ok.lat[1] + lat_pad: continue
            pts = okno.pts(ring)
            if not pts: continue
            d.polygon(pts, fill=LAND)   # границы — отдельной толстой линией (polygon outline=1px пропадает после даунсемпла)
            for i in range(len(pts)):
                d.line([pts[i], pts[(i + 1) % len(pts)]], fill=border_col, width=border_w)
            feat_pts.setdefault(name, []).extend(pts)
    panel = panel.filter(ImageFilter.GaussianBlur(0.5))
    geo_labels = []   # (x, y, text) — рисуются в dl ниже вместе с остальными подписями панели
    if wide_scale:
        cand = []
        for name, pts in feat_pts.items():
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            bw, bh = max(xs) - min(xs), max(ys) - min(ys)
            # на «вся страна» окне (union) далёкие мелкие обрезки (Иран, Португалия, край Канады по
            # широте) иначе облепляют края — подписываем только заметные куски и не больше 9 штук
            # (его слово 27.12/28.12: подписи налезали друг на друга)
            if bw < pw * 0.1 or bh < ph * 0.1 or not name: continue   # тонкий обрезок у КРАЯ окна — min(), не and()
            cx_l, cy_l = sum(xs) / len(xs), sum(ys) / len(ys)
            # низ clamp поднят с 40 до 85 — на 40 подпись страны ложилась РЯДОМ С ЗАГОЛОВКОМ панели
            # (тот тоже рисуется у y=40) и визуально сливалась с ним в кашу (его находка на листе K2,
            # «МОСКВА — АЛМА-ОУШ» — это был заголовок, перекрытый словом «РОССИЯ», а не порча текста)
            cx_l = min(max(cx_l, 60), pw - 60); cy_l = min(max(cy_l, 85), ph - 40)
            cand.append((bw * bh, cx_l, cy_l, name.upper()))
        cand.sort(key=lambda c: -c[0])
        for _, cx_l, cy_l, nm in cand[:9]:
            geo_labels.append((cx_l, cy_l, nm))
        for sname, slon, slat in NAMED_SEAS:
            if _ok.lon[0] <= slon <= _ok.lon[1] and _ok.lat[0] <= slat <= _ok.lat[1]:
                sx, sy = okno.xy(slon, slat)
                geo_labels.append((sx, sy, sname))
    lay = Image.new("RGBA", (pw * SS, ph * SS), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    if geo_labels:   # названия стран/морей на «вся суша» окне — 30px, с тёмной обводкой под цвет суши
        gf = C.font("head_l", 30 * SS); ga = int(230 * kk)
        for gx, gy, gtext in geo_labels:
            for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                C.tracked(dl, gx * SS + ox * SS, gy * SS + oy * SS, gtext, gf, (46, 38, 28, ga), 0.08, "ms")
            C.tracked(dl, gx * SS, gy * SS, gtext, gf, C.WHITE + (ga,), 0.08, "ms")
    if anim == "grid41":   # сетка ложится на панель и бледнеет (ссылка на «41 штат», ГЕЙТЫ)
        ga = int(160 * (1 - C.clamp((t - 1.0) / max(dur - 1.0, 0.3))) * C.clamp(t / 0.4))
        cols, rows = 7, 6
        for i in range(cols + 1): dl.line([(i * pw / cols * SS, 0), (i * pw / cols * SS, ph * SS)], fill=C.WHITE + (ga,), width=1 * SS)
        for j in range(rows + 1): dl.line([(0, j * ph / rows * SS), (pw * SS, j * ph / rows * SS)], fill=C.WHITE + (ga,), width=1 * SS)
    if anim == "crack" and not zones:
        # нет явных зон — трещины идут из точки места вдоль видимых границ (его команда 27.12, п.5)
        px0, py0 = (okno.xy(places[0]["lon"], places[0]["lat"]) if places else (pw / 2, ph / 2))
        rng = np.random.default_rng(abs(hash(ov.get("title", ""))) % (2 ** 31))
        n = int(C.clamp(t / max(dur, 0.1)) * 14)
        for i in range(n):
            ang = rng.uniform(0, 2 * math.pi); L = rng.uniform(40, pw * 0.42)
            dl.line([(px0 * SS, py0 * SS), ((px0 + math.cos(ang) * L) * SS, (py0 + math.sin(ang) * L) * SS)], fill=C.WHITE + (200,), width=2 * SS)
    for z in zones:
        pts = okno.pts(z["coords"])
        za = 55 * kk
        if anim == "pulse": za = za * (0.5 + 0.5 * math.sin(t * 3.0))
        if anim == "crack":
            rng = np.random.default_rng(abs(hash(str(z.get("coords"))) ) % (2 ** 31))
            n = int(C.clamp(t / max(dur, 0.1)) * 10)
            cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
            for i in range(n):
                ang = rng.uniform(0, 2 * math.pi); L = rng.uniform(20, pw * 0.25)
                dl.line([(cx * SS, cy * SS), ((cx + math.cos(ang) * L) * SS, (cy + math.sin(ang) * L) * SS)], fill=C.WHITE + (200,), width=2 * SS)
        era = 1.0 if anim != "erase" else C.clamp(1.0 - t / max(dur, 0.1))
        dl.polygon([(x * SS, y * SS) for x, y in pts], fill=C.RED + (int(za * era),), outline=C.RED + (int(180 * kk * era),))
    for r in routes:
        pts = okno.pts(r); dash = ov.get("dashed", True) or anim == "dashed"
        if anim == "arrow":
            frac = C.clamp(t / max(dur, 0.1)); nseg = max(1, int(frac * (len(pts) - 1)))
            for i in range(nseg):
                dl.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=C.RED + (230,), width=4 * SS)
            if nseg < len(pts) - 1:
                x0, y0 = pts[nseg]; x1, y1 = pts[min(nseg + 1, len(pts) - 1)]
                ang = math.atan2(y1 - y0, x1 - x0)
                for da in (-2.5, 2.5):
                    dl.line([(x0 * SS, y0 * SS), ((x0 + 22 * math.cos(ang + da)) * SS, (y0 + 22 * math.sin(ang + da)) * SS)], fill=C.RED + (230,), width=4 * SS)
        elif anim == "arc" and len(pts) >= 2:
            x0, y0 = pts[0]; x1, y1 = pts[-1]; frac = C.clamp(t / max(dur, 0.1))
            mx, my = (x0 + x1) / 2, min(y0, y1) - abs(x1 - x0) * 0.35
            bx = (1 - frac) ** 2 * x0 + 2 * (1 - frac) * frac * mx + frac ** 2 * x1
            by = (1 - frac) ** 2 * y0 + 2 * (1 - frac) * frac * my + frac ** 2 * y1
            dl.line([(x0 * SS, y0 * SS), (bx * SS, by * SS)], fill=C.RED + (160,), width=2 * SS)
            dl.ellipse([(bx - 6) * SS, (by - 6) * SS, (bx + 6) * SS, (by + 6) * SS], fill=C.RED + (255,))
            C.tracked(dl, (bx + 12) * SS, (by - 8) * SS, "%+.0fс" % (t,), C.font("head_l", 20 * SS), C.WHITE + (230,), 0.05)
        else:
            for i in range(len(pts) - 1):
                if dash and i % 2 == 1: continue
                dl.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=C.RED + (int(230 * kk),), width=4 * SS)
    for p in places:
        x, y = okno.xy(p["lon"], p["lat"]); pulse = p.get("pulse", True)
        r0 = 8 + (6 * (0.5 + 0.5 * math.sin(t * 2.4)) if pulse else 0)
        for rr, aa in ((r0 + 22, 40), (r0 + 10, 90), (r0, 255)):
            dl.ellipse([(x - rr) * SS, (y - rr) * SS, (x + rr) * SS, (y + rr) * SS], outline=C.RED + (int(aa * kk),), width=3 * SS)
        if anim == "ring":
            for i in range(3):
                rr = ((t * 60 + i * 40) % 140)
                dl.ellipse([(x - rr) * SS, (y - rr) * SS, (x + rr) * SS, (y + rr) * SS], outline=C.RED + (int(max(0, 160 - rr)),), width=2 * SS)
        dl.ellipse([(x - 5) * SS, (y - 5) * SS, (x + 5) * SS, (y + 5) * SS], fill=C.WHITE + (int(255 * kk),))
        C.tracked(dl, (x + 16) * SS, (y - 10) * SS, p.get("name", "").upper(), C.font("head_l", 30 * SS), C.WHITE + (int(230 * kk),), 0.1)
    title = ov.get("title"); date = ov.get("date")
    if title: C.tracked(dl, 20 * SS, 40 * SS, title.upper(), C.font("head_r", 30 * SS), C.WHITE + (int(230 * kk),), 0.1)
    sub = " · ".join(v for v in (date, "карта условная") if v)
    subf = C.font("head_l", 24 * SS)
    # честная пометка «карта условная» обязана читаться на ЛЮБОМ фоне панели — серый по морю (SEA)
    # почти сливался (его слово 28.12: «не читается»); тёмная обводка как у geo_labels
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        C.tracked(dl, (pw - 20) * SS + ox * SS, (ph - 16) * SS + oy * SS, sub.upper(), subf, (10, 10, 12, int(200 * kk)), 0.1, "rs")
    C.tracked(dl, (pw - 20) * SS, (ph - 16) * SS, sub.upper(), subf, C.WHITE + (int(230 * kk),), 0.1, "rs")
    panel_rgba = Image.alpha_composite(panel.convert("RGBA"), lay.resize((pw, ph), Image.LANCZOS))
    r = 26; mask = _rounded_mask(pw, ph, r); panel_rgba.putalpha(mask)
    kin = C.clamp(t / 0.35)
    x0 = SAFE_X + 40 if side == "left" else W - SAFE_X - 40 - pw
    y0 = SAFE_Y + 50
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow, pad = C.shadow_box((pw, ph), blur=26, a=170)
    out.alpha_composite(shadow.convert("RGBA"), (x0 - pad + int((1 - kin) * 30), y0 - pad))
    panel_rgba.putalpha(Image.eval(panel_rgba.split()[3], lambda a: int(a * kin)))
    out.alpha_composite(panel_rgba, (x0 + int((1 - kin) * 30), y0))
    return out

# ── сквозной образ «кнопка» (ОБРАЗ-КНОПКА.md) — правая треть кадра, поверх притемнённой хроники
def ov_knopka(ov, t, dur, frame):
    """сквозной образ целиком по ОБРАЗ-КНОПКА.md: стол+кромка, кнопка на цилиндре с бликом/пульсом,
    стеклянный колпак с контуром/бликами, ПУСТОЙ СТУЛ слева (виден всегда), шкала состояния над колпаком.
    Жирные контуры и крупные детали — читается даже мелко на листе (его команда 27.12, п.3)."""
    state = int(ov.get("state", 1))
    x0, y0, x1, y1 = 1099.0, 90.0, 1905.0, 990.0   # ≈805×900 — ещё +25% (его команда 27.12, п.5)
    if state == 8:   # финал: образ уменьшен до 40% и сдвинут в угол (ОБРАЗ-КНОПКА.md, показ 8)
        cxr, cyr = (x0 + x1) / 2, (y0 + y1) / 2; sc = 0.4
        x0, x1 = cxr + (x0 - cxr) * sc, cxr + (x1 - cxr) * sc
        y0, y1 = cyr + (y0 - cyr) * sc, cyr + (y1 - cyr) * sc
        dx, dy = (W - SAFE_X - 40) - x1, (H - SAFE_Y - 40) - y1
        x0, x1, y0, y1 = x0 + dx, x1 + dx, y0 + dy, y1 + dy
    im = C.layer(); d = ImageDraw.Draw(im)
    cx, cy = (x0 + x1) / 2, y1 - 170   # центр стола/кнопки
    def P(x, y): return (x * SS, y * SS)
    # стол: тёмно-серая плоскость с бликом и светлой кромкой
    d.rectangle([P(x0, cy + 50), P(x1, cy + 130)], fill=(40, 40, 46, 235))
    d.line([P(x0, cy + 50), P(x1, cy + 50)], fill=(190, 190, 198, 255), width=6 * SS)
    d.line([P(x0 + 20, cy + 70), P(x1 - 20, cy + 70)], fill=(80, 80, 88, 160), width=3 * SS)
    # стул: простой силуэт — спинка, сиденье, ножки (виден ВСЕГДА, кроме уменьшенного финала)
    if state != 8:
        chx = x0 + 95; chy = cy + 40
        d.rectangle([P(chx - 55, chy - 150), P(chx + 55, chy - 20)], outline=(170, 170, 178, 230), width=7 * SS)   # спинка
        d.rectangle([P(chx - 60, chy - 20), P(chx + 60, chy + 20)], fill=(70, 70, 78, 230), outline=(170, 170, 178, 230), width=5 * SS)  # сиденье
        for dx_ in (-48, 48):
            d.line([P(chx + dx_, chy + 20), P(chx + dx_ * 1.15, chy + 95)], fill=(150, 150, 158, 220), width=6 * SS)
    # кнопка: красный диск на чёрном цилиндре, пульсирующее свечение, блик
    glow_r = 150 + 22 * math.sin(t * 2 * math.pi * 0.8)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([P(cx - glow_r, cy - glow_r * 0.7), P(cx + glow_r, cy + glow_r * 0.7)], fill=(204, 34, 30, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(18 * SS)); im.alpha_composite(glow)
    d.ellipse([P(cx - 115, cy - 30), P(cx + 115, cy + 60)], fill=(25, 25, 28, 255))   # цилиндр-основание
    d.ellipse([P(cx - 105, cy - 95), P(cx + 105, cy - 5)], fill=(70, 8, 8, 255), outline=(230, 60, 55, 255), width=4 * SS)
    d.ellipse([P(cx - 100, cy - 90), P(cx + 100, cy - 10)], fill=(214, 40, 36, 255))
    d.ellipse([P(cx - 55, cy - 80), P(cx + 10, cy - 45)], fill=(255, 170, 160, 130))   # блик
    # колпак: стеклянный полусферический контур + два блика-дуги
    dome_a = 230 if state < 7 else 90
    dome_lift = 18 if state == 4 else (75 if state == 7 else 0)
    dr0, dr1 = cx - 150, cx + 150
    dtop, dbot = cy - 230 - dome_lift, cy - 10 - dome_lift
    d.arc([P(dr0, dtop), P(dr1, dbot + (dbot - dtop))], 180, 360, fill=(240, 244, 248, dome_a), width=6 * SS)
    d.arc([P(dr0 + 20, dtop + 15), P(dr1 - 70, dbot - 20)], 200, 260, fill=(255, 255, 255, int(dome_a * 0.6)), width=4 * SS)
    if state == 3:
        d.ellipse([P(cx - 90, dtop + 40), P(cx + 90, dbot - 10)], fill=(225, 238, 248, 70))  # запотевшее стекло
    # шкала состояния над колпаком
    bar_x0, bar_x1 = x0 + 40, x1 - 40; bar_y = y0 + 90
    labels = {1: "", 2: "ДНИ", 3: "ОДНА НОЧЬ", 4: "6 МИНУТ", 5: "", 6: "4–5 МИНУТ", 7: "", 8: ""}
    lab = labels.get(state, "")
    shrink = {1: 1.0, 2: 1.0, 3: 0.6, 4: 0.28, 5: 0.28, 6: 0.14, 7: 0.0, 8: 0.0}.get(state, 1.0)
    bw = (bar_x1 - bar_x0) * max(0.05, shrink)
    blink = (state == 5 and int(t * 2) % 2 == 0)
    d.rectangle([P(bar_x0, bar_y), P(bar_x1, bar_y + 20)], outline=(130, 130, 138, 200), width=3 * SS)
    d.rectangle([P(bar_x0, bar_y), (bar_x0 * SS + bw * SS, (bar_y + 20) * SS)], fill=(236, 236, 240, 255 if not blink else 120))
    if lab: C.tracked(d, bar_x0 * SS, (bar_y - 20) * SS, lab, C.font("head", 52 * SS), C.WHITE + (255,), 0.1)
    if state == 5:
        d.rectangle([P(x1 - 230, y0 + 10), P(x1 - 10, y0 + 90)], outline=(236, 236, 240, 255), width=4 * SS)
        if blink: d.rectangle([P(x1 - 226, y0 + 14), P(x1 - 14, y0 + 86)], fill=(204, 34, 30, 200))
        C.tracked(d, (x1 - 120) * SS, (y0 + 62) * SS, "ПУСК", C.font("head", 44 * SS), C.WHITE + (255,), 0.08, "ms")
    out = C.done(im)
    if state == 4:   # погоны сержанта лежат на стуле (ОБРАЗ-КНОПКА.md, показ 4)
        ep = I.ikon("epaulet", 1.0, x0 + 95, cy + 10, size=130, t=t)
        if ep is not None: out = C.over(out, ep)
    return out

def ov_src_top(ov, t, dur, frame):
    """полоса-перекрытие во всю ширину сверху кадра — закрывает вшитый титр источника насмерть (НЕ
    полупрозрачная, как plashka, а полностью непрозрачная: задача не притемнить, а физически убрать
    чужую надпись, его команда 28.12). Исходник 640×360 — свой кроп (вариант C, ×1,5) дал бы кашу,
    поэтому верх закрывается нашей подписью, а не кропом. Высота 170 — с запасом от замера титра
    (0–130 px по выходному кадру на уже применённом crop=ntv_b) плюс люфт на Ken Burns поверх базы.
    В счёт «≤2 раза» НЕ идёт — это системный элемент как подпись источника внизу (его команда 28.12),
    поэтому тип не входит в TEXT_OVERLAY_TYPES/gate_repeat по замыслу."""
    bh = 170
    im = C.layer(); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W * SS, bh * SS], fill=(8, 8, 10, 255))
    d.rectangle([0, (bh - 5) * SS, W * SS, bh * SS], fill=C.RED + (255,))
    text = ov.get("text", "").upper()
    C.tracked(d, (SAFE_X + 10) * SS, (bh * 0.56) * SS, text, C.font("head_r", 38 * SS), C.WHITE + (255,), 0.08)
    return C.done(im)

OVERLAY = {
    "plashka": ov_plashka, "caption": ov_caption, "word": ov_word, "number": ov_number, "year": ov_year,
    "src_top": ov_src_top,
    "date_strip": ov_date_strip, "map": ov_map, "doc": ov_doc, "photo_print": ov_photo_print, "icon": ov_icon,
    "knopka": ov_knopka, "kanat": ov_kanat, "voice_diagram": ov_voice_diagram, "split_label": ov_split_label,
    "checklist": ov_checklist, "timeline": ov_timeline, "clock": ov_clock, "scale": ov_scale,
    "title": ov_title, "q": ov_q, "credits": ov_credits,
    "words_run": ov_words_run, "timer": ov_timer, "similarity": ov_similarity, "segments": ov_segments,
    "splice_mark": ov_splice_mark, "kolodec": ov_kolodec,
}

DIM_BY_TYPE = {"knopka": 0.5, "map": 0.3, "quote": 0.55, "title": 0.65}  # панели/текстовые кадры
# темнят живую базу под собой, но не гасят совсем (его команда 26.12); quote/title — ЭФИР 28.12 §2:
# «кадр затемняется до 45%/35%» (dim 0.55/0.65 — ДОЛЖЕН превышать прежний потолок 0.45, см. ниже)
MAX_BASE_DIM = 0.66   # жёсткий потолок на ЛЮБОЙ dim базы. Было 0.45 (его слово 27.12, «кадр должен
# читаться как картинка») — закон «ЭФИР» 28.12 (позднее отменяет раннее) прямо требует 45%/35% для
# quote/title, поднимаем потолок ровно настолько, чтобы не срезать эти два новых значения

def overlay_dim(frame):
    dims = [DIM_BY_TYPE[ov["type"]] for ov in frame.get("overlays", []) if ov.get("type") in DIM_BY_TYPE]
    return max(dims) if dims else None

def compose(frame, t_abs):
    t0 = float(frame["t0"]); dur = max(0.1, float(frame["t1"]) - t0); t = t_abs - t0
    base = dict(frame["base"])
    dk = overlay_dim(frame)
    if dk is not None and base.get("type") in ("video", "photo"): base["dim"] = max(base.get("dim", 0.0), dk)
    if base.get("type") in ("video", "photo") and "dim" in base:   # потолок 0.5 — его команда 27.12, п.4
        base["dim"] = min(float(base["dim"]), MAX_BASE_DIM)
    img = render_base(base, t, dur, frame)
    for ov in frame.get("overlays", []):
        at = float(ov.get("at", 0.0)); until = float(ov.get("until", dur))
        if not (at - 0.01 <= t <= until + 0.01): continue
        fn = OVERLAY.get(ov["type"])
        if fn is None: raise SystemExit("ДВИЖОК: неизвестный тип наложения %r (кадр %s)" % (ov.get("type"), frame.get("id")))
        lay = fn(ov, max(0.0, t - at), max(0.05, until - at), frame)
        if lay is not None: img = C.over(img, lay).convert("RGB")
    return C.grain(img, t_abs, 0.03)

def frame_brightness(img):
    """средняя яркость кадра 0..1 — для гейта «чёрный/почти чёрный кадр» (ГЕЙТЫ п.10, его команда 27.12 п.14)"""
    return float(np.asarray(img.convert("L"), dtype=np.float32).mean()) / 255.0

def used_files(frame):
    out = []
    b = frame["base"]
    if b.get("type") in ("video", "photo", "rewind", "split_freeze", "doc"): out.append(b.get("file"))
    for side in ("left", "right"):
        if b.get(side): out.append(b[side].get("file"))
    for it in b.get("items", []) or []:
        if isinstance(it, dict): out.append(it.get("file"))   # windows3; title-scroll даёт строки текста, не файлы
    for c in b.get("cuts", []) or []: out.append(c.get("file"))   # ЭФИР §3 «cuts» — тоже реальные файлы
    for tr in b.get("tracks", []) or []: out.append(tr.get("file"))   # база wave — звук из клипа-источника
    for ov in frame.get("overlays", []):
        if ov.get("file"): out.append(ov["file"])
        for tr in ov.get("tracks", []) or []: out.append(tr.get("file"))
    return [f for f in out if f]

import shot_extra  # noqa: F401 — второй механик (27.12.2026): 18 доп. наложений + flip/circle, OVERLAY мутируется там
import efir  # noqa: F401 — «ЭФИР» (28.12.2026): 8 эфирных наложений + карточные базы + новые движения/грейд
