class_name Neighbours
extends Node
## The extra "Life that goes on": the block (life.gd) as it touches the house you walk through.
##
## The records live on in slow steps, one every few seconds while you play and whole nights at once between two visits.
## One of them has a body, the one that hunts you: its numbers, its moods and the marks it leaves are its record's, and
## what happens to it in here goes back into that record. The others you never meet. They leave the rooms when the front
## door opens; after that they are steps over the ceiling, something under the floor, a noise from across the street, and
## what they did in the rooms while nobody was there.
##
## It draws nothing of its own but the marks on the doors, and does its work once a second.

const FILE := "block.save"
const STEP := 3.0                # s of play from one step of the world to the next
const WRITE := 180.0             # s between two copies on the disk
const BEFORE := 24               # nights the block has lived when somebody comes for the first time
const LEAST := 2                 # and between two visits, at least; one more for each real day away
const MOST := 30
const WORN := 0.55               # what is left of a door frame, at most, when somebody has been through it without the handle
const COUNTS := 20.0             # s inside before it was a visit (as in visits.gd)
const ORDINARY := {&"arms": 0.45, &"legs": 0.42, &"jaw": 0.4, &"hide": 0.5, &"ears": 0.7, &"eyes": 0.0, &"nose": 0.4, &"bulk": 0.5, &"nerve": 0.4, &"person": 0.3,
	&"for_grows": 0.4, &"for_left": 0.5, &"for_small": 0.5, &"for_others": 0.5, &"fear_light": 0.3, &"fear_noise": 0.3, &"fear_others": 0.3, &"rhythm": 0.15}

const VOICES := 4
const THROUGH := 0.85            # how much of a wall there always is between you and them (Acoustics.THROUGH)
const PEACE := Vector2(16.0, 52.0)       # s of quiet after one of them was heard: what lives in a wall knows to keep still
const HOLES := [Vector3(7.85, 6.2, 6.3), Vector3(4.5, 6.2, 11.25)]      # you can look up through these, so nobody walks past them
const HOLE := 3.4
const MARKS := "res://assets/textures/ward/marks.png"
const MARK := preload("res://src/shaders/hands_on_door.gdshader")
const DOORS := {&"corridor kitchen": &"kitchen", &"flat_hall flat_living": &"flat_living", &"flat_bed flat_hall": &"flat_bed"}      # by the alphabet

static var now: Neighbours
static var forced := -1          # tests: the block that grows from this number, and time goes by in it
static var folder := ""          # tests: keep it there
static var _ink: ShaderMaterial

var life: Life
var he: Life.Being               # the one with a body
var diary := LifeDiary.new()
var visit := 0                   # how many times somebody has really been in here before
var lives := false               # false: a picture or a test; the block stands still and touches nothing
var heard := 0                   # noises of theirs you could have heard (tests read this)
var said: Array[Dictionary] = [] # the last of them: { clip, at, db }

var _main: Node
var _path := ""                  # empty: not kept
var _shown: Array[Array] = []    # the marks on the doors, this visit
var _haunts := {}                # rooms it has had dealings with you in
var _since := 0.0
var _unwritten := 0.0
var _task := -1
var _state := -1
var _door: Object
var _blows := 0                  # shoulders put into doors, of those its record knows
var _paid := false               # it let you go for something, and is not looking for you
var _listened := -100.0
var _entered := false
var _quiet := 10.0
var _to_say: Array[Dictionary] = []      # { clip, at, db, pitch, in }
var _voices: Array[AudioStreamPlayer3D] = []
var _dice := RandomNumberGenerator.new() # its own: what you hear of them never changes how a run plays out


## Called by main.gd when everything of the run stands and nothing has moved yet.
static func begin(main: Node) -> void:
	var n := Neighbours.new()
	n.name = "Neighbours"
	n._main = main
	main.add_child(n)
	n._move_in()


func _enter_tree() -> void:
	now = self


