"""Models rooms, furniture, food and drink for the restaurant and the cafe.
Rooms are built from wall pieces 2.5 m wide whose front (+Z) faces the room.

Run:  blender --background --python tools/assets/interior_kit.py
"""
import math, os, random, sys
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bazaar_kit import roll
from kit_runner import run
from meshkit import Shape, persian_arch

SCRIPT = "tools/assets/interior_kit.py"
W, H = 1.25, 4.0


def wall_base(s, arch, spring, z_back, fill, dado=True):
    """Tiled dado below, plaster above, with an arched opening in the middle.
    arch None means a plain wall."""
    low = 1.05 if dado else 0.0
    if dado:
        s.face([(-W, 0, 0), (W, 0, 0), (W, 0.16, 0), (-W, 0.16, 0)], "stone")
        s.face([(-W, 0.16, 0), (W, 0.16, 0), (W, low, 0), (-W, low, 0)], "tile_star")
        s.box((-W, low, 0), (W, low + 0.07, 0.05), "wood", "klr")
        low += 0.07
    if arch is None:
        s.face([(-W, low, 0), (W, low, 0), (W, H, 0), (-W, H, 0)], "plaster")
    else:
        placed = [(x, y + low) for x, y in arch]
        half, feet = arch[-1][0], low + spring
        for side in (-1, 1):
            a, b = sorted((side * W, side * half))
            s.face([(a, low, 0), (b, low, 0), (b, feet, 0), (a, feet, 0)], "plaster")
        s.wall_with_arch(-W, W, feet, H, 0, [p for p in placed if p[1] >= feet - 1e-6], "plaster")
        s.sweep(placed, 0, -z_back, "plaster", True)
        s.fill_arch(placed, low, -z_back, fill)
        s.face([(-half, low, 0), (half, low, 0), (half, low, -z_back), (-half, low, -z_back)], "stone")
        s.rope(placed, 0, 0.03, "glaze", 4)
    s.box((-W, H - 0.35, 0), (W, H - 0.12, 0.03), "tile_vine", "klr")
    s.box((-W, H - 0.12, 0), (W, H, 0.10), "wood", "klr")


def room_plain():
    s = Shape("room_plain")
    wall_base(s, None, 0, 0, None)
    return s


def room_niche():
    """An alcove with pottery, as in old Isfahan houses."""
    s = Shape("room_niche")
    wall_base(s, persian_arch(0.72, 1.15), 1.15, 0.30, "plaster_lit")
    vase = [(0.0, 0.0), (0.07, 0.0), (0.13, 0.12), (0.135, 0.22), (0.08, 0.34), (0.045, 0.42), (0.07, 0.48)]
    bowl = [(0.0, 0.0), (0.06, 0.0), (0.07, 0.02), (0.16, 0.10), (0.18, 0.16), (0.16, 0.15), (0.0, 0.04)]
    s.lathe(vase, (-0.36, 1.12, -0.15), "glaze_lapis", 14)
    s.lathe(vase, (0.36, 1.12, -0.15), "glaze", 14)
    s.lathe(bowl, (0.0, 1.12, -0.15), "copper", 14)
    return s


