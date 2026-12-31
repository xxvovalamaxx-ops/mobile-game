class_name DressExam
extends RefCounted
## The exam room: a doctor's room left in the middle of a day, and fifty years of
## rain through one corner of it. A few bricks fell out of the outer wall up there;
## the water came in after them, ran down both walls and along the laths, and
## everything else in the room follows from that.
## Shell, furniture and papers are made by tools/models/exam_*.py; this places them.

const DIR := "res://assets/models/own/exam/"
const NEAR := 2.1            ## Metres from the middle of a stretch of wall at which its fine mesh takes over.
const FAR := 2.7             ## The same for the furniture.
const HOLE := Vector3(0.1, 2.42, -0.42)      ## Where the bricks are missing (HOLE in exam_shell.py).

## Where each thing stands: at, turned by. Nothing is quite square to anything.
const DESK := [Vector3(0.125, 0.0, 3.22), PI * 0.5 + 0.022]
const COUCH := [Vector3(1.86, 0.0, 0.98), 0.045]
const LAMP := [Vector3(1.30, 0.0, 0.33), -0.92]
const CABINET := [Vector3(4.0, 0.0, -0.8), 0.0]
const SCALE := [Vector3(5.46, 0.0, -0.755), -0.10]
const CHARTS := [Vector3(5.02, 0.0, -0.8), 0.0]
const SINK := [Vector3(5.9, 0.0, 3.45), -PI * 0.5]
const RADIATOR := [Vector3(0.1, 0.0, 1.80), PI * 0.5]
const COAT := [Vector3(3.08, 0.0, 4.5), PI]
const PENDANT := [Vector3(3.15, Building.H, 1.95), 0.6]
const SWITCH := [Vector3(3.24, 1.34, 4.5), PI]
const BIN := [Vector3(5.62, 0.0, 2.66), -1.9]

const PLAIN := ["couch", "cabinet", "scale", "desk", "sink", "radiator", "coat"]      ## Drawn once: something simpler stands in for their shadow.
const WHOLE := ["cabinet"]       ## Its rust is painted on its corners, so every simpler mesh has other rust: the same one near and far.
const WHOLE_BIAS := 4.0          ## Keeps the engine from thinning it out anywhere in the room.

static var _mats: Dictionary = {}
static var _scenes: Dictionary = {}


static func dress(b: Building) -> void:
	DressKitchen._materials()      # one of its chairs has ended up here
	# A private run of luck, so nothing here reshuffles the rooms after it.
	var kept := b._rng.state
	b._rng.seed = 1966
	b._zone = &"exam"
	_shell(b)
	_floor(b)
	_furniture(b)
	_ivy(b)
	_green(b)
	b._zone = &"exam"
	b._rng.state = kept


static func material(id: StringName) -> ShaderMaterial:
	if _mats.has(id):
		return _mats[id]
	var craze := load(HeroWalls.DIR + "walls_craze.png")
	var m: ShaderMaterial
	match id:
		&"solid":
			m = Mats._shader_mat(preload("res://src/shaders/exam_solid.gdshader"), {"craze_tex": craze, "rust_normal": Mats.tex("rusty_metal_sheet", "nor_gl")})
		&"soft":
			m = Mats._shader_mat(preload("res://src/shaders/exam_soft.gdshader"), {"craze_tex": craze, "craze_normal": load(HeroWalls.DIR + "walls_craze_nrm.png")})
		&"wood":
			m = Mats._shader_mat(preload("res://src/shaders/exam_wood.gdshader"), {"craze_tex": craze})
		&"paper":
			m = Mats._shader_mat(preload("res://src/shaders/exam_paper.gdshader"), {"sheet_tex": load(DIR + "paper.png")})
		&"glass":
			m = Mats._shader_mat(preload("res://src/shaders/exam_glass.gdshader"), {})
		&"mirror":
			m = Mats._shader_mat(preload("res://src/shaders/exam_mirror.gdshader"), {})
		&"walls", &"lid":
			m = HeroWalls.material()
			m.shader = preload("res://src/shaders/hero_exam.gdshader")
			m.set_shader_parameter("mask_tex", load(DIR + "shell_mask.png"))
			m.set_shader_parameter("relief_tex", load(DIR + "shell_relief.png"))
			m.set_shader_parameter("lid", id == &"lid")
	_mats[id] = m
	return m


