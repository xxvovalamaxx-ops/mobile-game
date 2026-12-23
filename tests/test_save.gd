extends RefCounted
## Checks for src/core/save_file.gd (the file) and src/core/save_game.gd (the
## run in it). Called by run_tests.gd (`t`). Everything here is written to its
## own folder: a player's saved run is never opened.

# A folder of its own for each run: two runs of the tests at once would overwrite each other's saves.
static var DIR := "user://test_saves/%d" % OS.get_process_id()
static var FILE := DIR + "/run.save"
const CYCLES := 20     # with --only=save; each is a whole new building, so the full run does five

var t: Node
var m: Node            # the game under test
var saver: SaveGame


func run(tests: Node) -> void:
	t = tests
	t.check(t.main.saver.path == "" and t.main.save_path == "", "a test run keeps nothing by itself")
	var theirs := FileAccess.get_modified_time(SaveGame.PATH) if FileAccess.file_exists(SaveGame.PATH) else 0
	DirAccess.make_dir_recursive_absolute(DIR)
	_wipe()
	_files()
	_wipe()
	await _names_last()
	await _everything()
	await _cycles()
	await _falling()
	await _rebuilt()
	await _hunted()
	await _caught()
	await _out_alive()
	await _often_enough()
	await _bad_files()
	await _held_shut()
	_wipe()
	DirAccess.remove_absolute(DIR)
	t.check(theirs == (FileAccess.get_modified_time(SaveGame.PATH) if FileAccess.file_exists(SaveGame.PATH) else 0), "and a player's own run was not touched")


func _wipe() -> void:
	for f in DirAccess.get_files_at(DIR):
		DirAccess.remove_absolute(DIR.path_join(f))


func _names() -> PackedStringArray:
	return DirAccess.get_files_at(DIR)


## The app is gone and opened again: a new building, a new everything.
func _start() -> void:
	t.main.free()
	m = load("res://scenes/main.tscn").instantiate()
	m.save_path = FILE
	m.process_mode = Node.PROCESS_MODE_PAUSABLE      # as it is on its own
	t.add_child(m)
	saver = m.saver
	t.main = m
	t.b = Game.building
	t.g = Game.graph
	t.player = Game.player
	t.hunter = Game.hunter
	await t.frames(3)


## Touch "Continue".
func _continue() -> void:
	(m.overlays._continue as Button).pressed.emit()


## Every place where two saved runs are not the same.
func _differ(x: Variant, y: Variant, near: float = 0.0, at: String = "") -> PackedStringArray:
	var out: PackedStringArray = []
	if x is Dictionary and y is Dictionary:
		for key: Variant in x:
			if not y.has(key):
				out.append("%s/%s is gone" % [at, key])
			else:
				out.append_array(_differ(x[key], y[key], near, "%s/%s" % [at, key]))
		for key: Variant in y:
			if not x.has(key):
				out.append("%s/%s is new" % [at, key])
	elif x is Array and y is Array and x.size() == y.size():
		for i in x.size():
			out.append_array(_differ(x[i], y[i], near, "%s/%d" % [at, i]))
	elif x is Transform3D and y is Transform3D and near > 0.0:
		if x.origin.distance_to(y.origin) > near or absf((x.basis.x - y.basis.x).length()) > near:
			out.append("%s %s, was %s" % [at, y.origin, x.origin])
	elif typeof(x) != typeof(y) or x != y:
		out.append("%s %s, was %s" % [at, y, x])
	return out


func _same(what: String, x: Dictionary, y: Dictionary, near: float = 0.0) -> void:
	var d := _differ(x, y, near)
	t.check(d.is_empty(), what, "" if d.is_empty() else "%d: %s" % [d.size(), " | ".join(d.slice(0, 5))])


# ------------------------------------------------------------ the file

func _forge(body: PackedByteArray, version: int = SaveFile.VERSION, path: String = FILE) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_buffer(SaveFile.MARK.to_ascii_buffer())
	f.store_32(version)
	f.store_32(body.size())
	f.store_buffer(SaveFile._sum(body))
	f.store_buffer(body)
	f.close()


func _put(bytes: PackedByteArray, path: String = FILE) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_buffer(bytes)
	f.close()


