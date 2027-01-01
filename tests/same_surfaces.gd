extends Node3D
## Does a cheaper surface shader still give the same picture? The ground-floor corridor's own walls, floor and ceiling, with their
## baked light and a torch, and nothing else: the world stands still, and every view is drawn three times: with the shaders of
## today, with those of before, and with today's again (what differs between the first and the last is not the shaders' doing).
##
##   git show HEAD:src/shaders/hero_walls.gdshader > /some/folder/hero_walls.gdshader      (every file you want to compare)
##   godot --rendering-method mobile --audio-driver Dummy --resolution 640x360 res://tests/same_surfaces.tscn -- --before=/some/folder [--out=/another] [--views=near,floor]
##
## Prints for every view how many values differ and by how much (of 255), and how long the graphics chip took for each.

## name: [eye, looking at]
const VIEWS := {
	"paint": [Vector3(2.35, 1.14, 5.02), Vector3(2.2, 1.1, 4.7)],
	"moss": [Vector3(5.74, 1.24, 5.12), Vector3(5.96, 1.08, 4.86)],
	"brick": [Vector3(2.55, 0.75, 7.3), Vector3(2.38, 0.62, 7.9)],
	"pillar": [Vector3(5.55, 1.3, 5.4), Vector3(5.93, 1.18, 4.85)],
	"skirting": [Vector3(2.35, 0.45, 5.1), Vector3(2.64, 0.1, 4.72)],
	"wall": [Vector3(2.0, 1.55, 6.3), Vector3(2.6, 1.3, 4.7)],
	"corridor": [Vector3(0.7, 1.6, 6.3), Vector3(9.0, 1.45, 6.3)],
	"floor": [Vector3(3.2, 1.62, 6.8), Vector3(4.4, 0.0, 6.6)],
	"puddle": [Vector3(3.78, 0.4, 6.8), Vector3(4.4, 0.0, 6.7)],
	"tile": [Vector3(3.6, 0.42, 6.63), Vector3(3.75, 0.0, 6.35)],
	"plates": [Vector3(3.6, 2.35, 6.5), Vector3(4.6, 3.0, 5.9)],
	"hole": [Vector3(6.6, 1.6, 6.8), Vector3(7.7, 3.05, 6.1)],
}
const PIECES := "res://assets/models/own/corridor/%s.glb"

var _worn: Array[ShaderMaterial] = []
var _today: Array[Shader] = []
var _before: Array[Shader] = []


func _ready() -> void:
	var before := ""
	var out := ""
	var asked := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--before="):
			before = a.get_slice("=", 1)
		elif a.begins_with("--out="):
			out = a.get_slice("=", 1)
		elif a.begins_with("--views="):
			asked = a.get_slice("=", 1).split(",")
	_build()
	for m in _worn:
		var old := Shader.new()
		old.code = FileAccess.get_file_as_string(before.path_join(m.shader.resource_path.get_file()))
		if old.code == "":
			print("NOT COMPARED: no %s in '%s', today's is drawn against itself" % [m.shader.resource_path.get_file(), before])
		_today.append(m.shader)
		_before.append(old if old.code != "" else m.shader)
	var cam := Camera3D.new()
	cam.fov = 62.0
	cam.near = 0.05
	add_child(cam)
	cam.make_current()
	var torch := SpotLight3D.new()
	torch.position = Vector3(0.16, -0.14, 0.0)
	torch.spot_range = 19.0
	torch.spot_angle = 36.0
	torch.spot_attenuation = 0.85
	torch.light_energy = 3.0
	torch.shadow_enabled = true
	torch.shadow_bias = 0.06
	cam.add_child(torch)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	print("%s, %s" % [RenderingServer.get_video_adapter_name(), get_window().size])
	Engine.time_scale = 0.0
	for view: String in VIEWS:
		if not asked.is_empty() and not asked.has(view):
			continue
		cam.look_at_from_position(VIEWS[view][0], VIEWS[view][1])
		var one := await _shot(_today)
		var two := await _shot(_before)
		var again := await _shot(_today)
		print("%-9s before/today: %s | today/today: %s | graphics chip: today %.0f ms, before %.0f ms, today %.0f ms" % [view, _tell(one[0], two[0]), _tell(one[0], again[0]), one[1], two[1], again[1]])
		if out != "":
			(one[0] as Image).save_png(out.path_join("%s_today.png" % view))
			(two[0] as Image).save_png(out.path_join("%s_before.png" % view))
	get_tree().quit()


