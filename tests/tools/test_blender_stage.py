"""Shared-stage invariants and an optional real Blender render/restart."""

import json
import subprocess
from pathlib import Path

import pytest
from jsonschema import ValidationError, validate

from tools.graphics.blender_world import BlenderWorld, find_blender
from tools.graphics.templates.blender_stage import (
    camera_cuts,
    check_pose,
    motion_windows,
    preview_frames,
)


def inputs_for(root):
    return {
        "operation": "render_stage",
        "stage_mode": "preview",
        "blend_path": str(root / "scene.blend"),
        "output_path": str(root / "frames"),
        "stage_spec": {"anchors": ["Cube"], "tracks": ["Cube"]},
    }


def test_stage_schema(tmp_path):
    schema_file = (
        Path(__file__).resolve().parents[2] / "schemas/tools/blender_world.schema.json"
    )
    inputs = inputs_for(tmp_path)
    for schema in [json.loads(schema_file.read_text()), BlenderWorld.input_schema]:
        validate(inputs, schema)
        for change in [
            {"camera_name": "Replacement"},
            {"fps": 12},
            {"stage_spec": {}},
            {"stage_spec": {"anchors": ["a", "a"]}},
            {"stage_mode": "compose"},
            {"operation": "render_camera_view", "camera_name": "Wrong"},
        ]:
            with pytest.raises(ValidationError):
                validate({**inputs, **change}, schema)


def test_marker_ranges_and_selected_frames():
    cuts = camera_cuts([(8, "C"), (1, "A"), (7, "B"), (13, "Unused")], 4, 12)
    assert [c["camera"] for c in cuts] == ["A", "B", "C"]
    assert [c["end"] for c in cuts] == [6, 7, 12]
    assert preview_frames(cuts, [9, 9]) == [4, 5, 6, 7, 8, 9, 10, 12]
    with pytest.raises(ValueError, match="outside"):
        preview_frames(cuts, [3])
    with pytest.raises(ValueError, match="at or before"):
        camera_cuts([(10, "A")], 9, 11)
    with pytest.raises(ValueError, match="Two camera"):
        camera_cuts([(1, "A"), (1, "B")], 1, 9)


def test_turn_window_preserves_position_and_final_heading():
    ref = {}
    spec = {
        "anchors": ["student"],
        "motions": [
            {"objects": ["student"], "start": 3, "end": 4, "channels": ["rotation"]}
        ],
    }
    events = motion_windows(spec, 1, 6)["student"]

    def observe(frame, x, heading):
        check_pose("student", frame, ((x, 0, 0), (heading,), (1, 1, 1)), ref, events)

    observe(1, 0, 1)
    observe(2, 0.000008, 1)
    with pytest.raises(ValueError, match="location"):
        observe(3, 0.000016, 1)
    observe(3, 0, 0.6)
    observe(4, 0, -1)
    observe(5, 0, -1)
    with pytest.raises(ValueError, match="rotation"):
        observe(6, 0, 1)
    with pytest.raises(ValueError, match="undeclared"):
        motion_windows({**spec, "anchors": ["other"]}, 1, 6)
    with pytest.raises(ValueError, match="range"):
        motion_windows(spec, 1, 3)


def test_stage_round_trip(tmp_path):
    blender = find_blender()
    if not blender:
        pytest.skip("Requires local Blender")
    inputs = inputs_for(tmp_path)
    blend = Path(inputs["blend_path"])
    make = tmp_path / "make.py"
    make.write_text(
        "import bpy\ns=bpy.context.scene\ns.sequence_editor_create()\n"
        "s.render.engine='CYCLES'\ns.cycles.samples=1\ns.render.resolution_x=96\ns.render.resolution_y=64\n"
        "s.frame_start=1\ns.frame_end=8\n"
        "c=s.camera.copy()\ns.collection.objects.link(c)\nc.location.x+=2\n"
        "s.timeline_markers.new('wide', frame=1).camera=s.camera\n"
        "s.timeline_markers.new('detail', frame=5).camera=c\n"
        "root=bpy.data.objects.new('root',None)\ns.collection.objects.link(root)\n"
        "s.objects['Cube'].parent=root\n"
        "for i,x in [(1,0),(4,0),(5,1),(8,1)]:\n"
        " root.location.x=x\n root.keyframe_insert('location',frame=i)\n"
        f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})\n"
    )
    subprocess.run(
        [
            str(blender),
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            str(make),
        ],
        timeout=60,
        check=True,
    )
    tool = BlenderWorld()
    original = blend.read_bytes()
    dst = Path(inputs["output_path"])
    failed = tool.execute(inputs)
    assert (
        not failed.success
        and "Cube: unexpected world location at frame 5" in failed.error
    )
    assert not list(dst.glob("*.png"))
    inputs["resume"] = True
    inputs["stage_spec"]["motions"] = [
        {"objects": ["Cube"], "start": 5, "end": 5, "channels": ["location"]}
    ]
    result = tool.execute(inputs)
    assert result.success, result.error
    assert result.data["rendered"] == 6
    assert (dst / "f0001.png").read_bytes() != (dst / "f0005.png").read_bytes()
    assert len((dst / "poses.jsonl").read_text().splitlines()) == 8
    (dst / "f0004.png").write_bytes(b"partial")
    result = tool.execute({**inputs, "stage_mode": "render"})
    assert result.success, result.error
    assert result.data["rendered"] == 3 and result.data["reused"] == 5
    assert len(list(dst.glob("*.png"))) == 8
    assert blend.read_bytes() == original
    assert not tool.execute({**inputs, "samples": 2}).success
    assert not tool.execute({**inputs, "resume": False}).success
    audited = tool.execute({**inputs, "stage_mode": "audit"})
    assert audited.success, audited.error
    assert audited.data["rendered"] == audited.data["reused"] == 0
    assert audited.data["checked_frames"] == 8
    blend.write_bytes(original + b"changed stage")
    changed = tool.execute(inputs)
    assert not changed.success and "fresh output" in changed.error
