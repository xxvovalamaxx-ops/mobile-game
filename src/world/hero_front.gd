class_name HeroFront
extends RefCounted
## The clinic's street side as real geometry: the wall and its lost render, the porch, the windows, pipes, sign and
## ivy (tools/models/front_*.py). The flat boxes behind it stay for collisions, sound and the light bake.
## None of this is in the bake: it is lit by street_light.gdshaderinc, with the sky each spot sees kept in the model.

const DIR := "res://assets/models/own/front/"
const NEAR := 3.1              ## Metres to the middle of a piece of wall at which its fine mesh takes over.
const LEAF_NEAR := 3.4         ## Folded leaves up to here, two triangles beyond.
const PIECES := [-0.1, 1.95, 4.5, 6.6, 8.6, 10.6, 12.6, 14.35, 16.1]      ## CUTS in front_wall.py
const GROUND_NEAR := 3.4       ## The same for a piece of ground, to its middle,
const LITTER_NEAR := 3.6       ## and for the leaves lying on it.
const YARD := -0.18            ## The ground out here, as in front_kit.py.

## [model, foot x and z, turn, size, how stout its trunk is to walk into]. The first two frame the way to the door.
const TREES := [["birch_a", 2.15, 17.0, 0.0, 1.0, 0.14], ["lime_a", -2.7, 15.3, 0.6, 1.0, 0.25], ["birch_b", -1.3, 18.6, 2.1, 0.95, 0.12], ["lime_b", -4.6, 17.4, 4.0, 1.05, 0.2],
	["birch_a", -3.9, 20.6, 3.3, 1.05, 0.14], ["lime_a", 0.2, 24.6, 2.4, 0.95, 0.24], ["lime_b", 9.9, 21.6, 1.2, 1.0, 0.19], ["birch_b", 13.6, 21.2, 5.0, 1.0, 0.12],
	["lime_a", 16.9, 18.4, 3.9, 1.0, 0.25], ["birch_a", 7.4, 25.2, 1.7, 1.0, 0.14], ["lime_b", 18.9, 22.6, 2.9, 1.1, 0.2]]

const RAW: Array[StringName] = [&"boards", &"bench", &"shelter"]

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
		if mi.name.begins_with("stone") or mi.name.begins_with("moss"):       # cut into squares by tools/split_large.gd
			mi.lod_bias = 0.45
	var green := wood(Color(0.128, 0.156, 0.098), Color(0.175, 0.158, 0.105))
	var pale := wood(Color(0.235, 0.228, 0.175), Color(0.150, 0.148, 0.110))
	var bare := wood(Color(0.150, 0.130, 0.098), Color(0.110, 0.093, 0.068))      # never painted: what holds there is only a harder skin of grey
	for mi in Hero.place(b, "front", "wood", {"wood": pale, "iron": HeroDoors.iron()}, &"outside"):
		_plain(mi)
		mi.lod_bias = 0.7
		if RAW.has(mi.name):
			mi.set_surface_override_material(0, bare)
		if mi.name == &"porch":
			mi.set_surface_override_material(0, green)
			b._zone = &"entry"               # drawn with the door, from either side
			mi.get_parent().remove_child(mi)
			b._put(mi)
			b._zone = &"outside"
		elif mi.name == &"leaf":
			_hang(b, mi, green)
	_ivy(b)
	_ground(b)
	_trees(b)
	_greens(b)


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
		"base_tone": Vector3(0.165, 0.172, 0.160), "raw_tone": Vector3(0.140, 0.066, 0.034), "base_size": 0.8, "raw_size": 0.6, "bump": 0.5, "smoothness": 0.35})


static func moss() -> ShaderMaterial:
	return _simple("moss", "hero_front_moss", {"moss_albedo": Mats.tex("concrete_moss", "diff")})


static func _sign() -> ShaderMaterial:
	return _simple("sign", "hero_front_sign", {"sign_tex": load("res://assets/textures/street/sign_diff.jpg"), "rust_albedo": Mats.tex("rusty_metal_sheet", "diff"), "rust_normal": Mats.tex("rusty_metal_sheet", "nor_gl")})


