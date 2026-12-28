extends Node3D
## Measures what a crowd costs: godot --disable-vsync res://tools/debug/crowd_cost.tscn
func _ready() -> void:
	var camera := Camera3D.new()
	camera.position = Vector3(0, 2, 12)
	add_child(camera)
	var light := DirectionalLight3D.new()
	light.rotation_degrees.x = -50
	add_child(light)
	await _measure("empty")
	var people: Array[Person] = []
	for i in 30:
		var p := Person.create("man_1", "walk")
		p.position = Vector3(i % 10 - 5, 0, -(i / 10) * 2)
		add_child(p)
		people.append(p)
	await _measure("30 people, no shadow")
	light.shadow_enabled = true
	await _measure("30 people, shadow")
	for p in people: p.set_awake(false)
	await _measure("30 frozen, shadow")
	light.shadow_enabled = false
	for p in people: p.set_awake(true); p.visible = false
	await _measure("30 hidden but animating")
	get_tree().quit()

func _measure(what: String) -> void:
	for i in 40: await get_tree().process_frame
	var start := Time.get_ticks_usec()
	for i in 200: await get_tree().process_frame
	print("%-26s %.2f ms a frame" % [what, (Time.get_ticks_usec() - start) / 200000.0])
