extends RefCounted
## Checks for the extra "Free hands" (src/free_hands): what things are made of and what can be done with
## them. Everything happens in the real building, with the real hunter, in a game of its own that is
## started with the switch on. Called by run_tests.gd (`t`) last of all; alone with `-- --skip-intro --only=hands`.

const KITCHEN_SIDE := Vector3(11.55, 0.05, 9.55)
const HALL_SIDE := Vector3(11.55, 0.05, 6.6)

var t: Node
var b: FreeBuilding
var p: FreePlayer
var h: Hunter
var w: Brawn            # and what it can shift
var saves: RefCounted   # test_save.gd: how a run is kept and taken up again


func run(tests: Node) -> void:
	t = tests
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	saves._wipe()
	await start()
	print("\n== hands: the switch")
	t.check(t.main.hud is FreeHud and t.main.saver is FreeSave and p._held is FreeHand and w != null and b.entry_door is FreeDoor and b.loose[0] is FreeLoose, "with the switch on, its own classes stand in")
	t.check(t.main.hud._buttons.size() == 4, "and there is no new button", str(t.main.hud._buttons.keys()))
	quiet()
	p.has_pack = true
	p.inventory.clear()
	await _hands()
	await _piles()
	await _small_things()
	await _landing()
	await _doors()
	await _ways()
	await _rest()
	await _held_shut()
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	Extras.forced = ""


## A new game with the switch on, and whatever else this whole run has on.
func start() -> void:
	var on: PackedStringArray = ["hands"]
	for extra: Dictionary in Extras.LIST:
		if extra.id != &"hands" and extra.id != &"strain" and Extras.on(extra.id):      # what a chair is worth with that one: test_strain.gd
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


## Nobody comes, and nobody hears.
func quiet() -> void:
	h.set_physics_process(false)
	h.global_position = b.nest_pos
	Game.director.set_physics_process(false)
	t.deafen(true)
	Game.state = Game.State.PLAYING
	p.input_locked = false
	p.crouching = false


# ------------------------------------------------------------ helpers

func add(id: StringName, at: Vector3) -> FreeLoose:
	var l := Loose.from_item(id) as FreeLoose
	b.add_child(l)
	b.loose.append(l)
	l.hear()
	l.global_position = at + Vector3.UP * l.size.y * 0.5
	return l


func solid(size: Vector3, mat: StringName, mass: float, at: Vector3) -> FreeLoose:
	var vis := Node3D.new()
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position.y = size.y * 0.5
	vis.name = "Block%s%.0f" % [mat, mass]
	vis.add_child(mi)
	var l := Loose.create(vis, size, mat, mass, false) as FreeLoose
	b.add_child(l)
	b.loose.append(l)
	l.hear()
	l.global_position = at + Vector3.UP * (size.y * 0.5 + 0.004)
	return l


## The nearest chair: big, light enough to lift, and tall enough to go under a handle.
func chair_near(at: Vector3) -> FreeLoose:
	var best: FreeLoose = null
	for l: FreeLoose in b.loose:
		if is_instance_valid(l) and not l.is_queued_for_deletion() and not l.small and l.size.y > 0.7 and l.size.y < 1.2 and l.mass < 6.0 \
				and (best == null or l.global_position.distance_to(at) < best.global_position.distance_to(at)):
			best = l
	return best


func clear_out(those: Array) -> void:
	for l: Variant in those:
		if is_instance_valid(l) and not (l as Node).is_queued_for_deletion():
			b.loose.erase(l)
			(l as FreeLoose).free_jam()
			(l as Node).queue_free()
	await t.frames(2)


func look_at(at: Vector3) -> void:
	var to := at - p.head_position()
	p.rotation.y = atan2(-to.x, -to.z)
	p._pitch = atan2(to.y, Vector2(to.x, to.z).length())
	p._head.rotation.x = p._pitch
	await t.frames(2)


func px(at: Vector3) -> Vector2:
	return p.cam.unproject_position(at)


func loudest_from(who: Object) -> float:
	var best := 0.0
	for ev: Dictionary in t.heard:
		if ev.source == who:
			best = maxf(best, ev.loudness)
	return best


## Put it down and wait until it is out of the hands.
func set_down(at: Vector3) -> bool:
	await look_at(at)
	if not p.hands.put_down(px(at)):
		return false
	var n := 0
	while p.hands.held != null and n < 240:
		await t.frames(1)
		n += 1
	return p.hands.held == null


func settle(l: FreeLoose, most: float = 4.0) -> float:
	var s := 0.0
	while is_instance_valid(l) and not l.sleeping and not l.freeze and s < most:
		await t.frames(1)
		s += 1.0 / 60.0
	return s


