class_name HeroRoots
extends RefCounted
## The roots that came up at the feet of the corridor's pillars: grown, laid on the
## floor and skinned by tools/models/roots.py. Each cluster comes in parts named
## <cluster>_<part>: near, far, hair (threads), mud (what has gathered round it), stones,
## leaves (points: where each one caught, in the floor's own code).

const BARK := preload("res://src/shaders/hero_roots.gdshader")
const MUD := preload("res://src/shaders/hero_roots_mud.gdshader")
const TEX := "res://assets/textures/roots/%s.png"

const NEAR := 6.0      # metres to the middle of a cluster from which the simple one will do
const HAIR := 4.5      # and from which a thread is thinner than a dot
const MUD_TO := 11.0


static func build(b: Building) -> void:
	var bark := Mats._shader_mat(BARK, {"bark_diff": load(TEX % "bark_diff"), "bark_nor": load(TEX % "bark_nor"), "moss_albedo": Mats.tex("concrete_moss", "diff"),
		"moss_normal": Mats.tex("concrete_moss", "nor_gl"), "map_tex": load(HeroFloor.TEX % "floor_map")})
	var mud := Mats._shader_mat(MUD, {"soil_albedo": Mats.tex("mud_forest", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl")})
	mud.render_priority = -1
	# The leaves that caught on them are the floor's own.
	var leaf := ShaderMaterial.new()
	leaf.shader = HeroFloor.LITTER
	for map: String in ["albedo_tex:leaves_diff", "normal_tex:leaves_nor", "map_tex:floor_map"]:
		leaf.set_shader_parameter(map.get_slice(":", 0), load(HeroFloor.TEX % map.get_slice(":", 1)))
	var close := HeroFloor._leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.05, 0.94, 1.0, 0.72, 0.04])
	var simple := HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.1, 1.0, 0.1])
	for mi in Hero.place(b, "roots", "roots", {"bark": bark, "mud": mud, "stones": _stone()}):
		match String(mi.name).get_slice("_", 1):
			"near":
				mi.visibility_range_end = NEAR
			"far":
				mi.visibility_range_begin = NEAR
			"hair", "stones":
				mi.visibility_range_end = HAIR
			"mud":
				mi.visibility_range_end = MUD_TO
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			"leaves":
				HeroFloor._show(b, HeroFloor._leaves(mi.mesh, close), leaf, 0.0, NEAR, true)
				HeroFloor._show(b, HeroFloor._leaves(mi.mesh, simple), leaf, NEAR, 0.0, false)
				mi.queue_free()


## The tiles' own stone.
static func _stone() -> ShaderMaterial:
	return Mats._shader_mat(Mats.ORGANIC, {
		"albedo_tex": load(HeroFloor.TEX % "stone_diff"), "normal_tex": load(HeroFloor.TEX % "stone_nor"),
		"moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.50, 0.475, 0.40), "tex_size": 0.4, "moss_amount": 0.22, "moss_tint": Color(0.30, 0.33, 0.15),
		"roughness": 0.82, "normal_strength": 1.6})
