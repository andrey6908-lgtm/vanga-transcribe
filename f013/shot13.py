#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «СССР вернётся» — ГЕНЕРИК-ДВИЖОК раскадровки (по образцу f011/shot.py, «движок один, раскадровка
— JSON»; копия f005/shot.py с доработками, задание 29.12.2026). Читает f013/raskadrovka.json: список
кадров {id, t0, t1, block, kind, n, base, overlays, sounds, note} (секунды дорожки voice.wav). Кадр =
база (video|photo|none) + список наложений со своим at/until + список звуков {t,name}. Низкоуровневые
кирпичи — f013/engine/ (core.py/karta.py/fx.py — общая библиотека f005/f011), иконки — f013/ikon13.py,
дверь — f013/dver13.py, звуки — f013/zvuk13.py. Гейты — f013/gates13.py (вызываются render13.py ДО рендера).

ДОПУЩЕНИЯ (бриф был неоднозначен в этих местах — взято простейшее прочтение, см. доклад):
 • base.crop — доля кадра ИСХОДНИКА 0..1 {x,y,w,h} (левый верхний угол + ширина/высота), берётся ДО
   Ken Burns; null/отсутствует — весь кадр.
 • motion "slow(0.5)" записывается строкой "slow:0.5" (через двоеточие) — коэффициент скорости чтения
   источника (0.5 — вдвое медленнее); без числа ("slow") — по умолчанию 0.5.
 • overlay "split" — два слова ПОВЕРХ уже разделённого экрана; само разделение — на уровне base
   (base.type == "split", как у f011), а не на уровне overlay (разделение экрана — свойство кадра
   целиком, не наложения).
 • overlay "diagramma" берёт волну голоса либо из golosa.json по номеру реплики frame["n"] (как у
   f011/f005 — так появится, когда другой агент сдаст файл), либо, если в самом наложении явно заданы
   asset/s0 (для проб/теста, пока golosa.json ещё не сдан), — напрямую из этого куска.
 • ap_logo — берётся из f013/katalog_video.json (поле ap_logo у ассета по id) ИЛИ прямо из
   base.ap_logo=true на кадре (для теста/проб без каталога).