## Send the hunter from the corridor into the kitchen and time it. Returns
## { in, seconds, thuds, tried, load }.
func send(state: int, seconds: float, goal: Vector3 = Vector3(11.5, 0.0, 11.3), from: Vector3 = Vector3(9.8, 0.05, 6.3), enraged: float = 0.0) -> Dictionary:
	var room := b.graph.room_at(goal)
	w.given_up.clear()
	w.strain = 0.0
	w.strain_on = null
	h.enraged = enraged
	w.reel = 0.0
	h.velocity = Vector3.ZERO
	h.global_position = from
	h._set_state(state)
	h._idle_time = 0.0
	h._go(goal)
	h.set_physics_process(true)
	var out := {"in": false, "seconds": 0.0, "heaves": 0, "load": 0.0, "gave_up": false}
	var was := w.heave
	while out.seconds < seconds:
		await t.frames(1)
		out.seconds += 1.0 / 60.0
		if h._door != null:
			out.load = maxf(out.load, (h._door as FreeDoor).load)
			if w.heave < was and (h._door as FreeDoor).load >= Brawn.HELD:
				out.heaves += 1
		was = w.heave
		if not w.given_up.is_empty():
			out.gave_up = true
			break
		if b.graph.room_at(h.global_position) == room:
			out.in = true
			break
	h.set_physics_process(false)
	h.velocity = Vector3.ZERO
	return out


# ------------------------------------------------------------ hands

func _hands() -> void:
	print("\n== hands: hands")
	var hud: FreeHud = t.main.hud
	hud.modal = false
	Game.touch_ui = true
	var chair := chair_near(Vector3(0.5, 0.5, 9.5))
	var stood := chair.global_position
	p.place(Vector3(stood.x + 1.35, 0.05, stood.z), PI * 0.5)
	await t.frames(5)
	await look_at(stood)
	t._finger(5, px(stood), true)
	await t.frames(2)
	OS.delay_msec(int(FreePlayer.HOLD_TIME * 1000.0) + 60)
	await t.frames(3)
	t.check(p.hands.held == chair, "a finger resting on a chair picks it up", str(p.hands.held))
	t._finger(5, px(stood), false)
	await t.sim(1.0)
	t.check(p.hands.held == chair and p.hands.both_hands(), "it stays in both arms when the finger lifts")
	t.check(chair.global_position.y > stood.y + 0.1 and chair.global_basis.y.y > 0.95, "off the floor, and upright", "%.2f m" % (chair.global_position.y - stood.y))
	t.check(p.hands.aside > 0.95 and p._rig.position.x > Player.HAND_REST.x + 0.05, "the torch is out to the side")
	t.check(p.can_throw(), "and the throw button is there for it")
	# The run it would be without it, and what is left of one with it.
	p.rotation.y = -PI * 0.5
	var top := 0.0
	for i in 80:
		hud._stick_vec = Vector2(0, -1.45)
		await t.frames(1)
		top = maxf(top, Vector2(p.velocity.x, p.velocity.z).length())
	hud._stick_vec = Vector2.ZERO
	t.check(top > 1.0 and top < 2.2, "nobody runs with a chair in their arms", "%.2f m/s" % top)
	t.check(p.hands.held == chair and chair.global_position.distance_to(p.global_position) < 1.7, "and it comes along", "%.2f m" % chair.global_position.distance_to(p.global_position))
	await t.frames(30)
	t.heard.clear()
	var spot := p.global_position + Vector3(1.4, -0.05, 0.0)
	await look_at(spot)
	t._finger(5, px(spot), true)
	await t.frames(1)
	t._finger(5, px(spot), false)
	var waited := 0
	while p.hands.held != null and waited < 240:
		await t.frames(1)
		waited += 1
	await settle(chair)
	t.check(p.hands.held == null and Vector2(chair.global_position.x - spot.x, chair.global_position.z - spot.z).length() < 0.6, "a tap stands it where the finger points", "%.2f m off" % Vector2(chair.global_position.x - spot.x, chair.global_position.z - spot.z).length())
	t.check(chair.sleeping and chair.global_basis.y.y > 0.98 and loudest_from(chair) < 6.0, "on its feet, without a sound", "%.1f loud" % loudest_from(chair))
	Game.touch_ui = false

	# One hand is enough for a tin; and what is in the pack can be stood somewhere.
	p.inventory.assign([&"bottle"])
	p.draw_item()
	t.check(p.inventory.is_empty() and p.hands.held != null and not p.hands.both_hands(), "a bottle from the pack is held in one hand")
	var bottle := p.hands.held
	await t.sim(0.6)
	var by := p.global_position + Vector3(-0.2, -0.05, 1.2)
	t.heard.clear()
	var stood_it: bool = await set_down(by)
	await settle(bottle)
	t.check(stood_it and is_instance_valid(bottle) and bottle.global_basis.y.y > 0.98 and loudest_from(bottle) < 6.0, "and stood on the floor whole and silent")
	await clear_out([bottle])

	# The same arms: a bottle flies, a chair hardly does.
	var far: Array[float] = []
	for what: Variant in [&"can_beans", chair]:
		p.place(Vector3(1.4, 0.05, 6.3), -PI * 0.5)
		var l: FreeLoose = what if what is FreeLoose else add(what, Vector3(2.2, 0.4, 6.3))
		p.hands.take(l)
		await t.sim(0.8)
		var from := p.global_position
		t.heard.clear()
		p.throw_item()
		await settle(l, 5.0)
		far.append(Vector2(l.global_position.x - from.x, l.global_position.z - from.z).length() if is_instance_valid(l) else 0.0)
		if not what is FreeLoose:
			await clear_out([l])
		else:
			t.check(loudest_from(l) > 18.0, "a thrown chair is heard all over the building", "%.0f" % loudest_from(l))
	chair.global_position = stood      # back where it came from, out of the way
	chair.linear_velocity = Vector3.ZERO
	chair.wake()
	t.check(far[0] > 4.0 and far[1] < far[0] * 0.5, "a throw goes as far as the thing is light", "tin %.1f m, chair %.1f m" % far)

	# What hangs on a hook, and a hollow box, are things like any other.
	var coat := add(&"coat_man", Vector3(2.4, 0.4, 6.9)) if Items.DB.has(&"coat_man") else null
	if coat != null:
		coat.freeze = true
		p.place(Vector3(1.4, 0.05, 6.6), -PI * 0.5)
		p.hands.take(coat)
		await t.sim(0.8)
		t.check(p.hands.held == coat and not coat.freeze and coat.global_position.distance_to(p.global_position) < 1.7, "a coat comes off its hook into the hands")
		p.hands.drop()
		await clear_out([coat])
	var box := solid(Vector3(0.5, 0.3, 0.4), &"wood", 3.0, Vector3(2.6, 0.0, 6.9))
	var old := box.shape_node
	box.remove_child(old)
	old.queue_free()
	for side: float in [-0.23, 0.23]:
		var wall := CollisionShape3D.new()
		wall.shape = FreeLoose.shape_for(Vector3(0.04, 0.3, 0.4), false)
		wall.position.x = side
		box.add_child(wall)
	t.check(box.shape_node.disabled and (box.shape_node.shape as BoxShape3D).size.is_equal_approx(box.size), "a hollow box takes up the room of a whole one")
	await clear_out([box])

	# Too heavy to lift: it is dragged for as long as the finger stays on it.
	var heavy: FreeLoose = null
	for l: FreeLoose in b.loose:
		if is_instance_valid(l) and l.mass > Carry.LIFT_MOST and (heavy == null or l.global_position.distance_to(Vector3(12, 0, 6)) < heavy.global_position.distance_to(Vector3(12, 0, 6))):
			heavy = l
	t.check(heavy != null, "something in the building is too heavy to lift")
	if heavy != null:
		var at := heavy.global_position
		p.place(Vector3(at.x - 1.3, 0.05, at.z), -PI * 0.5)
		await t.frames(4)
		await look_at(at)
		t.check(p.hold(px(at)) == &"haul", "it is taken by one end instead", "%.0f kg" % heavy.mass)
		t.heard.clear()
		for i in 110:
			p.velocity = Vector3(-p.hands.slow(2.0), 0.0, 0.0)
			p.move_and_slide()
			await t.frames(1)
		t.check(at.x - heavy.global_position.x > 0.9, "and comes along the floor", "%.2f m" % (at.x - heavy.global_position.x))
		t.check(loudest_from(heavy) > 8.0, "scraping", "%.0f" % loudest_from(heavy))
		p.hands.drop()
		await settle(heavy)
		t.check(heavy.sleeping, "let go of, it stays there")


