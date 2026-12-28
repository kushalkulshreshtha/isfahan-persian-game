extends Room
## The café: a tiled bar with an espresso machine, and small marble tables.


func _build() -> void:
	_build_shell(["room_window", "room_plain", "room_plain", "room_niche", "room_window"],
			["room_niche", "room_window", "room_niche", "room_window"], "wood",
			[[-2.2, -2.9], [-0.2, -2.9], [4.3, -1.2], [-4.3, 1.2], [4.3, 2.2]])
	furniture("cafe_counter", Vector3(-1.2, 0, -2.9), 0.0, Vector3(4.1, 1.5, 0.9))
	add("back_shelf", Vector3(-1.25, 0, -4.98))
	add("espresso_machine", Vector3(-2.2, 1.08, -2.95), PI)
	add("samovar", Vector3(-1.45, 1.08, -2.9), 0.0)
	add("coffee_cup", Vector3(-0.85, 1.08, -2.65))
	for spot: Array in [[4.3, -1.2], [-4.05, 1.2], [4.3, 2.2]]:
		var table := Vector3(spot[0], 0, spot[1])
		furniture("cafe_table", table, 0.0, Vector3(0.7, 0.76, 0.7))
		for side: float in [-1.0, 1.0]:
			furniture("chair", table + Vector3(side * 0.75, 0, 0), -side * PI / 2.0, Vector3(0.45, 0.9, 0.45))
			add("coffee_cup", table + Vector3(side * 0.18, 0.75, 0.05 * side), 0.0 if side < 0.0 else PI)
	furniture("pot_plant", Vector3(-5.7, 0, 4.4), 0.0, Vector3(0.5, 1.2, 0.5))
	furniture("pot_plant", Vector3(5.7, 0, 4.4), 1.0, Vector3(0.5, 1.2, 0.5))
	furniture("pot_plant", Vector3(1.6, 0, -4.5), 2.0, Vector3(0.5, 1.2, 0.5))
	finish()
	Assets.rug(self, "rug_green", Vector3(0.2, 0.012, 1.4), Vector2(2.0, 3.0))