"""
import os, sys, math, json, glob, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(HERE, "..", "f009", "engine"))   # движок один на f009/f013 (не плодить копий)
sys.path.insert(0, HERE)
import core as C
import karta as K
import fx
import ikon13 as I
import zvuk13
import dver13
import scena13 as SC   # слой «СЦЕНА» — контейнеры для источников низкого разрешения (30.12.2026)
import tablo as TB      # сквозной предмет F013 — табло/зал/чемоданы + строка пластин (БРИФ-10)
import dvumernoe as DV   # ПРАВКИ-1 разд. Б — настоящие 2D-рисунки вместо текстовых заглушек
from core import SS

W, H = 1920, 1080
FPS = 25
SCENE_LAST = False   # гейт чёрного кадра в render13.py: True, если последний render_base ушёл в СЦЕНУ (30.12)
SAFE_X, SAFE_Y = 96, 54
CAP_Y = H - 230          # подпись хроники/фото — выше полосы диаграммы (поля не пересекаются, ГЕЙТЫ)
VOICE_Y = H - 60
ARCHIV = os.environ["KINO_ARCHIV"]
MIN_PX = 44              # минимальный кегль надписей (≥4% высоты кадра = 43,2px) — базовые ограничения п.1
CAPTION_MIN_PX = 32      # исключение: подпись под фото/хроникой (кто/что · год · источник)


def apath(*p):
    return os.path.join(ARCHIV, *p)


def drift(t, amp=4.0, f=0.6, phase=0.0):
    """лёгкое непрерывное движение — «движение в каждом кадре» для любых надписей/иконок (п.1)."""
    return amp * math.sin(t * 2 * math.pi * f + phase)


# ───────────────────────────────────────── раскадровка: загрузка
def load(path=None):
    path = path or os.path.join(HERE, "raskadrovka.json")
    return sorted(json.load(open(path, encoding="utf-8")), key=lambda f: f["t0"])


def close_gaps(frames, max_gap=1.0):
    """зазоры между соседними планами одного блока (паузы диктора ≤ max_gap с) закрываются —
    t1 плана дотягивается до t0 следующего, чтобы в зазоре картинка держалась, а не падала в чёрный
    (29.12, 7-й круг: frame_at в зазоре возвращал frames[-1] с отрицательным t → чёрный кадр)
    и между блоками (0,8 с) — иначе куски короче дорожки голоса на 10,4 с (7-й круг)."""
    out = sorted(frames, key=lambda f: (int(f.get("block", 0)), float(f["t0"])))
    for a, b in zip(out, out[1:]):
        gap = float(b["t0"]) - float(a["t1"])
        if 0.0 < gap <= max_gap: a["t1"] = float(b["t0"])
    return out


def block_frames(frames, block):
    return close_gaps([f for f in frames if int(f.get("block", 0)) == int(block)])


# ───────────────────────────────────────── каталог видео (другой агент пишет f013/katalog_video.json — не трогать)
_KATALOG = None
def katalog():
    """f013/katalog_video.json пишет другой агент — список {id, asset, ...} (на 29.12 ещё без поля
    ap_logo — добавится позже; читаем как есть, по умолчанию False)."""
    global _KATALOG
    if _KATALOG is None:
        p = os.path.join(HERE, "katalog_video.json")
        raw = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
        _KATALOG = {e["id"]: e for e in raw} if isinstance(raw, list) else raw
    return _KATALOG


# ассеты, про которые его слово 29.12 (4-й круг) прямо говорит «это НЕ АП» (свои нарезки/не-АП хроника)
AP_EXCLUDED_ASSETS = {"sib21", "kremlin_2021_pobeda_committee", "q0Zb8QqXo0A", "yvSpiFvPUP4", "bXNUvrm2VTs", "XptkGHmfIWg"}


def has_ap_logo(base):
    """по умолчанию знак АП есть у ЛЮБОГО архивного видео-ассета (его слово 29.12: «считать ap_logo=true
    для всех... кроме...») — кроме явного base.ap_logo=False, явного списка исключений, и явного поля
    katalog_video.json, если оно появится у другого агента."""
    if "ap_logo" in base: return bool(base["ap_logo"])
    asset = base.get("asset", "")
    if asset in AP_EXCLUDED_ASSETS: return False
    k = katalog().get(asset)
    if k and "ap_logo" in k: return bool(k["ap_logo"])
    return base.get("type") == "video"


AP_ZONE = (W * 0.84, 0.0, float(W), H * 0.11)   # верхние 11% высоты × правые 16% ширины ПОСЛЕ cover (29.12, 4-й круг)
KARTA_TOP = int(H * 0.11) + 14   # панель карты начинается ниже зоны знака АП, не наезжает (29.12, 4-й круг)


# ───────────────────────────────────────── подлинные голоса (golosa.json, timing.json — пишет другой агент)
_GOL = None
def golosa():
    """f013/golosa.json пишет другой агент — список {n, who, src_asset, start, end, ...}, ключ n —
    номер реплики диктора (на 29.12 уже сдан частично, 14 записей)."""
    global _GOL
    if _GOL is None:
        p = os.path.join(HERE, "golosa.json")
        _GOL = {g["n"]: g for g in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else {}
    return _GOL


# ───────────────────────────────────────── разрешение имени ассета: id YouTube (11 знаков, может
# начинаться с «-») ищем по подстроке «_<id>» среди файлов архива — полным id целиком, не по первому
# «_» (его слово 29.12: Олбрайт 02.02.2000 = raw1_-w_KH6Rl6fw.mp4, id = «-w_KH6Rl6fw»). Особые ключи —
# подтверждены по факту в релизе f013-src 29.12: sib21 = kremlin_2021_pobeda_committee.mp4 (Путин
# 20.05.2021); krymG1..3 = hronika_crimea2014_1/2/3.mkv (Крым 2014).
ALIAS_CANDIDATES = {
    "sib21": ["*kremlin_2021_pobeda_committee*"],
    "krymG1": ["*hronika_crimea2014_1.*"],
    "krymG2": ["*hronika_crimea2014_2.*"],
    "krymG3": ["*hronika_crimea2014_3.*"],
}
SCANS_WEB = os.path.join(HERE, "scans_web")   # сканы/снимки лежат прямо в репозитории (не в тарболе
# f013-src) — в checkout Actions они уже есть рядом с кодом (его слово 29.12, 6-й круг:
# svoboda_417216.png и прочие f013/scans_web/*.png).
_ASSET_INDEX = None
def _asset_index():
    global _ASSET_INDEX
    if _ASSET_INDEX is None:
        _ASSET_INDEX = []
        for root_dir in (ARCHIV, SCANS_WEB):
            if not os.path.isdir(root_dir): continue
            for root, _d, files in os.walk(root_dir):
                for fn in files: _ASSET_INDEX.append(os.path.join(root, fn))
    return _ASSET_INDEX


def resolve_asset(asset_id):
    """имя файла хроники/фото/документа по id раскадровки; None — не нашли (гейт падает с понятной ошибкой,
    заглушки нет — его слово/п.5 задания: «нет файла — падение, а не заглушка»)."""
    if asset_id in ALIAS_CANDIDATES:
        for pat in ALIAS_CANDIDATES[asset_id]:
            m = sorted(p for p in _asset_index() if glob.fnmatch.fnmatch(os.path.basename(p), pat))
            if m: return m[0]
        return None
    for p in _asset_index():
        if ("_" + asset_id) in os.path.basename(p) or os.path.basename(p).startswith(asset_id):
            return p
    # фото/документы/звук могут лежать прямо под точным именем (не youtube-id)
    for sub in ("", "photo", "scans", "vrezki", "audio", "foto", "foto_sbor"):
        p = os.path.join(ARCHIV, sub, asset_id)
        if os.path.exists(p): return p
    return None


# ───────────────────────────────────────── видео-декодер (кэш по процессу)
_VIDS = {}
# ───────────────────────────────────────── декодер БЕЗ ffmpeg-масштабирования (п.1, третий круг 29.12:
# «залитый кадр целиком» — куски с ffmpeg-cover всё равно ехали с полями, если леттербокс/пиллербокс
# запечён в самом исходнике; отдаём кадр в НАТИВНОМ разрешении, а cover/кроп/резкость/зерно — в Python)
_VID_PROBE_CACHE = {}
def _probe_video(path):
    if path in _VID_PROBE_CACHE: return _VID_PROBE_CACHE[path]
    out = subprocess.run([C.ffmpeg(), "-nostdin", "-i", path], capture_output=True, text=True).stderr
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", out)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (640, 480)
    md = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", out)
    dur = int(md.group(1)) * 3600 + int(md.group(2)) * 60 + float(md.group(3)) if md else None
    _VID_PROBE_CACHE[path] = (w, h, dur)
    return _VID_PROBE_CACHE[path]


class _Vid9:
    def __init__(self, path, src_start=0.0, fps=FPS):
        self.path = path; self.src_start = src_start; self.fps = max(1.0, fps)
        self.w, self.h, self.dur = _probe_video(path)
        self.p = None; self.i = -1; self.t_open = None; self.last = None; self.eof = False

    def _open(self, t):
        if self.p is not None:
            try: self.p.kill()
            except Exception: pass
        ss = self.src_start + t
        if self.dur: ss = min(ss, max(0.0, self.dur - 0.6))
        self.p = subprocess.Popen([C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % ss,
                                    "-i", self.path, "-vf", "fps=%.3f" % self.fps,
                                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 7)
        self.t_open = t; self.i = -1; self.eof = False

    def at(self, t):
        want = int(round((t - (self.t_open or 0.0)) * self.fps)) if self.t_open is not None else 0
        if self.p is None or want < self.i or want - self.i > self.fps * 3:
            self._open(t); want = 0
        n = self.w * self.h * 3
        while self.i < want and not self.eof:
            raw = self.p.stdout.read(n)
            if len(raw) < n: self.eof = True; break
            self.last = Image.frombytes("RGB", (self.w, self.h), raw); self.i += 1
        return self.last if self.last is not None else Image.new("RGB", (self.w, self.h), (10, 10, 10))

    def kill(self):
        if self.p is not None:
            try: self.p.kill()
            except Exception: pass


def vid(asset_id, path, src_start=0.0, fps_read=FPS):
    """ключ кэша — ID ассета (как в used_files()/close_unused()), не путь — иначе close_unused всегда
    считал декодер «неиспользуемым» и перезапускал его на каждый кадр."""
    key = (asset_id, round(src_start, 2), round(fps_read, 2))
    if key not in _VIDS: _VIDS[key] = _Vid9(path, src_start=src_start, fps=fps_read)
    return _VIDS[key]


def close_unused(keep_files):
    for key in list(_VIDS.keys()):
        if key[0] not in keep_files:
            v = _VIDS.pop(key)
            v.kill()


def _trim_bars(im, thresh=14):
    """снять леттербокс/пиллербокс, запечённый в исходнике, по почти-чёрным полям у краёв; защита от
    перебора — не режем больше половины любой стороны (чтобы не съесть реально тёмный кадр)."""
    arr = np.asarray(im.convert("L"), dtype=np.float32)
    colmean = arr.mean(axis=0); rowmean = arr.mean(axis=1)
    cols = np.where(colmean > thresh)[0]; rows = np.where(rowmean > thresh)[0]
    if len(cols) < 10 or len(rows) < 10: return im
    x0, x1 = int(cols[0]), int(cols[-1]) + 1; y0, y1 = int(rows[0]), int(rows[-1]) + 1
    w, h = im.size
    if x1 - x0 < w * 0.5 or y1 - y0 < h * 0.5: return im
    if x0 == 0 and y0 == 0 and x1 == w and y1 == h: return im
    return im.crop((x0, y0, x1, y1))


def _frame_grain(im, seed, amount=0.02):
    rng = np.random.default_rng(int(seed * 1000) % 99991)
    w, h = im.size
    g = rng.normal(0, 1, (max(1, h // 2), max(1, w // 2))).astype(np.float32)
    g = np.kron(g, np.ones((2, 2), np.float32))[:h, :w]
    a = np.asarray(im.convert("RGB"), np.float32)
    a += g[:, :, None] * amount * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def cover_fit(im, out_w, out_h, crop_y=0.35, t_seed=0.0, trim=True, sharpen=True, grain_amt=0.02, zoom_extra=1.0):
    """режим cover «целиком» (п.1, 29.12): срезать запечённый леттербокс/пиллербокс → масштаб по
    бОльшей стороне (lanczos) → центр по ширине, кроп по высоте со сдвигом crop_y (0 — верх, 1 — низ;
    по умолчанию 0,35 — чуть выше центра, чтобы не резать головы) → лёгкий unsharp → зерно 2%.
    zoom_extra>1 — доп. зум для cut_logo (выгнать чужой знак за край кадра, 29.12, 4-й круг)."""
    if trim: im = _trim_bars(im)
    sw, sh = im.size
    scale = max(out_w / sw, out_h / sh) * zoom_extra
    nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
    im2 = im.resize((nw, nh), Image.LANCZOS)
    x0 = max(0, min(nw - out_w, (nw - out_w) // 2))
    y0 = max(0, min(nh - out_h, int((nh - out_h) * crop_y)))
    im2 = im2.crop((x0, y0, x0 + out_w, y0 + out_h))
    if sharpen: im2 = im2.filter(ImageFilter.UnsharpMask(radius=2, percent=50, threshold=3))
    if grain_amt > 0: im2 = _frame_grain(im2, t_seed, grain_amt)
    return im2


def _parse_motion(motion):
    """"zoom_in"/"zoom_out"/"pan_l"/"pan_r"/"slow"/"slow:0.5" → (вид, параметр замедления либо None)"""
    motion = motion or "zoom_in"
    if motion.startswith("slow"):
        parts = motion.split(":")
        factor = float(parts[1]) if len(parts) > 1 else 0.5
        return "slow", factor
    return motion, None


def _crop_src(im, crop):
    if not crop: return im
    w, h = im.size
    x0 = int(crop.get("x", 0.0) * w); y0 = int(crop.get("y", 0.0) * h)
    cw = max(2, int(crop.get("w", 1.0) * w)); ch = max(2, int(crop.get("h", 1.0) * h))
    x0 = min(max(0, x0), w - 2); y0 = min(max(0, y0), h - 2)
    return im.crop((x0, y0, min(w, x0 + cw), min(h, y0 + ch)))


def motion_img(base_img_fn, t, dur, motion, cx0=0.5, cy0=0.5, size=None):
    """Ken Burns по типу движения (zoom_in/zoom_out/pan_l/pan_r) ПОВЕРХ уже честно залитого (cover)
    изображения; base_img_fn(tt)->PIL.Image размера `size` целиком (для видео и фото интерфейс одинаков)."""
    size = size or (W, H)
    kind, _ = _parse_motion(motion)
    im = base_img_fn(t)
    if kind == "pan_l": return C.kb(im, dur, zoom=0.22 / max(dur, 0.1), cx=0.74 - 0.48 * C.clamp(t / max(dur, 0.1)), cy=cy0, size=size)
    if kind == "pan_r": return C.kb(im, dur, zoom=0.22 / max(dur, 0.1), cx=0.26 + 0.48 * C.clamp(t / max(dur, 0.1)), cy=cy0, size=size)
    if kind == "zoom_out": return C.kb(im, dur - t, zoom=0.14 / max(dur, 0.1), cx=cx0, cy=cy0, size=size)
    return C.kb(im, t, zoom=0.14 / max(dur, 0.1), cx=cx0, cy=cy0, size=size)   # zoom_in / slow (замедление — в выборке кадра источника)


# ───────────────────────────────────────── БАЗА (video | photo | none) — п.1 (29.12, 3-й круг): кадр
# заполняется ЦЕЛИКОМ (cover_fit), split — cover в каждой половине отдельно.
def render_base(base, t, dur, frame, size=None):
    global SCENE_LAST
    SCENE_LAST = False
    out_w, out_h = size or (W, H)
    typ = base.get("type", "none")
    cut_logo = bool(base.get("cut_logo"))
    if "crop_y" in base: crop_y = float(base["crop_y"])
    elif cut_logo: crop_y = 1.0
    elif has_ap_logo(base): crop_y = 0.0   # окно от верхнего края — знак АП целиком, головы целы (п.1, 29.12, 4-й круг)
    else: crop_y = 0.35
    zoom_extra = 1.12 if cut_logo else 1.0
    if typ == "none":
        g = C.noise(out_w, out_h, seed=int(t * 37) % 97, scale=1.0)
        return Image.blend(Image.new("RGB", (out_w, out_h), (5, 5, 6)), g.convert("RGB"), 0.02)
    if typ == "photo":
        asset = base.get("asset")
        path = resolve_asset(asset)
        if not path: raise SystemExit("ДВИЖОК: нет файла фото/документа %r (кадр %s)" % (asset, frame.get("id")))
        im = Image.open(path).convert("RGB")
        low = im.size[0] < 1600   # слой «СЦЕНА» (30.12.2026): фото ниже 1600px — не растягиваем на весь кадр
        if low and not base.get("full") and frame.get("kind") not in ("golos", "split"):
            def _src_img_fn(dt, _im=im):
                return _crop_src(_im, base.get("crop"))
            dk = float(base.get("darken", 0.0))   # ложится ТОЛЬКО на подложку сцены, не на окна (его слово 30.12)
            SCENE_LAST = True
            return SC.scena(frame, base, _src_img_fn, im.size, t, dur, out_w, out_h, dim=dk)
        im = _crop_src(im, base.get("crop"))
        covered = cover_fit(im, out_w, out_h, crop_y=crop_y, t_seed=t, trim=False, zoom_extra=zoom_extra)   # фото не леттербоксим
        img = motion_img(lambda tt: covered, t, dur, base.get("motion"), 0.5, 0.5, size=(out_w, out_h))
        dk = float(base.get("darken", 0.0))
        if dk > 0: img = C.fade(img, 1 - min(dk, 0.65))
        return img
    if typ == "video":
        asset = base.get("asset")
        path = resolve_asset(asset)
        if not path: raise SystemExit("ДВИЖОК: нет куска хроники %r (кадр %s)" % (asset, frame.get("id")))
        kind, slow_factor = _parse_motion(base.get("motion"))
        s0 = float(base.get("s0", 0.0))
        fps_read = FPS * (slow_factor if kind == "slow" else 1.0)
        v = vid(asset, path, src_start=s0, fps_read=max(1.0, fps_read))
        raw = v.at(t)
        low = raw.size[0] < 1000   # слой «СЦЕНА» (30.12.2026): видео ниже 1000px — не растягиваем на весь кадр
        if low and not base.get("full") and frame.get("kind") not in ("golos", "split"):
            fps_r = max(1.0, fps_read)
            def _src_img_fn(dt, _v=v, _asset=asset, _path=path, _s0=s0, _fps=fps_r):
                if dt == 0.0:
                    r = _v.at(t)
                else:
                    vv = vid(_asset, _path, src_start=max(0.0, _s0 + dt), fps_read=_fps)
                    r = vv.at(t)
                return _crop_src(r, base.get("crop"))
            dk = float(base.get("darken", 0.0))   # ложится ТОЛЬКО на подложку сцены, не на окна (его слово 30.12)
            SCENE_LAST = True
            return SC.scena(frame, base, _src_img_fn, raw.size, t, dur, out_w, out_h, dim=dk)
        raw = _crop_src(raw, base.get("crop"))
        covered = cover_fit(raw, out_w, out_h, crop_y=crop_y, t_seed=t, trim=True, zoom_extra=zoom_extra)
        img = motion_img(lambda tt: covered, t, dur, base.get("motion"), 0.5, 0.5, size=(out_w, out_h))
        dk = float(base.get("darken", 0.0))
        if dk > 0: img = C.fade(img, 1 - min(dk, 0.65))
        return img
    if typ == "split":
        lw = out_w // 2; rw = out_w - lw
        L = render_base(base["left"], t, dur, frame, size=(lw, out_h))
        R = render_base(base["right"], t, dur, frame, size=(rw, out_h))
        im = Image.new("RGB", (out_w, out_h), (10, 10, 12)); im.paste(L, (0, 0)); im.paste(R, (lw, 0))
        ImageDraw.Draw(im).rectangle([lw - 2, 0, lw + 2, out_h], fill=(230, 230, 234))
        return im
    # ── сквозной предмет «табло» (БРИФ-10, п.2): T:Sxx -> tablo, Z:... -> zal/chemodany.
    if typ == "tablo":
        st = TB.STATES.get(base["state"], base["state"])
        im = TB.tablo_frame(st, t, base.get("cam", "B"))
        return im.convert("RGB").resize((out_w, out_h), Image.LANCZOS) if im.size != (out_w, out_h) else im.convert("RGB")
    if typ == "zal":
        im = TB.zal(base.get("cam", "A"), t, lyudi=float(base.get("lyudi", 1.0)))
        return im.convert("RGB").resize((out_w, out_h), Image.LANCZOS) if im.size != (out_w, out_h) else im.convert("RGB")
    if typ == "chemodany":
        im = TB.chemodany(t, open=float(base.get("open", 0.0)))
        return im.convert("RGB").resize((out_w, out_h), Image.LANCZOS) if im.size != (out_w, out_h) else im.convert("RGB")
    raise SystemExit("ДВИЖОК: неизвестный тип базы %r (кадр %s)" % (typ, frame.get("id")))


# ───────────────────────────────────────── зоны (для текстовых наложений нижней трети/углов)
def zone_xy(zone):
    return {
        "tl": (SAFE_X + 10, SAFE_Y + 10), "tr": (W - SAFE_X - 10, SAFE_Y + 10),
        "bl": (SAFE_X + 10, H - SAFE_Y - 220), "br": (W - SAFE_X - 10, H - SAFE_Y - 220),
        "bottom": (W // 2, H - SAFE_Y - 180), "top": (W // 2, SAFE_Y + 120), "center": (W // 2, H // 2),
        "left": (SAFE_X + 300, H // 2), "right": (W - SAFE_X - 300, H // 2),
    }.get(zone or "bottom", (W // 2, H // 2))


def _fade_k(t, dur, fi=0.3, fo=0.25):
    return min(C.clamp(t / fi), C.clamp((dur - t) / fo) if dur > fo else 1.0)


def _slovo_anchor_and_x(zone, x, tw):
    """leftanchor/rightanchor/center по зоне + жёсткий клампинг внутрь полей 96/54 — слово никогда
    не обрезается об край кадра ни в одном кадре анимации (otpechatok/pechat центрировались в
    zone_xy("bl") — зоне, задуманной как ЛЕВЫЙ край, из-за чего левая половина слова уходила за
    x<0; решение режиссёра 29.12, 6-й круг, п.5)."""
    if zone in ("bl", "tl", "left"):
        return "ls", C.clamp(x, SAFE_X, W - SAFE_X - tw)
    if zone in ("br", "tr", "right"):
        return "rs", C.clamp(x, SAFE_X + tw, W - SAFE_X)
    return "ms", C.clamp(x, SAFE_X + tw / 2, W - SAFE_X - tw / 2)


# ───────────────────────────────────────── plashka («кто · где · когда»)
def ov_plashka(ov, t, dur, frame):
    """«кто · где · когда» — ВЕСЬ текст, многострочно, если не влезает в поля 96/54 (была беда:
    рисовалась только lines[0] от fit_lines — отсюда «БУДАПЕШТ»/«БИЛЛ» вместо полной строки, п.1,
    6-й круг). На golos-планах (там всегда диаграмма на нижних 96px) зона bl/br/bottom принудительно
    переносится в tl/tr, чтобы не пересекаться с полосой (п.12, 6-й круг)."""
    text = " · ".join(v for v in (ov.get("who"), ov.get("where"), ov.get("when")) if v) or ov.get("text", "")
    text = text.upper()
    zone = ov.get("zone", "bl")
    if frame.get("kind") == "golos" and zone in ("bl", "br", "bottom"):
        zone = "tr" if zone == "br" else "tl"
    karta_pos = next((o.get("pos", "right") for o in frame.get("overlays", []) if o.get("type") == "karta" and not o.get("size")), None)
    if karta_pos in ("left", "right") and zone in ("bl", "br"):   # карта (большая, не small) и
        # plashka не делят один нижний угол — plashka уходит в противоположный (B07_067_1, 6-й круг)
        zone = "bl" if karta_pos == "right" else "br"
    k = _fade_k(t, dur)
    x0, y0 = zone_xy(zone)
    pad_x = 30
    maxw = W - 2 * SAFE_X - 2 * pad_x
    px = MIN_PX
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    lines = C.wrap(text, "head_r", px, maxw, 0.08)
    if len(lines) > 3:
        px = max(32, int(px * 0.8)); lines = C.wrap(text, "head_r", px, maxw, 0.08)
    line_h = px * 1.3
    bh = int(line_h * len(lines) + 24)
    if zone in ("bl", "br", "bottom") and has_diagramma(frame):   # запасной путь, если зона всё же осталась снизу
        y0 = min(y0, VOICE_BAND_Y0 - bh - 14)
    tw = max(C.text_w(d0, ln, C.font("head_r", px * SS), 0.08) / SS for ln in lines)
    bw = min(W - 2 * SAFE_X, tw + 2 * pad_x)
    if zone in ("br", "tr"): x0 -= bw
    yoff = drift(t, 2.0, 0.5)
    im = C.layer(); d = ImageDraw.Draw(im)
    d.rectangle([x0 * SS, (y0 + yoff) * SS, (x0 + bw) * SS, (y0 + yoff + bh) * SS], fill=(8, 8, 10, int(255 * 0.62 * k)))
    d.rectangle([x0 * SS, (y0 + yoff) * SS, (x0 + 6) * SS, (y0 + yoff + bh) * SS], fill=C.RED + (int(255 * k),))
    for i, ln in enumerate(lines):
        yy = y0 + yoff + (i + 1) * line_h - line_h * 0.3
        C.tracked(d, (x0 + pad_x) * SS, yy * SS, ln, C.font("head_r", px * SS), C.WHITE + (int(255 * k),), 0.08)
    return C.done(im)


# ───────────────────────────────────────── slovo (крупное слово: vspyshka|otpechatok|zacherknuto|pechat)
def ov_slovo(ov, t, dur, frame):
    text = ov["text"].upper(); style = ov.get("style", "vspyshka"); zone = ov.get("zone", "center")
    color = {"white": C.WHITE, "red": C.RED}.get(ov.get("color"), C.WHITE)
    px = int(ov.get("px", 150)); x, y = zone_xy(zone)
    if zone in ("left", "right") and any(o.get("type") == "strelki" for o in frame.get("overlays", [])):
        x = W / 2 - 420 if zone == "left" else W / 2 + 420   # вилка-стрелка: подписи у концов
        # веток (±420px от центра), текст уходит НАРУЖУ от центра (anchor зеркалим), не внутрь —
        # «ПРОГНОНАЖИМ» сливались («ПРОГНОЗ»/«НАЖИМ» на B04_043_1, 6-й круг)
        zone = "right" if zone == "left" else "left"
    if zone in ("tl", "tr", "top"):   # клампинг по вертикали для зон-краёв — «АЛЯСКА» резалась
        # сверху (текст поднимается над базовой линией почти на весь px), 6-й круг
        y = max(y, SAFE_Y + px * 0.85)
    if zone in ("top", "center") and any(o.get("type") == "ramka" for o in frame.get("overlays", [])):
        y = max(y, KARTA_TOP + 130 + 70)   # ramka держит верхнюю левую зону — slovo не заезжает на
        # неё, даже с allow_overlap (визуально плохо, не только гейт), B02_020_1, 6-й круг
    k = _fade_k(t, dur, 0.3, 0.25)
    im = C.layer(); d = ImageDraw.Draw(im)
    yy = y + drift(t, 3.0, 0.5)
    if style == "beguschaya":   # бегущая строка, 1-3 ряда с разной скоростью, кегль 64 (решение
        # режиссёра 29.12, 6-й круг, п.5) — движение само по себе, без появления/затухания
        rows = max(1, min(3, int(ov.get("rows", 1)))); speed = float(ov.get("speed", 260))
        px_b = max(MIN_PX, int(ov.get("px", 64)))   # по умолчанию 64, но раскадровка может задать свой (≥44)
        f = C.font("head", px_b * SS); dmeas = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        tw = C.text_w(dmeas, text, f, 0.08) / SS; period = tw + 100.0
        for r in range(rows):
            row_speed = speed * (1.0 + 0.3 * r)
            yy_r = y + (r - (rows - 1) / 2.0) * 90
            off = (t * row_speed) % period
            xx = W + SAFE_X - off
            while xx > -tw - 100:
                C.tracked(d, xx * SS, yy_r * SS, text, f, color + (255,), 0.08, "ls")
                xx -= period
        return C.done(im)
    if style == "padenie":   # буквы падают сверху с замедлением и лёгким отскоком 2px (план 38
        # «УНИЖЕНИЕ», 6-й круг) — каждая буква своя фаза (чуть позже предыдущей)
        f = C.font("head", px * SS)
        tw_full = C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), text, f, 0.08) / SS
        anchor, xd = _slovo_anchor_and_x(zone, x, tw_full)
        x0_ = xd if anchor == "ls" else (xd - tw_full if anchor == "rs" else xd - tw_full / 2)
        dmeas = ImageDraw.Draw(Image.new("RGBA", (4, 4))); cx_ = x0_
        for i, ch in enumerate(text):
            chw = C.text_w(dmeas, ch, f, 0.08)
            tt = C.clamp((t - i * 0.05) / 0.5)
            kk = C.out_back(tt) if tt > 0 else 0.0
            drop = max(0.0, (1 - kk)) * -(H * 0.35)
            bounce = 2 * abs(math.sin(tt * 9)) * (1 - tt) if tt > 0 else 0.0
            if tt > 0:
                C.tracked(d, cx_ * SS, (yy + drop - bounce) * SS, ch, f, color + (int(255 * C.clamp(tt * 3)),), 0.08, "ls")
            cx_ += chw + 0.08 * f.size / SS
        return C.done(im)
    if style == "pechat":   # штамп: удар сверху с перелётом, рамка контуром (как f005 stamp());
        # въезд ≤0,3с (kk из out_back за k≤0,3 почти 1), карта клампится в поля целиком (не только
        # центр), а не центрируется в zone_xy — отсюда обрезанные «ПРЕДИЛА» на зоне bl (п.5, 6-й круг)
        kk = C.out_back(C.clamp(k)); ang = -6 * (1 - kk)
        f = C.font("head", int(px * SS))
        tw = C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), text, f, 0.1) / SS
        w, h = int(tw + 60), int(px * 1.5)
        card = Image.new("RGBA", ((w + 40) * SS, (h + 40) * SS), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
        cd.rectangle([20 * SS, 20 * SS, (20 + w) * SS, (20 + h) * SS], outline=color + (255,), width=6 * SS)
        C.tracked(cd, (20 + w / 2) * SS, (20 + h * 0.78) * SS, text, f, color + (255,), 0.1, "ms")
        card = card.rotate(ang, Image.BICUBIC, expand=True)
        card = card.resize((max(2, int(card.size[0] / SS)), max(2, int(card.size[1] / SS))), Image.LANCZOS)
        cw_, ch_ = card.size
        if zone in ("bl", "tl", "left"): x0 = x
        elif zone in ("br", "tr", "right"): x0 = x - cw_
        else: x0 = x - cw_ / 2
        x0 = C.clamp(x0, SAFE_X, W - SAFE_X - cw_)
        im.alpha_composite(card.convert("RGBA"), (int(x0), int(yy - ch_ / 2)))
        return C.alpha(im, C.clamp(k * 3))
    if style == "zacherknuto":   # слово перечёркнуто красной чертой, дочерчивается
        kk = C.out_cubic(C.clamp(t / max(dur * 0.5, 0.2)))
        tw = C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), text, C.font("head", px * SS), 0.08) / SS
        anchor, xd = _slovo_anchor_and_x(zone, x, tw)
        C.tracked(d, xd * SS, yy * SS, text, C.font("head", px * SS), color + (int(255 * k),), 0.08, anchor)
        lx = tw * kk
        line_x0 = xd if anchor == "ls" else (xd - tw if anchor == "rs" else xd - tw / 2)
        d.line([line_x0 * SS, yy * SS, (line_x0 + lx) * SS, yy * SS], fill=C.RED + (int(255 * k),), width=8 * SS)
        return C.done(im)
    if style == "otpechatok":   # оттиск: двойная экспозиция чуть смещённой копии (эффект печати);
        # всегда с тёмной подложкой 60% — без неё текст терялся на пёстром/жёлто-красном фоне
        # (B04_042_2 «С 1949 ГОДА» на заборе, 6-й круг, п.9)
        f = C.font("head", px * SS)
        tw = C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), text, f, 0.08) / SS
        anchor, xd = _slovo_anchor_and_x(zone, x, tw)
        bx0 = xd if anchor == "ls" else (xd - tw if anchor == "rs" else xd - tw / 2)
        d.rectangle([(bx0 - 20) * SS, (yy - px * 0.9) * SS, (bx0 + tw + 20) * SS, (yy + px * 0.25) * SS], fill=(8, 8, 10, int(255 * 0.6 * k)))
        C.tracked(d, xd * SS + 3 * SS, yy * SS + 3 * SS, text, f, color + (int(110 * k),), 0.08, anchor)
        C.tracked(d, xd * SS, yy * SS, text, f, color + (int(255 * k),), 0.08, anchor)
        return C.done(im)
    # vspyshka (по умолчанию): въезжает снизу с масштабом + белая вспышка на старте
    kk = C.out_cubic(C.clamp(k))
    f = C.font("head", int(px * (0.82 + 0.18 * kk)) * SS)
    tw = C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), text, f, 0.1) / SS
    anchor, xd = _slovo_anchor_and_x(zone, x, tw)
    C.tracked(d, xd * SS, (yy + (1 - kk) * 60) * SS, text, f, color + (int(255 * C.smoother(k)),), 0.1, anchor)
    out = C.done(im)
    if t < 0.12:
        flash = Image.new("RGBA", (W, H), (255, 255, 255, int(160 * (1 - t / 0.12))))
        out = C.over(out, flash)
    return out


# ───────────────────────────────────────── chislo (schetchik | listki | lenta)
def ov_chislo(ov, t, dur, frame):
    mode = ov.get("mode", "schetchik")
    if mode == "schetchik":
        a, b = float(ov.get("a", 0)), float(ov.get("b", 100))
        kk = C.clamp(t / max(dur * 0.92, 0.3)); cur = int(round(a + (b - a) * kk))
        k = _fade_k(t, dur, 0.25, 0.25)
        return C.text_layer([str(cur)], "head", 220, C.RED, W / 2, H / 2 + 70 + drift(t, 4, 0.4), "ms", 0.02, a=k)
    if mode == "polosa":   # подпись + полоса-прогресс убывает за длительность плана (план 41
        # «ДО ВЫБОРОВ 9 МЕСЯЦЕВ», 6-й круг, п.3)
        text = ov.get("text", "").upper(); zone = ov.get("zone", "center")
        x, y = zone_xy(zone); k = _fade_k(t, dur, 0.3, 0.25)
        bw = min(W - 2 * SAFE_X, 900); bh = 14
        im = C.layer(); d = ImageDraw.Draw(im)
        f = C.font("head_r", 56 * SS)
        C.tracked(d, x * SS, (y - 30) * SS, text, f, C.WHITE + (int(255 * k),), 0.05, "ms")
        frac = 1.0 - C.clamp(t / max(dur, 0.1))
        d.rounded_rectangle([(x - bw / 2) * SS, y * SS, (x + bw / 2) * SS, (y + bh) * SS], radius=7 * SS, outline=C.WHITE + (int(200 * k),), width=2 * SS)
        d.rounded_rectangle([(x - bw / 2) * SS, y * SS, (x - bw / 2 + bw * frac) * SS, (y + bh) * SS], radius=7 * SS, fill=C.RED + (int(255 * k),))
        return C.done(im)
    if mode == "lenta":   # лента годов едет; ни одна надпись не выходит за поля 96/54 ни в одном
        # кадре — клампим позицию отрисовки (была обрезана правым краем кадра, п.4, 6-й круг)
        years = ov.get("years", []); speed = float(ov.get("speed", 260.0))
        im = C.layer(); d = ImageDraw.Draw(im); y = H / 2
        f = C.font("head", 150 * SS); dmeas = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        x = W - speed * t + 200; prev_right = -1e9
        for yr in years:
            txt = str(yr); tw = C.text_w(dmeas, txt, f, 0.04) / SS
            if -200 < x < W + 200:
                xi = C.clamp(x, SAFE_X + tw / 2, W - SAFE_X - tw / 2)
                xi = min(W - SAFE_X - tw / 2, max(xi, prev_right + tw / 2 + 24))   # не наезжает на предыдущую (была «19942022»)
                C.tracked(d, xi * SS, y * SS, txt, f, C.WHITE + (230,), 0.04, "ms")
                prev_right = xi + tw / 2
            x += 420
        return C.done(im)
    # listki — листки календаря срываются по одному (как f011 ov_date_strip); плитка ≥320×240,
    # дата ≥64px, красная полоса сверху (была «крошечная карточка» 180×120/36px, п.4, 6-й круг)
    items = ov.get("items") or ov.get("years", []); n = max(1, len(items))
    tile_w0, tile_h0, gap = 320, 240, 24; stripe_h = 44; dd0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    # карточка растёт под текст (до 520×300), перенос на 2 строки + кегль ↓48, если не влезает в
    # одну строку на 320×240 (было: текст просто обрезался — «О ХЕЛЬСИНКИ 28 ДНЕ», 6-й круг, п.1)
    tiles_info = []
    for it in items:
        txt = str(it).upper(); tw_, th_, px_ = tile_w0, tile_h0, 64
        lines = [txt]
        if C.text_w(dd0, txt, C.font("head_r", px_ * SS), 0.03) / SS > tw_ - 30:
            px_ = 48
            lines = C.wrap(txt, "head_r", px_, tw_ - 30, 0.03)[:2]
            if len(lines) > 1 or C.text_w(dd0, lines[0], C.font("head_r", px_ * SS), 0.03) / SS > tw_ - 30:
                tw_, th_ = 520, 300
                lines = C.wrap(txt, "head_r", px_, tw_ - 30, 0.03)[:2]
        tiles_info.append((txt, lines, px_, tw_, th_))
    total_w = sum(ti[3] for ti in tiles_info) + (n - 1) * gap
    zone = ov.get("zone", "center")   # уважать зону (была всегда в центре, падала на лицо — B03_028_2, 6-й круг)
    if zone in ("tl", "bl", "left"): x_start = SAFE_X + 20
    elif zone in ("tr", "br", "right"): x_start = W - SAFE_X - 20 - total_w
    else: x_start = max(SAFE_X + 20, (W - total_w) / 2)
    if zone in ("tl", "tr", "top"): y_mid = SAFE_Y + 180
    elif zone in ("bl", "br", "bottom"): y_mid = H - SAFE_Y - 220
    else: y_mid = H * 0.42
    im = C.layer(); d = ImageDraw.Draw(im)
    step = float(ov.get("stagger", min(0.22, max(0.06, dur / (n + 1)))))
    cx_acc = x_start
    for i, (txt, lines, px_, tile_w, tile_h) in enumerate(tiles_info):
        tt = t - i * step
        x = cx_acc + tile_w / 2; cx_acc += tile_w + gap
        if tt <= 0: continue
        kk = C.out_back(C.clamp(tt / 0.35)); a = int(255 * C.clamp(tt * 3))
        drop = (1 - kk) * -220; rot = (1 - kk) * (-10 if i % 2 else 10)
        y = y_mid + drop
        tile = Image.new("RGBA", (tile_w * SS, tile_h * SS), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        td.rectangle([2 * SS, 2 * SS, (tile_w - 2) * SS, (tile_h - 2) * SS], fill=(235, 230, 214, a), outline=(60, 55, 40, a), width=3 * SS)
        td.rectangle([2 * SS, 2 * SS, (tile_w - 2) * SS, stripe_h * SS], fill=C.RED + (a,))
        f = C.font("head_r", px_ * SS)
        lh = px_ * 1.25; y0_ = stripe_h + (tile_h - stripe_h) / 2 - (len(lines) - 1) * lh / 2 + 24
        for j, ln in enumerate(lines):
            C.tracked(td, tile_w * SS // 2, (y0_ + j * lh) * SS, ln, f, (30, 26, 18, a), 0.03, "ms")
        tile = tile.rotate(rot, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(tile, (int(x * SS - tile.size[0] / 2), int(y * SS - tile.size[1] / 2)))
    return C.done(im)


# ───────────────────────────────────────── dokument (podlet | razvorot | fonar)
def _ov_dokument_citata(ov, t, dur, frame):
    """цитата без скана (нет документа, только перевод) — карточка по размеру текста, не полный
    скан-формат (была «почти пустая карточка», B04_039_1, 6-й круг, п.3). Поля en/ru/podpis (как у
    bloknot) — БЫЛО: код читал только старое "perevod": "EN — RU", кодировщик уже переехал на
    раздельные поля, карточка выходила пустой (п.2, 2-я волна 6-го круга). "perevod" — запасной путь."""
    k = C.clamp(t / 0.45)
    q_en = ov.get("en", ""); q_ru = ov.get("ru", ""); podpis = ov.get("podpis", "")
    if not q_en and not q_ru:
        q_en, _, q_ru = ov.get("perevod", "").partition(" — ")
    pad = 40; maxw = int(W * 0.5) - 2 * pad
    lines_en = C.wrap(q_en, "serif_i", 48, maxw) if q_en else []
    lines_ru = C.wrap(q_ru, "serif", 44, maxw) if q_ru else []
    lines_pod = C.wrap(podpis, "serif", 32, maxw) if podpis else []
    lh_en, lh_ru, lh_pod = 48 * 1.3, 44 * 1.3, 32 * 1.3
    text_h = (len(lines_en) * lh_en + (24 if lines_ru else 0) + len(lines_ru) * lh_ru
              + (24 if lines_pod else 0) + len(lines_pod) * lh_pod)
    cw, ch = int(W * 0.5), int(text_h + 2 * pad)
    card = Image.new("RGB", (cw, ch), (225, 219, 203)); cd = ImageDraw.Draw(card)
    yy_ = pad
    for ln in lines_en:
        cd.text((pad, yy_), ln, font=C.font("serif_i", 48), fill=(40, 34, 26)); yy_ += lh_en
    if lines_ru: yy_ += 24
    for ln in lines_ru:
        cd.text((pad, yy_), ln, font=C.font("serif", 44), fill=(70, 64, 54)); yy_ += lh_ru
    if lines_pod: yy_ += 24
    for ln in lines_pod:
        cd.text((pad, yy_), ln, font=C.font("serif", 32), fill=(120, 114, 102)); yy_ += lh_pod
    pos = ov.get("pos", "center")
    if pos in ("left", "right"):
        x0 = SAFE_X + 20 if pos == "left" else W - SAFE_X - 20 - cw; y0 = H // 2 - ch // 2
    else:
        x, y = zone_xy(pos); x0, y0 = x - cw // 2, y - ch // 2
    shadow, pad_s = C.shadow_box((cw, ch), blur=24, a=170)
    im = C.layer()
    shadow_ss = shadow.resize((shadow.size[0] * SS, shadow.size[1] * SS), Image.LANCZOS)
    im.alpha_composite(shadow_ss.convert("RGBA"), ((x0 - pad_s) * SS, (y0 - pad_s) * SS))
    cardc = card.resize((cw * SS, ch * SS), Image.LANCZOS).convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k * 3)))
    im.alpha_composite(cardc, (x0 * SS, y0 * SS))
    return C.done(im)


def ov_dokument(ov, t, dur, frame):
    style = ov.get("style", "podlet"); k = C.clamp(t / 0.45)
    if not ov.get("asset") and (ov.get("en") or ov.get("ru") or ov.get("perevod")): return _ov_dokument_citata(ov, t, dur, frame)
    word = ov.get("word", "")
    if len(word) > 8: raise SystemExit("ДВИЖОК: dokument.word длиннее 8 букв (%r) — кадр %s" % (word, frame.get("id")))
    pos = ov.get("pos", "right"); half = ov.get("size") == "half"
    # ПРАВКИ-1 разд. В: окно 55-60% кадра (было ~46% — мелко/нечитаемо), показывает ВЫРЕЗКУ
    # (box, доли исходника) под подсветку строки, не страницу целиком.
    cw = int(W * (0.44 if half else 0.58)); ch = int(cw * 440 / 640)
    card = Image.new("RGB", (cw, ch), (225, 219, 203)); cd = ImageDraw.Draw(card)
    asset = ov.get("asset")
    win_w, win_h = cw - 50, ch - 160
    if asset:
        path = resolve_asset(asset)
        if not path: raise SystemExit("ДВИЖОК: нет скана документа %r (кадр %s)" % (asset, frame.get("id")))
        full = Image.open(path).convert("RGB")
        box = ov.get("box")
        if box:
            bw_, bh_ = full.size
            x0c, y0c, x1c, y1c = box
            crop_full = full.crop((int(x0c * bw_), int(y0c * bh_), int(x1c * bw_), int(y1c * bh_)))
            scan = C.cover(crop_full, (win_w, win_h), cx=0.5, cy=0.5)
        else:
            rect = ov.get("rect")
            if rect:
                scan = C.kb(full, 1.0, 0.75, rect.get("x", 0.5), rect.get("y", 0.5), (win_w, win_h))
            else:
                scan = C.cover(full, (win_w, win_h), cx=0.5, cy=0.3)
        card.paste(scan, (25, 25))
        hl_y = ov.get("highlight_y")
        if hl_y is not None:
            hk = C.clamp(t / 0.5)
            hl_h = max(14, int(win_h * 0.09))
            hy = 25 + int(win_h * C.clamp(hl_y)) - hl_h // 2
            hl = Image.new("RGBA", (win_w, hl_h), (0, 0, 0, 0))
            ImageDraw.Draw(hl).rectangle([0, 0, int(win_w * hk), hl_h], fill=(255, 214, 40, 130))
            card2 = card.convert("RGBA"); card2.alpha_composite(hl, (25, hy)); card = card2.convert("RGB")
    if ov.get("perevod"):   # подпись-перевод — как подпись хроники/фото, кегль 32 (документированное исключение)
        for i, ln in enumerate(C.wrap(ov["perevod"], "serif_i", 32, cw - 90)[:2]):
            cd.text((45, ch - 74 + i * 36), ln, font=C.font("serif_i", 32), fill=(90, 86, 78))
    if pos in ("left", "right"):   # у своего края (SAFE_X), не по центру zone_xy — у zone_xy("left"/
        # "right") центр точки на x=396/1524, а card шириной ~883-845px там половиной уходила ЗА
        # КРАЙ КАДРА (пересчитал геометрию для гейта в п.11 и обнаружил: баг был всегда, не только
        # у size=half — попутно чиним оба случая, 6-й круг).
        x0 = SAFE_X + 20 if pos == "left" else W - SAFE_X - 20 - cw
        y0 = H // 2 - ch // 2
    else:
        x0, y0 = zone_xy(pos); x0 -= cw // 2; y0 -= ch // 2
    if style == "podlet": x0 += int((1 - C.out_cubic(k)) * (W * 0.4 if pos in ("left",) else -W * 0.4))
    card_img = card
    if style == "razvorot":
        card_img = card.resize((cw, max(10, int(ch * C.out_cubic(k)))), Image.LANCZOS); y0 = y0 + (ch - card_img.size[1]) // 2
    shadow, pad = C.shadow_box(card_img.size, blur=24, a=170)
    im = C.layer()
    shadow_ss = shadow.resize((shadow.size[0] * SS, shadow.size[1] * SS), Image.LANCZOS)
    im.alpha_composite(shadow_ss.convert("RGBA"), ((x0 - pad) * SS, (y0 - pad) * SS))
    cardc = card_img.resize((card_img.size[0] * SS, card_img.size[1] * SS), Image.LANCZOS).convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k * 3)))
    im.alpha_composite(cardc, (x0 * SS, y0 * SS))
    out = C.done(im)
    if style == "fonar":   # пятно фонаря ходит по документу. БЫЛ КРИТИЧНЫЙ БАГ (блоки 5-6, 6-й
        # круг): fx.lampa() возвращает RGB (теряет альфу прозрачного фона), а голый .convert("RGBA")
        # делает альфу =255 ВЕЗДЕ — весь кадр покрывался непрозрачным «фонарным» чёрным поверх base
        # photo/video. Теперь переносим ИСХОДНУЮ альфу (прозрачно всюду, кроме карточки) обратно.
        orig_alpha = out.split()[3]
        lx = x0 + cw * (0.3 + 0.4 * C.smoother(C.clamp(t / max(dur, 0.1))))
        lit = fx.lampa(out, lx, y0 + ch * 0.4, r=900, dark=0.1, cone=0.85).convert("RGBA")
        lit.putalpha(orig_alpha)
        out = lit
    if word:
        lay = C.text_layer([word.upper()], "head", 70, C.WHITE, x0 + cw // 2, y0 - 50, "ms", 0.06, a=C.clamp(t / 0.3))
        out = C.over(out, lay)
    src_label = ov.get("source_label")
    if src_label:   # ПРАВКИ-1 разд. В: подпись источника под окном
        lay = C.text_layer([src_label], "head_l", 30, C.WHITE, x0 + cw // 2, y0 + ch + 28, "ms", 0.05, a=C.clamp(t / 0.3))
        out = C.over(out, lay)
    return out.convert("RGBA")


# ───────────────────────────────────────── foto (отпечаток: full|third, слева/справа)
def ov_foto(ov, t, dur, frame):
    asset = ov["asset"]; path = resolve_asset(asset)
    if not path: raise SystemExit("ДВИЖОК: нет файла фото %r (кадр %s)" % (asset, frame.get("id")))
    size = ov.get("size", "full"); direction = ov.get("direction", "left")
    frac = 0.98 if size == "full" else 0.33
    pw = int(W * frac * (0.5 if size == "full" else 1.0)) if size == "full" else int(W * frac)
    ph = int(H * 0.72) if size == "full" else int(H * 0.5)
    im = Image.open(path).convert("RGB")
    photo = C.cover(im, (pw - 40, ph - 120))
    card = Image.new("RGB", (pw, ph), (244, 242, 236)); card.paste(photo, (20, 20))
    cap_parts = [v for v in (ov.get("who"), ov.get("year"), ov.get("source")) if v]
    k = C.clamp(t / 0.4); kk = C.out_cubic(k)
    x0 = SAFE_X + 30 if direction == "left" else W - SAFE_X - 30 - pw
    y0 = (H - ph) // 2
    x0 += int((1 - kk) * (-W * 0.4 if direction == "left" else W * 0.4))
    cd = ImageDraw.Draw(card)
    if cap_parts:
        px_cap = max(CAPTION_MIN_PX, 32)
        cd.text((20, ph - 70), " · ".join(cap_parts), font=C.font("serif_i", px_cap), fill=(74, 66, 58))
    shadow, pad = C.shadow_box((pw, ph), blur=20, a=150)
    im2 = C.layer()
    shadow_ss = shadow.resize((shadow.size[0] * SS, shadow.size[1] * SS), Image.LANCZOS)
    im2.alpha_composite(shadow_ss.convert("RGBA"), ((x0 - pad) * SS, (y0 - pad) * SS))
    cardc = card.rotate(-2, expand=True, fillcolor=(0, 0, 0))
    cardc = cardc.resize((cardc.size[0] * SS, cardc.size[1] * SS), Image.LANCZOS).convert("RGBA")
    cardc.putalpha(int(255 * C.clamp(k * 3)))
    im2.alpha_composite(cardc, ((x0 - (cardc.size[0] // SS - pw) // 2) * SS, (y0 - (cardc.size[1] // SS - ph) // 2) * SS))
    return C.done(im2)


# ───────────────────────────────────────── karta (kolco|zona|liniya|ogon|treschina|ladon|punktir|zakras)
LAND = (0x2a, 0x2e, 0x34); SEA = (0x15, 0x17, 0x1a); COAST = (0x3a, 0x3f, 0x47)   # ПРАВКИ-1 Г.7: палитра канала (было бежевая суша/синяя вода)
KM_PER_DEG = 111.0
# моря/океаны — подпись обязательна, если видны в окне (п.2, 29.12, 4-й круг)
NAMED_SEAS = [("БАЛТИЙСКОЕ МОРЕ", 19.0, 58.5), ("ЧЁРНОЕ МОРЕ", 34.5, 43.0), ("БАРЕНЦЕВО МОРЕ", 40.0, 72.0),
              ("СРЕДИЗЕМНОЕ МОРЕ", 18.0, 36.0), ("КАСПИЙСКОЕ МОРЕ", 50.5, 42.0),
              ("СЕВЕРНЫЙ ЛЕДОВИТЫЙ ОКЕАН", 60.0, 78.0), ("ТИХИЙ ОКЕАН", 160.0, 50.0), ("АТЛАНТИЧЕСКИЙ ОКЕАН", -30.0, 40.0)]
SHORT_COUNTRY = {   # длинные официальные названия NAME_RU сокращены для подписи карты (особенно
    # тесно на small-панели 520×380, п.«а», блок 1, 6-й круг)
    "КИТАЙСКАЯ НАРОДНАЯ РЕСПУБЛИКА": "КИТАЙ", "РОССИЙСКАЯ ФЕДЕРАЦИЯ": "РОССИЯ",
    "СОЕДИНЁННЫЕ ШТАТЫ АМЕРИКИ": "США", "СОЕДИНЕННЫЕ ШТАТЫ АМЕРИКИ": "США",
    "ИСЛАМСКАЯ РЕСПУБЛИКА ИРАН": "ИРАН", "РЕСПУБЛИКА КОРЕЯ": "ЮЖНАЯ КОРЕЯ",
    "КОРЕЙСКАЯ НАРОДНО-ДЕМОКРАТИЧЕСКАЯ РЕСПУБЛИКА": "СЕВЕРНАЯ КОРЕЯ",
    "СОЕДИНЁННОЕ КОРОЛЕВСТВО": "ВЕЛИКОБРИТАНИЯ", "ФЕДЕРАТИВНАЯ РЕСПУБЛИКА ГЕРМАНИЯ": "ГЕРМАНИЯ",
}
_OKNO_CACHE = {}


def _window_feature_count(okno):
    """сколько отдельных стран С РУССКИМ НАЗВАНИЕМ (NAME_RU в ne50.geojson — Natural Earth уже несёт
    перевод, отдельный словарь не нужен) видно в окне хотя бы 3 точками; автомасштаб не отпускает окно,
    пока не наберётся ≥2 страны И ≥1 море (п.2, 29.12, 4-й круг — было «≥2 ИЛИ море», мало)."""
    names = set()
    for ft in K.feats():
        for ring in K.rings(ft):
            if not ring: continue
            inside = sum(1 for lo, la in ring if okno.lon[0] <= lo <= okno.lon[1] and okno.lat[0] <= la <= okno.lat[1])
            if inside >= 3:
                nm = ft["properties"].get("NAME_RU")
                if nm: names.add(nm)
    has_sea = any(okno.lon[0] <= slon <= okno.lon[1] and okno.lat[0] <= slat <= okno.lat[1] for _, slon, slat in NAMED_SEAS)
    return len(names), has_sea


def _ne_feat_match(props, codes, name):
    if codes and props.get("ISO_A3") in codes: return True
    if name:
        nm = name.strip().lower()
        for key in ("ADMIN", "NAME", "NAME_EN", "NAME_RU"):
            v = props.get(key)
            if v and str(v).strip().lower() == nm: return True
    return False


def _country_rings(codes=None, name=None):
    """полигоны стран из ne50 по ISO_A3 (countries: ["UKR",...]) или имени (region: "Bosnia and
    Herzegovina") — зона/линия как настоящий контур региона, не прямоугольник (6-й круг)."""
    out = []
    for ft in K.feats():
        if _ne_feat_match(ft.get("properties", {}), codes, name):
            out.extend(K.rings(ft))
    return out


def _okno_for_points(points, zones=None, scale="city", lines=None):
    """автомасштаб: окно подбирается так, чтобы попали точка/зона/линия И ≥2-3 страны И ≥1 море/озеро;
    минимальный охват — 1500км (city) / 3000км (country) по ширине (п.2, 29.12, 4-й круг). БЫЛО:
    учитывались только points — у zona/liniya/punktir/ogon/zakras/treschina/znachki points всегда
    пуст, окно падало на дефолт [20,40]×[40,60] (Европа) — «Сибирь» показывала Чёрное море (п.7а,
    6-й круг). Теперь окно строится по ВСЕМ переданным координатам — точкам, зонам и линиям."""
    all_pts = list(points or [])
    for z in (zones or []): all_pts.extend(z.get("coords", []) or [])
    for ln in (lines or []): all_pts.extend(ln.get("points", []) or [])
    key = (tuple((round(p["lon"], 2), round(p["lat"], 2)) for p in all_pts), scale)
    if key in _OKNO_CACHE: return _OKNO_CACHE[key]
    lons = [p["lon"] for p in all_pts] or [20, 40]; lats = [p["lat"] for p in all_pts] or [40, 60]
    lon0, lon1 = min(lons), max(lons); lat0, lat1 = min(lats), max(lats)
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    min_km = 3000.0 if scale == "country" else 1500.0
    min_deg = min_km / KM_PER_DEG
    span = max(lon1 - lon0, lat1 - lat0, min_deg)
    pad_mult = 1.0; okno = None; best = None; best_score = -1
    for _attempt in range(6):
        half = span / 2 * pad_mult + 2.0
        okno = K.Okno(lon=(cx - half, cx + half), lat=(cy - half * 0.68, cy + half * 0.68))
        n_feat, has_sea = _window_feature_count(okno)
        score = n_feat + (1 if has_sea else 0)
        if score > best_score: best_score, best = score, okno
        if n_feat >= 2 and has_sea: break
        pad_mult *= 1.8
    okno = best
    _OKNO_CACHE[key] = okno
    return okno


def ov_karta(ov, t, dur, frame):
    style = ov.get("style", "kolco"); points = ov.get("points", []); zones = list(ov.get("zones", []) or []); lines = ov.get("lines", [])
    scale = ov.get("scale", "city")
    region_rings = []
    if ov.get("countries"): region_rings += _country_rings(codes=set(ov["countries"]))
    if ov.get("region"): region_rings += _country_rings(name=ov["region"])
    if ov.get("region_poly"): region_rings.append([(p["lon"], p["lat"]) for p in ov["region_poly"]])
    if region_rings:
        zones = zones + [{"name": "", "coords": [{"lon": lo, "lat": la} for (lo, la) in ring]} for ring in region_rings]
    small = ov.get("size") == "small"   # панель 520×380 в углу, подписи 32/28px (п.11, 6-й круг)
    pw, ph = (520, 380) if small else (int(W * 0.48), H - KARTA_TOP - (SAFE_Y + 50))   # ≤50% кадра
    # (была 58% — карта поверх plashka bl, B07_067_1, 6-й круг)
    okno_geo = _okno_for_points(points, zones, scale, lines)
    okno = K.Okno(lon=okno_geo.lon, lat=okno_geo.lat, w=pw, h=ph)
    is_ogon = style == "ogon"   # тёмная панель — «огонь горит в одном месте», не тонкая линия на
    # светлой карте (B13_137_1/B14_145_1, 6-й круг, п.1)
    sea_col = (30, 34, 44) if is_ogon else SEA; land_col = (60, 60, 66) if is_ogon else LAND
    coast_col = (20, 22, 28) if is_ogon else COAST
    panel = Image.new("RGB", (pw, ph), sea_col); d = ImageDraw.Draw(panel)
    land_mask = Image.new("L", (pw, ph), 0); dm = ImageDraw.Draw(land_mask)   # суша=255, море=0 —
    # для zakras (красим ТОЛЬКО сушу, не прямоугольником по всему, включая море, п.1, 6-й круг)
    kk = C.clamp(t / 0.6)
    label_cands = []   # (bbox_area, cx, cy, name) — для подписи 2-3 ориентиров мелким серым (п.7)
    for ft in K.feats():
        for ring in K.rings(ft):
            if not ring: continue
            rlons = [p[0] for p in ring]; rlats = [p[1] for p in ring]
            if max(rlons) < okno.lon[0] - 6 or min(rlons) > okno.lon[1] + 6: continue
            if max(rlats) < okno.lat[0] - 4 or min(rlats) > okno.lat[1] + 4: continue
            pts = okno.pts(ring)
            if not pts: continue
            d.polygon(pts, fill=land_col)
            dm.polygon(pts, fill=255)
            for i in range(len(pts)): d.line([pts[i], pts[(i + 1) % len(pts)]], fill=coast_col, width=2)
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            bw_, bh_ = max(xs) - min(xs), max(ys) - min(ys)
            nm_ru = ft["properties"].get("NAME_RU")   # Natural Earth уже по-русски — свой словарь не нужен (п.2, 29.12, 4-й круг)
            if nm_ru and bw_ > 10 and bh_ > 10:
                label_cands.append((bw_ * bh_, sum(xs) / len(xs), sum(ys) / len(ys), nm_ru.upper()))
    panel = panel.filter(ImageFilter.GaussianBlur(0.4))   # снять «лесенку» после даунсемпла (видна на крупной пробе)
    lay = Image.new("RGBA", (pw * SS, ph * SS), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    line_col = C.RED if ov.get("color", "red") != "blue" else (50, 110, 220)   # п.7б, 6-й круг:
    # толщина 6px со свечением (была почти не видна — 4px, B01_003_1), цвет синий/красный
    glow = Image.new("RGBA", lay.size, (0, 0, 0, 0)); gld = ImageDraw.Draw(glow)
    for ln in lines:
        pts = okno.pts([(p["lon"], p["lat"]) for p in ln.get("points", [])])
        dash = (style == "punktir")
        for i in range(len(pts) - 1):
            if dash and i % 2 == 1: continue
            if style == "ogon":
                frac = C.clamp(t / max(dur, 0.1))
                lit = i / max(1, len(pts) - 1) <= frac
                col = (255, 150, 40) if lit else (70, 40, 30)
                gld.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=col + (200,), width=10 * SS)
                dl.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=col + (255,), width=4 * SS)
                if lit and (i + 1) / max(1, len(pts) - 1) > frac - 1e-6:   # горящий конец — пульс
                    # оранжево-красным свечением 60-120px (не просто тонкая линия, п.1, 6-й круг)
                    tipx, tipy = pts[i + 1]
                    rr = 60 + 60 * (0.5 + 0.5 * math.sin(t * 7.0))
                    gld.ellipse([(tipx - rr) * SS, (tipy - rr) * SS, (tipx + rr) * SS, (tipy + rr) * SS], fill=(255, 120, 30, 160))
                    dl.ellipse([(tipx - 10) * SS, (tipy - 10) * SS, (tipx + 10) * SS, (tipy + 10) * SS], fill=(255, 210, 120, 255))
            else:
                gld.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=line_col + (180,), width=16 * SS)
                dl.line([(pts[i][0] * SS, pts[i][1] * SS), (pts[i + 1][0] * SS, pts[i + 1][1] * SS)], fill=line_col + (int(230 * kk),), width=6 * SS)
    lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(int(6 * SS))))
    dl = ImageDraw.Draw(lay)
    if style == "liniya":   # подписи точек на обоих концах линии обязательны (B08_081_3
        # Новосибирск→Москва без подписей, 6-й круг, п.5)
        for ln in lines:
            for p in ln.get("points", []) or []:
                nm = p.get("name")
                if not nm: continue
                px_, py_ = okno.xy(p["lon"], p["lat"])
                dl.ellipse([(px_ - 5) * SS, (py_ - 5) * SS, (px_ + 5) * SS, (py_ + 5) * SS], fill=C.WHITE + (255,))
                C.tracked(dl, (px_ + 14) * SS, (py_ - 10) * SS, nm.upper(), C.font("head_l", (28 if small else 36) * SS),
                          (40, 40, 40, 255), 0.06, "ls", stroke_width=2 * SS, stroke_fill=C.WHITE + (255,))
    for z in zones:
        pts = okno.pts([(p["lon"], p["lat"]) for p in z.get("coords", [])])
        if not pts: continue
        za = 60 * kk
        if style == "liniya":   # зона/регион обводкой 8px со свечением (countries/region/region_poly,
            # не заливкой) — настоящий контур страны/области, 6-й круг
            glow_poly = Image.new("RGBA", lay.size, (0, 0, 0, 0)); gpd = ImageDraw.Draw(glow_poly)
            ppts = [(px_ * SS, py_ * SS) for px_, py_ in pts]
            gpd.polygon(ppts, outline=line_col + (200,), width=16 * SS)
            lay.alpha_composite(glow_poly.filter(ImageFilter.GaussianBlur(int(6 * SS))))
            dl = ImageDraw.Draw(lay)
            dl.polygon(ppts, outline=line_col + (255,), width=8 * SS)
            continue
        if style == "znachki":   # 5-7 пульсирующих красных точек по периметру зоны (вместо заливки
            # квадратом «войска у границы», п.7в, 6-й круг) — вместо розового квадрата
            n_dots = 6; peri = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
            seg_len = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in peri]; total = sum(seg_len) or 1.0
            for i in range(n_dots):
                dpos = (i / n_dots) * total; acc = 0.0
                for (a, b), L in zip(peri, seg_len):
                    if dpos <= acc + L or L == 0:
                        u = 0 if L == 0 else (dpos - acc) / L
                        px_, py_ = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                        break
                    acc += L
                phase = (t * 1.6 + i * 0.35) % 1.0
                rr = 7 + 5 * (0.5 + 0.5 * math.sin(2 * math.pi * phase))
                dl.ellipse([(px_ - rr) * SS, (py_ - rr) * SS, (px_ + rr) * SS, (py_ + rr) * SS], outline=C.RED + (220,), width=3 * SS)
                dl.ellipse([(px_ - 4) * SS, (py_ - 4) * SS, (px_ + 4) * SS, (py_ + 4) * SS], fill=C.RED + (255,))
            continue
        if style == "treschina":   # трещина (рваная линия с севера на юг) — БЫЛ БАГ: после линий-
            # трещин код проваливался дальше и ВСЁ РАВНО заливал зону сплошным розовым прямоугольником
            # (не было continue) — «розовый прямоугольник» на B02_025_1/B02_026_1, 6-й круг
            rng = np.random.default_rng(abs(hash(str(z.get("coords")))) % (2 ** 31))
            ys = sorted(pts, key=lambda p: p[1]); y_top, y_bot = ys[0][1], ys[-1][1]
            cx0 = sum(p[0] for p in pts) / len(pts)
            n_seg = max(4, int(C.clamp(t / max(dur, 0.1)) * 10))
            prev = (cx0, y_top)
            for i in range(1, n_seg + 1):
                yy_ = y_top + (y_bot - y_top) * i / n_seg
                xx_ = cx0 + rng.uniform(-pw * 0.06, pw * 0.06)
                dl.line([(prev[0] * SS, prev[1] * SS), (xx_ * SS, yy_ * SS)], fill=C.WHITE + (220,), width=6 * SS)
                prev = (xx_, yy_)
            continue
        if style == "lastik":   # границы между countries «стираются» слева направо (B05_046_1, 6-й
            # круг, п.4) — обводка стран с горизонтальной шторкой-прогрессом вместо заливки
            frac = C.clamp(t / max(dur, 0.1))
            xs_all = [p[0] for p in pts]; x_lo, x_hi = min(xs_all), max(xs_all)
            wipe_x = x_lo + (x_hi - x_lo) * frac
            ppts = [(px_ * SS, py_ * SS) for px_, py_ in pts]
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                if min(a[0], b[0]) > wipe_x: continue   # ещё не "стёрто" — сегмент не рисуем
                dl.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS)], fill=line_col + (220,), width=5 * SS)
            continue
        if style == "zakras":   # красим ТОЛЬКО сушу внутри зоны, не прямоугольник целиком (вода
            # не красится, п.1, 6-й круг) — маска land_mask, собранная при отрисовке суши панели
            era = C.clamp(t / max(dur, 0.1))
            fill_layer = Image.new("RGBA", lay.size, (0, 0, 0, 0)); fld = ImageDraw.Draw(fill_layer)
            fld.polygon([(px_ * SS, py_ * SS) for px_, py_ in pts], fill=C.RED + (int(za * era),))
            lm = land_mask.resize(lay.size, Image.NEAREST)
            _, _, _, af = fill_layer.split()
            fill_layer.putalpha(ImageChops.multiply(af, lm))
            lay.alpha_composite(fill_layer)
            dl = ImageDraw.Draw(lay)
            continue
        dl.polygon([(x * SS, y * SS) for x, y in pts], fill=C.RED + (int(za),), outline=C.RED + (int(180 * kk),))
    WARM_GLOW = (255, 176, 86)
    for p in points:
        x, y = okno.xy(p["lon"], p["lat"])
        # тёплое свечение с пульсом у КАЖДОЙ названной точки (его команда 29.12, п.4) — радиус 20→34px за 1с
        gr = 20 + 14 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 1.0))
        dl.ellipse([(x - gr) * SS, (y - gr) * SS, (x + gr) * SS, (y + gr) * SS], outline=(255, 150, 20, 230), width=6 * SS)
        glow_dot = Image.new("RGBA", lay.size, (0, 0, 0, 0)); gdd = ImageDraw.Draw(glow_dot)
        gdd.ellipse([(x - gr) * SS, (y - gr) * SS, (x + gr) * SS, (y + gr) * SS], fill=WARM_GLOW + (70,))
        lay.alpha_composite(glow_dot.filter(ImageFilter.GaussianBlur(int(6 * SS))))
        dl = ImageDraw.Draw(lay)
        if style == "kolco":
            for i in range(3):
                rr = ((t * 60 + i * 40) % 140)
                dl.ellipse([(x - rr) * SS, (y - rr) * SS, (x + rr) * SS, (y + rr) * SS], outline=C.RED + (int(max(0, 160 - rr)),), width=2 * SS)
        if style == "ladon":
            import ikon13 as _I
            hand = _I.ikon("arrow_hand", 1.0, x, y - 40, size=90, t=t, anim="padenie")
            if hand is not None: lay = C.over(lay, hand.crop((0, 0, pw, ph)) if hand.size == (W, H) else hand)
            dl = ImageDraw.Draw(lay)
        dl.ellipse([(x - 5) * SS, (y - 5) * SS, (x + 5) * SS, (y + 5) * SS], fill=C.WHITE + (255,))
        C.tracked(dl, (x + 16) * SS, (y - 12) * SS, p.get("name", "").upper(), C.font("head_l", (32 if small else 44) * SS),
                  (40, 40, 40, 255), 0.08, "ls", stroke_width=2 * SS, stroke_fill=C.WHITE + (255,))
    # подпись страны/моря мелким серым 28px для 2-3 ориентиров — автоматически из geojson (п.7, 29.12);
    # на small-панели — не больше 1 страны + 1 моря, длинные названия сокращены (были «в кучу» на
    # 520×380, п.«а», блок 1, 6-й круг)
    label_cands.sort(key=lambda c: -c[0])
    seen_names = set(); dedup = []
    for cand in label_cands:
        nm = SHORT_COUNTRY.get(cand[3], cand[3])
        if nm in seen_names: continue
        seen_names.add(nm); dedup.append((cand[0], cand[1], cand[2], nm))
    d0lbl = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    def _fits(cx, text, fnt):   # подпись, не влезающая в панель, не рисуется вовсе, не обрезается
        # («…КОЕ МОРЕ» / «ДОВИТЫЙ ОКЕАН», 6-й круг, п.4)
        tw_ = C.text_w(d0lbl, text, fnt, 0.06)
        return 4 <= cx - tw_ / 2 and cx + tw_ / 2 <= pw * SS - 4
    max_country = 1 if small else 3
    for _area, lx, ly, lname in dedup[:max_country]:   # тёмно-серые жирные с белой обводкой (п.7б, 6-й круг)
        f_lbl = C.font("head_l", 28 * SS)
        if not _fits(lx * SS, lname, f_lbl): continue
        C.tracked(dl, lx * SS, ly * SS, lname, f_lbl, (40, 40, 40, 235), 0.06, "ms", stroke_width=2 * SS, stroke_fill=C.WHITE + (235,))
    sea_drawn = 0; max_sea = 1 if small else 3
    for sname, slon, slat in NAMED_SEAS:
        if sea_drawn >= max_sea: break
        if okno.lon[0] <= slon <= okno.lon[1] and okno.lat[0] <= slat <= okno.lat[1]:
            sx, sy = okno.xy(slon, slat)
            f_lbl = C.font("head_l", 28 * SS)
            if not _fits(sx * SS, sname, f_lbl): continue
            C.tracked(dl, sx * SS, sy * SS, sname, f_lbl, (40, 40, 40, 235), 0.06, "ms", stroke_width=2 * SS, stroke_fill=C.WHITE + (235,))
            sea_drawn += 1
    date = ov.get("date")   # «карта условная» ровно один раз — date иногда УЖЕ содержит эту
    # фразу (B10_111_4 и т.п.), раньше дублировали подпись (6-й круг, п.6)
    need_suffix = "карта условная" not in (date or "").lower()
    sub = " · ".join(v for v in (date, "карта условная" if need_suffix else None) if v)
    C.tracked(dl, (pw - 20) * SS, (ph - 16) * SS, sub.upper(), C.font("head_l", CAPTION_MIN_PX * SS), C.GREY + (210,), 0.1, "rs")
    panel_rgba = Image.alpha_composite(panel.convert("RGBA"), lay.resize((pw, ph), Image.LANCZOS))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if small:   # pos — по факту раскадровки чаще left|right|center (как у обычной karta), угол
        # tl|tr|bl|br тоже понимается (решение режиссёра 29.12, 6-й круг, п.11)
        corner = ov.get("pos", "right")
        if corner in ("tl", "tr", "bl", "br"):
            x0 = SAFE_X + 40 if corner in ("tl", "bl") else W - SAFE_X - 40 - pw
            y0 = KARTA_TOP if corner in ("tl", "tr") else H - SAFE_Y - 40 - ph
        else:
            x0 = {"left": SAFE_X + 40, "right": W - SAFE_X - 40 - pw, "center": (W - pw) // 2}.get(corner, W - SAFE_X - 40 - pw)
            y0 = KARTA_TOP
    else:
        x0 = SAFE_X + 40 if ov.get("pos", "right") == "left" else W - SAFE_X - 40 - pw
        y0 = KARTA_TOP
    kin = C.clamp(t / 0.35)
    shadow, pad = C.shadow_box((pw, ph), blur=20, a=170)   # тень 20px (п.7, 29.12)
    out.alpha_composite(shadow.convert("RGBA"), (x0 - pad, y0 - pad))
    panel_rgba.putalpha(Image.eval(panel_rgba.split()[3], lambda a: int(a * kin)))
    out.alpha_composite(panel_rgba, (x0, y0))
    return out


# ───────────────────────────────────────── ikonka
def ov_ikonka(ov, t, dur, frame):
    """name/zone/size/anim; count(1-6)+layout row|column — N копий, появление по одной со сдвигом
    0,15с; head_silhouette с inner_text — бегущая строка кеглем 40 внутри маски силуэта (решение
    режиссёра 29.12, 6-й круг, п.2, п.9).
    Иконки сняты с фильма — его слово 30.12 (кукольный театр); вернуть при новом стиле."""
    return None
    name = ov["name"]; anim = ov.get("anim", "puls"); zone = ov.get("zone", "br"); size = int(ov.get("size", 200))
    if name == "head_silhouette" and ov.get("inner_text"): size = max(size, 420)   # силуэт с бегущей
    # строкой внутри — читаемо только крупно, 420px минимум (B08_079_3, 6-й круг)
    x, y = zone_xy(zone)
    half = size * 0.75   # запас под авто-увеличение силуэта/тень — иконка не режется о край кадра
    # (question_mark в zone=tr резался верхним краем, B07_069_3, 6-й круг)
    x = C.clamp(x, SAFE_X + half, W - SAFE_X - half); y = C.clamp(y, SAFE_Y + half, H - SAFE_Y - half)
    if name == "head_silhouette" and ov.get("inner_text"):
        k = C.clamp(t / 0.5)
        return _head_silhouette_ticker(x, y, size, t, ov["inner_text"], k)
    count = max(1, min(6, int(ov.get("count", 1))))
    if count == 1:
        k = C.clamp(t / 0.5)
        return I.ikon(name, k, x, y, size=size, t=t, anim=anim)
    layout = ov.get("layout", "row"); gap = size * 1.15; total = (count - 1) * gap
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i in range(count):
        ki = C.clamp((t - i * 0.15) / 0.5)
        if ki <= 0: continue
        if layout == "column": xi, yi = x, y - total / 2 + i * gap
        else: xi, yi = x - total / 2 + i * gap, y
        lay = I.ikon(name, ki, xi, yi, size=size, t=t, anim=anim)
        if lay is not None: im.alpha_composite(lay)
    return im


def _head_silhouette_ticker(x, y, size, t, text, k):
    """силуэт head_silhouette как маска, внутри — бегущая строка кеглем 40 (п.9, 6-й круг)."""
    sp = I.sprite("head_silhouette", size, C.WHITE, C.RED)
    bw, bh = sp.size; s = SS
    txt_layer = Image.new("RGBA", (bw * s, bh * s), (0, 0, 0, 0)); d = ImageDraw.Draw(txt_layer)
    f = C.font("head_r", 40 * s)
    tw = C.text_w(d, text.upper(), f, 0.04); period = tw + 60 * s
    off = (t * 150 * s) % period; xx = bw * s - off
    while xx > -tw - 60 * s:
        C.tracked(d, xx, bh * s * 0.58, text.upper(), f, (24, 20, 18, 255), 0.04, "ls")
        xx -= period
    txt_layer = txt_layer.resize((bw, bh), Image.LANCZOS)
    bgfill = Image.new("RGBA", (bw, bh), (235, 230, 220, 255)); bgfill.alpha_composite(txt_layer)
    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); out.paste(bgfill, (0, 0), sp.split()[3])
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(C.alpha(out, k), (int(x - bw / 2), int(y - bh / 2)))
    return lay


