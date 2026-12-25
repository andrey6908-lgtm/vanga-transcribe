#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — К10: заготовка куска (блок 10 из voice/timeline.json). Раскадровка заполняет SPEC
своими V()/F()/P()/D()/M()/O()/T()/W()/N()/G()/TR()/SH()/NC()/NAMES()/CMP()/S()/CR()/CTA() из plan.py
(см. ENGINE_SPEC.md и docstring в начале plan.py). Пустой SPEC — заглушка движка, не брак; gate_ban.py
и check_assets.py проходят по нему (пустой список), реальный рендер ждёт содержимого."""
from plan import *
init(10)

SPEC = []

if __name__ == "__main__":
    run(10, SPEC)