func _exit_tree() -> void:
	write(true)
	if now == self:
		now = null


# ------------------------------------------------------------ the block, as it is found

func _move_in() -> void:
	var chance := forced
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--block="):
			chance = int(arg.get_slice("=", 1))
	lives = chance >= 0 or not OS.get_cmdline_user_args().has("--skip-intro")
	set_process(lives)
	if not lives:      # tests and pictures get the one that has always been there
		life = Life.begin(1)
		he = _the_one(0.0)
		he.held = true
		return
	if folder != "" or (forced < 0 and _main.save_path != ""):
		_path = (folder if folder != "" else "user://").path_join(FILE)
	var kept := SaveFile.read(_path) if _path != "" else {}
	var again := not (_main.saver as SaveGame).kept.is_empty()       # a run taken up again: no time has gone by
	if not kept.is_empty():
		life = Life.from_save(SaveFile.field(kept, "life", {}))
	if life != null:
		he = life.by_id(SaveFile.field(kept, "he", -1))
		visit = SaveFile.field(kept, "visit", 0)
		_haunts = SaveFile.field(kept, "haunts", {}).duplicate()
		if Caught.now != null and not again:      # a run taken up again brings its own
			Caught.now.wants.from_save(SaveFile.field(kept, "wants", {}))
		for one: Variant in SaveFile.field(kept, "shown", []):
			if one is Array and (one as Array).size() == 8:
				_shown.append(one)
	else:
		life = Life.begin(chance if chance >= 0 else randi())
		again = false
	if he == null:
		he = _the_one(0.07)
	he.kept_in = true
	diary.always = he.id
	if not again:
		var nights := BEFORE
		if not kept.is_empty():
			nights = clampi(LEAST + int((Time.get_unix_time_from_system() - SaveFile.field(kept, "when", 0.0)) / 86400.0), LEAST, MOST)
			visit += 1 if SaveFile.field(kept, "been", false) else 0
		_nights(nights)
		if Caught.now != null:
			Caught.now.wants.sleep_on_it(nights)
	he.held = true
	life.listening = true
	life.sky = _daylight()
	_dice.randomize()
	_bend(_main.hunter)
	for door: Array in _shown:
		_mark_door(door)
	NoiseBus.noise_emitted.connect(_on_noise)
	if Caught.now != null:
		Caught.now.over.connect(_on_over)
	else:
		Game.caught.connect(func(_count: int) -> void: _on_over(&"cut"))
	for i in VOICES:
		var p := AudioStreamPlayer3D.new()
		p.bus = &"Elsewhere"
		p.max_distance = Sfx.MAX_DISTANCE
		add_child(p)
		_voices.append(p)
	var every := Timer.new()
	every.wait_time = 1.0
	every.timeout.connect(_look)
	add_child(every)
	every.start()
	write()


## A record for the body there is. `off`: how far from ordinary it may be.
func _the_one(off: float) -> Life.Being:
	var b := Life.Being.new()
	for key: StringName in ORDINARY:
		b.set(key, clampf(float(ORDINARY[key]) + (life.rng.randfn(0.0, off) if off > 0.0 and key != &"eyes" else 0.0), 0.0, 1.0))
	b.called = "the one from the nest"
	b.kept_in = true
	b.said = 2      # it never had eyes
	return life.add(b, life.place(&"ward"))


## The nights nobody was here, and what is left of them in the rooms.
func _nights(count: int) -> void:
	he.held = false
	life.guest = false
	life.listening = false
	life.sky = -1.0
	life.traces.clear()
	for p in life.places:
		p.eaten = 0.0
	life.nights(count)
	# And on to the hour it is out there: by day most of them are asleep.
	var round := life.rng.randi_range(1, 3) if _daylight() > 0.5 else life.rng.randi_range(4, Life.ROUNDS - 1)
	for i in round * Life.SHARE + 1:
		life.step()
	_shown.clear()
	if visit > 0:      # the first time in is always the same house: its opening is directed
		_leave_things()
		_where_it_is(_main.hunter)


