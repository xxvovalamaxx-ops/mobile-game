class_name Carry
extends RefCounted
## The player's hands, once they have hold of something loose.
##
## What fits one hand is held beside the torch. What does not takes both arms: you
## are slower, you cannot run, and the torch points off to the side. What is too
## heavy to lift can be dragged by one end for as long as the finger stays on it.
##
## The thing stays a body the whole time. It is pulled to where the hands are and
## never put there, so it knocks on door frames, is heard doing it, and slips
## away when it is caught on something.

const LIFT_MOST := 12.0        # kg: more than this is dragged, not lifted
const LIFT_LONGEST := 2.2      # m: a drip stand goes through a door upright, a wardrobe does not
const ONE_HAND := 1.6          # kg, and
const ONE_HAND_SIZE := 0.36    # m: more than either needs both arms
const HAUL_SPEED := 1.3        # m/s
const PLACE_REACH := 2.7       # m
const THROW_WORK := 21.0       # joules in a throw: a bottle flies, a chair barely does
const THROW_FASTEST := 9.5     # m/s

var held: FreeLoose                # lifted
var hauled: FreeLoose              # dragged along the floor
var aside := 0.0               # 0..1: how far the torch has moved out of the way

var _p: FreePlayer
var _since := 0.0
var _turned := 0.0             # which way round it is held, against the view
var _grip := Vector3.ZERO      # hauling: where it was when you took hold, seen from you
var _placing := false          # being put down with care
var _spot := Transform3D.IDENTITY
var _placing_for := 0.0
var _door: FreeDoor           # and the door it is being set against
var _door_hold := 0.0
var _door_leans := false
var _clearing: Array[FreeLoose] = []   # let go of, but not clear of the body yet
var _winding := 0.0            # seconds until a throw leaves the hand
var _taught := {}


func _init(player: FreePlayer) -> void:
	_p = player


func busy() -> bool:
	return held != null or hauled != null


func both_hands() -> bool:
	return held != null and is_instance_valid(held) and needs_both(held)


static func needs_both(l: FreeLoose) -> bool:
	return l.mass > ONE_HAND or maxf(l.size.x, maxf(l.size.y, l.size.z)) > ONE_HAND_SIZE


## With whatever is piled on it: the lowest box is dragged from under the others.
static func too_much(l: FreeLoose) -> bool:
	return Matter.burden(l) > LIFT_MOST or maxf(l.size.x, maxf(l.size.y, l.size.z)) > LIFT_LONGEST


## Take hold of a thing: &"carry" when it is up in the hands, &"haul" when it is
## too heavy for that and only moves while you hold on, &"" when there is nothing
## to take or the hands are full.
func take(node: Node3D) -> StringName:
	if busy():
		return &""
	var l := node as FreeLoose
	if node is Pickup and not (node as Pickup).is_pack:
		l = Matter.loosen(node as Pickup)
	if l == null:
		return &""
	l.blame_player(4.0)
	l.free_jam()
	for c in l.get_children():
		if c is Hung:           # off its nail
			c.queue_free()
	l.freeze = false            # or off its hook
	_since = 0.0
	if too_much(l):
		hauled = l
		l.hauled = true
		Matter.unsettle(l)
		_grip = _p.global_basis.inverse() * (l.global_position - _p.global_position)
		_turned = angle_difference(_p.rotation.y, l.global_rotation.y)
		l.wake()
		_teach(&"haul", "Too heavy to lift. Hold on and walk")
		return &"haul"
	held = l
	l.carried = true
	Matter.unsettle(l)
	l.leave_room()
	l.wake()
	l.can_sleep = false
	l.gravity_scale = 0.0
	l.add_collision_exception_with(_p)
	_p.add_collision_exception_with(l)
	_clearing.erase(l)
	_placing = false
	# Held the way it stood, as seen from here; a thing on its side is righted.
	# One hand closes round the narrow way.
	_turned = angle_difference(_p.rotation.y, _yaw_of(l.global_basis))
	if not needs_both(l):
		_turned = 0.0 if l.size.x <= l.size.z else PI * 0.5
	_winding = 0.0
	_dress(l, true)
	_p.reach_for(l.global_position)
	Sfx.play_at(&"rustle", l.global_position, -20.0, Sfx.rpitch(1.1))
	_teach(&"carry", "Tap where it should stand")
	return &"carry"


