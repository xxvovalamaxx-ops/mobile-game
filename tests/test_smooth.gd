extends RefCounted
## Checks for src/core/smooth.gd: whole phones, played to it second by second, and then the real room: where a change may
## happen and where not. Called by run_tests.gd (`t`); alone with --only=smooth.

const PACE := 1000.0 / 30.0
const UP := Smooth.FIRST + 1
const PLACE := Vector3(1.4, 0.05, 6.3)       # the corridor's near end, looking down all of it

var t: Node


## A phone that never was: what its chip and its processor need, how hot it gets, and whether it tells.
class Phone extends RefCounted:
	var dear := 30.0             # ms for a picture of 720 lines in a middling room
	var thinks := 9.0
	var tells := true
	var dozes := false           # a chip with little to do runs slower, and looks busy
	var hot := 0.0               # how much dearer everything has become after ten minutes
	var lost := 0.0              # ms of every frame that are neither the picture nor the thinking
	var rooms := {&"corridor": 1.0, &"lobby": 1.1, &"exam": 0.8, &"stairs": 0.7}
	var mind := Smooth.Mind.new()
	var dice := RandomNumberGenerator.new()
	var clock := 0.0
	var slow := 0                # seconds that were not smooth, after the first minute
	var moves := 0
	var biggest := 0             # the widest step taken
	var path: Array[int] = []    # the step it was on, every second
	var picture := 0.0

	func _init() -> void:
		dice.seed = 11

	func play(seconds: int) -> void:
		for i in seconds:
			clock += 1.0
			var room: StringName = rooms.keys()[int(clock / 25.0) % rooms.size()]
			var needs: float = dear * rooms[room] * Smooth.Mind.share(mind.rung, 0.25) * dice.randf_range(0.9, 1.1)
			needs *= 1.0 + hot * clampf((clock - 120.0) / 480.0, 0.0, 1.0)
			picture = maxf(needs, PACE * 0.82) if dozes else needs
			var b := Smooth.Beat.new()
			b.thinking = thinks * dice.randf_range(0.9, 1.1)
			b.mean = maxf(PACE, maxf(needs, b.thinking) + lost)
			b.whole = b.mean * 1.03
			b.picture = picture if tells else 0.0
			if clock > 60.0 and b.mean > PACE * 1.12:
				slow += 1
			mind.beat(b, room)
			# People turn round every few seconds.
			if mind.want != mind.rung and dice.randf() < 0.3:
				var to := mind.rung + signi(mind.want - mind.rung)
				biggest = maxi(biggest, absi(to - mind.rung))
				moves += 1
				mind.arrive(to)
			path.append(mind.rung)

	func lines() -> int:
		return Smooth.LINES[mind.rung]

	func says() -> String:
		return "%d lines, picture %.0f ms, %d seconds not smooth, %d changes" % [lines(), picture, slow, moves]


func run(tests: Node) -> void:
	t = tests
	_phones()
	_memory()
	_words()
	await _room()
	await _hand()


