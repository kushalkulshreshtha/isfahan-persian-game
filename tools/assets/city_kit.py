"""Models the streets of the taxi ride and the mud-brick ruins on the hill.

Run:  blender --background --python tools/assets/city_kit.py
"""
import math, os, random, sys
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_runner import run
from meshkit import Shape, persian_arch

SCRIPT = "tools/assets/city_kit.py"
FLOOR = 3.2


def house(name, wall, trim, floors, width, balconies):
    """An ordinary city building, front at +Z, with shops at street level."""
    s = Shape(name)
    w, deep, top = width / 2, 9.0, 3.6 + FLOOR * floors
    s.box((-w, 0, -deep), (w, top, 0), wall, "b")
    s.box((-w - 0.1, top, -deep), (w + 0.1, top + 0.55, 0.15), trim, "b")
    s.box((-w, 3.25, 0), (w, 3.6, 0.25), trim, "k")
    bays = 3
    step = width / bays
    for i in range(bays):
        x = -w + step * (i + 0.5)
        if (i + floors) % 3 == 0:                                   # A front door,
            s.box((x - 0.6, 0, 0), (x + 0.6, 2.4, 0.06), "wood", "kb")
            s.box((x - 0.5, 2.45, 0), (x + 0.5, 2.95, 0.05), "glass", "k")
        elif (i + floors) % 3 == 1:                                 # a shop window,
            s.box((x - 1.35, 0.5, 0), (x + 1.35, 2.9, 0.05), "glass_lit", "k")
            s.box((x - 1.45, 0, 0), (x + 1.45, 0.5, 0.14), "stone", "kb")
        else:                                                       # or a shutter.
            s.box((x - 1.35, 0, 0), (x + 1.35, 2.9, 0.06), "shutter", "kb")
        for f in range(floors):
            y = 3.6 + FLOOR * f
            balcony = balconies and i == 1
            low, half = (0.1, 1.2) if balcony else (0.95, 0.75)
            s.box((x - half - 0.1, y + low - 0.1, 0), (x + half + 0.1, y + 2.5, 0.10), trim, "k")
            s.box((x - half, y + low, 0.10), (x + half, y + 2.4, 0.13), "glass", "k")
            s.box((x - 0.03, y + low, 0.13), (x + 0.03, y + 2.4, 0.16), trim, "ktb")
            if balcony:
                s.box((x - 1.5, y - 0.15, 0), (x + 1.5, y, 1.1), trim, "k")
                s.box((x - 1.5, y + 0.95, 1.04), (x + 1.5, y + 1.0, 1.1), "iron")
                for k in range(11):
                    a = x - 1.48 + k * 0.29
                    s.box((a, y, 1.05), (a + 0.03, y + 0.95, 1.08), "iron", "tbk")
                for a in (x - 1.5, x + 1.44):
                    s.box((a, y + 0.95, 0), (a + 0.05, y + 1.0, 1.05), "iron", "kf")
    # A water tank and a stair hut, as on most flat roofs.
    s.box((-w + 1, top + 0.5, -6), (-w + 3.6, top + 2.6, -3), wall, "b")
    s.lathe([(0.7, 0), (0.7, 1.3), (0.0, 1.45)], (w - 1.8, top + 0.5, -4), "steel", 10)
    return s


def broken_top(s, x0, x1, y, z0, z1, rng):
    """Uneven courses left standing along the top of a wall."""
    x = x0
    while x < x1 - 0.05:
        wide = min(rng.uniform(0.35, 0.8), x1 - x)
        if rng.random() < 0.75:
            s.box((x, y, z0), (x + wide, y + rng.uniform(0.12, 0.55), z1), "adobe", "b")
        x += wide


