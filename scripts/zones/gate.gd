class_name Gate
extends Area3D
## A way out of a zone. "walk" gates travel as soon as the player steps in.
## "interact" gates show a prompt and wait for the interact button.
## Its local +Z axis points towards the approaching player.

signal used

var prompt := ""

var _walk_through := true


func setup(config: Dictionary) -> void:
	name = config.id
	position = GameData.to_vector3(config.position)
	rotation_degrees.y = config.yaw
	_walk_through = config.mode == "walk"
	if config.has("prompt"):
		prompt = GameData.text(config.prompt)

	var size := GameData.to_vector3(config.size)
	var box := BoxShape3D.new()
	box.size = size
	var shape := CollisionShape3D.new()
	shape.shape = box
	shape.position.y = size.y / 2.0
	add_child(shape)

	if config.get("door", false):
		_add_glowing_door()
	if config.has("sign"):
		SignBoard.add(self, config)

	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func interact() -> void:
	used.emit()


func _on_body_entered(body: Node3D) -> void:
	if body is Player:
		if _walk_through:
			used.emit()
		else:
			body.add_interactable(self)


func _on_body_exited(body: Node3D) -> void:
	if body is Player:
		body.remove_interactable(self)


func _add_glowing_door() -> void:
	var door := Greybox.box(self, Vector3(0, 1.25, 0), Vector3(1.6, 2.5, 0.3), Color("#d9a441"), false)
	var glow: StandardMaterial3D = door.material_override.duplicate()
	glow.emission_enabled = true
	glow.emission = Color("#e8a93c")
	glow.emission_energy_multiplier = 0.5
	door.material_override = glow
