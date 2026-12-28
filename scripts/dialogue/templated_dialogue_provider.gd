class_name TemplatedDialogueProvider
extends DialogueProvider
## Walks through the "steps" of a file in data/scenarios/. Each step names the
## step after it, so conversations can branch and join again.

const OPTIONS := 3

static var latest: TemplatedDialogueProvider      # For the automatic tests

var _scenario: Dictionary
var _step: Dictionary
var _lines: Dictionary = {}
var _retry := false
var _picked: Array = []              # Ids chosen from the menu, or places asked about
var _offered: Array[Dictionary] = []
var _tried: Array[String] = []       # Wrong answers already given to this question


func begin(scenario: Dictionary) -> void:
	latest = self
	_scenario = scenario
	_step = {}
	for line: Dictionary in scenario.lines:
		_lines[line.id] = line


func next_turn(answer: Variant = null) -> Dictionary:
	var next: String = _scenario.first
	var goal := ""
	if _retry:
		# "Sorry?" has been said, so offer the same choice again.
		_retry = false
		return {"kind": "choose", "options": _offered, "tried": _tried}
	if _step:
		if _step.kind == "order" and answer:
			_picked = answer
		goal = _step.get("goal", "")
		next = _step.get("next", "")
		if _step.kind == "haggle" and answer != true:
			next = _step.lost
			goal = ""
		if _step.kind == "act":
			next = _step.next_by_act.get(answer, next)
		for id: String in _picked:
			next = _step.get("next_by_item", {}).get(id, next)
		if _step.kind == "choose":
			next = ""
			for option: Dictionary in _step.right:
				if option.line == answer:
					next = option.next
					goal = option.get("goal", "")
			if next == "":
				# Not a fitting reply: stay on this step and let the player retry.
				_retry = true
				_tried.append(answer)
				return {"kind": "sorry"}
	_step = _scenario.steps[next]
	var turn := _step.duplicate(true)
	turn.goal_done = goal
	if _step.has("line"):
		turn.line = _lines[_step.line]
	if _step.kind == "choose":
		_offered = _options()
		_tried = []
		turn.options = _offered
	return turn


## The fitting lines plus wrong ones, which are the player's lines from other
## points of the same conversation. "avoid" lists lines that would also make
## sense here, so they are never offered as wrong.
func _options() -> Array[Dictionary]:
	var options: Array[Dictionary] = []
	for option: Dictionary in _step.right:
		options.append(_lines[option.line])
	var others: Array[Dictionary] = []
	for line: Dictionary in _scenario.lines:
		if line.speaker == "player" and not options.has(line) and not _step.get("avoid", []).has(line.id):
			others.append(line)
	others.shuffle()
	while options.size() < OPTIONS and others:
		options.append(others.pop_back())
	options.shuffle()
	return options
