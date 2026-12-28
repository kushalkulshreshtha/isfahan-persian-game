extends Node3D
## The root of the game. The player, camera and HUD live here for good, while
## zones are swapped underneath them, so only one zone is ever in memory.

signal zone_entered(zone_id: String)

var current_zone: Zone

var _travelling := false
var _spawn_id := ""

@onready var player: Player = $Player
@onready var camera_rig: CameraRig = $CameraRig
@onready var hud: Hud = $Hud


func _ready() -> void:
	hud.look_dragged.connect(camera_rig.add_look)
	hud.panel_toggled.connect(func(open: bool) -> void: player.controls_enabled = not open and not _travelling)
	player.focus_changed.connect(hud.show_prompt)
	player.fell_out_of_world.connect(_respawn)
	travel(GameData.world.start_zone, GameData.world.start_spawn)


## `before_showing` runs while the screen is still black.
func travel(zone_id: String, spawn_id: String, before_showing := Callable()) -> void:
	# Two gates could fire at once, so ignore everything until we arrive.
	if _travelling:
		return
	_travelling = true
	player.controls_enabled = false
	await hud.fade_out()

	if current_zone:
		player.clear_interactables()
		current_zone.queue_free()
		await current_zone.tree_exited
	# load() blocks, which is fine behind a black screen, and works in browsers
	# where background loading threads are not available.
	var scene: PackedScene = load(GameData.world.zones[zone_id].scene)
	current_zone = scene.instantiate()
	add_child(current_zone)
	current_zone.setup(zone_id)
	current_zone.travel_requested.connect(travel)
	current_zone.talk_requested.connect(_talk)
	current_zone.info_requested.connect(hud.show_info)
	_spawn_id = spawn_id
	_respawn()

	# Let physics register the new colliders before showing anything.
	await get_tree().physics_frame
	await get_tree().physics_frame
	if before_showing.is_valid():
		before_showing.call()
	if not camera_rig.held():
		camera_rig.snap(camera_rig.yaw)
	hud.show_zone(zone_id)
	zone_entered.emit(zone_id)
	await hud.fade_in()
	_travelling = false
	player.controls_enabled = not hud.is_panel_open() and not hud.talking


func _talk(talker: Talker) -> void:
	if _travelling or hud.talking:
		return
	await Conversation.new().run(talker, self)


func _respawn() -> void:
	var spawn: Dictionary = GameData.world.zones[current_zone.zone_id].spawns[_spawn_id]
	var yaw := deg_to_rad(spawn.yaw)
	player.teleport(GameData.to_vector3(spawn.position) + Vector3.UP * 0.05, yaw)
	camera_rig.snap(yaw)
