# Rendered exercise videos (Blender)

Some exercises use a rendered video (`media/<id>.mp4`) instead of the drawn SVG animation.
`tools/build.py` picks the video automatically when that file exists.

The body is the **realistic male** from Blender's *Human Base Meshes* bundle v1.1.0
(CC0, Blender Foundation). It is not in this repo (50 MB); download it once:

```bash
mkdir -p tools/blender/cache && cd tools/blender/cache
curl -O https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.1.0.zip
unzip human-base-meshes-bundle-v1.1.0.zip
```

Rendering needs Blender 4.0 (`apt-get install blender`) and, without a GPU, a virtual display
for Eevee (`xvfb-run`, Mesa `libegl1`). A frame takes about 13 s on 4 CPU cores.

```bash
# stills to check a pose (frame 0 = top, 42 = bottom)
xvfb-run -a blender -b --python tools/blender/press.py -- /tmp/press still 0 42
# all 72 frames, then the video
MRES=2 xvfb-run -a blender -b --python tools/blender/press.py -- /tmp/press anim
ffmpeg -framerate 24 -i /tmp/press/p_%03d.png -c:v libx264 -pix_fmt yuv420p -crf 26 \
       -preset slow -movflags +faststart -an media/incline-press.mp4
```

- `common.py` loads the body; `joints.py` holds the rest-pose joint positions.
- `press.py` builds the skeleton (automatic weights), the bench and dumbbells, the x-ray
  material with the trained muscles glowing orange, and poses every frame.
