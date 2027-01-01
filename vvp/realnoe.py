#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОМБИ: реальные вставки поверх рисованных сцен v1. Движение — наезд 1,00→1,06 (пирог —
1,00→1,10) за план, без проигрывания видео (брифа п.2), поэтому из каждого клипа берётся
ОДИН стоп-кадр. Планка качества — брифа п.2а («богато и дорого»): окна появляются/уходят
плавно (ease-in-out, масштаб 0,96→1,00), мягкая тень, тонкая рамка v1, лёгкий параллакс при
наезде, цветокоррекция в палитре v1 (холоднее, контраст выше), полнокадровые вставки —
с перетоком 0,4 с, а не жёсткой склейкой.

yadro/media.py не подходит без переделки ядра (завязан на yadro.proekt.P и yadro.risunok
другого движка) — свой простой ффмпег-ридер с кэшем по секундам, как допускает брифа п.4.1.

ВАЖНО про координаты: весь кадр рисуется в 2x-супервыборке (engine.S), d._image имеет размер
(W*S)x(H*S) — все размеры и точки здесь считаются в «логических» 1080p-координатах и
домножаются на S непосредственно перед paste()/draw(), как и везде в engine.py/scenes.py.

Материал качает шаг workflow (gh release download vvp2-archiv) в vvp/realnoe_raw/; здесь —
только извлечение стоп-кадра (кэш в vvp/realnoe_material/), кроп, цветокоррекция, приглушение/
тон, наезд+параллакс и вклейка в текущий кадр сцены через d._image (ImageDraw.Draw хранит
ссылку на исходный Image в _image, так что paste() сразу уходит в общий слой)."""
import os
import subprocess

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from engine import S, W, H, GOLD, clamp, seg, ease_io

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "realnoe_raw")
CACHE = os.path.join(HERE, "realnoe_material")
os.makedirs(CACHE, exist_ok=True)

# имя файла в vvp2-archiv (без расширения) → (тип, секунда стоп-кадра | None = середина клипа,
# кроп-доли (слева, сверху, справа, снизу) | None). Секунды для pekarnya/uragan_* выбраны по
# контактным листам vvp2-kontakt (лист 1 — руки с тестом, листы 3/4 — ветер и крыша без провала).
MATERIAL = {
    "hronika_nyu_york": ("video", None, None),
    "foto_shanhay": ("photo", None, None),
    "hronika_berlin": ("video", None, None),
    "foto_san_paulu": ("photo", None, None),
    "foto_dubay": ("photo", None, None),
    "hronika_pekarnya": ("video", 14.0, None),
    "hronika_rynok_london": ("video", 6.0, None),  # круг 2: grinvich оказался улицей/парком, без прилавка
    "hronika_parikmakher": ("video", None, None),
    "foto_vrach_stetoskop": ("photo", None, None),
    "hronika_programmist": ("video", None, None),
    "hronika_zavod": ("video", None, None),
    "foto_staryy_velosiped": ("photo", None, None),
    "foto_kuhnya_1952": ("photo", None, None),
    "hronika_uragan_krysha": ("video", 2.0, (0.10, 0.0, 0.10, 0.0)),  # VOA — 10% по краям
    "hronika_uragan_navodnenie": ("video", 11.0, None),
    "hronika_stroyka_krany": ("video", None, None),
    "hronika_tysyachi_rabochih": ("video", None, None),
    "generation_pirog": ("photo_png", None, None),
    "foto_shanhay_ulica": ("photo", None, None),
    "foto_lyuksemburg_ulica": ("photo", None, None),
    "foto_polki_magazina": ("photo", None, (0.0, 0.40, 0.0, 0.0)),  # верх — вывеска магазина, убрать
    "foto_gorod_zakat": ("photo", None, None),
}
EXT = {"photo": ".jpg", "photo_png": ".png", "video": ".mp4"}


def _raw_path(name):
    return os.path.join(RAW, name + EXT[MATERIAL[name][0]])


def _dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 6.0


def _still(name):
    """Стоп-кадр: для фото — сам файл, для видео — один кадр ffmpeg (кэш на диске, PNG —
    mjpeg-энкодер падает на части клипов с «non full-range YUV»). Если запрошенная секунда
    почему-то не дала кадра (короткий клип, VFR-провал) — пробуем более ранние секунды, не
    падаем всей пробой из-за одного клипа."""
    kind, tstamp, _ = MATERIAL[name]
    src = _raw_path(name)
    if kind != "video":
        return Image.open(src).convert("RGB")
    d = _dur(src)
    want = tstamp if tstamp is not None else max(0.5, d * 0.5)
    for t in sorted({max(0.0, min(want, max(0.0, d - 0.1))), min(want, d * 0.5), 1.0, 0.3}, reverse=True):
        dst = os.path.join(CACHE, "%s_%.2f.png" % (name, t))
        if not (os.path.exists(dst) and os.path.getsize(dst) > 500):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                            "-frames:v", "1", "-pix_fmt", "rgb24", dst])
        if os.path.exists(dst) and os.path.getsize(dst) > 500:
            return Image.open(dst).convert("RGB")
    raise RuntimeError("не удалось извлечь стоп-кадр из %s" % name)


def _grade(im, boost=False):
    """Цветокоррекция в палитре v1 (брифа п.2а): холоднее, контраст выше, без «мыла».
    Его правка круга 2: внутри ОКНА приглушения быть не должно, контраст мягче (+10%, не +14%);
    гистограмма показала среднюю яркость части материала <0,35 — для окон добавлен подъём
    экспозиции (boost=True). Полнокадровые вставки (fon/fon_polny) boost не получают — там и так
    полная естественная яркость, поднимать её дальше — пересвет (проверено на ура­гане/стройке)."""
    if boost:
        im = ImageEnhance.Brightness(im).enhance(1.30)
    im = ImageEnhance.Contrast(im).enhance(1.10)
    im = ImageEnhance.Color(im).enhance(0.93)
    im = ImageEnhance.Sharpness(im).enhance(1.15)
    a = np.asarray(im).astype(np.float32)
    a[:, :, 2] = np.clip(a[:, :, 2] * 1.04, 0, 255)
    a[:, :, 0] = np.clip(a[:, :, 0] * 0.98, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


_loaded = {}


def _load(name, boost=False):
    key = (name, boost)
    if key not in _loaded:
        im = _still(name)
        crop = MATERIAL[name][2]
        if crop:
            l, t, r, b = crop
            w, h = im.size
            im = im.crop((int(w * l), int(h * t), int(w * (1 - r)), int(h * (1 - b))))
        _loaded[key] = _grade(im, boost)
    return _loaded[key]


def _cover(im, w, h):
    """Масштаб с обрезкой под прямоугольник (без чёрных полей). w,h — пиксели назначения."""
    w, h = max(2, int(w)), max(2, int(h))
    sw, sh = im.size
    k = max(w / sw, h / sh)
    nw, nh = max(1, int(sw * k) + 1), max(1, int(sh * k) + 1)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def _cover_parallax(im, w, h, p):
    """Cover с лёгким дрейфом кадра внутри себя (параллакс при наезде, брифа п.2а)."""
    big = _cover(im, w * 1.08, h * 1.08)
    dx = int((big.size[0] - w) * clamp(p))
    dy = int((big.size[1] - h) * (0.5 + 0.3 * (clamp(p) - 0.5)))
    dx = max(0, min(big.size[0] - int(w), dx))
    dy = max(0, min(big.size[1] - int(h), dy))
    return big.crop((dx, dy, dx + int(w), dy + int(h)))


def _dim_tone(im, dim, tone):
    a = np.asarray(im).astype(np.float32) * dim
    if tone:
        a = a * 0.8 + np.array(tone, dtype=np.float32) * 0.2
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _naezd(p, k1=1.06):
    return 1.00 + (k1 - 1.00) * clamp(p)


def _pop(t, dur, pop=0.6, edge_in=True, edge_out=True):
    """Плавное появление/уход (брифа п.2а): ease-in-out, масштаб 0,96→1,00→0,96 и альфа 0→1→0.
    edge_in/edge_out=False — эта сторона не гаснет (внутри окна меняется содержимое, стык со
    следующим/предыдущим планом того же окна — не появление из пустоты, гасить нечего)."""
    pop = min(pop, max(0.05, dur * 0.45))
    pin = ease_io(clamp(t / pop)) if edge_in else 1.0
    pout = ease_io(clamp((dur - t) / pop)) if edge_out else 1.0
    a = min(pin, pout)
    return 0.96 + 0.04 * a, a


def _set_alpha_mult(im, k):
    if k >= 0.999:
        return im
    a = np.asarray(im).astype(np.float32)
    a[:, :, 3] *= clamp(k)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def _round_mask(frame, r):
    """Скругляет углы фото под рамку v1 (иначе прямые углы снимка торчат из-под скруглённой рамки)."""
    if r <= 0:
        return frame
    from PIL import ImageDraw as _ID
    w, h = frame.size
    mask = Image.new("L", (w, h), 0)
    _ID.Draw(mask).rounded_rectangle([0, 0, w, h], radius=r, fill=255)
    a = np.asarray(frame)[:, :, 3].astype(np.float32) * (np.asarray(mask).astype(np.float32) / 255.0)
    out = np.asarray(frame).copy()
    out[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def gate(scene, cx, cy, w, h, occupied):
    """Его гейт круга 2 п.3: окно НЕ должно пересекать прямоугольники занятых v1-элементов
    сцены (заголовок, плашки, счётчик, стикмены — координаты сцена передаёт сама, это не
    пиксельная проверка кадра, а проверка разметки на этапе вызова). occupied — список
    (x0,y0,x1,y1) в логических 1080p-координатах (как у cx,cy,w,h). При пересечении — assert
    с именем сцены и обоими прямоугольниками, чтобы сразу было видно, что с чем столкнулось."""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    for ox0, oy0, ox1, oy1 in occupied:
        if x0 < ox1 and x1 > ox0 and y0 < oy1 and y1 > oy0:
            raise AssertionError(
                "realnoe.gate: окно пересекает элемент v1 в сцене %s — окно=(%.0f,%.0f,%.0f,%.0f) "
                "занято=(%.0f,%.0f,%.0f,%.0f)" % (scene, x0, y0, x1, y1, ox0, oy0, ox1, oy1))


def _shadow(base, x0, y0, w, h, r, alpha):
    """Мягкая тень под окном — глубина без своего нового элемента (просто blur, как у v1 панелей).
    Его правка круга 2: тень шире и мягче ("дорого = глубина")."""
    pad = int(40 * S)
    sw, sh = w + pad * 2, h + pad * 2
    sh_im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    from PIL import ImageDraw as _ID
    _ID.Draw(sh_im).rounded_rectangle([pad, pad + int(12 * S), pad + w, pad + int(12 * S) + h],
                                      radius=r, fill=(4, 6, 14, int(150 * alpha)))
    sh_im = sh_im.filter(ImageFilter.GaussianBlur(int(16 * S)))
    base.paste(sh_im, (x0 - pad, y0 - pad), sh_im)


def okno(d, name, cx, cy, w, h, t, dur, border=GOLD, r=16, k1=1.06, edge_in=True, edge_out=True,
         scene=None, occupied=()):
    """Окно в свободной зоне рисованной сцены: стоп-кадр с наездом+параллаксом, мягкой тенью
    и тонкой рамкой v1; появляется/уходит плавно (масштаб+альфа), не щелчком.
    scene/occupied — его гейт круга 2 п.3: если передан список занятых прямоугольников
    v1-элементов сцены, окно проверяется на пересечение (см. gate())."""
    if occupied:
        gate(scene or name, cx, cy, w, h, occupied)
    # обёртка для vvp/sloi.py (БРИФ-СЛОИ-CAPCUT.md): окно целиком (стоп-кадр+тень+рамка) →
    # слой 03 okna, это перебивает универсальное «rounded_rectangle → 04 tekst» у рамки ниже.
    # Вне режима расслоения — не меняет ничего, sloi.forced() — пустой стек.
    import sloi
    with sloi.forced("okna"):
        cxs, cys = cx * S, cy * S
        ws, hs = w * S, h * S
        scale_pop, alpha = _pop(t, dur, edge_in=edge_in, edge_out=edge_out)
        p = clamp(t / max(0.15, dur))
        scale = scale_pop * _naezd(p, k1)
        fw, fh = ws * scale, hs * scale
        frame = _cover_parallax(_load(name, boost=True), fw, fh, p).convert("RGBA")
        frame = _set_alpha_mult(frame, alpha)
        frame = _round_mask(frame, int(r * S * scale_pop))
        base = d._image
        x0, y0 = int(cxs - frame.size[0] / 2), int(cys - frame.size[1] / 2)
        _shadow(base, x0, y0, frame.size[0], frame.size[1], int(r * S), alpha)
        base.paste(frame, (x0, y0), frame)
        d.rounded_rectangle([int(cxs - ws * scale_pop / 2), int(cys - hs * scale_pop / 2),
                            int(cxs + ws * scale_pop / 2), int(cys + hs * scale_pop / 2)],
                            radius=int(r * S), outline=border + (int(255 * alpha),), width=int(2 * S))


def _fade_edge(t, dur, edge=0.4):
    return min(seg(t, 0, edge), seg(dur - t, 0, edge))


def fon(d, name, t, dur, dim=0.45, tone=(20, 60, 120)):
    """Полный кадр ПОД рисованными элементами сцены — приглушён/тонирован, переток 0,4 с."""
    # обёртка для vvp/sloi.py: полнокадровая реальная вставка — «под рисунком» → слой 01 fon.
    import sloi
    with sloi.forced("fon"):
        p = clamp(t / max(0.15, dur))
        frame = _cover(_load(name), W * S * _naezd(p), H * S * _naezd(p))
        frame = _dim_tone(frame, dim, tone).convert("RGBA")
        frame = _set_alpha_mult(frame, _fade_edge(t, dur))
        x0, y0 = (frame.size[0] - W * S) // 2, (frame.size[1] - H * S) // 2
        d._image.paste(frame, (-x0, -y0), frame)


def fon_polny(d, name, t, dur):
    """Полный кадр БЕЗ приглушения — замена «серого прямоугольника» (ловушка 3/стройка), 0,4 с переток."""
    # обёртка для vvp/sloi.py: то же — слой 01 fon (брифа таблица §1: «всё, что лежит ПОД рисунком»).
    import sloi
    with sloi.forced("fon"):
        p = clamp(t / max(0.15, dur))
        frame = _cover(_load(name), W * S * _naezd(p), H * S * _naezd(p)).convert("RGBA")
        frame = _set_alpha_mult(frame, _fade_edge(t, dur))
        x0, y0 = (frame.size[0] - W * S) // 2, (frame.size[1] - H * S) // 2
        d._image.paste(frame, (-x0, -y0), frame)
