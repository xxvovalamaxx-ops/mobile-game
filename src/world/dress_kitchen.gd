class_name DressKitchen
extends RefCounted
## The staff kitchen, and the pantry behind its partition.
##
## Somebody left in the middle of a meal and nobody came back. Everything that has gone
## wrong since has a cause: the tap dripped until the sink rusted, the steam and the wet
## took the veneer off the cupboards, damp behind the tiles pushed them off the wall, the
## roof over the far corner let the plaster down, and ivy came in where the window broke.
##
## The room itself is built from KitchenSet (tools/models/kitchen_*.py); the crockery, table,
## chairs, dresser and fridge are older sets of our own (build_kitchenware.py, build_fridge.py).

const OWN := "res://assets/models/own/"
const BACK_WALL := 13.9        # the window wall's face
const TOP := 0.92              # worktop
## The units' own frame: x along the partition from its near end, y up, z out into the room.
const UNITS := Transform3D(Basis(Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(-1, 0, 0)), Vector3(13.35, 0, 8.2))
const NOZZLE := Vector3(1.5063, 1.073, 0.231)      # where the tap lets go (printed by kitchen_sink.py)
const WATER_Y := 0.803
## Cupboard doors: [set, hinge x, foot y, width, height, hinged on the (1 left, -1 right), how far it hangs open].
const DOORS := {
	"door_1": ["base", 0.012, 0.105, 0.436, 0.575, 1, 0.0], "door_2": ["base", 0.474, 0.105, 0.535, 0.575, 1, 0.33],
	"door_3": ["base", 1.972, 0.105, 0.44, 0.575, -1, 1.12], "door_4": ["base", 1.992, 0.105, 0.456, 0.575, 1, 0.0],
	"door_5": ["base", 2.948, 0.105, 0.476, 0.575, -1, 0.26], "wall_1": ["uppers", 0.612, 1.775, 0.60, 0.42, -1, 0.0],
	"wall_2": ["uppers", 0.628, 1.665, 0.575, 0.53, 1, 1.72], "wall_3": ["uppers", 1.228, 1.505, 0.43, 0.69, 1, 0.0],
	"wall_4": ["uppers", 2.094, 1.505, 0.428, 0.69, -1, 0.10],
}

static var _pieces: Dictionary = {}     # "set/piece" -> Mesh
static var _skin: Shader


# ---------------------------------------------------------------- our own models

static func piece(set_name: String, id: String) -> Mesh:
	if not _pieces.has(set_name + "/" + id):
		var root := (load(OWN + set_name + ".glb") as PackedScene).instantiate()
		var found: Array = []
		Props._collect(root, Transform3D.IDENTITY, found)
		root.free()
		for p: Dictionary in found:
			_pieces[set_name + "/" + (p.name as String)] = p.mesh
	return _pieces[set_name + "/" + id]


