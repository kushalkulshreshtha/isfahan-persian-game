extends Node
## Autoload: plays voices, effects and background sound. Every sound is
## optional: a missing file is simply silent.

const FOLDERS := ["res://audio/phrases/%s.mp3", "res://audio/effects/%s.wav"]

var _voice := AudioStreamPlayer.new()
var _background := AudioStreamPlayer.new()
var _effects: Array[AudioStreamPlayer] = []


func _ready() -> void:
	add_child(_voice)
	add_child(_background)
	for i in 4:
		_effects.append(AudioStreamPlayer.new())
		add_child(_effects[i])


func _exit_tree() -> void:
	_background.stop()
	_background.stream = null


func has(id: String) -> bool:
	return _path(id) != ""


## Speaks one line, cutting off the line before it.
func speak(audio_id: String) -> void:
	_voice.stop()
	if has(audio_id):
		_voice.stream = load(_path(audio_id))
		_voice.play()


## Seconds until the line now playing has been said.
func speech_time() -> float:
	return maxf(_voice.stream.get_length(), 0.5) if _voice.stream else 0.0


func hush() -> void:
	_voice.stop()


func effect(id: String, volume_db := 0.0, pitch := 1.0) -> void:
	if not has(id):
		return
	for player in _effects:
		if not player.playing:
			player.stream = load(_path(id))
			player.volume_db = volume_db
			player.pitch_scale = pitch
			player.play()
			return


## Real music from audio/music/manifest.json, or the placeholder while that slot
## is empty.
func music(id: String, placeholder: String) -> void:
	background(placeholder)
	for track: Dictionary in GameData.load_json("res://audio/music/manifest.json").tracks:
		if track.id == id and track.file != "" and ResourceLoader.exists("res://" + track.file):
			_background.stream = load("res://" + track.file)
			_background.play()


## Plays a song once, in place of the background sound.
func song(file: String) -> void:
	_background.stop()
	if ResourceLoader.exists("res://" + file):
		_background.stream = load("res://" + file)
		_background.volume_db = -3.0
		_background.play()


## Seconds into the song, or -1 when it is over.
func song_time() -> float:
	if not _background.playing:
		return -1.0
	return _background.get_playback_position() + AudioServer.get_time_since_last_mix()


## The endless background sound of a place. "" means silence.
func background(id: String, volume_db := -14.0) -> void:
	_background.stop()
	if id != "" and has(id):
		_background.stream = load(_path(id))
		_background.volume_db = volume_db
		_background.play()


func _path(id: String) -> String:
	for folder: String in FOLDERS:
		if ResourceLoader.exists(folder % id):
			return folder % id
	return ""
