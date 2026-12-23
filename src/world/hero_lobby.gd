class_name HeroLobby
extends RefCounted
## The lobby's own bones, sculpted (tools/models/lobby_*.py): plaster and paint two
## storeys high, the ceiling rotted back from the skylight, terrazzo slabs, the
## birch that is lifting them, and the ivy that came in the same way.
##
## The building's flat boxes stay behind all of it for collisions, sound and the
## baked light. The flat floor also stays drawn, two centimetres down: it shows in
## the joints, and it is the water where the slabs have sunk under it.

const DIR := "res://assets/models/own/lobby/"
const BIRCH := Vector3(5.3, 0.0, 11.0)
const NEAR := 3.2           # folded ivy leaves up to here, from the middle of a clump
const FOLDED := 0.30        # the share of them worth folding
const FAR := 0.52           # the share drawn at all from further off
const SHADE := 0.12         # and the share that throws the shadow
const STEMS := 2.6          # knots and forks in the stems up to here, from the middle of a piece
const PATCH := 3.0          # litter goes in squares of this, so that only the one you stand in is drawn in full

static var _mound: Image = null


static func build(b: Building) -> void:
	_shell(b)
	_floor(b)
	_birch(b)
	_ivy(b)
	_fall(b)
	if not b.for_baking:
		b.add_child(PortalCull.new(b))


static func _parts(file: String) -> Dictionary:
	var scene := load(DIR + file + ".glb") as PackedScene
	if scene == null:
		push_warning("Missing lobby model: " + file)
		return {}
	var root := scene.instantiate()
	var found: Array = []
	Props._collect(root, Transform3D.IDENTITY, found)
	root.free()
	var out := {}
	for p: Dictionary in found:
		out[p.name] = p
	return out


