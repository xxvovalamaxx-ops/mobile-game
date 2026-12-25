extends Node
## Plays the build with no screen attached and checks that it behaves.
##
##   godot --headless --fixed-fps 60 res://tests/tests.tscn -- --skip-intro [--only=save,hands | --part=1/3 | --list]
##
## Exit code 0 when every check passes, 1 when one does not or a script breaks, 2 for a section or part there is none of.
## `--only` runs those sections of the list below, `--part` a third of them (or whatever share): the parts together are
## always the whole list, and each can run beside the others when it has a home folder of its own. `--list` names them.

## What there is to run, in this order, and the seconds it takes alone: only the parts are shared out by them.
## A name without a function below is tests/test_<name>.gd.
const SECTIONS := {
	"living": 2,      # before anything has walked through the building: it asks whether all lies where it was put
	"story": 24, "feel": 3, "extras": 1, "standing_water": 1, "real_light": 1, "yard": 1, "heavens": 1, "nurse": 1, "sound": 4, "greens": 1,
	"roots": 1, "iron": 1, "sign": 1, "phone": 1, "upper": 1, "flat_bed": 9, "hud": 2, "weight": 2, "fallen": 2, "travels": 1,
	"save": 27, "save_loss": 22, "hands": 36, "visits": 8,      # last: these start the game over and over, each time in a new building
}
const OWN_GAMES: Array[String] = ["save", "save_loss", "hands", "visits"]

var main: Node
var b: Building
var g: RoomGraph
var player: Player
var hunter: Hunter
var checks := 0
var fails := 0
var heard: Array[Dictionary] = []


## A script error ends the function it happens in, and with it every check that was still to come. Nobody would miss them.
class Broken extends Logger:
	var scripts := 0

	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String, _editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		scripts += 1 if error_type == ERROR_TYPE_SCRIPT else 0


func _ready() -> void:
	var todo := _chosen()
	if todo.is_empty():
		return
	var broken := Broken.new()
	OS.add_logger(broken)
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(7)
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	# With no display attached the window has no size; give the UI a real one.
	get_tree().root.size = Vector2i(1280, 720)
	Game.rng.seed = 7
	NoiseBus.noise_emitted.connect(func(ev: Dictionary) -> void: heard.append(ev))
	await _run(todo)
	if broken.scripts > 0:
		check(false, "no script broke while it ran", "%d errors" % broken.scripts)
	print("\n%d checks, %d failed" % [checks, fails])
	get_tree().quit(1 if fails > 0 else 0)


## Frames fly by here, and the engine's sound thread can still be reading what two frames later is freed: that was a crash
## in the middle of a run. Waiting for it to finish its step, once a frame, is enough; a phone's frames are long.
func _process(_delta: float) -> void:
	AudioServer.lock()
	AudioServer.unlock()


## The sections this run is for. None: there is nothing to run, and the program ends.
func _chosen() -> Array[String]:
	var all: Array[String] = []
	all.assign(SECTIONS.keys())
	var out := all
	for a in OS.get_cmdline_user_args():
		if a == "--list":
			for id in all:
				print("%-15s %3d s" % [id, SECTIONS[id]])
			get_tree().quit()
			return []
		elif a.begins_with("--only="):
			out = []
			out.assign(a.trim_prefix("--only=").split(","))
		elif a.begins_with("--part="):
			var share := a.trim_prefix("--part=").split("/")
			var of := share[1].to_int() if share.size() == 2 else 0
			var which := share[0].to_int()
			out = _part(all, which, of) if which >= 1 and which <= of else ([a] as Array[String])
	for id in out:
		if not all.has(id):
			printerr("There is no section or part \"%s\". The sections: %s" % [id, ", ".join(all)])
			get_tree().quit(2)
			return []
	if out.is_empty():      # more parts than sections
		print("\n0 checks, 0 failed")
		get_tree().quit()
	return out


## The longest first, each to whoever has the least to do.
func _part(all: Array[String], which: int, of: int) -> Array[String]:
	var by_length := all.duplicate()
	by_length.sort_custom(func(x: String, y: String) -> bool: return SECTIONS[x] > SECTIONS[y] or (SECTIONS[x] == SECTIONS[y] and all.find(x) < all.find(y)))
	var load: Array[int] = []
	load.resize(of)
	var mine: Array[String] = []
	for id: String in by_length:
		var least := load.find(load.min())
		load[least] += SECTIONS[id]
		if least == which - 1:
			mine.append(id)
	return all.filter(func(id: String) -> bool: return mine.has(id))


func _run(todo: Array[String]) -> void:
	await frames(40)
	b = Game.building
	g = Game.graph
	player = Game.player
	hunter = Game.hunter
	for id in todo:
		if not OWN_GAMES.has(id):
			await _clean()
		if has_method("_" + id):
			await call("_" + id)
		else:
			await (load("res://tests/test_%s.gd" % id) as GDScript).new().run(self)


## Sections leave the run wherever they finished: caught, paused, at the summary. The next one starts in a game that goes on.
func _clean() -> void:
	get_tree().paused = false
	Game.state = Game.State.PLAYING
	player.input_locked = false
	var waited := 0
	while not b.nav_ready() and waited < 600:
		await frames(1)
		waited += 1


## Wait until every loose body lies still, `most` seconds at the longest.
func rest(most: float) -> void:
	for i in ceili(most * 4.0):
		if awake().is_empty():
			return
		await frames(15)


