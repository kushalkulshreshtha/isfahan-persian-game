class_name Persian
## Persian digits and spoken prices, built from data/phrases.json.


static func digits(number: int) -> String:
	var result := ""
	for character in str(number):
		result += String.chr(0x06F0 + character.to_int())
	return result


## A line of dialogue for a price, with n from 1 to 20. The unit is "price" for
## thousands of toman, or "price_million" for rugs.
static func price_line(n: int, voice := "woman", unit := "price") -> Dictionary:
	var pattern: Dictionary = GameData.phrases[unit]
	var word: Dictionary = GameData.phrases.numbers[str(n)]
	return {
		"id": "price", "audio_id": "price_%s_%d%s" % ["thousand" if unit == "price" else "million", n, "" if voice == "woman" else "_man"], "needs_review": true,
		"colloquial": pattern.colloquial.replace("{n}", word.persian),
		"formal": pattern.formal.replace("{n}", word.persian),
		"translit": _sentence(pattern.translit.replace("{n}", word.translit)),
		"english": pattern.english.replace("{n}", str(n)),
	}


## For menus and bills, such as "۹ هزار تومن".
static func price_label(n: int, unit := "price") -> String:
	return GameData.phrases[unit].colloquial.replace("{n}", digits(n))


## Fills a line's pattern with the picked items. "{dish}" is replaced by the
## picked item whose kind is "dish", and so on.
static func order_line(line: Dictionary, items: Array) -> Dictionary:
	var made := line.duplicate(true)
	var pattern: Dictionary = made.pattern
	for item: Dictionary in items:
		var mark := "{%s}" % item.kind
		var words: Dictionary = item.get("order", {"persian": item.persian, "translit": item.translit.to_lower(), "english": item.english.to_lower()})
		pattern.colloquial = pattern.colloquial.replace(mark, words.persian)
		pattern.formal = pattern.formal.replace(mark, words.get("formal", words.persian))
		pattern.translit = pattern.translit.replace(mark, words.translit)
		pattern.english = pattern.english.replace(mark, words.english)
		made.audio_id += "_" + item.id
	for key: String in pattern:
		made[key] = pattern[key]
	made.english = _sentence(made.english)
	return made


static func _sentence(words: String) -> String:
	return words.left(1).to_upper() + words.substr(1)
