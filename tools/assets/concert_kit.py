"""Models the concert courtyard: backdrop, stage, seats, booth, instruments.

Instruments are modelled exactly where a seated player holds them, in the same
axes as tools/assets/people.py: x to the player's left, z forwards.

Run:  blender --background --python tools/assets/concert_kit.py
"""
import math, os, sys
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bazaar_kit import roll
from kit_runner import run
from landmarks import gateway
from meshkit import Shape

SCRIPT = "tools/assets/concert_kit.py"


def concert_backdrop():
    """A shallow tiled porch behind the stage, which also throws sound forward."""
    s = Shape("concert_backdrop")
    gateway(s, 0, 0, 20, 12, 5.2, 4.6, 3.2, door=False, back=4)
    return s


def stage():
    s = Shape("stage")
    s.box((-8, 0.94, -4), (8, 1.0, 4), "wood", "b")
    s.box((-7.95, 0, -3.95), (7.95, 0.94, 3.95), "tile_star", "btk")
    s.box((-8, 0.86, 3.9), (8, 0.96, 4.06), "wood")
    for side in (-1, 1):
        for i in range(3):
            a, b = sorted((side * 6.0, side * 7.4))
            s.box((a, 0, 4.0 + 0.3 * (2 - i)), (b, 0.25 * (i + 1), 4.3 + 0.3 * (2 - i)), "stone", "bk")
    # Footlights along the front edge.
    for i in range(15):
        s.lathe([(0.0, 0.0), (0.05, 0.01), (0.05, 0.06), (0.0, 0.09)], (-6.3 + i * 0.9, 1.0, 3.86), "bulb", 8)
    return s


def concert_chair():
    s = Shape("concert_chair")
    s.box((-0.22, 0.41, -0.21), (0.22, 0.46, 0.21), "cloth_red")
    s.box((-0.22, 0.52, -0.25), (0.22, 0.92, -0.21), "cloth_red")
    for x in (-0.235, 0.235):
        s.box((x - 0.013, 0, -0.25), (x + 0.013, 0.94, -0.224), "iron", "b")
        s.box((x - 0.013, 0, 0.185), (x + 0.013, 0.42, 0.21), "iron", "b")
        s.box((x - 0.013, 0.39, -0.23), (x + 0.013, 0.415, 0.2), "iron", "kf")
    return s


def ticket_booth():
    """Front at +Z, with an open window where the seller stands."""
    s = Shape("ticket_booth")
    s.box((-1.5, 0, -1.0), (1.5, 1.0, 1.0), "tile_vine", "bt")
    s.box((-1.58, 1.0, 0.9), (1.58, 1.07, 1.22), "wood")
    s.box((-1.5, 1.0, -1.0), (1.5, 2.6, -0.94), "wood", "b")
    for x in (-1.5, 1.40):
        s.box((x, 1.0, -1.0), (x + 0.10, 2.6, 1.0), "wood", "b")
    for x in (-0.85, 0.79):
        s.box((x, 1.07, 0.94), (x + 0.06, 2.3, 1.0), "wood", "tb")
    s.box((-1.5, 2.3, 0.90), (1.5, 2.6, 1.02), "wood")
    s.box((-1.75, 2.6, -1.2), (1.75, 2.72, 1.4), "wood")
    for i in range(14):
        x0, x1 = -1.75 + i * 0.25, -1.5 + i * 0.25
        s.face([(x0, 2.36, 1.41), (x1, 2.36, 1.41), (x1, 2.72, 1.41), (x0, 2.72, 1.41)], "cloth_red" if i % 2 else "cloth_cream")
    s.lathe([(0.0, 2.30), (0.08, 2.34), (0.10, 2.42), (0.05, 2.52), (0.0, 2.6)], (0, 0, 0.2), "bulb", 10)
    return s


def light_string():
    """A sagging cable 35 m long with 24 bulbs. Origin: the middle, 7 m up."""
    s = Shape("light_string")
    at = lambda t: (-17.5 + 35 * t, -5.6 * t * (1 - t), 0.0)
    for i in range(24):
        a, b = at(i / 24), at((i + 1) / 24)
        s.face([(a[0], a[1] - 0.012, 0), (b[0], b[1] - 0.012, 0), (b[0], b[1] + 0.012, 0), (a[0], a[1] + 0.012, 0)], "iron")
        s.face([(b[0], b[1] - 0.012, 0), (a[0], a[1] - 0.012, 0), (a[0], a[1] + 0.012, 0), (b[0], b[1] + 0.012, 0)], "iron")
        x, y, _ = at((i + 0.5) / 24)
        s.lathe([(0.0, -0.20), (0.055, -0.16), (0.06, -0.11), (0.025, -0.05), (0.02, 0.0)], (x, y, 0), "bulb", 7)
    return s


