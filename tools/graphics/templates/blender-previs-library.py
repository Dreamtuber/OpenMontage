"""Create a local Blender Asset Browser library of low-poly blocking proxies."""

import sys

import bmesh
import bpy
from mathutils import Matrix


ACTOR_COLORS = {
    "Blue": (0.08, 0.32, 0.85),
    "Red": (0.88, 0.12, 0.10),
    "Green": (0.10, 0.55, 0.22),
    "Yellow": (0.95, 0.67, 0.04),
    "Purple": (0.52, 0.20, 0.78),
    "Teal": (0.02, 0.62, 0.65),
}


def make_material(name, rgb):
    color = (*rgb, 1.0)
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = color
    return material


def save_asset(collection, mesh_builder, name, material, location, description):
    mesh = bpy.data.meshes.new(name)
    mesh_builder.to_mesh(mesh)
    mesh_builder.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = location
    obj.asset_mark()
    obj.asset_data.description = description
    obj.asset_generate_preview()


def actor_mesh(seated):
    mesh = bmesh.new()
    bottom, height = (0.46, 0.53) if seated else (0.0, 1.35)
    radius = 0.16
    bmesh.ops.create_cone(
        mesh, cap_ends=True, cap_tris=False, segments=12,
        radius1=0.21, radius2=0.21, depth=height,
        matrix=Matrix.Translation((0, 0, bottom + height / 2)),
    )
    bmesh.ops.create_uvsphere(
        mesh, u_segments=12, v_segments=8, radius=radius,
        matrix=Matrix.Translation((0, 0, bottom + height + radius - 0.02)),
    )
    return mesh


def furniture_mesh(boxes):
    mesh = bmesh.new()
    for location, size in boxes:
        transform = Matrix.Translation(location) @ Matrix.Diagonal((*size, 1.0))
        bmesh.ops.create_cube(mesh, size=1, matrix=transform)
    return mesh


def main(output_path):
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.name = "Previs Proxy Library"
    scene.unit_settings.system = "METRIC"
    assets = bpy.data.collections.new("Blocking Proxies")
    scene.collection.children.link(assets)

    for index, (color, rgb) in enumerate(ACTOR_COLORS.items()):
        material = make_material(f"Actor {color}", rgb)
        for pose, seated in (("Standing", False), ("Seated", True)):
            y = 0.0 if seated else 1.15
            save_asset(assets, actor_mesh(seated), f"Actor {pose} {color}", material,
                       (index * 0.85, y, 0.0),
                       f"{color} {pose.lower()} blocking proxy. Origin at the floor. Front is -Y.")

    furniture = make_material("Neutral Furniture", (0.48, 0.39, 0.28))
    table = [((0, 0, 0.73), (1.50, 0.78, 0.06))]
    table.extend(((x, y, 0.35), (0.06, 0.06, 0.70))
                 for x in (-0.66, 0.66) for y in (-0.32, 0.32))
    chair = [((0, 0, 0.44), (0.44, 0.44, 0.04)),
             ((0, 0.195, 0.72), (0.44, 0.05, 0.20))]
    chair.extend(((x, -0.18, 0.21), (0.05, 0.05, 0.42)) for x in (-0.18, 0.18))
    chair.extend(((x, 0.195, 0.41), (0.05, 0.05, 0.82)) for x in (-0.18, 0.18))
    save_asset(assets, furniture_mesh(table), "Table", furniture, (1.3, -1.25, 0),
               "Box table proxy, 1.50 metres wide. Origin at the floor.")
    save_asset(assets, furniture_mesh(chair), "Chair", furniture, (3.1, -1.25, 0),
               "Box chair proxy with a 0.46 metre seat. Front is -Y. Origin at the floor.")

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "MATERIAL"
                area.spaces.active.region_3d.view_location = (2.1, 0.1, 0.65)
                area.spaces.active.region_3d.view_distance = 10.0

    bpy.ops.wm.save_as_mainfile(filepath=output_path)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
