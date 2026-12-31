"""Draw an animated cel face in local head space with Skia.

The caller projects the head from the camera, then positions and rotates
the canvas. One hundred drawing units correspond to the radius of the face.
"""

from dataclasses import dataclass, replace
from math import sin

import skia as sk

INK = "431e36"


@dataclass(frozen=True)
class Pose:
    yaw: float = 0
    pitch: float = 0
    glance: float = 0
    look_down: float = 0
    blink: float = 0
    brow: float = 0
    lift: float = 0
    smile: float = 0
    jaw: float = 0
    roundness: float = 0
    laugh: float = 0
    squint: float = 0


def color(rgb):
    return int(rgb, 16) | (0xFF000000 if len(rgb) == 6 else 0)


def gradient(y0, y1, *colors):
    return sk.GradientShader.MakeLinear([(0, y0), (0, y1)], list(map(color, colors)))


def contour(*points):
    p = sk.Path()
    p.moveTo(*points[0])
    for args in points[1:]:
        {2: p.lineTo, 4: p.quadTo, 6: p.cubicTo}[len(args)](*args)
    return p


def oval(x, y, w, h):
    return sk.Path.Oval(sk.Rect.MakeXYWH(x - w, y - h, w * 2, h * 2))


class Brush:
    def __init__(self, canvas):
        self.c = canvas

    def fill(self, path, tint, edge=None, w=3):
        if tint is not None:
            p = sk.Paint(AntiAlias=True)
            if isinstance(tint, str):
                p.setColor(color(tint))
            else:
                p.setShader(tint)
            self.c.drawPath(path, p)
        if edge:
            p = sk.Paint(
                Color=color(edge),
                AntiAlias=True,
                Style=sk.Paint.kStroke_Style,
                StrokeWidth=w,
                StrokeCap=sk.Paint.kRound_Cap,
                StrokeJoin=sk.Paint.kRound_Join,
            )
            self.c.drawPath(path, p)

    def spot(self, x, y, rx, ry, tint, edge=None, w=3):
        self.fill(oval(x, y, rx, ry), tint, edge, w)

    def pen(self, tint, w, *points):
        self.fill(contour(*points), None, tint, w)


def eyelids(blink, squint):
    """Upper and lower occlusion in eye space. The pupil never scales."""
    blink = max(0, min(1, blink))
    top = -26 + 23 * max(0, min(1, squint))
    return top + (5 - top) * blink, 29 - 24 * blink


def eye(b, pose, girl, elder, shade, edge, sign):
    c = b.c
    top, bottom = eyelids(pose.blink, pose.squint)
    if pose.blink >= 0.78:
        b.pen(edge, 3.9 if not elder else 2.8, (-16, 5), (0, 9, 17, 5))
        return
    if pose.laugh > 0.78:
        b.pen(edge, 4.5, (-15, 5), (-6, -9, 6, -9, 15, 4))
        if girl:
            b.pen(edge, 2.5, (12, 1), (18, -4))
        return
    # Clip all pigment and reflections to the moving lids.
    slope = pose.brow * 4 * (1 - pose.blink)
    bow = (2.5 + pose.squint * 1.8) * (1 - pose.blink)
    c.save()
    k = 1 - pose.blink
    # The narrowing aperture rounds off at each corner. It never
    # compresses iris geometry or leaves a rectangular strip at half blink.
    span = 19 + 5 * k
    mid = (top + bottom) * 0.5
    clip = contour(
        (-span, mid + slope),
        (-span, top + slope, -10, top - bow, 0, top - bow),
        (10, top - bow, span, top - slope, span, mid - slope),
        (span, mid + 6 * k - slope, span * 0.40, bottom + 3 * k, 0, bottom + 3 * k),
        (-span * 0.4, bottom + 3 * k, -span, mid + 6 * k + slope, -span, mid + slope),
    ).close()
    c.clipPath(clip, True)
    c.translate(pose.glance * 6.25, pose.look_down * 5.8)
    r = (14.9 if elder else 16.6) * (1 - 0.15 * pose.squint)
    h = 23.8 if elder else 25
    shape = oval(0, 0, r, h)
    c.clipPath(shape, True)
    b.fill(shape, gradient(-18, 25, edge, edge, shade))
    b.spot(0, 24, r * 0.93, 8, "24ffb580")
    b.spot(-5.45 * sign, -11.3, 6.17, 6.12, "fff2d6")
    b.spot(5 * sign, 3, 3.05, 3.1, "ffebd3")
    if not elder:
        b.spot(-5.5 * sign, 13.2, 1.87, 1.85, "ffcdac")
        b.spot(1.8 * sign, 18.6, 1.23, 1.24, "ffccaa")
    c.restore()
    if pose.blink > 0 or pose.squint > 0 or elder:
        y = max(top, -21)
        k = slope
        weight = min(1.0, pose.blink * 7 + pose.squint * 6) if not elder else 1
        b.pen(
            edge,
            weight * (4.45 if not elder else 3.1),
            (-16, y + k + 2 * (1 - pose.blink)),
            (0, y - bow - 3 + 7 * pose.blink, 17, y - k + 2 * (1 - pose.blink)),
        )
    if girl and pose.blink < 0.8:
        a = max(-14, top + 2)
        base = pose.glance * 6.25 + 8.3
        b.pen(edge, 2.9, (base, a), (base + 11, a - 7))
        b.pen(edge, 2.45, (base + 2, a + 6), (base + 12, a + 2))


