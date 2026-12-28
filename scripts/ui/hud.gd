class_name Hud
extends CanvasLayer
## Everything drawn on top of the 3D world: prompt, zone title, fade, the map
## and phone panels (placeholders for now) and the touch controls.

signal look_dragged(amount: Vector2)
signal panel_toggled(open: bool)

const FADE_TIME := 0.35

var _zone_name := ""
var _hint_tween: Tween
var _open_panel := ""
var _mouse_was_captured := false

@onready var touch_controls: TouchControls = $TouchControls
@onready var prompt_label: Label = $Prompt
@onready var title_label: Label = $ZoneTitle
@onready var hint_label: Label = $Hint
@onready var panel: PanelContainer = $Panel
@onready var panel_title: Label = $Panel/Box/Title
@onready var panel_body: Label = $Panel/Box/Body
@onready var close_button: Button = $Panel/Box/Close
@onready var quit_button: Button = $Panel/Box/Quit
@onready var menu_hint: Label = $MenuHint
@onready var fade: ColorRect = $Fade

## True during a conversation, which then owns the mouse and keyboard.
var talking := false
var talk := TalkScreen.new()
var _phone_page := PhonePage.new()
var _map := MapView.new()
var _minimap := MapView.new()
var signs := SignReader.new()


func _ready() -> void:
	touch_controls.look_dragged.connect(look_dragged.emit)
	touch_controls.activated.connect(func() -> void: _show_hint("hint.touch"))
	# The key list would show through behind an open panel, so it steps aside.
	panel.visibility_changed.connect(func() -> void:
		menu_hint.visible = not touch_controls.active and not talking and not panel.visible)
	quit_button.text = GameData.text("panel.quit")
	quit_button.pressed.connect(func() -> void: get_tree().quit())
	menu_hint.text = GameData.text("hint.menu_web" if OS.has_feature("web") else "hint.menu")
	menu_hint.visible = not touch_controls.active
	touch_controls.activated.connect(menu_hint.hide)
	touch_controls.activated.connect(prompt_label.hide)
	close_button.pressed.connect(close_panel)
	add_child(talk)
	move_child(talk, fade.get_index())
	panel.get_node("Box").add_child(_phone_page)
	panel.get_node("Box").move_child(_phone_page, 2)
	var paper := StyleBoxFlat.new()
	paper.bg_color = Color(0.10, 0.13, 0.25, 0.96)
	paper.set_corner_radius_all(22)
	paper.set_content_margin_all(18)
	panel.add_theme_stylebox_override("panel", paper)
	panel.get_node("Box").add_child(_map)
	panel.get_node("Box").move_child(_map, 2)
	_minimap.small = true
	_minimap.position = Vector2(18, 44)
	add_child(_minimap)
	move_child(_minimap, 0)
	add_child(signs)
	move_child(signs, 1)
	prompt_label.hide()
	panel.hide()
	fade.show()
	if touch_controls.active:
		_show_hint("hint.touch")
	elif OS.has_feature("web"):
		# Browsers only allow the mouse to be captured after a click.
		_show_hint("hint.click")
	else:
		_show_hint("hint.desktop")
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


# _input runs before Godot's own UI handling, which would otherwise use Tab to
# move between buttons.
func _input(event: InputEvent) -> void:
	if talking:
		return
	if event.is_action_pressed("map"):
		_toggle_panel("map")
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("phone"):
		_toggle_panel("phone")
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel"):
		if panel.visible:
			close_panel()
		else:
			_toggle_panel("menu")
		get_viewport().set_input_as_handled()


func _process(_delta: float) -> void:
	# In a browser, Esc releases the mouse without telling the game about the
	# key. Switching to another app does the same. Either way, show the menu.
	var captured := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if _mouse_was_captured and not captured and not panel.visible and not talking:
		_toggle_panel("menu")
	_mouse_was_captured = captured


func _physics_process(delta: float) -> void:
	# Checking for walls in the way is only allowed during physics steps.
	if talking or panel.visible or fade.color.a > 0.5:
		signs.close()
	else:
		signs.watch(delta)
	title_label.visible = not talking and signs.shown == ""      # They share the same spot.


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		# The window can gain focus a moment after launch, so grab the mouse now.
		if is_processing() and not talking and not panel.visible and not touch_controls.active and not OS.has_feature("web"):
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif what == NOTIFICATION_WM_GO_BACK_REQUEST:
		# The Android back button.
		if talking:
			talk.leave()
		elif panel.visible:
			close_panel()
		else:
			_toggle_panel("menu")


