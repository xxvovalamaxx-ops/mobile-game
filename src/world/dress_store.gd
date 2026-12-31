class_name DressStore
extends RefCounted
## The locked storeroom, piece by piece: racked steel shelving, tins, soft boxes, a desk
## with its drawers out, a ceiling that came down. The models are ours (tools/models/store_*.py).

const DIR := "res://assets/models/own/store/"
const HOLE := Vector3(13.75, 2.9, 1.05)      # where the slab above is through (tools/models/store_room.py has it too)
const NEAR := 2.0            # metres from the middle of a unit at which its fine mesh takes over
const TIN_KG := {"tin_text": 0.42, "tin_band": 0.36, "tin_oval": 0.45, "tin_round": 0.4, "tin_open": 0.07}
const BOX_KG := {"box_shut": 2.6, "box_open": 0.9, "box_low": 0.6}

static var _made: Dictionary = {}       # material name -> Material
static var _scenes: Dictionary = {}     # file -> { mesh name -> [Mesh, Transform3D] } and "spots" -> { name -> Transform3D }


# ---------------------------------------------------------------- materials

static func _tex(file: String) -> Texture2D:
	return load(DIR + file) as Texture2D


static func _steel(shader: String, params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/%s.gdshader" % shader)
	if shader != "store_solid" and shader != "store_glass":
		m.set_shader_parameter(&"rust_tex", _tex("store_steel_diff.jpg"))
		m.set_shader_parameter(&"rust_normal", _tex("store_steel_nor.jpg"))
		m.set_shader_parameter(&"steel_data", _tex("store_steel_data.png"))
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


## The materials the models ask for by name.
static func mat(id: String) -> Material:
	if _made.has(id):
		return _made[id]
	var m: Material
	match id:
		"steel":
			m = _steel("store_steel", {"dust_color": Color(0.36, 0.335, 0.285), "coat": Color(0.225, 0.222, 0.21)})
		"steel_far":
			m = (mat("steel") as ShaderMaterial).duplicate()
			(m as ShaderMaterial).shader = _both_sides((m as ShaderMaterial).shader)
		"card":
			m = _goods({"paper_tint": Color(0.73, 0.755, 0.785)})
		"tin":
			m = _goods({"paper_tint": Color(0.88, 0.86, 0.82), "coat": Color(0.31, 0.29, 0.25), "coat_metal": 0.45, "coat_rough": 0.42, "tile": 0.32, "settle": 0.5, "rust_relief": 0.5})
		"crumb":
			m = _steel("store_solid", {"grain_tex": Mats.tex("grey_plaster_02", "diff"), "grain_normal": Mats.tex("grey_plaster_02", "nor_gl"), "tile": 0.12, "grain_mean": 0.2,
				"low": Color(0.23, 0.215, 0.195), "mid": Color(0.34, 0.327, 0.305), "high": Color(0.44, 0.425, 0.395)})
		"glass":
			m = _steel("store_glass", {"film_tex": _tex("store_steel_data.png")})
		"cabinet":
			m = _steel("store_steel", {"coat": Color(0.205, 0.212, 0.186), "tile": 1.3, "settle": 0.8, "rusted": -0.44})
		"tee":
			m = _steel("store_steel", {"coat": Color(0.29, 0.285, 0.26), "tile": 0.4})
		"bar":
			m = _steel("store_steel", {"rusted": 1.0, "tile": 0.25})
		"plaster":
			m = ShaderMaterial.new()
			m.shader = load("res://src/shaders/store_wall.gdshader")
			m.set_shader_parameter(&"noise_tex", Mats.noise())
			m.set_shader_parameter(&"paint_albedo", Mats.tex("blue_plaster_weathered_2k", "diff"))
			m.set_shader_parameter(&"plaster_albedo", Mats.tex("plastered_wall_2k", "diff"))
			m.set_shader_parameter(&"stone_albedo", Mats.tex("plastered_stone_wall_2k", "diff"))
			m.set_shader_parameter(&"stone_normal", Mats.tex("plastered_stone_wall_2k", "nor_gl"))
			m.set_shader_parameter(&"craze_tex", load(HeroWalls.DIR + "walls_craze.png"))
			m.set_shader_parameter(&"craze_normal", load(HeroWalls.DIR + "walls_craze_nrm.png"))
			m.set_shader_parameter(&"moss_tex", Mats.tex("concrete_moss", "diff"))
		"walls":
			m = HeroWalls.of("store")
		"board":
			m = _sheet({"core": Color(0.42, 0.38, 0.3), "core_from": 0.62, "tint": Color(0.80, 0.795, 0.75), "soil": 0.2, "soil_tex": Mats.noise(), "albedo_tex": _tex("store_tile_diff.jpg"), "normal_tex": _tex("store_tile_nor.jpg"), "arm_tex": null})
		"fallen":
			m = _sheet({"core": Color(0.36, 0.33, 0.28), "core_from": 0.62, "tint": Color(0.52, 0.5, 0.45), "soil": 0.8, "soil_tex": Mats.noise()})
		"page":
			m = _solid({"low": Color(0.15, 0.13, 0.1), "mid": Color(0.25, 0.23, 0.19), "high": Color(0.33, 0.31, 0.262), "tile": 0.9, "relief": 0.5})
			(m as ShaderMaterial).shader = _both_sides((m as ShaderMaterial).shader)
		"torch":
			m = ShaderMaterial.new()
			m.shader = load("res://src/shaders/store_torch.gdshader")
			m.set_shader_parameter(&"order_tex", _tex("store_steel_data.png"))
		"rubber":
			m = Mats.flat(Color(0.12, 0.12, 0.12), 0.85)
		"mirror":
			m = StandardMaterial3D.new()
			m.albedo_color = Color(0.36, 0.34, 0.29)
			m.metallic = 0.7
			m.roughness = 0.45
		"pane":
			m = StandardMaterial3D.new()
			m.albedo_color = Color(0.3, 0.28, 0.23, 0.42)
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.roughness = 0.12
		"paper":
			m = _sheet({"core": Color(0.325, 0.285, 0.21), "core_from": 0.75, "tint": Color(0.66, 0.635, 0.58), "lengths": true, "soil_tex": Mats.noise()})
			m.shader = _both_sides(m.shader)
		"veneer":
			m = _sheet({"core": Color(0.33, 0.27, 0.2), "core_from": 0.95, "relief": 1.2, "tint": Color(0.7, 0.68, 0.66)})
		"lath":
			m = _solid({"low": Color(0.16, 0.12, 0.09), "mid": Color(0.27, 0.22, 0.17), "high": Color(0.36, 0.31, 0.25)})
		"brick":
			m = _solid({"low": Color(0.115, 0.083, 0.072), "mid": Color(0.185, 0.128, 0.108), "high": Color(0.25, 0.21, 0.185), "tile": 0.5, "relief": 1.5})
		"mortar":
			m = _solid({"low": Color(0.15, 0.142, 0.125), "mid": Color(0.215, 0.205, 0.182), "tile": 0.6, "relief": 1.5})
		"wool":
			m = _solid({"low": Color(0.085, 0.072, 0.045), "mid": Color(0.2, 0.172, 0.112), "high": Color(0.29, 0.255, 0.175), "tile": 0.07, "relief": 2.0})
		"void":
			m = _solid({"low": Color(0.1, 0.09, 0.08), "mid": Color(0.19, 0.16, 0.13), "high": Color(0.25, 0.2, 0.16), "tile": 0.9})
		"cable":
			m = Mats.flat(Color(0.09, 0.085, 0.08), 0.6)
		"slab":
			m = _solid({"low": Color(0.15, 0.144, 0.126), "mid": Color(0.24, 0.232, 0.207), "high": Color(0.335, 0.325, 0.294), "tile": 0.22, "relief": 2.2, "soil": 0.9, "soil_tex": Mats.noise()})
		"sky":
			m = ShaderMaterial.new()
			m.shader = load("res://src/shaders/store_hole.gdshader")
			m.set_shader_parameter(&"noise_tex", Mats.noise())
		_:
			push_warning("No storeroom material called " + id)
			m = Mats.get_mat(&"metal")
	_made[id] = m
	return m


static func _solid(params: Dictionary) -> ShaderMaterial:
	params.merge({"grain_tex": Mats.tex("grey_plaster_02", "diff"), "grain_normal": Mats.tex("grey_plaster_02", "nor_gl"), "grain_mean": 0.2})
	return _steel("store_solid", params)


static func _sheet(params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/store_sheet.gdshader")
	m.set_shader_parameter(&"albedo_tex", _tex("store_sheet_diff.jpg"))
	m.set_shader_parameter(&"normal_tex", _tex("store_sheet_nor.jpg"))
	m.set_shader_parameter(&"arm_tex", _tex("store_sheet_arm.jpg"))
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


static func _both_sides(from: Shader) -> Shader:
	var out := Shader.new()
	out.code = from.code.replace("shader_type spatial;", "shader_type spatial;\nrender_mode cull_disabled;")
	return out


static func _goods(params: Dictionary) -> ShaderMaterial:
	var m := _steel("store_goods", params)
	m.set_shader_parameter(&"paper_tex", _tex("store_paper_diff.jpg"))
	m.set_shader_parameter(&"paper_normal", _tex("store_paper_nor.jpg"))
	m.set_shader_parameter(&"paper_arm", _tex("store_paper_arm.jpg"))
	return m


# ---------------------------------------------------------------- models

static func _open(file: String) -> Dictionary:
	if _scenes.has(file):
		return _scenes[file]
	var out := {"spots": {}}
	var root := (load(DIR + file + ".glb") as PackedScene).instantiate() as Node3D
	for n: Node in root.get_children():
		if n is MeshInstance3D:
			out[String(n.name)] = [(n as MeshInstance3D).mesh, (n as MeshInstance3D).transform]
		elif n is Node3D:
			out.spots[String(n.name)] = (n as Node3D).transform
	root.free()
	_scenes[file] = out
	return out


## One or all of the meshes in a file, in our materials.
static func piece(file: String, only: String = "") -> Node3D:
	var holder := Node3D.new()
	holder.name = only if only != "" else file
	var got := _open(file)
	for key: String in got:
		if key == "spots" or (only != "" and key != only):
			continue
		var mi := MeshInstance3D.new()
		mi.lod_bias = 0.25 if file == "debris" else (0.35 if file.begins_with("shelf_") or file == "boxes" else (0.25 if file in ["partition", "tins", "ceiling", "paper"] else (0.6 if file == "torch" else 0.3)))
		mi.name = key
		mi.mesh = got[key][0]
		mi.transform = got[key][1]
		for s in mi.mesh.get_surface_count():
			var own := mi.mesh.surface_get_material(s)
			var id := own.resource_name if own != null else "steel"
			mi.set_surface_override_material(s, mat(id))
			# Every hole and bolt up close; from across the room only the skin of it.
			if key == "steel_far":
				mi.visibility_range_begin = NEAR
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif key == "steel":
				mi.visibility_range_end = NEAR
			if id == "glass" or id == "crumb":
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(mi)
	return holder


static func spots(file: String) -> Dictionary:
	return _open(file).spots


## A torch somebody put down when its battery died. It lies on its side, lens towards +X.
static func dead_torch() -> Node3D:
	return piece("torch", "torch")


# ---------------------------------------------------------------- the room

static func dress(b: Building) -> void:
	var kept := b._rng.state
	b._rng.seed = 1971
	var names := ["plaster", "mortar", "brick", "veneer", "bar", "crumb", "walls"]
	var mats := {}
	for id: String in names:
		mats[id] = mat(id)
	for file: String in ["plaster", "walls"]:       # what they are made of; the pier and the skirting
		for mi: MeshInstance3D in Hero.place(b, "store", file, mats, &"store", [&"wall"]):
			if not mi.name.begins_with("pier"):
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # there is nothing behind a wall
				mi.lod_bias = 0.28
	for file: String in ["partition", "skirt", "paper", "ceiling", "debris"]:
		var n := Node3D.new()
		for key: String in _open(file):
			if key != "spots" and not key.begins_with("slab_"):
				var part := piece(file, key)
				(part.get_child(0) as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if key == "peels" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # their shade is in the mesh
				n.add_child(part)
		b._put(n)
	_partition(b)
	# Two racked over against the partition, one down on its corner behind them; the loaded one close by on the right.
	_shelf(b, "shelf_a", Vector3(12.09, 0, 1.6), PI * 0.5 - 0.15)
	_shelf(b, "shelf_b", Vector3(12.05, 0, 0.56), PI * 0.5 - 0.04)
	_shelf(b, "shelf_d", Vector3(12.42, 0, -0.5), 0.04)
	_shelf(b, "shelf_c", Vector3(14.95, 0, 2.02), -PI * 0.5 + 0.18)
	_desk(b, Vector3(15.18, 0, -0.43))
	_cabinet(b, Vector3(15.45, 0, 0.66))
	# In the way: boxes somebody was carrying, a drawer, tins, boards you can lift.
	_stand(b, "box_open", Transform3D(Basis(Vector3.UP, 0.45), Vector3(12.95, 0.006, 0.35)))
	_stand(b, "box_low", Transform3D(Basis(Vector3.UP, 2.2), Vector3(12.72, 0.02, 2.35)))
	_stand(b, "box_shut", Transform3D(Basis(Vector3.UP, 0.25) * Basis(Vector3.RIGHT, -0.06), Vector3(14.45, 0.05, 0.98)))
	_stand(b, "tin_open", Transform3D(Basis(Vector3.UP, 2.0) * Basis(Vector3.BACK, PI * 0.5), Vector3(13.95, 0.047, 0.35)))
	_stand(b, "tin_oval", Transform3D(Basis(Vector3.UP, 0.4), Vector3(14.9, 0.752, -0.5)))
	_stand(b, "tin_round", Transform3D(Basis(Vector3.UP, 1.1) * Basis(Vector3.BACK, PI * 0.5), Vector3(12.85, 0.05, 1.35)))
	_lay(b, piece("desk", "drawer_1"), _size("desk", "drawer_1"), Transform3D(Basis(Vector3.UP, 0.7), Vector3(14.5, 0.05, 0.42)), &"wood", 1.8, false)
	for at: Array in [["slab_0", Vector3(12.8, 0.004, 2.05), 0.6], ["slab_1", Vector3(14.35, 0.01, 2.75), 2.1], ["slab_2", Vector3(13.95, 0.004, 1.75), 4.0], ["slab_3", Vector3(13.2, 0.004, 0.1), 1.2]]:
		_lay(b, piece("debris", at[0]), _size("debris", at[0]), Transform3D(Basis(Vector3.UP, at[2]), at[1]), &"wood", 0.9, false)
	# Rain has been finding the hole for years, and runs to the door.
	var wet := b.floors[&"store"] as ShaderMaterial
	wet.set_shader_parameter(&"wall_tone", Vector3(0.085, 0.084, 0.072))    # what the water mirrors: these walls, not the clinic's green
	wet.set_shader_parameter(&"wet_amount", 0.5)
	wet.set_shader_parameter(&"band_tone", Vector3(0.7, 0.68, 0.6))
	wet.set_shader_parameter(&"tint", Color(0.59, 0.57, 0.53))
	wet.set_shader_parameter(&"litter_amount", 0.12)
	wet.set_shader_parameter(&"moss_amount", 0.12)
	b._puddle(&"store", Vector2(13.6, 1.35), Vector2(0.55, 0.7))
	b._puddle(&"store", Vector2(13.35, 2.7), Vector2(0.38, 0.55))
	b._drip(Vector3(HOLE.x - 0.1, 2.86, HOLE.z + 0.2), &"store")
	_ivy(b)
	b._litter(Rect2(11.95, -0.6, 3.8, 4.7), 14, false)
	_grey_light(b)
	b._rng.state = kept


## The room is cut down to four metres by a stud wall; behind it there is nothing anybody can reach.
static func _partition(b: Building) -> void:
	var body := StaticBody3D.new()
	body.name = "StorePartition"
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = Vector3(11.7, 1.5, 1.85)
	body.add_to_group(&"nav")
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.1, 3.0, 5.3)
	cs.shape = shape
	body.add_child(cs)
	b.add_child(body)


## The plain stand-ins for things you can pick up are painted like toys; in here they are as dirty as the rest.
## Real models have materials of their own and are left alone.
static func dim(thing: Node) -> void:
	for n: Node in thing.find_children("*", "MeshInstance3D", true, false):
		var m := (n as MeshInstance3D).material_override as ShaderMaterial
		if m == null or m.shader != Mats.FLAT:
			continue
		var c: Color = m.get_shader_parameter(&"color")
		var grey := c.get_luminance()
		c = c.lerp(Color(grey, grey * 0.95, grey * 0.8), 0.72).darkened(0.52)
		(n as MeshInstance3D).material_override = Mats.flat(Color(c.r, c.g, c.b), 0.75, 0.1)


## Everything on a unit is loose; what holds it up is the unit's own bent shelves.
static func _shelf(b: Building, file: String, pos: Vector3, yaw: float) -> void:
	var xf := Transform3D(Basis(Vector3.UP, yaw), pos)
	var vis := piece(file)
	vis.transform = xf
	b._put(vis)
	_shade(vis, _unit_shade(spots(file)))
	var body := StaticBody3D.new()
	body.collision_layer = 1 << 6          # feet and bodies, not fingers: you reach between the shelves
	body.collision_mask = 0
	body.transform = xf
	body.add_to_group(&"nav")
	var at := spots(file)
	for key: String in at:
		var here: Transform3D = at[key]
		if key.begins_with("plate_"):
			var cs := CollisionShape3D.new()
			var shape := BoxShape3D.new()
			shape.size = Vector3(0.9, 0.04, 0.45)
			cs.shape = shape
			cs.transform = here * Transform3D(Basis.IDENTITY, Vector3(0, -0.02, 0))
			body.add_child(cs)
			continue
		var kind := key.trim_prefix("spot_").rsplit("_", true, 1)[0]
		if kind.begins_with("item_"):
			var p := b._item(StringName(kind.trim_prefix("item_")), Vector3.ZERO)
			p.transform = xf * here
			dim(p)
		else:
			_stand(b, kind, xf * here)
	b.add_child(body)


## Put a tin, a box or the torch somewhere, resting on its foot at `at`.
static func _stand(b: Building, kind: String, at: Transform3D) -> Loose:
	if kind == "torch":
		return _lay(b, dead_torch(), _size("torch", "torch"), at, &"metal", 0.5, true)
	var box := kind.begins_with("box_")
	var size := _size("boxes" if box else "tins", kind)
	var vis := piece("boxes" if box else "tins", kind)
	if box:
		var crate := BoxMesh.new()
		crate.size = size * Vector3(0.9, 0.8, 0.9) if kind == "box_shut" else size * Vector3(0.74, 0.62, 0.74)
		_shade(vis, crate, Transform3D(Basis.IDENTITY, Vector3(0, crate.size.y * 0.5, 0)))
	else:
		var can := CylinderMesh.new()
		can.height = size.y - 0.004
		can.top_radius = size.z * 0.46
		can.bottom_radius = can.top_radius
		can.radial_segments = 14
		can.rings = 0
		_shade(vis, can, Transform3D(Basis.IDENTITY, Vector3(0, size.y * 0.5, 0)))
	var l := _lay(b, vis, size, at, &"cloth" if box else &"metal", BOX_KG[kind] if box else TIN_KG[kind], not box, not box)
	if box:
		l.display_name = "Box"
	return l


## Only `coarse` throws the shadow of what is under `vis`: slots and torn edges are too fine for the torch's map.
static func _shade(vis: Node3D, coarse: Mesh, at: Transform3D = Transform3D.IDENTITY) -> void:
	for n: Node in vis.find_children("*", "MeshInstance3D", true, false):
		(n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mi := MeshInstance3D.new()
	mi.name = "Shade"
	mi.mesh = coarse
	mi.transform = at
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	vis.add_child(mi)


## A unit as ten plain boxes: five shelves, four posts.
static func _unit_shade(at: Dictionary) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var plate := BoxMesh.new()
	plate.size = Vector3(0.89, 0.03, 0.44)
	for i in 5:
		if at.has("plate_%d" % i):
			st.append_from(plate, 0, (at["plate_%d" % i] as Transform3D) * Transform3D(Basis.IDENTITY, Vector3(0, -0.018, 0)))
	var low: Transform3D = at.plate_0
	var top: Transform3D = at.plate_4
	for x: float in [-0.43, 0.43]:
		for z: float in [-0.205, 0.205]:
			var a := low * Vector3(x, 0, z)
			var c := top * Vector3(x, 0, z)
			a -= (c - a) * (a.y / (c.y - a.y))
			var post := BoxMesh.new()
			post.size = Vector3(0.036, a.distance_to(c), 0.036)
			st.append_from(post, 0, Transform3D(Basis(Quaternion(Vector3.UP, (c - a).normalized())), (a + c) * 0.5))
	return st.commit()


static func _size(file: String, only: String) -> Vector3:
	return ((_open(file)[only] as Array)[0] as Mesh).get_aabb().size


static func _lay(b: Building, vis: Node3D, size: Vector3, at: Transform3D, material: StringName, mass: float, small: bool, round: bool = false) -> Loose:
	var l := b._add_loose(vis, size, Vector3.ZERO, 0.0, material, mass, small, round)
	l.transform = at * Transform3D(Basis.IDENTITY, Vector3(0, size.y * 0.5 + 0.001, 0))
	return l


static func _desk(b: Building, pos: Vector3) -> void:
	var vis := piece("desk", "desk")
	vis.position = pos
	b._put(vis)
	for x: float in [-0.44, 0.44]:
		b._blocker(pos + Vector3(x - 0.2, 0.0, -0.32), pos + Vector3(x + 0.2, 0.72, 0.31))
	b._blocker(pos + Vector3(-0.68, 0.722, -0.35), pos + Vector3(0.68, 0.748, 0.35))
	# Somebody went through it: [drawer, side, height, how far out].
	for d: Array in [[2, -1.0, 0.496, 0.34], [1, -1.0, 0.279, 0.2], [0, -1.0, 0.072, 0.03], [2, 1.0, 0.496, 0.1], [1, 1.0, 0.279, 0.0], [0, 1.0, 0.072, 0.29]]:
		var size := _size("desk", "drawer_%d" % d[0])
		var drawer := b._drawer(pos + Vector3(d[1] * 0.44, d[2], 0.329), 0.0, 0.352, 0.5, size.y, [])
		for old: Node in drawer.get_children():
			if old is MeshInstance3D:
				old.queue_free()
		drawer.add_child(piece("desk", "drawer_%d" % d[0]))
		drawer.value = d[3]
		drawer._apply()


## Four drawers of steel with their backs to the wall, rifled, one foot rusted short.
static func _cabinet(b: Building, pos: Vector3) -> void:
	var root := fallen_cabinet(pos)
	b._put(root)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.transform = root.transform
	body.add_to_group(&"nav")
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.46, 1.32, 0.66)
	cs.shape = shape
	cs.position = Vector3(0, 0.66, 0.0)
	body.add_child(cs)
	b.add_child(body)


static func fallen_cabinet(pos: Vector3) -> Node3D:
	var root := Node3D.new()
	root.transform = Transform3D(Basis(Vector3.UP, -PI * 0.5 + 0.13) * Basis(Vector3.BACK, 0.055), pos)
	root.add_child(piece("cabinet", "cabinet"))
	for d: Array in [[0, 0.34, 0], [1, 0.05, 0], [2, 0.42, 1], [3, 0.14, 0]]:       # [which, how far out, which model]
		var front := piece("cabinet", "file_%d" % d[2])
		front.position = Vector3(0, 0.05 + 0.311 * int(d[0]), 0.312 + float(d[1]))
		root.add_child(front)
	return root


## Daylight has found its way down through the floor above. The path tracer gets a patch
## of sky; until a bake has seen this room's walls a weak lamp stands in for it.
static func _grey_light(b: Building) -> void:
	b.bake_lights.append({"at": HOLE + Vector3(0, 0.04, 0), "facing": Vector3.DOWN, "size": Vector2(0.72, 0.55), "level": 2.0, "color": Color(0.8, 0.9, 1.0)})
	if b.for_baking:
		return
	if not ResourceLoader.exists(Hero.LIT % "store_plaster_wall_north"):
		_stand_in_lamp(b)
	# The damp in it: wide and faint, a paleness rather than a beam.
	var haze := (Mats.get_mat(&"shaft") as ShaderMaterial).duplicate() as ShaderMaterial
	haze.set_shader_parameter(&"strength", 0.01)
	haze.set_shader_parameter(&"color", Color(0.7, 0.71, 0.69))
	for roll: float in [0.2, 1.2, 2.3]:
		var shaft := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(1.5, 2.7)
		shaft.mesh = quad
		shaft.material_override = haze
		shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		shaft.transform = Transform3D(Basis(Vector3.UP, roll), HOLE - Vector3(0.05, 1.3, -0.04))
		b._put(shaft)


## Ivy that came down through the hole and along the back wall: the corridor's own leaves, hung here.
static func _ivy(b: Building) -> void:
	if b.for_baking:
		return
	var rng := b._rng
	var floats := PackedFloat32Array()
	for i in 11:
		var a := rng.randf() * TAU
		_creeper(b, floats, HOLE + Vector3(cos(a) * 0.42, 0.0, sin(a) * 0.3), Vector3(cos(a), 0.0, sin(a)), rng.randf_range(0.2, 1.15), 0.05)
	for i in 34:
		var x := 15.8 - 2.7 * pow(rng.randf(), 1.35)
		_creeper(b, floats, Vector3(x, 2.68, -0.715 + rng.randf() * 0.03), Vector3.BACK, rng.randf_range(0.2, 0.5 + 1.1 * clampf((x - 13.2) / 2.6, 0.0, 1.0)), 0.0)
	var plant := load(HeroIvy.DATA) as HeroIvy
	if plant == null or floats.is_empty():
		return
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	blade.set_shader_parameter(&"sway", HeroIvy.SWAY)
	Mats._plants.append([blade, HeroIvy.SWAY])
	var middle := Vector3(14.3, 1.9, 0.0)
	var count := floats.size() / HeroIvy.FLOATS
	for i in count:
		for axis in 3:
			floats[i * HeroIvy.FLOATS + 3 + axis * 4] -= middle[axis]
	var room := AABB(Vector3(-1.9, -1.9, -0.9), Vector3(3.6, 3.0, 3.0))
	HeroIvy._show(b, HeroIvy._near_mesh(table), floats, blade, middle, room, 0.0, 2.6)
	HeroIvy._show(b, HeroIvy._far_mesh(table), floats, blade, middle, room, 2.6, 0.0)


## One runner hanging from `top`, leaning on `out`: leaves in twos and threes, tips down, youngest at the end.
static func _creeper(b: Building, floats: PackedFloat32Array, top: Vector3, out: Vector3, length: float, swing: float) -> void:
	var rng := b._rng
	var phase := rng.randf() * TAU
	var p := top
	var drift := Vector3.ZERO
	var depth := 0.0
	var side := out.cross(Vector3.UP).normalized()
	while depth < length:
		var seg := rng.randf_range(0.035, 0.07)
		drift = drift * 0.75 + side * rng.randf_range(-0.22, 0.22) + out * rng.randf_range(-0.08, 0.08) * (1.0 if swing > 0.0 else 0.2)
		var next := p + (Vector3.DOWN + drift).normalized() * seg
		var along := (next - p).normalized()
		var flat := along.cross(out).normalized()
		b._push_leaf(Basis(flat * 0.0045, along * seg, flat.cross(along)), p, Color(0.05, 0.045, 0.03), -1.0, (depth + seg) * swing, phase, depth * swing)
		var young := depth / length
		for k in rng.randi_range(1, 3):
			var size := rng.randf_range(0.03, 0.062) * (1.0 - 0.55 * young)
			var face := (out + side * rng.randf_range(-1.1, 1.1) + Vector3.UP * rng.randf_range(-0.1, 0.7)).normalized()
			var tip := (Vector3.DOWN + side * rng.randf_range(-0.8, 0.8) + out * rng.randf_range(0.0, 0.5))
			tip = tip - face * tip.dot(face)
			if tip.length() < 0.2:
				continue                   # pointing straight at you: no such leaf
			tip = tip.normalized()
			var hold := p.lerp(next, rng.randf())
			var at := hold + face * rng.randf_range(0.008, 0.03) + tip * size * 0.25 + side * rng.randf_range(-0.02, 0.02)
			var turn := Basis(tip.cross(face), tip, face) * size
			var stalk := turn.inverse() * (hold - at)
			for axis in 3:
				floats.append_array([turn.x[axis], turn.y[axis], turn.z[axis], at[axis]])
			floats.append_array([stalk.x, stalk.y, stalk.z, rng.randf_range(0.55, 1.0), float(rng.randi() % 5) + clampf(young * young, 0.0, 0.95), (depth + seg) * (1.0 if swing > 0.0 else 0.25), phase, rng.randf()])
		p = next
		depth += seg


static func _stand_in_lamp(b: Building) -> void:
	var lamp := SpotLight3D.new()
	lamp.position = HOLE + Vector3(0, 0.02, 0)
	lamp.basis = Basis.looking_at(Vector3(-0.12, -1.0, 0.1).normalized(), Vector3.FORWARD)
	lamp.spot_range = 3.5
	lamp.spot_angle = 38.0
	lamp.spot_angle_attenuation = 0.8
	lamp.spot_attenuation = 0.6
	lamp.light_color = Color(0.76, 0.87, 0.92)
	lamp.light_energy = 5.0
	lamp.light_specular = 0.12              # or every wet joint in the floor becomes a wire of light
	lamp.shadow_enabled = false
	b._put(lamp)