static func _stand(b: Building, part: Dictionary, mat: Material, shadow: bool = false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = "Lobby_" + String(part.name)
	mi.mesh = part.mesh
	mi.transform = part.xform
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(mi)
	return mi


# ---------------------------------------------------------------- walls, ceiling, floor

static func _shell(b: Building) -> void:
	var low := KitchenSet.material("walls").duplicate() as ShaderMaterial      # the kitchen's recipe, its scans and its cracks
	low.set_shader_parameter(&"room_top", Building.TOP)
	low.set_shader_parameter(&"pools", _pools())
	for file: String in ["plaster", "shell_walls", "shell_ceiling"]:       # "shell_walls": what hangs off them, and the skirting
		var parts := _parts(file)
		for id: String in parts:
			_stand(b, parts[id], HeroWalls.of("lobby") if file == "plaster" else low).lod_bias = 0.2 if id in ["rim", "skirting", "tongues"] else 0.28      # the boxes behind throw the shadows


## How far the stone round the two puddles is dark with them.
static func _pools() -> PackedVector4Array:
	return PackedVector4Array([Vector4(DressLobby.POOL.x, DressLobby.POOL.y, 1.25, 1.1), Vector4(4.35, 12.2, 1.05, 0.65)])


static func _floor(b: Building) -> void:
	var parts := _parts("floor")
	var slab := ShaderMaterial.new()
	slab.shader = KitchenSet.SHADER
	slab.set_shader_parameter(&"albedo_tex", load(DIR + "floor_diff.jpg"))
	slab.set_shader_parameter(&"normal_tex", load(DIR + "floor_nor_gl.jpg"))
	slab.set_shader_parameter(&"arm_tex", load(DIR + "floor_arm.jpg"))
	slab.set_shader_parameter(&"detail_albedo", Mats.tex("grey_plaster_02", "diff"))
	slab.set_shader_parameter(&"detail_normal", Mats.tex("grey_plaster_02", "nor_gl"))
	slab.set_shader_parameter(&"tint", Color(0.78, 0.76, 0.70).linear_to_srgb())      # washed, never cleaned: dull even in the light
	slab.set_shader_parameter(&"detail_size", 0.33)
	slab.set_shader_parameter(&"detail_mean", 0.25)
	slab.set_shader_parameter(&"detail_colour", 0.3)
	slab.set_shader_parameter(&"detail_bump", 0.45)
	var soil := Mats._organic("mud_forest", {"tint": Color(0.52, 0.49, 0.44), "dull": 0.55, "tex_size": 0.7, "moss_amount": 0.24, "moss_tint": Color(0.17, 0.18, 0.12), "roughness": 0.95, "normal_strength": 1.5})
	var silt := Mats._organic("mud_forest", {"tint": Color(0.76, 0.74, 0.69), "dull": 0.80, "tex_size": 1.1, "moss_amount": 0.0, "roughness": 0.36, "normal_strength": 0.8})
	for id: String in parts:
		_stand(b, parts[id], soil if id == "soil" else silt if id == "silt" else slab).lod_bias = 0.26
	slab.set_shader_parameter(&"pools", _pools())
	# The flat floor is the bottom of the water. It lies in the shadow of its own slabs, and so would its baked light:
	# it reads the air above it instead.
	var under := b.floors[&"lobby"] as ShaderMaterial
	under.set_shader_parameter(&"tint", Color(0.74, 0.71, 0.62))
	under.set_shader_parameter(&"moss_amount", 0.0)       # it grows on the slabs now
	under.set_shader_parameter(&"by_air", true)


# ---------------------------------------------------------------- what grows

static func _birch(b: Building) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = BIRCH + Vector3(0.04, 2.2, 0.0)
	var cs := CollisionShape3D.new()
	var shape := CylinderShape3D.new()
	shape.radius = 0.1
	shape.height = 4.4
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b.add_child(body)
	var parts := _parts("birch")
	if parts.is_empty():
		return
	var bark := Mats._shader_mat(load("res://src/shaders/lobby_bark.gdshader"), {"white_tex": load("res://assets/textures/street/birch_diff.jpg"), "white_normal": load("res://assets/textures/street/birch_nor_gl.jpg"),
		"brown_tex": Mats.tex("bark_brown_02", "diff"), "brown_normal": Mats.tex("bark_brown_02", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")})
	for id: String in ["trunk", "crown", "roots"]:
		_stand(b, parts[id], bark, id == "trunk").lod_bias = 0.36
	if b.for_baking:        # leaves move, so the baked light must not know them
		return
	var leaf := ShaderMaterial.new()
	leaf.shader = load("res://src/shaders/lobby_leaf.gdshader")
	leaf.set_shader_parameter(&"leaf_tex", load(DIR + "leaf_birch.png"))
	Mats._plants.append([leaf, 0.02])
	var blades := _stand(b, parts["leaves"], leaf)
	blades.layers = Building.PLANT_LAYER
	blades.lod_bias = 0.6
	_undergrowth(b)


## The mound round its foot: where the light and the wet are, and so everything
## that grows on this floor. Moss first, on soil and broken slab alike, thinning
## outwards along the joints; ferns where the soil is deep, on the lee of the
## trunk; seedlings and grass in what is left. Every plant stands on what
## tools/models/lobby_floor.py says is under it.
static func _undergrowth(b: Building) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 61
	var beds := {}
	var plant := func(kind: String, x: float, z: float, size: float, lean: float, sink: float) -> void:
		var at := Vector3(x, 0.0, z)
		var up := _slope(at).lerp(Vector3.UP, 1.0 - lean).normalized()
		at.y = _high(at) - sink * size
		if not beds.has(kind):
			beds[kind] = []
		(beds[kind] as Array).append(Transform3D((Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, rng.randf() * TAU)).scaled(Vector3.ONE * size), at))
	# Ferns: [x, z] from the trunk, size. Big ones either side, as light and drip allow; small ones between.
	for f: Array in [["a", -0.52, 0.26, 1.55], ["a", 0.40, 0.42, 1.35], ["c", -0.34, -0.42, 1.6], ["a", -0.86, -0.12, 1.2], ["c", 0.06, 0.66, 1.4], ["c", 0.46, -0.36, 1.35], ["b", -0.70, 0.62, 1.5], ["b", 0.74, 0.16, 1.4], ["b", -0.14, 0.34, 1.3], ["b", -1.10, 0.30, 1.2], ["b", 0.30, 0.95, 1.3], ["c", -0.20, -0.78, 1.1]]:
		plant.call("fern_" + String(f[0]), BIRCH.x + float(f[1]), BIRCH.z + float(f[2]), f[3], 0.7, 0.01)
	for row: Array in [["moss_c", 9, 0.25, 1.15, 1.35], ["moss_a", 22, 0.15, 1.35, 1.25], ["moss_b", 10, 0.85, 1.55, 1.1], ["moss_e", 16, 0.7, 1.75, 1.3], ["grass_c", 4, 0.3, 0.9, 0.72], ["grass_a", 9, 0.35, 1.35, 1.1], ["grass_b", 5, 0.3, 1.2, 0.95], ["ivy_a", 9, 0.4, 1.4, 1.05], ["ivy_c", 12, 0.5, 1.6, 1.2], ["mushroom_a", 3, 0.2, 0.55, 1.0]]:
		for i in int(row[1]):
			var a := i * 2.4 + rng.randf_range(-0.5, 0.5) + String(row[0]).length()
			var r := lerpf(row[2], row[3], sqrt((i + rng.randf()) / float(row[1])))
			var x := BIRCH.x + cos(a) * r * 1.1
			var z := BIRCH.z + sin(a) * r
			if (x > 5.68 and z < 10.24) or _wet(Vector3(x, 0.0, z)):      # the counter; the water
				continue
			plant.call(row[0], x, z, float(row[4]) * rng.randf_range(0.75, 1.25), 1.0, 0.006)
	for kind: String in beds:
		var shape := Greens.mesh(kind)
		if shape == null:
			continue
		var spots: Array = beds[kind]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = shape
		mm.instance_count = spots.size()
		for i in spots.size():
			mm.set_instance_transform(i, spots[i])
			mm.set_instance_custom_data(i, Color(rng.randf_range(1.35, 1.8), 0.10 * rng.randf() ** 2.0, rng.randf() * TAU, rng.randf()))
		var bed := MultiMeshInstance3D.new()
		bed.multimesh = mm
		bed.material_override = Greens.material()
		bed.layers = Building.PLANT_LAYER
		bed.lod_bias = 0.5
		bed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if kind == "fern_a" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b._put(bed)
		if kind == "fern_a" and Edition.light() and Greens._parts.get("fern_a_1") != null:
			# In the light edition the middle version of the fern throws the shadow of the full one.
			bed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var shade := MultiMeshInstance3D.new()
			shade.name = "fern_shade"
			shade.multimesh = mm.duplicate()
			shade.multimesh.mesh = Greens._parts["fern_a_1"]
			shade.material_override = bed.material_override
			shade.layers = bed.layers
			shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			b._put(shade)


## How high the mound stands at `at` (mound.png: 3.6 m from x 3.5, z 9.2; white is 48 cm).
static func _high(at: Vector3) -> float:
	return maxf(_map(at), 0.012)


## Water, not floor.
static func _wet(at: Vector3) -> bool:
	return _map(at) < 0.0045


static func _map(at: Vector3) -> float:
	if _mound == null:
		_mound = (load(DIR + "mound.png") as Texture2D).get_image()
		if _mound.is_compressed():
			_mound.decompress()
	var n := _mound.get_width()
	var i := int((at.x - 3.5) / 3.6 * n)
	var j := int((at.z - 9.2) / 3.6 * n)
	if i < 0 or j < 0 or i >= n or j >= n:
		return 0.012
	return _mound.get_pixel(i, j).r * 0.48


static func _slope(at: Vector3) -> Vector3:
	var e := 0.06
	return Vector3(_high(at - Vector3(e, 0, 0)) - _high(at + Vector3(e, 0, 0)), 2.0 * e, _high(at - Vector3(0, 0, e)) - _high(at + Vector3(0, 0, e))).normalized()


## The corridor's ivy (HeroIvy), grown for this room by tools/models/lobby_ivy.py.
static func _ivy(b: Building) -> void:
	if b.for_baking:
		return
	var plant := load(DIR + "ivy.tres") as HeroIvy
	if plant == null:
		push_warning("Missing the lobby's ivy: run tools/models/lobby_ivy.py")
		return
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	var stem := ShaderMaterial.new()
	stem.shader = HeroIvy.STEM
	stem.set_shader_parameter(&"bark_tex", Mats.tex("bark_brown_02", "diff"))
	stem.set_shader_parameter(&"bark_normal", Mats.tex("bark_brown_02", "nor_gl"))
	for m: ShaderMaterial in [blade, stem]:
		m.set_shader_parameter(&"sway", HeroIvy.SWAY)
		Mats._plants.append([m, HeroIvy.SWAY])
	var near := HeroIvy._near_mesh(table)
	var far := HeroIvy._far_mesh(table)
	var few := 0.4 if Edition.light() else 1.0      # of the folded leaves, so many from a few steps off
	for c in plant.chunks.size() / 4:
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		for side in 2:
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count == 0:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			var room := _reach(floats)
			if count < HeroIvy.FEW:
				HeroIvy._show(b, far, floats, blade, at, room, 0.0, 0.0).remove_from_group(HeroIvy.GROUP)
				continue
			var shade := HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, SHADE), blade, at, room, 0.0, 0.0)
			shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			for mmi: MultiMeshInstance3D in [shade, HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, FOLDED * few), blade, at, room, 0.0, NEAR),
					HeroIvy._show(b, near, HeroIvy._part(floats, FOLDED * few, FOLDED), blade, at, room, 0.0, HeroIvy.MIDDLE), HeroIvy._show(b, far, HeroIvy._part(floats, FOLDED * few, FOLDED), blade, at, room, HeroIvy.MIDDLE, NEAR),
					HeroIvy._show(b, far, HeroIvy._part(floats, FOLDED, 1.0), blade, at, room, 0.0, NEAR), HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, FAR), blade, at, room, NEAR, 0.0)]:
				if mmi != null:
					mmi.remove_from_group(HeroIvy.GROUP)      # the corridor counts its own
	var stems := _parts("ivy")
	for id: String in stems:          # stems_near_2
		var mi := _stand(b, stems[id], stem)
		mi.layers = Building.PLANT_LAYER
		mi.custom_aabb = mi.mesh.get_aabb().grow(0.12)
		if id.contains("_near_"):
			HeroIvy.lighter(mi)
			mi.visibility_range_end = STEMS
		else:
			mi.visibility_range_begin = STEMS
			mi.lod_bias = 0.25


