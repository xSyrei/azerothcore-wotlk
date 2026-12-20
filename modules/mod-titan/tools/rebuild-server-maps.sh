#!/usr/bin/env bash
# Rebuilds the server's ground, collision and navigation for map tiles the client patch changes (Northshire's and
# Goldshire's, Azeroth 32_48, 31_49 and 32_49, and the Valley of Trials', Kalimdor 39_33 and 40_33:
# client-patch/maps/World/Maps/), so creatures and players stand on the
# ground the client draws. Run on the server from the repository's root:
#
#     bash modules/mod-titan/tools/rebuild-server-maps.sh
#
# 1. Downloads the game client's MPQs from the CDN into var/client (about 13 GB, once; speech and backup skipped)
#    and lays this repository's client patch MPQs (client-patch/dist) over them, so the tile is the committed one.
# 2. Builds the tools image from this source (its map_extractor reads patch-6.MPQ) and extracts every map's ground
#    (maps) and collision (vmaps) into var/extract, then the navigation (mmaps) of the changed tiles.
# 3. Copies the changed tiles' ground and navigation and the new collision into the server's data volume and
#    restarts the worldserver.
# Takes 30-60 minutes. Delete var/client and var/extract afterwards to free the disk.
set -euo pipefail
cd "$(dirname "$0")/../../.."
CDN="https://cdn.projectemberforge.com/client"
CLIENT="${DOCKER_AC_CLIENT_FOLDER:-./var/client}"
OUT="./var/extract"
# The changed tiles: map, x, y (the ADT's Azeroth_32_48: x 32, y 48; the server's files are named map, y, x:
# maps/0004832.map, mmaps/0004832.mmtile).
TILES=("0 32 48" "0 31 49" "0 32 49" "1 39 33" "1 40 33")

echo "== 1/3: the client's MPQs"
mkdir -p "$CLIENT/enUS"
curl -fsSL "$CDN/manifest.json" -o /tmp/ember-manifest.json
python3 - "$CLIENT" > /tmp/ember-mpqs.txt <<'EOF'
import json, sys
for f in json.load(open('/tmp/ember-manifest.json'))['files']:
    p = f['path']
    if p.startswith('Data/') and p.lower().endswith('.mpq') and 'speech' not in p and 'backup' not in p:
        print(p[5:], f['size'])
EOF
while read -r path size; do
  target="$CLIENT/$path"
  if [ -f "$target" ] && [ "$(stat -c %s "$target")" = "$size" ]; then continue; fi
  echo "   $path ($((size / 1048576)) MB)"
  for d in 1 2 4 8; do curl -fL -C - --retry 3 -o "$target" "$CDN/Data/$path" && break; sleep $d; done
done < /tmp/ember-mpqs.txt
for mpq in modules/mod-titan/client-patch/dist/*.MPQ; do
  name="$(basename "$mpq")"
  case "$name" in patch-enUS-*) cp -f "$mpq" "$CLIENT/enUS/$name" ;; *) cp -f "$mpq" "$CLIENT/$name" ;; esac
done

echo "== 2/3: extracting (maps, vmaps, then the changed tiles' mmaps)"
mkdir -p "$OUT"
chmod 777 "$OUT"
docker compose --profile tools build ac-tools
mmaps=""
for tile in "${TILES[@]}"; do
  read -r map x y <<< "$tile"
  mmaps+="/azerothcore/env/dist/bin/mmaps_generator $map --tile $x,$y --config /cfg/mmaps-config.yaml && "
done
docker compose --profile tools run --rm --no-deps \
  -v "$PWD/$OUT:/out" -v "$PWD/src/tools/mmaps_generator:/cfg:ro" --workdir /out ac-tools bash -c "
    set -e
    BIN=/azerothcore/env/dist/bin
    rm -rf maps vmaps mmaps Buildings dbc Cameras
    \$BIN/map_extractor -i \$BIN -o /out -e 1
    \$BIN/vmap4_extractor -d \$BIN/Data
    \$BIN/vmap4_assembler Buildings vmaps
    mkdir -p mmaps
    ${mmaps} true"

echo "== 3/3: into the server's data"
copy="set -e; D=/azerothcore/env/dist/data; cp -rf /out/vmaps/. \$D/vmaps/; "
for tile in "${TILES[@]}"; do
  read -r map x y <<< "$tile"
  m="$(printf '%03d' "$map")"
  copy+="cp -f /out/maps/${m}$(printf '%02d%02d' "$y" "$x").map \$D/maps/; "
  copy+="cp -f /out/mmaps/${m}$(printf '%02d%02d' "$y" "$x").mmtile \$D/mmaps/; "
done
docker compose run --rm --no-deps --entrypoint bash -v "$PWD/$OUT:/out:ro" ac-firepit-map -c "$copy"
docker compose restart ac-worldserver
echo "Done: the server's ground matches the client patch. Free the disk with: rm -rf $CLIENT $OUT"