# ------------------------------------------------------------ the one with a body

## `x` against what is ordinary, as a factor: `least` at 0, 1 where it is ordinary, `most` at 1.
static func _more(x: float, ordinary: float, least: float, most: float) -> float:
	return lerpf(least, 1.0, x / maxf(ordinary, 0.01)) if x < ordinary else lerpf(1.0, most, (x - ordinary) / (1.0 - ordinary))


## Its numbers. An ordinary one gets exactly those its kind has always had (hunter_genes.gd), and none is ever out of reach:
## the fastest is still slower than somebody who runs.
static func numbers(b: Life.Being, plain: HunterGenes) -> HunterGenes:
	var o := ORDINARY
	var g := plain.duplicate() as HunterGenes
	g.hearing = plain.hearing * _more(b.ears, o[&"ears"], 0.72, 1.3)
	g.smell = plain.smell * _more(b.nose, o[&"nose"], 0.7, 1.4)
	g.speed = plain.speed * clampf(_more(b.legs, o[&"legs"], 0.92, 1.07) * _more(b.bulk, o[&"bulk"], 1.03, 0.94), 0.88, 1.05)
	g.persistence = plain.persistence * _more(b.nerve, o[&"nerve"], 0.7, 1.4)
	g.territorial = clampf(plain.territorial + 0.5 * (b.fear_others - o[&"fear_others"]) + 0.4 * (b.person - o[&"person"]), 0.1, 0.95)
	g.door_patience = plain.door_patience * _more(b.arms, o[&"arms"], 1.35, 0.5)
	g.strength = plain.strength * _more(b.arms, o[&"arms"], 0.8, 1.3)
	g.appetite = plain.appetite * _more(b.for_left, o[&"for_left"], 0.6, 1.4)
	g.startle = plain.startle * _more(b.fear_noise, o[&"fear_noise"], 0.7, 1.6)
	# Whoever is still somebody knows what sharing is. Nerve asks for more.
	g.greed = plain.greed * _more(b.person, o[&"person"], 1.25, 0.7) * _more(b.nerve, o[&"nerve"], 0.9, 1.2)
	return g


func _bend(h: Hunter) -> void:
	h.genes = numbers(he, h.genes)
	for room: Variant in _haunts:
		if Game.graph.rooms.has(room):
			h.suspicion[room] = SaveFile.field(_haunts, room, 0.0)
	if he.shuns >= 0 and Game.graph.rooms.has(life.places[he.shuns].id):
		h.suspicion[life.places[he.shuns].id] = -1.2      # director.gd: it hardly ever goes there
	if Caught.now != null and (_main.saver as SaveGame).kept.is_empty():
		Caught.now.wants.hunger = clampf(1.0 - he.food / 1.7, 0.0, 1.0)
		Caught.now.wants.pain = clampf(1.0 - he.flesh, 0.0, 1.0)


## Asleep where it sleeps now, or up and about.
func _where_it_is(h: Hunter) -> void:
	var where := life.places[he.home if he.asleep else he.at].id
	if where == &"lobby":      # not behind the door you come in by
		where = &"corridor"
	if where != &"ward" or not he.asleep:
		var spots := (Game.graph.rooms[where] as RoomGraph.Room).wander_points
		h.global_position = spots[life.rng.randi() % spots.size()] + Vector3.UP * 0.05
	if not he.asleep:
		life.note(Life.WOKE, he, -1, he.at)
		h._set_state(Hunter.State.WANDER)
		h._idle_time = 3.0


