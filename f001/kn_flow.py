# -*- coding: utf-8 -*-
"""ПОТОК ХРОНИКИ для К4–К9 (его слово 23.12.2026: «карты мелькают, слова… событий не видно, динамики нет… добавить
сменяющихся кадров, эффектов, драматизма»). Базовый слой куска: кадры архива (фото/видео) сменяются каждые 2–4 с,
наезд/отъезд/панорама чередуются сами, на стыках — вспышка, провал в чёрное или резкий срез; подпись место · дата · источник
на каждом кадре; поверх — карточки/карты/документы как КОРОТКИЕ вставки (≤5 с), а не основа.

shots: список dict(t0, t1, kind='foto'|'vid', name, [src, cx, cy, vz, vcx, vcy, cap=(место, дата, источник), plate=(имя, кто), cut='flash'|'dip'|'cut'])
"""
import math
import kn
from kn import C, K1, W, H, foto_scene, vid_scene

MOVES = [dict(zoom=0.10, cx=0.5, cy=0.4), dict(zoom=-0.08, cx=0.5, cy=0.45), dict(zoom=0.07, cx=0.35, cy=0.4),
         dict(zoom=0.09, cx=0.65, cy=0.4), dict(zoom=-0.06, cx=0.5, cy=0.35), dict(zoom=0.12, cx=0.5, cy=0.5)]


def spread(assets, t0, t1, cut="flash", caps=None):
    """равномерно разложить список кадров на отрезок [t0, t1): каждый 2–4 с (режет длинный отрезок, не короткий)"""
    n = len(assets)
    if n == 0:
        return []
    d = (t1 - t0) / n
    out = []
    for i, a in enumerate(assets):
        sh = dict(a) if isinstance(a, dict) else dict(kind="vid" if a.endswith(".mp4") else "foto", name=a)
        sh.setdefault("t0", t0 + i * d)
        sh.setdefault("t1", t0 + (i + 1) * d)
        sh.setdefault("cut", cut)
        if caps and i < len(caps) and caps[i]:
            sh.setdefault("cap", caps[i])
        out.append(sh)
    return out


def _shot_img(t, sh, idx):
    mv = MOVES[idx % len(MOVES)]
    zoom = sh.get("zoom", mv["zoom"])
    cx, cy = sh.get("cx", mv["cx"]), sh.get("cy", mv["cy"])
    dur = max(1.0, sh["t1"] - sh["t0"])
    common = dict(film=sh.get("film", 0.3), dark=sh.get("dark", 0.0), cap=sh.get("cap"), t_cap=(sh["t0"] + 0.25) if sh.get("cap") else None,
                  plate=sh.get("plate"), t_plate=(sh["t0"] + 0.6) if sh.get("plate") else None)
    if sh.get("kind", "foto") == "vid":
        if zoom < 0:
            # отъезд: начинаем крупнее
            return vid_scene(t, sh["name"], sh["t0"], dur, src=sh.get("src", 0.0), zoom=zoom, cx=cx, cy=cy,
                             vz=sh.get("vz", 1.0), vcx=sh.get("vcx", 0.5), vcy=sh.get("vcy", 0.5), **common)
        return vid_scene(t, sh["name"], sh["t0"], dur, src=sh.get("src", 0.0), zoom=zoom, cx=cx, cy=cy,
                         vz=sh.get("vz", 1.0), vcx=sh.get("vcx", 0.5), vcy=sh.get("vcy", 0.5), **common)
    return foto_scene(t, sh["name"], sh["t0"], dur, zoom=zoom, cx=cx, cy=cy, **common)


def flow(t, shots, dark=0.0):
    """кадр потока в момент t. Стыки: flash — белая вспышка 3 кадра; dip — провал в чёрное 0,25 с; cut — резкий срез."""
    if not shots:
        return kn.bg()
    idx = len(shots) - 1
    for i, sh in enumerate(shots):
        if t < sh["t1"]:
            idx = i
            break
    sh = shots[idx]
    img = _shot_img(t, sh, idx)
    cut = sh.get("cut", "flash")
    dt = t - sh["t0"]
    if cut == "flash" and idx > 0 and dt < 0.1:
        img = C.fade(img, 1.0) if not hasattr(C, "whiten") else img
        from PIL import Image, ImageChops
        k = 0.75 * (1 - dt / 0.1)
        white = Image.new("RGB", img.size, (255, 250, 240))
        img = Image.blend(img, white, k)
    elif cut == "dip":
        if dt < 0.25:
            img = C.fade(img, dt / 0.25)
        elif sh["t1"] - t < 0.25:
            img = C.fade(img, (sh["t1"] - t) / 0.25)
    if dark:
        img = C.fade(img, 1 - dark)
    return img


def strobe(t, names, t0, t1, each=0.45, dark=0.0):
    """быстрая перебивка: кадры по ~0,45 с с резкими срезами (под перечисление, под «за восемь лет…»)"""
    n = max(1, int((t1 - t0) / each))
    shots = []
    for i in range(n):
        a = names[i % len(names)]
        shots.append(dict(kind="vid" if a.endswith(".mp4") else "foto", name=a, t0=t0 + i * each, t1=t0 + (i + 1) * each, cut="cut", film=0.4))
    return flow(t, shots, dark=dark)


def shake(img, t, k=1.0, amp=6):
    """дрожание кадра (удар, акцент): сдвиг на несколько пикселей по синусоидам, k — сила 0..1"""
    if k <= 0:
        return img
    dx = int(amp * k * math.sin(t * 61.0))
    dy = int(amp * k * math.cos(t * 47.0))
    from PIL import ImageChops
    return ImageChops.offset(img, dx, dy)
