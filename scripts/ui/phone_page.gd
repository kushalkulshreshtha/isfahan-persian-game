class_name PhonePage
extends HBoxContainer
## The phone: things to do on the left; stamps and photos on the right.


func refresh() -> void:
	alignment = ALIGNMENT_CENTER
	for child in get_children():
		remove_child(child)
		child.queue_free()
	add_theme_constant_override("separation", 40)
	var tasks := _column()
	_label(tasks, GameData.text("panel.phone.quests"), 22)
	for id: String in GameData.scenarios:
		var scenario: Dictionary = GameData.scenarios[id]
		var done := Save.stamps.has(id)
		var row := _label(tasks, "%s  %s" % ["✓" if done else "○", scenario.goal], 18)
		row.modulate = Color("#9fdcb0") if done else Color.WHITE

	var practise := Button.new()
	practise.text = GameData.text("panel.phone.numbers")
	practise.focus_mode = FOCUS_NONE
	practise.custom_minimum_size = Vector2(240, 50)
	practise.size_flags_horizontal = SIZE_SHRINK_BEGIN
	practise.add_theme_font_size_override("font_size", 20)
	practise.pressed.connect(_practise_numbers)
	practise.name = "Practise"
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 10)
	tasks.add_child(buttons)
	buttons.add_child(practise)
	var words: Button = practise.duplicate(0)
	words.name = "Words"
	words.text = "%s  %d / %d" % [GameData.text("words.title"), Save.words.size(), GameData.signs.size()]
	words.pressed.connect(_show_words)
	buttons.add_child(words)

	var passport := _column()
	_label(passport, GameData.text("panel.phone.passport"), 22)
	if Save.stamps.is_empty():
		_label(passport, GameData.text("panel.phone.empty"), 18)
	var stamps := _grid(passport, 4)
	for id: String in Save.stamps:
		if GameData.scenarios.has(id):
			stamps.add_child(Stamp.create(GameData.scenarios[id], Save.stamps[id], 118))
	if Save.photos:
		_label(passport, GameData.text("panel.phone.photos"), 22)
		var photos := _grid(passport, 3)
		for id: String in Save.photos:
			var image := Image.load_from_file(Save.photo_path(id))
			if image:
				var picture := TextureRect.new()
				picture.texture = ImageTexture.create_from_image(image)
				picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
				picture.custom_minimum_size = Vector2(160, 90)
				photos.add_child(picture)


## Every sign read so far. Tapping one says it aloud, once there are voices.
func _show_words() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	var page := _column()
	page.name = "WordList"
	page.custom_minimum_size.x = 900
	_label(page, "%s  %d / %d" % [GameData.text("words.title"), Save.words.size(), GameData.signs.size()], 22)
	_label(page, GameData.text("words.empty" if Save.words.is_empty() else "words.hint"), 17)
	var grid := _grid(page, 2)
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 6)
	for id: String in Save.words:
		if not GameData.signs.has(id):
			continue
		var entry: Dictionary = GameData.signs[id]
		var row := Button.new()
		row.focus_mode = FOCUS_NONE
		row.custom_minimum_size = Vector2(440, 56)
		row.pressed.connect(Sound.speak.bind("sign_" + id))
		grid.add_child(row)
		var parts := HBoxContainer.new()
		parts.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 4)
		parts.mouse_filter = MOUSE_FILTER_IGNORE
		row.add_child(parts)
		var meaning: String = entry.translit + ("\n" + entry.english if Save.settings.english else "")
		var left := _label(parts, meaning, 15)
		left.size_flags_horizontal = SIZE_EXPAND_FILL
		left.add_theme_constant_override("line_spacing", -5)
		left.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		left.size_flags_vertical = SIZE_FILL
		_label(parts, entry.persian, 20).modulate = Color.WHITE
	var back := Button.new()
	back.text = GameData.text("numbers.back")
	back.focus_mode = FOCUS_NONE
	back.custom_minimum_size = Vector2(200, 50)
	back.size_flags_horizontal = SIZE_SHRINK_CENTER
	back.add_theme_font_size_override("font_size", 20)
	back.pressed.connect(refresh)
	page.add_child(back)


func _practise_numbers() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	var numbers := NumbersPage.new()
	numbers.name = "Numbers"
	numbers.back.connect(refresh)
	add_child(numbers)
	numbers.ask()


func _column() -> VBoxContainer:
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 500
	column.add_theme_constant_override("separation", 4)
	add_child(column)
	return column


func _grid(into: Container, columns: int) -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = columns
	into.add_child(grid)
	return grid


func _label(into: Container, words: String, font_size: int) -> Label:
	var label := Label.new()
	label.text = words
	label.add_theme_font_size_override("font_size", font_size)
	if font_size > 20:
		label.modulate = Color("#f0cf8a")
	into.add_child(label)
	return label
