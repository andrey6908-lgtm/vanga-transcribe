#!/bin/bash
# Находки hunt.py (релиз f001-src: hunt_get_cat.tar, hunt_get_search.tar) → archiv/: фото как есть (имя c###_K4.jpg / s###_K7.jpg),
# видео перекодируется в 1920x1080 30 fps h264 без звука (archiv/<имя>.mp4). Запускается в облаке шагом prep.
set -e
cd "$(dirname "$0")"
REPO=${GITHUB_REPOSITORY:-andrey6908-lgtm/vanga-transcribe}
mkdir -p hunt_raw archiv
gh release download f001-src -R "$REPO" -D hunt_raw -p "hunt_get_*" --clobber || true
# тарболы >2 ГБ лежат частями *.tar.part_NN — склеить
for p0 in hunt_raw/*.tar.part_00; do [ -f "$p0" ] && cat "${p0%part_00}"part_* > "${p0%.part_00}" && rm -f "${p0%part_00}"part_*; done
for t in hunt_raw/hunt_get_*.tar; do [ -f "$t" ] && tar xf "$t" -C hunt_raw; done
n=0
for f in hunt_raw/hunt/*/get/*; do
  [ -f "$f" ] || continue
  b=$(basename "$f"); ext="${b##*.}"; stem="${b%.*}"
  case "${ext,,}" in
    jpg|jpeg|png|tif|tiff)
      [ -f "archiv/$stem.jpg" ] || python3 - "$f" "archiv/$stem.jpg" <<'PY'
import sys
from PIL import Image, ImageOps
im = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
w, h = im.size
if w > 3200:
    im = im.resize((3200, int(h * 3200 / w)), Image.LANCZOS)
im.save(sys.argv[2], quality=92)
PY
      ;;
    webm|ogv|mp4|mov|mkv)
      [ -f "archiv/$stem.mp4" ] || ffmpeg -y -loglevel error -i "$f" -t 90 -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30" -an -c:v libx264 -crf 20 -pix_fmt yuv420p "archiv/$stem.mp4"
      ;;
  esac
  n=$((n+1))
done
echo "hunt_prep: обработано $n файлов"; ls archiv | wc -l
