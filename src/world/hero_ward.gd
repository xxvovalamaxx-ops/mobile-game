class_name HeroWard
extends RefCounted
## The ward's walls, ceiling and floorboards as real sheets and planks
## (tools/models/ward_shell.py), the ivy that found the window and the crack
## (ward_ivy.py), and what fifty autumns blew in.
##
## The flat walls stay behind the sculpted ones; the flat floor keeps its
## collisions and its sound and is no longer drawn.

const DIR := "res://assets/models/own/ward/%s.glb"
const IVY := "res://assets/models/own/ward/ivy.tres"
const SHADER := preload("res://src/shaders/ward_shell.gdshader")
const UP := Vector3(0.0, Building.UP, 0.0)
const NEAR := 3.0            ## Folded leaves and knotted stems up to here.
const FOLDED := 0.38
const FAR := 0.75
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


static func parts(set_name: String) -> Dictionary:
	var out := {}
	var root := (load(DIR % set_name) as PackedScene).instantiate()
	var found: Array = []
	Props._collect(root, Transform3D.IDENTITY, found)
	root.free()
	for p: Dictionary in found:
		out[p.name] = [p.mesh, p.xform]
	return out


static func build(b: Building) -> void:
	b._zone = &"ward"
	for set_name: String in ["walls", "ceiling", "floor"]:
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
			mi.material_override = material()
			mi.lod_bias = 0.6 if set_name == "floor" else 0.5
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # the flat box behind throws it
			b._put(mi)


## The kitchen's way of drawing the corridor's plant. It was grown as if the floor were at 0.
static func ivy(b: Building) -> void:
	if b.for_baking:
		return
	var plant := load(IVY) as HeroIvy
	if plant == null:
		push_warning("Missing the ward's ivy: run tools/models/ward_ivy.py")
		return
	b._zone = &"ward"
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
			if count == 0:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			var room := AABB(Vector3(-1.4, -3.2, -3.4), Vector3(2.8, 6.4, 6.8))
			if count < HeroIvy.FEW:
				HeroIvy._show(b, far, floats, blade, at, room, 0.0, DressWard.SIGHT)
				continue
			HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, FOLDED), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, FOLDED, 1.0), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, FAR), blade, at, room, NEAR, DressWard.SIGHT)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, SHADE), blade, at, room, 0.0, 0.0).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var stems := parts("ivy")
	for id: String in stems:          # near_1
		var mi := MeshInstance3D.new()
		mi.name = "Ivy_" + id
		mi.mesh = stems[id][0]
		mi.transform = Transform3D(Basis.IDENTITY, UP) * (stems[id][1] as Transform3D)
		mi.material_override = stem
		mi.layers = Building.PLANT_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if id.contains("near"):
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
	for lot: Array in [[close, 1, 0.0, 3.4, false], [far, 1, 3.4, DressWard.SIGHT, false], [far, 3, 0.0, 0.0, true]]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = lot[0]
		mm.instance_count = rows.size() / int(lot[1])
		for i in mm.instance_count:
			var l: Array = rows[i * int(lot[1])]
			var frame := HeroFloor._turned((l[1] as Vector3).normalized(), l[2]).scaled_local(Vector3.ONE * float(l[3]))
			mm.set_instance_transform(i, Transform3D(frame, l[0]))
			var odd := fposmod(float(l[2]) * 7.13, 1.0)
			var light := 0.46 + 0.66 * pow(odd, 1.5)
			mm.set_instance_color(i, Color(light * (0.95 + 0.12 * fposmod(odd * 5.0, 1.0)), light, light * (0.8 + 0.22 * fposmod(odd * 9.0, 1.0)), l[8]))
			mm.set_instance_custom_data(i, Color(float(l[4]) / 8.0 + 0.0625, l[5], l[6], minf(l[7], 0.99) + (2.0 if l[9] else 0.0)))
		var mmi := HeroFloor._show(b, mm, m, lot[2], lot[3], lot[4])
		if lot[4]:
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY


## Crumbs of plaster, flakes of paint, splinters: [place, size, how flat, colour, light].
static func crumbs(b: Building, rows: Array, r: RandomNumberGenerator) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = HeroFloor._crumb_mesh()
	mm.instance_count = rows.size()
	for i in rows.size():
		var c: Array = rows[i]
		var frame := HeroFloor._turned(Vector3(r.randfn(0.0, 0.16), 1.0, r.randfn(0.0, 0.16)).normalized(), r.randf() * TAU)
		mm.set_instance_transform(i, Transform3D(frame.scaled_local(Vector3(1.0, c[2], r.randf_range(0.45, 1.0)) * float(c[1])), c[0]))
		var tone: Color = c[3]
		mm.set_instance_color(i, Color(tone.r, tone.g, tone.b, c[4]))
	HeroFloor._show(b, mm, Mats._shader_mat(HeroFloor.CRUMB, {}), 0.0, 5.0, false)
