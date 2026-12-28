class_name Room
extends Zone
## Shared by all interiors: a room 12.5 m by 10 m, made of wall pieces 2.5 m
## wide, with a beamed ceiling and hanging lamps. The door is in the +Z wall.

const HALF_X := 6.25
const HALF_Z := 5.0
const HEIGHT := 4.0

var _batch: Dictionary = {}


## walls: ids for the back wall, then for the left and right walls.
func _build_shell(back: Array, sides: Array, floor_material: String, lamps: Array) -> void:
	Greybox.barrier(self, Vector3(0, -0.5, 0), Vector3(14, 1, 12))
	Greybox.barrier(self, Vector3(0, HEIGHT + 0.5, 0), Vector3(14, 1, 12))
	for side: float in [-1.0, 1.0]:
		Greybox.barrier(self, Vector3(side * (HALF_X + 0.5), 2, 0), Vector3(1, 4, 12))
		Greybox.barrier(self, Vector3(0, 2, side * (HALF_Z + 0.5)), Vector3(14, 4, 1))
	var ground := PlaneMesh.new()
	ground.size = Vector2(HALF_X * 2, HALF_Z * 2)
	ground.material = Assets.stretched_material(floor_material, ground.size)
	var instance := MeshInstance3D.new()
	instance.mesh = ground
	add_child(instance)
	for i in 5:
		var x := (i - 2) * 2.5
		add(back[i], Vector3(x, 0, -HALF_Z))
		add(["room_window", "room_niche", "room_door", "room_niche", "room_window"][i], Vector3(x, 0, HALF_Z), PI)
		for j in 4:
			add("room_ceiling", Vector3(x, HEIGHT, (j - 1.5) * 2.5))
	for j in 4:
		add(sides[j], Vector3(-HALF_X, 0, (j - 1.5) * 2.5), PI / 2.0)
		add(sides[j], Vector3(HALF_X, 0, (j - 1.5) * 2.5), -PI / 2.0)
	for spot: Array in lamps:
		add("pendant_lamp", Vector3(spot[0], HEIGHT - 0.2, spot[1]))
	# Two real lights stand in for all the lamps. More would slow down phones.
	for x: float in [-3.2, 3.2]:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(x, 2.7, 0)
		lamp.light_color = Color("#ffcf96")
		lamp.light_energy = 1.5
		lamp.omni_range = 8.5
		add_child(lamp)


func add(id: String, at: Vector3, yaw := 0.0) -> void:
	_batch.get_or_add(id, [] as Array[Transform3D]).append(Transform3D(Basis(Vector3.UP, yaw), at))


## A solid piece of furniture: size is the box people bump into.
func furniture(id: String, at: Vector3, yaw: float, size: Vector3) -> void:
	add(id, at, yaw)
	Greybox.barrier(self, at + Vector3.UP * size.y / 2.0, size, yaw)


func finish() -> void:
	for id: String in _batch:
		Assets.place_many(self, id, _batch[id])
	_batch.clear()
