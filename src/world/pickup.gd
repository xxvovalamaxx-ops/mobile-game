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


## The same spot, holding something else.
func become(id: StringName) -> void:
	item_id = id
	var was := get_child(0)
	remove_child(was)
	was.queue_free()
	var visual := Items.build_visual(id)
	add_child(visual)
	move_child(visual, 0)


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
