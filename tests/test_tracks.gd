extends RefCounted
## Checks for the extra `tracks` (src/world/tracks.gd, src/hunter/nose.gd): what the floors remember of feet, and the
## nose that reads it. Everything is walked: the player with the thumbstick, the creature with its own legs, deaf, so
## that nothing but its nose can bring it anywhere. In games of its own; alone with `-- --skip-intro --only=tracks`,
## and with `--rounds=40` more often than the ten times it takes here (`--first=100`: forty other walks).

const Nose := preload("res://src/hunter/nose.gd")

## Out of the exam room, along the corridor, round the lobby and in behind something. Dry all the way.
const ROUND := [Vector3(4.6, 0, 1.1), Vector3(3.1, 0, 2.7), Vector3(4.05, 0, 4.6), Vector3(3.3, 0, 6.3), Vector3(4.05, 0, 8.0), Vector3(5.6, 0, 9.0), Vector3(7.3, 0, 11.4)]
## And one that goes through the puddle under the fallen roof, into the nook behind it.
const THROUGH := [Vector3(3.1, 0, 2.7), Vector3(4.05, 0, 4.6), Vector3(3.3, 0, 6.3), Vector3(5.6, 0, 6.3), Vector3(7.85, 0, 6.3), Vector3(9.05, 0, 5.4), Vector3(9.0, 0, 2.3), Vector3(8.8, 0, 0.8)]
const FAR_OFF := Vector3(4.5, 0.05, 20.0)

var t: Node
var b: Building
var p: Player
var h: Hunter
var tr: Tracks
var nose: Nose
var saves: RefCounted
var rounds := 10
var first := 0


func run(tests: Node) -> void:
	t = tests
	var was_forced := Extras.forced
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--rounds="):
			rounds = a.trim_prefix("--rounds=").to_int()
		elif a.begins_with("--first="):
			first = a.trim_prefix("--first=").to_int()
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	saves._wipe()
	print("\n== tracks: the switch")
	await start(false)
	t.check(Extras.wanted(&"tracks") or Game.extras.has("tracks"), "it is on until somebody switches it off")
	t.check(b.water.tracks == null and h.nose == null and b.get_node_or_null(^"Tracks") == null and not b.to_save().has("tracks"), "with the switch off there is no map, no nose, and nothing of it in a saved run")
	await start(true)
	t.check(tr != null and nose != null and is_zero_approx(HunterGenes.light_hunter().smell), "with it on the floors have one and the child has the other; the nurse goes by light")
	await _feet()
	await _up_the_stairs()
	await _dry()
	await _wet()
	await _no_cheating()
	await _other_things_first()
	await _air()
	await _kept()
	_stick(0.0)
	Game.touch_ui = false
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	Extras.forced = was_forced


## A new game with the switch on or off, and whatever else this whole run has on.
func start(with: bool) -> void:
	var on: PackedStringArray = ["tracks"] if with else ["-"]
	for extra: Dictionary in Extras.LIST:
		if extra.id != &"tracks" and Extras.on(extra.id):
			on.append(String(extra.id))
	Extras.forced = ",".join(on)
	await saves._start()
	b = t.b
	p = t.player
	h = t.hunter
	tr = b.water.tracks as Tracks
	nose = h.nose as Nose
	while not b.nav_ready():
		await t.frames(1)
	await t.frames(30)
	Game.state = Game.State.PLAYING
	Game.touch_ui = true
	p.input_locked = false
	t.deafen(true)
	h.set_physics_process(false)
	Game.director.set_physics_process(false)
	Game.director.breather = 0.0


# ---------------------------------------------------------------- how they get about

func _stick(push: float) -> void:
	t.main.hud._stick_vec = Vector2(0.0, -push)


