#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ленивая нарезка хроники: вместо пред-нарезанных cuts_*.tar (как у Авеля) качаем ПОЛНЫЙ
исходник <vid_id>.mp4 из релиза nechay (кэш в archiv/_src/, качается один раз на файл), режем ffmpeg
нужный отрезок в archiv/video/<vid_id>_<start>.mp4 (то самое имя, что отдаёт kino.clip()) — с кэшем
по (vid_id, start): один и тот же отрезок режется один раз за прогон. Вызывается из kino.vid_at()."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIV = os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv"))
SRC = os.path.join(ARCHIV, "_src")
REPO = os.environ.get("GH_REPO", "andrey6908-lgtm/vanga-transcribe")
RELEASE = "nechay"
DEFAULT_DUR = 10.0  # запас на любую длину вставки; длиннее кадра (гейт build() режет >5 с) с хвостом на движение
SRC_CACHE_MAX = 12   # его слово 26.12 (круг 16, разбор упавших K1/K2 — память/диск раннера): не держать
# 26.12 18:55: при 2 — в чанках K9/K10 по 12 выселений за 8 мин и перекачка из релиза упиралась в лимит GITHUB_TOKEN (прогон молчал 30+ мин); чанки короткие, все исходники вместе ~3 ГБ — 12 файлов раннер держит
# больше 2 полных исходников archiv/_src одновременно — чанк всё равно режет из 1-2 разных файлов подряд,
# остальные можно скачать заново при следующей надобности


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _evict_old_src(keep_path):
    """его слово 26.12 (круг 16): не копить полные исходники — память/диск раннера кончались на
    целых кусках (K1/K2 умирали без завершения шага «рендер»). Держим не больше SRC_CACHE_MAX файлов
    в archiv/_src, выселяя самые старые по времени модификации (кроме того, что только что скачали)."""
    try:
        files = [os.path.join(SRC, n) for n in os.listdir(SRC) if n != os.path.basename(keep_path)]
        files = [f for f in files if os.path.isfile(f)]
        files.sort(key=lambda f: os.path.getmtime(f))
        while len(files) >= SRC_CACHE_MAX:
            victim = files.pop(0)
            try:
                os.remove(victim)
                print("НЕЧАЙ cut_cache: выселен старый исходник %s (кэш ограничен %d)" % (victim, SRC_CACHE_MAX), file=sys.stderr)
            except OSError:
                pass
    except OSError:
        pass


def fetch_src(vid_id):
    os.makedirs(SRC, exist_ok=True)
    for ext in ("mp4", "mkv", "webm"):
        p = os.path.join(SRC, vid_id + "." + ext)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            os.utime(p, None)   # «использован сейчас» — не самый старый кандидат на выселение
            return p
    for ext in ("mp4", "mkv", "webm"):
        name = vid_id + "." + ext
        dst = os.path.join(SRC, name)
        _evict_old_src(dst)
        run(["gh", "release", "download", RELEASE, "-R", REPO, "-p", name, "-O", dst, "--clobber"])
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            return dst
    return None


def ensure_cut(vid_id, start, dur=DEFAULT_DUR):
    """Возвращает путь archiv/video/<vid_id>_<start>.mp4, нарезая его при нужде. None — нет исходника."""
    video_dir = os.path.join(ARCHIV, "video")
    os.makedirs(video_dir, exist_ok=True)
    name = "%s_%s.mp4" % (vid_id, str(float(start)).replace(".", "p"))
    dst = os.path.join(video_dir, name)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return dst
    src = fetch_src(vid_id)
    if not src:
        print("НЕЧАЙ cut_cache: нет исходника %s в релизе %s" % (vid_id, RELEASE), file=sys.stderr)
        return None
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", src, "-t", str(dur),
           "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30",
           "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dst]
    run(cmd)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return dst
    print("НЕЧАЙ cut_cache: не вырезалось %s %s" % (vid_id, start), file=sys.stderr)
    return None


def parse_key(key):
    """<vid_id>_<start>.mp4 → (vid_id, start). start записан как «12p5» (12.5) или «12» (12.0)."""
    m = re.match(r"^(.*)_(\d+p?\d*)\.mp4$", key)
    if not m:
        return None, None
    vid_id, s = m.group(1), m.group(2)
    return vid_id, float(s.replace("p", "."))


if __name__ == "__main__":
    # ручной прогон: cut_cache.py <vid_id> <start> [dur]
    if len(sys.argv) >= 3:
        d = float(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_DUR
        print(ensure_cut(sys.argv[1], float(sys.argv[2]), d))
