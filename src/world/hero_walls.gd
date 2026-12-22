class_name HeroWalls
extends RefCounted
## The ground-floor corridor's walls as real sheets of paint, plaster, brick and
## concrete (tools/models/corridor_walls.py), in place of the flat faces.

const DIR := "res://assets/models/own/corridor/"
const NEAR := 3.3      # metres from the middle of a piece at which its fine mesh takes over
const BACK_OFF := {"n": Vector3.FORWARD, "s": Vector3.BACK, "e": Vector3.RIGHT, "w": Vector3.LEFT}     # into each wall


static func build(b: Building) -> void:
	var placed := Hero.place(b, "corridor", "walls", {"walls": material()}, &"corridor", [&"wall"])
	# Which copy shows is measured from the middle of its box: give both copies the same box,
	# or there is a distance at which neither does.
	var boxes := {}
	for mi in placed:
		var stretch := String(mi.name).trim_suffix("_far")
		boxes[stretch] = (boxes[stretch] as AABB).merge(mi.mesh.get_aabb()) if boxes.has(stretch) else mi.mesh.get_aabb()
	for mi in placed:
		mi.custom_aabb = boxes[String(mi.name).trim_suffix("_far")]
		var called := String(mi.name)
		if called.ends_with("_far"):
			mi.visibility_range_begin = NEAR
			# The coarse copy throws every shadow, near or far: the torch's shadow map shows
			# nothing under two centimetres, and the fine mesh would be drawn a second time for it.
			# It stands a little back in the wall, or it would shade the fine one it stands for.
			var shade := MeshInstance3D.new()
			shade.name = called + "_shade"
			shade.mesh = mi.mesh
			shade.transform = mi.transform.translated(BACK_OFF[called[0]] * 0.012)
			shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			b._zone = &"corridor"
			b._put(shade)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif not (called in ["skirting", "fillers"]):
			mi.visibility_range_end = NEAR
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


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
	m.set_shader_parameter("craze_tex", load(DIR + "walls_craze.png"))
	m.set_shader_parameter("craze_normal", load(DIR + "walls_craze_nrm.png"))
	return m
