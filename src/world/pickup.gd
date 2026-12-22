class_name Pickup
extends StaticBody3D
## A lootable thing sitting in the world. Tap it to take it.
## A Pickup with `pack_items` set is the player's dropped pack.

const LAYER := 1 << 4   # physics layer 5: interact rays only

var item_id: StringName
var pack_items: Array[StringName] = []
var is_pack := false


static func create(id: StringName) -> Pickup:
	var p := Pickup.new()
	p.item_id = id
	p.collision_layer = LAYER
	p.collision_mask = 0
	p.add_child(Items.build_visual(id))
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.11
	shape.shape = sphere
	shape.position = Vector3(0, 0.07, 0)
	p.add_child(shape)
	return p


static func create_pack(items: Array[StringName]) -> Pickup:
	var p := Pickup.new()
	p.is_pack = true
	p.pack_items = items.duplicate()
	p.collision_layer = LAYER
	p.collision_mask = 0
	var body := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.34, 0.42, 0.2)
	body.mesh = mesh
	body.material_override = Mats.get_mat(&"cloth")
	body.position = Vector3(0, 0.21, 0)
	body.rotation = Vector3(0.25, 0.4, 0.1)
	p.add_child(body)
	var flap := MeshInstance3D.new()
	var flap_mesh := BoxMesh.new()
	flap_mesh.size = Vector3(0.36, 0.08, 0.22)
	flap.mesh = flap_mesh
	flap.material_override = Mats.flat(Color(0.2, 0.17, 0.12), 0.9)
	flap.position = Vector3(0, 0.4, 0.02)
	flap.rotation = Vector3(0.25, 0.4, 0.1)
	p.add_child(flap)
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.45, 0.5, 0.35)
	shape.shape = box
	shape.position = Vector3(0, 0.25, 0)
	p.add_child(shape)
	return p


func label() -> String:
	if is_pack:
		return "Your pack"
	return Items.display_name(item_id)


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func _init() -> void:
	add_to_group(SaveGame.GROUP)


func to_save() -> Dictionary:
	var d := {"item": item_id, "at": global_transform}
	if is_pack:
		d["pack"] = pack_items.duplicate()
	return d


func from_save(d: Dictionary) -> void:
	global_transform = SaveFile.field(d, "at", global_transform)
