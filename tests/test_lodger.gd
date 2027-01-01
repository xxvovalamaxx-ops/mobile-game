extends RefCounted
## Checks for the other one who lives here (src/hunter/lodger.gd, the extra `lodger`): it has its own day, and it comes for light, not for you.
## `--only=lodger --extras=lodger`, or called by run_tests.gd in a game started with the switch on.
## `--rooms`: only the walk through every room. `--alone=MINUTES`: nobody comes, and what it does all day is written down.

const DEN := Vector3(8.75, 0.05, 0.75)
const ENOUGH := 110.0

const HALL := Vector3(3.6, 0.05, 6.3)

var t: Node
var b: Lodger
var p: Player


func run(tests: Node) -> void:
	t = tests
	b = t.main.lodger
	p = t.player
	print("\n== somebody else lives here")
	t.check(b != null, "it is there when its switch is on")
	if b == null:
		return
	b.set_physics_process(true)
	Game.state = Game.State.PLAYING
	p.input_locked = false
	Game.director.set_physics_process(false)
	t.hunter.set_physics_process(false)
	t.hunter.global_position = Vector3(1.5, 3.5, 0.7)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--alone="):
			await _alone(a.trim_prefix("--alone=").to_float())
			return
	await _knows_the_house()
	if OS.get_cmdline_user_args().has("--day"):
		await _its_own_day()
		return
	if OS.get_cmdline_user_args().has("--rooms"):
		_settle()
		await _behind_a_door()
		return
	await _its_own_day()
	_settle()
	t.check(not b._open_hand.is_in_group(SaveGame.GROUP) and not b._lying.is_in_group(SaveGame.GROUP), "its hand goes into no save as a thing of its own")
	await _dark_and_noise()
	await _stirs()
	await _comes_and_is_put_off()
	await _asks_and_takes()
	await _back_again()
	await _keeps()
	await _shunned()
	await _upstairs()
	await _off_a_corner()
	await _behind_a_door()


## The same one every time, in the same place, and it neither wakes nor tires by itself: for the checks that need it so.
func _settle() -> void:
	b.enough_at = ENOUGH
	b.forgets = 0.45
	b.patience = 6.5
	b.sleeps = 1e9
	b.strolls = 1e9
	b.tired = 1.0
	b.dry = -1e6
	b.den = DEN
	b.den_yaw = PI
	b.waste = 0.0
	b.taken = 0
	b._unrest.clear()
	b._places = [{"at": DEN, "yaw": PI, "room": &"stairs", "walls": 3}]
	b.at_home()
	b._set_state(Hunter.State.DORMANT)


## Every life is another one. `--dice=N` gives the same one again.
func _throw() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--dice="):
			b._dice.seed = a.trim_prefix("--dice=").to_int()
			b.tired = b._dice.randf()
			b.dry = b._dice.randf()
	print("  life number %d" % b._dice.seed)


func _out_of_the_house() -> void:
	p.place(Game.building.spawn_pos, 0.0)
	p._set_flashlight(false, true)


func _knows_the_house() -> void:
	_out_of_the_house()
	_throw()
	await _until(func() -> bool: return b._knows_house, 3.0)
	var rooms := {}
	var blocked := 0
	for one in b._places:
		rooms[one.room] = true
		blocked += 0 if b._free(one.at, one.yaw) else 1
	t.check(b._places.size() >= 6 and rooms.size() >= 4 and blocked == 0, "it has found out by itself where one can sleep here", "%d places in %s" % [b._places.size(), ", ".join(rooms.keys())])
	t.check(b.state != Hunter.State.DORMANT or b.global_position.distance_to(b.den) < 0.3, "and begins the day where it is, not where we put it", "state %d at %s" % [b.state, b.global_position.snappedf(0.1)])


