extends Room
## The rug shop: rugs on every wall, folded in piles and rolled in the corners.

const PATTERNS := ["rug_red", "rug_navy", "rug_cream", "rug_turquoise", "rug_green"]


func _build() -> void:
	_build_shell(["room_plain", "room_plain", "room_plain", "room_plain", "room_plain"],
			["room_plain", "room_plain", "room_plain", "room_window"], "stone",
			[[-2.4, -1.5], [2.4, -1.5], [-2.4, 2.2], [2.4, 2.2]])
	for i in 5:
		_hang(PATTERNS[i], Vector3((i - 2) * 2.4, 2.35, -HALF_Z + 0.09), 0.0)
	for i in 3:
		for side: float in [-1.0, 1.0]:
			_hang(PATTERNS[(i * 2 + (1 if side > 0.0 else 3)) % 5], Vector3(side * (HALF_X - 0.09), 2.35, (i - 1.5) * 2.5), -side * PI / 2.0)
	for pile: Array in [[-4.9, -3.6, 0.0], [4.9, -3.6, 0.0], [5.2, 0.2, PI / 2.0], [-2.4, -4.0, 0.0]]:
		furniture("rug_pile", Vector3(pile[0], 0, pile[1]), pile[2], Vector3(1.5, 0.8, 1.0))
	for side: float in [-1.0, 1.0]:
		furniture("rug_rolls", Vector3(side * 5.5, 0, 3.9), -side * PI / 2.0, Vector3(1.6, 1.8, 0.7))
	furniture("cafe_table", Vector3(2.9, 0, -3.6), 0.0, Vector3(0.7, 0.76, 0.7))
	add("tea_tray", Vector3(2.9, 0.75, -3.6))
	finish()
	Assets.rug(self, "rug_turquoise", Vector3(0, 0.012, 1.3), Vector2(2.4, 3.6))
	Assets.rug(self, "rug_cream", Vector3(-3.1, 0.014, 0.4), Vector2(2.0, 3.0), 0.12)
	Assets.rug(self, "rug_red", Vector3(3.1, 0.013, 0.9), Vector2(2.0, 3.0), -0.08)


func _hang(id: String, at: Vector3, yaw: float) -> void:
	var rug := Assets.rug(self, id, at, Vector2(1.7, 2.55))
	rug.basis = Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, PI / 2.0)
