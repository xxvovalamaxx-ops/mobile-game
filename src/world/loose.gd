class_name Loose
extends RigidBody3D
## A thing nobody bolted down: a chair, an empty tin, a bottle stood in a
## doorway. Bump it and it moves, and how hard it lands decides how loud it is.
##
## Big things block the way and get shoved along (legs scraping). Small things
## are kicked by feet and never block. Noise counts against the player only
## while the player was the last to touch it.

const BIG := 1 << 7       # physics layer 8
const SMALL := 1 << 8     # physics layer 9
const HIT_CLIP := {&"metal": &"tin", &"glass": &"clink", &"wood": &"knock", &"plastic": &"knock", &"cloth": &"rustle"}

var material: StringName = &"wood"
var display_name := ""
var item_id: StringName = &""     # set: tapping it picks it up as that item
var small := false
var size := Vector3.ONE
var loud_scale := 1.0
var hits := 0                     # impacts heard so far (tests read this)

var _prev_velocity := Vector3.ZERO
var _prev_spin := Vector3.ZERO
var _player_until := -1.0    # the player set it moving: what it hits counts as their noise
var _quiet_until := 0.0
var _hit_cd := 0.0
var _scrape_cd := 0.0


## `visual` has its origin at the middle of its base; `round` gives it a
## cylinder to roll on instead of a box.
static func create(visual: Node3D, body_size: Vector3, mat: StringName, body_mass: float, is_small: bool, round: bool = false) -> Loose:
	var l := Loose.new()
	l.material = mat
	l.small = is_small
	l.size = body_size
	l.mass = body_mass
	l.collision_layer = SMALL if is_small else BIG
	l.collision_mask = 1 | (1 << 6) | BIG | SMALL
	l.contact_monitor = true
	l.max_contacts_reported = 4
	l.continuous_cd = is_small
	l.can_sleep = true
	var pm := PhysicsMaterial.new()
	pm.friction = 0.75
	pm.bounce = 0.28 if mat == &"metal" else 0.12
	l.physics_material_override = pm
	l.angular_damp = 0.6
	l.linear_damp = 0.05
	var cs := CollisionShape3D.new()
	if round:
		var cyl := CylinderShape3D.new()
		cyl.radius = maxf(body_size.x, body_size.z) * 0.5
		cyl.height = body_size.y
		cs.shape = cyl
	else:
		var box := BoxShape3D.new()
		box.size = body_size
		cs.shape = box
	# The body's origin is its centre so it tumbles properly.
	visual.position.y -= body_size.y * 0.5
	l.add_child(visual)
	l.add_child(cs)
	return l


func _ready() -> void:
	body_entered.connect(_on_hit)
	_quiet_until = Game.now() + 1.5


## Make it something the player can also pick up by tapping.
func as_item(id: StringName) -> Loose:
	item_id = id
	collision_layer |= 1 << 4
	return self


func label() -> String:
	if item_id != &"":
		return Items.display_name(item_id)
	return display_name


## Something walked into it. `velocity` is how fast that something was moving.
func shove(velocity: Vector3, by_player: bool, strength: float = 1.0) -> void:
	var flat := Vector3(velocity.x, 0.0, velocity.z)
	var speed := flat.length()
	if speed < 0.05:
		return
	var dir := flat / speed
	var rel := speed - linear_velocity.dot(dir)
	if rel <= 0.05:
		return
	if by_player:
		_player_until = Game.now() + 4.0
	sleeping = false
	var lift := 0.25 if small else 0.0
	apply_central_impulse((dir + Vector3.UP * lift) * rel * mass * strength)
	if small:
		apply_torque_impulse(Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * rel * mass * 0.01)
	if rel > 0.7 and _hit_cd <= 0.0:
		_sound(clampf(rel / 3.6, 0.1, 1.0))


func _physics_process(delta: float) -> void:
	_hit_cd -= delta
	_scrape_cd -= delta
	if sleeping:
		_prev_velocity = Vector3.ZERO
		return
	# Legs dragging across the floor.
	var flat := Vector3(linear_velocity.x, 0.0, linear_velocity.z).length()
	if not small and flat > 0.3 and absf(linear_velocity.y) < 0.4 and _scrape_cd <= 0.0 and get_contact_count() > 0 and Game.now() >= _quiet_until:
		_scrape_cd = 0.3
		var k := clampf(flat / 2.5, 0.15, 1.0)
		Sfx.play_at(&"scrape", global_position, lerpf(-20.0, -3.0, k), Sfx.rpitch(0.95, 0.15), 3.0)
		_emit(lerpf(8.0, 34.0, k) * loud_scale, &"scrape")
	_prev_velocity = linear_velocity
	_prev_spin = angular_velocity
	if global_position.y < -5.0:
		queue_free()


func _on_hit(body: Node) -> void:
	# Blame travels: a door the player swung, a bottle they threw, a tin they
	# kicked into this one.
	if body is Draggable and (body as Draggable).player_driven():
		_player_until = Game.now() + 4.0
	elif body is Thrown:
		_player_until = Game.now() + 4.0
	elif body is Loose and Game.now() < (body as Loose)._player_until:
		_player_until = maxf(_player_until, (body as Loose)._player_until)
	var speed := _prev_velocity.length() + _prev_spin.length() * maxf(size.y, 0.1) * 0.35
	if speed < 0.55 or _hit_cd > 0.0 or Game.now() < _quiet_until:
		return
	_sound(clampf(speed / 4.5, 0.1, 1.0))


func _sound(k: float) -> void:
	_hit_cd = 0.09
	hits += 1
	var clip: StringName = HIT_CLIP.get(material, &"clunk")
	var pitch := 1.0 if not small else 1.15
	Sfx.play_at(clip, global_position, lerpf(-18.0, 1.0, k), Sfx.rpitch(pitch, 0.18), 4.0)
	var loud: float = Items.IMPACT_LOUDNESS.get(material, 30.0) * k * loud_scale
	_emit(loud, &"impact")


## Everything it does is heard. It only counts as a noise in the world (one the
## hunter turns towards) when the player set it off: the hunter knows the
## sounds it makes itself.
func _emit(loud: float, kind: StringName) -> void:
	if Game.now() < _player_until:
		NoiseBus.emit_noise(global_position, loud, kind, self, true)