## The torch and hand the player sees all the time: no shadows in the beam, cheap, lens follows the switch.
func _check_held_torch() -> void:
	var tris := {}
	var shadows := 0
	for mi: MeshInstance3D in player._rig.find_children("*", "MeshInstance3D", true, false):
		if mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			shadows += 1
		var count := 0
		for i in mi.mesh.get_surface_count():
			var arrays := mi.mesh.surface_get_arrays(i)
			var index: Variant = arrays[Mesh.ARRAY_INDEX]
			count += ((index as PackedInt32Array).size() if index != null else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
		tris[String(mi.name)] = count
	check(tris.get("Hand", 99999) < 15500 and tris.get("Torch", 99999) < 8000, "held hand and torch are within budget", str(tris))
	check(shadows == 0, "nothing held casts a shadow into the beam", "%d do" % shadows)
	var was := player.flashlight_on
	player._set_flashlight(true, true)
	var lit := player._held.lens.emission_energy_multiplier > 0.0 and player._light.visible and player._held.glare.visible
	player._set_flashlight(false, true)
	if Extras.on(&"heavens"):
		player._held.dim(1.0)      # the real sky does this in every picture, torch or no torch
	check(lit and is_zero_approx(player._held.lens.emission_energy_multiplier) and not player._held.glare.visible, "the lens glows only while the torch is on")
	player._set_flashlight(was, true)
	_check_hands()


## However the hands move, the beam leaves the lens and points where the torch points.
func _check_hands() -> void:
	var held := player._held
	var missing: PackedStringArray = []
	for key: StringName in [&"press", &"squeeze", &"loose", &"grab", &"push", &"fling"]:
		if not held._shapes.has(key):
			missing.append(key)
	check(missing.is_empty(), "the hands know how to do everything", ", ".join(missing))
	if not missing.is_empty():
		return
	var far := 0.0
	var off := 0.0
	var tilt := 0.0
	for i in 240:
		held.move(1.0 / 60.0, 3.9 if i < 120 else 1.2, fmod(i * 0.09, 1.0), 1.0 if i % 22 < 11 else -1.0, 0.0 if i < 120 else 1.0, i > 180, 1.0, 1.0)
		player._rig.position = Player.HAND_REST + held.shift
		player._rig.global_basis = player.cam.global_basis * Basis.from_euler(held.turn)
		far = maxf(far, held.shift.length())
		tilt = maxf(tilt, held.turn.length())
		var lens := held.find_child("Lens", true, false) as MeshInstance3D
		var middle := lens.to_global(lens.mesh.get_aabb().get_center())
		off = maxf(off, player._light.to_local(middle).slide(Vector3.BACK).length())
	check(off < 0.006, "the beam leaves the middle of the lens in every pose", "%.1f mm off" % (off * 1000.0))
	check(far < 0.085 and tilt < 0.2, "the torch stays in its corner of the view", "%.3f m, %.2f rad" % [far, tilt])
	check(held.left.visible, "a hand goes to what is being pushed")
	held.reach(Vector3(0.0, -0.4, -1.0))
	held.move(0.05, 0.0, 0.0, 1.0, 0.0, false, 0.0, 1.0)
	for i in 90:
		held.move(1.0 / 60.0, 0.0, 0.0, 1.0, 0.0, false, 0.0, 1.0)
	check(not held.left.visible, "and is put away afterwards")


## The street face stands in for the flat one: its door is the one that opens, its steps can be walked.
func _check_front() -> void:
	var flat := 0
	for s: Dictionary in b.shell:
		if s.facade and is_instance_valid(s.mesh) and (s.mesh as MeshInstance3D).visible:
			flat += 1
	check(flat == 0, "no flat box is left on the street side", "%d show" % flat)
	var leaf := b.entry_door.get_node_or_null(^"FrontLeaf") as MeshInstance3D
	check(leaf != null and leaf.visible and not (b.entry_door.get_node(^"Leaf") as Node3D).visible, "the front door wears its own leaf")
	var size := leaf.mesh.get_aabb() if leaf != null else AABB()
	check(size.position.x > -0.04 and size.end.x < 1.13 and size.size.y > 2.0, "and that leaf hangs on its hinge", str(size))
	var space := b.get_world_3d().direct_space_state
	var last := NAN
	var worst := 0.0
	var ends := Vector2.ZERO
	var z := 17.0
	while z > 14.2:
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(4.5, 1.0, z), Vector3(4.5, -1.0, z), 1))
		var y: float = hit.position.y if not hit.is_empty() else -9.0
		if is_nan(last):
			ends.x = y
		else:
			worst = maxf(worst, absf(y - last))
		last = y
		ends.y = y
		z -= 0.05
	check(worst < 0.03 and absf(ends.x - HeroFront.YARD) < 0.01 and absf(ends.y) < 0.02, "two steps go up to the door without a stumble", "from %.2f to %.2f, %.3f at most" % [ends.x, ends.y, worst])


## The corridor's ivy (src/world/hero_ivy.gd): cheap, out of the doorways, and alive to a draught.
func _check_ivy() -> void:
	var leaves := 0
	var in_the_way := 0
	var draws := 0
	var blade: ShaderMaterial
	for n in get_tree().get_nodes_in_group(HeroIvy.GROUP):
		draws += 1
		var mmi := n as MultiMeshInstance3D
		if mmi == null or mmi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or mmi.visibility_range_begin != HeroIvy.NEAR:
			continue
		blade = mmi.material_override
		leaves += mmi.multimesh.instance_count
		for i in mmi.multimesh.instance_count:
			var p := mmi.position + mmi.multimesh.get_instance_transform(i).origin
			if g.room_at(Vector3(p.x, 0.1, p.z)) != &"corridor" or p.y > 1.6:
				continue
			for side: Array in [[4.7, 3.5], [4.7, 6.6], [4.7, 8.5], [4.7, 12.5], [7.9, 3.5], [7.9, 11.0]]:
				if absf(p.z - float(side[0])) < 0.3 and p.x > float(side[1]) + 0.1 and p.x < float(side[1]) + 1.0:
					in_the_way += 1
	check(leaves > 4000 and draws <= 150, "the ivy is there, a few draws in all", "%d leaves, %d pieces" % [leaves, draws])
	check(in_the_way == 0, "no ivy hangs across a doorway at head height", "%d leaves" % in_the_way)
	Mats.set_wind(1.0)
	var blown: float = blade.get_shader_parameter(&"sway") if blade != null else 0.0
	Mats.set_wind(0.0)
	check(blade != null and blown > float(blade.get_shader_parameter(&"sway")) * 2.0, "a draught moves the ivy", "%.3f" % blown)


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
	await rest(8.0)
	check(awake().is_empty(), "left alone, nothing in the building is awake", ", ".join(awake()))
	var before: Array = b.find_children("*", "Shatter", true, false)
	check(before.size() >= 1 and before.all(func(s: Shatter) -> bool: return s.settled), "the bottle thrown earlier is a settled pile", str(before.size()))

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
		main.hud._stick_vec = Vector2(0, -1.45) if i < 130 else Vector2.ZERO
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
	await rest(9.0)
	check(awake().is_empty(), "everything has settled again", ", ".join(awake()))


