#!/bin/sh
# Regenerates every asset from code, then lets Godot import the results.
set -e
cd "$(dirname "$0")/../.."
for script in textures arcade_kit landmarks garden_kit people carriage_kit bazaar_kit interior_kit concert_kit city_kit icon; do
	blender --background --python-exit-code 1 --python "tools/assets/$script.py" | grep -E "^(texture|model):"
done
godot --headless --import > /dev/null 2>&1
echo "Done. See assets/manifest.json for the full list."
