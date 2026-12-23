class_name SaveGame
extends Node
## Keeps the run, so that a phone call, a closed app or a crash costs at most
## twenty seconds of it. Writes on every change of room, every EVERY seconds, the
## moment something is lost or won, and when the app loses focus.
##
## Each class says for itself what of it is worth keeping: a `to_save()` next to
## a `from_save()`. This gathers them, and knows what the building was like when
## it was built. The building comes back from its seeds; only what is no longer
## as it was built is written down.

const PATH := "user://run.save"
const GROUP: StringName = &"saved"  # Pickup, Loose, Thrown and Shatter join it by themselves
const EVERY := 18.0                 # s of play: with the writing itself, never more than 20 lost
const SPACING := 2.0                # s: standing in a doorway does not write a file at every step
const AWAY := 8.0                   # m: how near it may be when you come back
const GRACE := 3.0                  # s it then stands still and hears nothing
const NUDGE := 0.01                 # m: what is built settles by this much on its own, and counts as untouched
const MOVED := 0.5                  # m: a later version of the building may have shifted a thing this far

var path := ""                      # empty: this run is not kept (tests, screenshots)
var kept: Dictionary = {}           # the run there is to go back to, if any
var writes := 0                     # tests read these
var took := 0.0                     # ms the game was held up by the last one

var _main: Node3D
var _building: Building
var _built: Dictionary = {}         # name -> [node, what it was like when it was built]
var twins: PackedStringArray = []   # names that two things would have had (tests want none)
var _since := 0.0
var _room: StringName = &""
var _kept_at: Array = []            # game time and state of the last one: a paused world does not change
var _task := -1
var _landing := false               # taken up again only just now


func _init(main: Node3D, where: String) -> void:
	name = "SaveGame"
	_main = main
	path = where
	if path == "":
		return
	# Twice the game did not live through taking this run up again. Not a third time.
	if _tries() >= 2:
		SaveFile.distrust(path)
		_survived()
	kept = SaveFile.read(path)


## One byte in a file of its own for every restore that has not come through yet.
func _tries() -> int:
	return FileAccess.get_file_as_bytes(path + ".trying").size() if FileAccess.file_exists(path + ".trying") else 0


func _survived() -> void:
	_landing = false
	if FileAccess.file_exists(path + ".trying"):
		DirAccess.remove_absolute(path + ".trying")


## Remember the building as it stands before anybody has touched it. Again, if
## the seeds change something in it after it was built.
func know(building: Building) -> void:
	_building = building
	_built.clear()
	twins.clear()
	var things: Array[Node] = []
	things.assign(building.draggables)
	things.append_array(get_tree().get_nodes_in_group(GROUP))
	for node in things:
		var id := _name_of(node as Node3D)
		if _built.has(id):
			twins.append(id)
			id = "%d_%s" % [twins.size(), id]
		_built[id] = [node, node.call(&"to_save")]


## What a thing is called in the file: what it is and where it was built, to the
## centimetre. Nothing about nodes or the order things are made in, so rooms can
## be rebuilt and an older run still finds what is left of them (`_find`).
static func _name_of(node: Node3D) -> String:
	var kind := ""
	if node is Pickup:
		kind = (node as Pickup).item_id
	elif node is Loose:
		kind = (node as Loose).item_id if (node as Loose).item_id != &"" else (node as Loose).material + ("_small" if (node as Loose).small else "_big")
	elif node is Draggable:
		var d := node as Draggable
		kind = "door_" + d.portal.id if d.portal != null else ("lid" if d.mode == Draggable.Mode.HINGE else "drawer")
	var at := (node.global_position * 100.0).round()
	return "%s %d %d %d" % [kind, at.x, at.y, at.z]


