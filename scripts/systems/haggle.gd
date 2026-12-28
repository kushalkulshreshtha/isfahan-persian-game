class_name Haggle
extends RefCounted
## The rules of haggling for one rug. Prices are whole numbers from 1 to 20.
##
## The seller opens at two to two and a half times the fair price. Fair steps
## and polite words keep them patient; insulting or repeated offers do not.

const FULL_PATIENCE := 5
const ONLY_ONCE := ["p5", "p7"]          # "Very expensive!" and "Final price?"

var asking: int
var patience := 3
## The player's lines so far, and the best offer.
var said: Array[String] = []
var best_offer := 0

var _fair: int
var _lowest: int


func _init(fair: int) -> void:
	_fair = fair
	_lowest = maxi(1, ceili(fair * 0.9))
	asking = mini(20, roundi(fair * randf_range(2.0, 2.5)))


## Where the number picker starts: just above the last offer.
func suggestion() -> int:
	return clampi(best_offer + 1 if best_offer else asking / 2, 1, asking)


## The player says one of their lines. Returns true if it earns a discount.
func hear(line: String) -> bool:
	var times := said.count(line)
	said.append(line)
	var before := asking
	match line:
		"p5":                                # That's very expensive!
			_come_down(0.25)
		"p8":                                # A bit more discount, please.
			if times < 2:
				_be_patient(1)
				_come_down(0.2)
			else:
				_be_patient(-1)
		"p7":                                # What's your final price?
			_come_down(0.6)
	return asking < before


## The player offers `amount`. Returns true if that makes a deal.
func offer(amount: int) -> bool:
	if amount >= asking:
		return true
	if amount < _fair * 0.5:
		_be_patient(-2)                      # An insult
	elif amount <= best_offer:
		_be_patient(-1)                      # Nothing new
	else:
		_be_patient(1)
		var gap := asking - amount
		asking = maxi(_lowest, asking - ceili(gap * 0.4))
	best_offer = maxi(best_offer, amount)
	return amount >= asking


func quality(paid: int) -> String:
	if paid <= _fair:
		return "great"
	return "fair" if paid <= _fair * 1.4 else "over"


func _be_patient(change: int) -> void:
	patience = clampi(patience + change, 0, FULL_PATIENCE)


## Moves part of the way towards the lowest price they would take.
func _come_down(share: float) -> void:
	asking = maxi(_lowest, asking - ceili((asking - _lowest) * share))