## Once a second: what it is doing, for its record.
func _look() -> void:
	var h := Game.hunter
	if h == null or not (Game.playing() or Game.state == Game.State.CAUGHT):
		return
	var at := life.place(Game.graph.room_at(h.global_position))
	if at >= 0 and at != he.at:
		life.put(he, at)
		he.legs += 0.004 * (1.0 - he.legs)
	he.asleep = h.state == Hunter.State.DORMANT
	if h.state != _state:
		if h.state == Hunter.State.STUNNED:
			# A bang right beside it. Ears that good pay for it.
			he.ears *= 0.9
			he.fear_noise += 0.15 * (1.0 - he.fear_noise)
			he.hurt_by = Life.BANG
			he.shuns = he.at
			he.shuns_for = 40
			he.wounds += 1
			life.note(Life.STUNNED, he, -1, he.at)
		elif h.state == Hunter.State.HUNT:
			he.legs += 0.01 * (1.0 - he.legs)
			_paid = false
		elif h.state == Hunter.State.WANDER and _state in [Hunter.State.HUNT, Hunter.State.SEARCH] and not _paid:
			he.nerve = maxf(0.0, he.nerve - 0.02)
			life.note(Life.LOST_YOU, he, -1, he.at)
		_state = h.state
	if h.last_heard_time > _listened:
		_listened = h.last_heard_time
		he.ears += 0.004 * (1.0 - he.ears)
	if h._door != null and h._door != _door:
		he.arms += 0.02 * (1.0 - he.arms)
		he.doors += 1
	_door = h._door
	var arm: Object = h.get(&"brawn")      # with free hands on, a door can hold, and then it takes more than a handle
	if arm != null:
		he.arms += 0.01 * (int(arm.get(&"blows")) - _blows) * (1.0 - he.arms)
		_blows = arm.get(&"blows")
	if Caught.now != null:
		he.food = 1.7 * (1.0 - Caught.now.wants.hunger)
		he.flesh = clampf(1.0 - Caught.now.wants.pain, 0.12, 1.0)
	life.sky = _daylight()
	if not _entered and (Game.building.entry_door.open_fraction() > 0.03 or Game.graph.is_inside(Game.player.global_position)):
		_entered = true
		_somebody_came()


## It has had you, and this is what came of it: somebody it takes from makes it bolder, somebody who gives makes it a little
## more of a person. Either way it is its own doing that changes it.
func _on_over(how: StringName) -> void:
	match how:
		&"out", &"cut":
			he.nerve += 0.06 * (1.0 - he.nerve)
			he.person *= 0.97
			if Caught.now == null:      # else its stomach is in wants.gd, and what you carried lies where it fell
				he.food = minf(Life.FULL, he.food + 0.5)
			life.note(Life.FED_ON_YOU, he, -1, he.at)
		&"fed", &"pack":
			_paid = true
			he.person += 0.05 * (1.0 - he.person)
			if Caught.now.keeps.any(func(id: StringName) -> bool: return Items.has_tag(id, &"food")):
				he.for_left += 0.05 * (1.0 - he.for_left)
				he.ate_left += 0.3
			life.note(Life.LET_GO, he, -1, he.at)
		&"noise":      # a bang is told by what it does to it (_look)
			he.fear_noise += 0.05 * (1.0 - he.fear_noise)
			he.nerve = maxf(0.0, he.nerve - 0.02)


static func _daylight() -> float:
	return smoothstep(-0.05, 0.3, Heavens.sun_dir.y) if Heavens.on else (1.0 if Night.is_day() else 0.0)


# ------------------------------------------------------------ time

func _process(delta: float) -> void:
	if not Game.playing():
		return
	_since += delta
	_unwritten += delta
	_quiet = maxf(0.0, _quiet - delta)
	if _since >= STEP:
		_since -= STEP
		life.step()
		if life.steps % Life.SHARE == 0:
			he.pass_time(life)
		for noise in life.noises:
			_make_heard(noise[0], noise[1], noise[2])
	if not _to_say.is_empty():
		_speak(delta)
	if _unwritten >= WRITE:
		write()


