class_name Thrown
extends RigidBody3D
## An item in flight. What happens on impact comes from its material and tags:
## fragile glass shatters (very loud, leaves shards to crunch on), anything else
## clunks and can be picked up again.

var item_id: StringName
var _prev_velocity := Vector3.ZERO
var _rest_time := 0.0
var _hits := 0


static func create(id: StringName) -> Thrown:
	var t := Thrown.new()
	t.item_id = id
	t.collision_layer = 1 << 5
	t.collision_mask = 1
	t.mass = 0.5
	t.contact_monitor = true
	t.max_contacts_reported = 4
	t.continuous_cd = true
	var visual := Items.build_visual(id)
	visual.position = Vector3(0, -0.08, 0)
	t.add_child(visual)
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.06
	shape.shape = sphere
	t.add_child(shape)
	return t


func _ready() -> void:
	body_entered.connect(_on_hit)
	angular_velocity = Vector3(randf_range(-6, 6), randf_range(-3, 3), randf_range(-6, 6))


func _physics_process(delta: float) -> void:
	_prev_velocity = linear_velocity
	if linear_velocity.length() < 0.25:
		_rest_time += delta
		if _rest_time > 0.6:
			_settle()
	else:
		_rest_time = 0.0
	if global_position.y < -5.0:
		queue_free()


func _on_hit(_body: Node) -> void:
	var speed := _prev_velocity.length()
	if speed < 1.0:
		return
	_hits += 1
	var d := Items.def(item_id)
	var material: StringName = d.get("material", &"wood")
	var k := clampf(speed / 8.0, 0.2, 1.0)
	if Items.has_tag(item_id, &"fragile") and speed > 4.0:
		Sfx.play_at(&"glass_smash", global_position, 2.0, Sfx.rpitch(), 5.0)
		NoiseBus.emit_noise(global_position, 85.0, &"smash", self, true)
		if Game.building != null:
			Game.building.add_glass_patch(global_position, 0.75)
		queue_free()
		return
	var loud: float = Items.IMPACT_LOUDNESS.get(material, 30.0) * k
	Sfx.play_at(&"clunk", global_position, lerpf(-14.0, 0.0, k), Sfx.rpitch(1.0, 0.15), 4.0)
	NoiseBus.emit_noise(global_position, loud, &"impact", self, true)


## Once it stops rolling it becomes loot again.
func _settle() -> void:
	var parent := get_parent()
	if parent != null:
		var p := Pickup.create(item_id)
		parent.add_child(p)
		p.global_position = global_position - Vector3(0, 0.05, 0)
	queue_free()
