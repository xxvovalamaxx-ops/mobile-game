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
const FAR := 0.62           # the share drawn at all from further off
const SHADE := 0.12         # and the share that throws the shadow
const STEMS := 2.6          # knots and forks in the stems up to here, from the middle of a piece
const PATCH := 3.0          # litter goes in squares of this, so that only the one you stand in is drawn in full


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
	for file: String in ["shell_walls", "shell_ceiling"]:
		var parts := _parts(file)
		for id: String in parts:
			# The boxes behind throw the walls' shadows; laths round the hole and skirting throw their own.
			var mi := _stand(b, parts[id], low, id in ["rim", "skirting"])
			mi.lod_bias = 0.2 if id in ["rim", "skirting"] else 0.42


static func _floor(b: Building) -> void:
	var parts := _parts("floor")
	var slab := ShaderMaterial.new()
	slab.shader = KitchenSet.SHADER
	slab.set_shader_parameter(&"albedo_tex", load(DIR + "floor_diff.jpg"))
	slab.set_shader_parameter(&"normal_tex", load(DIR + "floor_nor_gl.jpg"))
	slab.set_shader_parameter(&"arm_tex", load(DIR + "floor_arm.jpg"))
	slab.set_shader_parameter(&"detail_albedo", Mats.tex("grey_plaster_02", "diff"))
	slab.set_shader_parameter(&"detail_normal", Mats.tex("grey_plaster_02", "nor_gl"))
	slab.set_shader_parameter(&"tint", Color(0.8, 0.8, 0.8).linear_to_srgb())
	slab.set_shader_parameter(&"detail_size", 0.33)
	slab.set_shader_parameter(&"detail_mean", 0.25)
	slab.set_shader_parameter(&"detail_colour", 0.3)
	slab.set_shader_parameter(&"detail_bump", 0.45)
	var soil := Mats._organic("mud_forest", {"tint": Color(0.40, 0.36, 0.30), "tex_size": 0.7, "moss_amount": 0.42, "moss_tint": Color(0.30, 0.33, 0.19), "roughness": 0.95, "normal_strength": 1.5})
	for id: String in parts:
		_stand(b, parts[id], soil if id == "soil" else slab).lod_bias = 0.4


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
	_stand(b, parts["wood"], bark, true).lod_bias = 0.36
	if b.for_baking:        # leaves move, so the baked light must not know them
		return
	var leaf := ShaderMaterial.new()
	leaf.shader = load("res://src/shaders/lobby_leaf.gdshader")
	leaf.set_shader_parameter(&"leaf_tex", load(DIR + "leaf_birch.png"))
	Mats._plants.append([leaf, 0.02])
	_stand(b, parts["leaves"], leaf).layers = Building.PLANT_LAYER
	_undergrowth(b)


## Round its foot, where the light and the wet are. The building's own greens
## (moss, ferns, seedlings) as soon as they are in; until then the scans, dulled.
static func _undergrowth(b: Building) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 61
	if ResourceLoader.exists("res://src/world/greens.gd"):
		var greens: GDScript = load("res://src/world/greens.gd")
		for i in 34:
			var a := i * 2.4 + rng.randf_range(-0.4, 0.4)
			var r := 0.16 + 0.95 * sqrt((i + 0.5) / 34.0)
			greens.call("moss", b, BIRCH + Vector3(cos(a) * r * 1.1, 0.012 + 0.10 * maxf(1.0 - r / 0.9, 0.0), sin(a) * r), Vector3.UP)
	# TODO: GREEN's ferns when their models are in.
	var beds := {}
	for f: Array in [[-0.44, 0.20, 1.15], [-0.30, -0.36, 0.95], [0.32, 0.30, 1.05], [0.34, -0.30, 1.0], [0.04, 0.50, 0.8], [-0.62, -0.10, 0.6], [0.52, 0.05, 0.62], [-0.06, -0.52, 0.72]]:
		var key: String = "fern_02|" + Building.FERNS[rng.randi() % 4]
		if not beds.has(key):
			beds[key] = []
		var lean := Basis(Vector3(f[1], 0, -f[0]).normalized(), rng.randf_range(0.05, 0.22))
		(beds[key] as Array).append(Transform3D((lean * Basis(Vector3.UP, rng.randf() * TAU)).scaled(Vector3.ONE * float(f[2])), BIRCH + Vector3(f[0], 0.055, f[1])))
	for i in 15:
		var key: String = "shrub_sorrel_01|" + Building.SORRELS[rng.randi() % 4]
		if not beds.has(key):
			beds[key] = []
		var a := rng.randf() * TAU
		var r := rng.randf_range(0.2, 0.95)
		(beds[key] as Array).append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(1.0, 1.9)), BIRCH + Vector3(cos(a) * r * 1.1, 0.055 * maxf(1.2 - r, 0.2), sin(a) * r)))
	for key: String in beds:
		var bits := key.split("|")
		var piece := Props.plant_piece(bits[0], bits[1], 0.5)
		if piece.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = piece.mesh
		mm.instance_count = (beds[key] as Array).size()
		for i in mm.instance_count:
			mm.set_instance_transform(i, (beds[key][i] as Transform3D) * (piece.xform as Transform3D))
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.material_override = Mats.plant(bits[0], Color(0.44, 0.47, 0.36))
		mmi.layers = Building.PLANT_LAYER
		b._put(mmi)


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
	for c in plant.chunks.size() / 4:
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		for side in 2:
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count == 0:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			var room := _reach(floats)
			if count < HeroIvy.FEW:
				HeroIvy._show(b, far, floats, blade, at, room, 0.0, 0.0)
				continue
			HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, FOLDED), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, FOLDED, 1.0), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, FAR), blade, at, room, NEAR, 0.0)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, SHADE), blade, at, room, 0.0, 0.0).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var stems := _parts("ivy")
	for id: String in stems:          # stems_near_2
		var mi := _stand(b, stems[id], stem)
		mi.layers = Building.PLANT_LAYER
		mi.custom_aabb = mi.mesh.get_aabb().grow(0.12)
		if id.contains("_near_"):
			mi.visibility_range_end = STEMS
		else:
			mi.visibility_range_begin = STEMS
			mi.lod_bias = 0.4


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
	for i in 300:
		var a := rng.randf() * TAU
		var r := 0.25 + absf(rng.randfn(0.0, 0.62))
		var p := BIRCH + Vector3(cos(a) * r * 1.15, 0.02 + 0.055 * smoothstep(1.0, 0.3, r) + rng.randf() * 0.012, sin(a) * r)
		spots.append([p, Vector3(rng.randfn(0.0, 0.16), 1.0, rng.randfn(0.0, 0.16)).normalized(), 0.7, 1.0])
	for i in 210:         # under the hole, and drifting to the front door: the leaves you hear
		spots.append([Vector3(2.7 + rng.randf() * 3.7, 0.018 + rng.randf() * 0.006, 11.9 + rng.randf() * 1.9), Vector3(rng.randfn(0.0, 0.1), 1.0, rng.randfn(0.0, 0.1)).normalized(), 0.45, 1.0])
	for i in 70:
		spots.append([Vector3(0.4 + rng.randf() * 8.2, 0.018, 8.4 + rng.randf() * 5.2), Vector3(rng.randfn(0.0, 0.08), 1.0, rng.randfn(0.0, 0.08)).normalized(), 0.2, 1.0])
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
