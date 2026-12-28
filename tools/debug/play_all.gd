extends Node
## Plays every conversation from start to finish with simulated taps, giving
## every wrong answer before the right one. Add a folder to photograph each page:
##   godot --headless res://tools/debug/play_all.tscn
##   godot res://tools/debug/play_all.tscn -- <folder> [scenario ...]

var main: Node3D
var talk: TalkScreen
var folder := ""
var failures := 0
var _shots := {}
var _picked_kinds := []
var _said := []
var _rude := false
var _ride := "taxi.stop"           # What to press in the taxi; "" waits for the end


func _ready() -> void:
	Save.use_test_file()
	seed(3)
	var wanted := Array(OS.get_cmdline_user_args())
	if wanted:
		folder = wanted.pop_front()
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	talk = main.hud.talk
	main.hud.set_process(false)      # Or switching to another window opens the menu.
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	await _wait_for_zone("square")
	for id: String in GameData.scenarios:
		if wanted.is_empty() or wanted.has(id):
			if id == "rugs":
				_rude = true
				await _play(id)
				_rude = false
			await _play(id)
	if wanted.is_empty() or wanted.has("taxi"):
		await _check_taxi()
	if wanted.is_empty() or wanted.has("ticket_atashgah"):
		await _check_hill()
	await _check_song()
	await _check_music()
	await _check_signs()
	await _check_map_and_phone()
	print("PLAY ALL: ", "PASSED" if failures == 0 else "%d FAILED" % failures)
	get_tree().quit(1 if failures else 0)


func check(ok: bool, what: String) -> void:
	print("  ok    " if ok else "  FAIL  ", what)
	if not ok:
		failures += 1


func _play(id: String) -> void:
	print(id)
	var zone := "square"
	for zone_id: String in GameData.world.zones:
		if MapView.scenarios_of(zone_id).has(id):
			zone = zone_id
	if main.current_zone.zone_id != zone:
		main.travel(zone, GameData.world.zones[zone].spawns.keys()[0])
		await _wait_for_zone(zone)
	var talker := _talker(id)
	# Walk up to them for real, so the prompt and the reach are tested too.
	var spot := talker.global_position + _approach(id, talker)
	spot.y = 0.05
	main.player.teleport(spot, 0.0)
	for i in 30:
		await get_tree().physics_frame
	check(main.hud.touch_controls.prompt == GameData.text("prompt.talk"), "%s: standing nearby offers Talk" % id)
	await _shot(id + "_0_before")
	_action("interact")
	for i in 20:
		await get_tree().physics_frame
	check(main.hud.talking, "%s: the conversation starts" % id)
	var scenario: Dictionary = GameData.scenarios[id]
	var wrong := 0
	_picked_kinds.clear()
	var goals_seen := 0
	var page := 0
	var last := ""
	for step in 6000:
		if not main.hud.talking:
			break
		if talk.choices.is_empty():
			await get_tree().process_frame
			continue
		for i in 3:
			await get_tree().process_frame
		if talk.choices.is_empty():
			continue
		goals_seen = maxi(goals_seen, talk._done.size())
		var kind := _page_kind()
		if kind != last:
			page += 1
			await _shot("%s_%d_%s" % [id, page, kind])
		last = kind
		var button := _next_button(scenario)
		if button == null:
			check(false, "%s: something to press on the %s page" % [id, kind])
			break
		if button.has_meta("line") and not _fits(button.get_meta("line")):
			wrong += 1
		await _tap(button)
	if _rude:
		check(not Save.stamps.has(id) and goals_seen == 1, "%s: rude offers end politely, without a stamp" % id)
		for i in 90:
			await get_tree().physics_frame
		check(main.player.controls_enabled, "%s: and the player can try again" % id)
		return
	check(goals_seen == scenario.goals.size(), "%s: all %d goals ticked (%d)" % [id, scenario.goals.size(), goals_seen])
	check(Save.stamps.has(id), "%s: stamped, after %d wrong answers" % [id, wrong])
	for i in 60:
		await get_tree().physics_frame
	check(main.player.controls_enabled and main.player.pose == "", "%s: the player is free again" % id)
	var before: Vector3 = main.player.global_position
	Input.action_press("move_back")
	for i in 40:
		await get_tree().physics_frame
	Input.action_release("move_back")
	check(before.distance_to(main.player.global_position) > 0.4, "%s: and can walk away" % id)
	check(absf(main.player.global_position.y) < 0.6, "%s: standing on the ground" % id)
	await _shot(id + "_z_after")


