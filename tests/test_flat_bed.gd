extends RefCounted
## Checks for the bedroom (dress_flat_bed.gd), the music box (music_box.gd) and what the
## hunter does when it hears it. Called by run_tests.gd (`t`) after the playthrough.

const TABLE := Vector3(14.75, Building.UP + 0.05, 0.47)      # where you stand to reach the box

var t: Node
var b: Building
var h: Hunter
var p: Player


func run(tests: Node) -> void:
	t = tests
	b = t.b
	h = t.hunter
	p = t.player
	Game.director.set_physics_process(false)
	h.set_physics_process(false)
	h.global_position = b.nest_pos
	for id: StringName in [&"flat_front", &"flat_living", &"flat_bed"]:
		b.doors[id].value = 1.5
		b.doors[id]._apply()
	await t.frames(5)
	await _room()
	await _wound()
	await _lured()
	await _carried()
	h.set_physics_process(false)
	h.tune_until = -1.0
	h.global_position = b.nest_pos


func _box() -> MusicBox:
	for l in b.loose:
		if is_instance_valid(l) and not l.is_queued_for_deletion() and l.item_id == &"music_box":
			return l.get_node_or_null(^"MusicBox") as MusicBox
	return null


func _room() -> void:
	print("\n== the bedroom")
	var toys: Array[Loose] = []
	var shoes := 0
	for l in b.loose:
		if is_instance_valid(l) and b.graph.room_at(l.global_position) == &"flat_bed":
			if String(l.item_id).begins_with("toy_"):
				toys.append(l)
			shoes += 1 if l.item_id == &"small_shoe" else 0
	toys.sort_custom(func(x: Loose, y: Loose) -> bool: return x.global_position.z < y.global_position.z)
	var gaps: Array[float] = []
	for i in range(1, toys.size()):
		gaps.append(toys[i].global_position.z - toys[i - 1].global_position.z)
	t.check(toys.size() == 4 and gaps.size() == 3 and gaps[1] > gaps[0] * 1.8 and gaps[1] > gaps[2] * 1.8, "four toys sit in a row with room for a fifth", str(gaps))
	t.check(toys.all(func(l: Loose) -> bool: return l.global_position.y > Building.UP + 0.5), "and they are still sitting there", str(toys.map(func(l: Loose) -> float: return snappedf(l.global_position.y - Building.UP, 0.01))))
	t.check(shoes == 2, "a pair of small shoes", str(shoes))
	# Everything that opens does, and nothing in the way to it is solid.
	var opened := 0
	var stuck := ""
	for d in b.draggables:
		if String(d.name).begins_with("Wardrobe_") or String(d.name).begins_with("Bed_"):
			var was := d.value
			d.begin_grab(d.handle_world(), false)
			for i in 40:
				d.request((0.03 if d.mode == Draggable.Mode.HINGE else 0.006) * (1.0 if was < (d.min_value + d.max_value) * 0.5 else -1.0))
				await t.frames(1)
			d.end_grab()
			if absf(d.value - was) > 0.08:
				opened += 1
			else:
				stuck += " " + d.name
			d.value = was
			d._apply()
	t.check(opened == 12, "two wardrobe doors and ten drawers move", "%d%s" % [opened, stuck])
	for id: StringName in [&"music_box", &"silver_locket", &"winter_gloves", &"torch_battery", &"hairbrush", &"small_shoe", &"toy_doll", &"toy_bear"]:
		t.check(Loose.item_mass(id) < 0.7 and Items.build_visual(id).find_children("*", "MeshInstance3D", true, false).size() > 0, "%s has a weight and a shape of its own" % id, "%.3f kg" % Loose.item_mass(id))


func _wound() -> void:
	print("\n== the music box")
	var m := _box()
	t.check(m != null, "it stands on the dressing table", str(m.global_position) if m != null else "")
	if m == null:
		return
	p.place(TABLE, -PI * 0.5)
	await t.frames(20)
	var aim: Vector3 = m._key.global_position
	p.look_at_from_position(p.global_position, Vector3(aim.x, p.global_position.y, aim.z))
	p._pitch = -atan2(p.cam.global_position.y - aim.y, Vector2(aim.x - p.cam.global_position.x, aim.z - p.cam.global_position.z).length())
	p._head.rotation.x = p._pitch
	await t.frames(4)
	t.deafen(true)
	t.heard.clear()
	var at := p.cam.unproject_position(aim)
	t.check(p.touch_begin(at) and p.grabbed == m._key, "a thumb finds its key", str(p.pick(at).get("node")))
	p.touch_end()
	await t.frames(2)
	t.check(m.notches == 1, "a tap winds it one notch", str(m.notches))
	p.touch_begin(at)
	for i in 100:
		m._key.request(0.05)
		await t.frames(1)
	t.check(m.notches == MusicBox.NOTCHES, "and it takes three, no more", str(m.notches))
	t.check(not m.playing, "it cannot play while the key is held")
	var loud: float = t.loudest_heard(&"wind")
	t.check(loud > 0.5 and loud < 15.0, "winding it is a small noise", "%.0f" % loud)
	p.touch_end()
	await t.sim(0.8)
	t.check(m.playing, "let go, and it plays")
	var from := Game.now()
	while not m.over() and Game.now() - from < 50.0:
		await t.frames(6)
	t.check(Game.now() - from > 12.0 and Game.now() - from < 38.0, "for twenty seconds or so", "%.1f s" % (Game.now() - from))
	# Nobody can count on when it is over.
	var long: Array[float] = []
	var afters := 0
	m.set_physics_process(false)
	for k in 12:
		m.dice.seed = 100 + k
		m.notches = 3
		m._start()
		var went := 0.0
		var after := false
		while not m.over() and went < 60.0:
			m._physics_process(0.05)
			went += 0.05
			after = after or m._hush > 0.0
		long.append(snappedf(went, 0.1))
		afters += 1 if after else 0
	m.set_physics_process(true)
	t.check(long.max() - long.min() > 3.0 and long.max() < 45.0 and long.min() > 11.0, "it never runs down the same way twice", str(long))
	t.check(afters > 1 and afters < 11, "and sometimes there is one more note", "%d of 12" % afters)
	h.tune_until = -1.0
	t.deafen(false)


