class_name Mats
extends RefCounted
## Shared materials. Surfaces are photo-scanned textures (see assets/CREDITS.md)
## run through a handful of shaders that add what the scans cannot know about
## this particular building: where the damp is, where the leaves drift, where
## the paint let go.

const WALL := preload("res://src/shaders/wall.gdshader")
const FLOOR := preload("res://src/shaders/floor.gdshader")
const PROP := preload("res://src/shaders/prop.gdshader")
const ORGANIC := preload("res://src/shaders/organic.gdshader")
const PLANT := preload("res://src/shaders/plant.gdshader")
const GENERIC := preload("res://src/shaders/generic.gdshader")
const LEAF := preload("res://src/shaders/leaf.gdshader")
const BEAM := preload("res://src/shaders/beam.gdshader")
const SHAFT := preload("res://src/shaders/shaft.gdshader")
const DAYLIGHT := preload("res://src/shaders/daylight.gdshader")
const FLAT := preload("res://src/shaders/flat.gdshader")
const MODEL := preload("res://src/shaders/model.gdshader")

const TEX := "res://assets/textures/%s/%s_%s.jpg"

static var _noise: NoiseTexture2D
static var _cache: Dictionary = {}
static var _plants: Array = []      # [ShaderMaterial, base sway]
static var _two_sided: Shader


static func noise() -> NoiseTexture2D:
	if _noise == null:
		var fnl := FastNoiseLite.new()
		fnl.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		fnl.frequency = 0.018
		fnl.fractal_octaves = 5
		fnl.seed = 1047
		_noise = NoiseTexture2D.new()
		_noise.width = 256
		_noise.height = 256
		_noise.seamless = true
		_noise.generate_mipmaps = true
		_noise.noise = fnl
	return _noise


static func tex(set_name: String, map: String) -> Texture2D:
	return load(TEX % [set_name, set_name, map]) as Texture2D