## Saved name -> the name of the same thing in this building. Most are the same.
## In a building that has changed since, the only one of its kind is still that
## one wherever it is now; of several, the nearest one not spoken for.
func _find(names: Array) -> Dictionary:
	var out := {}
	var lost: Array[String] = []
	for id: Variant in names:
		if not id is String:
			continue
		if _built.has(id):
			out[id] = id
		else:
			lost.append(id)
	var taken := {}
	for id: String in out:
		taken[id] = true
	for id in lost:
		var kind := id.rsplit(" ", true, 3)[0]
		var best := ""
		var least := INF
		var count := 0
		for other: String in _built:
			if other.rsplit(" ", true, 3)[0] != kind:
				continue
			count += 1
			var off := _place_of(other).distance_to(_place_of(id))
			if off < least and not taken.has(other):
				least = off
				best = other
		if best != "" and (count == 1 or least <= MOVED):
			out[id] = best
			taken[best] = true
	return out


static func _place_of(id: String) -> Vector3:
	var words := id.rsplit(" ", true, 3)
	return Vector3(words[1].to_float(), words[2].to_float(), words[3].to_float()) * 0.01 if words.size() == 4 else Vector3.INF


# ------------------------------------------------------------ when

func _process(delta: float) -> void:
	if path == "" or get_tree().paused or not (Game.state == Game.State.PLAYING or Game.state == Game.State.CAUGHT):
		return
	_since += delta
	var room := Game.graph.room_at(Game.player.global_position)
	if _since >= EVERY or (room != _room and _since >= SPACING):
		save()


## The phone may never come back from any of these, so the file is on the disk
## before they are answered.
func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_GO_BACK_REQUEST, NOTIFICATION_WM_CLOSE_REQUEST]:
		save(true)
		# Whoever comes back from a phone call needs a moment too.
		if what != NOTIFICATION_WM_CLOSE_REQUEST and Game.is_mobile() and is_instance_valid(Game.hunter):
			Game.hunter.grace = GRACE
	elif what == NOTIFICATION_EXIT_TREE:
		_finish()
		if _landing:
			_survived()      # leaving in good order is not a crash


## Gathering is quick and done here; the disk is slow, and gets a thread of its
## own unless this has to be `at_once`.
func save(at_once: bool = false) -> void:
	if path == "" or not is_inside_tree() or Game.state == Game.State.INTRO or Game.player == null:
		return
	_finish()
	if _kept_at == [Game.now(), Game.state]:
		return
	var from := Time.get_ticks_usec()
	var data := capture()
	_since = 0.0
	_room = Game.graph.room_at(Game.player.global_position)
	_kept_at = [Game.now(), Game.state]
	writes += 1
	if at_once:
		_write(data)
	else:
		_task = WorkerThreadPool.add_task(_write.bind(data))
	took = (Time.get_ticks_usec() - from) / 1000.0


## A full disk is no reason to stop anybody playing: the last good copy is still
## there, and the next one is due in EVERY seconds.
func _write(data: Dictionary) -> void:
	var failed := SaveFile.write(data, path)
	if failed != OK:
		_kept_at = []      # so it is not taken for saved
		push_warning("Run not saved: %s" % error_string(failed))


## One at a time, and none left behind.
func _finish() -> void:
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


## Starting over: there is nothing to go back to.
func forget() -> void:
	_finish()
	if path != "":
		SaveFile.erase(path)
		_survived()
	path = ""


# ------------------------------------------------------------ what

func capture() -> Dictionary:
	var gone: Array[String] = []
	var changed := {}
	var known := {}
	for id: String in _built:
		var node: Variant = _built[id][0]
		if not _there(node):
			gone.append(id)
			continue
		known[node] = true
		var now: Dictionary = node.to_save()
		if not _untouched(_built[id][1], now):
			changed[id] = now
	var made: Array[Dictionary] = []
	for node in get_tree().get_nodes_in_group(GROUP):
		if known.has(node) or not _there(node):
			continue
		for kind: String in ["pickup", "loose", "thrown", "glass"]:
			if _is(node, kind):
				made.append({"kind": kind, "is": node.call(&"to_save")})
	return {
		"seeds": _building.seeds.duplicate(),
		"plan": _plan(),
		"game": Game.to_save(),
		"building": _building.to_save(),
		"gone": gone,
		"changed": changed,
		"made": made,
		"touched": _touched(),
		"player": Game.player.to_save(),
		"monster": "nurse" if Game.hunter is Nurse else "child",
		"hunter": Game.hunter.to_save(),
		"director": Game.director.to_save(),
		"run": _main.to_save(),
	}