# ------------------------------------------------------------ piles

func _piles() -> void:
	print("\n== hands: what stands on what")
	p.place(Vector3(2.0, 0.05, 6.9), -PI * 0.5)
	# A board across two boxes, tins on the board, a jar that is still only loot.
	var low := solid(Vector3(0.4, 0.7, 0.4), &"wood", 10.0, Vector3(2.9, 0.0, 6.9))
	var other := solid(Vector3(0.4, 0.7, 0.4), &"wood", 10.0, Vector3(4.1, 0.0, 6.9))
	await settle(other)
	var high := solid(Vector3(1.6, 0.04, 0.3), &"wood", 5.0, Vector3(3.5, 0.705, 6.9))
	await settle(high)
	var tin := add(&"can_beans", Vector3(3.2, 0.75, 6.9))
	await settle(tin)
	t.check(Matter.burden(low) > 15.0 and Matter.burden(low) < 16.0, "a pile weighs what is in it", "%.1f kg" % Matter.burden(low))
	var loot := b._item(&"jar_peaches", Vector3(3.0, 0.75, 6.9))
	await t.frames(3)
	var high_y := high.global_position.y
	t.heard.clear()
	t.check(p.hands.take(low) == &"haul", "a box with that much on it is dragged from under it, not lifted")
	for i in 90:
		p.velocity = Vector3(-p.hands.slow(2.0), 0.0, 0.0)
		p.move_and_slide()
		await t.frames(1)
	await t.sim(1.5)
	t.check(is_instance_valid(high) and high.global_position.y < high_y - 0.2, "take a box away and what it held up comes down", "%.2f m" % (high_y - high.global_position.y))
	t.check(not is_instance_valid(loot), "loot that lay on it falls like everything else")
	var fell := 0
	var blamed := 0
	for ev: Dictionary in t.heard:
		if ev.source is FreeLoose and ev.source != low:
			fell += 1
			blamed += 1 if ev.by_player else 0
	t.check(fell > 0 and blamed == fell, "and all of it is yours to answer for", "%d of %d sounds" % [blamed, fell])
	p.hands.drop()
	await t.sim(1.0)
	var jars: Array = []
	for l: FreeLoose in b.loose:
		if is_instance_valid(l) and l.item_id == &"jar_peaches":
			jars.append(l)
	await clear_out([low, other, high, tin] + jars)

	# Stacked by hand.
	var under := solid(Vector3(0.6, 0.4, 0.5), &"wood", 8.0, Vector3(3.4, 0.0, 6.3))
	var over := solid(Vector3(0.5, 0.3, 0.4), &"wood", 5.0, Vector3(2.6, 0.0, 7.4))
	await settle(over)
	p.place(Vector3(2.3, 0.05, 6.3), -PI * 0.5)
	p.hands.take(over)
	await t.sim(0.8)
	var ok: bool = await set_down(under.global_position + Vector3.UP * 0.2)
	await settle(over)
	t.check(ok and over.global_position.y > 0.5 and over.sleeping and over.global_basis.y.y > 0.99, "one box is stood on another", "%.2f m up" % over.global_position.y)
	await clear_out([under, over])

	# Side by side: one of two is always a hair higher, and lies on nothing for it.
	var left := solid(Vector3(0.6, 0.9, 0.58), &"wood", 30.0, Vector3(2.6, 0.0, 6.9))
	var right := solid(Vector3(0.6, 0.9, 0.58), &"wood", 30.0, Vector3(3.199, 0.0, 6.9))
	left.freeze = true
	right.freeze = true
	right.global_position.y += 0.004
	await t.frames(3)
	t.check(is_equal_approx(Matter.burden(left), 30.0), "and one pushed up to another stands on the floor", "%.0f kg" % Matter.burden(left))
	t.check(absf(Matter.resist(left, Vector3.RIGHT) - 2.0 * Matter.drag(left)) < 1.0, "where both are pushed at once", "%.0f N, alone %.0f" % [Matter.resist(left, Vector3.RIGHT), Matter.drag(left)])
	var behind := solid(Vector3(0.6, 0.9, 0.58), &"stone", 30.0, Vector3(3.798, 0.0, 6.9))
	behind.freeze = true
	await t.frames(3)
	t.check(Matter.resist(left, Vector3.RIGHT) > 2.9 * Matter.drag(left), "and what is behind them is felt through both", "%.0f N" % Matter.resist(left, Vector3.RIGHT))
	await clear_out([left, right, behind])


