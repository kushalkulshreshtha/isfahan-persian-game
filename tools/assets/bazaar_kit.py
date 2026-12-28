"""Models the covered bazaar street: bays 5 m wide, vault 7 m across.

Run:  blender --background --python tools/assets/bazaar_kit.py
"""
import math, os, random, sys
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit import BOWL, HALF, POT, STOREY, VASE, framed_arch
from kit_runner import run
from landmarks import gateway, niche
from meshkit import Shape, persian_arch

SCRIPT = "tools/assets/bazaar_kit.py"
DEEP = 2.4
STREET = 3.5
CLOTHS = ("cloth_red", "cloth_teal", "cloth_gold", "cloth_blue", "cloth_rose", "cloth_cream")


def bazaar_bay():
    """A brick arch with a lit recess behind it, waiting for goods."""
    s = Shape("bazaar_bay")
    arch = framed_arch(s, 1.9, 2.0, 4.1, DEEP, "plaster_lit", "plaster", "brick")
    for side in (-1, 1):
        x0, x1 = sorted((side * HALF, side * 1.95))
        s.box((x0, 0, -0.09), (x1, 0.7, 0.05), "stone", "bk" + ("l" if side < 0 else "r"))
    s.box((-1.9, 0, -DEEP), (1.9, 0.12, -0.12), "stone", "bklr")
    s.box((-HALF, STOREY - 0.22, 0), (HALF, STOREY, 0.12), "brick", "klr")
    return s


def vault(name, skylight):
    s = Shape(name)
    curve = persian_arch(STREET, 0.0)
    curve = [(x, y + STOREY) for x, y in curve]
    top = max(p[1] for p in curve)
    hole = 0.95
    if skylight:
        # Leave the crown open between z = -hole and hole.
        cut = [i for i, p in enumerate(curve) if abs(p[0]) > hole + 0.02]
        left, right = [curve[i] for i in cut if curve[i][0] < 0], [curve[i] for i in cut if curve[i][0] > 0]
        y_cut = left[-1][1] + (top - left[-1][1]) * (-hole - left[-1][0]) / (-left[-1][0])
        left.append((-hole, y_cut)); right.insert(0, (hole, y_cut))
        s.sweep(left, HALF, -HALF, "brick", True)
        s.sweep(right, HALF, -HALF, "brick", True)
        crown = [left[-1], (0, top), right[0]]
        s.sweep(crown, HALF, hole, "brick", True)
        s.sweep(crown, -hole, -HALF, "brick", True)
        for z, order in ((hole, -1), (-hole, 1)):
            s.face([(-hole, y_cut, z), (hole, y_cut, z), (0, top, z)][::order], "brick")
        # A ring that turns the square hole into a circle, then a short shaft.
        n, r = 16, 0.86
        ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        square = [(x * hole / max(abs(x), abs(z)), z * hole / max(abs(x), abs(z))) for x, z in ring]
        for k in range(n):
            a, b = k, (k + 1) % n
            s.face([(square[a][0], y_cut, square[a][1]), (square[b][0], y_cut, square[b][1]), (ring[b][0], y_cut, ring[b][1]), (ring[a][0], y_cut, ring[a][1])], "stone")
            s.face([(ring[a][0], y_cut, ring[a][1]), (ring[b][0], y_cut, ring[b][1]), (ring[b][0], y_cut + 0.9, ring[b][1]), (ring[a][0], y_cut + 0.9, ring[a][1])], "plaster", None, True)
    else:
        s.sweep(curve, HALF, -HALF, "brick", True)
    # A thick rib marks the start of every bay.
    rib = [(x * 0.955, STOREY + (y - STOREY) * 0.965) for x, y in curve]
    s.sweep(rib, -HALF + 0.55, -HALF, "brick", True)
    for (ax, ay), (bx, by), (cx, cy), (dx, dy) in zip(curve, curve[1:], rib, rib[1:]):
        s.face([(ax, ay, -HALF + 0.55), (bx, by, -HALF + 0.55), (dx, dy, -HALF + 0.55), (cx, cy, -HALF + 0.55)][::-1], "brick")
        s.face([(ax, ay, -HALF), (bx, by, -HALF), (dx, dy, -HALF), (cx, cy, -HALF)], "brick")
    return s


