extends RefCounted
## Every numbered view of tests/shots.gd stays light enough for a phone, and what is held back to make
## it so is never something you could have seen.

const Weigh := preload("res://tests/weigh.gd")
## As in tests/shots.gd: name, where you stand, yaw, pitch, torch, and what has to be open or stand there.
const VIEWS := [
	["01_street", Vector3(4.5, 0.05, 19.6), 0.0, 0.02, false], ["02_at_the_door", Vector3(4.6, 0.05, 15.6), 0.0, -0.05, false],
	["03_door_open", Vector3(4.6, 0.05, 15.6), 0.0, -0.05, false, &"entry"], ["04_lobby_dark", Vector3(4.5, 0.05, 13.2), 0.0, 0.05, false],
	["05_lobby_torch", Vector3(4.5, 0.05, 13.2), 0.0, 0.05, true], ["06_lobby_desk", Vector3(5.6, 0.05, 11.6), -0.5, -0.25, true],
	["07_corridor_east", Vector3(0.7, 0.05, 6.3), -PI * 0.5, -0.03, true], ["08_it_wanders", Vector3(4.0, 0.05, 6.3), -PI * 0.5, 0.0, true, Vector3(11.5, 0.02, 6.3)],
	["10_it_hunts", Vector3(4.6, 0.05, 6.3), -PI * 0.5, 0.0, true, Vector3(6.4, 0.02, 6.3)], ["24_it_close", Vector3(4.9, 0.05, 6.3), -PI * 0.5, 0.06, true, Vector3(6.6, 0.02, 6.9)],
	["11_kitchen_fridge", Vector3(13.95, 0.05, 11.1), -0.85, -0.1, true], ["12_kitchen_wide", Vector3(10.0, 0.05, 8.8), -2.3, -0.08, true],
	["13_exam", Vector3(4.05, 0.05, 4.1), 0.35, -0.1, true], ["14_stairs", Vector3(7.15, 0.05, 5.6), 0.0, 0.2, true],
	["15_upper_hall", Vector3(9.6, Building.UP + 0.05, 6.8), PI * 0.5, -0.05, true], ["16_balcony_down", Vector3(4.5, Building.UP + 0.05, 7.4), PI, -0.6, false],
	["17_ward_nest", Vector3(4.2, Building.UP + 0.05, 3.0), 0.85, -0.2, true, Vector3(1.5, Building.UP + 0.05, 0.7)],
	["18_it_is_above", Vector3(4.5, 0.05, 12.6), 0.0, 0.42, false, Vector3(4.5, Building.UP + 0.02, 7.3)], ["19_store", Vector3(13.0, 0.05, 3.7), 0.0, -0.1, true],
	["30_flat_door", Vector3(8.6, Building.UP + 0.05, 6.8), -PI * 0.5, -0.03, true, &"flat_front"], ["31_flat_hall", Vector3(10.6, Building.UP + 0.05, 7.2), -PI * 0.5 + 0.12, -0.05, false, &"flat_front"],
	["32_flat_living", Vector3(11.5, Building.UP + 0.05, 8.5), PI + 0.35, -0.06, false, &"flat_living"], ["33_flat_bed", Vector3(12.0, Building.UP + 0.05, 4.2), -0.2, -0.06, false, &"flat_bed"],
]
## Across a doorway, up the stairs, along the balcony, past the hole: from, to.
const WALKS := [[Vector3(4.05, 1.7, 11.0), Vector3(4.05, 1.7, 2.0)], [Vector3(1.0, 1.7, 9.0), Vector3(4.1, 1.7, 7.0)], [Vector3(1.0, 1.7, 6.3), Vector3(15.0, 1.7, 6.3)],
	[Vector3(7.1, 1.7, 5.6), Vector3(7.0, 4.9, 0.0)], [Vector3(9.4, 4.9, 1.0), Vector3(9.4, 4.9, 6.8)], [Vector3(9.4, 4.9, 6.8), Vector3(1.0, 4.9, 6.8)], [Vector3(3.0, 4.9, 6.5), Vector3(3.0, 4.9, 2.0)]]


static func run(t: Node) -> void:
	print("\n== what a view costs")
	var b: Building = t.b
	var player: Player = t.player
	var hunter: Hunter = t.hunter
	var cull := b.get_node_or_null("PortalCull") as PortalCull
	t.check(cull != null and cull._things.size() > 500, "the portal cull knows the building", str(cull._things.size() if cull != null else 0))
	if cull == null:
		return
	var stood := [player.global_position, player.rotation.y, player._pitch, player.flashlight_on, hunter.global_position, hunter.is_physics_processing(), Game.director.is_physics_processing()]
	hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	var window: Vector2i = t.get_tree().root.size
	t.get_tree().root.size = Weigh.SIZE
	var over := PackedStringArray()
	var most := [0, 0]
	for v: Array in VIEWS:
		var door: Draggable = null
		var was := 0.0
		if v.size() > 5 and v[5] is StringName:
			door = b.entry_door if v[5] == &"entry" else b.doors[v[5]]
			was = door.value
			door.value = door.max_value if absf(door.max_value) > absf(door.min_value) else door.min_value
			door._apply()
		hunter.global_position = v[5] if v.size() > 5 and v[5] is Vector3 else b.nest_pos
		player.place(v[1], v[2])
		player._pitch = v[3]
		player._head.rotation.x = v[3]
		player._set_flashlight(v[4], true)
		await t.frames(6)
		for i in 6:
			await t.get_tree().process_frame
		var cost: Dictionary = Weigh.view(t.get_tree(), player.cam, player._light)
		most = [maxi(most[0], cost.triangles), maxi(most[1], cost.draws)]
		if cost.triangles > Weigh.TRIANGLES or cost.draws > Weigh.DRAWS:
			over.append("%s %d k / %d" % [v[0], cost.triangles / 1000, cost.draws])
		if door != null:
			door.value = was
			door._apply()
	t.check(over.is_empty(), "no view goes over %d k triangles and %d draws" % [Weigh.TRIANGLES / 1000, Weigh.DRAWS], ", ".join(over) if not over.is_empty() else "at most %d k / %d" % [most[0] / 1000, most[1]])

	# At a run, thirty pictures a second: what the last look held back against what this one would.
	var missed := 0
	var held := 0
	player.set_physics_process(false)
	var strict := PortalCull.new(b, 0.0)
	var spent := 0
	var looks := 0
	for walk: Array in WALKS:
		var from: Vector3 = walk[0]
		var to: Vector3 = walk[1]
		var steps := ceili(from.distance_to(to) / 0.13)
		for i in steps + 1:
			var eye := from.lerp(to, float(i) / steps)
			var began := Time.get_ticks_usec()
			cull.step(eye)
			spent += Time.get_ticks_usec() - began
			looks += 1
			strict.look(eye)
			for thing: PortalCull.Thing in cull._things:
				if thing.off and not thing.dark and thing.size > 0.3:
					held += 1
					missed += 1 if strict.sees(thing.box, thing.cells) != 0 else 0
	strict.free()
	print("     one look round takes %.2f ms here" % (float(spent) / looks / 1000.0))
	player.set_physics_process(true)
	t.check(missed == 0 and held > 1000, "running through the building, nothing in sight is held back", "%d of %d" % [missed, held])

	t.get_tree().root.size = window
	player.place(stood[0], stood[1])
	player._pitch = stood[2]
	player._head.rotation.x = stood[2]
	player._set_flashlight(stood[3], true)
	hunter.global_position = stood[4]
	hunter.set_physics_process(stood[5])
	Game.director.set_physics_process(stood[6])
	await t.frames(4)
