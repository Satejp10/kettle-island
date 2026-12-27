#!/bin/bash
# Renders the six finished pictures one after another; skips any that are already there.  render_all.sh [scene.blend] [folder]
SC=$(realpath -m "${1:-$(dirname "$0")/out/scene.blend}"); D=$(realpath -m "${2:-$(dirname "$0")/out/pictures}"); cd "$(dirname "$0")"; mkdir -p "$D" out/part
[ -s "$SC" ] || { echo "no $SC yet: run python3 scene.py first"; exit 1; }
for k in aurora first_light storm; do for c in high eye; do
  case $k in aurora) t=aurora-night;; first_light) t=first-light;; storm) t=storm;; esac
  case $c in high) v=from-above;; eye) v=from-the-ice;; esac
  f="$t-$v.png"; [ -s "$D/$f" ] && continue
  python3 looks.py "$SC" "out/part/$f" $k 2560 40 $c 2>&1 | grep -E " s$|ERROR|rror:"; mv "out/part/$f" "$D/"
done; done; echo all done
