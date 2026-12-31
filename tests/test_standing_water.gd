extends RefCounted
## Checks for the extra "water" (src/world/standing_water.gd). Called by run_tests.gd (`t`), which runs with every extra off:
## so first that it is not there, then a building with it, then as before again.

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== extra: standing water")
	var b := Game.building
	if not Extras.on(&"water"):
		t.check(b.get_node_or_null(^"StandingWater") == null, "switched off, there is nothing of it")
	else:
		return
	var surfaces := b.surfaces.size()
	var zones := {}
	for z: StringName in b._zones:
		zones[z] = (b._zones[z] as Node).get_child_count()
	var it = load("res://src/world/standing_water.gd").build(b)
	await t.frames(3)
	var triangles := 0
	for p in it.pools:
		triangles += p.sheet.mesh.surface_get_array_index_len(0) / 3
	t.check(it.pools.size() == 5 and triangles < 1200, "five places with water, a handful of triangles", "%d places, %d triangles" % [it.pools.size(), triangles])
	t.check(it.depth_at(Vector3(7.8, 0.0, 6.3)) > 3.0 and it.depth_at(Vector3(3.8, 0.0, 11.0)) > 3.0 and it.depth_at(Vector3(4.35, -0.18, 16.4)) > 3.0, "it stands under the holes and in the worn path",
		"%.1f %.1f %.1f mm" % [it.depth_at(Vector3(7.8, 0.0, 6.3)), it.depth_at(Vector3(3.8, 0.0, 11.0)), it.depth_at(Vector3(4.35, -0.18, 16.4))])
	var deepest := -8.0
	for i in 60:
		deepest = maxf(deepest, it.depth_at(Vector3(0.6 + i * 0.25, 0.0, 5.12)))
	t.check(deepest < 2.5, "and a dry way is left along the corridor's wall", "%.1f mm" % deepest)
	t.check(it.depth_at(Vector3(7.8, 3.2, 6.3)) < 0.0, "none of it upstairs")

	# Feet.
	var who := Game.player
	var was := who.global_position
	var speed := who.velocity
	var said: Array = []
	var ear := func(ev: Dictionary) -> void:
		if ev.kind == &"splash":
			said.append(ev)
	NoiseBus.noise_emitted.connect(ear)
	var step := func(at: Vector3, pace: float) -> void:
		who.global_position = at
		who.velocity = Vector3(pace, 0.0, 0.0)
		it._slapped = -10.0
		NoiseBus.emit_noise(at, 20.0, &"step", who, true)
	step.call(Vector3(7.8, 0.02, 6.3), 2.4)
	t.check(said.size() == 1 and float(said[0].loudness) > 20.0 and it.pools.any(func(p) -> bool: return p.ringing), "a step in it rings, splashes and is louder than the step", str(said.map(func(e: Dictionary) -> float: return e.loudness)))
	step.call(Vector3(7.8, 0.02, 6.3), 0.9)
	t.check(said.size() == 1, "creep, and it only rings")
	step.call(Vector3(7.8, 0.02, 5.05), 2.4)
	t.check(said.size() == 1, "on dry tiles nothing splashes")
	NoiseBus.noise_emitted.disconnect(ear)

	# The torch turned on it, and away.
	var torch := SpotLight3D.new()
	b.add_child(torch)
	torch.light_energy = 10.0
	torch.spot_angle = 36.0
	torch.look_at_from_position(Vector3(4.6, 1.3, 6.3), Vector3(8.2, 0.0, 6.3))
	it._strength = 0.0
	(it.pools.filter(func(p) -> bool: return p.name == &"corridor")[0].sheet.get_parent() as Node3D).visible = true
	it._find_water(torch)
	var on_it: float = it._strength
	t.check(on_it > 0.05 and on_it < 3.6 and it._aim.distance_to(Vector3(7.8, 0.0, 6.3)) < 2.2, "the torch on water comes back from it, weaker, from where the water is", "%.2f of 10 from %s" % [on_it, it._aim])
	torch.look_at_from_position(Vector3(4.6, 1.3, 6.3), Vector3(8.2, 2.4, 4.8))
	it._strength = 0.0
	it._find_water(torch)
	t.check(it._strength == 0.0, "turned on a wall, nothing does")
	torch.free()

	# Everything back as it was.
	who.global_position = was
	who.velocity = speed
	NoiseBus.noise_emitted.disconnect(it._on_noise)
	it.free()
	b.surfaces.resize(surfaces)
	for z: StringName in b._zones:
		var holder := b._zones[z] as Node
		while holder.get_child_count() > int(zones.get(z, 0)):
			var last := holder.get_child(holder.get_child_count() - 1)
			holder.remove_child(last)
			last.free()
