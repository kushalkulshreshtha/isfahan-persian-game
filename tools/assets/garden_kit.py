"""Models the square's gardens and street furniture. Origins are on the ground.

Run:  blender --background --python tools/assets/garden_kit.py
"""
import math, os, random, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_runner import run
from meshkit import Shape

SCRIPT = "tools/assets/garden_kit.py"


def card(s, centre, out, size, material, pick, tall=1.0):
    """One flat leafy picture, facing roughly `out`, turned at random."""
    side = out.cross(Vector((0, 1, 0)))
    side = side.normalized() if side.length > 0.01 else Vector((1, 0, 0))
    up = side.cross(out).normalized()
    turn = pick.uniform(0, 6.28)
    a, b = side * math.cos(turn) + up * math.sin(turn), up * math.cos(turn) - side * math.sin(turn)
    c = [centre - a * size - b * size * tall, centre + a * size - b * size * tall, centre + a * size + b * size * tall, centre - a * size + b * size * tall]
    if (c[1] - c[0]).cross(c[2] - c[0]).dot(out) < 0:
        c = c[::-1]
    s.face(c, material, [(0, 0), (1, 0), (1, 1), (0, 1)])


def limb(s, start, end, r0, r1, sides=6, bend=None):
    """A tapering branch made of a few straight pieces."""
    start, end = Vector(start), Vector(end)
    middle = (start + end) / 2 + Vector(bend or (0, 0, 0))
    path, previous = [], None
    for i in range(5):
        t = i / 4
        path.append((start * (1 - t) ** 2 + middle * 2 * t * (1 - t) + end * t * t, r0 + (r1 - r0) * t))
    direction = (end - start).normalized()
    side = direction.cross(Vector((0.3, 0.2, 1))).normalized()
    other = direction.cross(side)
    travelled = 0.0
    for (p0, a0), (p1, a1) in zip(path, path[1:]):
        step = (p1 - p0).length
        for k in range(sides):
            u0, u1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
            d0, d1 = side * math.cos(u0) + other * math.sin(u0), side * math.cos(u1) + other * math.sin(u1)
            quad = [p0 + d0 * a0, p0 + d1 * a0, p1 + d1 * a1, p1 + d0 * a1]
            if (quad[1] - quad[0]).cross(quad[2] - quad[0]).dot(d0 + d1) < 0:
                quad = [quad[1], quad[0], quad[3], quad[2]]
            s.face(quad, "bark", [(k / sides, travelled), ((k + 1) / sides, travelled), ((k + 1) / sides, travelled + step), (k / sides, travelled + step)], True)
        travelled += step


def tree(seed, height, spread):
    pick = random.Random(seed)
    s = Shape("tree_%d" % seed)
    fork = Vector((pick.uniform(-0.2, 0.2), height * 0.36, pick.uniform(-0.2, 0.2)))
    limb(s, (0, -0.1, 0), fork, 0.24, 0.17, 8, (0.12, 0, 0.05))
    crowns = []
    for i in range(6):
        a = i * 2 * math.pi / 6 + pick.uniform(-0.3, 0.3)
        reach = spread * pick.uniform(0.45, 0.7)
        tip = Vector((math.cos(a) * reach, height * pick.uniform(0.58, 0.82), math.sin(a) * reach))
        limb(s, fork, tip, 0.11, 0.035, 5, (0, 0.35, 0))
        crowns.append((tip, spread * pick.uniform(0.40, 0.52)))
    crowns.append((Vector((0, height * 0.88, 0)), spread * 0.52))
    limb(s, fork, crowns[-1][0], 0.13, 0.03, 5)
    for centre, r in crowns:
        for i in range(34):
            h = 1 - 2 * (i + 0.5) / 34
            a = i * 2.39996
            flat = math.sqrt(1 - h * h)
            out = Vector((flat * math.cos(a), h, flat * math.sin(a)))
            at = centre + Vector((out.x * r, out.y * r * 0.72, out.z * r)) * pick.uniform(0.72, 1.0)
            tilt = (out + Vector((0, 0.35, 0)) + Vector([pick.uniform(-0.4, 0.4) for _ in range(3)])).normalized()
            card(s, at, tilt, pick.uniform(0.48, 0.66), "leaves", pick)
    return s