# ───────────────────────────────────────── diagramma (красная осциллограмма, только kind=golos)
_ENV_CACHE = {}
def _decode_env(path, start, dur):
    key = (path, round(start, 2), round(dur, 2))
    if key in _ENV_CACHE: return _ENV_CACHE[key]
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % start, "-t", "%.3f" % max(0.2, dur),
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


VOICE_BAND_Y0 = 960.0; VOICE_BAND_Y1 = 1056.0   # полоса 96px (п.2, 29.12, 3-й круг)
VOICE_WINDOW = 6.0   # ±3с вокруг «сейчас»


def has_diagramma(frame):
    return any(ov.get("type") == "diagramma" for ov in frame.get("overlays", []))


# ───────────────────────────────────────── подпись по имени файла (реестр sources*.tsv — на H:,
# в облаке его нет; разбор имени — страховка, чтобы НИКОГДА не показывать «архив·источник см.
# титры», его слово 29.12, 6-й круг): "1994_Boris_Yeltsin_With_President..." → "БОРИС ЕЛЬЦИН · 1994"
CAPTION_NAME_RU = {"yeltsin": "Борис Ельцин", "albright": "Мадлен Олбрайт", "clinton": "Билл Клинтон",
                   "putin": "Владимир Путин", "gore": "Альберт Гор", "kennan": "Джордж Кеннан",
                   "primakov": "Евгений Примаков", "gorbachev": "Михаил Горбачёв", "yuriev": "Юрьев"}


