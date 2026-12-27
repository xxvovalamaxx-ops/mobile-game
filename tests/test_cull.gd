extends RefCounted
## portal_cull.gd passes over whatever cannot have changed since it was last asked. Here a second one walks beside it that
## forgets every answer before every step and so asks everything again: through every room, up and down the stairs, along
## walls and through doorways, while doors open and shut, things are thrown, taken, kicked and moved from room to room, dust
## falls, rooms are hidden and shown, and you are caught. After every single frame both must hold back the same things and
## must have told the renderer the same. What both get wrong alike is for `_truth` to find, and for test_weight.gd.
## Called by run_tests.gd (`t`) after everything else, in a game of its own; `-- --only=cull` walks on for much longer,
## `--walk=FRAMES` and `--seed=N` say how long and which way.

const TestWeight := preload("res://tests/test_weight.gd")
const FRAMES := 800
const LONG := 15000
const EYE := 1.62


## The game's own, writing down what it tells the renderer.
class Listening extends PortalCull:
	var said := {}

	func _tell(g: GeometryInstance3D, on: bool) -> void:
		said[g] = on
		super(g, on)


## The same rule at the same pace, but it never knows anything from before, and sorts its things out anew each time
## something comes into the building. It tells the renderer nothing.
class Forgetful extends PortalCull:
	var said := {}

	func _tell(g: GeometryInstance3D, on: bool) -> void:
		said[g] = on

	func step(eye: Vector3) -> void:
		_owing = true
		for t in _things:
			t.told = -1
			t.stamp = -1
			t.stood = Transform3D(Basis(), Vector3.INF)
		for group: Group in _groups.values():
			group.told = -1
			group.stamp = -1
		super(eye)

	func _take_in() -> bool:
		if not super():
			return false
		_things = _things.filter(func(t: Thing) -> bool: return is_instance_valid(t.g))
		_movers = _movers.filter(func(t: Thing) -> bool: return is_instance_valid(t.g))
		_groups.clear()
		for t in _things:
			_group_with(t.cells).add(t)
		return true


var t: Node
var b: Building
var p: Player
var old: Node                       # the plain way
var new: Listening
var dice := RandomNumberGenerator.new()
var eye := Vector3.ZERO
var way: PackedVector3Array = []
var way_i := 0
var pace := 0.13
var rest := 0
var rooms: Array[StringName] = []
var seen_rooms := {}
var made: Array[Node3D] = []
var moving := {}                    # Draggable -> where it is going
var did := {}
var jumps := 0
var walked := 0
var a_room := 0                     # so many frames for every room, until all have been seen

var _strict: PortalCull
var early := 0                      # held back though the plain way shows it
var late := 0                       # shown though the plain way holds it back
var longest := 0
var since := {}
var apart := 0                      # any other difference between the two
var in_sight := 0                   # held back though a line of sight, to the centimetre, reaches it,
var in_sight_old := 0               # and how often that happens to the plain way
var looked := 0
var muddled := 0                    # what a group has written down about its things and is not so
var booked := 0
var which := {}


func run(tests: Node) -> void:
	t = tests
	print("\n== what is held back: the same, thing by thing and frame by frame")
	var began := Time.get_ticks_msec()
	var alone := OS.get_cmdline_user_args().has("--only=cull")
	var frames := int(_arg("walk", str(LONG if alone else FRAMES)))
	dice.seed = int(_arg("seed", "3"))
	seed(dice.seed)
	await _start()
	a_room = frames * 9 / 10 / (rooms.size() + 1)
	for i in frames:
		walked = i
		if i == frames / 2:
			Game.player.input_locked = false
			_note("caught")
			Game.caught.emit(1)
		_happen()
		_go()
		old.step(eye)
		new.step(eye)
		_compare(i)
		if i % 5 == 0:
			_truth()
		if i % 50 == 0:
			_books()
		await t.frames(1)
	var names := ", ".join(which.keys().slice(0, 5))
	t.check(early == 0, "nothing the plain way shows is ever held back, not for one frame", "%d frames of %d, %d things: %s" % [early, frames, old._things.size(), names])
	t.check(late == 0, "nor is anything shown that it holds back", "%d, for %d frames at most: %s" % [late, longest, names])
	t.check(apart == 0, "and the lists, the groups and the levels of detail are the same", "%d: %s" % [apart, names])
	t.check(muddled == 0 and booked > 1000, "every group keeps count of what is in it, and its box holds all that stays put", "%d of %d: %s" % [muddled, booked, names])
	# At a run past a doorway the plain way itself is a frame late with a thing or two seen through two openings.
	t.check(in_sight == in_sight_old and looked > 1000 and in_sight < looked / 1000, "against a fresh look from the same spot it does as well as the plain way", "%d late, the plain way %d, of %d" % [in_sight, in_sight_old, looked])
	t.check(seen_rooms.size() == rooms.size() + 1 and did.size() >= 11, "the walk went everywhere, and something happened on the way", "%d of %d rooms, %s, %d jumps" % [seen_rooms.size(), rooms.size() + 1, str(did), jumps])
	_end()
	print("     %d frames, %.1f s" % [frames, (Time.get_ticks_msec() - began) / 1000.0])