def hedge():
    """A clipped hedge, 2.5 m long. Repeats end to end."""
    pick, s = random.Random(8), Shape("hedge")
    s.box((-1.25, 0, -0.26), (1.25, 0.60, 0.24), "leaf_core", "b")
    for i in range(15):
        x = -1.17 + i * 2.34 / 14
        for y, z, out in ((0.15, 0.30, (0, 0.1, 1)), (0.40, 0.31, (0, 0.2, 1)), (0.62, 0.26, (0, 0.8, 0.8)), (0.70, 0.10, (0, 1, 0.2)), (0.69, -0.10, (0, 1, -0.2)),
                          (0.62, -0.26, (0, 0.8, -0.8)), (0.40, -0.31, (0, 0.2, -1)), (0.15, -0.30, (0, 0.1, -1))):
            out = (Vector(out) + Vector([pick.uniform(-0.35, 0.35) for _ in range(3)])).normalized()
            card(s, Vector((x + pick.uniform(-0.06, 0.06), y, z)), out, pick.uniform(0.15, 0.20), "leaves", pick)
    return s


def flower_bed():
    """A low mound of flowers, 2 m across, in a stone ring."""
    pick, s = random.Random(12), Shape("flower_bed")
    s.lathe([(1.12, 0), (1.12, 0.16), (1.0, 0.16), (0.98, 0.10), (0.0, 0.22)], (0, 0, 0), "stone", 20)
    s.lathe([(0.98, 0.11), (0.6, 0.22), (0.0, 0.27)], (0, 0, 0), "soil", 14)
    for i in range(46):
        r, a = 0.92 * math.sqrt((i + 0.5) / 46), i * 2.39996
        turn, size = pick.uniform(0, math.pi), pick.uniform(0.24, 0.32)
        d = Vector((math.cos(turn), 0, math.sin(turn))) * size
        base = Vector((r * math.cos(a), 0.10 + 0.1 * (1 - r), r * math.sin(a)))
        top = Vector((pick.uniform(-0.05, 0.05), size * 1.8, pick.uniform(-0.05, 0.05)))
        s.face([base - d, base + d, base + d + top, base - d + top], "flowers", [(0, 0), (1, 0), (1, 1), (0, 1)])
    return s


def bench():
    s = Shape("bench")
    for i in range(4):
        z = -0.20 + i * 0.125
        s.box((-0.95, 0.43, z), (0.95, 0.465, z + 0.105), "wood")
    for i in range(3):
        y, z = 0.58 + i * 0.13, -0.27 - i * 0.03
        s.box((-0.95, y, z), (0.95, y + 0.10, z + 0.03), "wood")
    for x in (-0.78, 0.78):
        s.box((x - 0.025, 0.0, -0.24), (x + 0.025, 0.43, -0.18), "iron", "b")
        s.box((x - 0.025, 0.0, 0.20), (x + 0.025, 0.43, 0.26), "iron", "b")
        s.box((x - 0.025, 0.39, -0.24), (x + 0.025, 0.43, 0.26), "iron")
        s.box((x - 0.025, 0.43, -0.34), (x + 0.025, 0.98, -0.28), "iron")
        s.box((x - 0.035, 0.64, -0.28), (x + 0.035, 0.67, 0.24), "iron")
        s.box((x - 0.02, 0.43, 0.20), (x + 0.02, 0.64, 0.24), "iron")
    return s


