extends RefCounted
## Checks for src/core/sfx.gd, acoustics.gd and dread.gd. Called by run_tests.gd
## (`t`) at the end of the playthrough, with the player and the building in place.

var t: Node


func run(tests: Node) -> void:
	t = tests
	t.deafen(true)
	await _takes()
	await _walls()
	await _rooms()
	await _dread()
	t.deafen(false)


func _takes() -> void:
	print("\n== sound: takes")
	var missing := 0
	for clip in Sfx.CLIPS:
		missing += 1 if Sfx.take_count(clip) == 0 else 0
	t.check(missing == 0, "every clip has at least one file", "%d missing" % missing)
	var few: PackedStringArray = []
	for clip: StringName in [&"step_tile", &"step_leaves", &"step_glass", &"step_water", &"hunter_step", &"thud", &"knock"]:
		if Sfx.take_count(clip) < 3:
			few.append("%s %d" % [clip, Sfx.take_count(clip)])
	t.check(few.is_empty(), "what is heard all the time has three takes at least", ", ".join(few))
	var last: AudioStream = null
	var repeats := 0
	var used := {}
	for i in 60:
		var s := Sfx.next_take(&"step_tile")
		repeats += 1 if s == last else 0
		used[s] = true
		last = s
	t.check(repeats == 0, "no take plays twice in a row", "%d of 60" % repeats)
	t.check(used.size() == Sfx.take_count(&"step_tile"), "and all of them get used", "%d" % used.size())
	t.check(is_zero_approx(Sfx._scatter(&"music_box_stop").x - 1.0), "the music box is never out of tune with itself")
	t.check((Sfx.stream(&"music_box_loop") as AudioStreamWAV).loop_mode == AudioStreamWAV.LOOP_FORWARD and (Sfx.stream(&"music_box_stop") as AudioStreamWAV).loop_mode == AudioStreamWAV.LOOP_DISABLED, "it plays round, and it runs down once")
	var pitches := {}
	var widest := 0.0
	for i in 20:
		var s: Vector2 = Sfx._scatter(&"step_tile")
		pitches[snappedf(s.x, 0.001)] = true
		widest = maxf(widest, absf(s.x - 1.0))
	t.check(pitches.size() > 5 and widest <= Sfx.SPREAD[&"step_tile"].x, "pitch is scattered, a little", "%.3f" % widest)
	await t.frames(1)


