class_name DressWard
extends RefCounted
## What fifty years did to the exam room, the stairs, the upper hall and the
## ward, and what the thing upstairs made of the ward since.
##
## The pieces are our own models (tools/models/ward_*.py) worn with the
## building's scanned materials. Everything here is only for the eye: colliders
## and pickups stay with the rooms in building.gd.

const KIT := ["res://assets/models/own/ward_nest.glb", "res://assets/models/own/ward_rooms.glb"]
const NEST := Vector3(1.3, Building.UP, 1.4)      # its hollow opens on Building.nest_pos
const WARD_SIGHT := 8.5       # nothing in the ward shows through its door from further off than this
const MARKS := "res://assets/textures/ward/marks.png"
enum { HAND, LONG_HAND, DRAGGED, SCRATCHES }

## The way in from the door, trodden bare: nothing settles on it.
const TRAIL: Array[Vector2] = [Vector2(3.0, 5.4), Vector2(2.92, 4.7), Vector2(2.62, 3.8), Vector2(2.25, 3.0), Vector2(1.9, 2.4), Vector2(1.55, 1.95)]

static var _meshes: Dictionary = {}     # piece name -> Mesh
static var _mats: Dictionary = {}
static var _soft: Shader                # the kit shader, for cloth: both sides, and rot


# ---------------------------------------------------------------- pieces

static func _mesh(piece: String) -> Mesh:
	if _meshes.is_empty():
		for path: String in KIT:
			var root := (load(path) as PackedScene).instantiate()
			for n in root.find_children("*", "MeshInstance3D", true, false):
				_meshes[String(n.name)] = (n as MeshInstance3D).mesh
			root.free()
	return _meshes.get(piece)


