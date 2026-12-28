class_name Talker
extends Area3D
## A person you can talk to. Stands where the Crowd puts them, shows a "Talk"
## prompt when the player is near, and can be moved around by a scenario.

signal talk_requested(talker: Talker)

## How near the player must be, in metres. More for people behind a counter.
var reach := 2.4
## Where to stand and film for a photo, from data/world.json.
var photo: Dictionary = {}
var prompt := ""
var scenario_id := ""
var person: Person

var _home: Transform3D
var _rest := "idle"             # What they do when nobody is talking


func setup(id: String, who: Person) -> void:
	scenario_id = id
	person = who
	_rest = "sit" if who.move.begins_with("sit") else "idle"
	prompt = GameData.text("prompt.talk")
	add_child(person)
	if _rest == "idle":
		Greybox.barrier(self, Vector3.UP * 0.9, Vector3(0.45, 1.8, 0.45))
	var ball := SphereShape3D.new()
	ball.radius = reach
	var shape := CollisionShape3D.new()
	shape.shape = ball
	shape.position.y = 0.9
	add_child(shape)
	body_entered.connect(func(body: Node3D) -> void: if body is Player: body.add_interactable(self))
	body_exited.connect(func(body: Node3D) -> void: if body is Player: body.remove_interactable(self))


func _ready() -> void:
	_home = transform


func interact() -> void:
	talk_requested.emit(self)


func face(point: Vector3) -> void:
	if _rest == "sit":
		return
	var away := point - global_position
	global_rotation.y = atan2(-away.x, -away.z)


func rest() -> void:
	person.play(_rest)


func go_home() -> void:
	transform = _home
	person.show()
	rest()