## You, by the thumbstick, from one place to the next. 0.6 is a walk that is not heard far.
func walk(way: Array, push := 0.75) -> void:
	p.input_locked = false
	p.place((way[0] as Vector3) + Vector3.UP * 0.05, 0.0)
	for i in range(1, way.size()):
		var path := b.find_path(p.global_position, way[i])
		for k in range(1, path.size()):
			var guard := 0
			while guard < 60 * 8:
				var to := path[k] - p.global_position
				if Vector2(to.x, to.z).length() < 0.25:
					break
				p.rotation.y = atan2(-to.x, -to.z)
				_stick(push)
				await t.frames(1)
				guard += 1
	_stick(0.0)
	await t.frames(12)
	p.input_locked = true      # hidden, and out of its reach: what is asked is whether it comes


## So long ago. What the creature remembers gets as much older as what lies on the floor.
func wait(seconds: float) -> void:
	Game._clock += seconds


func clean_floors() -> void:
	tr.clear()
	tr._next = [0, 0]
	tr._wet = [0.0, 0.0]
	tr._pale = [0.0, 0.0]
	b.water._wet_feet = {Water.BOOT: 0.0, Water.BARE: 0.0}
	for d: Draggable in b.doors.values():
		d.force_closed()


## It has just come round the corner, thinking of something else, and is on its way to somewhere.
func let_go(at: Vector3, to: Vector3) -> void:
	h.global_position = at + Vector3.UP * 0.05
	h.velocity = Vector3.ZERO
	h.drowsy = 0.0
	h.staged_until = 0.0
	h.enraged = 0.0
	h.suspicion.clear()
	h.last_heard_time = -100.0
	h._recent.clear()
	h.nose = Nose.new(h)
	nose = h.nose
	Game.director.breather = 0.0
	h._set_state(Hunter.State.WANDER)
	h._idle_time = 0.0
	h._go(to)
	h.rotation.y = atan2(at.x - to.x, at.z - to.z)
	h.set_physics_process(true)


## No two walks put the feet in the same places: the same way, begun a part of a step further on.
func begun(way: Array, n: int) -> Array:
	var out := way.duplicate()
	out[0] = (way[0] as Vector3).move_toward(way[1], fposmod(n * 0.618, 1.0) * 0.8)
	return out


## And it does not always cross the corridor in the same line either.
func let_go_by(n: int) -> void:
	var aside := (fposmod(n * 0.382 + 0.5, 1.0) - 0.5) * 0.8
	let_go(Vector3(1.2, 0, 6.9 + aside), Vector3(6.3, 0, 7.3 + aside * 0.5))


## Straight over the best print there is of you in the corridor: what is asked is not whether it finds the line.
func let_go_across() -> void:
	var best := -1
	for i in tr.near(Vector3(3.6, 0, 6.3), 1.4, Tracks.YOU, 0.0):
		if best < 0 or tr.scent(i) > tr.scent(best):
			best = i
	var z := tr.place(best).z if best >= 0 else 6.9
	let_go(Vector3(1.2, 0, z), Vector3(6.3, 0, z))


## Until it is within arm's reach of `at` or has had enough. How near it came, and how long it took.
func follow(at: Vector3, longest := 90.0) -> Dictionary:
	var nearest := INF
	var seen := {}
	var time := 0.0
	while time < longest:
		await t.frames(1)
		time += 1.0 / 60.0
		seen[nose.mode] = float(seen.get(nose.mode, 0.0)) + 1.0 / 60.0
		var away := h.global_position - at
		nearest = minf(nearest, away.length())
		if nearest < 1.5 or nose.lost > 0:
			break
	h.set_physics_process(false)
	return {"near": nearest, "time": time, "seen": seen}


# ---------------------------------------------------------------- checks