## A piece ready to stand somewhere, wearing the building's materials.
static func piece(id: String, layers: int = 1, shadows: bool = true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = id
	mi.mesh = _mesh(id)
	if mi.mesh == null:
		push_warning("Missing piece: " + id)
		return mi
	for i in mi.mesh.get_surface_count():
		mi.set_surface_override_material(i, _mat(StringName(mi.mesh.surface_get_material(i).resource_name)))
	mi.layers = layers
	mi.lod_bias = 0.9
	if not shadows:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _put(b: Building, id: String, pos: Vector3, yaw: float = 0.0, layers: int = 1, shadows: bool = true) -> MeshInstance3D:
	var mi := piece(id, layers, shadows)
	mi.position = pos
	mi.rotation.y = yaw
	if b._zone == &"ward":
		mi.visibility_range_end = WARD_SIGHT
	b._put(mi)
	return mi


static func _kit(base: String, params: Dictionary = {}, cloth: bool = false) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/kit.gdshader")
	if cloth:
		if _soft == null:
			_soft = Shader.new()
			_soft.code = m.shader.code.replace("render_mode cull_back;", "render_mode cull_disabled;")
		m.shader = _soft
	m.set_shader_parameter(&"noise_tex", Mats.noise())
	m.set_shader_parameter(&"moss_tex", Mats.tex("concrete_moss", "diff"))
	if base == "weave":
		m.set_shader_parameter(&"albedo_tex", load("res://assets/textures/ward/weave.png"))
		m.set_shader_parameter(&"normal_tex", load("res://assets/textures/ward/weave_nor.png"))
		m.set_shader_parameter(&"tex_size", 0.16)
	elif base != "":
		m.set_shader_parameter(&"albedo_tex", Mats.tex(base, "diff"))
		m.set_shader_parameter(&"normal_tex", Mats.tex(base, "nor_gl"))
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


static func _mat(id: StringName) -> Material:
	if _mats.has(id):
		return _mats[id]
	var m: Material
	match id:
		&"bark":
			m = _kit("bark_brown_02", {"tint": Color(0.82, 0.74, 0.62), "grey": 0.45, "tex_size": 0.45, "moss": 0.35})
		&"thatch":
			m = _kit("bark_brown_02", {"tint": Color(0.05, 0.042, 0.033), "tex_size": 0.3, "rot": 0.35, "normal_strength": 1.6}, true)
		&"lining":
			m = _kit("leaves_forest_ground", {"tint": Color(0.62, 0.52, 0.38), "grey": 0.2, "tex_size": 0.9, "moss": 0.3, "normal_strength": 1.4})
		&"moss":
			m = _kit("concrete_moss", {"tint": Color(0.52, 0.6, 0.26), "tex_size": 0.5, "rot": 0.95, "stain": 0.8, "normal_strength": 0.6}, true)
			m.set_shader_parameter(&"normal_tex", Mats.tex("mud_forest", "nor_gl"))
		&"wood":
			m = _kit("weathered_brown_planks", {"tint": Color(0.72, 0.64, 0.54), "grey": 0.35, "tex_size": 0.9, "moss": 0.12})
		&"lath":
			m = _kit("weathered_brown_planks", {"tint": Color(1.05, 0.92, 0.74), "grey": 0.4, "tex_size": 0.7})
		&"paintwood":
			m = _kit("wood_peeling_paint_weathered", {"tint": Color(1.05, 1.0, 0.84), "grey": 0.6, "tex_size": 0.8, "stain": 0.7})
		&"iron":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.52, 0.42, 0.35), "tex_size": 0.5, "metallic": 0.35, "roughness": 0.75})
		&"brass":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.75, 0.62, 0.38), "grey": 0.3, "tex_size": 0.5, "metallic": 0.5, "roughness": 0.5})
		&"steel":
			m = _kit("rusty_metal_sheet", {"tint": Color(1.0, 0.96, 0.9), "grey": 0.75, "tex_size": 0.4, "metallic": 0.6, "roughness": 0.42, "stain": 0.6})
		&"enamel":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.66, 0.44, 0.31), "tex_size": 0.5, "paint": Color(0.56, 0.56, 0.47, 0.86), "stain": 0.75})
		&"cable", &"rubber", &"tubing":
			m = _kit("", {"tint": Color(0.045, 0.043, 0.04) if id != &"tubing" else Color(0.42, 0.36, 0.2), "roughness": 0.6, "stain": 0.4})
		&"linen":
			m = _kit("weave", {"tint": Color(0.4, 0.345, 0.25), "rot": 0.55, "stain": 1.0, "sway": 0.02, "normal_strength": 0.5}, true)
		&"gown":
			m = _kit("weave", {"tint": Color(0.25, 0.28, 0.225), "rot": 0.6, "stain": 1.0, "sway": 0.02, "normal_strength": 0.5}, true)
		&"curtain":
			m = _kit("weave", {"tint": Color(0.5, 0.43, 0.3), "rot": 0.95, "stain": 0.95, "sway": 0.05, "normal_strength": 0.45}, true)
			Mats._plants.append([m, 0.05])     # it moves when a draught comes through, like the leaves
		&"blanket":
			m = _kit("weave", {"tint": Color(0.19, 0.195, 0.2), "tex_size": 0.3, "stain": 0.45, "normal_strength": 1.5}, true)
		&"ticking":
			m = _kit("weave", {"tint": Color(0.52, 0.46, 0.34), "stripes": 1.0, "stain": 1.0, "rot": 0.2}, true)
		&"plush", &"worn":
			m = _kit("weave", {"tint": Color(0.36, 0.25, 0.14) if id == &"plush" else Color(0.55, 0.45, 0.31), "tex_size": 0.12, "normal_strength": 1.2 if id == &"plush" else 0.3,
				"roughness": 1.0 if id == &"plush" else 0.6, "stain": 0.7})
		&"straw":
			m = _kit("leaves_forest_ground", {"tint": Color(0.95, 0.75, 0.45), "grey": 0.4, "tex_size": 0.3})
		&"leather", &"leather_red", &"canvas":
			var skin := {&"leather": Color(0.17, 0.11, 0.07), &"leather_red": Color(0.24, 0.1, 0.07), &"canvas": Color(0.4, 0.38, 0.31)}
			m = _kit("weave", {"tint": skin[id], "tex_size": 0.4, "normal_strength": 0.5, "roughness": 0.62 if id != &"canvas" else 0.95, "stain": 0.7, "moss": 0.12}, true)
		&"vinyl":
			m = _kit("weave", {"tint": Color(0.13, 0.2, 0.15), "tex_size": 0.9, "normal_strength": 0.4, "roughness": 0.42, "stain": 0.75, "rot": 0.55}, true)
		&"paper":
			m = _kit("weave", {"tint": Color(0.72, 0.66, 0.5), "normal_strength": 0.1, "rot": 0.55, "stain": 0.8}, true)
		&"stone":
			m = _kit("grey_plaster_02", {"tint": Color(0.68, 0.66, 0.6), "tex_size": 1.1, "stain": 0.8, "moss": 0.16, "normal_strength": 1.3})
		&"plaster":
			m = _kit("worn_plaster_wall", {"tint": Color(0.7, 0.71, 0.64), "grey": 0.5, "tex_size": 0.9, "stain": 0.5}, true)
		&"brick":
			m = _kit("grey_plaster_02", {"tint": Color(0.52, 0.27, 0.18), "tex_size": 0.6, "stain": 0.6, "normal_strength": 1.5})
		&"dirt":
			m = _kit("mud_forest", {"tint": Color(0.62, 0.58, 0.5), "grey": 0.4, "tex_size": 1.2, "moss": 0.45, "normal_strength": 1.4})
		&"bottle", &"jar":
			m = _kit("", {"tint": Color(0.1, 0.055, 0.025) if id == &"bottle" else Color(0.28, 0.33, 0.28), "roughness": 0.16, "stain": 0.75})
		&"bulb":
			m = _kit("", {"tint": Color(0.4, 0.4, 0.36), "roughness": 0.15}, true)
		&"chart", &"photo":
			m = _kit("", {"stain": 0.25, "tex_size": 1.0}, true)
			m.set_shader_parameter(&"albedo_tex", load("res://assets/textures/ward/%s.png" % id))
		&"trail":
			m = _mark_mat({"albedo_tex": Mats.tex("old_wood_floor", "diff"), "world_size": 2.2, "tint": Color(1.12, 1.04, 0.92), "strength": 0.92, "roughness": 0.6})
		&"pane":
			var g := StandardMaterial3D.new()
			g.albedo_color = Color(0.3, 0.34, 0.28, 0.3)
			g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			g.cull_mode = BaseMaterial3D.CULL_DISABLED
			g.roughness = 0.16
			m = g
		&"sky":
			m = Mats.get_mat(&"daylight")
		_:
			m = Mats.flat(Color(0.012, 0.011, 0.01), 1.0)
	_mats[id] = m
	return m


