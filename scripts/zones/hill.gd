class_name Hill
## The Atashgah hill, made from a height formula. A footpath winds up it like a
## spiral ramp. Used by the hill's own zone and as the view from the taxi.

const RADIUS := 60.0
const HEIGHT := 26.0
const TOP := 11.0
const TURNS := 1.25              # How often the path goes round
const PATH_HALF := 1.9
const HALF_SIZE := 90.0
const CELL := 1.5

static var _bumps: FastNoiseLite


static func height(x: float, z: float) -> float:
	var distance := Vector2(x, z).length()
	if distance > RADIUS:
		return 0.0
	var ground := _slope(distance)
	# Rocky lumps on the slopes, none on the flat ground and the top.
	var rocky := smoothstep(TOP, TOP + 5.0, distance) * (1.0 - smoothstep(RADIUS - 14.0, RADIUS, distance))
	ground += (_noise().get_noise_2d(x, z) + 0.15) * 3.2 * rocky
	# The path is cut level into the slope.
	var path := _nearest_path(x, z)
	return lerpf(ground, _slope(path), _on_path(x, z))


static func _slope(distance: float) -> float:
	return HEIGHT * (1.0 - smoothstep(TOP, RADIUS, distance))


## How far from the middle the path runs, at the winding nearest to a point.
static func _nearest_path(x: float, z: float) -> float:
	var distance := Vector2(x, z).length()
	var best := INF
	for lap in 2:
		var climbed := (fposmod(atan2(x, z), TAU) + lap * TAU) / (TURNS * TAU)
		if climbed <= 1.0:
			var radius := RADIUS - climbed * (RADIUS - TOP)
			if absf(radius - distance) < absf(best - distance):
				best = radius
	return best


## 1 in the middle of the path, fading to 0 beside it.
static func _on_path(x: float, z: float) -> float:
	var distance := Vector2(x, z).length()
	if distance > RADIUS:
		return 1.0 - smoothstep(PATH_HALF, PATH_HALF + 0.8, absf(x)) if z > 0.0 else 0.0
	return 1.0 - smoothstep(PATH_HALF, PATH_HALF + 1.6, absf(_nearest_path(x, z) - distance))


static func _noise() -> FastNoiseLite:
	if _bumps == null:
		_bumps = FastNoiseLite.new()
		_bumps.seed = 5
		_bumps.frequency = 0.075
		_bumps.fractal_octaves = 4
		_bumps.fractal_gain = 0.6
	return _bumps


## A point on the path, for `climbed` from 0 (bottom) to 1 (top).
static func path_point(climbed: float) -> Vector3:
	var angle := climbed * TURNS * TAU
	var radius := RADIUS - climbed * (RADIUS - TOP)
	return Vector3(sin(angle) * radius, _slope(radius), cos(angle) * radius)


static func add(parent: Node3D, at: Vector3, solid := true) -> MeshInstance3D:
	# SurfaceTool builds a mesh corner by corner. Corners are shared between
	# triangles through an index, so the light flows smoothly over the ground.
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := int(HALF_SIZE * 2.0 / CELL)
	for row in count + 1:
		for column in count + 1:
			var x := -HALF_SIZE + column * CELL
			var z := -HALF_SIZE + row * CELL
			var tint := _noise().get_noise_2d(x * 3.0 + 500.0, z * 3.0) * 0.5 + 0.5
			var soil := Color("#6f5a42").lerp(Color("#b99d76"), smoothstep(0.25, 0.75, tint))
			tool.set_color(soil.lerp(Color("#e2cda4"), _on_path(x, z)))
			tool.set_uv(Vector2(x, z))
			tool.add_vertex(Vector3(x, height(x, z), z))
	for row in count:
		for column in count:
			var a := row * (count + 1) + column
			for corner: int in [a, a + 1, a + count + 2, a, a + count + 2, a + count + 1]:
				tool.add_index(corner)
	tool.generate_normals()
	tool.generate_tangents()
	var ground := MeshInstance3D.new()
	ground.mesh = tool.commit()
	var paint: StandardMaterial3D = Assets.material("earth").duplicate()
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	ground.material_override = paint
	ground.position = at
	parent.add_child(ground)
	if solid:
		# Collision that matches the mesh exactly. Fine for ground that never moves.
		ground.create_trimesh_collision()
	return ground