# ------------------------------------------------------------ small things

## Cups, plates and jars on the kitchen's table and shelves: nothing until they are touched.
func _small_things() -> void:
	print("\n== hands: the small things")
	var s: Still = b.stills.get(&"kitchen")
	# Each swarm is drawn with one room: it has to lie in that one's air.
	var cull := PortalCull.new(b)
	var astray: Array[String] = []
	for m: MultiMeshInstance3D in s.find_children("*", "MultiMeshInstance3D", true, false):
		var drawn := {}
		for cell in cull._cells_of(PortalCull._box(m), PackedInt32Array(), true):
			drawn[cull._names[cell]] = true
		for i in m.multimesh.instance_count:
			var air := Still._air(m.multimesh.get_instance_transform(i).origin)
			if air != &"" and not drawn.has(air):
				astray.append("%s %.1v" % [air, m.multimesh.get_instance_transform(i).origin])
	cull.free()
	t.check(astray.is_empty(), "and all of it is drawn with the room it stands in", str(astray))
	t.check(s != null and s.count() > 35, "the kitchen's crockery is there", "%d things" % (s.count() if s != null else 0))
	var bodies := b.find_children("*", "RigidBody3D", true, false).size()
	var table := Vector3(9.98, 0.76, 11.05)
	p.place(Vector3(11.0, 0.05, 11.9), PI * 0.5)
	# The salt tin, by a tap.
	var before := s.count()
	var cup: FreeLoose = null
	for spot: Vector3 in [Vector3(9.85, 0.80, 10.92), Vector3(9.91, 0.82, 11.44), Vector3(10.11, 0.79, 10.92), Vector3(10.23, 0.79, 11.17)]:
		await look_at(spot)
		p.tap(px(spot))
		await t.frames(1)
		if p.hands.held != null:
			cup = p.hands.held
			break
	t.check(cup != null and s.count() == before - 1, "a tap takes one thing off the table, and only that", cup.label() if cup != null else "nothing")
	t.check(b.find_children("*", "RigidBody3D", true, false).size() == bodies + 1, "and only then is it a body")
	if cup != null:
		await t.sim(0.8)
		p.hands.hurl()
		await t.sim(2.0)
		t.check(cup == null or not is_instance_valid(cup) or cup.hits > 0, "thrown, it lands like anything else")
	# A bottle thrown at a laid table.
	var left := s.count()
	p.place(Vector3(11.3, 0.05, 11.05), PI * 0.5)
	await t.frames(2)
	await look_at(table + Vector3(0.0, 0.04, 0.0))
	p.inventory.assign([&"can_beans"])
	t.heard.clear()
	p.throw_item()
	await t.sim(3.0)
	t.check(s.count() < left, "a tin thrown at the table takes what stands there with it", "%d things" % (left - s.count()))
	t.check(t.loudest_heard(&"impact") > 10.0 or t.loudest_heard(&"smash") > 10.0, "loudly")
	t.check(s.touched.size() == before + 0 - s.count(), "and the room remembers which those were", str(s.touched.keys()))
	p.inventory.clear()