## Registers the shared materials under names `_trim` and `_batch` understand.
static func _materials() -> void:
	if Mats._cache.has(&"kit_units"):
		return
	if _skin == null:
		# Sheets, flaps and the backs of doors are single skins: draw both sides.
		# The engine has already turned the normal of a back face by then.
		_skin = Shader.new()
		_skin.code = Mats.MODEL.code.replace("render_mode cull_back;", "render_mode cull_disabled;").replace("FRONT_FACING ? NORMAL : -NORMAL", "NORMAL")
	# [name, maps, how much light half a century of grime leaves].
	for entry: Array in [[&"kit_units", "kitchenware/units", Color(0.8, 0.79, 0.73)], [&"kit_furniture", "kitchenware/furniture", Color(0.46, 0.44, 0.39)],
			[&"kit_ware", "kitchenware/ware", Color(0.52, 0.50, 0.44)], [&"kit_fridge_body", "fridge/fridge_body", Color(0.65, 0.64, 0.58)],
			[&"kit_fridge_door", "fridge/fridge_door", Color(0.65, 0.64, 0.58)]]:
		var m := ShaderMaterial.new()
		m.shader = Mats.MODEL if String(entry[0]).contains("fridge") else _skin
		m.set_shader_parameter(&"albedo_tex", load(OWN + entry[1] + "_diff_1k.jpg"))
		m.set_shader_parameter(&"normal_tex", load(OWN + entry[1] + "_nor_gl_1k.jpg"))
		m.set_shader_parameter(&"arm_tex", load(OWN + entry[1] + "_arm_1k.jpg"))
		m.set_shader_parameter(&"tint", entry[2])
		m.set_shader_parameter(&"metallic", 1.0)
		Mats._cache[entry[0]] = m
	# What joins the modelled doors together: the same tired cream paint.
	Mats._cache[&"kit_paint"] = Mats._prop("green_metal_rust", {"tint": Color(1.62, 1.56, 1.36), "tex_size": 0.9, "grime": 0.75, "fade": 0.95, "roughness_scale": 1.1})
	Mats._cache[&"kit_inside"] = Mats._prop("weathered_brown_planks", {"tint": Color(0.42, 0.38, 0.32), "tex_size": 0.8, "fade": 0.4})
	Mats._cache[&"kit_top"] = Mats._prop("grey_plaster_02", {"tint": Color(0.72, 0.7, 0.62), "tex_size": 1.1, "roughness_scale": 0.75, "grime": 0.75})
	Mats._cache[&"kit_tile"] = Mats._prop("grey_plaster_02", {"tint": Color(1.08, 1.06, 0.95), "tex_size": 2.6, "roughness_scale": 0.3, "grime": 0.55, "normal_strength": 0.25, "fade": 0.5})
	Mats._cache[&"kit_tile_damp"] = Mats._prop("grey_plaster_02", {"tint": Color(0.95, 0.93, 0.77), "tex_size": 0.9, "roughness_scale": 0.4, "grime": 0.9, "normal_strength": 0.4})
	Mats._cache[&"kit_tile_green"] = Mats._prop("grey_plaster_02", {"tint": Color(0.7, 0.71, 0.5), "tex_size": 0.5, "roughness_scale": 0.55, "grime": 1.0, "normal_strength": 0.7})
	Mats._cache[&"kit_paper"] = Mats._prop("grey_plaster_02", {"tint": Color(0.86, 0.8, 0.64), "tex_size": 1.2, "normal_strength": 0.15, "grime": 0.85})
	Mats._cache[&"kit_grout"] = Mats._prop("grey_plaster_02", {"tint": Color(0.5, 0.48, 0.4), "tex_size": 0.7})
	Mats._cache[&"kit_door"] = Mats._prop("wood_peeling_paint_weathered", {"tint": Color(0.72, 0.7, 0.62), "tex_size": 0.9, "grime": 0.7, "upright_grain": true, "fade": 0.75})
	Mats._cache[&"kit_rust"] = Mats._prop("rusty_metal_sheet", {"tint": Color(0.5, 0.4, 0.33), "tex_size": 0.5, "grime": 0.8, "normal_strength": 1.4})
	Mats._cache[&"ks_tiles"] = KitchenSet.material("tiles")
	Mats._cache[&"ks_ceiling"] = KitchenSet.material("ceiling")
	Mats._cache[&"kit_dust"] = Mats._prop("grey_plaster_02", {"tint": Color(0.6, 0.53, 0.42), "tex_size": 0.7, "grime": 0.9, "normal_strength": 0.4, "roughness_scale": 1.3})
	Mats._cache[&"kit_moss"] = Mats._organic("bark_brown_02", {"tint": Color(0.26, 0.26, 0.15), "tex_size": 0.22, "moss_amount": 1.0, "moss_tint": Color(0.42, 0.5, 0.25), "roughness": 1.0})


static func _at(x: float, y: float, z: float, yaw: float = 0.0, scale: float = 1.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * scale), Vector3(x, y, z))


## What a hand can lift: [material, kilograms, name, round]. The rest is fixed, or too big to be ware.
const WARE := {
	"cup": [&"china", 0.2, "Cup", true], "bowl": [&"china", 0.4, "Bowl", true], "plate": [&"china", 0.45, "Plate", true], "plates": [&"china", 1.5, "Plates", true],
	"shard": [&"china", 0.06, "Piece of a plate", false], "jar_dark": [&"glass", 0.5, "Jar", true], "jar_green": [&"glass", 0.45, "Jar", true], "jar_amber": [&"glass", 0.4, "Jar", true],
	"tin_tea": [&"metal", 0.25, "Tea tin", false], "tin_sugar": [&"metal", 0.4, "Sugar tin", false], "tin_salt": [&"metal", 0.45, "Salt tin", true],
	"fork": [&"metal", 0.04, "Fork", false], "knife": [&"metal", 0.06, "Knife", false], "kettle": [&"metal", 0.9, "Kettle", false],
	"candles": [&"organic", 0.12, "Candle ends", false], "towel": [&"cloth", 0.25, "Towel", false], "carton_low": [&"card", 0.4, "Carton", false],
}


static func _ware(b: Building, id: String, xf: Transform3D, shadow: bool = false) -> void:
	if WARE.has(id):
		var w: Array = WARE[id]
		Still.add(b, piece("kitchenware/ware", id), Mats.get_mat(&"kit_ware"), xf, w[0], w[1], w[2], w[3], shadow)
	elif shadow:
		b._batch(piece("kitchenware/ware", id), xf, &"kit_ware")
	else:
		_lay(piece("kitchenware/ware", id), xf, &"kit_ware")