def fire_temple():
    """A small eight-sided building of mud brick with an arch in every side
    and no roof left. An impression of the ruin, not a copy of it."""
    s, rng = Shape("fire_temple"), random.Random(8)
    outer, inner = 3.4, 2.65
    turn = math.tan(math.pi / 8)
    curve = persian_arch(0.62, 1.55, 5)
    for i in range(8):
        high = [4.3, 3.9, 4.4, 3.5, 3.1, 3.6, 4.2, 4.5][i]
        wo, wi = outer * turn, inner * turn
        thick = outer - inner
        start = len(s.points)
        s.wall_with_arch(-wo, wo, 0, high, 0, curve, "adobe")
        s.sweep(curve, 0, -thick, "adobe")
        s.face([(-wo, high, 0), (wo, high, 0), (wi, high, -thick), (-wi, high, -thick)], "adobe")
        s.face([(wo, 0, 0), (wi, 0, -thick), (wi, high, -thick), (wo, high, 0)], "adobe")
        s.face([(-wi, 0, -thick), (-wo, 0, 0), (-wo, high, 0), (-wi, high, -thick)], "adobe")
        broken_top(s, -wi, wi, high, -thick + 0.02, -0.02, rng)
        s.turned(start, Matrix.Rotation(i * math.pi / 4, 4, "Y") @ Matrix.Translation((0, 0, outer)))
        start = len(s.points)
        s.wall_with_arch(-wi, wi, 0, high, 0, curve, "adobe")
        s.turned(start, Matrix.Rotation(i * math.pi / 4, 4, "Y") @ Matrix.Translation((0, 0, inner)) @ Matrix.Rotation(math.pi, 4, "Y"))
    return s


def ruin_wall(name, seed, length, high, low):
    """A stretch of worn wall that crumbles away towards one end."""
    s, rng = Shape(name), random.Random(seed)
    pieces = int(length / 0.7)
    for i in range(pieces):
        x = -length / 2 + i * length / pieces
        y = high + (low - high) * (i / (pieces - 1)) ** 1.4 + rng.uniform(-0.25, 0.25)
        bulge = rng.uniform(-0.05, 0.05)
        s.box((x, -0.6, -0.45 + bulge), (x + length / pieces, max(y, 0.3), 0.45 + bulge), "adobe", "b")
    return s


def rock(name, seed):
    s, rng = Shape(name), random.Random(seed)
    rings, sides = 6, 9
    size = [(rng.uniform(0.75, 1.1), rng.uniform(0.5, 0.8), rng.uniform(0.75, 1.1))][0]
    grid = []
    for i in range(rings + 1):
        up = math.pi * i / rings
        bumps = [rng.uniform(0.78, 1.12) for _ in range(sides)] if 0 < i < rings else [1.0] * sides
        grid.append([(size[0] * b * math.sin(up) * math.sin(2 * math.pi * k / sides), -size[1] * b * math.cos(up) + 0.15,
                      size[2] * b * math.sin(up) * math.cos(2 * math.pi * k / sides)) for k, b in enumerate(bumps)])
    for i in range(rings):
        for k in range(sides):
            a, b, c, d = grid[i][k], grid[i][(k + 1) % sides], grid[i + 1][(k + 1) % sides], grid[i + 1][k]
            if i > 0:
                s.face([a, b, c], "rock")
            if i < rings - 1:
                s.face([a, c, d], "rock")
    return s


if __name__ == "__main__":
    parts = [("house_1", lambda: house("house_1", "brick", "stone", 2, 10.0, True)),
             ("house_2", lambda: house("house_2", "plaster", "brick", 3, 11.0, False)),
             ("house_3", lambda: house("house_3", "stone", "plaster", 3, 10.0, True)),
             ("fire_temple", fire_temple),
             ("ruin_wall_1", lambda: ruin_wall("ruin_wall_1", 3, 7.0, 2.6, 0.5)),
             ("ruin_wall_2", lambda: ruin_wall("ruin_wall_2", 5, 5.0, 1.5, 0.6)),
             ("rock_1", lambda: rock("rock_1", 1)), ("rock_2", lambda: rock("rock_2", 2))]
    run(SCRIPT, [(n, f, 0.0, []) for n, f in parts], no_bake=("rock_1", "rock_2"), size=256)