func _phones() -> void:
	print("\n== smooth: ten or twenty minutes on phones of every kind")
	var middle := Phone.new()
	t.check(middle.lines() == 540, "an unknown phone begins careful", "%d lines" % middle.lines())
	middle.play(600)
	t.check(middle.lines() >= 600 and middle.lines() <= 720 and middle.slow < 20, "a middling phone climbs as far as it can keep up", middle.says())
	var late := middle.moves
	middle.play(600)
	t.check(middle.moves - late <= 8, "and then leaves the picture in peace", "%d changes in the next ten minutes" % (middle.moves - late))

	var weak := Phone.new()
	weak.dear = 58.0
	weak.play(600)
	t.check(weak.lines() <= 480 and weak.picture < PACE * 1.1, "a weak one goes down until it runs", weak.says())
	t.check(not weak.mind.edges, "and its next start is without edge smoothing")

	var feeble := Phone.new()
	feeble.dear = 74.0
	feeble.play(600)
	t.check(feeble.lines() <= 385 and feeble.slow < 90, "a very weak one runs too, on what is left", feeble.says())

	var hopeless := Phone.new()
	hopeless.dear = 140.0
	hopeless.play(600)
	t.check(hopeless.mind.home == 0 and not hopeless.mind.edges, "one that cannot keep up at all begins at the bottom next time, without edge smoothing", hopeless.says())

	var strong := Phone.new()
	strong.dear = 8.0
	strong.play(60)
	var early := strong.lines()
	strong.play(600)
	t.check(early < 1080 and strong.lines() == 1080 and strong.biggest == 1, "a strong one gets the full picture, one small step after another", "%d after a minute, then %s" % [early, strong.says()])

	var dozing := Phone.new()
	dozing.dear = 14.0
	dozing.dozes = true
	dozing.play(900)
	t.check(dozing.lines() >= 720 and dozing.slow == 0, "a chip that dozes when it has little to do is not taken for a weak one", dozing.says())

	var hot := Phone.new()
	hot.dear = 24.0
	hot.hot = 0.7
	hot.play(100)
	hot.play(100)
	var cool := hot.lines()
	hot.play(1000)
	var felt := hot.mind.heat
	t.check(hot.lines() < cool and hot.slow < 20 and felt > 1.2, "one that gets hot is spared before it stutters", "%d lines cool; hot %s; the same rooms cost %.2f times as much" % [cool, hot.says(), felt])

	var thinker := Phone.new()
	thinker.dear = 18.0
	thinker.thinks = 52.0
	thinker.play(300)
	t.check(thinker.path.min() >= Smooth.FIRST, "if it is the thinking that takes too long, the picture is not made worse for nothing", thinker.says())

	var silent := Phone.new()
	silent.dear = 45.0
	silent.tells = false
	silent.play(900)
	t.check(silent.lines() <= 600 and silent.picture < PACE * 1.12 and silent.slow < 60, "a phone that does not say how long its pictures take is judged by the clock", silent.says())
	var mute := Phone.new()
	mute.dear = 15.0
	mute.tells = false
	mute.play(900)
	t.check(mute.lines() >= 720 and mute.slow < 40, "and may climb too", mute.says())
	for tells: bool in [true, false]:
		var lame := Phone.new()
		lame.dear = 18.0
		lame.lost = 34.0
		lame.tells = tells
		lame.play(900)
		var coarse := lame.path.filter(func(at: int) -> bool: return at < Smooth.FIRST).size()
		t.check(lame.path.min() < Smooth.FIRST and coarse < 270 and lame.mind.edges, "a coarser picture that makes nothing quicker is given up again" + ("" if tells else ", also where the phone does not say"), "%d of 900 seconds" % coarse)


	# Seconds as the clock hears them, frame by frame.
	var calm := Smooth.Mind.new()
	var second := Smooth.Second.new()
	for i in 300:
		for f in 30:
			second.add(PACE + (9.0 if f % 2 == 0 else -9.0) + (240.0 if f == 7 else 0.0), 8.0, 0.0)
		calm.beat(second.sum_up(), &"corridor")
		second.clear()
		if calm.want < calm.rung:
			break
	t.check(calm.want >= calm.rung and calm.played == 300.0, "a hitch every second, and frames now early now late, are no reason to blur the picture")


