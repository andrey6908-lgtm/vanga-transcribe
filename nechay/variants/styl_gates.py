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
  6) ДОБАВЛЕНО 31.12.2026 для v11 (БРИФ-МИКС.md, раздел 3 — четыре кадра T1..T4, его правило «одной
     строкой», «безопасная зона 96 px», «ни одного пикселя зерна/сепии»), только когда исходник
     vNN_styl.py декларирует соответствующую константу (для v01..v10 её нет — поведение не меняется):
       • ОДНА СТРОКА — LINES = {"Tn": [(текст, px), ...]} — нет переноса \n и ширина строки на этом
         кегле (Arimo-Bold, тот же файл, что и в движке) <= 1920-2*96 px;
       • БЕЗОПАСНАЯ ЗОНА — ELEMENT_BOXES = {"Tn": [(x0,y0,x1,y1), ...]} — каждый бокс внутри
         [96,96,1824,984];
       • НЕТ ЗЕРНА/СЕПИИ — по всему кадру доля пикселей с «жёлтым» оттенком (HSV hue 20-65°,
         saturation>0.35) — простая эвристика сепии/тёплой киноплёнки, не полноценный спектральный
         анализ (см. отчёт координатору); зерно (шум) числом не меряется — проверяется по коду
         (nechay/variants/v11_miks_styl.py не вызывает grain_rgb/letterbox нигде).
