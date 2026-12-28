class_name Assets
## Hands out generated models and materials.
##
## Models are looked up by id in assets/manifest.json. To swap one for a
## hand-made version, change its "output" path there; no code changes.

static var _models: Dictionary = {}
static var _materials: Dictionary = {}
static var _looks: Dictionary = {}
static var _palette: Dictionary = {}
static var _entries: Dictionary = {}


## Small things: too far away to notice beyond this many metres, and their
## shadows are not worth a second drawing.
const SMALL := {"lantern": 45.0, "bench": 90.0, "planter": 90.0, "spray": 140.0, "flower_bed": 130.0,
	"lamp_post": 130.0, "awning": 170.0, "shop_window": 150.0, "shop_shutter": 150.0, "shop_door": 150.0}


## Roofs, seen only from below: their back faces must block the sun too.
const ROOFS := ["vault", "vault_skylight", "bazaar_bay"]
const SHADOWLESS := ["skylight_cap", "light_shaft"]


## Places many copies of a model with one draw call per material.
static func place_many(parent: Node3D, id: String, transforms: Array[Transform3D]) -> void:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = model(id)
	multimesh.instance_count = transforms.size()
	for i in transforms.size():
		multimesh.set_instance_transform(i, transforms[i])
	var instance := MultiMeshInstance3D.new()
	instance.name = id
	instance.multimesh = multimesh
	if SMALL.has(id):
		instance.visibility_range_end = SMALL[id]
		if not id in ["bench", "lamp_post", "awning"]:
			instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if id in ROOFS:
		instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	elif id in SHADOWLESS:
		instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(instance)


## Places one copy of a model.
static func place(parent: Node3D, id: String, at: Vector3, yaw := 0.0) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = id
	instance.mesh = model(id)
	instance.position = at
	instance.rotation.y = yaw
	parent.add_child(instance)
	return instance


## A patterned rug lying flat: size is width by length in metres.
static func rug(parent: Node3D, id: String, at: Vector3, size: Vector2, yaw := 0.0) -> MeshInstance3D:
	var top := PlaneMesh.new()
	top.size = size
	top.material = material(id)
	var instance := MeshInstance3D.new()
	instance.mesh = top
	instance.position = at
	instance.rotation.y = yaw
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(instance)
	return instance


## The mesh for a manifest id, with its real materials applied.
static func model(id: String) -> Mesh:
	if _models.has(id):
		return _models[id]
	_load_tables()
	var info: Dictionary = _entries[id]
	var scene: Node = load("res://" + info.output).instantiate()
	var holder: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	var mesh: Mesh = holder.mesh
	scene.free()
	for i in mesh.get_surface_count():
		if info.has("moves"):
			mesh.surface_set_material(i, Person.living_material(info.moves))
			continue
		# The models only carry material names. The looks live in materials.json.
		mesh.surface_set_material(i, material(mesh.surface_get_material(i).resource_name, info.get("ao", "")))
	_models[id] = mesh
	return mesh


## The manifest entry itself, for things with extra data.
static func entry(id: String) -> Dictionary:
	_load_tables()
	return _entries[id]


## `ao` is an optional baked shadow image belonging to one model.
static func material(id: String, ao := "") -> Material:
	_load_tables()
	var key := id + "|" + ao
	if not _materials.has(key):
		_materials[key] = _make_material(_looks[id], ao)
		_materials[key].resource_name = id
	return _materials[key]


## For a plain rectangle, whose UVs run 0 to 1 instead of in metres.
static func stretched_material(id: String, size: Vector2) -> StandardMaterial3D:
	var made: StandardMaterial3D = material(id).duplicate()
	made.uv1_scale = Vector3(size.x, size.y, 1) / float(_looks[id].metres)
	return made


static func _make_material(look: Dictionary, ao: String) -> Material:
	if look.has("shader"):
		var custom := ShaderMaterial.new()
		custom.shader = load(look.shader)
		for map: String in look.get("maps", {}):
			custom.set_shader_parameter(map, load(look.maps[map]))
		return custom
	var made := StandardMaterial3D.new()
	# Keeps surfaces crisp when seen at a shallow angle, like a long pavement.
	made.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	made.roughness = look.get("roughness", 1.0)
	made.metallic = look.get("metallic", 0.0)
	if look.has("palette"):
		made.albedo_color = Color(_palette[look.palette])
	elif look.has("colour"):
		made.albedo_color = Color(look.colour)

	if look.has("texture"):
		var path: String = "res://assets/textures/" + look.texture
		made.uv1_scale = Vector3.ONE / float(look.metres)
		made.albedo_texture = load(path + "_albedo.png")
		if ResourceLoader.exists(path + "_orm.png"):
			var orm: Texture2D = load(path + "_orm.png")
			made.normal_enabled = true
			made.normal_texture = load(path + "_normal.png")
			made.roughness_texture = orm
			made.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
			made.metallic = 1.0
			made.metallic_texture = orm
			made.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
			made.ao_enabled = true
			made.ao_texture = orm
			made.ao_light_affect = 0.3
	if ao != "":
		made.ao_enabled = true
		made.ao_texture = load("res://" + ao)
		made.ao_on_uv2 = true
		# Real shade also dims sunlight a little, through less bounced light.
		made.ao_light_affect = 0.3
	if look.has("glow"):
		made.emission_enabled = true
		made.emission = Color(look.glow)
		made.emission_energy_multiplier = look.glow_strength
	if look.get("two_sided", false):
		made.cull_mode = BaseMaterial3D.CULL_DISABLED
	if look.get("cutout", false):
		made.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		made.alpha_scissor_threshold = 0.4
	return made


static func _load_tables() -> void:
	if _looks.is_empty():
		_looks = GameData.load_json("res://data/materials.json")
		_palette = GameData.load_json("res://assets/palette.json")
		for item: Dictionary in GameData.load_json("res://assets/manifest.json").assets:
			_entries[item.id] = item