func _files() -> void:
	print("\n== save: the file")
	var one := {"n": 1, "at": Vector3(1.1, 2.2, 3.3), "lie": Transform3D(Basis(Vector3.UP, 0.3), Vector3.ONE * 0.1), "names": [&"bottle", "x"], "big": 9007199254740993}
	var two := {"n": 2}
	t.check(SaveFile.read(FILE).is_empty(), "no file, no run")
	t.check(SaveFile.write(one, FILE) == OK, "a run is written")
	t.check(SaveFile.read(FILE) == one, "and read back exactly", str(SaveFile.read(FILE)))
	t.check(SaveFile.write(two, FILE) == OK and SaveFile.read(FILE) == two, "a newer one takes its place")
	t.check(SaveFile.inspect(FILE + ".bak").data == one and not FileAccess.file_exists(FILE + ".new"), "the one before is kept, and nothing else", str(_names()))

	var whole := FileAccess.get_file_as_bytes(FILE)
	var refused := 0
	for size in whole.size():
		_put(whole.slice(0, size))
		if SaveFile.inspect(FILE).verdict == SaveFile.DAMAGED:
			refused += 1
	t.check(refused == whole.size(), "cut short anywhere, it is refused", "%d of %d" % [refused, whole.size()])
	refused = 0
	for i in whole.size():
		var bent := whole.duplicate()
		bent[i] ^= 0x10
		_put(bent)
		if SaveFile.inspect(FILE).verdict != SaveFile.GOOD:
			refused += 1
	t.check(refused == whole.size(), "one wrong bit anywhere, too", "%d of %d" % [refused, whole.size()])
	t.check(SaveFile.read(FILE) == one, "then the one before is used")
	t.check(_names().size() == 2 and not FileAccess.file_exists(FILE), "and the bad one is set aside, not deleted", str(_names()))

	_wipe()
	_forge(var_to_bytes(two), SaveFile.VERSION + 1)
	t.check(SaveFile.read(FILE).is_empty() and FileAccess.file_exists(FILE + ".newer"), "from a later version of the game: set aside", str(_names()))
	_forge(var_to_bytes(two), SaveFile.VERSION - 1)
	t.check(SaveFile.read(FILE).is_empty() and FileAccess.file_exists(FILE + ".older"), "from an old one: set aside")
	_put("[gd_resource type=\"Resource\"]\nscript = ExtResource(1)\n".to_utf8_buffer())
	t.check(SaveFile.read(FILE).is_empty() and FileAccess.file_exists(FILE + ".foreign"), "not one of ours: set aside")
	_forge(var_to_bytes_with_objects({"n": RefCounted.new()}))
	t.check(SaveFile.inspect(FILE).verdict != SaveFile.GOOD, "with an object in it: refused")
	_forge(var_to_bytes({"n": Vector2.ZERO, "deep": [[[[[[[[[[1]]]]]]]]]]}))
	t.check(SaveFile.inspect(FILE).verdict == SaveFile.FOREIGN, "with anything a run never holds: refused")
	_forge(var_to_bytes([1, 2]))
	t.check(SaveFile.inspect(FILE).verdict == SaveFile.FOREIGN, "not even a list of things: refused")

	# Stopped at any point while writing.
	_wipe()
	SaveFile.write(one, FILE)
	_put(whole.slice(0, whole.size() - 7), FILE + ".new")
	t.check(SaveFile.read(FILE) == one and not FileAccess.file_exists(FILE + ".new"), "killed while writing: the last good one counts")
	_put(whole, FILE + ".new")
	t.check(SaveFile.read(FILE) == two, "killed before the new one had its name: it counts")
	DirAccess.rename_absolute(FILE, FILE + ".bak")
	t.check(SaveFile.read(FILE) == two, "killed between the two names: still there")
	t.check(SaveFile.write({"n": 3}, FILE) == OK and SaveFile.read(FILE).n == 3 and SaveFile.inspect(FILE + ".bak").data == one, "and the next one is written over all that")
	t.check(SaveFile.write(one, DIR + "/no/such/folder") != OK, "a disk that will not take it is an answer, not a crash")

	t.check(SaveFile.field({"a": INF}, "a", 1.0) == 1.0 and SaveFile.field({"a": "x"}, "a", 1.0) == 1.0 and SaveFile.field({}, "a", &"b") == &"b"
		and SaveFile.field({"a": Vector3(NAN, 0, 0)}, "a", Vector3.ONE) == Vector3.ONE, "a value that makes no sense is not taken")


# ------------------------------------------------------------ every kind of state

func _loose_at(pos: Vector3, within: float) -> Loose:
	for l in t.b.loose:
		if is_instance_valid(l) and l.global_position.distance_to(pos) < within:
			return l
	return null


func _pickup(id: StringName, room: StringName) -> Pickup:
	for p in t.b.find_children("*", "Pickup", true, false):
		if (p as Pickup).item_id == id and t.g.room_at(p.global_position) == room and not p.is_queued_for_deletion():
			return p
	return null