## Nobody is there. It gets up, drinks, looks about and lies down again. One who sleeps and tires faster, so that it fits into a test.
func _its_own_day() -> void:
	b.sleeps = 25.0
	b.strolls = 70.0
	b.dry = 0.9
	b.tired = 0.1
	b.at_home()
	b._set_state(Hunter.State.DORMANT)
	var seen := await _watch(3.5)
	t.check(seen.woke >= 1 and seen.drank >= 1 and seen.rooms.size() >= 2 and seen.slept >= 1, "with nobody there it gets up, drinks, goes about and lies down again",
		"up %d times, drank %d, lay down %d, in %s" % [seen.woke, seen.drank, seen.slept, ", ".join(seen.rooms.keys())])
	t.check(seen.still < 8.0, "and never hangs on the way", "%.1f s at most" % seen.still)
	# Driven out of its bed it does not go back to it.
	b.tired = 1.0
	b.waste = 0.0
	b._choose_den()
	b.at_home()
	b._unrest.clear()
	b._disturbed(3.0)
	var was: Vector3 = b.den
	var room := Game.graph.room_at(was + Vector3.UP * 0.4)
	b._choose_den()
	t.check(b.den.distance_to(was) > 1.0 and Game.graph.room_at(b.den + Vector3.UP * 0.4) != room, "disturbed where it slept, it looks for another place", "from %s to %s" % [room, Game.graph.room_at(b.den + Vector3.UP * 0.4)])


func _alone(minutes: float) -> void:
	_out_of_the_house()
	_throw()
	await _until(func() -> bool: return b._knows_house, 3.0)
	print("  this one: sleeps %.0f s, %.0f s on its feet, %.0f s of light, waits %.1f s" % [b.sleeps, b.strolls, b.enough_at, b.patience])
	var seen := await _watch(minutes, true)
	t.check(seen.still < 8.0, "it never hangs on the way", "%.1f s at most" % seen.still)
	print("  in %.0f minutes: up %d times, drank %d, lay down %d times in %d places, was in %s" % [minutes, seen.woke, seen.drank, seen.slept, seen.beds.size(), ", ".join(seen.rooms.keys())])


func _watch(minutes: float, tell: bool = false) -> Dictionary:
	var seen := {"woke": 0, "drank": 0, "slept": 0, "still": 0.0, "rooms": {}, "beds": {}}
	var was := int(b.state)
	var from := b.global_position
	var still := 0.0
	for i in int(minutes * 3600.0):
		await t.get_tree().physics_frame
		var at := Game.graph.room_at(b.global_position + Vector3.UP * 0.4)
		if b.state != was:
			var told := ""
			match int(b.state):
				Hunter.State.DORMANT:
					seen.slept += 1
					seen.beds[b.den.snappedf(0.1)] = true
					told = "lies down in %s" % at
				Hunter.State.LISTEN:
					seen.woke += 1
					told = "gets up"
				Hunter.State.WANDER:
					told = ["goes to bed", "goes for water", "goes to look", ""][b.about]
				Hunter.State.SEARCH:
					if b.about == Lodger.DRINK:
						seen.drank += 1
					told = ["", "drinks in %s", "feels over the floor in %s", ""][b.about]
					if told.contains("%"):
						told = told % at
			if tell and told != "":
				print("  %2d:%02d  %s" % [i / 3600, i / 60 % 60, told])
			was = b.state
		if b.state != Hunter.State.DORMANT:
			seen.rooms[at] = true
		if b.state == Hunter.State.WANDER and b._door == null and b.global_position.distance_to(from) < 0.25:
			still += 1.0 / 60.0
			if absf(still - 4.0) < 0.009:
				print("  stands at %s in %s, wants to %s in %s, next %s, door %s, against %s" % [b.global_position.snappedf(0.01), at, b._dest.snappedf(0.01), Game.graph.room_at(b._dest + Vector3.UP * 0.4), str(b._path[b._path_i]) if b._path_i < b._path.size() else "-", b._door, _against()])
			seen.still = maxf(seen.still, still)
		else:
			still = 0.0
			from = b.global_position
	return seen