## The corridor's paint on the corridor's boards (HeroDoors), in another colour and standing in the rain.
static func wood(top: Color, under: Color) -> ShaderMaterial:
	var m := HeroDoors.paint(false).duplicate() as ShaderMaterial
	for who: String in ["casing", "door"]:
		m.set_shader_parameter(who + "_paint", Vector3(top.r, top.g, top.b))
		m.set_shader_parameter(who + "_under", Vector3(under.r, under.g, under.b))
	m.set_shader_parameter("street", true)
	m.set_shader_parameter("wood_tone", Vector3(0.80, 0.69, 0.55))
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
	var room := AABB(Vector3(-1.3, -1.9, -0.6), Vector3(2.6, 3.8, 1.6))
	var hang := func(mesh: ArrayMesh, floats: PackedFloat32Array, at: Vector3, from: float, to: float) -> void:
		var mmi := HeroIvy._show(b, mesh, floats, blade, at, room, from, to)
		mmi.layers = Building.SUN_LAYERS
		mmi.remove_from_group(HeroIvy.GROUP)      # that one is the corridor's
	for c in plant.chunks.size() / 4:
		var count := plant.chunks[c * 4 + 1]
		if count == 0:
			continue
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		var floats := plant.unpack(plant.chunks[c * 4], count)
		if at.y > 3.2 or count < 40:
			hang.call(far, floats, at, 0.0, 0.0)
			continue
		hang.call(near, HeroIvy._part(floats, 0.0, 0.42), at, 0.0, LEAF_NEAR)
		hang.call(far, HeroIvy._part(floats, 0.42, 1.0), at, 0.0, LEAF_NEAR)
		hang.call(far, floats, at, LEAF_NEAR, 0.0)
	for mi in Hero.place(b, "front", "ivy", {"stem": stem}, &"outside"):
		var bits := String(mi.name).split("_")
		_plain(mi)
		mi.custom_aabb = AABB(Vector3(int(bits[2]) * 4.0, -0.2, 13.9), Vector3(4.0, 6.8, 1.0))
		# The stout stems near the ground come close by, over the plain ones that are always there.
		if bits[1] == "near":
			mi.visibility_range_end = 3.6


# ---------------------------------------------------------------- the ground, and what lies on it

static func _ground(b: Building) -> void:
	# The flat box keeps its collider; what is seen is the sculpted one.
	b._mesh_of(b.ground_box).visible = false
	var maps := {"map_albedo": load(DIR + "ground_albedo.jpg"), "map_normal": load(DIR + "ground_normal.png"), "map_data": load(DIR + "ground_data.png"),
		"litter_albedo": Mats.tex("leaves_forest_ground", "diff"), "litter_normal": Mats.tex("leaves_forest_ground", "nor_gl"), "stone_albedo": Mats.tex("plastered_stone_wall_2k", "diff"),
		"stone_normal": Mats.tex("plastered_stone_wall_2k", "nor_gl"), "wall_albedo": load(DIR + "wall_albedo.jpg"), "wall_data": load(DIR + "wall_data.png")}
	var near := _simple("ground", "hero_front_ground", maps)
	maps["sheet"] = false
	var forest := _simple("forest", "hero_front_ground", maps)
	var leaf := _simple("litter", "hero_litter", {"albedo_tex": load(HeroFloor.TEX % "leaves_diff"), "normal_tex": load(HeroFloor.TEX % "leaves_nor")})
	leaf.set_shader_parameter("pools", false)      # the corridor's water is not out here
	leaf.set_shader_parameter("bright", 2.1)
	var close := HeroFloor._leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.0, 0.98, 1.0, 0.76, 0.0])
	var far := HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	for mi in Hero.place(b, "front", "ground", {"ground": near, "forest": forest, "twigs": bark("bark")}, &"outside"):
		_plain(mi)
		var bits := String(mi.name).split("_")
		match bits[0]:
			"near", "far":
				mi.custom_aabb = AABB(Vector3([-3.7, 2.0, 7.0][int(bits[1])], YARD - 0.05, 14.1 + int(bits[2]) * 2.0), Vector3(5.0, 0.2, 2.1))
				if bits[0] == "near":
					mi.visibility_range_end = GROUND_NEAR
				else:
					mi.visibility_range_begin = GROUND_NEAR
			"leaves":
				for swarm: Array in [[close, 0.0, LITTER_NEAR], [far, LITTER_NEAR, 0.0]]:
					HeroFloor._show(b, HeroFloor._leaves(mi.mesh, swarm[0]), leaf, swarm[1], swarm[2], false).layers = Building.SUN_LAYERS
				mi.queue_free()
			"crumbs":
				HeroFloor._show(b, HeroFloor._crumbs(mi.mesh, HeroFloor._crumb_mesh()), _simple("crumb", "hero_crumb"), 0.0, 9.0, false).layers = Building.SUN_LAYERS
				mi.queue_free()


# ---------------------------------------------------------------- trees and undergrowth

