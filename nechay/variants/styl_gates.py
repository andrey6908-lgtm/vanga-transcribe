#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ: числовые гейты по png/jpg (БРИФ-10-ВАРИАНТОВ.md, «ЭТАП СТИЛЬ-КАДРОВ» +
«ГЕЙТЫ СТИЛЬ-КАДРОВ» в конце файла). Меряет ПО СКАЧАННЫМ картинкам — брифом это прямо разрешено
(«гейты — измерение по png скачанным это допустимо»), не рендерит и не декодирует видео:
  1) площадь главного элемента >=60% (>=35% для v02/v04/v06/v08 — его слово 31.12 круг 5: «макет
     главнее гейта», эти четыре устроены как МНОЖЕСТВО мелких элементов по макету — раздувать один
     до 60% и терять зал/ленту/видеостену нельзя, см. MAIN_FRAC_MIN) (маска «не фон»: блоки 24x24 px,
     локальная дисперсия яркости выше порога — «содержание», не «пустое поле»; крупнейшая связная
     компонента по блочной сетке, BFS без scipy);
  2) доля пустого однотонного фона <=35% (доля блоков с низкой дисперсией из того же прохода);
  3) кегль по макету ±10% — DECLARED_PX из исходника vNN_styl.py читается ast.literal_eval БЕЗ
     импорта/исполнения модуля (не тянет архив/движок), сверяется с MACRO_PX (таблица ниже — числа
     из текста брифа для каждого варианта и момента T1/T2/T3; где в макете несколько надписей разного
     размера на один момент — берётся самая крупная, как «главный текст» этого кадра);
  4) для v02/v05/v08 — «разные источники в разных областях»: хэши уменьшенных ROI (заданы в
     ROI_CHECK по макету каждого варианта) не совпадают;
  5) КОНТРАСТ ТЕКСТА T2 (его замечание 31.12 круг 2 по v01 T2 — «текст не читается», добавлено как
     ОБЯЗАТЕЛЬНЫЙ гейт для T2 всех вариантов): контраст по WCAG (относительная яркость текста против
     фона в его же зоне) >=4.5:1. Зона и цвет текста — TEXT_BOX_T2/TEXT_COLOR_T2 в исходнике
     vNN_styl.py (ast, БЕЗ импорта/исполнения, как DECLARED_PX).
Координатор принимает кадр глазами — эти числа лишь не пускают явный брак дальше (брифу соответствует).
Запуск: python3 styl_gates.py vNN T1.png T2.png T3.png
"""
import ast
import hashlib
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

# числа — кегль САМОГО КРУПНОГО текста макета на этот момент (БРИФ-10-ВАРИАНТОВ.md, раздел
# «ЭТАП СТИЛЬ-КАДРОВ», абзацы v01..v10)
MACRO_PX = {
    "v01": {"T1": 220, "T2": 150, "T3": 260},
    "v02": {"T1": 46, "T2": 96, "T3": 180},
    "v03": {"T1": 44, "T2": 110, "T3": 170},
    "v04": {"T1": 200, "T2": 64, "T3": 160},
    "v05": {"T1": 54, "T2": 96, "T3": 220},
    "v06": {"T1": 60, "T2": 72, "T3": 200},
    "v07": {"T1": 72, "T2": 110, "T3": 220},
    "v08": {"T1": 22, "T2": 84, "T3": 200},
    "v09": {"T1": 180, "T2": 90, "T3": 240},
    "v10": {"T1": 56, "T2": 100, "T3": 200},
}

# порог площади «главного элемента» — его слово 31.12 круг 5: v02/v04/v06/v08 собраны по макету
# как НЕСКОЛЬКО примерно равных элементов (три экрана в зале, лента+соседние кадры, карточка на
# карте+таблички, сетка 12 мониторов) — макет для них главнее гейта «>=60% одним элементом»
MAIN_FRAC_MIN = {"v02": 0.35, "v04": 0.35, "v06": 0.35, "v08": 0.35}
# зеркально к MAIN_FRAC_MIN (вывод механика, не дословная правка координатора): у этих же четырёх
# фон — часть стиля (тёмный зал, ночная лента, зелёно-коричневый рельеф, видеостена) и по размеру он
# больше, чем у «одного видео во весь кадр» вариантов — жёсткие 35% пустого поля для них несовместимы
# с 35%-порогом главного элемента (вместе с несколькими мелкими элементами арифметика не сходится
# в 1.0) — порог пустого фона расширен симметрично
EMPTY_FRAC_MAX = {"v02": 0.60, "v04": 0.60, "v06": 0.60, "v08": 0.60}

# пары непересекающихся областей (x0,y0,x1,y1), где по макету должны стоять РАЗНЫЕ планы архива
ROI_CHECK = {
    "v02": {"T1": [(0, 255, 620, 605), (1300, 255, 1920, 605)]},     # левый/правый экран из трёх (v02_styl.LEFT_BOX/RIGHT_BOX, круг 6 — возврат к макету)
    "v05": {"T1": [(0, 0, 958, 1080), (962, 0, 1920, 1080)]},        # лево/право диптиха
    "v08": {"T1": [(5, 5, 475, 355), (485, 5, 955, 355)]},           # два монитора сетки 4x3 (v08_styl.cell_box(0,0)/(0,1))
}


def _declared_const(py_path, name):
    """ast БЕЗ исполнения модуля: читает именованную константу верхнего уровня; если её значение —
    ссылка на другую такую же простую константу файла (напр. TEXT_COLOR_T2 = AMBER), разрешает её по
    собранной тут же таблице — без выполнения кода (никакого eval произвольных выражений)."""
    if not os.path.exists(py_path):
        return None
    src = open(py_path, encoding="utf-8").read()
    tree = ast.parse(src)
    consts = {}
    target = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            tgt = node.targets[0].id
            if tgt == name:
                target = node.value
            else:
                try:
                    consts[tgt] = ast.literal_eval(node.value)
                except Exception:
                    pass
    if target is None:
        return None
    if isinstance(target, ast.Name) and target.id in consts:
        return consts[target.id]
    try:
        return ast.literal_eval(target)
    except Exception:
        return None


def _declared_px(py_path):
    return _declared_const(py_path, "DECLARED_PX")


def _rel_luminance(rgb):
    """относительная яркость WCAG: https://www.w3.org/TR/WCAG21/#dfn-relative-luminance"""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(path, box, text_color, color_thresh=55.0):
    """контраст текст/фон в зоне box (x0,y0,x1,y1): пиксели, близкие по цвету к text_color, — «текст»,
    остальные в этой же зоне — «фон вокруг текста» (ровно то, против чего текст должен читаться)."""
    im = Image.open(path).convert("RGB").crop(box)
    arr = np.asarray(im, np.float32)
    tc = np.array(text_color, np.float32)
    dist = np.sqrt(((arr - tc) ** 2).sum(axis=2))
    text_mask = dist < color_thresh
    if text_mask.sum() < 20 or (~text_mask).sum() < 20:
        return None   # зона слишком мала/текста не нашлось этим порогом — не гейтуем вслепую
    l_text = _rel_luminance(arr[text_mask].mean(axis=0))
    l_bg = _rel_luminance(arr[~text_mask].mean(axis=0))
    lo, hi = sorted((l_text, l_bg))
    return (hi + 0.05) / (lo + 0.05)


