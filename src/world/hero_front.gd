class_name HeroFront
extends RefCounted
## The clinic's street side as real geometry: the wall and its lost render, the porch, the windows, pipes, sign and
## ivy (tools/models/front_*.py). The flat boxes behind it stay for collisions, sound and the light bake.
## None of this is in the bake: it is lit by street_light.gdshaderinc, with the sky each spot sees kept in the model.

const DIR := "res://assets/models/own/front/"
const NEAR := 3.1              ## Metres to the middle of a piece of wall at which its fine mesh takes over.
const LEAF_NEAR := 3.4         ## Folded leaves up to here, two triangles beyond.
const PIECES := [-0.1, 1.95, 4.5, 6.6, 8.6, 10.6, 12.6, 14.35, 16.1]      ## CUTS in front_wall.py
const YARD := -0.18            ## The ground out here, as in front_kit.py.

static var _mats: Dictionary = {}


static func build(b: Building) -> void:
	_steps(b)
	if b.for_baking:
		return
	for s: Dictionary in b.shell:
		if s.facade:
			(s.mesh as MeshInstance3D).visible = false
	b._zone = &"outside"
	for mi in Hero.place(b, "front", "wall", {"wall": wall()}, &"outside"):
		_plain(mi)
		var bits := String(mi.name).split("_")
		if bits.size() < 2:
			continue
		var x0: float = PIECES[int(bits[1])]
		var x1: float = PIECES[int(bits[1]) + 1]
		mi.custom_aabb = AABB(Vector3(x0, -0.1, 14.05), Vector3(x1 - x0, 6.6, 0.1))
		if bits[0] == "near":
			mi.visibility_range_end = NEAR
		else:
			mi.visibility_range_begin = NEAR
	var stones := {"stone": stone(), "iron": iron(), "zinc": zinc(), "moss": moss(), "glass": _simple("glass", "hero_front_glass"), "void": Mats._shader_mat(load("res://src/shaders/street_void.gdshader"), {}), "sign": _sign()}
	for mi in Hero.place(b, "front", "stone", stones, &"outside"):
		_plain(mi)
		if mi.name == &"stone":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var green := wood(Color(0.098, 0.128, 0.078), Color(0.150, 0.140, 0.092))
	var pale := wood(Color(0.300, 0.300, 0.240), Color(0.170, 0.175, 0.135))
	for mi in Hero.place(b, "front", "wood", {"wood": pale, "iron": HeroDoors.iron()}, &"outside"):
		_plain(mi)
		if mi.name == &"porch":
			mi.set_surface_override_material(0, green)
			b._zone = &"entry"               # drawn with the door, from either side
			mi.get_parent().remove_child(mi)
			b._put(mi)
			b._zone = &"outside"
		elif mi.name == &"leaf":
			_hang(b, mi, green)
	_ivy(b)


## The working door keeps its hinge, handles and feel; it only looks like what is in the frame.
static func _hang(b: Building, mi: MeshInstance3D, green: Material) -> void:
	var d := b.entry_door
	for old: String in ["Leaf", "Iron"]:
		(d.get_node(old) as Node3D).visible = false
	mi.get_parent().remove_child(mi)
	mi.name = "FrontLeaf"
	mi.set_surface_override_material(0, green)
	mi.layers = Building.SUN_LAYERS
	d.add_child(mi)


## Two worn steps up to the door. Feet go up a slope that lies through their noses.
static func _steps(b: Building) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	var landing := CollisionShape3D.new()
	var slab := BoxShape3D.new()
	slab.size = Vector3(2.8, 0.4, 0.95)
	landing.shape = slab
	landing.position = Vector3(4.5, -0.2, 14.575)
	body.add_child(landing)
	var ramp := CollisionShape3D.new()
	var plank := BoxShape3D.new()
	var run := Vector2(0.75, YARD)
	plank.size = Vector3(2.8, 0.2, run.length() + 0.02)
	ramp.shape = plank
	ramp.basis = Basis(Vector3.RIGHT, -atan2(run.y, run.x))
	ramp.position = Vector3(4.5, YARD * 0.5, 15.05 + run.x * 0.5) - ramp.basis.y * 0.1
	body.add_child(ramp)
	b.add_child(body)
	for x: float in [3.0, 6.0]:
		b._blocker(Vector3(x - 0.2, YARD, 14.1), Vector3(x + 0.2, 0.66, 15.56), false)


static func _plain(mi: MeshInstance3D) -> void:
	mi.layers = Building.SUN_LAYERS
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


# ---------------------------------------------------------------- materials

static func _simple(id: String, shader: String, params: Dictionary = {}) -> ShaderMaterial:
	if not _mats.has(id):
		_mats[id] = Mats._shader_mat(load("res://src/shaders/%s.gdshader" % shader), params)
	return _mats[id]


