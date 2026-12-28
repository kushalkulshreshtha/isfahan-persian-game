"""Sculpts the people in code: one set of bones, shared movements, many outfits.

Every body part is a formula giving the distance to its surface (a "signed
distance field"). Formulas blend smoothly into each other, like clay. OpenVDB
turns them into triangles.

There is no Godot skeleton. Each corner of a model stores which bones pull it,
and moves.bin stores where every bone is in every frame. The graphics chip
combines the two (see assets/shaders/person.gdshader), so crowds stay cheap.

Axes: x to the person's left, y up, z forwards. Units are metres.

Run:  blender --background --python tools/assets/people.py [-- id ...]
"""
import math, os, sys
import bpy
import numpy as np
import openvdb
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manifest import record
from meshkit import ROOT, activate, triangles

SCRIPT = "tools/assets/people.py"
ARM = np.array([0.643, -0.766, 0.0])          # The arms rest half lowered.
SHOULDER = np.array([0.172, 1.388, -0.01])
ELBOW, WRIST = SHOULDER + ARM * 0.28, SHOULDER + ARM * 0.53
HAND = WRIST + ARM * 0.17
HIP, KNEE, ANKLE, TOE = np.array([0.095, 0.92, 0]), np.array([0.10, 0.50, 0.01]), np.array([0.10, 0.085, -0.01]), np.array([0.105, 0.03, 0.14])
FLIP = np.array([-1.0, 1, 1])
THIGH_LENGTH, SHIN_LENGTH = float(np.linalg.norm(KNEE - HIP)), float(np.linalg.norm(ANKLE - KNEE))

BONES = {  # name: (start, end, parent)
    "hips": ((0, 0.96, 0), (0, 1.08, 0), None),
    "spine": ((0, 1.08, 0), (0, 1.25, 0), "hips"),
    "chest": ((0, 1.25, 0), (0, 1.47, -0.01), "spine"),
    "neck": ((0, 1.47, -0.01), (0, 1.56, 0), "chest"),
    "head": ((0, 1.56, 0), (0, 1.76, 0), "neck"),
}
for tag, flip in (("L", 1), ("R", FLIP)):
    BONES["upper_arm." + tag] = (SHOULDER * flip, ELBOW * flip, "chest")
    BONES["forearm." + tag] = (ELBOW * flip, WRIST * flip, "upper_arm." + tag)
    BONES["hand." + tag] = (WRIST * flip, HAND * flip, "forearm." + tag)
    BONES["thigh." + tag] = (HIP * flip, KNEE * flip, "hips")
    BONES["shin." + tag] = (KNEE * flip, ANKLE * flip, "thigh." + tag)
    BONES["foot." + tag] = (ANKLE * flip, TOE * flip, "shin." + tag)


# --- Clay -------------------------------------------------------------------

def join(a, b, k=0.03):
    """Union with a soft crease of size k."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def ball(x, y, z, centre, radii):
    cx, cy, cz = centre
    rx, ry, rz = radii
    q = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2)
    return (q - 1) * min(radii)


def tube(x, y, z, a, b, ra, rb, flat=1.0):
    """A tapered rod with round ends. flat < 1 makes it thinner front to back."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / d.dot(d), 0, 1)
    return np.sqrt((x - a[0] - d[0] * t) ** 2 + (y - a[1] - d[1] * t) ** 2 + ((z - a[2] - d[2] * t) / flat) ** 2) - (ra + (rb - ra) * t)


def brick(x, y, z, centre, half, r):
    q = [abs(v - c) - h + r for v, c, h in zip((x, y, z), centre, half)]
    outside = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q))
    return outside + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def loft(x, y, z, table):
    """Oval slices stacked up: rows of (height, half width, half depth, shift)."""
    ys, rx, rz, cz = np.array(table).T
    w, d, c = np.interp(y, ys, rx), np.interp(y, ys, rz), np.interp(y, ys, cz)
    q = (abs(x / w) ** 2.3 + abs((z - c) / d) ** 2.3) ** (1 / 2.3)
    side = (q - 1) * np.minimum(w, d)
    return np.maximum(side, np.maximum(ys[0] - y, y - ys[-1]))


def folds(x, y, z, amount):
    """Soft creases, deeper round the elbows, waist and knees."""
    ax = abs(x)
    near = np.exp(-((ax - ELBOW[0]) ** 2 + (y - ELBOW[1]) ** 2) / 0.006) + np.exp(-((y - 1.02) / 0.09) ** 2) * 0.7 + np.exp(-((y - KNEE[1]) / 0.08) ** 2)
    return amount * (0.35 + near) * (np.sin(38 * y + 12 * x + 3 * np.sin(9 * z + 7 * x)) * 0.6 + np.sin(19 * y - 17 * x + 2 * np.sin(11 * y)) * 0.4)


# --- Body and clothes ---------------------------------------------------------

TORSO = [(0.86, 0.160, 0.112, 0.0), (0.96, 0.168, 0.118, -0.004), (1.08, 0.150, 0.104, 0.0), (1.20, 0.158, 0.112, 0.002),
         (1.33, 0.172, 0.116, 0.0), (1.40, 0.150, 0.098, -0.006), (1.445, 0.105, 0.080, -0.010), (1.49, 0.062, 0.060, -0.012)]


def widened(table, by):
    return [(y, w + by, d + by, c) for y, w, d, c in table]


