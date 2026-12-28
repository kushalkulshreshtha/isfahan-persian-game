class_name SignBoard
## Shop and street signs: Persian first, with transliteration and English below.


## Adds a sign to `parent`, whose +Z axis must point towards the reader.
## config: sign, sign_height, sign_offset, and optionally sign_scale and
## sign_board, the [width, height] of an enamelled board behind the text.
static func add(parent: Node3D, config: Dictionary) -> void:
	var entry: Dictionary = GameData.signs[config.sign]
	var height: float = config.sign_height
	var offset: float = config.sign_offset
	var size: float = config.get("sign_scale", 1.0)
	_label(parent, entry.persian, 96, Vector3(0, height, offset), size)
	_label(parent, "%s · %s" % [entry.translit, entry.english], 36, Vector3(0, height - 0.62 * size, offset), size)
	# A marker for the sign reader (scripts/ui/sign_reader.gd). Bigger signs can
	# be read from further away.
	var mark := Marker3D.new()
	mark.position = Vector3(0, height - 0.2, offset)
	mark.set_meta("sign", config.sign)
	mark.set_meta("range", 6.0 * config.get("sign_board", [3.6])[0])
	mark.add_to_group("signs")
	parent.add_child(mark)
	if config.has("sign_board"):
		var board: Array = config.sign_board
		for layer: Array in [["wood", 0.0, 0.08], ["glaze_lapis", 0.07, 0.09]]:
			var mesh := BoxMesh.new()
			mesh.size = Vector3(board[0] - layer[1] * 2.0, board[1] - layer[1] * 2.0, layer[2])
			mesh.material = Assets.material(layer[0])
			var instance := MeshInstance3D.new()
			instance.mesh = mesh
			instance.position = Vector3(0, height - 0.2, offset - 0.05)
			parent.add_child(instance)


static func _label(parent: Node3D, content: String, font_size: int, at: Vector3, size: float) -> void:
	# Label3D draws real text with a real font, so letters join correctly.
	var label := Label3D.new()
	label.text = content
	label.font = load("res://assets/fonts/Vazirmatn-Bold.ttf")
	label.font_size = font_size
	label.outline_size = font_size / 6
	label.outline_modulate = Color("#1d2b4f")
	label.pixel_size = 0.0075 * size
	label.double_sided = false
	label.position = at
	parent.add_child(label)
