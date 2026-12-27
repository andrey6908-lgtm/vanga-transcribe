#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГЕЙТ НАЛОЖЕНИЙ (весь фильм) — обёртка над gates.py (его слово 27.12: у JSON-движка нет
overlays_K*.json из f004, читать нашу raskadrovka.json напрямую). Тот же смысл, что у f004-варианта:
считает каждое наложение по всему фильму, валит при >2 (gate_repeat/gate_series_repeat) и при голом
куске без своего элемента (gate_bare) — вся логика уже в gates.py, здесь только отчёт тем же тоном."""
import os, sys, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot as S
import gates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raskadrovka", default=os.path.join(HERE, "raskadrovka.json"))
    a = ap.parse_args()
    frames_all = S.load(a.raskadrovka)
    bad, warn = [], []
    gates.gate_bare(frames_all, bad)
    gates.gate_repeat(frames_all, bad)
    gates.gate_series_repeat(frames_all, bad)
    n_overlays = sum(len(f.get("overlays", [])) for f in frames_all)
    bare = sum(1 for f in frames_all if f["base"].get("type") in ("video", "photo") and not f.get("overlays") and f.get("note") != "golyi_ok")
    print("голых кусков в фильме: %d, наложений всего: %d" % (bare, n_overlays))
    if bad:
        print("ГЕЙТ НАЛОЖЕНИЙ (весь фильм): %d нарушений:" % len(bad))
        for b in bad: print("  ", b)
        sys.exit(1)
    print("ГЕЙТ НАЛОЖЕНИЙ: чисто")


if __name__ == "__main__":
    main()
