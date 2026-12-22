class_name HeroFloor
extends RefCounted
## The corridor's floor: crooked stone tiles, the water in the low places, and
## fifty years of leaves, roots and plaster along the walls. All of it is made by
## tools/models/corridor_floor.py; where each leaf and crumb lies comes from there
## too, as points, and is turned into instances here.

const FLOOR := preload("res://src/shaders/hero_floor.gdshader")
const LITTER := preload("res://src/shaders/hero_litter.gdshader")
const SOIL := preload("res://src/shaders/hero_soil.gdshader")
const BARK := preload("res://src/shaders/hero_bark.gdshader")
const CRUMB := preload("res://src/shaders/hero_crumb.gdshader")
const TEX := "res://assets/textures/corridor_floor/%s.png"

const NEAR := 6.5              # metres from which a leaf is only four triangles
const CRUMBS_TO := 8.0
## Low places the player can step in, beside the ones the building already has.
## They match BASINS in corridor_floor.py.
const POOLS := [Rect2(3.95, 7.14, 0.55, 0.30), Rect2(3.75, 6.33, 0.36, 0.22)]   # centre, radii


static func build(b: Building) -> void:
	var stone := _floor_material(b)
	for mi in Hero.place(b, "corridor", "floor", {"": stone}, &"corridor", [&"floor"]):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for p: Rect2 in POOLS:
		b._puddle(&"corridor", p.position, p.size)
		b._surface(p.position.x - p.size.x * 0.8, p.position.y - p.size.y * 0.8, p.position.x + p.size.x * 0.8, p.position.y + p.size.y * 0.8, &"water")
	var mats := {
		"soil": Mats._shader_mat(SOIL, {"soil_albedo": Mats.tex("mud_forest", "diff"), "litter_albedo": Mats.tex("leaves_forest_ground", "diff"),
			"litter_normal": Mats.tex("leaves_forest_ground", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")}),
		"bark": Mats._shader_mat(BARK, {"albedo_tex": Mats.tex("bark_brown_02", "diff"), "normal_tex": Mats.tex("bark_brown_02", "nor_gl")}),
	}
	var leaf := ShaderMaterial.new()
	leaf.shader = LITTER
	leaf.set_shader_parameter("albedo_tex", load(TEX % "leaves_diff"))
	leaf.set_shader_parameter("normal_tex", load(TEX % "leaves_nor"))
	var crumb := Mats._shader_mat(CRUMB, {})
	var close := _leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.05, 0.94, 1.0, 0.72, 0.04])
	var far := _leaf_mesh([0.0, 0.4, 1.0], [0.1, 1.0, 0.1])
	var bit := _crumb_mesh()
	for mi in Hero.place(b, "corridor", "debris", mats):
		var kind := String(mi.name).get_slice("_", 0)
		if kind == "leaves":
			var mm := _leaves(mi.mesh, close)
			_show(b, mm, leaf, 0.0, NEAR, true)
			var few := mm.duplicate() as MultiMesh
			few.mesh = far
			_show(b, few, leaf, NEAR, 0.0, false)
			mi.queue_free()
		elif kind == "crumbs":
			_show(b, _crumbs(mi.mesh, bit), crumb, 0.0, CRUMBS_TO, false)
			mi.queue_free()
		elif kind == "soil":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_grow(b)


## It takes over from the flat floor's material: the water, the ripples and the
## footprints go on talking to `floors[&"corridor"]`.
static func _floor_material(b: Building) -> ShaderMaterial:
	b._wet()
	var old: ShaderMaterial = b.floors[&"corridor"]
	var mat := Mats._shader_mat(FLOOR, {
		"albedo_tex": load(TEX % "stone_diff"), "normal_tex": load(TEX % "stone_nor"), "hra_tex": load(TEX % "stone_hra"), "map_tex": load(TEX % "floor_map"),
		"soil_albedo": Mats.tex("mud_forest", "diff"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.86, 0.85, 0.79),
	})
	for key in ["room_rect", "puddles", "ripples", "spring", "wall_tone", "room_top"]:
		var was: Variant = old.get_shader_parameter(key)
		if was != null:
			mat.set_shader_parameter(key, was)
	b.floors[&"corridor"] = mat
	return mat


## What took root in the banks. They stand where the soil is deepest.
static func _grow(b: Building) -> void:
	for f: Array in [[4.35, 5.80, 0.62, 0], [5.05, 5.84, 0.95, 1], [5.62, 5.92, 0.8, 2], [6.05, 5.76, 0.6, 3], [5.0, 7.70, 0.6, 2], [5.75, 7.66, 0.9, 0], [6.35, 7.72, 0.75, 1],
			[1.95, 5.80, 0.6, 3], [10.9, 5.78, 0.7, 0], [14.9, 5.80, 0.7, 2], [15.4, 7.66, 0.7, 1]]:
		b._plant("fern_02", Building.FERNS[f[3]], Vector3(f[0], 0.01, f[1]), f[2])
	for w: Array in [[4.0, 5.72, 0], [4.7, 5.98, 1], [5.3, 6.06, 2], [5.35, 7.55, 3], [6.1, 7.52, 4], [6.75, 7.74, 1], [2.1, 5.74, 2], [1.5, 7.78, 0], [8.7, 7.76, 3], [9.5, 7.72, 0], [10.6, 5.8, 4],
			[11.3, 5.74, 1], [13.9, 5.74, 2], [15.0, 7.74, 3]]:
		b._plant("weed_plant_02", Building.WEEDS[w[2]], Vector3(w[0], 0.012, w[1]), 0.95)
	for s: Array in [[4.5, 6.12, 0], [5.8, 6.16, 1], [4.95, 7.42, 2], [5.9, 7.38, 3], [3.9, 5.9, 1], [6.6, 7.6, 0], [2.0, 6.0, 2], [9.8, 7.6, 1], [11.0, 6.0, 0], [14.6, 6.0, 3]]:
		b._plant("shrub_sorrel_01", Building.SORRELS[s[2]], Vector3(s[0], 0.008, s[1]), 1.7)


static func _show(b: Building, mm: MultiMesh, mat: Material, from: float, to: float, shadow: bool) -> void:
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.visibility_range_begin = from
	mmi.visibility_range_end = to
	b._put(mmi)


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
			for k: int in ([0, 1, 2, 0, 2, 3] if side < 0.0 else [0, 2, 1, 0, 3, 2]):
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


static func _leaves(points: Mesh, mesh: Mesh) -> MultiMesh:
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
	mm.instance_count = pos.size()
	var rng := RandomNumberGenerator.new()
	rng.seed = pos.size()
	for i in pos.size():
		var flags := int(uv[i].x)
		var frame := _turned(nor[i].normalized(), fposmod(uv[i].x, 1.0) * TAU)
		# The point is the middle of the leaf, the mesh starts at the stalk.
		mm.set_instance_transform(i, Transform3D(frame.scaled_local(Vector3.ONE * uv[i].y), pos[i]))
		# Most have gone dark; now and then one still has its colour.
		var light := 0.34 + 0.62 * pow(rng.randf(), 1.5)
		mm.set_instance_color(i, Color(light * rng.randf_range(0.94, 1.08), light, light * rng.randf_range(0.8, 1.05), col[i].a))
		mm.set_instance_custom_data(i, Color(col[i].r, col[i].g * 4.0 - 1.5, col[i].b * 1.2, float(flags % 8) / 7.01 + (2.0 if flags >= 8 else 0.0)))
	return mm


## A lump with eight corners, none of them square.
static func _crumb_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	var c: Array[Vector3] = []
	for i in 8:
		c.append(Vector3(0.5 if i & 1 else -0.5, 0.5 if i & 2 else -0.5, 0.5 if i & 4 else -0.5) * Vector3(rng.randf_range(0.55, 1.0), rng.randf_range(0.6, 1.0), rng.randf_range(0.5, 1.0)))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f: Array in [[0, 1, 3, 2], [5, 4, 6, 7], [4, 0, 2, 6], [1, 5, 7, 3], [2, 3, 7, 6]]:
		for tri: Array in [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]:
			var n := (c[tri[1]] - c[tri[0]]).cross(c[tri[2]] - c[tri[0]]).normalized()
			var out := n.dot(c[tri[0]] + c[tri[1]] + c[tri[2]]) > 0.0
			for k: int in ([0, 2, 1] if out else [0, 1, 2]):
				st.set_normal(n if out else -n)
				st.add_vertex(c[tri[k]])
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
	var tones := [Color(0.33, 0.31, 0.26), Color(0.17, 0.20, 0.15), Color(0.17, 0.16, 0.13)]     # plaster, paint, stone
	for i in pos.size():
		var frame := _turned(nor[i].normalized(), uv[i].x * TAU)
		var size := uv[i].y
		var chance := col[i].b
		mm.set_instance_transform(i, Transform3D(frame.scaled_local(Vector3(size, size * col[i].g, size * (0.55 + 0.45 * chance))), pos[i]))
		var tone: Color = tones[clampi(int(col[i].r * 3.0), 0, 2)] * (0.45 + 0.6 * chance)
		mm.set_instance_color(i, Color(tone.r, tone.g, tone.b, col[i].a))
	return mm
