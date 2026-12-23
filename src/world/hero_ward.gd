class_name HeroWard
extends RefCounted
## The ward's walls and floorboards as real sheets and planks (tools/models/room_walls.py, ward_shell.py),
## its ceiling (tools/models/room_ceilings.py, placed by HeroCeiling), the ivy that found the window and the crack
## (ward_ivy.py), and what fifty autumns blew in.
##
## The flat walls stay behind the sculpted ones; the flat floor keeps its
## collisions and its sound and is no longer drawn.

const DIR := "res://assets/models/own/ward/%s.glb"
const IVY := "res://assets/models/own/ward/ivy.tres"
const SHADER := preload("res://src/shaders/ward_shell.gdshader")
const UP := Vector3(0.0, Building.UP, 0.0)
const NEAR := 2.6            ## Folded leaves and knotted stems up to here.
const FOLDED := 0.22
const FAR := 0.75
const FEW := 300             ## Fewer leaves than this are not worth more than one draw.
const SHADE := 0.3

static var _material: ShaderMaterial


static func material() -> ShaderMaterial:
	if _material != null:
		return _material
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter(&"gain", 0.8)
	m.set_shader_parameter(&"noise_tex", Mats.noise())
	for part: Array in [["paint", "blue_plaster_weathered_2k"], ["stone", "plastered_stone_wall_2k"], ["plank", "weathered_brown_planks"]]:
		m.set_shader_parameter(part[0] + "_albedo", Mats.tex(part[1], "diff"))
		m.set_shader_parameter(part[0] + "_normal", Mats.tex(part[1], "nor_gl"))
	m.set_shader_parameter(&"moss_albedo", Mats.tex("concrete_moss", "diff"))
	m.set_shader_parameter(&"craze_tex", load(HeroWalls.DIR + "walls_craze.png"))
	m.set_shader_parameter(&"craze_normal", load(HeroWalls.DIR + "walls_craze_nrm.png"))
	_material = m
	return m


static func parts(set_name: String, dir: String = DIR) -> Dictionary:
	var out := {}
	var root := (load(dir % set_name) as PackedScene).instantiate()
	var found: Array = []
	Props._collect(root, Transform3D.IDENTITY, found)
	root.free()
	for p: Dictionary in found:
		out[p.name] = [p.mesh, p.xform]
	return out


static func build(b: Building) -> void:
	b._zone = &"ward"
	HeroCeiling.room(b, "ward", &"ward", Vector4(0.0, -0.9, 6.0, 5.5), true)
	b._zone = &"ward"
	for set_name: String in ["plaster", "walls", "floor"]:       # "walls" is only their skirting
		if set_name == "floor":
			if b.for_baking:        # the light still has to land on something
				continue
			b.hero_kinds.append([&"ward", &"floor"])
			for s: Dictionary in b.shell:
				if (s.mesh as MeshInstance3D).material_override == b.floors[&"ward"]:
					(s.mesh as MeshInstance3D).visible = false      # as long as there is no bake to swap the shell
		var got := parts(set_name)
		for id: String in got:
			var mi := MeshInstance3D.new()
			mi.name = "Ward_" + id
			mi.mesh = got[id][0]
			mi.transform = got[id][1]
			mi.material_override = HeroWalls.of("ward") if set_name == "plaster" else material()
			mi.lod_bias = 0.4 if set_name == "floor" else 0.3
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # the flat box behind throws it
			b._put(mi)


## The kitchen's way of drawing the corridor's plant. It was grown as if the floor were at 0.
## The flat's bedroom has one of its own (dress_flat_bed.gd).
static func ivy(b: Building, zone: StringName = &"ward", data: String = IVY, dir: String = DIR) -> void:
	if b.for_baking:
		return
	var plant := load(data) as HeroIvy
	if plant == null:
		push_warning("Missing the %s's ivy: run tools/models/%s_ivy.py" % [zone, "ward" if zone == &"ward" else "bed"])
		return
	b._zone = zone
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
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2]) + UP
		for side in 2:
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count < 30:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			var room := AABB(Vector3(-1.4, -3.2, -3.4), Vector3(2.8, 6.4, 6.8))
			if count < FEW:
				HeroIvy._show(b, far, floats, blade, at, room, 0.0, DressWard.SIGHT)
				continue
			HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, FOLDED), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, FOLDED, 1.0), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, FAR), blade, at, room, NEAR, DressWard.SIGHT)
			if count > 600:
				HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, SHADE), blade, at, room, 0.0, 0.0).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var stems := parts("ivy", dir)
	for id: String in stems:          # near_1
		var mi := MeshInstance3D.new()
		mi.name = "Ivy_" + id
		mi.mesh = stems[id][0]
		mi.transform = Transform3D(Basis.IDENTITY, UP) * (stems[id][1] as Transform3D)
		mi.material_override = stem
		mi.layers = Building.PLANT_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if id.contains("near"):
			HeroIvy.lighter(mi)
			mi.visibility_range_end = NEAR
		else:
			mi.visibility_range_begin = NEAR
			mi.visibility_range_end = DressWard.SIGHT
		b._put(mi)