func _feet() -> void:
	print("\n== tracks: feet")
	clean_floors()
	await walk([Vector3(4.6, 0, 1.1), Vector3(3.1, 0, 2.7), Vector3(4.05, 0, 4.6), Vector3(3.4, 0, 6.3)])
	var mine := tr.near(Vector3(3.5, 0, 3.0), 6.0, Tracks.YOU, 0.0)
	var sides := {}
	var apart := 0.0
	for i in range(1, tr.steps):
		apart = maxf(apart, tr.place(i).distance_to(tr.place(i - 1)))
		sides[signf(tr._data[i].a) != signf(tr._data[i - 1].a)] = true
	t.check(tr.steps >= 7 and mine.size() == tr.steps and tr.near(Vector3(3.5, 0, 3.0), 6.0, Tracks.IT, 0.0).is_empty(), "every step you take on a dry floor is on the map, and is yours", "%d steps, %d on it" % [tr.steps, mine.size()])
	t.check(sides.keys() == [true] and apart < 1.2, "left and right in turn, a stride apart", "%.2f m at most" % apart)
	t.check(tr._marks.visible_instance_count > 0 and is_equal_approx(tr._mat.get_shader_parameter(&"lasts"), Tracks.LASTS), "you see the same prints, and they fade by the same number as they lose their smell")
	var best := 0
	for i in tr.steps:
		best = i if tr.scent(i) > tr.scent(best) else best
	var fresh := tr.scent(best)
	wait(Tracks.LASTS)
	t.check(fresh > 0.5 and absf(tr.scent(best) / fresh - exp(-1.0)) < 0.02 and tr.near(Vector3(3.5, 0, 3.0), 6.0, Tracks.YOU, 0.42).is_empty(), "two minutes on hardly any smell is left", "%.2f, then %.2f" % [fresh, tr.scent(best)])
	var thin := 0
	var thick := 0
	for x in 40:
		for z in 40:
			var lies := tr.dust_at(Vector3(x * 0.4, 0.0, z * 0.35 - 0.8))
			thin += 1 if lies < lerpf(Tracks.THIN, 1.0, 0.4) else 0
			thick += 1 if lies > 0.9 else 0
	t.check(thin > 160 and thin < 480 and thick > 800, "the dust does not lie evenly: here and there a line has a hole in it", "%d%% thin, %d%% thick" % [thin / 16, thick / 16])
	# Creeping treads lighter.
	clean_floors()
	await walk([Vector3(4.6, 0, 1.1), Vector3(3.1, 0, 2.7), Vector3(4.05, 0, 4.6), Vector3(3.4, 0, 6.3)], 0.3)
	var light := 0.0
	for i in KEEPS_FIRST:
		light += tr._took[i] / KEEPS_FIRST
	clean_floors()
	await walk([Vector3(4.6, 0, 1.1), Vector3(3.1, 0, 2.7), Vector3(4.05, 0, 4.6), Vector3(3.4, 0, 6.3)], 1.0)
	var heavy := 0.0
	for i in KEEPS_FIRST:
		heavy += tr._took[i] / KEEPS_FIRST
	t.check(light < heavy - 0.05 and light > 0.3, "whoever goes slowly treads lighter", "%.2f against %.2f" % [light, heavy])
	# Its own.
	clean_floors()
	let_go(Vector3(1.6, 0, 7.0), Vector3(5.8, 0, 7.2))
	await t.sim(5.0)
	h.set_physics_process(false)
	t.check(tr.near(Vector3(3.5, 0, 7.0), 3.0, Tracks.IT, 0.0).size() >= 3 and nose.picked == 0, "it leaves tracks as well, and its own mean nothing to it", "%d of them" % tr.near(Vector3(3.5, 0, 7.0), 3.0, Tracks.IT, 0.0).size())

const KEEPS_FIRST := 6


func _up_the_stairs() -> void:
	clean_floors()
	var was := tr.steps
	await walk([Vector3(7.0, 0, 5.4), Vector3(7.0, Building.UP, -0.2), Vector3(8.8, Building.UP, -0.3)])
	var heights := {}
	for i in tr._took.size():
		if tr._took[i] > 0.0:
			heights[snappedf(tr.place(i).y, 0.01)] = true
	t.check(p.global_position.y > 3.0 and heights.size() >= 5 and heights.has(3.2) and heights.has(0.0), "they go on up the stairs, a tread at a time", "%d steps at %s" % [tr.steps - was, heights.keys()])


