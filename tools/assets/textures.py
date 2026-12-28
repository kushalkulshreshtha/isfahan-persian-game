"""Paints every surface texture in the game from maths. No image files go in.

Run:  blender --background --python tools/assets/textures.py [-- name name ...]

Each material gets up to three seamless images in assets/textures/:
  <name>_albedo.png  the colour
  <name>_normal.png  which way each tiny bump faces, so flat walls catch light
  <name>_orm.png     red = crevice shading, green = roughness, blue = metal
Blender is used only because it ships with Python and numpy.
"""
import json, os, struct, sys, zlib
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manifest import record

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "textures")
N = 1024
Y, X = np.mgrid[0:N, 0:N] / N      # Both run 0..1 and wrap round.


# --- helpers -----------------------------------------------------------------

def linear(hex_colour):
    c = np.array([int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


PALETTE = {k: linear(v) for k, v in json.load(open(os.path.join(ROOT, "assets", "palette.json"))).items()}


def save_png(name, rgb):
    """rgb: height x width x 3 or 4, values 0..1, already in display space."""
    data = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, channels = data.shape
    rows = np.concatenate([np.zeros((h, 1), np.uint8), data.reshape(h, -1)], axis=1).tobytes()

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    header = struct.pack(">IIBBBBB", w, h, 8, 6 if channels == 4 else 2, 0, 0, 0)
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    # Tell Godot how to import it: compressed for the graphics chip, with
    # smaller copies (mipmaps) so distant walls do not shimmer.
    normal = name.endswith("_normal")
    with open(os.path.join(OUT, name + ".png.import"), "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n'
                'compress/mode=%d\ncompress/high_quality=false\ncompress/normal_map=%d\n'
                'mipmaps/generate=true\ndetect_3d/compress_to=0\n' % (2, 1 if normal else 2))


def to_display(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def noise(seed, beta=2.0, low=1, high=N, stretch=(1, 1)):
    """Seamless cloudy noise, 0..1. Higher beta is smoother."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(N)[:, None] * N * stretch[1]
    fx = np.fft.fftfreq(N)[None, :] * N * stretch[0]
    f = np.hypot(fx, fy)
    amplitude = np.where((f >= low) & (f <= high), np.maximum(f, 1e-6) ** (-beta / 2), 0)
    field = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amplitude).real
    field = (field - field.mean()) / field.std()
    return np.clip(field * 0.2 + 0.5, 0, 1)


def smooth(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def blur(field, radius):
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None, :])
    return np.fft.ifft2(np.fft.fft2(field) * np.exp(-2 * (np.pi * f * radius) ** 2)).real


def half(image):
    return (image[::2, ::2] + image[1::2, ::2] + image[::2, 1::2] + image[1::2, 1::2]) / 4


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def blocks(columns, rows, seed, offset=0.5, joint=0.05, wobble=0.0, bevel=0.5):
    """Rows of blocks. Returns a height mask, a random 0..1 per block, and a
    second one. `joint` and `bevel` are fractions of the row height."""
    warp_x = (noise(seed + 90, 1.5, 4, 80) - 0.5) * wobble
    warp_y = (noise(seed + 91, 1.5, 4, 80) - 0.5) * wobble
    v = (Y * rows + warp_y) % rows
    row = np.floor(v).astype(int) % rows
    u = (X * columns + (row % 2) * offset + warp_x * columns / rows) % columns
    column = np.floor(u).astype(int) % columns
    aspect = rows / columns
    dx = np.minimum(u % 1, 1 - u % 1) * aspect
    dy = np.minimum(v % 1, 1 - v % 1)
    height = smooth(joint, joint + bevel * 0.35, np.minimum(dx, dy))
    rng = np.random.default_rng(seed)
    return height, rng.random((rows, columns))[row, column], rng.random((rows, columns))[row, column]


def write(name, albedo, height, roughness, strength, metres, metal=None):
    """strength: how deep the relief is, in metres. metres: size of one tile."""
    pixel = metres / N
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength / (2 * pixel)
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength / (2 * pixel)
    n = np.dstack([-dx, dy, np.ones_like(dx)])      # Green points up, as Godot expects.
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    crevice = np.clip(1 - (blur(height, 10) - height) * 1.6, 0.25, 1)
    metal = np.zeros_like(height) if metal is None else metal
    save_png(name + "_albedo", to_display(albedo))
    # Shine and crevice detail is hard to see, so those images are half size.
    # So are the bumps of the smoother materials. This halves the download.
    if name in ("asphalt", "canvas", "shutter", "plaster", "grass"):
        n = half(n)
    save_png(name + "_normal", n * 0.5 + 0.5)
    save_png(name + "_orm", half(np.dstack([crevice, np.clip(roughness, 0.04, 1), metal])))


# --- materials ---------------------------------------------------------------

def brick():
    # 2 m square: bricks 25 cm long in courses of 6.25 cm, the buff Isfahan kind.
    h, tone, warm = blocks(8, 32, 1, joint=0.07, wobble=0.10, bevel=0.45)
    grain, pits, stain = noise(2, 1.0, 30), noise(3, 0.6, 60), noise(4, 2.6, 1, 14)
    chips = smooth(0.60, 0.78, noise(5, 1.4, 10, 120)) * (1 - smooth(0.55, 1, blur(h, 3)))
    h = h * (1 - 0.7 * chips)
    face = mix(PALETTE["brick"], PALETTE["brick_dark"], smooth(0.35, 1.0, tone) * 0.75)
    face = mix(face, PALETTE["terracotta"], (warm > 0.86) * 0.22)
    face = face * (0.72 + 0.56 * grain)[..., None] * (0.86 + 0.28 * warm)[..., None]
    mortar = PALETTE["mortar"] * (0.55 + 0.5 * grain)[..., None]
    colour = mix(mortar, face, h) * (0.70 + 0.6 * stain)[..., None]
    relief = h * (0.85 + 0.15 * tone) + 0.16 * grain - 0.22 * smooth(0.62, 0.8, pits)
    write("brick", colour, relief, 0.93 - 0.1 * h * grain, 0.007, 2.0)


def plaster():
    big, mid, fine = noise(11, 2.8, 1, 10), noise(12, 1.8, 6, 90), noise(13, 0.8, 80)
    trowel = noise(14, 1.8, 3, 200, (0.35, 1.0))
    crack_field = noise(15, 2.1, 2, 60)
    cracks = (1 - smooth(0.0, 0.0035, np.abs(crack_field - 0.5))) * smooth(0.52, 0.62, noise(16, 2.5, 1, 6))
    drips = noise(17, 1.6, 2, 160, (1.0, 7.0))
    colour = PALETTE["plaster"] * (0.80 + 0.28 * big + 0.10 * mid)[..., None]
    colour = mix(colour, PALETTE["brick_dark"], smooth(0.52, 0.85, drips) * 0.22 + cracks * 0.55)
    write("plaster", colour, 0.55 * trowel + 0.3 * mid + 0.1 * fine - 0.5 * cracks, 0.9 - 0.08 * mid, 0.006, 3.0)


def stone():
    # Dressed limestone for the foot of the walls: 2 m square, 2 x 4 slabs.
    h, tone, _ = blocks(2, 4, 21, joint=0.010, wobble=0.012, bevel=0.06)
    veins = 1 - smooth(0.0, 0.03, np.abs(noise(22, 2.3, 2, 90) - 0.5))
    cloud, grain, pits = noise(23, 2.2, 2, 60), noise(24, 0.9, 40), noise(25, 0.8, 50)
    colour = PALETTE["stone"] * (0.62 + 0.45 * cloud + 0.18 * tone + 0.15 * grain)[..., None]
    colour = mix(colour, PALETTE["cream"], veins * 0.22) * (0.45 + 0.55 * h)[..., None]
    write("stone", colour, h + 0.12 * grain + 0.10 * cloud - 0.25 * smooth(0.66, 0.8, pits), 0.72 - 0.18 * cloud, 0.006, 2.0)


def paving():
    # 4 m square of worn slabs, 80 x 40 cm.
    h, tone, warm = blocks(5, 10, 31, joint=0.010, wobble=0.04, bevel=0.08)
    cloud, grain, pits, dust = noise(32, 2.0, 2, 80), noise(33, 0.9, 40), noise(34, 0.7, 60), noise(35, 2.8, 1, 9)
    colour = PALETTE["paving"] * (0.58 + 0.42 * tone + 0.26 * cloud + 0.18 * grain)[..., None]
    colour = mix(colour, PALETTE["sandstone"], 0.35 * smooth(0.4, 0.8, dust) + 0.15 * (warm > 0.7))
    colour = colour * (0.60 + 0.40 * h)[..., None]
    relief = h * (0.8 + 0.2 * warm) + 0.12 * grain + 0.10 * cloud - 0.2 * smooth(0.66, 0.8, pits)
    write("paving", colour, relief, 0.88 - 0.30 * cloud * h, 0.008, 4.0)


def adobe():
    """Sun-dried mud bricks, worn round by the weather. 2 m square."""
    h, tone, warm = blocks(5, 16, 41, joint=0.05, wobble=0.55, bevel=1.5)
    grain, lumps, straw = noise(42, 1.0, 20), noise(43, 2.2, 2, 60), noise(44, 0.8, 60, stretch=(1, 5))
    colour = mix(linear("#a8865c"), linear("#c2a175"), 0.6 * tone + 0.4 * lumps)
    colour = mix(colour, linear("#7d6142"), (1 - h) * 0.55)
    colour = mix(colour, linear("#d6bd8e"), smooth(0.66, 0.8, straw) * 0.5) * (0.82 + 0.36 * grain)[..., None]
    write("adobe", colour, 0.55 * h + 0.35 * lumps + 0.12 * grain, 0.95 + 0.05 * grain, 0.05, 2.0)


def earth():
    """Dry, stony ground. Pale, because the hill tints it. 4 m square."""
    rough, fine, broad = noise(51, 1.5, 6, 200), noise(52, 0.8, 80), noise(53, 2.6, 1, 10)
    stones = smooth(0.60, 0.68, noise(54, 1.9, 18, 160))
    colour = mix(linear("#c9b491"), linear("#e6d6b6"), 0.5 * broad + 0.5 * rough)
    colour = mix(colour, linear("#f0e6d0"), stones * 0.6) * (0.74 + 0.5 * fine)[..., None]
    write("earth", colour, 0.5 * rough + 0.4 * stones + 0.12 * fine, 0.97 * np.ones_like(rough), 0.045, 4.0)


def asphalt():
    grit, patch, wear = noise(61, 0.3, 120), noise(62, 2.4, 1, 20), noise(63, 1.6, 3, 60)
    colour = mix(linear("#4b4a49"), linear("#6a6763"), 0.6 * patch + 0.4 * wear) * (0.6 + 0.8 * grit)[..., None]
    write("asphalt", colour, grit, 0.88 + 0.1 * grit, 0.006, 4.0)


def _tile_finish(name, colour, relief, metres, squares):
    """Glazed ceramic: fine grout lines, hairline crazing and a wavy glaze."""
    u, v = X * squares % 1, Y * squares % 1
    grout = smooth(0.0, 0.014, np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)))
    rng = np.random.default_rng(49)
    tone = rng.random((squares, squares))[(Y * squares).astype(int), (X * squares).astype(int)]
    wave, wear = noise(47, 2.2, 4, 40), noise(48, 1.7, 3, 160)
    lost = smooth(0.90, 0.95, wear)
    colour = colour * (0.80 + 0.22 * tone + 0.22 * wave)[..., None]
    colour = mix(PALETTE["mortar"] * 0.45, colour, grout)
    colour = mix(colour, PALETTE["mortar"] * 0.8, lost * 0.9)
    write(name, colour, grout * 0.8 + 0.25 * wave + 0.12 * relief - 0.5 * lost, 0.17 + 0.6 * (1 - grout) + 0.6 * lost + 0.12 * wave, 0.004, metres)


def tile_star():
    """Eight-pointed stars and crosses joined by interlacing bands."""
    k = 2
    u, v = (X * k % 1) - 0.5, (Y * k % 1) - 0.5
    square, diamond = np.maximum(abs(u), abs(v)), (abs(u) + abs(v)) / np.sqrt(2)
    star = np.minimum(square, diamond)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    cu, cv = 0.5 - abs(u), 0.5 - abs(v)
    cr, ca = np.hypot(cu, cv), np.arctan2(cv, cu)
    colour = np.broadcast_to(PALETTE["lapis"], (N, N, 3)).copy()
    line = 0.007

    def paint(mask_distance, tone):
        nonlocal colour
        colour = mix(colour, PALETTE[tone], 1 - smooth(-0.0015, 0.0015, mask_distance))

    paint(star - 0.335, "cream")
    paint(star - 0.335 + line, "turquoise")
    paint(star - 0.275, "cream")
    paint(star - 0.275 + line, "lapis")
    # Rosette of eight rounded petals.
    petals = r - 0.20 * (0.62 + 0.38 * abs(np.cos(4 * a)) ** 0.6)
    paint(petals, "cream")
    paint(petals + line * 0.9, "turquoise")
    inner = r - 0.115 * (0.6 + 0.4 * abs(np.sin(4 * a)) ** 0.7)
    paint(inner, "saffron")
    paint(inner + 0.022, "lapis")
    paint(r - 0.030, "cream")
    # Leaves in the crosses between stars.
    leaf = cr - 0.165 * abs(np.cos(2 * ca)) ** 1.6
    paint(leaf, "cream")
    paint(leaf + line, "saffron")
    paint(leaf + 0.045, "turquoise")
    paint(cr - 0.032, "cream")
    _tile_finish("tile_star", colour, smooth(-0.01, 0.01, 0.335 - star), 1.0, 4)


def tile_vine(name="tile_vine", ground="lapis", stem="cream", leaf_a="turquoise", leaf_b="saffron", metres=1.0):
    """Curling stems with leaves and flowers, inspired by arabesque."""
    colour = np.broadcast_to(PALETTE[ground], (N, N, 3)).copy()
    distance = np.full((N, N), 9.0)

    def wrap(d):
        return (d + 0.5) % 1 - 0.5

    def stroke(points, width, tone):
        nonlocal colour
        d = np.full((N, N), 9.0)
        for (px, py), w in zip(points, width):
            d = np.minimum(d, np.hypot(wrap(X - px), wrap(Y - py)) - w)
        colour = mix(colour, PALETTE[tone], 1 - smooth(-0.0012, 0.0012, d))
        return d

    def leaf(cx, cy, angle, size, tone):
        nonlocal colour
        dx, dy = wrap(X - cx), wrap(Y - cy)
        along = dx * np.cos(angle) + dy * np.sin(angle)
        across = -dx * np.sin(angle) + dy * np.cos(angle)
        t = np.clip(along / size, 0, 1)
        edge = np.abs(across + 0.18 * size * t * t) - size * 0.30 * np.sin(np.pi * t ** 0.7)
        edge = np.where((along < 0) | (along > size), 1.0, edge)
        colour = mix(colour, PALETTE["cream"], 1 - smooth(0.0015, 0.004, edge))
        colour = mix(colour, PALETTE[tone], 1 - smooth(-0.0045, -0.002, edge))

    def flower(cx, cy, size):
        nonlocal colour
        dx, dy = wrap(X - cx), wrap(Y - cy)
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        for scale, tone in ((1.0, "cream"), (0.86, "turquoise"), (0.58, "saffron"), (0.34, "cream"), (0.18, "lapis")):
            edge = r - size * scale * (0.78 + 0.22 * abs(np.cos(3 * a)))
            colour = mix(colour, PALETTE[tone], 1 - smooth(-0.0015, 0.0015, edge))

    for cx, cy, turn in ((0.25, 0.25, 1), (0.75, 0.25, -1), (0.25, 0.75, -1), (0.75, 0.75, 1)):
        t = np.linspace(0, 1, 600)
        angle = turn * t * 1.55 * 2 * np.pi + (0 if turn > 0 else np.pi)
        radius = 0.262 * (1 - t) ** 0.8 + 0.03
        points = np.stack([cx + radius * np.cos(angle), cy + radius * np.sin(angle)], 1)
        stroke(points, 0.0055 * (1 - 0.5 * t), stem)
        for i in range(20, 500, 34):
            side = 1 if (i // 34) % 2 else -1
            leaf(points[i, 0], points[i, 1], angle[i] + turn * np.pi / 2 + side * 0.85, 0.075 * (1 - 0.35 * t[i]),
                 leaf_a if side > 0 else leaf_b)
        flower(cx, cy, 0.062)
    flower(0.0, 0.0, 0.075)
    flower(0.5, 0.5, 0.075)
    flower(0.5, 0.0, 0.05)
    flower(0.0, 0.5, 0.05)
    _tile_finish(name, colour, np.zeros((N, N)), metres, 5)


def tile_dome():
    """Turquoise ground for the great dome."""
    tile_vine("tile_dome", "turquoise", "cream", "lapis", "saffron", 3.0)


def tile_cream():
    """The warm cream ground of the smaller dome."""
    tile_vine("tile_cream", "tile_buff", "lapis", "turquoise", "lapis", 3.0)


def wood():
    # 1 m square, five boards standing upright.
    boards = 5
    u = X * boards % 1
    index = (X * boards).astype(int)
    rng = np.random.default_rng(51)
    gap = smooth(0.0, 0.03, np.minimum(u, 1 - u))
    shift = (rng.random(boards) * N).astype(int)
    grain, fibre = noise(52, 1.9, 2, 400, (1.0, 9.0)), noise(53, 0.9, 30, 2 * N, (1.0, 14.0))
    for i in range(boards):
        columns = index[0] == i
        grain[:, columns] = np.roll(grain[:, columns], shift[i], 0)
    rings = 0.5 + 0.5 * np.sin(grain * 90)
    worn = noise(54, 2.0, 1, 200, (1.0, 5.0))
    colour = PALETTE["dark_wood"] * (0.55 + 0.55 * rings * 0.6 + 0.6 * fibre + 0.3 * rng.random(boards)[index])[..., None]
    colour = mix(colour, PALETTE["brick_dark"], smooth(0.55, 0.85, worn) * 0.35) * (0.25 + 0.75 * gap)[..., None]
    write("wood", colour, gap + 0.10 * rings + 0.22 * fibre, 0.62 + 0.25 * fibre, 0.004, 1.0)


def shutter():
    # Rolling steel shutter: 1 m square, slats of 8 cm.
    slats = 12
    v = Y * slats % 1
    profile = np.sin(np.pi * v) ** 0.7
    seam = smooth(0.0, 0.10, np.minimum(v, 1 - v))
    streak, rust, grain = noise(61, 1.7, 2, 200, (1.0, 8.0)), noise(62, 1.7, 3, 160), noise(63, 0.9, 40)
    rusty = smooth(0.62, 0.80, rust * 0.7 + (1 - seam) * 0.22 + streak * 0.2)
    colour = PALETTE["shutter"] * (0.55 + 0.35 * streak + 0.18 * grain + 0.18 * profile)[..., None]
    colour = mix(colour, PALETTE["terracotta"] * 0.55, rusty * 0.8) * (0.35 + 0.65 * seam)[..., None]
    write("shutter", colour, profile + 0.03 * grain, 0.50 + 0.25 * grain + 0.3 * rusty, 0.014, 1.0, 0.35 * (1 - rusty))


def canvas():
    threads = 160
    weave = 0.5 + 0.25 * np.sin(X * threads * 2 * np.pi) + 0.25 * np.sin(Y * threads * 2 * np.pi)
    fold, dirt = noise(71, 2.4, 1, 12, (1.0, 0.4)), noise(72, 1.8, 2, 90)
    colour = PALETTE["canvas"] * (0.72 + 0.20 * weave + 0.12 * fold)[..., None]
    colour = mix(colour, PALETTE["brick_dark"], smooth(0.55, 0.9, dirt) * 0.35)
    write("canvas", colour, 0.05 * weave + fold, 0.95 * np.ones((N, N)), 0.010, 1.0)


def grass():
    rng = np.random.default_rng(81)
    clump, patch = noise(82, 1.6, 6, 120), noise(83, 2.6, 1, 10)
    blades = np.zeros((N, N))
    for _ in range(5):      # Layers of short streaks in different directions.
        angle = rng.random() * np.pi
        field = noise(int(rng.integers(1000)), 0.7, 20)
        total = sum(np.roll(field, (int(s * np.sin(angle)), int(s * np.cos(angle))), (0, 1)) for s in range(-9, 10))
        blades = np.maximum(blades, (total - total.min()) / np.ptp(total))
    blades = smooth(0.45, 0.95, blades)
    colour = PALETTE["grass"] * (0.35 + 1.0 * blades + 0.25 * clump)[..., None]
    colour = mix(colour, PALETTE["saffron"] * 0.55, smooth(0.5, 0.95, patch) * 0.10)
    write("grass", colour, blades + 0.4 * clump, 0.95 - 0.15 * blades, 0.012, 2.0)


def leaves():
    """See-through picture of a leafy spray, used on many small flat cards."""
    rng = np.random.default_rng(91)
    colour = np.broadcast_to(PALETTE["leaf"] * 0.6, (N, N, 3)).copy()
    alpha = np.zeros((N, N))
    for i in range(230):
        angle, r = rng.random() * 2 * np.pi, 0.40 * np.sqrt(rng.random())
        cx, cy = 0.5 + r * np.cos(angle), 0.5 + r * np.sin(angle)
        size, turn = rng.uniform(0.07, 0.12), angle + rng.normal(0, 0.8)
        dx, dy = X - cx, Y - cy
        along = dx * np.cos(turn) + dy * np.sin(turn)
        across = -dx * np.sin(turn) + dy * np.cos(turn)
        t = np.clip(along / size, 0, 1)
        inside = (along > 0) & (along < size) & (abs(across) < size * 0.24 * np.sin(np.pi * t ** 0.8))
        shade = (0.45 + 0.75 * i / 230) * rng.uniform(0.8, 1.2) * (1 - 0.35 * (abs(across) < 0.0014))[..., None]
        tone = PALETTE["leaf"] * shade + PALETTE["saffron"] * 0.05 * rng.random()
        colour[inside] = tone[inside]
        alpha[inside] = 1
    save_png("leaves_albedo", np.dstack([to_display(colour), alpha]))


def flowers():
    """See-through picture of a flowering clump, for the garden beds."""
    rng = np.random.default_rng(95)
    colour = np.broadcast_to(PALETTE["leaf"] * 0.5, (N, N, 3)).copy()
    alpha = np.zeros((N, N))
    for i in range(190):
        cx, base, height = rng.uniform(0.12, 0.88), 0.0, rng.uniform(0.35, 0.85)
        size, turn = rng.uniform(0.08, 0.15), np.pi / 2 + rng.normal(0, 0.6)
        cy = 1 - height * rng.random()
        dx, dy = X - cx, cy - Y
        along, across = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn)
        inside = (along > 0) & (along < size) & (abs(across) < size * 0.16 * np.sin(np.pi * np.clip(along / size, 0, 1)))
        colour[inside] = PALETTE["leaf"] * rng.uniform(0.5, 1.2)
        alpha[inside] = 1
    for i in range(46):
        cx, cy, size = rng.uniform(0.1, 0.9), rng.uniform(0.12, 0.62), rng.uniform(0.028, 0.045)
        dx, dy = X - cx, (Y - cy) * 1.15
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx) + rng.random() * 6
        inside = r < size * (0.72 + 0.28 * abs(np.cos(2.5 * a)))
        tone = PALETTE[["poppy", "poppy", "saffron", "cream", "rose"][rng.integers(5)]]
        colour[inside] = (tone * (0.55 + 0.6 * np.clip(r / size, 0, 1))[..., None])[inside]
        colour[r < size * 0.25] = PALETTE["saffron"] * 0.7
        alpha[inside] = 1
    save_png("flowers_albedo", np.dstack([to_display(colour), alpha]))


def water():
    """Only the ripples: colour and shine come from the water shader."""
    height = 0.6 * noise(111, 2.6, 3, 60) + 0.4 * noise(112, 2.2, 10, 120)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 14
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 14
    n = np.dstack([-dx, dy, np.ones_like(dx)])
    save_png("water_normal", half(n / np.linalg.norm(n, axis=2, keepdims=True)) * 0.5 + 0.5)


def fabric():
    """Neutral woven cloth. Each garment multiplies in its own colour."""
    threads = 200
    weave = 0.5 + 0.25 * np.sin((X + Y) * threads * 2 * np.pi) + 0.25 * np.sin((X - Y) * threads * 2 * np.pi)
    fold, worn = noise(121, 2.6, 2, 24, (1.0, 0.5)), noise(122, 1.8, 3, 120)
    colour = np.ones((N, N, 3)) * (0.66 + 0.14 * weave + 0.20 * worn)[..., None]
    write("fabric", colour, 0.04 * weave + 0.9 * fold, 0.92 * np.ones((N, N)), 0.012, 0.6)


def bark():
    ridge, fine = noise(131, 1.8, 3, 160, (1.0, 5.0)), noise(132, 1.0, 30)
    cut = 1 - smooth(0.0, 0.10, np.abs(ridge - 0.5))
    colour = PALETTE["bark"] * (0.55 + 0.7 * ridge + 0.25 * fine - 0.35 * cut)[..., None]
    write("bark", colour, ridge + 0.15 * fine - 0.5 * cut, 0.95 * np.ones((N, N)), 0.02, 1.0)


def rug(name="rug_red", field="rug_red", border="rug_navy", accent="cream", seed=1):
    """One whole Persian-style rug: border, field, corners and medallion."""
    rng = np.random.default_rng(seed)
    u, v = abs(X - 0.5) * 2, abs(Y - 0.5) * 2          # Mirrored both ways.
    edge = np.minimum((1 - u) * 1.0, (1 - v) * 1.5)       # Rugs are 1 : 1.5.
    colour = np.broadcast_to(PALETTE[field], (N, N, 3)).copy()

    def paint(mask, tone):
        nonlocal colour
        colour = np.where(mask[..., None], PALETTE[tone], colour)

    def rosettes(area, step, size, tone, core):
        gx, gy = (u / step) % 1 - 0.5, (v * 1.5 / step) % 1 - 0.5
        r, a = np.hypot(gx, gy), np.arctan2(gy, gx)
        paint(area & (r < size * (0.7 + 0.3 * abs(np.cos(4 * a)))), tone)
        paint(area & (r < size * 0.45), core)

    x, y = u, v * 1.5
    inner = edge > 0.30
    swirl = np.sin(x * 38 + 2.2 * np.sin(y * 17)) * np.sin(y * 34 + 2.2 * np.sin(x * 19))
    paint(inner & (abs(swirl) < 0.10), "saffron")
    rosettes(inner, 0.155, 0.30, accent, border)
    r, a = np.hypot(x * 1.15, y * 0.85), np.arctan2(y, x)
    for size, tone in ((0.60, accent), (0.57, border), (0.44, accent), (0.42, field), (0.27, "saffron"), (0.25, border), (0.12, accent)):
        paint(inner & (r < size * (0.86 + 0.14 * abs(np.cos(8 * a)))), tone)
    corner = np.hypot(1 - x, (1.5 - y) * 0.9)
    for size, tone in ((0.62, accent), (0.595, border)):
        paint(inner & (corner < size * (0.92 + 0.08 * abs(np.cos(9 * np.arctan2(1.5 - y, 1 - x))))), tone)
    rosettes(inner & (corner < 0.54), 0.12, 0.33, "saffron", field)
    paint((edge <= 0.30), accent)
    paint((edge <= 0.285), border)
    rosettes((edge < 0.255) & (edge > 0.09), 0.166, 0.40, accent, field)
    paint((edge < 0.255) & (edge > 0.245) | (edge < 0.095) & (edge > 0.085), "saffron")
    paint(edge < 0.075, field)
    rosettes((edge < 0.07) & (edge > 0.02), 0.05, 0.36, accent, accent)
    knots = 0.80 + 0.12 * np.sin(X * 300 * np.pi) * np.sin(Y * 420 * np.pi) + 0.22 * noise(seed + 200, 1.6, 2, 200)
    colour = colour * knots[..., None]
    save_png(name + "_albedo", half(to_display(colour)))


def rug_navy():
    rug("rug_navy", "rug_navy", "rug_red", "cream", 2)


def rug_green():
    rug("rug_green", "rug_green", "terracotta", "cream", 3)


def rug_cream():
    rug("rug_cream", "cream", "rug_green", "rug_red", 4)


def rug_turquoise():
    rug("rug_turquoise", "turquoise", "rug_navy", "cream", 5)


def rug_red():
    rug()


def sky():
    """A 360-degree picture of a warm late-afternoon sky with far mountains."""
    global N
    w, h = 2048, 1024
    elevation = (0.5 - (np.arange(h) + 0.5) / h)[:, None] * np.pi
    azimuth = (np.arange(w) / w * 2 * np.pi)[None, :]
    up = np.sin(elevation)
    base = mix(np.broadcast_to(PALETTE["sky_horizon"], (h, w, 3)), PALETTE["sky_top"], np.broadcast_to(smooth(-0.02, 0.62, up) ** 0.75, (h, w)))
    # Clouds: sample flat noise as if it were a ceiling, so they shrink with distance.
    saved, N = N, 1024
    ceiling = 0.8 * noise(101, 3.0, 2, 400) + 0.2 * noise(102, 2.3, 6, 400)
    N = saved
    scale = 0.16 / np.maximum(up, 0.05)
    sx = ((np.cos(azimuth) * scale * np.cos(elevation)) % 1 * 1024).astype(int) % 1024
    sy = ((np.sin(azimuth) * scale * np.cos(elevation)) % 1 * 1024).astype(int) % 1024
    density = smooth(0.50, 0.78, ceiling[sy, sx]) * smooth(0.04, 0.28, up)
    lit = np.clip(0.62 + 1.5 * (ceiling[sy, sx] - ceiling[(sy + 14) % 1024, (sx + 14) % 1024]), 0.45, 1)
    cloud = np.array([1.0, 0.95, 0.88]) * lit[..., None]
    colour = mix(base, cloud, density * 0.8)
    # Two mountain ridges fading into haze. Whole-number waves join up at 360.
    rng = np.random.default_rng(103)
    for layer, (height, haze) in enumerate(((0.085, 0.62), (0.055, 0.40))):
        ridge = sum(rng.normal() / k ** 1.15 * np.sin(k * azimuth + rng.random() * 6.28) for k in range(3, 160))
        ridge = height * (0.55 + 0.45 * (ridge - ridge.min()) / np.ptp(ridge) * 1.6 - 0.2)
        tone = PALETTE["mountain"] * (1 - haze) + PALETTE["sky_horizon"] * haze
        colour = mix(colour, tone, smooth(-0.0015, 0.0015, ridge - elevation))
    below = smooth(0.0, 0.04, -elevation) * np.ones((1, w))
    colour = mix(colour, PALETTE["sandstone"] * 0.55, below)
    save_png("sky", to_display(colour))


ALL = [brick, adobe, earth, asphalt, plaster, stone, paving, tile_star, tile_vine, wood, shutter, canvas, grass, leaves, flowers, water, fabric, bark, tile_dome, tile_cream, rug_red, rug_navy, rug_green, rug_cream, rug_turquoise, sky]

if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    for make in ALL:
        if not wanted or make.__name__ in wanted:
            make()
            record([{"id": make.__name__, "type": "texture", "source": "tools/assets/textures.py", "output": "assets/textures/" + make.__name__}])
            print("texture:", make.__name__, flush=True)