func _lured() -> void:
	var m := _box()
	if m == null:
		return
	print("     tune at the nest %5.1f, in the lobby %5.1f, the corridor %5.1f, against a threshold of %.1f" % [t.level_at(m.global_position, MusicBox.LOUDNESS, b.nest_pos + Vector3.UP * 1.5),
		t.level_at(m.global_position, MusicBox.LOUDNESS, Vector3(4.5, 1.5, 11.0)), t.level_at(m.global_position, MusicBox.LOUDNESS, Vector3(8.0, 1.5, 6.4)), h.threshold()])
	t.check(t.level_at(m.global_position, MusicBox.LOUDNESS, Vector3(4.0, Building.UP + 1.5, 6.8)) > Hunter.BASE_THRESHOLD, "the tune carries through the flat's open doors to the upper hall")
	# It is after you: in the flat's hall, and you are beside the box with nowhere to go.
	h.set_physics_process(true)
	h.global_position = Vector3(11.6, Building.UP + 0.02, 6.3)
	h.enraged = 0.0
	h.tune_until = -1.0      # it stood still through the last tune and may not know that it is over
	p.place(Vector3(14.70, Building.UP + 0.05, 0.10), -PI * 0.5)
	await t.frames(3)
	h.last_heard_pos = p.global_position
	h.last_heard_time = Game.now()
	h._begin_hunt(p.global_position)
	await t.frames(12)
	t.check(h.state == Hunter.State.HUNT, "it is hunting", str(h.state))
	m.wind()
	m.wind()
	m.wind()
	m.let_go()
	var caught := Game.catches
	await t.sim(1.4)
	t.check(m.playing and h.state == Hunter.State.WANDER and h.tune_until > 0.0, "the tune takes it out of the hunt", "state %d" % h.state)
	var top := 0.0
	var was := h.global_position
	for i in 480:
		await t.frames(1)
		top = maxf(top, Vector2(h.velocity.x, h.velocity.z).length())
	t.check(h.global_position.distance_to(was) > 1.0 and top < Hunter.SPEED_WANDER * 1.05, "it comes slowly", "%.1f m, at most %.2f m/s" % [h.global_position.distance_to(was), top])
	var near := 9.0
	while m.playing or m._ending > 1.0:
		await t.frames(6)
		near = minf(near, Vector2(h.global_position.x - m.global_position.x, h.global_position.z - m.global_position.z).length())
	t.check(near < 1.6 and h.state == Hunter.State.LISTEN, "and stands by the box, listening", "%.2f m, state %d" % [near, h.state])
	# Close enough to touch, and it does not.
	p.global_position = h.global_position + Vector3(0.0, 0.0, -0.5)
	NoiseBus.emit_noise(p.global_position, 30.0, &"step", p, true)
	await t.frames(20)
	t.check(Game.catches == caught and h.state == Hunter.State.LISTEN and Game.playing(), "it lets you stand beside it while there is music", "state %d" % h.state)
	p.place(Vector3(12.4, Building.UP + 0.05, 0.7), 0.0)
	while not m.over():
		await t.frames(1)
	var quiet := Game.now()
	while h.tune_until > 0.0 and Game.now() - quiet < 8.0:
		await t.frames(1)
	t.check(absf(Game.now() - quiet - Hunter.TUNE_SILENCE) < 0.8, "three silent seconds follow", "%.1f s" % (Game.now() - quiet))
	t.check(h.state == Hunter.State.HUNT or h.state == Hunter.State.SEARCH, "then it remembers that you are there", "state %d" % h.state)
	h.set_physics_process(false)
	await t.frames(2)


func _carried() -> void:
	var m := _box()
	if m == null:
		return
	h.global_position = b.nest_pos
	p.inventory.clear()
	p.has_pack = true
	var box := m.body
	m.hold()
	while m.wind():
		pass
	m._wait = 99.0
	p._collect_loose(box)
	await t.frames(3)
	t.check(p.has_item(&"music_box") and _box() == null, "it can be picked up and carried", str(p.inventory))
	t.check(MusicBox.kept == 3, "and stays wound in the pack", str(MusicBox.kept))
	p.place(Vector3(4.0, Building.UP + 0.05, 6.6), PI * 0.5)
	p._pitch = -0.9
	p._head.rotation.x = -0.9
	await t.frames(6)
	p.throw_item()
	await t.sim(3.5)
	var there := _box()
	t.check(there != null and b.graph.room_at(there.global_position) != &"flat_bed", "put down in another room it is a music box still", str(there.global_position) if there != null else "gone")
	if there != null:
		t.check(there.sounding(), "and plays what was left in the spring", "%d notches" % there.notches)
		there._silence()
		there.notches = 0
