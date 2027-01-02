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

## Shared stage workflow

Use `blender_world` with `operation: render_stage` for a saved Blender location.
The active scene owns time, cast, lighting and cameras. Bind a camera to a
timeline marker at or before the first frame, then bind a camera at every
cut. Unbound markers are notes. The operation reads the source with
auto-execution disabled and renders single-view PNGs without the compositor
or video sequencer. Use a self-contained scene with packed assets and baked
simulations.

To try it from the repository root, first build the 60 fps example above.
The following command creates a separate Field.blend and Field.json. The
sideline camera tracks the airplane while each fan keeps the same spot.

```bash
(cd projects/sunbird && blender -b --factory-startup --disable-autoexec Sunbird-60.blend --python-exit-code 1 -P ../../examples/sunbird/stage.py)
```

Run this in the OpenMontage Python environment.

```python
import json
from pathlib import Path
from tools.tool_registry import registry

registry.discover()
folder = Path("projects/sunbird")
job = {
    "operation": "render_stage",
    "blend_path": str(folder / "Field.blend"),
    "output_path": str(folder / "field-preview"),
    "stage_mode": "preview",
    "stage_spec": json.loads((folder / "Field.json").read_text()),
    "width": 640, "height": 360, "samples": 2,
}
result = registry.get("blender_world").execute(job)
assert result.success, result.error
print(result.data["cuts"], result.data["preview_frames"])
```

A small blocking plan for a different location could look like this.

```json
{
  "anchors": ["Bench", "Student A", "Student B"],
  "motions": [
    {"objects": ["Student A", "Student B"], "start": 81, "end": 108, "channels": ["rotation"]}
  ],
  "tracks": ["Student A", "Carpet roll"],
  "review_frames": [45, 72]
}
```

- All modes audit every frame on the native clock. Each named anchor keeps
  its world location, rotation and scale unless a motion window explicitly
  allows a channel to change. The inclusive window authorizes changes
  **into** those frames. The last authorized pose becomes the next lock.
  Register the actor's root so its children can act independently.
- `audit` writes the cut report without rendering images. Optional tracks
  write one record per frame to `poses.jsonl` with the camera name,
  projection and camera-space object matrices, in row-major order.
- `preview` is the default. It renders each shot's first, middle and last
  frames plus the review frames in one Blender session.
- `render` produces the complete sequence. Set `resume: true` to reuse
  verified frames at the same settings. Each PNG is published after a
  successful render. Missing or damaged frames are regenerated. A different
  blend file, renderer script, Blender binary or render settings requires
  a fresh directory. Use a fresh directory for changed external dependencies
  or render environment as well. Keep one writer per directory.
- Width and height default to native scene dimensions at 100 percent.
  Samples and device overrides apply to Cycles. The tool preserves the
  scene's FPS, frame range and camera choices.

See [production checks](../../skills/pipelines/animation/shared-stage.md)
for blocking, contact and final edit review.

## Full-body cel motion

The original Sunbird render and its 3D cast remain reproducible. For a
production using a drawn cast, use the pure Python helpers in
[cel_motion.py](cel_motion.py) with an artist-authored rig. They take
absolute time or travel, so a frame can be re-rendered independently.

Here is a small example in a drawing plane measured in pixels. The world
position of the supporting foot is constant through the first half of a
stride. Use a consistent bend sign throughout a shot.

```python
from math import dist
from examples.sunbird.cel_motion import follow, joint, step

time = 0.25
gaze = follow(time, 0.1, 0.12)
head = follow(time, 0.1, 0.30, lag=0.08)
chest = follow(time, 0.1, 0.42, lag=0.15)

travel = 36.0
stride = 128.0
dx, lift = step(travel / stride, stride, 22, side=-1)
sole = (300 + travel + dx, 510 - lift)

shoulder = (320 + chest * 6, 280)
target = (392, 310)
elbow, wrist = joint(shoulder, target, 50, 48, bend=1)
assert dist(wrist, target) < 0.01
```

For a tracked prop, pass one record from the matching frame and the local
grip point on the object. For instance, using the bench example above:

```python
from examples.sunbird.cel_motion import project

def bench_marker(record):
    return project(record, "Bench", (0, 0, 0), 1280, 720)
```

The result is continuous pixel X, pixel Y and camera depth, or `None`
outside the depth range. Use the dimensions of the uncropped plate.
Offscreen X and Y remain meaningful for a partially visible character.
The projection assumes a standard perspective or orthographic camera without
lens distortion. Transform the grip into the same drawing space as the arm
before solving. These helpers do not provide character artwork, a physics
engine or automatic occlusion. See the [cel production workflow](../../skills/pipelines/animation/cel-characters.md).