def mouth(b, pose, edge):
    rise = pose.smile
    a = max(0, min(1, pose.jaw))
    w = (12 + 6 * a + 6 * max(0, rise)) * (1 - 0.45 * pose.roundness)
    h = 2 + 31 * a + 5 * pose.roundness
    y = -6.2 * rise
    if a < 0.075:
        b.pen(edge, 3.5, (-w, y), (0, -y, w, y))
        return
    top = y + 9 * rise - 7 * a
    bot = y + h + 7 * rise
    outline = contour(
        (-w, y),
        (-w * 0.72, top, w * 0.72, top, w, y),
        (w * 0.73, bot, -w * 0.73, bot, -w, y),
    ).close()
    b.fill(outline, gradient(-5, 28, edge, "691b32"))
    b.c.save()
    b.c.clipPath(outline, True)
    b.spot(0, y + 0.79 * h + 2 * rise, w * 0.59, h * 0.32, "f56270")
    b.spot(-w * 0.13, y + 0.7 * h + 3 * rise, w * 0.35, h * 0.145, "ff9b87")
    if pose.roundness < 0.48 and (a > 0.35 or rise > 0.6):
        b.fill(
            contour(
                (-w, y - 11),
                (w, y - 11),
                (w * 0.87, y + 2),
                (0, y + 3 + rise * 8, -w * 0.87, y + 2),
            ).close(),
            "fff4dc",
        )
    b.c.restore()
    b.fill(outline, None, edge, 2.2)


def features(
    b,
    pose,
    *,
    girl=False,
    elder=False,
    shade="923857",
    edge=INK,
    brow="66303b",
    freckles=False,
):
    """Paint the acting layer, turning the features around a convex face."""
    c = b.c
    turn = sin(pose.yaw)
    tilt = sin(pose.pitch)
    c.save()
    c.translate(64 * turn, 49 * tilt)
    c.scale(1 - 0.29 * turn**2, 1 - 0.18 * tilt**2)
    for sign in (-1, 1):
        far = max(0, sign * turn)
        x = sign * (35 - 5 * turn**2)
        y = -5 + sign * turn * tilt * 19
        c.save()
        c.translate(x, y)
        c.scale(sign * (1 - 0.28 * far), 1 - 0.075 * far)
        # Blush with a broad falloff below the lower eyelid.
        blush = sk.GradientShader.MakeRadial(
            (13, 20), 25, [color("72ff635b"), color("00ff665d")]
        )
        b.spot(13, 20, 25, 25, blush)
        if freckles:
            for u, v in ((6, 22), (14, 17), (20, 22), (11, 26)):
                b.spot(u, v, 1.4, 1.38, "a6b15442")
        elif not elder:
            for u in (6, 12, 18):
                b.pen("b5f26960", 2.3, (u - 1, 25), (u + 2.3, 17))
        else:
            b.pen("ad996560", 1.4, (18, 11), (24, 8))
            b.pen("ad996560", 1.2, (18, 14), (24, 16))
        # Mirror lashes and brows. Keep reflections facing the key light.
        eye(b, replace(pose, glance=pose.glance * sign), girl, elder, shade, edge, sign)
        c.translate(
            0,
            -35
            - pose.lift * 7
            + pose.blink * 1.5
            + pose.squint * 4
            + 1.8 * sign * pose.brow,
        )
        c.rotate(-pose.brow * 24)
        if elder:
            b.fill(
                contour(
                    (-19, 2),
                    (-12, -7, 1, -9, 21, -3),
                    (13, 5, 4, 0, -14, 6),
                    (-19, 6, -19, 2),
                ).close(),
                brow,
            )
        else:
            b.pen(brow, 5.8, (-14, 1), (-7, -3, 3, -5, 14, 0.5))
        c.restore()
    if elder:
        b.pen("a87c5256", 1.4, (-24, -52), (-5, -58, 9, -48, 24, -54))
    c.save()
    c.translate(4 * turn, 29 if elder else 27)
    mouth(b, pose, edge)
    c.restore()
    if elder:
        c.translate(3 * turn, 19 - 3 * pose.jaw)
        for s in (-1, 1):
            c.save()
            c.scale(s, 1)
            curl = contour(
                (-2, 6),
                (6, -9, 26, 11, 44, 8),
                (54, 7, 58, -3, 60, 1),
                (64, 21, 38, 27, 21, 22),
                (12, 19, 5, 14, -2, 6),
            ).close()
            b.fill(curl, gradient(1, 22, "fff6d9", "e2c9bd", "a48395"), edge, 2.6)
            b.pen("fffee4", 2.4, (6, 6), (15, 3, 29, 14, 43, 11))
            c.restore()
    c.restore()


# Starting points for a cast sheet. Animate numeric controls between beats.
EXPRESSIONS = {
    "attentive": Pose(lift=0.12),
    "amused": Pose(smile=0.83, squint=0.18),
    "laughing": Pose(laugh=1, smile=1, jaw=0.92, lift=0.4),
    "worried": Pose(brow=-0.88, smile=-0.8, look_down=0.6, squint=0.25),
    "suspicious": Pose(brow=0.53, glance=-0.86, squint=0.69, smile=-0.4),
    "surprised": Pose(lift=0.94, roundness=0.95, jaw=0.85),
    "defiant": Pose(brow=0.88, squint=0.47, smile=-0.69, lift=-0.35),
    "smug": Pose(brow=0.73, smile=0.9, squint=0.63, glance=0.71),
    "shy": Pose(look_down=0.86, glance=-0.65, smile=0.41, brow=-0.65),
    "calling": Pose(brow=0.54, lift=0.93, jaw=1, roundness=0.48),
    "relieved": Pose(blink=1, smile=0.93, brow=-0.37),
    "curious": Pose(lift=0.68, glance=0.92, look_down=-0.44, jaw=0.32, roundness=0.45),
}
