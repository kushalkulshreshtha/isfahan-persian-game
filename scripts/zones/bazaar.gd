extends Zone
## The covered bazaar: a vaulted street about 120 m long that bends gently,
## then opens on to a plaza with the hotel and the taxi stand.

const LENGTH := 120.0
const SEGMENTS := 24
const HALF_STREET := 3.5
const BEND := 12.0
const GROUP := 6                 # Segments drawn together; see square.gd.
const GOODS := ["stall_rugs", "stall_spices", "stall_copper", "stall_fabric", "stall_sweets"]
const KEEPERS := ["vendor", "elder", "man_1", "man_2", "woman_3", "man_3"]

var _batch: Dictionary = {}


func _build() -> void:
	Greybox.barrier(self, Vector3(0, -0.5, -80), Vector3(70, 1, 190))
	_floor(Vector3(6, 0, -60), Vector2(26, 128))
	_floor(Vector3(0, 0.005, -141), Vector2(44, 40))
	Assets.place(self, "arcade_passage", Vector3(0, 0, 0.6), PI)
	Greybox.barrier(self, Vector3(0, 3.5, 3), Vector3(14, 7, 1))
	Greybox.box(self, Vector3(0, 4, 3.2), Vector3(12, 8, 0.2), Greybox.NICHE, false)
	for i in SEGMENTS:
		_street_segment(i)
		if i % GROUP == GROUP - 1:
			_flush()
	_build_plaza()
	_flush()


func _add(id: String, at: Vector3, basis := Basis.IDENTITY) -> void:
	_batch.get_or_add(id, [] as Array[Transform3D]).append(Transform3D(basis, at))


func _flush() -> void:
	for id: String in _batch:
		Assets.place_many(self, id, _batch[id])
	_batch.clear()


## Centre line of the street, for t from 0 (square end) to 1 (plaza end).
func _centre(t: float) -> Vector3:
	return Vector3(BEND * sin(PI * t), 0, -LENGTH * t)


func _street_segment(i: int) -> void:
	var from := _centre(float(i) / SEGMENTS)
	var to := _centre(float(i + 1) / SEGMENTS)
	var middle := (from + to) / 2.0
	var facing := Basis.looking_at(to - from)
	var yaw := facing.get_euler().y
	# Bays are stretched a touch, to close the seams on the outside of the bend.
	var stretch := (from.distance_to(to) + 0.18) / 5.0
	_add("vault_skylight" if i % 2 == 1 else "vault", middle, facing * Basis.from_scale(Vector3(1, 1, stretch)))
	if i % 2 == 1:
		_add("light_shaft", middle)
		_add("skylight_cap", middle)
	else:
		_add("bazaar_lamp", middle + Vector3.UP * 7.0)

	for side: float in [-1.0, 1.0]:
		var wall := middle + facing.x * side * HALF_STREET
		var inward := Basis.looking_at(facing.x * side)      # +Z looks into the street.
		var number := i * 2 + (1 if side > 0.0 else 0)
		_add("bazaar_bay", wall, inward * Basis.from_scale(Vector3(stretch, 1, 1)))
		if number % 7 == 5:
			_add("shop_shutter", wall, inward)
		else:
			var goods: String = GOODS[(number * 2 + number / 5) % GOODS.size()]
			_add(goods, wall, inward)
			if number % 3 == 0:
				var keeper := Person.create(KEEPERS[(number / 3) % KEEPERS.size()], ["idle", "talk"][number % 2], 0.98)
				keeper.position = wall + facing.x * side * (0.25 if goods in ["stall_rugs", "stall_fabric"] else 1.35) + facing.z * 0.1 + Vector3.UP * 0.12
				keeper.rotation.y = inward.get_euler().y + PI
				keeper.visibility_range_end = 45.0
				add_child(keeper)
			if number % 4 == 1:
				_add("awning", wall, inward)
		Greybox.barrier(self, wall + facing.x * side * 1.0 + Vector3.UP * 3.5, Vector3(2, 7, from.distance_to(to) + 0.6), yaw)
	Greybox.barrier(self, middle + Vector3.UP * 7.2, Vector3(8, 0.4, from.distance_to(to) + 0.6), yaw)


