# -*- coding: utf-8 -*-
"""Релизы GitHub: скачать и выложить с повторами. У GITHUB_TOKEN предел 1000 обращений в час на весь
репозиторий, поэтому список файлов релиза берётся один раз, а мелочь возится тарболами.
  python3 -m yadro.relizy vylozhit <chto> <файл от папки фильма>…     в релиз <reliz>-<chto>
  python3 -m yadro.relizy skachat <chto> <папка> <имя или маска>…"""
import fnmatch
import functools
import os
import subprocess
import sys
import time

REPO = os.environ.get("GH_REPO") or os.environ.get("GITHUB_REPOSITORY") or "andrey6908-lgtm/vanga-transcribe"
PREDEL = 1900 * 1024 * 1024      # файл в релизе — меньше 2 ГБ


def gh(*args, popytok=3):
    for i in range(popytok):
        r = subprocess.run(["gh", *args, "-R", REPO], capture_output=True, text=True)
        if r.returncode == 0: return r.stdout
        if i + 1 < popytok: time.sleep(15 * (i + 1))
    raise RuntimeError("РЕЛИЗ: gh %s — %s" % (" ".join(args[:4]), r.stderr.strip()[-300:]))


@functools.lru_cache(maxsize=None)
def spisok(reliz):
    return tuple(gh("release", "view", reliz, "--json", "assets", "--jq", ".assets[].name").split("\n")[:-1])


def skachat(reliz, imena, kuda):
    """файлы релиза по точным именам или маскам → пути; маска без единого файла — ошибка."""
    est = spisok(reliz); nado = []
    for m in imena:
        hit = [n for n in est if fnmatch.fnmatch(n, m)]
        if not hit: raise RuntimeError("РЕЛИЗ: в %s нет файла %r" % (reliz, m))
        nado += [n for n in hit if n not in nado]
    os.makedirs(kuda, exist_ok=True)
    net = [n for n in nado if not os.path.exists(os.path.join(kuda, n))]
    if net: gh("release", "download", reliz, "-D", kuda, "--clobber", *[x for n in net for x in ("-p", n)])
    return [os.path.join(kuda, n) for n in nado]


def vylozhit(reliz, fayly, opisanie=""):
    r = subprocess.run(["gh", "release", "view", reliz, "-R", REPO], capture_output=True)
    if r.returncode: gh("release", "create", reliz, "--title", reliz, "--notes", opisanie or reliz)
    gh("release", "upload", reliz, *fayly, "--clobber")


def ubrat_lishnie(reliz, maska, ostavit):
    """стереть из релиза файлы под маску, которых нет в списке: остатки прошлого, более длинного набора."""
    for n in spisok(reliz):
        if fnmatch.fnmatch(n, maska) and n not in ostavit: gh("release", "delete-asset", reliz, n, "-y")


def razrezat(path, predel=PREDEL):
    """файл больше предела → части path.part00, part01…; собрать обратно: cat path.part* > path."""
    if os.path.getsize(path) <= predel: return [path]
    out = []
    with open(path, "rb") as f:
        while True:
            chast = "%s.part%02d" % (path, len(out)); left = predel
            with open(chast, "wb") as g:
                while left:
                    b = f.read(min(left, 1 << 24))
                    if not b: break
                    g.write(b); left -= len(b)
            if left == predel: os.remove(chast); return out
            out.append(chast)


if __name__ == "__main__":
    from yadro.proekt import P
    chto, reliz = sys.argv[1], P.reliz(sys.argv[2])
    if chto == "skachat": skachat(reliz, sys.argv[4:], P.path(sys.argv[3]))
    elif chto == "vylozhit": vylozhit(reliz, [c for f in sys.argv[3:] for c in razrezat(P.path(f))])
    else: sys.exit(__doc__)
