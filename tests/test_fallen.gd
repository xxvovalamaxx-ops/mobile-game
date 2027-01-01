extends RefCounted
## Checks for the extra `fallen` (src/world/fallen.gd). Called by run_tests.gd (`t`), which runs with every
## switch off: so first that nothing of it is there, then it is laid out by hand, tried, and taken away again.


## The ways people and the creature take (fallen.py, WAYS): along the corridor, from the front door to it, into each room.
const WAYS := [
	[Vector2(0.7, 6.3), Vector2(14.0, 6.3)], [Vector2(4.05, 8.0), Vector2(4.05, 4.6)], [Vector2(7.15, 6.2), Vector2(7.15, 4.6)], [Vector2(9.05, 6.2), Vector2(9.05, 4.6)], [Vector2(13.05, 6.2), Vector2(13.05, 4.6)], [Vector2(11.55, 6.4), Vector2(11.55, 8.0)],
	[Vector2(4.5, 13.8), Vector2(4.4, 13.0), Vector2(2.9, 11.9), Vector2(2.7, 10.2), Vector2(4.05, 8.9), Vector2(4.05, 8.0)], [Vector2(4.05, 4.6), Vector2(4.0, 3.4), Vector2(3.1, 2.4)], [Vector2(11.55, 8.0), Vector2(11.2, 9.6), Vector2(10.6, 12.3)], [Vector2(10.8, 11.4), Vector2(13.3, 12.85)],
]


