class_name TalkScreen
extends Control
## Everything on screen during a conversation: the lines, the choices, the menu,
## the bill and the to-do list. The text sits on the right, the people on the left.
##
## Each function shows something and waits. Every way of answering ends in the
## `answered` signal, which `await` turns back into a value.

signal answered(value: Variant)

const WIDTH := 600.0
const INK := Color("#1b2440")
const CREAM := Color("#fbf4e4")
const GOLD := Color("#c98a26")
const NOTES := [1, 2, 5, 10]

var has_left := false
## The buttons the player can press now. Number keys pick them on a computer.
var choices: Array[Button] = []

var _scenario: Dictionary
var _done: Array[String] = []
var _redraw := Callable()      # Shows the current page again when a switch changes.
var _box := VBoxContainer.new()
var _scroll := ScrollContainer.new()
var _goals := VBoxContainer.new()
var _goal_panel := PanelContainer.new()


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	hide()

	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", _style(CREAM, 22, 18))
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.anchor_bottom = 1.0
	panel.offset_left = -WIDTH - 20
	panel.offset_right = -20
	panel.offset_top = 16
	panel.offset_bottom = -16
	add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	panel.add_child(column)

	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation", 8)
	column.add_child(bar)
	bar.add_child(_switch("talk.formal", "formal"))
	bar.add_child(_switch("talk.english", "english"))
	var gap := Control.new()
	gap.size_flags_horizontal = SIZE_EXPAND_FILL
	bar.add_child(gap)
	bar.add_child(_button(GameData.text("talk.leave"), leave, false))

	_scroll.size_flags_vertical = SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(_scroll)
	_box.size_flags_horizontal = SIZE_EXPAND_FILL
	_box.size_flags_vertical = SIZE_EXPAND_FILL
	_box.alignment = BoxContainer.ALIGNMENT_CENTER
	_box.add_theme_constant_override("separation", 10)
	_scroll.add_child(_box)

	_goal_panel.position = Vector2(20, 16)
	_goal_panel.add_theme_stylebox_override("panel", _style(Color(INK, 0.82), 16, 14))
	_goal_panel.add_child(_goals)
	add_child(_goal_panel)


func open(scenario: Dictionary) -> void:
	_scenario = scenario
	_done = []
	has_left = false
	_show_goals()
	show()


func close() -> void:
	_clear()
	hide()


func leave() -> void:
	has_left = true
	Sound.hush()
	answered.emit(null)


func finish_goal(id: String) -> void:
	_done.append(id)
	Sound.effect("goal", -6.0)
	_show_goals()


func hide_text() -> void:
	_clear()


## Someone else's line, until the player moves on.
func say(line: Dictionary, speaker: String) -> void:
	_page(func() -> void:
		_text(speaker, 20, GOLD)
		_line(line, 34)
		_sound_and_next(line))
	Sound.speak(line.audio_id)
	await answered


## Returns the id of the chosen line, or null if the player left.
## Lines in `tried` were wrong, so they are crossed out.
func choose(options: Array[Dictionary], tried: Array = []) -> Variant:
	_page(func() -> void:
		_text(GameData.text("talk.choose" if tried.is_empty() else "talk.again"), 20, GOLD)
		for option in options:
			var button := _button("", answered.emit.bind(option.id), false)
			button.set_meta("line", option.id)
			var words := _inside(button)
			_line(option, 25, words)
			if tried.has(option.id):
				button.disabled = true
				button.add_theme_stylebox_override("disabled", _style(Color("#e9e3d6"), 14, 10))
				words.modulate.a = 0.4
				words.get_child(0).draw.connect(_cross_out.bind(words.get_child(0)))
			choices.append(button))
	var picked: Variant = await answered
	if picked != null:
		for option in options:
			if option.id == picked:
				Sound.speak(option.audio_id)
				if Sound.has(option.audio_id):
					await get_tree().create_timer(Sound.speech_time()).timeout
	return picked


## Something to do rather than say, so it is in English only.
func act(options: Array) -> Variant:
	_page(func() -> void:
		_text(GameData.text("talk.your_choice"), 20, GOLD)
		for option: Dictionary in options:
			var button := _button("", answered.emit.bind(option.id), false)
			button.set_meta("act", option.id)
			_text(option.english, 22, INK, _inside(button))
			choices.append(button))
	return await answered


