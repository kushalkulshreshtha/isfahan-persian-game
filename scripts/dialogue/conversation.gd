class_name Conversation
extends RefCounted
## Plays one scenario from start to finish: asks the provider for the next turn,
## shows it on screen, moves people and the camera, and awards the stamp.

var _main: Node3D
var _talker: Talker
var _scenario: Dictionary
var _screen: TalkScreen
var _served: Node3D
var _moved := false              # The player was put somewhere, so fade on the way back
var _price := 0
var _picked: Array = []
var _carriage: Carriage
var _drove := false              # A taxi took the player to another zone


func run(talker: Talker, main: Node3D) -> void:
	_main = main
	_talker = talker
	_scenario = GameData.scenarios[talker.scenario_id]
	_screen = main.hud.talk
	var player: Player = main.player
	player.controls_enabled = false
	player.velocity = Vector3.ZERO
	player.clear_interactables()
	main.hud.set_talking(true)
	_face_each_other()
	_screen.open(_scenario)

	var provider: DialogueProvider = TemplatedDialogueProvider.new()
	provider.begin(_scenario)
	var answer: Variant = null
	var finished := false
	while not _screen.has_left:
		var turn: Dictionary = await provider.next_turn(answer)
		if turn.get("goal_done", ""):
			_screen.finish_goal(turn.goal_done)
		if turn.kind == "end":
			finished = true
			break
		if turn.kind == "stop":
			break                    # No stamp this time.
		answer = await _show(turn)
	if finished:
		if _carriage:
			await _main.hud.fade_in()
		Save.add_stamp(_scenario.id)
		Sound.effect("stamp")
		await _screen.show_stamp(_scenario)
	await _tidy_up()


## Shows one turn and returns the player's answer, if the turn asks for one.
func _show(turn: Dictionary) -> Variant:
	match turn.kind:
		"say":
			await _say(turn.line, turn.get("move", "talk"))
		"sorry":
			var line: Dictionary = GameData.phrases.sorry.duplicate()
			line.audio_id = line.audio_id.replace("{speaker}", _speaker())
			Sound.effect("sorry", -6.0)
			await _say(line)
		"choose":
			return await _screen.choose(turn.options, turn.get("tried", []))
		"act":
			return await _screen.act(turn.options)
		"menu":
			await _screen.read_menu(_scenario.menu)
		"order":
			var items: Array = _scenario.menu.filter(func(item: Dictionary) -> bool: return turn.pick.has(item.kind) and item.get("zone", "") != _main.current_zone.zone_id)
			var picked: Variant = await _screen.order(items, turn.line, turn.pick, turn.title)
			if picked:
				_picked = picked
				_price = 0
				for item: Dictionary in picked:
					_price += int(GameData.prices[item.price]) if item.has("price") else 0
				return picked.map(func(item: Dictionary) -> String: return item.id)
		"stage":
			await _stage(turn)
		"note":
			await _screen.note(turn.text)
		"price":
			if turn.has("price"):
				_price = int(GameData.prices[turn.price])
			await _say(Persian.price_line(_price, _scenario.voices[_speaker()], _unit()))
		"pay":
			await _screen.pay(_price, _unit())
		"browse":
			var chosen: Variant = await _screen.browse(_scenario.menu)
			if chosen:
				_picked = [chosen]
		"haggle":
			return await _haggle()
		"marker":
			Save.marker = _picked[0].marker
			await _screen.note(turn.text)
		"photo":
			await _take_photo()
		"ride":
			await _ride()
		"song":
			await _song(turn)
		"song_lines":
			await _screen.song_lines(_scenario.lines)
		"song_quiz":
			await _screen.song_quiz(_scenario.lines, int(turn.questions))
		"taxi":
			await _drive(turn.line)
	return null


func _say(line: Dictionary, move := "talk") -> void:
	_talker.person.play("sit_talk" if _talker.person.move.begins_with("sit") else move)
	await _screen.say(line, _scenario.speakers[_speaker()])
	_talker.rest()


func _unit() -> String:
	return _scenario.get("unit", "price")


