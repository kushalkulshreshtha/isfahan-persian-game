extends Node
## Plays the game by itself and checks the results. Run with:
##   godot --headless res://tools/debug/smoke_test.tscn
## Exits with code 1 if anything fails.

const LONGEST_WAIT := 600		# Ten seconds in frames. The longest spoken line takes four.
const MAIN := preload("res://scenes/main.tscn")

var main: Node3D
var failures := 0


func _ready() -> void:
	Save.use_test_file()
	seed(1)
	main = MAIN.instantiate()
	add_child(main)
	await _arrive("square")
	await _test_walk_through_gate()
	await _test_every_gate()
	await _test_every_spawn_is_clear()
	await _test_camera_never_in_walls()
	await _test_nobody_leaves_the_map()
	await _test_touch()
	await _test_panels()
	await _test_restaurant()
	await _test_wrong_answers()
	print("SMOKE TEST: ", "PASSED" if failures == 0 else "%d FAILED" % failures)
	get_tree().quit(1 if failures else 0)


func check(ok: bool, what: String) -> void:
	print("  ok    " if ok else "  FAIL  ", what)
	if not ok:
		failures += 1


func _physics(frames: int) -> void:
	for i in frames:
		await get_tree().physics_frame


## Waits until we are in the zone and may move again.
func _arrive(zone_id: String) -> bool:
	for i in 300:
		await get_tree().physics_frame
		if main.current_zone and main.current_zone.zone_id == zone_id and main.player.controls_enabled:
			return true
	return false


func _go(zone_id: String, spawn_id: String) -> void:
	main.travel(zone_id, spawn_id)
	await _physics(2)
	check(await _arrive(zone_id), "travel to %s (%s)" % [zone_id, spawn_id])


func _test_walk_through_gate() -> void:
	print("Walk from the square into the bazaar with real key actions")
	main.player.teleport(Vector3(0, 0.05, -130), 0)
	main.camera_rig.snap(0)
	Input.action_press("move_forward")
	Input.action_press("jog")
	await _physics(200)
	Input.action_release("move_forward")
	Input.action_release("jog")
	check(await _arrive("bazaar"), "jogging north reaches the bazaar")


func _test_every_gate() -> void:
	print("Every gate leads where world.json says")
	var zones: Dictionary = GameData.world.zones
	for zone_id: String in zones:
		for gate: Dictionary in zones[zone_id].gates:
			await _go(zone_id, zones[zone_id].spawns.keys()[0])
			var old_zone: WeakRef = weakref(main.current_zone)
			main.player.teleport(GameData.to_vector3(gate.position) + _toward_player(gate) + Vector3.UP * 0.05, 0)
			await _physics(5)
			if gate.mode == "interact":
				check(main.hud.prompt_label.visible, "%s/%s shows its prompt" % [zone_id, gate.id])
				await _tap("interact")
			check(await _arrive(gate.to), "%s/%s -> %s" % [zone_id, gate.id, gate.to])
			await _physics(60)
			check(main.current_zone.zone_id == gate.to, "stays in %s after arriving" % gate.to)
			check(old_zone.get_ref() == null, "%s was freed" % zone_id)


func _toward_player(gate: Dictionary) -> Vector3:
	var reach: float = gate.size[2] / 2.0
	return Vector3(0, 0, reach).rotated(Vector3.UP, deg_to_rad(gate.yaw))


func _test_every_spawn_is_clear() -> void:
	print("Every spawn is on the ground, free of walls and away from exits")
	var zones: Dictionary = GameData.world.zones
	for zone_id: String in zones:
		for spawn_id: String in zones[zone_id].spawns:
			await _go(zone_id, spawn_id)
			check(Sound._background.playing == (zone_id == "concert"), "%s: background sound only at the concert" % zone_id)
			await _physics(60)
			var wanted := GameData.to_vector3(zones[zone_id].spawns[spawn_id].position)
			var player: Player = main.player
			check(player.is_on_floor() and player.global_position.distance_to(wanted) < 0.15,
					"%s/%s settled at %s" % [zone_id, spawn_id, player.global_position])


