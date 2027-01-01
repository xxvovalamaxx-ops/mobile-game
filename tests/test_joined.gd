extends "res://tests/test_caught.gd"
## Checks that the extras about the one in the house are one life and not several (src/life, src/hunter/caught.gd,
## wants.gd, nose.gd, src/world/tracks.gd, src/free_hands/door_strain.gd): what its record says is what it does when it has
## you, and what it does goes back into its record, onto the floor and into the doors. Called by run_tests.gd (`t`) in games
## of its own; alone with `-- --skip-intro --only=joined`.

const ALL := "hands,strain,tracks,caught,alive,lives"
const HOME := "user://test_joined"

var n: Neighbours
var tr: Tracks


func run(tests: Node) -> void:
	t = tests
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	var was := Extras.forced
	var shown := Game.drag_shown
	for folder: String in [saves.DIR, HOME]:
		DirAccess.make_dir_recursive_absolute(folder)
	_wipe()
	Neighbours.forced = 41
	Neighbours.folder = HOME
	Lives.forced = Lives.number_of(&"seo")
	Game.drag_shown = true
	_record()
	await _arms()
	await _lets_go()
	await _takes_you()
	await _next_time()
	Game.drag_shown = shown
	Extras.forced = "none"
	await saves._start()
	saves.saver.forget()
	Neighbours.forced = -1
	Neighbours.folder = ""
	Lives.forced = -1
	_wipe()
	DirAccess.remove_absolute(saves.DIR)
	DirAccess.remove_absolute(HOME)
	Extras.forced = was


func _wipe() -> void:
	saves._wipe()
	for f in DirAccess.get_files_at(HOME):
		DirAccess.remove_absolute(HOME.path_join(f))


func start(_on: bool = true) -> void:
	Extras.forced = ALL
	await saves._start()
	_know()
	if t.main.lodger != null:
		t.main.lodger.set_physics_process(true)      # everybody is up
	n = Neighbours.now
	tr = b.water.tracks as Tracks
	while not b.nav_ready():
		await t.frames(1)
	await t.frames(30)
	Game.director.set_physics_process(false)
	h.set_physics_process(false)
	Game.state = Game.State.PLAYING
	p.input_locked = false


func _one(set_to: Dictionary) -> Life.Being:
	var one := Life.Being.new()
	for key: StringName in Neighbours.ORDINARY:
		one.set(key, Neighbours.ORDINARY[key])
	for key: StringName in set_to:
		one.set(key, set_to[key])
	return one


## What is told of it since the last time, by number.
func _told(what: int) -> int:
	return n.life.events.filter(func(e: Array) -> bool: return e[1] == what and e[2] == n.he.id).size()


func nose_knows() -> float:
	return h.nose.get(&"_known")


# ------------------------------------------------------------ its record, and what it does

func _record() -> void:
	print("\n== joined: its record says what it is like when it has you")
	var plain := HunterGenes.sound_hunter()
	var dice := RandomNumberGenerator.new()
	var w := Wants.new(dice)
	w.hunger = 0.6
	w.pain = 0.0
	w.bored = 0.3
	var genes := func(set_to: Dictionary) -> HunterGenes: return Neighbours.numbers(_one(set_to), plain)
	var tin := func(g: HunterGenes) -> float: return w.worth(&"can_beans", g)
	t.check(tin.call(genes.call({&"for_left": 0.95})) > tin.call(genes.call({&"for_left": 0.1})) + 0.2, "one that has lived on what was left behind gives more for a tin", "%.2f, one that has not %.2f" % [tin.call(genes.call({&"for_left": 0.95})), tin.call(genes.call({&"for_left": 0.1}))])
	t.check(tin.call(genes.call({})) == tin.call(plain), "an ordinary one what it always gave")
	h = t.hunter
	var was := h.genes
	h.genes = genes.call({&"person": 0.9})
	var somebody := w.price(h)
	h.genes = genes.call({&"person": 0.02})
	var nobody := w.price(h)
	h.genes = was
	t.check(somebody < nobody * 0.75, "one that is still somebody asks for less before it lets go", "%.2f, one that is not %.2f" % [somebody, nobody])
	t.check((genes.call({&"fear_noise": 0.9}) as HunterGenes).startle > (genes.call({&"fear_noise": 0.05}) as HunterGenes).startle * 1.5, "one that has learned to fear a bang is sooner made to think of something else")
	w.took = {&"can_beans": 4, &"rope": 1}
	w.paid = 3
	w.sleep_on_it(2)
	t.check(int(w.took[&"can_beans"]) == 3 and w.paid == 1, "after two nights it still knows what it had from you", str(w.took))
	w.sleep_on_it(12)
	t.check(w.took.is_empty() and w.paid == 0 and w.bored > 0.9, "after twelve more it has forgotten, and has nothing to do", "%s, %.2f" % [str(w.took), w.bored])


