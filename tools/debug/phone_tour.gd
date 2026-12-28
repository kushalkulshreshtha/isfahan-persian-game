extends Node
## Visits the heaviest views on a phone and prints how smoothly each one runs.
## Only the "Phone test" export starts here (see project.godot, main_scene).
## Read the results with: adb logcat -s godot

const VIEWS := [
	["square", "default", [0, 0, -128], 180.0], ["square", "default", [33, 0, -90], 150.0],
	["square", "default", [12.5, 0, 66], 12.0], ["square", "default", [-13, 0, 92], 176.0],
	["bazaar", "default", null, -17.0], ["bazaar", "default", [11.3, 0, -52], 8.0],
	["bazaar", "default", [4, 0, -128], 20.0], ["concert", "default", null, 0.0],
	["restaurant", "default", null, 0.0], ["cafe", "default", null, 0.0], ["atashgah", "default", null, -20.0],
	["atashgah", "default", [-7, 26, 6], 100.0], ["drive", "default", null, 0.0],
]
const SECONDS := 6.0


func _ready() -> void:
	DisplayServer.screen_set_keep_on(true)
	var main: Node3D = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await get_tree().create_timer(4.0).timeout
	print("TOUR gpu=%s screen=%s refresh=%.0f" % [RenderingServer.get_video_adapter_name(), DisplayServer.window_get_size(), DisplayServer.screen_get_refresh_rate()])
	for lap in 2:        # The second lap shows whether warming up slows it down.
		for view: Array in VIEWS:
			main.travel(view[0], view[1])
			await get_tree().create_timer(2.5).timeout
			if view[2] != null:
				main.player.teleport(GameData.to_vector3(view[2]) + Vector3.UP * 0.05, deg_to_rad(view[3]))
			main.camera_rig.snap(deg_to_rad(view[3]))
			await get_tree().create_timer(1.0).timeout
			await _measure("lap %d %s %s" % [lap + 1, view[0], view[2] if view[2] != null else "start"])
	print("TOUR done")


func _measure(what: String) -> void:
	var times: Array[float] = []
	var total := 0.0
	var last := Time.get_ticks_usec()
	while total < SECONDS:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		times.append((now - last) / 1000.0)
		total += (now - last) / 1000000.0
		last = now
	times.sort()
	print("TOUR %-34s average %.0f fps, slowest 1%% %.1f ms, %d draw calls, %d MB video memory" % [what, times.size() / total,
			times[int(times.size() * 0.99)], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576])
