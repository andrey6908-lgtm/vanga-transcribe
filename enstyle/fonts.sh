#!/bin/bash
set -e
D="$(dirname "$0")/fonts"; mkdir -p "$D"
get() {
  local name="$1" path="$2"
  for try in 1 2 3; do
    for base in "https://raw.githubusercontent.com/google/fonts/main" "https://cdn.jsdelivr.net/gh/google/fonts@main"; do
      if curl -sfL --max-time 60 -o "$D/$name.ttf" "$base/$path" && [ "$(stat -c%s "$D/$name.ttf")" -gt 80000 ]; then
        return 0
      fi
    done
    sleep $((try * 3))
  done
  return 1
}
get Montserrat "ofl/montserrat/Montserrat%5Bwght%5D.ttf" || exit 1
get Oswald     "ofl/oswald/Oswald%5Bwght%5D.ttf"         || exit 1
get Mono       "ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf" || exit 1
get Serif      "ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf" || exit 1
for f in Montserrat Oswald Mono Serif; do echo "$f.ttf: $(stat -c%s "$D/$f.ttf") байт"; done