## The front door has moved. Whoever was in the rooms is on its way out of them, and that is not silent.
func _somebody_came() -> void:
	var gone := life.clear_rooms()
	for i in mini(gone.size(), 3):
		_walk(gone[i], life.places[gone[i].at].id, 0.25 + 1.3 * i, true)
	if not gone.is_empty():
		_quiet = _dice.randf_range(PEACE.x, PEACE.y)


# ------------------------------------------------------------ what you hear of the others

## Where a place is, for the ear: over the ceilings, under the floors, out in front, or across the street. INF: nowhere just now.
func _spot(id: StringName) -> Vector3:
	match id:
		&"roof":
			for attempt in 8:
				var at := Vector3(_dice.randf_range(0.8, 15.2), Building.TOP + 0.5, _dice.randf_range(0.0, 13.2))
				if HOLES.all(func(hole: Vector3) -> bool: return Vector2(at.x - hole.x, at.z - hole.z).length() > HOLE):
					return at
			return Vector3(13.0, Building.TOP + 0.5, 11.0)
		&"cellar":
			return Vector3(_dice.randf_range(0.8, 15.2), -1.2, _dice.randf_range(0.0, 13.2))
		&"drain":
			return Vector3(_dice.randf_range(2.0, 14.0), -1.6, _dice.randf_range(16.0, 21.0))
		&"yard", &"street", &"bus", &"lot":      # you would see that there is nobody
			return Vector3(_dice.randf_range(-12.0, 26.0), 0.3, _dice.randf_range(19.0, 34.0)) if Game.graph.is_inside(Game.player.global_position) else Vector3.INF
		&"shop", &"shop_back", &"across", &"across_up", &"garage", &"wash_house":
			return Vector3(_dice.randf_range(-18.0, 32.0), 1.5, _dice.randf_range(38.0, 46.0))
	return Vector3.INF


func _make_heard(where: int, who: Life.Being, which: int) -> void:
	var big := which == Life.BREAKS or which == Life.FIGHTS
	# While it is after you there is nothing else in the world, and small things keep still long after any noise.
	if _to_say.size() > 0 or Game.tension > 0.75 or (_quiet > 0.0 and not (big and _quiet < PEACE.x)):
		return
	var id := life.places[where].id
	var at := _spot(id)
	if not at.is_finite() or (at.z > 18.0 and not big):
		return
	var weight := lerpf(-13.0, -3.0, who.bulk)
	match which:
		Life.WALKS, Life.RUNS:
			_walk(who, id, 0.0, which == Life.RUNS)
		Life.POUNCES:
			_walk(who, id, 0.0, true, _dice.randi_range(2, 3))
			_say_later(&"rustle", at, weight + 2.0, 0.9, 0.7)
		Life.RUMMAGES:
			var t := 0.0
			for i in _dice.randi_range(2, 5):
				_say_later([&"scrape", &"clunk", &"tin", &"rustle", &"clink"][_dice.randi() % 5], at + _nearby(0.5), weight - _dice.randf_range(0.0, 7.0), _dice.randf_range(0.75, 1.0), t)
				t += _dice.randf_range(0.35, 2.4)
		Life.BREAKS:
			var t := 0.0
			for i in _dice.randi_range(2, 4):
				_say_later(&"thud", at, 2.0 + 6.0 * who.arms, lerpf(1.0, 0.72, who.bulk), t)
				t += _dice.randf_range(0.8, 1.9)
			_reaches_it(at, 34.0 + 12.0 * who.arms)
		Life.FIGHTS:
			var t := 0.0
			for i in _dice.randi_range(3, 7):
				_say_later([&"thud", &"knock", &"scrape", &"clunk"][_dice.randi() % 4], at + _nearby(1.0), _dice.randf_range(-4.0, 3.0), _dice.randf_range(0.7, 1.0), t)
				t += _dice.randf_range(0.12, 0.8)
			_reaches_it(at, 36.0)
	_quiet = _dice.randf_range(PEACE.x, PEACE.y)


