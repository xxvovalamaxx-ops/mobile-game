class_name CornerDrift
extends RefCounted
## Dirt, leaves, flakes and grit along the foot of the walls, thick in the corners and thinning
## out between them (tools/models/drifts.py). One mesh and one draw to a room, all of them in
## the same material, and nothing of it throws a shadow: it lies a finger high.

const DIR := "res://assets/models/own/drift/%s.glb"
const ROOMS: Array[StringName] = [&"lobby", &"corridor", &"exam", &"kitchen", &"store", &"stairs", &"upper", &"ward", &"flat_hall", &"flat_bed", &"flat_living"]

static var _mat: ShaderMaterial


static func material() -> ShaderMaterial:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = preload("res://src/shaders/drift.gdshader")
		_mat.set_shader_parameter(&"noise_tex", Mats.noise())
		_mat.set_shader_parameter(&"leaf_tex", load("res://assets/textures/corridor_floor/leaves_diff.png"))
	return _mat


static func build(b: Building) -> void:
	if b.for_baking:
		return
	var kept := b._zone
	for room in ROOMS:
		var scene := load(DIR % room) as PackedScene
		if scene == null:
			push_warning("No drift for %s: run tools/models/drifts.py" % room)
			continue
		var root := scene.instantiate()
		var from := root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
		var mi := MeshInstance3D.new()
		mi.name = "Drift_" + room
		mi.mesh = from.mesh
		mi.material_override = material()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.lod_bias = 2.0          # its levels of detail eat whole leaves
		root.free()
		b._zone = room
		b._put(mi)
	b._zone = kept
	if Extras.on(&"fallen"):
		Fallen.build(b)
