extends RefCounted
## Checks for how moving, being heard and being hunted feel: src/ui/hud.gd,
## src/player/player.gd, src/hunter/. Called by run_tests.gd (`t`).

var t: Node


func run(tests: Node) -> void:
	t = tests
	await _running()
	await _quiet()
	await _letting_go()
	_waking()


## Top speed reached while the thumb is held `reach` reference pixels from where it landed.
func _push(reach: float, seconds: float) -> float:
	var player: Player = t.player
	player.place(Vector3(2.0, 0.05, 6.3), -PI * 0.5)
	await t.frames(20)
	var top := 0.0
	for i in int(seconds * 60.0):
		t.main.hud._stick_vec = Vector2(0, -reach / Hud.STICK_REACH)
		await t.frames(1)
		top = maxf(top, Vector2(player.velocity.x, player.velocity.z).length())
	t.main.hud._stick_vec = Vector2.ZERO
	await t.frames(30)
	return top


func _running() -> void:
	print("\n== feel: running is a decision")
	t.deafen(true)
	Game.touch_ui = true
	t.player.crouching = false
	var walk: float = await _push(80.0, 1.2)
	t.check(walk > 2.2 and walk <= 2.55, "a thumb on the ring walks", "%.2f m/s" % walk)
	var slip: float = await _push(105.0, 0.08)
	t.check(slip < 2.55, "a slip past it does not run", "%.2f m/s" % slip)
	var run: float = await _push(105.0, 1.2)
	t.check(run > 3.7, "held past it, you run", "%.2f m/s" % run)
	t.player.crouching = true
	var low: float = await _push(105.0, 0.8)
	t.check(low < 1.3, "but never while crouched", "%.2f m/s" % low)
	t.player.crouching = false
	Game.touch_ui = false
	t.deafen(false)
	await t.frames(1)


func _quiet() -> void:
	print("\n== feel: what gives you away")
	var h: Hunter = t.hunter
	var b: Building = t.b
	var player: Player = t.player
	h.set_physics_process(false)
	t.deafen(true)
	var gust := b.gust
	var at := Vector3(3.0, 0.1, 6.3)
	var ear := func(m: float) -> Vector3: return Vector3(3.0 + m, 0.1, 6.3)
	h.enraged = 0.0
	b.gust = 0.0
	h.state = Hunter.State.WANDER
	var idle := h.threshold()
	h.state = Hunter.State.LISTEN
	var keen := h.threshold()
	t.check(t.level_at(at, 8.6, ear.call(3.0)) < idle, "crouching past it at three metres is safe while it wanders")
	t.check(t.level_at(at, 8.6, ear.call(1.4)) >= keen, "but not at arm's length once it listens", "%.1f against %.1f" % [t.level_at(at, 8.6, ear.call(1.4)), keen])
	t.check(t.level_at(at, 7.0, ear.call(0.8)) >= keen and t.level_at(at, 7.0, ear.call(2.0)) < keen, "it hears a frightened breath beside it, not across the room")
	h.state = Hunter.State.WANDER
	t.check(t.level_at(at, 20.0, ear.call(4.0)) >= h.threshold(), "a walk is heard at four metres")
	b.gust = 1.0
	t.check(t.level_at(at, 20.0, ear.call(4.0)) < h.threshold(), "and covered when the wind blows")
	b.gust = 0.0
	var kept := Game.catches
	Game.catches = 3
	t.check(is_equal_approx(h.threshold(), idle), "it does not get sharper for having caught you")
	Game.catches = kept

	# Breathing goes on, and only running makes it loud.
	var breaths: Array[float] = []
	var note := func(ev: Dictionary) -> void:
		if ev.kind == &"breath":
			breaths.append(ev.loudness)
	NoiseBus.noise_emitted.connect(note)
	player.place(Vector3(3.0, 0.05, 6.3), 0.0)
	player._sway.winded = 0.0
	await t.sim(8.0)
	var calm := breaths.duplicate()
	breaths.clear()
	player._sway.winded = 1.0
	await t.sim(3.0)
	NoiseBus.noise_emitted.disconnect(note)
	t.check(calm.size() >= 1 and calm.max() < 8.0, "standing still you still breathe, quietly", "%d breaths, loudest %.1f" % [calm.size(), calm.max() if calm.size() > 0 else 0.0])
	t.check(breaths.size() >= 1 and breaths.max() > 12.0, "out of breath, it carries", "%.1f" % (breaths.max() if breaths.size() > 0 else 0.0))
	player._sway.winded = 0.0

	var pack := player.inventory.duplicate()
	player.inventory.assign([&"bottle", &"jar_peaches", &"can_beans"])
	t.check(is_equal_approx(player.glass_carried(), 3.0), "glass in the pack is heard, tins are not", "%.1f" % player.glass_carried())
	player.inventory.assign([&"bottle", &"bottle", &"bottle", &"bottle", &"bottle", &"bottle"])
	t.check(is_equal_approx(player.glass_carried(), 6.0), "up to a limit")
	player.inventory.assign(pack)

	# The gyroscope counts only when something near is listening.
	h.global_position = Vector3(7.0, 0.05, 6.3)
	h.state = Hunter.State.WANDER
	t.check(not player.must_hold_still(), "no need to hold still while it wanders")
	h.state = Hunter.State.LISTEN
	t.check(player.must_hold_still(), "hold still when it listens four metres away")
	h.global_position = Vector3(3.0, Building.UP + 0.05, 6.3)
	t.check(not player.must_hold_still(), "not when it listens on the floor above")
	b.gust = gust
	h.state = Hunter.State.WANDER
	h.set_physics_process(true)
	t.deafen(false)