## What things are called must not depend on when or how they were made.
func _names_last() -> void:
	print("\n== save: names")
	await _start()
	t.check(saver.twins.is_empty(), "no two things in the building share a name", ", ".join(saver.twins))
	var before: Array = saver._built.keys()
	var plan := saver._plan()
	await _start()
	t.check(saver._built.keys() == before and saver._plan() == plan, "they are the same in every session", "%d things" % before.size())
	var auto := 0
	for id: String in before:
		auto += 1 if id.contains("@") or id.contains("/") else 0
	t.check(auto == 0, "and none is a node's own")


func _everything() -> void:
	print("\n== save: everything comes back")
	await _start()
	t.check(Game.state == Game.State.PLAYING and saver.kept.is_empty() and not m.overlays._continue.visible, "with no saved run the game starts as ever")
	var waited := 0
	while not t.b.nav_ready() and waited < 300:
		await t.frames(1)
		waited += 1
	var b: Building = t.b
	var player: Player = t.player
	var h: Hunter = t.hunter
	h.set_physics_process(false)
	t.deafen(true)
	Game.director.set_physics_process(false)
	var fresh := saver.capture()
	var strayed: PackedStringArray = []
	for id: String in fresh.changed:
		if fresh.changed[id].at.origin.distance_to(SaveGame._place_of(id)) > 0.25:
			strayed.append(id)
	t.check(fresh.gone.is_empty() and fresh.made.is_empty() and fresh.changed.size() < saver._built.size() / 4, "an untouched building is little more than its seeds",
		"%d of %d things have settled, %.1f kB" % [fresh.changed.size(), saver._built.size(), var_to_bytes(fresh).size() / 1024.0])
	t.check(strayed.is_empty(), "nothing in it has gone far by itself", ", ".join(strayed))

	# Doors: one opened, one unlocked, the fridge broken loose, a drawer out, one still swinging.
	var kitchen: Draggable = b.doors[&"kitchen"]
	kitchen.value = -1.3 if kitchen.max_value <= 0.0 else 1.3
	kitchen._apply()
	b.doors[&"store"].begin_grab(b.doors[&"store"].handle_world(), true)
	b.doors[&"store"].end_grab()
	var fridge: Draggable = null
	var drawer: Draggable = null
	for d in b.draggables:
		if d.pop_loudness > 0.0:
			fridge = d
		elif d.mode == Draggable.Mode.SLIDE and drawer == null:
			drawer = d
	fridge._free = true
	fridge.state = &"opened"
	fridge.value = -0.7
	fridge._apply()
	drawer.value = 0.3
	drawer._apply()
	# Things: some taken, some moved, some thrown, some broken.
	player.place(Vector3(3.0, 0.05, 6.8), -PI * 0.5)
	await t.frames(3)
	for taken: Pickup in [_pickup(&"keys", &"lobby"), _pickup(&"jar_peaches", &"kitchen"), _pickup(&"bandage", &"lobby")]:
		player._collect(taken)
	player._collect(_pickup(&"note_reception", &"lobby"))
	m.overlays._note.visible = false
	m.overlays._set_modal(false)
	var chair: Loose = null
	for l in b.loose:
		if chair == null and not l.small and t.g.room_at(l.global_position) == &"lobby" and absf(l.global_basis.y.y) > 0.9:
			chair = l
	chair.global_transform = Transform3D(Basis(Vector3.UP, 1.1) * Basis(Vector3.RIGHT, PI * 0.5), Vector3(5.0, 0.5, 9.0))
	chair.wake()
	var alarm := _loose_at(Vector3(11.2, 0.15, 8.56), 0.1)
	player._collect_loose(alarm)
	# A spoon knocked off its nail in the ward; the other three still hang. A cupboard opened.
	var nails: Array = b.find_children("*", "Hung", true, false)
	var spoon: Loose = nails[0]._thing
	nails[0]._brushed(player)
	var cupboard: Draggable = null
	for d in b.draggables:
		if d.portal == null and d.mode == Draggable.Mode.HINGE and d != fridge:
			cupboard = d
	cupboard.value = 0.5 * (cupboard.min_value + cupboard.max_value)
	cupboard._apply()
	for spot: Vector3 in [Vector3(4.0, 1.3, 6.8), Vector3(2.0, Building.UP + 1.3, 6.6)]:
		var bottle := Loose.from_item(&"bottle")
		b.add_child(bottle)
		b.loose.append(bottle)
		bottle.global_position = spot
		bottle.blame_player(5.0)
		bottle.wake()
		bottle.linear_velocity = Vector3(0.6, -4.0, 0.0)
	var tin := Loose.from_item(&"can_beans")
	b.add_child(tin)
	b.loose.append(tin)
	tin.global_transform = Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(5.2, 0.3, 6.6))
	tin.wake()
	var pack := Pickup.create_pack([&"rope", &"battery"] as Array[StringName])
	b.add_child(pack)
	pack.global_position = Vector3(9.0, 0.02, 1.7)
	var glass_before := b.surfaces.size()
	var guard := 0
	while guard < 600 and (guard < 60 or not t.awake().is_empty()):
		await t.frames(1)
		guard += 1
	t.check(spoon.global_position.y < Building.UP + 0.2 and not spoon.freeze, "a spoon brushed against falls off its nail", "%.2f" % spoon.global_position.y)
	t.check(t.b.find_children("*", "Shatter", true, false).size() == 2 and b.surfaces.size() == glass_before + 2, "two bottles are broken, one of them upstairs, and crunch where they lie", "%d patches, after %.1f s" % [b.surfaces.size() - glass_before, guard / 60.0])
	# And in the middle of things: a bottle in the air, a tin rolling, the front door swinging.
	player.throw_item()
	tin.wake()
	tin.linear_velocity = Vector3(0.9, 0.0, 0.0)
	b.entry_door.value = 0.8
	b.entry_door._free = true
	b.entry_door._vel = -0.9
	b.entry_door._coasting = true
	b.entry_door._apply()
	await t.frames(3)
	player.place(Vector3(3.0, 0.05, 1.1), 0.7)
	player.look(Vector2(0.0, 60.0))
	player.toggle_crouch()
	player.toggle_flashlight()
	player._sway.winded = 0.4
	Game.catches = 2
	Game.time_inside = 77.5
	h.global_position = Vector3(12.0, 0.05, 6.3)
	h.state = Hunter.State.SEARCH
	h.state_time = 2.25
	h.suspicion = {&"exam": 2.5, &"lobby": 0.75}
	h.enraged = 11.0
	h._search_center = Vector3(11.0, 0.0, 6.0)
	h._search_left = 6.5
	h._search_pause = 0.6
	h._recent.assign([Game.now() - 1.0, Game.now() - 0.25])
	Game.director.menace = 0.6
	Game.director.calm = 12.0
	Game.director.pressed = 9.0
	b.gust = 0.45
	await t.frames(60)      # down on one knee

	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	saver.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)      # a phone call
	var before := saver.capture()
	print("     gathered and written in %.1f ms; file %.1f kB: %d changed, %d gone, %d new" % [saver.took,
		FileAccess.get_file_as_bytes(FILE).size() / 1024.0, before.changed.size(), before.gone.size(), before.made.size()])
	t.check(SaveFile.inspect(FILE).verdict == SaveFile.GOOD and saver.writes >= 1, "losing the app's focus writes the run at once")
	_same("what is on the disk is the run", before, SaveFile.read(FILE))
	t.check(before.made.size() == 5 and before.gone.size() == 4, "all of it is in there", "%d new, %d gone" % [before.made.size(), before.gone.size()])
	var piles := _piles()

	await _start()
	t.check(m.overlays._continue.visible and Game.state == Game.State.INTRO and m.overlays._intro.visible, "opened again, the start screen offers to continue")
	var word: Rect2 = m.overlays._continue.get_global_rect()
	t.check(Rect2(Vector2.ZERO, m.overlays.size).encloses(word) and word.size.y >= 62.0 and m.overlays._continue.flat, "one word, big enough for a thumb", str(word))
	await t.sim(4.0)
	t.check(Game.state == Game.State.INTRO and not get_tree_paused(), "and waits for it")
	_continue()
	var after := saver.capture()
	t.check(get_tree_paused() and m.overlays._pause.visible and Game.state == Game.State.PLAYING, "you come back to a paused game")
	_same("and everything is as it was", before, after)
	t.check(t.player.has_item(&"keys") and _pickup(&"keys", &"lobby") == null, "the keys are in your pocket and not on the desk")
	t.check(not t.b.doors[&"store"].locked and (t.g.rooms[&"store"] as RoomGraph.Room).wanderable, "the storeroom is still unlocked")
	t.check((t.b.doors[&"kitchen"] as Draggable).portal.open > 0.7, "an open door still lets sound through")
	t.check(Game.notes_read.size() == 1 and t.player.crouching and t.player.flashlight_on and t.player._capsule.height < 1.2, "notes read, crouched, torch on")
	await t.frames(3)
	var again := _piles()
	t.check(t.b.find_children("*", "Hung", true, false).size() == nails.size() - 1, "the other spoons still hang")
	t.check(piles.size() == 2 and _piles_match(piles, again), "every shard lies where it lay", "%s, was %s" % [again, piles])
	t.check(t.b.surface_at(Vector3(4.3, 0.0, 6.8)) == &"glass", "and still crunches")
	await t.sim(0.7)
	t.check(not FileAccess.file_exists(FILE + ".trying"), "coming back went well, and that is noted")

	# Carry on: what lay still lies still, what was moving moves on.
	t.hunter.set_physics_process(false)
	t.deafen(true)
	var lay := saver.capture()
	m.overlays.close_pause()
	await t.sim(6.0)
	var moved: PackedStringArray = []
	var now := saver.capture()
	for id: String in lay.changed:
		if lay.changed[id].has("still") and lay.changed[id].still:
			moved.append_array(_differ(lay.changed[id], now.changed.get(id, {}), 0.004, id))
	for id: String in now.changed:
		if now.changed[id].has("still") and not lay.changed.has(id):
			moved.append(id + " moved")
	t.check(moved.is_empty(), "nothing that lay still is thrown about by coming back", " | ".join(moved.slice(0, 4)))
	t.check(t.awake().is_empty(), "and all of it is at rest again", ", ".join(t.awake()))
	t.check(is_zero_approx(t.b.entry_door.value), "the front door has swung shut", "%.2f" % t.b.entry_door.value)
	t.check(t.b.find_children("*", "Thrown", true, false).is_empty(), "the bottle in the air has come down")


