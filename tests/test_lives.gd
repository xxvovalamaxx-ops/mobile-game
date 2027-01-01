extends RefCounted
## Checks for the extra "Who lived here" (src/world/lives.gd, src/world/lived_in.gd): twenty people, and what of them can
## be seen, read and taken in the flat. Called by run_tests.gd (`t`), in games of its own; alone with
## `-- --skip-intro --only=lives`.

const ROOMS: Array[StringName] = [&"flat_hall", &"flat_living", &"flat_bed"]
const TWOS: Array[StringName] = [&"shoes", &"boots", &"slippers"]

var t: Node
var b: Building
var saves: RefCounted
var Lives: GDScript
var LivedIn: GDScript


func run(tests: Node) -> void:
	t = tests
	Lives = load("res://src/world/lives.gd")
	LivedIn = load("res://src/world/lived_in.gd")
	print("\n== lives: who they were")
	_written()
	_thrown()
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	saves._wipe()
	await start(0)
	_family()
	await _everybody()
	await _kept()
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	Lives.forced = -1
	Extras.forced = ""
	Items.own.clear()


## A new game that is this number's.
func start(number: int, on: bool = true) -> void:
	Lives.forced = number
	var with: PackedStringArray = []
	for extra: Dictionary in Extras.LIST:
		if extra.id != &"lives" and Extras.on(extra.id):
			with.append(String(extra.id))
	if on:
		with.append("lives")
	Extras.forced = ",".join(with) if not with.is_empty() else "none"
	await saves._start()
	b = t.b
	t.hunter.set_physics_process(false)
	t.deafen(true)
	Game.director.set_physics_process(false)
	Game.state = Game.State.PLAYING
	t.player.input_locked = false
	await t.frames(3)


func _here() -> Array[Loose]:
	var out: Array[Loose] = []
	for l: Loose in b.loose:
		if is_instance_valid(l) and not l.is_queued_for_deletion() and ROOMS.has(b.graph.room_at(l.global_position)):
			out.append(l)
	return out


func _found() -> Array[Pickup]:
	var out: Array[Pickup] = []
	for p in b.get_tree().get_nodes_in_group(SaveGame.GROUP):
		if p is Pickup and not p.is_queued_for_deletion() and p.item_id != &"keys" and ROOMS.has(b.graph.room_at((p as Pickup).global_position)):
			out.append(p)
	return out


func _said(on: Node) -> PackedStringArray:
	var out: PackedStringArray = []
	for l: Label3D in on.find_children("*", "Label3D", true, false):
		out.append(l.text)
	return out


func _sign(called: String) -> Node:
	for n in b.get_tree().get_nodes_in_group(&"lived_in"):
		if String(n.name).begins_with(called) and not n.is_queued_for_deletion():
			return n
	return null


# ---------------------------------------------------------------- on paper

func _written() -> void:
	var names := {}
	var bells := {}
	var lists := {}
	var short := []
	var young := []
	var near := []
	var lost := []
	for one: Dictionary in Lives.LIVES:
		names[one.name] = true
		bells[one.bell] = true
		lists[one.list] = true
		for key: String in ["who", "work", "loved", "evening", "habit", "hid", "list"]:
			if String(one.get(key, "")).length() < 8 and key != "work":
				short.append("%s %s" % [one.id, key])
		var years := RegEx.create_from_string("\\d+").search_all(one.name)
		if years.is_empty() or years.any(func(m: RegExMatch) -> bool: return m.get_string().to_int() < 21):
			young.append(one.name)
		if one.has("near"):
			near.append(one.id)
			if Lives.life(one.near.who).is_empty() or one.near.who == one.id:
				lost.append(one.id)
	t.check(Lives.LIVES.size() == 20 and names.size() == 20 and bells.size() == 20 and lists.size() == 20, "twenty people, no two alike", "%d %d %d %d" % [Lives.LIVES.size(), names.size(), bells.size(), lists.size()])
	t.check(short.is_empty(), "of each it is written what they did, loved, hid and were in the middle of", str(short))
	t.check(young.is_empty(), "all of them grown up", str(young))
	t.check(near.size() == 4 and lost.is_empty(), "one in five touches somebody else in the house", str(near))


