extends RefCounted
## Checks for the extra `fallen` (src/world/fallen.gd). Called by run_tests.gd (`t`), which runs with every
## switch off: so first that nothing of it is there, then it is laid out by hand, tried, and taken away again.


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
		if by_room[room] > 65000:
			heavy.append("%s %d" % [room, by_room[room]])
	t.check(by_room.size() == Fallen.ROOMS.size() and wrong.is_empty() and heavy.is_empty(), "every room has its heaps, none too heavy, none that the light bake would take for a floor", str(by_room))
	t.check(b.find_children("*", "StaticBody3D", true, false).size() == walls, "nobody walks into them: no wall, no step, the ways stay as they were")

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
	NoiseBus.noise_emitted.disconnect(ear)

	# In the hand, and through the air.
	var lump: Loose = mine[1]
	Game.player._collect_loose(lump)
	t.check(Game.player.inventory.has(&"fallen_lump") and Game.player.can_throw(), "a lump can be picked up, and thrown")
	Game.player.inventory = bag

	for mi: Node in parts:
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