def room_window():
    """An orosi: a wooden lattice window with coloured glass."""
    s = Shape("room_window")
    half, spring = 0.95, 1.35
    arch = persian_arch(half, spring)
    wall_base(s, arch, spring, 0.12, "stained_gold")
    low, apex = 1.12, max(p[1] for p in arch)

    def inside(x, y):
        right = arch[len(arch) // 2:]
        if y <= spring:
            return abs(x) <= half
        for (ax, ay), (bx, by) in zip(right, right[1:]):
            if by <= y <= ay:
                return abs(x) <= ax + (bx - ax) * (ay - y) / max(ay - by, 1e-6)
        return False
    tones = ("stained_red", "stained_blue", "stained_gold", "stained_green")
    step = 0.19
    for i in range(-5, 6):
        for j in range(12):
            x, y = i * step + (step / 2 if j % 2 else 0), 0.10 + j * step
            r = step * 0.52
            points = [(x, y - r), (x + r, y), (x, y + r), (x - r, y)]
            if all(inside(px, py) and py > 0 for px, py in points):
                s.face([(px, py + low, -0.105) for px, py in points], tones[(i * 2 + j * 3) % 4])
    s.rope([(x * 0.97, y * 0.985 + low) for x, y in arch], -0.10, 0.045, "wood", 4)
    for x in (-half / 3, half / 3):
        s.box((x - 0.022, low, -0.11), (x + 0.022, low + spring + 0.35, -0.06), "wood", "k")
    for y in (0.62, spring):
        s.box((-half, low + y - 0.022, -0.11), (half, low + y + 0.022, -0.06), "wood", "k")
    return s


def room_door():
    s = Shape("room_door")
    s.face([(-W, 0, 0), (-0.85, 0, 0), (-0.85, 2.6, 0), (-W, 2.6, 0)], "plaster")
    s.face([(0.85, 0, 0), (W, 0, 0), (W, 2.6, 0), (0.85, 2.6, 0)], "plaster")
    s.face([(-W, 2.6, 0), (W, 2.6, 0), (W, H, 0), (-W, H, 0)], "plaster")
    s.sweep([(-0.85, 0), (-0.85, 2.6), (0.85, 2.6), (0.85, 0)], 0, -0.16, "wood")
    for side in (-1, 1):
        a, b = sorted((side * 0.01, side * 0.85))
        s.face([(a, 0, -0.14), (b, 0, -0.14), (b, 2.6, -0.14), (a, 2.6, -0.14)], "wood")
        for y0, y1 in ((0.15, 0.95), (1.08, 1.62), (1.75, 2.45)):
            s.box((a + 0.12, y0, -0.14), (b - 0.12, y1, -0.105), "wood", "k")
        s.lathe([(0.0, 0.0), (0.04, 0.01), (0.05, 0.05), (0.0, 0.09)], (side * 0.12, 1.02, -0.08), "brass", 8)
    s.box((-W, H - 0.35, 0), (W, H - 0.12, 0.03), "tile_vine", "klr")
    s.box((-W, H - 0.12, 0), (W, H, 0.10), "wood", "klr")
    return s


def room_ceiling():
    """A square of beamed ceiling, 2.5 m across, seen from below."""
    s = Shape("room_ceiling")
    s.face([(-W, 0.0, -W), (W, 0.0, -W), (W, 0.0, W), (-W, 0.0, W)], "plaster")
    for i in range(3):
        x = -W + 0.42 + i * 0.83
        s.box((x - 0.07, -0.20, -W), (x + 0.07, 0.0, W), "wood", "tkf")
    return s


def dining_table():
    s = Shape("dining_table")
    s.box((-0.70, 0.72, -0.45), (0.70, 0.76, 0.45), "wood")
    for x in (-0.60, 0.60):
        for z in (-0.36, 0.36):
            s.box((x - 0.035, 0, z - 0.035), (x + 0.035, 0.72, z + 0.035), "wood", "tb")
    s.box((-0.60, 0.64, -0.36), (0.60, 0.72, 0.36), "wood", "tb")
    # A runner of printed cotton (ghalamkar) hangs over both ends.
    s.face([(-0.71, 0.765, 0.17), (0.71, 0.765, 0.17), (0.71, 0.765, -0.17), (-0.71, 0.765, -0.17)], "tile_cream")
    for side in (-1, 1):
        c = [(side * 0.712, 0.56, 0.17), (side * 0.712, 0.56, -0.17), (side * 0.712, 0.765, -0.17), (side * 0.712, 0.765, 0.17)]
        s.face(c if side > 0 else c[::-1], "tile_cream")
    return s


def chair():
    s = Shape("chair")
    s.box((-0.21, 0.42, -0.21), (0.21, 0.455, 0.21), "wood")
    s.box((-0.19, 0.455, -0.19), (0.19, 0.485, 0.19), "cloth_red", "b")
    for x in (-0.185, 0.185):
        s.box((x - 0.018, 0, 0.17), (x + 0.018, 0.42, 0.205), "wood", "tb")
        s.box((x - 0.018, 0, -0.21), (x + 0.018, 0.95, -0.175), "wood", "b")
    for y in (0.60, 0.74, 0.88):
        s.box((-0.17, y, -0.205), (0.17, y + 0.06, -0.185), "wood", "lr")
    return s


def takht():
    """A low wooden platform with a rail, a rug and bolsters."""
    s = Shape("takht")
    s.box((-1.8, 0.30, -0.95), (1.8, 0.42, 0.95), "wood")
    for x in (-1.65, 1.65):
        for z in (-0.8, 0.8):
            s.lathe([(0.07, 0), (0.05, 0.10), (0.08, 0.20), (0.06, 0.30)], (x, 0, z), "wood", 8)
    s.face([(-1.72, 0.43, 0.93), (1.72, 0.43, 0.93), (1.72, 0.43, -0.88), (-1.72, 0.43, -0.88)], "rug_red", [(0, 0), (0, 1), (1, 1), (1, 0)])
    s.face([(-1.72, 0.22, 0.965), (1.72, 0.22, 0.965), (1.72, 0.43, 0.955), (-1.72, 0.43, 0.955)], "rug_red", [(0, 0), (0, 1), (0.1, 1), (0.1, 0)])
    for x in (-1.76, 1.76):
        s.box((x - 0.03, 0.42, -0.95), (x + 0.03, 0.80, -0.89), "wood", "b")
        s.box((x - 0.03, 0.42, 0.35), (x + 0.03, 0.80, 0.41), "wood", "b")
        s.box((x - 0.03, 0.74, -0.95), (x + 0.03, 0.80, 0.41), "wood")
        for i in range(6):
            s.box((x - 0.012, 0.42, -0.75 + i * 0.19), (x + 0.012, 0.74, -0.726 + i * 0.19), "wood", "tb")
    s.box((-1.76, 0.74, -0.95), (1.76, 0.80, -0.89), "wood")
    for i in range(17):
        s.box((-1.61 + i * 0.2, 0.42, -0.93), (-1.586 + i * 0.2, 0.74, -0.905), "wood", "tb")
    for x, tone in ((-1.15, "cloth_red"), (0, "cloth_teal"), (1.15, "cloth_red")):
        roll(s, (x - 0.48, 0.56, -0.74), (x + 0.48, 0.56, -0.74), 0.13, tone, "cloth_gold", 12)
    return s


def samovar():
    """The brass urn that keeps tea hot all day, with its pot on top."""
    s = Shape("samovar")
    s.lathe([(0.17, 0), (0.17, 0.03), (0.10, 0.06), (0.075, 0.13), (0.10, 0.17), (0.17, 0.24), (0.185, 0.38), (0.18, 0.50), (0.12, 0.55), (0.14, 0.57), (0.08, 0.60), (0.07, 0.66), (0.10, 0.68)], (0, 0, 0), "brass", 18)
    s.lathe([(0.0, 0.68), (0.05, 0.68), (0.085, 0.73), (0.08, 0.79), (0.03, 0.83), (0.015, 0.86), (0.0, 0.87)], (0, 0, 0), "china", 14)
    for side in (-1, 1):
        start = len(s.points)
        s.rope([(0.0, -0.08), (0.06, -0.08), (0.09, 0.0), (0.06, 0.08), (0.0, 0.08)], 0, 0.014, "brass", 5)
        s.turned(start, Matrix.Translation((side * 0.175, 0.40, 0)) @ Matrix.Scale(side, 4, (1, 0, 0)))
    s.box((-0.012, 0.225, 0.165), (0.012, 0.25, 0.26), "brass")
    s.box((-0.008, 0.25, 0.225), (0.008, 0.29, 0.241), "brass")
    s.box((-0.03, 0.29, 0.228), (0.03, 0.30, 0.238), "brass")
    return s


def tea_glass(s, x, y, z):
    """The slim-waisted glass Iranians drink tea from, on a saucer."""
    s.lathe([(0.0, 0.004), (0.035, 0.0), (0.062, 0.012), (0.060, 0.014), (0.0, 0.006)], (x, y, z), "china", 12)
    s.lathe([(0.0, 0.008), (0.024, 0.01), (0.027, 0.03), (0.020, 0.048), (0.026, 0.070), (0.0, 0.070)], (x, y, z), "tea", 10)
    s.lathe([(0.0265, 0.070), (0.029, 0.082)], (x, y, z), "china", 10)


def tea_tray():
    s = Shape("tea_tray")
    s.lathe([(0.0, 0.004), (0.19, 0.0), (0.215, 0.02), (0.21, 0.022), (0.0, 0.008)], (0, 0, 0), "brass", 20)
    for x, z in ((-0.08, 0.05), (0.09, 0.04), (0.0, -0.10)):
        tea_glass(s, x, 0.008, z)
    s.lathe([(0.0, 0), (0.03, 0), (0.05, 0.035), (0.0, 0.03)], (0.02, 0.008, 0.12), "glaze", 10)
    return s


def kebab_plate():
    """Rice with two skewers of minced kebab and grilled tomato."""
    s, pick = Shape("kebab_plate"), random.Random(2)
    s.lathe([(0.0, 0.006), (0.09, 0.0), (0.155, 0.022), (0.150, 0.026), (0.09, 0.008), (0.0, 0.010)], (0, 0, 0), "china", 20)
    s.lathe([(0.085, 0), (0.075, 0.022), (0.045, 0.042), (0.0, 0.050)], (-0.035, 0.010, 0.0), "rice", 14)
    s.lathe([(0.024, 0), (0.015, 0.010), (0.0, 0.014)], (-0.035, 0.056, 0.0), "turmeric", 8)
    for x in (0.045, 0.085):
        roll(s, (x, 0.030, -0.085), (x, 0.030, 0.085), 0.014, "kebab", "kebab", 7)
    for x, z in ((-0.02, 0.095), (0.02, 0.10)):
        s.lathe([(0.0, 0.0), (0.020, 0.006), (0.021, 0.018), (0.012, 0.030), (0.0, 0.032)], (x, 0.014, z), "tomato", 9)
    return s


def stew_bowl():
    """Herb stew (ghormeh sabzi)."""
    s = Shape("stew_bowl")
    s.lathe([(0.0, 0.01), (0.04, 0.0), (0.075, 0.03), (0.088, 0.055), (0.083, 0.055), (0.0, 0.048)], (0, 0, 0), "glaze_lapis", 16)
    s.lathe([(0.080, 0.050), (0.0, 0.056)], (0, 0, 0), "herbs", 14)
    return s


def drink_jug():
    """A jug of dugh, the minty yogurt drink, with a glass."""
    s = Shape("drink_jug")
    s.lathe([(0.0, 0.0), (0.05, 0.0), (0.062, 0.05), (0.055, 0.12), (0.042, 0.17), (0.05, 0.20), (0.0, 0.185)], (0, 0, 0), "china", 14)
    s.lathe([(0.0, 0.0), (0.028, 0.0), (0.034, 0.10), (0.0, 0.095)], (0.12, 0, 0.03), "cloth_cream", 10)
    return s


def bread_basket():
    s = Shape("bread_basket")
    s.lathe([(0.0, 0.005), (0.10, 0.0), (0.14, 0.05), (0.135, 0.055), (0.10, 0.012), (0.0, 0.012)], (0, 0, 0), "sack", 14)
    for i in range(4):
        start = len(s.points)
        s.box((-0.10, 0, -0.07), (0.10, 0.008, 0.07), "sweet_white")
        s.turned(start, Matrix.Translation((0, 0.03 + i * 0.012, 0)) @ Matrix.Rotation(0.4 * i, 4, "Y") @ Matrix.Rotation(0.15, 4, "Z"))
    return s


def cafe_counter():
    """A tiled bar 4 m long with a glass cake case."""
    s = Shape("cafe_counter")
    s.box((-2.0, 0.0, -0.35), (2.0, 1.02, 0.35), "tile_vine", "bt")
    s.box((-2.03, 0.0, -0.36), (2.03, 0.10, 0.37), "wood", "b")
    s.box((-2.06, 1.02, -0.42), (2.06, 1.08, 0.44), "wood")
    x0, x1 = 0.85, 1.85
    for x in (x0, x1):
        for z in (-0.28, 0.28):
            s.box((x - 0.012, 1.08, z - 0.012), (x + 0.012, 1.52, z + 0.012), "brass", "b")
    s.box((x0 - 0.02, 1.52, -0.30), (x1 + 0.02, 1.545, 0.30), "wood")
    s.box((x0, 1.29, -0.27), (x1, 1.30, 0.27), "glass")
    for x, y, tone, top in ((1.05, 1.09, "coffee", "sweet_white"), (1.38, 1.09, "sweet_white", "tomato"), (1.68, 1.09, "sweet_brown", "sweet_white"), (1.15, 1.31, "pistachio", "sweet_white"), (1.55, 1.31, "coffee", "sweet_brown")):
        s.lathe([(0.13, 0), (0.13, 0.01), (0.0, 0.012)], (x, y, 0), "china", 14)
        s.lathe([(0.105, 0.01), (0.105, 0.10), (0.0, 0.10)], (x, y, 0), tone, 14)
        s.lathe([(0.107, 0.085), (0.095, 0.112), (0.0, 0.114)], (x, y, 0), top, 14)
    return s


def espresso_machine():
    s = Shape("espresso_machine")
    s.box((-0.38, 0.06, -0.26), (0.38, 0.16, 0.26), "steel", "b")
    s.box((-0.38, 0.16, -0.26), (0.38, 0.50, -0.02), "steel", "b")
    s.box((-0.40, 0.38, -0.26), (0.40, 0.52, 0.20), "cart_paint")
    s.box((-0.36, 0.52, -0.22), (0.36, 0.56, 0.16), "brass", "b")
    for x in (-0.19, 0.19):
        s.lathe([(0.045, 0.30), (0.05, 0.32), (0.05, 0.38)], (x, 0, 0.12), "steel", 12)
        s.box((x - 0.012, 0.31, 0.14), (x + 0.012, 0.335, 0.32), "wood")
        s.lathe([(0.0, 0.165), (0.025, 0.165), (0.036, 0.215), (0.0, 0.205)], (x, 0, 0.13), "china", 10)
    for x in (-0.30, -0.20, 0.20, 0.30):
        s.lathe([(0.0, 0.0), (0.03, 0.0), (0.04, 0.05), (0.0, 0.045)], (x, 0.56, -0.05), "china", 10)
    for x in (-0.35, 0.35):
        s.box((x - 0.02, 0, -0.2), (x + 0.02, 0.06, 0.2), "iron", "tb")
        s.box((x - 0.006, 0.18, 0.21), (x + 0.006, 0.40, 0.222), "steel")
    return s


def cafe_table():
    s = Shape("cafe_table")
    s.lathe([(0.36, 0.72), (0.37, 0.735), (0.36, 0.75), (0.0, 0.75)], (0, 0, 0), "stone", 24)
    s.lathe([(0.0, 0.70), (0.36, 0.72)][::-1], (0, 0, 0), "wood", 16)
    s.lathe([(0.24, 0.0), (0.24, 0.02), (0.05, 0.05), (0.03, 0.12), (0.03, 0.66), (0.10, 0.71)], (0, 0, 0), "iron", 12)
    return s


def coffee_cup():
    """Turkish coffee in a small cup, with a slice of cake."""
    s = Shape("coffee_cup")
    s.lathe([(0.0, 0.004), (0.04, 0.0), (0.068, 0.012), (0.0, 0.006)], (0, 0, 0), "glaze", 14)
    s.lathe([(0.0, 0.008), (0.022, 0.01), (0.034, 0.05), (0.031, 0.05), (0.0, 0.042)], (0, 0, 0), "china", 12)
    s.lathe([(0.030, 0.044), (0.0, 0.0445)], (0, 0, 0), "coffee", 12)
    s.lathe([(0.0, 0.004), (0.06, 0.0), (0.085, 0.012), (0.0, 0.006)], (0.20, 0, 0.03), "china", 14)
    s.box((0.165, 0.008, 0.0), (0.235, 0.065, 0.055), "sweet_brown", "b")
    s.box((0.163, 0.065, -0.002), (0.237, 0.075, 0.057), "sweet_white", "b")
    return s


def back_shelf():
    """Shelves behind the bar: jars of beans, cups and pots."""
    s, pick = Shape("back_shelf"), random.Random(17)
    for y in (1.35, 1.85, 2.35):
        s.box((-1.9, y - 0.035, 0.0), (1.9, y, 0.30), "wood", "k")
        for i in range(12):
            x = -1.72 + i * 0.313
            kind = pick.randrange(3)
            if kind == 0:
                s.lathe([(0.0, 0), (0.075, 0), (0.08, 0.20), (0.06, 0.23), (0.0, 0.25)], (x, y, 0.15), pick.choice(("coffee", "sweet_brown", "herbs", "sumac")), 10)
            elif kind == 1:
                for k in range(3):
                    s.lathe([(0.0, 0), (0.035, 0), (0.05, 0.06), (0.0, 0.055)], (x, y + k * 0.045, 0.15), ("china", "glaze", "china")[k], 10)
            else:
                s.lathe([(0.0, 0), (0.07, 0), (0.05, 0.05), (0.09, 0.14), (0.04, 0.24), (0.05, 0.28), (0.0, 0.30)], (x, y, 0.15), pick.choice(("copper", "brass")), 12)
    return s


def one_gaz_box(s, x, y, z, tone):
    s.box((x - 0.14, y, z - 0.10), (x + 0.14, y + 0.085, z + 0.10), tone, "b")
    s.box((x - 0.143, y + 0.055, z - 0.103), (x + 0.143, y + 0.088, z + 0.103), "cloth_gold", "b")
    s.lathe([(0.055, 0.0), (0.05, 0.004), (0.0, 0.005)], (x, y + 0.088, z), "sweet_white", 12)


def gaz_box():
    s = Shape("gaz_box")
    one_gaz_box(s, 0, 0, 0, "glaze")
    return s


def gaz_plate():
    """Round white pieces of gaz, studded with pistachios."""
    s, pick = Shape("gaz_plate"), random.Random(6)
    s.lathe([(0.0, 0.006), (0.09, 0.0), (0.17, 0.022), (0.165, 0.026), (0.09, 0.008), (0.0, 0.010)], (0, 0, 0), "glaze_lapis", 20)
    for i in range(10):
        r, a = (0.05, i * 2.1) if i < 3 else (0.115, i * 0.9)
        x, z = r * math.cos(a), r * math.sin(a)
        s.lathe([(0.030, 0.0), (0.033, 0.010), (0.028, 0.026), (0.0, 0.028)], (x, 0.012, z), "sweet_white", 10)
        for k in range(3):
            dx, dz = pick.uniform(-0.016, 0.016), pick.uniform(-0.016, 0.016)
            s.lathe([(0.007, 0.0), (0.004, 0.005), (0.0, 0.006)], (x + dx, 0.038, z + dz), "pistachio", 5)
    return s


def gaz_shelf():
    """Wall shelves stacked with boxes of gaz."""
    s, pick = Shape("gaz_shelf"), random.Random(8)
    for y in (1.30, 1.80, 2.30):
        s.box((-3.1, y - 0.035, 0.0), (3.1, y, 0.30), "wood", "k")
        for i in range(17):
            for k in range(pick.randrange(1, 4)):
                one_gaz_box(s, -2.88 + i * 0.36, y + k * 0.09, 0.15, ("glaze", "cloth_cream", "glaze_lapis", "cloth_rose")[(i // 2 + k) % 4])
    return s


def shake_glass():
    """Pistachio shakes on the vendor's cart."""
    s = Shape("shake_glass")
    for x, z in ((0.0, 0.0), (0.13, 0.05), (0.04, 0.14)):
        s.lathe([(0.0, 0.0), (0.03, 0.0), (0.042, 0.15), (0.0, 0.152)], (x, 0, z), "pistachio", 12)
        s.lathe([(0.044, 0.148), (0.036, 0.175), (0.015, 0.195), (0.0, 0.20)], (x, 0, z), "sweet_white", 12)
        s.box((x + 0.012, 0.15, z - 0.004), (x + 0.020, 0.27, z + 0.004), "cloth_red")
    return s


def rug_pile():
    """Folded rugs, one on top of another."""
    s, pick = Shape("rug_pile"), random.Random(12)
    for i in range(8):
        y, tone = i * 0.095, ("rug_red", "rug_navy", "rug_cream", "rug_turquoise", "rug_green")[(i * 2) % 5]
        x0, x1 = -0.70 + pick.uniform(-0.04, 0.04), 0.70 + pick.uniform(-0.04, 0.04)
        roll(s, (x0, y + 0.047, 0.42), (x1, y + 0.047, 0.42), 0.047, tone, tone, 8)
        s.box((x0, y, -0.45), (x1, y + 0.094, 0.42), tone)
    return s


def rug_rolls():
    """Rolled rugs leaning against the wall."""
    s = Shape("rug_rolls")
    for i in range(6):
        tone = ("rug_navy", "rug_turquoise", "rug_red", "rug_cream", "rug_green", "rug_red")[i]
        x = -0.68 + i * 0.27
        roll(s, (x, 0.02, 0.30 - 0.05 * (i % 2)), (x + 0.03, 1.75 - 0.14 * (i % 3), -0.22), 0.115, tone, "cloth_cream", 10)
    return s


def reception_desk():
    s = Shape("reception_desk")
    s.box((-2.0, 0.0, -0.35), (2.0, 1.05, 0.35), "wood", "bt")
    for i in range(5):
        s.box((-1.86 + i * 0.76, 0.18, 0.35), (-1.18 + i * 0.76, 0.92, 0.372), "tile_star", "k")
    s.box((-2.06, 1.05, -0.42), (2.06, 1.11, 0.44), "stone")
    s.box((-2.03, 0.0, -0.36), (2.03, 0.10, 0.39), "stone", "b")
    # A bell, a guest book and a vase.
    s.lathe([(0.055, 1.11), (0.05, 1.125), (0.045, 1.15), (0.02, 1.17), (0.0, 1.18)], (0.75, 0, 0.12), "brass", 14)
    s.box((-0.95, 1.11, -0.02), (-0.50, 1.135, 0.28), "leather")
    s.box((-0.93, 1.135, 0.0), (-0.52, 1.142, 0.26), "china", "b")
    s.lathe([(0.0, 1.11), (0.05, 1.11), (0.09, 1.21), (0.04, 1.33), (0.06, 1.38)], (1.6, 0, 0.0), "glaze_lapis", 14)
    return s


def key_board():
    """Room keys on hooks, with pigeonholes below."""
    s = Shape("key_board")
    s.box((-1.25, 1.30, 0.0), (1.25, 2.75, 0.05), "wood", "k")
    s.box((-1.31, 2.75, 0.0), (1.31, 2.83, 0.09), "wood", "k")
    s.box((-1.31, 1.22, 0.0), (1.31, 1.30, 0.09), "wood", "k")
    for row in range(3):
        for i in range(8):
            x, y = -1.05 + i * 0.30, 2.58 - row * 0.45
            s.box((x - 0.09, y - 0.30, 0.05), (x + 0.09, y + 0.04, 0.056), "cloth_cream", "k")
            s.box((x - 0.008, y - 0.01, 0.05), (x + 0.008, y + 0.008, 0.09), "brass", "k")
            if (row * 3 + i) % 4:
                s.lathe([(0.026, -0.006), (0.030, 0.0), (0.026, 0.006), (0.0, 0.006)], (x, y - 0.03, 0.08), "brass", 10)
                s.box((x - 0.007, y - 0.17, 0.072), (x + 0.007, y - 0.05, 0.084), "brass")
                s.box((x - 0.028, y - 0.25, 0.066), (x + 0.028, y - 0.17, 0.090), "cloth_red")
    return s


def sofa():
    s = Shape("sofa")
    s.box((-1.05, 0.10, -0.40), (1.05, 0.30, 0.40), "wood", "b")
    for x in (-0.95, 0.95):
        for z in (-0.32, 0.32):
            s.box((x - 0.04, 0, z - 0.04), (x + 0.04, 0.10, z + 0.04), "wood", "tb")
    for i in range(2):
        s.box((-0.90 + i * 0.91, 0.30, -0.24), (-0.01 + i * 0.91, 0.45, 0.42), "cloth_teal", "b")
    s.box((-1.05, 0.30, -0.42), (1.05, 0.88, -0.22), "cloth_teal", "b")
    for side in (-1, 1):
        a, b = sorted((side * 0.91, side * 1.08))
        s.box((a, 0.30, -0.42), (b, 0.62, 0.40), "cloth_teal", "b")
        s.box((a, 0.62, -0.42), (b, 0.66, 0.42), "wood")
    s.box((-0.82, 0.45, -0.22), (-0.44, 0.76, -0.12), "rug_red", "b")
    return s


def suitcase():
    s = Shape("suitcase")
    s.box((-0.28, 0.03, -0.11), (0.28, 0.62, 0.11), "leather")
    for x in (-0.17, 0.17):
        s.box((x - 0.02, 0.025, -0.115), (x + 0.02, 0.625, 0.115), "wood")
    s.box((-0.08, 0.62, -0.015), (-0.06, 0.70, 0.015), "iron", "b")
    s.box((0.06, 0.62, -0.015), (0.08, 0.70, 0.015), "iron", "b")
    s.box((-0.08, 0.69, -0.015), (0.08, 0.71, 0.015), "leather")
    return s


def pendant_lamp():
    """Hangs from its own origin on the ceiling."""
    s = Shape("pendant_lamp")
    s.box((-0.006, -0.95, -0.006), (0.006, 0, 0.006), "iron", "tb")
    s.lathe([(0.24, -1.22), (0.23, -1.14), (0.12, -1.02), (0.03, -0.96), (0.0, -0.93)], (0, 0, 0), "copper", 16)
    s.lathe([(0.0, -0.98), (0.11, -1.04), (0.225, -1.20)], (0, 0, 0), "brass", 16)
    s.lathe([(0.0, -1.24), (0.05, -1.21), (0.07, -1.15), (0.04, -1.08)], (0, 0, 0), "bulb", 10)
    return s


def pot_plant():
    s, pick = Shape("pot_plant"), random.Random(4)
    s.lathe([(0.15, 0), (0.17, 0.03), (0.21, 0.30), (0.23, 0.32), (0.23, 0.37), (0.19, 0.37), (0.0, 0.33)], (0, 0, 0), "glaze", 14)
    for i in range(16):
        a, size = i * 2.4, pick.uniform(0.22, 0.32)
        out = Vector((math.cos(a), pick.uniform(0.2, 0.9), math.sin(a))).normalized()
        c = Vector((0.12 * math.cos(a), 0.50 + 0.045 * i, 0.12 * math.sin(a)))
        side = out.cross(Vector((0, 1, 0))).normalized() * size
        up = side.cross(out).normalized() * size
        s.face([c - side - up, c + side - up, c + side + up, c - side + up], "leaves", [(0, 0), (1, 0), (1, 1), (0, 1)])
    return s


if __name__ == "__main__":
    parts = [room_plain, room_niche, room_window, room_door, room_ceiling, dining_table, chair, takht, samovar, tea_tray, kebab_plate, stew_bowl,
             drink_jug, bread_basket, cafe_counter, espresso_machine, cafe_table, coffee_cup, back_shelf, pendant_lamp, pot_plant,
             gaz_box, gaz_plate, gaz_shelf, shake_glass,
             rug_pile, rug_rolls, reception_desk, key_board, sofa, suitcase]
    run(SCRIPT, [(f.__name__, f, 0.0, []) for f in parts], no_bake=("room_ceiling", "tea_tray", "kebab_plate", "stew_bowl", "drink_jug", "bread_basket", "coffee_cup", "pendant_lamp", "pot_plant", "gaz_box", "gaz_plate", "gaz_shelf", "shake_glass", "suitcase"), size=256)
