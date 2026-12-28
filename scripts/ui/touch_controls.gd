class_name TouchControls
extends Control
## Joystick, look area and buttons for touch screens.
##
## Godot's normal buttons only follow one finger. Here each finger is tracked by
## its index, so you can walk, look and press a button all at once. The controls
## feed the same input actions as the keyboard; no other script knows the
## difference.

signal look_dragged(amount: Vector2)
signal activated

const JOYSTICK_RADIUS := 90.0
const BUTTON_RADIUS := 48.0
const LOOK_SENSITIVITY := 0.005
const BUTTON_ACTIONS: Array[String] = ["interact", "jog", "map", "phone"]

## True once we know the screen is touched rather than clicked.
var active := false

## While a panel is open, fingers belong to the panel.
var paused := false:
	set(value):
		paused = value
		_release_everything()

## What the player can do here, such as "Enter". Shown as a big button.
var prompt := "":
	set(value):
		prompt = value
		queue_redraw()

## Finger index -> "stick", "look" or a button's action name.
var _fingers: Dictionary[int, String] = {}
var _stick_centre := Vector2.ZERO
var _stick_offset := Vector2.ZERO
var _jogging := false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	active = DisplayServer.is_touchscreen_available()
	visible = active
	resized.connect(queue_redraw)


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			if not active:
				active = true
				# A browser may not report a touch screen until it is used.
				visible = not paused
				activated.emit()
			if not paused:
				_finger_down(event.index, event.position)
		else:
			_finger_up(event.index)
	elif event is InputEventScreenDrag and _fingers.has(event.index):
		if _fingers[event.index] == "stick":
			_stick_offset = (event.position - _stick_centre).limit_length(JOYSTICK_RADIUS)
			_apply_stick()
		elif _fingers[event.index] == "look":
			look_dragged.emit(event.relative * LOOK_SENSITIVITY)


func _notification(what: int) -> void:
	# If a phone call or app switch interrupts a touch, "finger up" never comes.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED:
		_release_everything()


func prompt_rect() -> Rect2:
	var wide := get_theme_default_font().get_string_size(prompt, HORIZONTAL_ALIGNMENT_LEFT, -1, 28).x + 90.0
	wide = maxf(wide, 220.0)
	return Rect2(Vector2((size.x - wide) / 2.0, size.y * 0.76), Vector2(wide, 76))


func button_position(action: String) -> Vector2:
	match action:
		"interact":
			return size - Vector2(100, 110)
		"jog":
			return size - Vector2(220, 80)
		"map":
			return Vector2(size.x - 180, 75)
		_:
			return Vector2(size.x - 70, 75)


func _finger_down(index: int, at: Vector2) -> void:
	# The prompt is the first thing people tap, so it works as a button too.
	if prompt != "" and prompt_rect().grow(12).has_point(at):
		_fingers[index] = "interact"
		_send("interact", true)
		queue_redraw()
		return
	for action in BUTTON_ACTIONS:
		if at.distance_to(button_position(action)) < BUTTON_RADIUS * 1.2:
			_fingers[index] = action
			if action == "jog":
				# A toggle, because holding it would tie up a thumb.
				_jogging = not _jogging
				_send(action, _jogging)
			else:
				_send(action, true)
			queue_redraw()
			return
	if at.x < size.x * 0.4 and not _fingers.values().has("stick"):
		_fingers[index] = "stick"
		_stick_centre = at
		_stick_offset = Vector2.ZERO
		queue_redraw()
	else:
		_fingers[index] = "look"


func _finger_up(index: int) -> void:
	var role: String = _fingers.get(index, "")
	_fingers.erase(index)
	if role == "stick":
		_stick_offset = Vector2.ZERO
		_apply_stick()
	elif role in BUTTON_ACTIONS and role != "jog":
		_send(role, false)
	queue_redraw()


func _release_everything() -> void:
	for index: int in _fingers.keys():
		_finger_up(index)
	if _jogging:
		_jogging = false
		_send("jog", false)


func _apply_stick() -> void:
	var push := _stick_offset / JOYSTICK_RADIUS
	_set_strength("move_left", -push.x)
	_set_strength("move_right", push.x)
	_set_strength("move_forward", -push.y)
	_set_strength("move_back", push.y)
	queue_redraw()


func _set_strength(action: String, strength: float) -> void:
	if strength > 0.0:
		Input.action_press(action, strength)
	else:
		Input.action_release(action)


## Unlike Input.action_press, this also reaches every _input function.
func _send(action: String, pressed: bool) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = pressed
	Input.parse_input_event(event)


func _draw() -> void:
	var font := get_theme_default_font()
	if prompt != "":
		var pill := StyleBoxFlat.new()
		pill.bg_color = Color(0.80, 0.55, 0.16, 0.95)
		pill.border_color = Color(1, 0.95, 0.85)
		pill.set_border_width_all(3)
		pill.set_corner_radius_all(38)
		draw_style_box(pill, prompt_rect())
		draw_string(font, prompt_rect().position + Vector2(0, 48), prompt, HORIZONTAL_ALIGNMENT_CENTER, prompt_rect().size.x, 28)
	for action in BUTTON_ACTIONS:
		if action == "interact" and prompt == "":
			continue        # Nothing to use here, so no button.
		var at := button_position(action)
		var lit: bool = _fingers.values().has(action) or (action == "jog" and _jogging)
		draw_circle(at, BUTTON_RADIUS, Color(0.85, 0.64, 0.25, 0.8) if lit else Color(0.1, 0.13, 0.25, 0.55))
		draw_arc(at, BUTTON_RADIUS, 0, TAU, 40, Color(1, 0.95, 0.85, 0.8), 2.0, true)
		draw_string(font, at + Vector2(-BUTTON_RADIUS, 7), GameData.text("touch." + action),
				HORIZONTAL_ALIGNMENT_CENTER, BUTTON_RADIUS * 2.0, 20)
	var active := _fingers.values().has("stick")
	var centre := _stick_centre if active else Vector2(150, size.y - 150)
	draw_circle(centre, JOYSTICK_RADIUS, Color(0.1, 0.13, 0.25, 0.35))
	draw_arc(centre, JOYSTICK_RADIUS, 0, TAU, 48, Color(1, 0.95, 0.85, 0.6), 2.0, true)
	draw_circle(centre + _stick_offset, 36.0, Color(1, 0.95, 0.85, 0.75))
