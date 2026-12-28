class_name CameraRig
extends Node3D
## Third-person, over-the-shoulder camera.
##
## Every frame it works out where it would like to be, then sweeps a small ball
## from the player's head towards that spot. If the ball hits a wall, the camera
## stops there, so it can never end up inside or behind a wall.

const SHOULDER := Vector3(0.55, 0.25, 3.8)
const BALL_RADIUS := 0.22
const MOUSE_SENSITIVITY := 0.0025
const MIN_PITCH := deg_to_rad(-60)
const MAX_PITCH := deg_to_rad(35)
const FOLLOW_SPEED := 14.0
const PULL_OUT_SPEED := 4.0
const HIDE_PLAYER_DISTANCE := 0.9

@export var player: Player

var yaw := 0.0
var pitch := deg_to_rad(-10)

var _held := false
var _smoothed_head := Vector3.ZERO
## How far along the head-to-camera path we are: 1 is fully out.
var _reach := 1.0
var _sweep := PhysicsShapeQueryParameters3D.new()

@onready var camera: Camera3D = $Camera3D


func _ready() -> void:
	var ball := SphereShape3D.new()
	ball.radius = BALL_RADIUS
	_sweep.shape = ball
	_sweep.exclude = [player.get_rid()]
	# We move the camera ourselves every drawn frame, so the engine must not
	# also interpolate it.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		# screen_relative ignores window scaling, so sensitivity stays constant.
		add_look(event.screen_relative * MOUSE_SENSITIVITY)


## Turns the camera. Used by the mouse and by touch dragging.
func add_look(amount: Vector2) -> void:
	yaw = wrapf(yaw - amount.x, -PI, PI)
	pitch = clampf(pitch - amount.y, MIN_PITCH, MAX_PITCH)


## Jumps straight behind the player, for spawning into a zone.
func snap(new_yaw: float) -> void:
	yaw = new_yaw
	pitch = deg_to_rad(-10)
	_smoothed_head = _head()
	_reach = 1.0
	_place(1.0)


func _process(delta: float) -> void:
	if not _held:
		_place(delta)


## Films a conversation from a fixed spot. `aside` slides the picture to the
## left, to leave room for the text on the right.
func hold(from: Vector3, target: Vector3, aside := 0.0) -> void:
	_held = true
	camera.h_offset = aside
	camera.global_transform = Transform3D(Basis.looking_at(target - from), from)
	player.model.visible = true


func held() -> bool:
	return _held


func release() -> void:
	_held = false
	camera.h_offset = 0.0


func _head() -> Vector3:
	return player.get_global_transform_interpolated().origin + Vector3.UP * Player.HEAD_HEIGHT


func _place(delta: float) -> void:
	player.camera_yaw = yaw
	var head := _head()
	# exp() smoothing feels the same at 30, 60 or 120 fps.
	_smoothed_head = _smoothed_head.lerp(head, 1.0 - exp(-FOLLOW_SPEED * delta))
	var look := Basis.from_euler(Vector3(pitch, yaw, 0))
	var path := _smoothed_head + look * SHOULDER - head

	_sweep.transform = Transform3D(Basis.IDENTITY, head)
	_sweep.motion = path
	# cast_motion returns how far the ball can travel, from 0 to 1.
	var safe: float = get_world_3d().direct_space_state.cast_motion(_sweep)[0]
	if safe < _reach:
		_reach = safe
	else:
		_reach = minf(safe, lerpf(_reach, 1.0, 1.0 - exp(-PULL_OUT_SPEED * delta)))

	camera.global_transform = Transform3D(look, head + path * _reach)
	player.model.visible = path.length() * _reach > HIDE_PLAYER_DISTANCE