func get_tree_paused() -> bool:
	return t.get_tree().paused


## Where the glass of each pile is: the box round every mesh in it.
func _piles() -> Array[AABB]:
	var out: Array[AABB] = []
	for s in t.b.find_children("*", "Shatter", true, false):
		if not (s as Shatter).settled:
			continue
		var box := AABB()
		for mi in s.find_children("*", "MeshInstance3D", true, false):
			if mi.is_queued_for_deletion():
				continue
			var part: AABB = (mi as MeshInstance3D).global_transform * (mi as MeshInstance3D).get_aabb()
			box = part if box.size == Vector3.ZERO else box.merge(part)
		out.append(box)
	return out


func _piles_match(x: Array[AABB], y: Array[AABB]) -> bool:
	for box in x:
		var found := false
		for other in y:
			found = found or (box.position.distance_to(other.position) < 0.0005 and box.end.distance_to(other.end) < 0.0005)
		if not found:
			return false
	return x.size() == y.size()


# ------------------------------------------------------------ over and over

func _cycles() -> void:
	var rounds := CYCLES if OS.get_cmdline_user_args().has("--only=save") else 5
	print("\n== save: %d times over" % rounds)
	t.hunter.global_position = Vector3(12.0, 0.05, 6.3)
	await t.frames(2)
	saver.save(true)
	var first := SaveFile.read(FILE)
	var worst: PackedStringArray = []
	var took := Time.get_ticks_msec()
	for i in rounds:
		await _start()
		_continue()
		worst = _differ(first, saver.capture())
		if not worst.is_empty():
			worst.append("in round %d" % (i + 1))
			break
		# The world stands still, so nothing would be written: ask for it.
		saver._kept_at = []
		saver.save(true)
	t.check(worst.is_empty(), "closed and opened %d times, not a hair out of place" % rounds, " | ".join(worst.slice(0, 5)))
	print("     %.1f s a round" % ((Time.get_ticks_msec() - took) / 1000.0 / rounds))


