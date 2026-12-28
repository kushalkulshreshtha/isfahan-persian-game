"""Draws the game's icon: a turquoise dome at golden hour, seen through a pointed arch.
  blender --background --python tools/assets/icon.py
Everything is drawn from distances (how far is this pixel from the edge of the
shape?), which gives smooth edges at any size.
"""
import json, os, sys
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manifest import record

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "assets", "icon")
PALETTE = json.load(open(os.path.join(ROOT, "assets", "palette.json")))
N = 1024                                     # Drawn large, then shrunk


def colour(name):
    h = PALETTE[name].lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


# x runs -1 to 1 left to right, y runs -1 to 1 bottom to top
x, y = np.meshgrid((np.arange(N) + 0.5) / N * 2 - 1, 1 - (np.arange(N) + 0.5) / N * 2)


def paint(img, inside, col):
    """inside: positive inside the shape, in the same units as x and y."""
    a = np.clip(inside * N / 2 + 0.5, 0, 1)[..., None]
    return img * (1 - a) + np.asarray(col) * a


def arch(half, foot, spring):
    """A pointed Persian arch: straight sides, then two circles that meet in a point."""
    r = half * 1.55
    top = r - np.hypot(np.abs(x) + (r - half), y - spring)
    sides = np.minimum(half - np.abs(x), y - foot)
    return np.where(y > spring, top, sides)


def dome(cx, base, r):
    """An onion dome: how wide it is at each height, from base to tip."""
    t = np.clip((y - base) / (r * 1.75), 0, 1)
    width = r * (0.90 + 0.45 * t) * np.sqrt(np.clip(1 - t ** 2.1, 0, 1)) * (1 - 0.18 * t ** 3)
    return np.minimum(np.minimum(width - np.abs(x - cx), y - base), base + r * 1.75 - y)


def picture():
    sky = np.clip((y + 0.5) / 1.3, 0, 1)[..., None]
    img = colour("saffron") * 1.12 * (1 - sky) + np.array([0.98, 0.86, 0.66]) * sky
    img = paint(img, 0.25 - np.hypot(x - 0.27, y - 0.33), [1.0, 0.95, 0.80])             # The sun
    for side in (-1, 1):                                                                 # Two minarets
        img = paint(img, np.minimum(0.045 - np.abs(x - side * 0.47), 0.20 - y), colour("turquoise") * 0.8)
        img = paint(img, np.minimum(0.065 - np.abs(x - side * 0.47), 0.03 - np.abs(y - 0.12)), colour("cream"))
    img = paint(img, dome(0, -0.30, 0.34), colour("turquoise") * 1.15)
    shade = np.minimum(dome(0, -0.30, 0.34), -x - 0.07 - 0.10 * (y + 0.2))
    img = paint(img, shade, colour("turquoise") * 0.85)                                  # Its side away from the sun
    img = paint(img, np.minimum(0.012 - np.abs(x), np.minimum(y - 0.28, 0.42 - y)), colour("brass"))
    img = paint(img, np.minimum(0.295 - np.abs(x), 0.085 - np.abs(y + 0.38)), colour("lapis"))
    for k in range(-3, 4):                                                               # Tiles round the drum
        img = paint(img, 0.030 - (np.abs(x - k * 0.084) + np.abs(y + 0.38)), colour("saffron"))
    img = paint(img, -0.46 - y, colour("sandstone"))
    img = paint(img, np.minimum(0.20 - 0.35 * (y + 0.52) - np.abs(x), -0.52 - y), colour("water"))    # The long pool
    return img


def frame(img, half, foot, spring):
    """The wall round the arch: lapis tiles with a saffron and cream edge."""
    hole = arch(half, foot, spring)
    wall = np.ones((N, N, 3)) * colour("lapis")
    cell = 0.25                                                                          # Eight-pointed stars
    u, v = (x + cell / 2) % cell - cell / 2, (y + cell / 2) % cell - cell / 2
    star = np.maximum(0.052 - np.maximum(np.abs(u), np.abs(v)), 0.073 - (np.abs(u) + np.abs(v)))
    wall = paint(wall, star, colour("lapis") * 1.0 + 0.10)
    wall = paint(wall, hole + 0.085, colour("saffron"))
    wall = paint(wall, hole + 0.045, colour("cream"))
    return paint(wall, hole, [0, 0, 0]) * (1 - np.clip(hole * N / 2 + 0.5, 0, 1))[..., None] + img * np.clip(hole * N / 2 + 0.5, 0, 1)[..., None]


def save(name, rgb, size, alpha=None):
    step = N // size if N % size == 0 else 0
    a = np.ones((N, N)) if alpha is None else alpha
    full = np.dstack([np.clip(rgb, 0, 1), a])
    if step:
        full = full.reshape(size, step, size, step, 4).mean((1, 3))
    else:                                                                                # Sizes that don't divide evenly
        at = ((np.arange(size) + 0.5) * N / size).astype(int)
        full = sum(full[np.ix_(np.clip(at + i, 0, N - 1), np.clip(at + j, 0, N - 1))] for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
    image = bpy.data.images.new(name, size, size, alpha=True)
    image.pixels = np.flipud(full).astype(np.float32).ravel()
    image.filepath_raw, image.file_format = os.path.join(OUT, name + ".png"), "PNG"
    image.save()


os.makedirs(OUT, exist_ok=True)
whole = frame(picture(), 0.60, -0.82, -0.06)
corner = np.hypot(np.maximum(np.abs(x) - 0.62, 0), np.maximum(np.abs(y) - 0.62, 0))
save("icon", whole, 512, np.clip((0.38 - corner) * N / 2 + 0.5, 0, 1))                   # Rounded corners
save("android_192", whole, 192)
# Android cuts its icons to a circle or a rounded square, so the picture sits in the middle two thirds.
x, y = x / 0.72, y / 0.72
small = frame(picture(), 0.60, -0.82, -0.06)
save("android_front_432", small, 432)
save("android_back_432", np.ones((N, N, 3)) * colour("lapis"), 432)
record([{"id": "icon", "type": "icon", "source": "tools/assets/icon.py", "output": "assets/icon/icon.png"}])
print("texture: icon")