# ------------------------------------------------------------ landing

func _landing() -> void:
	print("\n== hands: what it lands on")
	p.place(Vector3(1.2, 0.05, 6.3), -PI * 0.5)
	var coat := solid(Vector3(0.9, 0.12, 0.7), &"cloth", 2.0, Vector3(4.6, 0.0, 6.9))
	await settle(coat)
	var loud: Array[float] = []
	var leaves := Vector3.INF
	for s: Dictionary in b.surfaces:
		if s.type == &"leaves" and leaves == Vector3.INF:
			var mid := (s.rect as Rect2).get_center()
			if b.surface_at(Vector3(mid.x, 0.0, mid.y)) == &"leaves" and b.water.depth_at(Vector3(mid.x, 0.0, mid.y)) < 0.1:
				leaves = Vector3(mid.x, 0.0, mid.y)
	for at: Vector3 in [Vector3(3.2, 1.2, 6.9), Vector3(4.6, 1.3, 6.9), leaves + Vector3.UP * 1.2]:
		var tin := add(&"can_beans", at)
		tin.blame_player(5.0)
		tin.wake()
		t.heard.clear()
		await t.sim(1.0)
		loud.append(loudest_from(tin))
		await clear_out([tin])
	t.check(loud[0] > 20.0 and loud[1] < loud[0] * 0.4, "a tin dropped on a coat is quiet", "floor %.0f, coat %.0f" % [loud[0], loud[1]])
	t.check(loud[2] < loud[0] * 0.75, "dead leaves take some of it too", "%.0f" % loud[2])
	var glass := add(&"bottle", Vector3(4.6, 1.15, 6.9))
	glass.blame_player(5.0)
	glass.wake()
	await t.sim(1.2)
	t.check(is_instance_valid(glass) and not glass.is_queued_for_deletion(), "and glass survives the fall onto it")
	await clear_out([glass, coat])
	# Broken glass stays, on whichever floor it broke, and nobody crosses it silently.
	var up := Vector3(3.0, Building.UP, 6.3)
	t.check(b.surface_at(up) != &"glass" and b.surface_at(Vector3(3.0, 0.0, 6.3)) != &"glass", "no glass in the upper hall yet")
	var broken := add(&"bottle", up + Vector3.UP * 0.1)
	broken._smash()
	await t.sim(1.0)
	t.check(b.surface_at(up) == &"glass" and b.surface_at(Vector3(3.0, 0.0, 6.3)) != &"glass", "a bottle broken upstairs crunches upstairs, and only there")


# ------------------------------------------------------------ doors

