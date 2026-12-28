class_name Player
extends CharacterBody3D
## The traveller. Moves relative to where the camera looks, and keeps track of
## which interactable things (doors, taxis, later people) are within reach.

signal focus_changed(prompt: String)
signal fell_out_of_world

const WALK_SPEED := 2.4
const JOG_SPEED := 5.4
const ACCELERATION := 28.0
const TURN_SPEED := 12.0
const HEAD_HEIGHT := 1.55

## Set to false during fades and while a panel is open.
var controls_enabled := true
## Written by the camera every frame, so "forward" means "away from the camera".
var camera_yaw := 0.0

## A movement to hold, such as "sit", instead of walking around.
var pose := ""

var _step := 0.0
var _interactables: Array[Node3D] = []
var _focused: Node3D
var _body: Person

@onready var model: Node3D = $Model


func _ready() -> void:
	add_to_group("player")
	_body = Person.create("traveller")
	model.add_child(_body)


func _physics_process(delta: float) -> void:
	if pose != "":
		_body.play(pose)
		return
	var stick := Vector2.ZERO
	if controls_enabled:
		stick = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var direction := Vector3(stick.x, 0, stick.y).rotated(Vector3.UP, camera_yaw)
	var speed := JOG_SPEED if Input.is_action_pressed("jog") else WALK_SPEED
	var target := direction * speed

	velocity.x = move_toward(velocity.x, target.x, ACCELERATION * delta)
	velocity.z = move_toward(velocity.z, target.z, ACCELERATION * delta)
	if not is_on_floor():
		velocity += get_gravity() * delta
	move_and_slide()

	if direction.length_squared() > 0.01:
		var facing := atan2(-direction.x, -direction.z)
		model.rotation.y = lerp_angle(model.rotation.y, facing, 1.0 - exp(-TURN_SPEED * delta))

	# The movement speeds up with the player, so the feet keep their grip.
	var pace := Vector2(velocity.x, velocity.z).length()
	if pace < 0.3:
		_body.play("idle")
	elif pace < 3.4:
		_body.play("walk", -1.0, pace / 1.65)
	else:
		_body.play("jog", -1.0, pace / 4.17)

	# A footstep every so many metres, a little different each time.
	_step += pace * delta
	if pace > 0.3 and is_on_floor() and _step > (0.78 if pace < 3.4 else 1.35):
		_step = 0.0
		Sound.effect("footstep_%d" % randi_range(1, 4), -12.0, randf_range(0.92, 1.08))

	_update_focus()
	if global_position.y < -20.0:
		fell_out_of_world.emit()


func _unhandled_input(event: InputEvent) -> void:
	if controls_enabled and _focused and event.is_action_pressed("interact"):
		_focused.interact()


func teleport(to: Vector3, yaw: float) -> void:
	global_position = to
	velocity = Vector3.ZERO
	model.rotation.y = yaw
	# With physics interpolation on, Godot blends between physics steps. Without
	# this reset the player would visibly streak across the map.
	reset_physics_interpolation()


## `thing` needs a `prompt` string and an `interact()` function.
func add_interactable(thing: Node3D) -> void:
	if not _interactables.has(thing):
		_interactables.append(thing)


func remove_interactable(thing: Node3D) -> void:
	_interactables.erase(thing)


func clear_interactables() -> void:
	_interactables.clear()
	_update_focus()


func _update_focus() -> void:
	var nearest: Node3D = null
	var best := INF
	for thing in _interactables:
		var distance := global_position.distance_squared_to(thing.global_position)
		if distance < best:
			best = distance
			nearest = thing
	if nearest != _focused:
		_focused = nearest
		focus_changed.emit(nearest.prompt if nearest else "")