def _caption_from_filename(asset):
    if not asset: return None, None
    m = re.search(r"(19|20)\d{2}", asset)
    year = m.group(0) if m else None
    low = asset.lower()
    who = None
    for key, ru in CAPTION_NAME_RU.items():
        if key in low: who = ru; break
    return who, year


def resolve_caption_fallback(frame):
    """who/year не заданы явно в overlay — ищем ассет (foto/dokument оверлей или base.photo) и
    разбираем имя файла; источник помечаем «по реестру» (не технической заглушкой)."""
    asset = None
    for ov in frame.get("overlays", []):
        if ov.get("type") in ("foto", "dokument") and ov.get("asset"):
            asset = ov["asset"]; break
    if not asset and frame.get("base", {}).get("type") == "photo":
        asset = frame["base"].get("asset")
    who, year = _caption_from_filename(asset)
    if not who and not year: return None, None, None
    return who, year, ("по реестру" if (who or year) else None)


def ov_diagramma(ov, t, dur, frame):
    """полоса 96px (y 960-1056), подложка 55% чёрная, красные столбики-огибающая зеркально вверх-вниз
    от средней линии (ширина 6px, шаг 9px) в окне ±3с вокруг «сейчас» (белая черта по центру), слева
    подпись «ПОДЛИННАЯ ЗАПИСЬ» 32px."""
    if frame.get("kind") != "golos":
        raise SystemExit("ДВИЖОК: diagramma разрешена только на kind=golos (кадр %s)" % frame.get("id"))
    src_path = None; src_start = 0.0; src_dur = dur
    if ov.get("asset"):
        src_path = resolve_asset(ov["asset"]); src_start = float(ov.get("s0", 0.0))
    else:
        g = golosa().get(frame.get("n"))
        if g:
            src_path = resolve_asset(g.get("src_asset")); src_start = float(g.get("start", 0.0))
            src_dur = max(0.2, float(g.get("end", src_start + dur)) - src_start)
    if not src_path: return None
    decode_start = max(0.0, src_start + t - VOICE_WINDOW / 2 - 0.2)
    decode_len = VOICE_WINDOW + 0.4
    env = _decode_env(src_path, decode_start, decode_len)
    esr = 50.0   # частота огибающей в _decode_env (8000/160)
    im = C.layer(); d = ImageDraw.Draw(im)
    x0, x1 = SAFE_X + 40, W - SAFE_X - 40
    y0b, y1b, ymid = VOICE_BAND_Y0, VOICE_BAND_Y1, (VOICE_BAND_Y0 + VOICE_BAND_Y1) / 2
    k = _fade_k(t, dur)
    d.rectangle([x0 * SS, y0b * SS, x1 * SS, y1b * SS], fill=(8, 8, 10, int(255 * 0.55 * k)))
    bar_w, step = 6, 9; half_h = (y1b - y0b) / 2 * 0.88; now_src = src_start + t
    x = x0
    while x < x1:
        frac = (x - x0) / (x1 - x0)
        src_t = now_src - VOICE_WINDOW / 2 + frac * VOICE_WINDOW
        idx = int(round((src_t - decode_start) * esr))
        v = float(env[idx]) if 0 <= idx < len(env) else 0.0
        hh = max(2.0, (0.1 + 0.9 * v) * half_h)
        d.rectangle([x * SS, (ymid - hh) * SS, (x + bar_w) * SS, (ymid + hh) * SS], fill=C.RED + (int(225 * k),))
        x += step
    xmid = (x0 + x1) / 2
    d.line([(xmid * SS, y0b * SS), (xmid * SS, y1b * SS)], fill=C.WHITE + (int(255 * k),), width=3 * SS)
    C.tracked(d, (x0 + 16) * SS, (ymid + 10) * SS, "ПОДЛИННАЯ ЗАПИСЬ", C.font("head_l", 32 * SS), C.WHITE + (int(230 * k),), 0.1)
    return C.done(im)