func _unhandled_input(event: InputEvent) -> void:
	# Fingers also arrive as fake mouse clicks; those must not grab the mouse.
	if event is InputEventMouseButton and event.pressed and not panel.visible and not talking \
			and event.device != InputEvent.DEVICE_ID_EMULATION \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		_show_hint("hint.desktop")


func show_prompt(text: String) -> void:
	touch_controls.prompt = text
	prompt_label.text = "[E]  " + text
	prompt_label.visible = text != "" and not touch_controls.active


## Hides the walking controls and frees the mouse for a conversation.
func set_talking(on: bool) -> void:
	if on and panel.visible:
		panel.hide()
	talking = on
	touch_controls.paused = on
	touch_controls.visible = touch_controls.active and not on
	menu_hint.visible = not touch_controls.active and not on
	title_label.visible = not on
	_minimap.visible = not on and _minimap.zone_id == "square"
	hint_label.visible = not on
	if on:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif not touch_controls.active and not OS.has_feature("web"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func show_zone(zone_id: String) -> void:
	_map.zone_id = zone_id
	_minimap.zone_id = zone_id
	_minimap.visible = zone_id == "square" and not talking
	_zone_name = GameData.text("zone." + zone_id)
	title_label.text = _zone_name
	title_label.modulate.a = 1.0
	# A Tween animates a property over time.
	create_tween().tween_property(title_label, "modulate:a", 0.0, 1.0).set_delay(2.5)


func fade_out() -> void:
	await create_tween().tween_property(fade, "color:a", 1.0, FADE_TIME).finished


func fade_in() -> void:
	await create_tween().tween_property(fade, "color:a", 0.0, FADE_TIME).finished


## The white blink of a camera.
func flash() -> void:
	fade.color = Color.WHITE
	await create_tween().tween_property(fade, "color:a", 0.0, 0.5).finished
	fade.color = Color(0, 0, 0, 0)


func is_panel_open() -> bool:
	return panel.visible


func close_panel() -> void:
	panel.hide()
	touch_controls.paused = false
	panel_toggled.emit(false)
	if not touch_controls.active and not OS.has_feature("web"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## A card with something to read, such as the history of a place.
func show_info(title: String, text: String) -> void:
	if talking or panel.visible:
		return
	panel_body.text = text
	_toggle_panel("info", title)


func _toggle_panel(which: String, title := "") -> void:
	if title == "":
		title = GameData.text("panel.%s.title" % which)
	if panel.visible and _open_panel == which:
		close_panel()
		return
	_open_panel = which
	panel_title.text = title
	close_button.text = GameData.text("panel.resume" if which == "menu" else "panel.close")
	quit_button.visible = which == "menu" and not OS.has_feature("web")
	_phone_page.visible = which == "phone"
	_map.visible = which == "map"
	panel_body.visible = which in ["menu", "info"]
	# Long texts wrap inside a fixed width.
	panel_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if which == "info" else TextServer.AUTOWRAP_OFF
	panel_body.custom_minimum_size.x = 780.0 if which == "info" else 0.0
	panel_body.size.x = panel_body.custom_minimum_size.x
	if which == "phone":
		_phone_page.refresh()
	elif which == "menu":
		panel_body.text = GameData.text("panel.%s.body" % which).replace("{zone}", _zone_name)
	panel.reset_size()
	panel.show()
	touch_controls.paused = true
	panel_toggled.emit(true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if which == "info":
		# A wrapped text only knows its height once it has been laid out.
		# How many frames that takes varies, so keep going until it settles.
		for i in 6:
			await get_tree().process_frame
			panel.reset_size()


func _show_hint(key: String) -> void:
	if _hint_tween:
		_hint_tween.kill()
	hint_label.text = GameData.text(key)
	hint_label.modulate.a = 1.0
	if key != "hint.click":
		_hint_tween = create_tween()
		_hint_tween.tween_property(hint_label, "modulate:a", 0.0, 1.0).set_delay(7.0)