func _memory() -> void:
	print("\n== smooth: what it remembers")
	const KEEP := "user://test_saves/smooth.cfg"
	const AHEAD := "user://test_saves/smooth_start.cfg"
	DirAccess.make_dir_recursive_absolute("user://test_saves")
	for old: String in [KEEP, AHEAD]:
		if FileAccess.file_exists(old):
			DirAccess.remove_absolute(old)
	var phone := Phone.new()
	phone.dear = 58.0
	phone.play(900)
	var first := Smooth.new(t.main, KEEP, phone.mind)
	t.add_child(first)
	first._save()
	first.free()
	var second := Smooth.new(t.main, KEEP)
	Smooth._known = null
	t.add_child(second)
	t.check(second.mind != phone.mind and second.mind.rung == phone.mind.home and phone.mind.home < Smooth.FIRST, "the next start begins where this phone was at ease", "step %d, was at %d" % [second.mind.rung, phone.mind.home])
	second.free()
	var ahead := ConfigFile.new()
	var key := "anti_aliasing/quality/msaa_3d.mobile"
	t.check(ahead.load(AHEAD) == OK and ahead.get_value("rendering", key, -1) == Viewport.MSAA_DISABLED, "and without edge smoothing, which the engine reads before it draws")
	t.check(ProjectSettings.get_setting("application/config/project_settings_override", "") == Smooth.START and Smooth.START == Smooth.KEPT.get_basename() + "_start.cfg", "from the file the project names")
	Smooth.write_start(true, AHEAD)
	t.check(not FileAccess.file_exists(AHEAD), "smooth edges need no such file")
	# Another phone, or another edition of the game: from the beginning.
	var kept := ConfigFile.new()
	kept.load(KEEP)
	kept.set_value("phone", "is", "some other phone")
	kept.save(KEEP)
	Smooth._known = null
	var third := Smooth.new(t.main, KEEP)
	t.add_child(third)
	t.check(third.mind.rung == Smooth.FIRST, "what suited another phone does not count")
	third.path = ""
	third.free()
	Smooth._known = null
	for old: String in [KEEP, AHEAD]:
		if FileAccess.file_exists(old):
			DirAccess.remove_absolute(old)


func _words() -> void:
	print("\n== smooth: what holds the game back, in words")
	var picture := FrameWatch.verdict(48.0, 11.0, 46.0, PACE)
	var thinking := FrameWatch.verdict(48.0, 45.0, 20.0, PACE)
	t.check(picture.begins_with("THE PICTURE") and picture.contains("46"), "the picture", picture)
	t.check(thinking.begins_with("THINKING") and thinking.contains("45"), "the thinking", thinking)
	var fine := FrameWatch.verdict(33.4, 9.0, 18.0, PACE)
	t.check(fine.begins_with("nothing"), "or nothing", fine)
	var guess := FrameWatch.verdict(50.0, 12.0, 0.0, PACE)
	t.check(guess.begins_with("THE PICTURE") and guess.contains("about 38"), "and a guess where the phone does not say", guess)
	var was := Game.show_numbers
	var r := t.main.find_child("Readout", true, false) as Readout
	Game.show_numbers = true
	r._switch()
	r._whole = 48.0
	r._thinking = 11.0
	r._picture = 46.0
	t.check("\n".join(r.lines()).contains(picture), "the numbers on the screen say it too")
	Game.show_numbers = was
	r._switch()
	t.check(r.find_children("*", "FrameWatch", true, false).is_empty() or was, "and nothing is timed while they are off")


