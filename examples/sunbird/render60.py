import json
import os

import bpy as b
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

s = b.context.scene
s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
s.render.image_settings.color_depth = "16"
s.render.image_settings.exr_codec = "ZIP"
s.view_layers[0].use_pass_z = True
s.view_layers[0].use_pass_vector = True
s.render.filepath = "//frames60/f"
os.makedirs(b.path.abspath("//frames60"), exist_ok=True)

track = []
for i in range(1, 481):
    s.frame_set(i)
    values = []
    for ob, p in [
        ("Head pivot", (-0.246, -0.582, 0.375)),
        ("03 / The Sunbird", (-1.1, -0.52, 0.99)),
        ("Head pivot", (0.191, -0.573, 0.38)),
    ]:
        w = b.data.objects[ob].matrix_world @ Vector(p)
        v = world_to_camera_view(s, s.camera, w)
        values.append([round(v.x * 1280), round(720 - v.y * 720)])
    track.append(values)
with open(b.path.abspath("//frames60/points.json"), "w") as fp:
    json.dump(track, fp)
s.frame_set(1)
