class_name DressWard
extends RefCounted
## What fifty years did to the ward, and what the thing that lives there made of
## it since: a child's bed, remade by something that has forgotten what a bed is.
##
## The pieces are our own models (tools/models/ward_*.py) worn with the
## building's scanned materials. What is fixed is only for the eye; whatever a
## hand could lift is a Loose thing, with its own weight and its own noise.

const KIT := ["res://assets/models/own/ward/nest.glb", "res://assets/models/own/ward/things.glb", "res://assets/models/own/ward/beds.glb", "res://assets/models/own/ward/roof.glb"]
const PICTURES := "res://assets/textures/ward/%s.png"
const NEST := Vector3(1.3, Building.UP, 0.5)      # its hollow opens on Building.nest_pos
const SIGHT := 8.5            # nothing in the ward shows through its door from further off than this
const SMALL_SIGHT := 6.0      # nor would you notice a spoon
const NORTH := -0.8           # the faces of the room's walls
const SOUTH := 4.5
enum { HAND, LONG_HAND, DRAGGED, SCRATCHES }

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
	mi.visibility_range_end = SIGHT
	if not shadows:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _put(b: Building, id: String, pos: Vector3, yaw: float = 0.0, layers: int = 1, shadows: bool = true) -> MeshInstance3D:
	var mi := piece(id, layers, shadows)
	mi.position = pos
	mi.rotation.y = yaw
	b._put(mi)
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
	if base == "weave":
		m.set_shader_parameter(&"albedo_tex", load(PICTURES % "weave"))
		m.set_shader_parameter(&"normal_tex", load(PICTURES % "weave_nor"))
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
	var rain := Color(0.115, 0.082, 0.05, 0.85)      # brown water, dried
	var body := Color(0.1, 0.055, 0.04, 0.95)        # and what comes off something that sleeps there
	match id:
		&"bark":
			m = _kit("bark_brown_02", {"tint": Color(0.8, 0.74, 0.64), "grey": 0.5, "tex_size": 0.4, "moss": 0.2, "stain": 0.6, "normal_strength": 1.3})
		&"heart":
			m = _kit("weathered_brown_planks", {"tint": Color(1.35, 1.12, 0.82), "grey": 0.35, "tex_size": 0.3})
		&"thatch":
			m = _kit("bark_brown_02", {"tint": Color(0.05, 0.042, 0.033), "tex_size": 0.3, "rot": 0.35}, true)
		&"lining", &"straw":
			m = _kit("leaves_forest_ground", {"tint": Color(0.5, 0.41, 0.3) if id == &"lining" else Color(0.8, 0.62, 0.4), "grey": 0.35, "tex_size": 0.75, "moss": 0.18, "normal_strength": 1.5})
		&"moss":
			m = _kit("concrete_moss", {"tint": Color(0.4, 0.43, 0.24), "tex_size": 0.45, "rot": 0.95, "stain": 0.8, "normal_strength": 0.6}, true)
			m.set_shader_parameter(&"normal_tex", Mats.tex("mud_forest", "nor_gl"))
		&"wood":
			m = _kit("weathered_brown_planks", {"tint": Color(0.66, 0.6, 0.52), "grey": 0.45, "tex_size": 0.9, "moss": 0.1})
		&"lath":
			m = _kit("weathered_brown_planks", {"tint": Color(0.92, 0.82, 0.68), "grey": 0.5, "tex_size": 0.7})
		&"framewood":
			m = _kit("weathered_brown_planks", {"tint": Color(0.5, 0.33, 0.2), "tex_size": 0.35, "paint": Color(0.1, 0.055, 0.03, 0.92), "stain": 0.4})
		&"iron":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.5, 0.4, 0.33), "tex_size": 0.4, "metallic": 0.3, "roughness": 0.8, "normal_strength": 1.4})
		&"brass":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.75, 0.55, 0.32), "grey": 0.3, "tex_size": 0.5, "metallic": 0.6, "roughness": 0.5})
		&"steel", &"tinlid":
			m = _kit("rusty_metal_sheet", {"tint": Color(0.95, 0.9, 0.82), "grey": 0.75 if id == &"steel" else 0.25, "tex_size": 0.3, "metallic": 0.65 if id == &"steel" else 0.35, "roughness": 0.4 if id == &"steel" else 0.7, "stain": 0.7})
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
			m = _kit("weave", {"tint": Color(0.5, 0.45, 0.35), "rot": 0.92, "stain": 0.9, "sway": 0.05, "normal_strength": 0.6, "soak": rain}, true)
			Mats._plants.append([m, 0.05])     # it moves when a draught comes through, like the leaves
		&"blanket":
			m = _kit("weave", {"tint": Color(0.16, 0.165, 0.17), "tex_size": 0.3, "stain": 0.45, "normal_strength": 1.5, "rot": 0.3}, true)
		&"ticking":
			m = _kit("weave", {"tint": Color(0.5, 0.45, 0.35), "stripes": 1.0, "stain": 0.8, "rot": 0.95, "normal_strength": 0.7, "soak": rain}, true)
		&"hair", &"tuft":
			m = _kit("bark_brown_02", {"tint": Color(0.34, 0.27, 0.2) if id == &"hair" else Color(0.62, 0.45, 0.28), "tex_size": 0.2, "normal_strength": 1.8}, true)
		&"plush":
			m = _kit("weave", {"tint": Color(0.34, 0.25, 0.155), "tex_size": 0.09, "stain": 0.75, "normal_strength": 0.9, "roughness": 0.95})
		&"thread", &"petal", &"paper":
			var pale := {&"thread": Color(0.42, 0.37, 0.28), &"petal": Color(0.4, 0.33, 0.22), &"paper": Color(0.6, 0.55, 0.42)}
			m = _kit("weave", {"tint": pale[id], "tex_size": 0.05, "stain": 0.7}, true)
		&"leather":
			m = _kit("weave", {"tint": Color(0.17, 0.085, 0.055), "tex_size": 0.6, "normal_strength": 0.35, "roughness": 0.58, "stain": 0.75, "soak": Color(0.4, 0.36, 0.3, 0.6)}, true)
		&"bone":
			m = _kit("grey_plaster_02", {"tint": Color(0.95, 0.86, 0.66), "tex_size": 0.3, "roughness": 0.55, "stain": 0.7})
		&"plaster":
			m = _kit("worn_plaster_wall", {"tint": Color(0.7, 0.7, 0.64), "grey": 0.55, "tex_size": 0.7, "stain": 0.6}, true)
		&"silt":
			m = _kit("mud_forest", {"tint": Color(0.3, 0.24, 0.15), "tex_size": 0.3, "roughness": 0.3})
		&"bulb":
			m = _kit("", {"tint": Color(0.36, 0.36, 0.32), "roughness": 0.15}, true)
		&"photo":
			m = _kit("", {"stain": 0.25, "roughness": 0.6}, true)
			m.set_shader_parameter(&"albedo_tex", load(PICTURES % "photo"))
		&"frill":
			m = _kit("", {"tint": Color(0.92, 0.9, 0.88), "stain": 0.35, "roughness": 0.34, "glow": 0.5}, true)
			m.set_shader_parameter(&"albedo_tex", load(PICTURES % "frill"))
		&"tendril":
			m = _kit("weave", {"tint": Color(0.62, 0.46, 0.34), "tex_size": 0.5, "normal_strength": 0.3, "roughness": 0.36, "stain": 0.7, "glow": 0.5}, true)
		&"silk":
			m = _kit("", {"tint": Color(0.5, 0.47, 0.4), "roughness": 0.4, "stain": 0.2}, true)
		&"trail":
			m = _mark_mat({"albedo_tex": Mats.tex("old_wood_floor", "diff"), "world_size": 2.2, "tint": Color(1.02, 0.97, 0.88), "strength": 0.9, "roughness": 0.6})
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
static func _marks(b: Building, list: Array, out: Vector3, picture: String = "marks", sheet: int = 2) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var right := Vector3.UP.cross(out)
	var lift := 0.003
	for m: Array in list:
		var cell := Vector2(int(m[0]) % sheet, int(m[0]) / sheet) / float(sheet)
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
	_nest(b)
	_nest_marks(b, r)
	_shelf(b)
	_beds(b)
	_roof(b, r)
	_ward_leaves(b, r)
	var up := Building.UP
	for run: Array in [[Vector3(0.1, up, NORTH), Vector3(5.9, up, NORTH), Vector3.BACK], [Vector3(0.1, up, NORTH), Vector3(0.1, up, SOUTH), Vector3.RIGHT],
			[Vector3(5.9, up, NORTH), Vector3(5.9, up, SOUTH), Vector3.LEFT], [Vector3(0.1, up, SOUTH), Vector3(2.27, up, SOUTH), Vector3.FORWARD],
			[Vector3(3.73, up, SOUTH), Vector3(5.9, up, SOUTH), Vector3.FORWARD]]:
		b._skirting(run[0], run[1], run[2])
	r.state = kept