def skylight_cap():
    """The bright sky seen through the opening. Kept apart from the vault so
    that it does not block the sun."""
    s = Shape("skylight_cap")
    s.face([(0.9 * math.cos(2 * math.pi * k / 16), 7.72, 0.9 * math.sin(2 * math.pi * k / 16)) for k in range(16)], "daylight")
    return s


def light_shaft():
    """The visible beam: a wide cone leaning with the sun."""
    s = Shape("light_shaft")
    n, lean = 20, (0.9, 0.4)
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p = lambda t, r, y, m: (r * math.cos(t) + lean[0] * m, y, r * math.sin(t) + lean[1] * m)
        s.face([p(a, 1.25, 0.0, 1), p(b, 1.25, 0.0, 1), p(b, 0.85, 7.0, 0), p(a, 0.85, 7.0, 0)], "shaft", [(k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, 1), (k / n, 1)], True)
    return s


def cloth(s, x, y, w, h, z, rug, slack=0.02):
    """A hanging rug or fabric, slightly wavy."""
    n = 5
    for i in range(n):
        x0, x1 = x - w / 2 + w * i / n, x - w / 2 + w * (i + 1) / n
        z0, z1 = z + slack * math.sin(i * 2.1), z + slack * math.sin((i + 1) * 2.1)
        s.face([(x0, y - h, z0), (x1, y - h, z1), (x1, y, z1), (x0, y, z0)], rug, [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)], True)


def roll(s, start, end, r, material, end_material="cloth_cream", sides=9):
    a, b = Vector(start), Vector(end)
    d = (b - a).normalized()
    u = d.cross(Vector((0.1, 0.9, 0.3))).normalized()
    v = d.cross(u)
    ring = [u * math.cos(2 * math.pi * k / sides) * r + v * math.sin(2 * math.pi * k / sides) * r for k in range(sides)]
    for k in range(sides):
        p, q = ring[k], ring[(k + 1) % sides]
        s.face([a + p, a + q, b + q, b + p], material, [(k / sides, 0), ((k + 1) / sides, 0), ((k + 1) / sides, 1), (k / sides, 1)], True)
    s.face([a + p for p in ring][::-1], end_material)
    s.face([b + p for p in ring], end_material)


def stall_rugs():
    s, pick = Shape("stall_rugs"), random.Random(3)
    cloth(s, -0.95, 2.85, 1.35, 2.1, -DEEP + 0.12, "rug_red")
    cloth(s, 0.55, 2.85, 1.35, 2.1, -DEEP + 0.14, "rug_navy")
    s.box((-1.75, 2.86, -DEEP + 0.08), (1.75, 2.92, -DEEP + 0.14), "wood")
    # Folded rugs in a pile, each showing its pattern at the edge.
    y = 0.12
    for i in range(9):
        h, w = pick.uniform(0.055, 0.075), pick.uniform(0.62, 0.70)
        x, z = 0.95 + pick.uniform(-0.04, 0.04), -0.75 + pick.uniform(-0.05, 0.05)
        name = ("rug_red", "rug_navy", "rug_green")[i % 3]
        a, b = (x - w, y, z - 0.45), (x + w, y + h, z + 0.45)
        s.face([(a[0], b[1], b[2]), (b[0], b[1], b[2]), (b[0], b[1], a[2]), (a[0], b[1], a[2])], name, [(0, 0), (1, 0), (1, 0.5), (0, 0.5)])
        s.face([(a[0], a[1], b[2]), (b[0], a[1], b[2]), (b[0], b[1], b[2]), (a[0], b[1], b[2])], name, [(0, 0), (1, 0), (1, 0.05), (0, 0.05)])
        s.face([(a[0], a[1], a[2]), (a[0], a[1], b[2]), (a[0], b[1], b[2]), (a[0], b[1], a[2])], name, [(0, 0), (0.6, 0), (0.6, 0.05), (0, 0.05)])
        s.face([(b[0], a[1], b[2]), (b[0], a[1], a[2]), (b[0], b[1], a[2]), (b[0], b[1], b[2])], name, [(0, 0), (0.6, 0), (0.6, 0.05), (0, 0.05)])
        y += h
    for i in range(5):
        roll(s, (-1.62 + i * 0.24, 0.12, -1.5 + 0.1 * (i % 2)), (-1.58 + i * 0.24, 1.75 - 0.12 * (i % 3), -1.95), 0.105, ("rug_navy", "rug_red", "rug_green")[i % 3])
    cloth(s, -1.05, 1.05, 1.3, 0.93, -0.25, "rug_green", 0.0)
    s.box((-1.72, 0.12, -0.62), (-0.38, 1.05, -0.27), "wood", "b")
    return s


