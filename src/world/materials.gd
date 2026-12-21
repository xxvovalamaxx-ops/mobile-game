class_name Mats
extends RefCounted
## Shared procedural materials. Everything is driven by one noise texture and
## a few small shaders, so the greybox reads as one world without any art files.

const PLASTER := preload("res://src/shaders/plaster.gdshader")
const TILE := preload("res://src/shaders/tile_floor.gdshader")
const GENERIC := preload("res://src/shaders/generic.gdshader")
const LEAF := preload("res://src/shaders/leaf.gdshader")
const SHAFT := preload("res://src/shaders/shaft.gdshader")

static var _noise: NoiseTexture2D
static var _cache: Dictionary = {}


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


static func _shader_mat(shader: Shader, params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	if shader != LEAF and shader != SHAFT:
		m.set_shader_parameter("noise_tex", noise())
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


static func get_mat(id: StringName) -> Material:
	if _cache.has(id):
		return _cache[id]
	var m: Material
	match id:
		&"wall":
			m = _shader_mat(PLASTER, {"paint_color": Color(0.42, 0.47, 0.41), "peel": 0.5, "damp": 0.7})
		&"wall_ward":
			m = _shader_mat(PLASTER, {"paint_color": Color(0.46, 0.43, 0.36), "peel": 0.62, "damp": 0.8})
		&"wall_kitchen":
			m = _shader_mat(PLASTER, {"paint_color": Color(0.5, 0.48, 0.38), "peel": 0.45, "damp": 0.6})
		&"ceiling":
			m = _shader_mat(PLASTER, {"paint_color": Color(0.36, 0.37, 0.34), "under_color": Color(0.15, 0.14, 0.13), "peel": 0.6, "damp": 0.9})
		&"facade":
			m = _shader_mat(PLASTER, {"paint_color": Color(0.5, 0.5, 0.45), "under_color": Color(0.36, 0.3, 0.25), "moss_color": Color(0.13, 0.21, 0.09), "peel": 0.62, "damp": 0.9})
		&"floor":
			m = _shader_mat(TILE, {})
		&"floor_upper":
			m = _shader_mat(TILE, {"tile_a": Color(0.3, 0.26, 0.2), "tile_b": Color(0.22, 0.2, 0.16), "tile_size": 0.3, "wet_amount": 0.25, "moss_amount": 0.7})
		&"ground":
			m = _shader_mat(TILE, {"tile_a": Color(0.3, 0.3, 0.28), "tile_b": Color(0.24, 0.25, 0.23), "moss_color": Color(0.13, 0.22, 0.08), "tile_size": 1.6, "wet_amount": 0.15, "moss_amount": 1.0})
		&"wood":
			m = _shader_mat(GENERIC, {"color_a": Color(0.27, 0.19, 0.12), "color_b": Color(0.14, 0.1, 0.07), "grain": 1.0, "noise_scale": 0.8})
		&"wood_pale":
			m = _shader_mat(GENERIC, {"color_a": Color(0.4, 0.34, 0.25), "color_b": Color(0.24, 0.2, 0.15), "grain": 1.0, "noise_scale": 0.8})
		&"metal":
			m = _shader_mat(GENERIC, {"color_a": Color(0.3, 0.31, 0.3), "color_b": Color(0.2, 0.21, 0.2), "rust": 0.7, "roughness": 0.5, "metallic": 0.7})
		&"enamel":
			m = _shader_mat(GENERIC, {"color_a": Color(0.62, 0.63, 0.58), "color_b": Color(0.5, 0.51, 0.46), "rust": 0.85, "roughness": 0.35, "noise_scale": 0.9})
		&"cloth":
			m = _shader_mat(GENERIC, {"color_a": Color(0.3, 0.27, 0.23), "color_b": Color(0.17, 0.16, 0.14), "noise_scale": 1.6, "roughness": 1.0})
		&"concrete":
			m = _shader_mat(GENERIC, {"color_a": Color(0.3, 0.3, 0.28), "color_b": Color(0.2, 0.2, 0.19), "noise_scale": 0.5, "roughness": 0.95})
		&"bark":
			m = _shader_mat(GENERIC, {"color_a": Color(0.2, 0.16, 0.11), "color_b": Color(0.1, 0.09, 0.06), "grain": 1.0, "noise_scale": 1.2, "roughness": 1.0})
		&"canopy":
			m = _shader_mat(GENERIC, {"color_a": Color(0.1, 0.2, 0.07), "color_b": Color(0.04, 0.09, 0.03), "noise_scale": 2.0, "roughness": 1.0})
		&"skin":
			m = _shader_mat(GENERIC, {"color_a": Color(0.4, 0.38, 0.35), "color_b": Color(0.2, 0.19, 0.185), "noise_scale": 3.2, "roughness": 0.62})
		&"growth":
			m = _shader_mat(GENERIC, {"color_a": Color(0.12, 0.14, 0.07), "color_b": Color(0.045, 0.055, 0.03), "noise_scale": 3.0, "roughness": 1.0})
		&"leaf":
			m = _shader_mat(LEAF, {"roughness": 0.55})
		&"shaft":
			m = _shader_mat(SHAFT, {})
		&"glass":
			var g := StandardMaterial3D.new()
			g.albedo_color = Color(0.34, 0.4, 0.38)
			g.roughness = 0.06
			g.metallic = 0.2
			g.cull_mode = BaseMaterial3D.CULL_DISABLED
			m = g
		&"black":
			var b := StandardMaterial3D.new()
			b.albedo_color = Color(0.03, 0.03, 0.03)
			b.roughness = 0.6
			m = b
		&"paper":
			var p := StandardMaterial3D.new()
			p.albedo_color = Color(0.66, 0.62, 0.5)
			p.roughness = 0.95
			m = p
		_:
			m = flat(Color(1, 0, 1))
	_cache[id] = m
	return m


static func flat(color: Color, roughness: float = 0.7, metallic: float = 0.0) -> StandardMaterial3D:
	var key := "flat_%s_%.2f_%.2f" % [color.to_html(), roughness, metallic]
	if _cache.has(key):
		return _cache[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	m.metallic = metallic
	_cache[key] = m
	return m
