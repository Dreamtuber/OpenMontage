"""Render camera references from a saved Blender scene."""

import subprocess

import pytest
from PIL import Image

from tools.graphics.blender_world import BlenderWorld, find_blender


def test_render_camera_view_requires_a_saved_blend(tmp_path, monkeypatch):
    monkeypatch.setattr("tools.graphics.blender_world.find_blender", lambda: tmp_path / "blender")
    result = BlenderWorld().execute({
        "operation": "render_camera_view",
        "blend_path": str(tmp_path / "missing.blend"),
        "camera_name": "Reverse",
        "output_path": str(tmp_path / "ref.png"),
    })
    assert not result.success
    assert "blend_path must point to an existing .blend file" in result.error


@pytest.mark.parametrize("use_multiview", [False, True], ids=["mono", "multiview"])
def test_render_camera_view_uses_saved_set_without_rewriting_it(tmp_path, use_multiview):
    blender = find_blender()
    if not blender:
        pytest.skip("Blender is unavailable")

    blend = tmp_path / "kitchen set.blend"
    output = tmp_path / "references" / "wide angle.png"
    secondary = tmp_path / "secondary"
    secondary.mkdir()
    setup = tmp_path / "make_set.py"
    setup.write_text(
        "import bpy\n"
        "scene = bpy.context.scene\n"
        "scene.render.engine = 'CYCLES'\n"
        "scene.cycles.samples = 1\n"
        "scene.render.resolution_x = 192\n"
        "scene.render.resolution_y = 108\n"
        "scene.render.resolution_percentage = 100\n"
        f"scene.render.use_multiview = {use_multiview!r}\n"
        "scene.render.image_settings.views_format = 'INDIVIDUAL'\n"
        "camera = scene.camera\n"
        "camera.name = 'Wide Angle'\n"
        "scene.camera = None\n"
        "scene.render.use_compositing = True\n"
        "if bpy.app.version >= (5, 0, 0):\n"
        "    tree = bpy.data.node_groups.new('Compositor', 'CompositorNodeTree')\n"
        "    scene.compositing_node_group = tree\n"
        "    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')\n"
        "    composite = tree.nodes.new('NodeGroupOutput')\n"
        "    file_output = tree.nodes.new('CompositorNodeOutputFile')\n"
        f"    file_output.directory = {str(secondary)!r}\n"
        "    file_output.file_name = 'secondary'\n"
        "    file_output.file_output_items.new('RGBA', 'Image')\n"
        "else:\n"
        "    scene.use_nodes = True\n"
        "    tree = scene.node_tree\n"
        "    composite = tree.nodes.new('CompositorNodeComposite')\n"
        "    file_output = tree.nodes.new('CompositorNodeOutputFile')\n"
        f"    file_output.base_path = {str(secondary)!r}\n"
        "source = tree.nodes.new('CompositorNodeRLayers')\n"
        "tree.links.new(source.outputs['Image'], composite.inputs[0])\n"
        "tree.links.new(source.outputs['Image'], file_output.inputs[0])\n"
        f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})\n",
        encoding="utf-8",
    )
    subprocess.run(
        [str(blender), "--background", "--factory-startup", "--python-exit-code", "1",
         "--python", str(setup)],
        check=True,
        capture_output=True,
        timeout=30,
    )
    source_bytes = blend.read_bytes()
    inputs = {
        "operation": "render_camera_view",
        "blend_path": str(blend),
        "output_path": str(output),
        "camera_name": "Wide Angle",
    }
    result = BlenderWorld().execute(inputs)
    assert result.success, result.error
    assert result.artifacts == [str(output.resolve())]
    assert result.data["camera_name"] == "Wide Angle"
    with Image.open(output) as image:
        assert image.size == (192, 108)
        assert image.format == "PNG"
    assert blend.read_bytes() == source_bytes
    assert not list(secondary.iterdir()), "preview must not write compositor outputs"

    output_bytes = output.read_bytes()
    result = BlenderWorld().execute({**inputs, "camera_name": "Unknown"})
    assert not result.success
    assert "Unknown" in result.error
    assert output.read_bytes() == output_bytes
