class_name Drive
extends Zone
## The taxi ride: one straight street through an ordinary part of the city, with
## the place you are going to waiting at the end. Conversation films it.

const LENGTH := 330.0
const SPEED := 12.5
const LANE := 2.1
const KERB := 7.0
const HOUSES := 13.5

## What stands at the end of the street: "hill" or the id of a model.
static var view := "hill"

## Metres driven so far.
var travelled := 0.0
var stopping := false
var arrived := false

var _batch: Dictionary = {}
var _random := RandomNumberGenerator.new()
var _taxi: Node3D
var _speed := SPEED
var _traffic: Array[Dictionary] = []


func _build() -> void:
	_random.seed = 11
	Greybox.barrier(self, Vector3(0, -0.5, -LENGTH / 2.0), Vector3(60, 1, LENGTH + 80))
	_strip("asphalt", 0.0, KERB * 2.0, 0.0)
	for side: float in [-1.0, 1.0]:
		_strip("paving", side * (KERB + HOUSES) / 2.0, HOUSES - KERB, 0.14)
		Greybox.box(self, Vector3(side * KERB, 0.07, -LENGTH / 2.0), Vector3(0.25, 0.16, LENGTH + 60), Greybox.PALE, false)
		Greybox.barrier(self, Vector3(side * (HOUSES + 1.0), 5, -LENGTH / 2.0), Vector3(2, 10, LENGTH + 80))
		Greybox.barrier(self, Vector3(0, 5, 30.0 if side > 0.0 else -LENGTH - 30.0), Vector3(60, 10, 2))
		var z := 24.0
		var number := 0
		while z > -LENGTH - 24.0:
			var kind := _random.randi_range(1, 3)
			_add("house_%d" % kind, Vector3(side * HOUSES, 0.1, z), -side * PI / 2.0)
			z -= [10.4, 11.4, 10.4][kind - 1]
			number += 1
			if number % 5 == 0:
				z -= 6.0             # A side street.
			if number % 11 == 0:
				_flush()             # Groups, so Godot can skip what is behind us.
		for i in 28:
			var at := Vector3(side * (KERB + 1.4), 0.14, 14.0 - i * 13.0)
			_add("tree_1" if i % 3 else "tree_2", at, _random.randf() * TAU, _random.randf_range(0.8, 1.0))
			if i % 2 == 0:
				_add("lamp_post", at + Vector3(0, 0, -6.5), side * PI / 2.0)
			if i % 3 == 1:
				_add("car_white", Vector3(side * (KERB - 1.1), 0, at.z - 4.0), 0.0 if side < 0.0 else PI)
		_flush()
	var dash := BoxMesh.new()
	dash.size = Vector3(0.14, 0.012, 3.0)
	var dashes: Array[Transform3D] = []
	for i in 48:
		dashes.append(Transform3D(Basis.IDENTITY, Vector3(0, 0.005, 20.0 - i * 7.5)))
	Greybox.scatter(self, dash, dashes, Color("#d9d4c6"))
	_build_view()

	_taxi = _car("taxi_body", LANE, 0.0)
	for i in 7:
		var coming := i % 7 != 3
		_traffic.append({"car": _car(["car_body", "taxi_body"][int(i % 3 == 2)], -LANE if coming else LANE, 0.0), "coming": coming,
				"start": -55.0 - i * 62.0 if coming else -62.0, "speed": _random.randf_range(8.0, 11.0) if coming else 11.0})
	for i in 14:
		var side := -1.0 if i % 2 else 1.0
		var person := Person.create(["man_1", "woman_1", "man_3", "woman_2", "elder", "woman_3", "man_2"][i % 7], ["walk", "idle", "talk"][i % 3 if i % 3 else 1])
		person.position = Vector3(side * _random.randf_range(9.6, 11.6), 0.14, -14.0 - i * 21.0)
		person.rotation.y = side * PI / 2.0 + _random.randf_range(-0.6, 0.6)
		person.visibility_range_end = 70.0
		add_child(person)
	_place()


func _build_view() -> void:
	if view == "hill":
		Hill.add(self, Vector3(0, -0.05, -LENGTH - 105.0), false)
		Assets.place(self, "fire_temple", Vector3(0, Hill.HEIGHT, -LENGTH - 105.0))
	else:
		Assets.place(self, view, Vector3(0, 0, -LENGTH - 40.0))
	var plain := Greybox.box(self, Vector3(0, -0.4, -LENGTH / 2.0), Vector3(700, 0.5, 900), Color("#a48c69"), false)
	plain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _process(delta: float) -> void:
	# Brakes gently when asked to, or when the street runs out.
	if travelled > LENGTH - 40.0:
		stopping = true
	_speed = move_toward(_speed, 0.0 if stopping else SPEED, delta * (4.5 if stopping else 3.0))
	arrived = stopping and _speed == 0.0
	travelled += _speed * delta
	for other in _traffic:
		other.start += other.speed * delta * (1.0 if other.coming else -1.0)
	_place()


func _place() -> void:
	_taxi.position = Vector3(LANE, 0, -travelled)
	_turn_wheels(_taxi, travelled)
	for other in _traffic:
		other.car.position.z = other.start
		other.car.visible = other.start > -LENGTH - 10.0 and other.start < 26.0
		_turn_wheels(other.car, other.start)


## Where the taxi is, for the camera.
func taxi_at() -> Vector3:
	return _taxi.position


## Four camera positions, one after the other: behind, from the kerb, beside,
## and high behind, to see where the street leads. Returns [from, look at].
func shot() -> Array:
	var at := taxi_at()
	var part := travelled / (LENGTH - 40.0)
	if part < 0.22:
		return [at + Vector3(1.9, 2.5, 7.2), at + Vector3(-0.6, 1.0, -6)]
	if part < 0.42:
		return [at + Vector3(4.6, 2.0, -5.5), at + Vector3(-0.3, 0.8, 0.4)]
	if part < 0.62:
		return [at + Vector3(3.2, 2.2, 5.4), at + Vector3(-0.8, 1.0, -5)]
	return [at + Vector3(-1.2, 3.4, 9.0), at + Vector3(-0.4, 3.4, -10)]


func _car(body: String, x: float, z: float) -> Node3D:
	var car := Node3D.new()
	car.position = Vector3(x, 0, z)
	car.rotation.y = PI if x > 0.0 else 0.0           # Everyone keeps to the right.
	# Moved every drawn frame, so the engine must not smooth it a second time.
	car.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(car)
	Assets.place(car, body, Vector3.ZERO)
	for side: float in [-0.80, 0.80]:
		for axle: float in [-1.32, 1.35]:
			Assets.place(car, "car_wheel", Vector3(side, 0.32, axle))
	return car


func _turn_wheels(car: Node3D, metres: float) -> void:
	for wheel: Node3D in car.get_children().slice(1):
		wheel.rotation.x = fmod(absf(metres) / 0.32, TAU)


func _strip(material_id: String, x: float, wide: float, height: float) -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(wide, LENGTH + 60)
	plane.material = Assets.stretched_material(material_id, plane.size)
	var instance := MeshInstance3D.new()
	instance.mesh = plane
	instance.position = Vector3(x, height, -LENGTH / 2.0)
	add_child(instance)


func _add(id: String, at: Vector3, yaw := 0.0, size := 1.0) -> void:
	_batch.get_or_add(id, [] as Array[Transform3D]).append(Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * size), at))


func _flush() -> void:
	for id: String in _batch:
		Assets.place_many(self, id, _batch[id])
	_batch.clear()
