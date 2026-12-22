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
	# The kitchen's and the storeroom's doors were painted out of the same tin.
	for id: StringName in [&"kitchen", &"store"]:
		var d: Draggable = b.doors.get(id)
		if d != null and d.has_node(^"Leaf"):
			(d.get_node(^"Leaf") as MeshInstance3D).material_override = paint(true)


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
