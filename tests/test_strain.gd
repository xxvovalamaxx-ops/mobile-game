extends "res://tests/test_hands.gd"
## Checks for the extra "Doors that give" (src/free_hands/door_strain.gd): the real hunter at the real doors, and what
## an ear beside them gets of it. Called by run_tests.gd (`t`) after the test it takes its hands from; alone with
## `-- --skip-intro --only=strain`. With `--tell` as well it writes down every sound of every blow, with `--tune` it
## tries more kinds of blocks.

const KITCHEN_GOAL := Vector3(11.5, 0.0, 11.3)
const HALL := Vector3(9.8, 0.05, 6.3)
const BED_GOAL := Vector3(12.1, Building.UP, 2.6)
const BED_HALL := Vector3(12.6, Building.UP + 0.05, 6.6)
const FAR := Vector3(3.0, 0.05, 1.1)

var ears: Array[Dictionary] = []      # {clip, at, db, pitch, when}, of what was heard near `door`
var door: DoorStrain
var tell := false
var _names := {}                      # recording -> clip


func run(tests: Node) -> void:
	t = tests
	tell = OS.get_cmdline_user_args().has("--tell")
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	saves._wipe()
	_switch()
	await start()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			await _record(arg.trim_prefix("--out="))
			return
	if OS.get_cmdline_user_args().has("--tune"):
		await _tuning()
	await _tiles()
	await _boards()
	await _different()
	await _never_for_ever()
	await _you()
	await _at_rest()
	await _kept()
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	Extras.forced = ""


func start() -> void:
	var on: PackedStringArray = ["hands", "strain"]
	for extra: Dictionary in Extras.LIST:
		if not on.has(String(extra.id)) and Extras.on(extra.id):
			on.append(String(extra.id))
	Extras.forced = ",".join(on)
	await saves._start()
	b = t.b
	p = t.player
	h = t.hunter
	w = Brawn.of(h)
	while not b.nav_ready():
		await t.frames(1)
	await t.frames(30)
	for clip: StringName in Sfx._takes:
		for take: AudioStream in Sfx._takes[clip]:
			if not _names.has(take) or clip == DoorStrain.CREAK:
				_names[take] = clip
	quiet()
	p.has_pack = true


# ------------------------------------------------------------ an ear at the door

func now() -> float:
	return Engine.get_physics_frames() / 60.0


func listen(to: DoorStrain) -> void:
	door = to
	ears.clear()
	var scene := t.get_tree().current_scene
	if not scene.child_entered_tree.is_connected(_heard):
		scene.child_entered_tree.connect(_heard)


func _heard(node: Node) -> void:
	if node is AudioStreamPlayer3D:
		_note.call_deferred(node, now())       # it is put in its place right after


func _note(v: AudioStreamPlayer3D, when: float) -> void:
	if not is_instance_valid(v) or door == null or not is_instance_valid(door):
		return
	var at := v.global_position
	if at.distance_to(door.global_position + Vector3.UP) > 2.6:
		return
	var e := {"clip": _names.get(v.stream, &"?"), "at": at, "db": v.volume_db, "pitch": v.pitch_scale, "when": when, "loud": v.unit_size, "where": where(at)}
	ears.append(e)
	if tell:
		print("        %6.2f  %-16s %-12s %5.1f dB  x%.2f  walls %.0f" % [when, e.clip, e.where, e.db, e.pitch, v.attenuation_filter_cutoff_hz])


## Which part of the door that is.
func where(at: Vector3) -> String:
	var best := ""
	var near := 0.3
	var parts := {"top hinge": door.hinge_world(true), "low hinge": door.hinge_world(false), "handle": door.handle_world()}
	if door._rub_at != null:
		parts["feet"] = door._rub_at.global_position
	for part: String in parts:
		if at.distance_to(parts[part]) < near:
			near = at.distance_to(parts[part])
			best = part
	if best != "":
		return best
	var l := door.to_local(at)
	if absf(l.z) < 0.15 and l.y > 0.4:
		return "leaf"
	return "floor" if l.y < 0.15 else "behind it"