func _thrown() -> void:
	var came := {}
	var wavers := 0
	var wrong := []
	for n in range(1, 400):
		var who: StringName = Lives.at_home(n)
		came[who] = int(came.get(who, 0)) + 1
		wavers += 0 if who == Lives.at_home(n) else 1
		var names: PackedStringArray = Lives.house(n)
		var one: Dictionary = Lives.life(who)
		var once := {}
		for name in names:
			once[name] = true
		if names.size() != 4 or once.size() != 4 or names[0] != one.get("bell", "") or (one.has("near") and not names.has(Lives.life(one.near.who).bell)):
			wrong.append(n)
	t.check(came.size() == 21, "every one of them comes home in some run, and so does the family", str(came.size()))
	t.check(wavers == 0 and Lives.at_home(0) == &"", "the same number is always the same person, and none is the family")
	t.check(wrong.is_empty(), "the four bells: this flat's own, three neighbours, and the one whose life touches it", str(wrong))
	t.check(Lives.at_home(Lives.number_of(&"holt")) == &"holt" and Lives.number_of(&"nobody") == 0, "anybody can be asked for by name")


# ---------------------------------------------------------------- in the rooms

func _family() -> void:
	print("\n== lives: the flat")
	var got := {}
	for l in _here():
		got[l.label()] = int(got.get(l.label(), 0)) + 1
	t.check(int(b.seeds.get("lives", 0)) == 0 and got.get("Fork", 0) == 4 and got.get("Shoe", 0) == 8 and got.get("Child's checked coat", 0) == 1 and _sign("Bells") == null,
		"when it falls to the family, their rooms are as they always were", str(got.get("Shoe", 0)))
	t.check(String(Items.def(&"note_list").text).begins_with("milk"), "and so is their list")


