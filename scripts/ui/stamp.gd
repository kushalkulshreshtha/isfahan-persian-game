class_name Stamp
extends Control
## A passport stamp, drawn in code: a ring, an arch the name of the place and what you did.

const INK := Color("#8c2f2b")

var scenario: Dictionary
var date := ""


static func create(for_scenario: Dictionary, stamped_on: String, size_px := 200.0) -> Stamp:
	var stamp := Stamp.new()
	stamp.scenario = for_scenario
	stamp.date = stamped_on
	stamp.custom_minimum_size = Vector2(size_px, size_px)
	stamp.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return stamp


func _draw() -> void:
	var r := minf(size.x, size.y) / 2.0
	draw_set_transform(size / 2.0, deg_to_rad(-7), Vector2.ONE * r / 100.0)
	draw_circle(Vector2.ZERO, 98, Color("#f3e6cc"))
	draw_arc(Vector2.ZERO, 95, 0, TAU, 72, INK, 4, true)
	draw_arc(Vector2.ZERO, 86, 0, TAU, 72, INK, 1.5, true)
	# A pointed arch with a picture in it.
	var arch := PackedVector2Array([Vector2(-30, -8), Vector2(-30, -36), Vector2(-24, -52), Vector2(0, -72), Vector2(24, -52), Vector2(30, -36), Vector2(30, -8), Vector2(-30, -8)])
	draw_polyline(arch, INK, 3, true)
	_draw_icon(scenario.get("icon", "tea"))
	var font: Font = load("res://assets/fonts/Vazirmatn-Bold.ttf")
	var entry: Dictionary = GameData.signs.get(scenario.place, GameData.signs.square)
	draw_string(font, Vector2(-80, 18), entry.persian, HORIZONTAL_ALIGNMENT_CENTER, 160, 19, INK)
	draw_string(font, Vector2(-80, 40), scenario.title, HORIZONTAL_ALIGNMENT_CENTER, 160, 11, INK)
	var deal: String = Save.deals.get(scenario.id, "")
	if deal:
		draw_string(font, Vector2(-80, 74), GameData.text("deal." + deal), HORIZONTAL_ALIGNMENT_CENTER, 160, 11, INK)
	draw_string(font, Vector2(-80, 58), date, HORIZONTAL_ALIGNMENT_CENTER, 160, 11, INK)


func _draw_icon(icon: String) -> void:
	match icon:
		"cup":
			_path([-11, -34, -9, -18, 7, -18, 9, -34, -11, -34])
			draw_arc(Vector2(10, -28), 5, -PI / 2.0, PI / 2.0, 12, INK, 2.5, true)
			_path([-14, -13, 13, -13])
		"shake":
			_path([-10, -44, -6, -14, 6, -14, 10, -44, -10, -44])
			_path([1, -44, 7, -60])
		"box":
			_path([-16, -36, 16, -36, 16, -14, -16, -14, -16, -36])
			_path([-16, -29, 16, -29])
			_path([0, -36, 0, -14])
		"compass":
			draw_arc(Vector2(0, -32), 16, 0, TAU, 32, INK, 2.5, true)
			_path([0, -44, 5, -32, 0, -20, -5, -32, 0, -44])
		"camera":
			_path([-18, -42, -8, -42, -5, -48, 5, -48, 8, -42, 18, -42, 18, -18, -18, -18, -18, -42])
			draw_arc(Vector2(0, -30), 7, 0, TAU, 24, INK, 2.5, true)
		"rug":
			_path([-12, -54, 12, -54, 12, -14, -12, -14, -12, -54])
			_path([0, -46, 6, -34, 0, -22, -6, -34, 0, -46])
		"key":
			draw_arc(Vector2(0, -46), 8, 0, TAU, 24, INK, 2.5, true)
			_path([0, -38, 0, -14, 8, -14])
			_path([0, -22, 6, -22])
		"taxi":
			_path([-20, -20, -20, -30, -11, -32, -6, -42, 8, -42, 14, -32, 21, -29, 21, -20, -20, -20])
			for x: float in [-11.0, 12.0]:
				draw_arc(Vector2(x, -19), 5, 0, TAU, 20, INK, 2.5, true)
		"note":
			for x: float in [-8.0, 10.0]:
				draw_circle(Vector2(x - 4, -19), 5, INK, true, -1.0, true)
				_path([x, -19, x, -46])
			_path([-8, -46, 10, -46])
			_path([-8, -41, 10, -41])
		"ticket":
			_path([-20, -42, 20, -42, 20, -34, 16, -30, 20, -26, 20, -18, -20, -18, -20, -26, -16, -30, -20, -34, -20, -42])
			_path([-8, -34, 8, -34])
			_path([-8, -26, 8, -26])
		"wheel":
			draw_arc(Vector2(0, -32), 17, 0, TAU, 32, INK, 2.5, true)
			for i in 4:
				var spoke := Vector2(17, 0).rotated(i * PI / 4.0)
				draw_line(Vector2(0, -32) - spoke, Vector2(0, -32) + spoke, INK, 1.8, true)
		_:
			_path([-9, -42, -5, -28, -9, -16, 9, -16, 5, -28, 9, -42, -9, -42])


## A line through points given as x, y, x, y...
func _path(numbers: Array) -> void:
	var points := PackedVector2Array()
	for i in numbers.size() / 2:
		points.append(Vector2(numbers[i * 2], numbers[i * 2 + 1]))
	draw_polyline(points, INK, 2.5, true)