# ------------------------------------------------------------ blocks

func wooden_chair() -> FreeLoose:
	return solid(Vector3(0.42, 0.88, 0.45), &"wood", 4.0, Vector3(13.4, 0.0, 10.5))


## Set against it from the room it opens to, as the hands would.
func set_at(l: FreeLoose, d: DoorStrain, x: float = 0.9) -> void:
	var s := Matter.set_against(l, d, d.global_position + d._inward() * 1.2, x)
	l.global_transform = s.xf
	l.linear_velocity = Vector3.ZERO
	l.angular_velocity = Vector3.ZERO
	l.jam(d, s.hold, s.leans)
	await t.frames(3)


func new_door(d: DoorStrain) -> void:
	d.force_closed()
	d.frame = 1.0
	d.sag = d._sag0
	d._bent = Vector2.ZERO
	d._live = false
	d._skid = 0.0
	d._near = 0.0
	await t.frames(2)


func of(clip: StringName, part: String = "") -> Array[Dictionary]:
	return ears.filter(func(e: Dictionary) -> bool: return e.clip == clip and (part == "" or String(e.where).contains(part)))


func mean(of_them: Array[Dictionary], what: String) -> float:
	var sum := 0.0
	for e in of_them:
		sum += float(e[what])
	return sum / maxf(of_them.size(), 1.0)


## A clean doorway: what stands by it in the building would be in the measurements.
func clear_way(d: DoorStrain) -> void:
	for l: FreeLoose in b.loose.duplicate():
		if is_instance_valid(l) and l.global_position.distance_to(d.global_position + d.global_basis.x * 0.5 + d._inward() * 0.7) < 1.5:
			await clear_out([l])


## You, listening from inside the room, out of its reach.
func inside(d: DoorStrain, far: float = 2.2) -> void:
	p.place(d.global_position + d._inward() * far + d.global_basis.x * 0.5 + Vector3.UP * 0.05, 0.0)


## Every step of the door while it is being worked at.
var steps: Array[Dictionary] = []
var _watched: FreeLoose


func _step() -> void:
	if door != null and is_instance_valid(door):
		if tell and Engine.get_physics_frames() % 12 == 0:
			print("               %6.2f  open %.3f  load %4.0f  push %3.0f  you %3.0f  %s  share %.2f  you stand %.2f off" % [now(), door.value, door.load, door.ai_push, door._yours(),
				"busy" if door.ai_busy else "idle", door._share, absf(p.global_position.z - door.global_position.z)])
		var rub := door._rub_voice
		steps.append({"when": now(), "open": absf(door.value), "rub": rub.pitch_scale if rub != null and is_instance_valid(rub) and rub.playing else 0.0, "held": is_instance_valid(_watched) and _watched.jam_door == door,
			"foot": absf(door._rub_at.global_position.z - door.global_position.z) if door._rub_at != null else 0.0})


## One try at the door, listened to and written down.
func attack(d: DoorStrain, state: int, what: FreeLoose = null, enraged: float = 0.0) -> Dictionary:
	listen(d)
	steps.clear()
	_watched = what
	t.get_tree().physics_frame.connect(_step)
	var up := d.global_position.y > 1.0
	var got := await send(state, 40.0, BED_GOAL if up else KITCHEN_GOAL, BED_HALL if up else HALL, enraged)
	t.get_tree().physics_frame.disconnect(_step)
	h.global_position = b.nest_pos
	got["blows"] = of(&"thud", "leaf").size() + of(&"thud", "handle").size()
	return got


# ------------------------------------------------------------ the checks

func _switch() -> void:
	print("\n== strain: the switch")
	var was := Extras.forced
	var stands: Array[String] = []
	for asked: String in ["strain", "hands", "hands,strain"]:
		Extras.forced = asked
		Extras.choose()
		stands.append(String(Extras.kind(Draggable).get_global_name()))
	t.check(stands == ["Draggable", "FreeDoor", "DoorStrain"], "without free hands it is not there, without it the doors are as they were", str(stands))
	Extras.forced = was
	Extras.choose()


