# Sunbird

This standalone Blender example recreates an original eight-second, silent
2.5D animation. The camera pulls back from Mika's goggles, whips up to follow
a plane, then cuts back to Mika waving. All geometry, materials and motion
come from Python. No external assets, API keys or downloaded footage are needed.

## Use the OpenMontage tool

The animation pipeline exposes this scene through `blender_world` in the
assets stage. Install `examples/sunbird/requirements.txt` in the Python
environment running OpenMontage. Use Blender 5.3 on PATH or set
`BLENDER_PATH`. A full render also needs Bash and FFmpeg with libx264.

Pass this input to `blender_world` with a **new directory** under your project.

```json
{
  "operation": "render_sunbird",
  "output_path": "projects/my-project/assets/video/sunbird",
  "device": "metal"
}
```

Omit `device` for CPU. Add `"frame": 371` to render just the first frame
after the cut. The result points to the MP4 or finished PNG in `data.output`
and the editable scene in `data.blend_path`. Use a fresh directory for each
run. This operation uses the fixed scene and timing below.

## Rebuild the sample directly

Use Blender 5.3, FFmpeg with libx264, uv and about 7 GB of free space.
Run from the repository root with a fresh output directory. The scripts
write relative to the working directory and can overwrite previous renders.

```bash
set -e
mkdir -p projects/sunbird
cd projects/sunbird
src=../../examples/sunbird
uv venv --python 3.12 .env-lab
uv pip install --python .env-lab/bin/python -r "$src/requirements.txt"
blender -b --factory-startup --python-exit-code 1 -P "$src/build.py"
blender -b --factory-startup Sunbird.blend --python-exit-code 1 -P "$src/double.py"
blender -b --factory-startup Sunbird-60.blend --python-exit-code 1 -P "$src/render60.py" -P "$src/metal.py" -a
.env-lab/bin/python "$src/finish60.py" 1 480
bash "$src/encode60.sh"
```

The render command uses Apple Metal. Omit `-P "$src/metal.py"` for CPU.
For a single-frame check, replace `-a` with `-f 371`, run the finishing
command with `371 371` and inspect `finished60/f0371.png`. Encoding requires
the full sequence.

The finished video is `renders/Sunbird-60.mp4` (1280 × 720, 60 fps, H.264).
Open `Sunbird-60.blend` in Blender and use camera view and Rendered shading
to see the ink outlines. The final blur, glints, grain and color adjustments
are applied after Blender renders the frames.

## Where to edit

- `build.py` creates the field, academy, nine spectator designs, 63 crowd
  instances, Mika and the plane. The camera loop at the end sets the lens,
  position and target. The random seed fixes the layout.
- `double.py` maps each 30 fps key and its handles to frame `2f - 1` so Blender
  evaluates motion at 60 fps. Constant interpolation holds the camera and
  expression changes across the cut and smile transitions.
- `render60.py` exports color, depth and motion vectors to multilayer EXR
  files and projects three glint anchors into `frames60/points.json`.
- `finish60.py` uses the original 30 fps timeline for effect timing.
  It assumes 1280 × 720 and the original cut at frame 371. Update the anchor
  positions and effect timings if you change the shot.

| 60 fps frame | Action |
| --- | --- |
| 1 | Mika looks up |
| 25 | Camera pulls back and rises |
| 133 | Whip pan toward the plane |
| 179 | Track the plane |
| 371 | Hard cut to the reverse arc |
| 389 | Mika smiles |

This example covers one scene. A longer story needs its own shot list,
additional acting and props, narration, sound design and edit. The example
runs independently of the OpenMontage tool registry.

## Check the exported camera motion

From the sample directory, run the following after encoding.

```bash
.env-lab/bin/python "$src/check_cuts.py" renders/Sunbird-60.mp4 --frames 480 --cuts 370
```

Use a constant frame rate. Supply the expected length and each planned cut
as the zero-based index of the incoming frame (Blender frame 371 becomes
370). Omit `--cuts` for a continuous shot. The script returns a nonzero
status for a length mismatch, a read error or an unexpected image jump.
The default threshold is a mean absolute channel difference of 36 on a
192 × 108 proxy. Fast pans can trigger it and local defects can fall below
it. Inspect the flagged frames and their neighbors, then follow the
[performance review](../../skills/pipelines/animation/performance-review.md).

## Optional facial animation

For an animated overlay, install `skia-python==144.1` in the Python 3.12
environment. The original Blender sample still runs with its existing
dependencies. This separate example draws one face to a project directory.
Run from the repository root.

```python
from dataclasses import replace
from pathlib import Path

import skia
from examples.sunbird.ink_face import Brush, EXPRESSIONS, features

out = Path("projects/sunbird/assets/faces")
out.mkdir(parents=True, exist_ok=True)
surface = skia.Surface(512, 512)
canvas = surface.getCanvas()
canvas.clear(skia.ColorTRANSPARENT)
canvas.translate(256, 256)
canvas.scale(2, 2)
brush = Brush(canvas)
brush.spot(0, 0, 100, 100, "ffe1c3", "431e36", 3.5)
pose = replace(EXPRESSIONS["worried"], yaw=0.2, glance=-0.5)
features(brush, pose)
surface.makeImageSnapshot().save(str(out / "worried.png"), skia.kPNG)
```

For each frame, translate to the projected head center, scale by its
projected radius divided by 100 and rotate with the head. Supply head yaw
and pitch in radians. Use values from -1 to 1 for gaze, brow slope, brow
lift and smile. Positive gaze moves right or down in local image space.
The remaining controls range from 0 to 1. Use the twelve presets as poses,
then key the controls to match the performance. Draw the face inside its
silhouette, then restore any nearer occluders such as a phone or a hand.
Camera tracking, costumes and shot-specific masks belong to the production.
