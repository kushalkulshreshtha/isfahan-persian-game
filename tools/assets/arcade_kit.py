"""Models the arcade of the square: every bay is 5 m wide and 9 m tall.

Run:  blender --background --python tools/assets/arcade_kit.py
Writes assets/models/<id>.glb and <id>_ao.png, and updates the manifest.
"""
import math, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_runner import run
from meshkit import Shape, persian_arch

SCRIPT = "tools/assets/arcade_kit.py"
HALF = 2.5              # half a bay
STOREY = 4.5
SHOP_Z = -2.4           # how far back the shopfronts stand
SHOP_HALF, SHOP_TOP = 1.8, 2.55


def framed_arch(s, half, spring, top, depth, back_material, reveal="plaster", tile="tile_vine"):
    """The motif the whole square repeats: brick frame, tiled corners above a
    pointed arch, a turquoise rope moulding, and a deep recess."""
    arch = persian_arch(half, spring)
    inner, sunk = half + 0.26, -0.09
    frame = [(-inner, 0), (-inner, top), (inner, top), (inner, 0)]
    s.face([(-HALF, 0, 0), (-inner, 0, 0), (-inner, STOREY, 0), (-HALF, STOREY, 0)], "brick")
    s.face([(inner, 0, 0), (HALF, 0, 0), (HALF, STOREY, 0), (inner, STOREY, 0)], "brick")
    s.face([(-inner, top, 0), (inner, top, 0), (inner, STOREY, 0), (-inner, STOREY, 0)], "brick")
    s.sweep(frame, 0, sunk, "brick")
    # Brick beside the opening, glazed tile above the shoulders of the arch.
    upper = [p for p in arch if p[1] >= spring - 1e-6]
    for side in (-1, 1):
        x0, x1 = sorted((side * inner, side * half))
        s.face([(x0, 0, sunk), (x1, 0, sunk), (x1, spring, sunk), (x0, spring, sunk)], "brick")
    s.wall_with_arch(-inner, inner, spring, top, sunk, upper, tile)
    s.rope(arch, sunk, 0.038, "glaze")
    s.rope([(-inner - 0.05, 0), (-inner - 0.05, top + 0.05), (inner + 0.05, top + 0.05), (inner + 0.05, 0)], 0, 0.02, "glaze", 4)
    s.sweep(arch, sunk, sunk - 0.45, "brick", True)
    s.sweep(arch, sunk - 0.45, -depth, reveal, True)
    if back_material:
        s.fill_arch(arch, 0, -depth, back_material)
    return arch


def arcade_ground():
    s = Shape("arcade_ground")
    arch = framed_arch(s, 1.8, 2.1, 4.05, -SHOP_Z, None)
    s.fill_arch(arch, SHOP_TOP, SHOP_Z, "plaster")
    # A low plinth of dressed stone, standing slightly proud.
    for side in (-1, 1):
        x0, x1 = sorted((side * HALF, side * 1.86))
        s.box((x0, 0, -0.09), (x1, 0.85, 0.06), "stone", "bk" + ("l" if side < 0 else "r"))
        s.box((x0, 0.85, -0.09), (x1, 0.91, 0.09), "stone", "k" + ("l" if side < 0 else "r"))
    # The shop floor is one step up.
    s.box((-1.8, 0, SHOP_Z), (1.8, 0.12, -0.12), "stone", "bklr")
    return s


def arcade_upper():
    s = Shape("arcade_upper")
    arch = framed_arch(s, 1.7, 1.75, 3.75, 1.3, "plaster")
    # String course between the storeys, carried on brick dentils.
    s.box((-HALF, -0.10, 0), (HALF, 0.06, 0.16), "brick", "klr")
    s.box((-HALF, 0.06, 0), (HALF, 0.12, 0.20), "stone", "klr")
    for i in range(16):
        x = -HALF + (i + 0.5) * 5 / 16
        s.box((x - 0.07, -0.24, 0), (x + 0.07, -0.10, 0.11), "brick", "kt")
    # Balustrade of turned wood.
    for z, y0, y1 in ((-0.42, 0.95, 1.04), (-0.42, 0.14, 0.21)):
        s.box((-1.7, y0, z - 0.04), (1.7, y1, z + 0.04), "wood", "lr")
    for i in range(13):
        x = -1.56 + i * 0.26
        s.lathe([(0.022, 0.21), (0.036, 0.32), (0.018, 0.42), (0.036, 0.60), (0.018, 0.78), (0.030, 0.88), (0.022, 0.95)], (x, 0, -0.42), "wood", 5)
    # A shuttered balcony door under a small fanlight.
    s.box((-0.72, 0, -1.3), (0.72, 2.35, -1.22), "wood", "kb")
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.05, side * 0.62))
        s.box((x0, 0.15, -1.22), (x1, 1.0, -1.19), "wood", "k")
        s.box((x0, 1.1, -1.22), (x1, 1.72, -1.205), "glass", "k")
        for k in (1, 2):
            x = x0 + (x1 - x0) * k / 3
            s.box((x - 0.012, 1.1, -1.205), (x + 0.012, 1.72, -1.19), "wood", "ktb")
        s.box((x0, 1.40, -1.205), (x1, 1.425, -1.19), "wood", "klr")
        s.box((x0, 1.82, -1.22), (x1, 2.25, -1.205), "glass", "k")
    return s


