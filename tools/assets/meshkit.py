"""Small helpers for building meshes by hand in Blender.

Shapes are written the way you would sketch a facade: x runs along the wall,
y is up, z comes out of the wall towards the viewer. Texture coordinates are in
metres, so a brick is the same size on every model.
"""
import math, os
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


class Shape:
    def __init__(self, name):
        self.name, self.points, self.faces, self.uvs, self.materials, self.smooth = name, [], [], [], [], []

    def face(self, corners, material, uv=None, smooth=False):
        """Corners run anticlockwise when seen from the front."""
        corners = [Vector(c) for c in corners]
        if uv is None:
            uv = self._flat_uv(corners)
        start = len(self.points)
        self.points += corners
        self.faces.append(list(range(start, start + len(corners))))
        self.uvs.append(uv)
        self.materials.append(material)
        self.smooth.append(smooth)

    @staticmethod
    def _flat_uv(corners):
        n = (corners[1] - corners[0]).cross(corners[2] - corners[0])
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if az >= ax and az >= ay:
            return [(c.x, c.y) for c in corners]
        if ax >= ay:
            return [(c.z, c.y) for c in corners]
        return [(c.x, c.z) for c in corners]

    def box(self, low, high, material, skip=""):
        """skip: letters of the sides to leave out. l r b t k f = left, right,
        bottom, top, back, front. Hidden sides cost triangles for nothing."""
        (x0, y0, z0), (x1, y1, z1) = low, high
        sides = {
            "f": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            "k": [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
            "l": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            "r": [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
            "t": [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],
            "b": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        }
        for side, corners in sides.items():
            if side not in skip:
                self.face(corners, material)

    def wall_with_arch(self, x0, x1, y0, y1, z, curve, material):
        """A flat wall with an arch-shaped hole that reaches down to y0."""
        left, right = curve[0], curve[-1]
        if left[0] > x0:
            self.face([(x0, y0, z), (left[0], y0, z), (left[0], y1, z), (x0, y1, z)], material)
        if right[0] < x1:
            self.face([(right[0], y0, z), (x1, y0, z), (x1, y1, z), (right[0], y1, z)], material)
        for (ax, ay), (bx, by) in zip(curve, curve[1:]):
            if bx - ax > 1e-5:
                self.face([(ax, ay, z), (bx, by, z), (bx, y1, z), (ax, y1, z)], material)

    def sweep(self, curve, z_front, z_back, material, smooth=False):
        """The inside surface of an arch or doorway, from front to back."""
        travelled = 0.0
        for (ax, ay), (bx, by) in zip(curve, curve[1:]):
            step = math.hypot(bx - ax, by - ay)
            uv = [(z_front, travelled), (z_back, travelled), (z_back, travelled + step), (z_front, travelled + step)]
            self.face([(ax, ay, z_front), (ax, ay, z_back), (bx, by, z_back), (bx, by, z_front)], material, uv, smooth)
            travelled += step

    def fill_arch(self, curve, y0, z, material):
        """A flat panel filling an arch-shaped hole above y0."""
        for (ax, ay), (bx, by) in zip(curve, curve[1:]):
            if bx - ax > 1e-5 and max(ay, by) > y0:
                self.face([(ax, y0, z), (bx, y0, z), (bx, max(by, y0), z), (ax, max(ay, y0), z)], material)

    def rope(self, curve, z, radius, material, sides=5):
        """A half-round moulding following a curve on the wall."""
        rings, travelled = [], 0.0
        for i, (x, y) in enumerate(curve):
            ax, ay = curve[max(i - 1, 0)]
            bx, by = curve[min(i + 1, len(curve) - 1)]
            length = math.hypot(bx - ax, by - ay) or 1
            nx, ny = -(by - ay) / length, (bx - ax) / length
            if i:
                travelled += math.hypot(x - curve[i - 1][0], y - curve[i - 1][1])
            rings.append(([(x + nx * radius * math.cos(a), y + ny * radius * math.cos(a), z + radius * math.sin(a))
                           for a in (math.pi * k / (sides - 1) for k in range(sides))], travelled))
        for (r0, t0), (r1, t1) in zip(rings, rings[1:]):
            for k in range(sides - 1):
                uv = [(t0, k * 0.03), (t1, k * 0.03), (t1, k * 0.03 + 0.03), (t0, k * 0.03 + 0.03)]
                self.face([r0[k], r0[k + 1], r1[k + 1], r1[k]], material, [uv[0], uv[3], uv[2], uv[1]], True)

    def lathe(self, profile, centre, material, sides=12, repeat=1):
        """Spins a profile of (radius, height) pairs, like a potter's wheel.
        repeat: how many metres of pattern to wrap round, a whole number."""
        cx, cy, cz = centre
        for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
            for k in range(sides):
                a, b = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
                p = [(cx + r * math.sin(t), cy + h, cz + r * math.cos(t)) for r, h, t in ((r0, h0, a), (r0, h0, b), (r1, h1, b), (r1, h1, a))]
                u0, u1 = k / sides * repeat, (k + 1) / sides * repeat
                uv = [(u0, h0), (u1, h0), (u1, h1), (u0, h1)]
                if r0 < 1e-5:
                    p, uv = p[1:], uv[1:]
                elif r1 < 1e-5:
                    p, uv = p[:3], uv[:3]
                self.face(p, material, uv, True)

    def turned(self, start, matrix):
        """Moves everything added since point number `start`."""
        for i in range(start, len(self.points)):
            self.points[i] = matrix @ self.points[i]

    def build(self):
        """Turns the shape into a Blender object with two sets of UVs: one in
        metres for materials, one unwrapped flat for baked shadows."""
        mesh = bpy.data.meshes.new(self.name)
        # Blender is z-up, so swap axes. The glTF exporter swaps them back.
        mesh.from_pydata([(p.x, -p.z, p.y) for p in self.points], [], self.faces)
        names = list(dict.fromkeys(self.materials))
        for name in names:
            mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        layer = mesh.uv_layers.new(name="metres")
        for polygon, uv, material, smooth in zip(mesh.polygons, self.uvs, self.materials, self.smooth):
            polygon.material_index = names.index(material)
            polygon.use_smooth = smooth
            for loop, (u, v) in zip(polygon.loop_indices, uv):
                layer.data[loop].uv = (u, v)
        thing = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(thing)
        activate(thing)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0004)
        bpy.ops.object.mode_set(mode="OBJECT")
        baked = mesh.uv_layers.new(name="baked")
        mesh.uv_layers.active = baked
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.006)
        bpy.ops.object.mode_set(mode="OBJECT")
        return thing