func _arg(key: String, or_else: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--" + key + "="):
			return a.get_slice("=", 1)
	return or_else


## A new game, in which the culling is asked by us and nobody else, both ways from the same moment on.
func _start() -> void:
	t.main.free()
	t.main = load("res://scenes/main.tscn").instantiate()
	t.main.process_mode = Node.PROCESS_MODE_PAUSABLE
	t.add_child(t.main)
	b = Game.building
	p = Game.player
	t.b = b
	t.g = Game.graph
	t.player = p
	t.hunter = Game.hunter
	while b._open_frames > 0 or not b.nav_ready():
		await t.frames(1)
	Game.state = Game.State.PLAYING
	p.set_physics_process(false)
	Game.hunter.grace = 0.0
	Game.hunter.wake(false)
	var its := b.get_node(^"PortalCull")
	b.remove_child(its)
	its.free()
	new = _ours()
	b.add_child(new)
	old = _plain()
	old.name = "PlainCull"
	b.add_child(old)
	new.set_process(false)
	old.set_process(false)
	# In the phone's edition each stands its own plain versions in the building. They are no news to the other.
	for cull: Node in [new, old]:
		cull._take_in()
	new._new.clear()
	for g in b.find_children("*", "GeometryInstance3D", true, false):
		_watch(g)
	t.get_tree().node_added.connect(_watch)
	rooms.assign(Game.graph.rooms.keys().filter(func(id: StringName) -> bool: return id != &"outside"))
	eye = Vector3(4.5, EYE, 18.0)
	way = [Vector3(4.5, 0.0, 15.2), Vector3(4.5, 0.0, 12.6)]


func _ours() -> Listening:
	return Listening.new(b)


func _plain() -> Node:
	return Forgetful.new(b)


func _end() -> void:
	_strict.free()
	t.get_tree().node_added.disconnect(_watch)
	for n in [new, old]:
		b.remove_child(n)
		n.free()
	b.add_child(PortalCull.new(b))
	p.set_physics_process(true)
	Game.state = Game.State.PLAYING
	p.input_locked = false


## Whenever the engine shows a thing by itself, whatever it was told before counts no longer.
func _watch(n: Node) -> void:
	var g := n as GeometryInstance3D
	if g == null or not b.is_ancestor_of(g):
		return
	_engine_shows(g)
	if not g.visibility_changed.is_connected(_engine_shows):
		g.visibility_changed.connect(_engine_shows.bind(g))


func _engine_shows(g: GeometryInstance3D) -> void:
	if g.is_visible_in_tree():
		old.said.erase(g)
		new.said.erase(g)


# ------------------------------------------------------------ the walk

func _go() -> void:
	if seen_rooms.size() <= rooms.size() and walked > a_room * seen_rooms.size():
		way = []      # time for the next room: into the middle of it at once
		way_i = 0
		_next_leg(true)
	if rest > 0:
		rest -= 1
		# Nobody stands quite still: breath moves the eye by millimetres.
		if dice.randf() < 0.5:
			eye += Vector3(dice.randf_range(-1, 1), dice.randf_range(-1, 1), dice.randf_range(-1, 1)) * 0.004
	elif way_i >= way.size():
		_next_leg()
	else:
		var to := way[way_i] + Vector3.UP * EYE - eye
		if to.length() <= pace:
			eye += to
			way_i += 1
		else:
			eye += to.normalized() * pace
	for id: StringName in b.doors:      # it opens before you like any door
		var d: Draggable = b.doors[id]
		if d.portal != null and d.portal.pos.distance_to(eye - Vector3.UP * 0.6) < 1.3 and d.open_fraction() < 0.5 and not moving.has(d):
			_swing(d, 0.9)
	for d: Draggable in moving.keys():
		d.value = move_toward(d.value, moving[d], 0.035 if d.mode == Draggable.Mode.HINGE else 0.02)
		d._apply()
		if d.value == moving[d]:
			moving.erase(d)
	p.global_position = eye - Vector3.UP * EYE
	seen_rooms[Game.graph.room_at(eye)] = true


func _next_leg(at_once := false) -> void:
	var here := eye - Vector3.UP * EYE
	var left := rooms.filter(func(id: StringName) -> bool: return not seen_rooms.has(id))
	# Creeping to a run at thirty pictures a second; and no dawdling before every room has been seen.
	pace = [0.012, 0.025, 0.025, 0.045, 0.065, 0.13][dice.randi() % 6] if left.is_empty() else [0.065, 0.13][dice.randi() % 2]
	rest = dice.randi_range(0, 12) if not left.is_empty() else dice.randi_range(0, 30) if dice.randf() < 0.6 else dice.randi_range(40, 90)
	way_i = 0
	if here.z > 14.0 and not at_once:
		way = [Vector3(4.5, 0.0, 15.0), Vector3(4.5, 0.0, 13.0)]
		return
	# Rooms not seen yet come first, the nearest of them.
	var id: StringName = rooms[dice.randi() % rooms.size()]
	var least := INF
	for other: StringName in left:
		var far := Game.graph.walk_distance(here + Vector3.UP, (Game.graph.rooms[other] as RoomGraph.Room).wander_points[0] + Vector3.UP)
		if far < least:
			least = far
			id = other
	if left.is_empty() and dice.randf() < 0.08:
		way = b.find_path(here, Vector3(4.5, 0.0, 13.2))
		way.append_array([Vector3(4.5, 0.0, 15.2), Vector3(5.6, 0.0, 19.0)])
		return
	if at_once or (left.is_empty() and dice.randf() < 0.05):
		eye = (Game.graph.rooms[id] as RoomGraph.Room).wander_points[0] + Vector3.UP * EYE
		jumps += 1
		return
	# To anywhere in that room, up against its walls included.
	var box: AABB = (Game.graph.rooms[id] as RoomGraph.Room).boxes[0]
	var spot := Vector3(dice.randf_range(box.position.x, box.end.x), Building.UP if box.position.y > 2.0 else 0.0, dice.randf_range(box.position.z, box.end.z))
	way = b.find_path(b.snap_to_nav(here), b.snap_to_nav(spot))


# ------------------------------------------------------------ what happens on the way

func _note(what: String) -> void:
	did[what] = int(did.get(what, 0)) + 1


func _swing(d: Draggable, share: float) -> void:
	d.locked = false
	d.ai_busy = false
	moving[d] = (d.max_value if absf(d.max_value) > absf(d.min_value) else d.min_value) * share


func _near(up := 1.0) -> Vector3:
	return eye + Vector3(dice.randf_range(-2.5, 2.5), up - EYE, dice.randf_range(-2.5, 2.5))


func _happen() -> void:
	if dice.randf() > 0.06:
		return
	made.assign(made.filter(func(n: Variant) -> bool: return is_instance_valid(n) and not n.is_queued_for_deletion()))
	var loose := b.loose.filter(func(n: Variant) -> bool: return is_instance_valid(n) and not n.is_queued_for_deletion() and not n.freeze)
	match dice.randi() % 11:
		0, 1:
			var d: Draggable = b.doors.values()[dice.randi() % b.doors.size()]
			_swing(d, 0.0 if d.value != 0.0 and dice.randf() < 0.7 else dice.randf_range(0.002, 1.0))
			_note("doors")
		2:
			_swing(b.draggables[dice.randi() % b.draggables.size()], dice.randf_range(0.0, 1.0))
			_note("drawers and lids")
		3:
			var thing := Thrown.create([&"bottle", &"can_beans", &"jar_peaches"][dice.randi() % 3])
			b.add_child(thing)
			thing.global_position = eye + Vector3(0.0, -0.1, 0.0)
			thing.linear_velocity = Vector3(dice.randf_range(-7, 7), 2.0, dice.randf_range(-7, 7))
			_note("thrown")
		4:
			b._dust_cooldown = 0.0
			b.ceiling_dust(Vector3(dice.randf_range(1.0, 15.0), Building.UP, 6.3))
			_note("dust")
		5:
			var got := Pickup.create([&"bottle", &"keys", &"can_beans"][dice.randi() % 3])
			var home: Node3D = b._zones.values()[dice.randi() % b._zones.size()] if dice.randf() < 0.6 else b
			home.add_child(got)
			got.global_position = _near(0.8)
			made.append(got)
			_note("put down")
		6:
			if not made.is_empty() and dice.randf() < 0.6:
				made[dice.randi() % made.size()].queue_free()
			elif not loose.is_empty():
				loose[dice.randi() % loose.size()].queue_free()
			_note("taken")
		7:
			for l: Loose in loose:
				if l.global_position.distance_to(eye) < 3.0:
					l.shove(Vector3(dice.randf_range(-3, 3), 0.0, dice.randf_range(-3, 3)), false)
			_note("kicked")
		8:      # building.gd puts it right again at its next step
			var zone: Node3D = b._zones.values()[dice.randi() % b._zones.size()]
			zone.visible = not zone.visible
			_note("rooms hidden or shown")
		9:
			if not loose.is_empty():
				var l: Loose = loose[dice.randi() % loose.size()]
				l.reparent(b._zones.values()[dice.randi() % b._zones.size()] if l.get_parent() == b else b)
			_note("to another room")
		10:
			b.water.splash(_near(0.05), 1.0)
			_note("splashes")


# ------------------------------------------------------------ the two side by side

func _compare(i: int) -> void:
	if old._things.size() != new._things.size() or old._groups.size() != new._groups.size() or old.hidden != new.hidden or old._movers.size() != new._movers.size():
		apart += 1
		which["%d things and %d, %d groups and %d, %d hidden and %d" % [old._things.size(), new._things.size(), old._groups.size(), new._groups.size(), old.hidden, new.hidden]] = true
	var told_alike: bool = old.said == new.said      # (far quicker than asking for each thing; the loop says which one it is)
	for k in mini(old._things.size(), new._things.size()):
		var x: Variant = old._things[k]
		var y: PortalCull.Thing = new._things[k]
		if told_alike and x.g == y.g and x.off == y.off and x.chosen == y.chosen and x.thin == y.thin and x.now == y.now and x.cells == y.cells:
			if not since.is_empty():
				since.erase(x.g)
			continue
		if not is_instance_valid(x.g):
			continue
		var shows_x: Variant = old.said.get(x.g)
		var shows_y: Variant = new.said.get(y.g)
		if (y.off and not x.off) or (shows_y == false and shows_x != false):
			early += 1
			which["%s hidden in frame %d" % [x.g.name, i]] = true
			_tell_about(x, y, i)
		elif (x.off and not y.off) or (shows_x == false and shows_y != false):
			late += 1
			since[x.g] = int(since.get(x.g, 0)) + 1
			longest = maxi(longest, since[x.g])
			_tell_about(x, y, i)
			which["%s shown in frame %d" % [x.g.name, i]] = true
		elif x.g != y.g or x.chosen != y.chosen or x.thin != y.thin or x.now != y.now or x.cells != y.cells or shows_x != shows_y:
			apart += 1
			which["%s otherwise in frame %d" % [x.g.name, i]] = true
		elif not since.is_empty():
			since.erase(x.g)


## A group is passed over whole by its box and by what it last knew of all its things. Both must be true of every one.
func _books() -> void:
	for group: PortalCull.Group in new._groups.values():
		booked += 1
		var still := 0
		var fine := true
		for thing in group.things:
			if thing.moves:
				continue
			still += 1
			fine = fine and group.box.grow(0.0005).encloses(thing.box) and thing.key == group.cells
			if is_instance_valid(thing.g) and thing.g.is_inside_tree():
				fine = fine and not (group.told == 0 and thing.told != 0) and not (group.told == 2 and thing.told <= 0)
		if not fine or still != group.fixed:
			muddled += 1
			which["group %s counts %d of %d" % [str(group.cells), group.fixed, still]] = true


## The first few in full.
func _tell_about(x: Variant, y: PortalCull.Thing, i: int) -> void:
	if early + late > 12:
		return
	print("     frame %d, eye %.2v: %s of %s, the plain way %s, ours %s; rooms %s, seen as %d and %d from %d, asked at look %d of %d" % [i, eye, x.g.name, x.g.get_parent().name,
			"holds it" if x.off else "shows it", "holds it" if y.off else "shows it", str(y.cells), y.told, y.shows, y.mood, y.stamp, new._looks])


## And against the truth: a fresh look from here, not a centimetre wider than the openings are.
func _truth() -> void:
	if _strict == null:
		_strict = PortalCull.new(b, 0.0)
	_strict.look(eye)
	for k in new._things.size():
		var thing: PortalCull.Thing = new._things[k]
		if not thing.off or thing.chosen or thing.dark or thing.size <= 0.3 or not is_instance_valid(thing.g):
			continue
		looked += 1
		if _strict.sees(thing.box, thing.cells) != 0 and TestWeight._shows(_strict, thing):
			in_sight += 1
			if k < old._things.size() and old._things[k].off:
				in_sight_old += 1
