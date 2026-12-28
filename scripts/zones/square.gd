extends Zone
## Naqsh-e Jahan Square, 80 m (east-west) by 280 m (north-south): arcades all
## round, the four landmarks, and gardens around a long pool.

const HALF_WIDTH := 40.0
const HALF_LENGTH := 140.0
const BAY := 5.0
## Bays drawn together. Small groups let Godot skip the ones out of view and
## simplify the distant ones.
const GROUP := 8

## Models waiting to be placed: id -> list of transforms.
var _batch: Dictionary = {}
var _random := RandomNumberGenerator.new()


func _build() -> void:
	_random.seed = 4      # The same "random" choices every time.
	Greybox.barrier(self, Vector3(0, -0.5, 0), Vector3(130, 1, 340))
	_ground("paving", Vector3.ZERO, Vector2(130, 340))

	# Bays are counted from the north (or west) end. Landmarks replace some.
	var north_west := Vector3(-HALF_WIDTH, 0, -HALF_LENGTH)
	var north_east := Vector3(HALF_WIDTH, 0, -HALF_LENGTH)
	var south_west := Vector3(-HALF_WIDTH, 0, HALF_LENGTH)
	_arcade(north_west, Vector3.RIGHT, 16, Vector3.FORWARD, [6, 7, 8, 9])
	_arcade(south_west, Vector3.RIGHT, 16, Vector3.BACK, [6, 7, 8, 9])
	_arcade(north_west, Vector3.BACK, 56, Vector3.LEFT, [33, 34, 35, 36], [], [9])
	_arcade(north_east, Vector3.BACK, 56, Vector3.RIGHT, [33, 34, 35], [16, 26])
	for corner: Vector3 in [north_west, north_east, south_west, -north_west]:
		Assets.place(self, "arcade_corner", corner)

	_build_landmarks()
	_build_pool()
	_build_gardens()
	_build_life()
	Assets.place(self, "taxi", Vector3(31, 0, -134.5), PI / 2.0)
	Greybox.barrier(self, Vector3(31, 0.75, -134.5), Vector3(4.4, 1.5, 1.8))


func _build_life() -> void:
	_prop("cart", Vector3(14.5, 0, -28), 0.0, Vector3(2.1, 1.2, 1.2))
	Assets.place(self, "shake_glass", Vector3(14.1, 0.95, -27.9))
	for rug: Array in [["rug_red", 8.9, -62.9], ["rug_navy", -8.9, -45.1]]:
		Assets.rug(self, rug[0], Vector3(rug[1], 0.065, rug[2]), Vector2(2.0, 3.0), 0.2)
	_flush()
	var carriage := Carriage.new()
	add_child(carriage)
	carriage.driver.talk_requested.connect(talk_requested.emit)
	for flock: Vector3 in [Vector3(-3, 0, -128), Vector3(12.5, 0, 20), Vector3(-16, 0, 108)]:
		var pigeons := Pigeons.new()
		pigeons.position = flock
		add_child(pigeons)


func _add(id: String, at: Vector3, basis := Basis.IDENTITY) -> void:
	_batch.get_or_add(id, [] as Array[Transform3D]).append(Transform3D(basis, at))


func _flush() -> void:
	for id: String in _batch:
		Assets.place_many(self, id, _batch[id])
	_batch.clear()


## One side of the square. `skip` bays belong to a landmark, `doors` get a shop
## door for a gate, and `passages` can be walked through.
func _arcade(start: Vector3, along: Vector3, count: int, outward: Vector3, skip: Array, doors := [], passages := []) -> void:
	var facing := Basis.looking_at(outward)
	for i in count:
		if i % GROUP == 0:
			_flush()
		if i in skip:
			continue
		var at := start + along * (i + 0.5) * BAY
		_add("arcade_upper", at + Vector3.UP * 4.5, facing)
		_add("roofline", at + Vector3.UP * 9.0, facing)
		_solid(at, along, outward, BAY / 2.0, 1.4)
		_solid(at, along, outward, -BAY / 2.0, 1.4)
		if i in passages:
			_add("arcade_passage", at, facing)
			_block(at + outward * 9.4 + Vector3.UP * 4.5, along * 6.0 + outward * 0.6, Greybox.NICHE)
			continue
		_add("arcade_ground", at, facing)
		var front := "shop_door"
		if not i in doors:
			front = ["shop_window", "shop_window", "shop_shutter", "shop_door"][_random.randi() % 4]
			if front != "shop_door" and _random.randf() < 0.75:
				_add("awning", at, facing)
		_add(front, at, facing)
		if i % 2 == 0:
			_add("lantern", at + along * BAY / 2.0 + Vector3.UP * 2.7, facing)
		Greybox.barrier(self, at + outward * 2.8 + Vector3.UP * 4.5, (along * BAY + outward).abs() + Vector3.UP * 9.0)
		_block(at + outward * 5.6 + Vector3.UP * 4.6, along * BAY + outward * 4.8, Greybox.WALL)
	_flush()


