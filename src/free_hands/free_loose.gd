class_name FreeLoose
extends Loose
## A loose thing that can be carried, stacked and set against a door, and that feels what lies on it
## and what it lands on. What it can be made to do follows from the rules in matter.gd.

const LOOK_AROUND := 0.4      # s between looks at which room it is in and who could see it
const OUT_OF_SIGHT := 14.0    # m from the player: nothing further off is worth simulating for long
const RESTLESS := 12.0        # s awake, and hardly moving: enough
const HUNTER := 1 << 2
const TILT := 0.02            # m: moved this far, what only lay on it as loot falls off
const JAM_SLIP := 0.36        # m: dragged this far, it no longer holds the door it was set against
const CLIP := {&"china": &"clink", &"stone": &"knock", &"paper": &"rustle", &"card": &"rustle", &"organic": &"rustle"}      # besides HIT_CLIP
const LOUD := {&"china": 46.0, &"stone": 44.0, &"card": 12.0}                 # besides Items.IMPACT_LOUDNESS

## What it takes up, for asking what is in its way. A hollow box is made of several shapes: then it is
## the box round them, which itself touches nothing.
var shape_node: CollisionShape3D:
	get:
		if not is_instance_valid(shape_node) or shape_node.get_parent() != self:
			shape_node = _whole_shape()
		return shape_node
var carried := false              # in somebody's hands: it weighs on nothing
var hauled := false               # dragged by one end: the legs do not push it as well
var jam_door: FreeDoor            # the door it was set against on purpose
var jam_hold := 0.0               # and the newtons that adds

var _jam_at := Vector3.ZERO
var _leans := false               # caught between the floor and a handle, which is what keeps it at that angle
var _awake := 0.0
var _look := 0.0
var _far := false
var _strike_until := -1.0
var _stirred_on := -1
var _rest_at := Vector3.INF        # where it last lay still; INF once it has shed what lay on it


func _ready() -> void:
	if not MATTER.has(material):
		var made := Matter.of(material)
		physics_material_override.friction = made.friction
		physics_material_override.bounce = made.bounce
		center_of_mass = Vector3(0.0, -size.y * float(made.low), 0.0)
	super()
	_rest_at = global_position


func _whole_shape() -> CollisionShape3D:
	var all: Array[CollisionShape3D] = []
	for c in get_children():
		if c is CollisionShape3D and not c.is_queued_for_deletion():
			all.append(c)
	if all.size() == 1:
		return all[0]
	var round_it := CollisionShape3D.new()
	round_it.shape = shape_for(size, false)
	round_it.disabled = true
	add_child(round_it)
	return round_it


## The points of its outline, seen from its middle.
func outline() -> PackedVector3Array:
	var hull := shape_node.shape as ConvexPolygonShape3D
	if hull != null:
		return hull.points
	var out: PackedVector3Array = []
	for x: float in [-0.5, 0.5]:
		for y: float in [-0.5, 0.5]:
			for z: float in [-0.5, 0.5]:
				out.append(size * Vector3(x, y, z))
	return out


## The turn about its own up axis that puts its high side, the back of a chair,
## at +Z. Nothing to turn when it is the same height all round.
func back_turn() -> float:
	var high := Vector3.ZERO
	var n := 0
	for p in outline():
		if p.y > size.y * 0.3:
			high += p
			n += 1
	high.y = 0.0
	if n == 0 or high.length() / n < maxf(size.x, size.z) * 0.12:
		return 0.0
	return -atan2(high.x, high.z)


## Things settling into place as the building is put up are nobody's noise. This
## one was put here later: it is heard from the start.
func hear() -> void:
	_quiet_until = 0.0


# ------------------------------------------------------------ pushed, woken, put to rest

## What somebody holds is not in anybody's way, and legs only shift what they are stronger than.
func shove(velocity: Vector3, by_player: bool, strength: float = 1.0) -> void:
	if carried or (hauled and by_player):
		return
	if by_player and not small:
		velocity *= Matter.give(Matter.drag(self), Matter.HAND)
	super(velocity, by_player, strength)


func wake() -> void:
	var slept := sleeping
	if slept:
		_rest_at = global_position
	super()
	if slept and not small:
		_stirred.call_deferred()


func _on_sleep_changed() -> void:
	super()
	_awake = 0.0
	_rest_at = global_position
	if sleeping:
		_settle.call_deferred()
	elif not small:
		_stirred.call_deferred()


