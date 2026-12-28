extends Node3D
## Photographs people in a row, to check faces, clothes and movements.
## godot res://tools/debug/people_sheet.tscn -- <folder> looks | moves | faces

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var ids: Array = []
	for entry: Dictionary in GameData.load_json("res://assets/manifest.json").assets:
		if entry.type == "person":
			ids.append(entry.id)
	var zone := Zone.new()
	add_child(zone)
	zone._add_lighting(GameData.world.lighting.golden_hour)
	var floor_plane := MeshInstance3D.new()
	floor_plane.mesh = PlaneMesh.new()
	floor_plane.mesh.size = Vector2(60, 60)
	floor_plane.mesh.material = Assets.stretched_material("paving", Vector2(60, 60))
	add_child(floor_plane)
	var camera := Camera3D.new()
	add_child(camera)
	var mode: String = args[1]
	var row: Array = ids
	if mode == "moves":
		row = ["idle", "walk", "walk", "jog", "jog", "talk", "wave", "give", "sit", "sit_floor", "santur", "tar", "tombak"]
	if mode == "close":
		row = ["traveller", "man_2", "barista", "elder", "woman_1", "woman_2", "waitress"]
	var phases := [0.1, 0.0, 0.25, 0.0, 0.2, 0.3, 0.2, 0.5, 0.2, 0.2, 0.1, 0.1, 0.1]
	var gap := 0.36 if mode == "close" else (0.42 if mode == "faces" else 0.95)
	for i in row.size():
		var person := Person.create("traveller", row[i]) if mode == "moves" else Person.create(row[i])
		person.position.x = (i - (row.size() - 1) / 2.0) * gap
		person.rotation.y = PI + (0.5 if mode == "moves" else (0.25 if i % 2 else -0.25))
		add_child(person)
		person.play(person.move, phases[i % phases.size()])
		person.set_awake(false)
	camera.fov = 24
	var wide := row.size() * gap
	camera.position = Vector3(0, 1.62 if mode == "faces" else 1.1, wide * 0.95 + 0.3)
	if mode == "close":
		camera.position = Vector3(0, 1.62, wide * 0.93)
	elif mode != "faces":
		camera.rotation.x = -0.02
	for i in 12:
		await get_tree().process_frame
	RenderingServer.force_draw()
	get_viewport().get_texture().get_image().save_png(args[0] + "/people_%s.png" % mode)
	get_tree().quit()