## One object out of a model file, wearing its materials.
static func piece(file: String, id: String = "") -> MeshInstance3D:
	if not _scenes.has(file):
		_scenes[file] = (load(DIR + file + ".glb") as PackedScene).instantiate()
	var from: MeshInstance3D
	for n in (_scenes[file] as Node).find_children("*", "MeshInstance3D", true, false):
		if id == "" or String(n.name) == id:
			from = n
			break
	var mi := MeshInstance3D.new()
	mi.name = "Exam_" + String(from.name)
	mi.mesh = from.mesh
	for s in mi.mesh.get_surface_count():
		mi.set_surface_override_material(s, material(StringName(mi.mesh.surface_get_material(s).resource_name)))
	return mi


static func at(spot: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, spot[1]), spot[0])


static func _stand(b: Building, file: String, spot: Array, id: String = "") -> MeshInstance3D:
	var mi := piece(file, id)
	mi.transform = at(spot)
	mi.lod_bias = WHOLE_BIAS if file in WHOLE else 0.7
	b._put(mi)
	if file in PLAIN:       # a plain body throws its shadow, and a plainer copy will do from across the room
		if not file in WHOLE:
			var far := piece(file + "_far", id)
			far.transform = mi.transform
			far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			far.custom_aabb = mi.mesh.get_aabb()      # the same box for both, so one goes exactly where the other comes
			far.visibility_range_begin = FAR
			mi.custom_aabb = far.custom_aabb
			mi.visibility_range_end = FAR
			b._put(far)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var shade := piece("shades", file)
		shade.transform = mi.transform
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b._put(shade)
	return mi


## The walls, each stretch twice: fine for your nose, coarse for across the room.
static func _shell(b: Building) -> void:
	var placed := Hero.place(b, "exam", "shell", {"walls": material(&"walls"), "lid": material(&"lid")}, &"exam", [&"wall"])
	HeroCeiling.room(b, "exam", &"exam", Vector4(0.0, -0.9, 6.0, 5.5))
	b._zone = &"exam"
	var boxes := {}
	for mi in placed:
		var stretch := String(mi.name).trim_suffix("_far")
		boxes[stretch] = (boxes[stretch] as AABB).merge(mi.mesh.get_aabb()) if boxes.has(stretch) else mi.mesh.get_aabb()
	for mi in placed:
		var called := String(mi.name)
		if called == "skirting" or called.begins_with("fillers"):
			continue
		mi.custom_aabb = boxes[called.trim_suffix("_far")]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # nothing stands behind them
		if called.ends_with("_far"):
			mi.visibility_range_begin = NEAR
		else:
			mi.visibility_range_end = NEAR
	_clear_flat(b)
	# Sky through the hole: a pale card just inside the outer skin.
	var sky := MeshInstance3D.new()
	var card := QuadMesh.new()
	card.size = Vector2(0.62, 0.56)
	sky.mesh = card
	sky.material_override = Mats.get_mat(&"daylight")
	sky.transform = Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0.004, HOLE.y, HOLE.z))
	sky.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(sky)
	b.bake_lights.append({"at": HOLE + Vector3(0.02, 0.0, 0.0), "facing": Vector3.RIGHT, "size": Vector2(0.36, 0.3), "level": 9.0, "color": Color(0.86, 0.94, 1.0)})