def arcade_passage():
    """A bay you can walk through."""
    s = Shape("arcade_passage")
    framed_arch(s, 1.8, 2.1, 4.05, 9.0, None, "brick")
    return s


def roofline():
    s = Shape("roofline")
    s.box((-HALF, 0, -0.35), (HALF, 0.10, 0.10), "brick", "klr")
    for i in range(20):
        x = -HALF + (i + 0.5) * 0.25
        s.box((x - 0.06, 0.10, 0), (x + 0.06, 0.22, 0.16), "brick", "kt")
    s.box((-HALF, 0.22, -0.35), (HALF, 0.34, 0.24), "brick", "klr")
    s.box((-HALF, 0.34, -0.35), (HALF, 0.72, 0.02), "brick", "lrb")
    s.box((-HALF, 0.72, -0.40), (HALF, 0.80, 0.07), "stone", "lr")
    s.face([(-HALF, 0.34, -0.35), (HALF, 0.34, -0.35), (HALF, 0.34, -7.9), (-HALF, 0.34, -7.9)], "plaster")
    return s


def arcade_corner():
    """Fills the angle where two sides of the square meet."""
    s = Shape("arcade_corner")
    s.box((-0.45, 0, -0.45), (0.45, 9.0, 0.45), "brick", "bt")
    s.box((-0.51, 0, -0.51), (0.51, 0.91, 0.51), "stone", "b")
    s.box((-0.60, 4.40, -0.60), (0.60, 4.62, 0.60), "stone")
    s.box((-0.60, 9.0, -0.60), (0.60, 9.34, 0.60), "brick")
    s.box((-0.52, 9.34, -0.52), (0.52, 9.80, 0.52), "stone", "b")
    return s


def shop_frame(s):
    """The timber surround shared by the door and the window."""
    z = SHOP_Z
    s.box((-SHOP_HALF, 0.12, z), (-SHOP_HALF + 0.12, SHOP_TOP, z + 0.12), "wood", "kbl")
    s.box((SHOP_HALF - 0.12, 0.12, z), (SHOP_HALF, SHOP_TOP, z + 0.12), "wood", "kbr")
    s.box((-SHOP_HALF, SHOP_TOP - 0.14, z), (SHOP_HALF, SHOP_TOP + 0.02, z + 0.16), "wood", "klr")


def shop_door():
    s = Shape("shop_door")
    z = SHOP_Z
    shop_frame(s)
    for side in (-1, 1):
        # Fixed glazed sides, then a pair of panelled leaves in the middle.
        x0, x1 = sorted((side * 0.80, side * 1.68))
        s.box((x0, 0.12, z), (x1, 0.80, z + 0.07), "wood", "kb")
        s.face([(x0, 0.80, z + 0.02), (x1, 0.80, z + 0.02), (x1, 2.41, z + 0.02), (x0, 2.41, z + 0.02)], "glass_lit")
        s.box((x0 + 0.42, 0.80, z + 0.02), (x0 + 0.46, 2.41, z + 0.06), "wood", "ktb")
        s.box((x0, 1.58, z + 0.02), (x1, 1.62, z + 0.06), "wood", "klr")
        a, b = sorted((side * 0.015, side * 0.74))
        s.box((a, 0.12, z), (b, 2.41, z + 0.06), "wood", "kbt")
        for y0, y1 in ((0.28, 0.82), (0.94, 1.48), (1.60, 2.28)):
            s.box((a + 0.10, y0, z + 0.06), (b - 0.10, y1, z + 0.085), "wood", "k")
        s.box(*[tuple(p) for p in zip(*[sorted(v) for v in ((side * 0.74, side * 0.80), (0.12, 2.41), (z, z + 0.10))])], "wood", "kbt")
        s.lathe([(0.0, 0.0), (0.035, 0.01), (0.045, 0.045), (0.02, 0.08), (0.0, 0.085)], (side * 0.10, 1.20, z + 0.12), "brass", 8)
    return s