def lamp_post():
    s = Shape("lamp_post")
    s.lathe([(0.20, 0), (0.20, 0.12), (0.13, 0.2), (0.12, 0.65), (0.075, 0.75), (0.055, 2.9), (0.09, 2.95), (0.05, 3.05), (0.05, 3.2)], (0, 0, 0), "iron", 10)
    s.box((-0.55, 3.05, -0.02), (0.55, 3.09, 0.02), "iron")
    for x in (-0.5, 0.5):
        s.lathe([(0.0, 3.09), (0.07, 3.10), (0.09, 3.14)], (x, 0, 0), "iron", 8)
        s.lathe([(0.09, 3.14), (0.15, 3.26), (0.16, 3.36), (0.11, 3.48), (0.0, 3.52)], (x, 0, 0), "lamp", 10)
    s.lathe([(0.0, 3.6), (0.05, 3.4), (0.05, 3.2)][::-1], (0, 0, 0), "iron", 8)
    return s


def planter():
    s, pick = Shape("planter"), random.Random(6)
    s.lathe([(0.20, 0), (0.24, 0.05), (0.20, 0.10), (0.34, 0.38), (0.38, 0.52), (0.42, 0.54), (0.42, 0.60), (0.34, 0.60), (0.0, 0.54)], (0, 0, 0), "terracotta", 14)
    for i in range(12):
        a, size = i * 2.4, pick.uniform(0.22, 0.30)
        d, base = Vector((math.cos(a), 0, math.sin(a))) * size, Vector((0.13 * math.cos(a * 2), 0.52, 0.13 * math.sin(a * 2)))
        up = Vector((0.08 * math.cos(a * 2), size * 1.8, 0.08 * math.sin(a * 2)))
        s.face([base - d, base + d, base + d + up, base - d + up], "flowers", [(0, 0), (1, 0), (1, 1), (0, 1)])
    return s


def fountain():
    """A tiered stone bowl for the middle of the pool."""
    s = Shape("fountain")
    s.lathe([(1.1, 0), (1.1, 0.5), (0.9, 0.6), (0.35, 0.75), (0.30, 1.1), (0.5, 1.2), (1.5, 1.45), (1.6, 1.6), (1.45, 1.6), (0.3, 1.42), (0.22, 1.9), (0.35, 2.0), (0.75, 2.15), (0.8, 2.25), (0.7, 2.25), (0.1, 2.12), (0.06, 2.4), (0.0, 2.42)], (0, 0, 0), "stone", 20, 6)
    return s


def spray():
    """Falling water: curved sheets that the water-jet shader animates."""
    s = Shape("spray")
    for ring, (reach, top) in enumerate(((0.45, 1.5), (0.9, 1.15))):
        for k in range(8):
            a = 2 * math.pi * (k + ring * 0.5) / 8
            d, side = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
            strip = []
            for i in range(9):
                t = i / 8
                at = d * reach * t + Vector((0, top * 4 * t * (1 - t) * 1.0 - 0.9 * t * t, 0))
                w = 0.03 + 0.10 * t
                strip.append((at - side * w, at + side * w))
            for i in range(8):
                s.face([strip[i][0], strip[i][1], strip[i + 1][1], strip[i + 1][0]], "jet", [(0, i / 8), (1, i / 8), (1, (i + 1) / 8), (0, (i + 1) / 8)], True)
    return s