func _doors() -> void:
	print("\n== hands: doors")
	var d: FreeDoor = b.doors[&"kitchen"]
	# What stands behind that door already would be in the measurements.
	for l: FreeLoose in b.loose.duplicate():
		if is_instance_valid(l) and l.global_position.distance_to(Vector3(11.4, 0.2, 8.7)) < 1.4:
			await clear_out([l])
	d.force_closed()
	p.place(Vector3(3.0, 0.05, 1.1), 0.0)
	await t.sim(0.5)
	var free := await send(Hunter.State.INVESTIGATE, 20.0)
	t.check(free.in and free.load < 1.0, "it opens a free door as before", "%.1f s" % free.seconds)

	d.force_closed()
	var dash := await send(Hunter.State.HUNT, 20.0)

	# Weight: it goes, but slower, and you hear it.
	d.force_closed()
	var crates: Array = []
	for i in 4:
		crates.append(solid(Vector3(0.5, 0.35, 0.42), &"wood", 9.0, Vector3(11.5, 0.36 * i, 8.42)))
		await settle(crates[-1])
	var slow := await send(Hunter.State.INVESTIGATE, 25.0)
	t.check(slow.in and slow.seconds > free.seconds + 0.5 and slow.heaves >= 1, "four crates behind it cost it time and noise", "%.1f s, %d heaves, %.0f N" % [slow.seconds, slow.heaves, slow.load])
	await clear_out(crates)
	d.force_closed()
	await t.sim(0.5)

	# A chair under the handle, set there by hand.
	var chair := solid(Vector3(0.45, 0.45, 0.45), &"plastic", 1.0, Vector3(13.0, 0.0, 9.0))
	await clear_out([chair])
	chair = chair_near(Vector3(11.5, 0.4, 10.0))
	p.place(KITCHEN_SIDE, 0.0)
	await t.frames(3)
	t.check(p.hands.take(chair) == &"carry", "a kitchen chair is picked up")
	await t.sim(1.2)
	await look_at(Vector3(11.5, 1.0, 8.05))
	Game.touch_ui = true
	var at := px(Vector3(11.5, 1.0, 8.05))
	t._finger(6, at, true)
	await t.frames(1)
	t._finger(6, at, false)
	var n := 0
	while p.hands.held != null and n < 240:
		await t.frames(1)
		n += 1
	Game.touch_ui = false
	await settle(chair)
	t.check(chair.jam_door == d and is_zero_approx(d.value), "a tap on the door sets it under the handle", "%s, holds %.0f N" % [chair.jam_door, chair.jam_hold])
	var high := 0.0
	for c in chair.outline():
		high = maxf(high, (chair.global_transform * c).y)
	t.check(chair.freeze and chair.global_basis.y.y < 0.97 and high > 0.75 and high < 0.98, "leaning, with its back just under it, and it stays so", "%.0f degrees, %.2f m" % [rad_to_deg(acos(clampf(chair.global_basis.y.y, -1.0, 1.0))), high])
	var pose := chair.global_transform
	var hold := chair.jam_hold
	var again := func(seat: FreeLoose, stood: Transform3D, newtons: float) -> void:
		d.force_closed()
		seat.global_transform = stood
		seat.linear_velocity = Vector3.ZERO
		seat.angular_velocity = Vector3.ZERO
		seat.wake()
		seat.jam(d, newtons, true)
	p.place(Vector3(3.0, 0.05, 1.1), 0.0)

	var stroll := await send(Hunter.State.WANDER, 25.0)
	t.check(stroll.gave_up and not stroll.in and d.is_blocking(), "wandering, it tries that door, and leaves it", "%.1f s, %.0f N against it" % [stroll.seconds, stroll.load])
	t.check(h.state == Hunter.State.WANDER, "and goes on wandering", str(h.state))
	h._go(Vector3(11.5, 0.0, 11.3))
	t.check(h._dest.z < 8.0, "for a while that is as far as it goes", str(h._dest))
	var look := await send(Hunter.State.INVESTIGATE, 25.0)
	t.check(look.gave_up and h.state == Hunter.State.SEARCH and look.heaves >= 2, "having heard something, it tries harder, then feels about outside", "%.1f s, %d heaves" % [look.seconds, look.heaves])
	again.call(chair, pose, hold)
	await t.sim(0.6)
	var hunt := await send(Hunter.State.HUNT, 40.0)
	t.check(hunt.in and hunt.heaves >= 3 and hunt.seconds > dash.seconds + 2.0, "hunting, it breaks in, heave after heave", "%.1f s instead of %.1f, %d heaves, %.0f N" % [hunt.seconds, dash.seconds, hunt.heaves, hunt.load])

	t.check(chair.jam_door == null and not chair.freeze and not chair.sleeping or chair.global_basis.y.y < 0.5, "and the chair goes over", "%.2f upright" % chair.global_basis.y.y)

	# A chair of wood is another matter: all its fury does not shift it. A stun and its rage do.
	h.global_position = b.nest_pos
	await clear_out([chair])
	d.force_closed()
	chair = chair_near(Vector3(0.5, 0.5, 9.5))
	chair.global_position = Vector3(11.4, 0.6, 10.3)
	p.place(KITCHEN_SIDE, 0.0)
	await t.frames(3)
	p.hands.take(chair)
	await t.sim(1.2)
	await set_down(Vector3(11.5, 1.0, 8.03))
	await settle(chair)
	pose = chair.global_transform
	hold = chair.jam_hold
	p.place(Vector3(3.0, 0.05, 1.1), 0.0)
	var barred := await send(Hunter.State.HUNT, 30.0)
	t.check(chair.material == &"wood" and barred.gave_up and not barred.in, "a wooden chair keeps even a hunting one out, once", "%.1f s, %d heaves, held %.0f N" % [barred.seconds, barred.heaves, barred.load])
	again.call(chair, pose, hold)
	await t.sim(0.6)
	var rage := await send(Hunter.State.HUNT, 40.0, Vector3(11.5, 0.0, 11.3), Vector3(9.8, 0.05, 6.3), 40.0)
	t.check(rage.in, "but not one that has been hurt", "%.1f s, %d heaves" % [rage.seconds, rage.heaves])
	await clear_out([chair])
	d.force_closed()

	# Where the weight stands is what counts: the same cupboard at the handle, and by the hinge.
	var loads: Array[float] = []
	for x: float in [11.75, 11.2]:
		var weight := solid(Vector3(0.35, 1.2, 0.4), &"wood", 60.0, Vector3(x, 0.0, 8.24))
		await settle(weight)
		loads.append(Matter.load_on(d, -0.03, Matter.HAND))
		await clear_out([weight])
	t.check(loads[0] > 250.0 and loads[1] < loads[0] * 0.4, "a cupboard holds a door by its handle side, hardly by its hinge", str(loads))

	# Pushed in under the leaf.
	var wedge := solid(Vector3(0.3, 0.08, 0.12), &"wood", 0.6, Vector3(11.8, 0.0, 9.0))
	p.place(KITCHEN_SIDE, 0.0)
	p.hands.take(wedge)
	await t.sim(0.8)
	var wedged: bool = await set_down(Vector3(11.8, 0.9, 8.03))
	await settle(wedge)
	t.check(wedged and wedge.jam_door == d and wedge.global_position.y < 0.12, "a piece of wood is pushed in under the door", "holds %.0f N" % wedge.jam_hold)
	t.check(wedge.jam_state() == {"door": "kitchen", "hold": wedge.jam_hold, "leans": false}, "and can say so by name, for a saved run")
	await clear_out([wedge])

	# Smooth things do not wedge, rough ones do, whatever they are called.
	var grips: Array[float] = []
	for mat: StringName in [&"wood", &"cloth", &"metal", &"glass"]:
		var bit := solid(Vector3(0.3, 0.08, 0.1), mat, 0.6, Vector3(12.0, 0.0, 9.2))
		grips.append(Matter.set_against(bit, d, KITCHEN_SIDE, 0.6).hold)
		await clear_out([bit])
	t.check(grips[0] > grips[1] and grips[1] > grips[2] and grips[2] > 0.0 and grips[3] == 0.0, "wood holds a door, cloth less, metal slips, glass not at all", str(grips))

	# Under a handle it is the slope, the weight and the floor that hold, not the name of the thing.
	var seat := solid(Vector3(0.42, 0.86, 0.47), &"wood", 4.0, Vector3(12.6, 0.0, 9.2))
	var steep := Matter.strut(seat, 0.8, 0.27, 1.0)
	var shallow := Matter.strut(seat, 0.6, 0.6, 1.0)
	var wet := Matter.strut(seat, 0.8, 0.45, 0.45)
	seat.mass = 1.0
	var light := Matter.strut(seat, 0.8, 0.27, 1.0)
	t.check(steep > 700.0 and shallow < 100.0 and wet < 100.0 and light < steep * 0.6, "steep it holds; shallow, wet or light it does not hold as much", "%.0f, %.0f, %.0f, %.0f N" % [steep, shallow, wet, light])
	await clear_out([seat])

	# The thumb on the other side of it.
	p.place(KITCHEN_SIDE, 0.0)
	await t.frames(3)
	d.begin_grab(d.handle_world(), false)
	var leaned := await send(Hunter.State.WANDER, 20.0)
	d.end_grab()
	t.check(leaned.gave_up and d.is_blocking(), "holding the handle keeps a wandering one out", "%.0f N" % leaned.load)
	d.force_closed()

	# It can be reached through an open doorway, not through a shut door.
	p.place(Vector3(11.55, 0.05, 8.4), 0.0)
	h.global_position = Vector3(11.55, 0.05, 7.65)
	t.check(w.walled_off(), "it does not reach through a shut door")
	d.value = -1.7
	d._apply()
	await t.frames(3)
	t.check(not w.walled_off(), "but does through an open one")
	d.force_closed()
	h.global_position = b.nest_pos

	# Propped: the front door shuts by itself unless something stands in the way.
	var front := b.entry_door as FreeDoor
	p.place(Vector3(7.0, 0.05, 11.0), 0.0)
	front.value = 1.3
	front._apply()
	var prop := solid(Vector3(0.45, 0.5, 0.45), &"plastic", 4.0, Vector3(4.75, 0.0, 13.45))
	await t.sim(4.0)
	t.check(front.value > 0.25 and prop.global_position.distance_to(Vector3(4.75, 0.25, 13.45)) < 0.3, "a chair in the doorway keeps the front door open", "%.2f rad" % front.value)
	t.check(t.awake().is_empty(), "and nothing goes on straining", ", ".join(t.awake()))
	await clear_out([prop])
	await t.sim(4.0)
	t.check(is_zero_approx(front.value), "take it away and it shuts", "%.2f rad" % front.value)

	# Whatever it was made into: glass caught between the leaf and something that does not give.
	var wall := solid(Vector3(0.3, 0.6, 0.3), &"wood", 90.0, Vector3(11.7, 0.0, 8.28))
	var pane := solid(Vector3(0.24, 0.3, 0.05), &"glass", 0.8, Vector3(11.7, 0.0, 8.095))
	await settle(pane)
	p.place(HALL_SIDE, PI)
	t.heard.clear()
	d.begin_grab(d.handle_world(), false)
	for i in 160:
		d.request(-0.012)
		await t.frames(1)
	d.end_grab()
	t.check(t.loudest_heard(&"smash") > 80.0, "glass caught between a door and something solid breaks", "%.2f rad" % d.value)
	t.check(absf(d.value) < 1.2, "and the wall still holds the door", "%.0f N at %.2f rad" % [d.load, d.value])
	await clear_out([wall])
	d.force_closed()


