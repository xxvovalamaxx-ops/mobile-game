extends RefCounted
## Checks for the upper hall (src/world/dress_upper.gd): the hole is a way down, there is
## room to walk round it, and the corridor below is only drawn when it can be seen.
## Called by run_tests.gd (`t`).

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== the upper hall")
	_lanes()
	_ivy()
	await _through()
	await _drawn()


## A metre wide, all the way: north of the hole, south of it, and between the heaps and the walls.
func _lanes() -> void:
	var b: Building = t.b
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.3, 1.5, 1.0)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = shape
	q.collision_mask = 1 | (1 << 6)
	var blocked := []
	for lane: Array in [[Vector3(6.2, 0, 5.24), Vector3(9.6, 0, 5.24)], [Vector3(6.6, 0, 7.39), Vector3(8.9, 0, 7.39)], [Vector3(1.0, 0, 5.6), Vector3(6.4, 0, 5.6)], [Vector3(8.95, 0, 5.4), Vector3(8.95, 0, 6.8)]]:
		for i in 21:
			var at := (lane[0] as Vector3).lerp(lane[1], i / 20.0)
			q.transform.origin = at + Vector3.UP * (Building.UP + 0.85)
			for hit in t.player.get_world_3d().direct_space_state.intersect_shape(q, 4):
				if hit.collider is StaticBody3D:
					blocked.append(at)
	t.check(blocked.is_empty(), "lanes a metre wide lead round the hole", str(blocked.slice(0, 3)))
	var path := b.find_path(Vector3(9.0, Building.UP, 2.3), Vector3(3.0, Building.UP, 5.4))
	var over := 0
	var length := 0.0
	for i in range(1, path.size()):
		length += path[i].distance_to(path[i - 1])
		for k in 11:
			var p := path[i - 1].lerp(path[i], k / 10.0)
			over += 1 if Building.COLLAPSE.has_point(Vector2(p.x, p.z)) else 0
	t.check(path.size() >= 2 and path[-1].distance_to(Vector3(3.0, Building.UP, 5.4)) < 0.6 and over == 0 and length < 12.0,
		"it finds its way past the hole, not over it", "%.1f m, %d steps in the air" % [length, over])


func _ivy() -> void:
	var leaves := 0
	var in_the_way := 0
	for n in t.get_tree().get_nodes_in_group(UpperIvy.GROUP):
		var mmi := n as MultiMeshInstance3D
		if not is_equal_approx(mmi.visibility_range_end, UpperIvy.NEAR):
			continue
		leaves += mmi.multimesh.instance_count
		for i in mmi.multimesh.instance_count:
			var p := mmi.position + mmi.multimesh.get_instance_transform(i).origin
			if p.x > 9.8 and p.z > 6.3 and p.z < 7.2 and p.y < Building.UP + 1.9 and p.y > Building.UP + 0.2:
				in_the_way += 1
	t.check(leaves > 1200 and in_the_way == 0, "ivy pours in through the roof, but not across the apartment's door", "%d leaves, %d in the way" % [leaves, in_the_way])


## Walk off the boards and you are in the corridor.
func _through() -> void:
	var player: Player = t.player
	var by_touch := Game.touch_ui
	Game.touch_ui = true
	t.deafen(true)      # the fall is loud, and being caught halfway is another check's business
	var walked: bool = t.hunter.is_physics_processing()
	t.hunter.set_physics_process(false)     # nor may it stand below and be fallen upon
	t.hunter.global_position = t.b.nest_pos
	player.place(Vector3(6.75, Building.UP + 0.05, 6.3), -PI * 0.5)
	await t.frames(20)
	var stood := absf(player.global_position.y - Building.UP) < 0.15
	for i in 150:
		t.main.hud._stick_vec = Vector2(0, -0.6)
		await t.frames(1)
		if player.global_position.y < 0.3:
			break
	t.main.hud._stick_vec = Vector2.ZERO
	await t.frames(40)
	Game.touch_ui = by_touch
	t.deafen(false)
	t.hunter.set_physics_process(walked)
	var p := player.global_position
	t.check(stood and p.y < 0.2 and p.y > -0.1 and t.g.room_at(p + Vector3.UP * 0.5) == &"corridor", "walking into the hole drops you into the corridor", "%s, stood %s" % [p, stood])


func _drawn() -> void:
	var b: Building = t.b
	var player: Player = t.player
	var shown := func() -> int:
		var n := 0
		var off := {}           # what portal_cull.gd holds back, and the plain twins, which only stand in
		for thing: PortalCull.Thing in (b.get_node("PortalCull") as PortalCull)._things:
			if thing.off:
				off[thing.g] = true
			if thing.twin != null:
				off[thing.twin] = true
		for g: GeometryInstance3D in (b._zones[&"corridor"] as Node3D).find_children("*", "GeometryInstance3D", true, false):
			n += 1 if g.is_visible_in_tree() and not off.has(g) else 0
		return n
	player.place(Vector3(3.0, 0.05, 6.3), 0.0)
	await t.frames(6)
	var whole: int = shown.call()
	player.place(Vector3(9.4, Building.UP + 0.05, 5.4), 0.0)
	await t.frames(6)
	var part: int = shown.call()
	player.place(Vector3(2.0, Building.UP + 0.05, 6.3), 0.0)
	await t.frames(6)
	var none: int = shown.call()
	player.place(Vector3(3.0, 0.05, 6.3), 0.0)
	await t.frames(6)
	t.check(part > 0 and part < whole and none == 0 and shown.call() == whole, "from upstairs only the corridor under the hole is drawn", "%d of %d by the hole, %d from the far end, %d again" % [part, whole, none, shown.call()])