def santur():
    """A shallow walnut box strung with steel wires, on a stand, played with two
    light hammers."""
    s = Shape("santur")
    y0, y1, z0, z1, wide, narrow = 0.70, 0.765, 0.30, 0.62, 0.46, 0.20
    top = [(-wide, y1, z0), (wide, y1, z0), (narrow, y1, z1), (-narrow, y1, z1)]
    low = [(x, y0, z) for x, _, z in top]
    s.face(top[::-1], "wood")
    for i in range(4):
        j = (i + 1) % 4
        s.face([low[j], low[i], top[i], top[j]][::-1], "wood")
    for i in range(18):                                     # Strings
        z = z0 + 0.02 + i * 0.0165
        half = wide + (narrow - wide) * (z - z0) / (z1 - z0) - 0.03
        s.face([(-half, y1 + 0.012, z + 0.0012), (half, y1 + 0.012, z + 0.0012), (half, y1 + 0.012, z - 0.0012), (-half, y1 + 0.012, z - 0.0012)], "steel")
    for i in range(9):                                      # Two rows of bridges
        z = z0 + 0.03 + i * 0.031
        for x in (-0.13 + i * 0.006, 0.13 - i * 0.006):
            s.box((x - 0.006, y1, z - 0.006), (x + 0.006, y1 + 0.014, z + 0.006), "sweet_brown", "b")
    for x in (-0.33, 0.33):
        s.box((x - 0.02, 0, z0 + 0.02), (x + 0.02, y0, z0 + 0.06), "wood", "tb")
        s.box((x * 0.5 - 0.02, 0, z1 - 0.07), (x * 0.5 + 0.02, y0, z1 - 0.03), "wood", "tb")
    return s


def tar():
    """A long-necked lute. Its body is two joined bowls, like a figure eight,
    covered with thin skin."""
    s = Shape("tar")
    start = len(s.points)

    def bowl(cx, rx, ry, depth):
        n, rings = 14, 4
        for i in range(rings):
            a0, a1 = math.pi / 2 * i / rings, math.pi / 2 * (i + 1) / rings
            for k in range(n):
                b0, b1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                p = lambda a, b: (cx + rx * math.cos(a) * math.cos(b), ry * math.cos(a) * math.sin(b), -depth * math.sin(a))
                q = [p(a1, b0), p(a1, b1), p(a0, b1), p(a0, b0)]
                s.face(q[1:] if i == rings - 1 else q, "sweet_brown", None, True)
        s.face([(cx + rx * math.cos(2 * math.pi * k / n), ry * math.sin(2 * math.pi * k / n), 0.0) for k in range(n)], "skin_drum")
    bowl(-0.11, 0.125, 0.115, 0.15)
    bowl(0.065, 0.085, 0.085, 0.12)
    s.box((0.13, -0.017, -0.028), (0.66, 0.017, 0.006), "wood")
    s.box((0.66, -0.026, -0.045), (0.82, 0.026, 0.0), "wood")
    for i in range(6):
        x, side = 0.685 + (i // 2) * 0.045, 1 if i % 2 else -1
        a, b = sorted((side * 0.026, side * 0.075))
        s.box((x - 0.007, a, -0.03), (x + 0.007, b, -0.016), "sweet_brown")
    for i in range(6):
        y = -0.0125 + i * 0.005
        s.box((-0.15, y - 0.0007, 0.010), (0.68, y + 0.0007, 0.0115), "steel", "kb")
    s.box((-0.155, -0.025, 0.0), (-0.148, 0.025, 0.012), "sweet_white")
    # Neck out to the player's left and slightly up, face outwards.
    s.turned(start, Matrix.Translation((-0.06, 0.80, 0.235)) @ Matrix.Rotation(math.radians(14), 4, "Z"))
    return s


def tombak():
    """A goblet drum, lying across the lap with its skin to the player's right."""
    s = Shape("tombak")
    start = len(s.points)
    s.lathe([(0.0, 0.43), (0.135, 0.43)][::-1], (0, 0, 0), "skin_drum", 18)
    s.lathe([(0.10, 0.0), (0.075, 0.05), (0.055, 0.12), (0.06, 0.18), (0.11, 0.25), (0.14, 0.33), (0.14, 0.40), (0.137, 0.43)], (0, 0, 0), "sweet_brown", 18)
    s.lathe([(0.142, 0.385), (0.147, 0.395), (0.142, 0.405)], (0, 0, 0), "wood", 18)
    s.turned(start, Matrix.Translation((0.20, 0.70, 0.17)) @ Matrix.Rotation(math.radians(82), 4, "Z"))
    return s


def musician_seat():
    s = Shape("musician_seat")
    s.box((-0.30, 0.0, -0.24), (0.30, 0.41, 0.20), "wood", "b")
    s.box((-0.30, 0.41, -0.24), (0.30, 0.46, 0.20), "cloth_teal", "b")
    return s


if __name__ == "__main__":
    parts = [concert_backdrop, stage, concert_chair, ticket_booth, light_string, santur, tar, tombak, musician_seat]
    run(SCRIPT, [(f.__name__, f, 0.0, []) for f in parts], no_bake=("light_string", "santur", "tar", "tombak"), size=512)