## Back and forth until there is a deal (true) or the seller has had enough
## (false). The rules are in scripts/systems/haggle.gd.
func _haggle() -> Variant:
	var deal := Haggle.new(int(GameData.prices[_picked[0].price]))
	var lines := {}
	for line: Dictionary in _scenario.lines:
		lines[line.id] = line
	while deal.patience > 0:
		await _say(Persian.price_line(deal.asking, _scenario.voices[_speaker()], _unit()))
		if _screen.has_left:
			return null
		var move: Variant = await _screen.haggle(deal, [lines.p5, lines.p8, lines.p7], _unit())
		if move == null:
			return null
		if move is String:
			if deal.hear(move):
				await _say(lines.v6)
		elif deal.offer(move):
			_price = move
			Save.add_deal(_scenario.id, deal.quality(move))
			return true
		if _screen.has_left:
			return null
	return false


func _speaker() -> String:
	for id: String in _scenario.speakers:
		if id != "player":
			return id
	return ""


func _face_each_other() -> void:
	var player: Player = _main.player
	var here := player.global_position
	var there := _talker.global_position
	_talker.face(here)
	var ahead := (there - here).slide(Vector3.UP).normalized()
	player.model.rotation.y = atan2(-ahead.x, -ahead.z)
	# Over the player's shoulder.
	var right := ahead.cross(Vector3.UP)
	_main.camera_rig.hold(here - ahead * 1.3 + right * 0.75 + Vector3.UP * 1.65, there + Vector3.UP * 1.3, 0.55)


## Moves people behind a short fade, for example to sit down at a table.
func _stage(turn: Dictionary) -> void:
	_screen.hide_text()
	await _main.hud.fade_out()
	if turn.has("player"):
		_moved = true
		_main.player.teleport(GameData.to_vector3(turn.player.position), deg_to_rad(turn.player.yaw))
		_main.player.pose = turn.player.get("move", "")
	if turn.has("npc"):
		_talker.position = GameData.to_vector3(turn.npc.position)
		_talker.rotation_degrees.y = turn.npc.yaw
	if turn.has("camera"):
		_main.camera_rig.hold(GameData.to_vector3(turn.camera.position), GameData.to_vector3(turn.camera.look_at), 0.75)
	if turn.has("serve_at"):
		_served = Node3D.new()
		_talker.get_parent().add_child(_served)
		_served.position = GameData.to_vector3(turn.serve_at)
		for k in _picked.size():
			Assets.place(_served, _picked[k].prop, Vector3(0.24, 0, -0.18) * k)
	await _main.hud.fade_in()
	if turn.has("npc"):
		_talker.person.play(turn.npc.move)
	if turn.has("caption"):
		await _screen.note(turn.caption)


## Poses the player at the landmark, saves a picture and shows it.
func _take_photo() -> void:
	var spot: Dictionary = _talker.photo
	_screen.hide_text()
	await _main.hud.fade_out()
	_moved = true
	_main.player.teleport(GameData.to_vector3(spot.player), deg_to_rad(spot.yaw))
	_talker.person.hide()            # They are holding the camera.
	_main.camera_rig.hold(GameData.to_vector3(spot.camera), GameData.to_vector3(spot.look_at))
	await _main.hud.fade_in()
	await _main.get_tree().create_timer(0.6).timeout
	var photo: Texture2D = null
	if not _screen.has_left and DisplayServer.get_name() != "headless":
		_main.hud.hide()
		await RenderingServer.frame_post_draw
		photo = Save.add_photo(spot.id, _main.get_viewport().get_texture().get_image())
		_main.hud.show()
	_main.hud.flash()
	Sound.effect("stamp", -8.0)
	if not _screen.has_left:
		await _screen.show_photo(photo)


## A lap of the square. The camera keeps the carriage between itself and the
## landmark coming up next.
func _ride() -> void:
	_carriage = _talker.get_parent()
	_moved = true
	_screen.hide_text()
	await _main.hud.fade_out()
	_carriage.board()
	_main.player.pose = "sit"
	var stops: Array = _scenario.ride.duplicate()
	stops.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _carriage.ahead(a.at) < _carriage.ahead(b.at))
	var away := Vector3.ZERO
	var skipped := [false]
	for i in stops.size():
		var landmark := Vector3(stops[i].landmark[0], 0, stops[i].landmark[1])
		if i == 0 or skipped[0]:
			_carriage.skip(_carriage.ahead(stops[i].at) - 32.0)
			away = Vector3.ZERO
		var goal: float = _carriage.travelled + _carriage.ahead(stops[i].at) + 9.0
		skipped[0] = false
		_screen.ride_card(stops[i], i == stops.size() - 1, func() -> void: skipped[0] = true)
		var first := away == Vector3.ZERO
		while _carriage.travelled < goal and not skipped[0] and not _screen.has_left:
			var place: Transform3D = _carriage.get_global_transform_interpolated()
			_main.player.global_position = _carriage.seat()
			_main.player.model.rotation.y = _carriage.rotation.y
			var wanted := (place.origin - landmark).slide(Vector3.UP).normalized()
			away = wanted if away == Vector3.ZERO else away.lerp(wanted, 1.0 - exp(-1.5 * _main.get_process_delta_time())).normalized()
			_main.camera_rig.hold(place.origin + away * 8.0 + Vector3.UP * 3.0, place.origin - away * 4.0 + Vector3.UP * 2.6, 1.5)
			if first:
				first = false
				await _main.hud.fade_in()
			await _main.get_tree().process_frame
		if _screen.has_left:
			return
		if skipped[0] or i == stops.size() - 1:
			await _main.hud.fade_out()