# ───────────────────────────────────────── ramka (окно записи — подлинная или чужая съёмка)
def ov_ramka(ov, t, dur, frame):
    """подпись (кто·где·дата·«подлинная запись») — в верхней левой зоне, ниже знака AP, 44px, с
    тёмной подложкой; раньше рисовалась под полосой диаграммы (96px) и перекрывалась ею на
    golos-планах — B01_001_1 (п.2, 6-й круг)."""
    im = C.layer(); d = ImageDraw.Draw(im)
    d.rectangle([(SAFE_X - 24) * SS, (SAFE_Y - 16) * SS, (W - SAFE_X + 24) * SS, (H - SAFE_Y + 16) * SS], outline=(236, 236, 240, 230), width=3 * SS)
    parts = [v for v in (ov.get("who"), ov.get("where"), ov.get("when")) if v]
    label = (" · ".join(parts) + (" · «подлинная запись»" if ov.get("original") else "")) if not ov.get("source") else ov["source"]
    label = label.upper()
    k = _fade_k(t, dur)
    x0 = SAFE_X + 10; y0 = KARTA_TOP
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    maxw = W * 0.72   # не шире 72% кадра — иначе длинная строка доходила до знака АП и «резалась
    # логотипом» (B01_001_1, 6-й круг, доклад по блоку 1) — переносим на 2 строки
    lines = C.wrap(label, "head_l", MIN_PX, maxw, 0.1)[:2]
    tw = max(C.text_w(d0, ln, C.font("head_l", MIN_PX * SS), 0.1) / SS for ln in lines)
    bw = min(maxw, tw + 32); line_h = MIN_PX * 1.3; bh = int(line_h * len(lines) + 16)
    d.rectangle([x0 * SS, y0 * SS, (x0 + bw) * SS, (y0 + bh) * SS], fill=(8, 8, 10, int(255 * 0.6 * k)))
    for i, ln in enumerate(lines):
        yy = y0 + (i + 1) * line_h - line_h * 0.28
        C.tracked(d, (x0 + 16) * SS, yy * SS, ln, C.font("head_l", MIN_PX * SS), C.WHITE + (int(240 * k),), 0.1)
    return C.done(im)