func _walls() -> void:
	print("\n== sound: walls")
	var b: Building = t.b
	var kitchen: Draggable = b.doors[&"kitchen"]
	kitchen.force_closed()
	t.player.place(Vector3(8.0, 0.05, 6.8), 0.0)
	await t.sim(0.5)
	var humming := b.draggables.filter(func(d: Draggable) -> bool: return d._loop != null and d._loop.playing and is_zero_approx(d._speed))
	t.check(humming.is_empty(), "a door or a key that stands still makes no sound", str(humming.map(func(d: Draggable) -> String: return d.display_name)))
	var ear: Vector3 = t.player.head_position()
	var here := Acoustics.path(t.g, Vector3(12.0, 1.0, 6.8), ear)
	var open := Acoustics.path(t.g, Vector3(4.0, 1.0, 9.5), ear)
	var shut := Acoustics.path(t.g, Vector3(12.5, 1.0, 11.0), ear)
	var above := Acoustics.path(t.g, Vector3(13.5, Building.UP + 0.1, 6.8), Vector3(13.0, 1.6, 6.8))
	t.check(is_zero_approx(here.k) and is_zero_approx(here.db), "a sound in your room arrives whole")
	t.check(open.k < 0.35, "an open doorway barely dulls it", "%.2f" % open.k)
	t.check(shut.k > 0.6 and shut.db < -8.0, "a shut door does", "%.2f, %.1f dB, %.0f Hz" % [shut.k, shut.db, Acoustics.cutoff_hz(shut.k)])
	t.check(Acoustics.cutoff_hz(above.k) < 1200.0, "only the weight of a step comes through the ceiling", "%.0f Hz" % Acoustics.cutoff_hz(above.k))
	# The engine fades its shelf out up close; ours has to survive that.
	var near_cut := Acoustics.shelf_db(1.0, 0.5) * (1.0 - 0.5)
	var far_cut := Acoustics.shelf_db(1.0, 0.05) * (1.0 - 0.05)
	t.check(absf(near_cut - far_cut) < 0.1 and near_cut < -15.0, "a wall cuts the same near and far", "%.1f / %.1f dB" % [near_cut, far_cut])

	Sfx.play_at(&"thud", Vector3(12.5, 1.0, 11.0), 0.0)
	var one: AudioStreamPlayer3D = Sfx._emitters.back().player
	t.check(one.bus == &"Elsewhere" and one.unit_size < 1.5, "a thud in the shut kitchen comes from elsewhere", "%s, unit %.2f" % [one.bus, one.unit_size])
	Sfx.play_at(&"thud", Vector3(6.0, 1.0, 6.8), 0.0)
	one = Sfx._emitters.back().player
	t.check(one.bus == &"World" and is_equal_approx(one.unit_size, 3.0), "one beside you does not")
	var voices := Sfx._emitters.size()
	Sfx.play_at(&"drip", Vector3(2.0, Building.UP, 2.0), -52.0, 1.0, 2.0)
	t.check(Sfx._emitters.size() == voices, "what cannot be heard costs no voice")

	# Something humming in the kitchen while the door opens: a glide, not a step.
	var spot := Node3D.new()
	b.add_child(spot)
	spot.global_position = Vector3(12.0, 1.4, 9.5)
	var loop := Sfx.make_loop(spot, &"slide_loop", 3.0)
	loop.volume_db = -6.0
	loop.play()
	await t.sim(0.5)
	# Not simply the newest voice: a tin still rolling somewhere may have added its own.
	var hear := {}
	for e in Sfx._emitters:
		if e.player == loop:
			hear = e.hear
	var was: float = hear.k
	var biggest := 0.0
	var prev := was
	kitchen.value = 1.6
	kitchen._apply()
	for i in 60:
		await t.frames(1)
		biggest = maxf(biggest, absf(float(hear.k) - prev))
		prev = hear.k
	t.check(hear.k < was - 0.3, "opening the door clears it", "%.2f to %.2f" % [was, hear.k])
	t.check(biggest < 0.15, "without a jump", "%.3f in one frame" % biggest)
	kitchen.force_closed()
	spot.queue_free()
	await t.frames(3)
	var left := 0
	for e in Sfx._emitters:
		left += 1 if e.player == loop else 0
	t.check(left == 0, "a loop that is gone is forgotten")


func _rooms() -> void:
	print("\n== sound: rooms")
	var spots := {
		&"lobby": Vector3(4.5, 0.05, 11.0), &"corridor": Vector3(8.0, 0.05, 6.8), &"store": Vector3(13.0, 0.05, 3.0),
	}
	var wet := {}
	var size := {}
	var biggest := 0.0
	for id: StringName in spots:
		t.player.place(spots[id], 0.0)
		var prev := Sfx._reverb.wet
		for i in 150:
			await t.frames(1)
			biggest = maxf(biggest, absf(Sfx._reverb.wet - prev))
			prev = Sfx._reverb.wet
		wet[id] = Sfx._reverb.wet
		size[id] = Sfx._reverb.room_size
	var got := "lobby %.2f, corridor %.2f, store %.2f" % [wet[&"lobby"], wet[&"corridor"], wet[&"store"]]
	t.check(wet[&"lobby"] > wet[&"corridor"] + 0.05 and wet[&"corridor"] > wet[&"store"] + 0.05, "each room answers in its own way", got)
	t.check(size[&"lobby"] > 0.8 and size[&"store"] < 0.2, "a hall and a cupboard", "%.2f / %.2f" % [size[&"lobby"], size[&"store"]])
	t.check(biggest < 0.03, "and they fade into each other", "%.3f in one frame" % biggest)
	var untuned := RoomGraph.new()
	untuned.add_room(&"closet", [AABB(Vector3.ZERO, Vector3(2, 2.5, 2))])
	untuned.add_room(&"church", [AABB(Vector3.ZERO, Vector3(12, 9, 20))])
	t.check(Acoustics.space(untuned, &"church").wet > Acoustics.space(untuned, &"closet").wet + 0.1, "a room nobody tuned gets a tail from its size")


