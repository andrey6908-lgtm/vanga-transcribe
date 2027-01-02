#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОМБИ (бензин): реальные вставки поверх рисованных сцен v1 — перенос infl/realnoe.py
(БРИФ-КОМБИ.md п.4). Движение — наезд 1,00→1,06 за план, без проигрывания видео, поэтому
из каждого клипа берётся ОДИН стоп-кадр. Окна появляются/уходят плавно (ease-in-out,
масштаб 0,96→1,00), мягкая тень, тонкая рамка v1, лёгкий параллакс при наезде,
цветокоррекция в палитре v1 (холоднее, контраст выше) — брифа раздел 2.

АДРЕСАЦИЯ МАТЕРИАЛА (брифа «АДРЕСАЦИЯ МАТЕРИАЛА»): материал собирается отдельным
агентом, имена файлов заранее не известны. Вместо словаря — каталог `katalog.json` в
релизе benzin-archiv: список записей {pozitsiya, file, chto_na_kadre, shirina, nizkoe},
pozitsiya — номер строки таблицы брифа (раздел 1, 1..15). okno()/fon()/fon_polny()
принимают НОМЕР ПОЗИЦИИ (и индекс вставки внутри неё, если их несколько на одну строку —
позиции 7, 8, 14). Если записи нет — функция ничего не рисует и пишет в лог «ВСТАВКА
ПРОПУЩЕНА: позиция N», рендер не падает (гейт ниже); позиция 15 (заправка на рассвете) по
докладу сборщика архива пустая — финальная сцена штатно идёт без вставки этим же путём.
Файл с nizkoe=true (ширина < 1920) разрешён только в okno(), на полный кадр (fon/fon_polny)
такой файл ставить нельзя — это его жёсткое правило, здесь это assert.

Палитру, цвет кромки рамки (GOLD) и геометрию берём из benzin/scenes.py/benzin/engine.py
(констант этого ролика), не из vvp/infl — брифа «ПАЛИТРУ ... брать из benzin/scenes.py».