def head(x, y, z):
    ax = abs(x)
    d = ball(x, y, z, (0, 1.675, -0.006), (0.076, 0.092, 0.095))
    d = join(d, ball(x, y, z, (0, 1.603, 0.024), (0.050, 0.060, 0.062)), 0.04)
    d = join(d, ball(x, y, z, (0, 1.562, 0.062), (0.022, 0.016, 0.018)), 0.025)              # chin
    d = join(d, ball(ax, y, z, (0.041, 1.624, 0.050), (0.016, 0.018, 0.020)), 0.022)            # cheeks
    d = join(d, tube(ax, y, z, (0.012, 1.668, 0.078), (0.046, 1.668, 0.064), 0.009, 0.008), 0.016)  # brow
    d = np.maximum(d, -ball(ax, y, z, (0.030, 1.649, 0.096), (0.018, 0.012, 0.016)))
    d = join(d, tube(x, y, z, (0, 1.655, 0.080), (0, 1.622, 0.104), 0.007, 0.010), 0.012)       # nose
    d = join(d, ball(ax, y, z, (0.009, 1.616, 0.094), (0.007, 0.007, 0.009)), 0.007)
    ears = join(ball(ax, y, z, (0.077, 1.640, -0.004), (0.008, 0.028, 0.017)), ball(ax, y, z, (0.075, 1.622, 0.0), (0.007, 0.012, 0.010)), 0.01)
    d = join(d, ears, 0.006)
    d = join(d, tube(x, y, z, (0, 1.42, -0.018), (0, 1.58, -0.010), 0.054, 0.049), 0.03)       # neck
    return d


def lips(x, y, z):
    """A thin layer on the face, cut to the outline of a mouth."""
    ax = abs(x)
    w = np.sqrt(np.maximum(0, 1 - (ax / 0.0245) ** 2))
    middle = 1.5895 + 0.10 * ax ** 1.5
    upper = np.maximum(y - middle - 0.0062 * w * (1 - 0.18 * np.exp(-(ax / 0.004) ** 2)), middle + 0.0006 - y)
    lower = np.maximum(middle - 0.0006 - 0.0078 * w - y, y - middle + 0.0006)
    return np.maximum(head(x, y, z) - 0.0022 * w, np.maximum(np.minimum(upper, lower), 0.05 - z))


def eyelids(x, y, z):
    ax = abs(x)
    d = ball(ax, y, z, (0.030, 1.648, 0.0715), (0.0156, 0.0156, 0.0156))
    opening = np.maximum(abs(y - 1.6475 + 1.5 * (ax - 0.030) ** 2 * 8) - 0.0068, 0.074 - z)
    return np.maximum(d, -opening)


def brows(x, y, z):
    ax = abs(x)
    line = 1.6695 + 0.0045 * np.sin((ax - 0.012) / 0.038 * 2.4)
    thick = 0.0042 * np.clip((0.054 - ax) / 0.030, 0, 1) ** 0.6
    return np.maximum(head(x, y, z) - 0.0022, np.maximum(np.maximum(abs(y - line) - thick, 0.013 - ax), 0.03 - z))


def hand(x, y, z):
    ax = abs(x) - WRIST[0]
    along = ax * ARM[0] + (y - WRIST[1]) * ARM[1]
    out = ax * 0.766 + (y - WRIST[1]) * 0.643                   # Away from the body.
    d = tube(along, out, z, (-0.03, 0, 0), (0.02, 0, 0), 0.024, 0.024, 1.1)
    d = join(d, brick(along, out, z, (0.055, 0, 0.0), (0.045, 0.013, 0.038), 0.012), 0.02)
    for i, length in enumerate((0.058, 0.068, 0.063, 0.048)):
        fz = 0.029 - i * 0.019
        d = join(d, tube(along, out, z, (0.095, 0, fz), (0.095 + length * 0.55, -0.006, fz), 0.0088, 0.0080), 0.004)
        d = join(d, tube(along, out, z, (0.095 + length * 0.55, -0.006, fz), (0.095 + length, -0.022, fz * 0.95), 0.0080, 0.0068), 0.003)
    d = join(d, tube(along, out, z, (0.028, -0.004, 0.032), (0.082, -0.016, 0.060), 0.0115, 0.0088), 0.012)
    return d


def sleeves(x, y, z, grow=0.0, short=False):
    ax = abs(x)
    d = tube(ax, y, z, SHOULDER - [0.015, 0.004, 0], ELBOW, 0.060 + grow, 0.047 + grow)
    if short:
        return np.maximum(d, ((ax - SHOULDER[0]) * ARM[0] + (y - SHOULDER[1]) * ARM[1]) - 0.20)
    d = join(d, tube(ax, y, z, ELBOW, WRIST + ARM * 0.01, 0.046 + grow, 0.034 + grow), 0.02)
    return np.maximum(d, ((ax - WRIST[0]) * ARM[0] + (y - WRIST[1]) * ARM[1]) - 0.004)


def top(length=0.84, grow=0.008, short=False, wrinkle=0.0022):
    def shape(x, y, z):
        table = widened(TORSO, grow)
        table[0] = (length, table[0][1] + 0.004, table[0][2] + 0.004, 0)
        d = join(loft(x, y, z, table), sleeves(x, y, z, grow * 0.7, short), 0.045)
        return d + folds(x, y, z, wrinkle)
    return shape


def coat(hem=0.52, flare=0.04, grow=0.012):
    """A manteau: the long, loose coat many women wear outdoors."""
    def shape(x, y, z):
        table = [(hem, 0.168 + flare, 0.135 + flare, 0.0), (0.75, 0.178 + flare * 0.5, 0.138 + flare * 0.5, 0.0)] + widened(TORSO, grow)[1:]
        pleat = 0.004 * np.sin(np.arctan2(x, z) * 9) * np.clip((0.98 - y) * 3, 0, 1)
        return join(loft(x, y, z, table), sleeves(x, y, z, 0.012), 0.045) + folds(x, y, z, 0.0018) + pleat
    return shape


