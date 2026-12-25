class_name HeroFloor
extends RefCounted
## The corridor's floor: crooked stone tiles, the water in the low places, and
## fifty years of leaves, twigs and plaster along the walls (the roots are HeroRoots'). All of it is made by
## tools/models/corridor_floor.py; where each leaf and crumb lies comes from there
## too, as points, and is turned into instances here.

const FLOOR := preload("res://src/shaders/hero_floor.gdshader")
const LITTER := preload("res://src/shaders/hero_litter.gdshader")
const SOIL := preload("res://src/shaders/hero_soil.gdshader")
const BARK := preload("res://src/shaders/hero_bark.gdshader")
const CRUMB := preload("res://src/shaders/hero_crumb.gdshader")
const TEX := "res://assets/textures/corridor_floor/%s.png"

const NEAR := 3.6              # metres from which a leaf is only four triangles
## The light edition: metres from which a leaf is four triangles, from which it is two, and from which every other one will do.
const LIGHT := [1.9, 3.0, 7.5]
const CRUMBS_TO := 5.0
## Low places the player can step in, beside the ones the building already has.
## They match BASINS in corridor_floor.py.
const POOLS := [Rect2(4.40, 6.74, 0.72, 0.36), Rect2(4.30, 5.72, 0.46, 0.26)]   # centre, radii


