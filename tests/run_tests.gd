extends Node
## Plays the build with no screen attached and checks that it behaves.
##
##   godot --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro
##
## Exit code 0 when every check passes.

var main: Node
var b: Building
var g: RoomGraph
var player: Player
var hunter: Hunter
var checks := 0
var fails := 0
var heard: Array[Dictionary] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(7)
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	# With no display attached the window has no size; give the UI a real one.
	get_tree().root.size = Vector2i(1280, 720)
	Game.rng.seed = 7
	NoiseBus.noise_emitted.connect(func(ev: Dictionary) -> void: heard.append(ev))
	await _run()
	print("\n%d checks, %d failed" % [checks, fails])
	get_tree().quit(1 if fails > 0 else 0)


func check(ok: bool, what: String, detail: String = "") -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s  %s%s" % ["ok  " if ok else "FAIL", what, ("   [" + detail + "]") if detail != "" else ""])


func frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func sim(seconds: float) -> void:
	await frames(int(seconds * 60.0))


func deafen(on: bool) -> void:
	var connected := NoiseBus.noise_emitted.is_connected(hunter._on_noise)
	if on and connected:
		NoiseBus.noise_emitted.disconnect(hunter._on_noise)
	elif not on and not connected:
		NoiseBus.noise_emitted.connect(hunter._on_noise)


func level_at(from: Vector3, loudness: float, ear: Vector3) -> float:
	return NoiseBus.perceive({"pos": from, "loudness": loudness}, ear).level


func loudest_heard(kind: StringName) -> float:
	var best := 0.0
	for ev in heard:
		if ev.kind == kind:
			best = maxf(best, ev.loudness)
	return best


## How many loose bodies in the building the engine is still solving.
func awake() -> Array[String]:
	var out: Array[String] = []
	for n in b.find_children("*", "RigidBody3D", true, false):
		var body := n as RigidBody3D
		if not body.sleeping and not body.freeze:
			out.append("%s at %.1v" % [body.name if not body is Loose else (body as Loose).material, body.global_position])
	return out


func count_heard(kind: StringName, source: Node) -> int:
	var n := 0
	for ev in heard:
		if ev.kind == kind and ev.source == source:
			n += 1
	return n