## Said once each: how it is put down, and how the heavy ones move.
func _teach(what: StringName, words: String) -> void:
	if not _taught.has(what):
		_taught[what] = true
		Game.say(words)


## Which way it faces when it is stood up.
static func _yaw_of(b: Basis) -> float:
	var ahead := b.z
	if absf(ahead.y) > 0.8:
		ahead = b.x.rotated(Vector3.UP, PI * 0.5)
	return atan2(ahead.x, ahead.z)


## How much of a walk is left with this in the hands.
func slow(speed: float) -> float:
	if hauled != null and is_instance_valid(hauled):
		return minf(speed, HAUL_SPEED) * maxf(Matter.give(Matter.drag(hauled), Matter.HAND), 0.3)
	if both_hands():
		var load := clampf(held.mass / LIFT_MOST, 0.0, 1.0)
		return minf(speed, 2.2) * lerpf(0.9, 0.5, load)
	return speed


# ------------------------------------------------------------ every step

func tick(delta: float) -> void:
	aside = move_toward(aside, 1.0 if both_hands() else 0.0, delta * 3.5)
	if not _clearing.is_empty():
		_clear_away()
	_since += delta
	if held != null:
		if not is_instance_valid(held):
			held = null
			return
		_hold(delta)
	elif hauled != null:
		if not is_instance_valid(hauled):
			hauled = null
			return
		_haul(delta)


func _hold(delta: float) -> void:
	var l := held
	l.blame_player(4.0)
	var aim := _hands(l)
	var top := lerpf(4.5, 2.6, clampf(l.mass / LIFT_MOST, 0.0, 1.0))
	var brisk := lerpf(16.0, 8.0, clampf(l.mass / LIFT_MOST, 0.0, 1.0))
	if _winding > 0.0:
		_winding -= delta
		if _winding <= 0.0:
			_let_fly()
			return
		# Back first, the way anything is thrown: a small thing with the hand that has it.
		aim.origin = _p.palm_world() if not needs_both(l) else aim.origin + _p.global_basis.z * 0.12
		brisk = 30.0
		top = 6.0
	if _placing:
		_placing_for += delta
		aim = _spot
		var over := Vector2(aim.origin.x - l.global_position.x, aim.origin.z - l.global_position.z).length()
		# Across first, then down: nothing is dragged over the edge of a table.
		if over > 0.05 and _placing_for < 1.4:
			aim.origin.y = maxf(aim.origin.y + 0.1, minf(l.global_position.y, aim.origin.y + 0.35))
			top = 2.2
		else:
			top = 0.45
		if (l.global_position.distance_to(_spot.origin) < 0.02 and Matter.turn_between(l.global_basis, _spot.basis).length() < 0.06) or _placing_for > 2.2:
			_set_down()
			return
	var to := aim.origin - l.global_position
	# Caught on something, and you walked on.
	if to.length() > 1.25 and _since > 1.0 and not _placing:
		Game.vibrate(20, 0.4)
		drop()
		return
	var along := Vector3(_p.velocity.x, 0.0, _p.velocity.z) if not _placing else Vector3.ZERO
	l.linear_velocity = (to * brisk).limit_length(top) + along
	l.angular_velocity = (Matter.turn_between(l.global_basis, aim.basis) * brisk * 0.8).limit_length(9.0)
	if l.sleeping:
		l.wake()


## Where the hands are, and how they hold it.
func _hands(l: FreeLoose) -> Transform3D:
	var b := Basis(Vector3.UP, _p.rotation.y + _turned)
	if not needs_both(l):
		return Transform3D(b, _p.cam.global_transform * Vector3(-0.19, -0.13 - l.size.y * 0.2, -0.46))
	# Against the chest, below the eyes. Looking up lifts it, to stack it.
	var ahead := -_p.global_basis.z
	var deep := maxf(l.size.x, l.size.z) * 0.5
	var eye := _p.head_position().y
	var floor_y := _p.global_position.y
	var tilt := sin(_p.pitch())
	var y := clampf(eye - 0.38 - l.size.y * 0.3 + tilt * (0.8 if tilt > 0.0 else 0.25), floor_y + l.size.y * 0.5 + 0.06, eye + 0.35)
	return Transform3D(b, Vector3(_p.global_position.x, y, _p.global_position.z) + ahead * (0.36 + deep))


