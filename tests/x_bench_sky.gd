extends Node3D
## The sky by itself, for judging it: nothing but Heavens, Eye and the camera's grade of the game.
##   godot --path . --rendering-method mobile --resolution 1600x900 res://tests/x_bench_sky.tscn -- --out=DIR [--only=03_,06_]
##   ... -- --out=DIR --hour=17.2 [--day=0] [--bearing=250] [--up=15] [--fov=62] [--cover=0.4] [--eye=1200]        one picture
##   ... -- --agree                              are the clouds before the sun on the screen the ones heavens.gd dims it by?
##   godot --path . --headless res://tests/x_bench_sky.tscn -- --check                 only the numbers

## name, hour, bearing (below 0: at the sun, -2: at the moon), degrees up, field of view, cover (-1: the weather's own), eye (0: its own)
const VIEWS := [
	["01_1530", 15.5, 215.0, 16.0, 75.0, -1.0, 0.0],
	["02_1700_sun", 17.0, 255.0, 12.0, 62.0, -1.0, 0.0],
	["03_1727", 17.45, 262.0, 12.0, 62.0, -1.0, 0.0],
	["04_1738_last", 17.64, 262.0, 6.0, 40.0, 0.0, 0.0],
	["05_1750", 17.83, 262.0, 16.0, 75.0, -1.0, 0.0],
	["06_1755_east", 17.9, 85.0, 16.0, 75.0, 0.0, 0.0],
	["07_1830", 18.5, 250.0, 20.0, 75.0, -1.0, 0.0],
	["08_north", 19.6, 0.0, 42.0, 62.0, 0.0, 40000.0],
	["09_moonrise", 20.5, -2.0, 9.0, 40.0, -1.0, 9000.0],
	["10_moon", 23.5, -2.0, 38.0, 62.0, -1.0, 16000.0],
	["11_moon_near", 23.5, -2.0, -99.0, 1.1, 0.0, 0.6],
	["12_dawn", 5.9, 92.0, 14.0, 75.0, -1.0, 0.0],
	["13_noon", 12.0, 120.0, 25.0, 75.0, 0.42, 0.0],
	["14_grey", 11.0, 60.0, 25.0, 75.0, 1.0, 0.0],
	["15_west_stars", 19.5, 250.0, 50.0, 62.0, 0.0, 40000.0],
	["16_veiled_moon", 22.0, -2.0, 24.0, 40.0, 0.5, 9000.0],
]

var checks := 0
var fails := 0
var _mat: ShaderMaterial
var _cam: Camera3D
var _lens := ShaderMaterial.new()


func check(ok: bool, what: String, detail := "") -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s  %s%s" % ["ok  " if ok else "FAIL", what, "  (%s)" % detail if detail != "" else ""])