func _build() -> void:
	var light := load(BakedLight.PATH) as BakedLight
	light.publish()
	BakedLight.set_levels(1.0, 0.0, 0.02, true)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.68)
	env.ambient_light_energy = 0.05
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.35
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var still := PackedVector4Array()
	still.resize(6)
	still.fill(Vector4(0.0, 0.0, -1.0, 0.0))
	var stone := Mats._shader_mat(HeroFloor.FLOOR, {
		"albedo_tex": load(HeroFloor.TEX % "stone_diff"), "normal_tex": load(HeroFloor.TEX % "stone_nor"), "hra_tex": load(HeroFloor.TEX % "stone_hra"), "map_tex": load(HeroFloor.TEX % "floor_map"),
		"soil_albedo": Mats.tex("mud_forest", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.93, 0.89, 0.77),
		"ripples": still})
	var lid := HeroCeiling.materials()
	_place("walls", {"": HeroWalls.material()})
	_place("floor", {"": stone})
	_place("ceiling", lid)


func _place(file: String, mats: Dictionary) -> void:
	var root := (load(PIECES % file) as PackedScene).instantiate() as Node3D
	add_child(root)
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var lit := Hero.LIT % ("corridor_%s_%s" % [file, mi.name])
		var names: Array[String] = []
		for i in mi.mesh.get_surface_count():
			var own := mi.mesh.surface_get_material(i)
			names.append(own.resource_name if own != null else "")
		if ResourceLoader.exists(lit):
			mi.mesh = load(lit)
			mi.set_instance_shader_parameter(&"lightmapped", 1.0)
		for i in mi.mesh.get_surface_count():
			var mat: ShaderMaterial = mats.get(names[i], mats.get(""))
			mi.set_surface_override_material(i, mat)
			if mat != null and mat.shader.resource_path.get_file() in ["hero_walls.gdshader", "hero_floor.gdshader", "hero_ceiling.gdshader"] and not _worn.has(mat):
				_worn.append(mat)
		if String(mi.name).ends_with("_far"):
			mi.visibility_range_begin = HeroWalls.NEAR
		elif file == "walls" and not (String(mi.name) in ["skirting", "fillers"]):
			mi.visibility_range_end = HeroWalls.NEAR


func _draw(frames: int) -> void:
	for i in frames:
		await RenderingServer.frame_post_draw


## [the picture, ms on the graphics chip: the quickest of six]
func _shot(wear: Array[Shader]) -> Array:
	for i in _worn.size():
		_worn[i].shader = wear[i]
	await _draw(4)
	var took := INF
	for i in 6:
		await _draw(1)
		took = minf(took, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	return [get_viewport().get_texture().get_image(), took]


static func _tell(a: Image, b: Image) -> String:
	a.convert(Image.FORMAT_RGB8)
	b.convert(Image.FORMAT_RGB8)
	var x := a.get_data()
	var y := b.get_data()
	var most := 0
	var one := 0
	var more := 0
	for i in x.size():
		var d := absi(x[i] - y[i])
		most = maxi(most, d)
		if d == 1:
			one += 1
		elif d > 1:
			more += 1
	return "%.3f %% of the values by 1, %.3f %% by more, %d at most" % [100.0 * one / x.size(), 100.0 * more / x.size(), most]