func _nearby(reach: float) -> Vector3:
	return Vector3(_dice.randf_range(-reach, reach), 0.0, _dice.randf_range(-reach, reach))


## A few steps from here to there: how heavy and how far apart they are is a matter of build.
func _walk(who: Life.Being, id: StringName, after: float, fast: bool, count: int = 0) -> void:
	var from := _spot(id)
	if not from.is_finite() or from.z > 18.0:
		return
	var way := Vector3.RIGHT.rotated(Vector3.UP, _dice.randf() * TAU) * lerpf(0.45, 0.85, who.legs)
	var every := lerpf(0.42, 0.25, who.legs) if fast else lerpf(1.1, 0.7, who.legs)
	var t := after
	for i in count if count > 0 else _dice.randi_range(4, 9):
		var at := from + way * i
		at.x = clampf(at.x, 0.5, 15.5)
		at.z = clampf(at.z, -0.3, 13.6) if id != &"drain" else at.z
		if id == &"roof" and HOLES.any(func(hole: Vector3) -> bool: return Vector2(at.x - hole.x, at.z - hole.z).length() < HOLE - 0.6):
			break
		_say_later(&"hunter_step", at, lerpf(-12.0, -2.0, who.bulk) + (3.0 if fast else 0.0), lerpf(1.25, 0.8, who.bulk), t)
		# The odd one stops halfway, and listens.
		t += every * _dice.randf_range(0.8, 1.25) + (_dice.randf_range(0.8, 2.6) if not fast and _dice.randf() < 0.12 else 0.0)


func _say_later(clip: StringName, at: Vector3, db: float, pitch: float, wait: float) -> void:
	_to_say.append({"clip": clip, "at": at, "db": db, "pitch": pitch, "in": wait})


func _speak(delta: float) -> void:
	for i in range(_to_say.size() - 1, -1, -1):
		var one := _to_say[i]
		one["in"] -= delta
		if one["in"] <= 0.0:
			_to_say.remove_at(i)
			_say(one)


## There is always a slab or a wall between: Sfx only knows of those between the rooms, so what is over a room's own ceiling is muffled here.
func _say(one: Dictionary) -> void:
	var voice: AudioStreamPlayer3D
	for p in _voices:
		if not p.playing:
			voice = p
			break
	if voice == null or Sfx.take_count(one.clip) == 0:
		return
	var hear := Sfx.occlusion(one.at)
	var k := maxf(float(hear.k), THROUGH)
	voice.stream = Sfx.next_take(one.clip)
	voice.global_position = one.at
	voice.pitch_scale = one.pitch * _dice.randf_range(0.94, 1.06)
	voice.unit_size = 4.0 * db_to_linear(minf(float(hear.db), -4.0) * 0.6)
	voice.volume_db = one.db + _dice.randf_range(-1.5, 1.5) + Sfx.HUSH_DB * Sfx.dread.hush
	voice.attenuation_filter_cutoff_hz = Acoustics.cutoff_hz(k)
	var ear := get_viewport().get_camera_3d()
	var away: float = ear.global_position.distance_to(one.at) if ear != null else 10.0
	voice.attenuation_filter_db = Acoustics.shelf_db(k, Acoustics.voice_gain(voice.volume_db, away, voice.unit_size, voice.max_db, voice.max_distance))
	voice.play()
	heard += 1
	said.append(one)
	if said.size() > 60:
		said.remove_at(0)


## Loud enough for the one in here to lift its head as well.
func _reaches_it(at: Vector3, loud: float) -> void:
	if at.z < 18.0:
		NoiseBus.emit_noise(at, loud, &"other", self, false)