func _test_camera_never_in_walls() -> void:
	print("Camera stays out of walls while running and spinning")
	var ball := SphereShape3D.new()
	ball.radius = 0.12
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.exclude = [main.player.get_rid()]
	for zone_id: String in GameData.world.zones:
		var bad := 0
		for spawn_id: String in GameData.world.zones[zone_id].spawns:
			await _go(zone_id, spawn_id)
			Input.action_press("move_forward")
			Input.action_press("jog")
			for i in 400:
				if i % 50 == 0:
					main.camera_rig.yaw = randf_range(-PI, PI)
				main.camera_rig.add_look(Vector2(randf_range(-0.1, 0.1), randf_range(-0.08, 0.08)))
				await get_tree().physics_frame
				if not main.player.controls_enabled or main.current_zone.zone_id != zone_id:
					break
				var space: PhysicsDirectSpaceState3D = main.get_world_3d().direct_space_state
				query.transform = Transform3D(Basis.IDENTITY, main.camera_rig.camera.global_position)
				var ray := PhysicsRayQueryParameters3D.create(
						main.camera_rig._head(), main.camera_rig.camera.global_position, 0xFFFFFFFF, [main.player.get_rid()])
				var inside := not space.intersect_shape(query, 1).is_empty()
				var blocked := not space.intersect_ray(ray).is_empty()
				if inside or blocked:
					bad += 1
					print("        inside=%s blocked=%s player=%s camera=%s reach=%.2f" % [inside, blocked,
							main.player.global_position, query.transform.origin, main.camera_rig._reach])
			Input.action_release("move_forward")
			Input.action_release("jog")
			await _physics(90)
		check(bad == 0, "%s: %d bad camera frames" % [zone_id, bad])


func _test_nobody_leaves_the_map() -> void:
	print("Running into the edges in 16 directions never leaves the map")
	# Run 40x faster, with 40x more physics steps so that each step is unchanged.
	Engine.time_scale = 40.0
	Engine.physics_ticks_per_second = 2400
	Engine.max_physics_steps_per_frame = 320
	for zone_id: String in GameData.world.zones:
		var lowest := INF
		for i in 16:
			if main.current_zone.zone_id != zone_id or i == 0:
				await _go(zone_id, GameData.world.zones[zone_id].spawns.keys()[0])
			main.camera_rig.yaw = i * TAU / 16.0
			Input.action_press("move_forward")
			Input.action_press("jog")
			for step in 60 * 45:
				await get_tree().physics_frame
				lowest = minf(lowest, main.player.global_position.y)
				if not main.player.controls_enabled:
					break
			Input.action_release("move_forward")
			Input.action_release("jog")
			await _physics(400)
		check(lowest > -0.5, "%s: lowest point %.2f m" % [zone_id, lowest])
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	Engine.max_physics_steps_per_frame = 8


func _tap(action: String) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = action
		event.pressed = pressed
		Input.parse_input_event(event)
		await _physics(3)


## Real touches arrive in window pixels, so convert from HUD coordinates.
func _to_window(at: Vector2) -> Vector2:
	return get_viewport().get_final_transform() * at


