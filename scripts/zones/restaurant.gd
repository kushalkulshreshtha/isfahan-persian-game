extends Room
## The restaurant: four tables, a carpeted takht and a samovar.


func _build() -> void:
	_build_shell(["room_niche", "room_window", "room_niche", "room_window", "room_niche"],
			["room_niche", "room_window", "room_window", "room_niche"], "paving",
			[[-3.6, -1.5], [3.6, -1.5], [-3.6, 1.5], [3.6, 1.5], [0, -3.6]])
	for x: float in [-3.6, 3.6]:
		for z: float in [-1.5, 1.5]:
			var table := Vector3(x, 0, z)
			furniture("dining_table", table, PI / 2.0, Vector3(1.4, 0.76, 0.9))
			for side: float in [-1.0, 1.0]:
				furniture("chair", table + Vector3(0, 0, side * 0.95), 0.0 if side < 0.0 else PI, Vector3(0.45, 0.9, 0.45))
			var top := table + Vector3.UP * 0.766
			add("bread_basket", top + Vector3(0.22, 0, 0.05), x)
			# The table in the near left corner is kept free for the player.
			if z < 0.0 or x > 0.0:
				add("drink_jug", top + Vector3(-0.25, 0, 0.0), z)
				add("kebab_plate", top + Vector3(0.05, 0, -0.42), 0.3)
				add("stew_bowl", top + Vector3(-0.24, 0, 0.30))
				add("tea_tray", top + Vector3(0.02, 0, 0.42), 1.0)

	furniture("takht", Vector3(0, 0, -3.8), 0.0, Vector3(3.6, 0.44, 1.9))
	add("tea_tray", Vector3(0, 0.44, -3.7))
	add("bread_basket", Vector3(0.05, 0.44, -3.2))
	furniture("dining_table", Vector3(5.5, 0, 4.2), 0.0, Vector3(1.4, 0.76, 0.9))
	add("samovar", Vector3(5.3, 0.766, 4.2), PI + 0.4)
	add("tea_tray", Vector3(5.8, 0.766, 4.1), 2.0)
	furniture("pot_plant", Vector3(-5.7, 0, 4.4), 0.0, Vector3(0.5, 1.2, 0.5))
	furniture("pot_plant", Vector3(-5.7, 0, -4.4), 1.0, Vector3(0.5, 1.2, 0.5))
	furniture("pot_plant", Vector3(5.7, 0, -4.4), 2.0, Vector3(0.5, 1.2, 0.5))
	finish()
	Assets.rug(self, "rug_green", Vector3(-3.6, 0.012, 0), Vector2(2.6, 6.0))
	Assets.rug(self, "rug_green", Vector3(3.6, 0.012, 0), Vector2(2.6, 6.0))
	Assets.rug(self, "rug_navy", Vector3(0, 0.012, 0.9), Vector2(2.2, 3.3))