## Plays a song with its words. The camera moves on every four lines.
func _song(turn: Dictionary) -> void:
	var lines := {}
	for line: Dictionary in _scenario.lines:
		lines[line.id] = line
	var skipped := [false]
	var shown := -2
	Sound.song(turn.file)
	while not skipped[0] and not _screen.has_left:
		var now := Sound.song_time()
		if now < 0.0:
			break
		var at := mini(int(floorf((now - turn.first_line_at) / turn.seconds_per_line)), turn.order.size() - 1)
		if at != shown:
			shown = at
			var after: Dictionary = lines[turn.order[at + 1]] if at + 1 < turn.order.size() else {}
			_screen.song_card(lines[turn.order[at]] if at >= 0 else {}, after, _scenario.speakers, func() -> void: skipped[0] = true)
			if at >= 0 and at % 4 == 0:
				var shot: Dictionary = turn.shots[(at / 4) % turn.shots.size()]
				_main.camera_rig.hold(GameData.to_vector3(shot.position), GameData.to_vector3(shot.look_at), 0.75)
		await _main.get_tree().process_frame
	# Back to the usual music.
	var place: Dictionary = GameData.world.zones[_main.current_zone.zone_id]
	Sound.music(place.get("music", ""), place.sound)


## The taxi ride: a street of its own (scripts/zones/drive.gd), then the zone the
## player asked for. A new destination is one more entry in the menu of
## data/scenarios/taxi.json, plus its zone.
func _drive(stop_line: Dictionary) -> void:
	var from: String = _main.current_zone.zone_id
	var place: Dictionary = _picked[0]
	_screen.hide_text()
	_drove = true                    # From here on the driver we spoke to is gone.
	Drive.view = place.view
	await _main.travel("drive", "default", func() -> void: _film(_main.current_zone))
	var street: Drive = _main.current_zone
	var skipped := [false]
	if not _screen.has_left:
		_screen.taxi_card(place, func() -> void:
			street.stopping = true
			_screen.taxi_stopping(stop_line),
			func() -> void: skipped[0] = true)
	while not street.arrived and not skipped[0] and not _screen.has_left:
		_film(street)
		await _main.get_tree().process_frame
	_screen.hide_text()
	if _screen.has_left:
		await _main.travel(from, "from_taxi" if from != "atashgah" else "default", _main.camera_rig.release)
	else:
		await _main.travel(place.zone, place.spawn, _main.camera_rig.release)


func _film(street: Drive) -> void:
	var shot := street.shot()
	_main.camera_rig.hold(shot[0], shot[1], shot[0].distance_to(street.taxi_at()) * 0.27)
	_main.player.model.visible = false       # Inside the car.


func _tidy_up() -> void:
	Sound.hush()
	_screen.close()
	if _drove:
		_main.hud.set_talking(false)
		_main.player.controls_enabled = true
		return
	if _moved:
		await _main.hud.fade_out()
	if _served:
		_served.queue_free()
	_talker.go_home()
	var player: Player = _main.player
	player.pose = ""
	var yaw: float = player.model.rotation.y
	if _carriage:
		player.teleport(_carriage.get_off(), yaw)
	elif _moved and _scenario.has("leave_at"):
		player.teleport(GameData.to_vector3(_scenario.leave_at), yaw)
	_main.camera_rig.release()
	_main.camera_rig.snap(yaw)
	_main.hud.set_talking(false)
	if _moved:
		await _main.hud.fade_in()
	player.controls_enabled = true
	# Leaving and re-entering their reach is not needed to talk again.
	if player.global_position.distance_to(_talker.global_position) < _talker.reach:
		player.add_interactable(_talker)