## It has begun to move: what stood on it feels that.
func _stirred() -> void:
	# Once a step is enough: two things that touch would wake each other for ever.
	if not is_inside_tree() or _smashed or freeze or _stirred_on == Engine.get_physics_frames():
		return
	_stirred_on = Engine.get_physics_frames()
	# Whoever moved what it stood on has moved this too.
	if not blamed():
		for o in Matter._against(self, Vector3.DOWN * 0.04):
			if o.blamed():
				blame_player(4.0)
	Matter.unsettle(self, false)


## Thrown: until it has hit something, it can hit the hunter as well.
func strike() -> void:
	collision_mask |= HUNTER
	continuous_cd = true
	_strike_until = Game.now() + 2.0


func _spent() -> void:
	_strike_until = -1.0
	collision_mask &= ~HUNTER
	continuous_cd = small


## At rest it belongs to the room it lies in, and is only drawn with that room.
func _settle() -> void:
	var b := Game.building
	if b == null or not is_inside_tree() or not sleeping or carried or _smashed:
		return
	var home: Node3D = b._zones.get(b.zone_of(b.graph.room_at(global_position)))
	if home != null and home != get_parent():
		_move_to(home)
		sleeping = true
		set_physics_process(false)


## Between rooms it is nobody's, and always drawn.
func leave_room() -> void:
	if Game.building != null and get_parent() != Game.building and is_inside_tree():
		_move_to(Game.building)


func _move_to(parent: Node) -> void:
	var v := linear_velocity
	var w := angular_velocity
	reparent(parent)
	linear_velocity = v
	angular_velocity = w


## Now and then while it moves: is it still in the room that draws it, and is
## anybody near enough to see or hear it?
func _look_about() -> void:
	if _strike_until > 0.0 and Game.now() > _strike_until:
		_spent()
	var b := Game.building
	if b != null and get_parent() != b and get_parent() != b._zones.get(b.zone_of(b.graph.room_at(global_position))):
		leave_room.call_deferred()
	if jam_door != null and (not is_instance_valid(jam_door) or global_position.distance_to(_jam_at) > JAM_SLIP):
		free_jam()
	var p := Game.player
	var far := p != null and is_instance_valid(p) and global_position.distance_squared_to(p.global_position) > OUT_OF_SIGHT * OUT_OF_SIGHT
	if far != _far:
		_far = far
		linear_damp = 1.6 if far else 0.05
	if _awake > RESTLESS and get_contact_count() > 0 and linear_velocity.length() < 0.12:
		linear_velocity = Vector3.ZERO
		angular_velocity = Vector3.ZERO
		sleeping = true


func _physics_process(delta: float) -> void:
	_awake += delta
	if not small and _rest_at.is_finite() and global_position.distance_squared_to(_rest_at) > TILT * TILT:
		_rest_at = Vector3.INF
		Matter.shed.call_deferred(self, blamed())
	_look -= delta
	if _look <= 0.0 and not carried:
		_look = LOOK_AROUND
		_look_about()
	super(delta)


func _update_roll(delta: float, touching: bool) -> void:
	super(delta, touching)
	if _far and touching:
		angular_damp = CRAWL_DAMP


# ------------------------------------------------------------ set against a door

## Set against a door on purpose: from now on it holds more than it weighs. One that leans is caught
## under the handle and does not drop back on its feet until the door is gone from it.
func jam(door: FreeDoor, newtons: float, leans: bool = false) -> void:
	free_jam()
	if newtons <= 0.0:
		return
	jam_door = door
	jam_hold = newtons
	_jam_at = global_position
	_leans = leans
	if leans:
		freeze = true
		set_physics_process(false)
	door.wedges.append(self)


## Pushed along by the door it is wedged against, still wedged, until it has come too far.
func dragged(to: Transform3D) -> void:
	var by := to.origin - global_position
	global_transform = to
	if not freeze:
		linear_velocity = Vector3.ZERO
		angular_velocity = Vector3.ZERO
		wake()
	if Game.now() >= _next_scrape:
		_next_scrape = Game.now() + 0.3
		Sfx.play_at(&"scrape", global_position, -5.0, Sfx.rpitch(0.85, 0.12), 4.0)
		_emit(24.0 * loud_scale, &"scrape")
	if global_position.distance_to(_jam_at) > JAM_SLIP:
		_slip.call_deferred(by.normalized())


## The foot goes from under it, and over it goes.
func _slip(way: Vector3) -> void:
	if jam_door == null:
		return
	free_jam()
	Sfx.play_at(&"pop", global_position, -2.0, Sfx.rpitch(0.8), 5.0)
	_emit(40.0 * loud_scale, &"impact")
	apply_central_impulse(way * mass * 1.4)
	apply_torque_impulse(Vector3.UP.cross(way) * mass * 0.35)