## In the real corridor: a change waits until nobody can see it.
func _room() -> void:
	print("\n== smooth: only where nobody sees it")
	t.check(Smooth.now == null and not Smooth.steers, "on a computer nobody touches the picture")
	var view: Viewport = t.get_viewport()
	var sharp := view.scaling_3d_scale
	var shadow := view.positional_shadow_atlas_size
	var player: Player = t.player
	var was_lit := player.flashlight_on
	t.deafen(true)
	var hunts: bool = t.hunter.is_physics_processing()
	t.hunter.set_physics_process(false)
	player.place(PLACE, -PI * 0.5)
	player._set_flashlight(true, true)
	var s := Smooth.new(t.main)
	t.add_child(s)
	var short := float(mini(t.get_window().size.x, t.get_window().size.y))
	t.check(is_equal_approx(view.scaling_3d_scale, 540.0 / short) and Smooth.steers, "it begins at 540 lines", "%.3f of %d" % [view.scaling_3d_scale, short])
	await t.sim(1.5)

	s.mind.want = UP
	await t.sim(3.0)
	t.check(s.mind.rung == Smooth.FIRST, "who stands and looks sees no change")
	for i in 60:
		player.look(Vector2(2.0, 0.0))      # half a radian a second
		await t.frames(1)
	t.check(s.mind.rung == Smooth.FIRST, "nor who looks about slowly")
	var turned := 0
	while s.mind.rung == Smooth.FIRST and turned < 40:
		player.look(Vector2(12.0, 0.0))
		await t.frames(1)
		turned += 1
	t.check(s.mind.rung == UP and is_equal_approx(view.scaling_3d_scale, 600.0 / short), "who swings round does not notice it", "after %d frames" % turned)

	# Nose to the wall: only on the move.
	player.place(Vector3(2.0, 0.05, 7.4), PI)
	await t.sim(1.4)
	s.mind.want = Smooth.FIRST
	await t.sim(1.0)
	var stood := s.mind.rung
	t.check(s._nose_to_it(player), "a wall before the nose is seen as one")
	for i in 40:
		player.velocity = Vector3(0.8, 0.0, 0.0)
		player.global_position.x += 0.8 / 60.0
		if s.mind.rung == Smooth.FIRST:
			break
		await t.frames(1)
	t.check(stood == UP and s.mind.rung == Smooth.FIRST, "along a wall right before your eyes it goes by unseen, standing there it does not", "%d, %d" % [stood, s.mind.rung])

	# Behind black: all the way at once, and the shadow map with it.
	player.place(PLACE, -PI * 0.5)
	await t.sim(1.2)
	s.mind.want = 0
	await t.sim(0.6)
	t.check(s.mind.rung == Smooth.FIRST and view.positional_shadow_atlas_size == shadow, "a long way down waits too")
	var over: Overlays = t.main.overlays
	over._fade.color = Color(0, 0, 0, 1)
	await t.frames(3)
	t.check(s.mind.rung == 0 and view.positional_shadow_atlas_size == shadow / 2, "behind a black screen it goes all the way", "step %d, shadow map %d" % [s.mind.rung, view.positional_shadow_atlas_size])
	over._fade.color = Color(0, 0, 0, 0)
	s.mind.arrive(Smooth.PLAIN)
	s._draw_at(Smooth.PLAIN)
	s.mind.want = Smooth.PLAIN
	await t.sim(0.5)
	t.check(view.positional_shadow_atlas_size == shadow / 2, "the torch's shadow does not change its edge while you look at it")
	player._set_flashlight(false, true)
	await t.frames(3)
	t.check(view.positional_shadow_atlas_size == shadow, "but while the torch is off")

	# The lamp for eyes used to the dark: slowly, and back when the torch goes out.
	player._set_flashlight(true, true)
	var glow := s._glow
	if glow != null and s._glow_full > 0.0:
		var full := s._glow_full
		s.mind.arrive(1)
		s.mind.want = 1
		var steepest := 0.0
		var last := glow.light_energy
		for i in 240:
			await t.frames(1)
			steepest = maxf(steepest, absf(glow.light_energy - last))
			last = glow.light_energy
		t.check(not glow.visible and steepest < full * 0.03, "a lamp that hardly counts beside the torch fades away", "at most %.1f %% of it in one frame" % (100.0 * steepest / full))
		player._set_flashlight(false, true)
		await t.sim(3.0)
		t.check(glow.visible and is_equal_approx(glow.light_energy, full), "and is back for eyes in the dark")
	else:
		t.check(Heavens.on, "the lamp for eyes used to the dark is known")
	# Lamps in the building draw in slowly, and somebody else's fading is left alone.
	var lamp := OmniLight3D.new()
	t.b.add_child(lamp)
	var theirs := OmniLight3D.new()
	theirs.distance_fade_enabled = true
	theirs.distance_fade_begin = 3.0
	t.b.add_child(theirs)
	s.mind.arrive(Smooth.PLAIN)
	s.mind.want = Smooth.PLAIN
	await t.sim(18.0)
	t.check(not lamp.distance_fade_enabled, "with room to spare every lamp is as it was built")
	s.mind.arrive(0)
	s.mind.want = 0
	await t.sim(2.0)
	var first := lamp.distance_fade_begin
	await t.sim(1.0)
	t.check(lamp.distance_fade_enabled and first > 10.0 and lamp.distance_fade_begin < first and first - lamp.distance_fade_begin < 2.0, "far lamps are left out little by little", "%.1f m, a second later %.1f m" % [first, lamp.distance_fade_begin])
	t.check(is_equal_approx(theirs.distance_fade_begin, 3.0), "a lamp that fades by itself is left alone")
	s.free()
	t.check(is_equal_approx(view.scaling_3d_scale, sharp) and view.positional_shadow_atlas_size == shadow and not Smooth.steers and not lamp.distance_fade_enabled, "gone, it leaves everything as it was")
	lamp.queue_free()
	theirs.queue_free()
	player._set_flashlight(was_lit, true)
	t.hunter.set_physics_process(hunts)
	t.deafen(false)