func _arms() -> void:
	print("\n== joined: a block knows whose arm it is")
	await start()
	n.set_process(false)
	var doors: RefCounted = load("res://tests/test_strain.gd").new()
	doors.t = t
	doors.b = b
	doors.p = p
	doors.h = h
	doors.w = Brawn.of(h)
	t.deafen(true)
	var d: DoorStrain = b.doors[&"flat_bed"]
	await doors.clear_way(d)
	var weak := {}
	for arms: float in [0.1, 0.95]:
		await doors.new_door(d)
		h.genes = Neighbours.numbers(_one({&"arms": arms}), HunterGenes.sound_hunter())
		var chair: FreeLoose = doors.wooden_chair()
		await doors.set_at(chair, d)
		doors.inside(d)
		n._look()
		var was := n.he.arms
		var blows := Brawn.of(h).blows
		var got: Dictionary = await doors.attack(d, Hunter.State.HUNT, chair)
		n._look()
		if arms > 0.5:
			t.check(got.in and not weak.in, "behind a chair that keeps a weak one out a strong one is through", "%.1f s; the weak one gave up after %.1f" % [got.seconds, weak.seconds])
			t.check(Brawn.of(h).blows - blows >= 3 and n.he.arms > was + 0.01, "and every blow makes its arm a little thicker", "%d blows: %.3f, was %.3f" % [Brawn.of(h).blows - blows, n.he.arms, was])
		weak = got
		await doors.clear_out([chair])
	# The others find the door as it was left.
	d.frame = 0.0
	n.write(true)
	var way := _way()
	t.check(way.door == 0.0, "what it tears out of the wall while you are here is out for the others as well", "%.2f of %.2f" % [way.door, way.was])
	await doors.new_door(d)
	t.deafen(false)


func _way() -> Life.Way:
	for way in n.life.ways:
		if n._door_between(way.a, way.b) == &"flat_bed":
			return way
	return null


# ------------------------------------------------------------ how it ends, and what stays of that

func _lets_go() -> void:
	print("\n== joined: it takes what you give, and that is not forgotten")
	await start()
	n.set_process(false)
	n.life.events.clear()
	mood(0.9, 0.0, 0.1)
	var he := n.he
	var was := [he.person, he.for_left, he.nerve]
	await grab(HALL, [&"keys", &"can_beans", &"family_photo"])
	await watch(holding, 4.0)
	c.hold_out()
	await watch(on_your_own, 6.0)
	t.check(c.ended == &"fed" and he.person > was[0] and he.for_left > was[1] and he.nerve <= was[2], "somebody gave it something: it is a little more of a person, and keener on tins", "%.3f, was %.3f; %.3f, was %.3f" % [he.person, was[0], he.for_left, was[1]])
	t.check(_told(Life.LET_GO) == 1 and _told(Life.FED_ON_YOU) == 0, "the diary says it let you go, and not that it kept what you had")
	n._look()
	t.check(is_equal_approx(he.food, 1.7 * (1.0 - c.wants.hunger)), "it has one stomach", "%.2f, hunger %.2f" % [he.food, c.wants.hunger])
	# Your prints lie right under its nose.
	h.set_physics_process(false)
	for i in 4:
		b.water.step(h.global_position + Vector3(0.2 * i, 0.0, 0.0), Vector3.RIGHT, Water.BOOT, 2.0)
	t.check(tr.along(h.global_position, 1.35, 0.1, -100.0) >= 0 and tr.along(h.global_position, 1.35, 0.1, nose_knows()) < 0, "and it does not turn round on your line: who made it, it has just let go")
	n._look()
	h._set_state(Hunter.State.SEARCH)
	n._look()
	h._set_state(Hunter.State.WANDER)
	n._look()
	t.check(_told(Life.LOST_YOU) == 0, "nobody was lost who was let go")