func _tiles() -> void:
	print("\n== strain: a chair under the handle, on tiles")
	var d: DoorStrain = b.doors[&"kitchen"]
	await clear_way(d)
	await new_door(d)
	var chair := wooden_chair()
	await set_at(chair, d)
	inside(d)
	var stroll := await attack(d, Hunter.State.WANDER, chair)
	t.check(stroll.gave_up and d.frame == 1.0 and chair.jam_door == d, "wandering, it leaves the door and does it no harm", "%d blows" % stroll.blows)
	d.value = 0.0
	d._apply()
	await set_at(chair, d)
	await t.sim(3.0)
	var got := await attack(d, Hunter.State.HUNT, chair)
	t.check(got.in and got.blows >= 4 and got.blows <= 11, "hunting, it has the chair out from under the handle, but not at once", "%d blows, %.1f s" % [got.blows, got.seconds])
	var feet := of(&"scrape", "feet")
	t.check(feet.size() >= 4 and mean(feet, "db") > -8.0, "each blow the feet scrape", "%d times, %.0f dB" % [feet.size(), mean(feet, "db")])
	var out := PackedFloat32Array()
	for e in feet:
		out.append(absf((e.at as Vector3).z - d.global_position.z))
	t.check(out.size() > 2 and out[-1] > out[0] + 0.05, "where they are, further out every time", str(out))
	# Seconds between the first finger's breadth and the chair going over.
	var gap := -1.0
	var gone := -1.0
	var most := 0.0
	for s in steps:
		if gap < 0.0 and float(s.open) > 0.012:
			gap = s.when
		if not s.held and gone < 0.0:
			gone = s.when
		if s.held:
			most = maxf(most, s.open)
	t.check(gap > 0.0 and gone - gap > 2.0 and most < 0.2, "a thin gap opens well before the door does", "%.1f s before, %.1f cm at most" % [gone - gap, most * 85.0])
	await clear_out([chair])


func _boards() -> void:
	print("\n== strain: the same chair, on boards")
	var d: DoorStrain = b.doors[&"flat_bed"]
	await clear_way(d)
	await new_door(d)
	var chair := wooden_chair()
	await set_at(chair, d)
	inside(d)
	t.check(DoorStrain.ground(chair.global_position) == &"boards" and DoorStrain.ground(KITCHEN_SIDE) == &"tile", "it knows what the feet stand on")
	var foot: Vector3 = d._stance(chair, d._lean_of(chair)).foot
	var got := await attack(d, Hunter.State.HUNT, chair)
	t.check(got.gave_up and chair.jam_door == d and d.is_blocking(), "here it holds all its anger, once", "%d blows, %.1f s" % [got.blows, got.seconds])
	var slid := foot.distance_to(d._stance(chair, d._lean_of(chair)).foot)
	t.check(slid < 0.06 and of(&"scrape", "feet").is_empty(), "its feet bite", "%.1f cm" % (slid * 100.0))
	# Every blow: the leaf first, then the frame, at a hinge.
	var in_turn := 0
	for blow: Dictionary in ears.filter(func(e: Dictionary) -> bool: return e.clip == &"thud"):
		for e in of(DoorStrain.CREAK, "hinge"):
			if e.when > blow.when + 0.1 and e.when < blow.when + 0.5:
				in_turn += 1
				break
	t.check(in_turn >= got.blows - 1 and got.blows >= 5, "so the frame pays: it creaks after each blow", "%d of %d" % [in_turn, got.blows])
	t.check(d.frame < 0.85 and d.frame > 0.2, "and is weaker for it", "%.2f left" % d.frame)
	var fresh := of(DoorStrain.CREAK, "hinge")
	var early := [mean(fresh, "db"), mean(fresh, "pitch")]
	var screws := of(&"flashlight_click", "hinge")
	var on_floor := of(&"flashlight_click", "floor")
	var tries := 1
	while not got.in and tries < 6:
		await t.sim(2.0)
		got = await attack(d, Hunter.State.HUNT, chair)
		tries += 1
		screws.append_array(of(&"flashlight_click", "hinge"))
		on_floor.append_array(of(&"flashlight_click", "floor"))
	t.check(got.in and tries >= 2, "but not for ever", "%d tries" % tries)
	t.check(screws.size() >= 1 and on_floor.size() >= screws.size(), "on the way screws let go of the hinges, and are heard landing", "%d, %d ticks" % [screws.size(), on_floor.size()])
	if screws.size() > 0 and on_floor.size() > 0:
		t.check(float(on_floor[0].when) > float(screws[0].when) + 0.2 and float(on_floor[0].when) < float(screws[0].when) + 1.0, "after as long as such a fall takes", "%.2f s" % (float(on_floor[0].when) - float(screws[0].when)))
	var late := of(DoorStrain.CREAK, "hinge")
	t.check(late.is_empty() or (mean(late, "pitch") < early[1] and mean(late, "db") > early[0]), "a frame that is going sounds deeper and louder than a sound one", "x%.2f %.0f dB, was x%.2f %.0f dB" % [mean(late, "pitch"), mean(late, "db"), early[1], early[0]])
	await clear_out([chair])
	await new_door(d)


