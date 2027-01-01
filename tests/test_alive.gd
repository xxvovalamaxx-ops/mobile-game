extends RefCounted
## Checks for the extra "Life that goes on" (src/life): first whole blocks that live for sixty nights with nobody there, then
## the game with one of them around it. Called by run_tests.gd (`t`) in games of its own; alone with `-- --skip-intro --only=alive`.

const BLOCKS := 20
const NIGHTS := 60
const DIR := "user://test_life"

var t: Node
var b: Building
var h: Hunter
var saves: RefCounted


func run(tests: Node) -> void:
	t = tests
	_sixty_nights()
	_what_is_used()
	_three_things()
	_kept()
	_numbers()
	var was := Extras.forced
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	DirAccess.make_dir_recursive_absolute(DIR)
	saves._wipe()
	_wipe()
	await _first_time_in()
	await _taken_up_again()
	await _the_next_time()
	await _switched_off()
	_wipe()
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	DirAccess.remove_absolute(DIR)
	Neighbours.forced = -1
	Neighbours.folder = ""
	Extras.forced = was


func _wipe() -> void:
	for f in DirAccess.get_files_at(DIR):
		DirAccess.remove_absolute(DIR.path_join(f))


# ------------------------------------------------------------ with nobody there

## The one part of build or bent in which two of them are furthest apart.
static func apart(x: Life.Being, y: Life.Being) -> float:
	var a := x.shape()
	var c := y.shape()
	var most := 0.0
	for i in a.size():
		most = maxf(most, absf(a[i] - c[i]))
	return most


func _sixty_nights() -> void:
	print("\n== alive: a block, sixty nights, nobody there")
	var from := Time.get_ticks_msec()
	var living := 0
	var least := 999
	var most_of_a_kind := 0.0
	var most_of_a_line := 0.0
	var alike := 9.0
	var changed := 0
	var said := 0
	var written := ""
	for block in BLOCKS:
		var w := Life.begin(1000 + block)
		var diary := LifeDiary.new()
		var lines: PackedStringArray = []
		var start := w.beings.duplicate()
		var was: Array[PackedFloat32Array] = []
		for one: Life.Being in start:
			was.append(one.shape())
		for night in NIGHTS:
			w.nights(1)
			lines.append_array(diary.tell(w))
		var left: Array[Life.Being] = []
		for one in w.beings:
			if not one.dead:
				left.append(one)
		least = mini(least, left.size())
		if left.size() >= 10:
			living += 1
		var kinds := {}
		var from_whom := {}
		for i in left.size():
			kinds[left[i].lives_on()] = int(kinds.get(left[i].lives_on(), 0)) + 1
			from_whom[left[i].line] = int(from_whom.get(left[i].line, 0)) + 1
			for j in i:
				alike = minf(alike, apart(left[i], left[j]))
		most_of_a_kind = maxf(most_of_a_kind, float(kinds.values().max()) / left.size())
		most_of_a_line = maxf(most_of_a_line, float(from_whom.values().max()) / left.size())
		for i in start.size():
			var is_now: PackedFloat32Array = (start[i] as Life.Being).shape()
			for k in is_now.size():
				if absf(is_now[k] - was[i][k]) > 0.2:
					changed += 1
					break
		said += lines.size()
		if block == 0:
			written = "\n".join(lines)
	var took := (Time.get_ticks_msec() - from) / 1000.0
	t.check(took < 60.0, "%d blocks live through %d nights in under a minute" % [BLOCKS, NIGHTS], "%.1f s" % took)
	t.check(living >= 18, "life is still there", "in %d of %d, %d at the fewest" % [living, BLOCKS, least])
	t.check(most_of_a_kind <= 0.6, "nothing takes the block over: no way of living has more than six in ten", "%.0f%% at most" % (most_of_a_kind * 100.0))
	t.check(most_of_a_line <= 0.6, "and no family either", "%.0f%% at most" % (most_of_a_line * 100.0))
	t.check(alike > 0.05, "no two of those who are left are alike", "the two most alike differ by %.2f" % alike)
	t.check(changed > BLOCKS * Life.FIRST * 0.8, "and hardly one is what it was on the first night", "%d of %d" % [changed, BLOCKS * Life.FIRST])
	t.check(said > BLOCKS * 200 and written.length() > 2000 and not written.contains("{") and not written.contains("one of them "), "the diary tells it in whole sentences", "%d lines in all" % said)
	if OS.get_cmdline_user_args().has("--tell"):
		print(written)

	# As dear as it ever gets.
	var best := INF
	var fewest := Life.MOST
	for go in 12:      # the machine has other things to do as well: the best of twelve is what a step costs
		var full := Life.begin(3 + go, Life.MOST)
		full.listening = true
		var began := Time.get_ticks_usec()
		for i in Life.SHARE * 6:
			full.step()
		best = minf(best, float(Time.get_ticks_usec() - began) / (Life.SHARE * 6))
		fewest = mini(fewest, full.beings.size())
	t.check(best < 200.0 and fewest > Life.MOST * 0.8, "a step costs under 0.2 ms with two hundred of them", "%.3f ms" % (best / 1000.0))