static func _nest(b: Building) -> void:
	_put(b, "nest", NEST)
	_put(b, "nest_fine", NEST, 0.0, 1, false)
	_put(b, "nest_growth", NEST, 0.0, 1, false)
	_put(b, "trail", Vector3(0, Building.UP, -0.9), 0.0, 1, false)
	# The bed in it. The toy lies in the middle, where a child would be.
	var lie := Basis(Vector3.UP, atan2(-ALONG.x, -ALONG.z))      # a thing's own -z towards the pillow
	var middle := NEST + OUT * 0.02
	_ledge(b, middle + Vector3(-0.31, 0.0, -0.64), middle + Vector3(0.31, 0.1, 0.64), lie)
	_thing(b, "pillow_small", "Pillow", middle + ALONG * 0.47 + Vector3(0, 0.102, 0), lie * Basis(Vector3.UP, PI * 0.5 + 0.05), &"cloth", 0.4)
	_thing(b, "toy", "Bear", middle + ALONG * 0.08 + OUT * 0.03 + Vector3(0, 0.112, 0), lie * Basis(Vector3.UP, -0.22), &"cloth", 0.25)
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
		_thing(b, "spoon_%d" % i, "Spoon", Vector3(0.408, top - 0.045 - [0.099, 0.097, 0.079, 0.068][i], at.z - 0.17 + i * 0.1), hang, &"metal", 0.05)