## Through the hole in the upper floor, and the phone rings half way down.
func _falling() -> void:
	print("\n== save: falling")
	m.overlays.close_pause()
	t.hunter.set_physics_process(false)
	t.player.place(Vector3(7.85, 2.2, 6.3), 0.0)
	await t.frames(3)
	saver.save(true)
	var high: float = t.player.global_position.y
	await _start()
	_continue()
	t.hunter.set_physics_process(false)
	t.check(high > 1.5 and is_equal_approx(t.player.global_position.y, high), "caught in the air", "%.2f m" % high)
	m.overlays.close_pause()
	await t.sim(1.5)
	t.check(t.player.is_on_floor() and t.player.global_position.y < 0.3 and t.g.room_at(t.player.global_position) == &"corridor", "you land in the corridor", str(t.player.global_position))


## A later version of the building: the same run, though rooms were rebuilt and things stand elsewhere.
## On a later visit: a chair set under a handle, one cup moved and one broken.
func _held_shut() -> void:
	print("\n== save: a door that is held shut")
	_wipe()
	Game.forced_seed = 3
	await _start()
	var b: Building = t.b
	var player: Player = t.player
	t.hunter.set_physics_process(false)
	t.deafen(true)
	Game.director.set_physics_process(false)
	var key_at := Changes.key_of(b).global_position
	var d: Draggable = b.doors[&"kitchen"]
	var chair: Loose = null
	for l in b.loose:
		if not l.small and l.size.y > 0.7 and l.size.y < 1.2 and l.mass < 6.0 and t.g.room_at(l.global_position) == &"kitchen":
			chair = l
	chair.global_position = Vector3(11.4, 0.6, 10.3)
	player.place(Vector3(11.55, 0.05, 9.55), 0.0)
	await t.frames(3)
	player.hands.take(chair)
	await t.sim(1.2)
	player.hands.put_down(player.cam.unproject_position(Vector3(11.5, 1.0, 8.03)))
	await t.sim(3.0)
	t.check(chair.jam_door == d and chair.sleeping, "a chair is set under the kitchen door's handle", "holds %.0f N" % chair.jam_hold)
	var still: Still = b.stills[&"kitchen"]
	var names := still._things.values().map(func(thing: Dictionary) -> String: return Still._id(thing)).filter(func(id: String) -> bool: return id.begins_with("Cup"))
	still.take_id(names[0]).global_position = Vector3(11.0, 0.06, 12.4)
	still.take_id(names[1])._smash()
	await t.sim(2.5)
	saver.save(true)
	var before := saver.capture()
	t.check(before.touched.size() == 2 and before.seeds.visit == 3, "what has been touched and which visit it is are kept", str(before.touched.keys()))

	Game.forced_seed = 5      # what a new run would get: the kept one brings its own
	await _start()
	_continue()
	_same("all of it is as it was", before, saver.capture(), 0.004)
	b = t.b
	t.check(Game.run_seed == 3 and Changes.key_of(b).global_position.is_equal_approx(key_at), "it is the same visit, the keys where they were", "visit %d" % Game.run_seed)
	d = b.doors[&"kitchen"]
	m.overlays.close_pause()
	await t.sim(2.0)
	t.check(d.wedges.size() == 1 and d.wedges[0].global_basis.y.y < 0.92 and d.wedges[0].jam_hold > 400.0, "the door is still wedged, the chair still under the handle",
		"%d, holds %.0f N" % [d.wedges.size(), d.wedges[0].jam_hold if d.wedges.size() > 0 else 0.0])
	t.check(b.stills[&"kitchen"].count() == still_count(before, b) and not b.stills[&"kitchen"].has_id(names[0]), "one cup is where it was put and the other stays broken")
	# And it holds: the hunter tries it, and goes away again.
	var h: Hunter = t.hunter
	t.deafen(true)
	Game.director.set_physics_process(false)
	t.player.place(Vector3(3.0, 0.05, 1.1), 0.0)
	h.grace = 0.0
	h.global_position = Vector3(9.8, 0.05, 6.3)
	h._set_state(Hunter.State.WANDER)
	h._idle_time = 0.0
	h._go(Vector3(11.5, 0.0, 11.3))
	h.set_physics_process(true)
	var waited := 0
	while h._given_up.is_empty() and waited < 60 * 20 and t.g.room_at(h.global_position) != &"kitchen":
		await t.frames(1)
		waited += 1
	t.check(not h._given_up.is_empty() and d.is_blocking(), "and it still keeps the hunter out", "%.1f s" % (waited / 60.0))
	Game.forced_seed = -1
	_wipe()