def trousers(x, y, z):
    ax = abs(x)
    d = loft(x, y, z, [(0.80, 0.160, 0.108, -0.004), (0.90, 0.170, 0.120, -0.008), (1.03, 0.150, 0.106, 0)])
    leg = join(tube(ax, y, z, HIP - [0, 0.04, 0.004], KNEE, 0.084, 0.062), tube(ax, y, z, KNEE, ANKLE - [0, 0.02, 0], 0.060, 0.050), 0.03)
    d = join(d, leg, 0.035) + folds(x, y, z, 0.0022)
    return np.maximum(d, 0.052 - y)


def shoes(x, y, z):
    ax = abs(x)
    d = join(tube(ax, y, z, (0.10, 0.045, -0.035), (0.106, 0.036, 0.130), 0.042, 0.038), tube(ax, y, z, (0.10, 0.11, -0.012), (0.10, 0.05, -0.01), 0.040, 0.044), 0.03)
    return np.maximum(d, 0.004 - y)


def soles(x, y, z):
    ax = abs(x)
    d = tube(ax, y * 0, z, (0.10, 0, -0.038), (0.106, 0, 0.134), 0.047, 0.043)
    return np.maximum(d, np.maximum(-y, y - 0.022))


def hair_short(x, y, z):
    skull = ball(x, y, z, (0, 1.685, -0.012), (0.086, 0.094, 0.103))
    strands = 0.0022 * np.sin(150 * x + 30 * np.sin(20 * y)) + 0.0015 * np.sin(210 * z + 40 * y)
    face = np.maximum(np.maximum(y - 1.722 - 0.10 * abs(x), 0.030 - z), -(z - 0.03))
    opening = np.maximum(y - 1.722 + 1.6 * x * x, 0.034 - z)
    nape = 1.612 - y + 0.25 * np.maximum(z + 0.02, 0)
    return np.maximum(np.maximum(skull + strands, -opening), nape)


def beard(x, y, z):
    d = head(x, y, z) - 0.0042 + 0.0012 * np.sin(260 * x) * np.sin(230 * y)
    # The upper edge runs from the lip up to the sideburns.
    edge = y - 1.600 - 0.75 * np.maximum(0, 0.052 - z)
    edge = np.minimum(edge, np.maximum(y - 1.611, abs(x) - 0.030))
    mouth = ball(x, y, z, (0, 1.590, 0.095), (0.024, 0.0095, 0.03))
    d = np.maximum(d, np.maximum(edge, np.maximum(1.548 - y, 0.008 - z)))
    nose = ball(x, y, z, (0, 1.617, 0.10), (0.019, 0.0105, 0.03))
    return np.maximum(np.maximum(d, -mouth), -nose)


def moustache(x, y, z):
    return tube(abs(x), y, z, (0.002, 1.6055, 0.090), (0.026, 1.596, 0.0755), 0.0058, 0.0025)


def fringe(x, y, z):
    """The hair that shows in front of a loosely worn scarf."""
    d = ball(x, y, z, (0, 1.685, 0.0), (0.078, 0.083, 0.095)) + 0.002 * np.sin(190 * x + 30 * y)
    opening = np.maximum(y - 1.716 + 2.4 * x * x + 0.18 * abs(x - 0.012), 0.020 - z)
    return np.maximum(np.maximum(d, -opening), np.maximum(1.66 - y, -0.03 - z))


def scarf(x, y, z):
    d = ball(x, y, z, (0, 1.690, -0.022), (0.094, 0.100, 0.108))
    d = join(d, tube(x, y, z, (0, 1.60, -0.010), (0, 1.47, 0.002), 0.082, 0.088, 0.95), 0.05)
    d = join(d, ball(x, y, z, (0, 1.425, 0.012), (0.150, 0.055, 0.118)), 0.05)                # over the shoulders
    d = join(d, tube(x, y, z, (0.012, 1.45, 0.100), (0.035, 1.245, 0.128), 0.060, 0.050, 0.28), 0.03)
    d = d + 0.0035 * np.sin(60 * y + 22 * x + 4 * np.sin(25 * x)) * np.clip((1.62 - y) * 8, 0, 1)
    face = ball(x, y, z, (0, 1.634, 0.105), (0.064, 0.094, 0.115))
    return np.maximum(d, -face)


def outer(x, y, z, grow):
    return join(loft(x, y, z, widened(TORSO, grow)), sleeves(x, y, z, grow * 0.7), 0.045)


def apron(x, y, z):
    skirt = loft(x, y, z, [(0.58, 0.222, 0.182, 0.0), (0.75, 0.210, 0.170, 0.0), (1.0, 0.196, 0.146, 0.0), (1.1, 0.17, 0.128, 0)])
    d = abs(join(outer(x, y, z, 0.028), skirt, 0.02)) - 0.006
    width = np.interp(y, [0.6, 1.04, 1.10, 1.36], [0.150, 0.155, 0.115, 0.092])
    return np.maximum(np.maximum(d, abs(x) - width), np.maximum(0.03 - z, np.maximum(0.62 - y, y - 1.36)))


def waistcoat(x, y, z):
    d = np.maximum(outer(x, y, z, 0.023), 0.90 - y)
    opening = np.maximum(abs(x) - (y - 1.20) * 0.30, -z)
    armholes = abs(x) - np.interp(y, [1.05, 1.18, 1.28, 1.46], [0.26, 0.20, 0.150, 0.118])
    return np.maximum(np.maximum(np.maximum(d, -opening), armholes), y - 1.462)


def jacket(x, y, z):
    opening = np.maximum(abs(x) - np.interp(y, [0.80, 1.2, 1.46], [0.020, 0.030, 0.062]), -z)
    return np.maximum(top(0.83, 0.017, False, 0.0026)(x, y, z), -opening)


def jacket_front(x, y, z):
    """The strip of shirt that shows between open jacket fronts."""
    d = loft(x, y, z, widened(TORSO, 0.009))
    return np.maximum(np.maximum(d, abs(x) - np.interp(y, [0.9, 1.2, 1.46], [0.032, 0.044, 0.076])), np.maximum(-z, 0.875 - y))