## The flat boxes stay for collisions, sound and the light bake; with a bake their faces give way of
## themselves (Building._dress_shell). Without one they are what is drawn, and would show through every
## gap, so the faces that look into this room are taken off them.
static func _clear_flat(b: Building) -> void:
	if b.for_baking:
		return
	var walls := {Vector3.RIGHT: 0.1, Vector3.LEFT: -5.9, Vector3.BACK: -0.8, Vector3.FORWARD: -4.5, Vector3.DOWN: -Building.H, Vector3.UP: 0.0}
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		var inside := lo.x < 5.95 and hi.x > 0.05 and lo.z < 4.55 and hi.z > -0.85 and lo.y < 3.05 and hi.y > -0.05
		if s.facade or not inside:
			continue
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var half := (hi - lo) * 0.5
		var gone := false
		for n: Vector3 in walls:
			if absf((lo if n.x + n.y + n.z < 0.0 else hi).dot(n) - float(walls[n])) < 0.001:
				gone = true
				continue
			var u := Vector3(absf(n.y) + absf(n.z), absf(n.x), 0.0)
			var v := n.cross(u)
			for c: Vector2 in [Vector2(-1, -1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1), Vector2(-1, 1), Vector2(1, 1)]:
				st.set_normal(n)
				st.add_vertex((n + u * c.x + v * c.y) * half)
		if gone:
			(s.mesh as MeshInstance3D).mesh = st.commit()


## Tiles laid by the corridor's mason, mud, water, leaves and crumbs (exam_floor.py). The shaders are the corridor's.
static func _floor(b: Building) -> void:
	var map := load(DIR + "floor_map.png")
	var spread := Vector4(0.0, -0.9, 6.0, 5.5)
	b._wet()
	var old: ShaderMaterial = b.floors[&"exam"]
	var tile := Mats._shader_mat(HeroFloor.FLOOR, {
		"albedo_tex": load(HeroFloor.TEX % "stone_diff"), "normal_tex": load(HeroFloor.TEX % "stone_nor"), "hra_tex": load(HeroFloor.TEX % "stone_hra"), "map_tex": map, "map_rect": spread,
		"soil_albedo": Mats.tex("mud_forest", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.93, 0.89, 0.77),
		"hole": Vector4(0.12, -0.42, 0.2, 0.2), "far_door": Vector4(4.05, 1.05, 0.5, 1.0), "gleam": 0.0})
	for key in ["room_rect", "puddles", "ripples", "spring", "room_top"]:
		var was: Variant = old.get_shader_parameter(key)
		if was != null:
			tile.set_shader_parameter(key, was)
	tile.set_shader_parameter("wall_tone", Vector3(0.17, 0.165, 0.135))      # what the water mirrors: dirt, more than paint
	b.floors[&"exam"] = tile
	for mi in Hero.place(b, "exam", "floor", {"": tile}, &"exam", [&"floor"]):
		mi.lod_bias = 0.45
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mats := {
		"soil": Mats._shader_mat(HeroFloor.SOIL, {"soil_albedo": Mats.tex("mud_forest", "diff"), "litter_albedo": Mats.tex("leaves_forest_ground", "diff"),
			"litter_normal": Mats.tex("leaves_forest_ground", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "soil_normal": Mats.tex("mud_forest", "nor_gl")}),
		"bark": Mats._shader_mat(HeroFloor.BARK, {"albedo_tex": load(HeroFloor.TEX % "root_diff"), "normal_tex": load(HeroFloor.TEX % "root_nor"), "moss_albedo": Mats.tex("concrete_moss", "diff")}),
		"stones": Mats._shader_mat(Mats.ORGANIC, {"albedo_tex": load(HeroFloor.TEX % "stone_diff"), "normal_tex": load(HeroFloor.TEX % "stone_nor"), "moss_albedo": Mats.tex("concrete_moss", "diff"), "tint": Color(0.50, 0.475, 0.40), "tex_size": 0.5, "moss_amount": 0.12, "moss_tint": Color(0.30, 0.33, 0.15), "roughness": 0.85, "normal_strength": 1.6}),
	}
	var leaf := ShaderMaterial.new()
	leaf.shader = HeroFloor.LITTER
	leaf.set_shader_parameter("albedo_tex", load(HeroFloor.TEX % "leaves_diff"))
	leaf.set_shader_parameter("normal_tex", load(HeroFloor.TEX % "leaves_nor"))
	leaf.set_shader_parameter("map_tex", map)
	leaf.set_shader_parameter("map_rect", spread)
	var close := HeroFloor._leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.0, 0.98, 1.0, 0.76, 0.0])
	var far := HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	var bit := HeroFloor._crumb_mesh()
	var crumb := Mats._shader_mat(HeroFloor.CRUMB, {})
	for mi in Hero.place(b, "exam", "debris", mats, &"exam"):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		match String(mi.name).get_slice("_", 0):
			"leaves":
				HeroFloor._show(b, HeroFloor._leaves(mi.mesh, close), leaf, 0.0, NEAR, false)
				HeroFloor._show(b, HeroFloor._leaves(mi.mesh, far), leaf, NEAR, 0.0, false)
				mi.queue_free()
			"crumbs":
				HeroFloor._show(b, HeroFloor._crumbs(mi.mesh, bit), crumb, 0.0, 2.8, false)
				mi.queue_free()
	# What broke off the ceiling, the walls and the cabinet, where it landed.
	for file: String in ["fallen", "fallen_far"]:
		var fell := piece(file)
		fell.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		fell.custom_aabb = AABB(Vector3(0.1, 0.0, -0.8), Vector3(5.8, 0.4, 5.3))
		if file == "fallen":
			fell.visibility_range_end = 3.2
		else:
			fell.visibility_range_begin = 3.2
		b._put(fell)