# ------------------------------------------------------------ open ways

func _ways() -> void:
	print("\n== hands: in the way of it")
	p.place(Vector3(13.5, 0.05, 6.5), 0.0)
	var pile: Array = []
	for i in 5:
		pile.append(solid(Vector3(0.95, 0.35, 0.42), &"wood", 9.5, Vector3(4.05, 0.36 * i, 4.75)))
		await settle(pile[-1])
	var goal := Vector3(3.1, 0.0, 2.7)
	var from := Vector3(4.05, 0.05, 6.6)
	var stroll := await send(Hunter.State.WANDER, 20.0, goal, from)
	t.check(stroll.gave_up and not stroll.in, "a pile in an open doorway turns it back", "%.1f s, %.0f N" % [stroll.seconds, Matter.drag(pile[0])])
	var hunt := await send(Hunter.State.HUNT, 20.0, goal, from)
	t.check(hunt.in and hunt.seconds > 1.0, "until it is hunting: then it wades through", "%.1f s" % hunt.seconds)
	await clear_out(pile)

	# Nothing passes through it either.
	p.place(Vector3(2.0, 0.05, 6.3), -PI * 0.5)
	h.global_position = Vector3(3.7, 0.05, 6.3)
	h._set_state(Hunter.State.WANDER)
	h._idle_time = 30.0
	var chair := solid(Vector3(0.45, 0.8, 0.45), &"plastic", 4.0, Vector3(2.8, 0.0, 6.3))
	p.hands.take(chair)
	await t.sim(0.5)
	await look_at(h.ear_position() - Vector3.UP * 0.3)
	p.throw_item()
	var hit := false
	for i in 60:
		await t.frames(1)
		hit = hit or h.state == Hunter.State.HUNT
	t.check(hit and w.reel > 0.0, "a chair thrown at it hits it, and it knows where that came from", "%.2f s off balance" % w.reel)
	w.reel = 0.0
	h._set_state(Hunter.State.WANDER)
	h.global_position = b.nest_pos
	await t.sim(1.0)
	await clear_out([chair])


