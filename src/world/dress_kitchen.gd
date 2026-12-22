class_name DressKitchen
extends RefCounted
## The staff kitchen and the locked storeroom behind it.
##
## Somebody left in the middle of a meal and nobody came back. Everything that
## has gone wrong since has a cause: the boards over the windows leak, so moss,
## ivy and rot stay on the window wall; the rest of the room only gathers dust.
##
## The furniture is our own (tools/models/build_kitchenware.py and
## build_fridge.py). Each set shares one atlas, so a room of it is one draw call.

const OWN := "res://assets/models/own/"
const BACK_WALL := 13.9        # the window wall's face
const TOP := 0.92              # worktop
const WINDOWS := [11.35, 14.35]
const SINK := Vector3(13.0, TOP, 13.57)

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
	for entry: Array in [[&"kit_units", "kitchenware/units", Color(0.8, 0.79, 0.73)], [&"kit_furniture", "kitchenware/furniture", Color(0.82, 0.8, 0.74)],
			[&"kit_ware", "kitchenware/ware", Color(0.74, 0.72, 0.65)], [&"kit_fridge_body", "fridge/fridge_body", Color(0.65, 0.64, 0.58)],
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
	Mats._cache[&"kit_dust"] = Mats._prop("grey_plaster_02", {"tint": Color(0.6, 0.53, 0.42), "tex_size": 0.7, "grime": 0.9, "normal_strength": 0.4, "roughness_scale": 1.3})
	Mats._cache[&"kit_moss"] = Mats._organic("bark_brown_02", {"tint": Color(0.26, 0.26, 0.15), "tex_size": 0.22, "moss_amount": 1.0, "moss_tint": Color(0.42, 0.5, 0.25), "roughness": 1.0})


static func _at(x: float, y: float, z: float, yaw: float = 0.0, scale: float = 1.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * scale), Vector3(x, y, z))


static func _ware(b: Building, id: String, xf: Transform3D) -> void:
	b._batch(piece("kitchenware/ware", id), xf, &"kit_ware")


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


## The drawer keeps its box and its feel; only its face changes.
static func drawer_front(d: Draggable) -> void:
	_materials()
	for c in d.get_children():
		if c is MeshInstance3D and (c as Node3D).position.z > -0.001:
			(c as MeshInstance3D).visible = false      # the plain front and its knob
	var face := _show(piece("kitchenware/units", "drawer"), &"kit_units")
	face.position = Vector3(-0.425, 0.0, -0.002)
	d.add_child(face)


# ---------------------------------------------------------------- kitchen

static func dress(b: Building) -> void:
	# A private run of luck, so nothing here reshuffles the rooms after it.
	var kept := b._rng.state
	b._rng.seed = 1963
	_materials()
	_counter(b)
	_splashback(b)
	_meal(b)
	_dry_side(b)
	_growth(b)
	b._rng.state = kept