static var _still: Dictionary = {}       # material -> SurfaceTool


## For what lies in a cupboard or flat on the floor: joined like a batch, but not drawn again for a shadow.
static func _lay(mesh: Mesh, xf: Transform3D, mat: StringName) -> void:
	if not _still.has(mat):
		_still[mat] = SurfaceTool.new()
		(_still[mat] as SurfaceTool).begin(Mesh.PRIMITIVE_TRIANGLES)
	(_still[mat] as SurfaceTool).append_from(mesh, 0, xf)


static func _lay_down(b: Building) -> void:
	for mat: StringName in _still:
		var mi := _show((_still[mat] as SurfaceTool).commit(), mat)
		mi.name = "Still_" + mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b._put(mi)
	_still.clear()


## Bought models carry far more triangles than a bottle on a floor needs: take the coarser ones sooner.
static func coarse(node: Node, bias: float = 0.3) -> Node:
	for g: GeometryInstance3D in node.find_children("*", "GeometryInstance3D", true, false):
		g.lod_bias = bias
	return node


static func _unit(b: Building, id: String, xf: Transform3D) -> void:
	b._batch(piece("kitchenware/units", id), xf, &"kit_units")


## Something to bump into and to walk round, with no looks of its own.
static func _solid(b: Building, from: Vector3, to: Vector3) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = (from + to) * 0.5
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = (to - from).abs()
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b.add_child(body)


## A scanned model that has seen worse than the usual dust.
static func grime(node: Node3D, tint: Color) -> Node3D:
	for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for s in mi.mesh.get_surface_count():
			var base := mi.mesh.surface_get_material(s) as BaseMaterial3D
			if base != null:
				mi.set_surface_override_material(s, Mats.model(base, tint))
	return node


static func _show(mesh: Mesh, mat: StringName) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = Mats.get_mat(mat)
	return mi


# ---------------------------------------------------------------- the fridge

## The cabinet, its colliders and what is in it. The door is hung by `fridge_door`.
static func fridge(b: Building, lo: Vector3, hi: Vector3) -> void:
	_materials()
	for wall: Array in [[Vector3(hi.x - 0.04, 0.0, lo.z), hi], [lo, Vector3(hi.x, 0.05, hi.z)], [Vector3(lo.x, hi.y - 0.05, lo.z), hi],
			[lo, Vector3(hi.x, hi.y, lo.z + 0.04)], [Vector3(lo.x, 0.0, hi.z - 0.04), hi]]:
		_solid(b, wall[0], wall[1])
	var body := _show(piece("fridge/fridge", "body"), &"kit_fridge_body")
	body.transform = Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(lo.x - 0.03, 0.03, lo.z))
	b._put(body)
	# Supper, some decades on.
	var kept := b._rng.state
	_ware(b, "bowl", _at(15.56, 0.532, 9.33, 0.4))
	_batch_lump(b, Vector3(15.56, 0.585, 9.33), Vector3(0.062, 0.03, 0.06), &"kit_moss")
	_ware(b, "jar_dark", _at(15.62, 0.919, 9.38, 1.0))
	b._rng.state = kept


## Looks only: the leaf, its handle, the child's drawing. Same leaf to grab.
static func fridge_door(d: Draggable) -> void:
	d.add_child(_show(piece("fridge/fridge", "door"), &"kit_fridge_door"))
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = d.leaf_size
	cs.shape = shape
	cs.position = Vector3(d.leaf_size.x * 0.5, d.leaf_size.y * 0.5, 0.0)
	d.add_child(cs)
	for left: Array in [["jar_green", Vector3(0.25, 0.869, -0.1)], ["jar_amber", Vector3(0.52, 1.279, -0.095)]]:
		var jar := _show(piece("kitchenware/ware", left[0]), &"kit_ware")
		jar.position = left[1]
		jar.scale = Vector3.ONE * 0.8
		d.add_child(jar)


## The drawer keeps its box and its feel; only what you see of it changes.
static func drawer_front(d: Draggable, face_id: String) -> void:
	_materials()
	for c in d.get_children():
		if c is MeshInstance3D:
			(c as MeshInstance3D).visible = false
	var w := d.leaf_size.x
	var h := d.leaf_size.y
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for part: Array in [[Vector3(w - 0.02, 0.008, 0.44), Vector3(0, 0.012, -0.22)], [Vector3(0.011, h * 0.72, 0.44), Vector3(-w * 0.5 + 0.012, h * 0.38, -0.22)],
			[Vector3(0.011, h * 0.72, 0.44), Vector3(w * 0.5 - 0.012, h * 0.38, -0.22)], [Vector3(w - 0.02, h * 0.66, 0.011), Vector3(0, h * 0.35, -0.435)]]:
		var bm := BoxMesh.new()
		bm.size = part[0]
		st.append_from(bm, 0, Transform3D(Basis.IDENTITY, part[1]))
	d.add_child(_show(st.commit(), &"kit_inside"))
	var face := KitchenSet.piece("base", face_id)
	face.position = Vector3(-(0.436 if face_id == "drawer_1" else 0.535) * 0.5, 0.0, 0.0)
	d.add_child(face)