## One alone on a block where nothing else lives.
func _alone(where: StringName, set_to: Dictionary = {}) -> Array:
	var w := Life.new(5)
	var one := Life.Being.new()
	for key: StringName in set_to:
		one.set(key, set_to[key])
	w.add(one, w.place(where))
	return [w, one]


func _what_is_used() -> void:
	print("\n== alive: what a body does, it becomes")
	var dark := Life.Being.new()
	var light := Life.Being.new()
	for turn in 400:
		dark.feel(0.0)
		light.feel(0.8)
	t.check(dark.eyes < 0.05 and light.eyes > 0.8, "eyes that never see light close up, eyes that do stay open", "%.2f and %.2f" % [dark.eyes, light.eyes])
	for turn in 400:
		dark.feel(0.8)
	t.check(dark.eyes < 0.2, "and what has closed up does not simply open again", "%.2f" % dark.eyes)

	# Two of the same, on two blocks: the one has forgotten what a handle is.
	var arms: Array[float] = []
	var broke := 0
	for person: float in [0.1, 0.9]:
		var got := _alone(&"flat_living", {&"person": person, &"arms": 0.4})
		var w: Life = got[0]
		var one: Life.Being = got[1]
		var way := w.places[one.at].ways[0]
		for go in 40:
			if one._through(w, way) and one.at != w.place(&"flat_living"):
				w.put(one, w.place(&"flat_living"))
				way.door = way.was      # somebody has mended it
		arms.append(one.arms)
		if person < 0.5:
			broke = one.doors
		else:
			t.check(one.doors == 0, "whoever knows handles breaks no doors", str(one.doors))
	t.check(broke > 0 and arms[0] > arms[1] + 0.05, "an arm that breaks doors gets thicker", "%d doors: %.2f, none: %.2f" % [broke, arms[0], arms[1]])

	var got := _alone(&"cellar", {&"arms": 0.8, &"legs": 0.8, &"jaw": 0.8, &"nose": 0.8})
	(got[1] as Life.Being).kept_in = true
	for night in 40:
		(got[1] as Life.Being)._nightly(got[0])
	t.check((got[1] as Life.Being).arms < 0.3 and (got[1] as Life.Being).legs < 0.3, "and what is not used goes", "arms %.2f, legs %.2f" % [got[1].arms, got[1].legs])


## Two in one room, many times over. What happened: [took, shared, went].
func _meet(mine: Dictionary, theirs: Dictionary) -> Array[int]:
	var out: Array[int] = [0, 0, 0]
	for go in 200:
		var w := Life.new(go + 1)
		var a := Life.Being.new()
		var o := Life.Being.new()
		for key: StringName in mine:
			a.set(key, mine[key])
		for key: StringName in theirs:
			o.set(key, theirs[key])
		w.add(a, 0)
		w.add(o, 0)
		w.listening = true
		while not a._meet(w, w.places[0]):
			pass
		var fought := w.noises.any(func(n: Array) -> bool: return n[2] == Life.FIGHTS)
		out[0 if fought else (1 if a.friend == o.id else 2)] += 1
	return out