## Base units along the window wall. Doors are 0.56 m; a door's origin is on
## its hinge, and turned to face the room its width runs towards -X.
static func _counter(b: Building) -> void:
	_solid(b, Vector3(9.6, 0.0, 13.3), Vector3(10.95, 0.86, 13.9))
	_solid(b, Vector3(11.85, 0.0, 13.3), Vector3(14.0, 0.86, 13.9))
	_solid(b, Vector3(10.95, 0.0, 13.3), Vector3(11.85, 0.5, 13.9))
	_solid(b, Vector3(9.6, 0.86, 13.25), Vector3(14.0, TOP, 13.9))
	# Worktop, in strips round the hole for the sink.
	for s: Array in [[9.6, SINK.x - 0.28, 13.25, 13.9], [SINK.x + 0.28, 14.02, 13.25, 13.9], [SINK.x - 0.28, SINK.x + 0.28, 13.25, 13.36], [SINK.x - 0.28, SINK.x + 0.28, 13.78, 13.9]]:
		b._trim(Vector3(s[0], 0.875, s[2]), Vector3(s[1], TOP, s[3]), &"kit_top")
	# Carcass: hollow, so an open door shows an inside.
	for x: float in [9.6, 10.93, 11.85, 12.485, 13.115, 13.98]:
		b._trim(Vector3(x, 0.08, 13.32), Vector3(x + 0.02, 0.875, 13.9), &"kit_inside" if x > 9.7 and x < 13.9 else &"kit_paint")
	b._trim(Vector3(9.6, 0.08, 13.32), Vector3(14.0, 0.1, 13.9), &"kit_inside")
	b._trim(Vector3(9.6, 0.1, 13.88), Vector3(14.0, 0.86, 13.9), &"kit_inside")
	b._trim(Vector3(9.62, 0.44, 13.45), Vector3(10.94, 0.458, 13.88), &"kit_inside")
	b._trim(Vector3(13.13, 0.44, 13.45), Vector3(13.98, 0.458, 13.88), &"kit_inside")
	b._trim_at(Transform3D(Basis(Vector3.BACK, 0.16), Vector3(12.17, 0.39, 13.66)), Vector3(0.62, 0.018, 0.42), &"kit_inside")   # a shelf that dropped
	b._trim(Vector3(9.64, 0.0, 13.37), Vector3(13.96, 0.08, 13.39), &"black")
	# Face frame.
	for s: Vector2 in [Vector2(9.6, 9.655), Vector2(10.22, 10.3), Vector2(10.865, 10.97), Vector2(11.835, 11.895), Vector2(12.46, 12.525), Vector2(13.09, 13.155), Vector2(13.72, 14.0)]:
		b._trim(Vector3(s.x, 0.08, 13.3), Vector3(s.y, 0.875, 13.32), &"kit_paint")
	b._trim(Vector3(9.6, 0.8, 13.301), Vector3(10.95, 0.875, 13.321), &"kit_paint")
	b._trim(Vector3(11.85, 0.8, 13.301), Vector3(14.0, 0.875, 13.321), &"kit_paint")
	b._trim(Vector3(10.95, 0.83, 13.301), Vector3(11.85, 0.875, 13.321), &"kit_paint")
	b._trim(Vector3(9.6, 0.08, 13.301), Vector3(14.0, 0.108, 13.321), &"kit_paint")
	b._trim(Vector3(10.95, 0.488, 13.301), Vector3(11.85, 0.515, 13.321), &"kit_paint")
	var faces := Basis(Vector3.UP, PI)
	_unit(b, "door_a", Transform3D(faces, Vector3(10.22, 0.113, 13.3)))
	# Its top hinge tore out: it hangs from the lower one and drags on the floor.
	var pin := Vector3(10.86, 0.24, 13.296)
	_unit(b, "door_c", Transform3D(Basis(Vector3.UP, PI - 0.62) * Basis(Vector3.BACK, -0.24), pin) * _at(0.0, -0.13, 0.0))
	_unit(b, "door_b", Transform3D(faces, Vector3(13.09, 0.113, 13.3)))
	_unit(b, "door_a", Transform3D(Basis(Vector3.UP, PI - 0.42), Vector3(13.72, 0.113, 13.3)))     # left ajar
	# The one that came off altogether, propped where it was put to be mended.
	_unit(b, "door_b", Transform3D(Basis(Vector3.UP, PI + 0.12) * Basis(Vector3.RIGHT, -0.2), Vector3(14.66, 0.0, 13.72)))
	for x: float in [11.835, 11.4]:       # the small pair under the drawer
		_unit(b, "door_c", Transform3D(faces.scaled_local(Vector3(0.765, 0.54, 1.0)), Vector3(x, 0.112, 13.3)))
	# What is still in the open cupboards.
	_ware(b, "carton_low", _at(12.2, 0.1, 13.66, 0.1, 0.9))
	_ware(b, "tin_tea", _at(13.5, 0.458, 13.62, PI + 0.4))
	_ware(b, "jar_dark", _at(13.33, 0.458, 13.7, 2.0))
	_ware(b, "plates", _at(13.42, 0.1, 13.62))
	_ware(b, "jar_green", _at(10.66, 0.458, 13.6))
	_ware(b, "bowl", _at(10.5, 0.1, 13.58, 0.7))
	# Sink, wall tap, and the washing-up that was left to dry.
	var sink := _show(piece("kitchenware/units", "sink"), &"kit_units")
	sink.transform = Transform3D(faces, SINK)
	sink.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF    # one skin thick: its own shadow stripes it
	b._put(sink)
	_unit(b, "tap", Transform3D(faces, Vector3(SINK.x, 1.085, BACK_WALL - 0.014)))
	_unit(b, "rack", Transform3D(faces, Vector3(12.33, TOP + 0.004, 13.57)))
	for i in 3:
		_ware(b, "plate", Transform3D(Basis(Vector3.BACK, PI * 0.5 - 0.16 + i * 0.05), Vector3(12.29 + i * 0.068, TOP + 0.128, 13.57 - i * 0.012)))
	_ware(b, "bowl", Transform3D(Basis(Vector3.RIGHT, PI), Vector3(12.21, TOP + 0.09, 13.52)))
	_ware(b, "shard", _at(12.94, TOP - 0.16, 13.6, 1.0))
	_ware(b, "bowl", _at(13.07, TOP - 0.165, 13.53, 0.2))
	# The rest of the worktop.
	_ware(b, "tin_tea", _at(9.78, TOP, 13.72, PI + 0.3))
	_ware(b, "jar_amber", _at(9.95, TOP, 13.76, 0.2))
	_ware(b, "jar_dark", _at(10.34, TOP, 13.77, 1.2))