## The line being sung, large, with the next one waiting below it.
func song_card(line: Dictionary, after: Dictionary, speakers: Dictionary, skip: Callable) -> void:
	_page(func() -> void:
		if line:
			_text(speakers[line.speaker], 20, GOLD)
			_line(line, 38)
		else:
			_text("♪", 38, GOLD)
		if after:
			var gap := Control.new()
			gap.custom_minimum_size.y = 14
			_box.add_child(gap)
			_text(GameData.text("song.next"), 16, GOLD)
			_text(after.colloquial, 23, Color(INK, 0.55))
			_text(after.translit, 17, Color("#7a4a1e", 0.6))
		var button := _button(GameData.text("song.skip"), skip, false)
		button.set_meta("song", "skip")
		choices.append(button)
		_box.add_child(button))


## Every line of the song, four to a page. Tapping one plays it alone.
func song_lines(lines: Array) -> void:
	for first in range(0, lines.size(), 4):
		_page(func() -> void:
			_text("%s  %d / %d" % [GameData.text("song.lines"), first / 4 + 1, ceili(lines.size() / 4.0)], 20, GOLD)
			for line: Dictionary in lines.slice(first, first + 4):
				_line(line, 26, _inside(_button("", Sound.speak.bind(line.audio_id), false)))
			_next_button())
		await answered
		if has_left:
			return


## Shows a few lines of the song, each with three meanings to pick from.
func song_quiz(lines: Array, questions: int) -> void:
	var pool := lines.duplicate()
	pool.shuffle()
	for i in questions:
		var line: Dictionary = pool[i]
		var options: Array = [line, pool[(i + 1) % pool.size()], pool[(i + 2) % pool.size()]]
		options.shuffle()
		var tried := []
		Sound.speak(line.audio_id)
		while true:
			_page(func() -> void:
				_text("%s  %d / %d" % [GameData.text("song.quiz" if tried.is_empty() else "song.again"), i + 1, questions], 20, GOLD)
				_text(line.colloquial, 36, INK)
				_text(line.translit, 21, Color("#7a4a1e"))
				if Sound.has(line.audio_id):
					_box.add_child(_button(GameData.text("talk.listen"), Sound.speak.bind(line.audio_id), false))
				for option: Dictionary in options:
					var button := _button("", answered.emit.bind(option.id), false)
					button.set_meta("meaning", option.id == line.id)
					button.disabled = tried.has(option.id)
					button.add_theme_stylebox_override("disabled", _style(Color("#e9e3d6"), 14, 10))
					var words := _inside(button)
					words.modulate.a = 0.4 if button.disabled else 1.0
					_text(option.english, 21, INK, words)
					choices.append(button))
			var picked: Variant = await answered
			if has_left:
				return
			if picked == line.id:
				break
			tried.append(picked)
			Sound.effect("sorry", -6.0)
		if i < questions - 1:
			Sound.effect("goal", -10.0)


func read_menu(menu: Array) -> void:
	_page(func() -> void:
		_text(GameData.text("talk.menu"), 24, GOLD)
		var grid := _grid()
		for item: Dictionary in menu:
			_menu_row(grid, item, false, func() -> void: Sound.speak(item.audio_id), true)
		choices.append(_button(GameData.text("talk.menu_done"), answered.emit.bind(true)))
		_box.add_child(choices[-1]))
	await answered


## Pick one item of each kind in `kinds`. Returns the items, or null if the
## player left.
func order(menu: Array, line: Dictionary, kinds: Array, title: String) -> Variant:
	var picked := {}
	var in_order := func() -> Array: return kinds.map(func(kind: String) -> Dictionary: return picked[kind])
	_page(func() -> void:
		_text(GameData.text(title), 20, GOLD)
		var grid := _grid()
		for item: Dictionary in menu:
			var row := _menu_row(grid, item, picked.get(item.kind) == item, func() -> void:
				picked[item.kind] = item
				Sound.speak(item.audio_id)
				_redraw.call())
			row.set_meta("item", item.id)
			choices.append(row)
		if picked.size() == kinds.size():
			var items: Array = in_order.call()
			_line(Persian.order_line(line, items), 24)
			var say_it := _button(GameData.text("talk.say"), answered.emit.bind(items))
			say_it.set_meta("line", "say")
			choices.append(say_it)
			_box.add_child(say_it))
	var result: Variant = await answered
	if result:
		var spoken: String = Persian.order_line(line, result).audio_id
		Sound.speak(spoken)
		if Sound.has(spoken):
			await get_tree().create_timer(Sound.speech_time()).timeout
	return result


## One landmark on the carriage ride. Does not wait: the ride goes on.
func ride_card(stop: Dictionary, last: bool, next: Callable) -> void:
	_page(func() -> void:
		_text(stop.title, 30, GOLD)
		_text(stop.text, 22, INK)
		choices.append(_button(GameData.text("ride.done" if last else "ride.next"), next))
		_box.add_child(choices[-1]))


