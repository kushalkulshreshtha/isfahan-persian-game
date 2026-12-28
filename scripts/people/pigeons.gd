class_name Pigeons
extends MultiMeshInstance3D
## A flock on the ground. They peck about, and flutter up in an arc to a new
## spot when somebody comes close. One draw call for the whole flock.

const COUNT := 14
const FLIGHT := 1.6

var _birds: Array[Dictionary] = []


func _ready() -> void:
	# The birds move every drawn frame, so the engine must not smooth them again.
	physics_interpolation_mode = PHYSICS_INTERPOLATION_MODE_OFF
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = Assets.model("pigeon")
	multimesh.instance_count = COUNT
	custom_aabb = AABB(Vector3(-9, 0, -9), Vector3(18, 5, 18))
	visibility_range_end = 60.0
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for i in COUNT:
		var spot := _spot()
		_birds.append({from = spot, to = spot, air = 1.0, yaw = randf() * TAU, phase = randf() * TAU})


func _spot() -> Vector3:
	return Vector3(randfn(0, 1.6), 0, randfn(0, 1.6)).limit_length(5.0)


func _process(delta: float) -> void:
	var player := get_tree().get_first_node_in_group("player") as Node3D
	if player == null or global_position.distance_to(player.global_position) > 60.0:
		return
	var danger := to_local(player.global_position)
	var time := Time.get_ticks_msec() / 1000.0
	for i in COUNT:
		var bird := _birds[i]
		if bird.air >= 1.0 and danger.distance_to(bird.to) < 2.2:
			bird.from = bird.to
			var away: Vector3 = (bird.to - danger).normalized() * randf_range(3.0, 5.0)
			bird.to = Vector3(bird.to.x + away.x, 0, bird.to.z + away.z).limit_length(7.0)
			bird.air = -randf() * 0.15
			bird.yaw = atan2(away.x, away.z)
		bird.air = minf(1.0, bird.air + delta / FLIGHT)
		var t := clampf(bird.air, 0.0, 1.0)
		var at: Vector3 = bird.from.lerp(bird.to, t) + Vector3.UP * sin(PI * t) * 1.5
		var peck := maxf(0.0, sin(time * 2.2 + bird.phase)) * 0.5 if t >= 1.0 else -0.2 + 0.25 * sin(time * 45.0 + i)
		multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, bird.yaw) * Basis(Vector3.RIGHT, peck), at))