# ---------------------------------------------------------------- kitchen

static func dress(b: Building) -> void:
	# A private run of luck, so nothing here reshuffles the rooms after it.
	var kept := b._rng.state
	b._rng.seed = 1963
	_materials()
	_shell(b)
	_units(b)
	_cupboards(b)
	_meal(b)
	_pantry(b)
	_fallen(b)
	_growth(b)
	_lay_down(b)
	b._rng.state = kept


static func _stand(b: Building, set_name: String, id: String, xf: Transform3D = UNITS) -> MeshInstance3D:
	var mi := KitchenSet.piece(set_name, id)
	mi.transform = xf * mi.transform
	mi.lod_bias = {"sink": 1.0, "walls": 0.45, "ceiling": 0.45, "tiles": 0.6}.get(set_name, 0.55)
	# What lies flat on a wall or a floor: the box behind it already throws that shadow.
	# The worktop, the sink and the cooker have plain boxes for theirs (_shade).
	if id.begins_with("bed") or set_name in ["walls", "floor", "ceiling", "worktop", "cooker"] or id in ["far", "wall", "litter", "water", "sink"]:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(mi)
	return mi


## Plaster, paint, laths and ceiling, over the building's flat boxes.
static func _shell(b: Building) -> void:
	for id: String in KitchenSet.parts("walls"):
		_stand(b, "walls", id, Transform3D.IDENTITY)
	HeroCeiling.room(b, "kitchen", &"kitchen", Vector4(9.0, 8.0, 7.0, 6.0))
	b._zone = &"kitchen"
	_floor(b)
	# One twin-tube fitting, hanging on at one end.
	b._deco(Props.build("mounted_fluorescent_lights", "lights_c"), Transform3D(Basis(Vector3.UP, PI * 0.5 + 0.06) * Basis(Vector3.BACK, 0.05), Vector3(11.7, Building.H - 0.055, 9.9)))
	# The opening to the pantry: a plain lining, its paint long gone.
	for bit: Array in [[Vector3(13.33, 0, 12.29), Vector3(13.47, 2.1, 12.312)], [Vector3(13.33, 0, 13.388), Vector3(13.47, 2.1, 13.41)], [Vector3(13.33, 2.088, 12.29), Vector3(13.47, 2.11, 13.41)]]:
		b._trim(bit[0], bit[1], &"casing")
	# The pipe that sweats on to the cupboards, and its collars.
	var pipe := CylinderMesh.new()
	pipe.top_radius = 0.034
	pipe.bottom_radius = 0.034
	pipe.height = 5.8
	pipe.radial_segments = 12
	pipe.rings = 1
	b._batch(pipe, Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(13.24, 2.72, 11.0)), &"kit_rust")
	for z: float in [8.5, 10.05, 11.7, 13.3]:
		var collar := CylinderMesh.new()
		collar.top_radius = 0.047
		collar.bottom_radius = 0.047
		collar.height = 0.055
		collar.radial_segments = 12
		collar.rings = 1
		b._batch(collar, Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(13.24, 2.72, z)), &"kit_rust")
		b._trim(Vector3(13.232, 2.755, z + 0.06), Vector3(13.248, 3.0, z + 0.085), &"kit_rust")


## Stone tiles as they lie now, mud where some have gone, and water over the ones that sank.
## The flat floor under it keeps its collisions and its sound, and is no longer drawn.
static func _floor(b: Building) -> void:
	if b.for_baking:        # the light still has to land on something
		return
	b.hero_kinds.append([&"kitchen", &"floor"])
	for s: Dictionary in b.shell:
		if (s.mesh as MeshInstance3D).material_override == b.floors[&"kitchen"]:
			(s.mesh as MeshInstance3D).visible = false      # as long as there is no bake to swap the shell
	_stand(b, "floor", "floor_pantry", Transform3D.IDENTITY)
	_stand(b, "floor", "floor_tiles", Transform3D.IDENTITY)
	_stand(b, "floor", "floor_mud", Transform3D.IDENTITY)
	_stand(b, "floor", "floor_water", Transform3D.IDENTITY)