## White tiles, each its own, where they have held. Under the windows the wet
## has turned them green and lifted some off.
static func _splashback(b: Building) -> void:
	var rng := b._rng
	b._trim(Vector3(9.6, TOP, BACK_WALL - 0.004), Vector3(14.0, 1.25, BACK_WALL + 0.01), &"kit_grout")
	b._trim(Vector3(12.19, 1.2, BACK_WALL - 0.004), Vector3(13.51, 1.47, BACK_WALL + 0.01), &"kit_grout")
	var pitch := 0.11
	for row in 5:
		var y := TOP + 0.002 + row * pitch
		for i in 40:
			var x := 9.602 + i * pitch
			var wet := 0.0
			for w: float in WINDOWS:
				wet = maxf(wet, 1.0 - smoothstep(0.55, 0.95, absf(x + 0.055 - w)))
			if (row > 1 and wet > 0.35) or (row > 2 and (x < 12.18 or x > 13.42)):
				continue
			if rng.randf() < 0.04 + wet * 0.13 + (0.1 if row > 3 else 0.0):
				if rng.randf() < 0.3:      # it is lying where it fell
					b._trim_at(Transform3D(Basis(Vector3.UP, rng.randf() * TAU), Vector3(x, TOP + 0.005, 13.78 - rng.randf() * 0.2)), Vector3(0.106, 0.008, 0.106), &"kit_tile")
				continue
			# The wet comes down in a few places, and spreads as it goes.
			var seep := wet * (0.42 + 0.34 * sin(x * 5.3 + 0.7) + 0.24 * sin(x * 13.1)) + (0.06 if row == 0 else 0.0) + rng.randf_range(-0.06, 0.06)
			var tilt := Basis(Vector3.BACK, rng.randf_range(-0.012, 0.012)) * Basis(Vector3.RIGHT, rng.randf_range(-0.012, 0.012))
			b._trim_at(Transform3D(tilt, Vector3(x + 0.054, y + 0.054, BACK_WALL - 0.008)), Vector3(0.106, 0.106, 0.012),
				&"kit_tile_green" if seep > 0.62 else (&"kit_tile_damp" if seep > 0.3 else &"kit_tile"))