## Back to the square without pressing anything; to the hill from the bazaar by
## skipping; and getting out halfway, which returns the player to the stand.
func _check_taxi() -> void:
	for trip: Array in [["atashgah", "square", "square", ""], ["bazaar", "atashgah", "atashgah", "taxi.skip"], ["atashgah", "square", "atashgah", "leave"]]:
		var what := "taxi: %s to %s, %s" % [trip[0], trip[1], trip[3] if trip[3] else "the whole way"]
		Save.stamps.clear()
		main.travel(trip[0], GameData.world.zones[trip[0]].spawns.keys()[0])
		await _wait_for_zone(trip[0])
		var talker := _talker("taxi")
		main.player.teleport(talker.global_position + _approach("taxi", talker) + Vector3.UP * 0.05, 0.0)
		for i in 30:
			await get_tree().physics_frame
		await _action("interact")
		var began := 0
		var photo := 0
		for step in 20000:
			await get_tree().process_frame
			if step > 60 and not main.hud.talking:
				break
			if talk.choices.is_empty():
				continue
			if not talk.choices[0].has_meta("ride"):
				if talk.choices[0].has_meta("item") and not talk.choices[-1].has_meta("line"):
					await _tap(talk.choices.filter(func(b: Button) -> bool: return b.get_meta("item") == trip[1])[0])
				else:
					_picked_kinds.clear()
					await _tap(_right_button())
				continue
			if began == 0:
				began = Time.get_ticks_msec()
			if trip[3] == "leave":
				talk.leave()
			elif trip[3]:
				await _tap(talk.choices[1])
			elif folder and Time.get_ticks_msec() - began > photo * 3500:
				photo += 1
				await _shot("taxi_ride_%d" % photo)
		if trip[3] == "":
			print("        the whole ride took %.1f seconds" % ((Time.get_ticks_msec() - began) / 1000.0))
		for i in 40:
			await get_tree().physics_frame
		check(main.current_zone.zone_id == trip[2] and main.player.controls_enabled and main.player.model.visible, "%s, ends in %s" % [what, main.current_zone.zone_id])
		check(Save.stamps.has("taxi") == (trip[3] != "leave"), "%s: %s" % [what, "no stamp" if trip[3] == "leave" else "stamped"])


## The whole song in a few seconds, by jumping from line to line.
func _check_song() -> void:
	Save.stamps.clear()
	main.travel("concert", GameData.world.zones.concert.spawns.keys()[0])
	await _wait_for_zone("concert")
	var talker := _talker("song")
	main.player.teleport(talker.global_position + _approach("song", talker) + Vector3.UP * 0.05, 0.0)
	for i in 30:
		await get_tree().physics_frame
	await _action("interact")
	for i in 900:
		await get_tree().process_frame
		if talk.choices and talk.choices[0].has_meta("song"):
			break
		if talk.choices:
			await _tap(talk.choices[-1])
	var step: Dictionary = GameData.scenarios.song.steps.song
	var lines := {}
	for line: Dictionary in GameData.scenarios.song.lines:
		lines[line.id] = line.colloquial
	check(absf(Sound._background.stream.get_length() - 180.0) < 0.5, "song: lasts %.0f seconds" % Sound._background.stream.get_length())
	var right := 0
	for i: int in step.order.size():
		Sound._background.seek(step.first_line_at + i * step.seconds_per_line + 0.6)
		for k in 20:
			await get_tree().process_frame
		if talk._box.get_child(1).text == lines[step.order[i]]:
			right += 1
		if i in [0, 6, 9, 12]:
			await _shot("song_line_%d" % i)
	check(right == step.order.size(), "song: %d of %d lines appear on time" % [right, step.order.size()])
	Sound._background.seek(179.5)
	for i in 240:
		await get_tree().process_frame
		if talk.choices and not talk.choices[0].has_meta("song"):
			break
	check(talk.choices.size() == 1 and not talk.choices[0].has_meta("song"), "song: then come the words")
	check(Sound._background.stream.resource_path.ends_with("evening_in_the_courtyard.wav"), "song: and the usual music returns")
	talk.leave()
	for i in 120:
		await get_tree().physics_frame
	check(main.player.controls_enabled and not Save.stamps.has("song"), "song: leaving gives no stamp")