## The pier between two bays.
func _solid(at: Vector3, along: Vector3, outward: Vector3, shift: float, width: float) -> void:
	Greybox.barrier(self, at + along * shift + outward * 1.2 + Vector3.UP * 4.5, (along * width + outward * 2.4).abs() + Vector3.UP * 9.0)


func _block(at: Vector3, footprint: Vector3, color: Color) -> void:
	Greybox.box(self, at, footprint.abs() + Vector3.UP * at.y * 2.0, color)


func _build_landmarks() -> void:
	Assets.place(self, "shah_mosque", Vector3(0, 0, HALF_LENGTH), PI)
	Greybox.barrier(self, Vector3(0, 10, HALF_LENGTH + 4.5), Vector3(20, 20, 9))
	Assets.place(self, "lotfollah_mosque", Vector3(HALF_WIDTH, 0, 32.5), -PI / 2.0)
	Greybox.barrier(self, Vector3(HALF_WIDTH + 4.5, 7, 32.5), Vector3(9, 14, 15))
	Assets.place(self, "ali_qapu", Vector3(-HALF_WIDTH, 0, 35), PI / 2.0)
	Greybox.barrier(self, Vector3(-HALF_WIDTH - 4.5, 7, 35), Vector3(9, 14, 20))

	# The bazaar gate has a real passage through it.
	Assets.place(self, "qeysarieh_gate", Vector3(0, 0, -HALF_LENGTH))
	for side: float in [-1.0, 1.0]:
		Greybox.barrier(self, Vector3(side * 6.75, 7, -HALF_LENGTH - 4.5), Vector3(6.5, 14, 9))
	Greybox.box(self, Vector3(0, 4.5, -HALF_LENGTH - 9.5), Vector3(10, 9, 1), Greybox.NICHE)


func _build_pool() -> void:
	var middle := Vector3(0, 0, 18)
	var size := Vector2(18, 84)
	for side: float in [-1.0, 1.0]:
		_rim(middle + Vector3(side * size.x / 2.0, 0.22, 0), Vector3(0.7, 0.44, size.y + 0.7))
		_rim(middle + Vector3(0, 0.22, side * size.y / 2.0), Vector3(size.x + 0.7, 0.44, 0.7))
	Greybox.barrier(self, middle + Vector3.UP * 0.5, Vector3(size.x + 0.7, 1.0, size.y + 0.7))
	var surface := PlaneMesh.new()
	surface.size = size
	surface.material = Assets.material("water")
	var water := MeshInstance3D.new()
	water.mesh = surface
	water.position = middle + Vector3.UP * 0.33
	add_child(water)

	Assets.place(self, "fountain", middle + Vector3.UP * 0.1)
	_add("spray", middle + Vector3.UP * 2.4)
	for i in 6:
		for side: float in [-1.0, 1.0]:
			_add("spray", middle + Vector3(side * 5.0, 0.6, -35.0 + i * 14.0), Basis.from_scale(Vector3(1.3, 1.5, 1.3)))
	_flush()


func _build_gardens() -> void:
	# Two large lawns north and south of the pool, split by a central path.
	for side: float in [-1.0, 1.0]:
		for bed: Array in [[-105.0, 34.0], [-57.0, 46.0], [97.0, 54.0]]:
			_lawn(Vector3(side * 9.0, 0, bed[0]), Vector2(13, bed[1]), true)
		# Long side gardens with a row of trees, between carriageway and shops.
		for i in 6:
			_lawn(Vector3(side * 24.5, 0, -107.0 + i * 43.0), Vector2(7, 37), false)
	_flush()