static func build(b: Building) -> void:
	var stone := _floor_material(b)
	for mi in Hero.place(b, "corridor", "floor", {"": stone}, &"corridor", [&"floor"]):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for p: Rect2 in POOLS:
		b._puddle(&"corridor", p.position, p.size)
		b._surface(p.position.x - p.size.x * 0.8, p.position.y - p.size.y * 0.8, p.position.x + p.size.x * 0.8, p.position.y + p.size.y * 0.8, &"water")
	var mats := {
		"soil": Mats._shader_mat(SOIL, {"soil_albedo": Mats.tex("mud_forest", "diff"), "litter_albedo": Mats.tex("leaves_forest_ground", "diff"),
			"litter_normal": Mats.tex("leaves_forest_ground", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl")}),
		"bark": Mats._shader_mat(BARK, {"albedo_tex": load(TEX % "root_diff"), "normal_tex": load(TEX % "root_nor"), "moss_albedo": Mats.tex("concrete_moss", "diff")}),
		"stones": Mats._shader_mat(Mats.ORGANIC, {"albedo_tex": load(TEX % "stone_diff"), "normal_tex": load(TEX % "stone_nor"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.50, 0.475, 0.40), "tex_size": 0.5, "moss_amount": 0.12, "moss_tint": Color(0.30, 0.33, 0.15), "roughness": 0.85, "normal_strength": 1.6}),
	}
	var leaf := ShaderMaterial.new()
	leaf.shader = LITTER
	leaf.set_shader_parameter("albedo_tex", load(TEX % "leaves_diff"))
	leaf.set_shader_parameter("normal_tex", load(TEX % "leaves_nor"))
	leaf.set_shader_parameter("map_tex", load(TEX % "floor_map"))
	var crumb := Mats._shader_mat(CRUMB, {})
	var close := _leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.0, 0.98, 1.0, 0.76, 0.0])
	var folded := _leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	var far := far_leaf()
	var light := Edition.light()
	var bit := _crumb_mesh()
	var twigs: Array[MeshInstance3D] = []
	for mi in Hero.place(b, "corridor", "debris", mats):
		var kind := String(mi.name).get_slice("_", 0)
		if kind == "leaves":
			_show(b, _leaves(mi.mesh, close), leaf, 0.0, LIGHT[0] if light else NEAR, false)
			if light:
				_show(b, _leaves(mi.mesh, folded), leaf, LIGHT[0], LIGHT[1], false)
				_show(b, _leaves(mi.mesh, far), leaf, LIGHT[1], LIGHT[2], false)
				_show(b, _leaves(mi.mesh, far, 2), leaf, LIGHT[2], 0.0, false)
			else:
				_show(b, _leaves(mi.mesh, far), leaf, NEAR, 0.0, false)
			# Shadows pay no heed to those distances: one plain set for all, every second leaf.
			var shade := _show(b, _leaves(mi.mesh, far, 4 if light else 2), leaf, 0.0, 0.0, true)
			shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			if light:
				shade.position.y -= 0.012       # flat ones: under the curled leaves they stand for, or they darken them
			mi.queue_free()
		elif kind == "twigs":
			twigs.append(mi)
		elif kind == "crumbs":
			_show(b, _crumbs(mi.mesh, bit), crumb, 0.0, 3.8 if light else CRUMBS_TO, false)
			mi.queue_free()
		elif kind == "soil":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_join(b, twigs)
	_grow(b)


## Eight small meshes of twigs, two draws: the near half of the corridor and the far one.
static func _join(b: Building, twigs: Array[MeshInstance3D]) -> void:
	for half in 2:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var paint: Material = null
		for mi in twigs:
			if int(mi.mesh.get_aabb().get_center().x + mi.position.x > 8.0) == half:
				st.append_from(mi.mesh, 0, mi.transform)
				paint = mi.get_surface_override_material(0)
		if paint == null:
			continue
		var one := MeshInstance3D.new()
		one.name = "bundle_%d" % half
		one.mesh = st.commit()
		if Edition.light():
			var steps := ImporterMesh.new()
			steps.add_surface(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays())
			steps.generate_lods(60.0, 25.0, [])
			one.mesh = steps.get_mesh()
			one.lod_bias = 0.3
		one.material_override = paint
		b._zone = &"corridor"
		b._put(one)
	for mi in twigs:
		mi.queue_free()


## It takes over from the flat floor's material: the water, the ripples and the
## footprints go on talking to `floors[&"corridor"]`.
static func _floor_material(b: Building) -> ShaderMaterial:
	b._wet()
	var old: ShaderMaterial = b.floors[&"corridor"]
	var mat := Mats._shader_mat(FLOOR, {
		"albedo_tex": load(TEX % "stone_diff"), "normal_tex": load(TEX % "stone_nor"), "hra_tex": load(TEX % "stone_hra"), "map_tex": load(TEX % "floor_map"),
		"soil_albedo": Mats.tex("mud_forest", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.93, 0.89, 0.77),
	})
	for key in ["room_rect", "puddles", "ripples", "spring", "wall_tone", "room_top"]:
		var was: Variant = old.get_shader_parameter(key)
		if was != null:
			mat.set_shader_parameter(key, was)
	# Until there is a bake for this layout the flat floor would still be drawn, over the top of ours.
	if not b.for_baking:
		for s: Dictionary in b.shell:
			if (s.mesh as MeshInstance3D).material_override == old:
				(s.mesh as MeshInstance3D).visible = false
	b.floors[&"corridor"] = mat
	return mat


## What took root in the banks: ferns at the heart of the root mounds, weeds and seedlings where the soil thins (greens.gd).
static func _grow(b: Building) -> void:
	var put := func(model: String, _variant: String, x: float, z: float, y: float, scale: float) -> void:
		Greens.stand(b, model, Vector3(x, y, z), scale, fposmod(x * 37.7 + z * 11.3, TAU))
	for f: Array in [[5.70, 4.86, 0.7, 0], [6.24, 5.02, 0.9, 1], [6.44, 4.90, 0.7, 2], [5.36, 4.84, 0.55, 3], [5.72, 7.74, 0.7, 2], [6.24, 7.58, 0.9, 0], [6.46, 7.72, 0.75, 1], [5.34, 7.76, 0.55, 3],
			[1.95, 4.90, 0.7, 3], [10.3, 4.98, 0.8, 0], [9.75, 7.64, 0.7, 2], [14.5, 4.98, 0.8, 2], [15.4, 7.62, 0.7, 1]]:
		put.call("fern_02", Building.FERNS[f[3]], f[0], f[1], 0.022, f[2])
	for w: Array in [[4.9, 4.84, 0], [5.2, 5.10, 1], [6.5, 5.28, 2], [5.5, 7.40, 3], [6.52, 7.44, 4], [8.1, 7.74, 1], [2.3, 4.86, 2], [1.4, 7.78, 0], [8.9, 7.72, 3], [9.6, 7.70, 0], [10.6, 4.88, 4],
			[11.3, 4.80, 1], [13.9, 4.82, 2], [15.0, 7.74, 3]]:
		put.call("weed_plant_02", Building.WEEDS[w[2]], w[0], w[1], 0.012, 0.95)
	for s: Array in [[5.60, 5.24, 0], [6.25, 5.34, 1], [5.88, 5.38, 3], [5.62, 7.30, 2], [6.02, 7.24, 3], [6.38, 7.30, 0], [2.9, 5.1, 1], [7.95, 7.6, 0], [2.0, 5.1, 2], [9.8, 7.3, 1], [11.0, 5.0, 0], [14.6, 5.2, 3]]:
		put.call("shrub_sorrel_01", Building.SORRELS[s[2]], s[0], s[1], 0.010, 1.5)


static func _show(b: Building, mm: MultiMesh, mat: Material, from: float, to: float, shadow: bool) -> MultiMeshInstance3D:
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.visibility_range_begin = from
	mmi.visibility_range_end = to
	b._put(mmi)
	return mmi


static func far_leaf() -> ArrayMesh:
	return _kite() if Edition.light() else _leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])


## The plain leaf: the same outline in two triangles, folded along the midrib.
static func _kite() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: Vector2 in [Vector2(0.0, 0.0), Vector2(-0.525, 0.4), Vector2(0.0, 1.0), Vector2(0.0, 0.0), Vector2(0.0, 1.0), Vector2(0.525, 0.4)]:
		st.set_normal(Vector3.UP)
		st.set_uv(Vector2(0.5 + q.x, 1.0 - q.y))
		st.add_vertex(Vector3(q.x, 0.0, q.y))
	st.index()
	var mesh := st.commit()
	mesh.custom_aabb = AABB(Vector3(-0.6, -0.6, -0.6), Vector3(1.2, 1.2, 1.8))
	return mesh