def cart():
    """A street vendor's cart with a striped canopy, for shakes and snacks."""
    s = Shape("cart")
    s.box((-0.95, 0.55, -0.45), (0.95, 1.05, 0.45), "cart_paint")
    s.box((-1.05, 1.05, -0.52), (1.05, 1.11, 0.52), "wood")
    for i in range(5):
        x = -0.76 + i * 0.38
        s.box((x - 0.15, 0.64, 0.45), (x + 0.15, 0.96, 0.465), "tile_vine", "k")
    for x in (-0.95, 0.95):
        for z in (-0.44, 0.44):
            s.box((x - 0.02, 1.11, z - 0.02), (x + 0.02, 2.15, z + 0.02), "brass", "tb")
    for i in range(10):
        x0, x1 = -1.2 + i * 0.24, -0.96 + i * 0.24
        tone = "canvas" if i % 2 else "cart_paint"
        for z0, z1, y0, y1 in ((0.0, 0.72, 2.38, 2.10), (-0.72, 0.0, 2.10, 2.38)):
            s.face([(x0, y1, z1), (x1, y1, z1), (x1, y0, z0), (x0, y0, z0)], tone)
        s.face([(x0, 1.93, 0.72), (x1, 1.93, 0.72), (x1, 2.10, 0.72), (x0, 2.10, 0.72)], tone)
        s.face([(x1, 1.93, -0.72), (x0, 1.93, -0.72), (x0, 2.10, -0.72), (x1, 2.10, -0.72)], tone)
    for x in (-0.55, 0.55):
        for z in (-0.5, 0.5):
            for k in range(14):
                a, b = 2 * math.pi * k / 14, 2 * math.pi * (k + 1) / 14
                p = [(x + r * math.cos(t), 0.36 + r * math.sin(t), zz) for r, t, zz in ((0.36, a, z), (0.36, b, z), (0.30, b, z), (0.30, a, z))]
                s.face(p if z > 0 else p[::-1], "iron")
                s.face([(x + 0.36 * math.cos(a), 0.36 + 0.36 * math.sin(a), z - 0.03), (x + 0.36 * math.cos(b), 0.36 + 0.36 * math.sin(b), z - 0.03),
                        (x + 0.36 * math.cos(b), 0.36 + 0.36 * math.sin(b), z + 0.03), (x + 0.36 * math.cos(a), 0.36 + 0.36 * math.sin(a), z + 0.03)][::-1], "iron")
            for k in range(6):
                a = math.pi * k / 6
                dx, dy = 0.31 * math.cos(a), 0.31 * math.sin(a)
                s.box((x - 0.012, 0.36 - 0.31, z - 0.01), (x + 0.012, 0.36 + 0.31, z + 0.01), "wood") if k == 0 else s.face(
                    [(x - dx - dy * 0.04, 0.36 - dy + dx * 0.04, z), (x - dx + dy * 0.04, 0.36 - dy - dx * 0.04, z), (x + dx + dy * 0.04, 0.36 + dy - dx * 0.04, z), (x + dx - dy * 0.04, 0.36 + dy + dx * 0.04, z)], "wood")
    # Glasses of green pistachio shake, and a jar of nuts.
    for i in range(5):
        s.lathe([(0.0, 0.0), (0.035, 0.0), (0.05, 0.17), (0.0, 0.17)], (-0.7 + i * 0.2, 1.11, 0.25), "pistachio", 8)
    s.lathe([(0.0, 0), (0.13, 0), (0.14, 0.26), (0.10, 0.30), (0.10, 0.34), (0.0, 0.34)], (0.6, 1.11, 0.1), "copper", 12)
    return s


WHEELS = [(side * 0.80, z) for z in (-1.32, 1.35) for side in (-1, 1)]


