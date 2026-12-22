class_name HeroLiving
extends RefCounted
## The shell of the family's living room and hall as real sheets: brick, laths, plaster,
## newspaper, their predecessors' stripes, their own roses, a ceiling that came down in the
## wet corner, floorboards one by one (tools/models/living_shell.py), and windows with sashes
## and broken panes (living_window.py). The flat boxes stay for collisions, sound and the bake.

const DIR := "res://assets/models/own/living/"
const SHADER := preload("res://src/shaders/living_shell.gdshader")
const GLASS := preload("res://src/shaders/living_glass.gdshader")
const VIEW := preload("res://src/shaders/living_view.gdshader")
const ROOMS: Array[StringName] = [&"flat_living", &"flat_hall"]
## [middle of the opening on the wall's face, turned by, which window].
const WINDOWS := [[Vector3(11.35, Building.UP + 1.45, 13.9), PI, "a"], [Vector3(14.35, Building.UP + 1.45, 13.9), PI, "b"], [Vector3(15.9, Building.UP + 1.45, 10.9), -PI * 0.5, "a"]]

static var _mats: Dictionary = {}


static func material(id: StringName = &"shell") -> ShaderMaterial:
	if _mats.has(id):
		return _mats[id]
	var m := ShaderMaterial.new()
	m.set_shader_parameter(&"noise_tex", Mats.noise())
	match id:
		&"glass":
			m.shader = GLASS
		&"view":
			m.shader = VIEW
		_:
			m.shader = SHADER
			m.set_shader_parameter(&"gain", 0.8)
			for part: Array in [["paint", "blue_plaster_weathered_2k"], ["stone", "plastered_stone_wall_2k"], ["plank", "weathered_brown_planks"]]:
				m.set_shader_parameter(part[0] + "_albedo", Mats.tex(part[1], "diff"))
				m.set_shader_parameter(part[0] + "_normal", Mats.tex(part[1], "nor_gl"))
			m.set_shader_parameter(&"moss_albedo", Mats.tex("concrete_moss", "diff"))
			m.set_shader_parameter(&"craze_tex", load(HeroWalls.DIR + "walls_craze.png"))
			m.set_shader_parameter(&"craze_normal", load(HeroWalls.DIR + "walls_craze_nrm.png"))
			m.set_shader_parameter(&"paper_top", load(DIR + "paper_top.jpg"))
			m.set_shader_parameter(&"paper_old", load(DIR + "paper_old.jpg"))
	_mats[id] = m
	return m


static func parts(set_name: String) -> Dictionary:
	var out := {}
	var root := (load(DIR + set_name + ".glb") as PackedScene).instantiate()
	var found: Array = []
	Props._collect(root, Transform3D.IDENTITY, found)
	root.free()
	for p: Dictionary in found:
		out[p.name] = [p.mesh, p.xform]
	return out


static func build(b: Building) -> void:
	for room in ROOMS:
		for kind: StringName in [&"wall", &"ceiling", &"floor"]:
			b.hero_kinds.append([room, kind])
	if b.for_baking:        # the light still has to land on something
		return
	_drop_flat(b)
	for set_name: String in ["shell_living", "shell_hall", "shell_ceiling", "shell_floor"]:
		var got := parts(set_name)
		for id: String in got:
			b._zone = &"flat_hall" if id.begins_with("h_") else &"flat_living"
			var mi := MeshInstance3D.new()
			mi.name = "Shell_" + id
			mi.mesh = got[id][0]
			mi.transform = got[id][1]
			mi.material_override = material()
			mi.lod_bias = 0.45 if set_name == "shell_floor" else 0.35
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			b._put(mi)
	b._zone = &"flat_living"
	var sash := parts("window")
	for w: Array in WINDOWS:
		var place := Transform3D(Basis(Vector3.UP, w[1]), w[0])
		var out := MeshInstance3D.new()
		var card := QuadMesh.new()
		card.size = Vector2(1.5, 1.7)
		out.mesh = card
		out.material_override = material(&"view")
		out.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b._deco(out, place * Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.0095)))
		for id: String in ["frame_" + w[2], "glass_" + w[2]]:
			var mi := MeshInstance3D.new()
			mi.name = "Window_" + id
			mi.mesh = sash[id][0]
			mi.material_override = material(&"glass") if id.begins_with("glass") else material()
			mi.lod_bias = 0.6
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			b._deco(mi, place * (sash[id][1] as Transform3D))
	ivy(b)


