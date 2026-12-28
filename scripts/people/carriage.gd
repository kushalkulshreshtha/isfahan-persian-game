class_name Carriage
extends Node3D
## A horse-drawn carriage doing slow laps of the square, driver included.

const SPEED := 1.9
const RIDE_SPEED := 3.6          # A gentle trot with the player on board.
const RADIUS := 6.0

## The driver, who sells rides.
var driver := Talker.new()
## Metres driven so far.
var travelled := 0.0

var _riding := false
var _guests: Array[Person] = []
var _shape := CollisionShape3D.new()
var _curve := Curve3D.new()
var _along := 20.0
var _wheels: Array[MeshInstance3D] = []
var _horse: Person
var _body := AnimatableBody3D.new()


func _ready() -> void:
	add_to_group("carriage")
	# A rounded rectangle along the carriageway.
	var low := Vector2(-18.2, -125.5)
	var high := Vector2(18.2, 125.5)
	for corner: Array in [[high.x, low.y, -90], [high.x, high.y, 0], [low.x, high.y, 90], [low.x, low.y, 180]]:
		var centre := Vector2(corner[0] - signf(corner[0]) * RADIUS, corner[1] - signf(corner[1]) * RADIUS)
		for i in 7:
			var angle := deg_to_rad(corner[2] + i * 15.0)
			_curve.add_point(Vector3(centre.x + cos(angle) * RADIUS, 0, centre.y + sin(angle) * RADIUS))
	_curve.add_point(_curve.get_point_position(0))

	Assets.place(self, "carriage", Vector3.ZERO, PI)
	for wheel: Array in [[-0.72, -0.95, 0.80], [0.72, -0.95, 0.80], [-0.76, 0.85, 1.0], [0.76, 0.85, 1.0]]:
		var instance := Assets.place(self, "carriage_wheel", Vector3(wheel[0], 0.5 * wheel[2], wheel[1]))
		instance.scale = Vector3.ONE * wheel[2]
		_wheels.append(instance)
	_horse = Person.create("horse", "walk")
	_horse.play("walk", 0.0, SPEED / 1.5)
	_horse.position.z = -3.1
	add_child(_horse)
	driver.position = Vector3(0, 0.78, -1.02)
	driver.reach = 3.0
	driver.setup("carriage", Person.create("man_2", "sit"))
	add_child(driver)
	for guest: Array in [["woman_2", -0.3], ["man_1", 0.3]]:
		var person := Person.create(guest[0], "sit")
		person.position = Vector3(guest[1], 0.40, 0.72)
		add_child(person)
		_guests.append(person)

	_shape.shape = BoxShape3D.new()
	_shape.shape.size = Vector3(1.6, 2.0, 5.8)
	_shape.position = Vector3(0, 1.0, -1.4)
	_body.sync_to_physics = false
	_body.add_child(_shape)
	add_child(_body)
	_place()


func _physics_process(delta: float) -> void:
	var player := get_tree().get_first_node_in_group("player") as Node3D
	var speed := RIDE_SPEED if _riding else SPEED
	if player and not _riding:
		# The driver reins in when somebody stands in the way or wants a ride.
		var near := to_local(player.global_position)
		var stop := absf(near.x) < 1.5 and near.z < -3.8 and near.z > -7.5
		stop = stop or player.global_position.distance_to(driver.global_position) < driver.reach + 0.3
		_horse.set_awake(not stop)
		if stop:
			return
	_horse.play("walk", -1.0, speed / 1.5)
	travelled += speed * delta
	_along = fmod(_along + speed * delta, _curve.get_baked_length())
	for wheel in _wheels:
		wheel.rotate_object_local(Vector3.RIGHT, -speed * delta / (0.5 * wheel.scale.x))
	_place()


func _place() -> void:
	var length := _curve.get_baked_length()
	var front := _curve.sample_baked(fmod(_along + 1.6, length))
	var back := _curve.sample_baked(fposmod(_along - 1.6, length))
	position = (front + back) / 2.0
	rotation.y = atan2(back.x - front.x, back.z - front.z)


## Puts the player on the back seat; the other guests make room.
func board() -> void:
	_riding = true
	_horse.set_awake(true)
	_shape.disabled = true       # Or the camera would bump into it.
	for guest in _guests:
		guest.hide()


func seat() -> Vector3:
	return get_global_transform_interpolated() * Vector3(0, 0.40, 0.72)


## Ends the ride. Returns a clear spot beside the carriage.
func get_off() -> Vector3:
	_riding = false
	_shape.disabled = false
	for guest in _guests:
		guest.show()
	return to_global(Vector3(-2.3, 0.05, 0.5))


## How many metres until the carriage passes a point given as [x, z].
func ahead(point: Array) -> float:
	var at := _curve.get_closest_offset(Vector3(point[0], 0, point[1]))
	return fposmod(at - _along, _curve.get_baked_length())


## Jumps forward along the route, unless that would mean going back.
func skip(metres: float) -> void:
	if metres > 0.0:
		_along = fmod(_along + metres, _curve.get_baked_length())
		_place()
		reset_physics_interpolation()
