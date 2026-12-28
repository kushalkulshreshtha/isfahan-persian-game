"""Models the four landmarks of the square as recognisable impressions, not
replicas. Each one's origin is on the ground at the middle of its front, which
faces +Z.

Run:  blender --background --python tools/assets/landmarks.py
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_runner import run
from meshkit import Shape, persian_arch

SCRIPT = "tools/assets/landmarks.py"


def moved(curve, dx, dy=0.0):
    return [(x + dx, y + dy) for x, y in curve]


def half_width_at(arch, height):
    """How far the arch stands from its centre at a given height."""
    right = arch[len(arch) // 2:]
    for (ax, ay), (bx, by) in zip(right, right[1:]):
        if by <= height <= ay:
            return ax + (bx - ax) * (ay - height) / max(ay - by, 1e-6)
    return 0.0


def iwan(s, cx, z, half, spring, depth, wall, vault, door=True, y=0.0, sides=10):
    """A great porch: a many-sided recess closed by tiers of small facets, the
    honeycomb vaulting (muqarnas) of Persian gateways."""
    arch = persian_arch(half, spring)
    apex = max(p[1] for p in arch)

    def ring(height, inset=0.0, zigzag=0.0):
        r = max(half_width_at(arch, height) - inset, 0.02) if height > spring else half
        points = []
        for k in range(sides * 2 + 1):
            a = math.pi * k / (sides * 2)
            squeeze = 1 - (zigzag if k % 2 else 0)
            d = depth * (r / half) ** 0.8 * squeeze
            points.append((cx + r * math.cos(a) * (squeeze if 0 < k < sides * 2 else 1), y + height, z - d * math.sin(a)))
        return points

    def join(low, high, material, v0, v1):
        travelled = 0.0
        for k in range(len(low) - 1):
            step = math.dist(low[k], low[k + 1])
            uv = [(-(travelled + step), v0), (-travelled, v0), (-travelled, v1), (-(travelled + step), v1)]
            s.face([low[k + 1], low[k], high[k], high[k + 1]], material, uv)
            travelled += step

    dado = min(1.6, spring * 0.25)
    join(ring(0), ring(dado), "stone", 0, dado)
    join(ring(dado), ring(spring), wall, dado, spring)
    tiers = 7
    low = ring(spring)
    for i in range(tiers):
        h0, h1 = spring + (apex - spring) * i / tiers, spring + (apex - spring) * (i + 0.72) / tiers
        ledge = ring(h1, 0.0, 0.10 if i % 2 else 0.05)
        join(low, ledge, vault, h0, h1)
        h2 = spring + (apex - spring) * (i + 1) / tiers
        low = ring(min(h2, apex - 0.01), 0.0, 0.0 if i % 2 else 0.10)
        join(ledge, low, "plaster", h1, h2)
    if door:
        w, h = half * 0.42, spring * 0.50
        inner = persian_arch(w, h * 0.72)
        zd = z - depth + 0.02
        s.box((cx - w - 0.5, y, zd - 0.3), (cx + w + 0.5, y + h * 1.55, zd + 0.22), "stone", "bk")
        s.fill_arch(moved(inner, cx, y), y, zd + 0.24, "wood")
        s.rope(moved(inner, cx, y), zd + 0.24, 0.07, "glaze")
    return arch, apex


def niche(s, cx, y, half, spring, top, z, fill, frame=0.22, depth=0.45):
    """A shallow arched panel in a tiled rectangle, set into a wall."""
    arch = persian_arch(half, spring, 6)
    s.wall_with_arch(cx - half - frame, cx + half + frame, y + spring, y + top, z, moved([p for p in arch if p[1] >= spring - 1e-6], cx, y), "tile_vine")
    for side in (-1, 1):
        x0, x1 = sorted((cx + side * (half + frame), cx + side * half))
        s.face([(x0, y, z), (x1, y, z), (x1, y + spring, z), (x0, y + spring, z)], "brick")
    s.sweep(moved(arch, cx, y), z, z - depth, "plaster", True)
    s.fill_arch(moved(arch, cx, y), y, z - depth, fill)
    s.rope(moved(arch, cx, y), z, 0.035, "glaze", 4)


def gateway(s, cx, z, width, height, half, spring, depth, wall="tile_vine", band=1.1, door=True, back=9.0, niches=True):
    """A tall tiled front with a great porch in the middle."""
    x0, x1 = cx - width / 2, cx + width / 2
    arch, apex = iwan(s, cx, z - 0.25, half, spring, depth, wall, "tile_star", door)
    frame, top = half + 0.55, apex + 1.0
    upper = moved([p for p in arch if p[1] >= spring - 1e-6], cx)
    s.wall_with_arch(cx - frame, cx + frame, spring, top, z - 0.25, upper, "tile_vine")
    for side in (-1, 1):
        a, b = sorted((cx + side * frame, cx + side * half))
        s.face([(a, 0, z - 0.25), (b, 0, z - 0.25), (b, spring, z - 0.25), (a, spring, z - 0.25)], "tile_star")
    s.rope(moved(arch, cx), z - 0.25, 0.13, "glaze", 6)
    s.sweep(moved([(-frame + 0, 0), (-frame, top), (frame, top), (frame, 0)], cx), z, z - 0.25, "tile_star")
    # A broad patterned band frames the porch on three sides.
    outer = frame + band
    for side in (-1, 1):
        a, b = sorted((cx + side * frame, cx + side * outer))
        s.face([(a, 1.4, z), (b, 1.4, z), (b, top + band, z), (a, top + band, z)], "tile_star")
        s.box((a, 0, z - 0.1), (b, 1.4, z + 0.10), "stone", "bk")
        s.rope([(cx + side * outer, 1.4), (cx + side * outer, top + band)], z, 0.09, "glaze")
    s.face([(cx - frame, top, z), (cx + frame, top, z), (cx + frame, top + band, z), (cx - frame, top + band, z)], "tile_star")
    # Side panels with stacked niches.
    wing = width / 2 - outer
    for side in (-1, 1):
        a, b = sorted((cx + side * outer, cx + side * width / 2))
        mid = (a + b) / 2
        rows = 3 if height > 15 else 2
        storey = (height - 1.4 - 1.0) / rows
        s.box((a, 0, z - 0.1), (b, 1.4, z + 0.10), "stone", "bk")
        for r in range(rows):
            y = 1.4 + r * storey
            if niches and wing > 1.5:
                nh, frame_n = min(wing / 2 - 0.45, storey * 0.3), 0.2
                ns = storey * 0.52
                nt = ns + nh * 0.862 + 0.35
                e0, e1 = mid - nh - frame_n, mid + nh + frame_n
                s.face([(a, y, z), (e0, y, z), (e0, y + storey, z), (a, y + storey, z)], "brick")
                s.face([(e1, y, z), (b, y, z), (b, y + storey, z), (e1, y + storey, z)], "brick")
                s.face([(e0, y, z), (e1, y, z), (e1, y + 0.35, z), (e0, y + 0.35, z)], "brick")
                s.face([(e0, y + 0.35 + nt, z), (e1, y + 0.35 + nt, z), (e1, y + storey, z), (e0, y + storey, z)], "brick")
                niche(s, mid, y + 0.35, nh, ns, nt, z, "tile_vine", frame_n)
            else:
                s.face([(a, y, z), (b, y, z), (b, y + storey, z), (a, y + storey, z)], "brick")
        s.face([(a, height - 1.0, z), (b, height - 1.0, z), (b, height, z), (a, height, z)], "tile_star")
    if top + band < height:
        s.face([(cx - outer, top + band, z), (cx + outer, top + band, z), (cx + outer, height, z), (cx - outer, height, z)], "tile_vine")
    s.box((x0 - 0.12, height, z - back), (x1 + 0.12, height + 0.35, z + 0.14), "stone", "b")
    # The plain brick mass behind.
    s.face([(x0, 0, z - back), (x0, 0, z), (x0, height, z), (x0, height, z - back)], "brick")
    s.face([(x1, 0, z), (x1, 0, z - back), (x1, height, z - back), (x1, height, z)], "brick")
    s.face([(x1, 0, z - back), (x0, 0, z - back), (x0, height, z - back), (x1, height, z - back)], "brick")


def minaret(s, x, z, y0, y1, r):
    h = y1 - y0
    s.lathe([(r * 1.12, 0), (r * 1.12, 0.6), (r, 0.7), (r * 0.92, h * 0.66)], (x, y0, z), "tile_star", 14, 6)
    # A flared gallery for the call to prayer.
    y = y0 + h * 0.66
    s.lathe([(r * 0.92, 0), (r * 1.1, 0.35), (r * 1.25, 0.6), (r * 1.55, 0.95), (r * 1.6, 1.05)], (x, y, z), "tile_vine", 14, 6)
    s.lathe([(r * 1.6, 1.05), (r * 0.6, 1.06)], (x, y, z), "stone", 14)
    s.lathe([(r * 1.52, 1.05), (r * 1.52, 1.85), (r * 1.44, 1.85), (r * 1.44, 1.05)], (x, y, z), "wood", 14, 6)
    s.lathe([(r * 0.62, 1.05), (r * 0.58, h * 0.24)], (x, y, z), "tile_star", 12, 4)
    s.lathe([(r * 0.86, 0), (r * 0.9, 0.18), (r * 0.72, 0.3), (r * 0.78, r * 0.8), (r * 0.6, r * 1.4), (r * 0.2, r * 1.95), (0.0, r * 2.2)], (x, y + h * 0.24, z), "tile_dome", 14, 6)
    s.lathe([(0.0, 0), (0.09, 0.15), (0.04, 0.5), (0.0, 1.3)], (x, y + h * 0.24 + r * 2.1, z), "brass", 6)


def dome(s, x, z, y, r, tile, drum_height, repeat):
    """Drum, bulging pointed dome and gilded finial."""
    s.lathe([(r * 0.90, 0), (r * 0.90, drum_height * 0.55)], (x, y, z), "tile_star", 36, repeat)
    s.lathe([(r * 0.96, drum_height * 0.55), (r * 0.96, drum_height * 0.95), (r * 0.99, drum_height)], (x, y, z), "tile_vine", 36, repeat)
    s.lathe([(r * 0.90, drum_height * 0.549), (r * 0.96, drum_height * 0.55)], (x, y, z), "glaze", 36)
    profile = []
    for i in range(19):
        t = i / 18
        # Bulges past the drum, then draws in to a point.
        profile.append((r * (math.cos(t * math.pi / 2) ** 0.80) * (1 + 0.10 * math.sin(min(1, t * 2.4) * math.pi)), drum_height + r * 1.38 * (t ** 0.92)))
    profile[-1] = (0.0, profile[-1][1])
    s.lathe(profile, (x, y, z), tile, 36, repeat)
    s.lathe([(0.0, -0.15), (r * 0.045, 0.0), (r * 0.02, r * 0.06), (r * 0.05, r * 0.12), (r * 0.015, r * 0.18), (0.0, r * 0.32)], (x, y + profile[-1][1], z), "brass", 8)


def shah_mosque():
    s = Shape("shah_mosque")
    gateway(s, 0, 0, 20, 19, 4.6, 8.2, 5.2)
    for side in (-1, 1):
        minaret(s, side * 8.4, -2.2, 19.3, 33, 1.15)
    # Behind the arcade roofs: the sanctuary, turned aside from the square.
    gateway(s, 17, -34, 18, 20, 5.0, 9.0, 4.0, door=False, back=5, niches=False)
    for side in (-1, 1):
        minaret(s, 17 + side * 7.8, -36, 20.3, 33, 1.0)
    s.box((5, 0, -62), (29, 14, -39), "brick", "b")
    dome(s, 17, -50, 14, 10.0, "tile_dome", 6.5, 48)
    for x, z, r in ((-14, -24, 3.2), (-6, -24, 3.2), (32, -28, 3.2)):
        s.box((x - 4, 0, z - 4), (x + 4, 10.2, z + 4), "brick", "b")
        s.lathe([(r * math.cos(t * math.pi / 14), 10.2 + r * 0.85 * math.sin(t * math.pi / 14)) for t in range(7)] + [(0.0, 10.2 + r * 0.86)], (x, 0, z), "brick", 18, 12)
    return s


def lotfollah_mosque():
    s = Shape("lotfollah_mosque")
    gateway(s, 0, 0, 15, 13, 3.3, 5.4, 4.0, band=0.8)
    s.box((-3.5, 0, -27), (13.5, 10.5, -9.0), "brick", "b")
    dome(s, 5, -18, 10.5, 7.2, "tile_cream", 4.6, 36)
    return s


def column(s, x, z, y0, y1):
    """A slender timber column on a stone foot, with a carved capital."""
    s.lathe([(0.34, 0), (0.34, 0.22), (0.24, 0.32)], (x, y0, z), "stone", 8)
    s.lathe([(0.22, 0.32), (0.24, 1.2), (0.17, y1 - y0 - 1.1)], (x, y0, z), "wood", 8)
    s.lathe([(0.17, 0), (0.24, 0.25), (0.22, 0.4), (0.38, 0.75), (0.36, 0.85), (0.55, 1.1)], (x, y1 - 1.1, z), "wood", 8)


def ali_qapu():
    s = Shape("ali_qapu")
    w, h, deep = 10.0, 12.0, 11.0
    # Two storeys of arches around a tall doorway.
    arch, apex = iwan(s, 0, 0, 2.3, 5.2, 3.0, "plaster", "plaster")
    s.wall_with_arch(-3.2, 3.2, 5.2, h, 0, [p for p in arch if p[1] >= 5.2 - 1e-6], "tile_vine")
    s.rope(arch, 0, 0.07, "glaze")
    for side in (-1, 1):
        a, b = sorted((side * 3.2, side * 2.3))
        s.face([(a, 0, 0), (b, 0, 0), (b, 5.2, 0), (a, 5.2, 0)], "brick")
        for i, cx in enumerate((side * 4.9, side * 8.3)):
            for y, spring in ((0.0, 3.0), (6.0, 2.8)):
                x0, x1 = cx - 1.7, cx + 1.7
                y0 = y + 0.9
                for lo, hi in ((x0, cx - 1.42), (cx + 1.42, x1)):
                    s.face([(lo, y, 0), (hi, y, 0), (hi, y + 6, 0), (lo, y + 6, 0)], "brick")
                s.face([(cx - 1.42, y, 0), (cx + 1.42, y, 0), (cx + 1.42, y0, 0), (cx - 1.42, y0, 0)], "stone" if y == 0 else "brick")
                top = spring + 1.2 * 0.862 + 0.3
                s.face([(cx - 1.42, y0 + top, 0), (cx + 1.42, y0 + top, 0), (cx + 1.42, y + 6, 0), (cx - 1.42, y + 6, 0)], "brick")
                niche(s, cx, y0, 1.2, spring, top, 0, "wood" if y else "plaster", 0.22, 0.8)
    s.box((-w, h, -deep), (w, h + 0.4, 0.35), "stone", "b")
    s.face([(-w, 0, -deep), (-w, 0, 0), (-w, h, 0), (-w, h, -deep)], "brick")
    s.face([(w, 0, 0), (w, 0, -deep), (w, h, -deep), (w, h, 0)], "brick")
    # The talar: an open terrace whose roof rides on eighteen columns.
    floor, ceiling = h + 0.4, h + 8.6
    for i in range(6):
        for row in range(3):
            column(s, -8.6 + i * 3.44, -0.5 - row * 4.0, floor, ceiling)
    for z0, z1, x0, x1 in ((0.05, 0.15, -w, w), (-deep, 0.1, -w, -w + 0.1), (-deep, 0.1, w - 0.1, w)):
        s.box((x0, floor + 0.95, z0), (x1, floor + 1.05, z1), "wood")
        s.box((x0, floor, z0), (x1, floor + 0.12, z1), "wood")
    for i in range(41):
        s.box((-w + i * 0.5 - 0.03, floor + 0.12, 0.07), (-w + i * 0.5 + 0.03, floor + 0.95, 0.13), "wood", "tb")
    s.box((-w - 0.7, ceiling, -deep), (w + 0.7, ceiling + 0.35, 0.9), "wood")
    for i in range(28):
        x = -w - 0.5 + i * (2 * w + 1.0) / 27
        s.box((x - 0.12, ceiling + 0.35, -deep), (x + 0.12, ceiling + 0.55, 1.1), "wood")
    s.box((-w - 0.9, ceiling + 0.55, -deep), (w + 0.9, ceiling + 0.95, 1.2), "wood")
    # The tall block behind, with rows of arched windows.
    z, tall, rows = -deep, 26.5, 3
    for r in range(rows + 1):
        y = h - 1.0 + r * 4.6
        if y + 4.6 > tall:
            break
        for c in range(5):
            cx = -8 + c * 4
            s.face([(cx - 2, y, z), (cx - 1.22, y, z), (cx - 1.22, y + 4.6, z), (cx - 2, y + 4.6, z)], "plaster")
            s.face([(cx + 1.22, y, z), (cx + 2, y, z), (cx + 2, y + 4.6, z), (cx + 1.22, y + 4.6, z)], "plaster")
            s.face([(cx - 1.22, y + 3.8, z), (cx + 1.22, y + 3.8, z), (cx + 1.22, y + 4.6, z), (cx - 1.22, y + 4.6, z)], "brick")
            niche(s, cx, y, 1.0, 2.5, 3.8, z, "wood", 0.22, 0.6)
    s.box((-w - 0.2, y, -deep - 11), (w + 0.2, tall, z + 0.2), "brick", "b")
    s.box((-w - 0.4, tall, -deep - 11.2), (w + 0.4, tall + 0.35, z + 0.4), "stone")
    for side in (-1, 1):
        x = side * w
        corners = [(x, 0, z - 11), (x, 0, z), (x, y, z), (x, y, z - 11)]
        s.face(corners if side < 0 else corners[::-1], "brick")
    return s


def qeysarieh_gate():
    s = Shape("qeysarieh_gate")
    w, h, half, spring = 10.0, 14.0, 3.5, 4.4
    arch = persian_arch(half, spring)
    apex = max(p[1] for p in arch)
    frame, top = 4.3, apex + 1.1
    s.wall_with_arch(-frame, frame, spring, top, -0.2, [p for p in arch if p[1] >= spring - 1e-6], "tile_vine")
    s.rope(arch, -0.2, 0.11, "glaze", 6)
    s.sweep([(-frame, 0), (-frame, top), (frame, top), (frame, 0)], 0, -0.2, "brick")
    s.sweep(arch, -0.2, -1.2, "tile_star", True)
    s.sweep(arch, -1.2, -9.0, "brick", True)
    for side in (-1, 1):
        a, b = sorted((side * frame, side * half))
        s.face([(a, 0, -0.2), (b, 0, -0.2), (b, spring, -0.2), (a, spring, -0.2)], "tile_star")
        a, b = sorted((side * w, side * frame))
        s.box((a, 0, -0.1), (b, 1.1, 0.1), "stone", "bk")
        mid = (a + b) / 2
        for y, storey in ((1.1, 4.7), (5.8, 4.4)):
            e0, e1 = mid - 1.62, mid + 1.62
            s.face([(a, y, 0), (e0, y, 0), (e0, y + storey, 0), (a, y + storey, 0)], "brick")
            s.face([(e1, y, 0), (b, y, 0), (b, y + storey, 0), (e1, y + storey, 0)], "brick")
            s.face([(e0, y + 3.95, 0), (e1, y + 3.95, 0), (e1, y + storey, 0), (e0, y + storey, 0)], "brick")
            niche(s, mid, y, 1.4, 2.4, 3.95, 0, "plaster" if y < 2 else "wood", 0.22, 0.9)
    s.face([(-frame, top, 0), (frame, top, 0), (frame, 10.2, 0), (-frame, 10.2, 0)], "brick")
    # The upper gallery, once used by the palace musicians.
    for i in range(7):
        cx = -8.4 + i * 2.8
        s.face([(cx - 1.4, 10.2, 0), (cx - 1.12, 10.2, 0), (cx - 1.12, 13.2, 0), (cx - 1.4, 13.2, 0)], "brick")
        s.face([(cx + 1.12, 10.2, 0), (cx + 1.4, 10.2, 0), (cx + 1.4, 13.2, 0), (cx + 1.12, 13.2, 0)], "brick")
        niche(s, cx, 10.2, 0.9, 1.5, 3.0, 0, "plaster", 0.22, 1.2)
    for lo, hi in ((-w, -9.8), (9.8, w)):
        s.face([(lo, 10.2, 0), (hi, 10.2, 0), (hi, 13.2, 0), (lo, 13.2, 0)], "brick")
    s.face([(-w, 13.2, 0), (w, 13.2, 0), (w, h, 0), (-w, h, 0)], "tile_star")
    s.box((-w - 0.1, h, -9), (w + 0.1, h + 0.35, 0.2), "stone")
    s.face([(-w, 0, -9), (-w, 0, 0), (-w, h, 0), (-w, h, -9)], "brick")
    s.face([(w, 0, 0), (w, 0, -9), (w, h, -9), (w, h, 0)], "brick")
    return s


if __name__ == "__main__":
    run(SCRIPT, [(f.__name__, f, 0.0, []) for f in (shah_mosque, lotfollah_mosque, ali_qapu, qeysarieh_gate)], size=1024, reach=12)
