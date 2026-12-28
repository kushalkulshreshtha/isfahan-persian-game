"""The square's horse and carriage, and its pigeons.

Run:  blender --background --python tools/assets/carriage_kit.py
"""
import math, os, sys
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people
from kit_runner import run
from manifest import record
from meshkit import Shape
from people import assemble, ball, join, save, shade, slope, spin, surface, thin, tube, weights, write_moves

SCRIPT = "tools/assets/carriage_kit.py"
FRONT, BACK = 0.55, -0.55
HORSE = {
    "body": ((0, 1.15, -0.6), (0, 1.15, 0.5), None),
    "neck": ((0, 1.25, 0.60), (0, 1.75, 0.98), "body"),
    "head": ((0, 1.75, 0.98), (0, 1.48, 1.38), "neck"),
    "tail": ((0, 1.25, -0.80), (0, 0.65, -0.95), "body"),
}
for tag, s in (("L", 1), ("R", -1)):
    HORSE["fore_top." + tag] = ((0.15 * s, 1.0, FRONT), (0.13 * s, 0.55, FRONT + 0.02), "body")
    HORSE["fore_low." + tag] = ((0.13 * s, 0.55, FRONT + 0.02), (0.13 * s, 0.06, FRONT), "fore_top." + tag)
    HORSE["hind_top." + tag] = ((0.16 * s, 1.05, BACK), (0.14 * s, 0.58, BACK - 0.12), "body")
    HORSE["hind_low." + tag] = ((0.14 * s, 0.58, BACK - 0.12), (0.14 * s, 0.06, BACK - 0.06), "hind_top." + tag)


def horse_shape(x, y, z):
    ax = abs(x)
    d = tube(x, y, z, (0, 1.17, -0.52), (0, 1.12, 0.42), 0.29, 0.27)
    d = join(d, ball(x, y, z, (0, 1.20, -0.58), (0.27, 0.29, 0.30)), 0.1)
    d = join(d, ball(x, y, z, (0, 1.12, 0.52), (0.23, 0.29, 0.25)), 0.1)
    d = join(d, tube(x, y, z, (0, 1.22, 0.58), (0, 1.72, 0.95), 0.185, 0.105, 1.35), 0.10)
    d = join(d, tube(x, y, z, (0, 1.735, 0.97), (0, 1.49, 1.34), 0.098, 0.058, 1.1), 0.05)
    d = join(d, ball(x, y, z, (0, 1.46, 1.37), (0.055, 0.058, 0.062)), 0.03)
    d = join(d, tube(ax, y, z, (0.055, 1.80, 0.93), (0.068, 1.92, 0.94), 0.030, 0.008), 0.02)
    for hip, knee, foot, r in (((0.15, 0.98, FRONT), (0.13, 0.55, FRONT + 0.02), (0.13, 0.10, FRONT), 0.105),
                              ((0.15, 1.05, BACK), (0.14, 0.58, BACK - 0.12), (0.14, 0.10, BACK - 0.06), 0.150)):
        leg = join(tube(ax, y, z, hip, knee, r, 0.056), tube(ax, y, z, knee, foot, 0.050, 0.036), 0.03)
        leg = join(leg, tube(ax, y, z, foot, (foot[0], 0.03, foot[2] + 0.03), 0.040, 0.060), 0.02)
        d = join(d, leg, 0.06)
    return np.maximum(d, 0.004 - y)


def mane(x, y, z):
    d = tube(x, y, z, (0, 1.50, 0.62), (0, 1.86, 0.86), 0.06, 0.05, 1.6)
    return np.maximum(d, abs(x + 0.02) - 0.03 - 0.008 * np.sin(70 * y))


def tail(x, y, z):
    return join(tube(x, y, z, (0, 1.30, -0.84), (0, 1.00, -0.96), 0.04, 0.075), tube(x, y, z, (0, 1.00, -0.96), (0, 0.55, -0.94), 0.075, 0.03), 0.04) + 0.006 * np.sin(90 * x)


def harness(x, y, z):
    d = horse_shape(x, y, z) - 0.014
    collar = abs((z - 0.42) * 0.8 + (y - 1.15) * 0.6 * -1) - 0.045
    girth = abs(z - 0.18) - 0.035
    trace = np.maximum(abs(y - 1.10) - 0.022, abs(z + 0.1) - 0.60)
    bridle = np.maximum(np.minimum(abs(z - 1.22) - 0.012, abs(y - 1.80 + (z - 0.98) * 0.2) - 0.012), 1.0 - z)
    band = np.minimum(np.minimum(np.maximum(collar, 0.86 - y), girth), np.minimum(trace, bridle))
    return np.maximum(d, band)


