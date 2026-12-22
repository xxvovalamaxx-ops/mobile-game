class_name Hung
extends Area3D
## Keeps a loose thing where it hangs, on a nail or a bed end, until something
## brushes against it. Then it is an ordinary loose thing, falling.

const REACH := 0.012      # how near is near enough to unhook it

var _thing: Loose


static func on(thing: Loose) -> void:
	var h := Hung.new()
	h._thing = thing
	h.collision_layer = 0
	h.collision_mask = 0xFFFFFFFF & ~(1 | (1 << 6))      # whatever moves, not the building
	h.monitorable = false
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = thing.size + Vector3.ONE * REACH * 2.0
	cs.shape = shape
	h.add_child(cs)
	thing.add_child(h)
	thing.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
	thing.freeze = true
	h.body_entered.connect(h._brushed)


func _brushed(body: Node) -> void:
	if body == _thing or not (body is RigidBody3D or body is CharacterBody3D):
		return
	_thing.freeze = false
	_thing.wake()
	queue_free()
