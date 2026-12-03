"""Portable Blender assets for blocking a screenplay scene."""

import json
import subprocess
from pathlib import Path

import pytest
from jsonschema import ValidationError, validate

from tools.graphics.blender_world import BlenderWorld, find_blender


def test_previs_library_requires_blend_output():
    schema_file = Path(__file__).resolve().parents[2] / "schemas/tools/blender_world.schema.json"
    schemas = [json.loads(schema_file.read_text()), BlenderWorld.input_schema]
    for schema in schemas:
        with pytest.raises(ValidationError, match="output_path"):
            validate({"operation": "build_previs_library"}, schema)
        validate({"operation": "build_previs_library", "output_path": "kit.blend"}, schema)


def test_previs_library_reopens_as_colored_reusable_assets(tmp_path):
    blender = find_blender()
    if not blender:
        pytest.skip("Blender is unavailable")
    output = tmp_path / "previs kit.blend"
    tool = BlenderWorld()
    args = {"operation": "build_previs_library", "output_path": str(output)}
    result = tool.execute(args)
    assert result.success, result.error
    assert result.artifacts == [str(output)]
    original = output.read_bytes()

    inspect = tmp_path / "inspect.py"
    inspect.write_text(
        "import bpy\n"
        f"library = {str(output)!r}\n"
        "bpy.ops.wm.read_factory_settings(use_empty=True)\n"
        "with bpy.data.libraries.load(library, link=False, assets_only=True) as (source, target):\n"
        "    target.objects = source.objects\n"
        "for obj in target.objects:\n"
        "    bpy.context.scene.collection.objects.link(obj)\n"
        "items = {obj.name: obj for obj in bpy.context.scene.objects}\n"
        "standing = [obj for name, obj in items.items() if name.startswith('Actor Standing')]\n"
        "seated = [obj for name, obj in items.items() if name.startswith('Actor Seated')]\n"
        "assert len(standing) == len(seated) == 6\n"
        "assert len(items) == 14 and {'Table', 'Chair'} <= items.keys()\n"
        "assert all(obj.type == 'MESH' for obj in items.values())\n"
        "assert all(obj.preview and all(obj.preview.image_size) for obj in items.values())\n"
        "assert len({tuple(obj.data.materials[0].diffuse_color) for obj in standing}) == 6\n"
        "assert min(obj.dimensions.z for obj in standing) > max(obj.dimensions.z for obj in seated)\n",
        encoding="utf-8",
    )
    process = subprocess.run(
        [str(blender), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
         "--python", str(inspect)],
        capture_output=True, text=True, timeout=60,
    )
    assert process.returncode == 0, process.stdout + process.stderr
    result = tool.execute(args)
    assert not result.success
    assert "already exists" in result.error
    assert output.read_bytes() == original
