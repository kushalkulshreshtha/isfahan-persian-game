class_name InfoPoint
extends Area3D
## Something to read, such as a visitors' board: a prompt, then a card.

signal opened(title: String, text: String)

var prompt := ""

var _config: Dictionary


## config, from data/world.json: position, yaw, title and text (keys in ui_en.json).
func setup(config: Dictionary) -> void:
	_config = config
	prompt = GameData.text("prompt.read")
	position = GameData.to_vector3(config.position)
	rotation_degrees.y = config.yaw
	var ball := SphereShape3D.new()
	ball.radius = 2.4
	var shape := CollisionShape3D.new()
	shape.shape = ball
	shape.position.y = 0.9
	add_child(shape)
	Greybox.box(self, Vector3(0, 0.5, 0), Vector3(0.12, 1.0, 0.12), Greybox.WOOD).material_override = Assets.material("wood")
	var board := Greybox.box(self, Vector3(0, 1.1, 0), Vector3(1.0, 0.06, 0.65), Greybox.WOOD, false)
	board.material_override = Assets.material("glaze_lapis")
	board.rotation.x = deg_to_rad(32)
	Greybox.barrier(self, Vector3(0, 0.6, 0), Vector3(1.0, 1.2, 0.5))
	body_entered.connect(func(body: Node3D) -> void: if body is Player: body.add_interactable(self))
	body_exited.connect(func(body: Node3D) -> void: if body is Player: body.remove_interactable(self))


func interact() -> void:
	opened.emit(GameData.text(_config.title), GameData.text(_config.text))