func _letting_go() -> void:
	print("\n== feel: it lets go")
	var h: Hunter = t.hunter
	var d: Director = Game.director
	var player: Player = t.player
	var ran := d.is_physics_processing()     # the sections before this one switch it off
	d.set_physics_process(true)
	t.deafen(true)
	h.enraged = 0.0
	player.place(Vector3(1.0, 0.05, 5.6), 0.0)
	h.global_position = Vector3(8.0, 0.05, 6.3)
	await t.frames(3)
	if h.nose != null:      # a silence: nothing heard of you, and nothing new on the floor either (what you left there keeps it at it, nose.gd)
		h.nose.let_be(0.0)
	h._begin_search(Vector3(8.0, 0.05, 6.3))
	h._search_left = 60.0
	d.menace = 1.0
	d._heard_you = Game.now()
	await t.sim(3.0)
	t.check(h.state == Hunter.State.SEARCH, "it keeps searching while you have only just been quiet")
	await t.sim(5.0)
	t.check(h.state == Hunter.State.WANDER, "at the height of it, after a silence, it loses the thread", str(h.state))
	await t.sim(2.0)
	var goal := h._dest
	t.check(d.breather > 25.0, "and leaves you alone for a while", "%.0f s" % d.breather)
	t.check(Vector3(goal.x - player.global_position.x, (goal.y - player.global_position.y) * 3.0, goal.z - player.global_position.z).length() > 7.0, "at the far end of the building", str(goal))
	t.deafen(false)
	d.set_physics_process(ran)
	d.breather = 0.0
	d.menace = 0.0
	h._set_state(Hunter.State.WANDER)
	await t.frames(2)


func _waking() -> void:
	print("\n== feel: it wakes slowly")
	var h: Hunter = t.hunter
	var gust: float = t.b.gust
	t.b.gust = 0.0
	var before := {"state": h.state, "staged": h.staged_until}
	h.enraged = 0.0
	h._set_state(Hunter.State.WANDER)
	h.drowsy = 0.0
	var sharp := h.threshold()
	h._set_state(Hunter.State.DORMANT)
	h.wake(true)
	t.check(h.threshold() > sharp * 2.0, "stirring by itself it hears badly at first", "%.1f against %.1f" % [h.threshold(), sharp])
	t.check(is_equal_approx(h.threshold(36.0), sharp), "but a rushed drawer, a slam or running it hears as well as ever")
	h.drowsy = Hunter.DROWSY * 0.5
	t.check(h.threshold() < sharp * 1.7, "less so after three quarters of a minute")
	h._set_state(Hunter.State.DORMANT)
	h.drowsy = 0.0
	h.wake(false)
	t.check(is_equal_approx(h.threshold(), sharp), "woken by a noise it is wide awake")
	h.staged_until = before.staged
	h.drowsy = 0.0
	h._set_state(before.state)
	t.b.gust = gust