VASE = [(0.0, 0.0), (0.05, 0.0), (0.095, 0.08), (0.10, 0.15), (0.06, 0.23), (0.032, 0.28), (0.052, 0.33)]
BOWL = [(0.0, 0.0), (0.045, 0.0), (0.05, 0.02), (0.115, 0.07), (0.135, 0.12), (0.12, 0.115), (0.0, 0.03)]
POT = [(0.0, 0.0), (0.08, 0.0), (0.115, 0.07), (0.11, 0.14), (0.06, 0.19), (0.035, 0.25), (0.05, 0.27), (0.0, 0.29)]


def shop_window():
    """A handicraft display: enamel and copper on lit shelves."""
    s = Shape("shop_window")
    z, back = SHOP_Z, SHOP_Z - 0.55
    shop_frame(s)
    s.box((-1.68, 0.12, z), (1.68, 0.62, z + 0.09), "wood", "kb")
    s.box((-1.68, 0.62, back), (1.68, 0.66, z + 0.12), "wood", "klr")
    s.face([(-1.68, 0.66, back), (1.68, 0.66, back), (1.68, 2.41, back), (-1.68, 2.41, back)], "plaster_lit")
    s.face([(-1.68, 0.66, z), (-1.68, 0.66, back), (-1.68, 2.41, back), (-1.68, 2.41, z)][::-1], "plaster_lit")
    s.face([(1.68, 0.66, back), (1.68, 0.66, z), (1.68, 2.41, z), (1.68, 2.41, back)][::-1], "plaster_lit")
    s.face([(-1.68, 2.41, z), (1.68, 2.41, z), (1.68, 2.41, back), (-1.68, 2.41, back)][::-1], "plaster_lit")
    pick = random.Random(5)
    for shelf in (0.66, 1.25, 1.84):
        if shelf > 1:
            s.box((-1.68, shelf - 0.03, back), (1.68, shelf, z - 0.18), "wood", "klr")
        for i in range(9):
            x = -1.5 + i * 0.375 + pick.uniform(-0.04, 0.04)
            profile = pick.choice((VASE, BOWL, POT, VASE))
            scale = pick.uniform(0.95, 1.35)
            material = pick.choice(("copper", "brass", "glaze", "glaze", "glaze_lapis", "tile_vine"))
            s.lathe([(r * scale, h * scale) for r, h in profile], (x, shelf, back + 0.20 + pick.uniform(-0.03, 0.04)), material, 10)
    for x in (-0.56, 0.56):
        s.box((x - 0.025, 0.66, z), (x + 0.025, 2.41, z + 0.05), "wood", "tb")
    return s


def shop_shutter():
    s = Shape("shop_shutter")
    z = SHOP_Z
    shop_frame(s)
    s.face([(-1.68, 0.20, z + 0.04), (1.68, 0.20, z + 0.04), (1.68, 2.41, z + 0.04), (-1.68, 2.41, z + 0.04)], "shutter")
    s.box((-1.68, 0.12, z), (1.68, 0.22, z + 0.08), "iron", "kb")
    s.box((-0.10, 0.22, z + 0.04), (0.10, 0.30, z + 0.10), "iron", "k")
    return s


