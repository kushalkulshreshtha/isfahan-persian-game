extends SceneTree
## Lists every character in the game's text that the game's own fonts can't draw.
## Browsers have no spare fonts, so those would show as empty boxes there.
##   godot --headless --script res://tools/debug/font_check.gd
func _init() -> void:
	var font: Font = load("res://assets/fonts/Vazirmatn-Regular.ttf")
	var bad := {}
	var files: Array[String] = []
	for folder in ["data", "data/scenarios", "scripts", "scripts/ui", "scripts/systems", "scripts/zones", "scenes", "scenes/ui"]:
		for f in DirAccess.get_files_at("res://" + folder):
			if f.get_extension() in ["json", "gd", "tscn"]:
				files.append("res://%s/%s" % [folder, f])
	for path in files:
		for line in FileAccess.get_file_as_string(path).split("\n"):
			if path.ends_with(".gd"):
				line = line.get_slice("##", 0).get_slice("# ", 0)
			for c in line:
				var code := c.unicode_at(0)
				if code > 126 and code not in [0x200c, 0xfeff] and not font.has_char(code) and not font.fallbacks.any(func(f: Font) -> bool: return f.has_char(code)):
					bad["%s U+%04X in %s: %s" % [c, code, path, line.strip_edges().left(110)]] = true
	print("\n".join(PackedStringArray(bad.keys())))
	print("%d characters the fonts can't draw" % bad.size())
	quit(1 if bad else 0)