def collar(x, y, z):
    d = abs(tube(x, y, z, (0, 1.455, -0.014), (0, 1.505, -0.016), 0.076, 0.069)) - 0.005
    return np.maximum(np.maximum(d, y - 1.508 + 0.35 * np.maximum(z, 0)), np.maximum(1.45 - y, z - 0.05 - 0.0 * x))


def belt(x, y, z):
    return np.maximum(loft(x, y, z, widened(TORSO, 0.014)), abs(y - 0.985) - 0.017)


def pack(x, y, z):
    d = brick(x, y, z, (0, 1.235, -0.205), (0.150, 0.215, 0.085), 0.055)
    d = join(d, brick(x, y, z, (0, 1.155, -0.295), (0.110, 0.105, 0.035), 0.030), 0.008)
    d = join(d, tube(x, y, z, (-0.035, 1.452, -0.165), (0.035, 1.452, -0.165), 0.011, 0.011), 0.006)
    seam = abs(z + 0.215) - 0.003
    return d + 0.004 * np.exp(-(seam / 0.006) ** 2) + folds(x, y, z, 0.0012)


def straps(x, y, z):
    d = loft(x, y, z, widened(TORSO, 0.030))
    d = abs(join(d, ball(x, y, z, (0, 1.42, -0.01), (0.12, 0.062, 0.10)), 0.03)) - 0.006
    return np.maximum(np.maximum(d, abs(abs(x) - np.interp(y, [1.05, 1.3], [0.125, 0.092])) - 0.021), 1.06 - y)


# --- Turning clay into a mesh ---------------------------------------------------

def surface(fn, low, high, step):
    axes = [np.arange(a, b, step, dtype=np.float64) for a, b in zip(low, high)]
    x, y, z = np.meshgrid(*axes, indexing="ij", sparse=True)
    field = np.broadcast_to(fn(x, y, z), [len(a) for a in axes]).astype(np.float32)
    grid = openvdb.FloatGrid(background=float(step * 3))
    grid.copyFromArray(np.ascontiguousarray(np.clip(field, -step * 3, step * 3)))
    points, quads = grid.convertToQuads(isovalue=0.0)
    return points * step + np.array(low), quads


def thin(points, quads, target):
    """Drops to the wanted number of triangles, keeping the shape."""
    mesh = bpy.data.meshes.new("part")
    mesh.from_pydata(points.tolist(), [], quads.tolist())
    thing = bpy.data.objects.new("part", mesh)
    bpy.context.collection.objects.link(thing)
    activate(thing)
    count = len(quads) * 2
    if count > target:
        modifier = thing.modifiers.new("thin", "DECIMATE")
        modifier.ratio = target / count
        bpy.ops.object.modifier_apply(modifier="thin")
    mesh.calc_loop_triangles()
    out = np.array([v.co for v in mesh.vertices]), np.array([t.vertices for t in mesh.loop_triangles])
    bpy.data.objects.remove(thing)
    bpy.data.meshes.remove(mesh)
    return out