static func _shader_mat(shader: Shader, params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	if shader != LEAF and shader != PLANT:
		m.set_shader_parameter("noise_tex", noise())
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


static func _wall(base: String, params: Dictionary = {}) -> ShaderMaterial:
	var p := {
		"base_albedo": tex(base, "diff"), "base_normal": tex(base, "nor_gl"),
		"paint_albedo": tex("cracked_concrete_wall", "diff"), "paint_normal": tex("cracked_concrete_wall", "nor_gl"),
		"moss_albedo": tex("concrete_moss", "diff"),
	}
	if ResourceLoader.exists(TEX % [base, base, "arm"]):
		p["base_arm"] = tex(base, "arm")
	p.merge(params, true)
	return _shader_mat(WALL, p)


static func _floor(base: String, params: Dictionary = {}) -> ShaderMaterial:
	var p := {
		"albedo_tex": tex(base, "diff"), "normal_tex": tex(base, "nor_gl"),
		"litter_albedo": tex("leaves_forest_ground", "diff"), "litter_normal": tex("leaves_forest_ground", "nor_gl"),
		"moss_albedo": tex("concrete_moss", "diff"),
	}
	if ResourceLoader.exists(TEX % [base, base, "arm"]):
		p["arm_tex"] = tex(base, "arm")
	p.merge(params, true)
	return _shader_mat(FLOOR, p)


static func _prop(base: String, params: Dictionary = {}) -> ShaderMaterial:
	var p := {"albedo_tex": tex(base, "diff"), "normal_tex": tex(base, "nor_gl"), "arm_tex": tex(base, "arm")}
	p.merge(params, true)
	return _shader_mat(PROP, p)


static func _organic(base: String, params: Dictionary = {}) -> ShaderMaterial:
	var p := {"albedo_tex": tex(base, "diff"), "normal_tex": tex(base, "nor_gl"), "moss_albedo": tex("concrete_moss", "diff")}
	p.merge(params, true)
	return _shader_mat(ORGANIC, p)


## A fresh floor material for one room, so each can have its own puddles,
## drips and drifts. `rect` is the room in world x/z.
static func room_floor(kind: StringName, rect: Rect2) -> ShaderMaterial:
	var m := (get_mat(kind) as ShaderMaterial).duplicate() as ShaderMaterial
	m.set_shader_parameter("room_rect", Vector4(rect.position.x, rect.position.y, rect.end.x, rect.end.y))
	return m


static func get_mat(id: StringName) -> Material:
	if _cache.has(id):
		return _cache[id]
	var m: Material
	match id:
		&"wall":
			m = _wall("blue_plaster_weathered", {"tint": Color(0.74, 0.77, 0.68), "paint_tint": Color(0.5, 0.56, 0.48), "peel": 0.72, "damp": 0.7})
		&"wall_ward":
			m = _wall("blue_plaster_weathered", {"tint": Color(0.84, 0.76, 0.6), "paint_tint": Color(0.62, 0.52, 0.4), "peel": 0.62, "damp": 0.85})
		&"wall_flat":
			m = _wall("grey_plaster_02", {"tint": Color(0.95, 0.88, 0.7), "dado": 0.0, "peel": 0.35, "damp": 0.5, "fade": 0.2, "paper": 0.5, "paper_tint": Color(0.5, 0.42, 0.28)})
		&"wall_living":
			# Papered plaster, 0.40 / 0.34 / 0.25 in linear light: the scan is darker than any wall, so the tint lifts it.
			m = _wall("grey_plaster_02", {"paint_albedo": tex("damaged_plaster", "diff"), "tint": Color(1.26, 1.24, 1.2), "dado": 0.0, "peel": 0.3, "damp": 0.4, "fade": 0.2,
				"paper": 0.75, "paper_tint": Color(0.7, 0.58, 0.4)})
		&"wall_bedroom":
			# Behind the sculpted papers (hero_flat_bed.gd); the light bake still takes its colour from here.
			m = _wall("grey_plaster_02", {"tint": Color(1.12, 1.15, 1.12), "dado": 0.0, "peel": 0.35, "damp": 0.4, "fade": 0.2, "paper": 0.7, "paper_tint": Color(0.5, 0.42, 0.34)})
		&"wall_kitchen":
			m = _wall("blue_plaster_weathered", {"tint": Color(0.80, 0.74, 0.65), "paint_tint": Color(0.55, 0.51, 0.43), "peel": 0.62, "damp": 0.75, "dado": 1.5})
		&"ceiling":
			m = _wall("damaged_plaster", {"tint": Color(0.62, 0.63, 0.58), "dado": 0.0, "damp": 0.9, "tex_size": 3.0})
		&"facade":
			m = _wall("worn_mossy_plasterwall", {"tint": Color(0.85, 0.87, 0.8), "dado": 0.0, "damp": 1.0, "storey_height": 100.0, "tex_size": 3.2, "indoors": false})
		&"floor":
			m = _floor("worn_tile_floor", {"tint": Color(0.9, 0.92, 0.88), "tex_size": 2.4, "wet_amount": 0.6, "moss_amount": 0.45, "litter_amount": 0.42})
		&"floor_kitchen":
			m = _floor("dirty_tiles", {"tint": Color(0.75, 0.72, 0.68), "tex_size": 2.0, "wet_amount": 0.35, "moss_amount": 0.3, "litter_amount": 0.25})
		&"floor_upper":
			m = _floor("old_wood_floor", {"tint": Color(0.85, 0.82, 0.76), "tex_size": 2.2, "wet_amount": 0.2, "moss_amount": 0.55, "litter_amount": 0.4})
		&"ground":
			m = _floor("mud_forest", {"tint": Color(0.8, 0.82, 0.74), "tex_size": 3.0, "wet_amount": 0.2, "moss_amount": 0.75, "litter_amount": 0.75,
				"litter_tint": Color(0.75, 0.72, 0.6), "indoors": false})
		&"wood":
			m = _prop("weathered_brown_planks", {"tint": Color(0.62, 0.56, 0.5), "tex_size": 1.3})
		&"wood_pale":
			m = _prop("weathered_brown_planks", {"tint": Color(0.95, 0.9, 0.8), "tex_size": 1.1})
		&"door":
			m = _prop("wood_peeling_paint_weathered", {"tint": Color(0.72, 0.95, 0.8), "tex_size": 1.6, "grime": 0.7, "upright_grain": true, "even": 0.5})
		&"casing":
			m = _prop("wood_peeling_paint_weathered", {"tint": Color(1.18, 1.16, 1.04), "tex_size": 1.3, "grime": 0.95, "upright_grain": true, "fade": 0.7, "even": 0.42, "roughness_scale": 0.85})
		&"door_pale":
			m = _prop("wood_peeling_paint_weathered", {"tint": Color(1.35, 1.28, 1.08), "tex_size": 1.6, "grime": 0.7, "upright_grain": true, "fade": 0.6, "even": 0.5})
		&"metal":
			m = _prop("green_metal_rust", {"tint": Color(0.75, 0.78, 0.74), "tex_size": 1.0, "metallic": 0.35})
		&"enamel":
			m = _prop("rusty_metal_sheet", {"tint": Color(0.74, 0.76, 0.71), "tex_size": 1.1, "metallic": 0.15, "roughness_scale": 0.8, "grime": 0.3})
		&"concrete":
			m = _prop("grey_plaster_02", {"tint": Color(0.7, 0.7, 0.67), "tex_size": 1.6})
		&"cloth":
			m = _shader_mat(GENERIC, {"color_a": Color(0.3, 0.27, 0.23), "color_b": Color(0.17, 0.16, 0.14), "noise_scale": 1.6, "roughness": 1.0})
		&"bark":
			m = _organic("bark_brown_02", {"tint": Color(0.7, 0.66, 0.58), "tex_size": 1.4, "moss_amount": 0.45, "moss_tint": Color(0.45, 0.5, 0.3)})
		&"mound":
			m = _organic("bark_brown_02", {"tint": Color(0.4, 0.36, 0.3), "tex_size": 0.9, "moss_amount": 0.9, "moss_tint": Color(0.4, 0.44, 0.26)})
		&"canopy":
			m = _shader_mat(GENERIC, {"color_a": Color(0.07, 0.14, 0.05), "color_b": Color(0.03, 0.07, 0.025), "noise_scale": 2.0, "roughness": 1.0})
		&"skin":
			# The ones who stayed: hide like wet bark, dark enough to be a shape
			# before it is a body, slick where the torch catches it.
			m = _organic("bark_brown_02", {"tint": Color(0.3, 0.265, 0.235), "tex_size": 0.3, "moss_amount": 0.5, "moss_tint": Color(0.24, 0.28, 0.15),
				"roughness": 0.42, "normal_strength": 1.7})
		&"growth":
			m = _organic("bark_brown_02", {"tint": Color(0.16, 0.15, 0.1), "tex_size": 0.35, "moss_amount": 1.0, "moss_tint": Color(0.3, 0.36, 0.18),
				"roughness": 1.0})
		&"fungus":
			m = _organic("bark_brown_02", {"tint": Color(0.62, 0.5, 0.36), "tex_size": 0.22, "moss_amount": 0.25, "moss_tint": Color(0.3, 0.34, 0.2),
				"roughness": 0.75, "normal_strength": 0.8})
		&"leaf":
			m = _shader_mat(LEAF, {"atlas": load("res://assets/textures/leaf_atlas/leaf_atlas.png"), "roughness": 0.55})
		&"shaft":
			m = _shader_mat(SHAFT, {})
		&"hole_shaft":
			m = _shader_mat(SHAFT, {"strength": 0.05, "color": Color(0.9, 0.89, 0.8)})
		&"beam":
			m = _shader_mat(BEAM, {} if Night.is_day() else {"strength": 0.026, "color": Color(1.0, 0.90, 0.74)})
		&"blades":
			m = _shader_mat(SHAFT, {"slats": 3.0, "strength": 0.03, "color": Color(0.75, 0.82, 0.74)})
		&"glass":
			var g := StandardMaterial3D.new()
			g.albedo_color = Color(0.34, 0.4, 0.38)
			g.roughness = 0.06
			g.metallic = 0.2
			g.cull_mode = BaseMaterial3D.CULL_DISABLED
			m = g
		&"bottle_glass":
			var bg := StandardMaterial3D.new()
			bg.albedo_color = Color(0.1, 0.2, 0.12, 0.72)
			bg.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			bg.roughness = 0.08
			bg.metallic = 0.25
			bg.rim_enabled = true
			bg.rim = 0.5
			m = bg
		&"daylight":
			# What shows between the boards of a covered window.
			m = _shader_mat(DAYLIGHT, {})
		&"falling_leaf":
			var fl := StandardMaterial3D.new()
			fl.albedo_texture = load("res://assets/textures/leaf_atlas/leaf_atlas.png")
			fl.albedo_color = Color(0.7, 0.56, 0.32)
			fl.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			fl.alpha_scissor_threshold = 0.5
			fl.cull_mode = BaseMaterial3D.CULL_DISABLED
			fl.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
			fl.particles_anim_h_frames = 4
			fl.particles_anim_v_frames = 2
			fl.particles_anim_loop = false
			fl.roughness = 0.6
			m = fl
		&"water_drop":
			var wd := StandardMaterial3D.new()
			wd.albedo_color = Color(0.7, 0.8, 0.8, 0.55)
			wd.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			wd.roughness = 0.05
			wd.metallic = 0.3
			m = wd
		&"black":
			m = flat(Color(0.03, 0.03, 0.03), 0.6)
		&"paper":
			m = flat(Color(0.66, 0.62, 0.5), 0.95)
		_:
			m = flat(Color(1, 0, 1))
	_cache[id] = m
	return m


## The cut-out, swaying material for one scanned plant model.
static func plant(model: String, tint: Color = Color(1.35, 1.4, 1.15), sway: float = 0.02, sway_height: float = 0.4) -> ShaderMaterial:
	var key := "plant_%s_%s_%.3f" % [model, tint.to_html(), sway]
	if _cache.has(key):
		return _cache[key]
	var dir := "res://assets/models/%s/textures/%s_" % [model, model]
	var m := _shader_mat(PLANT, {
		"albedo_tex": load(dir + "diff_1k.jpg"), "alpha_tex": load(dir + "alpha_1k.jpg"), "normal_tex": load(dir + "nor_gl_1k.jpg"),
		"tint": tint, "sway": sway, "sway_height": sway_height,
	})
	_cache[key] = m
	_plants.append([m, sway])
	return m


## Let the draught move a material that has a `sway`.
static func sways(m: ShaderMaterial, sway: float) -> void:
	m.set_shader_parameter(&"sway", sway)
	_plants.append([m, sway])


## A draught moving through: 0 is still air, 1 is the height of a gust.
static func set_wind(amount: float) -> void:
	(get_mat(&"leaf") as ShaderMaterial).set_shader_parameter("wind", 0.05 + amount * 0.11)
	Home.set_wind(amount)
	for entry: Array in _plants:
		(entry[0] as ShaderMaterial).set_shader_parameter("sway", float(entry[1]) * (1.0 + amount * 2.2))


static func flat(color: Color, roughness: float = 0.7, metallic: float = 0.0) -> ShaderMaterial:
	var key := "flat_%s_%.2f_%.2f" % [color.to_html(), roughness, metallic]
	if _cache.has(key):
		return _cache[key]
	var m := ShaderMaterial.new()
	m.shader = FLAT
	m.set_shader_parameter(&"color", color)
	m.set_shader_parameter(&"roughness", roughness)
	m.set_shader_parameter(&"metallic", metallic)
	_cache[key] = m
	return m


## A scanned model's own material, dusted with `tint` and able to take baked
## light. Real transparency (a television's glass) keeps the engine's material.
static func model(from: BaseMaterial3D, tint: Color) -> Material:
	var key := "model_%d_%s" % [from.get_instance_id(), tint.to_html()]
	if _cache.has(key):
		return _cache[key]
	if from.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:
		var clear := from.duplicate() as BaseMaterial3D
		clear.albedo_color = from.albedo_color * tint
		clear.emission_enabled = false
		_cache[key] = clear
		return clear
	var m := ShaderMaterial.new()
	m.shader = MODEL
	if from.cull_mode == BaseMaterial3D.CULL_DISABLED:
		if _two_sided == null:
			_two_sided = Shader.new()
			_two_sided.code = MODEL.code.replace("render_mode cull_back;", "render_mode cull_disabled;")
		m.shader = _two_sided
	m.set_shader_parameter(&"albedo_tex", from.albedo_texture)
	m.set_shader_parameter(&"age", 0.9)
	m.set_shader_parameter(&"noise_tex", noise())
	m.set_shader_parameter(&"tint", from.albedo_color * tint)
	if from.normal_enabled and from.normal_texture != null:
		m.set_shader_parameter(&"normal_tex", from.normal_texture)
	if from.roughness_texture != null:
		m.set_shader_parameter(&"arm_tex", from.roughness_texture)
	m.set_shader_parameter(&"roughness", from.roughness)
	m.set_shader_parameter(&"metallic", from.metallic)
	if from.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		m.set_shader_parameter(&"cutout", 0.5)
	_cache[key] = m
	return m
