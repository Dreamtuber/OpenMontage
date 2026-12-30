import os
import random as R
from functools import lru_cache
from math import cos, pi, sin, sqrt, tau

import bmesh
import bpy as b
from mathutils import Quaternion
from mathutils import Vector as V

b.ops.wm.read_factory_settings(use_empty=True)
S = b.context.scene
D = b.data
S.render.engine = "CYCLES"
S.cycles.samples = 6
S.cycles.use_denoising = False
S.cycles.max_bounces = 0
S.cycles.transparent_max_bounces = 10
S.render.use_persistent_data = True
S.render.resolution_x = 1280
S.render.resolution_y = 720
S.render.resolution_percentage = 100
S.view_settings.view_transform = "Standard"
S.render.fps = 30
S.frame_start = 1
S.frame_end = 240
S.render.image_settings.file_format = "PNG"
S.render.image_settings.color_mode = "RGB"
S.render.image_settings.compression = 12
S.render.filepath = "//frames/f"
R.seed(84)
ink = "31152d"
white = "fffbeb"
gold = "ffb022"
red = "e4363e"
navy = "263052"
skin = "ffdfc5"
teal = "0a929e"


def rgb(hex):
    return tuple(
        ((int(hex[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)
    ) + (1,)


def tree(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    def N(name, x, y):
        n = nt.nodes.new("ShaderNode" + name)
        n.location = (x, y)
        return n

    return N, nt.links.new


def ramp(n, stops):
    r = n.color_ramp
    r.elements.remove(r.elements[1])
    for j, (pos, c) in enumerate(stops):
        e = r.elements.new(pos) if j else r.elements[0]
        e.position = pos
        e.color = rgb(c) if isinstance(c, str) else c
    return n


S.world = D.worlds.new("Midday")
n, L = tree(S.world)
out = n("OutputWorld", 400, 0)
bg = n("Background", 200, 0)
sep = n("SeparateXYZ", -500, 0)
L(n("TexCoord", -700, 0).outputs["Normal"], sep.inputs[0])
r = ramp(
    n("ValToRGB", -200, 0),
    [
        (0, "c3e9ff"),
        (0.065, "83c4fa"),
        (0.2, "3c96f4"),
        (0.48, "2174d4"),
        (1, "1748a4"),
    ],
)
inv = n("Math", -355, -280)
inv.operation = "MULTIPLY"
inv.inputs[1].default_value = -1
L(sep.outputs[2], inv.inputs[0])
L(inv.outputs[0], r.inputs[0])
L(r.outputs[0], bg.inputs[0])
L(bg.outputs[0], out.inputs[0])


@lru_cache(None)
def mat(c):
    m = D.materials.new(c)
    n, L = tree(m)
    out = n("OutputMaterial", 500, 0)
    e = n("Emission", 100, 10)
    geo = n("NewGeometry", -1050, 150)
    e.inputs[0].default_value = rgb(c[-6:])
    m.diffuse_color = rgb(c[-6:])
    if c == "rim" + ink:
        mix = n("MixShader", 300, 0)
        L(geo.outputs["Backfacing"], mix.inputs[0])
        L(n("BsdfTransparent", 50, -190).outputs[0], mix.inputs[1])
        L(e.outputs[0], mix.inputs[2])
        L(mix.outputs[0], out.inputs[0])
        return m
    if c[0] != "!":
        dot = n("VectorMath", -830, 0)
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = (-0.43, -0.28, 0.85)
        L(geo.outputs["Normal"], dot.inputs[0])
        math = n("Math", -650, 0)
        math.operation = "MULTIPLY_ADD"
        math.inputs[1].default_value = 0.5
        math.inputs[2].default_value = 0.5
        L(dot.outputs[1], math.inputs[0])
        col = rgb(c[-6:])[:3]

        def shade(f, h):
            return tuple(a * b + h for a, b in zip(col, f)) + (1,)

        stops = [
            (0, shade((0.39, 0.27, 0.49), 0.01)),
            (0.283, shade((0.55, 0.38, 0.58), 0.008)),
            (0.29, shade((0.75, 0.58, 0.72), 0.004)),
            (0.45, shade((0.83, 0.72, 0.8), 0)),
            (0.456, shade((0.97, 0.91, 0.91), 0)),
            (0.78, shade((1.05, 1, 0.99), 0)),
            (0.849, shade((1.08, 1.02, 1), 0.01)),
            (0.855, shade((1.12, 1.09, 1), 0.058)),
            (1, shade((1.2, 1.14, 1), 0.09)),
        ]
        r = ramp(n("ValToRGB", -405, 50), stops)
        L(math.outputs[0], r.inputs[0])
        color = r.outputs[0]
        if c.startswith("grass"):
            t = n("TexNoise", -630, -400)
            t.inputs["Scale"].default_value = 12
            t.inputs["Detail"].default_value = 3
            L(geo.outputs["Position"], t.inputs[0])
            a = n("MixRGB", -130, -170)
            a.blend_type = "MULTIPLY"
            a.inputs[0].default_value = 0.69
            L(color, a.inputs[1])
            L(t.outputs[0], a.inputs[2])
            color = a.outputs[0]
        L(color, e.inputs[0])
    L(e.outputs[0], out.inputs[0])
    return m


def obj(name, data, p, parent=None):
    o = D.objects.new(name, data)
    S.collection.objects.link(o)
    o.parent = parent
    o.location = p
    return o


def rig(name, p=(0, 0, 0), parent=None):
    return obj(name, None, p, parent)


@lru_cache(None)
def shape(kind, c):
    m = D.meshes.new(kind + c)
    bm = bmesh.new()
    if kind == "cube":
        bmesh.ops.create_cube(bm, size=2)
    elif kind == "ico":
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    elif kind == "tube":
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=32, radius1=1, radius2=1, depth=2
        )
    else:
        seg = 40 if kind == "orb" else 16
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(m)
    bm.free()
    m.materials.append(mat(c))
    return m


def part(base, p, s, c, k="orb", edge=0, rot=None, name=None):
    if isinstance(s, (float, int)):
        s = (s,) * 3
    o = obj(name or k, shape(k, c), p, base)
    o.scale = s
    if rot != None:
        o.rotation_euler = rot
    if edge:
        h = obj("Ink", shape(k, "rim" + ink), p, base)
        h.scale = tuple(v + edge for v in s)
        h.rotation_euler = o.rotation_euler
    return o


def box(base, p, d, c, *args):
    return part(base, p, tuple(x * 0.5 for x in d), c, "cube", *args)


def line(base, p, q, r, c, edge=0, k="tube"):
    v = V(q) - V(p)
    return part(
        base,
        (V(p) + V(q)) * 0.5,
        (r, r, v.length / 2),
        c,
        k,
        edge,
        v.to_track_quat("Z", "Y").to_euler(),
    )


def path(base, coords, r, c):
    curve = D.curves.new("Stroke", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r
    curve.bevel_resolution = 2
    curve.resolution_u = 6
    curve.use_fill_caps = True
    sp = curve.splines.new("BEZIER")
    sp.bezier_points.add(len(coords) - 1)
    for p, co in zip(sp.bezier_points, coords):
        p.co = co
        p.handle_left_type = p.handle_right_type = "AUTO"
    curve.materials.append(mat("!" + c))
    return obj("Stroke", curve, (0, 0, 0), base)


def key(o, f, **kw):
    for k, v in kw.items():
        setattr(o, k, v)
        o.keyframe_insert(k, frame=f)


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return V(a).lerp(V(b), t)


stage = rig("01 / Varsity field")
for j in range(-20, 21):
    box(
        stage,
        (j * 2.6, 0, -0.065),
        (2.601, 100, 0.12),
        ["grass82ce43", "grass91d948"][j % 2],
    )
for x in [-18, 0, 18]:
    box(stage, (x, 3, 0), (0.12, 32, 0.009), "!fffddd")
for y in [-13, 19]:
    box(stage, (0, y, 0), (36, 0.13, 0.009), "!fffddd")
for i in range(96):
    a = i * pi / 48
    box(
        stage,
        (4 * cos(a), 3 + 4 * sin(a), 0),
        (0.12, 0.28, 0.01),
        "!fffddd",
        0,
        (0, 0, a),
    )


def batch(base, items, colors, label):
    me = D.meshes.new(label)
    vs = []
    fs = []
    ids = []
    for (x, y, z), r, idx in items:
        j = len(vs)
        rx, ry, rz = r
        vs.extend(
            [
                (x + rx, y, z),
                (x, y + ry, z),
                (x - rx, y, z),
                (x, y - ry, z),
                (x, y, z + rz),
                (x, y, z - rz),
            ]
        )
        for i in range(4):
            fs.extend(
                [(j + i, j + (i + 1) % 4, j + 4), (j + (i + 1) % 4, j + i, j + 5)]
            )
        ids.extend([idx] * 8)
    me.from_pydata(vs, [], fs)
    for c in colors:
        me.materials.append(mat(c))
    me.polygons.foreach_set("material_index", ids)
    return obj(label, me, (0, 0, 0), base)


def grove():
    tree = rig("Sycamore")
    line(tree, (0, 0, 0), (0, 0, 3.6), 0.23, "935930")
    leaves = []
    for j in range(8):
        a = 2 * pi * j / 8
        d = R.uniform(0.6, 1.55)
        x, y, z = d * cos(a), d * sin(a), 4.85 - d * 0.69 + R.uniform(-0.42, 0.42)
        line(tree, (0, 0, 1.9), (x, y, z), 0.11, "774321")
        part(tree, (x, y, z), (1.32, 1.23, 1.28), "418239", "ball")
        for k in range(160):
            u = R.uniform(-1, 1)
            a = R.random() * tau
            r = sqrt(1 - u * u) * 1.36
            f = R.uniform(0.09, 0.32)
            leaves.append(
                (
                    (x + r * cos(a), y + r * sin(a), z + 1.32 * u),
                    (f, f * 0.87, f * 0.8),
                    int(max(0, min(5, 2 + u * 2 + R.uniform(-1, 2)))),
                )
            )
    batch(
        tree,
        leaves,
        ["1c5836", "2c753b", "459138", "63ab33", "84c53e", "add837"],
        "Leaves",
    )
    part(tree, (1, 0.6, 0), (3.2, 2, 0.022), "!548934", "ball")
    return tree


def duplicate(source, parent, p):
    root = rig(source.name, p, parent)
    for o in source.children:
        q = o.copy()
        S.collection.objects.link(q)
        q.parent = root
    return root


trees = [grove() for _ in range(3)]
for i, t in enumerate(trees):
    t.location = (-25, 10 - i * 7, 0)
for side in [-1, 1]:
    fence = rig("Rail", (side * 21, 0, 0), stage)
    for z in [0.1, 1.15]:
        box(fence, (0, 0, z), (0.09, 50, 0.085), "184638")
    for j in range(151):
        d = 0.1 if j % 10 == 0 else 0.034
        box(fence, (0, j / 3 - 25, 0.61), (d, d, 1.21), "174136")
    for j in range(-5, 6):
        duplicate(R.choice(trees), stage, (side * 24, j * 6 + 0.8, 0)).scale = (
            R.uniform(0.86, 1.12),
        ) * 3
        x = side * 32
        y = j * 6.4
        box(stage, (x, y, 2.1), (6, 6.1, 4.2), R.choice(["edbf8f", "f2daaf", "de986e"]))
        for z in [1.3, 3.3]:
            for h in [-1.75, 0, 1.75]:
                box(stage, (x - side * 3.03, y + h, z), (0.1, 1.16, 1.32), "498698")
        box(stage, (x, y, 4.3), (6.6, 6.39, 0.38), "964943")
        part(stage, (x, y, 4.6), (4.6, 4.6, 2.1), "bc6240", "ico")
    for j in range(-5, 6):
        duplicate(R.choice(trees), stage, (j * 6, side * 26, 0))
    for j in [-1, 1]:
        x, y = side * 19, j * 15
        for dx in [-0.32, 0.32]:
            line(stage, (x + dx, y, 0), (x + dx, y, 9), 0.069, "9badb4")
        for h in range(9):
            line(
                stage,
                (x - 0.32 * (-1) ** h, y, h),
                (x + 0.32 * (-1) ** h, y, h + 1),
                0.042,
                "8e9fa2",
            )
        box(stage, (x, y, 9), (2.8, 0.35, 1.65), "253c48")
        for a in [-1, 0, 1]:
            for z in [8.63, 9.37]:
                part(
                    stage,
                    (x + 0.82 * a, y - 0.21 * j, z),
                    (0.316, 0.15, 0.316),
                    "fff4c6",
                    "ball",
                )

school = rig("Flight Academy", (0, 21.9, 0), stage)
box(school, (0, 0, 3.55), (28, 5, 7.1), "b65339")
for z in [0.25, 3.53, 7.12]:
    box(school, (0, -0.1, z), (28.6, 5.4, 0.32), "ffe3af")
for i in [-1, 1]:
    for j in range(4):
        x = i * (4.2 + 2.65 * j)
        for z in [2, 5.32]:
            box(school, (x, -2.56, z), (2.2, 0.18, 2.45), "ffe9c6")
            box(school, (x, -2.7, z), (1.92, 0.13, 2.21), "3982a5")
            box(school, (x, -2.8, z + 0.38), (2, 0.06, 0.08), "ffeccc")
            box(school, (x, -2.8, z), (0.09, 0.06, 2.21), "ffeccc")
        box(school, (x, -3, 0.49), (2.78, 1, 0.94), "408438")
box(school, (0, -2.5, 4), (5.85, 2, 8), "8e3732")
for x in [-2.52, 2.52]:
    box(school, (x, -3.5, 4), (0.48, 0.55, 8.1), "ffdea3")
box(school, (0, -3.6, 1.55), (4, 0.24, 3.1), "285063")
for x in [-1, 1]:
    box(school, (x, -3.77, 1.55), (1.8, 0.12, 2.88), "4d95ac")
box(school, (0, -3.9, 3.33), (6, 2, 0.38), "14545a")
line(school, (0, -3.6, 5.69), (0, -3.98, 5.69), 1.64, navy)
line(school, (0, -3.97, 5.69), (0, -4, 5.69), 1.48, "fff2ca")
for j in range(12):
    a = j * pi / 6
    part(school, (1.25 * cos(a), -4.03, 5.69 + 1.25 * sin(a)), 0.071, navy, "ball")
for x, z in [(0.82, 0.4), (-0.39, 0.62)]:
    line(school, (0, -4.06, 5.69), (x, -4.06, 5.69 + z), 0.055, navy)
for i in range(29):
    a = i * tau / 29
    h = R.uniform(7, 20)
    r = R.uniform(2, 5)
    for j in range(-3, 4):
        d = R.uniform(0.55, 1.08) * r * (1 - 0.18 * abs(j))
        part(
            stage,
            (
                65 * cos(a) + j * r * 0.57 * sin(a),
                65 * sin(a) - j * r * 0.57 * cos(a),
                h + d * 0.55,
            ),
            (d, d, 0.87 * d),
            "f2ffff",
            "ball",
        )

cast = rig("02 / Air club")


def kid(i, coat, hair, cap, complexion=skin):
    hero = i == 0
    a = rig("Mika" if hero else f"Spectator {i:02d}", parent=cast)
    k = "orb" if hero else "ball"

    def P(par, p, s, c, e=0.012, rot=None):
        return part(par, p, s, c, k, e, rot)

    for side in (-1, 1):
        x = side * 0.122
        line(a, (x, 0, 0.13), (x, 0, 0.64), 0.109, navy, 0.011)
        P(a, (x, -0.049, 0.111), (0.137, 0.211, 0.112), coat)
        P(a, (x, -0.05, 0.057), (0.14, 0.224, 0.058), white, 0.008)
        for z in [0.16, 0.188]:
            box(a, (x, -0.188, z), (0.141, 0.051, 0.019), white)
    P(a, (0, 0, 0.823), (0.293, 0.233, 0.424), coat, 0.016)
    P(a, (0, 0, 0.536), (0.265, 0.217, 0.079), navy)
    P(a, (0, 0, 0.57), (0.275, 0.22, 0.048), gold, 0.006)
    path(a, [(0, -0.23, 0.58), (0, -0.244, 0.85), (0, -0.211, 1.094)], 0.013, white)
    for side in [-1, 1]:
        line(a, (side * 0.097, -0.225, 0.66), (side * 0.19, -0.189, 0.75), 0.011, navy)
        arm = rig("Sleeve", (side * 0.253, 0, 1.031), a)
        P(
            arm,
            (side * 0.064, 0, -0.18),
            (0.108, 0.119, 0.259),
            coat,
            0.013,
            (0, -side * 0.26, 0),
        )
        P(arm, (side * 0.099, -0.02, -0.373), (0.108, 0.116, 0.071), navy)
        P(arm, (side * 0.099, -0.022, -0.34), (0.111, 0.118, 0.029), white, 0.004)
        P(arm, (side * 0.106, -0.041, -0.474), (0.092, 0.103, 0.12), complexion)
        P(arm, (side * 0.063, -0.113, -0.456), (0.048, 0.051, 0.066), complexion, 0.005)
        if hero and side == 1:
            for f, x, y in [
                (1, 0.18, 0),
                (8, 0.26, 0),
                (23, 1.98, -0.58),
                (34, 1.86, -0.57),
                (75, 1.85, -0.59),
                (183, 1.83, -0.56),
                (191, 1.92, -0.65),
                (201, 2.4, -1.06),
                (209, 2.19, -0.91),
                (216, 2.47, -1.1),
                (225, 2.17, -0.91),
                (233, 2.5, -1.15),
                (241, 2.1, -0.93),
            ]:
                key(
                    arm,
                    f,
                    rotation_euler=(
                        (-2.89 + 0.13 * sin(f * 0.47) if f > 195 else -x),
                        (-y * 0.79 if f > 190 else max(0, -y * 0.87)),
                        0,
                    ),
                )
        else:
            arm.rotation_euler.x = -0.29
    P(a, (0, 0, 1.113), (0.316, 0.292, 0.118), red if hero else navy, 0.014)
    head = rig("Head pivot", (0, 0, 1.57), a)
    P(head, (0, 0, 0), (0.489, 0.454, 0.478), hair, 0.018)
    P(head, (0, -0.078, -0.028), (0.476, 0.438, 0.439), complexion, 0.014)
    for side in [-1, 1]:
        P(head, (side * 0.453, -0.075, -0.064), (0.078, 0.067, 0.09), complexion)
        P(
            head,
            (side * 0.399, -0.255, 0.114),
            (0.071, 0.083, 0.17),
            hair,
            0.01,
            (0, -side * 0.26, 0),
        )
    if cap or hero:
        P(head, (0, 0.012, 0.256), (0.509, 0.472, 0.315), coat, 0.017)
        P(head, (0, -0.011, 0.234), (0.521, 0.497, 0.105), navy, 0.014)
        P(head, (0, -0.02, 0.248), (0.525, 0.502, 0.038), gold, 0.004)
        P(head, (0, 0, 0.564), (0.081, 0.081, 0.052), gold, 0.009)
    else:
        P(head, (-0.16, -0.339, 0.27), (0.32, 0.107, 0.146), hair, 0.012, (0, -0.35, 0))
        P(head, (0.23, -0.314, 0.263), (0.238, 0.11, 0.128), hair, 0.011, (0, 0.42, 0))
        if i % 2:
            for side in [-1, 1]:
                P(head, (side * 0.446, 0, 0.254), (0.198, 0.19, 0.211), hair, 0.014)
    if hero:
        for side in [-1, 1]:
            loc = (side * 0.196, -0.451, 0.306)
            ang = (0, 0, side * 0.32)
            P(head, loc, (0.196, 0.078, 0.172), gold, 0.017, ang)
            P(
                head,
                (side * 0.216, -0.5, 0.306),
                (0.156, 0.062, 0.138),
                navy,
                0.009,
                ang,
            )
            P(
                head,
                (side * 0.221, -0.523, 0.318),
                (0.128, 0.048, 0.112),
                "35b6cb",
                0.005,
                ang,
            )
            P(
                head,
                (side * 0.221 - 0.025, -0.57, 0.364),
                (0.059, 0.014, 0.02),
                "!dfffff",
                0,
                (0, -0.57, 0),
            )
            P(head, (side * 0.475, -0.094, 0.007), (0.107, 0.133, 0.164), red, 0.015)
            P(head, (side * 0.53, -0.113, 0.007), (0.084, 0.105, 0.117), gold, 0.01)
    face = rig("Expression", (0, -0.492, -0.013), head)

    for side in [-1, 1]:
        x = side * 0.15
        eye = rig("Blink", (x, -0.006, 0.009), face)
        if hero or i % 3:
            P(eye, (0, 0, 0), (0.063, 0.026, 0.095), "!39172e", 0, (0, 0, side * 0.32))
            P(eye, (-0.013, -0.022, 0.038), (0.021, 0.009, 0.023), "!ffffef", 0)
            P(eye, (0.006, -0.021, -0.037), (0.018, 0.009, 0.015), "!bc7180", 0)
            if hero:
                for f, w in [
                    (1, 1),
                    (6, 1),
                    (8, 0.06),
                    (10, 1),
                    (30, 1),
                    (32, 0.04),
                    (34, 1),
                    (186, 1),
                    (193, 1),
                    (195, 0.043),
                    (198, 1.22),
                    (205, 1),
                    (227, 1),
                    (229, 0.04),
                    (231, 1),
                ]:
                    key(eye, f, scale=(1, 1, w))
        else:
            path(
                eye,
                [(-0.065, -0.02, -0.004), (0, -0.024, 0.045), (0.066, -0.02, -0.004)],
                0.016,
                ink,
            )
        path(
            face,
            [(side * 0.092, -0.014, 0.119), (x, 0.009, 0.14), (x * 1.44, 0.035, 0.117)],
            0.014,
            ink,
        )
        for j in range(3):
            u = 0.217 + 0.024 * j
            line(
                face,
                (side * u, 0.023 + j * 0.013, -0.136),
                (side * u + 0.012, 0.024 + j * 0.013, -0.098),
                0.007,
                "!f38e86",
            )
    if hero:
        calm = rig("Pursed lips", (0, -0.024, -0.127), face)
        P(calm, (0, 0, 0), (0.042, 0.012, 0.046), "!401931", 0)
        joy = rig("Delight", (0, -0.024, -0.145), face)
        for f, w in [(1, 1), (194, 1), (195, 0.001)]:
            key(calm, f, scale=(w,) * 3)
            key(joy, f, scale=(1.001 - w,) * 3)
    else:
        joy = rig("Smile", (0, -0.024, -0.137), face)
    P(joy, (0, 0, 0), (0.097, 0.021, 0.081), "!391729", 0)
    P(joy, (0, -0.018, -0.038), (0.058, 0.009, 0.029), "!ff7480", 0)
    P(joy, (0, -0.018, 0.031), (0.079, 0.01, 0.024), "!fff9e9", 0)
    return a, head


hero, head = kid(0, teal, "4f2332", True)


def shadow(x, y, r):
    part(
        stage,
        (x + 0.26 * r, y + 0.24 * r, 0.019),
        (0.87 * r, 0.52 * r, 0.012),
        "!508332",
        "ball",
        0,
        (0, 0, 0.58),
    )
    part(stage, (x, y, 0.022), (0.39 * r, 0.29 * r, 0.019), "!385f3e", "ball")


shadow(0, 0, 1)
for f, tilt, yaw, lean in [
    (1, 0.045, -0.19, 0),
    (6, 0.09, -0.15, 0),
    (14, -0.24, 0.36, 0.04),
    (28, -0.33, 0.38, 0.12),
    (50, -0.36, 0.6, 0.07),
    (75, -0.19, 1, 0.04),
    (140, -0.32, 0.82, 0.03),
    (180, -0.28, 0.23, 0),
    (192, -0.19, 0.11, -0.12),
    (204, -0.19, -0.215, 0.03),
    (225, -0.21, -0.337, 0.08),
    (241, -0.24, -0.29, 0.05),
]:
    key(head, f, rotation_euler=(tilt, lean, yaw))
for f, z in [
    (1, 1),
    (7, 0.955),
    (13, 1.035),
    (21, 1),
    (32, 1.019),
    (54, 0.99),
    (80, 1),
    (181, 1),
    (193, 0.96),
    (201, 1.057),
    (209, 1),
    (223, 1.022),
    (237, 1),
]:
    key(hero, f, scale=(1, 1, z))

teams = []
for i, c in enumerate(
    [
        "f4a127",
        "ea4957",
        "664ba4",
        "5086cd",
        "93b934",
        "d55a2d",
        "13877e",
        "ed78a0",
        "754054",
    ]
):
    a, h = kid(
        i + 1,
        c,
        ["4e282a", "3a2434", "ffbc49", "753629", "492742"][i % 5],
        i % 3 == 0,
        ["ffdfc5", "ffcf99", "bc7451", "ffdfc5"][i % 4],
    )
    h.rotation_euler = (-0.3, 0.09 * sin(i * 8), 0.31 + 0.15 * cos(i * 2))
    group = D.collections.new(f"Team {i:02d}")
    for o in [a, *a.children_recursive]:
        S.collection.objects.unlink(o)
        group.objects.link(o)
    a.parent = None
    teams.append(group)
for row in range(6):
    for j in range(-5, 6):
        if row == 0 and abs(j) < 2:
            continue
        x, y = (
            j * 1.18 + (0.55 if row % 2 else 0) + R.uniform(-0.11, 0.11),
            row * 1.19 + 0.62 + R.uniform(-0.14, 0.14),
        )
        a = rig("Fan", (x, y, 0), cast)
        a.instance_type = "COLLECTION"
        a.instance_collection = R.choice(teams)
        for frame, yaw in [
            (1, 0.13),
            (42, 0.52),
            (118, 0.62),
            (158, 0.38),
            (186, -0.2),
            (214, -0.73),
            (241, -0.95),
        ]:
            key(a, frame + R.randint(0, 6), rotation_euler=(0, 0, yaw - 0.061 * x))
        scale = R.uniform(0.78, 1.03)
        shadow(x, y, scale)
        for f in range(1, 260, 18):
            key(
                a,
                f,
                scale=(scale, scale, scale * (1 + 0.027 * sin(f * 0.17 + j * 2 + row))),
            )
plane = rig("03 / The Sunbird")


def air(p, s, c, edge=0.022, rot=None, k="orb"):
    return part(plane, p, s, c, k, edge, rot)


# Local forward is -X
air((0, 0, 0), (3.34, 0.788, 0.826), gold, 0.029)
air((-0.71, 0, 0.61), (1.24, 0.593, 0.741), navy)
air((-0.7, 0, 0.675), (1.16, 0.566, 0.696), "2697ba", 0.008)
air((-0.9, 0, 0.7), (0.089, 0.582, 0.692), gold, 0.012, (0, 0.12, 0))
air((-0.38, 0, 1.309), (0.31, 0.117, 0.042), "!e2fcff", 0, (0, 0.14, 0))
line(plane, (-2.91, 0, 0), (-2.18, 0, 0), 0.678, red, 0.026)
for x in [-2.899, -2.228]:
    line(plane, (x - 0.034, 0, 0), (x + 0.034, 0, 0), 0.695, "ffdd78", 0.009)
air((-3.03, 0, 0), (0.34, 0.58, 0.58), navy)
air((-3.362, 0, 0), (0.362, 0.277, 0.277), gold)
prop = rig("Propeller", (-3.29, 0, 0), plane)
for j in range(3):
    a = tau * j / 3
    for r, w, c in [(0.9, 0.783, "4b2833"), (1.53, 0.137, "ffce4a")]:
        part(
            prop,
            (0, -r * sin(a), r * cos(a)),
            (0.05, 0.158 if w > 0.2 else 0.107, w),
            c,
            "orb",
            0.011,
            (a, 0, 0),
        )
for f in range(1, 242):
    key(prop, f, rotation_euler=(f * 0.81, 0, 0))
air((-0.551, 0, -0.293), (1.069, 5.14, 0.159), gold, 0.032)
air((2.692, 0, 0.485), (0.671, 0.118, 1.043), red, 0.02, (0, 0.46, 0))
air((2.704, 0, 0.03), (0.598, 1.984, 0.091), gold)
for d in [-1, 1]:
    air((-0.556, d * 4.527, -0.26), (0.576, 0.681, 0.124), red, 0.016)
    air((-0.56, d * 4.091, -0.28), (0.68, 0.128, 0.129), "fff2ca", 0.008)
    air((2.9, d * 0.111, 0.973), (0.207, 0.038, 0.207), "ffdb58", 0.01)
    air((0.764, d * 0.748, 0.03), (0.394, 0.047, 0.396), red, 0.014, (0, 0, -d * 0.066))
    air(
        (0.764, d * 0.777, 0.03), (0.275, 0.042, 0.277), white, 0.004, (0, 0, -d * 0.07)
    )
    air((0.764, d * 0.814, 0.03), (0.155, 0.025, 0.157), navy, 0.002)
    line(plane, (-1, d * 0.64, -0.32), (-1.27, d * 1.1, -1.25), 0.072, navy, 0.013)
    line(plane, (-1.27, d * 0.98, -1.27), (-1.27, d * 1.23, -1.27), 0.346, navy, 0.023)
    line(
        plane,
        (-1.27, d * 1.221, -1.27),
        (-1.27, d * 1.27, -1.27),
        0.188,
        "ffa625",
        0.012,
    )

cam = obj("04 / Lens", D.cameras.new("Crane"), (0, 0, 0))
S.camera = cam
cam.data.clip_end = 300
cam.data.clip_start = 0.04
cam.rotation_mode = "QUATERNION"
for f in range(1, 241):
    t = (f - 1) / 30
    p = V((34 - 10.9 * (t - 2.85), -2.2, 9.3 - 0.78 * (t - 2.85)))
    key(
        plane,
        f,
        location=p,
        rotation_euler=(
            0.16 * sin(t * 4) - 0.11 + 0.47 * ease((t - 5.12) / 0.87),
            -0.045,
            0,
        ),
    )
    if f <= 185:
        e = ease((t - 0.41) / 1.8)
        g = ease((t - 2.19) / 0.76)
        pos = lerp((-0.265, -2.14, 1.49), (-3.35, -10.28, 5.38), e) + V(
            (
                t * 0.1,
                -t * 0.095,
                0.24 * t
                - 2.68 * ease((t - 2.24) / 1.54)
                + 2.2 * ease((t - 4.97) / 1.37),
            )
        )
        target = lerp((0.01, -0.15, 1.595), (0.54, 1.78, 1.52), e)
        direction = (target - pos).normalized().lerp((p - pos).normalized(), g)
        lens = 43 - 15 * e + 4 * ease((t - 3) / 2.2) - 9 * ease((t - 5.27) / 0.81)
        roll = -0.063 * sin(g * pi) + 0.045 * sin((t - 4) * 3) * g
    else:
        e = ease((t - 6.16) / 1.95)
        pos = lerp((-1.43, -3.08, 0.64), (0.96, -3.12, 1.24), e)
        direction = V((0.055, 0, 1.38 + 0.14 * e)) - pos
        lens = 35 + 4 * e
        roll = 0
    key(
        cam,
        f,
        location=pos,
        rotation_quaternion=direction.to_track_quat("-Z", "Y")
        @ Quaternion((0, 0, 1), roll),
    )
    key(cam.data, f, lens=lens)

S.timeline_markers.new("Eyes up", frame=1)
S.timeline_markers.new("Crane back", frame=13)
S.timeline_markers.new("Whip", frame=67)
S.timeline_markers.new("Track", frame=90)
S.timeline_markers.new("Cut, reverse arc", frame=186)
S.frame_set(1)
S.render.film_transparent = False
b.ops.wm.save_as_mainfile(filepath=os.path.abspath("Sunbird.blend"), compress=True)
