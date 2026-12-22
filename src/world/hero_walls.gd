class_name HeroWalls
extends RefCounted
## The ground-floor corridor's walls as real sheets of paint, plaster, brick and
## concrete (tools/models/corridor_walls.py), in place of the flat faces.

const DIR := "res://assets/models/own/corridor/"
const NEAR := 3.3      # metres from the middle of a piece at which its fine mesh takes over


static func build(b: Building) -> void:
	var mats := {"walls": material(), "skirting": board()}
	for mi in Hero.place(b, "corridor", "walls", mats, &"corridor", [&"wall"]):
		# Each stretch of wall is there twice, fine and coarse.
		if String(mi.name).ends_with("_far"):
			mi.visibility_range_begin = NEAR
		elif not (String(mi.name) in ["skirting", "fillers"]):
			mi.visibility_range_end = NEAR


static func material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://src/shaders/hero_walls.gdshader")
	m.set_shader_parameter("noise_tex", Mats.noise())
	for part: Array in [["paint", "blue_plaster_weathered_2k"], ["plaster", "plastered_wall_2k"], ["stone", "plastered_stone_wall_2k"]]:
		m.set_shader_parameter(part[0] + "_albedo", Mats.tex(part[1], "diff"))
		m.set_shader_parameter(part[0] + "_normal", Mats.tex(part[1], "nor_gl"))
	m.set_shader_parameter("moss_albedo", Mats.tex("concrete_moss", "diff"))
	m.set_shader_parameter("mask_tex", load(DIR + "walls_mask.png"))
	m.set_shader_parameter("relief_tex", load(DIR + "walls_relief.png"))
	return m


## The skirting boards: the casings' paint, with the grain lying down.
static func board() -> Material:
	var m := (Mats.get_mat(&"casing") as ShaderMaterial).duplicate() as ShaderMaterial
	m.set_shader_parameter("upright_grain", false)
	return m
