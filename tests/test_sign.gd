extends RefCounted
## Checks for src/world/canopy_sign.gd. The game under test runs with every switch off, so the sign is made here,
## looked at and thrown away. Called by run_tests.gd (`t`).

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== sign on the canopy")
	var b := Game.building
	if Extras.on(&"sign"):      # a run with the extras on: it hangs there already, and stays
		t.check(b.find_children("CanopySign", "", true, false).size() == 1, "switched on, it is there once")
		return
	t.check(b.find_children("CanopySign", "", true, false).is_empty(), "switched off, there is nothing of it")
	CanopySign.build(b)
	var found := b.find_children("CanopySign", "", true, false)
	t.check(found.size() == 1, "switched on, it is there once")
	if found.is_empty():
		return
	var s := found[0] as CanopySign
	var all := AABB()
	var tris := 0
	for n: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
		tris += n.mesh.surface_get_array_index_len(0) / 3 if n.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_INDEX else n.mesh.surface_get_array_len(0) / 3
		if n.name == &"letters":
			all = n.mesh.get_aabb()
			t.check(n.layers & Building.SUN_LAYERS == Building.SUN_LAYERS and n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON, "the letters throw their shadow, in the torch and in the sun")
	t.check(all.position.x > 2.72 and all.end.x < 6.28 and all.position.y > 2.95 and all.end.y < 3.6 and all.end.z < 15.78, "the letters stand on the lip of the canopy", str(all))
	t.check(tris < 9000, "for less than 9,000 triangles", str(tris))
	# A minute of wind: the loose one moves, a little, and never goes through the bar.
	var was := b.gust
	var there := Game.player.global_position
	Game.player.global_position = Vector3(4.5, 0.05, 18.0)
	var least := 9.0
	var most := -9.0
	for i in 3600:
		b.gust = 1.0 if i % 1200 < 200 else 0.0
		s._process(1.0 / 60.0)
		least = minf(least, s._angle)
		most = maxf(most, s._angle)
	t.check(least >= CanopySign.STOP - 0.0001 and most > 0.01 and most < 0.35, "the loose letter stirs and does not flap", "%.3f to %.3f rad" % [least, most])
	Game.player.global_position = Vector3(4.5, 0.05, -30.0)
	var still := s._angle
	s._process(1.0 / 60.0)
	t.check(s._angle == still, "and rests when nobody is near")
	Game.player.global_position = there
	b.gust = was
	s.get_parent().remove_child(s)
	s.free()