# ───────────────────────────────────────── split_label (два слова над уже разделённым экраном)
def ov_split(ov, t, dur, frame):
    """подписи половин — белые с тенью, 56px, по центру верхней части каждой половины (п.3, 29.12,
    4-й круг: были серо-ватые по краям, стали белые по центру)."""
    im = C.layer(); d = ImageDraw.Draw(im); k = _fade_k(t, dur); px = 56
    for side, txt in (("l", ov.get("left")), ("r", ov.get("right"))):
        if not txt: continue
        x = W / 4 if side == "l" else W * 3 / 4; y = SAFE_Y + 70
        f = C.font("head_r", px * SS)
        C.tracked(d, x * SS + 3 * SS, y * SS + 3 * SS, txt.upper(), f, (0, 0, 0, int(180 * k)), 0.08, "ms")
        C.tracked(d, x * SS, y * SS, txt.upper(), f, C.WHITE + (int(240 * k),), 0.08, "ms")
    return C.done(im)


# ───────────────────────────────────────── obraz_dver
def ov_obraz_dver(ov, t, dur, frame):
    state = int(ov["state"]); side = ov.get("side", "right")
    return dver13.dver(state, side, t, dur, word=ov.get("word"), text=ov.get("text"))


# ───────────────────────────────────────── kartochki (ряд карточек, одна подсвечивается/рассыпается/переворачивается)
def _kartochka_card(text, w, h, fill, textcol, border_col, border_w=3, start_px=48):
    s = SS
    card = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=12 * s, fill=fill)
    cd.rounded_rectangle([border_w * s, border_w * s, w * s - 1 - border_w * s, h * s - 1 - border_w * s],
                          radius=10 * s, outline=border_col, width=border_w * s)
    px = start_px
    lines = C.wrap(text.upper(), "head_r", px, w - 60, 0.04)[:3]
    while len(lines) > 3 and px > 44:
        px -= 2; lines = C.wrap(text.upper(), "head_r", px, w - 60, 0.04)[:3]
    y0 = h / 2 - (len(lines) - 1) * px * 0.6
    for j, ln in enumerate(lines):
        C.tracked(cd, w / 2 * s, (y0 + j * px * 1.2) * s, ln, C.font("head_r", px * s), textcol, 0.04, "ms")
    return card.resize((w, h), Image.LANCZOS)


def _scatter_card(im, card, cx, cy, frac):
    """«рассыпается» — 40-60 прямоугольных осколков, падение за 0,8с (frac 0..1)."""
    cw, ch = card.size
    rng = np.random.default_rng(abs(hash((round(cx), round(cy)))) % (2 ** 31))
    n_shards = int(rng.integers(40, 61))
    x0, y0 = cx - cw / 2, cy - ch / 2
    fall = frac ** 1.3; a = max(0.0, 1 - frac)
    if a <= 0: return
    for i in range(n_shards):
        sx = rng.uniform(0, cw - 16); sy = rng.uniform(0, ch - 16)
        sw_ = rng.uniform(14, 34); sh_ = rng.uniform(10, 26)
        shard = card.crop((int(sx), int(sy), int(min(cw, sx + sw_)), int(min(ch, sy + sh_))))
        if shard.size[0] < 2 or shard.size[1] < 2: continue
        dx = rng.uniform(-1, 1) * 170 * fall; dy = 280 * fall * fall + rng.uniform(-20, 20)
        ang = rng.uniform(-200, 200) * fall
        shard = shard.convert("RGBA").rotate(ang, expand=True)
        al = shard.split()[3].point(lambda v: int(v * a))
        shard.putalpha(al)
        im.alpha_composite(shard, (int(x0 + sx + dx), int(y0 + sy + dy)))


def ov_kartochki(ov, t, dur, frame):
    """ряд карточек по центру, скругление 12px, текст белым, тёмная подложка 70%, тонкая светлая
    рамка; появление по одной со сдвигом 0,15с («щелчок»); подсветка выбранной — тёплая рамка;
    рассыпается — осколки; переворачивается — сжатие по ширине с другим текстом (п.4, 29.12, 3-й
    круг). size: normal (360×200, текст ≥48px, по умолчанию) | small (240×130, текст 44px — для
    рядов из 4-5+ карточек, чтобы не вылезать за поля 96/54, п. «а», 5-й круг). highlight — список
    индексов (несколько карточек сразу), highlight_index — старое поле с одним индексом (оба
    принимаются)."""
    items = ov["items"]; effect = ov.get("effect", "podsvetka")
    hi_list = set(ov["highlight"]) if ov.get("highlight") is not None else set()
    if ov.get("highlight_index") is not None: hi_list.add(ov["highlight_index"])
    n = len(items)
    # size="small" — явно от режиссёра; иначе — автоподбор: 5+ карточек нормального размера не
    # влезают в поля 96/54 (360×200 на 5 штук = ровно ширина кадра) — сами уходим на small, не падаем
    # в гейте «ПОЛЯ» (страховка движка, не решение за режиссёра — размер карточки, не их число/текст).
    small = ov.get("size") == "small" or (ov.get("size") is None and n * 360 + (n - 1) * 30 > W - 2 * SAFE_X)
    cw, ch = (240, 130) if small else (360, 200); gap = 20 if small else 30
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    total_w = n * cw + (n - 1) * gap; x_start = W / 2 - total_w / 2
    zone = ov.get("zone", "top")   # top|center|bottom — по умолчанию верхняя треть, не на лицо в кадре (п.6, 29.12, 4-й круг)
    cy = {"top": H * 0.22, "center": H / 2, "bottom": H * 0.78}.get(zone, H * 0.22)
    scatter_at = float(ov.get("scatter_at", dur * 0.55))
    fillc = (10, 10, 12, int(255 * 0.70)); warm_border = (230, 196, 120, 255); plain_border = (214, 214, 220, 170)
    for i, text in enumerate(items):
        k = C.clamp((t - i * 0.15) / 0.2)
        if k <= 0: continue
        cx = x_start + i * (cw + gap) + cw / 2
        is_hi = i in hi_list
        border = warm_border if (is_hi and effect == "podsvetka") else plain_border
        if is_hi and effect == "rassypka" and t > scatter_at:
            frac = C.clamp((t - scatter_at) / 0.8)
            if frac >= 1.0: continue
            card = _kartochka_card(text, cw, ch, fillc, C.WHITE + (255,), border, start_px=44 if small else 48)
            _scatter_card(im, card, cx, cy, frac)
            continue
        text_show = text; scale_w = 1.0
        if is_hi and effect == "perevorot":
            p = C.clamp(t / max(dur, 0.1))
            scale_w = max(0.02, abs(1 - 2 * p) if p < 0.5 else abs(2 * p - 1))
            text_show = text if p < 0.5 else ov.get("alt_text", text)
        kk = C.out_back(k)
        card = _kartochka_card(text_show, cw, ch, fillc, C.WHITE + (255,), border, start_px=44 if small else 48)
        if scale_w < 0.999:
            card = card.resize((max(2, int(cw * scale_w)), ch), Image.LANCZOS)
        dim = 0.45 if (hi_list and not is_hi and effect == "podsvetka") else 1.0   # остальные карточки
        # гаснут, когда есть подсветка нескольких (highlight списком), п.5, 6-й круг
        cardc = card.copy(); cardc.putalpha(card.split()[3].point(lambda v: int(v * C.clamp(kk * 3) * dim)))
        yy = cy + (1 - kk) * 40
        im.alpha_composite(cardc, (int(cx - cardc.size[0] / 2), int(yy - ch / 2)))
    return im


# ───────────────────────────────────────── puzyr (пустой пузырь речи у точки/зоны)
def _point_from_spec(spec):
    """from/to у puzyr — зона ("zone") ИЛИ прямоугольник в пикселях кадра ("rect": {x,y,w,h},
    как у obvodka/volna/dve_ramki — по факту раскадровки, не долями)."""
    if "zone" in spec: return zone_xy(spec["zone"])
    r = spec.get("rect", spec)
    return (float(r["x"]) + float(r.get("w", 0.0)) / 2, float(r["y"]) + float(r.get("h", 0.0)) / 2)


def _bubble_img(w, h):
    s = SS; w = max(2, w); h = max(2, h)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=24 * s, fill=(250, 250, 252, 235), outline=(40, 40, 44, 235), width=3 * s)
    d.polygon([(w * 0.3 * s, (h - 4) * s), (w * 0.55 * s, (h - 4) * s), (w * 0.4 * s, (h + 30) * s)], fill=(250, 250, 252, 235))
    return im.resize((w, h), Image.LANCZOS)


