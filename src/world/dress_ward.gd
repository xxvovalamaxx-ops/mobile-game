class_name DressWard
extends RefCounted
## What fifty years did to the ward, and what the thing that lives there made of
## it since: a child's bed, remade by something that has forgotten what a bed is.
##
## The pieces are our own models (tools/models/ward_*.py) worn with the
## building's scanned materials. What is fixed is only for the eye; whatever a
## hand could lift is a Loose thing, with its own weight and its own noise.

const KIT := ["res://assets/models/own/ward/nest.glb", "res://assets/models/own/ward/heap.glb", "res://assets/models/own/ward/window.glb", "res://assets/models/own/ward/things.glb", "res://assets/models/own/ward/beds.glb", "res://assets/models/own/ward/roof.glb"]
const PICTURES := "res://assets/textures/ward/%s.png"
const NEST := Vector3(1.3, Building.UP, 0.5)      # its hollow opens on Building.nest_pos
## Where each bed stands and how it is turned: the first two were pushed together, so that
## somebody could lie down beside somebody small.
const BEDS := [[Vector3(4.83, Building.UP, 0.06), 0.035], [Vector3(4.77, Building.UP, 1.02), -0.045], [Vector3(4.80, Building.UP, 3.28), 0.09]]
## Many small pieces in one mesh: these can lose detail sooner than the engine thinks.
const COARSE := {"nest": 0.5, "nest_fine": 0.4, "nest_growth": 0.4, "nest_heap": 0.45, "crack": 0.5, "roots": 0.5, "hoard_a": 0.5, "hoard_b": 0.5}
const SIGHT := 8.5            # nothing in the ward shows through its door from further off than this
const SMALL_SIGHT := 6.0      # nor would you notice a spoon
const NORTH := -0.8           # the faces of the room's walls
const SOUTH := 4.5
## The pictures on the sheet of marks: where each kind starts. There are several of each, no two alike.
const HAND := 0
const LONG_HAND := 6
const DRAGGED := 12
const SCRATCHES := 14
const KINDS := {HAND: 6, LONG_HAND: 6, DRAGGED: 2, SCRATCHES: 2}

## Along the bed in the nest (towards the pillow), and out of the nest's mouth.
const ALONG := Vector3(0.766, 0.0, -0.643)
const OUT := Vector3(0.643, 0.0, 0.766)

## The way in from the door, trodden bare: nothing settles on it.
const TRAIL: Array[Vector2] = [Vector2(3.0, 4.5), Vector2(2.92, 3.8), Vector2(2.62, 2.9), Vector2(2.25, 2.1), Vector2(1.9, 1.5), Vector2(1.5, 1.0)]

static var _meshes: Dictionary = {}     # piece name -> Mesh
static var _mats: Dictionary = {}
static var _soft: Shader                # the kit shader, for cloth: both sides


# ---------------------------------------------------------------- pieces

static func _mesh(id: String) -> Mesh:
	if _meshes.is_empty():
		for path: String in KIT:
			var root := (load(path) as PackedScene).instantiate()
			for n in root.find_children("*", "MeshInstance3D", true, false):
				_meshes[String(n.name)] = (n as MeshInstance3D).mesh
			root.free()
	return _meshes.get(id)


## A piece wearing the building's materials.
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
	mi.lod_bias = COARSE.get(id, 0.8)
	mi.visibility_range_end = SIGHT
	if not shadows:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _put(b: Building, id: String, pos: Vector3, yaw: float = 0.0, layers: int = 1, shadows: bool = true) -> MeshInstance3D:
	var mi := piece(id, layers, shadows)
	mi.position = pos
	mi.rotation.y = yaw
	b._put(mi)
	if shadows and mi.mesh != null:
		# What throws the shadow is the same piece, far simpler: nobody counts twigs in a shadow.
		var twin := piece(id + "_shadow" if _mesh(id + "_shadow") != null else id, layers)
		twin.transform = mi.transform
		twin.lod_bias = 0.1
		twin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b._put(twin)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## A piece that can be lifted, kicked or thrown. `basis` lays, leans or hangs it;
