extends Node
## Plays the restaurant conversation and photographs every kind of page:
##   godot res://tools/debug/talk_shots.tscn -- <output folder>

var main: Node3D
var folder := ""


func _ready() -> void:
	Save.use_test_file()
	folder = OS.get_cmdline_user_args()[0]
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await get_tree().create_timer(1.5).timeout
	main.travel("restaurant", "default")
	await get_tree().create_timer(1.5).timeout
	main.player.teleport(Vector3(0.6, 0.05, 1.9), 0.0)
	await get_tree().create_timer(0.3).timeout
	main._talk(get_tree().root.find_child("restaurant", true, false))
	var talk: TalkScreen = main.hud.talk
	await _shot("1_greeting")
	await _press(talk, 0)
	await _shot("2_choices")
	for button in talk.choices:
		if button.get_meta("line") != "p2":
			button.pressed.emit()
			break
	await _shot("2b_sorry")
	await _press(talk, 0)
	await _shot("2c_retry")
	await _line(talk, "p2")
	await _shot("3_menu")
	await _press(talk, 0)
	Save.settings.formal = true
	await _line(talk, "p3")
	await _shot("4_formal")
	Save.settings.formal = false
	await _press(talk, 0)
	await _line(talk, "p7")
	await _press(talk, 1)
	await _press(talk, 4)
	await _shot("5_order")
	await _line(talk, "say")
	await _press(talk, 0)
	await _shot("6_served")
	await _press(talk, 0)
	await _line(talk, "p9")
	await _press(talk, 0)
	await _press(talk, 0)
	await _line(talk, "p11")
	await _shot("7_price")
	await _press(talk, 0)
	await _press(talk, 3)
	await _shot("8_pay")
	await _press(talk, 0)
	await _line(talk, "pay")
	await _shot("9_stamp")
	get_tree().quit()


func _shot(title: String) -> void:
	await get_tree().create_timer(1.2).timeout
	RenderingServer.force_draw()
	get_viewport().get_texture().get_image().save_png(folder.path_join("talk_%s.png" % title))


func _press(talk: TalkScreen, index: int) -> void:
	while talk.choices.size() <= index:
		await get_tree().process_frame
	talk.choices[index].pressed.emit()
	await get_tree().create_timer(0.2).timeout


func _line(talk: TalkScreen, id: String) -> void:
	for i in 300:
		for button in talk.choices:
			if button.has_meta("line") and button.get_meta("line") == id:
				button.pressed.emit()
				await get_tree().create_timer(0.2).timeout
				return
		await get_tree().process_frame
	push_error("No button for " + id)
