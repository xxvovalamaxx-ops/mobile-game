extends RefCounted
## Checks for src/world/iron.gd: the set itself, and that every door wears it.
## Called by run_tests.gd (`t`) at the end of the playthrough.

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== door iron")
	var makers := {"hinge": Iron.hinge, "knob": Iron.knob, "rim lock": Iron.rim_lock, "strike plate": Iron.strike, "bolt": Iron.bolt, "coat hook": Iron.hook, "half hinge": Iron.half_hinge}
	for label: String in makers:
		var shapes := {}
		var worst := 0
		var far := 0
		for state in 3:
			var piece: Node3D = makers[label].call(state, 3)
			var near_tris := 0
			var far_tris := 0
			for n in piece.find_children("*", "MeshInstance3D", true, false):
				var data := RenderingServer.mesh_get_surface((n as MeshInstance3D).mesh.get_rid(), 0)
				near_tris += (n as MeshInstance3D).mesh.surface_get_array_index_len(0) / 3
				for lod: Dictionary in data.get("lods", []):
					far_tris += (lod.index_data as PackedByteArray).size() / (6 if int(data.vertex_count) <= 65536 else 12)
			worst = maxi(worst, near_tris)
			far = maxi(far, far_tris)
			shapes[_shape(piece)] = true
			piece.free()
		t.check(shapes.size() == 3, "%s: sound, rusted and failing are three different things" % label)
		t.check(worst > 0 and worst <= 1500 and far > 0 and far <= 200, "%s: at most 1500 triangles near, 200 far" % label, "%d, %d" % [worst, far])
		var one: Node3D = makers[label].call(Iron.RUSTED, 1)
		var two: Node3D = makers[label].call(Iron.RUSTED, 2)
		t.check(_shape(one) != _shape(two), "%s: no two alike" % label)
		one.free()
		two.free()

	var b := Game.building
	for id: StringName in b.doors:
		var d: Draggable = b.doors[id]
		var iron := d.get_node_or_null(^"Iron") as MeshInstance3D
		var frame := b.get_node_or_null("Frame_" + String(d.name)) as Node3D
		t.check(iron != null and iron.visible and frame != null and d.levers.size() == 1, "%s has its iron, on the leaf and on the frame" % id)
		if iron == null or frame == null:
			continue
		# The hinges stand on the side it opens towards, or it could not open.
		var swing := 1.0 if d.max_value > 0.0 else -1.0
		var box := iron.mesh.get_aabb()
		var plates := (frame.get_node(^"Iron") as MeshInstance3D).mesh.get_aabb()
		t.check((-plates.position.z if swing > 0.0 else plates.end.z) > 0.06 and plates.position.x > -0.01, "%s: hinged on the side it opens to" % id, str(plates))
		t.check(box.position.x > -0.01 and box.end.x < d.leaf_size.x + 0.03 and box.size.z < 0.25, "%s: nothing sticks out of its iron" % id, str(box))
		# The barrel is on the leaf and the plates on the frame: they stay together however far it opens.
		var pin := Iron.pin(d, swing)
		var stray := 0.0
		for v: float in [0.3, 0.9, 1.75]:
			stray = maxf(stray, (d._transform_for(v * swing) * pin).distance_to(d._transform_for(0.0) * pin))
		t.check(pin.length() > 0.02 and stray < 0.0001, "%s: turns about the pin of its hinges" % id, "%.1f mm" % (stray * 1000.0))
		t.check(frame.position.distance_to(d._transform_for(0.0).origin) < 0.0001, "%s: both halves meet" % id)      # shut: an open leaf has turned about the pin
	for id: String in ["exam", "passage", "stairs", "lobby", "blind"]:
		t.check(not b.find_children("iron_" + id, "MeshInstance3D", true, false).is_empty(), "the old doorway %s keeps its iron" % id)
	# The exam room's cabinet: the same mesh from across the room and up close, so nothing jumps on the way to it.
	var cabinet := b.find_children("Exam_cabinet", "MeshInstance3D", true, false)
	t.check(cabinet.size() == 1 and (cabinet[0] as MeshInstance3D).visibility_range_end == 0.0 and (cabinet[0] as MeshInstance3D).lod_bias >= DressExam.WHOLE_BIAS, "the exam room's cabinet is one mesh at every distance")


## A number that changes when anything about the form or the wear does.
func _shape(piece: Node3D) -> int:
	var all := []
	for n in piece.find_children("*", "MeshInstance3D", true, false):
		var data := (n as MeshInstance3D).mesh.surface_get_arrays(0)
		all.append([data[Mesh.ARRAY_VERTEX], data[Mesh.ARRAY_COLOR]])
	return hash(all)
