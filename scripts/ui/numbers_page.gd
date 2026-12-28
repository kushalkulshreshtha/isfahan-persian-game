class_name NumbersPage
extends VBoxContainer
## Practice for the numbers 1 to 20: hear one (or read it, while there are no
## voice clips) and pick the matching digits.

signal back

const CHOICES := 4

var _number := 0
var _streak := 0
var _wrong: Array[int] = []
var _options: Array[int] = []
var _solved := false
var _show_word := false


func _init() -> void:
	custom_minimum_size = Vector2(620, 0)
	add_theme_constant_override("separation", 14)


func ask() -> void:
	var last := _number
	while _number == last:
		_number = randi_range(1, 20)
	_options = [_number]
	while _options.size() < CHOICES:
		# Mostly neighbours, because those are the ones people mix up.
		var other := clampi(_number + randi_range(-4, 4), 1, 20) if randf() < 0.6 else randi_range(1, 20)
		if not _options.has(other):
			_options.append(other)
	_options.shuffle()
	_wrong.clear()
	_solved = false
	_show_word = not Sound.has(_clip())
	Sound.speak(_clip())
	_draw_page()


func _clip() -> String:
	return "number_%d" % _number


func _draw_page() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	var word: Dictionary = GameData.phrases.numbers[str(_number)]
	_label(GameData.text("numbers.title"), 22, Color("#f0cf8a"))
	if _show_word or _solved:
		_label(word.persian, 56, Color.WHITE)
		_label(word.translit, 24, Color("#e2b98f"))
	if Sound.has(_clip()):
		_button(self, GameData.text("talk.listen"), Sound.speak.bind(_clip()))
		if not _show_word and not _solved:
			_button(self, GameData.text("numbers.word"), func() -> void:
				_show_word = true
				_draw_page())
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	add_child(row)
	for option in _options:
		var button := _button(row, Persian.digits(option), _pick.bind(option))
		button.custom_minimum_size = Vector2(130, 90)
		button.add_theme_font_size_override("font_size", 40)
		button.set_meta("number", option)
		button.disabled = _wrong.has(option) or (_solved and option != _number)
	var result := ""
	if _solved:
		result = "%s  %d" % [GameData.text("numbers.right"), _number]
	elif _wrong:
		result = GameData.text("numbers.wrong")
	_label(result, 20, Color("#9fdcb0") if _solved else Color("#f2b8a0"))
	_label("%s: %d" % [GameData.text("numbers.score"), _streak], 18, Color.WHITE)
	if _solved:
		_button(self, GameData.text("numbers.next"), ask)
	_button(self, GameData.text("numbers.back"), back.emit)


func _pick(option: int) -> void:
	if _solved:
		return
	if option == _number:
		_solved = true
		_streak += 1 if _wrong.is_empty() else 0
		Sound.effect("goal", -8.0)
	else:
		_wrong.append(option)
		_streak = 0
		Sound.effect("sorry", -8.0)
	_draw_page()


func _label(words: String, font_size: int, colour: Color) -> void:
	var label := Label.new()
	label.text = words
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", colour)
	add_child(label)


func _button(into: Container, words: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = words
	button.focus_mode = FOCUS_NONE
	button.custom_minimum_size = Vector2(220, 50)
	button.size_flags_horizontal = SIZE_SHRINK_CENTER
	button.add_theme_font_size_override("font_size", 20)
	button.pressed.connect(action)
	into.add_child(button)
	return button
