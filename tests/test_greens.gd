extends RefCounted
## Checks for src/world/greens.gd. Called by run_tests.gd (`t`) at the end of the
## playthrough, with the building in place.

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== greens")
	var bad := PackedStringArray()
	var fat := PackedStringArray()
	for kind: String in ["fern_a", "fern_b", "fern_c", "fern_d", "moss_a", "moss_b", "moss_c", "moss_d", "moss_e", "ivy_a", "ivy_b", "ivy_c",
			"grass_a", "grass_b", "grass_c", "mushroom_a", "mushroom_b", "lichen_a", "lichen_b", "lichen_c"]:
		var m := Greens.mesh(kind)
		if m == null or m.get_aabb().size.length() > 1.4:
			bad.append(kind)
			continue
		var lods: Array = RenderingServer.mesh_get_surface(m.get_rid(), 0).get("lods", [])
		if m.surface_get_array_index_len(0) / 3 > 7500 or lods.is_empty():
			fat.append(kind)
	t.check(bad.is_empty(), "every plant is there at its true size", ", ".join(bad))
	t.check(fat.is_empty(), "every plant has a cheap far version", ", ".join(fat))
	for swap: String in Greens.INSTEAD:
		for kind: String in Greens.INSTEAD[swap][0]:
			t.check(Greens.mesh(kind) != null, "%s stands in for %s" % [kind, swap])
	# Close to, a plot is drawn kind by kind; its one far mesh must be the one that switches them.
	var beds := 0
	var loose := 0
	for bed: Node in Game.building.find_children("*_x*", "MultiMeshInstance3D", true, false):
		if (bed as GeometryInstance3D).material_override != Greens.material():
			continue
		beds += 1
		var far := bed.get_node_or_null((bed as Node3D).visibility_parent) as GeometryInstance3D
		loose += 1 if far == null or far.visibility_range_begin <= 0.0 else 0
	t.check(beds > 20 and loose == 0, "every bed steps aside for its plot's far mesh", "%d beds, %d loose" % [beds, loose])
	var out := Vector3(0.6, 0.0, 0.8)
	var b := Building.new()
	b._zone = &"exam"
	Greens.ledge(b, Vector3.ZERO, out)
	Greens.ledge(b, Vector3.ZERO, out, "fern_d")
	var plot: Dictionary = (b._plants[&"exam"] as Dictionary).values()[0]
	var moss: Transform3D = plot["moss_d"][0]
	var fern: Transform3D = plot["fern_d"][0]
	t.check(moss.basis.z.dot(out) > 0.99 and fern.basis.x.dot(out) > 0.99, "what grows on a ledge hangs outward")
	b.free()