## `pos` is then where the middle of its base goes, wherever that ends up pointing.
static func _thing(b: Building, id: String, label: String, pos: Vector3, basis: Basis, mat: StringName, mass: float, small: bool = true, round: bool = false, girth: float = 0.0) -> Loose:
	var holder := Node3D.new()
	holder.name = id
	var mi := piece(id)
	if small:
		mi.visibility_range_end = SMALL_SIGHT
	holder.add_child(mi)
	var box := mi.get_aabb() if mi.mesh != null else AABB(Vector3.ZERO, Vector3.ONE * 0.1)
	var size := Vector3(box.size.x, box.end.y, box.size.z).max(Vector3.ONE * 0.012)
	if girth > 0.0:
		size = Vector3(girth, size.y, girth)
	else:
		mi.position = -Vector3(box.get_center().x, 0.0, box.get_center().z)
	var l := b._add_loose(holder, size, Vector3.ZERO, 0.0, mat, mass, small, round)
	l.display_name = label
	l.transform = Transform3D(basis, pos + basis * Vector3(0, size.y * 0.5, 0) + Vector3(0, 0.003, 0))
	return l


## Something that stops people, and things, and is drawn by a piece of its own.
static func solid(b: Building, a: Vector3, z: Vector3) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = (a + z) * 0.5
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = (z - a).abs()
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b._put(body)


## Something for loose things to stand on that nobody walks into.
static func _ledge(b: Building, a: Vector3, z: Vector3, basis: Basis = Basis.IDENTITY) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = Loose.SMALL
	body.collision_mask = 0
	body.transform = Transform3D(basis, (a + z) * 0.5)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = (z - a).abs()
	cs.shape = shape
	body.add_child(cs)
	b.add_child(body)


