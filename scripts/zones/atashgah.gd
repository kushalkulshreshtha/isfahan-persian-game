extends Zone
## The hill west of the city: a ticket booth at the bottom, a path winding up
## to the mud-brick ruins, and a view over the rooftops.

const BOOTH := Vector3(6.5, 0, 64)

var _batch: Dictionary = {}
var _random := RandomNumberGenerator.new()


func _build() -> void:
	_random.seed = 7             # The same rocks and rooftops every time.
	Hill.add(self, Vector3.ZERO)
	for side: float in [-1.0, 1.0]:
		Greybox.barrier(self, Vector3(side * 85, 15, 0), Vector3(2, 40, 172))
		Greybox.barrier(self, Vector3(0, 15, side * 85), Vector3(172, 40, 2))
	_build_entrance()
	_build_ruins()
	_scatter_rocks()
	_build_city()
	for id: String in _batch:
		Assets.place_many(self, id, _batch[id])


func _build_entrance() -> void:
	Assets.place(self, "taxi", Vector3(-13, 0, 76))
	Greybox.barrier(self, Vector3(-13, 0.75, 76), Vector3(1.9, 1.5, 4.4))
	var booth := Node3D.new()
	booth.position = BOOTH
	add_child(booth)
	Assets.place(booth, "ticket_booth", Vector3.ZERO)
	Greybox.barrier(booth, Vector3(0, 1.3, 0), Vector3(3.2, 2.6, 2.4))
	SignBoard.add(booth, {"sign": "tickets", "sign_height": 3.25, "sign_offset": 1.35, "sign_board": [2.2, 0.95], "sign_scale": 0.62})
	# The name of the place, on two posts beside the path.
	var board := Node3D.new()
	board.position = Vector3(-4.6, 0, 63)
	add_child(board)
	for x: float in [-1.35, 1.35]:
		Greybox.box(board, Vector3(x, 1.3, 0), Vector3(0.14, 2.6, 0.14), Greybox.WOOD).material_override = Assets.material("wood")
	SignBoard.add(board, {"sign": "atashgah", "sign_height": 2.3, "sign_offset": 0.12, "sign_board": [3.0, 1.0], "sign_scale": 0.72})
	for spot: Vector3 in [Vector3(-9, 0, 66), Vector3(12, 0, 68), Vector3(16, 0, 74), Vector3(-19, 0, 70)]:
		_add("tree_1" if spot.x < 0.0 else "tree_2", spot, spot.x)
		Greybox.barrier(self, spot + Vector3.UP * 1.5, Vector3(0.5, 3, 0.5))
	for spot: Vector3 in [Vector3(4.5, 0, 74), Vector3(-9.5, 0, 71)]:
		_add("lamp_post", spot)
		Greybox.barrier(self, spot + Vector3.UP * 1.5, Vector3(0.4, 3, 0.4))
	_add("bench", Vector3(9.5, 0, 72), -PI / 2.0)
	Greybox.barrier(self, Vector3(9.5, 0.45, 72), Vector3(0.7, 0.9, 2.0))


func _build_ruins() -> void:
	var top := Vector3.UP * Hill.HEIGHT
	Assets.place(self, "fire_temple", top)
	for i in 8:
		# Solid piers between the arches, so the player can walk through.
		var angle := (i + 0.5) * TAU / 8.0
		Greybox.barrier(self, top + Vector3(sin(angle) * 3.3, 2, cos(angle) * 3.3), Vector3(1.35, 4, 1.0), angle)
	# Older walls: some on the top, others half sunk into the slope.
	for wall: Array in [["ruin_wall_1", -7.6, -3.0, 70.0, 7.0, 2.6], ["ruin_wall_2", -4.5, -8.2, 25.0, 5.0, 1.5], ["ruin_wall_2", 5.6, -7.4, -40.0, 5.0, 1.5],
			["ruin_wall_1", 20.0, 9.0, 60.0, 7.0, 2.6], ["ruin_wall_1", -17.0, -14.0, -45.0, 7.0, 2.6], ["ruin_wall_2", 15.0, 19.0, 38.0, 5.0, 1.5]]:
		var at := Vector3(wall[1], 0, wall[2])
		at.y = Hill.height(at.x, at.z) - 0.15
		var yaw := deg_to_rad(wall[3])
		_add(wall[0], at, yaw)
		Greybox.barrier(self, at + Vector3.UP * wall[5] * 0.4, Vector3(wall[4], wall[5] * 1.6, 0.95), yaw)


func _scatter_rocks() -> void:
	for i in 260:
		var angle := _random.randf() * TAU
		var distance := _random.randf_range(Hill.TOP + 6.0, Hill.RADIUS + 10.0)
		var at := Vector3(sin(angle) * distance, 0, cos(angle) * distance)
		var size := pow(_random.randf_range(0.3, 1.0), 1.8) * 2.0
		if Hill._on_path(at.x, at.z) > 0.0 or absf(at.x) < 4.0 + size or at.z > 58.0:
			continue
		at.y = Hill.height(at.x, at.z)
		_batch.get_or_add(["rock_1", "rock_2"][i % 2], [] as Array[Transform3D]).append(
				Transform3D(Basis(Vector3.UP, _random.randf() * TAU).scaled(Vector3.ONE * size), at))
		if size > 0.6:
			Greybox.barrier(self, at + Vector3.UP * size * 0.3, Vector3(1.4, 1.0, 1.4) * size)


## The city below, seen from far away: rows of the same houses as in the drive.
func _build_city() -> void:
	for i in 170:
		var angle := _random.randf_range(0, TAU)
		var distance := _random.randf_range(112, 230)
		_add("house_%d" % (i % 3 + 1), Vector3(sin(angle) * distance, -0.5, cos(angle) * distance), snappedf(angle, PI / 8.0) + PI)
	for i in 60:
		var angle := _random.randf_range(0, TAU)
		_add("tree_2", Vector3(sin(angle), 0, cos(angle)) * _random.randf_range(98, 150), angle)
	var plain := PlaneMesh.new()
	plain.size = Vector2(700, 700)
	var paint := Assets.stretched_material("earth", plain.size)
	paint.albedo_color = Color("#a78a62")
	plain.material = paint
	var ground := MeshInstance3D.new()
	ground.mesh = plain
	ground.position.y = -0.12
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ground)


func _add(id: String, at: Vector3, yaw := 0.0) -> void:
	_batch.get_or_add(id, [] as Array[Transform3D]).append(Transform3D(Basis(Vector3.UP, yaw), at))
