extends Building
## Only the apartment and the bare shell round it, so a picture of it takes seconds.


func _build_lobby() -> void:
	pass


func _build_corridor() -> void:
	pass


func _build_exam() -> void:
	pass


func _build_kitchen() -> void:
	pass


func _build_store() -> void:
	pass


func _build_upstairs() -> void:
	HeroLiving.fall(self)


func _build_outside() -> void:
	_zone = &"outside"
	ground_box = _box(Vector3(-30, -0.5, 14.1), Vector3(46, 0.0, 46), &"ground", true, SUN_LAYERS, false)


func _update_drips(_d: float) -> void:
	pass


func _update_ambience(_d: float) -> void:
	pass
