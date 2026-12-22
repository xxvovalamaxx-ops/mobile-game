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
	p.add_child(Items.build_visual(&"pack"))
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