static func _beds(b: Building) -> void:
	var up := Building.UP
	# Two have gone. The third is made, every morning, by feel.
	for i in 3:
		_put(b, ["bed_sunk", "bed_slid", "bed_made"][i], Vector3(4.85, up, 0.05 + i * 1.6), -PI * 0.5)
	# The charts still hang on the bed ends; one has come down.
	var hung := Basis(Vector3(0, 0, 1), Vector3(-1, 0, 0), Vector3(0, -1, 0))
	for c: Array in [[Vector3(3.835, up + 0.52, 1.6), hung.rotated(Vector3.RIGHT, 0.12)], [Vector3(3.835, up + 0.52, 3.3), hung], [Vector3(3.6, up + 0.002, 0.45), Basis(Vector3.UP, 0.8)]]:
		var board := Props.build("clipboard")
		var l := b._add_loose(board, Props.size_of(board), Vector3.ZERO, 0.0, &"wood", 0.3, true, false)
		l.display_name = "Chart"
		l.transform = Transform3D(c[1], (c[0] as Vector3) + (c[1] as Basis) * Vector3(0, Props.size_of(board).y * 0.5, 0) + Vector3(0, 0.003, 0))
		for g in l.find_children("*", "GeometryInstance3D", true, false):
			(g as GeometryInstance3D).visibility_range_end = SMALL_SIGHT
	var locker := _thing(b, "locker", "Locker", Vector3(5.6, up, 2.45), Basis(Vector3.UP, -PI * 0.5 + 0.06), &"metal", 17.0, false)
	for i in 2:
		_thing(b, "mug_%d" % i, "Enamel mug", Vector3(5.62 - 0.03 * i, locker.position.y + locker.size.y * 0.5, 2.38 + 0.13 * i), Basis(Vector3.UP, 0.6 + 2.2 * i), &"metal", 0.15, true, true, 0.085)
	_thing(b, "drip", "Drip stand", Vector3(5.2, up, 0.86), Basis(Vector3.UP, 2.4), &"metal", 4.5, false, true, 0.34)
	_put(b, "curtain", Vector3(5.9, up + 2.15, 2.46), 0.0, Building.PLANT_LAYER)
	_put(b, "pendant", Vector3(4.75, Building.TOP, 1.0), 0.4)


