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
const WINDOWS := [[Vector3(11.35, Building.UP + 1.45, 13.9), PI, "c"], [Vector3(14.35, Building.UP + 1.45, 13.9), PI, "b"], [Vector3(15.9, Building.UP + 1.45, 10.9), -PI * 0.5, "a"]]

static var _mats: Dictionary = {}


static func material(id: StringName = &"shell") -> ShaderMaterial:
	if _mats.has(id):
		return _mats[id]
	var m := ShaderMaterial.new()
	m.set_shader_parameter(&"noise_tex", Mats.noise())
	match id:
		&"glass":
			m.shader = GLASS
		&"view", &"balcony":
			m.shader = VIEW
			m.set_shader_parameter(&"balcony", 1.0 if id == &"balcony" else 0.0)
			m.set_shader_parameter(&"far_tex", load(DIR + "view_far.jpg"))
			m.set_shader_parameter(&"near_tex", load(DIR + "view_near.png"))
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
	if b.for_baking:        # the light still has to land on something
		return
	for room in ROOMS:
		for kind: StringName in [&"wall", &"ceiling", &"floor"]:
			b.hero_kinds.append([room, kind])
	_drop_flat(b)
	for set_name: String in ["shell_living", "shell_hall", "shell_ceiling", "shell_floor", "shell_parquet"]:
		var got := parts(set_name)
		for id: String in got:
			b._zone = &"flat_hall" if id.begins_with("h_") else &"flat_living"
			var mi := MeshInstance3D.new()
			mi.name = "Shell_" + id
			mi.mesh = got[id][0]
			mi.transform = got[id][1]
			mi.material_override = material()
			mi.lod_bias = 8.0 if set_name == "shell_parquet" else 4.0 if set_name == "shell_floor" else 0.35      # boards that melt together lose their grain
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			b._put(mi)
	_slab(b)
	b._zone = &"flat_living"
	var sash := parts("window")
	for w: Array in WINDOWS:
		var place := Transform3D(Basis(Vector3.UP, w[1]), w[0])
		# What is seen outside; by the balcony one card for the door, down to the floor, and one for the window.
		for part: Array in ([[Vector2(0.78, 2.297), Vector2(-0.36, -0.2985)], [Vector2(0.72, 1.55), Vector2(0.39, 0.075)]] if w[2] == "c" else [[Vector2(1.5, 1.7), Vector2.ZERO]]):
			var out := MeshInstance3D.new()
			var card := QuadMesh.new()
			card.size = part[0]
			out.mesh = card
			out.material_override = material(&"balcony" if w[2] == "c" else &"view")
			out.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			b._deco(out, place * Transform3D(Basis.IDENTITY, Vector3(part[1].x, part[1].y, 0.0095)))
		for id: String in ["frame_" + w[2], "glass_" + w[2]]:
			var mi := MeshInstance3D.new()
			mi.name = "Window_" + id
			mi.mesh = sash[id][0]
			mi.material_override = material(&"glass") if id.begins_with("glass") else material()
			mi.lod_bias = 0.6
			if id.begins_with("glass"):      # the bars throw their cross on the floor, the glass does not
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			b._deco(mi, place * (sash[id][1] as Transform3D))
	ivy(b)


## How deep the heap lies, in centimetres, every 20 cm from (13.2, 4.8): 14 along x by 16 along z.
## living_fall.py prints it.
const HEAP: Array[int] = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
	0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 7, 9, 5, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 8, 13, 16, 15, 10, 7, 3,
	0, 0, 0, 0, 0, 0, 0, 3, 8, 16, 22, 26, 23, 18, 12, 7, 0, 0, 0, 0, 0, 0, 2, 7, 13, 23, 30, 30, 28, 26, 16, 10, 0, 0, 0, 0, 0, 1, 6, 11, 19, 29, 36, 37, 36, 32, 24, 16,
	0, 0, 0, 0, 0, 4, 10, 16, 24, 31, 39, 42, 40, 36, 29, 21, 0, 0, 0, 0, 0, 6, 16, 22, 31, 39, 43, 49, 47, 46, 37, 25, 0, 0, 0, 0, 0, 7, 19, 26, 33, 45, 47, 49, 44, 44, 35, 23,
	0, 0, 0, 0, 0, 7, 19, 26, 33, 45, 48, 48, 44, 41, 33, 23, 0, 0, 0, 0, 0, 4, 13, 21, 28, 36, 43, 47, 41, 34, 27, 16]