## The table as it was left. The south chair was pushed back; the one across
## from it went over.
static func _meal(b: Building) -> void:
	_solid(b, Vector3(11.5, 0.7, 10.7), Vector3(13.0, 0.76, 11.6))
	b._blocker(Vector3(11.5, 0.0, 10.7), Vector3(13.0, 0.7, 11.6))
	b._batch(piece("kitchenware/furniture", "table"), _at(12.25, 0.0, 11.15), &"kit_furniture")
	_ware(b, "plate", _at(12.13, 0.76, 11.4, 0.3))
	_batch_lump(b, Vector3(12.11, 0.772, 11.39), Vector3(0.034, 0.008, 0.026), &"mound")
	_ware(b, "fork", _at(12.27, 0.76, 11.38, 0.12))
	_ware(b, "knife", _at(12.245, 0.7605, 11.47, 1.9))
	_ware(b, "cup", _at(12.38, 0.76, 11.28, 0.6))
	_ware(b, "bowl", _at(12.72, 0.76, 10.98, 0.0))
	_batch_lump(b, Vector3(12.72, 0.79, 10.98), Vector3(0.055, 0.014, 0.055), &"mound")
	_ware(b, "fork", _at(12.56, 0.76, 10.95, 2.7))
	_ware(b, "cup", Transform3D(Basis(Vector3.UP, 0.9) * Basis(Vector3.BACK, PI * 0.5), Vector3(12.86, 0.8, 11.2)))     # knocked over
	_ware(b, "tin_salt", _at(11.86, 0.76, 11.08, 0.5, 0.8))
	chair(b, Vector3(12.05, 0, 12.25), PI + 0.35)
	chair(b, Vector3(13.7, 0, 10.5), 0.9, true)
	chair(b, Vector3(11.05, 0, 10.75), PI * 0.5 + 0.3)
	# The lamp over it, on its flex.
	_unit(b, "pendant", Transform3D(Basis(Vector3.BACK, 0.07), Vector3(12.3, 2.2, 11.12)))
	b._trim_at(Transform3D(Basis(Vector3.BACK, 0.035), Vector3(12.285, 2.6, 11.12)), Vector3(0.009, 0.82, 0.009), &"black")
	b._trim(Vector3(12.22, 2.97, 11.07), Vector3(12.32, 3.0, 11.17), &"kit_paint")


## A tube-steel chair that can be shoved and knocked down like any other.
static func chair(b: Building, pos: Vector3, yaw: float, lying: bool = false) -> Loose:
	var vis := Node3D.new()
	vis.add_child(_show(piece("kitchenware/furniture", "chair"), &"kit_furniture"))
	(vis.get_child(0) as Node3D).position.z = 0.02
	return b._add_loose(vis, Vector3(0.42, 0.86, 0.47), pos, yaw, &"plastic", 4.0, false, false, lying)