## One visit from the gate to the way out, and what is left of the building after it. Each step needs the ones before.
func _story() -> void:
	print("\n== boot")
	check(Game.state == Game.State.PLAYING, "run starts after the intro")
	check(g.rooms.size() == 12 and g.portals.size() == 14, "12 rooms, 14 openings", "%d / %d" % [g.rooms.size(), g.portals.size()])
	check(b.doors.size() == 6 and b.draggables.size() >= 10, "6 doors, fridge and drawers exist", "%d draggables" % b.draggables.size())
	check(player.is_on_floor() and absf(player.global_position.y) < 0.2, "player stands on the street", str(player.global_position))
	check(absf(hunter.global_position.y - Building.UP) < 0.25, "hunter rests on the ward floor", str(hunter.global_position))
	check(hunter.state == Hunter.State.DORMANT, "hunter starts dormant")
	_check_held_torch()
	_check_ivy()
	_check_front()
	var alarm := b.loose.filter(func(l: Variant) -> bool: return is_instance_valid(l) and l.material == &"glass" and minf(l.global_position.distance_to(Vector3(11.2, 0.15, 8.56)), l.global_position.distance_to(Vector3(11.32, 0.15, 8.9))) < 0.05)
	check(alarm.size() == 2, "two bottles stand behind the kitchen door", str(alarm.size()))
	TestItems.run(self)
	check(g.room_at(b.spawn_pos) == &"outside", "spawn is outside")

	print("\n== rooms")
	var spots := {
		&"lobby": Vector3(4.5, 1, 11), &"corridor": Vector3(3, 1, 6.8), &"exam": Vector3(3, 1, 3),
		&"kitchen": Vector3(12, 1, 11), &"store": Vector3(13, 1, 3), &"stairs": Vector3(9, 1, 3),
		&"upper_hall": Vector3(7, 4.2, 6.8), &"ward": Vector3(2, 4.2, 2),
		&"flat_hall": Vector3(12, 4.2, 6.8), &"flat_living": Vector3(12, 4.2, 11), &"flat_bed": Vector3(13, 4.2, 3),
	}
	var astray: PackedStringArray = []
	for id: StringName in spots:
		if g.room_at(spots[id]) != id:
			astray.append("%s is taken for %s" % [id, g.room_at(spots[id])])
	check(astray.is_empty(), "a point in each of the %d rooms is in that room" % spots.size(), ", ".join(astray))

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
	check(level_at(lobby, 8.6, balcony_ear) < 8.0, "crouched steps in the lobby are not heard from the balcony")
	check(level_at(lobby, 38, balcony_ear) > 8.0, "running in the lobby is heard from the balcony")
	check(level_at(lobby, 20, nest_ear) < hunter.threshold(), "walking in does not wake it")
	check(open > shut + 5.0, "a shut door muffles the fridge", "%.1f vs %.1f" % [shut, open])
	check(level_at(fridge, 85, nest_ear) > hunter.threshold(), "a loud kitchen wakes it")

	print("\n== navigation")
	var waited := 0
	while not b.nav_ready() and waited < 600:
		await frames(1)
		waited += 1
	check(b.nav_ready(), "navigation mesh is ready", "after %d frames" % waited)
	var ways := 0
	var lost: PackedStringArray = []
	for id: StringName in g.rooms:
		if id == &"outside":
			continue
		var room: RoomGraph.Room = g.rooms[id]
		for wp in room.wander_points:
			var path := b.find_path(b.nest_pos, wp)
			var last := path[path.size() - 1]
			ways += 1
			if Vector2(last.x - wp.x, last.z - wp.z).length() >= 0.6 or absf(last.y - wp.y) >= 0.6:
				lost.append("%s %s ends %s" % [id, wp, last])
	check(ways >= g.rooms.size() - 1 and lost.is_empty(), "from the nest there is a way to every place it wanders to", "%d places%s" % [ways, "" if lost.is_empty() else ": " + ", ".join(lost)])

	# The lobby is full of things now. None of them may shut a way through it.
	for to: Array in [["behind the reception desk", Vector3(6.6, 0.0, 9.0)], ["the front door, past the birch", Vector3(4.5, 0.0, 13.4)], ["the front of the desk", Vector3(7.2, 0.0, 10.8)]]:
		var way := b.find_path(Vector3(3.5, 0.0, 7.0), to[1])
		var stop := way[way.size() - 1]
		check(Vector2(stop.x - to[1].x, stop.z - to[1].z).length() < 0.4, "the lobby leaves a way to %s" % to[0], "ends %s" % stop)
	# The corridor's old doors stand where they stopped (src/world/hero_doors.gd):
	# solid, and out of the way.
	var room_for := SphereShape3D.new()
	room_for.radius = 0.45
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = room_for
	ask.collision_mask = 1 | (1 << 6)
	var door_clear := true
	for at: Vector3 in [Vector3(3.99, 1.0, 5.1), Vector3(3.99, 1.0, 4.6), Vector3(3.95, 1.0, 4.3), Vector3(3.86, 1.0, 4.0), Vector3(3.7, 1.0, 3.6)]:
		ask.transform = Transform3D(Basis.IDENTITY, at)
		door_clear = door_clear and b.get_world_3d().direct_space_state.intersect_shape(ask, 1).is_empty()
	check(door_clear, "ninety centimetres to walk past the open exam room door")
	for leaf: Array in HeroDoors.LEAVES:
		var mid: Vector3 = leaf[1]
		var across := (leaf[4] as Vector3) * 0.3
		var hit := b.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(mid - across, mid + across, 1))
		check(not hit.is_empty(), "an old door is solid", str(mid))

	print("\n== front door: slow is silent, fast is loud")
	var door := b.entry_door
	deafen(true)   # the fast push below would (rightly) wake it and derail the later checks
	player.place(Vector3(4.5, 0.05, 15.4), 0.0)
	await frames(10)
	heard.clear()
	door.begin_grab(door.handle_world(), false)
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
	player.place(Vector3(3.0, 0.05, 1.1), 0.0)     # hide in the exam room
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

	print("\n== the ward")
	check(b.nest_pos.distance_to(DressWard.NEST) < 0.5, "it sleeps in the hollow of its nest")
	var bare: PackedStringArray = []
	for id: String in ["nest", "nest_fine", "nest_growth", "shelf", "toy", "shoe_l", "shoe_r", "pillow_small", "frame", "jar_buttons", "jar_shells", "jar_flowers", "spoon_0", "spoon_3",
			"mug_0", "locker", "drip", "pendant", "bed_sunk", "bed_slid", "bed_made", "curtain", "crack", "crumbs", "roots", "nest_heap", "window", "hoard_a", "hoard_b"]:
		var piece := DressWard.piece(id)
		var dressed := piece.mesh != null
		for i in (piece.mesh.get_surface_count() if dressed else 0):
			dressed = dressed and piece.get_surface_override_material(i) != null
		if not dressed:
			bare.append(id)
		piece.free()
	check(bare.is_empty(), "every model of ours in it is there and dressed", ", ".join(bare))
	check(HeroWard.parts("plaster").size() == 4 and HeroWard.parts("walls").size() == 1 and HeroWard.parts("ceiling").size() == 1 and HeroWard.parts("floor").size() == 1, "its walls, skirting, ceiling and boards are sculpted")
	# Beyond the far doorway lies a fallen wing, and it costs nothing where that doorway is out of sight.
	var wing: Array[int] = []
	for copy: String in ["wing_near", "wing_far", "wing_shade"]:
		var part := Game.building.find_child(copy, true, false) as MeshInstance3D
		var count := 0
		for i in part.mesh.get_surface_count() if part != null else 0:
			count += (part.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		wing.append(count)
	check(wing[0] > 0 and wing[1] > 0 and wing[2] > 0 and wing[0] + wing[2] <= 25000 and wing[1] + wing[2] <= 5000, "the fallen wing keeps to its triangles (%d near, %d far, %d for its shadows)" % [wing[0], wing[1], wing[2]])
	var sight := PortalCull.new(Game.building)
	var ruin := AABB(Vector3(16.0, 0.0, 4.7), Vector3(3.1, 3.0, 3.2))
	var beyond := PackedInt32Array([PortalCull.CELLS.keys().find(&"wing")])
	var seen: Array[int] = []
	for eye: Vector3 in [Vector3(9.0, 1.6, 6.3), Vector3(14.8, 1.6, 6.0), Vector3(4.5, 1.6, 12.0), Vector3(3.0, 1.6, 2.0), Vector3(11.5, 1.6, 11.0), Vector3(3.0, 4.8, 2.5), Vector3(4.5, 1.6, 20.0)]:
		sight.look(eye)
		seen.append(mini(sight.sees(ruin, beyond), 1))
	sight.free()
	check(seen == [1, 1, 0, 0, 0, 0, 0], "it is drawn only where the far doorway can be seen %s" % str(seen))
	var into_it := PhysicsRayQueryParameters3D.create(Vector3(14.5, 1.2, 6.3), Vector3(17.5, 1.2, 6.3), 1)
	check(not Game.building.get_world_3d().direct_space_state.intersect_ray(into_it).is_empty(), "and nobody walks into it")
	# A ceiling is a level plane: what hangs off it are stiff plates, a few centimetres down, and steel where the slab burst.
	for room: Array in [["kitchen", 3.0], ["exam", 3.0], ["ward", Building.TOP]]:
		var hung := (load("res://assets/models/own/%s/flakes.glb" % room[0]) as PackedScene).instantiate()
		var plates := hung.find_child("flakes", true, false) as MeshInstance3D
		var low := (plates.transform * plates.mesh.get_aabb()).position.y if plates != null else 0.0
		check(plates != null and low > float(room[1]) - 0.09 and low < float(room[1]) - 0.02 and hung.find_child("bars", true, false) != null, "the %s's ceiling is level, with stiff plates and bare bars" % room[0])
		hung.free()
	var kept := {}      # what it looks after stays where it was put until somebody touches it
	for l: Loose in b.loose:
		if is_instance_valid(l) and l.global_position.x < 6.0 and l.global_position.z < 4.7 and l.display_name in ["Bear", "Family photograph", "Spoon", "Small shoe", "Jar of buttons", "Enamel mug"]:      # in its nest: the flat has spoons of its own
			kept[l.display_name] = kept.get(l.display_name, 0) + (1 if l.global_position.y > Building.UP + 0.02 else 0)
	check(kept == {"Bear": 1, "Family photograph": 1, "Spoon": 4, "Small shoe": 2, "Jar of buttons": 1, "Enamel mug": 2}, "its things are where it left them", str(kept))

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
		hunter._search_left = minf(hunter._search_left, 0.5)      # how long it searches was looked at above
		await frames(1)
		guard += 1
	NoiseBus.emit_noise(hunter.global_position + Vector3(1.2, 0.1, 0.0), 85.0, &"smash", null, false)
	await frames(2)
	check(hunter.state == Hunter.State.STUNNED, "glass smashing next to it stuns it", str(hunter.state))
	guard = 0      # looked at as it comes round: what it goes for is a step away, and it may be there within a third of a second
	while hunter.state == Hunter.State.STUNNED and guard < 60 * 5:
		await frames(1)
		guard += 1
	check(hunter.state == Hunter.State.HUNT and hunter.enraged > 0.0, "then it hunts harder", "%s enraged %.0f" % [hunter.state, hunter.enraged])

	print("\n== caught")
	guard = 0
	while hunter.state != Hunter.State.WANDER and guard < 60 * 90:
		await frames(1)
		guard += 1
	player.crouching = false
	player.inventory.append(&"can_beans")
	# Beside it, on a side where there is floor: it may have stopped against a
	# wall, and a player placed inside one is thrown clear before it can touch.
	var at := hunter.global_position + Vector3(0.5, 0.0, 0.0)
	var closest := INF
	for i in 8:
		var spot := hunter.global_position + Vector3(0.5, 0.0, 0.0).rotated(Vector3.UP, i * PI / 4.0)
		var off := b.snap_to_nav(spot).distance_to(spot)
		if off < closest - 0.02:
			closest = off
			at = spot
	player.place(at, 0.0)
	await frames(4)
	check(Game.state == Game.State.CAUGHT, "touching it gets you caught", "state %s, it at %s, player put at %s" % [Game.state, hunter.global_position, at])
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
	# The modelled door must sit exactly where the thumb and the hinge think it is.
	var leaf := AABB()
	for c in fridge_door.get_children():
		if c is MeshInstance3D and (c as MeshInstance3D).mesh.get_aabb().size.y > 1.0:
			leaf = (c as MeshInstance3D).transform * (c as MeshInstance3D).mesh.get_aabb()
	check(absf(leaf.position.x) < 0.02 and absf(leaf.end.x - fridge_door.leaf_size.x) < 0.02 and leaf.end.y < 1.85 and leaf.end.z > 0.05,
		"the fridge door hangs on its hinge", str(leaf))
	var loot := 0
	for c in b.get_children():
		if c is Pickup and AABB(Vector3(15.1, 0.0, 9.2), Vector3(0.75, 1.8, 0.8)).has_point((c as Pickup).global_position):
			loot += 1
	check(loot == 4, "four things to find inside it", str(loot))
	var seats := 0
	for l in b.loose:
		if is_instance_valid(l) and not l.small and AABB(Vector3(9, -1, 8), Vector3(7, 4, 6)).has_point(l.global_position):
			seats += 1
	check(seats == 3, "three kitchen chairs to trip over", str(seats))
	# Whatever is shut under the worktop has to be the first thing a hand meets there.
	var behind: PackedStringArray = []
	var closed := 0
	for d: Draggable in b.draggables:
		var grip := d.handle_world()
		if absf(d.value) > 0.15 or not AABB(Vector3(12.6, 0.0, 8.1), Vector3(0.4, 0.88, 3.2)).has_point(grip):
			continue
		closed += 1
		var reach := PhysicsRayQueryParameters3D.create(Vector3(11.9, 1.6, grip.z), Vector3(11.9, 1.6, grip.z).lerp(grip, 1.1), player.INTERACT_MASK)
		var met := player.get_world_3d().direct_space_state.intersect_ray(reach)
		if met.is_empty() or met.collider != d:
			behind.append(String(d.name))
	check(closed >= 3 and behind.is_empty(), "the kitchen's drawers and doors can be reached", "%d shut, behind something: %s" % [closed, ", ".join(behind)])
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
	hunter._path = PackedVector3Array([Vector3(11.4, 0.0, 6.3), Vector3(14.6, 0.0, 6.3)])
	hunter._path_i = 0
	check(not hunter._path_goes_through(store.portal.pos), "a door it only walks past is none of its business")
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
	kd.force_closed()
	await frames(3)      # and nothing in its way while it moves
	# Bottles of its own: the hunter has been through this door, and may have broken the ones that stood there.
	var stand := [Vector3(11.2, 0.149, 8.56), Vector3(11.32, 0.149, 8.9)]
	for l in b.loose.duplicate():
		if is_instance_valid(l) and l.material == &"glass" and g.room_at(l.global_position) == &"kitchen":
			b.loose.erase(l)
			l.free()
	var bottles: Array[Loose] = []
	for i in stand.size():
		bottles.append(Loose.from_item(&"bottle"))
		b.add_child(bottles[i])
		b.loose.append(bottles[i])
	for i in bottles.size():
		bottles[i].linear_velocity = Vector3.ZERO
		bottles[i].angular_velocity = Vector3.ZERO
		bottles[i].global_transform = Transform3D(Basis.IDENTITY, stand[i])
		bottles[i].hits = 0
	player.place(Vector3(11.5, 0.05, 6.9), PI)
	await sim(1.6)      # what has just been put down makes no noise of its own for a second and a half
	heard.clear()
	var swing := -1.0 if absf(kd.min_value) > absf(kd.max_value) else 1.0
	kd.begin_grab(kd.handle_world(), false)
	for i in 9:
		kd.request(swing * 0.08)      # with a will: eased at 0.05 a bottle can go over without a sound
		await frames(1)
	kd.end_grab()
	var let_go := absf(kd.value)
	await sim(1.2)
	check(absf(kd.value) > let_go + 0.15, "a door let go mid-swing keeps swinging", "%.2f -> %.2f rad" % [let_go, absf(kd.value)])
	var knocked := 0
	for i in bottles.size():
		# Glass struck hard enough is gone by now, and that is knocked over too.
		if not is_instance_valid(bottles[i]) or bottles[i].hits > 0 or bottles[i].global_position.distance_to(stand[i]) > 0.08:
			knocked += 1
	check(knocked > 0, "and knocks over what was stood behind it", "%d of %d" % [knocked, bottles.size()])
	var blamed := false
	for ev in heard:
		if ev.by_player and (ev.kind == &"smash" or (is_instance_valid(ev.source) and ev.source is Loose)):
			blamed = true
	check(blamed, "which counts as the player's noise")

	# Walking into a row of bottles.
	var row: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and l.material == &"glass" and l.global_position.distance_to(Vector3(13.1, 0.15, 3.36)) < 0.2:
			row = l
	check(row != null, "a row of bottles stands in the storeroom")
	if row != null:
		var was := row.global_position
		player.place(Vector3(13.1, 0.05, 2.6), PI)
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

	# What is on the storeroom's bent shelves can be taken, and stays up when it is nudged awake.
	var stock := {}
	for n in b.find_children("*", "StaticBody3D", true, false):
		if n is Pickup and g.room_at((n as Pickup).global_position) == &"store":
			stock[(n as Pickup).item_id] = int(stock.get((n as Pickup).item_id, 0)) + 1
	var want := {&"lamp_oil": 1, &"first_aid": 1, &"can_beans": 2, &"battery": 2, &"rope": 1, &"water_bottle": 1, &"bottle": 1}
	check(want.keys().all(func(id: StringName) -> bool: return int(stock.get(id, 0)) >= int(want[id])), "the storeroom still holds what it held", str(stock))
	var shelved: Array[Loose] = []
	var stood: Array[Vector3] = []
	for l in b.loose:
		if is_instance_valid(l) and g.room_at(l.global_position) == &"store" and l.global_position.y > 0.3:
			shelved.append(l)
			stood.append(l.global_position)
			l.wake()
	await sim(2.0)
	var dropped := 0
	for i in shelved.size():
		if not is_instance_valid(shelved[i]) or shelved[i].global_position.distance_to(stood[i]) > 0.12:
			dropped += 1
	check(shelved.size() > 12 and dropped == 0, "tins and boxes keep their places on the shelves", "%d of %d moved" % [dropped, shelved.size()])
	# The room is crammed, but there is a way in for whoever lives here, and an arm's length to everything worth having.
	var way_in := true
	for far_spot: Vector3 in (g.rooms[&"store"] as RoomGraph.Room).wander_points:
		var way := b.find_path(Vector3(13.05, 0.0, 4.2), far_spot)
		way_in = way_in and way[way.size() - 1].distance_to(far_spot) < 0.35
	check(way_in, "it can walk from the storeroom door to the far end")
	var too_far := ""
	for n in b.find_children("*", "StaticBody3D", true, false):
		if n is Pickup and g.room_at((n as Pickup).global_position) == &"store":
			var find_at := (n as Pickup).global_position
			var stand_at := b.snap_to_nav(Vector3(find_at.x, 0.0, find_at.z))
			if Vector2(stand_at.x - find_at.x, stand_at.z - find_at.z).length() > 1.0:
				too_far += " %s" % (n as Pickup).item_id
	check(too_far == "", "every find in the storeroom is within reach of where you can stand", too_far)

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
	player.place(b.spawn_pos, b.spawn_yaw)
	await frames(6)
	check((b._zones[&"outside"] as Node3D).visible and not (b._zones[&"lobby"] as Node3D).visible, "from the gate the street is drawn and the lobby is not")
	check((b._zones[&"entry"] as Node3D).visible, "the front door keeps its frame while it is shut")
	var lane := PhysicsShapeQueryParameters3D.new()
	var body := CapsuleShape3D.new()
	body.radius = 0.35
	body.height = 1.6
	lane.shape = body
	lane.collision_mask = 1 | (1 << 6)
	var passable := true
	for i in 29:
		lane.transform.origin = b.spawn_pos.lerp(Vector3(4.5, 0.05, 14.9), i / 28.0) + Vector3(0, 0.95, 0)
		passable = passable and player.get_world_3d().direct_space_state.intersect_shape(lane, 1).is_empty()
	check(passable, "nothing in the yard blocks the path from the gate to the door")

	var renamed := 0
	for mi in b.hero_meshes:
		renamed += 1 if not String(mi.get_meta(&"hero")).ends_with(String(mi.name)) else 0
	check(renamed == 0, "every sculpted piece keeps its own name", str(renamed))
	if b.baked != null:
		var live := 0
		for light: Light3D in main.find_children("*", "Light3D", true, false):
			live += 1 if light.shadow_enabled and light.is_visible_in_tree() and light is SpotLight3D else 0
		check(live <= 1, "with baked light, only the torch throws a moving shadow", str(live))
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

	await _hunter_body()
	# The sections above leave the run wherever they finished. Say what was left, then start clean.
	print("     left behind: state %s, paused %s, locked %s" % [Game.state, get_tree().paused, player.input_locked])
	get_tree().paused = false
	Game.state = Game.State.PLAYING
	player.input_locked = false
	await frames(5)
	print("\n== water")
	var w := b.water
	check(w.depth_at(Vector3(7.85, 0.0, 6.3)) > 0.9 and w.depth_at(Vector3(3.0, 0.0, 6.8)) == 0.0 and w.depth_at(Vector3(7.85, Building.UP, 6.3)) == 0.0,
		"the corridor puddle is where it looks, and only downstairs")
	hunter.set_physics_process(false)
	for i in 16:      # whatever was walked in earlier dries
		if w.live_prints() == 0:
			break
		await sim(1.0)
	check(w.live_prints() == 0, "old footprints have dried", str(w.live_prints()))
	# The player walks through the corridor puddle and out the other side.
	player.place(Vector3(8.25, 0.05, 6.3), PI * 0.5)
	await frames(4)
	var before := w.prints
	for i in 170:
		player.velocity = Vector3(-1.7, 0.0, 0.0)
		player._footsteps(1.7 / 60.0)
		player.global_position.x -= 1.7 / 60.0
		await frames(1)
	var left := w.prints - before
	check(left >= 3, "stepping out of a puddle leaves wet footprints", str(left))
	check(w.live_rings(&"corridor") > 0, "and wading rings the water", str(w.live_rings(&"corridor")))
	var lowest := INF
	for i in Water.PRINTS:
		if w._mark_left[i] > 0.0:
			lowest = minf(lowest, 1.0 - w.depth_at(w._marks.get_instance_transform(i).origin))
	check(lowest > 0.4, "none of them under water", "%.2f" % lowest)
	# So does the hunter, and its prints are its own.
	before = w.prints
	hunter.global_position = Vector3(7.85, 0.02, 6.3)
	await frames(2)
	for i in 220:
		hunter.global_position.x += 1.4 / 60.0
		await frames(1)
	var its := 0
	for i in Water.PRINTS:
		if w._mark_left[i] > 0.0 and w._mark_data[i].g > 0.5:
			its += 1
	check(w.prints - before >= 3 and its == w.prints - before, "the hunter leaves its own trail", "%d, %d bare" % [w.prints - before, its])
	await sim(Water.PRINT_LIFE[Water.BARE] + 0.5)
	check(w.live_prints() == 0 and w._marks.visible_instance_count == 0, "all of it dries up", str(w.live_prints()))
	# A tin kicked into the water disturbs it.
	var tin: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and l.small and l.material == &"metal":
			tin = l
			break
	var was_splashes := w.splashes
	w._rings.clear()
	tin.global_position = Vector3(7.85, 0.5, 6.1)
	tin.linear_velocity = Vector3(0.4, -1.0, 0.0)
	tin.sleeping = false
	await sim(0.7)
	check(w.live_rings(&"corridor") > 0 and w.splashes > was_splashes, "a tin landing in a puddle splashes", "%d rings" % w.live_rings(&"corridor"))

	main.overlays.open_pause()
	await frames(3)
	check(get_tree().paused, "pause menu pauses")
	main.overlays.close_pause()
	await frames(3)
	check(not get_tree().paused, "and resumes")


## The body: feet that do not skate, a head that fits under a door, and a
## stillness that means it has heard you.
func _hunter_body() -> void:
	var body := hunter._body
	# Leave it exactly as it was found: other checks need it asleep, or still.
	var was := {"global_position": hunter.global_position, "rotation": hunter.rotation, "state": hunter.state, "state_time": hunter.state_time,
		"velocity": hunter.velocity, "last_heard_time": hunter.last_heard_time, "last_heard_pos": hunter.last_heard_pos, "_gait": hunter._gait}
	var ran := hunter.is_physics_processing()
	hunter.set_physics_process(false)
	check(body.skeleton.get_bone_count() <= 70, "the hunter's skeleton fits a phone", "%d bones" % body.skeleton.get_bone_count())
	var tris := 0
	var by_size := {"near": 0, "mid": 0, "far": 0}
	for node in body.find_children("*", "MeshInstance3D", true, false):
		for size: String in by_size:
			if String(node.name).ends_with(size):
				for i in (node as MeshInstance3D).mesh.get_surface_count():
					by_size[size] += ((node as MeshInstance3D).mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	tris = by_size["near"]
	check(tris > 15000 and tris < 40000, "close up it has 40k triangles at most", "%d" % tris)
	check(by_size["mid"] < 9000 and by_size["far"] < 3000, "and far fewer at a distance", str(by_size))
	hunter.global_position = Vector3(9.5, 0.02, 7.1)
	hunter.rotation.y = PI * 0.5
	for pace: Array in [[Hunter.State.WANDER, Hunter.SPEED_WANDER, "wandering", 0.21], [Hunter.State.HUNT, Hunter.SPEED_HUNT, "hunting", 0.66]]:      # last: the slip at footfall as measured, so that it cannot grow unseen
		hunter.state = pace[0]
		hunter.velocity = -hunter.global_basis.z * float(pace[1])
		hunter._gait = 0.0
		var skate := 0.0
		var landing := 0.0
		var planted := 0
		var landed := 0
		var tallest := 0.0
		var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
		for i in 1500:                                  # enough strides to meet the worst frame of a footfall
			hunter._gait += float(pace[1]) / 60.0 / HunterBody.STEP * PI
			body.animate(hunter, 1.0 / 60.0)
			tallest = maxf(tallest, body.joint("head").y + 0.27)
			for f in 2:
				var at := body.joint(["toe_L", "toe_R"][f])
				# While it is flat on the ground: after the toes have come down, before the heel lifts far.
				# Two frames are compared, so the earlier one must be past the toes' coming down (0.14) too.
				var duty := 0.60 if pace[0] == Hunter.State.WANDER else 0.44
				var phase := fposmod(hunter._gait / TAU + 0.5 * f, 1.0) / duty
				var before := phase - float(pace[1]) / 60.0 / HunterBody.STEP * 0.5 / duty
				var slip := absf((at.z - feet[f].z) * 60.0 - float(pace[1]))
				if i > 90 and before > 0.14 and phase < 0.80:
					planted += 1
					skate = maxf(skate, slip)
				elif i > 90 and before >= 0.0 and before <= 0.14:      # heel down, toes still falling
					landed += 1
					landing = maxf(landing, slip)
				feet[f] = at
		check(planted > 40 and skate < 0.35, "%s, its feet hold the ground" % pace[2], "%d frames, off by %.2f m/s" % [planted, skate])
		check(landed > 4 and landing < float(pace[3]), "%s, nor do they slip as they land" % pace[2], "%d frames, off by %.3f m/s" % [landed, landing])
		check(tallest < 2.08, "%s, it fits under a door head" % pace[2], "%.2f m" % tallest)
		if pace[0] == Hunter.State.WANDER:
			var reach := maxf(absf(body.joint("hand_L").x), absf(body.joint("hand_R").x))
			check(reach > 0.5, "one hand trails along the wall", "%.2f m out" % reach)
	hunter.state = Hunter.State.WANDER
	hunter.last_heard_time = -100.0
	for i in 60:
		body.animate(hunter, 1.0 / 60.0)
	# It hears something behind its left shoulder: ears first, then the head, nothing else.
	hunter.state = Hunter.State.LISTEN
	hunter.state_time = 0.0
	hunter.velocity = Vector3.ZERO
	hunter.last_heard_time = Game.now()
	hunter.last_heard_pos = hunter.to_global(Vector3(-3.0, 0.0, -1.5))
	var before := body.now.hand[0]
	var moved := 0.0
	var early := 0.0
	for i in 180:
		hunter.state_time += 1.0 / 60.0
		body.animate(hunter, 1.0 / 60.0)
		if i == 18:
			early = absf(Basis(body._turn[body._bone["head"]]).get_euler().y)
			moved = body.now.hand[0].distance_to(before)
	var yaw := Basis(body._turn[body._bone["head"]]).get_euler().y
	check(moved < 0.01 and early < 0.4, "hearing something stops it dead", "hand %.3f m" % moved)
	check(yaw > 0.75, "and then its head turns to the sound", "%.2f rad" % yaw)
	var fine := true
	for i in body.skeleton.get_bone_count():
		fine = fine and body.skeleton.get_bone_global_pose(i).origin.is_finite()
	check(fine, "no joint is ever nowhere")
	for key: String in was:
		hunter.set(key, was[key])
	hunter.set_physics_process(ran)
	await frames(1)


func _finger(index: int, pos: Vector2, down: bool) -> void:
	var ev := InputEventScreenTouch.new()
	ev.index = index
	ev.position = pos
	ev.pressed = down
	Input.parse_input_event(ev)


func _slide(index: int, pos: Vector2, rel: Vector2) -> void:
	var ev := InputEventScreenDrag.new()
	ev.index = index
	ev.position = pos
	ev.relative = rel
	Input.parse_input_event(ev)


func _hud() -> void:
	print("\n== the interface")
	var hud: Hud = main.hud
	deafen(true)
	hunter.set_physics_process(false)
	Game.tension = 0.0
	Game.touch_ui = true
	player.inventory.append(&"bottle")
	player.place(Vector3(4.5, 0.05, 11.0), 0.0)
	hud.modal = false     # the summary shown earlier is still up
	await frames(30)

	var screen := Rect2(Vector2.ZERO, hud.size)
	var mm := hud.size.y / 64.9     # short side of a 6.1 inch phone
	var small := INF
	var clear := INF
	var inside := true
	# The floor ahead and the torch in the hand stay in view.
	var keep := Rect2(hud.size * Vector2(0.25, 0.5), hud.size * Vector2(0.59, 0.5))
	var covered := ""
	for id: StringName in hud._buttons:
		var btn: Dictionary = hud._buttons[id]
		small = minf(small, btn.hit * 2.0 / mm)
		inside = inside and screen.grow(-btn.radius).has_point(btn.center) and btn.hit > btn.radius * 1.3
		if btn.center.distance_to((btn.center as Vector2).clamp(keep.position, keep.end)) < btn.radius:
			covered = String(id)
		for other: StringName in hud._buttons:
			if other != id:
				clear = minf(clear, btn.center.distance_to(hud._buttons[other].center) - btn.hit - hud._buttons[other].hit)
	check(small >= 9.0, "a thumb has 9 mm to hit on a 6.1 inch phone", "%.1f mm" % small)
	check(inside, "buttons are on the screen and easier to hit than they look")
	check(clear >= 0.0, "no two of them compete for a thumb", "%.0f apart" % clear)
	check(covered == "" and hud._stick_home.x + 81.0 * hud._s < keep.position.x, "nothing covers the floor ahead or the torch", covered)
	check(Hud.insets(Vector2(2400, 1080), Rect2(110, 0, 2290, 1060)) == Vector2(110, 20), "a notch pushes both sides in alike")

	var torch_at: Vector2 = hud._buttons[&"light"].center + Vector2(0, -46) * hud._s
	var was_on := player.flashlight_on
	_finger(2, torch_at, true)
	await frames(6)
	check(player.flashlight_on != was_on, "a thumb just outside the ring still finds the torch")
	check(hud._glow[&"light"].y > 0.9, "and the button shows it is down")
	_finger(2, torch_at, false)
	await frames(30)
	check(hud._glow[&"light"].y < 0.1, "until the thumb lifts")
	if player.flashlight_on != was_on:
		player.toggle_flashlight()

	_finger(3, Vector2(200, 560) * hud._s, true)
	await frames(2)
	_slide(3, Vector2(200, 500) * hud._s, Vector2(0, -60) * hud._s)
	await frames(3)
	check(player.move_input.y > 0.7, "the thumbstick walks forward", "%.2f" % player.move_input.y)
	hud.modal = true
	await frames(2)
	check(hud._stick_vec == Vector2.ZERO, "a note coming up lets go of the stick")
	hud.modal = false
	_finger(3, Vector2(200, 500) * hud._s, false)

	await sim(11.0)
	check(is_zero_approx(hud._presence), "left alone, the controls fade back", "%.2f" % hud._presence)
	check(hud._vitals_alpha < 0.05, "and so do the heartbeat and noise lines when nothing happens", "%.2f" % hud._vitals_alpha)
	_finger(4, hud.size * Vector2(0.7, 0.3), true)
	await frames(12)
	_finger(4, hud.size * Vector2(0.7, 0.3), false)
	check(hud._presence > 0.9, "a touch brings them back", "%.2f" % hud._presence)

	NoiseBus.emit_noise(player.global_position, 38.0, &"step", player, true)
	var bar := 0.0
	for i in 12:
		await frames(1)
		bar = maxf(bar, hud._noise_shown)
	var top := hud._noise_peak
	await sim(1.0)
	check(is_equal_approx(bar, 38.0) and hud._noise_shown < 2.0, "the noise bar rises with a sound and falls after it", "%.0f then %.0f" % [bar, hud._noise_shown])
	check(is_equal_approx(top, 38.0) and hud._noise_peak > hud._noise_shown, "its peak lingers", "%.0f" % top)
	check(hud.door_carry() > 20.0 and hud.door_carry() < 38.0, "the mark for a shut door lies between a walk and a run", "%.1f" % hud.door_carry())

	var beats: Array[int] = []
	var ordered := true
	var tall := 0.0
	for fear: float in [0.0, 1.0]:
		Game.tension = fear
		await sim(4.0)
		var pts := hud.trace_points()
		var spikes := 0
		for i in range(1, pts.size() - 1):
			ordered = ordered and pts[i].x >= pts[i - 1].x
			tall = maxf(tall, absf(pts[i].y))
			if pts[i].y > 0.4 and pts[i].y > pts[i - 1].y and pts[i].y >= pts[i + 1].y:
				spikes += 1
		beats.append(spikes)
	check(beats[1] >= beats[0] + 2, "the heartbeat line crowds up with fear", "%d beats in sight, then %d" % [beats[0], beats[1]])
	check(ordered and tall < 1.2, "and stays a clean line inside its frame", "%.2f" % tall)

	hud.mirrored = true
	check(hud._stick_home.x > hud.size.x * 0.5 and hud._buttons[&"crouch"].center.x < hud.size.x * 0.5, "it can be mirrored for the left hand")
	hud.mirrored = false
	Game.tension = 0.0
	Game.touch_ui = false
	hunter.set_physics_process(true)
	deafen(false)