func _different() -> void:
	print("\n== strain: every block in its own voice")
	var d: DoorStrain = b.doors[&"kitchen"]
	inside(d, 3.0)
	var heard := {}
	for load: Array in [["light crates", 3, 6.0], ["cupboards", 2, 62.0]]:
		await new_door(d)
		var pile: Array = []
		for i in int(load[1]):
			pile.append(solid(Vector3(0.5, 0.45, 0.45), &"wood", load[2], Vector3(11.75, 0.46 * i, 8.27)))
			await settle(pile[-1])
		var got := await attack(d, Hunter.State.INVESTIGATE if load[0] == "light crates" else Hunter.State.HUNT)
		heard[load[0]] = {"pitch": mean(of(&"thud"), "pitch"), "ring": of(&"knock", "handle").size() / maxf(got.blows, 1.0), "blows": got.blows, "seconds": got.seconds,
			"voice": mean(of(&"knock", "feet") + of(&"knock", "behind"), "pitch"), "in": got.in, "rub": mean(steps.filter(func(s: Dictionary) -> bool: return s.rub > 0.0), "rub")}
		await clear_out(pile)
	var light: Dictionary = heard["light crates"]
	var heavy: Dictionary = heard["cupboards"]
	t.check(heavy.pitch < light.pitch * 0.92, "with weight behind it the leaf sounds dead", "x%.2f, crates x%.2f" % [heavy.pitch, light.pitch])
	t.check(heavy.voice < light.voice, "and what stands there answers deeper", "x%.2f, crates x%.2f" % [heavy.voice, light.voice])
	t.check(light.rub > 0.0 and heavy.rub > 0.0 and heavy.rub < light.rub, "the feet of both are heard going", "x%.2f, crates x%.2f" % [heavy.rub, light.rub])
	t.check(light.in and heavy.seconds > light.seconds * 1.5, "weight is time", "%.1f s, crates %.1f s" % [heavy.seconds, light.seconds])