def make_horse():
    people.BONES.clear()
    people.BONES.update(HORSE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    big = ((-0.45, 0.0, -1.15), (0.45, 2.0, 1.5))
    points, faces, normals, tints, total = [], [], [], [], 0
    for fn, budget, colour in ((horse_shape, 2300, "#6b4327"), (mane, 160, "#221711"), (tail, 160, "#221711"), (harness, 700, "#2a1c13")):
        p, f = thin(*surface(fn, *big, 0.011), budget)
        tint = np.repeat(shade(colour)[None], len(p), 0)
        if fn is horse_shape:
            tint = tint * np.interp(p[:, 1], [0.05, 0.12, 0.45, 0.8, 1.1], [0.35, 0.55, 0.62, 0.9, 1.0])[:, None]
            dark = np.exp(-((abs(p[:, 0]) - 0.082) ** 2 + (p[:, 1] - 1.70) ** 2 + (p[:, 2] - 1.07) ** 2) / 0.0006)
            tint = tint * (1 - 0.9 * dark[:, None])
        points.append(p); faces.append(f + total); normals.append(slope(fn, p)); tints.append(tint)
        total += len(p)
    points, faces, normals, tints = map(np.concatenate, (points, faces, normals, tints))
    thing = assemble("horse", points, faces, normals, tints, [2] * len(faces), weights(points, list(HORSE)))
    entry = save(thing, "horse")
    output = "assets/models/people/horse_moves.bin"
    clips = write_moves(output, HORSE, {"walk": (horse_walk, 1.2)})
    entry.update(type="animal", source=SCRIPT, moves="horse_moves")
    record([entry, {"id": "horse_moves", "type": "moves", "source": SCRIPT, "output": output, "bones": len(HORSE), "clips": clips}])


def horse_walk(t):
    """A walking horse moves its feet one at a time, in a four-beat rhythm."""
    pose, X = {}, (1, 0, 0)
    for name, shift in (("hind", 0.0), ("fore", 0.25)):
        for side, half in (("L", 0.0), ("R", 0.5)):
            p = 2 * math.pi * (t - shift - half)
            bend = max(0, math.sin(p)) ** 1.5
            pose["%s_top.%s" % (name, side)] = spin(X, 20 * math.cos(p) - (10 * bend if name == "fore" else -4 * bend))
            pose["%s_low.%s" % (name, side)] = spin(X, (42 if name == "fore" else 30) * bend)
    nod = 4 * math.pi * t
    pose["neck"] = spin(X, 4 * math.sin(nod))
    pose["head"] = spin(X, 3 * math.sin(nod + 0.6))
    pose["tail"] = spin((0, 0, 1), 8 * math.sin(2 * math.pi * t))
    return pose, (0, 0, 0)


def carriage():
    """An open four-wheeled carriage facing +Z, without its wheels."""
    s = Shape("carriage")
    side = [(-1.35, 0.62), (-1.45, 1.20), (-1.25, 1.45), (-1.12, 1.18), (-0.95, 0.98), (-0.40, 0.92), (-0.15, 0.62)]
    for x in (-0.62, 0.62):
        for i in range(1, len(side) - 1):
            tri = [(x, side[0][1], side[0][0]), (x, side[i][1], side[i][0]), (x, side[i + 1][1], side[i + 1][0])]
            s.face(tri if x < 0 else tri[::-1], "carriage_paint")
            s.face(tri[::-1] if x < 0 else tri, "carriage_paint")
        for (za, ya), (zb, yb) in zip(side[1:], side[2:]):
            s.face([(x - 0.03, ya, za), (x - 0.03, yb, zb), (x + 0.03, yb, zb), (x + 0.03, ya, za)], "brass")
    s.box((-0.62, 0.55, -1.42), (0.62, 0.64, 1.25), "carriage_paint")
    s.box((-0.60, 0.62, -1.05), (0.60, 0.82, -0.50), "leather")
    s.box((-0.60, 0.78, -1.28), (0.60, 1.36, -1.06), "leather")
    s.box((-0.62, 0.62, -1.42), (0.62, 1.38, -1.28), "carriage_paint")
    s.box((-0.55, 0.64, 0.68), (0.55, 1.12, 1.14), "carriage_paint")
    s.box((-0.55, 1.12, 0.66), (0.55, 1.22, 1.16), "leather")
    s.box((-0.55, 0.60, 1.22), (0.55, 0.66, 1.72), "wood")
    s.box((-0.55, 0.66, 1.66), (0.55, 1.05, 1.72), "carriage_paint")
    for z, y in ((0.95, 0.40), (-0.85, 0.50)):
        s.box((-0.72, y - 0.035, z - 0.035), (0.72, y + 0.035, z + 0.035), "iron")
        for x in (-0.45, 0.45):
            s.box((x - 0.03, y, z - 0.22), (x + 0.03, 0.56, z + 0.22), "iron")
    for x in (-0.42, 0.42):
        s.box((x - 0.03, 0.86, 1.6), (x + 0.03, 0.92, 3.7), "wood")
        s.box((x - 0.025, 0.5, 1.2), (x + 0.025, 0.9, 1.62), "wood")
    for x in (-0.66, 0.66):
        s.lathe([(0.0, 0), (0.05, 0.02), (0.075, 0.10), (0.075, 0.24), (0.04, 0.30), (0.0, 0.34)], (x, 1.02, 1.0), "lamp", 8)
    return s


def carriage_wheel():
    s, n = Shape("carriage_wheel"), 22
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        at = lambda r, t, x: (x, r * math.sin(t), r * math.cos(t))
        s.face([at(0.5, a, -0.03), at(0.5, b, -0.03), at(0.5, b, 0.03), at(0.5, a, 0.03)], "iron", None, True)
        s.face([at(0.43, a, 0.03), at(0.43, b, 0.03), at(0.43, b, -0.03), at(0.43, a, -0.03)], "wood", None, True)
        s.face([at(0.5, a, 0.03), at(0.5, b, 0.03), at(0.43, b, 0.03), at(0.43, a, 0.03)], "wood")
        s.face([at(0.43, a, -0.03), at(0.43, b, -0.03), at(0.5, b, -0.03), at(0.5, a, -0.03)], "wood")
    for k in range(12):
        t = 2 * math.pi * k / 12
        dy, dz = math.sin(t), math.cos(t)
        for x, order in ((0.012, 1), (-0.012, -1)):
            quad = [(x, dy * 0.06 - dz * 0.016, dz * 0.06 + dy * 0.016), (x, dy * 0.06 + dz * 0.016, dz * 0.06 - dy * 0.016),
                    (x, dy * 0.44 + dz * 0.012, dz * 0.44 - dy * 0.012), (x, dy * 0.44 - dz * 0.012, dz * 0.44 + dy * 0.012)]
            s.face(quad[::order], "wood")
    for x0, x1 in ((-0.08, 0.08),):
        for k in range(10):
            a, b = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
            p = lambda t, x: (x, 0.07 * math.sin(t), 0.07 * math.cos(t))
            s.face([p(a, x0), p(b, x0), p(b, x1), p(a, x1)], "brass", None, True)
            s.face([p(a, x1), p(b, x1), (x1, 0, 0)], "brass")
            s.face([p(b, x0), p(a, x0), (x0, 0, 0)], "brass")
    return s


def pigeon():
    s = Shape("pigeon")

    def blob(centre, radii, material, rings=5, sides=8):
        for i in range(rings):
            a0, a1 = math.pi * i / rings, math.pi * (i + 1) / rings
            for k in range(sides):
                b0, b1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
                q = [tuple(c + r * v for c, r, v in zip(centre, radii, (math.sin(a) * math.sin(b), math.cos(a), math.sin(a) * math.cos(b)))) for a, b in ((a1, b0), (a1, b1), (a0, b1), (a0, b0))]
                s.face(q[:3] if i == 0 and False else q, material, None, True)
    blob((0, 0.115, 0), (0.055, 0.058, 0.105), "pigeon")
    blob((0, 0.185, 0.085), (0.032, 0.045, 0.036), "pigeon_neck")
    blob((0, 0.225, 0.100), (0.026, 0.026, 0.031), "pigeon")
    for y, order in ((0.118, 1), (0.112, -1)):
        s.face([(-0.028, y, -0.08), (0.028, y, -0.08), (0.036, y - 0.02, -0.19), (-0.036, y - 0.02, -0.19)][::order], "pigeon_neck")
    s.box((-0.006, 0.216, 0.128), (0.006, 0.226, 0.150), "iron")
    for x in (-0.022, 0.022):
        s.box((x - 0.004, 0.0, -0.004), (x + 0.004, 0.065, 0.004), "tail_light")
    return s


if __name__ == "__main__":
    make_horse()
    run(SCRIPT, [("carriage", carriage, 0.0, []), ("carriage_wheel", carriage_wheel, 0.5, []), ("pigeon", pigeon, 0.0, [])], no_bake=("pigeon",), size=256)