func _everybody() -> void:
	var gone := []
	var fell := []
	var slid := []
	var empty := []
	var poor := []
	var unread := []
	var unnamed := []
	var untagged := []
	var heavy := []
	var alike := {}
	var family := 0
	for l in _here():
		family += _weight(l)
	for one: Dictionary in Lives.LIVES:
		b.seeds["lives"] = Lives.number_of(one.id)
		Lives.move_in(b)
		await t.frames(2)
		var all := _here()
		var most := _found()
		# Is it all there? Count what the life names against what stands and lies in the rooms.
		var wanted := {}
		for thing: Array in one.things:
			var where := String(thing[0])
			var what := StringName(String(thing[1]).get_slice(":", 0))
			if where.begins_with("in_") and not Items.DB.has(what):
				continue
			var key := String(what)
			wanted[key] = int(wanted.get(key, 0)) + (2 if TWOS.has(what) else 1)
		var named := 0
		for key: String in wanted:
			named += wanted[key]
			if not Items.DB.has(StringName(key)):
				continue
			var there := all.filter(func(l: Loose) -> bool: return l.item_id == StringName(key)).size() + most.filter(func(p: Pickup) -> bool: return p.item_id == StringName(key)).size()
			if there < int(wanted[key]):
				gone.append("%s: %d %s of %d" % [one.id, there, key, wanted[key]])
		if all.size() + most.size() < named:
			gone.append("%s: %d of %d things" % [one.id, all.size() + most.size(), named])
		# Things a stranger can read.
		var bell: String = one.bell
		if not _said(_sign("Bells")).has(bell) or not _said(_sign("NamePlate")).has(bell) or _said(_sign("Bells")).size() != 4:
			unnamed.append(one.id)
		var note := most.filter(func(p: Pickup) -> bool: return p.item_id == &"note_list")
		var read: Array = []
		var hear := func(_title: String, text: String) -> void: read.append(text)
		Game.note_opened.connect(hear)
		if note.size() == 1:
			t.player._collect(note[0])
		Game.note_opened.disconnect(hear)
		if read != [one.list]:
			unread.append(one.id)
		if one.has("near"):
			var friend: String = Lives.life(one.near.who).bell
			if not all.any(func(l: Loose) -> bool: return _said(l).has(friend)):
				untagged.append(one.id)
		# Worth the way up, and not worth the same as next door.
		var worth := 0
		for l in all:
			worth += int(Items.def(l.item_id).get("value", 0)) if l.item_id != &"" else 0
		for p in most:
			worth += int(Items.def(p.item_id).get("value", 0))
		if worth < 30:
			poor.append("%s %d" % [one.id, worth])
		var drawers := 0
		for d: Draggable in b.draggables:
			if d.mode == Draggable.Mode.SLIDE and ROOMS.has(b.graph.room_at(d.global_position)) and d.get_children().any(func(n: Node) -> bool: return n is Pickup):
				drawers += 1
		if drawers < 1:
			empty.append(one.id)
		var kinds := PackedStringArray()
		for l in all:
			kinds.append(l.label())
		kinds.sort()
		alike[",".join(kinds)] = true
		var weight := 0
		for l in all:
			weight += _weight(l)
		if weight > family * 1.6:
			heavy.append("%s %d" % [one.id, weight / 1000])
		# Let it all go: what was put down sensibly stays where it was put.
		var was := {}
		var label := {}
		for l in all:
			if not l.freeze:
				was[l] = l.global_position
				label[l] = l.label()
				l.wake()
		await t.sim(2.5)
		for l: Variant in was:
			if not is_instance_valid(l):
				fell.append("%s: %s broke" % [one.id, label[l]])
			elif (l as Loose).global_position.y < Building.UP - 0.02:
				fell.append("%s: %s fell" % [one.id, label[l]])
			else:
				var by := ((l as Loose).global_position - (was[l] as Vector3)) * 1000.0
				if by.length() > 4.0:
					slid.append("%s: %s at %.2v by %.0v mm" % [one.id, label[l], was[l], by])
	t.check(gone.is_empty(), "all that belongs to each of the twenty is in the rooms", "; ".join(gone))
	t.check(alike.size() == 20, "and no two flats hold the same", str(alike.size()))
	t.check(unnamed.is_empty(), "their name is on the bell at the street and at the door", str(unnamed))
	t.check(unread.is_empty(), "the list on the fridge is theirs", str(unread))
	t.check(untagged.is_empty(), "where a life touches a neighbour's, the neighbour's name is on something", str(untagged))
	t.check(poor.is_empty() and empty.is_empty(), "there is something worth taking, in the drawers too", "%s %s" % [poor, empty])
	t.check(fell.is_empty(), "when it is all let go nothing breaks and nothing falls through", "; ".join(fell))
	t.check(slid.is_empty(), "and everything stays where they had put it", "%d: %s" % [slid.size(), "; ".join(slid)])
	t.check(heavy.is_empty(), "nobody's things are much harder to draw than the family's", "family %d, %s" % [family / 1000, heavy])


var _seen := ""


func _ray(from: Vector3, to: Vector3, mask: int) -> Dictionary:
	return b.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, mask))


## Does it face whoever stands there, is nothing in between, does it lie on its card, and are the letters large enough?
func _legible(on: String, text: String, eye: Vector3) -> bool:
	for l: Label3D in _sign(on).find_children("*", "Label3D", true, false):
		if l.text != text:
			continue
		var at := l.global_position
		var front := l.global_basis.z.normalized()
		var hit := _ray(eye, at + front * 0.03, 1 | (1 << 6))
		var tall := l.pixel_size * l.font_size * 0.7
		_seen = "facing %.2f, %s in between, letters %.0f mm at %.1f m, %s" % [front.dot((eye - at).normalized()), hit.get("collider", "nothing"), tall * 1000.0, eye.distance_to(at), "upright" if l.global_basis.y.y > 0.99 else "crooked"]
		return front.dot((eye - at).normalized()) > 0.7 and hit.is_empty() and tall / eye.distance_to(at) > 0.008 and l.global_basis.y.y > 0.99 and l.is_visible_in_tree()
	_seen = "not there"
	return false