# ---------------------------------------------------------------- materials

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
	if base in ["weave", "print", "check", "knit"]:
		m.set_shader_parameter(&"albedo_tex", load(PICTURES % base))
		m.set_shader_parameter(&"normal_tex", load(PICTURES % ("knit_nor" if base == "knit" else "weave_nor")))
		m.set_shader_parameter(&"crease_tex", load(PICTURES % "crease_nor"))
		m.set_shader_parameter(&"tex_size", 0.16)
		if cloth:
			m.set_shader_parameter(&"crumple", 0.7)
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
	var rain := Color(0.52, 0.40, 0.27, 0.9)       # brown water, dried
	var body := Color(0.50, 0.33, 0.25, 0.95)        # and what comes off something that sleeps there
	match id:
		&"bark":
			m = _kit("bark_brown_02", {"tint": Color(0.53, 0.45, 0.36), "grey": 0.35, "tex_size": 0.4, "moss": 0.2, "stain": 0.6, "normal_strength": 1.3})
		&"heart":
			m = _kit("weathered_brown_planks", {"tint": Color(1.35, 1.12, 0.82), "grey": 0.35, "tex_size": 0.3})
		&"thatch":
			m = _kit("bark_brown_02", {"tint": Color(0.026, 0.020, 0.015), "tex_size": 0.3, "rot": 0.35}, true)
		&"lining", &"straw":
			m = _kit("leaves_forest_ground", {"tint": Color(0.40, 0.36, 0.30) if id == &"lining" else Color(0.8, 0.62, 0.4), "grey": 0.6, "tex_size": 0.75, "moss": 0.18, "normal_strength": 1.5})
		&"wood":
			m = _kit("weathered_brown_planks", {"tint": Color(0.62, 0.59, 0.53), "grey": 0.65, "tex_size": 0.9, "moss": 0.1})
		&"lath":
			m = _kit("weathered_brown_planks", {"tint": Color(0.56, 0.49, 0.40), "grey": 0.55, "tex_size": 0.7})
		&"casing":
			m = _kit("weathered_brown_planks", {"tint": Color(0.66, 0.6, 0.52), "grey": 0.45, "tex_size": 0.9, "moss": 0.08, "paint": Color(0.33, 0.355, 0.30, 0.8), "stain": 0.7})
		&"framewood":
			m = _kit("weathered_brown_planks", {"tint": Color(0.5, 0.33, 0.2), "tex_size": 0.35, "normal_strength": 0.1, "paint": Color(0.1, 0.055, 0.03, 0.92), "stain": 0.4})
		&"iron":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.46, 0.40, 0.35), "grey": 0.35, "tex_size": 0.4, "metallic": 0.3, "roughness": 0.8, "normal_strength": 1.4})
		&"brass":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.75, 0.55, 0.32), "grey": 0.3, "tex_size": 0.5, "metallic": 0.6, "roughness": 0.5})
		&"tinlid":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.50, 0.42, 0.35), "grey": 0.55, "tex_size": 0.2, "metallic": 0.3, "roughness": 0.75, "stain": 0.7})
		&"steel":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.95, 0.9, 0.82), "grey": 0.75, "tex_size": 0.3, "metallic": 0.65, "roughness": 0.4, "stain": 0.7})
		&"enamel":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.52, 0.36, 0.26), "tex_size": 0.4, "paint": Color(0.52, 0.52, 0.45, 0.9), "stain": 0.6})
		&"cable", &"rubber", &"tubing", &"dark":
			m = _kit("", {"tint": Color(0.045, 0.043, 0.04) if id != &"tubing" else Color(0.34, 0.28, 0.17), "roughness": 0.65, "stain": 0.5})
		&"felt":
			m = _kit("weave", {"tint": Color(0.05, 0.048, 0.045), "rot": 0.6, "tex_size": 0.4, "stain": 0.6, "sway": 0.03}, true)
		&"linen":
			m = _kit("weave", {"tint": Color(0.46, 0.41, 0.32), "rot": 0.75, "stain": 0.8, "sway": 0.02, "normal_strength": 0.7, "soak": rain}, true)
		&"gown":
			m = _kit("weave", {"tint": Color(0.33, 0.37, 0.33), "rot": 0.8, "stain": 0.8, "sway": 0.02, "normal_strength": 0.7, "soak": body}, true)
		&"denim":
			m = _kit("weave", {"tint": Color(0.12, 0.14, 0.15), "rot": 0.7, "stain": 0.8, "sway": 0.02, "tex_size": 0.1}, true)
		&"curtain":
			m = _kit("weave", {"tint": Color(0.5, 0.45, 0.35), "rot": 0.92, "stain": 0.9, "sway": 0.05, "normal_strength": 0.6, "crumple": 0.3, "soak": rain}, true)
			Mats._plants.append([m, 0.05])     # it moves when a draught comes through, like the leaves
		&"blanket":
			m = _kit("weave", {"tint": Color(0.16, 0.165, 0.17), "tex_size": 0.3, "stain": 0.45, "normal_strength": 1.5, "rot": 0.3, "crumple": 0.22}, true)
		&"ticking":
			m = _kit("weave", {"tint": Color(0.5, 0.45, 0.35), "stripes": 1.0, "stain": 0.8, "rot": 0.95, "normal_strength": 0.7, "crumple": 0.25, "soak": rain}, true)
		&"print":
			m = _kit("print", {"rot": 0.8, "stain": 0.75, "normal_strength": 0.6, "tex_size": 0.22, "soak": rain}, true)
		&"check":
			m = _kit("check", {"rot": 0.8, "stain": 0.75, "normal_strength": 0.6, "tex_size": 0.13, "soak": rain}, true)
		&"flannel":
			m = _kit("weave", {"tint": Color(0.40, 0.42, 0.42), "stripes": 0.8, "rot": 0.8, "stain": 0.8, "normal_strength": 0.7, "soak": body}, true)
		&"knit":
			m = _kit("knit", {"tint": Color(0.27, 0.20, 0.13), "rot": 0.6, "stain": 0.6, "tex_size": 0.10, "normal_strength": 1.2, "crumple": 0.35}, true)
		&"wool":
			m = _kit("weave", {"tint": Color(0.185, 0.145, 0.112), "tex_size": 0.3, "stain": 0.5, "normal_strength": 1.5, "rot": 0.4, "crumple": 0.5}, true)
		&"petal":
			m = ShaderMaterial.new()
			m.shader = load("res://src/shaders/hunter_growth.gdshader")
			m.set_shader_parameter(&"color_tex", load(PICTURES % "petal"))
			m.set_shader_parameter(&"normal_tex", load(PICTURES % "petal_nor"))
			m.set_shader_parameter(&"surface_tex", load(PICTURES % "petal_surf"))
			m.set_shader_parameter(&"tint", Vector3(0.62, 0.62, 0.62))
			m.set_shader_parameter(&"quiver", 0.25)
		&"spread":
			m = _mark_mat({"albedo_tex": load(PICTURES % "spread"), "strength": 0.72, "tint": Color(0.62, 0.55, 0.47)})
		&"vein":
			m = _kit("weave", {"tint": Color(0.215, 0.070, 0.055), "tex_size": 0.5, "normal_strength": 0.3, "roughness": 0.3, "stain": 0.7, "glow": 0.3}, true)
		&"hair", &"tuft":
			m = _kit("bark_brown_02", {"tint": Color(0.34, 0.27, 0.2) if id == &"hair" else Color(0.70, 0.58, 0.42), "tex_size": 0.2, "normal_strength": 1.8}, true)
		&"plush":
			m = _kit("weave", {"tint": Color(0.235, 0.172, 0.112), "tex_size": 0.09, "stain": 0.95, "normal_strength": 0.9, "roughness": 0.95})
		&"thread", &"dried", &"paper":
			var pale := {&"thread": Color(0.42, 0.37, 0.28), &"dried": Color(0.4, 0.33, 0.22), &"paper": Color(0.6, 0.55, 0.42)}
			m = _kit("weave", {"tint": pale[id], "tex_size": 0.05, "stain": 0.7}, true)
		&"leather":
			m = _kit("weave", {"tint": Color(0.17, 0.085, 0.055), "tex_size": 0.6, "normal_strength": 0.35, "roughness": 0.58, "stain": 0.75, "soak": Color(1.5, 1.4, 1.25, 0.6)}, true)
		&"bone":
			m = _kit("grey_plaster_02", {"tint": Color(0.95, 0.86, 0.66), "tex_size": 0.3, "roughness": 0.55, "stain": 0.7})
		&"plaster":
			m = _kit("worn_plaster_wall", {"tint": Color(0.40, 0.39, 0.34), "grey": 0.55, "tex_size": 0.7, "stain": 0.8}, true)
		&"silt":
			m = _kit("mud_forest", {"tint": Color(0.3, 0.24, 0.15), "tex_size": 0.3, "roughness": 0.3})
		&"bulb":
			m = _kit("", {"tint": Color(0.17, 0.165, 0.145), "roughness": 0.22, "stain": 0.8}, true)
		&"photo":
			m = _kit("", {"stain": 0.25, "roughness": 0.6}, true)
			m.set_shader_parameter(&"albedo_tex", load(PICTURES % "photo"))
		&"frill":
			m = _kit("", {"tint": Color(0.92, 0.9, 0.88), "stain": 0.35, "roughness": 0.34, "glow": 0.5}, true)
			m.set_shader_parameter(&"albedo_tex", load(PICTURES % "frill"))
		&"tendril":
			m = _kit("weave", {"tint": Color(0.44, 0.35, 0.26), "tex_size": 0.5, "normal_strength": 0.3, "roughness": 0.36, "stain": 0.7, "glow": 0.5}, true)
		&"silk":
			m = _kit("", {"tint": Color(0.27, 0.25, 0.21), "roughness": 0.5, "stain": 0.4}, true)
		&"pane":
			var g := StandardMaterial3D.new()
			g.albedo_color = Color(0.32, 0.35, 0.3, 0.2)
			g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			g.roughness = 0.14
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


