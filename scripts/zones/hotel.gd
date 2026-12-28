extends Room
## The hotel lobby: a reception desk with a board of keys, and sofas.


func _build() -> void:
	_build_shell(["room_window", "room_plain", "room_plain", "room_plain", "room_window"],
			["room_niche", "room_window", "room_niche", "room_window"], "paving",
			[[-1.2, -2.9], [1.2, -2.9], [-4.4, 0.0], [4.4, 0.0]])
	furniture("reception_desk", Vector3(0, 0, -2.9), 0.0, Vector3(4.1, 1.3, 0.9))
	add("key_board", Vector3(0, 0, -4.98))
	for side: float in [-1.0, 1.0]:
		furniture("sofa", Vector3(side * 5.45, 0, 0.05), -side * PI / 2.0, Vector3(2.2, 0.9, 0.9))
		furniture("cafe_table", Vector3(side * 4.0, 0, 0.05), 0.0, Vector3(0.7, 0.76, 0.7))
		furniture("pot_plant", Vector3(side * 5.7, 0, -4.4), side, Vector3(0.5, 1.2, 0.5))
		furniture("pot_plant", Vector3(side * 5.7, 0, 4.4), side + 1.0, Vector3(0.5, 1.2, 0.5))
	add("tea_tray", Vector3(-4.0, 0.75, 0.05))
	add("coffee_cup", Vector3(4.0, 0.75, 0.05))
	furniture("suitcase", Vector3(-3.3, 0, -2.2), 0.3, Vector3(0.6, 0.7, 0.3))
	finish()
	Assets.rug(self, "rug_navy", Vector3(0, 0.012, 0.9), Vector2(2.6, 3.9))