## Dragged by one end: it follows at arm's length, no faster than the arms can
## bring its weight along.
func _haul(delta: float) -> void:
	var l := hauled
	l.blame_player(4.0)
	var to := _p.global_position + _p.global_basis * _grip - l.global_position
	to.y = 0.0
	if to.length() > 0.85 or absf(l.global_position.y - _p.global_position.y) > 1.6:
		drop()
		return
	if to.length() < 0.03 and l.sleeping:
		return
	l.wake()
	var pull := Matter.HAND * (1.0 - clampf(Matter.drag(l) / Matter.HAND, 0.0, 0.9)) / l.mass
	var want := (to * 7.0).limit_length(HAUL_SPEED)
	l.linear_velocity.x = move_toward(l.linear_velocity.x, want.x, pull * delta * 4.0)
	l.linear_velocity.z = move_toward(l.linear_velocity.z, want.z, pull * delta * 4.0)
	l.angular_velocity.y = clampf(angle_difference(l.global_rotation.y, _p.rotation.y + _turned) * 4.0, -1.5, 1.5)


# ------------------------------------------------------------ putting down

## Set it where the finger points: on that, under that, or against that door.
## False when it does not fit there; then it stays in the hands.
func put_down(screen_pos: Vector2) -> bool:
	if held == null or not is_instance_valid(held):
		return false
	var l := held
	var from := _p.cam.project_ray_origin(screen_pos)
	var to := from + _p.cam.project_ray_normal(screen_pos) * PLACE_REACH
	var space := _p.get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(from, to, 1 | FreeLoose.BIG | FreeLoose.SMALL)
	q.exclude = [_p.get_rid(), l.get_rid()]
	q.collision_mask |= 1 << 6       # shelves, beds, desks: bodies stop there, things stand there
	var hit := space.intersect_ray(q)
	_door = null
	var d := hit.get("collider") as FreeDoor
	if d != null and d.mode == Draggable.Mode.HINGE and d.solid and _set_to_door(l, d, hit.position):
		return _begin(d)
	var at: Vector3 = hit.get("position", to)
	if hit.is_empty() or (hit.normal as Vector3).y < 0.6:
		# A wall, or thin air: the floor at the foot of it.
		if not hit.is_empty():
			at += (hit.normal as Vector3) * (maxf(l.size.x, l.size.z) * 0.5 + 0.03)
		q.from = at + Vector3.UP * 0.05
		q.to = at + Vector3.DOWN * 3.0
		hit = space.intersect_ray(q)
		if hit.is_empty():
			return _no_room()
		at = hit.position
	var b := Basis(Vector3.UP, _p.rotation.y + _turned)
	# There, or as near to there as it goes, coming back towards you.
	var home := _p.global_position - at
	home.y = 0.0
	home = home.normalized()
	for i in 6:
		_spot = Transform3D(b, at + home * 0.09 * i + Vector3.UP * (l.size.y * 0.5 + 0.004))
		if _fits(l, _spot, space):
			return _begin(null)
	return _no_room()


func _set_to_door(l: FreeLoose, d: FreeDoor, at: Vector3) -> bool:
	var x := (d.global_transform.affine_inverse() * at).x
	var set_to := Matter.set_against(l, d, _p.global_position, x)
	_spot = set_to.xf
	_door_hold = set_to.hold
	_door_leans = set_to.leans
	return _fits(l, _spot, _p.get_world_3d().direct_space_state, d)


func _fits(l: FreeLoose, xf: Transform3D, space: PhysicsDirectSpaceState3D, but: FreeDoor = null) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = l.shape_node.shape
	q.transform = xf.translated(Vector3.UP * 0.02)
	q.collision_mask = 1 | (1 << 6) | FreeLoose.BIG | FreeLoose.SMALL | _p.collision_layer
	q.exclude = [l.get_rid()] if but == null else [l.get_rid(), but.get_rid()]
	for hit in space.intersect_shape(q, 8):
		# A tin or a bottle in the way gets pushed over, as it would be.
		var o := hit.collider as FreeLoose
		if o == null or not o.small or o.mass > 1.0:
			return false
	return true


func _begin(d: FreeDoor) -> bool:
	_door = d
	_placing = true
	_placing_for = 0.0
	return true


func _no_room() -> bool:
	Game.say("It won't stand there")
	return false