## The first test of the chapter: you walk a round and hide, and it comes along your line.
func _dry() -> void:
	print("\n== tracks: it comes along your line")
	var pool: PackedVector4Array = b.water._puddles[&"corridor"]
	var arrived := 0
	var without := 0
	var turned := 0
	var again := 0
	var times: Array[String] = []
	for n in range(first, first + rounds):
		clean_floors()
		if n % 2 == 1:
			b.water._puddles[&"corridor"] = PackedVector4Array()      # the same way as with wet feet, in a dry year
		await walk(begun(ROUND if n % 2 == 0 else THROUGH, n))
		b.water._puddles[&"corridor"] = pool
		wait(8.0 + 4.0 * (n % 10))
		let_go_by(n)
		var came := await follow(p.global_position)
		arrived += 1 if came.near < 1.5 else 0
		turned += nose.turned
		again += nose.found
		times.append("%.0f s" % came.time if came.near < 1.5 else "%.1f m off" % came.near)
		# And the same walk of its own, with a cold.
		if n < first + 4:
			let_go_by(n)
			h.nose = null
			var blind := await follow(p.global_position, 45.0)
			without += 1 if blind.near < 1.5 else 0
	t.check(arrived >= rounds * 0.8, "you walk a round and hide: it arrives by the trail in at least 8 of 10", "%d of %d (%s)" % [arrived, rounds, ", ".join(times)])
	t.check(without <= 1, "which it does not without a nose", "%d of 4" % without)
	t.check(turned >= 1 and turned < rounds * 1.5, "now and then it goes the wrong way first, and turns round", "%d times" % turned)
	t.check(again >= 1, "it loses the line on the way and finds it again", "%d times" % again)


func _wet() -> void:
	print("\n== tracks: water breaks it")
	var lost := 0
	var ends: Array[String] = []
	var plain := true
	for n in range(first, first + rounds):
		clean_floors()
		var wet_before: int = b.water.prints
		await walk(begun(THROUGH, n))
		plain = plain and b.water.prints - wet_before >= 6
		wait(8.0 + 4.0 * (n % 10))
		let_go_by(n)
		var came := await follow(p.global_position)
		lost += 1 if nose.lost > 0 and nose.picked > 0 and came.near > 2.0 else 0
		ends.append("%.1f" % h.global_position.x)
	t.check(lost >= rounds * 0.8, "you went through the water: it loses you in at least 8 of 10", "%d of %d (left at x = %s)" % [lost, rounds, ", ".join(ends)])
	t.check(plain, "and the wet prints that lead on from it are plain to see")


## It reads what is there and nothing else.
func _no_cheating() -> void:
	print("\n== tracks: it cannot know more than there is to see")
	clean_floors()
	await walk(ROUND)
	var end := p.global_position
	p.place(Vector3(3.0, 0.05, 1.5), 0.0)      # taken out of the end of the line, and put down where it began
	wait(15.0)
	let_go_across()
	var came := await follow(end)
	t.check(came.near < 1.5, "it goes where the prints go, not where you are", "%.1f m from the end of them, %.1f m from you" % [came.near, h.global_position.distance_to(p.global_position)])
	clean_floors()
	await walk(ROUND)
	wait(240.0)
	let_go_across()
	await t.sim(8.0)
	h.set_physics_process(false)
	t.check(nose.picked == 0 and tr.scent(maxi(tr._next[0] - 1, 0)) < 0.2, "four minutes old, it walks across them")