## The corridor's leaf on a plant of this room's own (exam_ivy.py).
static func _ivy(b: Building) -> void:
	if b.for_baking:        # leaves move, so the baked light must not know them
		return
	var plant := load(DIR + "ivy.tres") as HeroIvy
	if plant == null:
		push_warning("Missing the exam room's ivy: run tools/models/exam_ivy.py")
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
	var room := AABB(Vector3(-1.2, -1.7, -2.8), Vector3(2.4, 3.2, 5.6))
	for c in plant.chunks.size() / 4:
		var mid := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		for side in 2:
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count == 0:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			if count < HeroIvy.FEW:
				HeroIvy._show(b, far, floats, blade, mid, room, 0.0, 0.0)
				continue
			HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, 0.4), blade, mid, room, 0.0, 3.0)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.4, 1.0), blade, mid, room, 0.0, 3.0)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, 0.8), blade, mid, room, 3.0, 0.0)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, 0.35), blade, mid, room, 0.0, 0.0).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	for mi in Hero.place(b, "exam", "ivy", {"stem": stem}, &"exam"):
		var bits := String(mi.name).split("_")      # stems_near_0
		mi.layers = Building.PLANT_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.custom_aabb = AABB(Vector3(int(bits[2]) * 2.0 - 0.2, 0.0, -0.9), Vector3(2.4, 3.1, 5.5))
		if bits[1] == "near":
			HeroIvy.lighter(mi)
			mi.visibility_range_end = 3.0
		else:
			mi.visibility_range_begin = 3.0


