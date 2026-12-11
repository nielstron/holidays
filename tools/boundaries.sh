#!/bin/sh
# Build data/boundaries.json from swisstopo swissBOUNDARIES3D (municipal areas, LV95).
# Usage: tools/boundaries.sh <swissBOUNDARIES3D_1_5_TLM_HOHEITSGEBIET.shp>
# Needs mapshaper (npm install mapshaper). Source:
# https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/  (shp.zip, HOHEITSGEBIET layer)
set -e
MAPSHAPER=${MAPSHAPER:-mapshaper}
tmp=$(mktemp -d)
$MAPSHAPER "$1" \
  -filter "ICC == 'CH' && OBJEKTART == 'Gemeindegebiet' && BFS_NUMMER > 0" \
  -dissolve BFS_NUMMER \
  -simplify interval=50 keep-shapes \
  -filter-slivers min-area=2000 \
  -o "$tmp/m.geojson" precision=1 format=geojson
python3 "$(dirname "$0")/encode_boundaries.py" "$tmp/m.geojson" data/boundaries.json
rm -r "$tmp"