## Half of the leaf at a time, joined at the midrib: across in x, along in z.
static func _leaf_mesh(at: Array, wide: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var put := func(x: float, z: float) -> void:
		st.set_normal(Vector3.UP)
		st.set_uv(Vector2(0.5 + x, 1.0 - z))
		st.add_vertex(Vector3(x, 0.0, z))
	for i in at.size() - 1:
		for side: float in [-0.5, 0.5]:
			var quad := [Vector2(0.0, at[i]), Vector2(side * wide[i], at[i]), Vector2(side * wide[i + 1], at[i + 1]), Vector2(0.0, at[i + 1])]
			for tri: Array in [[0, 1, 2], [0, 2, 3]]:
				if quad[tri[0]] == quad[tri[1]] or quad[tri[1]] == quad[tri[2]]:
					continue      # it comes to a point here
				for k: int in (tri if side < 0.0 else [tri[0], tri[2], tri[1]]):
					put.call(quad[k].x, quad[k].y)
	st.index()
	var mesh := st.commit()
	# The shader curls it out of its plane.
	mesh.custom_aabb = AABB(Vector3(-0.6, -0.6, -0.6), Vector3(1.2, 1.2, 1.8))
	return mesh


static func _turned(up: Vector3, yaw: float) -> Basis:
	var ahead := Vector3(sin(yaw), 0.0, cos(yaw))
	var side := up.cross(ahead).normalized()
	return Basis(side, up, side.cross(up))


static func _leaves(points: Mesh, mesh: Mesh, every: int = 1) -> MultiMesh:
	var arrays := points.surface_get_arrays(0)
	var pos: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var nor: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var col: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = pos.size() / every
	var rng := RandomNumberGenerator.new()
	rng.seed = pos.size()
	for n in mm.instance_count:
		var i := n * every
		var flags := int(uv[i].x)
		var frame := _turned(nor[i].normalized(), fposmod(uv[i].x, 1.0) * TAU)
		# The point is the middle of the leaf, the mesh starts at the stalk.
		mm.set_instance_transform(n, Transform3D(frame.scaled_local(Vector3.ONE * uv[i].y), pos[i]))
		# Most have gone dark; now and then one still has its colour.
		var light := 0.48 + 0.72 * pow(rng.randf(), 1.4)
		if int(col[i].r * 8.0) in [3, 6]:
			light *= 0.72      # the grey ones
		mm.set_instance_color(n, Color(light * rng.randf_range(0.94, 1.08), light, light * rng.randf_range(0.8, 1.05), col[i].a))
		mm.set_instance_custom_data(n, Color(col[i].r, col[i].g * 4.0 - 1.5, col[i].b * 1.2, float(flags % 8) / 7.01 + (2.0 if flags >= 8 else 0.0)))
	return mm


## A crumb: twenty sides pushed in and out, its edges half worn off.
static func _crumb_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	var g := (1.0 + sqrt(5.0)) * 0.5
	var c: Array[Vector3] = []
	for v: Vector3 in [Vector3(-1, g, 0), Vector3(1, g, 0), Vector3(-1, -g, 0), Vector3(1, -g, 0), Vector3(0, -1, g), Vector3(0, 1, g), Vector3(0, -1, -g), Vector3(0, 1, -g),
			Vector3(g, 0, -1), Vector3(g, 0, 1), Vector3(-g, 0, -1), Vector3(-g, 0, 1)]:
		c.append(v.normalized() * rng.randf_range(0.30, 0.56) * Vector3(1.0, 0.85, 0.9))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f: Array in [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
			[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]:
		var a := c[f[0]]
		var n := (c[f[1]] - a).cross(c[f[2]] - a).normalized()
		var out := n.dot(a) > 0.0
		for k: int in ([0, 2, 1] if out else [0, 1, 2]):
			st.set_normal(((n if out else -n) * 0.55 + c[f[k]].normalized() * 0.45).normalized())
			st.add_vertex(c[f[k]])
	return st.commit()


static func _crumbs(points: Mesh, mesh: Mesh) -> MultiMesh:
	var arrays := points.surface_get_arrays(0)
	var pos: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var nor: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var col: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = pos.size()
	var tones := [Color(0.175, 0.16, 0.125), Color(0.11, 0.13, 0.095), Color(0.105, 0.098, 0.08)]     # plaster, paint, stone
	for i in pos.size():
		var frame := _turned(nor[i].normalized(), uv[i].x * TAU)
		var size := uv[i].y
		var chance := col[i].b
		mm.set_instance_transform(i, Transform3D(frame.scaled_local(Vector3(size, size * col[i].g, size * (0.55 + 0.45 * chance))), pos[i]))
		var tone: Color = tones[clampi(int(col[i].r * 3.0), 0, 2)] * (0.45 + 0.6 * chance)
		mm.set_instance_color(i, Color(tone.r, tone.g, tone.b, col[i].a))
	return mm