## Flat things on a wall, joined into one mesh. Each is [which, position, size,
## turn, mirrored]; `picture` holds them in `sheet` rows; `out` faces the room.
static func _marks(b: Building, list: Array, out: Vector3, picture: String = "marks", sheet: int = 4) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var right := Vector3.UP.cross(out)
	var turn := list.size()
	var lift := 0.0165      # the paint's own thickness (ward_shell.py)
	for m: Array in list:
		var which := int(m[0])
		if sheet > 1:
			turn += 1
			which += turn % int(KINDS[which])
		var cell := Vector2(which % sheet, which / sheet) / float(sheet)
		var u := right.rotated(out, m[3]) * float(m[2])
		var v := Vector3.UP.rotated(out, m[3]) * float(m[2])
		lift += 0.0003      # each on top of the last
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
			st.set_normal(out)
			st.set_uv(cell + Vector2(1.0 - c.x if m[4] else c.x, 1.0 - c.y) / float(sheet))
			st.add_vertex((m[1] as Vector3) + out * lift + u * (c.x - 0.5) + v * (c.y - 0.5))
	var mi := MeshInstance3D.new()
	mi.name = picture
	mi.mesh = st.commit()
	var key := StringName("on_wall_" + picture)
	if not _mats.has(key):
		_mats[key] = _mark_mat({"albedo_tex": load(PICTURES % picture), "strength": 0.96})
	mi.material_override = _mats[key]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = SIGHT
	b._put(mi)


static func _off_trail(p: Vector2) -> float:
	var best := 9.0
	for i in TRAIL.size() - 1:
		best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, TRAIL[i], TRAIL[i + 1])))
	return best


# ---------------------------------------------------------------- the room

static func dress(b: Building) -> void:
	# Its own dice, so nothing else in the building moves when this room changes.
	var r := b._rng
	var kept := r.state
	r.seed = 60244
	HeroWard.build(b)
	HeroWard.ivy(b)
	_nest(b)
	_nest_marks(b, r)
	_shelf(b)
	_put(b, "window", Vector3(0.112, Building.UP + 1.5, 1.3), 0.0, 1, false)
	# The hoard: things it carried up here, put in order and never touched again.
	for h: Array in [["hoard_a", 2.52, 0.03], ["hoard_b", 3.38, -0.02]]:
		_put(b, h[0], Vector3(0.12, Building.UP, h[1]), h[2], 1, false)
		var dim := MeshInstance3D.new()
		dim.mesh = BoxMesh.new()
		(dim.mesh as BoxMesh).size = Vector3(0.34, 0.69, 0.54)
		dim.position = Vector3(0.30, Building.UP + 0.345, h[1])
		dim.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b._put(dim)
	_beds(b)
	_roof(b, r)
	_litter(b, r)
	r.state = kept