func run(t: Node) -> void:
	print("\n== fallen: what fifty years dropped")
	var b: Building = Game.building
	var on := Extras.on(&"fallen")
	t.check(on or (b.find_children("Fallen_*", "", true, false).is_empty() and not b.surfaces.any(func(s: Dictionary) -> bool: return s.type == &"plaster")),
		"with the switch off nothing of it is in the building")
	if on:
		return
	var surfaces := b.surfaces.size()
	var loose := b.loose.size()
	var walls: int = b.find_children("*", "StaticBody3D", true, false).size()
	var was_player: Transform3D = Game.player.global_transform
	Fallen.build(b)

	var heavy: Array = []
	var wrong: Array = []
	var parts := b.find_children("Fallen_*", "MeshInstance3D", true, false)
	var by_room := {}
	for mi: MeshInstance3D in parts:
		var room := String(mi.get_parent().name)
		by_room[room] = by_room.get(room, 0) + (mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		var shader := (mi.material_override as ShaderMaterial).shader
		if shader == Mats.WALL or shader == Mats.FLOOR:
			wrong.append(mi.name)
	for room: String in by_room:
		if by_room[room] > 130000:
			heavy.append("%s %d" % [room, by_room[room]])
	t.check(by_room.size() == Fallen.ROOMS.size() and wrong.is_empty() and heavy.is_empty(), "every room has its heaps, none too heavy, none that the light bake would take for a floor", str(by_room))
	# The high heaps have a body: a hill no higher than a shin, and never where somebody walks.
	var bodies := b.find_children("Fallen_solid*", "StaticBody3D", true, false)
	var steep: Array = []
	for body: StaticBody3D in bodies:
		var hill := (body.get_child(0) as CollisionShape3D).shape as ConvexPolygonShape3D
		if hill != null:
			for q in hill.points:
				if q.y > 0.3:
					steep.append("%s %.2f" % [body.name, q.y])
	t.check(b.find_children("*", "StaticBody3D", true, false).size() == walls + bodies.size() and bodies.size() > 12 and steep.is_empty(), "the heaps are hills to climb, not walls", "%d %s" % [bodies.size(), steep])
	await t.sim(0.1)
	var free := SphereShape3D.new()
	free.radius = 0.36
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = free
	ask.collision_mask = 1 | 1 << 6
	var shut: Array = []
	for way: Array in WAYS:
		for i in way.size() - 1:
			var far: float = (way[i] as Vector2).distance_to(way[i + 1])
			for k in int(far / 0.2) + 1:
				var p: Vector2 = (way[i] as Vector2).lerp(way[i + 1], minf(k * 0.2 / far, 1.0))
				ask.transform.origin = Vector3(p.x, 0.40, p.y)
				for hit: Dictionary in b.get_world_3d().direct_space_state.intersect_shape(ask, 16):
					if String((hit.collider as Node).name).begins_with("Fallen_solid") and not shut.has((hit.collider as Node).name):
						shut.append((hit.collider as Node).name)
	t.check(shut.is_empty(), "every way through the rooms is free, wide enough for the player and the creature", str(shut))

	# The loose ones: on the floor and still, until a foot comes.
	var mine: Array = b.loose.slice(loose)
	var high: Array = []
	var before: Array = mine.map(func(l: Loose) -> Vector3: return l.global_position)
	for l: Loose in mine:
		l.wake()
	await t.sim(1.5)
	for i in mine.size():
		var l: Loose = mine[i]
		if l.global_position.distance_to(before[i]) > 0.05:
			high.append("%s %.3v" % [l.get_child(0).name, l.global_position - before[i]])
	t.check(mine.size() == Fallen.LOOSE.size() and high.is_empty(), "the loose pieces lie where they were laid, on the floor", str(high))
	var kicked: Loose = mine[1]
	var from := kicked.global_position
	var heard: Array = []
	var ear := func(e: Dictionary) -> void: heard.append(e)
	NoiseBus.noise_emitted.connect(ear)
	kicked.shove(Vector3(1.8, 0.0, 0.0), true, 1.15)
	await t.sim(1.0)
	t.check(kicked.global_position.distance_to(from) > 0.08 and heard.any(func(e: Dictionary) -> bool: return e.source == kicked and e.by_player), "a kick sends one off, and it is heard",
		"%.2f m" % kicked.global_position.distance_to(from))
	heard.clear()

	# Underfoot.
	var grit := Vector3(3.2, 0.0, 5.3)
	t.check(b.surface_at(grit) == &"plaster" and b.surface_at(Vector3(4.6, 0.0, 13.5)) == &"glass", "plaster and glass underfoot are known for what they are")
	var bag: Array[StringName] = Game.player.inventory.duplicate()
	Game.player.inventory.clear()
	var steps: Array = []
	t.check(b.surface_at(Vector3(5.6, 0.0, 6.7)) == &"tile", "and bare tile is still bare tile")
	for spot: Vector3 in [Vector3(5.6, 0.05, 6.7), Vector3(3.2, 0.05, 5.3)]:
		Game.player.place(spot, 0.0)
		await t.sim(0.4)
		heard.clear()
		Game.player.velocity = Vector3(1.4, 0.0, 0.0)
		Game.player._footsteps(2.0)
		var step := heard.filter(func(e: Dictionary) -> bool: return e.kind == &"step")
		steps.append(step[0].loudness if not step.is_empty() else 0.0)
	t.check(steps[0] > 0.0 and absf(steps[1] - steps[0] - Fallen.CRUNCH) < 1.5, "a step on plaster is that much louder, and that is what the creature gets", str(steps))

	await _a_minute_with_it(t, b, heard)
	NoiseBus.noise_emitted.disconnect(ear)

	# In the hand, and through the air.
	var lump: Loose = mine[1]
	Game.player._collect_loose(lump)
	t.check(Game.player.inventory.has(&"fallen_lump") and Game.player.can_throw(), "a lump can be picked up, and thrown")
	Game.player.inventory = bag

	for mi: Node in parts + bodies:
		mi.free()
	for l: Variant in mine:
		if is_instance_valid(l):
			b.loose.erase(l)
			(l as Node).free()
	b.loose.resize(mini(b.loose.size(), loose))
	b.surfaces.resize(surfaces)
	Game.player.global_transform = was_player
	Game.player.velocity = Vector3.ZERO
	await t.sim(0.2)


## Played, not called: feet into a lump, half a brick down the corridor, and the creature on the same floor.
func _a_minute_with_it(t: Node, b: Building, heard: Array) -> void:
	var it: Hunter = t.hunter
	var me: Player = Game.player
	var kept := {}
	for what: String in ["global_transform", "state", "state_time", "last_heard_pos", "last_heard_time", "drowsy", "grace", "staged_until", "enraged", "velocity"]:
		kept[what] = it.get(what)
	var suspicion := it.suspicion.duplicate()
	var bag: Array[StringName] = me.inventory.duplicate()
	var was: bool = Extras._on.get(&"fallen", false)
	Extras._on[&"fallen"] = true
	t.deafen(true)

	# Walk into the lump that lies at (12.45, 6.98).
	var lump: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and l.item_id == &"fallen_lump" and l.global_position.distance_to(Vector3(12.45, 0.0, 6.98)) < 0.3:
			lump = l
	_rouse(it, Vector3(8.6, 0.02, 6.2), -PI * 0.5)
	me.place(Vector3(11.7, 0.05, 6.98), -PI * 0.5)
	await t.sim(0.4)
	_rouse(it, Vector3(8.6, 0.02, 6.2), -PI * 0.5)
	t.deafen(false)
	heard.clear()
	Game.touch_ui = true
	for i in 60:
		t.main.hud._stick_vec = Vector2(0, -1.0)
		await t.frames(1)
	t.main.hud._stick_vec = Vector2.ZERO
	await t.sim(0.8)
	Game.touch_ui = false
	var rolled := heard.filter(func(e: Dictionary) -> bool: return lump != null and e.source == lump and e.by_player)
	t.check(lump != null and not rolled.is_empty() and lump.global_position.distance_to(Vector3(12.45, 0.0, 6.98)) > 0.1, "walking into a lump sends it off", "%s" % [lump.global_position if lump != null else Vector3.ZERO])
	t.check(it.state in [Hunter.State.LISTEN, Hunter.State.INVESTIGATE, Hunter.State.HUNT] and it.last_heard_pos.x > 10.0, "and the creature turns to it", "state %d, heard at %.1v" % [it.state, it.last_heard_pos])

	# Half a brick, thrown past it onto the plaster by the far wall.
	t.deafen(true)
	me.inventory.assign([&"fallen_brick"])
	me.place(Vector3(1.0, 0.05, 6.2), -PI * 0.5 - 0.10)
	await t.sim(0.4)
	_rouse(it, Vector3(13.4, 0.02, 6.0), PI * 0.5)
	t.deafen(false)
	heard.clear()
	var crunched: int = Fallen.crunched
	me.throw_item()
	var landed := Vector3.ZERO
	# Watched from the bang on: it is there within two seconds, and by then it may already be on its way to somewhere else.
	var nearest := 99.0
	for i in 150:
		await t.frames(1)
		if landed == Vector3.ZERO:
			for e: Dictionary in heard:
				if e.kind == &"impact" and (e.pos as Vector3).x > 4.0:
					landed = e.pos
		else:
			nearest = minf(nearest, Vector2(it.global_position.x - it.last_heard_pos.x, it.global_position.z - it.last_heard_pos.z).length())
	t.check(landed != Vector3.ZERO and me.inventory.is_empty(), "half a brick flies down the corridor and lands with a bang", "%.1v" % landed)
	t.check(it.state in [Hunter.State.LISTEN, Hunter.State.INVESTIGATE, Hunter.State.HUNT, Hunter.State.SEARCH] and it.last_heard_pos.distance_to(landed) < 3.5, "the creature goes for the noise, not for you", "state %d, %.1f m off" % [it.state, it.last_heard_pos.distance_to(landed)])
	for i in 720:
		await t.frames(1)
		nearest = minf(nearest, Vector2(it.global_position.x - it.last_heard_pos.x, it.global_position.z - it.last_heard_pos.z).length())
		if nearest < 1.0 and Fallen.crunched > crunched:
			break
	t.check(nearest < 1.2, "it gets to where it thinks that was: no heap stands in its way", "%.1f m" % nearest)
	t.check(Fallen.crunched > crunched, "and the plaster crunches under its feet as well", str(Fallen.crunched - crunched))

	t.deafen(true)
	Extras._on[&"fallen"] = was
	me.inventory = bag
	for what: String in kept:
		it.set(what, kept[what])
	it.suspicion = suspicion
	it._recent.clear()
	it._path = PackedVector3Array()
	it._path_i = 0
	t.deafen(false)


## Up and about, and sure of nothing.
func _rouse(it: Hunter, at: Vector3, yaw: float) -> void:
	it.global_position = at
	it.rotation.y = yaw
	it.velocity = Vector3.ZERO
	it.state = Hunter.State.WANDER
	it.state_time = 0.0
	it.grace = 0.0
	it.drowsy = 0.0
	it.staged_until = 0.0
	it._recent.clear()
	it.last_heard_pos = Vector3.ZERO
	it._path = PackedVector3Array()
	it._path_i = 0
	it._pick_wander()