Без CapCut-слоёв vvp/sloi.py: для бензина расслоение на экспортные слои не заказано (нет
benzink_sloi.yml) — рисуем прямо в d, без обёрток sloi.forced(), это не меняет поведение
обычного render.py/sound.py (там sloi.forced() и так пустая обёртка)."""
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from engine import S, W, H, GOLD, clamp, seg, ease_io

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "realnoe_raw")
CACHE = os.path.join(HERE, "realnoe_material")
os.makedirs(CACHE, exist_ok=True)

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm"}

_katalog = None
_warned = set()


def katalog():
    """Каталог материала (список записей) — читается один раз из realnoe_raw/katalog.json."""
    global _katalog
    if _katalog is None:
        path = os.path.join(RAW, "katalog.json")
        if os.path.exists(path):
            _katalog = json.load(open(path, encoding="utf-8"))
        else:
            _katalog = []
    return _katalog


def pozicii(pos):
    """Все записи каталога для позиции pos (номер строки таблицы брифа), в порядке файла."""
    return [e for e in katalog() if int(e.get("pozitsiya", -1)) == pos]


def entry(pos, idx=0):
    """idx-я запись позиции pos, либо None. При отсутствии — лог «ВСТАВКА ПРОПУЩЕНА»
    один раз на пару (pos, idx), чтобы не заспамить лог одним и тем же кадром за кадром."""
    ents = pozicii(pos)
    if idx >= len(ents):
        key = (pos, idx)
        if key not in _warned:
            _warned.add(key)
            print("ВСТАВКА ПРОПУЩЕНА: позиция %d" % pos, flush=True)
        return None
    return ents[idx]


def _kind(file):
    return "video" if os.path.splitext(file)[1].lower() in VIDEO_EXT else "photo"


def _raw_path(file):
    return os.path.join(RAW, file)


def _dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 6.0


# Ручные кропы источника (замечания режиссёра 02.01.2027 по листу/кадрам inflk_proba):
# чужой бренд/вывеска в кадре — брак, убираем его ДО cover()/наезда, кроя от исходника —
# так бренд не может всплыть ни при каком масштабе/сдвиге окна. Значения — доли (top,
# bottom, left, right), которые отрезаются от соответствующих краёв исходного файла.
MANUAL_CROP = {
    # его замечания 02.01 по контактному листу benzin-kontakt (run 53318679748):
    # разметка аэродромного типа (SLOW/20) повторяется в КАЖДОЙ полосе, вплотную к
    # цистерне — чтобы в кадре не осталось ни одной надписи, а машина заняла большую
    # часть, кроп снимает кабину и обе соседние полосы целиком, оставляя саму цистерну
    # крупно (проверено кроппингом контрольных кадров контактного листа).
    "benzovoz_01.jpg": (0.30, 0.18, 0.665, 0.17),
    # «DURAN SCHOTT MAINZ JENAAPGLAS 50 ml» — бренд лабораторной посуды слева на мерном
    # стакане; кроп слева убирает надпись целиком, справа — лишнее пустое поле за
    # стаканом, остаётся столб чёрной нефти и деление шкалы «40».
    "neft_sample_01.jpg": (0.0, 0.0, 0.42, 0.22),
    # «BEZOLOV BMB 95» — крупная вывеска марки топлива на табло колонки сверху кадра;
    # кроп сверху убирает вывеску, пистолет и корпус колонки (цифры счётчика нечитаемы
    # без марки) остаются.
    "zapravka_schetchik_01.jpg": (0.33, 0.0, 0.0, 0.0),
}


def _apply_manual_crop(file, im):
    c = MANUAL_CROP.get(file)
    if not c:
        return im
    top, bottom, left, right = c
    w, h = im.size
    return im.crop((int(w * left), int(h * top), int(w * (1 - right)), int(h * (1 - bottom))))


def _still(file):
    """Стоп-кадр: для фото — сам файл, для видео — один кадр ffmpeg (кэш на диске). Без
    заранее известной «хорошей» секунды (материал собирается заново) берём середину клипа,
    с отступом назад, если она не дала кадра (короткий клип/VFR-провал). Ручной кроп брендов
    (MANUAL_CROP) применяется здесь же, до грейда/кэша по (file, boost) в _load()."""
    kind = _kind(file)
    src = _raw_path(file)
    if kind != "video":
        return _apply_manual_crop(file, Image.open(src).convert("RGB"))
    d = _dur(src)
    want = max(0.5, d * 0.5)
    base = os.path.splitext(file)[0]
    for t in sorted({max(0.0, min(want, max(0.0, d - 0.1))), 1.0, 0.3}, reverse=True):
        dst = os.path.join(CACHE, "%s_%.2f.png" % (base, t))
        if not (os.path.exists(dst) and os.path.getsize(dst) > 500):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                            "-frames:v", "1", "-pix_fmt", "rgb24", dst])
        if os.path.exists(dst) and os.path.getsize(dst) > 500:
            return _apply_manual_crop(file, Image.open(dst).convert("RGB"))
    raise RuntimeError("не удалось извлечь стоп-кадр из %s" % file)


def _grade(im, boost=False):
    """Цветокоррекция в палитре v1 (брифа п.2а): холоднее, контраст выше, без «мыла».
    Внутри окна — подъём экспозиции (boost=True), полнокадровые вставки boost не получают."""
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


def _load(file, boost=False):
    key = (file, boost)
    if key not in _loaded:
        _loaded[key] = _grade(_still(file), boost)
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
    """Плавное появление/уход: ease-in-out, масштаб 0,96→1,00→0,96 и альфа 0→1→0.
    edge_in/edge_out=False — эта сторона не гаснет (стык со следующим/предыдущим планом
    того же окна — не появление из пустоты)."""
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
    """Окно НЕ должно пересекать прямоугольники занятых v1-элементов сцены — occupied
    передаётся сценой (список (x0,y0,x1,y1) в логических 1080p-координатах). При
    пересечении — assert с именем сцены и обоими прямоугольниками."""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    for ox0, oy0, ox1, oy1 in occupied:
        if x0 < ox1 and x1 > ox0 and y0 < oy1 and y1 > oy0:
            raise AssertionError(
                "realnoe.gate: окно пересекает элемент v1 в сцене %s — окно=(%.0f,%.0f,%.0f,%.0f) "
                "занято=(%.0f,%.0f,%.0f,%.0f)" % (scene, x0, y0, x1, y1, ox0, oy0, ox1, oy1))


def _shadow(base, x0, y0, w, h, r, alpha):
    """Мягкая тень под окном — просто blur, как у v1 панелей."""
    pad = int(40 * S)
    sw, sh = w + pad * 2, h + pad * 2
    sh_im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    from PIL import ImageDraw as _ID
    _ID.Draw(sh_im).rounded_rectangle([pad, pad + int(12 * S), pad + w, pad + int(12 * S) + h],
                                      radius=r, fill=(4, 6, 14, int(150 * alpha)))
    sh_im = sh_im.filter(ImageFilter.GaussianBlur(int(16 * S)))
    base.paste(sh_im, (x0 - pad, y0 - pad), sh_im)


def okno(d, pos, idx, cx, cy, w, h, t, dur, border=GOLD, r=16, k1=1.06, edge_in=True, edge_out=True,
         scene=None, occupied=()):
    """Окно в свободной зоне рисованной сцены: стоп-кадр с наездом+параллаксом, мягкой тенью
    и тонкой рамкой v1; появляется/уходит плавно. pos/idx — адресация по каталогу (см. шапку
    файла); если записи нет — ничего не рисуется (лог «ВСТАВКА ПРОПУЩЕНА»).

    ЖЕЛЕЗНОЕ ПРАВИЛО (его прямое требование 02.01 по серым полям на листе целого): подложка,
    тень и рамка рисуются ТОЛЬКО после entry(pos, idx) is not None — проверено ниже, это первая
    строка функции, до любого paste()/rounded_rectangle(). Разбор его трёх находок (run
    53323324653) показал другую причину: кадр физически загружался, но статичная проба 1
    кадр/с иногда ловила момент РОВНО в середине перехода 0,4-0,6 с (_pop()/_fade_edge()) —
    на таком кадре полупрозрачная картинка действительно выглядит плоским серым пятном,
    хотя в движении это обычный мягкий переход. Чинится не здесь, а таймингом вызова в
    scenes.py (старт/длительность подобраны так, чтобы ни один целый кадр не попадал в
    переход — см. комментарии у каждого вызова)."""
    e = entry(pos, idx)
    if e is None:
        return
    if occupied:
        gate(scene or ("poz%d" % pos), cx, cy, w, h, occupied)
    cxs, cys = cx * S, cy * S
    ws, hs = w * S, h * S
    scale_pop, alpha = _pop(t, dur, edge_in=edge_in, edge_out=edge_out)
    p = clamp(t / max(0.15, dur))
    scale = scale_pop * _naezd(p, k1)
    fw, fh = ws * scale, hs * scale
    frame = _cover_parallax(_load(e["file"], boost=True), fw, fh, p).convert("RGBA")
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


def fon(d, pos, idx, t, dur, dim=0.45, tone=(20, 60, 120)):
    """Полный кадр ПОД рисованными элементами сцены — приглушён/тонирован, переток 0,4 с,
    плашки v1 рисуются поверх как обычно (брифа таблица строка 1/13/17)."""
    e = entry(pos, idx)
    if e is None:
        return
    if e.get("nizkoe"):
        raise AssertionError("realnoe.fon: низкое разрешение на весь экран запрещено — "
                             "позиция %d файл %s" % (pos, e.get("file")))
    p = clamp(t / max(0.15, dur))
    frame = _cover(_load(e["file"]), W * S * _naezd(p), H * S * _naezd(p))
    frame = _dim_tone(frame, dim, tone).convert("RGBA")
    frame = _set_alpha_mult(frame, _fade_edge(t, dur))
    x0, y0 = (frame.size[0] - W * S) // 2, (frame.size[1] - H * S) // 2
    d._image.paste(frame, (-x0, -y0), frame)


def fon_polny(d, pos, idx, t, dur):
    """Полный кадр БЕЗ приглушения, 0,4 с переток."""
    e = entry(pos, idx)
    if e is None:
        return
    if e.get("nizkoe"):
        raise AssertionError("realnoe.fon_polny: низкое разрешение на весь экран запрещено — "
                             "позиция %d файл %s" % (pos, e.get("file")))
    p = clamp(t / max(0.15, dur))
    frame = _cover(_load(e["file"]), W * S * _naezd(p), H * S * _naezd(p)).convert("RGBA")
    frame = _set_alpha_mult(frame, _fade_edge(t, dur))
    x0, y0 = (frame.size[0] - W * S) // 2, (frame.size[1] - H * S) // 2
    d._image.paste(frame, (-x0, -y0), frame)
