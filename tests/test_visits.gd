extends RefCounted
## Checks for the extra "Later visits" (src/visits): the first visit is always the same, any other has a few
## things changed, and it can always be played to the end. Called by run_tests.gd (`t`) after everything
## else, in games of its own; alone with `-- --skip-intro --only=visits`.

const HALL_SIDE := Vector3(11.55, 0.05, 6.6)

var t: Node
var b: Building
var p: Player
var saves: RefCounted


func run(tests: Node) -> void:
	t = tests
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	saves._wipe()
	await start(0)
	t.hunter.set_physics_process(false)
	t.deafen(true)
	Game.director.set_physics_process(false)
	Game.state = Game.State.PLAYING
	p.input_locked = false
	await _changed()
	await _again()
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	Visits.forced = -1
	Extras.forced = ""


## A new game that is this visit.
func start(visit: int) -> void:
	Visits.forced = visit
	var on: PackedStringArray = ["visits"]
	for extra: Dictionary in Extras.LIST:
		if extra.id != &"visits" and Extras.on(extra.id):
			on.append(String(extra.id))
	Extras.forced = ",".join(on)
	await saves._start()
	b = t.b
	p = t.player
	while not b.nav_ready():
		await t.frames(1)
	await t.frames(30)


func _changed() -> void:
	print("\n== visits: the second one")
	for d: Draggable in b.doors.values():
		d.force_closed()
	# The sections before this one took the keys. A visit starts with them on the desk.
	if Changes.key_of(b) == null:
		b._item(&"keys", Vector3(6.35, 1.04, 9.78), 0.6)
	await t.frames(3)
	var spots := {}
	var doors := {}
	var unreachable: Array[int] = []
	var shut_in: Array[int] = []
	var floating: Array[int] = []
	var swapped := 0
	var all := Changes.slots(b).size()
	var first: Array[StringName] = []
	for s in Changes.slots(b):
		first.append(s.item_id)
	for run_seed in range(1, 51):
		var plan := Changes.plan(b, run_seed)
		Changes.apply(b, plan)
		await t.frames(1)
		spots[plan.key] = true
		doors[plan.door] = true
		var now := Changes.slots(b)
		for i in now.size():
			if now[i].item_id != first[i]:
				swapped += 1
		if not _held_up(Changes.key_of(b)):
			floating.append(run_seed)
		if not _can_take(Changes.key_of(b)):
			unreachable.append(run_seed)
		if not _can_leave(Changes.key_of(b).global_position):
			shut_in.append(run_seed)
		Changes.apply(b, plan, true)
	await t.frames(2)
	t.check(unreachable.is_empty(), "50 visits: the key can always be reached and taken", str(unreachable))
	t.check(floating.is_empty(), "and lies on something, wherever it is", str(floating))
	t.check(shut_in.is_empty(), "50 visits: the way out is always open", str(shut_in))
	t.check(spots.size() == Changes.KEY_SPOTS.size() and doors.size() == Changes.STICKS.size(), "every place and every door gets its turn", "%s %s" % [spots.keys(), doors.keys()])
	var share := float(swapped) / (50.0 * all)
	t.check(share > 0.3 and share < 0.45, "about four in ten things are somewhere else", "%.0f%% of %d" % [share * 100.0, all])
	var same := true
	var again := Changes.slots(b)
	for i in again.size():
		same = same and again[i].item_id == first[i]
	t.check(same and str(Changes.plan(b, 9)) == str(Changes.plan(b, 9)), "a seed always gives the same visit, and it can be undone")

	# The door that has rusted in: nobody is locked out by it, but it is heard.
	var plan := {"key": 0, "swaps": [], "door": &"kitchen"}
	Changes.apply(b, plan)
	var d: Draggable = b.doors[&"kitchen"]
	p.place(HALL_SIDE, PI)
	await t.frames(3)
	t.heard.clear()
	d.begin_grab(d.handle_world(), false)
	for i in 200:
		d.request(-0.008)
		await t.frames(1)
	d.end_grab()
	t.check(absf(d.value) > 0.5 and t.loudest_heard(&"pop") > 8.0, "the stuck door gives to a steady pull", "%.2f rad, %.0f loud" % [d.value, t.loudest_heard(&"pop")])
	Changes.apply(b, plan, true)


func _held_up(k: Pickup) -> bool:
	var q := PhysicsRayQueryParameters3D.create(k.global_position + Vector3.UP * 0.05, k.global_position + Vector3.DOWN * 0.03, 1 | (1 << 6) | Loose.BIG)
	return not b.get_world_3d().direct_space_state.intersect_ray(q).is_empty()


## Walk there, stand or crouch, and see it within arm's reach.
func _can_take(k: Pickup) -> bool:
	if k == null:
		return false
	var path := b.find_path(Vector3(4.5, 0.05, 13.4), k.global_position)
	if not _open_way(path):
		return false
	var stand := path[path.size() - 1]
	for high: float in [Player.EYE_STAND, Player.EYE_CROUCH]:
		var eye := stand + Vector3.UP * high
		var to := k.global_position + Vector3.UP * 0.05
		if eye.distance_to(to) > Player.REACH:
			continue
		var q := PhysicsRayQueryParameters3D.create(eye, eye + (to - eye) * 1.1, Player.INTERACT_MASK)
		var hit := b.get_world_3d().direct_space_state.intersect_ray(q)
		if not hit.is_empty() and hit.collider == k:
			return true
	return false


func _can_leave(keys: Vector3) -> bool:
	# From where you stand to take them.
	var there := b.find_path(Vector3(4.5, 0.05, 13.4), keys)
	var path := b.find_path(there[there.size() - 1], Vector3(4.5, 0.05, 13.4))
	return _open_way(path) and path[path.size() - 1].z > 13.0 and not b.entry_door.locked and b.entry_door._free


## No locked door on it.
func _open_way(path: PackedVector3Array) -> bool:
	for d: Draggable in b.doors.values():
		if not d.locked or d.portal == null:
			continue
		for i in range(1, path.size()):
			var at := Geometry3D.get_closest_point_to_segment(d.portal.pos, path[i - 1], path[i])
			if Vector2(at.x - d.portal.pos.x, at.z - d.portal.pos.z).length() < 0.4 and absf(at.y - d.portal.pos.y) < 1.4:
				return false
	return path.size() >= 2


func _again() -> void:
	print("\n== visits: starting over")
	var visit := 1
	for i in range(1, 40):
		var rng := RandomNumberGenerator.new()
		rng.seed = hash(i)
		if rng.randi() % Changes.KEY_SPOTS.size() == 2:
			visit = i
			break
	saves.saver.forget()      # "Start over"
	await start(visit)
	var k := Changes.key_of(b)
	t.check(k.global_position.y > Building.UP, "started over, the keys lie somewhere else", str(k.global_position))
	var stuck := 0
	for d: Draggable in b.doors.values():
		stuck += 0 if d._free else 1
	t.check(stuck == 1, "one door has rusted in", str(stuck))
	t.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	await t.sim(3.0)
	t.check(t.awake().is_empty(), "and the building is at rest", ", ".join(t.awake()))
	Game.state = Game.State.PLAYING
	saves.saver.save(true)
	var lay := k.global_position
	await start(visit + 1)      # what a new run would get: the kept one brings its own
	t.check(int(b.seeds.visit) == visit and Changes.key_of(b).global_position.is_equal_approx(lay), "a run taken up again is still the same visit", "visit %d" % b.seeds.visit)