func _check_music() -> void:
	main.travel("concert", GameData.world.zones.concert.spawns.keys()[0])
	await _wait_for_zone("concert")
	var wanted: String = GameData.load_json("res://audio/music/manifest.json").tracks[0].file
	var playing: AudioStream = Sound._background.stream
	check(playing != null and playing.resource_path == "res://" + wanted and Sound._background.playing, "music: the concert plays %s" % wanted)
	check(playing is not AudioStreamWAV or playing.loop_mode == AudioStreamWAV.LOOP_FORWARD, "music: and it repeats")


## Looks at every sign in every zone and collects all the words.
func _check_signs() -> void:
	Save.words.clear()
	for zone: String in GameData.world.zones:
		main.travel(zone, GameData.world.zones[zone].spawns.keys()[0])
		await _wait_for_zone(zone)
		main.camera_rig.set_process(false)
		for board: Node3D in get_tree().get_nodes_in_group("signs"):
			var id: String = board.get_meta("sign")
			if Save.words.has(id):
				continue
			var eye: Vector3 = board.global_position + board.global_basis.z * minf(6.0, board.get_meta("range") * 0.4)
			eye.y = maxf(1.7, board.global_position.y - 2.5)
			main.camera_rig.camera.global_transform = Transform3D(Basis.looking_at(board.global_position - eye), eye)
			for i in 60:
				await get_tree().physics_frame
			check(main.hud.signs.shown == id, "sign: looking at %s in %s explains it" % [id, zone])
			var card: Rect2 = main.hud.signs.get_global_rect()
			if absf(card.get_center().x - get_viewport().get_visible_rect().size.x / 2.0) > 2.0 or card.position.y < 0.0:
				check(false, "sign: the card for %s is in the middle: %s" % [id, card])
			if id in ["bazaar", "tickets"]:
				await _shot("sign_" + id)
		main.camera_rig.set_process(true)
	check(Save.words.size() == GameData.signs.size(), "signs: all words collected, %d of %d" % [Save.words.size(), GameData.signs.size()])


## Jogs up the winding path to the ruins, through an arch, and reads the board.
func _check_hill() -> void:
	main.travel("atashgah", "default")
	await _wait_for_zone("atashgah")
	Input.action_press("jog")
	Input.action_press("move_forward")
	var top := Vector3.UP * Hill.HEIGHT
	var route: Array[Vector3] = [Vector3(0, 0, 66)]
	for i in 61:
		route.append(Hill.path_point(i / 60.0))
	var began := Engine.get_physics_frames()
	for goal: Vector3 in route + [top + Vector3(6, 0, 0), top, top + Vector3(0, 0, 6), top + Vector3(3.0, 0, 7.2)] as Array[Vector3]:
		for step in 400:
			var way: Vector3 = (goal - main.player.global_position).slide(Vector3.UP)
			if way.length() < 0.6:
				break
			main.camera_rig.yaw = atan2(-way.x, -way.z)
			await get_tree().physics_frame
	Input.action_release("move_forward")
	Input.action_release("jog")
	check(main.player.global_position.distance_to(top + Vector3(3.0, 0, 7.2)) < 1.0, "hill: jogged up the path and through the ruins in %.0f seconds" % ((Engine.get_physics_frames() - began) / 60.0))
	main.camera_rig.snap(0.2)
	await _shot("hill_top")
	await _action("interact")
	for i in 10:
		await get_tree().process_frame
	check(main.hud.is_panel_open() and main.hud.panel_title.text == GameData.text("info.atashgah.title"), "hill: the history card opens")
	check(get_viewport().get_visible_rect().encloses(main.hud.panel.get_global_rect()), "hill: and fits on the screen: %s" % main.hud.panel.get_global_rect())
	await _shot("hill_card")
	main.hud.close_panel()