static func heap_at(x: float, z: float) -> float:
	var u := clampf((x - 13.2) / 0.2, 0.0, 12.999)
	var v := clampf((z - 4.8) / 0.2, 0.0, 14.999)
	var i := int(u) * 16 + int(v)
	return lerpf(lerpf(HEAP[i], HEAP[i + 1], v - int(v)), lerpf(HEAP[i + 16], HEAP[i + 17], v - int(v)), u - int(u)) * 0.01


## What the laths were nailed under, and what the hall's boards lie over: the slab, black with soot and
## damp, and its sides between ceiling and roof. Without them the sky stands in every hole of the ceiling,
## the sun comes through the roof, and light shows between the boards.
static func _slab(b: Building) -> void:
	for r: Array in [[&"flat_living", Rect2(8.98, 7.98, 7.04, 6.04), false], [&"flat_hall", Rect2(10.18, 4.48, 5.84, 3.62), true]]:
		var room: Rect2 = r[1]
		var lo := Vector3(room.position.x, Building.TOP - 0.02, room.position.y)
		var hi := Vector3(room.end.x, Building.TOP + 0.165, room.end.y)
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		# [corner, along, up or across, which way it looks]
		var sides: Array = [[Vector3(lo.x, hi.y, lo.z), Vector3(room.size.x, 0, 0), Vector3(0, 0, room.size.y), Vector3.DOWN],
			[lo, Vector3(room.size.x, 0, 0), Vector3(0, hi.y - lo.y, 0), Vector3.BACK], [Vector3(lo.x, lo.y, hi.z), Vector3(room.size.x, 0, 0), Vector3(0, hi.y - lo.y, 0), Vector3.FORWARD],
			[lo, Vector3(0, 0, room.size.y), Vector3(0, hi.y - lo.y, 0), Vector3.RIGHT], [Vector3(hi.x, lo.y, lo.z), Vector3(0, 0, room.size.y), Vector3(0, hi.y - lo.y, 0), Vector3.LEFT]]
		if r[2]:
			sides.append([Vector3(lo.x, Building.UP - 0.075, lo.z), Vector3(room.size.x, 0, 0), Vector3(0, 0, room.size.y), Vector3.UP])
		for f: Array in sides:
			for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
				var at: Vector3 = f[0] + f[1] * c.x + f[2] * c.y
				st.set_color(Color(0.5, 0.0, 0.5, 0.0))         # living_shell.gdshader: the dark behind
				st.set_normal(f[3])
				st.set_uv(Vector2(at.x, at.z + at.y))
				st.add_vertex(at)
		var mi := MeshInstance3D.new()
		mi.name = "Slab"
		mi.mesh = st.commit()
		mi.material_override = material()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		b._zone = r[0]
		b._put(mi)


## The far end of the hall, under the hole: plaster on its laths, the ash that lay between the
## joists, two joists (tools/models/living_fall.py). Stepped boxes stop a body where the slope does.
static func fall(b: Building) -> void:
	b._zone = &"flat_hall"
	for h: Array in [[Vector3(13.75, 0.0, 5.72), Vector3(15.9, 0.22, 7.9)], [Vector3(14.3, 0.22, 6.0), Vector3(15.9, 0.48, 7.9)], [Vector3(14.75, 0.48, 6.3), Vector3(15.9, 0.85, 7.7)]]:
		DressUpper._solid(b, h[0] + Vector3.UP * Building.UP, h[1] + Vector3.UP * Building.UP)
	if b.for_baking:
		return
	var mats := DressUpper.materials()
	mats["stone"] = mats["rubble"]
	for mi in Hero.place(b, "living", "fall", mats, &"flat_hall"):
		mi.lod_bias = 0.6
		if mi.name == &"fall_small":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.visibility_range_end = 9.0
	b._zone = &"flat_hall"
	# It gets rain and a little sky, so things took root: most in the lee of the plates.
	for f: Array in [[15.45, 0.44, 6.55, 0.80], [15.55, 0.36, 7.45, 0.95], [14.95, 0.27, 6.10, 0.62], [14.55, 0.20, 7.62, 0.70], [13.98, 0.03, 7.02, 0.42], [15.70, 0.18, 5.62, 0.66]]:
		b._plant("fern_02", Building.FERNS[int(f[0] * 7.0) % 4], Vector3(f[0], Building.UP + heap_at(f[0], f[2]) - 0.01, f[2]), f[3], false, f[0] * 5.0)
	for m: Array in [[14.7, 0.21, 6.75], [15.2, 0.44, 6.9], [14.1, 0.05, 6.45], [15.3, 0.33, 7.6]]:
		Greens.moss(b, Vector3(m[0], Building.UP + heap_at(m[0], m[2]) + 0.004, m[2]))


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
