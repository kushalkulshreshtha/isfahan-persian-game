extends Node
## Autoload ("singleton"): Godot creates one copy at startup and every script
## can reach it by name, as `GameData`. It holds everything read from data/*.json.

var world: Dictionary
var signs: Dictionary
var phrases: Dictionary
var prices: Dictionary
var scenarios: Dictionary = {}
var _ui: Dictionary


func _enter_tree() -> void:
	world = load_json("res://data/world.json")
	signs = load_json("res://data/signs.json")
	_ui = load_json("res://data/ui_en.json")
	phrases = load_json("res://data/phrases.json")
	prices = load_json("res://data/prices.json")
	for file in DirAccess.get_files_at("res://data/scenarios"):
		if file.ends_with(".json"):
			var scenario := load_json("res://data/scenarios/" + file)
			scenarios[scenario.id] = scenario


## Returns an English UI string. A missing key shows up as the key itself.
func text(key: String) -> String:
	if not _ui.has(key):
		push_warning("Missing UI string: " + key)
	return _ui.get(key, key)


static func load_json(path: String) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if parsed is Dictionary:
		return parsed
	push_error("Could not read a JSON object from " + path)
	return {}


## JSON has no vector type, so positions are stored as [x, y, z].
static func to_vector3(list: Array) -> Vector3:
	return Vector3(list[0], list[1], list[2])
