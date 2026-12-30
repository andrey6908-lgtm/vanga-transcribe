#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Разбор v2 режиссёра 30.12, п.1б: реальные полигоны областей Украины/Казахстана вместо грубых
bbox-прямоугольников (REGION_KEY_BBOX в ov6.py красило «всю страну одним блоком» — bbox был
намного крупнее настоящей области). Качает Natural Earth 10m admin-1 (areas by iso_3166_2),
строит 18 ключей региона (как в REGION_KEY_BBOX), упрощает контуры (tolerance ~0.02°,
Douglas-Peucker) и сохраняет f006/geo/oblasti.json — {key: [[{"lon","lat"},...], ...]} (список
КОЛЕЦ — составные ключи типа donbass/devyat_oblastey это несколько областей, не одна заливка).
ТОЛЬКО в облаке (качает/парсит/упрощает десятки МБ geojson — тяжёлая операция, локально не
запускается, см. workflow f006_render.yml mode=build_geo)."""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "geo", "oblasti.json")

URLS = [
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson",
    "https://raw.githubusercontent.com/martynafford/natural-earth-geojson/master/10m/cultural/ne_10m_admin_1_states_provinces.geojson",
]

# iso_3166_2 -> внутреннее имя области (однозначно, не по name — там диакритика/варианты)
ISO = {
    "UA-43": "krym", "UA-40": "sevastopol_adm", "UA-63": "harkov_adm", "UA-14": "doneck_adm",
    "UA-09": "lugansk_adm", "UA-23": "zaporozhe_adm", "UA-65": "herson_adm", "UA-48": "nikolaev_adm",
    "UA-51": "odessa_adm", "UA-12": "dnepr_adm",
    # разбор v3 режиссёра: прежние KZ-15/19/27/32 были ошибкой (выдуманы, не сверены с источником) —
    # настоящие iso_3166_2 этого датасета (сверено запросом к самому geojson): KZ-SEV=North
    # Kazakhstan, KZ-KUS=Qostanay/Kostanay, KZ-AKT=Aqtöbe/Aktobe, KZ-ZAP=West Kazakhstan.
    "KZ-SEV": "kz_sever", "KZ-KUS": "kz_kostanay", "KZ-AKT": "kz_aktobe", "KZ-ZAP": "kz_zapad",
}

# tolerance в градусах — «карта условная», не картография (его слово по всем картам фильма)
SIMPLIFY_TOL = 0.02


def _dp(points, tol):
    """упрощение Дугласа-Пекера (без shapely — чистый питон, список [lon,lat])."""
    if len(points) < 3:
        return points
    def _dist(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
        t = ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)
        t = max(0.0, min(1.0, t))
        px, py = x1 + t * dx, y1 + t * dy
        return ((x - px) ** 2 + (y - py) ** 2) ** 0.5
    def _rec(pts):
        if len(pts) < 3:
            return pts
        a, b = pts[0], pts[-1]
        idx, dmax = -1, 0.0
        for i in range(1, len(pts) - 1):
            d = _dist(pts[i], a, b)
            if d > dmax:
                dmax, idx = d, i
        if dmax > tol:
            left = _rec(pts[:idx + 1])
            right = _rec(pts[idx:])
            return left[:-1] + right
        return [a, b]
    return _rec(points)


def _rings_of(geom):
    out = []
    if geom["type"] == "Polygon":
        out.append(geom["coordinates"][0])
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            out.append(poly[0])
    return out


def _clip_half(ring, lon0, keep_ge):
    """Sutherland-Hodgman: оставить часть кольца по одну сторону вертикали lon=lon0
    (keep_ge=True — сохранить lon>=lon0, иначе lon<lon0). Для donbass_tret/donbass_dve_treti."""
    def inside(p):
        return (p[0] >= lon0) if keep_ge else (p[0] < lon0)
    out = []
    n = len(ring)
    for i in range(n):
        cur, nxt = ring[i], ring[(i + 1) % n]
        cur_in, nxt_in = inside(cur), inside(nxt)
        if cur_in:
            out.append(cur)
        if cur_in != nxt_in:
            dx, dy = nxt[0] - cur[0], nxt[1] - cur[1]
            if dx != 0:
                t = (lon0 - cur[0]) / dx
                out.append((lon0, cur[1] + t * dy))
    return out


def _to_dicts(ring):
    return [{"lon": round(p[0], 4), "lat": round(p[1], 4)} for p in ring]


def _circle(cx, cy, r=0.15, n=16):
    import math
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def fetch_geojson():
    last_err = None
    for url in URLS:
        try:
            print("качаю", url)
            with urllib.request.urlopen(url, timeout=120) as r:
                return json.load(r)
        except Exception as e:
            last_err = e
            print("не вышло:", e)
    raise RuntimeError("не удалось скачать ни один источник Natural Earth: %s" % last_err)


def main():
    data = fetch_geojson()
    by_adm = {}
    for ft in data["features"]:
        props = ft.get("properties", {})
        code = props.get("iso_3166_2") or props.get("iso_3166_2_".strip())
        if code in ISO:
            rings = [_dp(r, SIMPLIFY_TOL) for r in _rings_of(ft["geometry"])]
            by_adm.setdefault(ISO[code], []).extend(rings)
    print("найдено областей:", sorted(by_adm.keys()))

    result = {}

    def put(key, names):
        rings = []
        for nm in names:
            rings.extend(by_adm.get(nm, []))
        if rings:
            result[key] = [_to_dicts(r) for r in rings]

    put("krym", ["krym"])
    put("harkov", ["harkov_adm"])
    put("doneck", ["doneck_adm"])
    put("lugansk", ["lugansk_adm"])
    put("zaporozhe", ["zaporozhe_adm"])
    put("herson", ["herson_adm"])
    put("nikolaev", ["nikolaev_adm"])
    put("odessa", ["odessa_adm"])
    put("dnepr", ["dnepr_adm"])
    put("donbass", ["doneck_adm", "lugansk_adm"])
    put("devyat_oblastey", ["krym", "harkov_adm", "doneck_adm", "lugansk_adm", "zaporozhe_adm",
                             "herson_adm", "nikolaev_adm", "odessa_adm", "dnepr_adm"])
    put("levoberezhie", ["harkov_adm", "doneck_adm", "lugansk_adm", "zaporozhe_adm", "dnepr_adm", "herson_adm"])
    put("sev_kazahstan", ["kz_sever"])
    put("kazahstan_sever_zapad", ["kz_sever", "kz_kostanay", "kz_aktobe", "kz_zapad"])

    # donbass_tret/donbass_dve_treti — разрез по долготе 38.5° (треть восточнее, две трети
    # западнее — ближайшее простое, т.к. реального административного деления на «треть» нет)
    donbass_rings = by_adm.get("doneck_adm", []) + by_adm.get("lugansk_adm", [])
    tret = [c for r in donbass_rings for c in [_clip_half(r, 38.5, True)] if len(c) >= 3]
    dve_treti = [c for r in donbass_rings for c in [_clip_half(r, 38.5, False)] if len(c) >= 3]
    if tret:
        result["donbass_tret"] = [_to_dicts(r) for r in tret]
    if dve_treti:
        result["donbass_dve_treti"] = [_to_dicts(r) for r in dve_treti]

    # sevastopol — точка (город крошечный на масштабе карты фильма, полигон не нужен,
    # решение режиссёра 30.12, разбор v2 п.1): кружок вокруг центра города
    result["sevastopol"] = [_to_dicts(_circle(33.52, 44.60, 0.12))]

    # pridnestrovie — Natural Earth не знает такой единицы (непризнанная территория), от руки
    # узкой полосой вдоль левого берега Днестра (решение режиссёра 30.12, разбор v2 п.1)
    pridnestrovie = [(29.75, 47.75), (29.55, 47.55), (29.45, 47.2), (29.35, 46.85), (29.15, 46.5),
                      (29.5, 46.35), (29.75, 46.75), (29.85, 47.1), (29.95, 47.45), (29.9, 47.7)]
    result["pridnestrovie"] = [_to_dicts(pridnestrovie)]

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("сохранено:", OUT, "ключей:", len(result))


if __name__ == "__main__":
    main()