## And what you do reaches them. Whoever has learned to fear a bang gets away from under it.
func _on_noise(ev: Dictionary) -> void:
	if not ev.by_player or float(ev.loudness) < 45.0 or not Game.playing():
		return
	var p := life.places[life.place(&"roof" if (ev.pos as Vector3).y > Building.UP - 0.3 else &"cellar")]
	p.loud = maxf(p.loud, float(ev.loudness) / 100.0)
	for b: Life.Being in p.who.duplicate():
		if life.rng.randf() < b.fear_noise * p.loud and _to_say.is_empty() and b.leave(life):
			b.asleep = false
			_walk(b, p.id, _dice.randf_range(0.3, 0.9), true)


# ------------------------------------------------------------ what you find of them

## The door of the house between two of the places, if there is one.
func _door_between(a: int, c: int) -> StringName:
	var pair := [String(life.places[a].id), String(life.places[c].id) if c >= 0 else ""]
	pair.sort()
	return DOORS.get(StringName("%s %s" % pair), &"")


## A door that has been broken open hangs in a frame that has less to hold with (door_strain.gd), and the other way round:
## what is torn out of it while you are in here is how the others find it.
func _frames(into_the_rooms: bool) -> void:
	for way in life.ways:
		var door := _door_between(way.a, way.b)
		var d: Draggable = Game.building.doors.get(door)
		if d == null or d.get(&"frame") == null:
			continue
		if into_the_rooms:
			d.call(&"wear", lerpf(WORN, 1.0, clampf(way.door / way.was, 0.0, 1.0)))
			continue
		var left: float = d.get(&"frame")
		if left <= 0.0 and way.door > 0.0:
			he.doors += 1
			way.broken += 1
			life.note(Life.BROKE, he, he.doors, way.b, way.a)
		way.door = minf(way.door, way.was * clampf(inverse_lerp(WORN, 1.0, left), 0.0, 1.0))


## What they did in the rooms, done to the rooms: doors, something to eat that is gone, and hands on what they broke.
func _leave_things() -> void:
	var last := {}
	for trace in life.traces:
		var door := _door_between(trace[2], trace[3])
		if door != &"":
			last[door] = trace
	for door: StringName in last:
		var trace: Array = last[door]
		var d: Draggable = Game.building.doors[door]
		if d.state == &"rusted":      # the extra "Later visits" has had this one stuck for years
			continue
		if trace[1] == Life.BROKE:
			d.value = (d.max_value if d.max_value > -d.min_value else d.min_value) * life.rng.randf_range(0.35, 0.95)
		else:
			d.value = 0.0
		d._apply()
		var mark := trace.duplicate()
		mark[0] = String(door)
		_shown.append(mark)
	_frames(true)
	# It goes to its own bed at night and through every door on the way there.
	if he.doors > 0 and not last.has(&"flat_living"):
		_shown.append(["flat_living", Life.BROKE, he.at, -1, he.id, he.bulk, he.arms, he.person])
	# And something to eat is gone: a tin from where the house keeps them, or off the table of whoever lived up there (lives.gd).
	var hungry := 2
	var larder: Array[Node3D] = []
	for n in Game.building.find_children("*", "StaticBody3D", true, false):
		if n is Pickup and not (n as Pickup).is_pack and Items.has_tag((n as Pickup).item_id, &"food"):
			larder.append(n)
	for l in Game.building.loose:
		if is_instance_valid(l) and Items.has_tag(l.item_id, &"food"):
			larder.append(l)
	for one in larder:
		var room := life.place(Game.graph.room_at(one.global_position))
		if hungry == 0 or room < 0 or life.places[room].eaten <= 0.35:
			continue
		life.places[room].eaten -= 0.35
		hungry -= 1
		if one is Loose:
			Game.building.loose.erase(one)
		one.queue_free()


