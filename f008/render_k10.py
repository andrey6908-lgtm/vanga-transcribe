#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов» — K10: тонкая обвязка (этап Д1, Sonnet). Вся раскадровка — в f008/kadry_10.json
(считает kadry.py из raskadrovka.tsv + voice/timeline.json/timing.json), всё превращение kwargs под подписи
SHOT-функций — в build_common.py. Здесь только: границы куска, фон-подложки для текстовых кадров, музыка,
явный звук по столбцу zvuk + авто-звук на склейках, запуск f5.run (пробы/чанки/сборка — см. f5.run докстринг)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f5
import build_common as B

PIECE = "K10"
t0, t1 = B.bounds(PIECE)
f5.init(PIECE, t0, t1)
import shot as S
S.AMBIENT = B.ambient_for(PIECE)
S.EXTRA = B.extra_for(PIECE)

SPEC = B.spec_for(PIECE)
frame = S.build(SPEC)

if __name__ == "__main__":
    for w in B.DROP_WARNINGS: print("ПРЕДУПРЕЖДЕНИЕ:", w)
    f5.run(frame, B.sfx_for(PIECE), B.MUSIC[PIECE], extra=S.EXTRA)
