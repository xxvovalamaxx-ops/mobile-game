extends RefCounted
## Checks for what things are made of and what can be done with them: src/world/matter.gd,
## src/player/carry.gd, the doors in src/world/draggable.gd, src/world/changes.gd.
## Everything happens in the real building, with the real hunter. Called by run_tests.gd (`t`);
## alone with `-- --skip-intro --only=matter`.

const KITCHEN_SIDE := Vector3(11.55, 0.05, 9.55)
const HALL_SIDE := Vector3(11.55, 0.05, 6.6)

var t: Node
var b: Building
var p: Player
var h: Hunter


func run(tests: Node) -> void:
	t = tests
	b = t.b
	p = t.player
	h = t.hunter
	h.set_physics_process(false)
	h.global_position = b.nest_pos
	Game.director.set_physics_process(false)
	t.deafen(true)
	Game.state = Game.State.PLAYING
	p.input_locked = false
	p.crouching = false
	p.has_pack = true
	p.inventory.clear()
	await _hands()
	await _piles()
	await _small_things()
	await _landing()
	await _doors()
	await _ways()
	await _changed()
	await _rest()
	p.inventory.clear()
	h.set_physics_process(true)
	Game.director.set_physics_process(true)
	t.deafen(false)


# ------------------------------------------------------------ helpers

func add(id: StringName, at: Vector3) -> Loose:
	var l := Loose.from_item(id)
	b.add_child(l)
	b.loose.append(l)
	l.hear()
	l.global_position = at + Vector3.UP * l.size.y * 0.5
	return l


func solid(size: Vector3, mat: StringName, mass: float, at: Vector3) -> Loose:
	var vis := Node3D.new()
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position.y = size.y * 0.5
	vis.name = "Block%s%.0f" % [mat, mass]
	vis.add_child(mi)
	var l := Loose.create(vis, size, mat, mass, false)
	b.add_child(l)
	b.loose.append(l)
	l.hear()
	l.global_position = at + Vector3.UP * (size.y * 0.5 + 0.004)
	return l


## The nearest chair: big, light enough to lift, and tall enough to go under a handle.
func chair_near(at: Vector3) -> Loose:
	var best: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and not l.is_queued_for_deletion() and not l.small and l.size.y > 0.7 and l.size.y < 1.2 and l.mass < 6.0 \
				and (best == null or l.global_position.distance_to(at) < best.global_position.distance_to(at)):
			best = l
	return best


func clear_out(those: Array) -> void:
	for l: Variant in those:
		if is_instance_valid(l) and not (l as Node).is_queued_for_deletion():
			b.loose.erase(l)
			(l as Loose).free_jam()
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


func settle(l: Loose, most: float = 4.0) -> float:
	var s := 0.0
	while is_instance_valid(l) and not l.sleeping and s < most:
		await t.frames(1)
		s += 1.0 / 60.0
	return s