func _build_plaza() -> void:
	# Two-storey arcades on three sides, the hotel on the fourth.
	for i in 8:
		for side: float in [-1.0, 1.0]:
			_arcade_bay(Vector3(side * 20, 0, -122.5 - i * 5.0), Vector3(side, 0, 0), i + int(side) + 1)
	for i in 3:
		for side: float in [-1.0, 1.0]:
			_arcade_bay(Vector3(side * (6.5 + i * 5.0), 0, -120), Vector3.BACK, i + 3)
	_add("arcade_upper", Vector3(0, 4.5, -120), Basis.looking_at(Vector3.BACK))
	_add("roofline", Vector3(0, 9.0, -120), Basis.looking_at(Vector3.BACK))
	for side: float in [-1.0, 1.0]:
		_add("arcade_corner", Vector3(side * 20, 0, -120))
		Greybox.barrier(self, Vector3(side * 21, 4, -140), Vector3(2, 8, 44))
		Greybox.barrier(self, Vector3(side * 12.6, 4, -119), Vector3(16.8, 8, 2))
	Assets.place(self, "hotel", Vector3(0, 0, -159))
	Greybox.barrier(self, Vector3(0, 6, -160), Vector3(44, 12, 2))
	var board := Node3D.new()
	board.position = Vector3(0, 0, -159)
	add_child(board)
	SignBoard.add(board, {"sign": "hotel", "sign_height": 7.75, "sign_offset": 0.35, "sign_board": [3.4, 1.4]})

	Assets.place(self, "taxi", Vector3(16.8, 0, -140))
	Greybox.barrier(self, Vector3(16.8, 0.75, -140), Vector3(1.9, 1.5, 4.4))
	Assets.place(self, "fountain", Vector3(-4, 0, -141))
	_add("spray", Vector3(-4, 2.3, -141))
	Greybox.barrier(self, Vector3(-4, 0.8, -141), Vector3(2.4, 1.6, 2.4))
	for spot: Vector3 in [Vector3(-14, 0, -132), Vector3(-14, 0, -150), Vector3(8, 0, -151)]:
		_add("tree_1", spot, Basis(Vector3.UP, spot.z))
		_add("flower_bed", spot, Basis.from_scale(Vector3(0.9, 1, 0.9)))
		Greybox.barrier(self, spot + Vector3.UP, Vector3(1.9, 2, 1.9))
	for spot: Array in [[-10.5, -141.0, -90.0], [2.5, -141.0, 90.0]]:
		_add("bench", Vector3(spot[0], 0, spot[1]), Basis(Vector3.UP, deg_to_rad(-spot[2])))
		Greybox.barrier(self, Vector3(spot[0], 0.45, spot[1]), Vector3(0.7, 0.9, 2.0))
	for spot: Vector3 in [Vector3(-9, 0, -128), Vector3(9, 0, -133), Vector3(-9, 0, -153), Vector3(12, 0, -154)]:
		_add("lamp_post", spot)
		Greybox.barrier(self, spot + Vector3.UP * 1.5, Vector3(0.4, 3, 0.4))


func _arcade_bay(at: Vector3, outward: Vector3, number: int) -> void:
	var facing := Basis.looking_at(outward)
	_add("arcade_ground", at, facing)
	_add("arcade_upper", at + Vector3.UP * 4.5, facing)
	_add("roofline", at + Vector3.UP * 9.0, facing)
	_add(["shop_window", "shop_shutter", "shop_door"][number % 3], at, facing)


func _floor(at: Vector3, size: Vector2) -> void:
	var plane := PlaneMesh.new()
	plane.size = size
	plane.material = Assets.stretched_material("paving", size)
	var instance := MeshInstance3D.new()
	instance.mesh = plane
	instance.position = at
	add_child(instance)