static func _nest(b: Building) -> void:
	_put(b, "nest", NEST)
	_put(b, "nest_fine", NEST, 0.0, 1, false)
	_put(b, "nest_heap", NEST)
	_put(b, "nest_growth", NEST, 0.0, 1, false)
	# The bed in it.
	var lie := Basis(Vector3.UP, atan2(-ALONG.x, -ALONG.z))      # a thing's own -z towards the pillow
	var middle := NEST + OUT * 0.02
	_ledge(b, middle + Vector3(-0.31, 0.0, -0.64), middle + Vector3(0.31, 0.1, 0.64), lie)
	_thing(b, "pillow_small", "Pillow", middle + ALONG * 0.47 + Vector3(0, 0.102, 0), lie * Basis(Vector3.UP, PI * 0.5 + 0.05), &"cloth", 0.4)
	# Behind the bed, trodden down into leaves gone to mud, a toy: an arm, an ear, and you have to look.
	var toy := _thing(b, "toy", "Bear", Vector3.ZERO, Basis.IDENTITY, &"cloth", 0.25).as_item(&"toy_bear")
	toy.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC      # the nest has it, until somebody takes it
	toy.freeze = true
	var sunk := Basis(Vector3.UP, 2.35) * Basis(Vector3.BACK, 1.32) * Basis(Vector3.RIGHT, -0.16)
	toy.transform = Transform3D(sunk, Vector3(0.80, Building.UP + 0.013, 0.28) + sunk * Vector3(0, toy.size.y * 0.5, 0))
	# Its shoes, side by side, toes out, the way they were put for the morning.
	for i in 2:
		_thing(b, ["shoe_l", "shoe_r"][i], "Small shoe", Vector3(1.66 + 0.055 * i, Building.UP + 0.004, 1.93 - 0.035 * i), Basis(Vector3.UP, PI * 0.82 + 0.07 * i), &"cloth", 0.14)


static func _shelf(b: Building) -> void:
	var at := Vector3(0.1, Building.UP, 1.78)
	var top := at.y + 0.5
	_put(b, "shelf", at)
	b._blocker(at + Vector3(0, 0, -0.32), at + Vector3(0.31, 0.5, 0.32), false)
	_ledge(b, at + Vector3(0, 0.4, -0.33), at + Vector3(0.31, 0.5, 0.33))
	_thing(b, "jar_buttons", "Jar of buttons", Vector3(0.2, top, at.z - 0.235), Basis(Vector3.UP, 0.4), &"glass", 0.7, true, true)
	_thing(b, "jar_shells", "Jar of snail shells", Vector3(0.195, top, at.z - 0.125), Basis(Vector3.UP, 1.9), &"glass", 0.55, true, true)
	_thing(b, "jar_flowers", "Dead flowers", Vector3(0.3, top, at.z - 0.17), Basis(Vector3.UP, 2.6), &"glass", 0.3, true, true, 0.07)
	_thing(b, "frame", "Family photograph", Vector3(0.24, top, at.z + 0.11), Basis(Vector3.UP, PI * 0.5 - 0.16), &"wood", 0.4)
	for i in 4:      # hung by the bowl's neck on four nails, handles down, by size
		var hang := Basis(Vector3(0, 0, -1), Vector3(1, 0, 0), Vector3(0, -1, 0)).rotated(Vector3.RIGHT, [0.03, -0.02, 0.05, -0.04][i])
		var spoon := _thing(b, "spoon_%d" % i, "Spoon", Vector3(0.408, top - 0.045 - [0.099, 0.097, 0.079, 0.068][i], at.z - 0.17 + i * 0.1), hang, &"metal", 0.05)
		Hung.on(spoon)


