extends Node
## Autoload: remembers stamps and settings between sessions. "user://" is a
## private folder Godot provides on every platform.

signal changed

## Tests point this at another file, so they never touch real progress.
var path := "user://save.json"
var stamps: Dictionary = {}          # Scenario id -> date of the stamp
var deals: Dictionary = {}           # Scenario id -> how good the bargain was
var photos: Array = []               # Ids of landmarks, each with a picture beside the save file
var words: Array = []                # Ids of signs the player has read
var marker: Array = []               # [x, z] of a place somebody pointed out; not saved
var settings := {"english": true, "formal": false}


func _enter_tree() -> void:
	if FileAccess.file_exists(path):
		var saved := GameData.load_json(path)
		stamps = saved.get("stamps", {})
		deals = saved.get("deals", {})
		photos = saved.get("photos", [])
		words = saved.get("words", [])
		settings.merge(saved.get("settings", {}), true)


func use_test_file() -> void:
	path = "user://test_save.json"
	stamps = {}
	photos = []
	words = []
	deals = {}
	marker = []
	settings = {"english": true, "formal": false}


func add_stamp(scenario_id: String) -> void:
	stamps[scenario_id] = Time.get_date_string_from_system()
	_write()


func add_deal(id: String, quality: String) -> void:
	deals[id] = quality
	_write()


func add_word(sign_id: String) -> void:
	if not words.has(sign_id):
		words.append(sign_id)
		_write()


func add_photo(id: String, image: Image) -> Texture2D:
	image.resize(960, 960 * image.get_height() / image.get_width())
	DirAccess.make_dir_recursive_absolute(photo_path(id).get_base_dir())
	image.save_jpg(photo_path(id), 0.85)
	if not photos.has(id):
		photos.append(id)
	_write()
	return ImageTexture.create_from_image(image)


func photo_path(id: String) -> String:
	return path.get_basename() + "_photos/%s.jpg" % id


func set_setting(key: String, value: bool) -> void:
	settings[key] = value
	_write()


func _write() -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify({"stamps": stamps, "settings": settings, "photos": photos, "deals": deals, "words": words}))
	else:
		push_warning("Could not save progress")
	changed.emit()
