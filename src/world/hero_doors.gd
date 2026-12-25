class_name HeroDoors
extends RefCounted
## The corridor's joinery (tools/models/corridor_doors.py): casings and frames of
## all seven openings, an old door standing open into the exam room, one that has
## come off its top hinge in the passage under the walkway, and one that was shut
## for good. None has moved for fifty years: they are furniture. The two doors
## that work keep their leaf (door_leaf.gd) and only borrow the paint.

const WOOD := preload("res://src/shaders/hero_wood.gdshader")
const IRON := preload("res://src/shaders/hero_iron.gdshader")
const DIR := "res://assets/models/own/corridor/wood_%s.png"

## [size, middle, x axis, y axis, z axis] of the standing leaves, as the model
## script prints them.
const LEAVES := [
	[Vector3(1.042, 2.045, 0.045), Vector3(4.4084, 1.0385, 3.9924), Vector3(0.25881, 0.0075, 0.9659), Vector3(-0.00194, 0.99997, -0.00724), Vector3(-0.96593, 0.0, 0.25882)],
	[Vector3(1.042, 2.045, 0.045), Vector3(9.5887, 1.0324, 3.9493), Vector3(0.12185, 0.017, 0.9924), Vector3(0.12464, 0.99168, -0.03229), Vector3(-0.98469, 0.12763, 0.11872)],
]

## The project swaps to a coarser copy at three pixels of error; a chipped edge
## beside your cheek must hold out longer than that.
const NEAR_LOD := 4.0
const FAR_LOD := 2.0

static var _mats: Dictionary = {}


static func build(b: Building) -> void:
	for mi in Hero.place(b, "corridor", "doors", {"wood": paint(false), "iron": iron()}, &"corridor"):
		mi.lod_bias = NEAR_LOD if mi.name.begins_with("exam") or mi.name == &"lobby" else FAR_LOD
		mi.add_to_group(&"hero_doors")
	for leaf: Array in LEAVES:
		_stand(b, leaf)
	_iron(b)
	# The kitchen's and the storeroom's doors were painted out of the same tin.
	for id: StringName in [&"kitchen", &"store"]:
		var d: Draggable = b.doors.get(id)
		if d != null and d.has_node(^"Leaf"):
			(d.get_node(^"Leaf") as MeshInstance3D).material_override = paint(true)


# ---------------------------------------------------------------- the iron on it

## The same numbers as in corridor_doors.py: the long walls' faces, how far a frame
## stands into its opening, how high a leaf is hung.
const NORTH := 4.7
const SOUTH := 7.9
const WALL := 0.2
const SET := 0.0262
const LEAF_FOOT := 0.02
const EAST := Basis(Vector3.FORWARD, Vector3.UP, Vector3.RIGHT)       # iron that faces +X, -X, -Z
const WEST := Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT)
const TO_NORTH := Basis(Vector3.LEFT, Vector3.UP, Vector3.FORWARD)


## Hinges, knobs, plates and strikes (Iron) on the doors that stopped moving and in
## the openings that lost theirs. Each opening is one mesh; the marks are one for all.
static func _iron(b: Building) -> void:
	var marks: Array = []
	var back := NORTH - WALL
	var exam := Iron.Heap.new()
	_iron_leaf(exam, marks, LEAVES[0], 75.0, 41, [Iron.FAILING, Iron.RUSTED], Iron.RUSTED, [false, false])
	_iron_strike(exam, marks, Transform3D(EAST, Vector3(3.5 + SET, 0.98, back + 0.022)), Iron.RUSTED, 5)
	var passage := Iron.Heap.new()
	_iron_leaf(passage, marks, LEAVES[1], 83.0, 53, [Iron.RUSTED, -1], Iron.FAILING, [true, false])
	_iron_half(passage, marks, Transform3D(WEST, Vector3(9.6 - SET, Iron.HINGES_AT[1], back - 0.004)), Iron.FAILING, 59)
	var stairs := Iron.Heap.new()
	for k in 2:
		_iron_half(stairs, marks, Transform3D(WEST, Vector3(7.7 - SET, Iron.HINGES_AT[k], back - 0.004)), Iron.RUSTED, 61 + k)
	var lobby := Iron.Heap.new()
	for k in 2:
		_iron_half(lobby, marks, Transform3D(EAST, Vector3(3.5 + SET, Iron.HINGES_AT[k], SOUTH + WALL + 0.004)), [Iron.FAILING, Iron.RUSTED][k], 67 + k)
	_iron_strike(lobby, marks, Transform3D(WEST, Vector3(4.6 - SET, 0.98, SOUTH + WALL - 0.022)), Iron.FAILING, 7)
	# The one that was shut for good opened this way: both plates lie flat in sight, the barrel in the gap.
	var blind := Iron.Heap.new()
	for k in 2:
		Iron.hang_hinge(blind, blind, marks, marks, Transform3D(TO_NORTH, Vector3(6.6 + SET + 0.00775, Iron.HINGES_AT[k], SOUTH - 0.0194 - Iron.THICK * Iron.MM)),
				[Iron.FAILING, Iron.RUSTED][k], 71 + k, PI, -1.0)
	_iron_knob(blind, marks, Transform3D(TO_NORTH, Vector3(7.6098, 1.018, SOUTH - 0.0195)), Iron.FAILING, 73, -1.0, true)
	var all := {"exam": exam, "passage": passage, "stairs": stairs, "lobby": lobby, "blind": blind}
	b._zone = &"corridor"
	for id: String in all:
		_show(b, Iron._still("iron_" + id, all[id]))
	_show(b, Iron.stains(marks, 3))


