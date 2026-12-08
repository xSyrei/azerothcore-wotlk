#!/usr/bin/env bash
# The Firepit's maps are others under new names: their terrain, collision and navigation files are copies. The
# Firepit (760) is Trial of the Champion's (650); the Firepit Depths (761), where a run goes on after wave 105, is
# Trial of the Crusader's (649: its lower ring). Run by docker-compose's ac-firepit-map service on every start (it
# overwrites them), or by hand: firepit-map.sh <the server's data dir>.
set -euo pipefail
DATA="${1:-/azerothcore/env/dist/data}"
copied=0
for pair in 650:760 649:761; do
  SOURCE="${pair%%:*}"
  TARGET="${pair##*:}"
  for dir in maps vmaps mmaps; do
    [ -d "$DATA/$dir" ] || continue
    for file in "$DATA/$dir/$SOURCE"*; do
      [ -e "$file" ] || continue
      name="$(basename "$file")"
      cp -f "$file" "$DATA/$dir/$TARGET${name#"$SOURCE"}"
      copied=$((copied + 1))
    done
  done
done
echo "The Firepit: $copied file(s) of maps 650 and 649 copied as maps 760 and 761"
[ "$copied" -gt 0 ]