## The space a share of leaves takes up, and a little to swing in.
static func _reach(floats: PackedFloat32Array) -> AABB:
	var box := AABB(Vector3(floats[3], floats[7], floats[11]), Vector3.ZERO)
	for i in range(0, floats.size(), HeroIvy.FLOATS):
		box = box.expand(Vector3(floats[i + 3], floats[i + 7], floats[i + 11]))
	return box.grow(0.16)


# ---------------------------------------------------------------- what has come down

## Leaves, crumbs and glass, drawn with the corridor's own (HeroFloor). They lie
## where air and water left them: banked under the chairs by the draught from the
## front door, thick round the tree, thin where people and rain have passed.
static func _fall(b: Building) -> void:
	if b.for_baking:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 1975
	var leaf := ShaderMaterial.new()
	leaf.shader = HeroFloor.LITTER
	leaf.set_shader_parameter("albedo_tex", load(HeroFloor.TEX % "leaves_diff"))
	leaf.set_shader_parameter("normal_tex", load(HeroFloor.TEX % "leaves_nor"))
	var spots: Array = []         # [position, normal, how wet, how buried]
	# Banks: from x, z to x, z along the foot of a wall; into the room; reach, height, how many.
	for bank: Array in [[0.12, 8.3, 0.12, 12.2, 1, 0, 0.62, 0.085, 760], [0.12, 12.2, 0.12, 13.8, 1, 0, 0.3, 0.04, 110], [0.2, 8.12, 3.2, 8.12, 0, 1, 0.34, 0.045, 190],
			[0.3, 13.88, 3.6, 13.88, 0, -1, 0.4, 0.05, 200], [5.3, 13.88, 8.6, 13.88, 0, -1, 0.36, 0.05, 170], [5.85, 10.13, 8.6, 10.13, 0, 1, 0.26, 0.035, 150], [8.88, 10.3, 8.88, 13.6, -1, 0, 0.34, 0.05, 170], [4.9, 8.14, 6.4, 8.14, 0, 1, 0.3, 0.04, 110]]:
		for i in int(bank[8]):
			var along := rng.randf()
			var off := absf(rng.randfn(0.0, 0.42)) * float(bank[6])
			var clump := 0.55 + 0.45 * sin(along * 23.0 + float(bank[0]) * 5.0) * sin(along * 9.0 + 1.0)
			if rng.randf() > clump + 0.25:
				continue
			var high: float = float(bank[7]) * exp(-off / (float(bank[6]) * 0.55)) * clump
			var deep := rng.randf()
			var p := Vector3(lerpf(bank[0], bank[2], along) + float(bank[4]) * (off + 0.03), 0.018 + high * deep, lerpf(bank[1], bank[3], along) + float(bank[5]) * (off + 0.03))
			var tilt := Vector3(float(bank[4]) * high * 3.0 + rng.randfn(0.0, 0.28), 1.0, float(bank[5]) * high * 3.0 + rng.randfn(0.0, 0.28)).normalized()
			spots.append([p, tilt, 0.12, lerpf(0.35, 1.0, deep)])
	for i in 380:
		var a := rng.randf() * TAU
		var r := 0.12 + absf(rng.randfn(0.0, 0.72))
		spots.append([BIRCH + Vector3(cos(a) * r * 1.15, 0.0, sin(a) * r), Vector3.UP, 0.7, 1.0])
	for i in 210:         # under the hole, and drifting to the front door: the leaves you hear
		spots.append([Vector3(2.7 + rng.randf() * 3.7, 0.018 + rng.randf() * 0.006, 11.9 + rng.randf() * 1.9), Vector3(rng.randfn(0.0, 0.1), 1.0, rng.randfn(0.0, 0.1)).normalized(), 0.45, 1.0])
	for i in 70:
		spots.append([Vector3(0.4 + rng.randf() * 8.2, 0.018, 8.4 + rng.randf() * 5.2), Vector3(rng.randfn(0.0, 0.08), 1.0, rng.randfn(0.0, 0.08)).normalized(), 0.2, 1.0])
	for s: Array in spots:        # the mound lifts whatever landed on it
		var under := _high(s[0])
		if under > 0.03:
			s[0] = Vector3((s[0] as Vector3).x, under + 0.004 + rng.randf() * 0.010, (s[0] as Vector3).z)
			s[1] = (_slope(s[0]) + Vector3(rng.randfn(0.0, 0.2), 0.0, rng.randfn(0.0, 0.2))).normalized()
	var row := func(s: Array) -> Array:
		var which: int = [0, 0, 1, 2, 2, 2, 3, 4, 5, 7][rng.randi() % 10]
		var size: float = [0.090, 0.086, 0.066, 0.092, 0.106, 0.088, 0.086, 0.114][which] * rng.randf_range(0.7, 1.12)
		var wet := int(clampf(float(s[2]) + rng.randfn(0.0, 0.2), 0.0, 1.0) * 7.0)
		return [s[0], s[1], Vector2(wet + (8 if rng.randf() < 0.4 else 0) + rng.randf() * 0.999, size), Color((which + 0.02) / 8.0, rng.randf() ** 1.6 * 0.9 + 0.1, rng.randf(), s[3])]
	var close := HeroFloor._leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.0, 0.98, 1.0, 0.76, 0.0])
	var plain := HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	for patch: Array in _patches(spots):
		var points := _points(patch.map(row))
		HeroFloor._show(b, HeroFloor._leaves(points, close), leaf, 0.0, 2.6, false)
		HeroFloor._show(b, HeroFloor._leaves(points, plain), leaf, 2.6, 0.0, false)

	# Plaster, paint and stone, thick at the foot of what shed it.
	var crumbs: Array = []
	for fall: Array in [[8.55, 10.65, 0.34, 0.75, 210, 0], [8.62, 9.6, 0.2, 0.3, 40, 0], [8.6, 12.2, 0.22, 0.5, 70, 0], [4.5, 11.25, 1.5, 1.2, 240, 0], [6.1, 12.35, 0.42, 0.4, 130, 0], [5.8, 8.35, 0.4, 0.16, 60, 1], [0.35, 13.0, 0.15, 0.3, 36, 1],
			[0.4, 10.4, 0.2, 1.4, 70, 1], [1.95, 13.65, 0.6, 0.12, 50, 1], [7.75, 13.65, 0.6, 0.12, 50, 1], [5.3, 11.0, 0.7, 0.6, 130, 2], [4.4, 10.0, 3.4, 2.0, 150, 2]]:
		for i in int(fall[4]):
			crumbs.append([Vector3(clampf(float(fall[0]) + rng.randfn(0.0, fall[2]), 0.14, 8.86), 0.018, clampf(float(fall[1]) + rng.randfn(0.0, fall[3]), 8.14, 13.86)), fall[5]])
	for c: Array in crumbs:
		c[0] = Vector3((c[0] as Vector3).x, maxf(_high(c[0]) + 0.002, 0.018), (c[0] as Vector3).z)
	var grit := Mats._shader_mat(HeroFloor.CRUMB, {})
	for patch: Array in _patches(crumbs):
		var rows := patch.map(func(c: Array) -> Array:
			var kind: int = c[1]
			return [c[0], Vector3(rng.randfn(0.0, 0.3), 1.0, rng.randfn(0.0, 0.3)).normalized(), Vector2(rng.randf(), 0.006 + 0.060 * rng.randf() ** 3.2), Color((kind + 0.5) / 3.0, [0.55, 0.12, 0.6][kind] * rng.randf_range(0.7, 1.3), rng.randf(), 1.0)])
		HeroFloor._show(b, HeroFloor._crumbs(_points(rows), HeroFloor._crumb_mesh()), grit, 0.0, 3.2, false)
		# From across the room only the lumps count.
		var lumps := rows.filter(func(c: Array) -> bool: return (c[2] as Vector2).y > 0.017)
		if not lumps.is_empty():
			HeroFloor._show(b, HeroFloor._crumbs(_points(lumps), _lump()), grit, 3.2, 0.0, false)