def ov_puzyr(ov, t, dur, frame):
    """пустой пузырь речи у точки/зоны; from/to (зона или rect) — перелёт по дуге за 0,8с; pop —
    лопается на 10 осколков в конце показа (решение режиссёра 29.12, 6-й круг, п.7)."""
    w, h = 280, 190   # было 220×150 — «мелкий пузырь» ~120px на пробе (B08_076_2/B08_086_1, 6-й круг)
    frm, to = ov.get("from"), ov.get("to")
    if frm and to:
        p0 = _point_from_spec(frm); p1 = _point_from_spec(to)
        kk = C.smoother(C.clamp(t / 0.8))
        bul = -130 * 4 * kk * (1 - kk)
        x = p0[0] + (p1[0] - p0[0]) * kk; y = p0[1] + (p1[1] - p0[1]) * kk + bul
        k = C.out_back(C.clamp(t / 0.3))
    else:
        zone = ov.get("zone", "tr"); x, y = zone_xy(zone); y += drift(t, 3.0, 0.5)
        k = C.out_back(C.clamp(t / 0.4))
    if k <= 0: return None
    if ov.get("pop"):
        pop_start = max(0.4, dur - 0.8)
        if t >= pop_start:
            frac = C.clamp((t - pop_start) / 0.8)
            if frac >= 1.0: return None
            card = _bubble_img(int(w * k), int(h * k))
            out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _scatter_card(out, card, x, y, frac)
            return out
    card = _bubble_img(int(w * k), int(h * k))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(card, (int(x - card.size[0] / 2), int(y - card.size[1] / 2)))
    return out


# ───────────────────────────────────────── obvodka (красный карандаш обводит слово/подпись)
def _obvodka_rect_from_target(target, frame):
    """target: {overlay: id наложения-slovo, word_index: N} — геометрия N-го слова этой строки
    (кодировщик расставляет id/target, когда обводка должна лечь на конкретное слово, а не на
    координаты кадра — B04_040_1, 6-й круг, п.2)."""
    oid = target.get("overlay") or target.get("overlay_id"); widx = int(target.get("word_index", 0))
    ov2 = next((o for o in frame.get("overlays", []) if o.get("id") == oid), None)
    if ov2 is None or ov2.get("type") != "slovo": return None
    text = ov2["text"].upper(); zone = ov2.get("zone", "center"); px = int(ov2.get("px", 150))
    x, y = zone_xy(zone)
    if zone in ("tl", "tr", "top"): y = max(y, SAFE_Y + px * 0.85)
    if zone in ("top", "center") and any(o.get("type") == "ramka" for o in frame.get("overlays", [])):
        y = max(y, KARTA_TOP + 130 + 70)
    words = text.split()
    if widx >= len(words): return None
    f = C.font("head", px); d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    full_w = C.text_w(d0, text, f, 0.08)
    anchor, xd = _slovo_anchor_and_x(zone, x, full_w)
    line_x0 = xd if anchor == "ls" else (xd - full_w if anchor == "rs" else xd - full_w / 2)
    pre = (" ".join(words[:widx]) + " ") if widx > 0 else ""
    pre_w = C.text_w(d0, pre, f, 0.08) if pre else 0.0
    word_w = C.text_w(d0, words[widx], f, 0.08)
    pad = 14
    return {"x": line_x0 + pre_w - pad, "y": y - px * 0.78, "w": word_w + 2 * pad, "h": px * 0.95}


def ov_obvodka(ov, t, dur, frame):
    """обводка рисуется за 0,6с, линия 8px, лёгкое дрожание руки (решение режиссёра 29.12, 6-й
    круг, п.3). rect — доли кадра {x,y,w,h} в ПИКСЕЛЯХ, shape ellipse|rect; либо target —
    геометрия N-го слова указанного slovo-наложения (п.2, 6-й круг)."""
    r = ov.get("rect")
    if r is None and ov.get("target"): r = _obvodka_rect_from_target(ov["target"], frame)
    if r is None: return None
    x0 = float(r["x"]); y0 = float(r["y"]); w = float(r["w"]); h = float(r["h"])
    x1, y1 = x0 + w, y0 + h
    shape = ov.get("shape", "ellipse"); col = C.RED if ov.get("color", "red") == "red" else C.WHITE
    frac = C.clamp(t / 0.6)
    if frac <= 0: return None
    jig = 1.4 * math.sin(t * 26.0)
    im = C.layer(); d = ImageDraw.Draw(im); lw = int(8 * SS)
    if shape == "ellipse":
        d.arc([(x0 + jig) * SS, (y0 - jig) * SS, (x1 + jig) * SS, (y1 - jig) * SS], -90, -90 + 360 * frac, fill=col + (255,), width=lw)
    else:
        peri = 2 * (w + h); drawn = peri * frac
        sides = [((x0, y0), (x1, y0), w), ((x1, y0), (x1, y1), h), ((x1, y1), (x0, y1), w), ((x0, y1), (x0, y0), h)]
        acc = 0.0
        for (p0, p1, L) in sides:
            if drawn <= acc: break
            seg = min(L, drawn - acc)
            ux, uy = (p1[0] - p0[0]) / max(1.0, L), (p1[1] - p0[1]) / max(1.0, L)
            ex, ey = p0[0] + ux * seg + jig, p0[1] + uy * seg - jig
            d.line([(p0[0] + jig) * SS, (p0[1] - jig) * SS, ex * SS, ey * SS], fill=col + (255,), width=lw, joint="curve")
            acc += L
    return C.done(im)


# ───────────────────────────────────────── volna (волнистая линия под словом)
def ov_volna(ov, t, dur, frame):
    """волнистая линия слева направо за 0,5с под текстом (решение режиссёра 29.12, 6-й круг, п.4).
    rect — доли кадра {x,y,w,h}."""
    r = ov["rect"]; x0 = float(r["x"]); y0 = float(r["y"]); w = float(r["w"]); h = float(r["h"])
    col = C.WHITE if ov.get("color", "white") == "white" else C.RED
    frac = C.clamp(t / 0.5)
    if frac <= 0: return None
    im = C.layer(); d = ImageDraw.Draw(im)
    n = 64; pts = []
    for i in range(n + 1):
        u = i / n
        if u > frac: break
        x = x0 + u * w; y = y0 + h / 2 + math.sin(u * 4 * math.pi + t * 2.0) * h / 2
        pts.append((x * SS, y * SS))
    if len(pts) >= 2:
        d.line(pts, fill=col + (255,), width=max(1, int(6 * SS)), joint="curve")
    return C.done(im)


# ───────────────────────────────────────── dve_ramki (две рамки сходятся с краёв на два лица/объекта)
def ov_dve_ramki(ov, t, dur, frame):
    """две рамки сходятся с краёв кадра на два прямоугольника за 0,8с, тонкая белая линия 4px с
    тёплым свечением (решение режиссёра 29.12, 6-й круг, п.8)."""
    r1 = ov["rect1"]; r2 = ov["rect2"]
    kk = C.out_cubic(C.clamp(t / 0.8))
    boxes = []
    for r, edge in ((r1, "l"), (r2, "r")):
        tx0, ty0 = float(r["x"]), float(r["y"]); tx1, ty1 = tx0 + float(r["w"]), ty0 + float(r["h"])
        sx0, sx1 = (-80, -20) if edge == "l" else (W + 20, W + 80)   # правая рамка: x0 < x1 и на старте (7-й круг: PIL падал на x1<x0)
        x0 = sx0 + (tx0 - sx0) * kk; x1 = sx1 + (tx1 - sx1) * kk
        if x1 < x0: x0, x1 = x1, x0
        boxes.append((x0, ty0, x1, ty1))
    glow = C.layer(); gd = ImageDraw.Draw(glow)
    for (x0, y0, x1, y1) in boxes: gd.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], outline=(230, 196, 120, 220), width=14 * SS)
    im = C.alpha(glow.filter(ImageFilter.GaussianBlur(8 * SS)), 0.6)
    d = ImageDraw.Draw(im)
    for (x0, y0, x1, y1) in boxes: d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], outline=C.WHITE + (255,), width=4 * SS)
    return C.done(im)


# ───────────────────────────────────────── bloknot (блокнот — рукописная строка/перевод/подпись)
def ov_bloknot(ov, t, dur, frame):
    """блокнот 900×600 по центру-справа; state=open — раскрывается за 0,5с, line_en пишется по
    буквам курсивом (serif_i, 60px, floor 44), под ней line_ru 44px, podpis 32px, word (если есть)
    проступает 110px; state=close — захлопывается, на обложке иконка замка (решение режиссёра
    29.12, 6-й круг, п.6). Курсивный шрифт в движке один — PTSerif-Italic (ближайшая замена
    выделенному «engine/fonts» рукописному — его в комплекте нет, см. доклад)."""
    state = ov.get("state", "open"); pw, ph = 900, 600
    cx, cy = W - SAFE_X - pw / 2 - 40, H / 2
    im = C.layer(); d = ImageDraw.Draw(im)
    if state == "close":
        frac = C.clamp(t / 0.5); w_now = max(10, pw * (1 - 0.92 * frac))
        d.rounded_rectangle([(cx - w_now / 2) * SS, (cy - ph / 2) * SS, (cx + w_now / 2) * SS, (cy + ph / 2) * SS],
                             radius=14 * SS, fill=(40, 32, 26, 255), outline=(14, 10, 8, 255), width=4 * SS)
        out = C.done(im)
        if frac > 0.6:
            lk = C.clamp((frac - 0.6) / 0.4)
            sp = I.sprite("lock", int(60 + 100 * lk), C.WHITE, C.RED)
            out.alpha_composite(sp, (int(cx - sp.size[0] / 2), int(cy - sp.size[1] / 2)))
        return out
    frac = C.clamp(t / 0.5); w_now = max(10, pw * frac)
    d.rounded_rectangle([(cx - w_now / 2) * SS, (cy - ph / 2) * SS, (cx + w_now / 2) * SS, (cy + ph / 2) * SS],
                         radius=14 * SS, fill=(250, 246, 232, 255), outline=(40, 32, 26, 255), width=4 * SS)
    if frac < 0.99: return C.done(im)
    x0 = cx - pw / 2 + 60; y0 = cy - ph / 2 + 90
    en = ov.get("line_en", ""); ru = ov.get("line_ru", ""); pod = ov.get("podpis", ""); word = ov.get("word")
    avail = pw - 120; size_en = 60; f_en = C.font("serif_i", size_en * SS)
    while C.text_w(d, en, f_en, 0.02) / SS > avail and size_en > 44:
        size_en -= 4; f_en = C.font("serif_i", size_en * SS)
    t2 = max(0.0, t - 0.5); speed = 16.0; nshow = int(t2 * speed); shown = en[:nshow]
    C.tracked(d, x0 * SS, y0 * SS, shown, f_en, (30, 28, 26, 255), 0.02, "ls")
    if nshow >= len(en):
        f_ru = C.font("serif", 44 * SS)
        C.tracked(d, x0 * SS, (y0 + 70) * SS, ru, f_ru, (70, 66, 60, 255), 0.0, "ls")
        if pod:
            f_p = C.font("serif", 32 * SS)
            C.tracked(d, x0 * SS, (cy + ph / 2 - 50) * SS, pod, f_p, (110, 104, 96, 255), 0.0, "ls")
        if word:
            kw = C.clamp((t2 - len(en) / speed - 0.3) / 0.4)
            if kw > 0:
                f_w = C.font("head", int(110 * SS))
                C.tracked(d, cx * SS, (cy + 150) * SS, word.upper(), f_w, (30, 28, 26, int(255 * kw)), 0.02, "ms")
    return C.done(im)


# ───────────────────────────────────────── strelki (две стрелки навстречу, удар)
def _ov_strelki_vilka(ov, t, dur, frame):
    """вилка — стрелка раздваивается: ветка влево-вверх (left_text у конца, левее центра на
    420px), ветка вправо-вверх (right_text, правее на 420px); both:true — обе ветки красные/горят,
    иначе левая белая (план 43/141, 6-й круг, п.4)."""
    both = bool(ov.get("both"))
    cx, cy = W / 2, H / 2 + 60
    tip_l = (cx - 420, cy - 200); tip_r = (cx + 420, cy - 200)
    frac = C.out_cubic(C.clamp(t / max(dur * 0.5, 0.2)))
    im = C.layer(); d = ImageDraw.Draw(im); glow = C.layer(); gd = ImageDraw.Draw(glow)
    for tip, col in ((tip_l, C.RED if both else C.WHITE), (tip_r, C.RED)):
        x1_ = cx + (tip[0] - cx) * frac; y1_ = cy + (tip[1] - cy) * frac
        gd.line([(cx * SS, cy * SS), (x1_ * SS, y1_ * SS)], fill=col + (255,), width=30 * SS)
        d.line([(cx * SS, cy * SS), (x1_ * SS, y1_ * SS)], fill=col + (255,), width=16 * SS)
    im.alpha_composite(C.alpha(glow.filter(ImageFilter.GaussianBlur(10 * SS)), 0.5))
    out = C.done(im)
    k = C.clamp(t / 0.3)
    for txt, tip, anchor in ((ov.get("left_text", ""), tip_l, "rs"), (ov.get("right_text", ""), tip_r, "ls")):
        if not txt: continue
        tx = tip[0] + (-24 if anchor == "rs" else 24)
        lay = C.text_layer([txt.upper()], "head", 56, C.WHITE, tx, tip[1] - 16, anchor, 0.06, a=k)
        out = C.over(out, lay)
    return out


def ov_strelki(ov, t, dur, frame):
    """линия 16px, наконечник 60px, свечение; в момент встречи — вспышка-диск 120px и дрожание
    кадра ±3px/0,2с (п.3, 29.12, 3-й круг)."""
    if ov.get("vilka"): return _ov_strelki_vilka(ov, t, dur, frame)
    LW, AH = 16, 60
    im = C.layer(); d = ImageDraw.Draw(im)
    frac = C.clamp(t / max(dur * 0.7, 0.2)); y = H / 2
    x1 = SAFE_X + 200 + (W / 2 - SAFE_X - 260) * frac; x2 = W - SAFE_X - 200 - (W / 2 - SAFE_X - 260) * frac
    hit = frac >= 0.98
    shx = shy = 0.0
    if hit:
        rng = np.random.default_rng(int(t * 97) + 3)
        tt_hit = max(0.0, t - dur * 0.7)
        decay = max(0.0, 1 - tt_hit / 0.2)
        shx = float(rng.normal(0, 1)) * 3 * decay; shy = float(rng.normal(0, 1)) * 3 * decay
    glow = C.layer()
    for col, x0_, x1_, tip in ((C.WHITE, SAFE_X, x1, 1), (C.RED, x2, W - SAFE_X, -1)):
        gd = ImageDraw.Draw(glow)
        gd.line([((x0_ + shx) * SS, (y + shy) * SS), ((x1_ + shx) * SS, (y + shy) * SS)], fill=col + (255,), width=(LW + 14) * SS)
        d2 = ImageDraw.Draw(im)
        d2.line([((x0_ + shx) * SS, (y + shy) * SS), ((x1_ + shx) * SS, (y + shy) * SS)], fill=col + (255,), width=LW * SS)
        ax = x1_ + (10 if tip > 0 else -10)
        d2.polygon([((ax - tip * AH + shx) * SS, (y - AH * 0.45 + shy) * SS), ((ax + shx) * SS, (y + shy) * SS),
                    ((ax - tip * AH + shx) * SS, (y + AH * 0.45 + shy) * SS)], fill=col + (255,))
    im.alpha_composite(C.alpha(glow.filter(ImageFilter.GaussianBlur(10 * SS)), 0.5))
    if hit:
        gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
        r = 60   # диск 120px
        gd.ellipse([(W / 2 - r + shx) * SS, (y - r + shy) * SS, (W / 2 + r + shx) * SS, (y + r + shy) * SS], fill=(255, 255, 255, 220))
        im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10 * SS)))
    return C.done(im)