## Ears before nose; and the director's mercy before both.
func _other_things_first() -> void:
	print("\n== tracks: what comes before them")
	clean_floors()
	await walk(ROUND)
	let_go_across()
	Game.director.breather = 20.0
	await t.sim(8.0)
	t.check(nose.picked == 0, "while it is held back it leaves your line alone")
	let_go_across()
	var guard := 0
	while nose.mode != Nose.FOLLOW and guard < 60 * 20:
		await t.frames(1)
		guard += 1
	t.check(nose.mode == Nose.FOLLOW and h.state == Hunter.State.SEARCH, "on the line it is searching, for all the others who ask", "%d %d" % [nose.mode, h.state])
	await t.sim(0.8)
	var down := 0.0
	var head := h.global_position.y + 1.9
	for i in 90:
		await t.frames(1)
		head = minf(head, h.to_global(h._body.joint("head")).y)
	down = head - h.global_position.y
	t.check(down < 1.15, "you see it: its head is down at the floor", "%.2f m" % down)
	h._notice(Vector3(3.0, 0, 2.0), Vector3(3.0, 0, 2.0), 60.0, 8.0)
	await t.frames(3)
	t.check(h.state == Hunter.State.HUNT, "a sound, and it lets go of the line and runs", str(h.state))
	h.set_physics_process(false)


## A gust comes in where the glass is gone. Stand in its way, and next door it knows.
func _air() -> void:
	print("\n== tracks: the draught")
	clean_floors()
	var door: Draggable = b.doors[&"kitchen"]
	door.value = -1.4 if door.max_value <= 0.0 else 1.4
	door._apply()
	await t.frames(5)
	t.check(door.portal.open > 0.5, "the kitchen door stands open", "%.2f" % door.portal.open)
	p.place(Vector3(14.4, 0.05, 9.2), 0.0)
	await _gust()
	t.check(tr.air.is_empty(), "out of the way of it, nothing of you goes anywhere")
	p.place(Vector3(11.45, 0.05, 10.6), 0.0)
	await _gust()
	t.check(tr.air.size() >= 1 and tr.air.all(func(puff: Dictionary) -> bool: return b.graph.room_at(puff.at + Vector3.UP * 0.5) == &"corridor"), "between the window and the door, your smell is in the corridor before you", str(tr.air.size()))
	let_go(Vector3(14.6, 0, 6.0), Vector3(9.6, 0, 6.4))
	var in_there := false
	var guard := 0
	while guard < 60 * 40 and not in_there:
		await t.frames(1)
		guard += 1
		in_there = b.graph.room_at(h.global_position + Vector3.UP * 0.5) == &"kitchen"
	h.set_physics_process(false)
	t.check(nose.winds == 1 and in_there, "it lifts its head, turns into the wind and comes through that door", "%d, %s" % [nose.winds, h.global_position])
	door.force_closed()
	tr.air.clear()
	tr._blown.clear()
	p.place(Vector3(11.45, 0.05, 10.6), 0.0)
	await t.frames(5)
	await _gust()
	t.check(tr.air.is_empty(), "a shut door keeps it in")


func _gust() -> void:
	b.gust = 1.0
	await t.sim(0.8)
	b.gust = 0.0


func _kept() -> void:
	print("\n== tracks: a run taken up again")
	clean_floors()
	await walk(ROUND)
	var was := tr.to_save()
	var old := Tracks.build(b)
	b.water.tracks = tr
	old.from_save(bytes_to_var(var_to_bytes(was)))
	var same := old.to_save()
	t.check(same == was and was.which.size() > 8 and old._next == tr._next, "the floors come back with every print on them", "%d prints, %.1f kB" % [was.which.size(), var_to_bytes(was).size() / 1024.0])
	t.check(SaveFile.is_plain(b.to_save()) and b.to_save().tracks == was, "and they go into the file with the rest of the building")
	var smells := 0
	for i: int in was.which:
		smells += 1 if is_equal_approx(old.scent(i), tr.scent(i)) else 0
	t.check(smells == was.which.size() and old.near(Vector3(4, 0, 6), 4.0, Tracks.YOU, 0.1) == tr.near(Vector3(4, 0, 6), 4.0, Tracks.YOU, 0.1), "as old as they were, and where they were")
	old.from_save({"which": [9999, -1], "at": [], "toes": 3})
	t.check(old.to_save().which.is_empty(), "a damaged one is a clean floor")
	old.queue_free()