## How many small things there should be: all there were, less what was touched.
func still_count(kept: Dictionary, b: Building) -> int:
	var s: Still = b.stills[&"kitchen"]
	return s.count() + s.touched.size() - kept.touched.size()


func _rebuilt() -> void:
	print("\n== save: the building has changed")
	saver.save(true)
	saver._finish()
	var old := SaveFile.read(FILE)
	var shifted := old.duplicate(true)
	shifted.plan = 1
	var gone: Array[String] = []
	for id: String in old.gone:
		gone.append(_shift(id, Vector3(-20, 3, 11)))
	shifted.gone = gone
	shifted.changed = {}
	for id: String in old.changed:
		shifted.changed[_shift(id, Vector3(-20, 3, 11))] = old.changed[id]
	SaveFile.write(shifted, FILE)
	await _start()
	_continue()
	t.check(t.player.has_item(&"keys") and _pickup(&"keys", &"lobby") == null, "what was taken is not there twice")
	t.check(not (t.b.doors[&"store"] as Draggable).locked and (t.b.doors[&"kitchen"] as Draggable).value == old.changed[_key("door_corridor_kitchen", old.changed)].value, "doors stand as they were")
	var now := saver.capture()
	var right := 0
	var moved := 0
	for id: String in old.changed:
		if not SaveGame._only_settled(_shift(id, Vector3(-20, 3, 11)), old.changed[id]):
			moved += 1
			right += 1 if now.changed.has(id) and _differ(old.changed[id], now.changed[id]).is_empty() else 0
	t.check(moved >= 5 and right >= moved * 0.9 and now.gone.size() == old.gone.size(), "and what was moved or taken is found again, twenty centimetres off", "%d of %d, %d gone" % [right, moved, now.gone.size()])


