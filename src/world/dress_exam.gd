class_name DressExam
extends RefCounted
## The exam room: a doctor's room left in the middle of a day, and fifty years of
## rain through one corner of it. A few bricks fell out of the outer wall up there;
## the water came in after them, ran down both walls and along the laths, and
## everything else in the room follows from that.
## Shell, furniture and papers are made by tools/models/exam_*.py; this places them.

const DIR := "res://assets/models/own/exam/"
const NEAR := 2.3            ## Metres from the middle of a stretch of wall at which its fine mesh takes over.
const HOLE := Vector3(0.1, 2.42, -0.42)      ## Where the bricks are missing (HOLE in exam_shell.py).

## Where each thing stands: at, turned by. Nothing is quite square to anything.
const DESK := [Vector3(0.125, 0.0, 3.22), PI * 0.5 + 0.022]
const COUCH := [Vector3(1.86, 0.0, 0.98), 0.045]
const LAMP := [Vector3(1.30, 0.0, 0.33), -0.92]
const CABINET := [Vector3(4.0, 0.0, -0.8), 0.0]
const SCALE := [Vector3(5.46, 0.0, -0.755), -0.10]
const CHARTS := [Vector3(5.02, 0.0, -0.8), 0.0]
const SINK := [Vector3(5.9, 0.0, 3.45), -PI * 0.5]

static var _mats: Dictionary = {}
static var _scenes: Dictionary = {}


static func dress(b: Building) -> void:
	# A private run of luck, so nothing here reshuffles the rooms after it.
	var kept := b._rng.state
	b._rng.seed = 1966
	b._zone = &"exam"
	_shell(b)
	_furniture(b)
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
	b._put(mi)
	return mi


## The walls and the ceiling, each stretch twice: fine for your nose, coarse for across the room.
static func _shell(b: Building) -> void:
	var placed := Hero.place(b, "exam", "shell", {"walls": material(&"walls"), "lid": material(&"lid")}, &"exam", [&"wall", &"ceiling"])
	var boxes := {}
	for mi in placed:
		var stretch := String(mi.name).trim_suffix("_far")
		boxes[stretch] = (boxes[stretch] as AABB).merge(mi.mesh.get_aabb()) if boxes.has(stretch) else mi.mesh.get_aabb()
	for mi in placed:
		var called := String(mi.name)
		if called in ["skirting", "fillers"]:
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


## The flat boxes stay for collisions, sound and the light bake; without a bake they would also be drawn.
static func _clear_flat(b: Building) -> void:
	if b.for_baking:
		return
	var room := AABB(Vector3(0.0, 0.0, -1.0), Vector3(6.1, 3.2, 5.6))
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		if s.facade or not room.grow(0.02).encloses(AABB(lo, hi - lo)) or lo.y < -0.1:
			continue
		# Shared with the stairs and the corridor: those rooms bring their own faces once there is a bake.
		(s.mesh as MeshInstance3D).set_meta(&"exam_flat", true)


static func _furniture(b: Building) -> void:
	_stand(b, "desk", DESK)
	_stand(b, "desk_things", [DESK[0] + Vector3(0, 0.7815, 0), DESK[1]])
	_stand(b, "couch", COUCH)
	_stand(b, "lamp", LAMP)
	_stand(b, "cabinet", CABINET, "cabinet")
	_stand(b, "scale", SCALE)
	_stand(b, "charts", CHARTS)
	_stand(b, "sink", SINK)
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
	d.add_child(mi)
	d.material = &"metal"
