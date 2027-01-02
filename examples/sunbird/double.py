import os

import bpy as b

s = b.context.scene
for action in b.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        if abs(key.co.x - 185) < 0.01 or abs(key.co.x - 194) < 0.01:
                            key.interpolation = "CONSTANT"
                        key.co.x = key.co.x * 2 - 1
                        key.handle_left.x = key.handle_left.x * 2 - 1
                        key.handle_right.x = key.handle_right.x * 2 - 1
                    fc.update()
s.frame_end = 480
s.render.fps = 60
for mark in s.timeline_markers:
    mark.frame = mark.frame * 2 - 1
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("Sunbird-60.blend"), compress=True)
