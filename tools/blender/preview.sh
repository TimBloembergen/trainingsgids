#!/bin/sh
# Quick solid previews of an exercise: camera view and side view at the start and end position.
# Usage: tools/blender/preview.sh <name> <out_dir> [t0 t1]   -> <out_dir>/<name>.png
set -e
here=$(dirname "$0"); name=$1; out=$2; a=${3:-0}; b=${4:-1}
mkdir -p "$out"
WB=1 MRES=1 xvfb-run -a blender -b --python "$here/$name.py" -- "$out/$name-cam" still "$a" "$b" > "$out/$name.log" 2>&1
SIDE=1 WB=1 MRES=1 xvfb-run -a blender -b --python "$here/$name.py" -- "$out/$name-side" still "$a" "$b" >> "$out/$name.log" 2>&1
set -- "$out/$name-cam"/*.png "$out/$name-side"/*.png
ffmpeg -y -loglevel error -i "$1" -i "$2" -i "$3" -i "$4" \
  -filter_complex "[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack" "$out/$name.png"