static func _beds(b: Building) -> void:
	var up := Building.UP
	# Two have gone. The third is made, every morning, by feel.
	for i in 3:
		_put(b, ["bed_sunk", "bed_slid", "bed_made"][i], BEDS[i][0], -PI * 0.5 + float(BEDS[i][1]))
	# The charts still hang on the bed ends; one has come down.
	var hung := Basis(Vector3(0, 0, 1), Vector3(-1, 0, 0), Vector3(0, -1, 0))
	for c: Array in [[Vector3(3.755, up + 0.52, 1.06), hung.rotated(Vector3.RIGHT, 0.12).rotated(Vector3.UP, -0.045)], [Vector3(3.79, up + 0.52, 3.38), hung.rotated(Vector3.UP, 0.09)], [Vector3(3.5, up + 0.004, 0.32), Basis(Vector3.UP, 0.8)]]:
		var board := Props.build("clipboard")
		var l := b._add_loose(board, Props.size_of(board), Vector3.ZERO, 0.0, &"wood", 0.3, true, false)
		l.display_name = "Chart"
		l.transform = Transform3D(c[1], (c[0] as Vector3) + (c[1] as Basis) * Vector3(0, Props.size_of(board).y * 0.5, 0) + Vector3(0, 0.003, 0))
		if l.position.y > up + 0.1:
			Hung.on(l)
		for g in l.find_children("*", "MeshInstance3D", true, false):
			var mi := g as MeshInstance3D
			mi.visibility_range_end = SMALL_SIGHT
			for s in mi.mesh.get_surface_count():      # pressboard, bleached and rained on
				mi.set_surface_override_material(s, Props._age(mi.mesh.surface_get_material(s), Color(0.34, 0.40, 0.44)))
	var locker := _thing(b, "locker", "Locker", Vector3(5.55, up, 2.50), Basis(Vector3.UP, -PI * 0.5 + 0.17), &"metal", 17.0, false)
	# Its weight is in the cupboard, not in the door that hangs open.
	locker.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	locker.center_of_mass = Vector3(0.0, -0.1, -0.12)
	for i in 2:
		_thing(b, "mug_%d" % i, "Enamel mug", Vector3(5.57 - 0.03 * i, locker.position.y + locker.size.y * 0.5, 2.43 + 0.13 * i), Basis(Vector3.UP, 0.6 + 2.2 * i), &"metal", 0.15, true, true, 0.085)
	_thing(b, "drip", "Drip stand", Vector3(5.42, up, 1.80), Basis(Vector3.UP, 2.4), &"metal", 4.5, false, true, 0.34)
	_put(b, "curtain", Vector3(5.9, up + 2.15, 2.46), 0.0, Building.PLANT_LAYER)
	_put(b, "pendant", Vector3(4.75, Building.TOP - 0.026, 1.0), 0.4)


## Where a small thing comes to rest: on the boards, or, where they have rotted
## through (ward_shell.py, `eaten`), on the ash between the joists.
static func _ground(x: float, z: float) -> float:
	var gone := 0.36 * (1.0 - Vector2((x - 3.62) / 1.25, (z - 1.72) / 0.8).length())
	gone = maxf(gone, 0.17 * (1.0 - Vector2((x - 4.4) / 0.75, (z + 0.55) / 0.5).length()))
	return Building.UP - (0.09 if gone > 0.03 else 0.0)