func _never_for_ever() -> void:
	print("\n== strain: what cannot slide at all")
	var d: DoorStrain = b.doors[&"kitchen"]
	await new_door(d)
	var wall := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	cs.shape = BoxShape3D.new()
	(cs.shape as BoxShape3D).size = Vector3(1.6, 1.4, 0.2)
	wall.add_child(cs)
	b.add_child(wall)
	wall.global_position = Vector3(11.7, 0.7, 9.34)
	var row: Array = []
	for i in 2:
		row.append(solid(Vector3(0.6, 0.9, 0.58), &"wood", 30.0, Vector3(11.7, 0.0, 8.335 + 0.6 * i)))
		await settle(row[-1])
	inside(d, 3.4)
	var tries := 0
	var got := {"in": false}
	var blows := 0
	while not got.in and tries < 6:
		await t.sim(1.0)
		got = await attack(d, Hunter.State.HUNT)
		blows += int(got.blows)
		tries += 1
	t.check(got.in and blows > 7, "caught between the leaf and a wall it tears the door out of its frame, in the end", "%d tries, %d blows, %.2f of the frame left" % [tries, blows, d.frame])
	var calm := true
	for l: FreeLoose in row:
		calm = calm and l.global_position.y < 1.6 and l.linear_velocity.length() < 3.0
	t.check(calm, "and nothing flies about the room for it")
	await clear_out(row)
	wall.queue_free()
	# The leaf hangs into the room, and holds next to nothing.
	d.force_closed()
	await t.sim(0.5)
	var lean := Vector3.ZERO
	for part: Array in d._parts:
		if part[0] is MeshInstance3D and is_instance_valid(part[0]):
			lean = d.global_basis * ((part[0] as Node3D).basis * Vector3.UP)
			break
	t.check(d.frame <= 0.35 and lean.dot(d._inward()) > 0.004, "it hangs into the room by its top", "%.3f" % lean.dot(d._inward()))
	await new_door(d)


func _you() -> void:
	print("\n== strain: you against it")
	var d: DoorStrain = b.doors[&"kitchen"]
	await new_door(d)
	# By the hinge a shoulder is worth little. At the handle, with the thumb on it, more than it can push.
	p.place(Vector3(11.3, 0.05, 8.36), 0.0)
	await t.frames(5)
	var got := await attack(d, Hunter.State.HUNT)
	t.check(got.in or absf(d.value) > 0.3, "stood by the hinge, you are pushed aside", "%.1f s, %.2f rad" % [got.seconds, d.value])
	await new_door(d)
	p.place(Vector3(11.95, 0.05, 8.36), 0.0)
	await t.frames(5)
	d.begin_grab(d.handle_world(), false)
	got = await attack(d, Hunter.State.HUNT)
	d.end_grab()
	t.check(got.gave_up and d.is_blocking() and got.blows >= 5, "at the handle, with your weight and your thumb on it, it does not get in, this time", "%d blows, %.2f rad" % [got.blows, d.value])
	t.check(d.felt > 0.5, "and you feel each of them in the thumb", "%.2f" % d.felt)
	t.check(d.frame < 1.0, "the frame feels it as well", "%.2f" % d.frame)
	var there := d.felt
	var felt: Array[float] = []
	for far: float in [1.2, 6.0]:
		inside(d, far)
		d.shoulder(Matter.HUNT * Matter.HEAVE)
		felt.append(d.felt)
	t.check(felt[0] > 0.02 and felt[0] < there * 0.5 and felt[1] == 0.0, "two steps off it only comes through the floor, across the room not at all", str(felt))

	# Between two blows: a gap, and the thumb.
	var left: Array[float] = []
	for push: bool in [false, true]:
		await new_door(d)
		inside(d, 1.3)
		d.value = -0.1
		d._apply()
		d.begin_grab(d.handle_world(), false)
		d.ai_push = Matter.HUNT * 0.7
		d.ai_open(1.5)
		for i in 60:
			if push:
				d.request(0.02)
			await t.frames(1)
		left.append(absf(d.value))
		d.ai_stop()
		d.end_grab()
	t.check(left[1] < 0.04 and left[0] > 0.09, "shove, and the gap closes again; only hold, and it does not", "%.3f, %.3f rad" % [left[1], left[0]])
	# Nobody holds it alone for ever: hurt, it is stronger than a hand.
	await new_door(d)
	inside(d, 1.3)
	d.begin_grab(d.handle_world(), false)
	got = await attack(d, Hunter.State.HUNT, null, 40.0)
	d.end_grab()
	t.check(got.in, "a hand alone does not keep a hurt one out", "%.1f s" % got.seconds)
	await new_door(d)