## Hands where it pushed and nails where it could not: as big as the one that did it, and as high as it could reach.
func _mark_door(mark: Array) -> void:
	var d: Draggable = Game.building.doors.get(StringName(String(mark[0])))
	if d == null:
		return
	var bulk := clampf(mark[5], 0.0, 1.0)
	var arms := clampf(mark[6], 0.0, 1.0)
	var person := clampf(mark[7], 0.0, 1.0)
	var r := RandomNumberGenerator.new()
	r.seed = hash([mark[0], mark[4], int(arms * 1000.0)])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var size := lerpf(0.2, 0.46, bulk * 0.5 + arms * 0.5)
	var high := lerpf(0.75, 1.62, bulk * 0.4 + arms * 0.6)
	for face: float in [1.0, -1.0]:
		var out := Vector3.BACK * face
		var right := Vector3.RIGHT * face
		var lift := d.leaf_size.z * 0.5 + 0.004
		for i in 2 + roundi(arms * 3.0):
			# What still knows about handles puts its hand near one; the rest is all over the door.
			var nails := r.randf() < 0.75 - person
			var which := 14 + r.randi() % 2 if nails else (r.randi() % 6 if person > 0.35 else 6 + r.randi() % 6)
			var half := size * (r.randf_range(1.0, 1.6) if nails else r.randf_range(0.9, 1.1)) * 0.5
			var edge := half * 1.36      # turned a little, its corners reach further
			var at := Vector3(clampf(lerpf(r.randf_range(0.2, 0.9), 0.78, person) * d.leaf_size.x, edge, d.leaf_size.x - edge),
				clampf(high + r.randf_range(-0.35, 0.25), edge + 0.05, d.leaf_size.y - edge - 0.05), 0.0) + out * lift
			lift += 0.0004
			var turn := r.randf_range(-0.5, 0.5)
			var u := right.rotated(out, turn) * half
			var v := Vector3.UP.rotated(out, turn) * half
			var cell := Vector2(which % 4, which / 4) * 0.25
			var mirrored := r.randf() < 0.5
			for c: Vector2 in [Vector2(-1, -1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1), Vector2(-1, 1), Vector2(1, 1)]:
				st.set_normal(out)
				st.set_uv(cell + Vector2((-c.x if mirrored else c.x) * 0.5 + 0.5, 0.5 - c.y * 0.5) * 0.25)
				st.add_vertex(at + u * c.x + v * c.y)
	var mi := MeshInstance3D.new()
	mi.name = "Hands"
	mi.mesh = st.commit()
	if _ink == null:
		_ink = ShaderMaterial.new()
		_ink.shader = MARK
		_ink.set_shader_parameter(&"noise_tex", Mats.noise())
		_ink.set_shader_parameter(&"albedo_tex", load(MARKS))
		_ink.set_shader_parameter(&"strength", 0.95)
	mi.material_override = _ink
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 9.0
	d.add_child(mi)


# ------------------------------------------------------------ kept between visits

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_GO_BACK_REQUEST, NOTIFICATION_WM_CLOSE_REQUEST]:
		write(true)


## The block and its diary, on the disk. The diary is for us: life_diary.txt beside the saved run.
func write(at_once: bool = false) -> void:
	_unwritten = 0.0
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	if _path == "" or life == null:
		return
	if is_instance_valid(Game.hunter):
		_haunts.clear()
		for room: StringName in Game.hunter.suspicion:
			_haunts[room] = float(Game.hunter.suspicion[room]) * 0.6
		_frames(false)
	var data := {
		"life": life.to_save(), "he": he.id, "visit": visit, "been": Game.time_inside > COUNTS, "when": Time.get_unix_time_from_system(),
		"shown": _shown.duplicate(true), "haunts": _haunts.duplicate(),
	}
	if Caught.now != null:
		data["wants"] = Caught.now.wants.to_save()
	var lines := diary.tell(life)
	if at_once:
		_put_down(data, lines)
	else:
		_task = WorkerThreadPool.add_task(_put_down.bind(data, lines))


func _put_down(data: Dictionary, lines: PackedStringArray) -> void:
	if SaveFile.write(data, _path) != OK:
		push_warning("The block was not saved")
	LifeDiary.write(lines, _path.get_base_dir())