## The corridor's leaf on the two plants of living_ivy.py: what came in by the window, and the pot
## plant from the dresser. Grown as if the floor were at 0.
static func ivy(b: Building) -> void:
	if b.for_baking:        # leaves move, so the baked light must not know them
		return
	var plant := load(DIR + "ivy.tres") as HeroIvy
	if plant == null:
		push_warning("Missing the apartment's ivy: run tools/models/living_ivy.py")
		return
	b._zone = &"flat_living"
	var up := Vector3(0.0, Building.UP, 0.0)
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
	var room := AABB(Vector3(-2.2, -3.0, -3.4), Vector3(4.4, 6.0, 6.8))
	for c in plant.chunks.size() / 4:
		var mid := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2]) + up
		for side in 2:
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count == 0:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, 0.35), blade, mid, room, 0.0, 2.8)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.35, 1.0), blade, mid, room, 0.0, 2.8)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, 0.85), blade, mid, room, 2.8, 0.0)
			if count > 500:
				HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, 0.3), blade, mid, room, 0.0, 0.0).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var stems := parts("ivy")
	for id: String in stems:          # stems near_7
		var mi := MeshInstance3D.new()
		mi.name = "Ivy_" + id
		mi.mesh = stems[id][0]
		mi.transform = Transform3D(Basis.IDENTITY, up) * (stems[id][1] as Transform3D)
		mi.material_override = stem
		mi.layers = Building.PLANT_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if id.contains("near"):
			mi.visibility_range_end = 2.8
		else:
			mi.visibility_range_begin = 2.8
		b._put(mi)


## The flat boxes lose every face that looks into these two rooms: sculpted ones stand there.
## Works on whatever is left of a box, so other rooms may have had their share of it first.
static func _drop_flat(b: Building) -> void:
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		if s.facade or hi.x < 9.0 or hi.z < 4.5 or hi.y < Building.UP - 0.3:
			continue
		var mi := s.mesh as MeshInstance3D
		if mi.mesh == null or mi.mesh.get_surface_count() == 0:      # another room has had all of it
			continue
		var arrays := mi.mesh.surface_get_arrays(0)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var index := PackedInt32Array()
		if arrays[Mesh.ARRAY_INDEX] != null:
			index = arrays[Mesh.ARRAY_INDEX]
		else:
			index = PackedInt32Array(range(verts.size()))
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var lost := false
		var left := 0
		for t in index.size() / 3:
			var p := [verts[index[t * 3]], verts[index[t * 3 + 1]], verts[index[t * 3 + 2]]]
			var n: Vector3 = normals[index[t * 3]]
			var ours := 0
			for i in 7:
				for k in 7 - i:
					var at: Vector3 = (p[0] as Vector3).lerp(p[1], 0.03 + 0.94 * i / 6.0)
					at = mi.position + at.lerp((p[2] as Vector3).lerp(p[1], 0.03 + 0.94 * i / 6.0), 0.03 + 0.94 * k / 6.0) + n * 0.17
					ours += 1 if ROOMS.has(b.graph.room_at(at)) else 0
			if ours > 0:
				lost = true
				continue
			left += 1
			for q: Vector3 in p:
				st.set_normal(n)
				st.add_vertex(q)
		if lost:
			mi.mesh = st.commit() if left > 0 else ArrayMesh.new()
