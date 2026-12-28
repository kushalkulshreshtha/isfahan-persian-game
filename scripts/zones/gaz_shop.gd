extends Room
## The gaz shop: shelves of nougat boxes, a tiled counter and trays of sweets.


func _build() -> void:
	_build_shell(["room_niche", "room_plain", "room_plain", "room_plain", "room_niche"],
			["room_window", "room_niche", "room_niche", "room_window"], "stone",
			[[-1.2, -2.9], [1.2, -2.9], [-4.3, 0.5], [4.3, 0.5]])
	furniture("cafe_counter", Vector3(0, 0, -2.9), 0.0, Vector3(4.1, 1.5, 0.9))
	add("gaz_shelf", Vector3(0, 0, -4.98))
	add("gaz_plate", Vector3(-0.3, 1.08, -2.68))
	for i in 5:
		add("gaz_box", Vector3(-1.75 + (i % 3) * 0.32, 1.08 + (i / 3) * 0.09, -2.9), 0.1 * (i % 2))
	for side: float in [-1.0, 1.0]:
		var table := Vector3(side * 5.2, 0, 0.6)
		furniture("dining_table", table, PI / 2.0, Vector3(1.6, 0.8, 0.9))
		for i in 7:
			add("gaz_box", table + Vector3(-0.16 + (i % 2) * 0.32, 0.765 + (i / 4) * 0.09, -0.45 + (i % 4) * 0.27))
		add("gaz_plate", table + Vector3(0, 0.765, 0.62))
		furniture("pot_plant", Vector3(side * 5.7, 0, 4.4), side, Vector3(0.5, 1.2, 0.5))
	finish()
	Assets.rug(self, "rug_red", Vector3(0, 0.012, 1.0), Vector2(2.0, 3.0))