func _three_things() -> void:
	print("\n== alive: when two of them meet")
	var hungry := _meet({&"food": 0.1, &"person": 0.05, &"for_others": 0.8, &"nerve": 0.8, &"bulk": 0.8, &"arms": 0.8}, {&"bulk": 0.2, &"arms": 0.2})
	var kind := _meet({&"food": 1.8, &"person": 0.9, &"for_others": 0.05, &"nerve": 0.2}, {&"food": 0.4, &"person": 0.8})
	var weak := _meet({&"food": 1.0, &"bulk": 0.1, &"arms": 0.1, &"fear_others": 0.9, &"nerve": 0.1, &"person": 0.2}, {&"bulk": 0.9, &"arms": 0.9, &"jaw": 0.9})
	t.check(hungry[0] > 150, "one that is hungry and strong takes", "took %d, shared %d, went %d" % hungry)
	t.check(kind[1] > 150, "one that is still somebody, and has enough, shares", "took %d, shared %d, went %d" % kind)
	t.check(weak[2] > 150, "one that is small and has been hurt goes out of the way", "took %d, shared %d, went %d" % weak)


func _kept() -> void:
	print("\n== alive: kept and taken up again")
	var w := Life.begin(12)
	w.nights(9)
	var data := w.to_save()
	t.check(SaveFile.is_plain(data), "a block is plain numbers and words")
	var again := Life.from_save(bytes_to_var(var_to_bytes(data)))
	t.check(again != null and str(again.to_save()) == str(data), "written and read, it is the same block")
	w.nights(5)
	again.nights(5)
	t.check(str(w.to_save()) == str(again.to_save()), "and the same things happen in it afterwards")
	t.check(Life.from_save({}) == null and Life.from_save({"beings": [[1, 2]], "places": [], "ways": []}) == null, "what is not a block is not taken for one")


func _numbers() -> void:
	print("\n== alive: a record makes a hunter")
	var plain := HunterGenes.sound_hunter()
	var one := Life.Being.new()
	for key: StringName in Neighbours.ORDINARY:
		one.set(key, Neighbours.ORDINARY[key])
	var g := Neighbours.numbers(one, plain)
	var same := true
	for key: StringName in [&"hearing", &"smell", &"speed", &"persistence", &"territorial", &"door_patience", &"strength", &"appetite", &"startle", &"greed"]:
		same = same and is_equal_approx(g.get(key), plain.get(key))
	t.check(same, "an ordinary one is the hunter the game has always had")
	one.ears = 1.0
	one.arms = 1.0
	var keen := Neighbours.numbers(one, plain)
	t.check(keen.hearing > g.hearing * 1.2 and keen.door_patience < g.door_patience * 0.6, "better ears hear more, thicker arms are through a door sooner", "%.2f, %.1f s" % [keen.hearing, keen.door_patience])
	one.legs = 1.0
	one.bulk = 0.0
	var quick := Neighbours.numbers(one, plain)
	var after_you := Hunter.SPEED_HUNT * quick.speed * 1.12
	t.check(quick.speed > g.speed and after_you < t.player.speed_for(1.0), "and the quickest there can be, furious, is still slower than somebody who runs", "%.2f m/s against %.2f" % [after_you, t.player.speed_for(1.0)])


# ------------------------------------------------------------ around the game

func _start(on: String = "alive") -> Neighbours:
	Extras.forced = on
	Neighbours.folder = DIR
	await saves._start()
	b = t.b
	h = t.hunter
	while not b.nav_ready():
		await t.frames(1)
	return Neighbours.now


func _hold(on: bool) -> void:
	h.set_physics_process(not on)
	Game.director.set_physics_process(not on)