func _against() -> String:
	var hit := b.get_last_slide_collision()
	var what := hit.get_collider() as Node if hit != null else null
	return "nothing" if what == null else "%s at %s (%s)" % [what.name, hit.get_position().snappedf(0.01), what.get_path()]


func _pass(seconds: float) -> void:
	for i in int(seconds * 60.0):
		await t.get_tree().physics_frame


func _until(ready: Callable, most: float) -> float:
	var left := int(most * 60.0)
	while left > 0 and not ready.call():
		left -= 1
		await t.get_tree().physics_frame
	return most - left / 60.0 if left > 0 else INF


func _dark_and_noise() -> void:
	p.place(HALL, 0.0)
	p._set_flashlight(false, true)
	NoiseBus.emit_noise(Vector3(8.0, 1.0, 5.5), 85.0, &"glass", p, true)
	await _pass(3.0)
	t.check(b.state == Hunter.State.DORMANT and b.waste == 0.0, "a bang beside it does not wake it", "state %d" % b.state)
	p._set_flashlight(true, true)
	await _pass(20.0)
	var far := b.waste
	t.check(b.state == Hunter.State.DORMANT and far > 0.5 and far < 14.0, "light two rooms away bothers it a little", "%.1f of 20 s" % far)
	p._set_flashlight(false, true)
	await _pass(5.0)
	t.check(absf(far - b.waste - 2.25) < 0.4, "and is forgotten slowly in the dark", "%.1f" % b.waste)
	b.waste = 0.0
	p.place(Vector3(8.9, 0.05, 4.2), PI)
	p._set_flashlight(true, true)
	await _pass(10.0)
	t.check(b.waste > far * 0.5 * 1.5, "close by it bothers it much more", "%.1f of 10 s" % b.waste)
	p._set_flashlight(false, true)
	p.place(HALL, 0.0)


func _stirs() -> void:
	t.heard.clear()
	p.place(Vector3(8.9, 0.05, 4.2), PI)
	b.waste = b.enough() * 0.5
	p._set_flashlight(true, true)
	await _until(func() -> bool: return b.state != Hunter.State.DORMANT, 80.0)
	var moved: int = t.heard.filter(func(ev: Dictionary) -> bool: return ev.kind == &"lodger_step").size()
	t.check(moved == 2, "before it gets up it is heard to stir, twice", "%d times" % moved)
	p._set_flashlight(false, true)
	b.waste = 0.0
	await _until(func() -> bool: return b.state == Hunter.State.DORMANT, 40.0)


func _comes_and_is_put_off() -> void:
	b.waste = ENOUGH - 1.0
	p._set_flashlight(true, true)
	var up := await _until(func() -> bool: return b.state == Hunter.State.INVESTIGATE, 6.0)
	t.check(up < 7.0, "light that burnt too long gets it up", "%.1f s" % up)
	var there := await _until(func() -> bool: return b.state == Hunter.State.CATCHING, 25.0)
	t.check(there < 20.0, "it comes to where the light burns and stands before it", "%.1f s, %.1f m off" % [there, b._away()])
	t.check(not p.torch_gone and Game.catches == 0, "it does not grab")
	await _pass(1.5)
	t.check(b._open_hand.collision_layer != 0 and b._open_hand.global_position.distance_to(p.head_position()) < 2.0, "its open hand is within reach",
		"%.2f m" % b._open_hand.global_position.distance_to(p.head_position()))
	p._set_flashlight(false, true)
	await _pass(1.5)
	t.check(b.state == Hunter.State.SEARCH, "put the light out and it no longer knows where you are", "state %d" % b.state)
	var near := INF
	for i in 60 * 17:
		await t.get_tree().physics_frame
		near = minf(near, Vector2(b.global_position.x - p.global_position.x, b.global_position.z - p.global_position.z).length())
	t.check(not p.torch_gone and Game.catches == 0, "it feels its way past and takes nothing")
	t.check(near > 0.45, "and never walks through you", "%.2f m at the nearest" % near)
	var home := await _until(func() -> bool: return b.state == Hunter.State.DORMANT, 40.0)
	t.check(home < 40.0 and b.global_position.distance_to(DEN) < 0.6, "and goes home to lie down", "%.1f s, %.2f m from its place" % [home, b.global_position.distance_to(DEN)])


