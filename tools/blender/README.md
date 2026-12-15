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
# quick solid previews (camera + side view, start and end position) -> /tmp/prev/goblet.png
tools/blender/preview.sh goblet /tmp/prev
# Eevee stills at a few points of the movement (t = 0 start, 1 end position)
xvfb-run -a blender -b --python tools/blender/goblet.py -- /tmp/goblet still 0 0.5 1
# the whole video -> media/goblet.mp4
tools/blender/render.sh goblet goblet /tmp/goblet
```

- `common.py` loads the body; `joints.py` holds the rest-pose joint positions.
- `scene.py` is shared by the exercise scripts: skeleton with automatic weights, the x-ray
  material with the trained muscles glowing orange (masks per muscle group), lights, floor,
  bench parts and dumbbells, a pose helper (torso, legs, arms, grip) and the render loop.
  The timing of each video follows the tempo on the exercise card.
- One script per exercise: `goblet.py`, `bulgarian.py`, `rdl.py`, `calf.py`, `situp.py`.
- `press.py` (incline press) is the first, standalone version of the same set-up.
