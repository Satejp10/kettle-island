#!/bin/bash
# Rebuilds docs/world.png from the Blender scripts: about two and a half minutes on four processors, no graphics card needed.
#   ./all.sh               everything
#   ./all.sh light         keeps the models from the last run, redoes the ground, light, walking map and packing
#   ./all.sh all --fast    everything, with rougher light, for trying things out
set -eo pipefail
cd "$(dirname "$0")"; mkdir -p work
[ -s work/tones.png ] || python3 lut.py | tail -1
[ "$1" = light ] || { python3 geom.py | tail -1; python3 plants.py | tail -1; python3 beasts.py; }
python3 world.py | tail -1
python3 bake.py $2 > work/bake.log; tail -1 work/bake.log
python3 nav.py | tail -18
python3 pack.py