def taxi(name="taxi", paint="taxi_paint", sign=True, wheels=True):
    """An everyday saloon car, 4.3 m long, facing +Z. No real make."""
    s = Shape(name)
    body = [(-2.12, 0.38), (-2.14, 0.72), (-2.02, 0.92), (-1.35, 0.98), (1.05, 0.95), (1.90, 0.82), (2.10, 0.66), (2.12, 0.38)]
    cabin = [(-1.45, 0.97), (-1.02, 1.40), (-0.70, 1.44), (0.20, 1.44), (0.48, 1.38), (1.08, 0.95)]

    def panel(profile, half_low, half_high, y0, y1, material):
        def w(y):
            return half_low + (half_high - half_low) * (y - y0) / (y1 - y0)
        for (z0, a), (z1, b) in zip(profile, profile[1:]):
            s.face([(w(a), a, z0), (-w(a), a, z0), (-w(b), b, z1), (w(b), b, z1)], material(z0, z1), None, True)
        base = min(p[1] for p in profile)
        for side in (-1, 1):
            for (z0, a), (z1, b) in zip(profile, profile[1:]):
                q = [(side * w(base), base, z0), (side * w(base), base, z1), (side * w(b), b, z1), (side * w(a), a, z0)]
                s.face(q[::-1] if side > 0 else q, material(None, None))
    panel(body, 0.84, 0.80, 0.38, 0.98, lambda *_: paint)
    panel(cabin, 0.76, 0.58, 0.95, 1.44, lambda a, b: paint if a is not None and -1.03 < a < 0.3 and b < 0.5 else "glass")
    for x in (-0.70, 0.70):
        for z0, z1 in ((-0.42, -0.34),):
            s.box((x - 0.045, 0.95, z0), (x + 0.045, 1.42, z1), paint)
    for x in (-0.62, 0.62):
        s.box((x - 0.17, 0.62, 2.06), (x + 0.17, 0.76, 2.125), "lamp", "k")
        s.box((x - 0.15, 0.66, -2.16), (x + 0.15, 0.80, -2.10), "tail_light", "f")
    s.box((-0.80, 0.36, 2.08), (0.80, 0.50, 2.20), "iron")
    s.box((-0.80, 0.36, -2.22), (0.80, 0.50, -2.10), "iron")
    s.box((-0.42, 0.60, 2.09), (0.42, 0.74, 2.13), "iron", "k")
    if sign:
        s.box((-0.22, 1.44, -0.32), (0.22, 1.58, -0.12), "lamp", "b")
    s.box((-0.78, 0.22, -1.95), (0.78, 0.40, 1.95), "iron", "t")
    if wheels:
        for x, z in WHEELS:
            car_wheel(s, x, z, 0.32)
    return s


def car_wheel(s=None, x=0.0, z=0.0, y=0.0):
    """On its own it turns round the origin, for cars that drive."""
    s = s or Shape("car_wheel")
    for k in range(16):
        a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        rim = lambda r, t, xx: (xx, y + r * math.sin(t), z + r * math.cos(t))
        s.face([rim(0.32, a, x - 0.1), rim(0.32, b, x - 0.1), rim(0.32, b, x + 0.1), rim(0.32, a, x + 0.1)], "rubber", None, True)
        for side in ((1 if x > 0 else -1),) if x else (-1, 1):
            hub = "iron" if k % 4 == 0 else "shutter"          # Dark slots show that it turns.
            for r0, r1, m, o in ((0.32, 0.20, "rubber", 0.10), (0.20, 0.0, hub, 0.09)):
                f = [rim(r0, a, x + side * o), rim(r0, b, x + side * o), rim(r1, b, x + side * o)] + ([rim(r1, a, x + side * o)] if r1 else [])
                s.face(f[::-1] if side > 0 else f, m)
    return s


if __name__ == "__main__":
    parts = [("tree_1", lambda: tree(1, 6.4, 2.6)), ("tree_2", lambda: tree(2, 5.4, 2.3)), ("hedge", hedge), ("flower_bed", flower_bed),
             ("bench", bench), ("lamp_post", lamp_post), ("planter", planter), ("fountain", fountain), ("spray", spray), ("cart", cart), ("taxi", taxi),
             ("taxi_body", lambda: taxi("taxi_body", wheels=False)), ("car_body", lambda: taxi("car_body", "car_paint", False, False)),
             ("car_white", lambda: taxi("car_white", "china", False)), ("car_wheel", car_wheel)]
    run(SCRIPT, [(n, f, 0.0, []) for n, f in parts], no_bake=("tree_1", "tree_2", "hedge", "flower_bed", "spray", "planter", "car_wheel"), size=256)