static func wall() -> ShaderMaterial:
	return _simple("wall", "hero_front", {"map_albedo": load(DIR + "wall_albedo.jpg"), "map_normal": load(DIR + "wall_normal.png"), "map_data": load(DIR + "wall_data.png"),
		"stone_albedo": Mats.tex("plastered_stone_wall_2k", "diff"), "stone_normal": Mats.tex("plastered_stone_wall_2k", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")})


static func _solid(id: String, base: String, params: Dictionary) -> ShaderMaterial:
	var p := {"base_albedo": Mats.tex(base, "diff"), "base_normal": Mats.tex(base, "nor_gl"), "raw_albedo": Mats.tex("plastered_stone_wall_2k", "diff"),
		"raw_normal": Mats.tex("plastered_stone_wall_2k", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")}
	p.merge(params, true)
	return _simple(id, "hero_front_solid", p)


static func stone() -> ShaderMaterial:
	return _solid("stone", "concrete_floor_damaged_01", {"base_mean": Vector3(0.080, 0.059, 0.038)})


static func iron() -> ShaderMaterial:
	return _solid("iron", "rusty_metal_sheet", {"raw_albedo": Mats.tex("rusty_metal_sheet", "diff"), "raw_normal": Mats.tex("rusty_metal_sheet", "nor_gl"), "base_mean": Vector3(0.186, 0.159, 0.093), "raw_mean": Vector3(0.186, 0.159, 0.093),
		"base_tone": Vector3(0.080, 0.046, 0.030), "raw_tone": Vector3(0.135, 0.056, 0.024), "base_size": 0.5, "raw_size": 0.31, "bump": 0.8, "smoothness": 0.1})


static func zinc() -> ShaderMaterial:
	return _solid("zinc", "green_metal_rust", {"raw_albedo": Mats.tex("rusty_metal_sheet", "diff"), "raw_normal": Mats.tex("rusty_metal_sheet", "nor_gl"), "base_mean": Vector3(0.050, 0.076, 0.035), "raw_mean": Vector3(0.186, 0.159, 0.093),
		"base_tone": Vector3(0.200, 0.215, 0.205), "raw_tone": Vector3(0.140, 0.066, 0.034), "base_size": 0.8, "raw_size": 0.6, "bump": 0.5, "smoothness": 0.35})


static func moss() -> ShaderMaterial:
	return _simple("moss", "hero_front_moss", {"moss_albedo": Mats.tex("concrete_moss", "diff")})


static func _sign() -> ShaderMaterial:
	if not _mats.has("sign"):
		var m := ShaderMaterial.new()
		m.shader = Mats.MODEL
		m.set_shader_parameter(&"albedo_tex", load("res://assets/textures/street/sign_diff.jpg"))
		m.set_shader_parameter(&"arm_tex", load("res://assets/textures/street/sign_arm.jpg"))
		_mats["sign"] = m
	return _mats["sign"]


## The corridor's paint on the corridor's boards (HeroDoors), in another colour and standing in the rain.
static func wood(top: Color, under: Color) -> ShaderMaterial:
	var m := HeroDoors.paint(false).duplicate() as ShaderMaterial
	for who: String in ["casing", "door"]:
		m.set_shader_parameter(who + "_paint", Vector3(top.r, top.g, top.b))
		m.set_shader_parameter(who + "_under", Vector3(under.r, under.g, under.b))
	m.set_shader_parameter("street", true)
	m.set_shader_parameter("street_data", load(DIR + "wall_data.png"))
	return m


# ---------------------------------------------------------------- ivy

static func _ivy(b: Building) -> void:
	var plant := load(DIR + "ivy.tres") as HeroIvy
	if plant == null:
		push_warning("Missing the street's ivy: run tools/models/front_ivy.py")
		return
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	var stem := ShaderMaterial.new()
	stem.shader = HeroIvy.STEM
	stem.set_shader_parameter(&"bark_tex", Mats.tex("bark_brown_02", "diff"))
	stem.set_shader_parameter(&"bark_normal", Mats.tex("bark_brown_02", "nor_gl"))
	for m: ShaderMaterial in [blade, stem]:
		m.set_shader_parameter(&"sway", HeroIvy.SWAY)
		m.set_shader_parameter(&"street", 1.0)
		Mats._plants.append([m, HeroIvy.SWAY])
	var near := HeroIvy._near_mesh(table)
	var far := HeroIvy._far_mesh(table)
	var room := AABB(Vector3(-1.3, -1.9, -0.6), Vector3(2.6, 3.8, 1.4))
	for c in plant.chunks.size() / 4:
		var count := plant.chunks[c * 4 + 1]
		if count == 0:
			continue
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		var floats := plant.unpack(plant.chunks[c * 4], count)
		if at.y > 3.2 or count < 40:
			HeroIvy._show(b, far, floats, blade, at, room, 0.0, 0.0).layers = Building.SUN_LAYERS
			continue
		HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, 0.55), blade, at, room, 0.0, LEAF_NEAR).layers = Building.SUN_LAYERS
		HeroIvy._show(b, far, HeroIvy._part(floats, 0.55, 1.0), blade, at, room, 0.0, LEAF_NEAR).layers = Building.SUN_LAYERS
		HeroIvy._show(b, far, floats, blade, at, room, LEAF_NEAR, 0.0).layers = Building.SUN_LAYERS
	for mi in Hero.place(b, "front", "ivy", {"stem": stem}, &"outside"):
		var bits := String(mi.name).split("_")
		_plain(mi)
		mi.add_to_group(HeroIvy.GROUP)
		mi.custom_aabb = AABB(Vector3(int(bits[2]) * 4.0, -0.2, 13.9), Vector3(4.0, 6.8, 1.0))
		# The stout stems near the ground come close by, over the plain ones that are always there.
		if bits[1] == "near":
			mi.visibility_range_end = 3.6
