#!/bin/sh
# Runs a test that draws, on a computer without a screen:  ./draw.sh desk.mjs    ./draw.sh shot.mjs "name:0:eye"
cd "$(dirname "$0")"; timeout 170 xvfb-run -a -s "-ac -screen 0 1280x1024x24" node "$@" 2>&1 | cut -c1-900