## The crack in the roof: rain, then roots, then moss where the rain lands.
static func _roof(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	var top := Building.TOP
	_put(b, "crack", Vector3(3.3, top, 1.9), 0.25, 1, false)
	_put(b, "crumbs", Vector3(3.5, _ground(3.5, 1.65), 1.65), 1.2)
	b._puddle(&"ward", Vector2(3.45, 2.1), Vector2(0.6, 0.45))
	# Moss where the rain lands, and along the line it runs from there, deepest where the boards are gone.
	for m: Array in [[3.02, 1.30, "a"], [3.20, 1.12, "e"], [2.86, 1.62, "e"], [3.38, 2.42, "a"], [3.05, 2.30, "e"], [4.02, 2.20, "b"], [2.72, 1.98, "a"], [3.72, 2.52, "e"], [2.95, 2.62, "e"],
			[4.15, -0.70, "a"], [4.42, -0.74, "b"], [3.95, -0.55, "e"], [4.75, -0.72, "a"], [0.24, 2.2, "e"], [0.2, 1.5, "b"]]:
		Greens.moss(b, Vector3(m[0], _ground(m[0], m[1]) + 0.004, m[1]), Vector3.UP, m[2], r.randf() * TAU, r.randf_range(0.7, 1.3))
	for f: Array in [["fern_a", 3.10, 1.42, 0.62], ["fern_c", 2.92, 2.12, 0.45], ["grass_a", 3.35, 2.52, 0.8], ["ivy_b", 2.80, 1.85, 0.8], ["fern_b", 4.18, -0.62, 0.7], ["fern_a", 4.60, -0.70, 0.5], ["mushroom_a", 3.24, 1.27, 1.0],
			["mushroom_b", 4.02, -0.68, 1.0], ["mushroom_a", 2.88, 2.40, 0.8]]:
		Greens.on(b, f[0], Vector3(f[1], _ground(f[1], f[2]) + 0.004, f[2]), Vector3.UP, r.randf() * TAU, f[3])
	_put(b, "roots", Vector3(4.6, top - 0.05, NORTH), 0.0, 1, false)


## Leaves lie where the draught leaves them and where nobody walks: deep against the
## walls and behind things, thin over the boards, and none on the way to the nest.
## Under every patch where the plaster let go lies the plaster.
static func _litter(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	var rows: Array = []
	# [middle, along, how long, how deep, how many]: drifts, always against something
	for d: Array in [[Vector3(1.15, up, SOUTH), Vector3.RIGHT, 2.0, 0.55, 230], [Vector3(4.9, up, SOUTH), Vector3.RIGHT, 1.7, 0.5, 170], [Vector3(0.1, up, 2.35), Vector3.BACK, 0.7, 0.4, 70],
			[Vector3(5.9, up, 1.9), Vector3.BACK, 2.2, 0.5, 150], [Vector3(4.6, up, NORTH), Vector3.RIGHT, 2.2, 0.55, 190], [Vector3(2.9, up, NORTH), Vector3.RIGHT, 1.1, 0.35, 70]]:
		var into := (Vector3(3.0, up, 1.9) - (d[0] as Vector3))
		into = (into - (d[1] as Vector3) * into.dot(d[1])).normalized()
		for i in int(d[4]):
			var along := clampf(r.randfn(0.0, 0.36), -1.0, 1.0)
			var off := 0.05 + absf(r.randfn(0.0, 0.42)) * float(d[3]) * (1.0 - 0.5 * absf(along))
			var pile := 0.085 * exp(-off * 5.0) * (1.0 - along * along)
			var p: Vector3 = (d[0] as Vector3) + (d[1] as Vector3) * along * float(d[2]) * 0.55 + into * off + Vector3(0, 0.008 + pile * r.randf(), 0)
			if _off_trail(Vector2(p.x, p.z)) > 0.3:
				rows.append(_leaf(r, p, 0.35 + 3.0 * pile))
	for i in 380:
		var p := Vector2(r.randf_range(0.2, 5.8), r.randf_range(-0.7, 4.4))
		var away := _off_trail(p)
		if away < 0.36 or r.randf() > 0.28 + 0.7 * exp(-pow((away - 0.5) * 5.0, 2.0)):
			continue
		rows.append(_leaf(r, Vector3(p.x, _ground(p.x, p.y) + r.randf_range(0.006, 0.016), p.y), 0.22))
	# Blown against the nest from outside, and carried into it.
	for i in 560:
		var a := deg_to_rad(r.randf_range(-62.0, 162.0))
		var d := 0.96 + absf(r.randfn(0.0, 0.17))
		rows.append(_leaf(r, NEST + Vector3(cos(a), 0.0, sin(a)) * d + Vector3(0, 0.01 + 0.10 * r.randf() * exp(-(d - 1.0) * 9.0), 0), 0.6))
	HeroWard.leaves(b, rows)

	var bits: Array = []
	var chalk := [Color(0.150, 0.138, 0.110), Color(0.105, 0.094, 0.074), Color(0.105, 0.115, 0.092), Color(0.130, 0.120, 0.096), Color(0.060, 0.048, 0.036), Color(0.085, 0.074, 0.056)]
	# [middle, spread along x and z, how many, biggest]
	for h: Array in [[Vector3(3.35, up, 1.75), Vector2(0.62, 0.42), 330, 0.075], [Vector3(4.5, up, -0.62), Vector2(0.55, 0.10), 170, 0.06], [Vector3(0.22, up, 1.5), Vector2(0.06, 0.75), 120, 0.045], [Vector3(5.8, up, 2.6), Vector2(0.06, 0.9), 130, 0.05],
			[Vector3(1.0, up, 4.4), Vector2(0.7, 0.06), 90, 0.04], [Vector3(4.9, up, 4.4), Vector2(0.6, 0.06), 90, 0.045], [Vector3(2.7, up, -0.7), Vector2(0.5, 0.07), 80, 0.04]]:
		for i in int(h[2]):
			var off := Vector2(r.randfn(0.0, 0.6), r.randfn(0.0, 0.6)) * (h[1] as Vector2)
			var p: Vector3 = (h[0] as Vector3) + Vector3(off.x, 0.0, off.y)
			p.x = clampf(p.x, 0.13, 5.87)
			p.z = clampf(p.z, NORTH + 0.03, SOUTH - 0.03)
			if _off_trail(Vector2(p.x, p.z)) < 0.28:
				continue
			var size := lerpf(0.007, float(h[3]), pow(r.randf(), 4.0))
			p.y = _ground(p.x, p.z)
			bits.append([p + Vector3(0, size * 0.16, 0), size, r.randf_range(0.25, 0.7), chalk[r.randi() % chalk.size()], 0.7])
	HeroWard.crumbs(b, bits, r)


## One leaf for HeroWard.leaves: [place, up, turn, size, kind, curl, fold, wet, light, face down].
static func _leaf(r: RandomNumberGenerator, p: Vector3, tilt: float) -> Array:
	var up := Vector3(r.randfn(0.0, tilt), 1.0, r.randfn(0.0, tilt)).normalized()
	var damp := 0.75 * exp(-pow(Vector2(p.x - 3.4, p.z - 1.8).length() * 1.1, 2.0))
	return [p, up, r.randf() * TAU, r.randf_range(0.05, 0.115), r.randi() % 8, r.randf_range(-0.6, 1.8), r.randf_range(0.05, 0.7), damp, r.randf_range(0.6, 1.0), r.randf() < 0.4]


## It cannot see. It has known this wall by hand since it was small: the prints
## begin by the pillow, a child's, and climb away from it as the hand changed.
static func _nest_marks(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	# What grows on it has crept from the nest up both walls.
	_marks(b, [[0, Vector3(0.95, up + 0.62, NORTH), 1.5, 0.04, false], [0, Vector3(1.95, up + 0.42, NORTH), 1.0, -0.12, true]], Vector3.BACK, "spread", 1)
	_marks(b, [[0, Vector3(0.1, up + 0.55, 0.1), 1.35, -0.05, true]], Vector3.RIGHT, "spread", 1)
	var north: Array = []
	for i in 13:
		var t := i / 12.0
		var side := 1.0 if i % 2 == 0 else -1.0      # left hand, right hand
		var at := Vector3(2.24 + 1.7 * pow(t, 0.95), up + 0.42 + 1.55 * pow(t, 1.1), NORTH)
		at += Vector3(-0.55, 0.83, 0.0) * side * lerpf(0.05, 0.15, t) + Vector3(r.randf_range(-0.03, 0.03), r.randf_range(-0.05, 0.05), 0.0)
		north.append([HAND if t < 0.45 else LONG_HAND, at, lerpf(0.17, 0.47, t), r.randf_range(-0.12, 0.12) + side * 0.16, side > 0.0])
	north.append([DRAGGED, Vector3(3.35, up + 1.02, NORTH), 0.42, 0.06, false])
	north.append([HAND, Vector3(2.52, up + 0.4, NORTH), 0.18, 0.5, false])
	# Over the hood, where it pulls itself up: grown hands and nails.
	for m: Array in [[0.85, 1.55, 0.42, 0.12], [1.05, 1.36, 0.44, -0.1], [1.95, 1.7, 0.43, 0.2], [2.12, 1.48, 0.4, -0.15]]:
		north.append([LONG_HAND, Vector3(m[0], up + float(m[1]), NORTH), m[2], float(m[3]), r.randf() < 0.5])
	north.append([SCRATCHES, Vector3(1.5, up + 1.72, NORTH), 0.78, 0.1, false])
	north.append([SCRATCHES, Vector3(2.62, up + 1.86, NORTH), 0.52, -0.25, true])
	_marks(b, north, Vector3.BACK)
	var west: Array = [[SCRATCHES, Vector3(0.1, up + 1.55, 0.15), 0.6, -0.12, true]]
	for m: Array in [[-0.4, 1.55, 0.4, -0.1], [-0.12, 1.28, 0.42, 0.2], [0.38, 1.7, 0.42, 0.1]]:
		west.append([LONG_HAND, Vector3(0.1, up + float(m[1]), m[0]), m[2], float(m[3]), r.randf() < 0.5])
	_marks(b, west, Vector3.RIGHT)
	# By the door, where it feels for the way out.
	_marks(b, [[LONG_HAND, Vector3(2.12, up + 1.3, SOUTH), 0.4, 0.1, false], [LONG_HAND, Vector3(2.02, up + 1.45, SOUTH), 0.42, -0.2, false],
		[DRAGGED, Vector3(3.92, up + 1.2, SOUTH), 0.44, 0.0, true]], Vector3.FORWARD)