static func _mark_mat(params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/mark.gdshader")
	m.set_shader_parameter(&"noise_tex", Mats.noise())
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


## Prints and scratches on a wall, joined into one mesh. Each mark is
## [which, position, size, turn, mirrored]; `out` faces the room.
static func _marks(b: Building, list: Array, out: Vector3) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var right := Vector3.UP.cross(out)
	var lift := 0.003
	for m: Array in list:
		var cell := Vector2(int(m[0]) % 2, int(m[0]) / 2) * 0.5
		var u := right.rotated(out, m[3]) * float(m[2])
		var v := Vector3.UP.rotated(out, m[3]) * float(m[2])
		lift += 0.0003      # each on top of the last
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
			st.set_normal(out)
			st.set_uv(cell + Vector2(1.0 - c.x if m[4] else c.x, 1.0 - c.y) * 0.5)
			st.add_vertex((m[1] as Vector3) + out * lift + u * (c.x - 0.5) + v * (c.y - 0.5))
	var mi := MeshInstance3D.new()
	mi.name = "marks"
	mi.mesh = st.commit()
	if not _mats.has(&"marks"):
		_mats[&"marks"] = _mark_mat({"albedo_tex": load(MARKS), "strength": 0.96})
	mi.material_override = _mats[&"marks"]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(mi)


## A model leaning, hanging or lying: its base point, then its own axes.
static func _lay(b: Building, model: String, only: String, at: Vector3, basis: Basis, shadows: bool = true) -> void:
	b._deco(Props.build(model, only, 0.0, shadows), Transform3D(basis, at))


static func _off_trail(p: Vector2) -> float:
	var best := 9.0
	for i in TRAIL.size() - 1:
		best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, TRAIL[i], TRAIL[i + 1])))
	return best


# ---------------------------------------------------------------- the exam room

