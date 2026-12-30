#!/bin/bash
set -e
D="$(dirname "$0")/fonts"; mkdir -p "$D"
get() {  # имя → пробуем несколько зеркал по нескольку раз: сеть в облаке иногда отказывает
  local name="$1" path="$2"
  for try in 1 2 3 4 5; do
    for base in "https://raw.githubusercontent.com/google/fonts/main" "https://cdn.jsdelivr.net/gh/google/fonts@main"; do
      if curl -sfL --max-time 60 -o "$D/$name.ttf" "$base/$path" && [ "$(stat -c%s "$D/$name.ttf")" -gt 100000 ]; then
        return 0
      fi
    done
    sleep $((try * 4))
  done
  return 1
}
get Montserrat "ofl/montserrat/Montserrat%5Bwght%5D.ttf" || exit 1
get Oswald     "ofl/oswald/Oswald%5Bwght%5D.ttf"         || exit 1
get Mono       "ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf" || exit 1
for f in Montserrat Oswald Mono; do
  sz=$(stat -c%s "$D/$f.ttf"); echo "$f.ttf: $sz байт"
  [ "$sz" -gt 100000 ] || { echo "шрифт $f не скачался"; exit 1; }
done
python3 - <<'PY'
from PIL import ImageFont
import os
d = os.path.join(os.path.dirname(os.path.abspath("fonts.sh")), "vvp", "fonts")
for n in ("Montserrat", "Oswald"):
    for p in (os.path.join("vvp/fonts", n + ".ttf"), os.path.join("fonts", n + ".ttf")):
        if os.path.exists(p):
            f = ImageFont.truetype(p, 60)
            try:
                print(n, "оси:", [a.get("name") for a in f.get_variation_axes()])
                f.set_variation_by_axes([800.0])
                print(n, "вес 800 применён, ширина «ВВП» =", f.getlength("ВВП"))
            except Exception as e:
                print(n, "ВНИМАНИЕ, вариативность не применилась:", e)
            break
PY