func _asks_and_takes() -> void:
	b.waste = b.enough()
	p._set_flashlight(true, true)
	await _until(func() -> bool: return b.state == Hunter.State.CATCHING, 25.0)
	var waits := await _until(func() -> bool: return p.torch_gone, 15.0)
	t.check(waits > 5.0 and waits < 9.0, "it waits, and what you do not give it takes", "%.1f s" % waits)
	t.check(b.taken == 1 and b.has_it and not p.flashlight_on and not p._held.visible, "the torch is in its hand, not in yours")
	p.toggle_flashlight()
	t.check(not p.flashlight_on, "the switch does nothing without a torch")
	t.check(p.torch_ray().is_empty() and b._lamp.visible, "it still burns where it is carried")
	await _pass(1.0)
	t.check(b._lamp.global_position.distance_to(b._palm()) < 0.12, "and it goes with the hand", "%.2f m" % b._lamp.global_position.distance_to(b._palm()))
	var home := await _until(func() -> bool: return b.state == Hunter.State.DORMANT, 40.0)
	await _pass(2.5)
	t.check(home < 40.0 and b._lamp.global_position.distance_to(b.laid()) < 0.05, "it lies down with it between its hands", "%.1f s" % home)


func _back_again() -> void:
	p.place(Vector3(8.75, 0.05, 3.5), 0.0)
	p._pitch = -0.75
	p._head.rotation.x = p._pitch
	await _pass(0.5)
	var hit := p.pick(p._screen_center(), 30.0)
	t.check(hit.get("node") == b._lying, "the torch can be reached over its hands", str(hit.get("node")))
	if hit.get("node") != b._lying:
		return
	p._collect(b._lying)
	t.check(not p.torch_gone and p._held.visible and not b.has_it and not b._lamp.visible, "and taken back")
	t.check(b.state == Hunter.State.DORMANT, "it sleeps on")
	t.check(b.enough() < ENOUGH, "but it has less patience than before", "%.0f s" % b.enough())
	p._set_flashlight(true, true)
	var up := await _until(func() -> bool: return b.state != Hunter.State.DORMANT, 12.0)
	t.check(up < 6.0, "lit in its face, it wakes at once", "%.1f s" % up)
	# Given, it goes without a fight.
	var there := await _until(func() -> bool: return b.state == Hunter.State.CATCHING and b.state_time > 0.8, 25.0)
	var was := p.global_position
	p._collect(b._open_hand)
	await _pass(0.6)
	t.check(there < 25.0 and b.has_it and b.taken == 1 and p.global_position.distance_to(was) < 0.1, "put into its hand it is taken quietly", "%.1f s, moved %.2f m" % [there, p.global_position.distance_to(was)])


func _keeps() -> void:
	await _until(func() -> bool: return b.state == Hunter.State.DORMANT, 40.0)
	# Through the real file: it takes plain data only, and one value it does not know costs the whole run.
	var file := "user://lodger_%d.save" % OS.get_process_id()
	t.check(SaveFile.write({"lodger": b.to_save()}, file) == OK, "the save takes everything about it")
	var d: Dictionary = SaveFile.read(file).get("lodger", {})
	SaveFile.erase(file)
	b._lose()
	b.at_home()
	b.taken = 0
	b.from_save(d)
	await _pass(0.3)
	t.check(b.has_it and p.torch_gone and b.taken == 1 and b._lamp.visible and b.state == Hunter.State.DORMANT, "a run taken up again still has the torch with it")
	b._lose()


