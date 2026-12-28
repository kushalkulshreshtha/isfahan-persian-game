class_name Zone
extends Node3D
## Base for every zone and interior. A zone scene builds its own geometry in
## _build(). Lighting, gates and spawn points come from data/world.json.

signal travel_requested(zone_id: String, spawn_id: String)
signal talk_requested(talker: Talker)
signal info_requested(title: String, text: String)

var zone_id := ""


func setup(id: String) -> void:
	zone_id = id
	var config: Dictionary = GameData.world.zones[id]
	_add_lighting(GameData.world.lighting[config.lighting])
	_build()
	for gate_config: Dictionary in config.gates:
		var gate := Gate.new()
		add_child(gate)
		gate.setup(gate_config)
		gate.used.connect(func() -> void: travel_requested.emit(gate_config.to, gate_config.spawn))

	for info_config: Dictionary in config.get("info", []):
		var point := InfoPoint.new()
		add_child(point)
		point.setup(info_config)
		point.opened.connect(info_requested.emit)
	for sign_config: Dictionary in config.get("signs", []):
		var post := Node3D.new()
		post.position = GameData.to_vector3(sign_config.position)
		post.rotation_degrees.y = sign_config.yaw
		add_child(post)
		SignBoard.add(post, sign_config)
	Crowd.add(self, config)
	if config.has("music"):
		Sound.music(config.music, config.sound)
	else:
		Sound.background(config.get("sound", ""))


## Override in each zone.
func _build() -> void:
	pass


func _add_lighting(preset: Dictionary) -> void:
	var environment := Environment.new()
	environment.adjustment_enabled = true
	environment.adjustment_saturation = 0.88
	environment.adjustment_contrast = 1.06
	if preset.has("panorama"):
		# The sky picture also lights the scene: shadows pick up its blue, and
		# glazed tiles reflect it.
		var picture := PanoramaSkyMaterial.new()
		picture.panorama = load(preset.panorama)
		environment.sky = Sky.new()
		environment.sky.sky_material = picture
		environment.background_mode = Environment.BG_SKY
		environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
		if preset.get("ambient_from_colour", false):
			# Under a roof the sky should be seen, but not light everything blue.
			environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
			environment.ambient_light_color = Color(preset.ambient)
	else:
		environment.background_mode = Environment.BG_COLOR
		environment.background_color = Color(preset.sky)
		environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		environment.ambient_light_color = Color(preset.ambient)
	environment.ambient_light_energy = preset.ambient_energy
	# Filmic tone mapping rolls off bright areas instead of clipping them to white.
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.tonemap_white = 2.4
	if preset.fog > 0.0:
		environment.fog_enabled = true
		environment.fog_light_color = Color(preset.sky)
		environment.fog_density = preset.fog
		# The sky picture already has its own haze.
		environment.fog_sky_affect = 0.0
	var world_environment := WorldEnvironment.new()
	world_environment.environment = environment
	add_child(world_environment)

	if preset.sun_energy > 0.0:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(preset.sun_angle[0], preset.sun_angle[1], 0)
		sun.light_color = Color(preset.sun_color)
		sun.light_energy = preset.sun_energy
		# Softer sun glints, so glazed tiles shine without going pure white.
		sun.light_specular = 0.35
		sun.shadow_enabled = true
		# One shadow map over a short distance: the cheapest option for phones.
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		sun.directional_shadow_max_distance = 60.0
		add_child(sun)
