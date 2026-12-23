class_name Thrown
extends RigidBody3D
## An item in flight. What happens on impact comes from its material and tags:
## fragile glass shatters (very loud, leaves shards to crunch on), anything else
## clatters off as a loose thing: it rolls, it can be kicked, it can be taken.

const LAYER := 1 << 5
const SMASH_SPEED := 4.0     # m/s: a gentler landing and even glass survives it

var item_id: StringName
var _prev_velocity := Vector3.ZERO
var _done := false


static func create(id: StringName) -> Thrown:
	var t := Thrown.new()
	t.item_id = id
	t.collision_layer = LAYER
	t.collision_mask = 1 | Loose.BIG | Loose.SMALL | Loose.HUNTER
	t.mass = Loose.item_mass(id)
	t.contact_monitor = true
	t.max_contacts_reported = 4
	t.continuous_cd = true
	var visual := Items.build_visual(id)
	var size := Loose.bounds(visual)
	visual.position.y = -size.y * 0.5
	t.add_child(visual)
	var shape := CollisionShape3D.new()
	shape.shape = Loose.shape_for(size, Loose.is_round(id))
	t.add_child(shape)
	return t


func _ready() -> void:
	body_entered.connect(_on_hit)
	# End over end, the way things leave a hand.
	angular_velocity = Vector3(randf_range(-9, -5), randf_range(-3, 3), randf_range(-2, 2))


func _physics_process(_delta: float) -> void:
	_prev_velocity = linear_velocity
	if global_position.y < -5.0:
		queue_free()


func _on_hit(body: Node) -> void:
	if _done:
		return
	_done = true
	if body is Hunter:
		(body as Hunter).struck(_prev_velocity, mass)
	elif body is Still:
		(body as Still).knock.call_deferred(global_position, _prev_velocity, true)
	var soft := Matter.softness(body, global_position)
	var speed := _prev_velocity.length() * (1.0 - soft * 0.75)
	var d := Items.def(item_id)
	if Items.has_tag(item_id, &"fragile") and speed > SMASH_SPEED:
		Sfx.play_at(&"glass_smash", global_position, 2.0, Sfx.rpitch(), 5.0)
		NoiseBus.emit_noise(global_position, 85.0, &"smash", self, true)
		var half := Loose.bounds(get_child(0)).y * 0.5
		Shatter.burst(item_id, global_transform * Transform3D(Basis.IDENTITY, Vector3(0, -half, 0)), _prev_velocity, linear_velocity - _prev_velocity)
		queue_free()
		return
	if speed > 1.0:
		var k := clampf(speed / 8.0, 0.2, 1.0)
		var loud: float = Items.IMPACT_LOUDNESS.get(d.get("material", &"wood"), 30.0) * k * (1.0 - soft * 0.9)
		Sfx.play_at(Loose.HIT_CLIP.get(d.get("material", &"wood"), &"clunk"), global_position, lerpf(-14.0, 0.0, k), Sfx.rpitch(1.0, 0.15), 4.0)
		NoiseBus.emit_noise(global_position, loud, &"impact", self, true)
	_land.call_deferred()


## From here on it is one more thing lying about.
func _land() -> void:
	if Game.building != null and is_inside_tree():
		var l := Loose.from_item(item_id)
		l.blame_player(8.0)
		Game.building.add_child(l)
		Game.building.loose.append(l)
		l.global_transform = global_transform
		l.linear_velocity = linear_velocity
		l.angular_velocity = angular_velocity
	queue_free()


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func _init() -> void:
	add_to_group(SaveGame.GROUP)


func to_save() -> Dictionary:
	return {"item": item_id, "at": global_transform, "move": linear_velocity, "turn": angular_velocity}


func from_save(d: Dictionary) -> void:
	global_transform = SaveFile.field(d, "at", global_transform)
	linear_velocity = SaveFile.field(d, "move", Vector3.ZERO)
	angular_velocity = SaveFile.field(d, "turn", Vector3.ZERO)
	_prev_velocity = linear_velocity