## Things on the floor, sorted by the square they lie in.
static func _patches(things: Array) -> Array:
	var out := {}
	for t: Array in things:
		var key := Vector2i(int((t[0] as Vector3).x / PATCH), int(((t[0] as Vector3).z - 8.0) / PATCH))
		if not out.has(key):
			out[key] = []
		(out[key] as Array).append(t)
	return out.values()


## A crumb for the far side of the room: eight faces, none alike.
static func _lump() -> ArrayMesh:
	var c: Array[Vector3] = [Vector3(0.46, 0.02, 0.06), Vector3(-0.40, -0.04, 0.10), Vector3(0.05, 0.36, -0.06), Vector3(-0.03, -0.30, 0.04), Vector3(0.08, 0.03, 0.47), Vector3(-0.06, 0.05, -0.42)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f: Array in [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]:
		var n := (c[f[1]] - c[f[0]]).cross(c[f[2]] - c[f[0]]).normalized()
		var out := n.dot(c[f[0]]) > 0.0
		for k: int in ([0, 2, 1] if out else [0, 1, 2]):
			st.set_normal(n if out else -n)
			st.add_vertex(c[f[k]])
	return st.commit()


## Arrays as HeroFloor reads them: position, normal, (flags + turn, size), four numbers.
static func _points(rows: Array) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	for row: Array in rows:
		v.append(row[0])
		n.append(row[1])
		uv.append(row[2])
		c.append(row[3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_COLOR] = c
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, arrays)
	return mesh