func _first_time_in() -> void:
	print("\n== alive: the first time in")
	Neighbours.forced = 77
	var n := await _start()
	t.check(n != null and n.lives and n.life.night() == Neighbours.BEFORE and n.visit == 0, "the block has lived for a while before anybody comes", "%d nights, %d of them" % [n.life.night(), n.life.beings.size()])
	t.check(h.state == Hunter.State.DORMANT and h.global_position.distance_to(b.nest_pos) < 0.3 and (b.doors[&"kitchen"] as Draggable).value == 0.0, "the first time in is the house as it has always been")
	var g := h.genes
	t.check(g.hearing > 0.7 and g.hearing < 1.31 and g.speed > 0.86 and g.speed < 1.14 and not is_equal_approx(g.hearing * g.speed * g.persistence, 1.0), "the one in here has its numbers from its record", "hears %.2f, runs %.2f, keeps at it %.2f, smells %.2f, a door takes it %.1f s" % [g.hearing, g.speed, g.persistence, g.smell, g.door_patience])
	Game.state = Game.State.PLAYING
	_hold(true)
	t.deafen(true)
	var step := n.life.steps
	await t.sim(Neighbours.STEP * 4.0 + 0.5)
	t.check(n.life.steps - step == 4, "while you play the block takes a step every few seconds", str(n.life.steps - step))

	# Somebody opens the front door.
	for one in n.life.beings.slice(0, 6):
		if one != n.he and not one.dead:
			n.life.put(one, n.life.place(&"flat_bed"))
	b.entry_door.value = 0.5
	b.entry_door._apply()
	await t.sim(1.2)
	var inside := 0
	for one in n.life.beings:
		if one != n.he and not one.dead and n.life.places[one.at].house and not n.life.places[one.at].hollow:
			inside += 1
	t.check(inside == 0 and n.life.guest, "the front door opens, and whoever was in the rooms gets out of them", "%d still there" % inside)
	b.entry_door.force_closed()
	t.player.place(Vector3(3.0, 0.05, 6.3), 0.0)
	await t.sim(6.0)
	t.check(n.heard > 0, "and you hear them go", "%d sounds" % n.heard)
	n.heard = 0
	for i in 960:      # four minutes of it, without the rest of the game
		n._process(0.25)
		for voice in n._voices:
			voice.stop()
	inside = 0
	for one in n.life.beings:
		if one != n.he and not one.dead and n.life.places[one.at].house and not n.life.places[one.at].hollow:
			inside += 1
	var seen: Array[String] = []
	for one in n.said:
		var at: Vector3 = one.at
		if at.y > -0.5 and at.y < Building.TOP + 0.2 and at.z < 18.0:
			seen.append("%s at %.1v" % [one.clip, at])
	t.check(inside == 0 and seen.is_empty(), "nobody comes back while you are in here, and nothing is ever heard where you could look at it", str(seen))
	t.check(n.heard > 4 and n.heard < 200, "in four minutes they are heard now and then", "%d sounds" % n.heard)

	# What happens to it in here is its own from now on.
	var ears := n.he.ears
	h.state = Hunter.State.WANDER
	n._look()
	h._stun(h.global_position)
	n._look()
	t.check(n.he.ears < ears * 0.95 and n.he.hurt_by == Life.BANG and n.he.shuns == n.he.at, "a bang beside it costs it hearing, and it remembers where", "%.2f, was %.2f" % [n.he.ears, ears])
	h._set_state(Hunter.State.WANDER)
	var nerve := n.he.nerve
	Game.time_inside = 60.0
	Game.caught.emit(1)
	t.check(n.he.nerve > nerve, "getting you makes it bolder")
	Game.state = Game.State.PLAYING
	saves.saver.save(true)
	n.write(true)
	var text := FileAccess.get_file_as_string(DIR.path_join(LifeDiary.FILE))
	t.check(text.contains("Night ") and text.contains("Somebody came in at the front door") and not text.contains("{"), "the diary is a file of plain sentences", "%d bytes" % text.length())


