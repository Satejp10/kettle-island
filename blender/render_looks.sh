#!/bin/bash
# Three quick, rough pictures from above and one sheet with all three.  render_looks.sh [scene.blend]
SC=$(realpath -m "${1:-$(dirname "$0")/out/scene.blend}"); cd "$(dirname "$0")"; mkdir -p out
[ -s "$SC" ] || { echo "no $SC yet: run python3 scene.py first"; exit 1; }
for k in first_light storm aurora; do python3 looks.py "$SC" out/look_$k.png $k 1600 20 2>&1 | grep -E " s$|rror:"; done; python3 sheet.py out