func _weight(l: Loose) -> int:
	var out := 0
	for mi: MeshInstance3D in l.find_children("*", "MeshInstance3D", true, false):
		for s in mi.mesh.get_surface_count():
			out += int((mi.mesh as ArrayMesh).surface_get_array_index_len(s) / 3.0 * clampf(mi.lod_bias, 0.0, 1.0)) if mi.mesh is ArrayMesh else 12
	return out


# ---------------------------------------------------------------- the next day

func _kept() -> void:
	print("\n== lives: the run goes on")
	saves.saver.forget()
	var number: int = Lives.number_of(&"pryce")
	await start(number)
	t.check(int(b.seeds.lives) == number and _said(_sign("NamePlate")).has("W. PRYCE"), "a new run, and somebody else lived there")
	t.check(_legible("Bells", "W. PRYCE", Vector3(5.75, Player.EYE_STAND, 15.2)), "on the way in the name can be read at the street door", _seen)
	t.check(_legible("NamePlate", "W. PRYCE", Vector3(9.0, Building.UP + Player.EYE_STAND, 6.1)), "and again on the landing, before you go in", _seen)
	var list: Pickup = _found().filter(func(p: Pickup) -> bool: return p.item_id == &"note_list")[0]
	var eye := Vector3(list.global_position.x - 0.95, Building.UP + Player.EYE_STAND, list.global_position.z)
	var touched := _ray(eye, list.global_position + (list.global_position - eye).normalized() * 0.1, Player.INTERACT_MASK)
	t.check(touched.get("collider") == list and eye.distance_to(list.global_position) < Player.REACH, "the list can be taken off the fridge", str(touched.get("collider")))
	# What he had hidden, taken out of its drawer by hand.
	var hidden := _found().filter(func(p: Pickup) -> bool: return p.item_id == &"silver_locket")
	t.check(hidden.size() == 1, "what he hid is in the house", str(hidden.size()))
	if hidden.size() == 1:
		var p: Pickup = hidden[0]
		var d := p.get_parent() as Draggable
		d.value = d.max_value
		d._apply()
		await t.frames(3)
		var from := p.global_position + Vector3(0.45, 0.9, 0.0)
		var hit := b.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, p.global_position + Vector3.UP * 0.05, Player.INTERACT_MASK))
		t.check(not hit.is_empty() and hit.collider is Pickup and (hit.collider as Pickup).get_parent() == d, "with the drawer open it can be seen and reached", str(hit.get("collider")))
		t.player._collect(p)
		t.check(t.player.has_item(&"silver_locket"), "and taken")
	var moved: Loose = _here().filter(func(l: Loose) -> bool: return l.item_id == &"alarm_clock")[0]
	moved.global_position = Vector3(12.6, Building.UP + 0.075, 9.4)
	moved.global_basis = Basis.IDENTITY
	moved.wake()
	await t.sim(3.0)
	var lies := moved.global_position
	var count := _here().size()
	saves.saver.save(true)
	await start(Lives.number_of(&"holt"))      # what a new run would get: the kept one brings its own
	saves._continue()
	await t.frames(5)
	t.check(int(b.seeds.lives) == number and _said(_sign("NamePlate")).has("W. PRYCE") and String(Items.def(&"note_list").text).contains("lamp oil"), "taken up again it is still his flat")
	t.check(_found().filter(func(p: Pickup) -> bool: return p.item_id == &"silver_locket").is_empty() and t.player.has_item(&"silver_locket"), "what was taken is gone from the drawer")
	t.check(_here().size() == count and _here().any(func(l: Loose) -> bool: return l.item_id == &"alarm_clock" and l.global_position.distance_to(lies) < 0.02), "and what was moved is where it was left", "%d of %d" % [_here().size(), count])
	saves.saver.forget()
	await start(number, false)
	var hooks := _here().filter(func(l: Loose) -> bool: return l.freeze and l.item_id == &"coat_small")
	t.check(not b.seeds.has("lives") and hooks.size() == 1 and _sign("Bells") == null, "with the switch off there was only ever the family")
	t.check(Items.def(&"note_list").text == Items.DB[&"note_list"].text, "and the list on their fridge is theirs", String(Items.def(&"note_list").text).left(40).c_escape())
