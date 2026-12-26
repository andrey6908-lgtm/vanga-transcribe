#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — фильтр Natural Earth 10m admin-1 (states/provinces) до областей Украины + разметка групп
(вызывается ТОЛЬКО из .github/workflows/nechay_geo.yml в облаке — локально этот файл не запускать,
Natural Earth качать на ПК Андрея запрещено). Вход: ne.geojson (полный мир) рядом в текущей директории.
Выход: nechay/engine/geo/ua-admin1.geojson — только области Украины, properties.group проставлен для
приёма karta_ua (kino.py): zakarp / galich (Галичина: Львов, Ив.-Франковск, Тернополь) / bukov / vostok_yug
(Донецк, Луганск, Херсон, Запорожье, Крым, Севастополь) / None (остальные — фон карты, не отрываются)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = {
    "Zakarpattia": "zakarp",
    "Lviv": "galich", "Ivano-Frankivsk": "galich", "Ternopil": "galich",
    "Chernivtsi": "bukov",
    "Donetsk": "vostok_yug", "Luhansk": "vostok_yug", "Kherson": "vostok_yug",
    "Zaporizhzhia": "vostok_yug", "Crimea": "vostok_yug", "Sevastopol": "vostok_yug",
    "Avtonomna Respublika Krym": "vostok_yug", "Sevastopol City": "vostok_yug",
}


def main(src):
    data = json.load(open(src, encoding="utf-8"))
    feats = []
    for ft in data["features"]:
        p = ft.get("properties", {}) or {}
        if (p.get("admin") or p.get("adm0_a3") or "") not in ("Ukraine", "UKR"):
            continue
        name = p.get("name") or p.get("name_en") or p.get("woe_name") or p.get("gn_name") or ""
        group = GROUPS.get(name) or GROUPS.get(p.get("name_en", "")) or GROUPS.get(p.get("woe_name", ""))
        feats.append({"type": "Feature",
                       "properties": {"name": name, "name_en": p.get("name_en"), "group": group},
                       "geometry": ft["geometry"]})
    out = {"type": "FeatureCollection", "features": feats}
    dst = os.path.join(HERE, "ua-admin1.geojson")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
    n_grp = sum(1 for f in feats if f["properties"]["group"])
    print("областей Украины: %d, с группой (zakarp/galich/bukov/vostok_yug): %d" % (len(feats), n_grp))
    names_wo = sorted(set(f["properties"]["name"] for f in feats if not f["properties"]["group"]))
    print("без группы (фон карты, не отрываются): " + ", ".join(names_wo))
    if len(feats) < 20:
        raise SystemExit("НЕЧАЙ geo: подозрительно мало областей Украины (%d) — источник не отдал данные?" % len(feats))
    print("записано:", dst)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ne.geojson")