func _arg(name: String, other: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--" + name + "="):
			return a.get_slice("=", 1)
	return other


func _ready() -> void:
	if OS.get_cmdline_user_args().has("--check"):
		load("res://tests/test_heavens.gd").new().run(self)
		print("\n%d checks, %d failed" % [checks, fails])
		get_tree().quit(1 if fails else 0)
		return
	Heavens.begin(15.5)
	_mat = Heavens.sky_material()
	var env := Environment.new()
	var sky := Sky.new()
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	sky.sky_material = _mat
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	# as in main.gd
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.35
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_strength = 0.95
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.1
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.03
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	_cam = Camera3D.new()
	add_child(_cam)
	var layer := CanvasLayer.new()
	add_child(layer)
	var film := ColorRect.new()
	film.set_anchors_preset(Control.PRESET_FULL_RECT)
	_lens.shader = load("res://src/shaders/lens.gdshader")
	_lens.set_shader_parameter(&"balance", Vector3(1.0, 0.985, 1.03))
	_lens.set_shader_parameter(&"air", Vector3(0.0115, 0.0125, 0.0120))
	_lens.set_shader_parameter(&"shadow_tint", Vector3(0.985, 1.0, 1.01))
	_lens.set_shader_parameter(&"light_tint", Vector3(1.01, 1.0, 0.985))
	film.material = _lens
	layer.add_child(film)
	var out := _arg("out", "user://")
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if OS.get_cmdline_user_args().has("--agree"):
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure = 1.0
		env.glow_enabled = false
		env.adjustment_enabled = false
		layer.visible = false
		await _agree()
		get_tree().quit()
		return
	var hour := _arg("hour", "")
	if hour != "":
		await _take([_arg("name", "hour_" + hour), float(hour), float(_arg("bearing", "-1")), float(_arg("up", "12")), float(_arg("fov", "62")), float(_arg("cover", "-1")), float(_arg("eye", "0"))], out)
	else:
		var only := _arg("only", "").split(",", false)
		for v: Array in VIEWS:
			if only.is_empty() or Array(only).any(func(o: String) -> bool: return String(v[0]).begins_with(o)):
				await _take(v, out)
	get_tree().quit()


## Look at the middle of the sun through the clouds of many moments, the eye nearly shut, and hold it against `sun_beam`.
func _agree() -> void:
	_cam.fov = 1.0
	var worst := 0.0
	var line := ""
	for i in 40:
		Heavens.day = i / 20
		Heavens.hour = 9.0 + (i % 20) * 0.31
		Heavens.forced = 0.45
		Heavens.work_out()
		var said := Heavens._passes(Heavens.sun_dir)
		_cam.look_at(Heavens.sun_dir)
		var disc := Heavens._through(Heavens.sun_dir.y, 0).y / pow(0.0046525 / Heavens.sun_far, 2.0) / 0.793
		Heavens.show(_mat, 1.0 / disc)
		for k in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		var seen := image.get_pixel(image.get_width() / 2, image.get_height() / 2).srgb_to_linear().g
		worst = maxf(worst, absf(seen - said))
		line += "%.2f/%.2f " % [said, seen]
	print("said/seen: ", line)
	check(worst < 0.12, "the clouds before the sun are the same for the light and for the screen", "at most %.2f apart" % worst)


func _take(v: Array, out: String) -> void:
	Heavens.day = int(_arg("day", "0"))
	Heavens.hour = v[1]
	Heavens.forced = v[5]
	Heavens.work_out()
	while String(v[0]).contains("veiled") and absf(Heavens._passes(Heavens.moon_dir) - 0.5) > 0.25:      # the moment a cloud's edge stands before it
		Heavens.hour += 0.004
		Heavens.work_out()
	var at := Heavens.sun_dir if v[2] == -1.0 else Heavens.moon_dir
	var d := Vector3(at.x, 0.0, at.z).normalized()
	if v[2] >= 0.0:
		d = Heavens.of_compass(v[2], 0.0)
	var up := deg_to_rad(v[3])
	d = at if v[3] < -90.0 else d * cos(up) + Vector3.UP * sin(up)
	_cam.fov = v[4]
	_cam.look_at(d)
	# The eye of the game, standing in the open; and like any camera it does not burn out what it is pointed at.
	Eye.settle((Heavens.card(Vector3.UP) + (Heavens.sun_beam * maxf(Heavens.sun_dir.y, 0.0) + Heavens.moon_beam * maxf(Heavens.moon_dir.y, 0.0)) * 0.6).dot(Heavens.LUM) * 0.7)
	var sum := 0.0
	for i in 13:
		for k in 7:
			var h := tan(deg_to_rad(_cam.fov * 0.5)) * (k - 3) / 3.0
			sum += minf(Heavens.look((_cam.basis * Vector3(tan(deg_to_rad(_cam.fov * 0.5)) * 1.7778 * (i - 6) / 6.0, h, -1.0)).normalized()).dot(Heavens.LUM), 30.0) / 91.0
	var open: float = v[6] if v[6] > 0.0 else minf(Eye.open, 0.40 / maxf(sum, 1e-9))
	Heavens.show(_mat, open)
	# A camera sees colour in the dark, the player's eye does not: `--rods` shows it as the game does.
	_lens.set_shader_parameter(&"rods", Eye.rods if OS.get_cmdline_user_args().has("--rods") else 0.0)
	for i in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + "/" + String(v[0]) + ".png")
	print("saved %s  gpu %.2f ms  eye %s  sun %.1f  moon %.1f lit %.2f  cover %.2f ice %.2f  sun beam %s  up %s" % [v[0], RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), snappedf(open, 0.001), rad_to_deg(asin(Heavens.sun_dir.y)), rad_to_deg(asin(Heavens.moon_dir.y)),
			Heavens.moon_lit, Heavens.cover, Heavens.ice, Heavens.sun_beam, Heavens.sides[2]])
