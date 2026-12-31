extends RefCounted
## Checks for the yard under the real sky (src/world/yard_sky.gd, extra "heavens"). Called by run_tests.gd (`t`).

const PLACE := "res://src/world/yard_sky.gd"


func run(t: Node) -> void:
	print("\n== the yard under the real sky")
	var yard: Node = t.b.get_node_or_null(^"YardSky")
	var zone: Node3D = t.b._zones[&"outside"]
	t.check((yard != null) == Extras.on(&"heavens"), "the yard's own part of the real sky is there with the extra, and only then")
	if yard == null:
		t.check(zone.get_node(^"Forest").visible and zone.get_node_or_null(^"Haze") == null, "without it the wood is the old one, and nothing is added to the yard")
	else:
		t.check(not zone.get_node(^"Forest").visible and yard.beams.size() >= 14, "with it the wood has its gap to the west, and every opening its beam", "%d beams" % yard.beams.size())
		var triangles := 0
		for n in yard.find_children("*", "GeometryInstance3D", true, false):
			var g := n as GeometryInstance3D
			if g.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				continue
			if g is MultiMeshInstance3D:
				triangles += (g as MultiMeshInstance3D).multimesh.instance_count * (g as MultiMeshInstance3D).multimesh.mesh.get_faces().size() / 3
			else:
				for s in (g as MeshInstance3D).mesh.get_surface_count():
					triangles += (g as MeshInstance3D).mesh.surface_get_array_index_len(s) / 3
		t.check(triangles > 2000 and triangles < 260000, "what the yard throws shadows with stays affordable", "%d triangles" % triangles)
	var it: GDScript = load(PLACE)
	var thick := 0.0
	var at := 0.0
	var thin := 9.0
	for i in 240:
		var m: Vector2 = it.mist(i * 0.1)
		thin = minf(thin, m.x)
		if m.x > thick:
			thick = m.x
			at = i * 0.1
	t.check(at > 5.0 and at < 8.5 and thin > 0.4, "the mist is thickest at dawn and never quite gone", "%.2f at %.1f, %.2f at the least" % [thick, at, thin])
	var was := [Heavens.hour, Heavens.day]
	var holes: Array[Dictionary] = it.openings(t.b)
	var got := {}
	for hour: float in [12.0, 16.5, 8.0]:
		Heavens.hour = hour
		Heavens.day = 0
		Heavens.work_out()
		got[hour] = holes.map(func(o: Dictionary) -> float: return it.gets_in(o, Heavens.sun_dir))
	Heavens.hour = was[0]
	Heavens.day = was[1]
	Heavens.work_out()
	var front := holes.find_custom(func(o: Dictionary) -> bool: return o.outward.z > 0.9 and not o.has("door"))
	var left := holes.find_custom(func(o: Dictionary) -> bool: return o.outward.x < -0.9)
	var right := holes.find_custom(func(o: Dictionary) -> bool: return o.outward.x > 0.9)
	var back := holes.find_custom(func(o: Dictionary) -> bool: return o.outward.z < -0.9)
	t.check(got[12.0][front] > 0.5 and got[12.0][back] == 0.0, "at noon the sun comes in at the front and not at the back", "%.2f, %.2f" % [got[12.0][front], got[12.0][back]])
	t.check(got[16.5][left] > 0.7 and got[16.5][right] == 0.0 and got[8.0][right] > 0.5 and got[8.0][left] == 0.0, "in the evening from the left, in the morning from the right",
			"%.2f %.2f, %.2f %.2f" % [got[16.5][left], got[16.5][right], got[8.0][right], got[8.0][left]])
	var west := Vector3(-0.99, 0.14, 0.0).normalized()
	t.check(it.falls_in(AABB(Vector3(-6, 0, 0.5), Vector3(2, 9, 2)), west, holes) and not it.falls_in(AABB(Vector3(9, 0, 17), Vector3(4, 3, 3)), west, holes)
			and it.falls_in(AABB(Vector3(9, 0, 17), Vector3(4, 6, 3)), Vector3(0.0, 0.5, 0.87).normalized(), holes), "a tree before the window shades the room, the car behind the corner does not")
	var gaps := load(it.GAPS) as Texture2D
	t.check(gaps != null and gaps.get_width() == 64 * it.GAP_CELLS.x and holes.size() <= it.GAP_CELLS.x * it.GAP_CELLS.y + 1, "the picture of the boards has a place for every opening", "%d openings" % holes.size())