func _hand() -> void:
	print("\n== smooth: what you set by hand is yours")
	var was := Game.render_scale
	var view: Viewport = t.get_viewport()
	var s := Smooth.new(t.main)
	t.add_child(s)
	Game.settings_changed.emit()
	t.check(not is_equal_approx(view.scaling_3d_scale, was) and not s.by_hand, "another setting does not change the sharpness", "%.2f" % view.scaling_3d_scale)
	Game.render_scale = 0.6
	Game.settings_changed.emit()
	t.check(s.by_hand and is_equal_approx(view.scaling_3d_scale, 0.6), "the slider does")
	s.mind.want = 0
	t.main.overlays._fade.color = Color(0, 0, 0, 1)
	await t.sim(1.5)
	t.check(s.mind.rung == 0 and is_equal_approx(view.scaling_3d_scale, 0.6), "and from then on nobody else does")
	t.main.overlays._fade.color = Color(0, 0, 0, 0)
	s.free()
	Game.render_scale = was
	Game.settings_changed.emit()
	t.check(is_equal_approx(view.scaling_3d_scale, clampf(was, 0.5, 1.0)), "as it was")
	# "Start over" builds everything anew, and the phone goes on.
	const KEEP := "user://test_saves/smooth.cfg"
	DirAccess.make_dir_recursive_absolute("user://test_saves")
	Smooth._known = null
	var first := Smooth.new(t.main, KEEP)
	t.add_child(first)
	Game.render_scale = 0.8
	Game.settings_changed.emit()
	var phone := first.mind
	first.free()
	var again := Smooth.new(t.main, KEEP)
	t.add_child(again)
	t.check(again.mind == phone and again.by_hand and not Smooth.steers and is_equal_approx(view.scaling_3d_scale, 0.8), "after \"Start over\" it is still yours", "by hand %s, %.2f" % [again.by_hand, view.scaling_3d_scale])
	again._save()
	var kept := ConfigFile.new()
	t.check(kept.load(KEEP) == OK and kept.get_value("player", "by_hand", false), "and the next time the game is opened")
	again.path = ""
	again.free()
	Smooth._known = null
	for old: String in [KEEP, KEEP.get_basename() + "_start.cfg"]:
		if FileAccess.file_exists(old):
			DirAccess.remove_absolute(old)
	Game.render_scale = was
	Game.settings_changed.emit()
	var on: Dictionary = Extras._on.duplicate()
	Extras._on[&"smooth"] = false
	Smooth.begin(t.main)
	t.check(Smooth.now == null, "with the extra off there is nobody")
	Extras._on = on