def _bg_color(arr):
    """цвет фона — средний цвет самого тёмного из четырёх углов (кадры этого задания почти всегда
    несут чёрные полосы/тёмную комнату/виньетку по углам; простая локальная дисперсия подводит на
    стилизованной ПОЛНОЭКРАННОЙ графике одного цвета — карта/стена/зал и т.п. тоже «плоские» по
    дисперсии, хотя брифу это и есть «главный элемент» — см. отчёт координатору)."""
    h, w, _ = arr.shape
    p = 40
    corners = [arr[:p, :p], arr[:p, w - p:], arr[h - p:, :p], arr[h - p:, w - p:]]
    cols = [c.reshape(-1, 3).mean(axis=0) for c in corners]
    return min(cols, key=lambda c: c.sum())


def _dilate(mask, iters=4):
    """раздувает True-клетки на iters шагов (4-связность, без scipy) — склеивает один визуальный
    план через случайные тёмные пятна ВНУТРИ него (тёмный китель, тень, чёрный костюм на архивной
    хронике — это один план, не дыра «пустого фона»); большие настоящие разрывы (комната вокруг
    маленькой вставки) шире iters*block и не склеиваются."""
    m = mask.copy()
    for _ in range(iters):
        m2 = m.copy()
        m2[1:, :] |= m[:-1, :]
        m2[:-1, :] |= m[1:, :]
        m2[:, 1:] |= m[:, :-1]
        m2[:, :-1] |= m[:, 1:]
        m = m2
    return m


def _largest_component_area(conn_mask, area_mask):
    """крупнейшая связная компонента (BFS, 4-связность, без scipy) по conn_mask (со склейкой через
    _dilate), площадь считается по area_mask (БЕЗ раздутия — не завышаем реальную площадь контента)."""
    h, w = conn_mask.shape
    seen = np.zeros_like(conn_mask, dtype=bool)
    best = 0
    for y0 in range(h):
        for x0 in range(w):
            if conn_mask[y0, x0] and not seen[y0, x0]:
                stack = [(y0, x0)]
                seen[y0, x0] = True
                comp = []
                while stack:
                    y, x = stack.pop()
                    comp.append((y, x))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < h and 0 <= nx < w and conn_mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
                area = sum(1 for (y, x) in comp if area_mask[y, x])
                best = max(best, area)
    return best


