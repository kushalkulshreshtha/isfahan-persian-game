class_name SignReader
extends PanelContainer
## Look at a sign for a moment and its meaning pops up. The first time, the
## words also go into the collection in the phone.

const LOOK_TIME := 0.7           # Seconds of looking before the card appears
const STAY_TIME := 1.6           # Seconds it stays after looking away
const NARROW := 0.96             # How straight you must look at it (1 is dead centre)

var shown := ""                  # The sign on the card, or "" when it is hidden

var _looking := ""
var _looked := 0.0
var _away := 0.0
var _box := VBoxContainer.new()


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	var paper := StyleBoxFlat.new()
	paper.bg_color = Color("#fbf3e2")
	paper.set_corner_radius_all(16)
	paper.set_content_margin_all(12)
	add_theme_stylebox_override("panel", paper)
	set_anchors_preset(PRESET_CENTER_TOP)
	grow_horizontal = GROW_DIRECTION_BOTH
	offset_left = 0
	offset_right = 0
	offset_top = 14
	_box.add_theme_constant_override("separation", 0)
	_box.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_box)
	hide()


## Called by the HUD every frame while the player is walking about.
func watch(delta: float) -> void:
	var id := _sign_in_view()
	if id != _looking:
		_looking = id
		_looked = 0.0
	_looked += delta
	if id and id == shown:
		_away = 0.0
	elif id and _looked > LOOK_TIME:
		_open(id)
	elif shown:
		_away += delta
		if _away > STAY_TIME:
			close()


func close() -> void:
	shown = ""
	hide()


func _open(id: String) -> void:
	shown = id
	_away = 0.0
	var entry: Dictionary = GameData.signs[id]
	for child in _box.get_children():
		_box.remove_child(child)
		child.queue_free()
	if not Save.words.has(id):
		Save.add_word(id)
		_text(GameData.text("words.new"), 16, Color("#c78a24"))
		Sound.effect("goal", -10.0)
	_text(entry.persian, 32, Color("#1b2440"))
	_text(entry.translit, 18, Color("#7a4a1e"))
	if Save.settings.english:
		_text(entry.english, 18, Color("#55607a"))
	show()
	reset_size()


func _text(words: String, font_size: int, colour: Color) -> void:
	var label := Label.new()
	label.text = words
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", colour)
	_box.add_child(label)


## The sign nearest the middle of the picture, if it is close, faces us and
## nothing stands in the way.
func _sign_in_view() -> String:
	var camera := get_viewport().get_camera_3d()
	var best := NARROW
	var found: Node3D = null
	for board: Node3D in get_tree().get_nodes_in_group("signs"):
		var way := board.global_position - camera.global_position
		if way.length() > board.get_meta("range") or board.global_basis.z.dot(-way.normalized()) < 0.3:
			continue
		var straight := way.normalized().dot(-camera.global_basis.z)
		if straight > best:
			best = straight
			found = board
	if found == null:
		return ""
	var player := get_tree().get_first_node_in_group("player") as Player
	var ray := PhysicsRayQueryParameters3D.create(camera.global_position, found.global_position + found.global_basis.z * 0.4)
	ray.exclude = [player.get_rid()]
	if not camera.get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
		return ""
	return found.get_meta("sign")