func _at_rest() -> void:
	print("\n== strain: what it costs")
	await t.sim(5.0)
	var busy: Array[String] = []
	for d in b.draggables:
		if (d as DoorStrain)._live or ((d as DoorStrain)._rub_voice != null and (d as DoorStrain)._rub_voice.playing):
			busy.append(String(d.name))
	t.check(busy.is_empty(), "left alone, a door asks nothing and sounds nothing", str(busy))
	var d: DoorStrain = b.doors[&"kitchen"]
	var chair := wooden_chair()
	await set_at(chair, d)
	var cost: Array[int] = []
	for i in 21:
		var from := Time.get_ticks_usec()
		d.shoulder(Matter.HUNT * Matter.HEAVE)
		var took := Time.get_ticks_usec() - from
		cost.append(took)
		if tell:
			print("     a blow: %d us" % took)
	cost.sort()      # the middle one: this machine has other work as well
	t.check(cost[10] < 3000, "and a blow is worked out well within a frame", "%d us, %d at worst" % [cost[10], cost[-1]])
	await clear_out([chair])
	await new_door(d)


func _kept() -> void:
	print("\n== strain: in a kept run")
	var d: DoorStrain = b.doors[&"kitchen"]
	d.frame = 0.3
	var kept := d.to_save()
	d.frame = 1.0
	d.from_save(kept)
	t.check(is_equal_approx(d.frame, 0.3) and d.sag > d._sag0, "a frame that has given stays so", "%.2f" % d.frame)
	kept.erase("frame")
	d.from_save(kept)
	t.check(d.frame == 1.0, "and a run from before there was such a thing has whole ones")


# ------------------------------------------------------------ for ears: `--out=some.wav`, without `--fixed-fps`

## Three doors, listened to from inside the room, as one recording. Can somebody tell when they are about to give?
func _record(out: String) -> void:
	var rec := AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, rec)
	rec.set_recording_active(true)
	var began := Time.get_ticks_msec()
	for what: String in ["chair on tiles", "chair on boards", "two heavy chests on tiles"]:
		var d: DoorStrain = b.doors[&"flat_bed" if what.contains("boards") else &"kitchen"]
		await clear_way(d)
		await new_door(d)
		var block: Array = []
		if what.contains("chair"):
			block.append(wooden_chair())
			await set_at(block[0], d)
		else:
			for i in 2:
				block.append(solid(Vector3(0.5, 0.45, 0.45), &"wood", 62.0, Vector3(11.75, 0.46 * i, 8.27)))
				await settle(block[-1])
		inside(d)
		p.rotation.y = PI if d._inward().z < 0.0 else 0.0
		await t.sim(1.5)
		for i in 3:
			print("REC %6.2f  %s, try %d, frame %.2f, %.0f N against it, first at %.2v" % [(Time.get_ticks_msec() - began) / 1000.0, what, i + 1, d.frame,
				Matter.load_on(d, d.value + d._way() * 0.02, 600.0), block[0].global_position])
			var got := await attack(d, Hunter.State.HUNT, block[0])
			print("REC %6.2f  %s" % [(Time.get_ticks_msec() - began) / 1000.0, "it is in" if got.in else "it gives up"])
			for e in ears:
				print("REC       +%5.2f  %-16s %-12s %5.1f dB  x%.2f" % [float(e.when) - float(ears[0].when), e.clip, e.where, e.db, e.pitch])
			await t.sim(2.0)
			if got.in:
				break
		await clear_out(block)
		await new_door(d)
	rec.set_recording_active(false)
	print("saved ", out, " ", error_string(rec.get_recording().save_to_wav(out)))


# ------------------------------------------------------------ for tuning: `--tune`

