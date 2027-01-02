"""Frame-driven controls for 2D actors on a perspective Blender stage.

Coordinates are in the artist's drawing plane unless explicitly in camera space.
One phase unit is a full stride, with the left foot planted at phase zero.
"""

from math import floor, hypot, isfinite, sqrt


def ease(value: float) -> float:
    x = max(0.0, min(1.0, value))
    return x * x * (3 - 2 * x)


def follow(time: float, start: float, duration: float, lag: float = 0.0) -> float:
    """One intentional turn. Re-evaluate with separate eye, head and chest lags."""
    if duration <= 0:
        raise ValueError("duration must be positive")
    return ease((time - start - lag) / duration)


def joint(root, target, upper, lower, bend):
    """Solve a two-link limb. Return the joint and the reachable tip.

    Choose a stable bend sign per limb. Never move a held prop to compensate
    for a bad reach. Check the returned tip and move the root if needed.
    """
    x, y = root
    dx, dy = target[0] - x, target[1] - y
    if min(upper, lower) <= 0 or bend not in (-1, 1):
        raise ValueError("positive lengths and a bend sign of -1 or 1 required")
    distance = hypot(dx, dy)
    ux, uy = (dx / distance, dy / distance) if distance else (0.0, 1.0)
    length = min(upper + lower, max(abs(upper - lower), distance))
    if length == 0:
        return (x - bend * upper, y), (x, y)
    along = (upper**2 - lower**2 + length**2) / (2 * length)
    across = bend * sqrt(max(0.0, upper**2 - along**2))
    elbow = x + ux * along - uy * across, y + uy * along + ux * across
    return elbow, (x + length * ux, y + length * uy)


def step(phase, stride, lift, side):
    """Return horizontal offset and upward lift for one foot.

    Drive phase by distance travelled / stride. Adding the root translation
    cancels the local retreat during stance, including variable-speed moves.
    The swing foot advances in world space with zero speed at contact.
    """
    if side not in (-1, 1) or stride <= 0 or lift < 0:
        raise ValueError("invalid side, stride or lift")
    p = phase + (0.5 if side == 1 else 0)
    p -= floor(p)
    swing = max(0.0, 2 * p - 1)
    return stride * (0.25 - p + ease(swing)), lift * (4 * swing * (1 - swing)) ** 2


def project(record, name, point, width, height):
    """Project a local point from a render_stage poses.jsonl record.

    The pixel origin is the top left. Return None outside the camera depth
    range. Keep offscreen XY coordinates for actors crossing frame edges.
    """

    def apply(matrix, vector):
        return tuple(
            sum(a * b for a, b in zip(row, vector, strict=True)) for row in matrix
        )

    view = apply(record["camera_space"][name], (*point, 1.0))
    x, y, z, w = apply(record["projection"], view)
    if not all(map(isfinite, (x, y, z, w))) or w <= 0 or abs(z) > w:
        return None
    return ((1 + x / w) * width / 2, (1 - y / w) * height / 2, -view[2])
