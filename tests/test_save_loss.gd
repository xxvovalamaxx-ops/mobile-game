extends "res://tests/test_save.gd"
## What a crash, a full stop or a spoilt file can cost whoever plays: the second half of tests/test_save.gd.


func _all() -> void:
	await _often_enough()
	await _bad_files()


# ------------------------------------------------------------ how much can be lost

func _often_enough() -> void:
	print("\n== save: how much can be lost")
	_wipe()
	await _start()
	t.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	t.player.place(Vector3(4.5, 0.05, 11.0), 0.0)
	await t.sim(SaveGame.SPACING + 0.5)
	var most := 0.0
	var writes := saver.writes
	for i in 22 * 60:      # the wait it is about, and a little
		await t.frames(1)
		most = maxf(most, Game.now() - float(saver._kept_at[0]))
	t.check(writes >= 1 and most < 20.0, "standing still, never more than twenty seconds", "%.1f s, %d files" % [most, saver.writes - writes])
	print("     the game was held up for %.2f ms by the last one" % saver.took)
	writes = saver.writes
	t.player.place(Vector3(3.0, 0.05, 6.3), 0.0)
	await t.frames(int(SaveGame.SPACING * 60.0) + 4)
	t.check(saver.writes == writes + 1, "another room is written down soon after", str(saver.writes - writes))
	saver._finish()
	t.check(is_equal_approx(SaveFile.read(FILE).player.at.z, 6.3), "with you in it")
	m.overlays.open_pause()
	writes = saver.writes
	saver.save(true)
	await t.sim(1.0)
	saver.save(true)
	t.check(saver.writes <= writes + 1, "a paused game is not written over and over", str(saver.writes - writes))
	m.overlays.close_pause()


func _bad_files() -> void:
	print("\n== save: a bad file at the start")
	saver._finish()
	var good := SaveFile.read(FILE)
	SaveFile.write(good, FILE)
	SaveFile.write(good, FILE)
	_put(FileAccess.get_file_as_bytes(FILE).slice(0, 700))
	await _start()
	t.check(m.overlays._continue.visible and FileAccess.file_exists(FILE + ".damaged"), "damaged: the one before is offered", str(_names()))
	_forge(var_to_bytes(good), SaveFile.VERSION + 1)
	_forge(var_to_bytes(good), SaveFile.VERSION + 1, FILE + ".bak")
	await _start()
	t.check(Game.state == Game.State.PLAYING and not m.overlays._continue.visible, "none that can be read: a new game, and no crash", str(_names()))

	# Whole and ours, but nonsense inside, or from a building that has changed since.
	_wipe()
	var odd := good.duplicate(true)
	odd.plan = 1
	odd.player.at = Vector3(1.6, 0.05, 4.6)      # in the wall between the corridor and the exam room
	odd.player.pack = [&"no_such_thing", 4, &"bottle"]
	odd.hunter = {"state": "asleep", "at": 7, "suspicion": {4: "x"}}
	odd.director = []
	odd.gone = ["no such thing 1 2 3", 5]
	odd.changed = {"nothing 0 0 0": {}, "door 395 0 1400": {"value": "wide", "locked": 3}}
	odd.made = [{"kind": "loose", "is": {"item": &"no_such_thing"}}, {"kind": "what"}, 7, {"kind": "glass", "is": {"item": &"bottle", "lie": [[99, 1], [0]]}}]
	SaveFile.write(odd, FILE)
	await _start()
	var waited := 0
	while not t.b.nav_ready() and waited < 300:
		await t.frames(1)
		waited += 1
	_continue()
	m.overlays.close_pause()
	await t.sim(0.5)
	t.check(Game.state == Game.State.PLAYING and t.player.inventory == ([&"bottle"] as Array[StringName]), "nonsense in it is left out, the rest is played", str(t.player.inventory))
	t.check(t.player.is_on_floor() and absf(t.player.global_position.y) < 0.2 and absf(t.player.global_position.z - 4.6) > 0.35, "and nobody comes back inside a wall", str(t.player.global_position))

	# A run that stops the game each time it is taken up.
	saver.save(true)
	saver._kept_at = []
	saver.save(true)
	await t.sim(0.3)
	_put("xx".to_utf8_buffer(), FILE + ".trying")
	await _start()
	t.check(FileAccess.file_exists(FILE + ".damaged") and m.overlays._continue.visible and not FileAccess.file_exists(FILE + ".trying"), "a run that twice stopped the game is not tried again", str(_names()))
	_continue()
	m.overlays.close_pause()
	await t.sim(0.6)
