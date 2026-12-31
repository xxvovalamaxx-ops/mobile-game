extends RefCounted
## Checks for what a phone gets: the picture settings in project.godot (docs/PHONE.md) and the
## readout, src/ui/readout.gd. Called by run_tests.gd (`t`).

var t: Node


func run(tests: Node) -> void:
	t = tests
	_settings()
	_probes()
	await _readout()


## A setting as a phone reads it.
static func on_phone(setting: String) -> Variant:
	return ProjectSettings.get_setting_with_override_and_custom_features(setting, PackedStringArray(["mobile"]))


func _settings() -> void:
	print("\n== phone: picture settings")
	var got := {
		"cap": on_phone("application/run/max_fps"),
		"msaa": on_phone("rendering/anti_aliasing/quality/msaa_3d"),
		"anisotropy": on_phone("rendering/textures/default_filters/anisotropic_filtering_level"),
		"shadows": on_phone("rendering/lights_and_shadows/positional_shadow/atlas_size"),
		"soft": on_phone("rendering/lights_and_shadows/positional_shadow/soft_shadow_filter_quality"),
		"renderer": on_phone("rendering/renderer/rendering_method"),
	}
	t.check(got == {"cap": 30, "msaa": Viewport.MSAA_2X, "anisotropy": Viewport.ANISOTROPY_2X, "shadows": 2048,
		"soft": RenderingServer.SHADOW_QUALITY_SOFT_LOW, "renderer": "mobile"}, "a phone gets the settings written down in docs/PHONE.md", str(got))
	var lines: Array = []
	for screen: Vector2i in [Vector2i(2400, 1080), Vector2i(1080, 2400), Vector2i(1600, 720), Vector2i(3200, 1440)]:
		lines.append(roundi(mini(screen.x, screen.y) * Game.phone_scale(screen)))
	t.check(lines == [720, 720, 720, 720], "720 lines of world on every phone screen", str(lines))
	t.check(is_equal_approx(t.main.get_viewport().scaling_3d_scale, 1.0) and Engine.max_fps == 0, "and none of it touches a computer's picture")


## The graphics card keeps a place for every reflection probe, and only as many as the setting says. One probe too many
## crashes the game there, and with no screen attached nothing would show it. So they are counted.
func _probes() -> void:
	print("\n== reflections: a place for every probe")
	const PLACES := "rendering/reflections/reflection_atlas/reflection_count"
	var probes: int = t.main.find_children("*", "ReflectionProbe", true, false).size()
	var places: int = mini(ProjectSettings.get_setting_with_override(PLACES), on_phone(PLACES))
	var tells := "%d probes, %d places" % [probes, places]
	if probes > places:
		tells += ": raise %s in project.godot to %d, or the game crashes on a real graphics card" % [PLACES, probes]
	t.check(probes > 0 and probes <= places, "every reflection probe in the building has a place on the graphics card", tells)


func _readout() -> void:
	print("\n== phone: the numbers on the screen")
	var r := t.main.find_child("Readout", true, false) as Readout
	t.check(r != null and not r.visible and not r.is_processing(), "off until someone asks for them")
	if r == null:
		return
	var was := Game.show_numbers
	Game.show_numbers = true
	r._switch()
	r._wait = 0.0
	await t.frames(4)
	var missing: Array = []
	for word: String in ["ms (", "worst", "draws", "triangles", "memory", "MSAA"]:
		if not r.text.contains(word):
			missing.append(word)
	t.check(r.visible and missing.is_empty(), "on, they show frame time, draws, triangles and memory", str(missing))
	t.check(r.mouse_filter == Control.MOUSE_FILTER_IGNORE, "and let every touch through")
	var ms := Readout.frame_times([Vector2(0, 30.0), Vector2(0, 30.0), Vector2(0, 90.0)] as Array[Vector2])
	t.check(ms.is_equal_approx(Vector2(50.0, 90.0)), "one long frame is not averaged away", str(ms))
	Game.show_numbers = was
	r._switch()
	t.check(not r.visible and not r.is_processing(), "and off again")
