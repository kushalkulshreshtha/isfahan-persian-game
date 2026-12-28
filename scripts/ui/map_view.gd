class_name MapView
extends Control
## The map of the square. The big one lies on its side (north is left) so it
## fills the screen; the small one in the corner has north at the top and
## follows the player. Dots come from the people in data/world.json who have a
## conversation, so new ones appear by themselves.

const HALF := Vector2(40, 140)           # The square, in metres
const PAPER := Color("#efe2c4")
const STONE := Color("#c9a877")
const GRASS := Color("#9fb27c")
const WATER := Color("#6fb0c4")
const TILE := Color("#2a8c8f")
const INK := Color("#1b2440")
const LANDMARKS := [["map.shah", 0.0, 146.0], ["map.lotfollah", 46.0, 32.5], ["map.ali_qapu", -46.0, 35.0]]

var small := false
var zone_id := ""

var _next := 0.0
var _centre := Vector2.ZERO
var _scale := 3.5


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	size_flags_horizontal = SIZE_SHRINK_CENTER
	custom_minimum_size = Vector2(150, 150) if small else Vector2(1120, 440)
	size = custom_minimum_size
	clip_contents = true
	_scale = 1.15 if small else 3.45


func _process(delta: float) -> void:
	_next -= delta
	if is_visible_in_tree() and _next < 0.0:
		_next = 0.1
		queue_redraw()


## From metres in the square to a spot on the map.
func _at(x: float, z: float) -> Vector2:
	var from := Vector2(x, z) - _centre
	return size / 2.0 + (from if small else Vector2(from.y, -from.x)) * _scale


func _block(x: float, z: float, wide: float, long: float, colour: Color) -> void:
	var a := _at(x - wide / 2.0, z - long / 2.0)
	draw_rect(Rect2(a, _at(x + wide / 2.0, z + long / 2.0) - a).abs(), colour)


func _draw() -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	var here := _where(player)
	_centre = here if small else Vector2.ZERO
	draw_rect(Rect2(Vector2.ZERO, size), PAPER)
	_block(0, 0, 96, 296, STONE)
	_block(0, 0, HALF.x * 2, HALF.y * 2, PAPER)
	for side: float in [-1.0, 1.0]:
		for bed: Array in [[-105.0, 34.0], [-57.0, 46.0], [97.0, 54.0]]:
			_block(side * 9.0, bed[0], 13, bed[1], GRASS)
		for i in 6:
			_block(side * 24.5, -107.0 + i * 43.0, 7, 37, GRASS)
	_block(0, 18, 18, 84, WATER)
	_block(0, 146, 26, 12, TILE)
	_block(46, 32.5, 12, 16, TILE)
	_block(-46, 35, 12, 20, TILE)
	_block(0, -146, 14, 12, TILE)

	if not small:
		for entry: Array in LANDMARKS:
			_label(GameData.text(entry[0]), entry[1], entry[2], 15)
		_label(GameData.text("map.atashgah"), 47, -122, 15)
	var row := 0
	var gates: Array = GameData.world.zones.square.gates.duplicate()
	gates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.position[2] < b.position[2])
	for gate: Dictionary in gates:
		var open := _scenarios_in(gate.to)
		if not open.is_empty():
			_dot(gate.position[0], gate.position[2], open)
		if not small and gate.has("sign"):
			_label(GameData.signs[gate.sign].english, gate.position[0], gate.position[2], 15, row * 18.0)
			if gate.position[0] > 40.0:
				row = 1 - row          # Neighbouring shops take turns, so names never touch.
	for person: Dictionary in GameData.world.zones.square.people:
		if person.has("scenario"):
			_dot(person.position[0], person.position[2], [person.scenario] + (_by_taxi() if person.scenario == "taxi" else []))
	var carriage := get_tree().get_first_node_in_group("carriage") as Node3D
	if carriage:
		_dot(carriage.position.x, carriage.position.z, ["carriage"])
	if Save.marker:
		_star(_at(Save.marker[0], Save.marker[1]), 9.0 if small else 15.0)
	_arrow(player, here)

	var north := Vector2(size.x / 2.0, 14) if small else Vector2(26, 20)
	draw_string(get_theme_default_font(), north + Vector2(-20, 5), "N" if small else "← " + GameData.text("map.north"), HORIZONTAL_ALIGNMENT_CENTER if small else HORIZONTAL_ALIGNMENT_LEFT, 40 if small else -1, 14, INK)
	if small:
		draw_rect(Rect2(Vector2.ZERO, size), INK, false, 4.0)
	else:
		draw_string(get_theme_default_font(), Vector2(0, size.y - 10), GameData.text("map.legend"), HORIZONTAL_ALIGNMENT_CENTER, size.x, 16, INK)