## The small things somebody has picked up or knocked off (still.gd): where each
## is now, or nothing for one that is broken.
func _touched() -> Dictionary:
	var out := {}
	for s: Still in _building.stills.values():
		for id: String in s.touched:
			var l: Variant = s.touched[id]
			out[id] = read_loose(l) if _there(l) else {}
	return out


static func _untouched(was: Dictionary, now: Dictionary) -> bool:
	if was == now:
		return true
	if not now.has("still"):
		return false
	var a: Transform3D = was.at
	var b: Transform3D = now.at
	return was.hangs == now.hangs and was.get("jam") == now.get("jam") and now.blame < 0.0 and (now.move as Vector3).length() < 0.3 and a.origin.distance_to(b.origin) < NUDGE \
			and a.basis.x.distance_to(b.basis.x) < 0.03 and a.basis.y.distance_to(b.basis.y) < 0.03


## Soft and stacked things sink a little where they are built. In a building that
## has changed they are better left to do that where they stand now.
static func _only_settled(id: String, d: Variant) -> bool:
	return d is Dictionary and SaveFile.field(d, "still", false) \
			and (SaveFile.field(d, "at", Transform3D.IDENTITY) as Transform3D).origin.distance_to(_place_of(id)) < 0.25


static func _there(node: Variant) -> bool:
	return is_instance_valid(node) and not (node as Node).is_queued_for_deletion()


static func _is(node: Node, kind: String) -> bool:
	match kind:
		"pickup":
			return node is Pickup
		"loose":
			return node is Loose and (node as Loose).item_id != &""
		"thrown":
			return node is Thrown
	return node is Shatter


## Tells one building from another: a saved run may be older than the game.
func _plan() -> int:
	var names := _built.keys()
	names.sort()
	return hash(names)


## The seeds the building has to be built from, for the run there is to go back to.
func seeds(standard: Dictionary) -> Dictionary:
	var out := standard.duplicate()
	var saved: Dictionary = SaveFile.field(kept, "seeds", {})
	for key: Variant in saved:
		if key is String:
			out[key] = SaveFile.field(saved, key, standard.get(key, 0))
	return out


## Put the run back into a building as it was built from the same seeds.
func restore(data: Dictionary) -> void:
	if path != "":
		var tried := _tries()
		var tries := FileAccess.open(path + ".trying", FileAccess.WRITE)
		if tries != null:
			tries.store_string("x".repeat(tried + 1))
			tries.close()
		_landing = true
		get_tree().create_timer(0.5).timeout.connect(_survived)
	Game.from_save(SaveFile.field(data, "game", {}))      # first: everything else counts by its clock
	_building.from_save(SaveFile.field(data, "building", {}))
	var gone: Array = SaveFile.field(data, "gone", [])
	var changed: Dictionary = SaveFile.field(data, "changed", {})
	var here := _find(gone + changed.keys())
	var same: bool = data.get("plan") == _plan()
	for id: String in here:
		var node: Variant = _built[here[id]][0]
		if not _there(node) or (not same and _only_settled(id, changed.get(id))):
			continue
		if gone.has(id):
			(node as Node).queue_free()
		else:
			node.from_save(SaveFile.field(changed, id, {}))
	var touched: Dictionary = SaveFile.field(data, "touched", {})
	for id: Variant in touched:
		for s: Still in _building.stills.values():
			var l := s.take_id(id) if id is String else null
			if l == null:
				continue
			var d: Dictionary = SaveFile.field(touched, id, {})
			if d.is_empty():
				l.queue_free()
			else:
				put_loose(l, d)
	for entry: Variant in SaveFile.field(data, "made", []):
		if entry is Dictionary:
			_make(SaveFile.field(entry, "kind", ""), SaveFile.field(entry, "is", {}))
	Game.player.from_save(SaveFile.field(data, "player", {}))
	if not same:
		_on_firm_ground()
	Game.hunter.from_save(SaveFile.field(data, "hunter", {}))
	Game.director.from_save(SaveFile.field(data, "director", {}))
	_keep_away()
	_room = Game.graph.room_at(Game.player.global_position)
	_main.from_save(SaveFile.field(data, "run", {}))
	_kept_at = [Game.now(), Game.state]
	kept = {}


