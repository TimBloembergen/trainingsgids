#!/bin/sh
# Render one exercise video: tools/blender/render.sh <script> <media-id> <work_dir>
# e.g. tools/blender/render.sh goblet goblet /tmp/goblet  -> media/goblet.mp4
set -e
here=$(cd "$(dirname "$0")" && pwd); name=$1; id=$2; work=$3
rm -rf "$work"; mkdir -p "$work"
MRES=2 xvfb-run -a blender -b --python "$here/$name.py" -- "$work" anim > "$work.log" 2>&1
ffmpeg -y -loglevel error -framerate 24 -pattern_type glob -i "$work/*.png" -c:v libx264 -pix_fmt yuv420p \
  -crf 26 -preset slow -movflags +faststart -an "$here/../../media/$id.mp4"
ls -la "$here/../../media/$id.mp4"
