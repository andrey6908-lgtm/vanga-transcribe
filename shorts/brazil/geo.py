"""Геометрия: силуэт Бразилии из Natural Earth GeoJSON."""
import json
import os

GEOJSON_PATH = os.path.join(os.path.dirname(__file__), "geo", "ne_50m_admin_0_countries.geojson")

_cache = {}


def _polys_from_geometry(geom):
    """Вернуть список колец (списков (lon,lat)) из Polygon/MultiPolygon, только внешние контуры."""
    rings = []
    if geom["type"] == "Polygon":
        coords = geom["coordinates"]
        if coords:
            rings.append(coords[0])
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            if poly:
                rings.append(poly[0])
    return rings


def load_country_rings(admin_name):
    """Внешние контуры страны по имени ADMIN. Кэшируется."""
    if admin_name in _cache:
        return _cache[admin_name]
    with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    rings = []
    for feat in data["features"]:
        props = feat.get("properties", {})
        name = props.get("ADMIN") or props.get("admin") or props.get("NAME")
        if name == admin_name:
            rings.extend(_polys_from_geometry(feat["geometry"]))
    # оставляем только крупные кольца (без мелких островов, чтобы силуэт был чистым)
    rings = [r for r in rings if len(r) > 20]
    rings.sort(key=len, reverse=True)
    rings = rings[:3]
    _cache[admin_name] = rings
    return rings


def project_rings(rings, box_w, box_h, pad=0.06):
    """Спроецировать кольца (lon,lat) в экранные координаты, вписав в box_w x box_h с отступом pad."""
    all_pts = [p for ring in rings for p in ring]
    lons = [p[0] for p in all_pts]
    lats = [p[1] for p in all_pts]
    lon_min, lon_max = min(lons), max(lons)
    lat_min, lat_max = min(lats), max(lats)
    lon_span = max(lon_max - lon_min, 1e-6)
    lat_span = max(lat_max - lat_min, 1e-6)
    avg_lat = (lat_min + lat_max) / 2.0
    import math
    cos_lat = max(math.cos(math.radians(avg_lat)), 0.2)
    eff_lon_span = lon_span * cos_lat
    scale = min(box_w * (1 - 2 * pad) / eff_lon_span, box_h * (1 - 2 * pad) / lat_span)
    cx = (lon_min + lon_max) / 2.0
    cy = (lat_min + lat_max) / 2.0
    out = []
    for ring in rings:
        pts = []
        for lon, lat in ring:
            x = box_w / 2.0 + (lon - cx) * cos_lat * scale
            y = box_h / 2.0 - (lat - cy) * scale
            pts.append((x, y))
        out.append(pts)
    return out


def brazil_screen_rings(box_w=760, box_h=760):
    rings = load_country_rings("Brazil")
    if not rings:
        return []
    return project_rings(rings, box_w, box_h)


def load_continent_rings(continent_name, exclude=()):
    """Все внешние контуры стран континента (для силуэта Африки/Ю.Америки и т.п.)."""
    key = ("continent", continent_name)
    if key in _cache:
        return _cache[key]
    with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    rings = []
    for feat in data["features"]:
        props = feat.get("properties", {})
        cont = props.get("CONTINENT") or props.get("continent")
        name = props.get("ADMIN") or props.get("admin") or props.get("NAME")
        if cont == continent_name and name not in exclude:
            rings.extend(_polys_from_geometry(feat["geometry"]))
    rings = [r for r in rings if len(r) > 6]
    _cache[key] = rings
    return rings


def country_screen_rings(name, box_w, box_h, pad=0.06):
    rings = load_country_rings(name)
    if not rings:
        return []
    return project_rings(rings, box_w, box_h, pad=pad)


def multi_project(rings_lists, box_w, box_h, pad=0.08):
    """Спроецировать несколько наборов колец в ОДНУ общую систему координат
    (вписав их объединённый bbox в box_w x box_h) — чтобы соседние страны
    остались на своих местах друг относительно друга."""
    flat = [r for rings in rings_lists for r in rings]
    if not flat:
        return [[] for _ in rings_lists]
    all_pts = [p for ring in flat for p in ring]
    lons = [p[0] for p in all_pts]
    lats = [p[1] for p in all_pts]
    lon_min, lon_max = min(lons), max(lons)
    lat_min, lat_max = min(lats), max(lats)
    lon_span = max(lon_max - lon_min, 1e-6)
    lat_span = max(lat_max - lat_min, 1e-6)
    avg_lat = (lat_min + lat_max) / 2.0
    import math
    cos_lat = max(math.cos(math.radians(avg_lat)), 0.2)
    eff_lon_span = lon_span * cos_lat
    scale = min(box_w * (1 - 2 * pad) / eff_lon_span, box_h * (1 - 2 * pad) / lat_span)
    cx = (lon_min + lon_max) / 2.0
    cy = (lat_min + lat_max) / 2.0

    def proj(rings):
        out = []
        for ring in rings:
            pts = []
            for lon, lat in ring:
                x = box_w / 2.0 + (lon - cx) * cos_lat * scale
                y = box_h / 2.0 - (lat - cy) * scale
                pts.append((x, y))
            out.append(pts)
        return out

    return [proj(rings) for rings in rings_lists]