## What has taken root in the heap under the hole, where there is a little light, and the moss wherever
## water stands or runs: the sill of the hole, the foot of the corner, under the drip, the sink's waste.
static func _green(b: Building) -> void:
	for g: Array in [["fern_a", Vector3(0.46, 0.055, -0.46), 0.75, 0.4], ["fern_c", Vector3(0.86, 0.03, -0.24), 0.6, 2.1], ["fern_b", Vector3(0.24, 0.03, 0.12), 0.5, 4.0],
			["grass_b", Vector3(1.05, 0.02, -0.62), 0.8, 1.0], ["ivy_a", Vector3(0.62, 0.05, 0.05), 0.9, 3.0], ["ivy_c", Vector3(1.32, 0.012, -0.50), 0.8, 5.2], ["mushroom_a", Vector3(0.70, 0.05, -0.62), 0.9, 0.7]]:
		if Greens.mesh(g[0]) != null:
			Greens.put(b, g[0], Transform3D(Basis(Vector3.UP, g[3]).scaled(Vector3.ONE * float(g[2])), g[1]))
	for m: Array in [[Vector3(0.115, 1.42, -0.62), Vector3.RIGHT], [Vector3(0.12, 0.62, -0.50), Vector3.RIGHT], [Vector3(0.38, 0.95, -0.785), Vector3.BACK], [Vector3(0.72, 0.34, -0.785), Vector3.BACK],
			[Vector3(0.95, 0.04, -0.52), Vector3.UP], [Vector3(0.30, 0.09, -0.08), Vector3.UP], [Vector3(0.62, 0.075, -0.70), Vector3.UP], [Vector3(1.42, 0.008, 0.06), Vector3.UP], [Vector3(0.16, 0.03, 0.62), Vector3.UP],
			[Vector3(0.135, 0.02, 1.36), Vector3.UP], [Vector3(5.83, 0.02, 3.42), Vector3.UP], [Vector3(5.80, 0.02, 1.30), Vector3.UP], [Vector3(5.42, 0.008, 3.30), Vector3.UP], [Vector3(2.44, 0.02, -0.74), Vector3.UP]]:
		Greens.moss(b, m[0], m[1])
	for z: float in [-0.52, -0.33]:
		Greens.ledge(b, Vector3(0.112, 2.245, z), Vector3.RIGHT)
	for l: Array in [["lichen_a", Vector3(0.112, 1.75, 0.62), Vector3.RIGHT], ["lichen_b", Vector3(1.75, 2.2, -0.788), Vector3.BACK], ["lichen_c", Vector3(5.888, 1.25, 0.55), Vector3.LEFT]]:
		Greens.on(b, l[0], l[1], l[2])


static func _furniture(b: Building) -> void:
	_stand(b, "desk", DESK)
	_stand(b, "desk_things", [DESK[0] + Vector3(0, 0.7815, 0), DESK[1]])
	_stand(b, "couch", COUCH)
	_stand(b, "lamp", LAMP)
	_stand(b, "cabinet", CABINET, "cabinet")
	_stand(b, "scale", SCALE)
	_stand(b, "charts", CHARTS)
	_stand(b, "sink", SINK)
	_stand(b, "radiator", RADIATOR)
	_stand(b, "coat", COAT)
	_stand(b, "pendant", PENDANT)
	_stand(b, "switch", SWITCH).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_stand(b, "bin", BIN)
	DressKitchen._solid(b, Vector3(0.1, 0.0, 1.43), Vector3(0.29, 0.69, 2.17))
	DressKitchen._solid(b, Vector3(5.49, 0.0, 2.53), Vector3(5.75, 0.36, 2.79))
	DressKitchen._solid(b, Vector3(0.1, 0.0, 2.52), Vector3(0.75, 0.782, 3.92))
	DressKitchen._solid(b, Vector3(3.39, 0.0, -0.8), Vector3(4.61, 0.966, -0.2))
	DressKitchen._solid(b, Vector3(3.42, 0.966, -0.8), Vector3(4.58, 1.96, -0.45))
	DressKitchen._solid(b, Vector3(5.27, 0.0, -0.78), Vector3(5.66, 0.075, -0.2))
	DressKitchen._solid(b, Vector3(5.41, 0.07, -0.76), Vector3(5.51, 1.95, -0.66))
	DressKitchen._solid(b, Vector3(5.45, 0.62, 3.17), Vector3(5.9, 0.825, 3.73))
	b._blocker(Vector3(0.92, 0.0, 0.62), Vector3(2.86, 0.66, 1.32))                 # the couch
	b._blocker(Vector3(1.17, 0.0, 0.20), Vector3(1.43, 1.8, 0.46))                 # the lamp's foot and stem
	b._blocker(Vector3(4.28, 0.97, -0.45), Vector3(4.6, 1.95, 0.08), false)        # the cabinet's open door


## The drawer slides as it always did; it only looks like part of the cabinet.
static func drawer(d: Draggable) -> void:
	for c in d.get_children():
		if c is MeshInstance3D:
			d.remove_child(c)
			c.queue_free()
	var mi := piece("cabinet", "drawer")
	mi.layers = Building.MOVING_LAYER
	mi.lod_bias = WHOLE_BIAS
	d.add_child(mi)
	d.material = &"metal"
