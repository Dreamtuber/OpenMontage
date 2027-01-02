"""The Sunbird operation must use the same scene and finishing scripts as the example."""

import json
from pathlib import Path

import pytest
from jsonschema import ValidationError, validate

from tools.graphics import blender_world
from tools.graphics.blender_world import BlenderWorld


def test_sunbird_schema():
    schema_path = Path(__file__).resolve().parents[2] / "schemas/tools/blender_world.schema.json"
    for schema in (BlenderWorld.input_schema, json.loads(schema_path.read_text())):
        args = {"operation": "render_sunbird", "output_path": "projects/sample"}
        validate(args, schema)
        validate({**args, "frame": 371, "device": "metal"}, schema)
        with pytest.raises(ValidationError, match="output_path"):
            validate({"operation": "render_sunbird"}, schema)
        with pytest.raises(ValidationError):
            validate({**args, "frame": 481}, schema)


@pytest.mark.parametrize("frame", [None, 371])
def test_sunbird_output_and_no_overwrite(monkeypatch, tmp_path, frame):
    monkeypatch.setattr(blender_world, "find_blender", lambda: Path("blender"))
    monkeypatch.setattr(blender_world.shutil, "which", lambda name: name)
    directory = tmp_path / "sample run"
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        if "double.py" in command[-1]:
            (directory / "Sunbird-60.blend").touch()
        if command[-1].endswith("encode60.sh"):
            (directory / "renders").mkdir()
            (directory / "renders/Sunbird-60.mp4").touch()
        if frame and command[1].endswith("finish60.py"):
            (directory / "finished60").mkdir()
            (directory / "finished60/f0371.png").touch()

    monkeypatch.setattr(blender_world.subprocess, "run", run)
    args = {"operation": "render_sunbird", "output_path": str(directory)}
    if frame:
        args.update(frame=frame, device="metal")
    result = BlenderWorld().execute(args)
    assert result.success, result.error
    assert all(Path(path).is_file() for path in result.artifacts)
    assert result.data["output"] == result.artifacts[0]
    if frame:
        assert commands[3][-2:] == ["-f", "371"]
        assert commands[4][-2:] == ["371", "371"]
        assert any(arg.endswith("metal.py") for arg in commands[3])
        assert len(commands) == 5
    else:
        assert commands[3][-1] == "-a"
        assert commands[4][-2:] == ["1", "480"]
        assert commands[5][-1].endswith("encode60.sh")
    assert not BlenderWorld().execute(args).success