# ------------------------------------------------------------ cost

func _rest() -> void:
	print("\n== hands: what it costs")
	p.place(Vector3(4.5, 0.05, 11.0), 0.0)
	await t.sim(8.0)
	t.check(t.awake().is_empty(), "all of it lies still again", ", ".join(t.awake()))
	t.check(Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS) < 1.0, "the engine solves nothing", "%d active" % Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS))
	var d: FreeDoor = b.doors[&"kitchen"]
	var pile: Array = []
	for i in 3:
		pile.append(solid(Vector3(0.8, 0.35, 0.42), &"wood", 9.0, Vector3(11.45, 0.36 * i, 8.33)))
		await settle(pile[-1])
	var from := Time.get_ticks_usec()
	for i in 400:
		Matter.load_on(d, -0.05, Matter.HAND)
	var each := (Time.get_ticks_usec() - from) / 400.0
	t.check(each < 400.0, "a door pushed against a pile is cheap to work out", "%.0f us a step" % each)
	await clear_out(pile)
	from = Time.get_ticks_usec()
	for i in 400:
		Matter.load_on(d, -0.05, Matter.HAND)
	print("     a door with nothing behind it: %.0f us a step" % ((Time.get_ticks_usec() - from) / 400.0))


# ------------------------------------------------------------ kept between sessions

## A chair set under a handle, one cup moved and one broken: still so when the run is taken up again.
func _held_shut() -> void:
	print("\n== hands: a door that is held shut, in a kept run")
	await start()
	quiet()
	var d: FreeDoor = b.doors[&"kitchen"]
	var chair: FreeLoose = null
	for l: FreeLoose in b.loose:
		if not l.small and l.size.y > 0.7 and l.size.y < 1.2 and l.mass < 6.0 and t.g.room_at(l.global_position) == &"kitchen":
			chair = l
	chair.global_position = Vector3(11.4, 0.6, 10.3)
	p.place(KITCHEN_SIDE, 0.0)
	await t.frames(3)
	p.hands.take(chair)
	await t.sim(1.2)
	p.hands.put_down(px(Vector3(11.5, 1.0, 8.03)))
	await t.sim(3.0)
	t.check(chair.jam_door == d and chair.freeze, "a chair is set under the kitchen door's handle", "holds %.0f N" % chair.jam_hold)
	var still: Still = b.stills[&"kitchen"]
	var names := still._things.values().map(func(thing: Dictionary) -> String: return Still._id(thing)).filter(func(id: String) -> bool: return id.begins_with("Cup"))
	still.take_id(names[0]).global_position = Vector3(11.0, 0.06, 12.4)
	still.take_id(names[1])._smash()
	await t.sim(2.5)
	saves.saver.save(true)
	var before: Dictionary = saves.saver.capture()
	var left := still.count()
	t.check(before.touched.size() == 2, "what has been touched is kept", str(before.touched.keys()))

	await start()
	saves._continue()
	saves._same("all of it is as it was", before, saves.saver.capture(), 0.004)
	d = b.doors[&"kitchen"]
	t.main.overlays.close_pause()
	quiet()
	await t.sim(2.0)
	t.check(d.wedges.size() == 1 and d.wedges[0].freeze and d.wedges[0].global_basis.y.y < 0.97 and d.wedges[0].jam_hold > 400.0, "the door is still wedged, the chair still under the handle",
		"%d, holds %.0f N" % [d.wedges.size(), d.wedges[0].jam_hold if d.wedges.size() > 0 else 0.0])
	still = b.stills[&"kitchen"]
	t.check(still.count() == left and not still.has_id(names[0]), "one cup is where it was put and the other stays broken", "%d and %d" % [left, still.count()])
	p.place(Vector3(3.0, 0.05, 1.1), 0.0)
	h.grace = 0.0
	var tried := await send(Hunter.State.WANDER, 20.0)
	t.check(tried.gave_up and d.is_blocking(), "and it still keeps the hunter out", "%.1f s" % tried.seconds)
