class_name Greybox
## Helpers for blocking out zones with plain shapes. Milestones 2 and 3 replace
## these blocks with generated models; the zone layout and gates stay the same.

const STONE := Color("#c9b797")
const WALL := Color("#b9a78a")
const NICHE := Color("#8a7862")
const LANDMARK := Color("#7fa9a8")
const GRASS := Color("#8ea06b")
const WATER := Color("#6fa3b8")
const WOOD := Color("#7d6650")
const PALE := Color("#ddd0b8")

static var _materials: Dictionary = {}


## A solid box centred on `at`. Pass solid = false for see-through-able decor.
static func box(parent: Node3D, at: Vector3, size: Vector3, color: Color, solid := true, yaw := 0.0) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var shape := BoxShape3D.new()
	shape.size = size
	return _place(parent, mesh, shape if solid else null, at, color, yaw)


static func cylinder(parent: Node3D, at: Vector3, radius: float, height: float, color: Color, solid := true) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 16
	mesh.rings = 0
	var shape := CylinderShape3D.new()
	shape.radius = radius
	shape.height = height
	return _place(parent, mesh, shape if solid else null, at, color, 0.0)


static func dome(parent: Node3D, at: Vector3, radius: float, color: Color) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius * 2.0
	mesh.radial_segments = 24
	mesh.rings = 12
	return _place(parent, mesh, null, at, color, 0.0)


## Draws many copies of one mesh in a single draw call. Vital on phones, where
## the number of separate draws matters more than the number of triangles.
static func scatter(parent: Node3D, mesh: Mesh, transforms: Array[Transform3D], color: Color) -> void:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = mesh
	multimesh.instance_count = transforms.size()
	for i in transforms.size():
		multimesh.set_instance_transform(i, transforms[i])
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = multimesh
	instance.material_override = material(color)
	parent.add_child(instance)


## An invisible wall.
static func barrier(parent: Node3D, at: Vector3, size: Vector3, yaw := 0.0) -> void:
	var shape := BoxShape3D.new()
	shape.size = size
	_add_body(parent, shape, Transform3D(Basis(Vector3.UP, yaw), at))


static func material(color: Color) -> StandardMaterial3D:
	if not _materials.has(color):
		var made := StandardMaterial3D.new()
		made.albedo_color = color
		made.roughness = 1.0
		_materials[color] = made
	return _materials[color]


static func _place(parent: Node3D, mesh: Mesh, shape: Shape3D, at: Vector3, color: Color, yaw: float) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material(color)
	instance.position = at
	instance.rotation.y = yaw
	parent.add_child(instance)
	if shape:
		_add_body(parent, shape, instance.transform)
	return instance


static func _add_body(parent: Node3D, shape: Shape3D, where: Transform3D) -> void:
	# StaticBody3D is Godot's node for solid things that never move.
	var body := StaticBody3D.new()
	var collider := CollisionShape3D.new()
	collider.shape = shape
	body.add_child(collider)
	body.transform = where
	parent.add_child(body)