## Down, and let go of without a sound.
func _set_down() -> void:
	var l := held
	var door := _door
	var hold := _door_hold
	var leans := _door_leans and door != null
	if leans:
		l.global_transform = _spot
	_release(l)
	l.linear_velocity = Vector3.ZERO
	l.angular_velocity = Vector3.ZERO
	if door != null and is_instance_valid(door):
		l.jam(door, hold, leans)
		if hold > 0.0:
			_teach(&"jam", "That will hold it a while")
	Game.vibrate(10, 0.25)


## Simply let go: it falls from where it is.
func drop() -> void:
	if held != null and is_instance_valid(held):
		var l := held
		_release(l)
		l.linear_velocity = l.linear_velocity.limit_length(2.5)
	held = null
	if hauled != null and is_instance_valid(hauled):
		hauled.hauled = false
	hauled = null


## Thrown with everything the arms have: how far that goes is a matter of weight.
func hurl() -> void:
	if held == null or not is_instance_valid(held) or _winding > 0.0:
		return
	_placing = false
	_winding = FreeHand.LET_GO


func _let_fly() -> void:
	var l := held
	_release(l)
	var speed := clampf(sqrt(2.0 * THROW_WORK / maxf(l.mass, 0.05)), 1.2, THROW_FASTEST)
	l.blame_player(8.0)
	l.linear_velocity = -_p.cam.global_basis.z * speed + Vector3.UP * minf(2.2, speed * 0.3) + Vector3(_p.velocity.x, 0.0, _p.velocity.z) * 0.5
	l.angular_velocity = _p.cam.global_basis * Vector3(randf_range(-7.0, -4.0), randf_range(-2.0, 2.0), randf_range(-1.5, 1.5)) * (speed / THROW_FASTEST)
	l.strike()
	Sfx.play(&"whoosh", -10.0, Sfx.rpitch(lerpf(1.0, 0.7, clampf(l.mass / LIFT_MOST, 0.0, 1.0))))


## For the hand model: which side of what it has hold of.
func show(hand: FreeHand) -> void:
	if held == null or not is_instance_valid(held) or _winding > 0.0:
		return
	var at := _p.cam.to_local(held.global_position)
	if at.length() > 1.15:
		return          # still on its way into the hands
	if not needs_both(held):
		hand.hold(at, minf(held.size.x, held.size.z) * 0.5, false)
		return
	# By its left edge, as high up as the eye still sees it: the back of a chair,
	# the upper corner of a box.
	var eye := _p.cam.global_transform.affine_inverse() * held.global_transform
	var best := INF
	for c in held.outline():
		var v := eye * c
		var bad := v.x + absf(v.y + 0.22) * 1.3 + absf(v.z + 0.55) * 0.4
		if bad < best:
			best = bad
			at = v
	hand.hold(at + Vector3(0.015, -0.05, 0.0), 0.012, true)


## In the hand it is lit by the hand's own lamp, and throws no shadow into the beam.
func _dress(l: FreeLoose, on: bool) -> void:
	for g: GeometryInstance3D in l.find_children("*", "GeometryInstance3D", true, false):
		if on and not g.has_meta(&"was"):
			g.set_meta(&"was", [g.layers, g.cast_shadow])
			g.layers = Building.MOVING_LAYER | HeldTorch.LAYER
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				g.visible = false
			g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif not on and g.has_meta(&"was"):
			var was: Array = g.get_meta(&"was")
			g.layers = was[0]
			g.cast_shadow = was[1]
			g.visible = true
			g.remove_meta(&"was")


func _release(l: FreeLoose) -> void:
	held = null
	_placing = false
	_winding = 0.0
	_dress(l, false)
	_door = null
	l.carried = false
	l.can_sleep = true
	l.gravity_scale = 1.0
	l.blame_player(4.0)
	l.wake()
	_clearing.append(l)


## The body and what it held only touch again once they are apart.
func _clear_away() -> void:
	for i in range(_clearing.size() - 1, -1, -1):
		var l := _clearing[i]
		if not is_instance_valid(l):
			_clearing.remove_at(i)
			continue
		var to := l.global_position - _p.global_position
		var near := Vector2(to.x, to.z).length() < 0.34 + maxf(l.size.x, l.size.z) * 0.5
		if near and to.y > -l.size.y * 0.5 - 0.1 and to.y < 1.8 + l.size.y * 0.5:
			continue
		l.remove_collision_exception_with(_p)
		_p.remove_collision_exception_with(l)
		_clearing.remove_at(i)
