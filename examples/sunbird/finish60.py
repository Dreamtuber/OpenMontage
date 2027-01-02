import json
import math
import os
import sys

import cv2 as cv
import numpy as np
import OpenEXR

cv.setNumThreads(3)
W, H = 1280, 720
Y, X = np.mgrid[:H, :W].astype("float32")
with open("frames60/points.json") as points:
    pt = json.load(points)
vignette = (1 - 0.083 * ((X - 640) ** 2 + (Y - 350) ** 2) / 535000)[:, :, None]


def blur(a, r):
    if r > 3:
        return cv.resize(
            cv.GaussianBlur(
                cv.resize(a, (640, 360), interpolation=cv.INTER_AREA), (0, 0), r / 2
            ),
            (W, H),
        )
    return cv.GaussianBlur(a, (0, 0), r)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def finish(j):
    i = 1 + (j - 1) * 0.5
    exr = OpenEXR.File(f"frames60/f{j:04d}.exr")
    ch = {
        k.split(".")[-1] if "Vector" in k else k.split(".")[1]: v.pixels.astype(
            np.float32
        )
        for p in exr.parts
        for k, v in p.channels.items()
    }
    a = ch["Combined"][:, :, :3].copy()
    z = ch["Depth"]
    # Background only, use normalized blur to keep line ink from bleeding into the bokeh
    if i < 55 or i >= 186:
        d = (1.8 + 0.028 * i + 10 * smooth(14, 57, i)) if i < 55 else 3.25
        amount = 1 - smooth(20, 55, i) if i < 55 else 0.97
        far = smooth(d + 0.41, d + 1.8, z)
        radius = 5.9 if i <= 55 else 4.4
        mask = blur(far, 1.15)[:, :, None]
        soft = blur(a * far[:, :, None], radius) / np.maximum(
            0.02, blur(far, radius)[:, :, None]
        )
        a += (soft - a) * (mask * amount)
    else:
        far = smooth(17, 45, z)[:, :, None]
        a += (blur(a, 1.4) - a) * far * 0.85
    # The two temporal vector halves agree except on cuts, where one side is invalid
    x, y = ch["X"], ch["Y"]
    if i == 186 or i == 1:
        x, y = ch["Z"], ch["W"]
    shutter = float(0.45 + 0.38 * smooth(63, 74, i) * (1 - smooth(82, 91, i)))
    limit = 95.0 if 65 <= i <= 90 else 48.0
    dx = blur(np.clip(x * shutter, -limit, limit), 0.85)
    dy = blur(np.clip(-y * shutter, -limit, limit), 0.85)
    if 65 <= i <= 90 or 152 <= i <= 185:
        # Smooth velocity transitions at occlusion boundaries
        dx = blur(dx, 2.8)
        dy = blur(dy, 2.8)
    n = 23 if 65 <= i <= 90 else (11 if i >= 100 else 7)
    acc = np.zeros_like(a)
    for q in np.linspace(-0.5, 0.5, n, dtype="float32"):
        acc += cv.remap(
            a, X + q * dx, Y + q * dy, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
        )
    a = acc / n
    for start, end, slot, size in [
        (22, 36, 0, 49),
        (153, 170, 1, 55),
        (216, 232, 2, 41),
    ]:
        if start < i < end:
            u = (i - start) / (end - start)
            cx, cy = pt[j - 1][slot]
            theta = u * 1.86 - 0.6
            x = (X - cx) * math.cos(theta) - (Y - cy) * math.sin(theta)
            y = (Y - cy) * math.cos(theta) + (X - cx) * math.sin(theta)
            r = math.sin(u * math.pi) * size
            star = np.maximum(0, 1 - (np.sqrt(abs(x) / r) + np.sqrt(abs(y) / r)) ** 2)
            light = np.exp(-(x * x + y * y) / (r * r * 0.24)) * 0.62
            a += (star * 7 + light)[:, :, None] * np.array([1, 0.86, 0.52], np.float32)
    a += blur(np.clip(a - 0.66, 0, 1.1), 9) * 0.18
    a = blur(a, 0.545) * vignette
    a = a * np.array([1.022, 0.98, 1.006], np.float32) + np.array(
        [0.003, 0.0006, 0.004], np.float32
    )
    a = np.power(np.clip(a, 0, 1), 1 / 2.2)
    rgb = np.clip(
        a * 255 + np.random.default_rng(j).normal(0, 1.06, (H, W, 1)).astype("float32"),
        0,
        255,
    ).astype("uint8")
    if not cv.imwrite(
        f"finished60/f{j:04d}.png", rgb[:, :, ::-1], [cv.IMWRITE_PNG_COMPRESSION, 1]
    ):
        raise OSError(f"Could not write frame {j}")
    print(j, flush=True)


os.makedirs("finished60", exist_ok=True)
if __name__ == "__main__":
    for i in range(int(sys.argv[1]), 1 + int(sys.argv[2])):
        finish(i)