## What stands against the partition: sink, worktop, tiles, base units, cooker.
static func _units(b: Building) -> void:
	for part: Array in [["sink", "sink"], ["sink", "tap"], ["sink", "litter"], ["worktop", "worktop"], ["worktop", "kerb"], ["tiles", "wall"], ["tiles", "bed"], ["base", "carcass"], ["base", "drawer_4"], ["base", "drawer_5"],
			["uppers", "carcass"], ["cooker", "cooker"]]:
		var mi := _stand(b, part[0], part[1])
		match part[1]:
			"drawer_4":
				mi.transform = UNITS * Transform3D(Basis.IDENTITY, Vector3(1.992, 0.703, 0.56))
			"drawer_5":      # swollen into its hole, crooked
				mi.transform = UNITS * Transform3D(Basis(Vector3.BACK, 0.02) * Basis(Vector3.UP, 0.05), Vector3(2.472, 0.70, 0.575))
	_shade(b, [[0.0, 2.97, 0.885, 0.912, 0.02, 0.185], [0.0, 2.97, 0.885, 0.912, 0.535, 0.59], [0.0, 1.16, 0.885, 0.912, 0.185, 0.535], [1.84, 2.97, 0.885, 0.912, 0.185, 0.535],
			[1.17, 1.83, 0.755, 0.765, 0.185, 0.535], [3.11, 3.63, 0.02, 0.86, 0.03, 0.54]])
	# The end wall's tiles start at the corner.
	var corner := Transform3D(Basis(Vector3.UP, PI), Vector3(13.35, 0, BACK_WALL))
	_stand(b, "tiles", "far", corner)
	_stand(b, "tiles", "bed_far", corner)
	var water := _stand(b, "sink", "water")
	var drip := SinkDrip.new()
	drip.transform = Transform3D(Basis.IDENTITY, UNITS * NOZZLE)
	drip.fall = NOZZLE.y - WATER_Y
	drip.water = water.material_override
	drip.ring_at = Vector2(NOZZLE.x, NOZZLE.z)
	b._put(drip)
	# The top is solid out to its edge; under it the drawers and doors stand proud, so that a hand finds them first.
	_solid(b, UNITS * Vector3(0.0, 0.875, 0.0), UNITS * Vector3(2.97, 0.915, 0.59))
	_solid(b, UNITS * Vector3(0.0, 0.0, 0.0), UNITS * Vector3(2.97, 0.875, 0.53))
	_solid(b, UNITS * Vector3(3.11, 0.0, 0.6), UNITS * Vector3(3.63, 0.31, 0.99))      # the oven's door, down
	_solid(b, UNITS * Vector3(3.08, 0.0, 0.0), UNITS * Vector3(3.66, 0.9, 0.6))
	_solid(b, UNITS * Vector3(0.0, 1.5, 0.0), UNITS * Vector3(2.1, 2.2, 0.29))


## Boxes that only throw shadows, for things too finely made to be drawn twice.
## Each is x0, x1, y0, y1, z0, z1 in the units' frame.
static func _shade(b: Building, boxes: Array) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: Array in boxes:
		var box := BoxMesh.new()
		box.size = Vector3(s[1] - s[0], s[3] - s[2], s[5] - s[4])
		st.append_from(box, 0, Transform3D(Basis.IDENTITY, Vector3(s[0] + s[1], s[2] + s[3], s[4] + s[5]) * 0.5))
	var mi := MeshInstance3D.new()
	mi.name = "KitchenShade"
	mi.mesh = st.commit()
	mi.transform = UNITS
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	b._put(mi)