func _lawn(middle: Vector3, size: Vector2, flowers: bool) -> void:
	_ground("grass", middle + Vector3.UP * 0.05, size)
	for side: float in [-1.0, 1.0]:
		_rim(middle + Vector3(side * size.x / 2.0, 0.04, 0), Vector3(0.2, 0.16, size.y + 0.2), false)
		_rim(middle + Vector3(0, 0.04, side * size.y / 2.0), Vector3(size.x + 0.2, 0.16, 0.2), false)

	# Hedges along both long edges, with a gap in the middle to walk through.
	var pieces := int((size.y - 6.0) / 5.0)
	for side: float in [-1.0, 1.0]:
		var x := side * (size.x / 2.0 - 0.6)
		for i in pieces * 2:
			var z := (3.0 + 1.25 + (i % pieces) * 2.5) * (1.0 if i < pieces else -1.0)
			_add("hedge", middle + Vector3(x, 0.03, z), Basis(Vector3.UP, PI / 2.0))
		for half: float in [-1.0, 1.0]:
			Greybox.barrier(self, middle + Vector3(x, 0.4, half * (3.0 + pieces * 1.25)), Vector3(0.6, 0.8, pieces * 2.5))
	if flowers:
		for i in 3:
			_prop("flower_bed", middle + Vector3(0, 0.04, (i - 1) * size.y * 0.32), 0.0, Vector3(2, 0.6, 2))
		for i in 4:
			var spot := middle + Vector3((i % 2 - 0.5) * size.x * 0.5, 0, (i / 2 - 0.5) * size.y * 0.55)
			_bush(spot)
		return
	for i in 4:
		var spot := middle + Vector3(0, 0, -size.y * 0.375 + i * size.y * 0.25)
		var tree := "tree_1" if _random.randf() < 0.5 else "tree_2"
		_add(tree, spot, Basis(Vector3.UP, _random.randf() * TAU).scaled(Vector3.ONE * _random.randf_range(0.85, 1.1)))
		Greybox.barrier(self, spot + Vector3.UP * 1.5, Vector3(0.5, 3, 0.5))
		if i < 3:
			_bush(spot + Vector3(0, 0, size.y * 0.125))
	# Benches and lamps face the shops.
	var outer := signf(middle.x) * (size.x / 2.0 + 0.7)
	for i in 3:
		var z := (i - 1) * 12.0
		_prop("bench", middle + Vector3(outer, 0, z), signf(middle.x) * PI / 2.0, Vector3(0.7, 0.9, 2.0))
	for z: float in [-15.0, 15.0]:
		_prop("lamp_post", middle + Vector3(outer, 0, z * 0.6), PI / 2.0, Vector3(0.4, 3, 0.4))
	for z: float in [-size.y / 2.0 - 0.6, size.y / 2.0 + 0.6]:
		_prop("planter", middle + Vector3(outer * 0.8, 0, z), 0.0, Vector3(0.8, 0.9, 0.8))


func _bush(at: Vector3) -> void:
	var scale := Vector3(1, _random.randf_range(0.85, 1.1), 1) * _random.randf_range(0.75, 0.95)
	_add("bush", at, Basis(Vector3.UP, _random.randf() * TAU).scaled(scale))
	Greybox.barrier(self, at + Vector3.UP * 0.8, Vector3(0.8, 1.6, 0.8))


func _prop(id: String, at: Vector3, yaw: float, size: Vector3) -> void:
	_add(id, at, Basis(Vector3.UP, yaw))
	Greybox.barrier(self, at + Vector3.UP * size.y / 2.0, size)


func _ground(material_id: String, at: Vector3, size: Vector2) -> void:
	var plane := PlaneMesh.new()
	plane.size = size
	plane.material = Assets.stretched_material(material_id, size)
	var instance := MeshInstance3D.new()
	instance.mesh = plane
	instance.position = at
	add_child(instance)


func _rim(at: Vector3, size: Vector3, solid := true) -> void:
	var stone := Greybox.box(self, at, size, Greybox.PALE, solid)
	stone.material_override = Assets.stretched_material("stone", Vector2(maxf(size.x, size.z), 0.5))