static func _show(b: Building, mi: MeshInstance3D) -> void:
	mi.add_to_group(&"hero_doors")
	b._put(mi)


## One of LEAVES, standing open by `turn` degrees. hinges: the state of the lower and the upper one, -1 torn
## off its frame. bare: front and back, whether somebody took the knob.
static func _iron_leaf(heap: Iron.Heap, marks: Array, leaf: Array, turn: float, seed: int, hinges: Array, state: int, bare: Array) -> void:
	var size: Vector3 = leaf[0]
	var place := Transform3D(Basis(leaf[2], leaf[3], leaf[4]).orthonormalized(), leaf[1])       # +X the hinged edge, +Z the front
	var knob := Vector3(-size.x * 0.5 + 0.060, 1.0 - size.y * 0.5, size.z * 0.5)
	_iron_knob(heap, marks, place * Transform3D(Basis.IDENTITY, knob), state, seed, -1.0, bare[0])
	_iron_knob(heap, marks, place * Transform3D(Basis(Vector3.UP, PI), knob * Vector3(1, 1, -1)), state, seed + 1, 1.0, bare[1])
	# The lock's own plate in the free edge, and its tongue.
	var edge := place * Transform3D(WEST, Vector3(-size.x * 0.5, knob.y - 0.02, 0.0))
	Iron._pour(Iron.strike_heap(Iron.RUSTED, seed + 2), heap, edge * Transform3D(Basis.from_scale(Vector3(0.74, 1, 1)), Vector3.ZERO))
	heap.put("tongue", edge * Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT) * Basis.from_scale(Vector3(0.6, 1, 0.8)), Vector3(-0.002, 0.004, 0.0)), Color(0.1, 0.5, 0.0, 0.3))
	marks.append(Iron._mark(Vector2.ZERO, Vector2(11, 67), Iron.RUSTED, 0.7, edge, Vector2(-22, 22)))
	for k in 2:
		var at := place * Transform3D(EAST, Vector3(size.x * 0.5 + Iron.THICK * Iron.MM, Iron.HINGES_AT[k] - LEAF_FOOT - size.y * 0.5, -size.z * 0.5 - 0.003))
		var torn: bool = hinges[k] < 0
		Iron.hang_hinge(heap, null if torn else heap, marks, marks, at, Iron.FAILING if torn else hinges[k], seed + 3 + k, deg_to_rad(turn), -1.0, Vector2(-48, 52))


static func _iron_knob(heap: Iron.Heap, marks: Array, at: Transform3D, state: int, seed: int, hand: float, bare: bool) -> void:
	for part in Iron.knob_heaps(state, seed, &"keyplate", hand, bare):
		Iron._pour(part, heap, at)
	marks.append_array(Iron.plate_marks(state, at))


static func _iron_strike(heap: Iron.Heap, marks: Array, at: Transform3D, state: int, seed: int) -> void:
	Iron._pour(Iron.strike_heap(state, seed), heap, at)
	marks.append(Iron._mark(Vector2.ZERO, Vector2(15, 67), state, 0.8, at))


static func _iron_half(heap: Iron.Heap, marks: Array, at: Transform3D, state: int, seed: int) -> void:
	var out := at * Transform3D(Basis.IDENTITY, Vector3(0, 0, Iron.THICK * Iron.MM))
	Iron._pour(Iron.hinge_heaps(state, seed, PI, -1.0, true)[1], heap, out)
	marks.append(Iron._mark(Vector2(22.5, 0), Vector2(18, 55), state, 1.0, at, Vector2(-4, 54)))


# ---------------------------------------------------------------- materials

static func paint(planar: bool) -> ShaderMaterial:
	if not _mats.has(planar):
		_mats[planar] = Mats._shader_mat(WOOD, {"plank_tex": load(DIR % "albedo"), "plank_normal": load(DIR % "normal"), "coat_tex": load(DIR % "coat"), "planar": planar})
	return _mats[planar]


static func iron() -> ShaderMaterial:
	if not _mats.has(&"iron"):
		_mats[&"iron"] = Mats._shader_mat(IRON, {"albedo_tex": Mats.tex("rusty_metal_sheet", "diff"), "normal_tex": Mats.tex("rusty_metal_sheet", "nor_gl")})
	return _mats[&"iron"]


## Something solid where the leaf is, for whoever walks into it.
static func _stand(b: Building, leaf: Array) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.transform = Transform3D(Basis(leaf[2], leaf[3], leaf[4]).orthonormalized(), leaf[1])
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = leaf[0]
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b.add_child(body)