## Every cupboard door swings, by thumb or by itself, and creaks doing it.
static func _cupboards(b: Building) -> void:
	for id: String in DOORS:
		var o: Array = DOORS[id]
		var side: int = o[5]
		var d := Draggable.new()
		d.name = "Cupboard_" + id
		d.mode = Draggable.Mode.HINGE
		d.display_name = "Cupboard"
		d.position = UNITS * Vector3(o[1], o[2], 0.56 if o[0] == "base" else 0.30)
		d.base_yaw = -PI * 0.5 * side
		d.leaf_size = Vector3(o[3], o[4], 0.018)
		d.min_value = -1.9 if side > 0 else 0.0
		d.max_value = 0.0 if side > 0 else 1.9
		d.value = -float(o[6]) * side
		d.solid = false
		d.resistance = 1.1
		d.quiet_speed = 0.6
		d.loud_speed = 3.4
		d.min_loudness = 5.0
		d.max_loudness = 34.0
		d.friction = 4.5
		d.pitch = 1.35
		b._prop(d, &"wood", [&"container"], &"rotten")
		var leaf := KitchenSet.piece(o[0], id)
		if side < 0:
			leaf.rotation.y = PI       # modelled to the left of its hinge
		leaf.lod_bias = 0.55
		d.add_child(leaf)
		var cs := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = d.leaf_size
		cs.shape = shape
		cs.position = Vector3(d.leaf_size.x * 0.5, d.leaf_size.y * 0.5, 0.008 * side)
		d.add_child(cs)
		b._put(d)
		b.draggables.append(d)
	# What was left in them.
	for s: Array in [["cup", 0.86, 1.945, 0.16, 0.4], ["bowl", 1.08, 1.945, 0.15, 0.0], ["tin_tea", 0.95, 1.671, 0.14, 2.6], ["jar_dark", 1.07, 1.671, 0.17, 0.0], ["jar_green", 0.83, 1.671, 0.12, 1.0],
			["plates", 0.25, 1.516, 0.15, 0.2], ["shard", 0.44, 1.516, 0.18, 2.0], ["jar_amber", 1.62, 1.864, 0.14, 0.0], ["jar_dark", 1.75, 1.864, 0.15, 0.7], ["tin_sugar", 1.9, 1.864, 0.14, 3.0],
			["bowl", 0.7, 0.385, 0.25, 0.3], ["plates", 0.84, 0.102, 0.27, 0.0], ["jar_green", 1.2, 0.36, 0.3, 0.0], ["tin_salt", 1.36, 0.102, 0.25, 2.8], ["jar_dark", 2.62, 0.385, 0.22, 0.5], ["carton_low", 2.7, 0.103, 0.26, 0.1]]:
		_ware(b, s[0], UNITS * _at(s[1], s[2], s[3], s[4]))
	# And by the sink: a jar that held brushes, a cup.
	_ware(b, "jar_green", UNITS * _at(2.02, TOP + 0.002, 0.10, 0.4, 0.95), true)
	_ware(b, "cup", UNITS * _at(2.16, TOP + 0.002, 0.13, 2.2), true)


## The table as it was left, out of the way against the west wall. One chair was pushed
## back; the one across from it went over.
static func _meal(b: Building) -> void:
	var table := _at(9.98, 0.0, 11.05, PI * 0.5)
	_solid(b, Vector3(9.53, 0.7, 10.3), Vector3(10.43, 0.76, 11.8))
	b._blocker(Vector3(9.53, 0.0, 10.3), Vector3(10.43, 0.7, 11.8))
	b._batch(piece("kitchenware/furniture", "table"), table, &"kit_furniture")
	for s: Array in [["plate", -0.12, 0.25, 0.3], ["fork", 0.02, 0.23, 0.12], ["knife", -0.005, 0.32, 1.9], ["cup", 0.13, 0.13, 0.6], ["bowl", 0.47, -0.17, 0.0], ["fork", 0.31, -0.2, 2.7], ["tin_salt", -0.39, -0.07, 0.5], ["candles", -0.1, -0.1, 0.0]]:
		_ware(b, s[0], table * _at(s[1], 0.76, s[2], s[3]), true)
	_ware(b, "cup", table * Transform3D(Basis(Vector3.UP, 0.9) * Basis(Vector3.BACK, PI * 0.5), Vector3(0.61, 0.8, 0.05)), true)     # knocked over
	_batch_lump(b, table * Vector3(-0.14, 0.772, 0.24), Vector3(0.034, 0.008, 0.026), &"mound")
	_batch_lump(b, table * Vector3(0.47, 0.79, -0.17), Vector3(0.055, 0.014, 0.055), &"mound")
	_leaves(b, Rect2(9.58, 10.35, 0.8, 1.4), 12, 0.0, Vector3.ZERO, 0.762)
	chair(b, Vector3(10.95, 0, 11.2), -PI * 0.5 - 0.35)
	chair(b, Vector3(10.7, 0, 9.55), 2.4, true)
	chair(b, Vector3(9.95, 0, 12.45), PI + 0.3)


## A tube-steel chair that can be shoved and knocked down like any other.
static func chair(b: Building, pos: Vector3, yaw: float, lying: bool = false) -> Loose:
	var vis := Node3D.new()
	vis.add_child(_show(piece("kitchenware/furniture", "chair"), &"kit_furniture"))
	(vis.get_child(0) as Node3D).position.z = 0.02
	return b._add_loose(vis, Vector3(0.42, 0.86, 0.47), pos, yaw, &"plastic", 4.0, false, false, lying)