## The door wall and the stove corner never got wet: they are only grey.
static func _dry_side(b: Building) -> void:
	var dx := 13.55
	var dz := 8.11
	b._batch(piece("kitchenware/furniture", "dresser"), _at(dx, 0.0, dz), &"kit_furniture")
	_solid(b, Vector3(dx - 0.6, 0.0, 8.1), Vector3(dx + 0.6, 0.9, dz + 0.46))
	_solid(b, Vector3(dx - 0.6, 0.9, 8.1), Vector3(dx + 0.6, 2.0, dz + 0.3))
	for s: Array in [["plates", -0.36, 0.9, 0.2], ["tin_sugar", 0.02, 0.9, 0.17], ["tin_tea", 0.17, 0.9, 0.14], ["candles", -0.1, 0.9, 0.33], ["cup", 0.36, 0.9, 0.24],
			["jar_amber", 0.46, 0.9, 0.13], ["bowl", 0.14, 1.222, 0.15], ["cup", 0.3, 1.222, 0.16], ["cup", 0.42, 1.222, 0.13], ["plates", 0.28, 1.594, 0.14], ["plates", -0.3, 1.594, 0.14]]:
		_ware(b, s[0], _at(dx + float(s[1]), s[2], dz + float(s[3]), b._rng.randf_range(-0.5, 0.5)))
	# Stove: a kettle that boiled dry, and a shelf over it.
	_ware(b, "kettle", _at(9.4, 0.865, 9.6, 0.5))
	b._trim(Vector3(9.1, 1.5, 9.0), Vector3(9.3, 1.525, 10.25), &"kit_paint")
	for z: float in [9.12, 10.12]:
		b._trim(Vector3(9.1, 1.34, z), Vector3(9.125, 1.5, z + 0.025), &"kit_paint")
		b._trim_at(Transform3D(Basis(Vector3.BACK, 0.72), Vector3(9.18, 1.42, z + 0.0125)), Vector3(0.018, 0.21, 0.018), &"kit_paint")
	for s: Array in [["tin_sugar", 9.1], ["tin_salt", 9.25], ["jar_amber", 9.42], ["jar_dark", 9.53], ["jar_green", 9.7], ["cup", 9.95], ["bowl", 10.12]]:
		_ware(b, s[0], _at(9.2, 1.525, s[1], PI * 0.5 + b._rng.randf_range(-0.3, 0.3)))
	# East wall, past the fridge: the calendar somebody was crossing off.
	var out := Basis(Vector3.UP, -PI * 0.5)
	_ware(b, "calendar", Transform3D(out, Vector3(15.896, 1.68, 10.75)))
	_unit(b, "hooks", Transform3D(out, Vector3(15.9, 1.6, 11.65)))
	_ware(b, "towel", Transform3D(out, Vector3(15.875, 1.6, 11.57)))
	# Pipes in the corner, boxed in by nobody.
	for p: Array in [[Vector2(15.8, 13.77), 0.036], [Vector2(15.69, 13.82), 0.024]]:
		var c := CylinderMesh.new()
		c.top_radius = p[1]
		c.bottom_radius = p[1]
		c.height = 3.0
		c.radial_segments = 9
		c.rings = 1
		b._batch(c, Transform3D(Basis.IDENTITY, Vector3((p[0] as Vector2).x, 1.5, (p[0] as Vector2).y)), &"kit_paint")
		for y: float in [0.35, 1.55, 2.7]:
			b._trim(Vector3(p[0].x - p[1] * 1.3, y, p[0].y - p[1] * 1.3), Vector3(p[0].x + p[1] * 1.3, y + 0.03, BACK_WALL), &"metal")


static func _batch_lump(b: Building, pos: Vector3, size: Vector3, mat: StringName) -> void:
	b._batch(b._lump(), Transform3D(Basis(Vector3.UP, b._rng.randf() * TAU).scaled_local(size), pos), mat)


## Only the windows let anything in, so everything alive starts at a sill.
static func _growth(b: Building) -> void:
	var rng := b._rng
	for w: float in WINDOWS:
		b._trim(Vector3(w - 0.88, 1.145, 13.77), Vector3(w + 0.88, 1.172, BACK_WALL), &"kit_top")
		for i in 9:           # soil and moss along the sill
			var s := rng.randf_range(0.05, 0.12)
			_batch_lump(b, Vector3(w + rng.randf_range(-0.76, 0.76), 1.176, rng.randf_range(13.8, 13.87)), Vector3(s, s * 0.22, 0.045), &"kit_moss")
		b._litter(Rect2(w - 0.82, 13.78, 1.64, 0.1), 16, false, 1.18)
		b._ivy(Vector3(w - 0.78, 1.18, 13.852), Vector3(1.56, 0, 0), Vector3(0, 1.2, 0), Vector3.FORWARD, 34, false)
		b._ivy(Vector3(w + 0.62, 1.18, 13.885), Vector3(0.5, 0, 0), Vector3(0, 1.45, 0), Vector3.FORWARD, 12, false)
		b._drape(Vector3(w - 0.75, 2.36, 13.84), Vector3(w + 0.75, 2.36, 13.84), 6, 0.9)
		for i in 5:           # and over the edge, after the light
			b._strand(Vector3(w + rng.randf_range(-0.7, 0.7), 1.18, 13.77), rng.randf_range(0.12, 0.34), false)
		b._plant("weed_plant_02", Building.WEEDS[1], Vector3(w - 0.45, 1.17, 13.83), 0.55)
		b._plant("weed_plant_02", Building.WEEDS[3], Vector3(w + 0.32, 1.17, 13.83), 0.7)
	# What drips off the sill feeds the worktop under it, and the floor beside it.
	for i in 13:
		var s := rng.randf_range(0.05, 0.15)
		_batch_lump(b, Vector3(11.35 + rng.randfn(0.0, 0.34), TOP, rng.randf_range(13.72, 13.87)), Vector3(s, s * 0.16, s * 0.6), &"kit_moss")
	for i in 5:
		var s := rng.randf_range(0.05, 0.12)
		_batch_lump(b, Vector3(rng.randf_range(13.66, 13.97), TOP, rng.randf_range(13.6, 13.87)), Vector3(s, s * 0.2, s * 0.7), &"kit_moss")
	b._litter(Rect2(10.6, 13.45, 1.5, 0.42), 26, false, TOP)
	b._litter(Rect2(13.4, 13.4, 0.6, 0.45), 10, false, TOP)
	b._litter(Rect2(11.55, 10.75, 1.4, 0.8), 12, false, 0.762)
	b._drift(Rect2(14.0, 12.9, 1.7, 0.95), 110, 0.12, Vector3(0, 0, 1))
	b._drift(Rect2(9.7, 12.7, 4.2, 0.6), 60, 0.05, Vector3(0, 0, 1))
	b._litter(Rect2(9.2, 11.6, 6.6, 1.6), 34, false)
	b._scatter("fern_02", Building.FERNS, Rect2(14.15, 13.35, 0.5, 0.4), 0.0, 1, 0.45, 0.6)
	b._scatter("shrub_sorrel_01", Building.SORRELS, Rect2(14.1, 13.1, 1.4, 0.7), 0.0, 4, 1.0, 1.7)


