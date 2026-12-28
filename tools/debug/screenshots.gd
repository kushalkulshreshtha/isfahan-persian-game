extends Node
## Visits every zone, saves screenshots and measures frame rate. Run with:
##   godot --disable-vsync res://tools/debug/screenshots.tscn -- <output folder> [name ...]

const MAIN := preload("res://scenes/main.tscn")
## [file name, zone, spawn, position or null, yaw, pitch]
const SHOTS := [
	["square_overview", "square", "default", [0, 0, -128], 180, 2],
	["square_mosque", "square", "default", [-13, 0, 92], 176, 14],
	["square_lotfollah", "square", "default", [18, 0, 46], -62, 12],
	["square_ali_qapu", "square", "default", [-17.5, 0, 50], 55, 14],
	["square_gate", "square", "default", [4, 0, -112], 6, 12],
	["square_pool", "square", "default", [12.5, 0, 66], 12, -2],
	["square_garden", "square", "default", [30.5, 0, -28], 22, 0],
	["square_shops", "square", "from_restaurant", [35.5, 0, -52], -45, 4],
	["square_player", "square", "default", [33, 0, -90], 150, -6],
	["square_picnic", "square", "default", [5.2, 0, -58], -40, -6],
	["square_carriage", "square", "default", [13.4, 0, -94], -45, 0],
	["square_cart", "square", "default", [12.3, 0, -31.5], -165, 0],
	["bazaar_street", "bazaar", "default", null, -17, 0],
	["bazaar_middle", "bazaar", "default", [11.3, 0, -52], 8, 3],
	["bazaar_stalls", "bazaar", "default", [9.9, 0, -38], -75, -2],
	["bazaar_plaza", "bazaar", "default", [4, 0, -128], 20, 2],
	["concert", "concert", "default", null, 0, -4],
	["restaurant", "restaurant", "default", null, 0, -8],
	["cafe", "cafe", "default", null, 0, -8],
	["concert_stage", "concert", "default", [0, 0, -9.5], 0, 6],
	["concert_players", "concert", "default", [0, 1.0, -14.6], 0, -4],
	["restaurant_table", "restaurant", "default", [-1.6, 0, 0.6], 60, -10],
	["cafe_bar", "cafe", "default", [0.6, 0, -0.2], 30, -6],
	["atashgah_hill", "atashgah", "default", null, -20, 6],
	["atashgah_booth", "atashgah", "default", [3.5, 0, 72], -20, 0],
	["atashgah_path", "atashgah", "default", [50.5, 4.2, 20], 20, 2],
	["atashgah_top", "atashgah", "default", [1.5, 26, 10.4], 10, -2],
	["atashgah_view", "atashgah", "default", [-7, 26, 6.0], 100, -12],
	["drive_street", "drive", "default", null, 0, 4],
]


func _ready() -> void:
	var folder: String = OS.get_cmdline_user_args()[0]
	var main: Node3D = MAIN.instantiate()
	add_child(main)
	await get_tree().create_timer(1.5).timeout
	# Ignore the real mouse and keyboard, so someone using the computer cannot
	# turn the camera or walk away mid-shot.
	main.camera_rig.set_process_unhandled_input(false)
	main.hud.set_process(false)
	main.hud.set_process_input(false)
	main.hud.set_process_unhandled_input(false)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var only := Array(OS.get_cmdline_user_args().slice(1))
	for shot: Array in SHOTS:
		if only and not only.any(func(word: String) -> bool: return shot[0].contains(word)):
			continue
		if main.current_zone.zone_id != shot[1]:
			main.travel(shot[1], shot[2])
			await get_tree().create_timer(1.5).timeout
		if shot[3]:
			main.player.teleport(GameData.to_vector3(shot[3]) + Vector3.UP * 0.05, 0)
		main.hud.visible = false
		main.player.model.rotation.y = deg_to_rad(shot[4])
		main.camera_rig.snap(deg_to_rad(shot[4]))
		main.camera_rig.pitch = deg_to_rad(shot[5])
		main.hud.touch_controls.visible = shot[0] == "square_north"
		await get_tree().create_timer(0.4).timeout
		var frames := Engine.get_frames_drawn()
		var began := Time.get_ticks_usec()
		await get_tree().create_timer(1.0).timeout
		var fps := (Engine.get_frames_drawn() - frames) * 1e6 / (Time.get_ticks_usec() - began)
		print("%-20s %5.0f fps  %4d draw calls  %6d triangles" % [shot[0], fps,
				Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
		# macOS pauses drawing when the window is hidden, so draw one frame by hand.
		RenderingServer.force_draw()
		get_viewport().get_texture().get_image().save_png(folder.path_join(shot[0] + ".png"))
	get_tree().quit()