func _make(kind: String, d: Dictionary) -> void:
	var id: StringName = SaveFile.field(d, "item", &"")
	if not Items.DB.has(id) and not d.has("pack"):
		return      # nothing the game has any more
	match kind:
		"pickup":
			var p := Pickup.create_pack(items(d)) if d.has("pack") else Pickup.create(id)
			_building.add_child(p)
			p.from_save(d)
		"loose":
			var l := Loose.from_item(id)
			_building.add_child(l)
			_building.loose.append(l)
			l.from_save(d)
		"thrown":
			var t := Thrown.create(id)
			_building.add_child(t)
			t.from_save(d)
		"glass":
			var s := Shatter.new()
			s.from_save(d)
			_building.add_child(s, true)


## A door may stand open there now, or a chair lie across it.
func _room_to_stand(at: Vector3) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	var body := CapsuleShape3D.new()
	body.radius = 0.36
	body.height = 1.6
	q.shape = body
	q.transform.origin = at + Vector3.UP * 0.95
	q.collision_mask = Hunter.MASK | Loose.BIG
	return _building.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


# Loose things. They are here and not in loose.gd to keep that file to what it is about.

static func read_loose(l: Loose) -> Dictionary:
	var rests := l.sleeping or l.freeze
	return {
		"item": l.item_id, "at": l.global_transform, "still": rests, "hangs": l.freeze, "blame": l._player_until if l.blamed() else -1.0,
		"move": Vector3.ZERO if rests else l.linear_velocity, "turn": Vector3.ZERO if rests else l.angular_velocity,
		"jam": l.jam_state(),
	}


static func put_loose(l: Loose, d: Dictionary) -> void:
	if l.freeze and not SaveFile.field(d, "hangs", false):      # it came off its nail
		for c in l.get_children():
			if c is Hung:
				c.queue_free()
		l.freeze = false
	l.global_transform = SaveFile.field(d, "at", l.global_transform)
	l.force_update_transform()      # now, or moving it would wake it later
	l.linear_velocity = SaveFile.field(d, "move", Vector3.ZERO)
	l.angular_velocity = SaveFile.field(d, "turn", Vector3.ZERO)
	l._prev_velocity = l.linear_velocity
	l._prev_spin = l.angular_velocity
	l._player_until = SaveFile.field(d, "blame", -1.0)
	l.restore_jam(SaveFile.field(d, "jam", {}))      # what it was set against, by the door's name
	l.sleeping = SaveFile.field(d, "still", false)
	l.set_physics_process(not l.sleeping)


## What somebody carried, less anything the game no longer has.
static func items(d: Dictionary) -> Array[StringName]:
	var out: Array[StringName] = []
	for id: Variant in SaveFile.field(d, "pack", []):
		if (id is StringName or id is String) and Items.DB.has(StringName(id)):
			out.append(StringName(id))
	return out


## The building has changed since: do not come back inside a wall.
func _on_firm_ground() -> void:
	var p := Game.player
	if not _building.nav_ready() or not Game.graph.is_inside(p.global_position):
		return
	var near := _building.snap_to_nav(p.global_position)
	if Vector2(near.x - p.global_position.x, near.z - p.global_position.z).length() > 0.2:
		p.global_position = near + Vector3.UP * 0.05


## It is never right behind you when you come back. Asleep in its nest it is no
## threat, and should not be seen to have moved.
func _keep_away() -> void:
	var h := Game.hunter
	h.grace = GRACE
	var you := Game.player.global_position
	if h.state == Hunter.State.DORMANT or h.global_position.distance_to(you) >= AWAY:
		return
	var best := h.global_position
	var least := INF
	for id: StringName in Game.graph.rooms:
		var room: RoomGraph.Room = Game.graph.rooms[id]
		if not room.wanderable or room.contains(you + Vector3.UP * 0.5):
			continue
		for spot in room.wander_points:
			var moved := spot.distance_to(h.global_position)
			if moved < least and spot.distance_to(you) >= AWAY and _room_to_stand(spot):
				least = moved
				best = spot
	h.global_position = best + Vector3.UP * 0.05
	h.velocity = Vector3.ZERO