def activate(thing):
    bpy.ops.object.select_all(action="DESELECT")
    thing.select_set(True)
    bpy.context.view_layer.objects.active = thing


def persian_arch(half_width, spring, segments=9):
    """The pointed "four-centred" arch: a tight curve at each shoulder, then a
    long, nearly straight rise to the point. Runs from left foot to right foot."""
    r, turn = 0.55 * half_width, math.radians(62)
    right = [(half_width, 0.0)] if spring > 0 else []
    for i in range(segments + 1):
        t = turn * i / segments
        right.append((half_width - r + r * math.cos(t), spring + r * math.sin(t)))
    px, py = right[-1]
    apex = py + px * math.cos(turn) / math.sin(turn)
    for i in range(1, 5):
        t = i / 4
        bulge = 0.02 * half_width * math.sin(math.pi * t)
        right.append((px * (1 - t) + bulge * 0.5, py + (apex - py) * t + bulge))
    left = [(-x, y) for x, y in right[:-1]]
    return left + [(0.0, apex)] + right[-2::-1]


def bake_shadows(thing, path, size=512, reach=6.0):
    """Bakes ambient occlusion: how much open sky each spot can see. This is
    what makes corners and recesses look naturally dark, at no cost in game."""
    image = bpy.data.images.new(thing.name + "_ao", size, size)
    image.generated_color = (1, 1, 1, 1)
    for slot in thing.material_slots:
        slot.material.use_nodes = True
        nodes = slot.material.node_tree.nodes
        node = nodes.get("bake") or nodes.new("ShaderNodeTexImage")
        node.name = "bake"
        node.image = image
        nodes.active = node
    activate(thing)
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.samples = 96
    bpy.context.scene.render.bake.margin = 6
    bpy.context.scene.world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world.light_settings.distance = reach
    bpy.ops.object.bake(type="AO")
    pixels = np.array(image.pixels[:]).reshape(size, size, 4)[..., 0]
    # A light blur hides the grain left by the random sampling.
    pixels = sum(np.roll(pixels, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    out = np.ones((size, size, 4))
    out[..., :3] = np.clip(pixels, 0, 1)[..., None]
    image.colorspace_settings.name = "Non-Color"
    image.pixels = out.ravel().tolist()
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n'
                'compress/mode=2\nmipmaps/generate=true\ndetect_3d/compress_to=0\n')


def export(thing, path):
    activate(thing)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_materials="EXPORT", export_image_format="NONE", export_tangents=False)


def triangles(thing):
    return sum(len(p.vertices) - 2 for p in thing.data.polygons)