func _dread() -> void:
	print("\n== sound: dread")
	var d := Sfx.dread
	t.player.place(Vector3(4.5, 0.05, 11.0), 0.0)
	# A hum the test controls, in the same room.
	var mouth := Node3D.new()
	t.b.add_child(mouth)
	mouth.global_position = Vector3(7.5, 1.5, 10.0)
	var hum := Sfx.make_loop(mouth, &"hum_loop", 4.5)
	hum.play()
	hum.volume_db = -6.0
	await t.sim(3.0)
	t.check(d.hush < 0.05, "while it hums the building breathes", "%.2f" % d.hush)
	t.check(d.near > 0.6, "and you can feel it is close", "%.2f" % d.near)
	hum.volume_db = -80.0
	await t.sim(0.4)
	t.check(d.hush > 0.9, "its hum stops, and so does everything", "%.2f" % d.hush)
	t.check(Sfx._air_gains[0].volume_db < -20.0, "the room tone is gone", "%.0f dB" % Sfx._air_gains[0].volume_db)
	t.check(not d._bed.playing or d._bed.volume_db < -50.0, "and the bed under it", "%.0f dB" % d._bed.volume_db)
	hum.volume_db = -6.0
	await t.sim(7.0)
	t.check(d.hush < 0.05, "it comes back slowly once the hum does", "%.2f" % d.hush)
	Sfx.play_at(&"shriek", mouth.global_position, -20.0)
	hum.volume_db = -80.0
	await t.sim(0.5)
	t.check(d.hush < 0.3, "a cry is not a silence", "%.2f" % d.hush)
	# Far away behind walls.
	mouth.global_position = Vector3(14.5, 1.5, 1.0)
	hum.volume_db = -6.0
	await t.sim(6.0)
	hum.volume_db = -80.0
	await t.sim(0.5)
	t.check(d.hush < 0.3, "a hum too far to hear cannot stop", "%.2f" % d.hush)
	await t.sim(3.0)
	Game.tension = 0.0
	d._process(5.0)
	var calm := d._bed_level
	Game.tension = 0.9
	d._process(5.0)
	t.check(d._bed_level > calm * 3.0, "the bed rises with tension", "%.2f to %.2f" % [calm, d._bed_level])
	# What it costs, with the hunter and one more voice sounding.
	hum.volume_db = -6.0
	var began := Time.get_ticks_usec()
	for i in 600:
		Sfx._process(1.0 / 60.0)
	print("     sound engine: %.0f us a frame on this machine" % ((Time.get_ticks_usec() - began) / 600.0))
	mouth.queue_free()
	for e in Sfx._emitters:
		if e.player == t.hunter._hum:
			d.follow(t.hunter._hum, e.hear)
	# The building never settles the same way twice.
	# One in five has nothing following it; every one that does must be its own.
	var ways := {}
	var spoken := 0
	for i in 40:
		Sfx._later.clear()
		Sfx._settle_on(Vector3(12, 2.8, 2.5), -8.0, 7.0)
		var shape := ""
		for x in Sfx._later:
			shape += "%s %.2f %.2f;" % [x.clip, x.at - Sfx._clock, x.pitch]
		if shape != "":
			spoken += 1
			ways[shape] = true
	Sfx._later.clear()
	t.check(spoken > 10 and ways.size() == spoken, "no two settles are alike", "%d of %d" % [ways.size(), spoken])