func free_jam() -> void:
	if jam_door != null and is_instance_valid(jam_door):
		jam_door.wedges.erase(self)
	jam_door = null
	jam_hold = 0.0
	if _leans:
		_leans = false
		freeze = false
		wake()


## What it holds shut, for whoever keeps the run: the door by its name.
func jam_state() -> Dictionary:
	if jam_door == null or not is_instance_valid(jam_door):
		return {}
	return {"door": String(Game.building.doors.find_key(jam_door)), "hold": jam_hold, "leans": _leans}


func restore_jam(d: Dictionary) -> void:
	free_jam()
	var door: Draggable = Game.building.doors.get(StringName(SaveFile.field(d, "door", "")))
	if door is FreeDoor:
		jam(door, SaveFile.field(d, "hold", 0.0), SaveFile.field(d, "leans", false))


# ------------------------------------------------------------ landing

func _on_hit(body: Node) -> void:
	set_physics_process(true)
	# Blame travels: a door the player swung, a bottle they threw, a tin they
	# kicked into this one.
	if body is Draggable and (body as Draggable).player_driven():
		blame_player(4.0)
	elif body is Thrown:
		blame_player(4.0)
	elif body is Loose and (body as Loose).blamed():
		_player_until = maxf(_player_until, (body as Loose)._player_until)
	if body is Hunter and _strike_until > 0.0:
		Brawn.struck(body as Hunter, _prev_velocity, mass)
	if _strike_until > 0.0:
		_spent.call_deferred()
	if body is Still and _prev_velocity.length() > 1.0:
		(body as Still).knock.call_deferred(global_position, _prev_velocity, blamed())
	# What counts is how much the hit changed, not how fast it was going: a tin
	# rolling on to the next slab has not hit anything.
	var soft := Matter.softness(body, global_position)
	var jolt := (linear_velocity - _prev_velocity).length() * (1.0 - soft * 0.75)
	if brittle() and jolt > SMASH_JOLT:
		_smash()
		return
	var speed := jolt + (angular_velocity - _prev_spin).length() * maxf(size.y, 0.1) * 0.35
	if speed < 0.55 or Game.now() < maxf(_next_hit, _quiet_until):
		return
	_sound(clampf(speed / 4.5, 0.1, 1.0), soft)


## Glass and china break, whatever they were made into.
func brittle() -> bool:
	return Matter.of(material).get("brittle", false)


## Caught between two things that are both stronger than glass.
func crush() -> void:
	_smash.call_deferred()


func _smash() -> void:
	if _smashed or not is_inside_tree():
		return
	free_jam()
	if item_id != &"":
		super()
		return
	# A jar nobody can put in a pack breaks like one that can, without the fruit.
	_smashed = true
	hits += 1
	Sfx.play_at(&"glass_smash", global_position, 1.0, Sfx.rpitch(), 5.0)
	_emit(lerpf(58.0, 85.0, clampf(mass / 0.45, 0.0, 1.0)), &"smash")
	FreeShatter.plain(&"bottle" if size.y > 0.2 else &"jar_peaches", global_transform * Transform3D(Basis.IDENTITY, Vector3(0, -size.y * 0.5, 0)), _prev_velocity, linear_velocity - _prev_velocity, material == &"china")
	if Game.building != null:
		Game.building.loose.erase(self)
	queue_free()


## `soft` is how much of it whatever it hit has swallowed.
func _sound(k: float, soft: float = 0.0) -> void:
	_next_hit = Game.now() + 0.09
	hits += 1
	var clip: StringName = HIT_CLIP.get(material, CLIP.get(material, &"clunk")) if soft < 0.6 else &"rustle"
	var pitch := (1.0 if not small else 1.15) / lerpf(1.0, Matter.heft(mass), 0.4)
	Sfx.play_at(clip, global_position, lerpf(-18.0, 1.0, k) - soft * 14.0, Sfx.rpitch(pitch, 0.18), 4.0)
	var loud: float = LOUD.get(material, Items.IMPACT_LOUDNESS.get(material, 30.0)) * k * loud_scale * Matter.heft(mass) * (1.0 - soft * 0.9)
	_emit(loud, &"impact")


# ------------------------------------------------------------ kept between sessions

func to_save() -> Dictionary:
	var d := super()
	d["jam"] = jam_state()
	return d


func from_save(d: Dictionary) -> void:
	super(d)
	restore_jam(SaveFile.field(d, "jam", {}))      # what it was set against, by the door's name