func _tuning() -> void:
	var kitchen: DoorStrain = b.doors[&"kitchen"]
	var bed: DoorStrain = b.doors[&"flat_bed"]
	for d: DoorStrain in [kitchen, bed]:
		for l: FreeLoose in b.loose.duplicate():
			if is_instance_valid(l) and l.global_position.distance_to(d.global_position + Vector3(0.5, 0.2, 0.7 * signf(d._inward().z))) < 1.4:
				await clear_out([l])
	for scene: Array in [
			["wooden chair on tiles, HUNT", kitchen, KITCHEN_GOAL, HALL, Hunter.State.HUNT, 0.0, 1],
			["wooden chair on tiles, INVESTIGATE", kitchen, KITCHEN_GOAL, HALL, Hunter.State.INVESTIGATE, 0.0, 1],
			["wooden chair on boards, HUNT", bed, BED_GOAL, BED_HALL, Hunter.State.HUNT, 0.0, 5],
			["wooden chair on boards, RAGE", bed, BED_GOAL, BED_HALL, Hunter.State.HUNT, 40.0, 2]]:
		var d: DoorStrain = scene[1]
		print("\n---- ", scene[0])
		await new_door(d)
		var chair := wooden_chair()
		await set_at(chair, d)
		print("holds %.0f, %s" % [chair.jam_hold, str(d._stance(chair, d._lean_of(chair)))])
		p.place(d.global_position + d._inward() * 2.2 + d.global_basis.x * 0.5 + Vector3.UP * 0.05, 0.0)
		for i in int(scene[6]):
			listen(d)
			var got := await send(scene[4], 40.0, scene[2], scene[3], scene[5])
			print("  attack %d: %s, frame %.2f, open %.3f, near %.2f, lean %.0f deg, chair held %s" % [i + 1, str(got), d.frame, d.value, d._near, rad_to_deg(d._lean_of(chair)), chair.jam_door == d])
			h.global_position = b.nest_pos
			await t.sim(1.0)
			if got.in:
				break
		await clear_out([chair])
	for scene: Array in [["four crates", 4, 9.0], ["two heavy cupboards", 2, 62.0], ["a tall load", 3, 45.0]]:
		print("\n---- ", scene[0])
		await new_door(kitchen)
		var pile: Array = []
		for i in int(scene[1]):
			pile.append(solid(Vector3(0.5, 0.4, 0.45), &"wood", scene[2], Vector3(11.75, 0.41 * i, 8.26)))
			await settle(pile[-1])
		p.place(Vector3(12.6, 0.05, 10.2), 0.0)
		print("load at handle %.0f" % Matter.load_on(kitchen, -0.03, 600.0))
		for i in 4:
			listen(kitchen)
			var got := await send(Hunter.State.HUNT, 40.0, KITCHEN_GOAL, HALL)
			print("  attack %d: %s, frame %.2f, open %.3f, lowest at %.2v" % [i + 1, str(got), kitchen.frame, kitchen.value, pile[0].global_position])
			h.global_position = b.nest_pos
			await t.sim(1.0)
			if got.in:
				break
		await clear_out(pile)
	print("\n---- caught between the leaf and a wall")
	await new_door(kitchen)
	var wall := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	cs.shape = BoxShape3D.new()
	(cs.shape as BoxShape3D).size = Vector3(1.4, 1.4, 0.2)
	wall.add_child(cs)
	b.add_child(wall)
	wall.global_position = Vector3(11.7, 0.7, 9.33)
	var row: Array = []
	for i in 2:
		row.append(solid(Vector3(0.6, 0.9, 0.58), &"wood", 30.0, Vector3(11.7, 0.0, 8.33 + 0.6 * i)))
		await settle(row[-1])
	print("load at handle %.0f" % Matter.load_on(kitchen, -0.03, 600.0))
	for i in 6:
		listen(kitchen)
		var got := await send(Hunter.State.HUNT, 40.0, KITCHEN_GOAL, HALL)
		print("  attack %d: %s, frame %.2f, open %.3f, at %.2v %.2v" % [i + 1, str(got), kitchen.frame, kitchen.value, row[0].global_position, row[1].global_position])
		h.global_position = b.nest_pos
		await t.sim(1.0)
		if got.in:
			break
	await clear_out(row)
	wall.queue_free()