func _right_button() -> Button:
	if talk.choices[0].has_meta("note") or talk.choices[0].has_meta("item"):
		return talk.choices[-1] if talk.choices[-1].has_meta("line") else _note_that_fits()
	for button in talk.choices:
		if not button.disabled and (not button.has_meta("line") or _fits(button.get_meta("line"))):
			return button
	return null


func _page_kind() -> String:
	var button := talk.choices[0]
	if button.has_meta("step"):
		return "haggle"
	if button.has_meta("ride"):
		return "ride"
	if button.has_meta("act"):
		return "act"
	if button.has_meta("song"):
		return "song"
	if button.has_meta("meaning"):
		return "quiz_again" if talk.choices.any(func(b: Button) -> bool: return b.disabled) else "quiz"
	if button.has_meta("item"):
		return "pick" + ("ed" if talk.choices[-1].has_meta("line") else "")
	if button.has_meta("note"):
		return "pay" + ("_exact" if talk.choices[-1].has_meta("line") else "")
	if button.has_meta("line"):
		return "choose_again" if talk.choices.any(func(b: Button) -> bool: return b.disabled) else "choose"
	return "page_%d" % talk._box.get_child_count() + talk._box.get_child(0).get_class().left(1) + str(hash(talk._box.get_child(0).get("text")) % 997)


func _next_button(scenario: Dictionary) -> Button:
	var first := talk.choices[0]
	if first.has_meta("step"):
		return _haggle_button()
	if first.has_meta("ride"):
		return talk.choices.filter(func(b: Button) -> bool: return b.get_meta("ride") == _ride)[0]
	if first.has_meta("item"):
		if talk.choices[-1].has_meta("line"):
			return talk.choices[-1]
		for item: Dictionary in scenario.menu:
			var offered := talk.choices.filter(func(b: Button) -> bool: return b.get_meta("item", "") == item.id)
			if not _picked_kinds.has(item.kind) and offered:
				_picked_kinds.append(item.kind)
				return offered[0]
		return null
	if first.has_meta("note"):
		if talk.choices[-1].has_meta("line"):
			return talk.choices[-1]
		return _note_that_fits()
	for button in talk.choices:          # The song quiz: wrong meanings first
		if button.has_meta("meaning") and not button.disabled and not button.get_meta("meaning"):
			return button
	for button in talk.choices:
		if button.has_meta("line") and not button.disabled and not _fits(button.get_meta("line")):
			return button
	for button in talk.choices:
		if not button.disabled:
			return button
	return null


## Haggles rudely the first time (always offering 1 million) and well the second.
func _haggle_button() -> Button:
	var by_meta := func(key: String, value: Variant) -> Button:
		for button in talk.choices:
			if button.has_meta(key) and button.get_meta(key) == value and not button.disabled:
				return button
		return null
	var offer: Button = talk.choices[2]
	if _rude:
		return offer if offer.get_meta("offer") == 1 else by_meta.call("step", -1)
	for line: String in ["p5", "p8", "p7"]:
		if not _said.has(line):
			_said.append(line)
			return by_meta.call("line", line)
	return offer


## The largest note that still fits, reading the bill off the screen as a
## player would.
func _note_that_fits() -> Button:
	var labels := talk._box.get_children().filter(func(c: Node) -> bool: return c is Label)
	var due := _number(labels[1].text) - _number(labels[-1].text)
	var best: Button = null
	for button in talk.choices:
		if button.has_meta("note") and button.get_meta("note") <= due:
			best = button
	return best


func _number(words: String) -> int:
	var digits := ""
	for character in words:
		var code := character.unicode_at(0) - 0x06F0
		if code >= 0 and code <= 9:
			digits += str(code)
	return digits.to_int()


## Does this line answer the question on screen?
func _fits(id: String) -> bool:
	var step: Dictionary = TemplatedDialogueProvider.latest._step
	return step.kind != "choose" or step.right.any(func(option: Dictionary) -> bool: return option.line == id)


func _approach(id: String, talker: Talker) -> Vector3:
	match id:
		"carriage":
			return talker.global_basis * Vector3(-2.0, 0, 0)
		"cafe", "gaz", "hotel", "ticket_atashgah", "ticket_concert":
			return Vector3(0.2, 0, 2.3)
		"concert":
			return Vector3(-1.5, 0, 0)
		"shake":
			return Vector3(0, 0, 2.5)
	return -talker.global_basis.z * 1.5