## Send the hunter from the corridor into the kitchen and time it. Returns
## { in, seconds, thuds, tried, load }.
func send(state: int, seconds: float, goal: Vector3 = Vector3(11.5, 0.0, 11.3), from: Vector3 = Vector3(9.8, 0.05, 6.3), enraged: float = 0.0) -> Dictionary:
	var room := b.graph.room_at(goal)
	h._given_up.clear()
	h._strain = 0.0
	h._strain_on = null
	h.enraged = enraged
	h._reel = 0.0
	h.velocity = Vector3.ZERO
	h.global_position = from
	h._set_state(state)
	h._idle_time = 0.0
	h._go(goal)
	h.set_physics_process(true)
	var out := {"in": false, "seconds": 0.0, "heaves": 0, "load": 0.0, "gave_up": false}
	var was := h._heave
	while out.seconds < seconds:
		await t.frames(1)
		out.seconds += 1.0 / 60.0
		if h._door != null:
			out.load = maxf(out.load, h._door.load)
			if h._heave < was and h._door.load >= Hunter.HELD:
				out.heaves += 1
		was = h._heave
		if not h._given_up.is_empty():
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
	print("\n== matter: hands")
	var hud: Hud = t.main.hud
	hud.modal = false
	Game.touch_ui = true
	var chair := chair_near(Vector3(0.5, 0.5, 9.5))
	var stood := chair.global_position
	p.place(Vector3(stood.x + 1.35, 0.05, stood.z), PI * 0.5)
	await t.frames(5)
	await look_at(stood)
	t._finger(5, px(stood), true)
	await t.frames(2)
	OS.delay_msec(int(Player.HOLD_TIME * 1000.0) + 60)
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
		var l: Loose = what if what is Loose else add(what, Vector3(2.2, 0.4, 6.3))
		p.hands.take(l)
		await t.sim(0.8)
		var from := p.global_position
		t.heard.clear()
		p.throw_item()
		await settle(l, 5.0)
		far.append(Vector2(l.global_position.x - from.x, l.global_position.z - from.z).length() if is_instance_valid(l) else 0.0)
		if not what is Loose:
			await clear_out([l])
		else:
			t.check(loudest_from(l) > 18.0, "a thrown chair is heard all over the building", "%.0f" % loudest_from(l))
	chair.global_position = stood      # back where it came from, out of the way
	chair.linear_velocity = Vector3.ZERO
	chair.wake()
	t.check(far[0] > 4.0 and far[1] < 3.2, "a throw goes as far as the thing is light", "tin %.1f m, chair %.1f m" % far)

	# Too heavy to lift: it is dragged for as long as the finger stays on it.
	var heavy: Loose = null
	for l in b.loose:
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
	print("\n== matter: what stands on what")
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
		if ev.source is Loose and ev.source != low:
			fell += 1
			blamed += 1 if ev.by_player else 0
	t.check(fell > 0 and blamed == fell, "and all of it is yours to answer for", "%d of %d sounds" % [blamed, fell])
	p.hands.drop()
	await t.sim(1.0)
	var jars: Array = []
	for l in b.loose:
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


# ------------------------------------------------------------ small things

## Cups, plates and jars on the kitchen's table and shelves: nothing until they are touched.
func _small_things() -> void:
	print("\n== matter: the small things")
	var s: Still = b.stills.get(&"kitchen")
	t.check(s != null and s.count() > 35, "the kitchen's crockery is there", "%d things" % (s.count() if s != null else 0))
	var bodies := b.find_children("*", "RigidBody3D", true, false).size()
	var table := Vector3(9.98, 0.76, 11.05)
	p.place(Vector3(11.0, 0.05, 11.9), PI * 0.5)
	# The salt tin, by a tap.
	var before := s.count()
	var cup: Loose = null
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
	print("\n== matter: what it lands on")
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
	print("\n== matter: doors")
	var d: Draggable = b.doors[&"kitchen"]
	# What stands behind that door already would be in the measurements.
	for l in b.loose.duplicate():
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
		crates.append(solid(Vector3(0.8, 0.35, 0.42), &"wood", 9.0, Vector3(11.45, 0.36 * i, 8.42)))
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
	t.check(chair.sleeping and chair.global_basis.y.y < 0.92 and chair.global_basis.y.y > 0.6, "tilted against it, and it stays so", "%.0f degrees" % rad_to_deg(acos(clampf(chair.global_basis.y.y, -1.0, 1.0))))
	var pose := chair.global_transform
	var hold := chair.jam_hold
	var again := func(seat: Loose, stood: Transform3D, newtons: float) -> void:
		d.force_closed()
		seat.global_transform = stood
		seat.linear_velocity = Vector3.ZERO
		seat.angular_velocity = Vector3.ZERO
		seat.wake()
		seat.jam(d, newtons)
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
	t.check(hunt.in and hunt.heaves >= 3 and hunt.seconds > dash.seconds + 3.0, "hunting, it breaks in, heave after heave", "%.1f s instead of %.1f, %d heaves, %.0f N" % [hunt.seconds, dash.seconds, hunt.heaves, hunt.load])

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
	t.check(wedge.jam_state() == {"door": "kitchen", "hold": wedge.jam_hold}, "and can say so by name, for a saved run")
	await clear_out([wedge])

	# Smooth things do not wedge, rough ones do, whatever they are called.
	var grips: Array[float] = []
	for mat: StringName in [&"wood", &"cloth", &"metal", &"glass"]:
		var bit := solid(Vector3(0.3, 0.08, 0.1), mat, 0.6, Vector3(12.0, 0.0, 9.2))
		grips.append(Matter.set_against(bit, d, KITCHEN_SIDE, 0.6).hold)
		await clear_out([bit])
	t.check(grips[0] > grips[1] and grips[1] > grips[2] and grips[2] > 0.0 and grips[3] == 0.0, "wood holds a door, cloth less, metal slips, glass not at all", str(grips))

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
	t.check(h._walled_off(p), "it does not reach through a shut door")
	d.value = -1.7
	d._apply()
	await t.frames(3)
	t.check(not h._walled_off(p), "but does through an open one")
	d.force_closed()
	h.global_position = b.nest_pos

	# Propped: the front door shuts by itself unless something stands in the way.
	var front := b.entry_door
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
	print("\n== matter: in the way of it")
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
	t.check(hit and h._reel > 0.0, "a chair thrown at it hits it, and it knows where that came from", "%.2f s off balance" % h._reel)
	h._reel = 0.0
	h._set_state(Hunter.State.WANDER)
	h.global_position = b.nest_pos
	await t.sim(1.0)
	await clear_out([chair])