## In other zones, "here" is the door in the square that leads there.
func _where(player: Player) -> Vector2:
	if zone_id != "square":
		for gate: Dictionary in GameData.world.zones.square.gates:
			if _beyond(gate.to).has(zone_id):
				return Vector2(gate.position[0], gate.position[2])
		for person: Dictionary in GameData.world.zones.square.people:
			if person.get("scenario", "") == "taxi":     # Somewhere only a taxi goes.
				return Vector2(person.position[0], person.position[2])
	return Vector2(player.global_position.x, player.global_position.z)


## The conversations waiting where the taxi goes.
static func _by_taxi() -> Array:
	var ids := []
	for place: Dictionary in GameData.scenarios.taxi.menu:
		if place.zone != "square":
			ids.append_array(scenarios_of(place.zone).filter(func(id: String) -> bool: return id != "taxi"))
	return ids


## A zone and every zone behind its own doors, such as the bazaar with its shops.
static func _beyond(id: String, found: Array = []) -> Array:
	if id == "square" or found.has(id):
		return found
	found.append(id)
	for gate: Dictionary in GameData.world.zones[id].gates:
		_beyond(gate.to, found)
	return found


static func _scenarios_in(id: String) -> Array:
	var ids := []
	for zone: String in _beyond(id):
		ids.append_array(scenarios_of(zone))
	return ids


## The conversations of one zone alone.
static func scenarios_of(zone: String) -> Array:
	var ids := []
	for person: Dictionary in GameData.world.zones[zone].get("people", []):
		if person.has("scenario"):
			ids.append(person.scenario)
	return ids


func _dot(x: float, z: float, scenario_ids: Array) -> void:
	var done := scenario_ids.all(func(id: String) -> bool: return Save.stamps.has(id))
	var at := _at(x, z)
	draw_circle(at, 6.0 if small else 9.0, Color.WHITE, true, -1.0, true)
	draw_circle(at, 4.5 if small else 7.0, Color("#3f9a5a") if done else Color("#d2901f"), true, -1.0, true)


func _star(at: Vector2, r: float) -> void:
	var points := PackedVector2Array()
	for i in 10:
		points.append(at + Vector2.UP.rotated(i * PI / 5.0) * (r if i % 2 == 0 else r * 0.45))
	draw_colored_polygon(points, Color("#c0392b"))


func _arrow(player: Player, here: Vector2) -> void:
	var yaw := -player.model.global_rotation.y - (0.0 if small else PI / 2.0)
	if zone_id != "square":
		yaw = 0.0
	var at := _at(here.x, here.y)
	var r := 9.0 if small else 13.0
	var tip := PackedVector2Array()
	for point: Vector2 in [Vector2(0, -1), Vector2(0.75, 0.8), Vector2(0, 0.4), Vector2(-0.75, 0.8)]:
		tip.append(at + point.rotated(yaw) * r)
	draw_colored_polygon(tip, Color("#1f5fbf"))
	tip.append(tip[0])
	draw_polyline(tip, Color.WHITE, 1.5, true)


## Names sit outside the square, beside the thing they name.
func _label(words: String, x: float, z: float, font_size: int, raise := 0.0) -> void:
	var font := get_theme_default_font()
	var wide := font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var at := _at(x, z)
	if absf(z) > 136.0:                       # The two ends
		at += Vector2(-wide / 2.0, 46)
	elif x > 0.0:
		at += Vector2(-wide / 2.0, -20 - raise if x > 40.0 else 24)
	else:
		at += Vector2(-wide / 2.0, 32)
	at.x = clampf(at.x, 6.0, size.x - wide - 6.0)
	draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, INK)