## The other one keeps out of its way.
func _shunned() -> void:
	var child: Hunter = t.hunter
	b.waste = 0.0
	b._set_state(Hunter.State.WANDER)
	b.global_position = Vector3(8.0, 0.05, 6.4)
	b._go(DEN)
	child.global_position = Vector3(11.0, 0.05, 6.4)
	child._set_state(Hunter.State.HUNT)
	b._shy = 0.0
	await _pass(0.3)
	t.check(child.state == Hunter.State.WANDER, "whatever else hunts here gives it room", "state %d" % child.state)


func _upstairs() -> void:
	b.at_home()
	b._set_state(Hunter.State.DORMANT)
	b.waste = b.enough()
	b.asked = 0.0
	t.hunter.global_position = Vector3(12.5, 0.05, 6.4)
	t.hunter._set_state(Hunter.State.DORMANT)
	p.place(Vector3(3.6, 3.45, 6.3), 0.0)
	await _pass(0.5)
	p._set_flashlight(true, true)
	var there := await _until(func() -> bool: return b.state == Hunter.State.CATCHING or p.torch_gone, 60.0)
	t.check(there < 60.0 and absf(b.global_position.y - p.global_position.y) < 0.5, "it comes up the stairs for it", "%.1f s, it stands at %s, you at %s" % [there, b.global_position.snappedf(0.1), p.global_position.snappedf(0.1)])
	p._set_flashlight(false, true)
	var home := await _until(func() -> bool: return b.state == Hunter.State.DORMANT, 90.0)
	t.check(home < 90.0, "and finds its way down again", "%.1f s, at %s" % [home, b.global_position.snappedf(0.1)])


## The corner of a wall, and it starts from standing still: no creature may hang there.
func _off_a_corner() -> void:
	b.at_home()
	b._lose()
	b.waste = 0.0
	p.place(Vector3(3.6, 3.45, 6.3), 0.0)
	var from := Vector3(3.36, 3.22, 4.32)
	b.global_position = from
	b.velocity = Vector3.ZERO
	b._set_state(Hunter.State.WANDER)
	b._go(DEN)
	await _pass(5.0)
	t.check(b.global_position.distance_to(from) > 1.5, "the corner of a wall does not hold it", "%.1f m on" % b.global_position.distance_to(from))


## Every room of the house, all doors shut and the light on: it gets there.
func _behind_a_door() -> void:
	var slow := 0.0
	var missed: PackedStringArray = []
	for id: StringName in Game.graph.rooms:
		var room: RoomGraph.Room = Game.graph.rooms[id]
		var at: Vector3 = room.wander_points[0] if not room.wander_points.is_empty() else Vector3.INF
		if at == Vector3.INF or not Game.graph.is_inside(at + Vector3.UP * 0.1):
			continue
		for d: Draggable in Game.building.doors.values():
			d.value = 0.0
		b.at_home()
		b._set_state(Hunter.State.DORMANT)
		b.waste = b.enough()
		b.asked = 0.0
		p.torch_gone = false
		p.place(at + Vector3.UP * 0.05, 0.0)
		await _pass(0.2)
		p._set_flashlight(true, true)
		var there := await _until(func() -> bool: return b.state == Hunter.State.CATCHING or p.torch_gone, 60.0)
		if there >= 60.0:
			missed.append("%s: it is at %s, state %d, light at %s" % [id, b.global_position.snappedf(0.1), b.state, at.snappedf(0.1)])
		slow = maxf(slow, minf(there, 60.0))
		b._lose()
		p._set_flashlight(false, true)
	t.check(missed.is_empty(), "there is no room it does not come to", "%.0f s to the farthest %s" % [slow, "; ".join(missed)])
	b.at_home()
	b._set_state(Hunter.State.DORMANT)
	b.waste = 0.0
