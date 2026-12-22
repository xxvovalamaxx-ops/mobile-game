class_name DressStore
extends RefCounted
## The locked storeroom, piece by piece: racked steel shelving, tins, soft boxes, a desk
## with its drawers out, a ceiling that came down. The models are ours (tools/models/store_*.py).

const DIR := "res://assets/models/own/store/"
const HOLE := Vector3(13.75, 2.9, 1.05)      # where the slab above is through (tools/models/store_room.py has it too)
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
			m = _steel("store_steel", {"coat": Color(0.31, 0.315, 0.308)})
		"card":
			m = _goods({})
		"tin":
			m = _goods({"coat": Color(0.36, 0.34, 0.3), "coat_metal": 0.45, "coat_rough": 0.42, "tile": 0.32, "settle": 0.5, "rust_relief": 0.5})
		"crumb":
			m = _steel("store_solid", {"grain_tex": Mats.tex("grey_plaster_02", "diff"), "grain_normal": Mats.tex("grey_plaster_02", "nor_gl"), "tile": 0.12, "grain_mean": 0.2,
				"low": Color(0.25, 0.22, 0.18), "mid": Color(0.42, 0.385, 0.33), "high": Color(0.56, 0.52, 0.45)})
		"glass":
			m = _steel("store_glass", {"film_tex": _tex("store_steel_data.png")})
		"cabinet":
			m = _steel("store_steel", {"coat": Color(0.3, 0.31, 0.275), "tile": 0.85, "settle": 0.8, "rusted": -0.12})
		"tee":
			m = _steel("store_steel", {"coat": Color(0.45, 0.45, 0.42), "tile": 0.4})
		"bar":
			m = _steel("store_steel", {"rusted": 1.0, "tile": 0.25})
		"plaster":
			m = ShaderMaterial.new()
			m.shader = load("res://src/shaders/store_wall.gdshader")
			m.set_shader_parameter(&"plaster_tex", Mats.tex("grey_plaster_02", "diff"))
			m.set_shader_parameter(&"plaster_normal", Mats.tex("grey_plaster_02", "nor_gl"))
			m.set_shader_parameter(&"moss_tex", Mats.tex("concrete_moss", "diff"))
			m.set_shader_parameter(&"order_tex", _tex("store_steel_data.png"))
		"board":
			m = _sheet({"core": Color(0.5, 0.45, 0.36), "core_from": 0.62})
		"fallen":
			m = _sheet({"core": Color(0.36, 0.33, 0.28), "core_from": 0.62, "tint": Color(0.72, 0.7, 0.67)})
		"page":
			m = _solid({"low": Color(0.3, 0.26, 0.19), "mid": Color(0.5, 0.46, 0.37), "high": Color(0.6, 0.56, 0.47), "tile": 0.9, "relief": 0.5})
			(m as ShaderMaterial).shader = _both_sides((m as ShaderMaterial).shader)
		"torch":
			m = ShaderMaterial.new()
			m.shader = load("res://src/shaders/store_torch.gdshader")
			m.set_shader_parameter(&"order_tex", _tex("store_steel_data.png"))
		"rubber":
			m = Mats.flat(Color(0.12, 0.12, 0.12), 0.85)
		"mirror":
			m = StandardMaterial3D.new()
			m.albedo_color = Color(0.62, 0.6, 0.52)
			m.metallic = 0.6
			m.roughness = 0.34
		"pane":
			m = StandardMaterial3D.new()
			m.albedo_color = Color(0.5, 0.48, 0.42, 0.3)
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.roughness = 0.12
		"paper":
			m = _sheet({"core": Color(0.55, 0.5, 0.4), "core_from": 1.2})
			m.shader = _both_sides(m.shader)
		"veneer":
			m = _sheet({"core": Color(0.42, 0.33, 0.23), "core_from": 0.95, "relief": 1.2})
		"lath":
			m = _solid({"low": Color(0.16, 0.12, 0.09), "mid": Color(0.27, 0.22, 0.17), "high": Color(0.36, 0.31, 0.25)})
		"brick":
			m = _solid({"low": Color(0.2, 0.135, 0.115), "mid": Color(0.31, 0.2, 0.165), "high": Color(0.4, 0.32, 0.275), "tile": 0.5, "relief": 1.5})
		"mortar":
			m = _solid({"low": Color(0.24, 0.225, 0.2), "mid": Color(0.33, 0.315, 0.285), "tile": 0.6, "relief": 1.5})
		"wool":
			m = _solid({"low": Color(0.2, 0.175, 0.13), "mid": Color(0.35, 0.31, 0.235), "high": Color(0.46, 0.42, 0.34), "tile": 0.2, "relief": 2.0})
		"void":
			m = _solid({"low": Color(0.1, 0.09, 0.08), "mid": Color(0.19, 0.16, 0.13), "high": Color(0.25, 0.2, 0.16), "tile": 0.9})
		"cable":
			m = Mats.flat(Color(0.09, 0.085, 0.08), 0.6)
		"sky":
			m = StandardMaterial3D.new()
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.disable_fog = true
			m.albedo_color = Color(0.62, 0.68, 0.7)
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
		mi.lod_bias = 0.55 if file.begins_with("shelf_") else 0.7
		mi.name = key
		mi.mesh = got[key][0]
		mi.transform = got[key][1]
		for s in mi.mesh.get_surface_count():
			var own := mi.mesh.surface_get_material(s)
			var id := own.resource_name if own != null else "steel"
			mi.set_surface_override_material(s, mat(id))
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
	var names := ["plaster", "mortar", "brick", "veneer", "bar", "crumb"]
	var mats := {}
	for id: String in names:
		mats[id] = mat(id)
	for mi: MeshInstance3D in Hero.place(b, "store", "walls", mats, &"store", [&"wall"]):
		if not mi.name.begins_with("pier"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # there is nothing behind a wall
	for file: String in ["paper", "ceiling", "debris"]:
		var n := Node3D.new()
		for key: String in _open(file):
			if key != "spots" and not key.begins_with("slab_"):
				var part := piece(file, key)
				if file == "ceiling":
					(part.get_child(0) as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				n.add_child(part)
		b._put(n)
	# Two racked over along the west wall, one down on its corner at the back, the loaded one by the door.
	_shelf(b, "shelf_a", Vector3(10.72, 0, 0.98), PI * 0.5 - 0.42)
	_shelf(b, "shelf_b", Vector3(10.52, 0, -0.08), PI * 0.5 - 0.2)
	_shelf(b, "shelf_d", Vector3(11.62, 0, -0.51), -0.03)
	_shelf(b, "shelf_c", Vector3(15.42, 0, 1.55), -PI * 0.5 + 0.1)
	_desk(b, Vector3(12.95, 0, -0.42))
	_cabinet(b, Vector3(14.24, 0, -0.38))
	# On the floor: a box somebody carried half way, tins, boards you can lift.
	_stand(b, "box_open", Transform3D(Basis(Vector3.UP, 0.5), Vector3(11.75, 0.003, 0.12)))
	_stand(b, "tin_open", Transform3D(Basis(Vector3.UP, 2.0) * Basis(Vector3.BACK, PI * 0.5), Vector3(14.6, 0.047, 0.55)))
	_stand(b, "tin_oval", Transform3D(Basis(Vector3.UP, 0.4), Vector3(13.32, 0.752, -0.5)))
	_stand(b, "tin_round", Transform3D(Basis(Vector3.UP, 1.1) * Basis(Vector3.BACK, PI * 0.5), Vector3(11.9, 0.05, 2.0)))
	for s: Array in [["slab_0", Vector3(12.05, 0.012, 1.95), 0.6], ["slab_1", Vector3(14.72, 0.02, 2.5), 2.1], ["slab_2", Vector3(13.5, 0.012, 0.62), 4.0]]:
		var size := _size("debris", s[0])
		_lay(b, piece("debris", s[0]), size, Transform3D(Basis(Vector3.UP, s[2]), s[1]), &"wood", 0.9, false)
	# Rain has been finding the hole for years.
	b._puddle(&"store", Vector2(13.55, 1.5), Vector2(0.62, 0.42))
	b._drip(Vector3(HOLE.x - 0.1, 2.86, HOLE.z + 0.2), &"store")
	for i in 9:
		var a := b._rng.randf() * TAU
		b._strand(HOLE + Vector3(cos(a) * 0.42, -0.02, sin(a) * 0.32), b._rng.randf_range(0.25, 1.05), false)
	b._ivy(Vector3(13.9, 1.5, -0.755), Vector3(1.7, 0, 0), Vector3(0, 1.1, 0), Vector3.BACK, 60, false)
	b._drape(Vector3(13.6, 2.6, -0.6), Vector3(15.6, 2.6, -0.7), 9, 0.6)
	b._litter(Rect2(10.3, -0.6, 5.4, 4.9), 26, false)
	_grey_light(b)
	b._rng.state = kept


## Everything on a unit is loose; what holds it up is the unit's own bent shelves.
static func _shelf(b: Building, file: String, pos: Vector3, yaw: float) -> void:
	var xf := Transform3D(Basis(Vector3.UP, yaw), pos)
	var vis := piece(file)
	vis.transform = xf
	b._put(vis)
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
		else:
			_stand(b, kind, xf * here)
	b.add_child(body)


## Put a tin, a box or the torch somewhere, resting on its foot at `at`.
static func _stand(b: Building, kind: String, at: Transform3D) -> Loose:
	if kind == "torch":
		return _lay(b, dead_torch(), _size("torch", "torch"), at, &"metal", 0.5, true)
	var box := kind.begins_with("box_")
	var size := _size("boxes" if box else "tins", kind)
	var l := _lay(b, piece("boxes" if box else "tins", kind), size, at, &"cloth" if box else &"metal", BOX_KG[kind] if box else TIN_KG[kind], not box, not box)
	if box:
		l.display_name = "Box"
	return l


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


## Four drawers of steel, over on its corner with its shoulder on the desk.
static func _cabinet(b: Building, pos: Vector3) -> void:
	var xf := Transform3D(Basis(Vector3.BACK, 0.62), pos) * Transform3D(Basis.IDENTITY, Vector3(0.23, 0, 0))
	var root := Node3D.new()
	root.transform = xf
	root.add_child(piece("cabinet", "cabinet"))
	for d: Array in [[0, 0.3, 0], [1, 0.0, 0], [2, 0.16, 1], [3, 0.36, 0]]:       # [which, how far out, which model]
		var front := piece("cabinet", "file_%d" % d[2])
		front.position = Vector3(0, 0.05 + 0.311 * int(d[0]), 0.312 + float(d[1]))
		root.add_child(front)
	b._put(root)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.transform = xf
	body.add_to_group(&"nav")
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.46, 1.32, 0.66)
	cs.shape = shape
	cs.position = Vector3(0, 0.66, 0.0)
	body.add_child(cs)
	b.add_child(body)


## Daylight has found its way down through the floor above. The path tracer gets a patch
## of sky; until the bake (and for a glint on the water after it) there is a weak lamp.
static func _grey_light(b: Building) -> void:
	b.bake_lights.append({"at": HOLE + Vector3(0, 0.04, 0), "facing": Vector3.DOWN, "size": Vector2(0.72, 0.55), "level": 2.0, "color": Color(0.8, 0.9, 1.0)})
	if b.for_baking:
		return
	var lamp := SpotLight3D.new()
	lamp.position = HOLE + Vector3(0, 0.02, 0)
	lamp.basis = Basis.looking_at(Vector3(-0.12, -1.0, 0.1).normalized(), Vector3.FORWARD)
	lamp.spot_range = 3.4
	lamp.spot_angle = 38.0
	lamp.spot_angle_attenuation = 0.8
	lamp.spot_attenuation = 0.6
	lamp.light_color = Color(0.76, 0.87, 0.92)
	lamp.light_energy = 1.3
	lamp.shadow_enabled = false
	b._put(lamp)
	b._day_lights.append([lamp, lamp.light_energy])
	# The damp in it: wide and faint, a paleness rather than a beam.
	var haze := (Mats.get_mat(&"shaft") as ShaderMaterial).duplicate() as ShaderMaterial
	haze.set_shader_parameter(&"strength", 0.026)
	haze.set_shader_parameter(&"color", Color(0.66, 0.72, 0.72))
	for roll: float in [0.2, 1.2, 2.3]:
		var shaft := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(1.5, 2.7)
		shaft.mesh = quad
		shaft.material_override = haze
		shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		shaft.transform = Transform3D(Basis(Vector3.UP, roll), HOLE - Vector3(0.05, 1.3, -0.04))
		b._put(shaft)