# ---------------------------------------------------------------- storeroom

## Searched in a hurry, once; then locked, and nobody ever came back with the
## key. No window, so no growth: cardboard gone soft, dust, and rows of jars.
static func dress_store(b: Building) -> void:
	var kept := b._rng.state
	b._rng.seed = 1971
	_materials()
	var rng := b._rng
	var levels := [0.137, 0.647, 1.147, 1.657]
	# Dust lies on every board, thickest at the back where nobody ever wiped.
	for y: float in [0.135, 0.645, 1.145, 1.655]:
		for i in 5:
			var x := 10.75 + i * 1.1
			b._trim_at(Transform3D(Basis(Vector3.UP, rng.randf_range(-0.015, 0.015)), Vector3(x, y + 0.002, 0.355)), Vector3(1.0, 0.003, rng.randf_range(0.27, 0.32)), &"kit_dust")
		for i in 4:
			b._trim_at(Transform3D(Basis(Vector3.UP, rng.randf_range(-0.015, 0.015)), Vector3(15.645, y + 0.002, 1.3 + i * 1.1)), Vector3(rng.randf_range(0.27, 0.32), 0.003, 1.0), &"kit_dust")
	# Along the back wall: [piece, x, level, yaw, scale].
	for s: Array in [["carton_shut", 10.52, 2, 0.06, 1.0], ["carton_low", 10.62, 3, -0.1, 1.0], ["carton_open", 11.55, 0, 0.12, 0.92], ["carton_low", 13.05, 0, 0.05, 1.0],
			["carton_shut", 14.72, 0, -0.08, 0.95], ["carton_open", 12.05, 3, -0.05, 0.95], ["carton_shut", 14.35, 3, 0.1, 0.95], ["carton_low", 15.05, 1, 0.14, 0.95],
			["papers", 13.55, 3, 0.2, 1.0], ["papers", 13.52, 3.085, -0.1, 0.95], ["plates", 12.55, 1, 0.0, 1.0], ["plates", 12.8, 1, 0.0, 0.92], ["kettle", 14.2, 1, 2.2, 1.0]]:
		var level: float = s[2]
		var y: float = levels[int(level)] + (0.14 if level > 3.01 else 0.0)
		_ware(b, s[0], _at(s[1], y, 0.38, s[3], s[4]))
	# And up the side wall: [piece, z, level].
	for s: Array in [["carton_shut", 1.2, 1, 0.0], ["carton_open", 1.75, 0, 0.1], ["carton_low", 1.2, 3, -0.1], ["carton_shut", 3.55, 2, 0.12], ["carton_low", 4.45, 0, 0.0],
			["carton_open", 4.5, 3, 0.05], ["papers", 2.95, 1, 0.1], ["carton_shut", 2.6, 0, 0.1]]:
		_ware(b, s[0], _at(15.62, levels[s[2]], s[1], -PI * 0.5 + float(s[3]), 0.95))
	# The treasure: a whole harvest, put up in jars and never opened.
	for i in 13:
		var kind: String = ["jar_amber", "jar_amber", "jar_dark"][i % 3]
		_ware(b, kind, _at(11.4 + (i / 2) * 0.115 + rng.randf_range(-0.008, 0.008), levels[2], 0.3 + (i % 2) * 0.13, rng.randf() * TAU))
	for i in 9:
		if i == 4:
			continue
		_ware(b, "jar_green" if i % 4 else "jar_dark", _at(13.25 + (i / 2) * 0.1, levels[2], 0.31 + (i % 2) * 0.11, rng.randf() * TAU))
	for i in 4:
		_ware(b, ["tin_sugar", "tin_salt", "tin_tea", "tin_sugar"][i], _at(13.95 + i * 0.135, levels[2], 0.4 + 0.02 * (i % 2), rng.randf_range(-0.4, 0.4)))
	for i in 7:
		_ware(b, ["jar_amber", "jar_green"][i % 2], _at(15.58 + (i % 2) * 0.1, levels[2], 1.0 + i * 0.1, rng.randf() * TAU))
	for i in 5:
		_ware(b, "jar_dark", _at(12.95 + i * 0.11 + 0.02 * (i % 2), levels[1], 0.33 + 0.05 * (i % 2), rng.randf() * TAU))
	# One shelf was swept clear with an arm.
	for s: Array in [["jar_dark", Vector3(12.0, levels[1] + 0.046, 0.42), 0.6], ["jar_green", Vector3(12.25, levels[1] + 0.038, 0.33), 2.1], ["jar_amber", Vector3(14.05, 0.046, 1.2), 1.1],
			["jar_dark", Vector3(13.72, 0.046, 0.98), 2.6], ["cup", Vector3(14.35, 0.04, 0.95), 0.4]]:
		_ware(b, s[0], Transform3D(Basis(Vector3.UP, s[2]) * Basis(Vector3.BACK, PI * 0.5) * Basis(Vector3.UP, rng.randf() * TAU), s[1]))
	_ware(b, "shard", _at(13.95, 0.003, 0.95, 0.7))
	_ware(b, "shard", _at(14.12, 0.003, 1.02, 3.1))
	_ware(b, "carton_open", Transform3D(Basis(Vector3.UP, 0.7) * Basis(Vector3.RIGHT, PI * 0.5), Vector3(14.75, 0.17, 1.55)))
	b._shards(Rect2(13.6, 0.8, 0.9, 0.55), 26)
	# Dust sheets: over a stack on the floor, and over whatever is on that shelf.
	_ware(b, "sheet_stack", _at(10.72, 0.0, 2.55, 0.3))
	b._trim(Vector3(10.46, 0.0, 2.34), Vector3(10.98, 0.48, 2.74), &"kit_inside")
	_solid(b, Vector3(10.4, 0.0, 2.3), Vector3(11.05, 0.74, 2.8))
	_ware(b, "sheet_shelf", _at(15.58, levels[3] + 0.004, 2.75, -PI * 0.5))
	# Newspapers against the wall, and what fell off the pile.
	for i in 4:
		_ware(b, "papers", _at(10.32 + rng.randf_range(-0.02, 0.02), i * 0.137, 1.35 + rng.randf_range(-0.02, 0.02), PI * 0.5 + rng.randf_range(-0.12, 0.12)))
	_ware(b, "papers", Transform3D(Basis(Vector3.UP, 0.8) * Basis(Vector3.BACK, 0.14), Vector3(10.72, 0.02, 1.62)))
	for i in 11:
		var p := Vector3(rng.randf_range(10.9, 14.6), 0.004 + i * 0.0004, rng.randf_range(0.9, 3.4))
		b._trim_at(Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.03, 0.03)), p), Vector3(0.21, 0.001, 0.29), &"kit_paper")
	_ware(b, "candles", _at(10.62, 0.72, 4.7, 0.4))
	b._rng.state = kept
