class_name HeroRoots
extends RefCounted
## The roots that came up at the feet of the corridor's pillars: grown, laid on the
## floor and skinned by tools/models/roots.py. Each cluster comes in parts named
## <cluster>_<part>: near, far, hair (threads), mud (what has gathered round it), stones.

const BARK := preload("res://src/shaders/hero_roots.gdshader")
const MUD := preload("res://src/shaders/hero_roots_mud.gdshader")
const TEX := "res://assets/textures/roots/%s.png"

const NEAR := 6.0      # metres to the middle of a cluster from which the simple one will do
const HAIR := 4.5      # and from which a thread is thinner than a dot
const MUD_TO := 11.0


static func build(b: Building) -> void:
	var bark := Mats._shader_mat(BARK, {"bark_diff": load(TEX % "bark_diff"), "bark_nor": load(TEX % "bark_nor"), "moss_albedo": Mats.tex("concrete_moss", "diff")})
	var mud := Mats._shader_mat(MUD, {"soil_albedo": Mats.tex("mud_forest", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl")})
	mud.render_priority = -1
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


## The tiles' own stone, once the floor has brought it.
static func _stone() -> ShaderMaterial:
	const TILES := "res://assets/textures/corridor_floor/stone_%s.png"
	var own := ResourceLoader.exists(TILES % "diff")
	return Mats._shader_mat(Mats.ORGANIC, {
		"albedo_tex": load(TILES % "diff") if own else Mats.tex("cracked_concrete_wall", "diff"),
		"normal_tex": load(TILES % "nor") if own else Mats.tex("cracked_concrete_wall", "nor_gl"),
		"moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.66, 0.62, 0.53), "tex_size": 0.4, "moss_amount": 0.22, "moss_tint": Color(0.30, 0.33, 0.15),
		"roughness": 0.82, "normal_strength": 1.6})
