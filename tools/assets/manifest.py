"""Records each generated asset in assets/manifest.json.

The game finds models through that file, so an asset can be replaced with a
hand-made one by changing its "output" path. No game code has to change.
"""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PATH = os.path.join(ROOT, "assets", "manifest.json")


def record(entries):
    manifest = json.load(open(PATH)) if os.path.exists(PATH) else {"assets": []}
    new = {e["id"] for e in entries}
    kept = [a for a in manifest["assets"] if a["id"] not in new]
    manifest["assets"] = sorted(kept + entries, key=lambda a: (a["type"], a["id"]))
    with open(PATH, "w") as f:
        json.dump(manifest, f, indent=2)
