extends Node
## What each picture setting costs, measured on this computer's graphics card. It is not a phone, so
## only which setting costs more than another means something, not the milliseconds. Each setting is changed
## alone against the phone's own, turn by turn, because a graphics card changes its speed as it goes.
##
##   godot --rendering-method mobile --audio-driver Dummy --resolution 1920x1080 res://tests/cost.tscn -- --skip-intro

const VIEWS := [
	["street", Vector3(4.5, 0.05, 19.6), 0.0, false],
	["lobby", Vector3(4.5, 0.05, 13.2), 0.0, true],
	["corridor", Vector3(4.6, 0.05, 6.4), -PI * 0.5, true],
]
const SETTLE := 40          # frames drawn before a view is measured
const SAMPLE := 60          # frames measured
const TURNS := 5            # phone settings, then the change, this many times
const TestPhone := preload("res://tests/test_phone.gd")

var main: Node


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await _draw(100)
	Game.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	RenderingServer.viewport_set_measure_render_time(_rid(), true)
	print("%s, window %s" % [RenderingServer.get_video_adapter_name(), get_window().size])
	var vp := get_viewport()
	_as_phone()
	await _round()      # once unmeasured, so shaders and shadow maps exist
	var tries := {
		"1080 lines": func() -> void: vp.scaling_3d_scale = 1.0,
		"540 lines": func() -> void: vp.scaling_3d_scale = 0.5,
		"MSAA off": func() -> void: vp.msaa_3d = Viewport.MSAA_DISABLED,
		"MSAA 4x": func() -> void: vp.msaa_3d = Viewport.MSAA_4X,
		"anisotropy off": func() -> void: vp.anisotropic_filtering_level = Viewport.ANISOTROPY_DISABLED,
		"anisotropy 4x": func() -> void: vp.anisotropic_filtering_level = Viewport.ANISOTROPY_4X,
		"shadows 1024": func() -> void: vp.positional_shadow_atlas_size = 1024,
		"shadows hard": func() -> void: RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_HARD),
		"glow off": func() -> void: main._env.glow_enabled = false,
	}
	tries["nothing (how far off this measurement is)"] = func() -> void: pass
	for what: String in tries:
		tries[what].call()
		await _draw(SETTLE)
		await _round()      # its own shaders, unmeasured
		var gaps: Array = [[], [], []]
		var plain: Array = [[], [], []]
		for turn in TURNS:
			_as_phone()
			var base := await _round()
			tries[what].call()
			var got := await _round()
			for i in VIEWS.size():
				gaps[i].append(got[i] / maxf(base[i], 0.001) - 1.0)
				plain[i].append(base[i])
		_as_phone()
		var line := "COST %-44s" % what
		for i in VIEWS.size():
			gaps[i].sort()
			plain[i].sort()
			line += "  %s %+4.0f%% (%+.0f to %+.0f) of %.2f ms" % [VIEWS[i][0], gaps[i][TURNS / 2] * 100.0, gaps[i][0] * 100.0, gaps[i][-1] * 100.0, plain[i][TURNS / 2]]
		print(line)
	get_tree().quit()


func _rid() -> RID:
	return get_viewport().get_viewport_rid()


func _draw(frames: int) -> void:
	for i in frames:
		await get_tree().process_frame


func _as_phone() -> void:
	var vp := get_viewport()
	main._env.glow_enabled = true
	vp.scaling_3d_scale = Game.phone_scale(get_window().size)
	vp.msaa_3d = TestPhone.on_phone("rendering/anti_aliasing/quality/msaa_3d")
	vp.anisotropic_filtering_level = TestPhone.on_phone("rendering/textures/default_filters/anisotropic_filtering_level")
	vp.positional_shadow_atlas_size = TestPhone.on_phone("rendering/lights_and_shadows/positional_shadow/atlas_size")
	RenderingServer.positional_soft_shadow_filter_set_quality(TestPhone.on_phone("rendering/lights_and_shadows/positional_shadow/soft_shadow_filter_quality"))


## The middle frame's graphics time for each view, in ms.
func _round() -> Array[float]:
	var out: Array[float] = []
	for v: Array in VIEWS:
		var player := Game.player
		player.place(v[1], v[2])
		player._set_flashlight(v[3], true)
		await _draw(SETTLE)
		var ms: Array[float] = []
		for i in SAMPLE:
			# A torch held perfectly still keeps its shadow map, which would hide what the map costs.
			player.rotation.y = v[2] + 0.05 * sin(i * 0.2)
			await get_tree().process_frame
			ms.append(RenderingServer.viewport_get_measured_render_time_gpu(_rid()))
		ms.sort()
		out.append(ms[ms.size() / 2])
	return out
