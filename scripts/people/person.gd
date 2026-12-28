class_name Person
extends MeshInstance3D
## One animated human (or horse). It faces its own -Z, like everything that
## moves in Godot. The graphics chip bends the body; see person.gdshader. This
## script only says which moment of which movement to show.

const ONCE := ["give"]          # Played once, then back to idle.
const FADE_TIME := 0.18

static var _materials: Dictionary = {}

var move := ""
var _clips: Dictionary
var _speed := 1.0
var _time := 0.0                # Seconds into the current movement.
var _fade := 0.0


static func create(look: String, first_move := "idle", height := 1.0) -> Person:
	var person := Person.new()
	person.name = look
	person.mesh = Assets.model(look)
	person._clips = Assets.entry(Assets.entry(look).moves).clips
	person.scale = Vector3.ONE * height
	# Sitting and waving reach outside the standing shape, which Godot uses to
	# decide what is on screen, so give it a roomier box.
	person.custom_aabb = AABB(Vector3(-0.9, -0.1, -1.6), Vector3(1.8, 2.3, 3.2))
	person.play(first_move, randf())    # A random start, so a crowd never moves in step.
	person._fade = 0.0
	person._show()
	return person


## `start` is how far into the movement to begin, from 0 to 1.
func play(next: String, start := -1.0, speed := 1.0) -> void:
	_speed = speed
	if next == move and start < 0.0:
		return
	if move != "" and next != move:
		set_instance_shader_parameter("before", _row())
		_fade = 1.0
	move = next
	_time = maxf(start, 0.0) * float(_clips[move][2])
	_show()


## Freezes people nobody can see.
func set_awake(awake: bool) -> void:
	set_process(awake)


func _process(delta: float) -> void:
	var length: float = _clips[move][2]
	_time += delta * _speed
	if _time >= length:
		if move in ONCE:
			play("idle")
		else:
			_time = fmod(_time, length)
	_fade = maxf(0.0, _fade - delta / FADE_TIME)
	_show()


func _row() -> float:
	var clip: Array = _clips[move]
	return clip[0] + minf(_time / clip[2], 0.9999) * clip[1]


func _show() -> void:
	set_instance_shader_parameter("now", _row())
	set_instance_shader_parameter("fade", _fade)


## The material shared by everyone who uses the same set of movements.
static func living_material(moves_id: String) -> ShaderMaterial:
	if not _materials.has(moves_id):
		var info := Assets.entry(moves_id)
		var bytes := FileAccess.get_file_as_bytes("res://" + info.output)
		var width := int(info.bones) * 3
		# Eight bytes a texel: four numbers of two bytes each.
		var picture := Image.create_from_data(width, bytes.size() / (width * 8), false, Image.FORMAT_RGBAH, bytes)
		var made := ShaderMaterial.new()
		made.shader = load("res://assets/shaders/person.gdshader")
		made.set_shader_parameter("moves", ImageTexture.create_from_image(picture))
		made.set_shader_parameter("weave", load("res://assets/textures/fabric_albedo.png"))
		_materials[moves_id] = made
	return _materials[moves_id]