## Shown while the taxi drives. Does not wait: the ride goes on.
func taxi_card(place: Dictionary, stop: Callable, skip: Callable) -> void:
	_page(func() -> void:
		_text(GameData.text("taxi.riding"), 20, GOLD)
		_text(place.persian, 34, INK)
		_text(place.translit, 20, INK)
		if Save.settings.english:
			_text(place.english, 20, INK)
		for entry: Array in [["taxi.stop", stop, true], ["taxi.skip", skip, false]]:
			var button := _button(GameData.text(entry[0]), entry[1], entry[2])
			button.set_meta("ride", entry[0])
			choices.append(button)
			_box.add_child(button))


## The player has asked the driver to stop.
func taxi_stopping(line: Dictionary) -> void:
	_page(func() -> void:
		_text(GameData.text("talk.you"), 20, GOLD)
		_line(line, 30))
	Sound.speak(line.audio_id)


func show_photo(photo: Texture2D) -> void:
	_page(func() -> void:
		if photo:
			var picture := TextureRect.new()
			picture.texture = photo
			picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			picture.custom_minimum_size = Vector2(540, 304)
			_box.add_child(picture)
		_text(GameData.text("photo.done"), 22, INK)
		choices.append(_button(GameData.text("photo.keep"), answered.emit.bind(true)))
		_box.add_child(choices[-1]))
	await answered


## Rugs to choose from, as pictures. Returns the chosen one.
func browse(items: Array) -> Variant:
	_page(func() -> void:
		_text(GameData.text("browse.title"), 24, GOLD)
		var grid := _grid()
		for item: Dictionary in items:
			var button := _button("", answered.emit.bind(item), false)
			button.set_meta("item", item.id)
			button.size_flags_horizontal = SIZE_EXPAND_FILL
			choices.append(button)
			var words := _inside(button, grid)
			var picture := TextureRect.new()
			picture.texture = (Assets.material(item.id) as StandardMaterial3D).albedo_texture
			picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			picture.custom_minimum_size = Vector2(92, 138)
			picture.size_flags_horizontal = SIZE_SHRINK_CENTER
			picture.mouse_filter = MOUSE_FILTER_IGNORE
			words.add_child(picture)
			_text(item.english, 19, INK, words)
			_text(item.about, 15, Color("#55607a"), words))
	return await answered


## One round of haggling. Returns the id of a line, an offer as a number, or
## null if the player left.
func haggle(deal: Haggle, lines: Array, unit: String) -> Variant:
	var offer := [deal.suggestion()]     # In a list, so the functions below can change it.
	_page(func() -> void:
		var top := HBoxContainer.new()
		top.alignment = BoxContainer.ALIGNMENT_CENTER
		top.add_theme_constant_override("separation", 14)
		_box.add_child(top)
		_text(GameData.text("haggle.patience"), 18, GOLD, top)
		_text("●".repeat(deal.patience) + "○".repeat(Haggle.FULL_PATIENCE - deal.patience), 22, Color("#3f9a5a") if deal.patience > 2 else Color("#c0392b"), top)
		for label: Label in top.get_children():
			label.autowrap_mode = TextServer.AUTOWRAP_OFF
		_text(GameData.text("haggle.title"), 18, Color("#55607a"))
		_text(Persian.price_label(deal.asking, unit), 30, INK)
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_theme_constant_override("separation", 16)
		_box.add_child(row)
		var number: Dictionary = GameData.phrases.numbers[str(offer[0])]
		for change: int in [-1, 1]:
			var button := _button("−" if change < 0 else "+", func() -> void:
				offer[0] += change
				Sound.speak("number_%d" % offer[0])
				_redraw.call(), false)
			button.set_meta("step", change)
			button.disabled = offer[0] + change < 1 or offer[0] + change > deal.asking
			button.custom_minimum_size = Vector2(84, 72)
			button.add_theme_font_size_override("font_size", 36)
			choices.append(button)
			row.add_child(button)
			if change < 0:
				var middle := VBoxContainer.new()
				middle.custom_minimum_size.x = 250
				middle.add_theme_constant_override("separation", -4)
				row.add_child(middle)
				_text(Persian.price_label(offer[0], unit), 30, INK, middle)
				_text("%s · %s" % [number.persian, number.translit], 18, Color("#7a4a1e"), middle)
		var send := _button(GameData.text("haggle.accept" if offer[0] == deal.asking else "haggle.offer"), func() -> void: answered.emit(offer[0]))
		send.set_meta("offer", offer[0])
		choices.append(send)
		_box.add_child(send)
		var grid := _grid()
		for line: Dictionary in lines:
			var button := _button("", answered.emit.bind(line.id), false)
			button.size_flags_horizontal = SIZE_EXPAND_FILL
			button.set_meta("line", line.id)
			button.disabled = deal.said.has(line.id) and line.id in Haggle.ONLY_ONCE
			choices.append(button)
			var words := _inside(button, grid)
			words.modulate.a = 0.4 if button.disabled else 1.0
			_line(line, 21, words))
	var move: Variant = await answered
	if move is String:
		for line: Dictionary in lines:
			if line.id == move and Sound.has(line.audio_id):
				Sound.speak(line.audio_id)
				await get_tree().create_timer(Sound.speech_time()).timeout
	return move


