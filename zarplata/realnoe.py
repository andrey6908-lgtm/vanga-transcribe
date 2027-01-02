#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАРПЛАТА КОМБИ: реальные вставки поверх рисованных сцен v1 — перенос infl/realnoe.py
(БРИФ-КОМБИ.md п.4.1/п.1). Движение — наезд 1,00→1,06 за план, без проигрывания видео, поэтому
из каждого клипа берётся ОДИН стоп-кадр. Окна появляются/уходят плавно (ease-in-out,
масштаб 0,96→1,00), мягкая тень, тонкая рамка v1, лёгкий параллакс при наезде,
цветокоррекция в палитре v1 (холоднее, контраст выше) — брифа п.2.

АДРЕСАЦИЯ МАТЕРИАЛА: материал собирается отдельным агентом, имена файлов заранее не
известны. Вместо словаря — каталог `katalog.json` в релизе zarplata-archiv: список записей
{pozitsiya, file, chto_na_kadre, shirina, vysota, nizkoe, snyat}, pozitsiya — номер СТРОКИ
таблицы БРИФ-КОМБИ.md (1..14). okno()/fon()/fon_polny() принимают НОМЕР ПОЗИЦИИ (и индекс
вставки внутри неё, если их несколько на одну строку, в порядке появления в каталоге после
фильтра snyat — см. ниже). Если записи нет — функция ничего не рисует и пишет в лог
«ВСТАВКА ПРОПУЩЕНА: позиция N», рендер не падает (гейт ниже).

ФИЛЬТР «SNYAT» (БРИФ-КОМБИ.md, раздел «МАТЕРИАЛ»): часть записей каталога помечена
"snyat": true — это исторические документы и кадр с водяным знаком фотобанка, забракованные
режиссёром. Такие записи исключаются из каталога ЦЕЛИКОМ при загрузке (katalog()) — pozicii()/
entry() их не видят вовсе, как будто их не существует; идексация idx для оставшихся записей
внутри одной позиции идёт по порядку появления УЖЕ ПОСЛЕ этого фильтра.

Файл с nizkoe=true (ширина < 1920) разрешён только в okno(), на полный кадр (fon/fon_polny)
такой файл ставить нельзя — это его жёсткое правило, здесь это assert.

Палитру, цвет кромки рамки (GOLD) и геометрию берём из zarplata/scenes.py/zarplata/engine.py
(констант этого ролика), не из infl/vvp.

Без CapCut-слоёв sloi.py: для этого ролика расслоение на экспортные слои не заказано (нет
zarplatak_sloi.yml) — рисуем прямо в d, без обёрток sloi.forced()."""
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
    """Каталог материала (список записей), читается один раз из realnoe_raw/katalog.json.
    Записи с "snyat": true (забракованные режиссёром) отфильтровываются тут же — дальше по
    коду их как будто не существует."""
    global _katalog
    if _katalog is None:
        path = os.path.join(RAW, "katalog.json")
        if os.path.exists(path):
            raw = json.load(open(path, encoding="utf-8"))
            _katalog = [e for e in raw if not e.get("snyat")]
        else:
            _katalog = []
    return _katalog


def pozicii(pos):
    """Все (не снятые) записи каталога для позиции pos (номер строки таблицы брифа), в
    порядке файла."""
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


# Ручные кропы источника (БРИФ-КОМБИ.md, раздел «МАТЕРИАЛ» — три кадра, проверенные режиссёром
# глазами 02.01.2027): чужой бренд/вывеска/рекламная строка в кадре — брак, убираем его ДО
# cover()/наезда, кроя от исходника — так он не может всплыть ни при каком масштабе/сдвиге
# окна. Значения — доли (top, bottom, left, right), которые отрезаются от соответствующих
# краёв исходного файла. Фракции — первый проход по его словесному описанию; финальную цифру
# смотрим на контрольном PNG пробы (KADR_s*.png) и при необходимости поправим.
MANUAL_CROP = {
    # «chek_lentoy_01.jpg» (сцена s12, позиция 6): в шапке чека мелким шрифтом читаются
    # название заведения «Pizza Chicago» и телефон — кроп верхних 20%, тело чека (позиции,
    # сумма) остаётся целиком.
    "chek_lentoy_01.jpg": (0.20, 0.0, 0.0, 0.0),
    # «schet_komunalka_02.jpg» (сцена s12, позиция 6): на обложке квитанции рекламная строка
    # — кроп верхних 15%, графы и сумма к оплате остаются.
    "schet_komunalka_02.jpg": (0.15, 0.0, 0.0, 0.0),
    # «eskalator_vniz_03.jpg» (сцена s08, позиция 5, КЛЮЧЕВОЙ кадр ролика — диктор прямо
    # называет «эскалатор, который едет вниз»): в верхней ТРЕТИ кадра читаются вывески/витрины
    # магазинов торгового центра (каталог сам это фиксирует) — кроп верхних 33%, ступени и
    # перспектива вниз остаются целиком.
    "eskalator_vniz_03.jpg": (0.33, 0.0, 0.0, 0.0),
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
    """Цветокоррекция в палитре v1 (брифа п.2): холоднее, контраст выше, без «мыла».
    Внутри окна — подъём экспозиции (boost=True, поднят 02.01 по его замечанию «окна слишком
    прозрачные» — кадр должен читаться ясно, не мутным пятном), полнокадровые вставки boost
    не получают."""
    if boost:
        im = ImageEnhance.Brightness(im).enhance(1.42)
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
    """Cover с лёгким дрейфом кадра внутри себя (параллакс при наезде, брифа п.2). Дрейф
    сознательно узкий (1,04, было 1,08, его замечание 02.01): на широком дрейфе к концу
    плана кроп может уехать в нерепрезентативный (тёмный/пустой) угол исходника, и окно
    вместо кадра показывает мутное пятно."""
    big = _cover(im, w * 1.04, h * 1.04)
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


def _pop(t, dur, pop=0.35, edge_in=True, edge_out=True):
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
    ПОРЯДОК (его замечание 02.01 — подложка/рамка/тень не должны рисоваться раньше, чем кадр
    реально загружен): сначала пробуем получить и собрать кадр целиком (_cover_parallax),
    и ТОЛЬКО если это удалось — рисуем тень, вставляем кадр и обводим рамкой. Любая ошибка
    на этом шаге (файла нет на раннере, битый стоп-кадр и т.п.) — окно не рисуется вовсе,
    в лог идёт «ВСТАВКА ПРОПУЩЕНА: позиция N, сцена sNN»."""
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
    try:
        frame = _cover_parallax(_load(e["file"], boost=True), fw, fh, p).convert("RGBA")
    except Exception as exc:
        key = ("okno-fail", pos, idx)
        if key not in _warned:
            _warned.add(key)
            print("ВСТАВКА ПРОПУЩЕНА: позиция %d, сцена %s (кадр не загрузился: %s)" %
                  (pos, scene or "?", exc), flush=True)
        return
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


