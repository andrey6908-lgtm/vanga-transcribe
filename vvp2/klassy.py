#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП-2: ГЕЙТ КЛАССОВ ЭЛЕМЕНТОВ (раздел 4, п.5 брифа) — на ролике должно быть не меньше 6 классов
из {хроника, фото, контейнер, 3D, 2D, иконка, генерация} и ни одного силуэта человека кодом (стикмен,
п.1.2.2 — люди только реальные). Класс каждого плана/наложения стоит в поле "class" — его проставляет
сборщик раскадровки (build_raskadrovka.py); здесь только счёт и порог, без рендера.
  python3 vvp2/klassy.py [путь к raskadrovka.json, по умолчанию — рядом со скриптом]"""
import json
import os
import sys

KLASSY = {"hronika", "foto", "konteyner", "3d", "2d", "ikonka", "generaciya"}
STIKMEN_IMENA = {"human", "chelovek", "stikmen"}
HERE = os.path.dirname(os.path.abspath(__file__))


def proverit(raskadrovka):
    naydeno = set(); stikmeny = []; generacii = set()
    for f in raskadrovka:
        b = f.get("base", {})
        if b.get("class"): naydeno.add(b["class"])
        if b.get("generation") and b.get("asset"): generacii.add(b["asset"])
        for ov in f.get("overlays", []):
            if ov.get("class"): naydeno.add(ov["class"])
            if ov.get("type") == "ikonka" and ov.get("name") in STIKMEN_IMENA:
                stikmeny.append(f.get("id"))
    bad = []
    nashlos = naydeno & KLASSY
    if len(nashlos) < 6:
        bad.append("КЛАССОВ %d из 6 нужных %s (найдено на ролике: %s)" % (len(nashlos), sorted(KLASSY), sorted(naydeno)))
    if stikmeny:
        bad.append("СТИКМЕН В ПЛАНЕ (запрещён, п.1.2.2): %s" % stikmeny)
    if len(generacii) != 2:
        bad.append("ГЕНЕРАЦИЯ: на всём фильме %d разных картинок (%s), нужно ровно 2 (п.1.2.4)" % (len(generacii), sorted(generacii)))
    chuzhie = naydeno - KLASSY
    return naydeno, bad, chuzhie


def main():
    put = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raskadrovka.json")
    raskadrovka = json.load(open(put, encoding="utf-8"))
    naydeno, bad, chuzhie = proverit(raskadrovka)
    if chuzhie:
        print("ГЕЙТ КЛАССОВ: незнакомые классы (не в словаре) — %s" % sorted(chuzhie))
    print("ГЕЙТ КЛАССОВ: на ролике %s" % sorted(naydeno))
    if bad:
        print("\n".join(bad))
        sys.exit(1)
    print("ГЕЙТ КЛАССОВ: чисто")


if __name__ == "__main__":
    main()