func note(text: String) -> void:
	_page(func() -> void:
		_text(text, 24, INK)
		_next_button())
	await answered


func pay(price: int, unit := "price") -> void:
	var given := [0]           # In a list, so the function below can change it.
	_page(func() -> void:
		_text(GameData.text("pay.title"), 24, GOLD)
		_text(Persian.price_label(price, unit), 38, INK)
		_text(GameData.text("pay.cash" if given[0] <= price else "pay.over"), 19, INK)
		var row := HBoxContainer.new()
		row.alignment = BoxContainer.ALIGNMENT_CENTER
		row.add_theme_constant_override("separation", 10)
		_box.add_child(row)
		for note_value: int in NOTES:
			var button := _button(Persian.digits(note_value), func() -> void:
				given[0] += note_value
				_redraw.call())
			button.set_meta("note", note_value)
			button.custom_minimum_size = Vector2(120, 72)
			button.add_theme_font_size_override("font_size", 32)
			choices.append(button)
			row.add_child(button)
		# Separate labels, because mixing English and Persian on one line would
		# put the number on the wrong side.
		_text(GameData.text("pay.given"), 19, Color("#55607a"))
		_text(Persian.price_label(given[0], unit), 26, INK)
		if given[0] > 0:
			_box.add_child(_button(GameData.text("pay.clear"), func() -> void:
				given[0] = 0
				_redraw.call(), false))
		if given[0] == price:
			var done := _button(GameData.text("pay.now"), answered.emit.bind(true))
			done.set_meta("line", "pay")
			choices.append(done)
			_box.add_child(done)
		else:
			_box.add_child(_button(GameData.text("pay.card"), answered.emit.bind(true), false)))
	await answered


func show_stamp(scenario: Dictionary) -> void:
	_page(func() -> void:
		_text(GameData.text("stamp.title"), 28, GOLD)
		_box.add_child(Stamp.create(scenario, Save.stamps[scenario.id], 300))
		_text(scenario.title, 24, INK)
		if Save.deals.has(scenario.id):
			_text(GameData.text("deal." + Save.deals[scenario.id]), 24, Color("#2a6f77"))
		choices.append(_button(GameData.text("stamp.done"), answered.emit.bind(true)))
		_box.add_child(choices[-1]))
	await answered


func _unhandled_key_input(event: InputEvent) -> void:
	if not visible or not event.is_pressed() or event.is_echo():
		return
	if event.is_action("ui_cancel"):
		leave()
	elif (event.is_action("interact") or event.is_action("ui_accept")) and choices.size() == 1:
		choices[0].pressed.emit()
	elif event is InputEventKey and event.keycode >= KEY_1 and event.keycode < KEY_1 + choices.size():
		if not choices[event.keycode - KEY_1].disabled:
			choices[event.keycode - KEY_1].pressed.emit()
	else:
		return
	get_viewport().set_input_as_handled()


# --- Building blocks -------------------------------------------------------

func _page(build: Callable) -> void:
	_redraw = func() -> void:
		_clear()
		build.call()
	_redraw.call()


func _clear() -> void:
	choices.clear()
	for child in _box.get_children():
		_box.remove_child(child)
		child.queue_free()


## Persian on top, then the formal form, pronunciation and English.
func _line(line: Dictionary, font_size: int, into: Container = _box) -> void:
	_text(line.colloquial, font_size, INK, into)
	if Save.settings.formal:
		_text(line.formal, font_size * 0.72, Color("#2a6f77"), into)
	_text(line.translit, maxf(font_size * 0.6, 17), Color("#7a4a1e"), into)
	if Save.settings.english:
		_text(line.english, maxf(font_size * 0.6, 17), Color("#55607a"), into)


