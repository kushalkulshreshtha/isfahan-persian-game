class_name DialogueProvider
extends RefCounted
## Decides what happens next in a conversation. The rest of the game only sees
## "turns", so a scripted conversation and an AI one can use the same screens.
##
## A turn is a Dictionary with a "kind": say, choose, menu, order, stage, note,
## price, pay, sorry or end. See TemplatedDialogueProvider for their contents.


func begin(_scenario: Dictionary) -> void:
	pass


## `answer` is the player's reply to the previous turn, or null if it needed none.
## Callers use `await`, because an AI provider will have to wait for a server.
func next_turn(_answer: Variant = null) -> Dictionary:
	return {"kind": "end"}