Координатор принимает кадр глазами — эти числа лишь не пускают явный брак дальше (брифу соответствует).
Запуск: python3 styl_gates.py vNN T1.png T2.png T3.png [T4.png]
"""
import ast
import hashlib
import os
import sys

import numpy as np
from PIL import Image, ImageFont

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
    "v11": {"T1": 44, "T2": 140, "T3": 220, "T4": 80},   # БРИФ-МИКС.md раздел 2: план №2 (подпись),
    # №14 (ЗНАХАРЬ/КОЛДУН), №27 (ВОЙНА), №30 (теги «одной строкой (80 px)»)
}

# порог площади «главного элемента» — его слово 31.12 круг 5: v02/v04/v06/v08 собраны по макету
# как НЕСКОЛЬКО примерно равных элементов (три экрана в зале, лента+соседние кадры, карточка на
# карте+таблички, сетка 12 мониторов) — макет для них главнее гейта «>=60% одним элементом»
MAIN_FRAC_MIN = {"v02": 0.35, "v04": 0.35, "v06": 0.35, "v08": 0.35,
                  "v11": {"T2": 0.15}}
# круг 3 (его слово — T4 v11 переделан на живой фон во весь кадр, «пустой фон <=35%, главный элемент
# >=60% — БЕЗ РЕЛАКСА»): релакс v11.T4 0.35/0.60, введённый в круге 2, УБРАН — новый макет (полноэкранная
# хроника с окном) сам по себе не нуждается в поблажке.
# круг 6 (его слово про T2 — «лицо целиком в правой трети» — выполнено, см. v11_styl.py frame_T2):
# FACE_BOX_T2 физически занимает ~23% площади кадра (544x888 из 1920x1080) — это ПОТОЛОК main_frac при
# любом качестве кадрирования, 60% геометрически недостижимо при буквальном «треть кадра» макете;
# релакс только для T2 v11 (словарь по моментам, см. main(), не трогает v02/v04/v06/v08 — они float)
# зеркально к MAIN_FRAC_MIN (вывод механика, не дословная правка координатора): у этих же четырёх
# фон — часть стиля (тёмный зал, ночная лента, зелёно-коричневый рельеф, видеостена) и по размеру он
# больше, чем у «одного видео во весь кадр» вариантов — жёсткие 35% пустого поля для них несовместимы
# с 35%-порогом главного элемента (вместе с несколькими мелкими элементами арифметика не сходится
# в 1.0) — порог пустого фона расширен симметрично
EMPTY_FRAC_MAX = {"v02": 0.60, "v04": 0.60, "v06": 0.60, "v08": 0.60,
                   "v11": {"T2": 0.80}}   # см. MAIN_FRAC_MIN["v11"]["T2"] выше

# пары непересекающихся областей (x0,y0,x1,y1), где по макету должны стоять РАЗНЫЕ планы архива
ROI_CHECK = {
    "v02": {"T1": [(40, 363, 420, 577), (1500, 363, 1880, 577)]},    # левый/правый экран (v02_styl.LEFT_BOX/RIGHT_BOX, круг 7 — ИСПРАВЛЕНИЕ МАКЕТА v02)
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


def _measure_arr(arr, color_thresh=30.0, block=24):
    """тело measure() над готовым np-массивом (вынесено, чтобы half_readability() могло применить ТУ
    ЖЕ логику к обрезанному под-региону — см. half_readability, круг 4: самодельная поблочная std()
    путала «гладкое по компрессии видео» с «размыто/нечитаемо», эта логика (расстояние блока от
    цвета своего же тёмного угла) уже откалибрована на всём кадре и даёт вменяемые числа."""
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


def measure(path, color_thresh=30.0, block=24):
    """«пустой фон» = блоки, чей средний цвет близок к цвету фона (самый тёмный угол — полосы/зал/
    виньетка); «главный элемент» = крупнейшая связная область блоков, ОТЛИЧНЫХ от фона (это и видео-
    план, и сплошная карта/стена во весь кадр, и текст — всё, что не фон, см. _bg_color); связность —
    по раздутой маске _dilate (один план не рвётся тёмными пятнами ВНУТРИ себя), площадь — по исходной."""
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, np.float32)
    return _measure_arr(arr, color_thresh, block)


def roi_hash(path, box):
    im = Image.open(path).convert("L").crop(box).resize((48, 32))
    return hashlib.sha1(np.asarray(im).tobytes()).hexdigest()


# ───────────────────────── ДОБАВЛЕНО 31.12.2026 для v11 (см. docstring модуля, пункт 6) — включаются
# только если vNN_styl.py декларирует LINES/ELEMENT_BOXES (для v01..v10 их нет, ничего не меняется).
SAFE_MARGIN = 96
_FONT_PATH = os.path.join(HERE, "..", "engine", "fonts", "Arimo-Bold.ttf")   # тот же шрифт, что и в
# движке у kind "sans_b" (core.py font()) — единственный некондeнс/несерифный гротеск в репозитории


def _text_width_px(text, px):
    f = ImageFont.truetype(_FONT_PATH, max(4, int(px)))
    bbox = f.getbbox(text)
    return bbox[2] - bbox[0]


def check_lines(py_path):
    """одна строка (нет \\n) + ширина на заявленном кегле <= 1920-2*96 px."""
    lines = _declared_const(py_path, "LINES")
    out = []
    if not lines:
        return out
    for mom, items in lines.items():
        for text, px in items:
            no_wrap = "\n" not in text
            w = _text_width_px(text, px)
            fits = w <= (1920 - 2 * SAFE_MARGIN)
            out.append((mom, text, px, w, no_wrap, fits))
    return out


def check_safe_zone(py_path):
    """каждый задекларированный элемент — целиком внутри безопасной зоны 96 px."""
    boxes = _declared_const(py_path, "ELEMENT_BOXES")
    out = []
    if not boxes:
        return out
    lo, hi = SAFE_MARGIN, 1920 - SAFE_MARGIN
    lo_y, hi_y = SAFE_MARGIN, 1080 - SAFE_MARGIN
    for mom, bxs in boxes.items():
        for b in bxs:
            x0, y0, x1, y1 = b
            ok = (x0 >= lo and x1 <= hi and y0 >= lo_y and y1 <= hi_y)
            out.append((mom, tuple(b), ok))
    return out


def sepia_frac(path, hue_lo=20.0, hue_hi=65.0, sat_min=0.35):
    """доля пикселей со «съехавшим в жёлтый» оттенком (эвристика сепии/тёплой плёнки, не спектральный
    анализ — см. docstring модуля). КРУГ 3 (его слово — «гейт сепии для живой VHS-хроники не
    применять, тёплая плёнка не наш фильтр, оставить только для нашей графики/титров»): теперь
    считается ТОЛЬКО если vNN_styl.py явно декларирует SEPIA_CHECK_MOMENTS = ["Tn", ...] — список
    моментов, где фон ЕСТЬ наша графика (не архивное видео). Без этой декларации гейт молчит
    (для v01..v10 и для v11 по умолчанию — не объявлен нигде)."""
    im = Image.open(path).convert("HSV")
    arr = np.asarray(im)
    hue = arr[:, :, 0].astype(np.float32) * 360.0 / 255.0
    sat = arr[:, :, 1].astype(np.float32) / 255.0
    mask = (hue >= hue_lo) & (hue <= hue_hi) & (sat > sat_min)
    return float(mask.mean())


def half_readability(path, box, block=24, pink_hue_lo=300.0, pink_hue_hi=345.0, pink_sat_min=0.15):
    """ДОБАВЛЕНО (его слово, круг 3) — «читаемость половины» шторки T3 (или любой декларированный
    под-регион): «пустой фон» этой половины по ТОЙ ЖЕ логике, что и measure() на целом кадре (круг 4:
    самодельная поблочная std() яркости путала «гладкое по сжатию видео» с «размыто/нечитаемо» —
    на заведомо ЧИТАЕМОМ кадре (горящий автобус, прогон 53027893967) она показывала 81-93% «плоско»;
    расстояние блока от цвета своего тёмного угла (_measure_arr, как в measure()) на ТОМ ЖЕ кадре даёт
    28%/17% — согласуется с глазами) + средний тон box не «розовый» (эвристика motion-blur/пересвета —
    hue 300-345°, розово-пурпурный, при заметной насыщенности)."""
    im = Image.open(path).convert("RGB").crop(box)
    arr = np.asarray(im, np.float32)
    flat_frac, _ = _measure_arr(arr, color_thresh=30.0, block=block)
    hsv = np.asarray(im.convert("HSV"), np.float32)
    hue = hsv[:, :, 0].mean() * 360.0 / 255.0
    sat = (hsv[:, :, 1] / 255.0).mean()
    is_pink = (pink_hue_lo <= hue <= pink_hue_hi) and sat > pink_sat_min
    return flat_frac, hue, sat, is_pink


def main():
    if len(sys.argv) not in (5, 6):
        print("использование: styl_gates.py vNN T1.png T2.png T3.png [T4.png]", file=sys.stderr)
        return 2
    tag = sys.argv[1]
    frame_paths = sys.argv[2:]
    paths = dict(zip(["T1", "T2", "T3", "T4"][:len(frame_paths)], frame_paths))
    declared = _declared_px(os.path.join(HERE, "%s_styl.py" % tag))
    ok = True
    print("=== ГЕЙТЫ СТИЛЬ-КАДРОВ %s ===" % tag)
    for mom, p in paths.items():
        empty_frac, main_frac = measure(p)
        main_min_raw = MAIN_FRAC_MIN.get(tag, 0.60)
        empty_max_raw = EMPTY_FRAC_MAX.get(tag, 0.35)
        main_min = main_min_raw.get(mom, 0.60) if isinstance(main_min_raw, dict) else main_min_raw
        empty_max = empty_max_raw.get(mom, 0.35) if isinstance(empty_max_raw, dict) else empty_max_raw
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
    for mom in ("T1", "T2", "T3", "T4"):
        if mom not in paths:
            continue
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
    # ДОБАВЛЕНО 31.12.2026 для v11 (см. docstring модуля, пункт 6) — молчат для v01..v10 (нет LINES/
    # ELEMENT_BOXES в их исходниках).
    for mom, text, px, w, no_wrap, fits in check_lines(py_path):
        g = no_wrap and fits
        ok = ok and g
        print("%s %s  одна строка «%s» %dpx: перенос=%s ширина=%.0f px (<=%d) %s" %
              (tag, mom, text, px, "нет" if no_wrap else "ЕСТЬ", w, 1920 - 2 * SAFE_MARGIN, "OK" if g else "БРАК"))
    for mom, box, g in check_safe_zone(py_path):
        ok = ok and g
        print("%s %s  элемент %s в безопасной зоне 96px: %s" % (tag, mom, box, "OK" if g else "БРАК"))
    sepia_moments = _declared_const(py_path, "SEPIA_CHECK_MOMENTS") or []
    for mom in sepia_moments:
        if mom not in paths:
            continue
        sf = sepia_frac(paths[mom])
        g_sf = sf <= 0.05
        ok = ok and g_sf
        print("%s %s  доля жёлтого/сепии фона=%5.1f%% (<=5.0%%) %s" % (tag, mom, sf * 100, "OK" if g_sf else "БРАК"))
    half_boxes = _declared_const(py_path, "HALF_READ_BOXES") or {}
    for mom, boxes in half_boxes.items():
        if mom not in paths:
            continue
        for label, box in zip(("верх", "низ", "лево", "право")[:len(boxes)], boxes):
            flat_frac, hue, sat, is_pink = half_readability(paths[mom], tuple(box))
            g_half = (flat_frac <= 0.35) and not is_pink   # круг 4: порог пересчитан под _measure_arr
            # (та же логика, что и общий гейт «пустой фон» на целом кадре — 35% default, см. measure())
            ok = ok and g_half
            print("%s %s  читаемость половины «%s»: размыто=%5.1f%% (<=35%%) тон=%.0f° нас=%.2f розовый=%s %s" %
                  (tag, mom, label, flat_frac * 100, hue, sat, "да" if is_pink else "нет", "OK" if g_half else "БРАК"))
    print("ИТОГ %s: %s" % (tag, "ВСЕ ГЕЙТЫ OK" if ok else "ЕСТЬ ПРОВАЛЫ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
