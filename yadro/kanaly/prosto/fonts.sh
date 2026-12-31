#!/bin/bash
# Шрифты канала «ПРОСТЫМИ СЛОВАМИ» — те же, что в версии 1 (vvp/fonts.sh, решение режиссёра п.5,
# круг 2): Montserrat + Oswald, переменные начертания, качаются в облаке перед рендером.
set -e
D="$(dirname "$0")/fonts"; mkdir -p "$D"
get() {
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
for f in Montserrat Oswald; do
  sz=$(stat -c%s "$D/$f.ttf"); echo "$f.ttf: $sz байт"
  [ "$sz" -gt 100000 ] || { echo "шрифт $f не скачался"; exit 1; }
done
