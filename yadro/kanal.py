# -*- coding: utf-8 -*-
"""НАБОР СЦЕН КАНАЛА — yadro/kanaly/<канал>/. Ядро берёт из него только это:
  sceny.py        render_base(base, t, dur, frame, size), OVERLAY {тип: функция}, DIM_BY_TYPE, MAX_BASE_DIM,
                  faktura(img, t), podgotovit(frames), TEMNO_MOZHNO (последний кадр законно тёмный)
  geometriya.py   rect_for(ov, frame), kegl(ov), MIN_KEGL, TEXT_TYPES, PODPIS, podpis_est(frame),
                  shirina(ov), POLYA, PROVERKI — для проверок до рендера
  zvuki.py        NAMES, path(name)
  kodirovanie.py  PASPORT — паспорт кодирования (решение режиссёра 31.12.2026): fps, видеокодек/профиль,
                  битрейт/CRF, g, preset, pix_fmt, частота звука, аудиокодек/битрейт, LUFS/true peak,
                  метаданные контейнера, hvost_titrov по умолчанию — см. kanaly/<канал>/kodirovanie.py
Своих карт, шрифтов, плашек и фактуры у ядра нет: два канала не делят вид, только механику."""
import importlib
import os
import sys

from yadro.proekt import P

PAPKA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kanaly", P.kanal)
if not os.path.isfile(os.path.join(PAPKA, "sceny.py")):
    raise RuntimeError("ЯДРО: у канала %r нет своего набора сцен (%s)" % (P.kanal, PAPKA))
if not os.path.isfile(os.path.join(PAPKA, "kodirovanie.py")):
    raise RuntimeError("ЯДРО: у канала %r нет паспорта кодирования (%s/kodirovanie.py)" % (P.kanal, PAPKA))
for _p in (os.path.join(PAPKA, "engine"), PAPKA):
    if _p not in sys.path: sys.path.insert(0, _p)

S = importlib.import_module("sceny")
G = importlib.import_module("geometriya")
Z = importlib.import_module("zvuki")
K = importlib.import_module("kodirovanie")
