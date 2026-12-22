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

var path := ""                      # empty: this run is not kept (tests, screenshots)
var kept: Dictionary = {}           # the run there is to go back to, if any
var writes := 0                     # tests read these
var took := 0.0                     # ms the game was held up by the last one

var _main: Node3D
var _building: Building
var _built: Dictionary = {}         # name -> [node, what it was like when it was built]
var _since := 0.0
var _room: StringName = &""
var _kept_at: Array = []            # game time and state of the last one: a paused world does not change
var _task := -1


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
	if FileAccess.file_exists(path + ".trying"):
		DirAccess.remove_absolute(path + ".trying")


## Remember the building as it stands before anybody has touched it.
func know(building: Building) -> void:
	_building = building
	var things: Array[Node] = []
	things.assign(building.draggables)
	things.append_array(get_tree().get_nodes_in_group(GROUP))
	for node in things:
		var id := _name_of(node as Node3D)
		var n := 2
		while _built.has(id):
			id = "%s #%d" % [_name_of(node as Node3D), n]
			n += 1
		_built[id] = [node, node.call(&"to_save")]


## What a thing is called in the file: what it is and where it was built, to the
## centimetre. So a later version of the building may add things, and an older
## run still finds all the others.
static func _name_of(node: Node3D) -> String:
	var kind: StringName = &"door"
	if node is Pickup:
		kind = (node as Pickup).item_id
	elif node is Loose:
		kind = (node as Loose).item_id if (node as Loose).item_id != &"" else (node as Loose).material
	var at := (node.global_position * 100.0).round()
	return "%s %d %d %d" % [kind, at.x, at.y, at.z]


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
		if now != _built[id][1]:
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
		"player": Game.player.to_save(),
		"hunter": Game.hunter.to_save(),
		"director": Game.director.to_save(),
		"run": _main.to_save(),
	}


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
	return hash(_built.keys())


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
		get_tree().create_timer(0.5).timeout.connect(_survived)
	Game.from_save(SaveFile.field(data, "game", {}))      # first: everything else counts by its clock
	_building.from_save(SaveFile.field(data, "building", {}))
	for id: Variant in SaveFile.field(data, "gone", []):
		if _built.has(id) and _there(_built[id][0]):
			(_built[id][0] as Node).queue_free()
	var changed: Dictionary = SaveFile.field(data, "changed", {})
	for id: Variant in changed:
		if _built.has(id) and _there(_built[id][0]):
			_built[id][0].from_save(SaveFile.field(changed, id, {}))
	for entry: Variant in SaveFile.field(data, "made", []):
		if entry is Dictionary:
			_make(SaveFile.field(entry, "kind", ""), SaveFile.field(entry, "is", {}))
	Game.player.from_save(SaveFile.field(data, "player", {}))
	if data.get("plan") != _plan():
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
	if _building.nav_ready():
		var near := _building.snap_to_nav(p.global_position)
		if near.distance_to(p.global_position) > 0.4:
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
			if moved < least and spot.distance_to(you) >= AWAY:
				least = moved
				best = spot
	h.global_position = best + Vector3.UP * 0.05
	h.velocity = Vector3.ZERO