func _talker(id: String) -> Talker:
	for node in main.current_zone.find_children("*", "Area3D", true, false):
		if node is Talker and node.scenario_id == id:
			return node
	return null


func _tap(button: Button) -> void:
	var at: Vector2 = get_viewport().get_final_transform() * button.get_global_rect().get_center()
	var screen := get_viewport().get_visible_rect()
	if not screen.encloses(button.get_global_rect()):
		check(false, "a button fits on the screen: %s" % button.get_global_rect())
	for pressed: bool in [true, false]:
		var touch := InputEventScreenTouch.new()
		touch.position = at
		touch.pressed = pressed
		Input.parse_input_event(touch)
		for i in 3:
			await get_tree().physics_frame


func _action(id: String) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = id
		event.pressed = pressed
		Input.parse_input_event(event)
		await get_tree().physics_frame


func _check_map_and_phone() -> void:
	if main.current_zone.zone_id != "square":
		main.travel("square", "default")
		await _wait_for_zone("square")
	_check_haggling()
	for which: String in ["map", "phone"]:
		await _action(which)
		for i in 10:
			await get_tree().process_frame
		check(get_viewport().get_visible_rect().encloses(main.hud.panel.get_global_rect()), "the %s fits on the screen: %s" % [which, main.hud.panel.get_global_rect()])
		await _shot("panel_" + which)
		if which == "phone":
			main.hud._phone_page._show_words()
			for i in 5:
				await get_tree().process_frame
			main.hud.panel.reset_size()
			await get_tree().process_frame
			check(get_viewport().get_visible_rect().encloses(main.hud.panel.get_global_rect()), "the word list fits on the screen: %s" % main.hud.panel.get_global_rect())
			await _shot("words")
			main.hud._phone_page.refresh()
			await _check_numbers()
		await _action(which)


## Thousands of random haggles, to be sure every one ends and is priced sensibly.
func _check_haggling() -> void:
	var ends := {"great": 0, "fair": 0, "over": 0, "lost": 0}
	var longest := 0
	for game in 4000:
		var fair := randi_range(4, 8)
		var deal := Haggle.new(fair)
		var result := ""
		for turn in 200:
			longest = maxi(longest, turn)
			if randf() < 0.4:
				deal.hear(["p5", "p7", "p8"].pick_random())
			else:
				var amount := randi_range(1, deal.asking)
				if deal.offer(amount):
					result = deal.quality(amount)
			if deal.patience <= 0 and result == "":
				result = "lost"
			if result:
				break
		if result == "":
			check(false, "a haggle that never ends")
			return
		ends[result] += 1
	check(ends.values().min() > 0 and longest < 100, "4000 random haggles all end: %s, longest %d turns" % [ends, longest])


func _check_numbers() -> void:
	main.hud._phone_page._practise_numbers()
	var page: NumbersPage = main.hud._phone_page.get_node("Numbers")
	var solved := 0
	for round in 25:
		for option: int in page._options.duplicate():
			if option != page._number and round % 5 == 0:
				page._pick(option)
		if round == 0:
			await _shot("numbers")
		check(page._options.size() == 4 and page._options.has(page._number), "four choices, one of them right") if round == 0 else null
		page._pick(page._number)
		solved += 1 if page._solved else 0
		page.ask()
	check(solved == 25 and page._streak == 4, "25 number questions solved, a mistake resets the streak (%d)" % page._streak)
	await get_tree().process_frame
	check(get_viewport().get_visible_rect().encloses(main.hud.panel.get_global_rect()), "the numbers page fits on the screen")


func _wait_for_zone(id: String) -> void:
	for i in 900:
		await get_tree().physics_frame
		if main.current_zone and main.current_zone.zone_id == id and main.player.controls_enabled:
			return
	check(false, "arrived in " + id)


func _shot(title: String) -> void:
	if folder == "" or _shots.has(title):
		return
	_shots[title] = true
	await get_tree().create_timer(0.7).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(folder.path_join("play_%s.png" % title))