func _touch(index: int, at: Vector2, pressed: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = index
	event.position = _to_window(at)
	event.pressed = pressed
	Input.parse_input_event(event)


func _drag(index: int, at: Vector2, relative: Vector2) -> void:
	var event := InputEventScreenDrag.new()
	event.index = index
	event.position = _to_window(at)
	event.relative = _to_window(relative) - _to_window(Vector2.ZERO)
	Input.parse_input_event(event)


func _test_touch() -> void:
	print("Touch: walk with one finger while looking with another")
	await _go("square", "default")
	var controls: TouchControls = main.hud.touch_controls
	var start: Vector3 = main.player.global_position
	var yaw: float = main.camera_rig.yaw
	print("        window %s, HUD %s" % [get_window().size, controls.size])
	_touch(0, Vector2(200, 500), true)
	await _physics(3)
	check(controls.visible, "first touch shows the controls")
	_drag(0, Vector2(200, 410), Vector2(0, -90))
	await _physics(60)
	var walked: float = start.z - main.player.global_position.z
	check(walked > Player.WALK_SPEED * 0.6, "joystick walks north %.1f m" % walked)
	var strides := {}
	for i in 60:
		await get_tree().process_frame
		await get_tree().physics_frame
		strides[int(main.player._body._time * 10.0)] = true
	check(strides.size() >= 5, "the legs move while walking: %d different poses" % strides.size())
	_touch(1, Vector2(900, 300), true)
	_drag(1, Vector2(800, 300), Vector2(-100, 0))
	await _physics(3)
	check(absf(main.camera_rig.yaw - yaw) > 0.3, "second finger turns the camera")
	_touch(2, controls.button_position("jog"), true)
	_touch(2, controls.button_position("jog"), false)
	await _physics(30)
	var speed: float = Vector2(main.player.velocity.x, main.player.velocity.z).length()
	check(speed > Player.JOG_SPEED * 0.92, "jog button while walking: %.1f m/s" % speed)
	_touch(0, Vector2.ZERO, false)
	_touch(1, Vector2.ZERO, false)
	await _physics(40)
	check(main.player.velocity.length() < 0.1, "lifting the finger stops the player")
	_touch(3, controls.button_position("map"), true)
	_touch(3, controls.button_position("map"), false)
	await _physics(4)
	check(main.hud.is_panel_open(), "map button opens the map")
	main.hud.close_panel()
	main.player.teleport(Vector3(40.6, 0.2, -57.5), 0.0)
	await _physics(20)
	check(controls.prompt != "", "standing at the restaurant door shows Enter")
	_touch(4, controls.prompt_rect().get_center(), true)
	_touch(4, controls.prompt_rect().get_center(), false)
	await get_tree().create_timer(2.0).timeout
	check(main.current_zone.zone_id == "restaurant", "tapping Enter goes into the restaurant")


func _test_panels() -> void:
	print("Panels")
	await _tap("phone")
	check(main.hud.is_panel_open() and not main.player.controls_enabled, "phone opens and stops the player")
	await _tap("map")
	check(main.hud.panel_title.text == "Map", "M switches to the map")
	await _tap("ui_cancel")
	check(not main.hud.is_panel_open() and main.player.controls_enabled, "Esc closes it")
	await _tap("ui_cancel")
	check(main.hud.is_panel_open() and main.hud.quit_button.visible, "Esc opens the menu with Quit")
	main.hud.close_button.pressed.emit()
	check(not main.hud.is_panel_open() and main.player.controls_enabled, "Resume continues the game")


## A real touch, which Godot passes on to buttons as a mouse click.
func _finger_tap(button: Button) -> void:
	await get_tree().process_frame      # Let the page finish its layout.
	await get_tree().process_frame
	var at := button.get_global_rect().get_center()
	_touch(0, at, true)
	await _physics(3)
	_touch(0, at, false)
	await _physics(3)


## Waits for a button carrying this mark, then presses it.
func _press(mark: String, value: Variant) -> bool:
	for i in LONGEST_WAIT:
		for button: Button in main.hud.talk.choices:
			if button.has_meta(mark) and button.get_meta(mark) == value:
				var screen := get_viewport().get_visible_rect()
				if not screen.encloses(button.get_global_rect()):
					check(false, "button %s %s fits on the screen: %s in %s" % [mark, value, button.get_global_rect(), screen])
				await _finger_tap(button)
				return true
		await get_tree().physics_frame
	check(false, "found the button %s %s" % [mark, value])
	return false


## Presses the only button on screen, such as Continue.
func _continue() -> void:
	for i in LONGEST_WAIT:
		var choices: Array[Button] = main.hud.talk.choices
		if choices.size() == 1:
			await _finger_tap(choices[0])
			return
		await get_tree().physics_frame
	check(false, "found the Continue button")


func _test_restaurant() -> void:
	print("Restaurant conversation")
	Save.stamps.clear()
	await _go("restaurant", "default")
	main.player.teleport(Vector3(0.6, 0.05, 1.7), 0.0)
	await _physics(10)
	check(main.hud.touch_controls.prompt == "Talk", "the waitress offers to talk")
	await _tap("interact")
	check(main.hud.talking and not main.player.controls_enabled, "talking stops the player")
	await _continue()
	# Which wrong answers are offered is random, so take whichever comes first.
	await _press("line", (await _offered()).filter(func(id: String) -> bool: return id != "p2")[0])
	await _continue()
	check(main.hud.talk._done.is_empty(), "a wrong answer gets 'Bebakhshid?' and another try")
	await _press("line", "p2")
	await _continue()
	check(main.player.pose == "sit", "the player sits down")
	await _press("line", "p3")
	await _continue()
	await _press("line", "p5")
	await _continue()
	await _press("item", "ghorme")
	await _press("item", "chay")
	await _press("line", "say")
	await _continue()
	await _continue()
	await _press("line", "p9")
	await _continue()
	await _continue()
	await _press("line", "p11")
	await _continue()
	await _press("note", 5)
	await _press("note", 2)
	await _press("note", 2)
	await _press("line", "pay")
	await _physics(4)
	check(main.hud.talk._done.size() == 4, "all four goals are done")
	check(Save.stamps.has("restaurant"), "the passport is stamped")
	await _continue()
	for i in 200:
		await get_tree().physics_frame
		if main.player.controls_enabled:
			break
	check(main.player.controls_enabled and not main.hud.talking and main.player.pose == "", "the player can walk again")
	main.player.teleport(Vector3(0.6, 0.05, 1.7), 0.0)
	await _physics(10)
	await _tap("interact")
	await _physics(4)
	main.hud.talk.leave()
	await _physics(60)
	check(main.player.controls_enabled and not main.hud.talking, "Leave ends the conversation early")


## The ids of the lines on offer, once a page of choices is showing.
func _offered() -> Array:
	for i in LONGEST_WAIT:
		var ids := []
		for button: Button in main.hud.talk.choices:
			if button.has_meta("line"):
				ids.append(button.get_meta("line"))
		if ids.size() > 1:
			return ids
		await get_tree().physics_frame
	return []


## Picks every wrong answer at every question, one after the other.
func _test_wrong_answers() -> void:
	print("Wrong answers in the restaurant")
	Save.stamps.clear()
	await _go("restaurant", "default")
	main.player.teleport(Vector3(0.6, 0.05, 1.7), 0.0)
	await _physics(10)
	await _tap("interact")
	await _continue()
	# [the question, its fitting answers, the one to go on with]
	for question: Array in [["the greeting", ["p2"], "p2"], ["after the menu", ["p3", "p7"], "p3"], ["the recommendation", ["p5", "p7"], "p5"],
			["the meal", ["p9"], "p9"], ["the taarof", ["p11"], "p11"]]:
		var first := await _offered()
		first.sort()
		var goals: int = main.hud.talk._done.size()
		var tried := []
		for id: String in first:
			if question[1].has(id):
				continue
			await _press("line", id)
			# The reply comes once the player's own line has been spoken.
			for i in 300:
				if main.hud.talk.choices.size() == 1:
					break
				await get_tree().physics_frame
			await _physics(3)
			var heard: bool = main.hud.talk._box.get_child_count() > 1 and main.hud.talk._box.get_child(1).text == GameData.phrases.sorry.colloquial
			check(heard, "%s: %s gets 'Bebakhshid?'" % [question[0], id])
			await _continue()
			tried.append(id)
			var now := await _offered()
			now.sort()
			check(now == first, "%s: the same choices come back: %s" % [question[0], now])
			for button: Button in main.hud.talk.choices:
				check(button.disabled == tried.has(button.get_meta("line")), "%s: %s is %s" % [question[0], button.get_meta("line"), "crossed out" if button.disabled else "open"])
		await _press("line", tried[0])
		check(main.hud.talk.choices.size() > 1, "%s: tapping a crossed-out line does nothing" % question[0])
		check(tried.size() > 0 and main.hud.talk._done.size() == goals, "%s: %d wrong answers finish no goal" % [question[0], tried.size()])
		await _press("line", question[2])
		if question[2] == "p2":
			await _continue()
		elif question[2] == "p3":
			await _continue()
		elif question[2] == "p5":
			await _continue()
			await _press("item", "kubide")
			check(main.hud.talk.choices.all(func(b: Button) -> bool: return not b.has_meta("line")), "a dish without a drink cannot be ordered")
			await _press("item", "dugh")
			await _press("line", "say")
			await _continue()
			await _continue()
		elif question[2] == "p9":
			await _continue()
			await _continue()
	await _continue()
	await _press("note", 10)
	await _press("note", 10)
	check(main.hud.talk.choices.all(func(b: Button) -> bool: return not b.has_meta("line")), "paying too much is not accepted")
	main.hud.talk.leave()
	await _physics(90)
	check(not Save.stamps.has("restaurant") and main.player.controls_enabled and main.player.pose == "", "leaving before paying gives no stamp and frees the player")