static func exam(b: Building) -> void:
	var r := b._rng
	var kept := r.state
	r.seed = 60241
	_put(b, "couch", Vector3(1.95, 0.0, 1.87))
	_put(b, "lamp", Vector3(1.3, Building.H, 1.3), 0.12)
	var trolley := b._add_loose(piece("trolley"), Vector3(0.64, 0.9, 0.4), Vector3(1.3, 0.0, 2.78), 0.16, &"metal", 9.0, false, false)
	trolley.display_name = "Trolley"
	_put(b, "cabinet", Vector3(5.32, 0.0, 0.33), 0.0)
	b._blocker(Vector3(4.88, 0.0, 0.1), Vector3(5.77, 1.72, 0.56))
	_put(b, "sink", Vector3(5.9, 0.0, 2.55), -PI * 0.5)
	b._blocker(Vector3(5.5, 0.0, 2.28), Vector3(5.9, 0.85, 2.82))
	var chart := _put(b, "chart", Vector3(3.0, 2.02, 0.103))
	chart.rotation.z = -0.07
	# The cabinet the drawer is in: a top that overhangs, a plinth, a second drawer front.
	b._trim(Vector3(3.37, 0.965, 0.1), Vector3(4.63, 0.985, 0.735), &"wood")
	b._trim(Vector3(3.38, 0.0, 0.1), Vector3(4.62, 0.09, 0.715), &"wood")
	b._trim(Vector3(3.46, 0.13, 0.7), Vector3(3.985, 0.55, 0.712), &"wood_pale")
	b._trim(Vector3(4.015, 0.13, 0.7), Vector3(4.54, 0.55, 0.712), &"wood_pale")
	for x: float in [3.9, 4.1]:
		b._trim(Vector3(x - 0.012, 0.3, 0.712), Vector3(x + 0.012, 0.4, 0.73), &"metal")
	_put(b, "mug", Vector3(0.75, 0.788, 3.75), 2.2)
	_lay(b, "medical_box", "", Vector3(3.68, 0.985, 0.3), Basis(Vector3.UP, 0.12))
	_lay(b, "hanging_picture_frame_01", "", Vector3(0.106, 1.35, 4.2), Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.BACK, 0.09), false)
	# The ceiling over the bucket has been wet a long time.
	_put(b, "laths", Vector3(4.75, Building.H, 3.75), 0.3, 1, false)
	_put(b, "crumbs", Vector3(4.55, 0.0, 3.3), 0.6)
	_put(b, "crumbs", Vector3(0.75, 0.0, 0.85), 2.6)
	_put(b, "roots", Vector3(0.45, 2.95, 0.1))
	for run: Array in [[Vector3(0.1, 0, 0.1), Vector3(3.36, 0, 0.1), Vector3.BACK], [Vector3(4.64, 0, 0.1), Vector3(5.9, 0, 0.1), Vector3.BACK],
			[Vector3(0.1, 0, 0.1), Vector3(0.1, 0, 5.4), Vector3.RIGHT], [Vector3(5.9, 0, 0.1), Vector3(5.9, 0, 5.4), Vector3.LEFT],
			[Vector3(0.1, 0, 5.4), Vector3(2.27, 0, 5.4), Vector3.FORWARD], [Vector3(3.73, 0, 5.4), Vector3(5.9, 0, 5.4), Vector3.FORWARD]]:
		b._skirting(run[0], run[1], run[2])
	b._drift(Rect2(0.12, 0.14, 2.4, 0.9), 300, 0.12, Vector3.FORWARD)
	b._drift(Rect2(0.12, 0.6, 0.7, 2.2), 180, 0.1, Vector3.LEFT)
	b._drift(Rect2(4.2, 4.6, 1.6, 0.78), 130, 0.07, Vector3.BACK)
	b._drape(Vector3(0.2, 2.98, 0.2), Vector3(2.2, 2.98, 0.35), 16, 0.9)
	r.state = kept


# ---------------------------------------------------------------- the stairs