def heap(s, x, y, z, r, h, material):
    s.lathe([(r, 0), (r * 0.72, h * 0.45), (r * 0.35, h * 0.8), (0.0, h)], (x, y, z), material, 12)


def stall_spices():
    """Open sacks and copper bowls, each with a neat cone of spice."""
    s, pick = Shape("stall_spices"), random.Random(8)
    tones = ["turmeric", "paprika", "herbs", "sumac", "limes", "turmeric", "herbs", "paprika", "sumac", "turmeric", "limes", "paprika", "herbs"]
    for row, (y, z) in enumerate(((0.12, -0.35), (0.50, -0.95), (0.88, -1.50))):
        s.box((-1.75, 0.12 if row == 0 else y - 0.36, z - 0.32), (1.75, y, z + 0.32), "wood", "bklr") if row else None
        for i in range(5):
            x = -1.4 + i * 0.7
            tone = tones[(row * 5 + i * 2) % len(tones)]
            if row == 0:
                s.lathe([(0.25, 0), (0.30, 0.18), (0.29, 0.42), (0.33, 0.46), (0.32, 0.50), (0.27, 0.46)], (x, y, z), "sack", 12)
                heap(s, x, y + 0.45, z, 0.28, 0.20, tone)
            else:
                s.lathe([(0.12, 0), (0.28, 0.13), (0.30, 0.15), (0.26, 0.14)], (x, y, z), "copper", 12)
                heap(s, x, y + 0.13, z, 0.255, 0.20, tone)
    for shelf in (1.75, 2.25):
        s.box((-1.75, shelf - 0.03, -DEEP), (1.75, shelf, -DEEP + 0.28), "wood", "klr")
        for i in range(11):
            x = -1.6 + i * 0.32
            s.lathe([(0.0, 0), (0.09, 0), (0.095, 0.24), (0.06, 0.28), (0.075, 0.30), (0.0, 0.33)], (x, shelf, -DEEP + 0.14), pick.choice(tones + ["glaze", "brass"]), 8)
    return s


