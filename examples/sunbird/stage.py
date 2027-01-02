"""Create a separate multi-camera edition from the saved 60 fps example."""

import json
from pathlib import Path

import bpy

scene = bpy.context.scene
if scene.render.fps != 60 or (scene.frame_start, scene.frame_end) != (1, 480):
    raise ValueError("Open Sunbird-60.blend first")
output = Path.cwd() / "Field.blend"
plan = output.with_suffix(".json")
if output.exists() or plan.exists():
    raise FileExistsError("Choose a new directory for the stage and its plan")

fans = sorted(ob.name for ob in scene.objects if ob.name.split(".")[0] == "Fan")
if len(fans) != 63:
    raise ValueError("The source field should have 63 spectator roots")
crane = scene.camera
plane = scene.objects["03 / The Sunbird"]
sideline = bpy.data.objects.new("Sideline", bpy.data.cameras.new("Sideline lens"))
scene.collection.objects.link(sideline)
sideline.location = (-4, -17, 2.25)
sideline.data.lens = 40
aim = sideline.constraints.new("TRACK_TO")
aim.target = plane
aim.track_axis = "TRACK_NEGATIVE_Z"
aim.up_axis = "UP_Y"
for frame, camera in [(1, crane), (280, sideline), (371, crane)]:
    scene.timeline_markers.new(f"Camera {frame}", frame=frame).camera = camera

spec = {
    "anchors": ["01 / Varsity field", "Flight Academy", "Mika", plane.name, *fans],
    "motions": [
        {"objects": fans, "start": 1, "end": 480, "channels": ["rotation", "scale"]},
        {"objects": ["Mika"], "start": 1, "end": 480, "channels": ["scale"]},
        {
            "objects": [plane.name],
            "start": 1,
            "end": 480,
            "channels": ["location", "rotation"],
        },
    ],
    "tracks": ["Head pivot", plane.name],
    "review_frames": [25, 179, 389],
}
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
plan.write_text(json.dumps(spec, indent=2), encoding="utf-8")
