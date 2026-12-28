class_name Crowd
extends Node3D
## The people of one zone, from its "people" (staying put) and "walkers"
## (strolling round a loop, alone or side by side) lists in data/world.json.

const VISIBLE_RANGE := 80.0

var _zone: Zone
var _walkers: Array[Dictionary] = []
var _everyone: Array[Person] = []
var _next_check := 0.0


static func add(zone: Zone, config: Dictionary) -> void:
	if config.has("people") or config.has("walkers"):
		var crowd := Crowd.new()
		crowd.name = "Crowd"
		zone.add_child(crowd)
		crowd._zone = zone
		crowd._setup(config)


func _setup(config: Dictionary) -> void:
	for entry: Dictionary in config.get("people", []):
		if entry.has("scenario"):
			_add_talker(entry)
			continue
		var person := _person(entry.look, entry.move)
		person.position = GameData.to_vector3(entry.position)
		person.rotation_degrees.y = entry.yaw
		if not entry.move.begins_with("sit"):
			Greybox.barrier(self, person.position + Vector3.UP * 0.9, Vector3(0.45, 1.8, 0.45))
	for entry: Dictionary in config.get("walkers", []):
		var curve := Curve3D.new()
		for point: Array in entry.path + [entry.path[0]]:
			curve.add_point(Vector3(point[0], entry.get("height", 0.0), point[1]))
		var speed: float = entry.get("speed", 1.25)
		var group: Array[Person] = []
		for look: String in entry.looks:
			var person := _person(look, "walk")
			person.play("walk", randf(), speed / 1.65)
			group.append(person)
		_walkers.append({curve = curve, along = entry.start * curve.get_baked_length(), speed = speed, group = group, waiting = false})
	for walker in _walkers:
		_place(walker, 1.0)


func _add_talker(entry: Dictionary) -> void:
	var talker := Talker.new()
	talker.name = entry.scenario
	talker.position = GameData.to_vector3(entry.position)
	talker.rotation_degrees.y = entry.yaw
	var person := Person.create(entry.look, entry.move)
	_everyone.append(person)
	talker.reach = entry.get("reach", talker.reach)
	talker.photo = entry.get("photo", {})
	talker.setup(entry.scenario, person)
	talker.talk_requested.connect(_zone.talk_requested.emit)
	add_child(talker)


func _person(look: String, move: String) -> Person:
	var person := Person.create(look, move, randf_range(0.95, 1.03))
	add_child(person)
	person.visibility_range_end = VISIBLE_RANGE
	_everyone.append(person)
	return person


func _process(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var viewer := camera.global_position
	for walker in _walkers:
		# People stop politely instead of walking into the player.
		var leader: Person = walker.group[0]
		var ahead := leader.global_position - leader.global_basis.z * 1.0
		var player := get_tree().get_first_node_in_group("player") as Node3D
		var blocked := player != null and player.global_position.distance_to(ahead) < 1.1
		if blocked != walker.waiting:
			walker.waiting = blocked
			for person: Person in walker.group:
				person.play("idle" if blocked else "walk", 0.0, 1.0 if blocked else walker.speed / 1.65)
		if not blocked:
			walker.along = fmod(walker.along + walker.speed * delta, walker.curve.get_baked_length())
			_place(walker, 1.0 - exp(-5.0 * delta))
	_next_check -= delta
	if _next_check < 0.0:
		_next_check = 0.4
		for person in _everyone:      # Nobody out of sight needs animating.
			person.set_awake(person.global_position.distance_to(viewer) < VISIBLE_RANGE)


func _place(walker: Dictionary, turn: float) -> void:
	var curve: Curve3D = walker.curve
	var length := curve.get_baked_length()
	var here := curve.sample_baked(walker.along)
	var direction := here.direction_to(curve.sample_baked(fmod(walker.along + 0.6, length)))
	for i in walker.group.size():
		var person: Person = walker.group[i]
		var side: float = (i - (walker.group.size() - 1) / 2.0) * 0.75
		var yaw := atan2(-direction.x, -direction.z)
		person.rotation.y = lerp_angle(person.rotation.y, yaw, turn)
		person.position = here + person.basis.x * side