def stall_copper():
    s, pick = Shape("stall_copper"), random.Random(14)
    s.box((-1.75, 0.12, -1.25), (1.75, 0.70, -0.45), "wood", "bkl")
    ewer = [(0.0, 0.0), (0.10, 0.0), (0.06, 0.05), (0.15, 0.18), (0.16, 0.28), (0.07, 0.42), (0.05, 0.56), (0.09, 0.62), (0.0, 0.70)]
    cauldron = [(0.0, 0.0), (0.14, 0.0), (0.25, 0.14), (0.24, 0.27), (0.21, 0.30), (0.25, 0.33), (0.22, 0.32), (0.0, 0.06)]
    for i in range(6):
        s.lathe(pick.choice((ewer, cauldron, ewer)), (-1.45 + i * 0.58, 0.70, -0.85 + pick.uniform(-0.1, 0.1)), ("copper", "brass")[i % 3 == 1], 14)
    for i in range(3):
        s.lathe([(r * 1.35, h * 1.35) for r, h in cauldron], (-1.2 + i * 0.85, 0.12, -0.10), "copper", 14)
    # Hammered trays hang on the back wall.
    for i in range(4):
        for j in range(2):
            start = len(s.points)
            r = 0.36 if (i + j) % 2 else 0.29
            s.lathe([(r, 0.035), (r * 0.93, 0.02), (r * 0.80, 0.0), (r * 0.30, 0.008), (0.0, 0.03)], (0, 0, 0), ("copper", "brass")[(i + j) % 3 == 0], 18)
            s.turned(start, Matrix.Translation((-1.3 + i * 0.86, 1.72 + j * 0.80, -DEEP + 0.08)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    s.box((-1.8, 2.62, -0.30), (1.8, 2.66, -0.26), "iron")
    for i in range(6):
        s.box((-1.455 + i * 0.58, 2.36, -0.285), (-1.445 + i * 0.58, 2.62, -0.275), "iron", "tb")
        s.lathe([(0.0, 0.0), (0.09, 0.02), (0.115, 0.10), (0.09, 0.17), (0.04, 0.21), (0.0, 0.26)], (-1.45 + i * 0.58, 2.11, -0.28), "copper", 10)
    return s


def stall_fabric():
    s, pick = Shape("stall_fabric"), random.Random(21)
    for shelf in range(4):
        y = 0.75 + shelf * 0.50
        s.box((-1.75, y - 0.04, -DEEP), (1.75, y, -DEEP + 0.55), "wood", "klr")
        for i in range(8):
            for j in range(2):
                roll(s, (-1.55 + i * 0.44, y + 0.085 + j * 0.15, -DEEP + 0.03), (-1.55 + i * 0.44, y + 0.085 + j * 0.15, -DEEP + 0.60), 0.080, pick.choice(CLOTHS), pick.choice(CLOTHS), 7)
    s.box((-1.75, 0.12, -1.15), (0.75, 0.95, -0.55), "wood", "bkl")
    for i in range(4):
        roll(s, (-1.55, 1.02 + 0.02 * i, -0.65 - i * 0.15), (0.45, 1.02 + 0.02 * i, -0.68 - i * 0.15), 0.07, CLOTHS[i], CLOTHS[i], 8)
    for i, tone in enumerate(("cloth_rose", "cloth_teal", "cloth_gold", "cloth_blue")):
        x = 0.98 + i * 0.22
        n = 6
        for k in range(n):   # Lengths of cloth tumble from a rail in soft folds.
            y0, y1 = 2.6 - k * 0.38, 2.6 - (k + 1) * 0.38
            for m in range(4):
                a, b = x + m * 0.05, x + (m + 1) * 0.05
                za, zb = -0.35 + 0.035 * (m % 2), -0.35 + 0.035 * ((m + 1) % 2)
                s.face([(a, y1, za), (b, y1, zb), (b, y0, zb), (a, y0, za)], tone, None, True)
                s.face([(b, y1, zb - 0.01), (a, y1, za - 0.01), (a, y0, za - 0.01), (b, y0, zb - 0.01)], tone, None, True)
    s.box((-1.85, 2.6, -0.36), (1.85, 2.64, -0.32), "wood")
    return s


def stall_sweets():
    """Gaz, sohan and other sweets on trays, with stacked gift boxes."""
    s, pick = Shape("stall_sweets"), random.Random(30)
    s.box((-1.75, 0.12, -0.95), (1.75, 0.92, -0.25), "tile_star", "bkl")
    s.box((-1.80, 0.92, -1.0), (1.80, 0.97, -0.20), "stone")
    for i in range(5):
        x = -1.38 + i * 0.69
        s.box((x - 0.29, 0.97, -0.90), (x + 0.29, 1.0, -0.30), "brass", "b")
        tone = ("sweet_white", "sweet_brown", "pistachio", "sweet_white", "turmeric")[i]
        for a in range(4):
            for b in range(3):
                for c in range(2 if (a + b) % 2 else 1):
                    px, pz = x - 0.21 + a * 0.14, -0.78 + b * 0.18
                    s.box((px - 0.05, 1.0 + c * 0.05, pz - 0.05), (px + 0.05, 1.05 + c * 0.05, pz + 0.05), tone, "b")
    for shelf in (1.35, 1.85, 2.35):
        s.box((-1.75, shelf - 0.03, -DEEP), (1.75, shelf, -DEEP + 0.36), "wood", "klr")
        for i in range(8):
            h = pick.uniform(0.10, 0.30)
            x = -1.52 + i * 0.435
            s.box((x - 0.17, shelf, -DEEP + 0.04), (x + 0.17, shelf + h, -DEEP + 0.32), pick.choice(("tile_vine", "cloth_gold", "cloth_teal", "cloth_red", "cloth_cream")), "bk")
    return s


def bazaar_lamp():
    """A pierced brass lamp on a chain. Hangs from its own origin."""
    s = Shape("bazaar_lamp")
    s.box((-0.008, -1.6, -0.008), (0.008, 0, 0.008), "brass", "tb")
    s.lathe([(0.0, -2.28), (0.04, -2.24), (0.10, -2.18), (0.17, -2.05), (0.17, -1.98)], (0, 0, 0), "brass", 10)
    s.lathe([(0.16, -1.98), (0.18, -1.90), (0.15, -1.80)], (0, 0, 0), "lamp", 10)
    s.lathe([(0.17, -1.80), (0.10, -1.72), (0.05, -1.66), (0.0, -1.58)], (0, 0, 0), "brass", 10)
    return s


def hotel():
    """The hotel across the plaza: three floors around a tiled doorway."""
    s = Shape("hotel")
    gateway(s, 0, 0, 9, 12.5, 2.2, 3.4, 1.6, wall="tile_star", band=0.6, back=8, niches=False)
    for side in (-1, 1):
        for i in range(3):
            cx = side * (4.5 + 2.0 + i * 4.0)
            a, b = cx - 2, cx + 2
            s.box((a, 0, -0.05), (b, 0.9, 0.10), "stone", "bk")
            for f in range(3):
                y = 0.9 + f * 3.45
                e = 1.12
                s.face([(a, y, 0), (cx - e, y, 0), (cx - e, y + 3.45, 0), (a, y + 3.45, 0)], "brick")
                s.face([(cx + e, y, 0), (b, y, 0), (b, y + 3.45, 0), (cx + e, y + 3.45, 0)], "brick")
                s.face([(cx - e, y + 2.95, 0), (cx + e, y + 2.95, 0), (cx + e, y + 3.45, 0), (cx - e, y + 3.45, 0)], "brick")
                niche(s, cx, y, 0.9, 1.85, 2.95, 0, "glass_lit" if (i + f) % 2 else "wood", 0.22, 0.4)
                s.box((cx - 1.0, y, -0.4), (cx + 1.0, y + 0.09, 0.28), "stone", "k")
            s.face([(a, 11.25, 0), (b, 11.25, 0), (b, 11.7, 0), (a, 11.7, 0)], "tile_star")
        a, b = sorted((side * 16.5, side * 20.5))
        s.face([(a, 0, 0), (b, 0, 0), (b, 11.7, 0), (a, 11.7, 0)], "brick")
        x0, x1 = sorted((side * 4.5, side * 20.5))
        s.box((x0, 11.7, -8), (x1, 12.0, 0.2), "stone")
    return s


if __name__ == "__main__":
    names = [bazaar_bay, stall_rugs, stall_spices, stall_copper, stall_fabric, stall_sweets, bazaar_lamp, skylight_cap, light_shaft, hotel]
    parts = [(f.__name__, f, 0.0, ["bazaar_bay"] if f.__name__.startswith("stall") else []) for f in names]
    parts += [("vault", lambda: vault("vault", False), 0.0, []), ("vault_skylight", lambda: vault("vault_skylight", True), 0.0, [])]
    run(SCRIPT, parts, no_bake=("light_shaft", "skylight_cap", "vault", "vault_skylight", "bazaar_lamp"), size=512)
