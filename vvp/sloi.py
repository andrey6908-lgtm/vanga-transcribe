#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Расслоение кадра на 4 экспортных слоя для CapCut (БРИФ-СЛОИ-CAPCUT.md раздел 2).

ПРИЁМ — тот же, что у engine.install_trace(): подмена не трогает вызовы в scenes.py/realnoe.py
по тексту (кроме точек форс-слоя, см. ниже), а перехватывает их через объект-прокси SloyDraw,
который подставляется ВМЕСТО обычного ImageDraw.Draw ТОЛЬКО в sloi_render.py. Обычный
render.py/engine.layer() этот модуль не видит и не знает о нём — на него обычный рендер не влияет.

Слои (порядок снизу вверх как в CapCut, брифа таблица §1):
  01 fon      — фон v1 (градиент/сетка/свечение из engine.background()) + полнокадровые реальные
                вставки realnoe.fon()/fon_polny() + частицы (engine.Particles, монеты и пыль —
                «они под всем», брифа п.2.1) — БЕЗ альфы.
  02 risunok  — фигуры/иконки/диаграммы (d.ellipse/d.line/d.polygon) — всё, что не попало
                в 01/03/04. RGBA.
  03 okna     — вставки realnoe.okno(): стоп-кадр + тень + рамка (её рамка — rounded_rectangle,
                но т.к. рисуется ВНУТРИ okno() под forced("okna"), перебивает универсальное
                правило «rounded_rectangle → 04»). RGBA.
  04 tekst    — ВСЕ d.text()/d.rounded_rectangle() (плашки, счётчики, ярлыки, бегущая строка),
                кроме перебитых forced-слоем выше. Универсальный перехват — буквально как у
                install_trace, без разбора смысла вызова (поэтому мелкие rr() внутри иконок —
                окна дома, крюк крана, «лицо» монеты — тоже уезжают в 04; это осознанный
                компромисс простоты механизма, см. доклад).

Форс-слой — контекстный стек _FORCE: Particles.draw (engine.py) и realnoe.okno/fon/fon_polny
оборачивают свои тела в `with sloi.forced("fon"/"okna"):`, это минимальные обёртки, ничего
в геометрии/анимации не меняющие (брифа «без изменения геометрии и анимации»).
"""
import contextlib

from PIL import Image, ImageDraw

import engine as E

LAYERS = ("fon", "risunok", "okna", "tekst")

_FORCE = []


@contextlib.contextmanager
def forced(name):
    """Форсировать слой для всех примитивов внутри блока (переопределяет правило по умолчанию).
    Вне режима расслоения (обычный render.py) — не влияет ни на что: стек просто ведётся
    впустую, т.к. обычный ImageDraw.Draw о нём не знает."""
    _FORCE.append(name)
    try:
        yield
    finally:
        _FORCE.pop()


def _current_force():
    return _FORCE[-1] if _FORCE else None


class Buffers:
    """Четыре параллельных RGBA-холста текущего кадра (разрешение как у engine.layer() — WS×HS,
    супер-сэмплинг S) + их ImageDraw.Draw. Один буфер на кадр — создаётся заново в sloi_render."""

    def __init__(self):
        self.img = {name: Image.new("RGBA", (E.WS, E.HS), (0, 0, 0, 0)) for name in LAYERS}
        self.draw = {name: ImageDraw.Draw(self.img[name]) for name in LAYERS}


class SloyDraw:
    """Прокси вместо engine.layer()'s d: те же методы, что реально зовут scenes.py/engine.py/
    realnoe.py (d.text/.textbbox/.textlength/.rounded_rectangle/.ellipse/.line/.polygon/._image),
    но каждый вызов уезжает в нужный буфер вместо одного общего холста."""

    def __init__(self, bufs):
        self._b = bufs

    # геометрия — по умолчанию risunok (02), форс-слой (fon у частиц) побеждает
    def ellipse(self, *a, **kw):
        return self._b.draw[_current_force() or "risunok"].ellipse(*a, **kw)

    def line(self, *a, **kw):
        return self._b.draw[_current_force() or "risunok"].line(*a, **kw)

    def polygon(self, *a, **kw):
        return self._b.draw[_current_force() or "risunok"].polygon(*a, **kw)

    # текст/плашки — по умолчанию tekst (04), форс-слой (okna у рамки окна) побеждает
    def text(self, *a, **kw):
        return self._b.draw[_current_force() or "tekst"].text(*a, **kw)

    def rounded_rectangle(self, *a, **kw):
        return self._b.draw[_current_force() or "tekst"].rounded_rectangle(*a, **kw)

    # чтения метрик — не рисуют, слой не важен
    def textbbox(self, *a, **kw):
        return self._b.draw["tekst"].textbbox(*a, **kw)

    def textlength(self, *a, **kw):
        return self._b.draw["tekst"].textlength(*a, **kw)

    @property
    def _image(self):
        """Зовётся только из realnoe.okno()/fon()/fon_polny() под forced("okna"/"fon") —
        возвращает холст нужного слоя для paste() стоп-кадра/тени."""
        return self._b.img[_current_force() or "risunok"]


def alpha_fraction(img):
    """Доля непрозрачных пикселей RGBA-изображения (0..1) — для доклада по слоям 02-04."""
    a = img.getchannel("A")
    hist = a.histogram()
    total = sum(hist)
    if not total:
        return 0.0
    opaque = sum(hist[5:])  # >=5/255 — не шум округления
    return opaque / total