# ---------------------------------------------------------------- what lies about

## The corridor's leaves (hero_floor.gd), laid by the draught of this room. Each of
## `rows` is [place, up, turn, size, kind 0..7, curl -1..2, fold 0..1, wet, light, face down].
static func leaves(b: Building, rows: Array) -> void:
	var m := ShaderMaterial.new()
	m.shader = HeroFloor.LITTER
	m.set_shader_parameter(&"albedo_tex", load(HeroFloor.TEX % "leaves_diff"))
	m.set_shader_parameter(&"normal_tex", load(HeroFloor.TEX % "leaves_nor"))
	var close := HeroFloor._leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.0, 0.98, 1.0, 0.76, 0.0])
	var far := HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	var beds: Array = [[], [], [], []]      # a quarter of the room each, so that only the near ones are drawn curled
	for l: Array in rows:
		(beds[(1 if (l[0] as Vector3).x > 2.6 else 0) + (2 if (l[0] as Vector3).z > 1.9 else 0)] as Array).append(l)
	for bed: Array in beds:
		_lay(b, m, bed, close, 1, 0.0, 2.6, false)
		_lay(b, m, bed, far, 1, 2.6, DressWard.SIGHT, false)
	_lay(b, m, rows, far, 3, 0.0, 0.0, true)


static func _lay(b: Building, m: ShaderMaterial, rows: Array, mesh: Mesh, every: int, from: float, to: float, shadow: bool) -> void:
	if not rows.is_empty():
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = mesh
		mm.instance_count = rows.size() / every
		for i in mm.instance_count:
			var l: Array = rows[i * every]
			var frame := HeroFloor._turned((l[1] as Vector3).normalized(), l[2]).scaled_local(Vector3.ONE * float(l[3]))
			mm.set_instance_transform(i, Transform3D(frame, l[0]))
			var odd := fposmod(float(l[2]) * 7.13, 1.0)
			var light := 0.46 + 0.66 * pow(odd, 1.5)
			mm.set_instance_color(i, Color(light * (0.95 + 0.12 * fposmod(odd * 5.0, 1.0)), light, light * (0.8 + 0.22 * fposmod(odd * 9.0, 1.0)), l[8]))
			mm.set_instance_custom_data(i, Color(float(l[4]) / 8.0 + 0.0625, l[5], l[6], minf(l[7], 0.99) + (2.0 if l[9] else 0.0)))
		var mmi := HeroFloor._show(b, mm, m, from, to, shadow)
		if shadow:
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY


## Eight faces, none like the next: all that a crumb of plaster needs.
static func _chip() -> ArrayMesh:
	var c: Array[Vector3] = [Vector3(0.52, 0.05, 0.08), Vector3(-0.06, 0.02, 0.46), Vector3(-0.47, -0.04, -0.1), Vector3(0.1, 0.06, -0.5), Vector3(0.09, 0.42, -0.07), Vector3(-0.05, -0.4, 0.05)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 4:
		for tip: Array in [[4, i, (i + 1) % 4], [5, (i + 1) % 4, i]]:
			var n := (c[tip[1]] - c[tip[0]]).cross(c[tip[2]] - c[tip[0]]).normalized()
			for k: int in ([tip[0], tip[1], tip[2]] if n.dot(c[tip[0]] + c[tip[1]] + c[tip[2]]) < 0.0 else [tip[0], tip[2], tip[1]]):
				st.set_normal(n if n.dot(c[tip[0]] + c[tip[1]] + c[tip[2]]) > 0.0 else -n)
				st.add_vertex(c[k])
	return st.commit()


## Crumbs of plaster, flakes of paint, splinters: [place, size, how flat, colour, light].
static func crumbs(b: Building, rows: Array, r: RandomNumberGenerator) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = _chip()
	mm.instance_count = rows.size()
	for i in rows.size():
		var c: Array = rows[i]
		var frame := HeroFloor._turned(Vector3(r.randfn(0.0, 0.16), 1.0, r.randfn(0.0, 0.16)).normalized(), r.randf() * TAU)
		mm.set_instance_transform(i, Transform3D(frame.scaled_local(Vector3(1.0, c[2], r.randf_range(0.45, 1.0)) * float(c[1])), c[0]))
		var tone: Color = c[3]
		mm.set_instance_color(i, Color(tone.r, tone.g, tone.b, c[4]))
	HeroFloor._show(b, mm, Mats._shader_mat(HeroFloor.CRUMB, {}), 0.0, 4.2, false)