def slope(fn, p, e=0.002):
    x, y, z = p.T
    n = np.stack([fn(x + e, y, z) - fn(x - e, y, z), fn(x, y + e, z) - fn(x, y - e, z), fn(x, y, z + e) - fn(x, y, z - e)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def weights(points, allowed):
    """How strongly each bone pulls each point, fading smoothly at the joints."""
    away = []
    for name in allowed:
        a, b, _ = BONES[name]
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        t = np.clip((points - a) @ d / d.dot(d), 0, 1)
        away.append(np.linalg.norm(points - a - t[:, None] * d, axis=1))
    away = np.array(away)
    pull = np.maximum(0, 1 - (away - away.min(0)) / 0.075) ** 2
    pull[np.argsort(np.argsort(-pull, 0), 0) > 3] = 0      # At most four bones each.
    return pull / pull.sum(0)


def both(*names):
    return [n + s for n in names for s in (".L", ".R")]


TRUNK = ["hips", "spine", "chest"]
UPPER = TRUNK + both("upper_arm", "forearm")
WHOLE = ((-0.66, 0.40, -0.36), (0.66, 1.56, 0.30))
FACE = ((-0.13, 1.40, -0.15), (0.13, 1.81, 0.15))
LOW = ((-0.24, 0.0, -0.20), (0.24, 1.08, 0.24))

#        name: (formula, bounds, grid step, triangles, bones, material)
def part(fn, bounds, step, budget, bones, material="cloth"):
    return dict(fn=fn, bounds=bounds, step=step, budget=budget, bones=bones, material=material)


HEAD_PART = part(head, FACE, 0.0025, 900, ["head", "neck", "chest"], "skin")
PARTS = {
    "head": HEAD_PART,
    "hands": part(hand, ((-0.68, 0.82, -0.07), (0.68, 1.08, 0.09)), 0.003, 420, both("hand", "forearm"), "skin"),
    "lips": part(lips, ((-0.03, 1.575, 0.05), (0.03, 1.605, 0.105)), 0.0008, 110, ["head"], "skin"),
    "lids": part(eyelids, ((-0.05, 1.628, 0.055), (0.05, 1.67, 0.09)), 0.0011, 120, ["head"], "skin"),
    "brows": part(brows, ((-0.06, 1.655, 0.03), (0.06, 1.69, 0.11)), 0.0009, 90, ["head"], "hair"),
    "hair": part(hair_short, FACE, 0.0035, 360, ["head"], "hair"),
    "fringe": part(fringe, FACE, 0.003, 220, ["head"], "hair"),
    "beard": part(beard, FACE, 0.0025, 240, ["head"], "hair"),
    "moustache": part(moustache, FACE, 0.0014, 50, ["head"], "hair"),
    "scarf": part(scarf, ((-0.19, 1.10, -0.17), (0.19, 1.81, 0.19)), 0.0045, 860, ["head", "neck", "chest", "spine"]),
    "shirt_in": part(top(0.95), WHOLE, 0.0075, 760, UPPER),       # Tucked in.
    "shirt": part(top(), WHOLE, 0.0075, 760, UPPER),
    "polo": part(top(0.86, 0.010, True), WHOLE, 0.0075, 560, UPPER),
    "bare_arms": part(lambda x, y, z: sleeves(x, y, z, -0.008), WHOLE, 0.006, 260, both("upper_arm", "forearm"), "skin"),
    "jacket": part(jacket, WHOLE, 0.0075, 820, UPPER),
    "front": part(jacket_front, ((-0.10, 0.80, 0.0), (0.10, 1.50, 0.18)), 0.005, 100, TRUNK),
    "coat": part(coat(), WHOLE, 0.0075, 900, UPPER + both("thigh")),
    "coat_long": part(coat(0.34, 0.035), ((-0.66, 0.28, -0.36), (0.66, 1.56, 0.30)), 0.0075, 950, UPPER + both("thigh", "shin")),
    "trousers": part(trousers, LOW, 0.007, 640, ["hips"] + both("thigh", "shin")),
    "shoes": part(shoes, ((-0.18, -0.02, -0.10), (0.18, 0.18, 0.20)), 0.005, 220, both("foot")),
    "soles": part(soles, ((-0.18, -0.02, -0.11), (0.18, 0.05, 0.21)), 0.005, 90, both("foot")),
    "collar": part(collar, ((-0.11, 1.42, -0.12), (0.11, 1.53, 0.10)), 0.004, 130, ["chest", "neck"]),
    "belt": part(belt, ((-0.22, 0.94, -0.18), (0.22, 1.03, 0.18)), 0.006, 90, ["hips"]),
    "apron": part(apron, ((-0.22, 0.56, 0.0), (0.22, 1.40, 0.24)), 0.005, 320, TRUNK + both("thigh")),
    "waistcoat": part(waistcoat, WHOLE, 0.005, 860, TRUNK),
    "pack": part(pack, ((-0.2, 0.95, -0.38), (0.2, 1.50, -0.05)), 0.006, 420, ["chest", "spine"]),
    "straps": part(straps, ((-0.2, 1.02, -0.20), (0.2, 1.53, 0.20)), 0.005, 220, ["chest", "spine"]),
}

SKIN = ["#c08e68", "#b27f5a", "#cc9d78", "#a87450"]
BASE = ["head", "hands", "lips", "lids", "brows", "trousers", "shoes", "soles"]
MAN, WOMAN = BASE + ["hair"], BASE + ["scarf", "fringe"]
# Each person: parts, colours, skin tone, hair colour.
PEOPLE = {
    "traveller": (MAN + ["jacket", "front", "collar", "pack", "straps"], dict(jacket="#33546b", front="#d8cfbd", collar="#33546b", trousers="#3a3f4c", shoes="#8a5a38", pack="#a8562f", straps="#5d3521"), 0, "#1d1612"),
    "man_1": (MAN + ["shirt_in", "collar", "belt"], dict(shirt_in="#c9d3da", collar="#c9d3da", trousers="#4b4438", shoes="#2b211a", belt="#2b1c12"), 1, "#17120f"),
    "man_2": (MAN + ["jacket", "front", "collar", "moustache"], dict(jacket="#5a5147", front="#e3ddd0", collar="#e3ddd0", trousers="#35322e", shoes="#241a14"), 0, "#4a443e"),
    "man_3": (MAN + ["polo", "bare_arms", "beard"], dict(polo="#6d3b34", trousers="#55606b", shoes="#c9c2b4"), 2, "#1b1410"),
    "elder": (MAN + ["shirt_in", "collar", "waistcoat", "beard"], dict(shirt_in="#ded8c8", collar="#ded8c8", waistcoat="#574a3b", trousers="#403a33", shoes="#2a211a"), 1, "#b9b4aa"),
    "vendor": (MAN + ["shirt_in", "collar", "apron", "moustache"], dict(shirt_in="#8d9f86", collar="#8d9f86", apron="#7a4a2c", trousers="#3b3833", shoes="#2a211a"), 3, "#17120f"),
    "barista": (MAN + ["shirt_in", "collar", "apron", "beard"], dict(shirt_in="#2e3134", collar="#2e3134", apron="#4a5a4a", trousers="#33302d", shoes="#8c8375"), 0, "#241a13"),
    "musician": (MAN + ["shirt_in", "collar", "waistcoat", "beard"], dict(shirt_in="#ece6d8", collar="#ece6d8", waistcoat="#2a2c3e", trousers="#23222a", shoes="#1a1512"), 0, "#241c17"),
    "woman_1": (WOMAN + ["coat"], dict(coat="#2f6b6b", scarf="#d9b46a", trousers="#33333b", shoes="#5b3c2b"), 2, "#2a1a12"),
    "woman_2": (WOMAN + ["coat"], dict(coat="#8c5560", scarf="#e2d5c3", trousers="#3c3a41", shoes="#d6cbbb"), 0, "#1a1310"),
    "woman_3": (WOMAN + ["coat_long"], dict(coat_long="#2d2c33", scarf="#4b5a7c", trousers="#222126", shoes="#1d1917"), 1, "#15100d"),
    "waitress": (WOMAN + ["coat", "apron"], dict(coat="#4f5b46", scarf="#b8552f", apron="#e6dcc6", trousers="#302e2c", shoes="#2a211a"), 2, "#1f1510"),
}


def shade(code):
    """The game reads vertex colours as ordinary screen (sRGB) values."""
    return np.array([int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def eyes():
    """Two eyeballs: only the front, with white, iris and pupil rings."""
    points, faces, tints, normals = [], [], [], []
    rings = [(0.0, "#120c0a"), (0.20, "#120c0a"), (0.20, "#4a2c1a"), (0.50, "#3a2114"), (0.50, "#d8d2ca"), (1.35, "#c9beb4")]
    for side in (-1, 1):
        start, n = len(points), 12
        for angle, tone in rings:
            for k in range(n):
                t = 2 * math.pi * k / n
                d = np.array([math.sin(angle) * math.cos(t), math.sin(angle) * math.sin(t), math.cos(angle)])
                points.append(np.array([side * 0.030, 1.648, 0.0715]) + d * 0.0140)
                normals.append(d)
                tints.append(shade(tone))
        for r in (0, 2, 4):
            for k in range(n):
                a, b = start + r * n + k, start + r * n + (k + 1) % n
                faces += [(a, a + n, b + n), (a, b + n, b)]
    return np.array(points), np.array(faces), np.array(normals), np.array(tints)


def paint_skin(p, base):
    """Warmer cheeks, nose and ears; a hint of shaved beard shade."""
    tint = np.repeat(base[None], len(p), 0)
    x, y, z = p.T
    warm = np.exp(-((abs(x) - 0.042) ** 2 + (y - 1.618) ** 2) / 0.0004) * (z > 0.03) + np.exp(-(x ** 2 + (y - 1.62) ** 2 + (z - 0.105) ** 2) / 0.0003)
    return tint * (1 + warm[:, None] * np.array([0.10, -0.13, -0.15]))


_cache = {}


def build(name):
    names, colours, tone, hair = PEOPLE[name]
    skin = shade(SKIN[tone])
    fixed = {"head": skin, "hands": skin, "lids": skin * [0.93, 0.86, 0.84], "bare_arms": skin, "lips": skin * [0.92, 0.72, 0.68],
             "soles": shade("#d5cdbd") if name in ("traveller", "man_3") else shade("#1c1714")}
    for k in ("hair", "brows", "beard", "moustache", "fringe"):
        fixed[k] = shade(hair)
    points, faces, normals, tints, slots, pulls = [], [], [], [], [], {b: [] for b in BONES}
    total = 0
    for n in names + ["eyes"]:
        if n == "eyes":
            p, f, normal, tint = eyes()
            bones, material = ["head"], "skin"
        else:
            spec = PARTS[n]
            if n not in _cache:
                _cache[n] = thin(*surface(spec["fn"], *spec["bounds"], spec["step"]), spec["budget"])
            p, f = _cache[n]
            normal = slope(spec["fn"], p)
            base = shade(colours[n]) if n in colours else fixed[n]
            tint = paint_skin(p, base) if n == "head" else np.repeat(base[None], len(p), 0)
            bones, material = spec["bones"], spec["material"]
            # Shade: how much of the space just outside is filled by the body?
            open_sky = np.ones(len(p))
            for reach, share in ((0.015, 0.3), (0.04, 0.3), (0.09, 0.4)):
                q = (p + normal * reach).T
                gap = np.min([PARTS[o]["fn"](*q) for o in names if o not in ("lids", "lips", "brows", "soles")], 0)
                open_sky -= share * np.clip(1 - gap / reach, 0, 1)
            tint = tint * np.clip(0.35 + 0.65 * open_sky, 0.2, 1)[:, None] ** 0.6
        pull = weights(p, bones)
        for b in BONES:
            pulls[b].append(pull[bones.index(b)] if b in bones else np.zeros(len(p)))
        points.append(p); faces.append(f + total); normals.append(normal); tints.append(tint)
        slots += [("cloth", "skin", "hair").index(material)] * len(f)
        total += len(p)
    points, faces, normals, tints = map(np.concatenate, (points, faces, normals, tints))

    return assemble(name, points, faces, normals, tints, slots, np.array([np.concatenate(pulls[b]) for b in BONES]))


def assemble(name, points, faces, normals, tints, kinds, pull):
    """Makes one mesh. kinds: 0 cloth, 1 skin, 2 hair, for each triangle."""
    turn = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)     # y-up to Blender's z-up
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(turn(points).tolist(), [], faces.tolist())
    mesh.materials.append(bpy.data.materials.new("person"))
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    kind = np.zeros(len(points))
    kind[faces.ravel()] = np.repeat(kinds, 3)
    order = np.argsort(-pull, 0)[:4]
    share = np.take_along_axis(pull, order, 0)
    share = share / share.sum(0)
    loops = faces.ravel()
    # Godot offers spare channels for such data: the third to sixth sets of
    # texture coordinates arrive in the shader as CUSTOM0 and CUSTOM1.
    # The exporter flips v, so it is flipped here first.
    for label, u, v in (("metres", points[:, 0] + points[:, 2], points[:, 1]), ("kind", kind, kind * 0),
                        ("bones_a", order[0], order[1]), ("bones_b", order[2], order[3]), ("pull_a", share[0], share[1]), ("pull_b", share[2], share[3])):
        layer = mesh.uv_layers.new(name=label)
        layer.data.foreach_set("uv", np.stack([u[loops], 1 - v[loops]], 1).astype(np.float32).ravel())
    colour = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    colour.data.foreach_set("color", np.concatenate([np.clip(tints, 0, 1), np.ones((len(tints), 1))], 1).ravel())
    mesh.color_attributes.active_color = colour
    mesh.normals_split_custom_set_from_vertices(turn(normals).tolist())
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    return thing


# --- Movement ----------------------------------------------------

def spin(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 3, Vector(axis))


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def arm(pose, side, swing=0, lower=33, twist=0, bend=8, wrist=0, out=0):
    """swing: forwards. lower: down from the resting pose. twist: turns the
    forearm inwards. bend: elbow."""
    s = 1 if side == "L" else -1
    along = (ARM[0] * s, ARM[1], 0)
    pose["upper_arm." + side] = spin(Z, out * s) @ spin(X, -swing) @ spin(Z, -lower * s) @ spin(along, twist * s)
    pose["forearm." + side] = spin((0.766, 0.643 * s, 0), -bend)
    pose["hand." + side] = spin(Z, wrist * s)


def leg(pose, side, ankle_y, ankle_z, pitch, hip_drop=0.0, spread=0):
    """Works out thigh and knee angles that put the ankle at a chosen spot."""
    s = 1 if side == "L" else -1
    down, ahead = HIP[1] - hip_drop - ankle_y, ankle_z
    reach = min(math.hypot(down, ahead), (THIGH_LENGTH + SHIN_LENGTH) * 0.999)
    knee = math.pi - math.acos(np.clip((THIGH_LENGTH ** 2 + SHIN_LENGTH ** 2 - reach ** 2) / (2 * THIGH_LENGTH * SHIN_LENGTH), -1, 1))
    lift = math.atan2(ahead, down) + math.acos(np.clip((THIGH_LENGTH ** 2 + reach ** 2 - SHIN_LENGTH ** 2) / (2 * THIGH_LENGTH * reach), -1, 1))
    lift, knee = math.degrees(lift), math.degrees(knee)
    pose["thigh." + side] = spin(Y, spread * s) @ spin(X, -lift)
    pose["shin." + side] = spin(X, knee)
    pose["foot." + side] = spin(X, pitch + lift - knee)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def stand(pose, drop=0.012, sway=0.0):
    for side in "LR":
        leg(pose, side, 0.085, -0.01 + (0.03 if side == "L" else -0.02), 0, drop, 6)
    return (sway, -drop, 0)


def gait(stride, duty, drop, bounce, lift, lean, arms, bend, toe_off):
    """A walk or run. The planted foot slides back exactly as fast as the body
    moves forward, so feet do not skate."""
    def frame(t):
        pose, travel = {}, stride * duty
        fall = drop + bounce * math.cos(4 * math.pi * t) * (1 if duty >= 0.5 else -1)
        for side, shift in (("L", 0.0), ("R", 0.5)):
            p = (t + shift) % 1
            if p < duty:
                q = p / duty
                z, heel = travel * (0.5 - q), ease((q - 0.55) / 0.45) * toe_off - (1 - ease(q / 0.18)) * 16
                y = 0.085 + 0.13 * math.sin(math.radians(max(heel, 0)))
            else:
                q = (p - duty) / (1 - duty)
                z, heel = travel * (ease(q) - 0.5), toe_off * (1 - ease(q * 1.3)) - 16 * ease(q * 1.6 - 0.6)
                y = 0.085 + 0.13 * math.sin(math.radians(toe_off)) * (1 - ease(q * 1.6)) + lift * math.sin(math.pi * q)
            leg(pose, side, y, z, heel, fall)
        swing = math.cos(2 * math.pi * t)
        arm(pose, "L", -arms * swing + lean, 31, 12, bend + arms * 0.35 * (1 - swing))
        arm(pose, "R", arms * swing + lean, 31, 12, bend + arms * 0.35 * (1 + swing))
        pose["hips"] = spin(Y, -5 * swing)
        pose["spine"] = spin(X, lean) @ spin(Y, 5 * swing)
        pose["chest"] = spin(Y, 5 * swing)
        pose["neck"] = spin(X, -lean * 0.6)
        pose["head"] = spin(Y, -5 * swing)
        return pose, (0.012 * math.sin(2 * math.pi * t), -fall, 0)
    return frame


def idle(t):
    pose, breath = {}, math.sin(2 * math.pi * t * 2)
    offset = stand(pose, 0.012, 0.012 * math.sin(2 * math.pi * t))
    arm(pose, "L", 3 + breath, 32, 14, 12)
    arm(pose, "R", 2 - breath, 31, 14, 14)
    pose["chest"] = spin(X, -1.0 * breath)
    pose["head"] = spin(Y, 12 * math.sin(2 * math.pi * t)) @ spin(X, 1.5 * breath)
    return pose, offset


def talk(t):
    pose, w = {}, 2 * math.pi * t
    offset = stand(pose)
    arm(pose, "R", 28 + 9 * math.sin(2 * w), 27, 38 + 14 * math.sin(3 * w), 82 + 14 * math.sin(2 * w + 1))
    arm(pose, "L", 10 + 5 * math.sin(w), 30, 34, 52 + 16 * max(0, math.sin(w + 2)))
    pose["head"] = spin(X, 4 * math.sin(4 * w)) @ spin(Y, 5 * math.sin(w))
    pose["chest"] = spin(Y, 3 * math.sin(w))
    return pose, offset


def wave(t):
    pose, w = {}, 2 * math.pi * t
    offset = stand(pose)
    arm(pose, "L", 3, 32, 14, 12)
    arm(pose, "R", 0, -58, -80, 72 + 16 * math.sin(2 * w), 12 * math.sin(2 * w + 0.6))
    pose["head"] = spin(Z, 4) @ spin(X, 2)
    return pose, offset


def give(t):
    pose, k = {}, ease(t * 3) * (1 - ease(t * 3 - 2))
    offset = stand(pose)
    arm(pose, "L", 3 + 42 * k, 32 - 2 * k, 14 + 16 * k, 12 + 42 * k)
    arm(pose, "R", 2 + 42 * k, 31 - 1 * k, 14 + 16 * k, 14 + 40 * k)
    pose["spine"] = spin(X, 9 * k)
    pose["head"] = spin(X, 5 * k)
    return pose, offset


SEAT = 0.46      # How far the hips come down onto a 45 cm chair.


def seated(pose):
    for side in "LR":
        leg(pose, side, 0.085, 0.40, 0, SEAT, 7)
    return (0, -SEAT, 0)


def sit(t):
    pose, w = {}, 2 * math.pi * t
    offset = seated(pose)
    for side in "LR":
        arm(pose, side, 24, 30, 24, 52)
    pose["chest"] = spin(X, 2 + math.sin(2 * w))
    pose["head"] = spin(Y, 14 * math.sin(w)) @ spin(X, 2)
    return pose, offset


def sit_talk(t):
    pose, w = {}, 2 * math.pi * t
    offset = seated(pose)
    arm(pose, "L", 24, 30, 24, 52)
    arm(pose, "R", 34 + 8 * math.sin(2 * w), 27, 34 + 12 * math.sin(3 * w), 84 + 14 * math.sin(2 * w + 1))
    pose["chest"] = spin(X, 5) @ spin(Y, 4 * math.sin(w))
    pose["head"] = spin(X, 4 * math.sin(4 * w)) @ spin(Y, 9)
    return pose, offset


FLOOR = 0.80


def sit_floor(t):
    """Cross-legged, as people sit on a carpeted takht or a picnic rug."""
    pose, w = {}, 2 * math.pi * t
    for side in "LR":
        s = 1 if side == "L" else -1
        pose["thigh." + side] = spin(Y, 52 * s) @ spin(X, -84)
        pose["shin." + side] = spin(Z, 0) @ spin(X, 138) if side == "L" else spin(X, 132)
        pose["foot." + side] = spin(X, 25)
        arm(pose, side, 26, 27, 26, 58)
    pose["spine"] = spin(X, 6)
    pose["head"] = spin(Y, 16 * math.sin(w)) @ spin(X, 3 * math.sin(2 * w))
    return pose, (0, -FLOOR, 0)


def play_santur(t):
    """Two light hammers over a flat board on a low table."""
    pose, w = {}, 2 * math.pi * t
    offset = seated(pose)
    for side, shift in (("L", 0), ("R", math.pi)):
        arm(pose, side, 26 + 3 * math.sin(w + shift), 27, 20 + 12 * math.sin(w * 1 + shift * 0.5), 62 + 9 * math.sin(6 * w + shift))
    pose["spine"] = spin(X, 7)
    pose["head"] = spin(X, 13 + 2 * math.sin(2 * w)) @ spin(Y, 6 * math.sin(w))
    return pose, offset


def play_tar(t):
    """The neck lies out to the left; the right hand plucks near the waist."""
    pose, w = {}, 2 * math.pi * t
    offset = seated(pose)
    arm(pose, "L", 26, 14, 4, 88 + 5 * math.sin(w))
    arm(pose, "R", 14, 26, 62 + 5 * math.sin(8 * w), 82)
    pose["spine"] = spin(X, 5) @ spin(Y, -6)
    pose["head"] = spin(X, 8 + 3 * math.sin(2 * w)) @ spin(Y, 14)
    return pose, offset


def play_tombak(t):
    """A goblet drum across the lap, played with the fingers of both hands."""
    pose, w = {}, 2 * math.pi * t
    offset = seated(pose)
    arm(pose, "L", 30, 26, 44 + 4 * math.sin(8 * w), 76 + 7 * math.sin(6 * w))
    arm(pose, "R", 26, 26, 50 + 5 * math.sin(6 * w), 70 + 9 * math.sin(8 * w))
    pose["spine"] = spin(X, 5) @ spin(Y, 5)
    pose["head"] = spin(X, 6 + 5 * math.sin(4 * w))
    return pose, offset


# name: (movement, seconds). One walk cycle covers 1.65 m, one jog cycle 3 m.
CLIPS = {
    "idle": (idle, 6.0), "walk": (gait(1.65, 0.60, 0.050, 0.012, 0.045, 3, 24, 16, 42), 1.0),
    "jog": (gait(3.00, 0.30, 0.075, 0.030, 0.17, 11, 42, 68, 55), 0.72),
    "talk": (talk, 4.0), "wave": (wave, 1.6), "give": (give, 2.4), "sit": (sit, 6.0), "sit_talk": (sit_talk, 4.0), "sit_floor": (sit_floor, 6.0),
    "santur": (play_santur, 2.4), "tar": (play_tar, 2.4), "tombak": (play_tombak, 2.4),
}


def write_moves(path, bones, clips):
    """Every frame is one row: three texels (a 3 x 4 matrix) for each bone.
    Returns {clip: [first row, frames, seconds]}."""
    rows, index = [], {}
    for name, (movement, seconds) in clips.items():
        frames = round(seconds * 30)
        index[name] = [len(rows), frames, seconds]
        for f in range(frames + 1):
            pose, offset = movement(f / frames)
            placed, row = {}, []
            for bone, (head, _, parent) in bones.items():
                joint = Matrix.Translation(Vector(head))
                turned = joint @ pose.get(bone, Matrix.Identity(3)).to_4x4() @ joint.inverted()
                placed[bone] = placed[parent] @ turned if parent else Matrix.Translation(Vector(offset)) @ turned
                row.append(np.array(placed[bone])[:3])
            rows.append(np.concatenate(row))
    np.array(rows, dtype=np.float16).tofile(os.path.join(ROOT, path))
    return index


def save(thing, name):
    activate(thing)
    output = "assets/models/people/%s.glb" % name
    os.makedirs(os.path.join(ROOT, "assets/models/people"), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, output), export_format="GLB", use_selection=True, export_image_format="NONE", export_vertex_color="ACTIVE")
    print("model: %-14s %5d triangles" % (name, triangles(thing)), flush=True)
    return {"id": name, "type": "person", "source": SCRIPT, "output": output, "triangles": triangles(thing), "moves": "people_moves"}


def main():
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(PEOPLE)
    entries = []
    for name in wanted:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        entries.append(save(build(name), name))
    output = "assets/models/people/moves.bin"
    entries.append({"id": "people_moves", "type": "moves", "source": SCRIPT, "output": output, "bones": len(BONES), "clips": write_moves(output, BONES, CLIPS)})
    record(entries)


if __name__ == "__main__":
    main()