# ───────────────────────────────────────── shkala (годы на линии, активные горят)
def ov_shkala(ov, t, dur, frame):
    """линия-шкала с точками-годами; zone top|bottom|center — по умолчанию bottom (y≈0.85), подписи
    лет 44/52px (решение режиссёра 29.12, 6-й круг, п.2)."""
    years = ov["years"]; active = ov.get("active", len(years))
    im = C.layer(); d = ImageDraw.Draw(im)
    zone = ov.get("zone", "bottom")
    y = {"top": H * 0.18, "center": H * 0.5, "bottom": H * 0.85}.get(zone, H * 0.85)
    n = len(years); x0, x1 = SAFE_X + 200, W - SAFE_X - 200
    kl = C.out_cubic(C.clamp(t / 0.8))
    d.rectangle([x0 * SS, (y - 3) * SS, (x0 + (x1 - x0) * kl) * SS, (y + 3) * SS], fill=C.RED + (255,))
    for i, yr in enumerate(years):
        x = x0 + (x1 - x0) * (i / max(1, n - 1)); k = C.clamp((t - i * 0.3) / 0.3); on = i < active
        col = C.RED if on else C.GREY2
        r = (16 if on else 10) * SS * C.out_back(k)
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=col + (int(255 * k),))
        C.tracked(d, x * SS, (y - 44) * SS, str(yr), C.font("head", 52 * SS if on else 44 * SS), col + (int(255 * k),), 0.04, "ms")
    return C.done(im)


# ───────────────────────────────────────── titry (бегущие титры источников поверх живого кадра)
def ov_titry(ov, t, dur, frame):
    """одна бегущая колонка (центр/слева), строка за строкой снизу вверх, кегль ≥44px; затемнение
    живого кадра 40% — через DIM_BY_TYPE (его команда 29.12, п.6)."""
    items = ov["items"]; pos = ov.get("pos", "center")
    im = C.layer(); d = ImageDraw.Draw(im); px = 44; f = C.font("head_r", px * SS)
    maxw = W * 0.8   # перенос по словам в ширину ≤80% кадра — строки шире кадра обрезались с
    # обеих сторон (B14_titry_1/2, 6-й круг, п.3)
    lines = []
    for it in items: lines.extend(C.wrap(it, "head_r", px, maxw, 0.05) or [it])
    step = px * 1.5; total = len(lines) * step
    # ПРАВКИ-1 Е.2: титры идут поверх ТРЁХ планов подряд — прокрутка непрерывная по всему блоку
    # (global_t0/global_dur), а не с нуля в каждом из трёх кадров.
    gt = t + float(ov.get("global_t0", 0.0)); gdur = float(ov.get("global_dur", dur) or dur)
    frac = C.clamp(gt / max(gdur, 0.1)); y = (H + 40) - frac * (total + H + 80)
    cx = W * 0.5 if pos == "center" else SAFE_X + 320
    anchor = "ms" if pos == "center" else "ls"
    for i, ln in enumerate(lines):
        yy = y + i * step
        if -step < yy < H + step: C.tracked(d, cx * SS, yy * SS, ln, f, C.WHITE + (230,), 0.05, anchor)
    return C.done(im)


# ───────────────────────────────────────── prizyv (призыв к подписке + иконки комментарий/колокольчик)
def ov_prizyv(ov, t, dur, frame):
    """надпись = текст из раскадровки (две строки, 64px, центр нижней трети), иконки
    комментарий/колокольчик 140px по бокам, подпрыгивают ПООЧЕРЁДНО; затемнение 40% только за
    текстовым блоком (п.5, 29.12, 3-й круг)."""
    raw = ov.get("text", "ПОДПИШИСЬ\nНА КАНАЛ")
    raw = raw.replace("\\n", "\n")   # раскадровка иногда даёт буквально «\n» (двойное экранирование
    # в JSON) вместо настоящего перевода строки — на экране было видно «\N» целиком (6-й круг)
    lines = [ln.strip() for ln in raw.split("\n") if ln.strip()][:2]
    if len(lines) == 1:
        words = lines[0].split()
        if len(words) > 1:
            mid = (len(words) + 1) // 2
            lines = [" ".join(words[:mid]), " ".join(words[mid:])]
    k = _fade_k(t, dur); cy0 = H * 0.78
    # длинный текст (п.5, 29.12, 4-й круг — полная фраза с призывом) — кегль ужимается, если не влезает
    # в безопасную ширину, тем же способом, что и везде (C.fit_lines), а не обрезается молча
    lines, px = C.fit_lines([ln.upper() for ln in lines], "head", 64, W / 2, "ms", 0.05, min_scale=0.7)   # не ниже ~44px (пол кегля)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widths = [C.text_w(d0, ln.upper(), C.font("head", px * SS), 0.05) / SS for ln in lines] or [200]
    bw = max(widths) + 90; bh = len(lines) * px * 1.3 + 50
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([(W / 2 - bw / 2) * SS, (cy0 - bh / 2) * SS, (W / 2 + bw / 2) * SS, (cy0 + bh / 2) * SS],
                         radius=16 * SS, fill=(0, 0, 0, int(255 * 0.4 * k)))
    lay = C.text_layer([ln.upper() for ln in lines], "head", px, C.WHITE, W / 2, cy0 - (len(lines) - 1) * px * 0.65, "ms", 0.05, lead=1.25, a=k)
    im = C.over(im, lay)
    cyc = int(t / 0.5) % 2   # подпрыгивают по очереди, не вместе
    bounce1 = 12 * abs(math.sin(t * 4)) if cyc == 0 else 0.0
    bounce2 = 12 * abs(math.sin(t * 4)) if cyc == 1 else 0.0
    c1 = I.ikon("comment_bubble", C.clamp(t / 0.3), W / 2 - bw / 2 - 100, cy0 - bounce1, size=140, t=t, anim="pryzhok")
    c2 = I.ikon("bell", C.clamp(t / 0.3), W / 2 + bw / 2 + 100, cy0 - bounce2, size=140, t=t, anim="pryzhok")
    if c1 is not None: im = C.over(im, c1)
    if c2 is not None: im = C.over(im, c2)
    return im.convert("RGBA")


# ───────────────────────────────────────── caption (подпись под фото/хроникой — обязательна, п.6)
def ov_caption(ov, t, dur, frame):
    """«кто/что · год · источник», 32px, слева внизу (или слева вверху, если внизу занято диаграммой
    или plashka), тёмная полупрозрачная подложка под строкой. На golos-планах подпись несёт ramka —
    caption здесь не рисуем вообще (решение режиссёра 29.12, 6-й круг, п.2: техническую заглушку
    «архив · источник см. титры» никогда не показывать — если подписи нет, об этом говорит гейт).
    Если who/year не заданы явно — пробуем разобрать имя файла фото (реестр sources*.tsv лежит на
    H:, в облаке его нет) через resolve_caption_fallback()."""
    if frame.get("kind") == "golos": return None
    parts = [v for v in (ov.get("who"), ov.get("year"), ov.get("source")) if v]
    if not parts:
        who, year, src = resolve_caption_fallback(frame)
        parts = [v for v in (who, year, src) if v]
    text = " · ".join(parts).upper()
    if not text: return None
    k = _fade_k(t, dur)
    bottom_busy = has_diagramma(frame) or any(
        o.get("type") in ("plashka", "prizyv", "tablo_plashka")
        or (o.get("type") in ("slovo", "tablo_slovo", "tablo_chislo") and o.get("zone") in ("bottom", "bl", "br"))
        for o in frame.get("overlays", []))
    x = SAFE_X + 10
    y = (SAFE_Y + 70) if bottom_busy else (H - SAFE_Y - 40)
    im = C.layer(); d = ImageDraw.Draw(im)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = C.text_w(d0, text, C.font("head_l", CAPTION_MIN_PX * SS), 0.1) / SS
    bw = tw + 36; bh = 44
    y0 = y - bh if not bottom_busy else y - 10
    d.rectangle([x * SS, y0 * SS, (x + bw) * SS, (y0 + bh) * SS], fill=(8, 8, 10, int(255 * 0.5 * k)))
    C.tracked(d, (x + 16) * SS, (y0 + bh * 0.72) * SS, text, C.font("head_l", CAPTION_MIN_PX * SS), C.WHITE + (int(230 * k),), 0.1)
    return C.done(im)


# ───────────────────────────────────────── строка пластин (БРИФ-10, п.2): SLOVO/CHISLO/PLASHKA —
# не капсами по центру (как старые ov_slovo/ov_chislo/ov_plashka выше — оставлены НЕТРОНУТЫМИ,
# F013 их не использует), а строкой табло-пластин (tablo.stroka_plastin). Зона (верхняя/нижняя
# треть по очереди) назначается raskadrovka_build.py при сборке плана (ov["zone"]), здесь —
# только позиционирование по уже выбранной зоне.
def _plastina_overlay(ov, frac_h, t, dur, max_cells=22, default_zone="bottom"):
    text = str(ov.get("text", "")).upper()
    zone = ov.get("zone", default_zone)
    red = bool(ov.get("red"))
    k = _fade_k(t, dur, 0.18, 0.18)
    h = max(20, int(H * frac_h))
    strip = TB.stroka_plastin(text, 0, 0, h, t, red=red, t0=0.0, max_cells=max_cells)
    if k < 0.999:
        a = strip.split()[3].point(lambda v: int(v * C.clamp(k)))
        strip = strip.copy(); strip.putalpha(a)
    if zone == "top":
        pos = (int((W - strip.width) / 2), SAFE_Y + 70)
    elif zone == "bl":   # плашка — мелко, внизу слева, над CAP
        pos = (SAFE_X + 10, H - SAFE_Y - 140 - h)
    else:   # "bottom" по умолчанию — нижняя треть
        pos = (int((W - strip.width) / 2), H - SAFE_Y - 200)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(strip, (max(0, pos[0]), max(0, pos[1])))
    return im


def ov_slovo_plastina(ov, t, dur, frame):
    return _plastina_overlay(ov, 0.065, t, dur, max_cells=22, default_zone="bottom")


def ov_chislo_plastina(ov, t, dur, frame):
    return _plastina_overlay(ov, 0.09, t, dur, max_cells=22, default_zone="bottom")


def ov_plashka_plastina(ov, t, dur, frame):
    return _plastina_overlay(ov, 0.045, t, dur, max_cells=40, default_zone="bl")


# ───────────────────────────────────────── призыв пластинами (ПРАВКИ-1 разд. Е.1) — две строки
# (7% и 4,5%), иконки комментарий/колокольчик подпрыгивают по очереди, держится до конца плана.
def ov_prizyv_plastin(ov, t, dur, frame):
    line1 = ov.get("line1", ""); line2 = ov.get("line2", "")
    k = _fade_k(t, dur, 0.3, 0.2)
    h1 = max(20, int(H * 0.07)); h2 = max(16, int(H * 0.045))
    s1 = TB.stroka_plastin(line1.upper(), 0, 0, h1, t, max_cells=28)
    s2 = TB.stroka_plastin(line2.upper(), 0, 0, h2, min(t, dur * 0.6), max_cells=44, t0=0.5)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y1 = int(H * 0.70); y2 = y1 + h1 + 18
    if k < 0.999:
        for s in (s1, s2):
            a = s.split()[3].point(lambda v: int(v * C.clamp(k)))
            s.putalpha(a)
    im.alpha_composite(s1, ((W - s1.width) // 2, y1))
    im.alpha_composite(s2, ((W - s2.width) // 2, y2))
    cyc = int(t / 0.5) % 2
    bounce1 = 14 * abs(math.sin(t * 4)) if cyc == 0 else 0.0
    bounce2 = 14 * abs(math.sin(t * 4)) if cyc == 1 else 0.0
    cy0 = y2 + h2 + 90
    c1 = I.ikon("comment_bubble", C.clamp(t / 0.3), W / 2 - 160, cy0 - bounce1, size=110, t=t, anim="pryzhok")
    c2 = I.ikon("bell", C.clamp(t / 0.3), W / 2 + 160, cy0 - bounce2, size=110, t=t, anim="pryzhok")
    if c1 is not None: im = C.over(im, c1)
    if c2 is not None: im = C.over(im, c2)
    return im


# ───────────────────────────────────────── 2D (ПРАВКИ-1 разд. Б) — dvumernoe.py поверх живого
# кадра (затемнён на 30%), окно ≤55% кадра, поля 96/54, зона — противоположная PLASHKA/CAP.
def ov_dvad(ov, t, dur, frame):
    fn = DV.FUNCTIONS.get(ov.get("fn"))
    if fn is None:
        return None
    kk = C.clamp(t / max(dur, 0.1))
    args = dict(ov.get("args") or {})
    im2d = fn(t=kk, **args)
    max_w = int(W * 0.55); max_h = int(H * 0.55)
    scale = min(max_w / im2d.width, max_h / im2d.height)
    im2d = im2d.resize((max(2, int(im2d.width * scale)), max(2, int(im2d.height * scale))), Image.LANCZOS)
    # зона — противоположная plashka/bl (низ слева): кладём в верхнюю правую четверть по умолчанию,
    # если plashka внизу слева нет — в нижнюю правую (дальше от центра текста CAP).
    has_plashka_bl = any(o.get("type") == "tablo_plashka" for o in frame.get("overlays", []))
    if has_plashka_bl:
        x0 = W - SAFE_X - im2d.width; y0 = SAFE_Y + 40
    else:
        x0 = W - SAFE_X - im2d.width; y0 = H - SAFE_Y - im2d.height - 120
    x0 = C.clamp(x0, SAFE_X, W - SAFE_X - im2d.width)
    y0 = C.clamp(y0, SAFE_Y, H - SAFE_Y - im2d.height)
    k = _fade_k(t, dur, 0.2, 0.2)
    if k < 0.999:
        a = im2d.split()[3].point(lambda v: int(v * C.clamp(k)))
        im2d = im2d.copy(); im2d.putalpha(a)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(im2d, (int(x0), int(y0)))
    return im


OVERLAY = {
    "plashka": ov_plashka, "slovo": ov_slovo, "chislo": ov_chislo, "dokument": ov_dokument, "foto": ov_foto,
    "tablo_slovo": ov_slovo_plastina, "tablo_chislo": ov_chislo_plastina, "tablo_plashka": ov_plashka_plastina,
    "dvad": ov_dvad, "prizyv_plastin": ov_prizyv_plastin,
    "karta": ov_karta, "ikonka": ov_ikonka, "diagramma": ov_diagramma, "ramka": ov_ramka, "split": ov_split,
    "obraz_dver": ov_obraz_dver, "kartochki": ov_kartochki, "puzyr": ov_puzyr, "strelki": ov_strelki,
    "shkala": ov_shkala, "titry": ov_titry, "prizyv": ov_prizyv, "caption": ov_caption,
    "obvodka": ov_obvodka, "volna": ov_volna, "dve_ramki": ov_dve_ramki, "bloknot": ov_bloknot,
}

CAPTION_TYPES = {"caption", "foto", "ramka"}   # любой из них закрывает обязательную подпись (гейт gates13)

DIM_BY_TYPE = {"obraz_dver": 0.6, "karta": 0.25, "dokument": 0.15, "titry": 0.4, "bloknot": 0.5, "dvad": 0.3}
MAX_BASE_DIM = 0.65


def overlay_dim(frame):
    dims = [DIM_BY_TYPE[ov["type"]] for ov in frame.get("overlays", []) if ov.get("type") in DIM_BY_TYPE]
    return max(dims) if dims else None


def compose(frame, t_abs):
    t0 = float(frame["t0"]); dur = max(0.1, float(frame["t1"]) - t0); t = t_abs - t0
    base = dict(frame["base"])
    dk = overlay_dim(frame)
    if dk is not None and base.get("type") in ("video", "photo"):
        base["darken"] = max(float(base.get("darken", 0.0)), dk)
    if "darken" in base: base["darken"] = min(float(base["darken"]), MAX_BASE_DIM)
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
    return float(np.asarray(img.convert("L"), dtype=np.float32).mean()) / 255.0


def used_files(frame):
    out = []
    b = frame.get("base", {})
    if b.get("type") in ("video", "photo") and b.get("asset"): out.append(b["asset"])
    for side in ("left", "right"):
        if b.get(side) and b[side].get("asset"): out.append(b[side]["asset"])
    for ov in frame.get("overlays", []):
        if ov.get("asset"): out.append(ov["asset"])
        for it in ov.get("items", []) or []:
            if isinstance(it, dict) and it.get("asset"): out.append(it["asset"])
    return [f for f in out if f]
