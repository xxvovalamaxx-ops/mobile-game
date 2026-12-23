extends Node3D
## The sky by itself, for judging it: nothing but Heavens, Eye and the camera's grade of the game.
##   godot --path . --rendering-method mobile --resolution 1600x900 res://tests/x_bench_sky.tscn -- --out=DIR [--only=03_,06_]
##   ... -- --out=DIR --hour=17.2 [--day=0] [--bearing=250] [--up=15] [--fov=62] [--cover=0.4] [--eye=1200]        one picture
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
	["08_north", 19.6, 0.0, 42.0, 75.0, 0.0, 0.0],
	["09_moonrise", 20.3, -2.0, 9.0, 40.0, -1.0, 0.0],
	["10_moon", 23.5, -2.0, 38.0, 62.0, -1.0, 0.0],
	["11_moon_near", 23.5, -2.0, -99.0, 1.1, 0.0, 0.6],
	["12_dawn", 5.9, 92.0, 14.0, 75.0, -1.0, 0.0],
	["13_noon", 12.0, 120.0, 25.0, 75.0, 0.42, 0.0],
	["14_noon_sun", 12.6, 190.0, 30.0, 75.0, 0.55, 0.0],
	["15_grey", 11.0, 60.0, 25.0, 75.0, 1.0, 0.0],
]

var checks := 0
var fails := 0
var _mat: ShaderMaterial
var _cam: Camera3D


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
	env.adjustment_contrast = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	_cam = Camera3D.new()
	add_child(_cam)
	var out := _arg("out", "user://")
	var hour := _arg("hour", "")
	if hour != "":
		await _take([_arg("name", "hour_" + hour), float(hour), float(_arg("bearing", "-1")), float(_arg("up", "12")), float(_arg("fov", "62")), float(_arg("cover", "-1")), float(_arg("eye", "0"))], out)
	else:
		var only := _arg("only", "").split(",", false)
		for v: Array in VIEWS:
			if only.is_empty() or Array(only).any(func(o: String) -> bool: return String(v[0]).begins_with(o)):
				await _take(v, out)
	get_tree().quit()


func _take(v: Array, out: String) -> void:
	Heavens.day = int(_arg("day", "0"))
	Heavens.hour = v[1]
	Heavens.forced = v[5]
	Heavens.work_out()
	var level := Heavens.sides[0] + Heavens.sides[1] + Heavens.sides[3] + Heavens.sides[4]
	Eye.settle((level * 0.125 + Heavens.sides[2] * 0.25 + Heavens.ground * 0.5).dot(Heavens.LUM))
	var open: float = v[6] if v[6] > 0.0 else Eye.open
	var at := Heavens.sun_dir if v[2] == -1.0 else Heavens.moon_dir
	var d := Vector3(at.x, 0.0, at.z).normalized()
	if v[2] >= 0.0:
		d = Heavens.of_compass(v[2], 0.0)
	var up := deg_to_rad(v[3])
	d = at if v[3] < -90.0 else d * cos(up) + Vector3.UP * sin(up)
	_cam.fov = v[4]
	_cam.look_at(d)
	Heavens.show(_mat, open)
	for i in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + "/" + String(v[0]) + ".png")
	print("saved %s  eye %.3g  sun %.1f  moon %.1f lit %.2f  cover %.2f ice %.2f  sun beam %s  up %s" % [v[0], open, rad_to_deg(asin(Heavens.sun_dir.y)), rad_to_deg(asin(Heavens.moon_dir.y)),
			Heavens.moon_lit, Heavens.cover, Heavens.ice, Heavens.sun_beam, Heavens.sides[2]])