func _shift(id: String, by: Vector3) -> String:
	var at := SaveGame._place_of(id) * 100.0 + by
	return "%s %d %d %d" % [id.rsplit(" ", true, 3)[0], roundi(at.x), roundi(at.y), roundi(at.z)]


func _key(kind: String, of: Dictionary) -> String:
	for id: String in of:
		if id.begins_with(kind + " "):
			return id
	return ""


# ------------------------------------------------------------ hunted, caught, out

func _hunted() -> void:
	print("\n== save: in the middle of a hunt")
	m.overlays.close_pause()
	var h: Hunter = t.hunter
	h.set_physics_process(false)
	t.player.place(Vector3(3.0, 0.05, 6.3), -PI * 0.5)
	h.global_position = Vector3(5.0, 0.05, 6.3)
	h.state = Hunter.State.HUNT
	h._dest = Vector3(3.0, 0.0, 6.3)
	h.last_heard_pos = h._dest
	await t.frames(2)
	saver.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	await _start()
	_continue()
	h = t.hunter
	var you: Vector3 = t.player.global_position
	t.check(h.global_position.distance_to(you) >= SaveGame.AWAY, "it is not beside you when you come back", "%.1f m, at %.1v" % [h.global_position.distance_to(you), h.global_position])
	t.check(h.state == Hunter.State.HUNT, "but it has not forgotten you")
	var stood := h.global_position
	m.overlays.close_pause()
	NoiseBus.emit_noise(you, 60.0, &"impact", null, true)
	var crept := 0.0
	for i in int(SaveGame.GRACE * 60.0) - 6:
		await t.frames(1)
		crept = maxf(crept, Vector2(h.global_position.x - stood.x, h.global_position.z - stood.z).length())
	t.check(crept < 0.15 and h.last_heard_time < Game.now() - 5.0, "for three seconds it stands and hears nothing", "%.2f m" % crept)
	t.check(Game.state == Game.State.PLAYING, "and catches nobody")
	var waited := 0
	while h.global_position.distance_to(stood) < 1.0 and waited < 600:      # there may be a shut door to deal with first
		await t.frames(1)
		waited += 1
	t.check(h.state == Hunter.State.HUNT and waited < 600, "then it comes", "state %d, %.1f m after %.1f s" % [h.state, h.global_position.distance_to(stood), waited / 60.0])

	# Again and again: it is not pushed further off each time.
	h.set_physics_process(false)
	h.global_position = Vector3(3.0, 0.05, 15.0)
	h.velocity = Vector3.ZERO
	await t.frames(1)
	saver.save(true)
	var there := h.global_position
	await _start()
	_continue()
	t.check(t.hunter.global_position.is_equal_approx(there), "far enough away, it is where it was", str(t.hunter.global_position))


func _caught() -> void:
	print("\n== save: while it has you")
	m.overlays.close_pause()
	t.hunter.set_physics_process(false)
	t.player.place(Vector3(8.0, 0.05, 6.3), 0.0)
	t.player.inventory.assign([&"keys", &"can_beans"])
	t.player.has_pack = true
	Game.catches = 0
	await t.frames(2)
	var writes := saver.writes
	Game.caught.emit(1)
	t.check(saver.writes == writes + 1, "being caught is written down at once")
	await t.frames(20)
	await _start()      # nice try
	_continue()
	t.check(Game.state == Game.State.PLAYING and Game.catches == 1, "closing the game is no way out of it")
	t.check(not t.g.is_inside(t.player.global_position) and not t.player.has_pack, "you are outside, without your pack", str(t.player.global_position))
	t.check(t.player.has_item(&"keys") and not t.player.has_item(&"can_beans"), "with what was in your pocket")
	var found: Pickup = null
	for p in t.b.find_children("*", "Pickup", true, false):
		if (p as Pickup).is_pack and (p as Pickup).pack_items.has(&"can_beans"):
			found = p
	t.check(found != null and found.global_position.distance_to(Vector3(8.0, 0.07, 6.3)) < 0.2, "which lies where it got you", str(found.global_position if found != null else Vector3.ZERO))