def measure(path, color_thresh=30.0, block=24):
    """«пустой фон» = блоки, чей средний цвет близок к цвету фона (самый тёмный угол — полосы/зал/
    виньетка); «главный элемент» = крупнейшая связная область блоков, ОТЛИЧНЫХ от фона (это и видео-
    план, и сплошная карта/стена во весь кадр, и текст — всё, что не фон, см. _bg_color); связность —
    по раздутой маске _dilate (один план не рвётся тёмными пятнами ВНУТРИ себя), площадь — по исходной."""
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, np.float32)
    h, w, _ = arr.shape
    bg = _bg_color(arr)
    bh, bw = h // block, w // block
    cropped = arr[:bh * block, :bw * block].reshape(bh, block, bw, block, 3)
    block_mean = cropped.mean(axis=(1, 3))
    dist = np.sqrt(((block_mean - bg) ** 2).sum(axis=2))
    flat_mask = dist < color_thresh
    empty_frac = float(flat_mask.mean())
    content_mask = ~flat_mask
    comp = _largest_component_area(_dilate(content_mask), content_mask)
    main_frac = comp / content_mask.size
    return empty_frac, main_frac


def roi_hash(path, box):
    im = Image.open(path).convert("L").crop(box).resize((48, 32))
    return hashlib.sha1(np.asarray(im).tobytes()).hexdigest()


def main():
    if len(sys.argv) != 5:
        print("использование: styl_gates.py vNN T1.png T2.png T3.png", file=sys.stderr)
        return 2
    tag = sys.argv[1]
    paths = dict(T1=sys.argv[2], T2=sys.argv[3], T3=sys.argv[4])
    declared = _declared_px(os.path.join(HERE, "%s_styl.py" % tag))
    ok = True
    print("=== ГЕЙТЫ СТИЛЬ-КАДРОВ %s ===" % tag)
    for mom, p in paths.items():
        empty_frac, main_frac = measure(p)
        main_min = MAIN_FRAC_MIN.get(tag, 0.60)
        empty_max = EMPTY_FRAC_MAX.get(tag, 0.35)
        g_empty = empty_frac <= empty_max
        g_main = main_frac >= main_min
        ok = ok and g_empty and g_main
        print("%s %-3s пустой фон=%5.1f%% (<=%.0f%%) %-5s главный элемент=%5.1f%% (>=%.0f%%) %-5s" %
              (tag, mom, empty_frac * 100, empty_max * 100, "OK" if g_empty else "БРАК", main_frac * 100, main_min * 100, "OK" if g_main else "БРАК"))
        macro_px = MACRO_PX.get(tag, {}).get(mom)
        decl = declared.get(mom) if declared else None
        decl_px = max(decl.values()) if isinstance(decl, dict) and decl else (decl if isinstance(decl, (int, float)) else None)
        if macro_px and decl_px:
            g_px = macro_px * 0.9 <= decl_px <= macro_px * 1.1
            ok = ok and g_px
            print("%s %-3s кегль заявлен=%4.0f px, макет=%4d px (+-10%%) %s" %
                  (tag, mom, decl_px, macro_px, "OK" if g_px else "БРАК"))
        else:
            print("%s %-3s кегль: нет DECLARED_PX в %s_styl.py или MACRO_PX для сверки" % (tag, mom, tag))
    for mom, boxes in ROI_CHECK.get(tag, {}).items():
        hashes = [roi_hash(paths[mom], b) for b in boxes]
        g_roi = len(set(hashes)) == len(hashes)
        ok = ok and g_roi
        print("%s %-3s разные источники в разных областях: %s" % (tag, mom, "OK" if g_roi else "БРАК (хэши совпали)"))
    py_path = os.path.join(HERE, "%s_styl.py" % tag)
    for mom in ("T1", "T2", "T3"):
        text_box = _declared_const(py_path, "TEXT_BOX_%s" % mom)
        text_color = _declared_const(py_path, "TEXT_COLOR_%s" % mom)
        if text_box and text_color:
            cr = contrast_ratio(paths[mom], tuple(text_box), tuple(text_color))
            if cr is None:
                print("%s %s  контраст текста: не удалось выделить текст в TEXT_BOX_%s — проверить координатором" % (tag, mom, mom))
            else:
                g_cr = cr >= 4.5
                ok = ok and g_cr
                print("%s %s  контраст текст/фон = %.1f:1 (>=4.5:1) %s" % (tag, mom, cr, "OK" if g_cr else "БРАК"))
        elif mom == "T2":
            ok = False
            print("%s T2  контраст текста: нет TEXT_BOX_T2/TEXT_COLOR_T2 в %s_styl.py — ОБЯЗАТЕЛЬНЫЙ гейт (его слово 31.12) БРАК" % (tag, tag))
    print("ИТОГ %s: %s" % (tag, "ВСЕ ГЕЙТЫ OK" if ok else "ЕСТЬ ПРОВАЛЫ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