func _takes_you() -> void:
	print("\n== joined: dragged out, you leave a trail")
	await start()
	n.set_process(false)
	n.life.events.clear()
	tr.clear()
	mood(0.0, 0.0, 0.0)
	var he := n.he
	var was := [he.person, he.nerve]
	await grab(HALL, [&"keys", &"rope"])
	c.wants.took = {&"rope": 9}
	c.left = 2.0
	await watch(on_your_own, LONG)
	t.check(c.ended == &"out" and he.nerve > was[1] and he.person < was[0] and _told(Life.FED_ON_YOU) == 1, "bolder for it, and less of a person", "%s, %.3f, was %.3f" % [c.ended, he.nerve, was[1]])
	var marks: PackedInt32Array = []
	for i in tr._took.size():
		if tr._took[i] > 0.0 and tr._data[i].a >= Tracks.DRAGGED:
			marks.append(i)
	var nearest := INF
	var furthest := 0.0
	for k in marks.size():
		nearest = minf(nearest, tr.place(marks[k]).distance_to(pack_lying().global_position))
		furthest = maxf(furthest, tr.place(marks[k]).z)
	t.check(marks.size() > 8 and nearest < 1.2 and furthest > 11.0, "two lines in the dust from where your pack lies to the leaves behind the front door", "%d marks, the first %.2f m from it, the last at z %.1f" % [marks.size(), nearest, furthest])
	t.check(tr.along(tr.place(marks[marks.size() / 2]), 1.35, 0.1, nose_knows()) < 0, "which are no news to its nose: it made them")
	var kept := tr.to_save()
	var washed := str(tr._clean)
	tr.from_save(bytes_to_var(var_to_bytes(kept)))
	t.check(str(tr.to_save()) == str(kept) and str(tr._clean) == washed and washed.contains("1"), "and they are still there, the washed ones as well, when the run is taken up again", "%d marks" % (kept.which as Array).size())


func _next_time() -> void:
	print("\n== joined: and the next time you come")
	c.wants.took = {&"can_beans": 9}
	c.wants.paid = 4
	Game.time_inside = 60.0
	for way in n.life.ways:
		way.door = 0.0
	n.life.traces.clear()
	n.write(true)
	saves.saver.forget()
	await start()
	n.set_process(false)
	t.check(n.visit == 1 and int(c.wants.took.get(&"can_beans", 0)) > 2 and c.wants.paid > 0, "it is the same one: it knows what it has had from you", "%s, paid %d" % [str(c.wants.took), c.wants.paid])
	t.check(absf(c.wants.hunger - clampf(1.0 - n.he.food / 1.7, 0.0, 1.0)) < 0.02, "as hungry as its nights have left it", "%.2f" % c.wants.hunger)
	var least := 1.0
	for way in n.life.ways:
		var door := n._door_between(way.a, way.b)
		if door != &"":
			var d: DoorStrain = b.doors[door]
			least = minf(least, d.frame)
			if not is_equal_approx(d.frame, lerpf(Neighbours.WORN, 1.0, clampf(way.door / way.was, 0.0, 1.0))):
				least = 9.0
	t.check(least < 1.0 and least >= Neighbours.WORN - 0.001, "a door others have been through has less frame left to hold with", "%.2f at the least" % least)
	# What they eat is what this run's people left standing.
	var tins := _food_upstairs()
	for place in n.life.places:
		place.eaten = 2.0 if place.id == &"flat_living" else 0.0
	n._leave_things()
	await t.frames(3)
	t.check(Lives.at_home(b.seeds.lives) == &"seo" and tins > 4 and _food_upstairs() < tins, "and what they have eaten meanwhile was the food of whoever lived upstairs", "%d, there were %d" % [_food_upstairs(), tins])


func _food_upstairs() -> int:
	return b.loose.filter(func(l: Loose) -> bool:
		return is_instance_valid(l) and Items.has_tag(l.item_id, &"food") and t.g.room_at(l.global_position) == &"flat_living").size()