# ------------------------------------------------------------ another visit

func _changed() -> void:
	print("\n== matter: the second visit")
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
	p.place(Vector3(3.0, 0.05, 1.1), 0.0)
	Changes.apply(b, plan)
	var forced := await send(Hunter.State.INVESTIGATE, 20.0)
	t.check(forced.in and d._free, "and it breaks it loose as well", "%.1f s" % forced.seconds)
	Changes.apply(b, plan, true)
	h.global_position = b.nest_pos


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


## The next visit, from the start, in a building of its own. Last of all: it
## takes the place of the one every other check has been using.
func second_visit(tests: Node) -> void:
	t = tests
	print("\n== matter: starting over")
	t.main.queue_free()
	await t.frames(3)
	Game.forced_seed = 0
	for i in range(1, 40):
		Game.forced_seed = i
		var rng := RandomNumberGenerator.new()
		rng.seed = hash(i)
		if rng.randi() % Changes.KEY_SPOTS.size() == 2:
			break
	t.main = load("res://scenes/main.tscn").instantiate()
	t.add_child(t.main)
	await t.frames(30)
	b = Game.building
	var k := Changes.key_of(b)
	t.check(Game.run_seed == Game.forced_seed and k.global_position.y > Building.UP, "started over, the keys lie somewhere else", str(k.global_position))
	var stuck := 0
	for d: Draggable in b.doors.values():
		stuck += 0 if d._free else 1
	t.check(stuck == 1, "one door has rusted in", str(stuck))
	await t.sim(3.0)
	t.check(t.awake_in(b).is_empty(), "and the building is at rest", ", ".join(t.awake_in(b)))
	Game.forced_seed = -1


# ------------------------------------------------------------ cost

func _rest() -> void:
	print("\n== matter: what it costs")
	p.place(Vector3(4.5, 0.05, 11.0), 0.0)
	await t.sim(8.0)
	t.check(t.awake().is_empty(), "all of it lies still again", ", ".join(t.awake()))
	t.check(Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS) < 1.0, "the engine solves nothing", "%d active" % Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS))
	var d: Draggable = b.doors[&"kitchen"]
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
