extends Zone
## The open-air concert courtyard at night: arcades on three sides, a stage in
## front of a tiled porch, rows of seats, and strings of warm bulbs overhead.

const HALF_X := 17.5
const HALF_Z := 25.0

var _batch: Dictionary = {}


func _build() -> void:
	Greybox.barrier(self, Vector3(0, -0.5, 0), Vector3(60, 1, 74))
	var plane := PlaneMesh.new()
	plane.size = Vector2(46, 62)
	plane.material = Assets.stretched_material("paving", plane.size)
	var ground := MeshInstance3D.new()
	ground.mesh = plane
	add_child(ground)

	for i in 10:
		for side: float in [-1.0, 1.0]:
			_bay(Vector3(side * HALF_X, 0, -22.5 + i * 5.0), Vector3(side, 0, 0), i)
	for i in 7:
		_bay(Vector3(-15 + i * 5.0, 0, HALF_Z), Vector3.BACK, i, i == 3)
		if i == 0 or i == 6:
			_bay(Vector3(-15 + i * 5.0, 0, -HALF_Z), Vector3.FORWARD, i)
	for side: float in [-1.0, 1.0]:
		_add("arcade_corner", Vector3(side * HALF_X, 0, HALF_Z))
		_add("arcade_corner", Vector3(side * HALF_X, 0, -HALF_Z))
		Greybox.barrier(self, Vector3(side * (HALF_X + 1), 4.5, 0), Vector3(2, 9, 54))
		Greybox.barrier(self, Vector3(side * 10.4, 4.5, HALF_Z + 1), Vector3(16.8, 9, 2))
	Greybox.box(self, Vector3(0, 4.5, HALF_Z + 5.0), Vector3(6, 9, 0.6), Greybox.NICHE)
	for side: float in [-1.0, 1.0]:
		Greybox.barrier(self, Vector3(side * 2.4, 4.5, HALF_Z + 3), Vector3(1, 9, 5))
	Assets.place(self, "concert_backdrop", Vector3(0, 0, -HALF_Z + 0.5))
	Greybox.barrier(self, Vector3(0, 6, -HALF_Z - 1.5), Vector3(36, 12, 3))

	_build_stage()
	for row in 6:
		for column in 12:
			var aisle := 1.2 if column >= 6 else -1.2
			_add("concert_chair", Vector3((column - 5.5) * 1.0 + aisle, 0, -9 + row * 2.4), PI)
		for side: float in [-1.0, 1.0]:
			Greybox.barrier(self, Vector3(side * 4.2, 0.45, -9 + row * 2.4), Vector3(5.6, 0.9, 0.5))
	for i in 6:
		_add("light_string", Vector3(0, 7.4, -15 + i * 6.5))

	Assets.place(self, "ticket_booth", Vector3(9, 0, 19))
	Greybox.barrier(self, Vector3(9, 1.3, 19), Vector3(3.2, 2.6, 2.4))
	var front := Node3D.new()
	front.position = Vector3(9, 0, 19)
	add_child(front)
	SignBoard.add(front, {"sign": "tickets", "sign_height": 3.25, "sign_offset": 1.35, "sign_board": [2.2, 0.95], "sign_scale": 0.62})
	for spot: Vector3 in [Vector3(-13, 0, 18), Vector3(13, 0, -10), Vector3(-13, 0, -10)]:
		_add("tree_2", spot, spot.x)
		_add("flower_bed", spot)
		Greybox.barrier(self, spot + Vector3.UP, Vector3(2, 2, 2))
	for spot: Vector3 in [Vector3(5.2, 0, 21), Vector3(-5.2, 0, 21), Vector3(-13.5, 0, 5), Vector3(13.5, 0, 5)]:
		_add("lamp_post", spot)
		Greybox.barrier(self, spot + Vector3.UP * 1.5, Vector3(0.4, 3, 0.4))
	for id: String in _batch:
		Assets.place_many(self, id, _batch[id])

	# Three real lights: the stage, the audience and the entrance.
	for light: Array in [[Vector3(0, 5.5, -13.5), 4.2, 15.0], [Vector3(0, 6, 0), 2.4, 19.0], [Vector3(3, 5, 18), 2.0, 15.0]]:
		var lamp := OmniLight3D.new()
		lamp.position = light[0]
		lamp.light_color = Color("#ffbf78")
		lamp.light_energy = light[1]
		lamp.omni_range = light[2]
		add_child(lamp)


func _build_stage() -> void:
	Assets.place(self, "stage", Vector3(0, 0, -18))
	Greybox.barrier(self, Vector3(0, 0.5, -18), Vector3(16, 1, 8))
	Assets.rug(self, "rug_red", Vector3(0, 1.012, -17.4), Vector2(4.6, 8.4), PI / 2.0)
	for side: float in [-1.0, 1.0]:
		_add("pot_plant", Vector3(side * 5.2, 1.0, -16.6), side)
	# Each instrument is modelled in its player's hands, facing +Z like the
	# audience side of the stage.
	for player: Array in [["musician", "santur", 0.0], ["man_2", "tar", -2.4], ["musician", "tombak", 2.4]]:
		var seat := Node3D.new()
		seat.position = Vector3(player[2], 1.0, -17.2 - (0.0 if player[2] == 0.0 else 0.4))
		seat.rotation.y = -player[2] * 0.09
		add_child(seat)
		Assets.place(seat, "musician_seat", Vector3.ZERO)
		Assets.place(seat, player[1], Vector3.ZERO)
		var person := Person.create(player[0], player[1])
		person.rotation.y = PI
		seat.add_child(person)


func _bay(at: Vector3, outward: Vector3, number: int, passage := false) -> void:
	var yaw := Basis.looking_at(outward).get_euler().y
	_add("arcade_passage" if passage else "arcade_ground", at, yaw)
	_add("arcade_upper", at + Vector3.UP * 4.5, yaw)
	_add("roofline", at + Vector3.UP * 9.0, yaw)
	if not passage:
		_add("shop_shutter" if number % 3 else "shop_door", at, yaw)
		_add("lantern", at + Vector3(0, 2.7, 0) + outward.cross(Vector3.UP) * 2.5, yaw)


func _add(id: String, at: Vector3, yaw := 0.0) -> void:
	_batch.get_or_add(id, [] as Array[Transform3D]).append(Transform3D(Basis(Vector3.UP, yaw), at))
