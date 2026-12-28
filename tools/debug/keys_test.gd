extends Node
## Walks with real key presses, with and without Shift, and prints the speeds.

var main: Node3D


func _ready() -> void:
	Save.use_test_file()
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	for i in 200:
		await get_tree().physics_frame
	for shift_first: bool in [true, false]:
		for with_shift: bool in [false, true]:
			main.player.teleport(Vector3(32, 0.05, -20), PI)
			main.camera_rig.snap(PI)
			if with_shift and shift_first:
				_key(KEY_SHIFT, true, true)
			_key(KEY_W, true, with_shift)
			if with_shift and not shift_first:
				_key(KEY_SHIFT, true, true)
			for i in 60:
				await get_tree().physics_frame
			print("KEYS shift=%s first=%s speed %.1f m/s, jog=%s" % [with_shift, shift_first, main.player.velocity.length(), Input.is_action_pressed("jog")])
			_key(KEY_W, false, with_shift)
			_key(KEY_SHIFT, false, false)
			for i in 20:
				await get_tree().physics_frame
	# With a window and a file name, also photograph the key list.
	if not OS.get_cmdline_user_args().is_empty():
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	get_tree().quit()


func _key(code: Key, down: bool, shift: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	event.shift_pressed = shift and code != KEY_SHIFT
	Input.parse_input_event(event)