## Glass breaks into pieces, tins roll, doors latch, and all of it comes to rest.
func _physical() -> void:
	print("\n== weight")
	player.place(Vector3(1.0, 0.05, 6.8), -PI * 0.5)
	await sim(8.0)
	check(awake().is_empty(), "left alone, nothing in the building is awake", ", ".join(awake()))
	var before: Array = b.find_children("*", "Shatter", true, false)
	check(before.size() >= 1 and (before[0] as Shatter).settled, "the bottle thrown earlier is a settled pile", str(before.size()))

	var hurled := Thrown.create(&"jar_peaches")
	b.add_child(hurled)
	hurled.global_position = Vector3(3.0, 1.2, 6.8)
	hurled.linear_velocity = Vector3(3.0, -6.0, 0.0)
	await sim(0.5)
	var pile: Shatter = null
	for s in b.find_children("*", "Shatter", true, false):
		if not before.has(s):
			pile = s
	check(pile != null and pile.bodies.size() >= 12, "a jar breaks into real pieces", str(pile.bodies.size() if pile != null else 0))
	if pile != null:
		var fastest := 0.0
		for s in pile.bodies:
			fastest = maxf(fastest, s.linear_velocity.length())
		check(fastest < 14.0, "none of them leaves faster than the throw could make it", "%.1f m/s" % fastest)
		var took := 0.5
		while not pile.settled and took < 6.0:
			await frames(1)
			took += 1.0 / 60.0
		await frames(3)
		check(pile.settled and pile.find_children("*", "RigidBody3D", true, false).is_empty(), "they lie still and stop being bodies", "%.1f s" % took)
		var lowest := INF
		var highest := -INF
		for m in pile.find_children("*", "MeshInstance3D", true, false):
			var box := (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
			lowest = minf(lowest, box.position.y)
			highest = maxf(highest, box.end.y)
		check(lowest > -0.03 and highest < 0.2, "on the floor, not in it", "%.3f to %.3f m" % [lowest, highest])
		check(b.surface_at(Vector3(pile.global_position.x, 0.0, pile.global_position.z)) == &"glass", "and crunch underfoot")

	# A tin rolls, is heard rolling, and stops.
	var tin := Loose.from_item(&"can_beans")
	b.add_child(tin)
	b.loose.append(tin)
	tin.blame_player(10.0)
	tin.global_transform = Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(4.0, 0.06, 6.9))
	tin.linear_velocity = Vector3(1.6, 0.0, 0.0)
	heard.clear()
	var rolling := 0.0
	while not tin.sleeping and rolling < 14.0:
		await frames(1)
		rolling += 1.0 / 60.0
	check(tin.rolled > 0.5 and count_heard(&"roll", tin) > 0, "a tin on its side rolls and is heard", "%.1f m, %d times" % [tin.rolled, count_heard(&"roll", tin)])
	check(tin.sleeping, "and comes to rest", "%.1f s" % rolling)

	# Glass dropped from a counter breaks; set down, it does not.
	var dropped := Loose.from_item(&"bottle")
	b.add_child(dropped)
	dropped.global_position = Vector3(3.6, 0.25, 7.2)
	await sim(1.0)
	check(is_instance_valid(dropped), "a bottle dropped a hand's width survives")
	if is_instance_valid(dropped):
		dropped.blame_player(5.0)
		dropped.global_transform = Transform3D(Basis.IDENTITY, Vector3(3.6, 1.35, 7.2))
		dropped.linear_velocity = Vector3.ZERO
		dropped.wake()
		heard.clear()
		await sim(1.2)
		check(not is_instance_valid(dropped) and loudest_heard(&"smash") >= 80.0, "from chest height it does not", "%.0f" % loudest_heard(&"smash"))

	# The storeroom door: handle, latch, one bang per slam.
	var sd: Draggable = b.doors[&"store"]
	sd.force_closed()
	await sim(0.5)
	check(is_zero_approx(sd.levers[0].rotation.z), "a handle left alone is level")
	sd.begin_grab(sd.handle_world(), true)
	await frames(8)
	check(sd.levers[0].rotation.z > 0.4, "taking hold turns it", "%.2f rad" % sd.levers[0].rotation.z)
	for i in 40:
		sd.request(0.03)
		await frames(1)
	check(sd.value > 0.8, "and the door follows the finger", "%.2f rad" % sd.value)
	heard.clear()
	for i in 14:
		sd.request(-0.16)
		await frames(1)
	sd.end_grab()
	await sim(1.5)
	check(is_zero_approx(sd.value) and count_heard(&"shut", sd) == 1, "slammed, it bangs once", "%d, at %.2f rad" % [count_heard(&"shut", sd), sd.value])
	check(sd._shiver == 0.0 and is_zero_approx(sd.levers[0].rotation.z), "and has stopped shaking")
	sd.begin_grab(sd.handle_world(), true)
	for i in 40:
		sd.request(0.03)
		await frames(1)
	heard.clear()
	for i in 6:
		sd.request(-0.11)
		await frames(1)
	sd.end_grab()
	await sim(2.0)
	check(is_zero_approx(sd.value) and count_heard(&"shut", sd) == 1, "thrown shut and let go, once again", "%d, at %.2f rad" % [count_heard(&"shut", sd), sd.value])

	# The view moves with the body, and never enough to make anyone ill.
	var most_move := 0.0
	var most_tilt := 0.0
	player.place(Vector3(2.0, 0.05, 6.8), -PI * 0.5)
	Game.touch_ui = true
	for i in 200:
		main.hud._stick_vec = Vector2(0, -1.0) if i < 130 else Vector2.ZERO
		if i > 60 and i < 90:
			player.look(Vector2(14.0 if i < 75 else -14.0, 0.0))
		await frames(1)
		most_move = maxf(most_move, player.cam.position.length())
		most_tilt = maxf(most_tilt, player.cam.rotation.length())
	check(most_move > 0.008 and most_move <= 0.035, "running is felt in the view", "%.1f cm" % (most_move * 100.0))
	check(most_tilt <= 0.018, "but it never lurches", "%.2f degrees" % rad_to_deg(most_tilt))
	Game.camera_motion = false
	for i in 60:
		main.hud._stick_vec = Vector2(0, 0.9)
		await frames(1)
	main.hud._stick_vec = Vector2.ZERO
	Game.touch_ui = false
	check(player.cam.position == Vector3.ZERO and player.cam.rotation == Vector3.ZERO, "and it can be switched off")
	Game.camera_motion = true
	await sim(9.0)
	check(awake().is_empty(), "everything has settled again", ", ".join(awake()))