## The pantry never got wet: it is only grey.
static func _pantry(b: Building) -> void:
	var dx := 14.2
	var dz := 8.11
	b._batch(piece("kitchenware/furniture", "dresser"), _at(dx, 0.0, dz), &"kit_furniture")
	_solid(b, Vector3(dx - 0.6, 0.0, 8.1), Vector3(dx + 0.6, 0.9, dz + 0.46))
	_solid(b, Vector3(dx - 0.6, 0.9, 8.1), Vector3(dx + 0.6, 2.0, dz + 0.3))
	for s: Array in [["plates", -0.36, 0.9, 0.2], ["tin_sugar", 0.02, 0.9, 0.17], ["tin_tea", 0.17, 0.9, 0.14], ["cup", 0.5, 0.9, 0.24],
			["jar_amber", 0.46, 0.9, 0.13], ["bowl", 0.14, 1.222, 0.15], ["cup", 0.3, 1.222, 0.16], ["cup", 0.42, 1.222, 0.13], ["plates", 0.28, 1.594, 0.14], ["plates", -0.3, 1.594, 0.14]]:
		_ware(b, s[0], _at(dx + float(s[1]), s[2], dz + float(s[3]), b._rng.randf_range(-0.5, 0.5)))
	_ware(b, "kettle", _at(14.02, 0.905, 8.42, 0.5))
	# East wall, past the fridge: the calendar somebody was crossing off.
	var out := Basis(Vector3.UP, -PI * 0.5)
	_ware(b, "calendar", Transform3D(out, Vector3(15.876, 1.68, 10.75)))
	_unit(b, "hooks", Transform3D(out, Vector3(15.882, 1.6, 11.65)))
	_ware(b, "towel", Transform3D(out, Vector3(15.857, 1.6, 11.57)))
	_ware(b, "carton_shut", _at(13.72, 0.0, 9.3, 1.5), true)
	_ware(b, "carton_open", _at(13.74, 0.0, 9.85, 1.4), true)
	_ware(b, "carton_low", _at(13.7, 0.31, 9.3, 1.62), true)
	_solid(b, Vector3(13.5, 0.0, 9.05), Vector3(13.95, 0.4, 10.05))


static func _batch_lump(b: Building, pos: Vector3, size: Vector3, mat: StringName) -> void:
	b._batch(b._lump(), Transform3D(Basis(Vector3.UP, b._rng.randf() * TAU).scaled_local(size), pos), mat)


## What came down: pieces of wall tile under the wall they left, plaster under the ceiling
## that dropped it, a leaning door and the boards it was pulled out with.
static func _fallen(b: Building) -> void:
	var rng := b._rng
	for i in 150:
		# Thick along the units, thinning out into the room.
		var out := 0.62 + absf(rng.randfn(0.0, 0.5))
		var p := UNITS * Vector3(rng.randf_range(-0.1, 4.0), 0.0, minf(out, 2.4))
		var flat := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.16, 0.16)) * Basis(Vector3.BACK, rng.randf_range(-0.16, 0.16))
		if rng.randf() < 0.35:
			flat = flat * Basis(Vector3.RIGHT, PI)       # face down
		if i >= 80:        # crumbs of them
			flat = flat.scaled_local(Vector3.ONE * rng.randf_range(0.22, 0.6))
		_lay(KitchenSet.parts("tiles")["piece_%d" % (rng.randi() % 12)][0], Transform3D(flat, p + Vector3(0, 0.006 + rng.randf() * 0.006, 0)), &"ks_tiles")
	for i in 7:
		_lay(KitchenSet.parts("tiles")["piece_%d" % (rng.randi() % 12)][0], UNITS * Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.1, 0.1)),
			Vector3([0.2, 0.45, 0.75, 0.95, 2.3, 2.55, 2.8][i], TOP + 0.006, rng.randf_range(0.08, 0.3))), &"ks_tiles")
	for i in 110:
		var id := "slab_%d" % (rng.randi() % 10)
		var p := Vector3(rng.randf_range(9.6, 13.0), 0.006 + i * 0.0001, rng.randf_range(8.7, 13.7))
		if rng.randf() < 0.55:
			p = UNITS * Vector3(rng.randf_range(0.3, 5.4), p.y, rng.randf_range(0.7, 1.7))
		var lie := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.09, 0.09))
		if i >= 46:
			lie = lie.scaled_local(Vector3(0.45, 0.8, 0.45) * rng.randf_range(0.4, 1.0))
		_lay(KitchenSet.parts("ceiling")[id][0], Transform3D(lie, p), &"ks_ceiling")
	for s: Array in [[Vector3(12.05, 0.02, 9.0), 1.25, 1.2, 0.045], [Vector3(12.25, 0.045, 9.15), 0.5, 0.8, 0.035], [Vector3(11.7, 0.018, 9.35), 2.2, 0.55, 0.05], [Vector3(12.3, 0.02, 12.4), 0.3, 0.7, 0.06], [Vector3(11.6, 0.018, 12.9), 1.9, 0.9, 0.05]]:
		b._trim_at(Transform3D(Basis(Vector3.UP, s[1]) * Basis(Vector3.BACK, rng.randf_range(-0.03, 0.03)), s[0]), Vector3(s[2], 0.018, s[3]), &"kit_inside")
	# A door from somewhere else, leaned here out of the way, and a plank beside it.
	var lean := Transform3D(Basis(Vector3.UP, PI - 0.12) * Basis(Vector3.RIGHT, -0.17), Vector3(12.93, 0.0, 13.55))
	for part: Array in [[Vector3(0.62, 1.05, 0.02), Vector3(0, 0.525, 0.0)], [Vector3(0.085, 1.05, 0.034), Vector3(-0.268, 0.525, 0.0)], [Vector3(0.085, 1.05, 0.034), Vector3(0.268, 0.525, 0.0)],
			[Vector3(0.46, 0.10, 0.034), Vector3(0, 0.05, 0.0)], [Vector3(0.46, 0.09, 0.034), Vector3(0, 1.005, 0.0)], [Vector3(0.46, 0.075, 0.034), Vector3(0, 0.55, 0.0)]]:
		b._trim_at(lean * Transform3D(Basis.IDENTITY, part[1]), part[0], &"kit_door")
	b._trim_at(Transform3D(Basis(Vector3.BACK, 0.16) * Basis(Vector3.RIGHT, 0.2), Vector3(12.38, 0.42, 13.72)), Vector3(0.14, 0.88, 0.03), &"kit_inside")


