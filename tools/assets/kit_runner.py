"""Builds a list of models, bakes their shadows, exports and records them."""
import os
import bpy
from manifest import record
from meshkit import ROOT, bake_shadows, export, triangles


def run(script, parts, no_bake=(), size=512, reach=6.0):
    """parts: (id, builder, height it stands at, ids that shade it)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    things = {}
    for name, build, height, _ in parts:
        things[name] = build().build()
        things[name].location.z = height
    bpy.ops.mesh.primitive_plane_add(size=200)
    ground = bpy.context.object

    entries = []
    for name, _, height, shaded_by in parts:
        thing = things[name]
        for other in things.values():
            other.hide_render = other is not thing and other.name not in shaded_by
        ground.hide_render = name == "lantern"
        entry = {"id": name, "type": "model", "source": script, "output": "assets/models/%s.glb" % name, "triangles": triangles(thing)}
        if name not in no_bake:
            entry["ao"] = "assets/models/%s_ao.png" % name
            bake_shadows(thing, os.path.join(ROOT, entry["ao"]), size, reach)
        thing.location.z = 0
        export(thing, os.path.join(ROOT, entry["output"]))
        thing.location.z = height
        entries.append(entry)
        print("model: %-18s %6d triangles" % (name, entry["triangles"]), flush=True)
    record(entries)
