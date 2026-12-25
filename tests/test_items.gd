class_name TestItems
extends RefCounted
## Everything you can pick up is a real object: it has a model, it is as big as
## such a thing is, it is the same thing on a shelf, thrown and fallen, and a
## phone can draw it. `t` is tests/run_tests.gd (its `check`).

## Longest side in metres, least and most.
const TRUE_SIZE := {
	&"keys": [0.06, 0.12], &"bottle": [0.288, 0.292], &"jar_peaches": [0.14, 0.16], &"can_beans": [0.08, 0.14], &"tin_antibiotics": [0.12, 0.17],
	&"water_bottle": [0.27, 0.30], &"bandage": [0.06, 0.12], &"antiseptic": [0.09, 0.12], &"battery": [0.058, 0.07], &"lamp_oil": [0.18, 0.25],
	&"suitcase": [0.6, 0.7], &"radio": [0.36, 0.56], &"road_map": [0.4, 0.44], &"coat_man": [1.0, 1.2], &"coat_woman": [0.95, 1.1], &"coat_small": [0.6, 0.72], &"scarf": [0.7, 0.9],
	&"rope": [0.2, 0.34], &"first_aid": [0.18, 0.23], &"note_reception": [0.14, 0.2], &"note_list": [0.14, 0.2], &"note_kitchen": [0.13, 0.18], &"polaroid": [0.1, 0.12],
}


static func run(t: Node) -> void:
	var missing: Array = []
	var wrong: Array = []
	var heavy: Array = []
	var apart: Array = []
	for id: StringName in Items.DB:
		var vis := Items.build_visual(id)
		var size := Loose.bounds(vis)
		var most := maxf(maxf(size.x, size.y), size.z)
		var tris := 0
		for mi: MeshInstance3D in vis.find_children("*", "MeshInstance3D", true, false):
			if mi.mesh is PrimitiveMesh:
				missing.append(id)
			else:
				for s in mi.mesh.get_surface_count():
					tris += (mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		if vis.get_child_count() == 0:
			missing.append(id)
		var fits: Array = TRUE_SIZE.get(id, [0.02, 0.5])
		if most < fits[0] or most > fits[1]:
			wrong.append("%s %.3f" % [id, most])
		if tris > 9000:
			heavy.append("%s %d" % [id, tris])
		# In the hand, on the shelf and in the air the same thing.
		for other: Node3D in [Pickup.create(id), Thrown.create(id), Loose.from_item(id)]:
			var names := func(n: Node) -> Array: return n.find_children("*", "MeshInstance3D", true, false).map(func(m: MeshInstance3D) -> Mesh: return m.mesh)
			if names.call(other) != names.call(vis):
				apart.append(id)
			other.free()
		vis.free()
	t.check(missing.is_empty(), "everything you can pick up has a model of its own", str(missing))
	t.check(wrong.is_empty(), "at its true size", str(wrong))
	t.check(heavy.is_empty(), "that a phone can draw", str(heavy))
	t.check(apart.is_empty(), "the same one on the shelf, thrown and fallen", str(apart))
	var whole := true
	for id: StringName in [&"bottle", &"jar_peaches", &"antiseptic"]:
		var kinds: Array = Shatter.cut(Items.def(id).shape).map(func(p: Dictionary) -> StringName: return p.kind)
		whole = whole and kinds.has(&"label") and kinds.count(&"glass") > 6 and (id == &"bottle" or kinds.has(&"lid"))
	t.check(whole, "and broken, its glass leaves its lid and label behind")