def awning():
    """Sagging cloth on thin iron arms, hung above the opening."""
    s = Shape("awning")
    half, y_top, y_low, reach = 1.95, 3.02, 2.42, 1.45
    across, down = 12, 6

    def point(i, j):
        u, t = i / across, j / down
        sag = 0.07 * math.sin(math.pi * t) * (0.7 + 0.3 * math.cos(u * 6 * math.pi)) + 0.03 * t * (1 - math.cos(u * 6 * math.pi))
        return (-half + 2 * half * u, y_top + (y_low - y_top) * t - sag, 0.02 + reach * t)

    for i in range(across):
        for j in range(down):
            corners = [point(i, j + 1), point(i + 1, j + 1), point(i + 1, j), point(i, j)]
            s.face(corners, "canvas", [(p[0], p[2] * 1.08) for p in corners], True)
        a, b = point(i, down), point(i + 1, down)
        for k in range(3):
            (x0, x1), dip = [a[0] + (b[0] - a[0]) * f for f in (k / 3, (k + 1) / 3)], (0.20, 0.27, 0.20)[k]
            dip1 = (0.27, 0.27, 0.20)[k] if k < 2 else 0.20
            dip0 = (0.20, 0.27, 0.27)[k]
            y0, y1 = a[1] + (b[1] - a[1]) * k / 3, a[1] + (b[1] - a[1]) * (k + 1) / 3
            s.face([(x0, y0 - dip0, a[2]), (x1, y1 - dip1, a[2]), (x1, y1, a[2]), (x0, y0, a[2])], "canvas", None, True)
    for side in (-1, 1):
        x = side * (half - 0.05)
        s.box((x - 0.012, y_low - 0.03, 0.0), (x + 0.012, y_low - 0.005, reach), "iron", "k")
    s.box((-half, y_low - 0.035, reach - 0.02), (half, y_low - 0.01, reach + 0.005), "iron")
    return s


def lantern():
    """Wall lantern: iron bracket, glass body, pointed cap. Origin at the wall."""
    s = Shape("lantern")
    s.box((-0.05, -0.12, 0), (0.05, 0.12, 0.02), "iron", "k")
    s.box((-0.012, 0.05, 0.02), (0.012, 0.075, 0.34), "iron", "k")
    s.lathe([(0.0, -0.40), (0.055, -0.38), (0.075, -0.36), (0.075, -0.34)], (0, 0, 0.30), "iron", 6)
    s.lathe([(0.068, -0.34), (0.088, -0.12)], (0, 0, 0.30), "lamp", 6)
    s.lathe([(0.105, -0.12), (0.09, -0.08), (0.03, 0.0), (0.012, 0.05)], (0, 0, 0.30), "iron", 6)
    return s


def bush():
    """A clipped evergreen: leafy cards on an egg shape. Origin at the ground."""
    s = Shape("bush")
    pick = random.Random(3)
    s.lathe([(0.0, 0.05), (0.42, 0.25), (0.52, 0.7), (0.40, 1.3), (0.18, 1.75), (0.0, 1.9)], (0, 0, 0), "leaf_core", 9)
    from mathutils import Vector
    for i in range(150):
        h = (i + 0.5) / 150
        a = i * 2.39996        # The golden angle spreads the cards evenly.
        r = 0.56 * math.sin(math.pi * min(1, 0.16 + h * 0.86)) ** 0.75 + 0.03
        centre = Vector((r * math.sin(a), 0.12 + 1.82 * h, r * math.cos(a)))
        out = Vector((math.sin(a), 0.35 + 0.5 * h, math.cos(a))).normalized()
        out = (out + Vector((pick.uniform(-.45, .45), pick.uniform(-.3, .4), pick.uniform(-.45, .45)))).normalized()
        side = out.cross(Vector((0, 1, 0))).normalized()
        up = side.cross(out)
        size = pick.uniform(0.19, 0.27)
        turn = pick.uniform(0, 6.28)
        side, up = side * math.cos(turn) + up * math.sin(turn), up * math.cos(turn) - side * math.sin(turn)
        c = [centre - side * size - up * size, centre + side * size - up * size, centre + side * size + up * size, centre - side * size + up * size]
        if (c[1] - c[0]).cross(c[2] - c[0]).dot(out) < 0:
            c = c[::-1]
        s.face(c, "leaves", [(0, 0), (1, 0), (1, 1), (0, 1)])
    return s


# id, builder, height it stands at, models that shade it while baking
PARTS = [
    ("arcade_ground", arcade_ground, 0.0, ["shop_shutter", "arcade_upper"]),
    ("arcade_passage", arcade_passage, 0.0, []),
    ("arcade_upper", arcade_upper, STOREY, ["arcade_ground", "roofline"]),
    ("roofline", roofline, STOREY * 2, ["arcade_upper"]),
    ("arcade_corner", arcade_corner, 0.0, []),
    ("shop_door", shop_door, 0.0, ["arcade_ground"]),
    ("shop_window", shop_window, 0.0, ["arcade_ground"]),
    ("shop_shutter", shop_shutter, 0.0, ["arcade_ground"]),
    ("awning", awning, 0.0, ["arcade_ground"]),
    ("lantern", lantern, 0.0, []),
    ("bush", bush, 0.0, []),
]


if __name__ == "__main__":
    # Overlapping leaf cards do not bake usefully.
    run(SCRIPT, PARTS, no_bake=("bush",))