static func stairs(b: Building) -> void:
	var r := b._rng
	var kept := r.state
	r.seed = 60242
	_put(b, "flight", Vector3(7.0, 0.0, 5.4))
	var go := 4.25 / 16.0
	var rise := Building.UP / 16.0
	# Leaves came down the well and stopped where a foot does not: in the corners.
	for i in 16:
		var y := rise * (i + 1) - 0.036
		var z0 := 5.4 - go * i
		for k in int(r.randf_range(24.0, 52.0) * (1.25 - 0.03 * i)):
			var side := -1.0 if r.randf() < 0.5 else 1.0
			var x := 7.0 + side * (0.86 - absf(r.randfn(0.0, 0.2)))
			var back := pow(r.randf(), 0.55)
			var s := r.randf_range(0.05, 0.11)
			var turn := Basis(Vector3.UP, r.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + r.randf_range(-0.6, 0.6))
			var dead := r.randf() < 0.9
			b._push_leaf(turn.scaled_local(Vector3(s, s, 1.0)), Vector3(clampf(x, 6.13, 7.87), y + r.randf() * 0.05 * back, z0 - go * lerpf(0.12, 0.97, back)),
				b._leaf_color(dead), b._cell(Building.DEAD_CELLS if dead else Building.LIVE_CELLS))
	for spot: Array in [[Vector3(6.2, 0.96, 4.0), 1.1], [Vector3(7.78, 1.36, 3.5), 1.4], [Vector3(6.22, 2.36, 2.2), 1.0], [Vector3(7.8, 0.16, 5.2), 1.5]]:
		b._plant("shrub_sorrel_01", Building.SORRELS[r.randi() % 4], spot[0], spot[1])
	_put(b, "roots", Vector3(6.1, 5.9, 2.7), PI * 0.5)
	_put(b, "roots", Vector3(6.1, 4.2, 4.0), PI * 0.5)
	b._drape(Vector3(7.88, Building.UP + 0.98, 1.5), Vector3(7.88, Building.UP + 0.98, 5.2), 44, 2.0)
	b._drape(Vector3(6.15, Building.UP - 0.03, 5.38), Vector3(7.85, Building.UP - 0.03, 5.38), 22, 0.9)
	for k in 6:
		b._strand(Vector3(r.randf_range(6.2, 7.7), Building.TOP, r.randf_range(1.4, 5.0)), r.randf_range(1.0, 2.6), false)
	b._ivy(Vector3(6.11, 1.4, 1.4), Vector3(0, 0, 3.4), Vector3(0, 4.4, 0), Vector3.RIGHT, 110, false)
	# The nook under the walkway: whatever was swept aside.
	_put(b, "laths", Vector3(8.95, Building.H, 2.5), 1.4, 1, false)
	_put(b, "crumbs", Vector3(8.9, 0.0, 2.3), 0.9)
	_put(b, "roots", Vector3(9.9, 2.95, 1.9), -PI * 0.5)
	_put(b, "drip_stand", Vector3(8.4, 0.0, 0.5), 0.6)
	for plank: Array in [[0.0, 0.1, 2.3], [0.17, 0.14, 2.05], [0.4, 0.08, 1.7]]:
		var lean: float = plank[1]
		var tall: float = plank[2]
		b._trim_at(Transform3D(Basis(Vector3.BACK, -lean), Vector3(8.14 + sin(lean) * tall * 0.5, tall * 0.5 * cos(lean), 3.05 + float(plank[0]))), Vector3(0.022, tall, 0.15), &"wood")
	for run: Array in [[Vector3(8.1, 0, 0.1), Vector3(9.9, 0, 0.1), Vector3.BACK], [Vector3(9.9, 0, 0.1), Vector3(9.9, 0, 5.4), Vector3.LEFT], [Vector3(8.1, 0, 1.15), Vector3(8.1, 0, 5.4), Vector3.RIGHT]]:
		b._skirting(run[0], run[1], run[2])
	b._drift(Rect2(8.12, 0.14, 1.76, 0.8), 190, 0.12, Vector3.FORWARD)
	b._drift(Rect2(8.12, 1.2, 0.5, 3.9), 170, 0.08, Vector3.LEFT)
	b._drift(Rect2(9.35, 1.4, 0.54, 3.7), 170, 0.08, Vector3.RIGHT)
	b._ivy(Vector3(8.11, 0.1, 1.3), Vector3(0, 0, 1.9), Vector3(0, 2.8, 0), Vector3.RIGHT, 90, false)
	b._ivy(Vector3(8.3, 0.1, 0.11), Vector3(1.0, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 60, false)
	b._drape(Vector3(8.2, 2.98, 1.0), Vector3(9.8, 2.98, 1.3), 20, 1.0)
	r.state = kept


## From the corridor you look up the flight, but the floor above is not drawn
## from there: this is the end wall and the ceiling you would see past the top step.
static func stair_head(b: Building) -> void:
	for face: Array in [[Vector3(8.0, 4.65, 0.106), Vector2(4.0, 3.1), Basis.IDENTITY], [Vector3(8.0, Building.TOP - 0.006, 2.8), Vector2(4.0, 5.4), Basis(Vector3.RIGHT, PI * 0.5)],
			[Vector3(6.106, 4.65, 2.8), Vector2(5.4, 3.1), Basis(Vector3.UP, PI * 0.5)], [Vector3(9.894, 4.65, 2.8), Vector2(5.4, 3.1), Basis(Vector3.UP, -PI * 0.5)]]:
		var mi := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = face[1]
		mi.mesh = quad
		mi.transform = Transform3D(face[2], face[0])
		if not _mats.has(&"stair_head"):
			_mats[&"stair_head"] = Mats._prop("grey_plaster_02", {"tint": Color(0.62, 0.68, 0.56), "tex_size": 2.4, "grime": 0.8})
		mi.material_override = _mats[&"stair_head"]
		b._put(mi)


# ---------------------------------------------------------------- upstairs

static func upper_hall(b: Building) -> void:
	var up := Building.UP
	var top := Building.TOP
	var r := b._rng
	var kept := r.state
	r.seed = 60243
	_put(b, "laths", Vector3(9.1, top, 6.9), 0.2, 1, false)
	_put(b, "crumbs", Vector3(9.05, up, 7.0), 2.0)
	_put(b, "laths", Vector3(5.1, top, 6.5), 1.8, 1, false)
	_put(b, "crumbs", Vector3(5.0, up, 6.45), 4.1)
	_put(b, "roots", Vector3(1.3, top - 0.05, 5.6))
	_put(b, "roots", Vector3(9.6, top - 0.05, 7.9), PI)
	b._ivy(Vector3(4.3, up + 0.1, 5.61), Vector3(1.6, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 80, false)
	b._ivy(Vector3(0.3, up + 0.1, 5.61), Vector3(1.8, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 90, false)
	b._ivy(Vector3(0.11, up + 0.1, 5.8), Vector3(0, 0, 1.9), Vector3(0, 2.6, 0), Vector3.RIGHT, 70, false)
	b._drape(Vector3(4.6, top - 0.02, 5.8), Vector3(5.6, top - 0.02, 7.2), 14, 1.1)
	for run: Array in [[Vector3(0.1, up, 5.6), Vector3(2.27, up, 5.6), Vector3.BACK], [Vector3(3.73, up, 5.6), Vector3(5.98, up, 5.6), Vector3.BACK],
			[Vector3(9.1, up, 7.9), Vector3(10.1, up, 7.9), Vector3.FORWARD]]:
		b._skirting(run[0], run[1], run[2])
	b._drift(Rect2(3.75, 5.62, 2.2, 0.55), 170, 0.1, Vector3.FORWARD, up)
	b._drift(Rect2(9.1, 7.2, 1.0, 0.68), 90, 0.1, Vector3.BACK, up)
	b._drift(Rect2(0.15, 5.62, 2.1, 0.5), 130, 0.08, Vector3.FORWARD, up)
	b._drift(Rect2(0.12, 6.0, 0.6, 1.8), 110, 0.08, Vector3.LEFT, up)
	b._drift(Rect2(8.15, 1.4, 0.45, 3.9), 120, 0.07, Vector3.LEFT, up)
	# The guard over the stair hole and the wall beside it: capped, panelled, handled smooth.
	b._trim(Vector3(5.98, up + 1.0, 5.4), Vector3(8.16, up + 1.045, 5.6), &"casing")
	b._trim(Vector3(6.0, up, 5.55), Vector3(8.0, up + 0.15, 5.574), &"casing")
	b._trim(Vector3(6.0, up + 0.9, 5.55), Vector3(8.0, up + 1.0, 5.57), &"casing")
	for i in 5:
		b._trim(Vector3(6.0 + i * 0.48, up + 0.15, 5.55), Vector3(6.08 + i * 0.48, up + 0.9, 5.568), &"casing")
	b._trim(Vector3(7.86, up + 1.0, 1.1), Vector3(8.14, up + 1.045, 5.42), &"casing")
	b._trim(Vector3(7.88, up + 0.965, 1.12), Vector3(8.12, up + 1.0, 5.42), &"casing")
	b._skirting(Vector3(8.1, up, 1.2), Vector3(8.1, up, 5.4), Vector3.RIGHT)
	b._skirting(Vector3(9.9, up, 0.1), Vector3(9.9, up, 5.4), Vector3.LEFT)
	r.state = kept


## Where the roof came in, at the far end. Everything stays east of x = 13.
static func collapse(b: Building) -> void:
	var up := Building.UP
	var top := Building.TOP
	var r := b._rng
	var kept := r.state
	r.seed = 60245
	_put(b, "heap", Vector3(14.6, up, 6.75))
	_put(b, "roof_hall", Vector3(14.35, top, 6.72))
	for k in 18:
		var a := r.randf() * TAU
		b._strand(Vector3(14.35 + cos(a) * 0.95, top - 0.02, 6.72 + sin(a) * 0.68), 0.3 + 1.6 * pow(r.randf(), 1.5), false)
	_put(b, "roots", Vector3(13.9, top - 0.05, 5.6))
	_put(b, "roots", Vector3(15.9, top - 0.05, 6.6), -PI * 0.5)
	_put(b, "roots", Vector3(14.4, top - 0.05, 7.9), PI)
	b._ivy(Vector3(13.2, up + 0.1, 5.61), Vector3(2.6, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 170, false)
	b._ivy(Vector3(13.2, up + 0.1, 7.89), Vector3(2.6, 0, 0), Vector3(0, 2.8, 0), Vector3.FORWARD, 170, false)
	b._ivy(Vector3(15.89, up + 0.5, 5.7), Vector3(0, 0, 2.1), Vector3(0, 2.3, 0), Vector3.LEFT, 90, false)
	b._drift(Rect2(13.0, 5.7, 1.2, 2.1), 190, 0.08, Vector3.RIGHT, up)
	r.state = kept


static func ward(b: Building) -> void:
	var up := Building.UP
	var top := Building.TOP
	var r := b._rng
	var kept := r.state
	r.seed = 60244
	# What it lives in, and what it looks after.
	_put(b, "nest", NEST)
	_put(b, "nest_fine", NEST, 0.0, 1, false)
	_put(b, "shelf", Vector3(0.1, up, 2.68))
	_put(b, "shoes", Vector3(1.62, up, 2.86), PI * 0.85)       # by the bed, where they would be
	_put(b, "trail", Vector3(0, up, 0), 0.0, 1, false)
	_nest_marks(b, r)
	# The beds. Two have gone; the third is made every morning.
	var beds := ["bed_sunk", "bed_slid", "bed_made"]
	for i in 3:
		_put(b, beds[i], Vector3(4.85, up, 0.95 + i * 1.6), -PI * 0.5)
	var charts := Basis(Vector3(0, 0, 1), Vector3(-1, 0, 0), Vector3(0, -1, 0))
	_lay(b, "clipboard", "", Vector3(3.835, up + 0.52, 2.5), charts.rotated(Vector3.RIGHT, 0.12))
	_lay(b, "clipboard", "", Vector3(3.835, up + 0.52, 4.2), charts)
	_lay(b, "clipboard", "", Vector3(3.6, up + 0.004, 1.35), Basis(Vector3.UP, 0.8))
	_put(b, "locker", Vector3(5.69, up, 3.35), -PI * 0.5)
	b._blocker(Vector3(5.48, up, 3.12), Vector3(5.9, up + 0.68, 3.58))
	_put(b, "mug", Vector3(5.66, up + 0.681, 3.26), 0.5)
	_put(b, "mug", Vector3(5.7, up + 0.681, 3.42), 2.6)
	_put(b, "drip_stand", Vector3(5.2, up, 1.74), 2.4)
	_put(b, "curtain", Vector3(5.9, up + 2.15, 3.36), 0.0, Building.PLANT_LAYER)
	_put(b, "pendant", Vector3(4.75, top, 1.9), 0.4)
	# The crack in the roof: rain, then roots, then moss where the rain lands.
	_put(b, "roof_ward", Vector3(3.3, top, 2.8), 0.25)
	_put(b, "moss", Vector3(0, up, 0), 0.0, 1, false)
	_put(b, "crumbs", Vector3(3.5, up, 2.55), 1.2)
	b._puddle(&"ward", Vector2(3.45, 3.0), Vector2(0.6, 0.45))
	for k in 20:
		var a := r.randf() * TAU
		b._strand(Vector3(3.3 + cos(a) * 0.76, top - 0.02, 2.8 + sin(a) * 0.4), 0.25 + 1.3 * pow(r.randf(), 1.6), false)
	for k in 7:
		var q := r.randf() * TAU
		b._plant("shrub_sorrel_01", Building.SORRELS[r.randi() % 4], Vector3(3.35 + cos(q) * r.randf_range(0.2, 0.8), up, 2.7 + sin(q) * r.randf_range(0.2, 0.6)), r.randf_range(0.9, 1.6))
	b._plant("fern_02", "fern_02_b", Vector3(3.55, up, 2.3), 0.7)
	b._plant("fern_02", "fern_02_c", Vector3(4.2, up, 0.3), 0.8)
	b._plant("weed_plant_02", "weed_plant_02_b", Vector3(3.75, up, 2.0), 1.0)
	# Ivy has found the window and the wet corner behind the first bed, and nothing else.
	b._ivy(Vector3(0.11, up + 0.1, 2.86), Vector3(0, 0, 0.42), Vector3(0, 2.8, 0), Vector3.RIGHT, 70, false)
	b._ivy(Vector3(0.17, up + 1.0, 1.75), Vector3(0, 0, 1.15), Vector3(0, 1.15, 0), Vector3.RIGHT, 34, false)
	b._drape(Vector3(0.17, up + 2.2, 1.5), Vector3(0.17, up + 2.2, 2.95), 22, 0.75)
	b._ivy(Vector3(4.1, up + 0.1, 0.11), Vector3(1.2, 0, 0), Vector3(0, 2.9, 0), Vector3.BACK, 120, false)
	_put(b, "roots", Vector3(4.6, top - 0.05, 0.1))
	for run: Array in [[Vector3(0.1, up, 0.1), Vector3(5.9, up, 0.1), Vector3.BACK], [Vector3(0.1, up, 0.1), Vector3(0.1, up, 5.4), Vector3.RIGHT],
			[Vector3(5.9, up, 0.1), Vector3(5.9, up, 5.4), Vector3.LEFT], [Vector3(0.1, up, 5.4), Vector3(2.27, up, 5.4), Vector3.FORWARD],
			[Vector3(3.73, up, 5.4), Vector3(5.9, up, 5.4), Vector3.FORWARD]]:
		b._skirting(run[0], run[1], run[2])
	_ward_leaves(b, r)
	r.state = kept


## Leaves lie where the draught leaves them and where nobody walks: along the
## walls, under the beds, in the nest.
static func _ward_leaves(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	for i in 620:
		var p := Vector2(r.randf_range(0.2, 5.8), r.randf_range(0.2, 5.3))
		var wall := minf(minf(p.x, 6.0 - p.x), minf(p.y, 5.5 - p.y))
		var away := _off_trail(p)
		if away < 0.42 or r.randf() > 0.16 + 0.8 * exp(-wall * 2.6) + 0.5 * exp(-pow((away - 0.55) * 5.0, 2.0)):
			continue
		_leaf(b, r, Vector3(p.x, up + r.randf_range(0.006, 0.05 * exp(-wall * 3.0) + 0.012), p.y), 0.5)
	b._drift(Rect2(0.12, 4.75, 2.0, 0.64), 160, 0.1, Vector3.BACK, up)
	b._drift(Rect2(3.9, 4.75, 1.95, 0.64), 120, 0.08, Vector3.BACK, up)
	b._drift(Rect2(0.88, 3.05, 0.5, 1.6), 90, 0.05, Vector3.LEFT, up)
	# Carried in, and trodden down, but brushed off the bed.
	for i in 330:
		var a := r.randf() * TAU
		var d := sqrt(r.randf()) * 1.02
		var p := Vector2(cos(a), sin(a)) * d
		if absf(p.dot(Vector2(0.766, -0.643))) < 0.72 and absf(p.dot(Vector2(0.643, 0.766))) < 0.38 and r.randf() < 0.9:
			continue
		_leaf(b, r, NEST + Vector3(p.x, 0.05 + 0.05 * d + r.randf() * 0.03, p.y), 0.4)
	for i in 90:
		var a := deg_to_rad(r.randf_range(-45.0, 145.0))
		_leaf(b, r, NEST + Vector3(cos(a), 0.0, sin(a)) * r.randf_range(1.0, 1.4) + Vector3(0, r.randf_range(0.01, 0.12), 0), 0.8)


static func _leaf(b: Building, r: RandomNumberGenerator, p: Vector3, tilt: float) -> void:
	var s := r.randf_range(0.055, 0.12)
	var turn := Basis(Vector3.UP, r.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + r.randf_range(-tilt, tilt))
	b._push_leaf(turn.scaled_local(Vector3(s, s, 1.0)), p, b._leaf_color(r.randf() < 0.95), b._cell(Building.DEAD_CELLS))


## It cannot see. It has known this wall by hand since it was small: the prints
## begin by the pillow, a child's, and climb away from it as the hand changed.
static func _nest_marks(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	var north: Array = []
	for i in 13:
		var t := i / 12.0
		var side := 1.0 if i % 2 == 0 else -1.0      # left hand, right hand
		var at := Vector3(2.24 + 1.7 * pow(t, 0.95), up + 0.42 + 1.55 * pow(t, 1.1), 0.1)
		at += Vector3(-0.55, 0.83, 0.0) * side * lerpf(0.05, 0.15, t) + Vector3(r.randf_range(-0.03, 0.03), r.randf_range(-0.05, 0.05), 0.0)
		north.append([HAND if t < 0.45 else LONG_HAND, at, lerpf(0.17, 0.47, t), r.randf_range(-0.12, 0.12) + side * 0.16, side > 0.0])
	north.append([DRAGGED, Vector3(3.35, up + 1.02, 0.1), 0.42, 0.06, false])
	north.append([HAND, Vector3(2.52, up + 0.4, 0.1), 0.18, 0.5, false])
	# Over the hood, where it pulls itself up: grown hands and nails.
	for m: Array in [[0.85, 1.55, 0.42, 0.12], [1.05, 1.36, 0.44, -0.1], [1.95, 1.7, 0.43, 0.2], [2.12, 1.48, 0.4, -0.15]]:
		north.append([LONG_HAND, Vector3(m[0], up + float(m[1]), 0.1), m[2], float(m[3]), r.randf() < 0.5])
	north.append([SCRATCHES, Vector3(1.5, up + 1.72, 0.1), 0.78, 0.1, false])
	north.append([SCRATCHES, Vector3(2.62, up + 1.86, 0.1), 0.52, -0.25, true])
	_marks(b, north, Vector3.BACK)
	var west: Array = [[SCRATCHES, Vector3(0.1, up + 1.55, 1.05), 0.6, -0.12, true]]
	for m: Array in [[0.5, 1.55, 0.4, -0.1], [0.78, 1.28, 0.42, 0.2], [1.28, 1.7, 0.42, 0.1]]:
		west.append([LONG_HAND, Vector3(0.1, up + float(m[1]), m[0]), m[2], float(m[3]), r.randf() < 0.5])
	_marks(b, west, Vector3.RIGHT)
	# By the door, where it feels for the way out.
	_marks(b, [[LONG_HAND, Vector3(2.12, up + 1.3, 5.4), 0.4, 0.1, false], [LONG_HAND, Vector3(2.02, up + 1.45, 5.4), 0.42, -0.2, false],
		[DRAGGED, Vector3(3.92, up + 1.2, 5.4), 0.44, 0.0, true]], Vector3.FORWARD)