func _run() -> void:
	await frames(40)
	b = Game.building
	g = Game.graph
	player = Game.player
	hunter = Game.hunter

	print("\n== boot")
	check(Game.state == Game.State.PLAYING, "run starts after the intro")
	check(g.rooms.size() == 9 and g.portals.size() == 9, "9 rooms, 9 openings", "%d / %d" % [g.rooms.size(), g.portals.size()])
	check(b.doors.size() == 3 and b.draggables.size() >= 7, "3 doors, fridge and drawers exist", "%d draggables" % b.draggables.size())
	check(player.is_on_floor() and absf(player.global_position.y) < 0.2, "player stands on the street", str(player.global_position))
	check(absf(hunter.global_position.y - Building.UP) < 0.25, "hunter rests on the ward floor", str(hunter.global_position))
	check(hunter.state == Hunter.State.DORMANT, "hunter starts dormant")
	check(g.room_at(b.spawn_pos) == &"outside", "spawn is outside")

	print("\n== rooms")
	var spots := {
		&"lobby": Vector3(4.5, 1, 11), &"corridor": Vector3(3, 1, 6.8), &"exam": Vector3(3, 1, 3),
		&"kitchen": Vector3(12, 1, 11), &"store": Vector3(13, 1, 3), &"stairs": Vector3(9, 1, 3),
		&"upper_hall": Vector3(7, 4.2, 6.8), &"ward": Vector3(2, 4.2, 2),
	}
	for id: StringName in spots:
		check(g.room_at(spots[id]) == id, "point lands in %s" % id, String(g.room_at(spots[id])))

	print("\n== sound")
	var nest_ear := b.nest_pos + Vector3.UP * 1.5
	var lobby := Vector3(4.5, 0.1, 12.0)
	var balcony_ear := Vector3(4.5, Building.UP + 1.5, 6.9)
	var fridge := Vector3(15.4, 1.0, 9.6)
	print("     lobby -> nest      walk %5.1f  run %5.1f  door-slam %5.1f" % [level_at(lobby, 20, nest_ear), level_at(lobby, 38, nest_ear), level_at(lobby, 55, nest_ear)])
	print("     lobby -> balcony   creep %5.1f  walk %5.1f  run %5.1f" % [level_at(lobby, 12, balcony_ear), level_at(lobby, 20, balcony_ear), level_at(lobby, 38, balcony_ear)])
	var kdoor: Draggable = b.doors[&"kitchen"]
	var shut := level_at(fridge, 70, nest_ear)
	kdoor.value = 1.6
	kdoor._apply()
	var open := level_at(fridge, 70, nest_ear)
	kdoor.value = 0.0
	kdoor._apply()
	print("     fridge -> nest     door shut %5.1f  door open %5.1f" % [shut, open])
	check(level_at(lobby, 6, balcony_ear) < 8.0, "crouched steps in the lobby are not heard from the balcony")
	check(level_at(lobby, 38, balcony_ear) > 8.0, "running in the lobby is heard from the balcony")
	check(level_at(lobby, 20, nest_ear) < hunter.threshold(), "walking in does not wake it")
	check(open > shut + 5.0, "a shut door muffles the fridge", "%.1f vs %.1f" % [shut, open])
	check(level_at(fridge, 85, nest_ear) > hunter.threshold() or open > hunter.threshold(), "a loud kitchen wakes it")

	print("\n== navigation")
	var waited := 0
	while not b.nav_ready() and waited < 600:
		await frames(1)
		waited += 1
	check(b.nav_ready(), "navigation mesh is ready", "after %d frames" % waited)
	for id: StringName in g.rooms:
		if id == &"outside":
			continue
		var room: RoomGraph.Room = g.rooms[id]
		for wp in room.wander_points:
			var path := b.find_path(b.nest_pos, wp)
			var last := path[path.size() - 1]
			var length := 0.0
			for i in range(1, path.size()):
				length += path[i].distance_to(path[i - 1])
			var ok := Vector2(last.x - wp.x, last.z - wp.z).length() < 0.6 and absf(last.y - wp.y) < 0.6
			check(ok, "path from the nest to %s %s" % [id, wp], "%d points, %.1f m, ends %s" % [path.size(), length, last])

	print("\n== front door: slow is silent, fast is loud")
	var door := b.entry_door
	deafen(true)   # the fast push below would (rightly) wake it and derail the later checks
	player.place(Vector3(4.5, 0.05, 15.4), 0.0)
	await frames(10)
	heard.clear()
	check(door.begin_grab(door.handle_world(), false), "front door can be grabbed")
	for i in 150:
		door.request(0.0065)
		await frames(1)
	check(door.value > 0.6, "slow push opens it", "%.2f rad" % door.value)
	check(loudest_heard(&"creak") == 0.0, "slow push makes no noise", "%.1f" % loudest_heard(&"creak"))
	door.end_grab()
	await sim(4.0)
	check(is_zero_approx(door.value), "it swings shut by itself", "%.2f" % door.value)
	check(door.portal.open < 0.01, "shut door closes the sound path")
	heard.clear()
	door.begin_grab(door.handle_world(), false)
	for i in 30:
		door.request(0.09)
		await frames(1)
	door.end_grab()
	check(loudest_heard(&"creak") > 35.0 or loudest_heard(&"slam") > 35.0, "fast push is loud", "creak %.0f slam %.0f" % [loudest_heard(&"creak"), loudest_heard(&"slam")])
	check(level_at(door.handle_world(), loudest_heard(&"creak"), nest_ear) >= hunter.threshold(), "forcing the front door is enough to wake it", "%.1f vs %.1f" % [level_at(door.handle_world(), loudest_heard(&"creak"), nest_ear), hunter.threshold()])
	await sim(4.0)
	deafen(false)

	print("\n== touch: finger on the door")
	Game.touch_ui = true
	player.place(Vector3(4.5, 0.05, 15.4), 0.0)
	await frames(5)
	var handle_px := player.cam.unproject_position(door.handle_world())
	var press := InputEventScreenTouch.new()
	press.index = 1
	press.position = handle_px
	press.pressed = true
	Input.parse_input_event(press)
	await frames(3)
	check(player.grabbed == door, "touching the door grabs it", "at %s" % handle_px)
	var pos := handle_px
	var px := 0.0
	for i in 60:
		var drag := InputEventScreenDrag.new()
		drag.index = 1
		drag.relative = Vector2(0, -6)
		pos += drag.relative
		drag.position = pos
		Input.parse_input_event(drag)
		px += 6.0
		await frames(1)
	check(door.value > 0.5, "dragging up pushes it open", "%.2f rad after %d px" % [door.value, int(px)])
	var up := InputEventScreenTouch.new()
	up.index = 1
	up.position = pos
	up.pressed = false
	Input.parse_input_event(up)
	await frames(3)
	check(player.grabbed == null, "lifting the finger lets go")
	Game.touch_ui = false
	await sim(4.0)

	print("\n== walking in")
	player.place(Vector3(4.5, 0.05, 15.2), 0.0)
	door.begin_grab(door.handle_world(), false)
	for i in 260:
		door.request(0.0065)     # slowly: this is the quiet way in
		await frames(1)
	Game.touch_ui = true
	for i in 200:
		door.request(0.0065)
		main.hud._stick_vec = Vector2(0, -0.5)   # thumbstick eased forward
		await frames(1)
	main.hud._stick_vec = Vector2.ZERO
	door.end_grab()
	await frames(2)
	Game.touch_ui = false
	check(g.is_inside(player.global_position) and player.global_position.z < 13.6, "player walks through the doorway", str(player.global_position))
	await sim(5.0)
	check(is_zero_approx(door.value), "the door shuts behind them", "%.2f" % door.value)
	check(main._inside_mix > 0.9, "the building closes in (light and sound)", "%.2f" % main._inside_mix)
	check(main._env.ambient_light_energy < 0.1, "it is dark inside", "%.3f" % main._env.ambient_light_energy)

	check(hunter.state == Hunter.State.DORMANT, "coming in quietly does not wake it", str(hunter.state))

	print("\n== it wakes")
	player.place(Vector3(2.0, 0.05, 12.5), 0.0)
	var guard := 0
	while hunter.state == Hunter.State.DORMANT and guard < 60 * 40:
		await frames(1)
		guard += 1
	check(hunter.state == Hunter.State.WANDER, "it wakes after a while inside", "%.1f s inside" % Game.time_inside)
	await sim(14.0)
	var hr := g.room_at(hunter.global_position)
	check(hr == &"ward" or hr == &"upper_hall", "it paces upstairs first", String(hr))
	check(hunter.global_position.distance_to(b.nest_pos) > 1.0, "it actually moves", str(hunter.global_position))
	check(Game.state == Game.State.PLAYING and Game.catches == 0, "nobody was caught while standing still")

	print("\n== it hears, hunts, searches, gives up")
	player.place(Vector3(3.0, 0.05, 2.0), 0.0)     # hide in the exam room
	player.crouching = true
	await frames(5)
	var bang := Vector3(4.6, 0.1, 10.6)
	NoiseBus.emit_noise(bang, 78.0, &"impact", null, false)
	await frames(2)
	check(hunter.state == Hunter.State.HUNT, "a loud noise downstairs starts a hunt", str(hunter.state))
	guard = 0
	var reached := false
	while guard < 60 * 45:
		await frames(1)
		guard += 1
		if hunter.global_position.distance_to(bang) < 3.2 and hunter.global_position.y < 1.0:
			reached = true
			break
	check(reached, "it comes down the stairs to where the sound was", "%.1f s, at %s" % [guard / 60.0, hunter.global_position])
	guard = 0
	while hunter.state == Hunter.State.HUNT and guard < 600:
		await frames(1)
		guard += 1
	check(hunter.state == Hunter.State.SEARCH, "then it searches the spot", str(hunter.state))
	guard = 0
	while hunter.state == Hunter.State.SEARCH and guard < 60 * 60:
		await frames(1)
		guard += 1
	check(hunter.state == Hunter.State.WANDER, "and eventually gives up", "%.1f s" % (guard / 60.0))
	check(Game.catches == 0, "a silent, hidden player was not found")

	print("\n== it opens doors")
	var kd: Draggable = b.doors[&"kitchen"]
	check(kd.is_blocking(), "kitchen door starts shut")
	NoiseBus.emit_noise(Vector3(12.5, 0.1, 11.0), 80.0, &"impact", null, false)
	guard = 0
	reached = false
	while guard < 60 * 50:
		await frames(1)
		guard += 1
		if g.room_at(hunter.global_position) == &"kitchen":
			reached = true
			break
	check(reached, "it gets into the kitchen through the shut door", "%.1f s, door %.2f, at %s" % [guard / 60.0, kd.value, hunter.global_position])

	print("\n== a bang beside it stuns it")
	guard = 0
	while hunter.state != Hunter.State.WANDER and guard < 60 * 60:
		await frames(1)
		guard += 1
	NoiseBus.emit_noise(hunter.global_position + Vector3(1.2, 0.1, 0.0), 85.0, &"smash", null, false)
	await frames(2)
	check(hunter.state == Hunter.State.STUNNED, "glass smashing next to it stuns it", str(hunter.state))
	await sim(4.3)
	check(hunter.state == Hunter.State.HUNT and hunter.enraged > 0.0, "then it hunts harder", "%s enraged %.0f" % [hunter.state, hunter.enraged])

	print("\n== caught")
	guard = 0
	while hunter.state != Hunter.State.WANDER and guard < 60 * 90:
		await frames(1)
		guard += 1
	player.crouching = false
	player.inventory.append(&"can_beans")
	var at := hunter.global_position + Vector3(0.5, 0.0, 0.0)
	player.place(at, 0.0)
	await frames(4)
	check(Game.state == Game.State.CAUGHT, "touching it gets you caught", str(Game.state))
	await sim(4.5)
	check(Game.state == Game.State.PLAYING and Game.catches == 1, "no game over: play continues")
	check(not g.is_inside(player.global_position), "you wake up outside", str(player.global_position))
	check(not player.has_pack and not player.inventory.has(&"can_beans"), "it kept the pack")
	var packs := 0
	for c in b.get_children():
		if c is Pickup and (c as Pickup).is_pack:
			packs += 1
			check((c as Pickup).pack_items.has(&"can_beans"), "the pack still holds what you carried")
			check(g.is_inside((c as Pickup).global_position), "the pack is left inside", str((c as Pickup).global_position))
	check(packs == 1, "exactly one pack lies in the building", str(packs))
	check(is_zero_approx(door.value), "the front door is shut again")

	print("\n== out alive")
	player.inventory.append(&"tin_antibiotics")
	player.place(Vector3(4.5, 0.05, 12.0), 0.0)
	await frames(5)
	player.place(Vector3(4.5, 0.05, 18.4), PI)
	await frames(5)
	check(Game.state == Game.State.ESCAPED, "walking away with loot ends the run", str(Game.state))
	check(get_tree().paused, "the summary pauses the world")
	main.overlays.continue_requested.emit()
	get_tree().paused = false
	await frames(3)
	check(Game.state == Game.State.PLAYING, "you can go back in")

	print("\n== hands: fridge, drawers, pickups, notes, throwing")
	hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	deafen(true)
	var fridge_door: Draggable = null
	var drawer: Draggable = null
	for d in b.draggables:
		if d.pop_loudness > 0.0:
			fridge_door = d
		elif d.mode == Draggable.Mode.SLIDE and drawer == null:
			drawer = d
	check(fridge_door != null and drawer != null, "fridge door and a drawer exist")
	player.place(Vector3(14.0, 0.05, 9.9), -PI * 0.5)
	await frames(5)
	heard.clear()
	fridge_door.begin_grab(fridge_door.handle_world(), false)
	var dir := -1.0 if absf(fridge_door.min_value) > absf(fridge_door.max_value) else 1.0
	for i in 360:
		fridge_door.request(dir * 0.004)
		await frames(1)
	var gentle_pop := loudest_heard(&"pop")
	check(absf(fridge_door.value) > 0.25, "easing the fridge open works", "%.2f rad" % fridge_door.value)
	check(gentle_pop > 0.0 and gentle_pop < 30.0, "the seal gives quietly when eased", "%.0f" % gentle_pop)
	check(loudest_heard(&"creak") == 0.0, "and the hinge stays silent", "%.0f" % loudest_heard(&"creak"))
	fridge_door.end_grab()
	# The same fridge, yanked.
	fridge_door.value = 0.0
	fridge_door._free = false
	fridge_door._stick = 0.0
	fridge_door._stick_time = 0.0
	fridge_door._apply()
	heard.clear()
	fridge_door.begin_grab(fridge_door.handle_world(), false)
	for i in 30:
		fridge_door.request(dir * 0.09)
		await frames(1)
	fridge_door.end_grab()
	check(loudest_heard(&"pop") > 55.0, "yanking it is the loudest thing in the building", "pop %.0f creak %.0f" % [loudest_heard(&"pop"), loudest_heard(&"creak")])

	drawer.begin_grab(drawer.handle_world(), false)
	for i in 60:
		drawer.request(0.006)
		await frames(1)
	drawer.end_grab()
	check(drawer.value > 0.2, "a drawer slides open", "%.2f m" % drawer.value)

	# Take the keys from the reception desk by tapping them.
	player.place(Vector3(6.4, 0.05, 10.9), 0.0)
	player._pitch = -0.5
	player._head.rotation.x = -0.5
	await frames(5)
	var keys: Pickup = null
	var note: Pickup = null
	for c in b.get_children():
		if c is Pickup and (c as Pickup).item_id == &"keys":
			keys = c
		elif c is Pickup and (c as Pickup).item_id == &"note_reception":
			note = c
	check(keys != null and note != null, "keys and note lie on the desk")
	player.tap(player.cam.unproject_position(keys.global_position))
	await frames(3)
	check(player.has_item(&"keys"), "tapping the keys takes them", str(player.inventory))
	var read_before := Game.notes_read.size()
	player.tap(player.cam.unproject_position(note.global_position))
	await frames(3)
	check(Game.notes_read.size() == read_before + 1 and main.overlays._note.visible, "tapping the note opens it")
	main.overlays._note_opened_at = -10.0
	main.overlays._close_note()
	await frames(3)
	check(not main.overlays._note.visible and not get_tree().paused, "and it can be put down again")

	var store: Draggable = b.doors[&"store"]
	check(store.locked, "storeroom starts locked")
	check(not store.begin_grab(store.handle_world(), false), "it stays shut without the key")
	check(store.begin_grab(store.handle_world(), player.has_item(&"keys")) and not store.locked, "the keys open it")
	store.end_grab()
	check((g.rooms[&"store"] as RoomGraph.Room).wanderable, "once open, it can wander in there too")

	# Throw a bottle down the corridor.
	player.inventory.append(&"bottle")
	player.place(Vector3(3.0, 0.05, 6.8), -PI * 0.5)
	await frames(5)
	heard.clear()
	check(player.can_throw(), "a bottle can be thrown")
	player.throw_item()
	await sim(3.0)
	check(loudest_heard(&"smash") >= 80.0, "it smashes where it lands", "%.0f" % loudest_heard(&"smash"))
	var smash_pos := Vector3.ZERO
	for ev in heard:
		if ev.kind == &"smash":
			smash_pos = ev.pos
	check(smash_pos.x > 6.0, "well away from the thrower", str(smash_pos))
	check(b.surface_at(smash_pos) == &"glass", "leaving broken glass to step on")

	print("\n== a building that answers back")
	# A door let go mid-swing keeps going, and takes the bottles behind it along.
	var bottles: Array[Loose] = []
	for l in b.loose:
		# Wherever the earlier checks left them: the hunter has been through this door.
		if is_instance_valid(l) and l.material == &"glass" and g.room_at(l.global_position) == &"kitchen":
			bottles.append(l)
	check(bottles.size() == 2, "two bottles stand behind the kitchen door", str(bottles.size()))
	var stand := [Vector3(11.9, 0.149, 8.56), Vector3(11.78, 0.149, 8.9)]
	kd.force_closed()
	for i in bottles.size():
		bottles[i].linear_velocity = Vector3.ZERO
		bottles[i].angular_velocity = Vector3.ZERO
		bottles[i].global_transform = Transform3D(Basis.IDENTITY, stand[i])
		bottles[i].hits = 0
	player.place(Vector3(11.5, 0.05, 6.9), PI)
	await sim(1.0)
	heard.clear()
	var swing := -1.0 if absf(kd.min_value) > absf(kd.max_value) else 1.0
	kd.begin_grab(kd.handle_world(), false)
	for i in 9:
		kd.request(swing * 0.05)
		await frames(1)
	kd.end_grab()
	var let_go := absf(kd.value)
	await sim(1.2)
	check(absf(kd.value) > let_go + 0.15, "a door let go mid-swing keeps swinging", "%.2f -> %.2f rad" % [let_go, absf(kd.value)])
	var knocked := 0
	for i in bottles.size():
		if bottles[i].hits > 0 or bottles[i].global_position.distance_to(stand[i]) > 0.08:
			knocked += 1
	check(knocked > 0, "and knocks over what was stood behind it", "%d of %d" % [knocked, bottles.size()])
	var blamed := false
	for ev in heard:
		if ev.source is Loose and ev.by_player:
			blamed = true
	check(blamed, "which counts as the player's noise")

	# Walking into a row of bottles.
	var row: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and l.material == &"glass" and l.global_position.distance_to(Vector3(13.1, 0.15, 4.26)) < 0.2:
			row = l
	check(row != null, "a row of bottles stands in the storeroom")
	if row != null:
		var was := row.global_position
		player.place(Vector3(13.1, 0.05, 3.5), PI)
		await frames(10)
		heard.clear()
		Game.touch_ui = true
		for i in 70:
			main.hud._stick_vec = Vector2(0, -0.9)
			await frames(1)
		main.hud._stick_vec = Vector2.ZERO
		Game.touch_ui = false
		await sim(1.0)
		check(row.global_position.distance_to(was) > 0.1, "walking through them kicks them over", "%.2f m" % row.global_position.distance_to(was))
		check(loudest_heard(&"impact") > 10.0, "and that is heard", "%.0f" % loudest_heard(&"impact"))

	# The hunter does not step round furniture, and its own clatter is not news to it.
	var chair: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and not l.small and g.room_at(l.global_position) == &"lobby" and absf(l.global_transform.basis.y.y) > 0.9:
			chair = l
			break
	check(chair != null, "there is a chair in the lobby")
	if chair != null:
		var chair_was := chair.global_position
		hunter.global_position = chair_was + Vector3(-0.3, 0.0, 0.0)
		hunter.global_position.y = 0.02
		await frames(4)
		heard.clear()
		for i in 20:
			hunter.velocity = Vector3(1.6, 0.0, 0.0)
			hunter._shove_loose()
			await frames(1)
		await sim(1.0)
		check(chair.global_position.distance_to(chair_was) > 0.15, "the hunter knocks a chair out of its way", "%.2f m" % chair.global_position.distance_to(chair_was))
		var own := 0
		for ev in heard:
			if ev.source == chair:
				own += 1
		check(own == 0, "without that counting as a noise to hunt", str(own))
		hunter.velocity = Vector3.ZERO

	await _physical()

	# Only what can be seen is drawn.
	kd.force_closed()
	player.place(Vector3(4.5, 0.05, 11.0), 0.0)
	await frames(6)
	check(not (b._zones[&"kitchen"] as Node3D).visible, "the kitchen is not drawn behind its shut door")
	check(not (b._zones[&"outside"] as Node3D).visible, "the street is not drawn from inside")
	check((b._zones[&"corridor"] as Node3D).visible, "the corridor is, from the lobby")
	player.place(Vector3(12.5, 0.05, 11.0), 0.0)
	await frames(6)
	check((b._zones[&"kitchen"] as Node3D).visible, "the kitchen is drawn when you stand in it")

	# The phone renderer lights a surface with at most eight spots.
	var worst := 0
	var worst_room := ""
	for id: StringName in g.rooms:
		var n := 2      # the torch and its spill
		for light in b.find_children("*", "SpotLight3D", true, false):
			var sl := light as SpotLight3D
			for box: AABB in (g.rooms[id] as RoomGraph.Room).boxes:
				var nearest := sl.global_position.clamp(box.position, box.end)
				if nearest.distance_to(sl.global_position) <= sl.spot_range:
					n += 1
					break
		if n > worst:
			worst = n
			worst_room = String(id)
	check(worst <= 8, "no room is reached by more than eight spotlights", "%d in %s" % [worst, worst_room])

	main.overlays.open_pause()
	await frames(3)
	check(get_tree().paused, "pause menu pauses")
	main.overlays.close_pause()
	await frames(3)
	check(not get_tree().paused, "and resumes")

