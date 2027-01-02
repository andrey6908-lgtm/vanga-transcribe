# -*- coding: utf-8 -*-
"""Канал МАТРИЦА ВЛАСТИ: где на экране стоит каждое наложение и каким кеглем — для проверок до
рендера. Числа повторяют рисование в sceny.py: меняешь место или кегль там — меняй и здесь."""
import json
import os
import re

from yadro import media
from yadro.proekt import P

W, H = 1920, 1080
SAFE_X, SAFE_Y = 96, 54
POLYA = (SAFE_X, SAFE_Y)
MIN_KEGL = 32

# akt/pometka/karta/shkala_mks/reshetka — не абзацный текст (угловая метка, подпись у рукописной
# пометки, полнокадровая графика, линейка): в TEXT_TYPES их нет, проверки полей/текст-на-текст их не трогают.
TEXT_TYPES = {"remarka", "chislo", "citata", "roli", "prizyv", "titry", "oblozhka", "shema"}
VSTAVKI = {"karta", "reshetka"}    # полнокадровые графические вставки без живого кадра (гейт «серия вставок»)
# NE_NA_CHYORNOM пуст: base=none у этого канала — всегда лист бумаги (render_base рисует бумагу
# ВСЕГДА), а не чёрный экран, поэтому «пустой кадр под карточкой» здесь структурно невозможен.
NE_NA_CHYORNOM = set()
PODPIS = set()    # подпись окна рисуется в render_base (frame["caption"]/base["podpis"]), не отдельным наложением


def kegl(ov):
    """(кегль наложения или None, минимум для него)."""
    t = ov["type"]
    if t == "remarka": return ov.get("px", 40), MIN_KEGL
    if t == "chislo": return ov.get("px", 180), MIN_KEGL
    if t == "citata": return ov.get("px", 56), MIN_KEGL
    if t == "roli": return ov.get("px", 40), MIN_KEGL
    if t == "prizyv": return ov.get("px", 72), MIN_KEGL
    if t == "titry": return ov.get("px", 40), MIN_KEGL
    if t == "oblozhka": return ov.get("px", 140), MIN_KEGL
    if t == "shema": return ov.get("px", 44), 44           # правка 1: узлы схемы читаемым кеглем ≥44
    if t == "pometka": return ov.get("px", 28), 20         # мелкая машинопись рядом с рукописной пометкой
    if t == "akt": return ov.get("px", 36), 28             # угловая метка АКТ N
    return None, MIN_KEGL    # karta / shkala_mks / reshetka — без «своего» кегля текста


def shirina(ov):
    """ширина строки в пикселях — у этого канала проверяется отдельным гейтом (remarka ≤42 знаков),
    общий движковый гейт «строка шире поля» для наших типов не нужен."""
    return None


def podpis_est(frame):
    """подпись окна — часть render_base (frame["caption"] или base["podpis"]), не отдельное наложение."""
    b = frame.get("base", {})
    return bool(frame.get("caption") or b.get("podpis"))


def povtor(ov):
    """общий движковый гейт «повтор ≤2» у этого канала выключен (ov→None): свой более общий гейт
    «один и тот же overlay-тип с одинаковыми параметрами ≤2 раз на фильм» — в PROVERKI ниже."""
    return None


def rect_for(ov, frame):
    """грубый прямоугольник наложения для гейтов «текст на текст» / «поля» (только TEXT_TYPES)."""
    t = ov["type"]
    if t == "remarka":
        return (SAFE_X, SAFE_Y, SAFE_X + 900, SAFE_Y + 50)
    if t == "chislo":
        pos = ov.get("pos", "center")
        if pos == "left":
            return (SAFE_X, H * 0.30, SAFE_X + 700, H * 0.30 + 320)
        return (W / 2 - 400, H * 0.30, W / 2 + 400, H * 0.30 + 320)
    if t == "citata":
        return (W / 2 - 760, H * 0.58, W / 2 + 760, H * 0.92)
    if t == "roli":
        return (W * 0.12, H * 0.18, W * 0.88, H * 0.86)
    if t == "prizyv":
        return (W * 0.12, H * 0.35, W * 0.88, H * 0.75)
    if t == "titry":
        return (W * 0.15, SAFE_Y, W * 0.85, H - SAFE_Y)
    if t == "oblozhka":
        return (SAFE_X, H * 0.38, W * 0.72, H * 0.62)
    if t == "shema":
        return (W * 0.08, H * 0.14, W * 0.92, H * 0.86)
    return (SAFE_X, SAFE_Y, W - SAFE_X, H - SAFE_Y)