func _taken_up_again() -> void:
	var before := Neighbours.now.life.steps
	var ears := Neighbours.now.he.ears
	var n := await _start()
	t.check(absi(n.life.steps - before) < 4 and is_equal_approx(n.he.ears, ears) and n.visit == 0, "a run taken up again finds the block as it was left", "%d steps, was %d" % [n.life.steps, before])


func _the_next_time() -> void:
	print("\n== alive: the next time in")
	saves.saver.forget()
	Game.time_inside = 60.0
	var n := Neighbours.now
	var nights := n.life.night()
	for p in n.life.places:
		if p.id == &"kitchen":
			p.left = 3.0
	var g := h.genes
	n = await _start()
	_hold(true)
	t.check(n.visit == 1 and n.life.night() >= nights + Neighbours.LEAST, "between two visits whole nights go by", "%d more" % (n.life.night() - nights))
	var room := Game.graph.room_at(h.global_position)
	t.check(Game.graph.rooms.has(room) and room != &"lobby" and room != &"outside" and (h.state == Hunter.State.DORMANT) == n.he.asleep, "it is where its record has it, asleep or not", "%s, %s" % [room, "asleep" if n.he.asleep else "up"])
	t.check(not is_equal_approx(h.genes.hearing, g.hearing), "and no longer quite the one you met", "hears %.3f, heard %.3f" % [h.genes.hearing, g.hearing])

	# A door they broke hangs open, with hands on it as big as theirs.
	var kitchen: Draggable = b.doors[&"kitchen"]
	kitchen.force_closed()
	var from := n.life.place(&"corridor")
	n.life.traces.clear()
	n.life.traces.append([1, Life.BROKE, n.life.place(&"kitchen"), from, 3, 0.9, 0.9, 0.1])
	n._shown.clear()
	for p in n.life.places:
		p.eaten = 2.0 if p.id == &"kitchen" else 0.0
	var tins := _food_in(&"kitchen")
	n._leave_things()
	for mark: Array in n._shown:
		n._mark_door(mark)
	await t.frames(3)
	t.check(kitchen.open_fraction() > 0.3, "a door somebody broke stands open", "%.2f" % kitchen.value)
	var hands := kitchen.get_node_or_null(^"Hands") as MeshInstance3D
	var box := hands.mesh.get_aabb() if hands != null else AABB()
	t.check(hands != null and box.position.x >= 0.0 and box.end.x <= kitchen.leaf_size.x and box.position.y > 0.0 and box.end.y < kitchen.leaf_size.y and hands.mesh.surface_get_array_len(0) <= 60, "with their marks on it, and none beside it", str(box))
	t.check(_food_in(&"kitchen") < tins and _food_in(&"kitchen") >= tins - 2, "and something to eat is gone", "%d, there were %d" % [_food_in(&"kitchen"), tins])
	t.check(b.entry_door.value == 0.0 and (b.doors[&"store"] as Draggable).locked, "the front door and the storeroom are left alone")


func _food_in(room: StringName) -> int:
	var count := 0
	for n in b.find_children("*", "StaticBody3D", true, false):
		var p := n as Pickup
		if p != null and not p.is_queued_for_deletion() and Items.has_tag(p.item_id, &"food") and Game.graph.room_at(p.global_position) == room:
			count += 1
	return count


func _switched_off() -> void:
	print("\n== alive: switched off")
	saves.saver.forget()
	var left := FileAccess.get_file_as_bytes(DIR.path_join(Neighbours.FILE))
	await _start("none")
	t.check(Neighbours.now == null and h.genes.hearing == 1.0 and h.genes.speed == 1.0 and h.state == Hunter.State.DORMANT and h.global_position.distance_to(b.nest_pos) < 0.3, "with the switch off it is the hunter it always was")
	t.check(FileAccess.get_file_as_bytes(DIR.path_join(Neighbours.FILE)).size() > 0 and not left.is_empty(), "and the block is still on the disk for when it is on again")
	saves.saver.forget()
