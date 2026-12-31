# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» — КОНТЕЙНЕРЫ для источников ниже порога (видео <1000px, фото <1600px,
п.1.2.1 брифа ВВП-2). Свой модуль, своя геометрия и подложка — НЕ копия yadro/kanaly/politiki/scena9.py.

ТРИ РАСКЛАДКИ (решение режиссёра п.4, круг 2, «чередовать»; выбор кладёт build_raskadrovka.py в
base["layout"], по кругу — не на угад в момент рендера, иначе соседние куски параллельного рендера
выбрали бы раскладку каждый по-своему):
  okno     — одно окно 16:9 правее центра (было в круге 1);
  naklon   — то же окно, слегка развёрнутое по углу, левая треть кадра свободна под типографику;
  dva_okna — два окна одного источника (разный кроп/зум — диптих), по краям кадра.
Подложка везде одна — генерация №2 (podlozhka.png), её же задаёт п.1.2 брифа; до появления файла в
архиве — запасной процедурный градиент (тот фирменный синий, который и так узнаётся только в
подложке контейнеров/плашках, п.1.2.10)."""
import numpy as np
from PIL import Image, ImageDraw

from yadro import risunok as C
from yadro.media import resolve_asset

PODLOZHKA_ASSET = "generation_podlozhka"   # генерация №2 — фото «стол экономиста» (круг 2: в архиве)
SINIY, SINIY2 = (10, 16, 36), (22, 34, 64)
LAYOUTS = ["okno", "naklon", "dva_okna"]

_bg_cache = {}


def _gradient_fallback(w, h):
    key = (w, h)
    if key not in _bg_cache:
        y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        top, bot = np.array(SINIY2, np.float32), np.array(SINIY, np.float32)
        g = top * y + bot * (1 - y)
        _bg_cache[key] = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB")
    return _bg_cache[key]


def backdrop(out_w, out_h):
    path = resolve_asset(PODLOZHKA_ASSET)
    if path:
        im = Image.open(path).convert("RGB")
        return C.cover(im, (out_w, out_h), 0.5, 0.42)
    return _gradient_fallback(out_w, out_h).resize((out_w, out_h), Image.LANCZOS)


def _rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return m


def _window(canvas, frame_img, t, dur, cx, cy, ww, wh, angle=0.0):
    """одно окно 16:9 на канве canvas (RGBA), с тенью и рамкой; angle — лёгкий разворот (naklon)."""
    cropped = C.kb(frame_img, t, zoom=0.08 / max(dur, 0.1), cx=0.5, cy=0.42, size=(ww, wh))
    shadow, pad = C.shadow_box((ww, wh), blur=26, a=150)
    card = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
    card.paste(cropped.convert("RGB"), (0, 0))
    card.putalpha(_rounded_mask(ww, wh, 14))
    frm = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
    ImageDraw.Draw(frm).rounded_rectangle([0, 0, ww - 1, wh - 1], radius=14, outline=(230, 238, 255, 190), width=3)
    if angle:
        pad2 = int(max(ww, wh) * 0.15)
        big_shadow = Image.new("RGBA", (ww + pad * 2, wh + pad * 2), (0, 0, 0, 0))
        big_shadow.alpha_composite(shadow, (0, 0))
        big_shadow = big_shadow.rotate(angle, resample=Image.BICUBIC, expand=True)
        canvas.alpha_composite(big_shadow, (int(cx - big_shadow.width / 2), int(cy - big_shadow.height / 2)))
        combo = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
        combo.alpha_composite(card); combo.alpha_composite(frm)
        combo = combo.rotate(angle, resample=Image.BICUBIC, expand=True)
        canvas.alpha_composite(combo, (int(cx - combo.width / 2), int(cy - combo.height / 2)))
    else:
        canvas.alpha_composite(shadow, (int(cx - ww / 2 - pad), int(cy - wh / 2 - pad)))
        canvas.alpha_composite(card, (int(cx - ww / 2), int(cy - wh / 2)))
        canvas.alpha_composite(frm, (int(cx - ww / 2), int(cy - wh / 2)))


def render(layout, src_img_fn, src_size, t, dur, out_w, out_h, dim=0.0):
    bg = backdrop(out_w, out_h)
    if dim > 0:
        bg = C.fade(bg, 1 - min(float(dim), 0.7))
    canvas = bg.convert("RGBA")
    frame_img = src_img_fn(0.0)   # контейнер — текущий кадр источника (без доп. смещения по времени)
    # круг 3 п.Б.4 (режиссёр 31.12 ~18:40): окна контейнеров — не меньше 60% ширины кадра (было 50-56%)
    if layout == "naklon":
        ww = int(out_w * 0.60); wh = int(ww * 9 / 16)
        _window(canvas, frame_img, t, dur, int(out_w * 0.60), out_h // 2, ww, wh, angle=-6.0)
    elif layout == "dva_okna":   # диптих одного источника — широкий план слева, крупный план справа
        ww = int(out_w * 0.40); wh = int(ww * 9 / 16)
        fw, fh = frame_img.size
        tight = frame_img.crop((int(fw * 0.22), int(fh * 0.12), int(fw * 0.78), int(fh * 0.88)))
        _window(canvas, frame_img, t, dur, int(out_w * 0.25), out_h // 2, ww, wh)
        _window(canvas, tight, t, dur, int(out_w * 0.75), out_h // 2, ww, wh)
    else:   # okno
        ww = int(out_w * 0.62); wh = int(ww * 9 / 16)
        _window(canvas, frame_img, t, dur, int(out_w * 0.58), out_h // 2, ww, wh)
    return canvas.convert("RGB")


def okno(src_img_fn, src_size, t, dur, out_w, out_h, dim=0.0):
    """совместимость с кругом 1 (вызовов напрямую уже нет — sceny.py зовёт render(layout, …))."""
    return render("okno", src_img_fn, src_size, t, dur, out_w, out_h, dim)