## Leaves that came in years ago: brown, thin, banked against `wall` if there is one.
static func _leaves(b: Building, rect: Rect2, count: int, height: float = 0.0, wall: Vector3 = Vector3.ZERO, y: float = 0.0) -> void:
	var rng := b._rng
	for i in count:
		var f := Vector2(rng.randf(), rng.randf())
		if absf(wall.x) > 0.5:
			f.x = pow(f.x, 0.55) if wall.x > 0.0 else 1.0 - pow(f.x, 0.55)
		elif absf(wall.z) > 0.5:
			f.y = pow(f.y, 0.55) if wall.z > 0.0 else 1.0 - pow(f.y, 0.55)
		var near := (f.x if wall.x > 0.0 else 1.0 - f.x) if absf(wall.x) > 0.5 else (f.y if wall.z > 0.0 else 1.0 - f.y)
		var s := rng.randf_range(0.045, 0.10)
		var turn := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + rng.randf_range(-0.45, 0.45))
		var age := rng.randf()
		var tone := Color(0.115, 0.078, 0.042).lerp(Color(0.042, 0.031, 0.021), age) * rng.randf_range(0.8, 1.15)
		tone.a = 1.0
		b._push_leaf(turn.scaled_local(Vector3(s, s, 1.0)), Vector3(rect.position.x + f.x * rect.size.x, y + 0.006 + rng.randf() * maxf(height * near * near, 0.01), rect.position.y + f.y * rect.size.y), tone, b._cell(Building.DEAD_CELLS))


## Everything alive came in by the window and by the hole over the far corner.
static func _growth(b: Building) -> void:
	var rng := b._rng
	for w: float in [11.35, 14.35]:
		b._trim(Vector3(w - 0.88, 1.145, 13.77), Vector3(w + 0.88, 1.172, BACK_WALL), &"kit_top")
		for i in 9:           # soil and moss along the sill
			var s := rng.randf_range(0.05, 0.12)
			_batch_lump(b, Vector3(w + rng.randf_range(-0.76, 0.76), 1.176, rng.randf_range(13.8, 13.87)), Vector3(s, s * 0.22, 0.045), &"kit_moss")
		_leaves(b, Rect2(w - 0.82, 13.78, 1.64, 0.1), 16, 0.0, Vector3.ZERO, 1.18)
	KitchenIvy.build(b)
	_leaves(b, Rect2(12.0, 10.9, 0.75, 1.3), 90, 0.09, Vector3(1, 0, 0))
	_leaves(b, Rect2(9.4, 13.1, 3.9, 0.75), 150, 0.1, Vector3(0, 0, 1))
	_leaves(b, Rect2(12.05, 8.3, 0.7, 2.6), 60, 0.05, Vector3(1, 0, 0))
	_leaves(b, Rect2(9.6, 9.4, 3.2, 3.8), 34)
	_leaves(b, Rect2(13.9, 12.6, 1.8, 1.1), 20)
	b._scatter("shrub_sorrel_01", Building.SORRELS, Rect2(10.8, 13.2, 2.2, 0.5), 0.0, 5, 1.0, 1.6)


## The windows' frames are the corridor's green; in here they were cream, and are mostly bare.
static func strip_frames(b: Building) -> void:
	var green := [&"kitchen", &"door", 1]
	var bare := [&"kitchen", &"kit_door", 1]
	if b._trims.has(green):
		if not b._trims.has(bare):
			b._trims[bare] = []
		(b._trims[bare] as Array).append_array(b._trims[green])
		b._trims.erase(green)