func _out_alive() -> void:
	print("\n== save: out alive")
	m.overlays.close_pause()
	t.hunter.set_physics_process(false)
	t.player.inventory.append(&"battery")
	t.player.place(Vector3(4.5, 0.05, 12.0), 0.0)
	await t.frames(4)
	t.player.place(Vector3(4.5, 0.05, 18.4), PI)
	await t.frames(4)
	t.check(Game.state == Game.State.ESCAPED, "the run is over")
	var said: String = m.overlays._summary_body.text
	await _start()
	_continue()
	t.check(m.overlays._summary.visible and get_tree_paused() and m.overlays._summary_body.text == said, "closed at the end, it opens at the end")
	saver.forget()
	t.check(not FileAccess.file_exists(FILE) and not FileAccess.file_exists(FILE + ".bak"), "starting over leaves nothing to go back to", str(_names()))


# ------------------------------------------------------------ how much can be lost

func _often_enough() -> void:
	print("\n== save: how much can be lost")
	_wipe()
	await _start()
	t.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	t.player.place(Vector3(4.5, 0.05, 11.0), 0.0)
	await t.sim(SaveGame.SPACING + 0.5)
	var most := 0.0
	var writes := saver.writes
	for i in 40 * 60:
		await t.frames(1)
		most = maxf(most, Game.now() - float(saver._kept_at[0]))
	t.check(writes >= 1 and most < 20.0, "standing still, never more than twenty seconds", "%.1f s, %d files" % [most, saver.writes - writes])
	print("     the game was held up for %.2f ms by the last one" % saver.took)
	writes = saver.writes
	t.player.place(Vector3(3.0, 0.05, 6.3), 0.0)
	await t.frames(int(SaveGame.SPACING * 60.0) + 4)
	t.check(saver.writes == writes + 1, "another room is written down soon after", str(saver.writes - writes))
	saver._finish()
	t.check(is_equal_approx(SaveFile.read(FILE).player.at.z, 6.3), "with you in it")
	m.overlays.open_pause()
	writes = saver.writes
	saver.save(true)
	await t.sim(1.0)
	saver.save(true)
	t.check(saver.writes <= writes + 1, "a paused game is not written over and over", str(saver.writes - writes))
	m.overlays.close_pause()


func _bad_files() -> void:
	print("\n== save: a bad file at the start")
	saver._finish()
	var good := SaveFile.read(FILE)
	SaveFile.write(good, FILE)
	SaveFile.write(good, FILE)
	_put(FileAccess.get_file_as_bytes(FILE).slice(0, 700))
	await _start()
	t.check(m.overlays._continue.visible and FileAccess.file_exists(FILE + ".damaged"), "damaged: the one before is offered", str(_names()))
	_forge(var_to_bytes(good), SaveFile.VERSION + 1)
	_forge(var_to_bytes(good), SaveFile.VERSION + 1, FILE + ".bak")
	await _start()
	t.check(Game.state == Game.State.PLAYING and not m.overlays._continue.visible, "none that can be read: a new game, and no crash", str(_names()))

	# Whole and ours, but nonsense inside, or from a building that has changed since.
	_wipe()
	var odd := good.duplicate(true)
	odd.plan = 1
	odd.player.at = Vector3(1.6, 0.05, 4.6)      # in the wall between the corridor and the exam room
	odd.player.pack = [&"no_such_thing", 4, &"bottle"]
	odd.hunter = {"state": "asleep", "at": 7, "suspicion": {4: "x"}}
	odd.director = []
	odd.gone = ["no such thing 1 2 3", 5]
	odd.changed = {"nothing 0 0 0": {}, "door 395 0 1400": {"value": "wide", "locked": 3}}
	odd.made = [{"kind": "loose", "is": {"item": &"no_such_thing"}}, {"kind": "what"}, 7, {"kind": "glass", "is": {"item": &"bottle", "lie": [[99, 1], [0]]}}]
	SaveFile.write(odd, FILE)
	await _start()
	var waited := 0
	while not t.b.nav_ready() and waited < 300:
		await t.frames(1)
		waited += 1
	_continue()
	m.overlays.close_pause()
	await t.sim(0.5)
	t.check(Game.state == Game.State.PLAYING and t.player.inventory == ([&"bottle"] as Array[StringName]), "nonsense in it is left out, the rest is played", str(t.player.inventory))
	t.check(t.player.is_on_floor() and absf(t.player.global_position.y) < 0.2 and absf(t.player.global_position.z - 4.6) > 0.35, "and nobody comes back inside a wall", str(t.player.global_position))

	# A run that stops the game each time it is taken up.
	saver.save(true)
	saver._kept_at = []
	saver.save(true)
	await t.sim(0.3)
	_put("xx".to_utf8_buffer(), FILE + ".trying")
	await _start()
	t.check(FileAccess.file_exists(FILE + ".damaged") and m.overlays._continue.visible and not FileAccess.file_exists(FILE + ".trying"), "a run that twice stopped the game is not tried again", str(_names()))
	_continue()
	m.overlays.close_pause()
	await t.sim(0.6)