static func bark(kind: String) -> ShaderMaterial:
	var birch := kind == "birch"
	return _simple("tree_" + kind, "hero_front_bark", {"albedo_tex": load(DIR + "birch_albedo.jpg") if birch else Mats.tex("bark_brown_02", "diff"),
		"normal_tex": load(DIR + "birch_normal.jpg") if birch else Mats.tex("bark_brown_02", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff"),
		"tone": Vector3(0.70, 0.68, 0.62) if birch else Vector3(0.62, 0.60, 0.56), "birch": 1.0 if birch else 0.0})


static func _trees(b: Building) -> void:
	var leaf := _simple("tree_leaf", "hero_front_leaf", {"leaf_tex": load(HeroFloor.TEX % "leaves_diff")})
	Mats._plants.append([leaf, 0.03])
	var parts := {}
	for mi in Hero.place(b, "front", "trees", {"birch": bark("birch"), "bark": bark("bark"), "leaf": leaf}, &"outside"):
		parts[String(mi.name)] = mi
	for t: Array in TREES:
		var foot := Vector3(t[1], YARD, t[2])
		b._tree(foot, 10.0, float(t[5]), true)
		for bit: String in ["trunk", "twigs", "leaves"]:
			var from: MeshInstance3D = parts["%s_%s" % [t[0], bit]]
			var mi := MeshInstance3D.new()
			mi.name = "Tree_" + bit
			mi.mesh = from.mesh
			mi.material_override = from.get_surface_override_material(0)
			mi.lod_bias = 0.4 if bit == "twigs" else 0.8
			mi.transform = Transform3D(Basis(Vector3.UP, t[3]).scaled(Vector3.ONE * float(t[4])), foot)
			_plain(mi)
			b._put(mi)
	for id: String in parts:
		(parts[id] as MeshInstance3D).queue_free()
	_forest(b)


## The trees nobody reaches: pictures standing in the mist, paler the further off, the near ones in front.
static func _forest(b: Building) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1973
	var spots: Array[Transform3D] = []
	var looks: Array[Color] = []
	var stand := func(p: Vector3, wide: float, high: float, cell: float) -> void:
		var deep := clampf((Vector2(p.x - 5.0, p.z - 19.0).length() - 8.0) / 26.0, 0.0, 1.0)
		spots.append(Transform3D(Basis.IDENTITY.scaled(Vector3(wide * (1.0 if rng.randf() < 0.5 else -1.0), high, 1.0)), p))
		looks.append(Color(cell, deep, rng.randf(), 1.0))
	for k in 230:
		var p := Vector3(rng.randf_range(-34.0, 46.0), YARD - 0.1, rng.randf_range(-16.0, 48.0))
		var near := Vector2(p.x - 5.0, p.z - 19.0)
		if (p.x > -1.2 and p.x < 17.2 and p.z < 15.0) or near.length() < 9.5 or (p.x > -5.6 and p.x < 21.0 and p.z > 13.5 and p.z < 25.5):
			continue
		var size := rng.randf_range(0.8, 1.25)
		if rng.randf() < 0.72:
			stand.call(p, 8.0 * size, 16.0 * size, float(rng.randi() % 3))
		else:
			stand.call(p, 3.4 * size, 3.2 * size, 3.0 + float(rng.randi() % 2))
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.center_offset = Vector3(0, 0.5, 0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = spots.size()
	for i in spots.size():
		mm.set_instance_transform(i, spots[i])
		mm.set_instance_custom_data(i, looks[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "Forest"
	mmi.multimesh = mm
	mmi.material_override = _simple("far_trees", "hero_front_far", {"trees": load(DIR + "forest.png")})
	mmi.layers = Building.SUN_LAYERS
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.custom_aabb = AABB(Vector3(-40, -1, -20), Vector3(92, 24, 74))
	b._put(mmi)


## Ferns, grass and young ivy (Greens), where nobody treads: along the wall, round the trees, in the lee of the car.
static func _greens(b: Building) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 877
	b._zone = &"outside"
	# [where, ferns, grass, ground ivy]
	for bed: Array in [[Rect2(-1.6, 14.4, 2.4, 1.7), 13, 6, 5], [Rect2(0.6, 14.35, 2.0, 0.6), 8, 5, 6], [Rect2(6.4, 14.4, 2.7, 1.3), 13, 7, 9], [Rect2(8.6, 14.8, 2.0, 2.6), 13, 6, 9], [Rect2(0.9, 16.5, 1.7, 1.9), 8, 7, 5], [Rect2(6.7, 15.9, 1.6, 2.3), 8, 6, 5],
			[Rect2(-1.8, 17.2, 3.0, 3.4), 10, 9, 6], [Rect2(7.0, 16.4, 2.4, 3.8), 9, 10, 7], [Rect2(9.2, 18.6, 3.6, 3.4), 12, 8, 6], [Rect2(-4.6, 14.6, 3.0, 6.0), 15, 8, 5], [Rect2(-3.0, 21.0, 5.6, 3.6), 13, 9, 4], [Rect2(6.6, 21.8, 7.0, 3.4), 13, 9, 4]]:
		var area: Rect2 = bed[0]
		for kind in 3:
			for k in int(bed[1 + kind] * [0.85, 0.6, 0.7][kind]):
				var at := Vector3(area.position.x + rng.randf() * area.size.x, YARD + 0.01, area.position.y + rng.randf() * area.size.y)
				var id: String = [["fern_a", "fern_b", "fern_c"], ["grass_a", "grass_c", "grass_b"], ["ivy_a", "ivy_b", "ivy_c"]][kind][rng.randi() % 3]
				var size: float = [rng.randf_range(0.9, 1.6), rng.randf_range(0.8, 1.4), rng.randf_range(0.9, 1.5)][kind]
				Greens.put(b, id, Transform3D((Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.15, 0.15))).scaled(Vector3.ONE * size), at))