# ───────────────────────────────────────── проверки только этого канала (брифа п. PROVERKI)
def _klyuch(ov):
    d = {k: v for k, v in ov.items() if k not in ("at", "until", "t", "gotovo", "shag", "ot")}
    return json.dumps(d, ensure_ascii=False, sort_keys=True, default=str)


def gate_material_okno(frames, bad):
    """(а) материал <1280px шириной — только в окне srednee/para/troyka, не bolshoe."""
    for f in frames:
        b = f.get("base", {})
        if b.get("type") not in ("photo", "video") or not b.get("asset"):
            continue
        try:
            w, _h = media.razmer(b["asset"])
        except Exception:
            continue   # файла нет — это ловит движковый gate_files
        if w < 1280 and (b.get("okno") or "bolshoe") not in ("srednee", "para", "troyka"):
            bad.append("ОКНО: план %s — материал %r шириной %dpx (<1280) не в окне srednee/para/troyka" % (f["id"], b["asset"], w))


def gate_overlay_repeat(frames, bad):
    """(б) один и тот же overlay-тип с одинаковыми параметрами >2 раз на фильм — ошибка (кроме akt, click)."""
    cnt = {}
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] in ("akt", "roli", "citata", "shema", "pushka_shema", "shkala_mks", "reshetka"):
                continue  # эти по замыслу тянутся через 2–3 плана (gotovo/ot/shag/faza) — не повтор
            key = (ov["type"], _klyuch(ov))
            cnt[key] = cnt.get(key, 0) + 1
    for (typ, _k), n in cnt.items():
        if n > 2:
            bad.append("ПОВТОР НАЛОЖЕНИЯ >2 РАЗ (%s): %d раз на фильм" % (typ, n))


def gate_remarka_dlina(frames, bad):
    """(в) remarka длиннее 42 знаков — ошибка."""
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] == "remarka" and len(ov.get("text", "")) > 42:
                bad.append("REMARKA ДЛИННЕЕ 42 ЗНАКОВ: план %s (%d знаков)" % (f["id"], len(ov["text"])))


def gate_chislo_podpis(frames, bad):
    """(г) chislo без podpis — предупреждение, сборку не останавливает."""
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] == "chislo" and not ov.get("podpis"):
                print("ПРЕДУПРЕЖДЕНИЕ: план %s — chislo без podpis" % f["id"])


# правка 4/11: подпись окна («что в кадре») не должна называть источник — источники только в titry
ISTOCHNIK_RE = re.compile(r"Wikimedia|Commons|фото |источник|архив|NASA", re.IGNORECASE)


def gate_podpis_istochnik(frames, bad):
    for f in frames:
        cap = f.get("caption") or (f.get("base") or {}).get("podpis")
        if cap and ISTOCHNIK_RE.search(cap):
            bad.append("ПОДПИСЬ-ИСТОЧНИК ПОД ОКНОМ: план %s — %r" % (f["id"], cap))


# правка 14: план с base.asset из списка «с вшитыми субтитрами» (proekt.json → subtitry_vshity)
# без base["obrez"] ≥0,12 снизу — ошибка (ролики NASA про X-43 идут с подписями внизу в каждом кадре)
def gate_obrez_subtitry(frames, bad):
    vshity = set(P.get("subtitry_vshity", []) or [])
    if not vshity: return
    for f in frames:
        b = f.get("base", {})
        asset = b.get("asset")
        if not asset: continue
        stem = os.path.splitext(os.path.basename(asset))[0]
        if asset not in vshity and stem not in vshity: continue
        obrez = b.get("obrez") or [0, 0, 0, 0]
        bottom = float(obrez[1]) if len(obrez) > 1 else 0.0
        if bottom < 0.12:
            bad.append("ВШИТЫЕ СУБТИТРЫ БЕЗ OBREZ: план %s — asset %r (obrez снизу=%.2f < 0,12)" % (f["id"], asset, bottom))


PROVERKI = [gate_material_okno, gate_overlay_repeat, gate_remarka_dlina, gate_chislo_podpis,
            gate_podpis_istochnik, gate_obrez_subtitry]