func _text(words: String, font_size: float, colour: Color, into: Container = _box) -> void:
	var label := Label.new()
	label.text = words
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.mouse_filter = MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", int(font_size))
	label.add_theme_color_override("font_color", colour)
	label.add_theme_constant_override("line_spacing", 0)
	into.add_child(label)


func _cross_out(label: Label) -> void:
	var font := label.get_theme_font("font")
	var half := font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x / 2.0
	var middle := label.size / 2.0
	label.draw_line(middle - Vector2(half, 0), middle + Vector2(half, 0), INK, 3.0, true)


func _sound_and_next(line: Dictionary) -> void:
	if Sound.has(line.audio_id):
		_box.add_child(_button(GameData.text("talk.listen"), Sound.speak.bind(line.audio_id), false))
	_next_button()


func _next_button() -> void:
	choices.append(_button(GameData.text("talk.next"), answered.emit.bind(true)))
	_box.add_child(choices[-1])


## Two columns, so the whole menu fits without scrolling.
func _grid() -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	_box.add_child(grid)
	return grid


func _menu_row(grid: GridContainer, item: Dictionary, chosen: bool, action: Callable, details := false) -> Button:
	var button := _button("", action, chosen)
	button.size_flags_horizontal = SIZE_EXPAND_FILL
	var words := _inside(button, grid)
	_text(item.persian, 25, CREAM if chosen else INK, words)
	if details:
		_text(Persian.price_label(int(GameData.prices[item.price])), 19, CREAM if chosen else INK, words)
	_text(item.translit, 17, CREAM if chosen else Color("#7a4a1e"), words)
	if details and Save.settings.english:
		_text(item.english, 17, CREAM if chosen else Color("#55607a"), words)
	return button


## A box inside a button, so one button can hold several lines of text.
func _inside(button: Button, holder: Container = _box) -> VBoxContainer:
	var words := VBoxContainer.new()
	words.add_theme_constant_override("separation", -2)
	words.mouse_filter = MOUSE_FILTER_IGNORE
	words.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 8)
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	button.add_child(words)
	# Buttons do not grow around their children by themselves.
	words.minimum_size_changed.connect(func() -> void:
		button.custom_minimum_size.y = words.get_combined_minimum_size().y + 16)
	holder.add_child(button)
	return words


func _button(words: String, action: Callable, strong := true) -> Button:
	var button := Button.new()
	button.text = words
	button.focus_mode = FOCUS_NONE
	button.mouse_filter = MOUSE_FILTER_PASS      # So a finger can scroll a long page.
	button.custom_minimum_size = Vector2(110, 56)
	button.add_theme_font_size_override("font_size", 21)
	var fill := GOLD if strong else Color("#efe0c0")
	button.add_theme_stylebox_override("normal", _style(fill, 14, 10))
	button.add_theme_stylebox_override("hover", _style(fill.lightened(0.12), 14, 10))
	button.add_theme_stylebox_override("pressed", _style(fill.darkened(0.15), 14, 10))
	for state: String in ["font_color", "font_hover_color", "font_pressed_color"]:
		button.add_theme_color_override(state, CREAM if fill == GOLD else INK)
	button.pressed.connect(action)
	return button


func _switch(label_key: String, setting: String) -> Button:
	var button := _button(GameData.text(label_key), func() -> void: pass, false)
	button.toggle_mode = true
	button.set_pressed_no_signal(Save.settings[setting])
	button.add_theme_stylebox_override("pressed", _style(Color("#2a6f77"), 14, 10))
	button.add_theme_color_override("font_pressed_color", CREAM)
	button.toggled.connect(func(on: bool) -> void:
		Save.set_setting(setting, on)
		if _redraw.is_valid() and _box.get_child_count() > 0:
			_redraw.call())
	return button


func _show_goals() -> void:
	for child in _goals.get_children():
		_goals.remove_child(child)
		child.queue_free()
	_goal("%s" % _scenario.title, Color("#f0cf8a"))
	for goal: Dictionary in _scenario.goals:
		var done := _done.has(goal.id)
		_goal("%s  %s" % ["✓" if done else "○", goal.english], Color("#9fdcb0") if done else CREAM)
	_goal_panel.reset_size()


func _goal(words: String, colour: Color) -> void:
	var label := Label.new()
	label.text = words
	label.add_theme_font_size_override("font_size", 19)
	label.add_theme_color_override("font_color", colour)
	_goals.add_child(label)


func _style(colour: Color, radius: int, padding: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = colour
	style.set_corner_radius_all(radius)
	style.set_content_margin_all(padding)
	return style