## The crack in the roof: rain, then roots, then moss where the rain lands.
static func _roof(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	var top := Building.TOP
	_put(b, "crack", Vector3(3.3, top, 1.9), 0.25)
	_put(b, "moss", Vector3(0, up, -0.9), 0.0, 1, false)
	_put(b, "crumbs", Vector3(3.5, up, 1.65), 1.2)
	b._puddle(&"ward", Vector2(3.45, 2.1), Vector2(0.6, 0.45))
	for k in 20:
		var a := r.randf() * TAU
		b._strand(Vector3(3.3 + cos(a) * 0.8, top - 0.02, 1.9 + sin(a) * 0.4), 0.25 + 1.3 * pow(r.randf(), 1.6), false)
	for k in 6:
		var q := r.randf() * TAU
		b._plant("shrub_sorrel_01", Building.SORRELS[r.randi() % 4], Vector3(3.35 + cos(q) * r.randf_range(0.2, 0.8), up, 1.8 + sin(q) * r.randf_range(0.2, 0.6)), r.randf_range(0.9, 1.6))
	b._plant("fern_02", "fern_02_b", Vector3(3.55, up, 1.4), 0.7)
	b._plant("fern_02", "fern_02_c", Vector3(4.2, up, -0.6), 0.8)
	# Ivy has found the window and the wet corner behind the first bed, and nothing else.
	b._ivy(Vector3(0.11, up + 0.1, 1.96), Vector3(0, 0, 0.42), Vector3(0, 2.8, 0), Vector3.RIGHT, 70, false)
	b._ivy(Vector3(0.17, up + 1.0, 0.85), Vector3(0, 0, 1.15), Vector3(0, 1.15, 0), Vector3.RIGHT, 34, false)
	b._drape(Vector3(0.17, up + 2.2, 0.6), Vector3(0.17, up + 2.2, 2.05), 22, 0.75)
	b._ivy(Vector3(4.1, up + 0.1, NORTH + 0.01), Vector3(1.2, 0, 0), Vector3(0, 2.9, 0), Vector3.BACK, 120, false)
	_put(b, "roots", Vector3(4.6, top - 0.05, NORTH))


## Leaves lie where the draught leaves them and where nobody walks: along the
## walls, under the beds, in the nest.
static func _ward_leaves(b: Building, r: RandomNumberGenerator) -> void:
	var up := Building.UP
	for i in 620:
		var p := Vector2(r.randf_range(0.2, 5.8), r.randf_range(-0.7, 4.4))
		var wall := minf(minf(p.x, 6.0 - p.x), minf(p.y + 0.9, 4.6 - p.y))
		var away := _off_trail(p)
		if away < 0.42 or r.randf() > 0.16 + 0.8 * exp(-wall * 2.6) + 0.5 * exp(-pow((away - 0.55) * 5.0, 2.0)):
			continue
		_leaf(b, r, Vector3(p.x, up + r.randf_range(0.006, 0.05 * exp(-wall * 3.0) + 0.012), p.y), 0.5)
	b._drift(Rect2(0.12, 3.85, 2.0, 0.64), 160, 0.1, Vector3.BACK, up)
	b._drift(Rect2(3.9, 3.85, 1.95, 0.64), 120, 0.08, Vector3.BACK, up)
	b._drift(Rect2(0.88, 2.15, 0.5, 1.6), 90, 0.05, Vector3.LEFT, up)
	# Carried in, and trodden down, but brushed off the bed.
	for i in 330:
		var a := r.randf() * TAU
		var d := sqrt(r.randf()) * 1.05
		var p := Vector3(cos(a), 0.0, sin(a)) * d
		if absf(p.dot(ALONG)) < 0.74 and absf(p.dot(OUT)) < 0.4 and r.randf() < 0.93:
			continue
		_leaf(b, r, NEST + p + Vector3(0, 0.05 + 0.06 * d + r.randf() * 0.03, 0), 0.4)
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