def _fon_frame(pos, idx, scene, fn_name):
    """Общий шаг для fon()/fon_polny(): получить запись каталога и реально загрузить кадр
    ДО какой-либо отрисовки (его замечание 02.01 — подложка не рисуется раньше кадра).
    Возвращает (entry, loaded_image) либо (None, None), если вставки нет или файл не
    загрузился — в обоих случаях вызывающая функция не рисует вообще ничего."""
    e = entry(pos, idx)
    if e is None:
        return None, None
    if e.get("nizkoe"):
        raise AssertionError("realnoe.%s: низкое разрешение на весь экран запрещено — "
                             "позиция %d файл %s" % (fn_name, pos, e.get("file")))
    try:
        im = _load(e["file"])
    except Exception as exc:
        key = ("fon-fail", pos, idx)
        if key not in _warned:
            _warned.add(key)
            print("ВСТАВКА ПРОПУЩЕНА: позиция %d, сцена %s (кадр не загрузился: %s)" %
                  (pos, scene or "?", exc), flush=True)
        return None, None
    return e, im


def fon(d, pos, idx, t, dur, dim=0.45, tone=(20, 60, 120), scene=None):
    """Полный кадр ПОД рисованными элементами сцены — приглушён/тонирован, переток 0,4 с,
    плашки v1 рисуются поверх как обычно (брифа таблица строка 14)."""
    e, im = _fon_frame(pos, idx, scene, "fon")
    if e is None:
        return
    p = clamp(t / max(0.15, dur))
    frame = _cover(im, W * S * _naezd(p), H * S * _naezd(p))
    frame = _dim_tone(frame, dim, tone).convert("RGBA")
    frame = _set_alpha_mult(frame, _fade_edge(t, dur))
    x0, y0 = (frame.size[0] - W * S) // 2, (frame.size[1] - H * S) // 2
    d._image.paste(frame, (-x0, -y0), frame)


def fon_polny(d, pos, idx, t, dur, scene=None):
    """Полный кадр БЕЗ приглушения, 0,4 с переток (брифа таблица строки 1 и 5)."""
    e, im = _fon_frame(pos, idx, scene, "fon_polny")
    if e is None:
        return
    p = clamp(t / max(0.15, dur))
    frame = _cover(im, W * S * _naezd(p), H * S * _naezd(p)).convert("RGBA")
    frame = _set_alpha_mult(frame, _fade_edge(t, dur))
    x0, y0 = (frame.size[0] - W * S) // 2, (frame.size[1] - H * S) // 2
    d._image.paste(frame, (-x0, -y0), frame)
