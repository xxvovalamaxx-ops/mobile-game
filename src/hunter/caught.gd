class_name Caught
extends Node
## What happens when it has you (the extra `caught`). Nothing goes black: your eyes are open the whole time.
##
## It has you by the wrist of the hand with the torch, and the picture goes where that arm is pulled. It puts you with your
## back against the nearest wall, or down on the floor where there is none, and goes through what you carry. Your other hand
## is free: it can hold a thing out, let the pack slide off, pull over what stands near, and the thumb can still put the
## torch out. What it wants comes out of how it has lived up to now (wants.gd). If what it gets is worth it, it lets go and
## loses interest. Nothing for it, and it takes the pack and drags you through the real rooms to the front door.
##
## So that nobody gets ill: the view never turns by itself faster than TURN, never tips to a side, and with the switch on
## the pause screen (Game.drag_shown) the way out is left out.
##
## The rules of a catch stay in main.gd: until this is over the saved run says "it has you", and `_put_out` ends it.

enum Step { FREE, CLOSE, HOLD, TEAR, DRAG, THROW, DOOR, CUT }

const NEAR := 1.6               # m: any further off and it has no hold of anybody
const TURN := 1.15              # rad/s: as fast as the view is ever turned for you, sideways
const TURN_UP := 0.7            # and up and down
const GLANCE := Vector2(0.95, 0.6)      # how far you can look round from where you are held
const APART := 0.86             # m between you while it holds you
const WALL := 0.38              # m from the middle of you to the wall at your back
const FAR_WALL := 1.7           # m: a wall further off than this is too far, then it is the floor
const LEAST := 0.12             # what is worth less to it than this is knocked out of your hand
const SMELL := 1.15             # s it takes to find out what you are holding out
const LEAD := 0.76              # m it is ahead while it drags you
const DRAG_SPEED := 2.15        # m/s
const LONGEST := 50.0           # s: if it is not at the door by then something is in the way
const WEDGED := 1.5             # s on the same spot, and it pulls itself out from between two pieces of furniture
const BARRED := 4.5             # s on the same spot, and there is no getting through there
const LOOKS := 8                # places a step it looks at for room beside a door
const ITS_OWN := 45.0           # dB: so loud may a thing fall that it knocked down itself
const FORGETS := 3.0            # dB a second: so fast a noise that went on all the time is news to it again
const DOOR_STAND := Vector3(5.35, 0.05, 13.2)      # where it stands to pull the front door open: beside its swing
const DOORSTEP := Vector3(4.55, 0.0, 14.05)
const BACK_IN := Vector3(5.2, 0.05, 11.4)          # Hunter.after_catch
const REACH := 1.75             # m: as far as the free hand gets
const ARM := Vector3(0.075, -0.015, 0.165)         # the wrist, seen from the lens (HeldTorch.move turns about it)

## How it ended: fed, pack, noise, stun, dark, out or cut.
signal over(how: StringName)

static var now: Caught

var step := Step.FREE
var time := 0.0                 # s in this step
var wants: Wants
var got := 0.0                  # what it has had from you this time, by its own measure
var left := 0.0                 # s of patience
var shock := 0.0                # how much a noise has taken its mind off you, 1 and it lets go
var keeps: Array[StringName] = []       # what it is carrying home
var ended: StringName = &""     # how the last time ended (tests read this): fed, pack, noise, stun, dark, out, cut
var low := false                # down on the floor
var fastest := 0.0              # rad/s the view was turned by at the most (tests)

var _main: Node
var _p: Player
var _h: Hunter
var _b: Building
var _dice := RandomNumberGenerator.new()      # its own, so being caught never changes how a run plays out
var _count := 0
var _mercy := 0.0
var _live_due := 0.0

var _spot := Vector3.ZERO       # where it holds you
var _face := Vector3.BACK       # the way you look there
var _stand := Vector3.ZERO      # where it stands
var _yaw := 0.0                 # the view, without what you add to it
var _tilt := 0.0
var _yaw_speed := 0.0
var _tilt_speed := 0.0
var _glance := Vector2.ZERO     # what you add
var _pull := 0.0                # 0..1: how far your arm is drawn out
var _meet := Vector3.ZERO       # and how much further, to where its hand is
var _lift := 0.0
var _tug := 0.0                 # a jerk at it, dying away

var _gaze: StringName = &"face"         # what it is busy with: pack, face, torch, hand, wound, noise
var _gaze_left := 0.0
var _noise_at := Vector3.ZERO
var _look := Vector3.ZERO       # where its face really points, a little late
var _next := 0                  # which of your things its hand is on
var _busy := 0.0                # s until your free hand can do the next thing
var _hand: StringName = &""     # what you are holding out
var _hand_time := 0.0
var _hand_out := 0.0            # 0..1
var _smell := SMELL
var _prop: Node3D               # that thing, to look at
var _girth := 0.07
var _dig: Pickup                # your pack, on the floor, with its hands in it
var _done := 0.0                # s until it lets go: it has what it wanted
var _done_as: StringName = &""
var _dark := 0.0
var _pack_prop: Node3D          # your pack, once it has it
var _load_prop: Node3D          # what it carries home
var _trail: PackedVector3Array = []
var _opening: Draggable         # the door it is getting out of the way
var _wait_it := Vector3.ZERO    # where it waits for that, and where you do
var _wait_you := Vector3.ZERO
var _pin := Vector3.ZERO        # its hinge, and where its edge will be once it is open
var _tip := Vector3.ZERO
var _shut_way := Vector3.ZERO   # from the hinge along the leaf: shut,
var _open_way := Vector3.ZERO   # and square to that, where it opens to
var _sweep := 0.0
var _places: PackedVector3Array = []    # where there might be room beside that door,
var _looked := 0                # how many of them it has looked at,
var _for_it: PackedVector3Array = []    # and where there is some
var _for_you: PackedVector3Array = []
var _best_it := Vector3.ZERO
var _best_you := Vector3.ZERO
var _least := INF
var _slid := 0.0                # m since the last sound of cloth
var _heels := Vector3.INF       # how far the marks of your heels go (tracks.gd)
var _from := Vector3.ZERO
var _still_for := 0.0
var _mark := Vector3.ZERO       # where it was when it last got on
var _planned: PackedVector3Array = []   # its way out, as we left it
var _behind := Vector3.ZERO     # where you lie while it opens the front door
var _on_step := false           # it got you outside already
var _used_to := {}              # what it has heard lately: whose noise (instance id) -> how loud, and when
var _landed := false
var _fingers := {}


func _init(main: Node) -> void:
	name = "Caught"
	_main = main
	_dice.randomize()
	wants = Wants.new(_dice)


func _enter_tree() -> void:
	now = self


func _exit_tree() -> void:
	if now == self:
		now = null


func _ready() -> void:
	NoiseBus.noise_emitted.connect(_on_noise)


func _notification(what: int) -> void:
	# While the menu is up nobody tells us which fingers are lifted. One that is still there afterwards says so by moving.
	if what == NOTIFICATION_PAUSED:
		_fingers.clear()


## It has you, and this is showing it.
static func held() -> bool:
	return now != null and now.step != Step.FREE


## For a moment after it let go its hands are not after you.
static func spares() -> bool:
	return now != null and now._mercy > 0.0


## Which buttons do something while it has you (hud.gd shows those, and only those): the torch until you are thrown out, and
## what the free hand can do, for as long as it is free.
func takes(button: StringName) -> bool:
	match button:
		&"light":
			return step < Step.THROW
		&"throw":
			return step <= Step.HOLD and not _things().is_empty()
		&"crouch":
			return step <= Step.HOLD and _p.has_pack
	return true


# ------------------------------------------------------------ it gets you

## True when it has you and this takes over. False (main.gd then does it the old way) when it is not near enough to have
## its hand on anybody.
func take(count: int) -> bool:
	_p = Game.player
	_h = Game.hunter
	_b = Game.building
	if not is_instance_valid(_h) or not _h.is_physics_processing() or not _b.nav_ready():
		over.emit(&"cut")
		return false
	var apart := _p.global_position - _h.global_position
	if absf(apart.y) > 1.6 or _flat(apart).length() > NEAR:
		over.emit(&"cut")
		return false
	_count = count
	_mercy = 0.0
	got = 0.0
	shock = 0.0
	ended = &""
	fastest = 0.0
	_yaw = _p.rotation.y
	_tilt = _p._pitch
	_yaw_speed = 0.0
	_tilt_speed = 0.0
	_glance = Vector2.ZERO
	_pull = 0.0
	_meet = Vector3.ZERO
	_lift = 0.0
	_tug = 1.0
	_gaze = &"face"
	_gaze_left = 1.6
	_look = _h.to_local(_p.head_position())
	_next = -1
	_busy = 0.5
	_put_away()
	_done = 0.0
	_dark = 0.0
	_dig = null
	_landed = false
	_still_for = 0.0
	_on_step = false
	_used_to.clear()
	_fingers.clear()
	# As long as it cares to look. One that has been paid before waits longer for it.
	left = _dice.randf_range(8.5, 11.5) * lerpf(0.8, 1.1, clampf(_h.genes.persistence, 0.0, 2.0) * 0.5) * (0.75 if _h.enraged > 0.0 else 1.0) + 0.8 * minf(wants.paid, 4.0)
	var hands: Variant = _p.get(&"hands")
	if hands != null:
		hands.drop()
	_p.set_physics_process(false)
	_p.velocity = Vector3.ZERO
	_find_hold()
	_go(Step.CLOSE)
	_p.shake(0.5 if Game.camera_motion else 0.0)      # CameraMotion's own limit is a degree; so is this
	Sfx.play(&"caught", -2.0)
	Game.vibrate(450, 1.0)
	var screens: Overlays = _main.overlays
	if screens._note.visible:
		screens._note.visible = false
		screens._set_modal(false)
	(_main.hud as Hud).wake()
	return true


func _go(to: int) -> void:
	step = to as Step
	time = 0.0


## The nearest wall somebody can be held against, or the floor. Of two alike the one you need not be turned round for, from
## which it gets on towards the door, and where no chair is in between. It stands where it can walk away from again.
func _find_hold() -> void:
	var at := _p.global_position
	var ahead := Vector3.ZERO
	var inside: bool = Game.graph.is_inside(at)
	if inside:
		var way := _b.find_path(at, DOOR_STAND)
		for i in way.size():
			if _flat(way[i] - at).length() > 0.4:
				ahead = _flat(way[i] - at).normalized()
				break
	var best := INF
	for i in 16:
		var dir := Vector3.FORWARD.rotated(Vector3.UP, i * TAU / 16.0)
		var hit := _ray(at + Vector3.UP * 1.25, dir * (FAR_WALL + WALL), 1)
		if hit.is_empty() or hit.collider is Draggable or absf((hit.normal as Vector3).y) > 0.2:
			continue
		# A wall, not the edge of a table: it is there at the hips too.
		var low_hit := _ray(at + Vector3.UP * 0.5, dir * (FAR_WALL + WALL), 1)
		if low_hit.is_empty() or low_hit.collider is Draggable or _flat((low_hit.position as Vector3) - (hit.position as Vector3)).length() > 0.15:
			continue
		var n := _flat(hit.normal).normalized()
		var spot := (hit.position as Vector3) + n * WALL
		spot.y = at.y
		var stand := spot + n * APART
		var far := _flat(spot - at).length()
		if far > FAR_WALL or not _clear(at, spot) or not _clear(spot, stand) or (inside and not _has_room(stand)):
			continue
		var cost := far + 0.3 * absf(angle_difference(_yaw, _yaw_to(n))) - 0.35 * n.dot(ahead)
		cost += 0.8 * _stands_there(spot) + 0.5 * _stands_there((at + spot) * 0.5) + 0.3 * _stands_there(stand)
		if cost < best:
			best = cost
			_spot = spot
			_face = n
			_stand = stand
	low = best == INF
	if low:
		_spot = at
		_face = ahead if ahead != Vector3.ZERO and _clear(at, at + ahead * APART) else _flat(_h.global_position - at).normalized()
		if _face == Vector3.ZERO:
			_face = -_p.global_basis.z
		if inside and not _has_room(at + _face * APART):
			for i in range(1, 16):      # the nearest way round to where it has room
				var dir := _face.rotated(Vector3.UP, (i + 1) / 2 * (1 if i % 2 else -1) * TAU / 16.0)
				if _has_room(at + dir * APART) and _clear(at, at + dir * APART):
					_face = dir
					break
		_stand = at + _face * APART


## How far that is from floor it can walk on.
func _off_floor(at: Vector3) -> float:
	return _flat(_b.snap_to_nav(at) - at).length()


## Whether it can stand there and walk off again: the floor is wide enough for it.
func _has_room(at: Vector3) -> bool:
	return _off_floor(at) < 0.1 and _against(at, Hunter.MASK).is_empty()


## 1 if something loose and heavy stands there, else 0.
func _stands_there(at: Vector3) -> float:
	return 0.0 if _against(at, Loose.BIG).is_empty() else 1.0


## What a body that stands there would be pressed against.
func _against(at: Vector3, mask: int) -> Array[Dictionary]:
	var body := CapsuleShape3D.new()
	body.radius = 0.29
	body.height = 1.5
	var there := PhysicsShapeQueryParameters3D.new()
	there.shape = body
	there.transform.origin = at + Vector3.UP * 0.95      # clear of the stairs
	there.collision_mask = mask
	return _b.get_world_3d().direct_space_state.intersect_shape(there, 4)


## Nothing between the two, and floor to stand on at the far one.
func _clear(from: Vector3, to: Vector3) -> bool:
	var up := Vector3.UP * 0.9
	return _ray(from + up, to - from, Hunter.MASK).is_empty() and not _ray(to + Vector3.UP * 0.6, Vector3.DOWN * 1.2, 1).is_empty()


func _ray(from: Vector3, way: Vector3, mask: int) -> Dictionary:
	return _b.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way, mask))


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)


static func _yaw_to(way: Vector3) -> float:
	return atan2(-way.x, -way.z)


# ------------------------------------------------------------ every step

func _physics_process(delta: float) -> void:
	if step == Step.FREE:
		_mercy = maxf(0.0, _mercy - delta)
		if Game.playing() and is_instance_valid(Game.hunter):
			_live_due -= delta
			if _live_due <= 0.0:
				_live_due = 0.5
				wants.live(Game.hunter, 0.5)
				_bring_home()
		return
	if not is_instance_valid(_h) or not is_instance_valid(_p):
		return
	time += delta
	_busy = maxf(0.0, _busy - delta)
	_tug = maxf(0.0, _tug - delta * 2.2)
	match step:
		Step.CLOSE:
			_press(delta)
			_pull = move_toward(_pull, 0.35, delta * 1.2)
			if time > 1.0:
				# Something at your back that gives no further: then that is where it holds you, and it stops pushing.
				var short := _flat(_p.global_position - _spot)
				if short.length() > 0.04:
					_spot += short
					_stand += short
				_go(Step.HOLD)
		Step.HOLD:
			_press(delta)
			_pull = move_toward(_pull, 0.35 + 0.1 * sin(time * 0.9), delta)
			_hold(delta)
		Step.TEAR:
			_press(delta)
			_pull = move_toward(_pull, 0.7, delta)
			if time > 0.9:
				if not Game.drag_shown:
					_cut()
				elif Game.graph.is_inside(_p.global_position):
					_start_drag()
				else:      # you were on the step already: from there it is only down
					_on_step = true
					_leave_pack()
					_throw_from(_p.global_position)
		Step.DRAG:
			_pull = move_toward(_pull, 1.0, delta * 1.5)
			_follow(delta)
			if time > LONGEST:
				_cut()
		Step.THROW:
			_slide(delta)
		Step.DOOR:
			_lie(delta)
		Step.CUT:
			_view(delta, _yaw, _tilt, _p._eye, 1.0)
			if time > 0.7:
				_finish(false)
				return
	if step == Step.FREE:
		return
	_p._update_bounce(delta)


## Against the wall, by your arm: your feet still find the floor and what stands about is in the way.
func _press(delta: float) -> void:
	var to := _flat(_spot - _p.global_position)
	var v := (to * 7.0).limit_length(2.4)
	# It leans in, it shifts its weight, and you go with it.
	if step == Step.HOLD and Game.camera_motion:
		v += _face * (0.05 * sin(time * 1.7) + 0.55 * _tug * _tug) + _face.cross(Vector3.UP) * 0.04 * sin(time * 1.1 + 0.7)
	_p.velocity = Vector3(v.x, 0.0 if _p.is_on_floor() else _p.velocity.y - 14.0 * delta, v.z)
	_p._want_velocity = Vector3(v.x, 0.0, v.z)
	_p.move_and_slide()
	_p._touch_loose()
	var eye := 0.5 if low else (1.0 if _p.crouching else 1.52)
	var at_it := _h.global_position + Vector3.UP * (0.95 if low else 1.4) - (_p.global_position + Vector3.UP * eye)
	_view(delta, _yaw_to(_flat(at_it)), clampf(atan2(at_it.y, _flat(at_it).length()), -0.3, 0.5) * 0.75, eye, 1.7)


## Turns the view towards where it is being turned. This is the only place that does.
func _view(delta: float, yaw_to: float, tilt_to: float, eye_to: float, eye_speed: float) -> void:
	var soft := 1.0 if Game.camera_motion else 0.7
	_yaw_speed = move_toward(_yaw_speed, clampf(angle_difference(_yaw, yaw_to) * 3.0, -TURN, TURN) * soft, delta * 4.0)
	_tilt_speed = move_toward(_tilt_speed, clampf((tilt_to - _tilt) * 3.0, -TURN_UP, TURN_UP) * soft, delta * 3.0)
	_yaw = wrapf(_yaw + _yaw_speed * delta, -PI, PI)
	_tilt += _tilt_speed * delta
	fastest = maxf(fastest, absf(_yaw_speed))
	_p.rotation.y = _yaw + _glance.x
	_p._pitch = clampf(_tilt + _glance.y, -1.3, 1.3)
	_p._head.rotation.x = _p._pitch
	_p._eye = move_toward(_p._eye, eye_to, delta * eye_speed)


# ------------------------------------------------------------ it looks at what you have

## What it could take: what you carry, but not what is deep in a pocket.
func _things() -> Array[StringName]:
	var out: Array[StringName] = []
	for id in _p.inventory:
		if not Items.has_tag(id, &"pocket"):
			out.append(id)
	return out


func _hold(delta: float) -> void:
	shock = maxf(0.0, shock - delta * 0.12)
	if _done > 0.0:
		_done -= delta
		if _done <= 0.0:
			_let_go(_done_as)
		return
	var minding := _gaze == &"noise" or (_hand != &"" and _hand_time < _smell)
	if not minding:
		# Pulling at it only tires it of you sooner.
		left -= delta * (1.0 + 0.8 * minf(_struggle(), 1.0))
	_gaze_left -= delta
	if _gaze_left <= 0.0:
		_turn_to_next()
	_offer(delta)
	if step != Step.HOLD:
		return
	# One that came for the light has nothing in its hand once it is out.
	var drawn := maxf(_h.genes.light_reaction, 0.0)
	_dark = _dark + delta * drawn if not _p.flashlight_on else 0.0
	if _dark > 2.6:
		_let_go(&"dark")
	elif left <= 0.0:
		_tear()


## What it is busy with next: whatever draws it most, by its needs and by what there is. Never twice for the same time.
func _turn_to_next() -> void:
	var things := _things()
	var there := 0.0
	for id in things:
		there = maxf(there, wants.worth(id, _h.genes))
	var drawn := {
		&"pack": (0.35 + there) if not things.is_empty() else 0.0,
		&"face": 0.25 + 0.3 * wants.curiosity(_h.genes),
		&"torch": 0.15 + maxf(_h.genes.light_reaction, 0.0) * (1.4 if _p.flashlight_on else 0.0),
		&"wound": wants.pain * 0.7,
	}
	drawn[_gaze] = float(drawn.get(_gaze, 0.0)) * 0.35
	var total := 0.0
	for k: StringName in drawn:
		total += float(drawn[k])
	var roll := _dice.randf() * total
	for k: StringName in drawn:
		roll -= float(drawn[k])
		if roll <= 0.0:
			_gaze = k
			break
	_gaze_left = _dice.randf_range(0.8, 1.9)
	if _gaze == &"pack" and not things.is_empty():
		# Its hand goes through your things one by one, and stays on what it would like to have.
		_next = (_next + 1) % things.size()
		var id := things[_next]
		var likes := wants.worth(id, _h.genes)
		_gaze_left += clampf(likes, 0.0, 1.0) * 1.2
		var what: StringName = Items.def(id).get("material", &"wood")
		Sfx.play_at(&"rustle", _pack_at(), -16.0, Sfx.rpitch(0.95, 0.12))
		Sfx.play_at(Loose.HIT_CLIP.get(what, &"paper" if what == &"paper" else &"clunk"), _pack_at(), lerpf(-21.0, -13.0, clampf(likes, 0.0, 1.0)), Sfx.rpitch(1.1, 0.15))
		_tug = maxf(_tug, 0.25 + 0.4 * clampf(likes, 0.0, 1.0))
		Game.vibrate(int(lerpf(15.0, 55.0, clampf(likes, 0.0, 1.0))), lerpf(0.2, 0.7, clampf(likes, 0.0, 1.0)))


func _pack_at() -> Vector3:
	return _p.global_position + Vector3.UP * maxf(_p._eye - 0.35, 0.2) + _p.global_basis * Vector3(-0.24, 0.0, 0.08)


# ------------------------------------------------------------ your free hand

## Into the pack and out with a thing, held out to it. Once more, and it is the next thing.
func hold_out() -> void:
	var things: Array[StringName] = []
	for id in _things():
		if not things.has(id):      # two of a kind are the same to hold out
			things.append(id)
	if step != Step.HOLD or _busy > 0.0 or _done > 0.0 or things.is_empty():
		return
	var i := (things.find(_hand) + 1) % things.size()
	_put_away()
	_hand = things[i]
	_hand_time = 0.0
	_smell = SMELL * _dice.randf_range(0.8, 1.35)
	_busy = 0.45
	_prop = Node3D.new()
	var vis := Items.build_held(_hand)
	var size := Loose.bounds(vis)
	vis.position.y -= size.y * 0.5
	_girth = minf(size.x, size.z)
	_prop.add_child(vis)
	_p.cam.add_child(_prop)
	_prop.position = Vector3(-0.2, -0.45, -0.2)
	Sfx.play(&"rustle", -15.0, Sfx.rpitch(1.1))
	Game.vibrate(12, 0.3)


func _put_away() -> void:
	_hand = &""
	_hand_out = 0.0
	if is_instance_valid(_prop):
		_prop.queue_free()
	_prop = null


## It has noticed the hand, smells at it, and takes what is in it or knocks it away.
func _offer(delta: float) -> void:
	if _hand == &"":
		return
	_hand_time += delta
	if _hand_time > 0.3 and _gaze != &"hand" and _gaze != &"noise":
		_gaze = &"hand"
	if _gaze == &"hand":
		_gaze_left = 0.8
	if _hand_time < _smell or _gaze == &"noise":
		return
	var id := _hand
	var likes := wants.worth(id, _h.genes)
	_p.inventory.erase(id)
	if likes < LEAST:
		# Not that. It lands on the floor, and is heard.
		var l := Loose.from_item(id)
		_b.add_child(l)
		_b.loose.append(l)
		l.global_transform = Transform3D(Basis(Vector3.UP, _yaw), _p.cam.global_transform * Vector3(-0.12, -0.2, -0.42))
		l.linear_velocity = _p.global_basis * Vector3(-1.9, 0.5, 0.1)
		if l.has_method(&"hear"):
			l.call(&"hear")
		l._quiet_until = 0.0
		_put_away()
		left -= 0.8
		_tug = 0.8
		return
	got += likes
	_take(id)
	_put_away()
	if got >= wants.price(_h):
		_done = 0.7
		_done_as = &"fed"
	else:
		left = maxf(left, 3.5) + 1.5      # that was something. Is there more?


## A thing is its own now. It is seen in its hand, and later it lies where it lives.
func _take(id: StringName) -> void:
	wants.have(id)
	keeps.append(id)
	_show_load()
	Sfx.play_at(&"pickup", _h.to_global(Vector3(0.2, 1.2, -0.4)), -5.0, Sfx.rpitch(0.85))
	Game.vibrate(35, 0.5)
	_tug = 0.5


## You let the pack slide off your shoulder.
func drop_pack() -> void:
	if step != Step.HOLD or _busy > 0.0 or _done > 0.0 or not _p.has_pack:
		return
	_put_away()
	_busy = 0.8
	_dig = Pickup.create_pack(_p.take_pack())
	_b.add_child(_dig)
	var at := _p.global_position + _p.global_basis * Vector3(-0.42, 0.0, -0.18)
	var floor_hit := _ray(at + Vector3.UP * 0.6, Vector3.DOWN * 1.4, 1)
	_dig.global_position = ((floor_hit.position as Vector3) if not floor_hit.is_empty() else at) + Vector3.UP * 0.02
	_dig.rotation.y = _yaw + 0.7
	Sfx.play_at(&"thud", _dig.global_position, -9.0, Sfx.rpitch(1.15))
	NoiseBus.emit_noise(_dig.global_position, 20.0, &"impact", _dig, true)
	Game.vibrate(30, 0.4)
	_gaze = &"noise"
	_noise_at = _dig.global_position
	_gaze_left = 1.0
	# What is in there for it, all together?
	var there := got
	for id in _dig.pack_items:
		there += wants.worth(id, _h.genes)
	if there >= wants.price(_h):
		_done = 0.9
		_done_as = &"pack"
	else:
		_dig = null
		left = minf(left, 2.2)      # and you have nothing more


## Pull over whatever stands within reach there. It falls as things fall, and is as loud as it is.
func pull_over(screen: Vector2) -> bool:
	if step != Step.HOLD or _busy > 0.0 or _done > 0.0:
		return false
	var l := _within_reach(screen)
	if l == null:
		return false
	_busy = 0.7
	_put_away()
	_p._held.reach(_p.cam.to_local(l.global_position))
	for c in l.get_children():
		if c is Hung:           # off its nail
			c.queue_free()
	l.freeze = false
	l.blame_player(4.0)
	l.wake()
	var to_you := _flat(_p.global_position - l.global_position).normalized()
	var side := to_you.cross(Vector3.UP) * _dice.randf_range(-0.35, 0.35)
	l.apply_impulse((to_you + side) * l.mass * (2.3 if not l.small else 1.7) + Vector3.UP * l.mass * 0.7, Vector3.UP * l.size.y * 0.45)
	Sfx.play(&"rustle", -14.0, Sfx.rpitch())
	Game.vibrate(16, 0.35)
	return true


## What the finger is on, or else the nearest thing the free arm gets to.
func _within_reach(screen: Vector2) -> Loose:
	var from := _p.cam.project_ray_origin(screen)
	var hit := _ray(from, _p.cam.project_ray_normal(screen) * (REACH + 0.5), 1 | Loose.BIG | Loose.SMALL)
	var on := hit.get("collider") as Loose
	if on != null and on.global_position.distance_to(_shoulder()) < REACH:
		return on
	var best: Loose = null
	var least := REACH
	for l in _b.loose:
		if not is_instance_valid(l) or l.is_queued_for_deletion():
			continue
		var far := l.global_position.distance_to(_shoulder())
		if far < least and _ray(_shoulder(), l.global_position - _shoulder(), 1).is_empty():
			least = far
			best = l
	return best


func _shoulder() -> Vector3:
	return _p.global_position + Vector3.UP * maxf(_p._eye - 0.3, 0.3)


func torch() -> void:
	if step >= Step.THROW:
		return
	_p._set_flashlight(not _p.flashlight_on, false)
	if _gaze != &"noise" and _gaze != &"hand":
		_gaze = &"torch"
		_gaze_left = 1.2


# ------------------------------------------------------------ what it hears meanwhile

func _on_noise(ev: Dictionary) -> void:
	if step == Step.CLOSE and ev.source is Loose:      # what comes off the shelf because it puts you up against it, it did itself
		_used_to[(ev.source as Object).get_instance_id()] = Vector2(ITS_OWN, Game.now())
		return
	if step != Step.HOLD or ev.source == _h or _done > 0.0:
		return
	var level: float = NoiseBus.perceive(ev, _h.ear_position()).level
	# The same bang that would bowl it over anywhere else.
	if _h._deafened_by_a_bang() and ev.loudness >= 70.0 and level >= 62.0 and (ev.pos as Vector3).distance_to(_h.global_position) < 4.0:
		_noise_at = ev.pos
		_let_go(&"stun")
		return
	level *= minf(_h.genes.hearing, 1.2)
	# The chair that rattles at your back, its own front door falling shut: what goes on and on is no news to it. Only what
	# is louder than that was.
	var heard := 14.0
	if is_instance_valid(ev.source):
		var id := (ev.source as Object).get_instance_id()
		var last: Vector2 = _used_to.get(id, Vector2.ZERO)
		heard = maxf(heard, last.x - (Game.now() - last.y) * FORGETS)
		_used_to[id] = Vector2(maxf(level, last.x - (Game.now() - last.y) * FORGETS), Game.now())
	if level <= heard:
		return
	shock += (level - heard) / 45.0 * _h.genes.startle
	_noise_at = ev.pos
	_gaze = &"noise"
	_gaze_left = _dice.randf_range(0.7, 1.3)
	if shock >= 1.0:
		_let_go(&"noise")


# ------------------------------------------------------------ it lets go

func _let_go(why: StringName) -> void:
	_free_you()
	ended = why
	step = Step.FREE
	Game.state = Game.State.PLAYING
	Game.catches = _count - 1      # you were not thrown out
	_main._caught_at = Vector3.INF
	_h.velocity = Vector3.ZERO
	_h._recent.clear()
	_h.tune_until = -1.0
	match why:
		&"stun":
			_mercy = 4.2
			_h._stun(_noise_at)
		&"noise":
			_mercy = 2.6
			_h._begin_listen(_noise_at, 40.0)
		&"dark":
			_mercy = 3.0
			_h._begin_listen(_p.global_position, 0.0)
		&"pack":
			# It has let go of you to have both hands in it.
			while got < wants.price(_h) and not _dig.pack_items.is_empty():
				var id := wants.best(_dig.pack_items, _h.genes)
				got += wants.worth(id, _h.genes)
				_dig.pack_items.erase(id)
				_take(id)
			_content(7.0)
			_h._set_state(Hunter.State.SEARCH)
			_h._search_center = _dig.global_position
			_h._search_left = _dice.randf_range(5.0, 8.0)
			_h._search_pause = _h._search_left
		_:
			_content(12.0)
			_h._set_state(Hunter.State.WANDER)
			_h._idle_time = 0.0
			_h._go(_b.nest_pos)
	over.emit(why)
	_main.saver.save()


## It has what it wanted, and for a good while nothing else matters much.
func _content(mercy: float) -> void:
	wants.paid += 1
	_mercy = mercy
	_h.drowsy = maxf(_h.drowsy, Hunter.DROWSY * 0.5)
	_h.enraged = 0.0
	if _h.nose != null:
		_h.nose.let_be(mercy)
	Game.director.on_caught()


## Your legs are your own again.
func _free_you() -> void:
	_put_away()
	if is_instance_valid(_pack_prop):
		_pack_prop.queue_free()
	_pack_prop = null
	_p.velocity = Vector3.ZERO
	_p._want_velocity = Vector3.ZERO
	_p._fall = 0.0
	_p.set_physics_process(true)
	_p.input_locked = false
	# A thumb that was pulling against it is on the stick already, and off you go.
	var hud: Hud = _main.hud
	for i: int in _fingers:
		var f: Dictionary = _fingers[i]
		if f.role == &"stick" and hud._stick_id == -1:
			hud._fingers[i] = {"role": &"stick"}
			hud._stick_id = i
			hud._stick_origin = f.at - f.travel
			hud._stick_vec = f.travel / (Hud.STICK_REACH * hud._s)
		elif f.role == &"look":
			hud._fingers[i] = {"role": &"look", "start": f.at, "time": -INF, "travel": INF}
	_fingers.clear()


## What it carries home is put down where it lives; frightened, it lets it fall where it is.
func _bring_home() -> void:
	if keeps.is_empty():
		return
	var h := Game.hunter
	if not is_instance_valid(_load_prop):
		_show_load()
	if h.state in [Hunter.State.HUNT, Hunter.State.STUNNED]:
		for id in keeps:
			var l := Loose.from_item(id)
			Game.building.add_child(l)
			Game.building.loose.append(l)
			l.global_position = h.to_global(Vector3(0.25, 0.95, -0.25))
			l.linear_velocity = h.velocity * 0.4 + Vector3(_dice.randf_range(-0.4, 0.4), 0.3, _dice.randf_range(-0.4, 0.4))
		_empty_hands()
		return
	var nest := Game.building.nest_pos
	if h.global_position.distance_to(nest) < 1.4:
		for i in keeps.size():
			var p := Pickup.create(keeps[i])
			Game.building.add_child(p)
			var turn := _dice.randf() * TAU
			p.global_position = Game.building.snap_to_nav(nest + Vector3(cos(turn), 0.0, sin(turn)) * _dice.randf_range(0.35, 0.8))
			var under := Game.building.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p.global_position + Vector3.UP * 0.5, p.global_position + Vector3.DOWN * 0.6, 1))
			if not under.is_empty():
				p.global_position.y = (under.position as Vector3).y + 0.005
			p.rotation.y = _dice.randf() * TAU
		Sfx.play_at(&"knock", nest, -12.0, Sfx.rpitch(0.9))
		_empty_hands()
	elif h.state == Hunter.State.WANDER and h._dest.distance_to(nest) > 1.4:
		h._idle_time = 0.0
		h._go(nest)


func _empty_hands() -> void:
	keeps.clear()
	if is_instance_valid(_load_prop):
		_load_prop.queue_free()
	_load_prop = null


## The last thing it got, in its right hand.
func _show_load() -> void:
	if is_instance_valid(_load_prop):
		_load_prop.queue_free()
	_load_prop = _in_its_hand(keeps[-1])


func _in_its_hand(id: StringName) -> Node3D:
	var holder := Node3D.new()
	var vis := Items.build_visual(id)
	for mi: GeometryInstance3D in vis.find_children("*", "GeometryInstance3D", true, false):
		mi.layers = Building.MOVING_LAYER
	vis.position.y -= Loose.bounds(vis).y * (0.95 if id == &"pack" else 0.5)
	holder.add_child(vis)
	Game.hunter.add_child(holder)
	return holder


# ------------------------------------------------------------ out

## Nothing for it here. It has the pack off you.
func _tear() -> void:
	_put_away()
	_go(Step.TEAR)
	_tug = 1.0
	if _p.has_pack:
		# To look at. The real one is put down by main.gd when this is over, so a run closed now loses the same.
		_pack_prop = _in_its_hand(&"pack")
		Sfx.play_at(&"rustle", _pack_at(), -4.0, Sfx.rpitch(0.8))
	Sfx.play_at(&"knock", _pack_at(), -7.0, Sfx.rpitch(0.7))
	Game.vibrate(160, 0.8)
	_p.shake(0.45 if Game.camera_motion else 0.0)


## The first time it does not care for the pack and leaves it lying there.
func _leave_pack() -> void:
	if is_instance_valid(_pack_prop) and _count <= 1:
		_pack_prop.queue_free()
		_pack_prop = Items.build_visual(&"pack")
		_b.add_child(_pack_prop)
		_pack_prop.global_position = _b.pack_spot(_count, _main._caught_at + Vector3(0.0, 0.02, 0.0))


func _start_drag() -> void:
	_go(Step.DRAG)
	_leave_pack()
	_h._go(DOOR_STAND)
	_round_open_doors()
	_trail = PackedVector3Array([_p.global_position, _h.global_position])
	_opening = null
	_still_for = 0.0
	_mark = _h.global_position
	_slid = 0.0
	_heels = _p.global_position


## The hunter's own physics step, while it has you (hunter.gd hands it over).
func drive(delta: float) -> void:
	match step:
		Step.CLOSE, Step.HOLD, Step.TEAR, Step.CUT:
			_walk_to(_stand, 1.7, _p.global_position, delta)
		Step.DRAG:
			_drag(delta)
		Step.THROW when _on_step:
			_walk_to(_stand, 1.2, _p.global_position, delta)
		Step.THROW:
			_walk_to(DOOR_STAND, 1.2, DOOR_STAND + Vector3(0.2, 0.0, 1.0), delta)      # you behind it, the handle at its right hand
		Step.DOOR:
			if time < 0.5:
				_walk_to(DOOR_STAND, 1.2, _p.global_position, delta)
			else:
				_h._move(delta, Hunter.SPEED_INVESTIGATE)
				_h.state = Hunter.State.CATCHING


func _walk_to(at: Vector3, speed: float, towards: Vector3, delta: float) -> void:
	var v := (_flat(at - _h.global_position) * 5.0).limit_length(speed)
	_h.velocity.x = v.x
	_h.velocity.z = v.z
	var way := _flat(towards - _h.global_position)
	if way.length() > 0.1:
		_h.rotation.y = lerp_angle(_h.rotation.y, _yaw_to(way), 1.0 - exp(-delta * 6.0))
	var before := _h.global_position
	_h._fall_and_slide(delta)
	_h._moving = v.length() > 0.2
	if _h._moving:
		_h._footsteps(_flat(_h.global_position - before).length(), v.length())


func _drag(delta: float) -> void:
	if _h._door != null and _h._door != _opening:
		_opening = _h._door
		_still_for = 0.0
		_make_room()
	if _opening != null and _wait_for_door(delta):
		return
	var slack := _flat(_h.global_position - _p.global_position).length() - LEAD
	var there := _h._move(delta, DRAG_SPEED * _h.genes.speed * clampf(1.2 - slack, 0.35, 1.0))
	if _h.state != Hunter.State.CATCHING:      # it was made to think of something else: the way was barred
		_h.state = Hunter.State.CATCHING
		_cut()
		return
	if _h._path != _planned:      # it has thought of another way
		_round_open_doors()
	# Trembling on the spot is not getting on.
	_still_for += delta
	if _flat(_h.global_position - _mark).length() > 0.25:
		_mark = _h.global_position
		_still_for = 0.0
	elif _still_for > WEDGED and _off_floor(_h.global_position) > 0.02:
		# Out over the corner of it, to where there is floor again.
		_h.global_position += _flat(_b.snap_to_nav(_h.global_position) - _h.global_position).limit_length(0.5 * delta)
	if _trail[-1].distance_to(_h.global_position) > 0.08:
		_trail.append(_h.global_position)
	if there:
		if _flat(_h.global_position - DOOR_STAND).length() < 0.7:
			_go(Step.THROW)
			_from = Vector3.INF
			_behind = _clear_of_the_door()
			Sfx.play_at(&"rattle", _b.entry_door.handle_world(), -5.0, Sfx.rpitch(0.9))
		else:
			_cut()
	elif _still_for > BARRED:
		_cut()


## The floor it finds its way on knows no doors. Where one stands open across it, the way goes round its edge.
func _round_open_doors() -> void:
	var way := PackedVector3Array([_h.global_position]) + _h._path.slice(_h._path_i)
	for d: Draggable in _b.doors.values():
		if d.open_fraction() > 0.03 and not (d.is_blocking() and _leads_through(way, d.portal)):      # what is in its way it opens
			way = _round_the_leaf(way, d)
	_h._path = way
	_h._path_i = 1
	_planned = way


func _leads_through(way: PackedVector3Array, portal: RoomGraph.Portal) -> bool:
	for i in range(1, way.size()):
		if absf(way[i].y - portal.pos.y) < 1.6 and _flat(Geometry3D.get_closest_point_to_segment(portal.pos, way[i - 1], way[i]) - portal.pos).length() < 0.45:
			return true
	return false


func _round_the_leaf(way: PackedVector3Array, d: Draggable) -> PackedVector3Array:
	const ROOM := 0.42           # as near as its middle may come to the edge
	const AGAINST := 0.36        # and to the face
	var hinge := d.global_position
	var along := _flat(d.global_basis.x).normalized()
	var edge := hinge + along * d.leaf_size.x
	var beyond := edge + along * 0.2
	var first := -1
	var last := -1
	for i in range(1, way.size()):
		if absf(way[i].y - hinge.y) < 1.0 and Geometry2D.segment_intersects_segment(_plan(way[i - 1]), _plan(way[i]), _plan(hinge), _plan(beyond)) != null:
			first = i if first < 0 else first
			last = i
	if first < 0:
		return way
	# What lies right up against it goes too.
	while first > 1 and _from_line(way[first - 1], hinge, edge) < AGAINST:
		first -= 1
	while last < way.size() - 1 and _from_line(way[last], hinge, edge) < AGAINST:
		last += 1
	var across := along.cross(Vector3.UP)
	var side := signf(across.dot(way[last] - hinge))
	if signf(across.dot(way[first - 1] - hinge)) == side:
		return way.slice(0, first) + way.slice(last)
	var out := way.slice(0, first)
	for at: Vector3 in [edge + along * ROOM, edge + across * side * ROOM]:
		var free := _b.snap_to_nav(at)
		out.append(free if _flat(free - at).length() < 0.3 else at)
	return out + way.slice(last)


static func _plan(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


static func _from_line(at: Vector3, a: Vector3, b: Vector3) -> float:
	return _plan(at).distance_to(Geometry2D.get_closest_point_to_segment(_plan(at), _plan(a), _plan(b)))


## A door that opens towards you needs room to do it, as every door does: where the two of you stand meanwhile. It has its
## hand on the handle first, and looks round for such a place a little at a time (_look_round).
func _make_room() -> void:
	_wait_it = _h.global_position
	_wait_you = _p.global_position
	_places.clear()
	_for_it.clear()
	_for_you.clear()
	_best_it = _wait_it
	_best_you = _wait_you
	_least = INF
	_looked = 0
	var hinge := (_opening.get_parent() as Node3D).global_transform * _opening.base_pos
	var most := _opening.max_value if absf(_opening.max_value) > absf(_opening.min_value) else _opening.min_value
	_shut_way = Basis(Vector3.UP, _opening.base_yaw) * Vector3.RIGHT
	_open_way = Basis(Vector3.UP, _opening.base_yaw + signf(most) * PI * 0.5) * Vector3.RIGHT
	_pin = hinge
	_tip = hinge + Basis(Vector3.UP, _opening.base_yaw + most * 0.8) * Vector3.RIGHT * (_opening.leaf_size.x + 0.36)
	_sweep = _opening.leaf_size.x + 0.42      # Draggable._blocked: as near as a body may be
	# It goes where it can get out of again. You are dragged, and may lie half under the bed.
	if _off_the_swing(_wait_it) and not _behind_it(_wait_it, _opening.portal.pos):
		if _off_the_swing(_wait_you):
			return
		_for_it.append(_wait_it)
	if _off_the_swing(_wait_you):
		_for_you.append(_wait_you)
	var middle := (_wait_it + _wait_you) * 0.5
	for x in range(-5, 6):
		for z in range(-5, 6):
			if x * x + z * z < 30:
				_places.append(Vector3(middle.x + x * 0.3, _wait_it.y, middle.z + z * 0.3))
	for i in 7:      # right at the edge of its swing there is often just enough room for one
		var on_edge := hinge + _shut_way.slerp(_open_way, i / 6.0) * (_sweep + 0.02)
		_places.append(Vector3(on_edge.x, _wait_it.y, on_edge.z))


func _off_the_swing(at: Vector3) -> bool:
	var to := _flat(at - _pin)
	return to.dot(_open_way) < 0.0 or to.dot(_shut_way) < -0.75 or to.length() > _sweep


## A few places, and when it has seen them all a few pairs of them, each step: long done by the time the handle gives.
func _look_round() -> void:
	if _looked < _places.size():
		for i in mini(LOOKS, _places.size() - _looked):
			var at := _places[_looked]
			_looked += 1
			if not _off_the_swing(at):
				continue
			var off := _off_floor(at)
			if off > 0.3 or not _clear(_best_it, at):
				continue
			_for_you.append(at)
			if off < 0.05 and not _behind_it(at, _opening.portal.pos):
				_for_it.append(at)
		return
	var tries := 3
	while tries > 0 and not _for_it.is_empty():
		var it := _for_it[-1]
		_for_it.resize(_for_it.size() - 1)
		var steps := _flat(it - _h.global_position).length()
		if steps < _least and steps > 0.05:
			steps += _in_the_way(_h.global_position, it) * 2.0
		if steps >= _least:
			continue
		tries -= 1
		for you in _for_you:
			var apart := _flat(it - you).length()
			var cost := steps + _flat(you - _p.global_position).length() + absf(apart - LEAD) * 2.0
			if cost >= _least or apart < 0.6 or apart > 1.1:
				continue
			cost += _in_the_way(it, you) + _in_the_way(_p.global_position, you) + (1.0 if _behind_it(it, you) else 0.0)
			# Not past it so close that your face goes through its ribs.
			var past := _flat(it - Geometry3D.get_closest_point_to_segment(it, _p.global_position, you)).length()
			cost += maxf(0.0, 0.6 - past) * 5.0
			if cost < _least:
				_least = cost
				_best_it = it
				_best_you = you
	if _for_it.is_empty() and _least < INF:
		_wait_it = _best_it
		_wait_you = _best_you
		_least = INF


## Whether the open leaf stands between the two.
func _behind_it(from: Vector3, to: Vector3) -> bool:
	return Geometry2D.segment_intersects_segment(Vector2(from.x, from.z), Vector2(to.x, to.z), Vector2(_pin.x, _pin.z), Vector2(_tip.x, _tip.z)) != null


## The straight way from one to the other, or round the edge of the open leaf.
func _round_it(from: Vector3, to: Vector3) -> PackedVector3Array:
	if _behind_it(from, to):
		return PackedVector3Array([from, Vector3(_tip.x, from.y, _tip.z), to])
	return PackedVector3Array([from, to])


## How far off the free floor the straight way between the two leads: a bed, a table, knee high things.
func _in_the_way(from: Vector3, to: Vector3) -> float:
	var worst := 0.0
	for k: float in [0.25, 0.5, 0.75]:
		var at := from.lerp(to, k)
		worst = maxf(worst, _flat(_b.snap_to_nav(at) - at).length())
	return worst * 4.0


## Its hand on the handle, then a step back with the leaf, and you with it. False once the way is free.
func _wait_for_door(delta: float) -> bool:
	_still_for += delta
	_look_round()
	_h.velocity.x = 0.0
	_h.velocity.z = 0.0
	if _h._door != null:
		_h._work_door(delta)
	if _h.state != Hunter.State.CATCHING or _still_for > 14.0:
		_h.state = Hunter.State.CATCHING
		_cut()
		return true
	if _h._door == null and (not _opening.ai_busy or _opening.open_fraction() > 0.74 or _still_for > 9.0):
		# Through the middle of it, and on.
		var at := _opening.portal.pos
		var side := _flat(_h.global_position - at)
		var out := Basis(Vector3.UP, _opening.base_yaw) * Vector3.BACK
		out *= signf(side.dot(out))
		at.y = _h.global_position.y
		_h._go(DOOR_STAND)
		var on := _b.find_path(at - out * 0.7, _h._dest)
		_h._path = _round_it(_h.global_position, at + out * 0.75) + PackedVector3Array([at - out * 0.7]) + on.slice(1)
		_h._path_i = 1
		_round_open_doors()
		_trail = _round_it(_p.global_position, _h.global_position)
		_still_for = 0.0
		_mark = _h.global_position
		_opening = null
		return false
	if _h._door == null or _h._door_timer < 0.5:
		_walk_to(_wait_it, 1.1, _opening.portal.pos, delta)
	return true


## You go where it has gone, an arm behind. That way is always free: it has just walked it.
func _follow(delta: float) -> void:
	if _opening != null:
		var was := _p.global_position
		if _h._door == null or _h._door_timer < 0.5:
			_p.global_position = was.move_toward(Vector3(_wait_you.x, was.y, _wait_you.z), delta * 1.1)
		_drag_over(was.distance_to(_p.global_position))
		_look_after_it(delta)
		return
	var to := _h.global_position
	var rest := LEAD - (0.035 * sin(_h._gait) if Game.camera_motion else 0.0)      # every step of it is a pull
	var keep := 0
	for i in range(_trail.size() - 1, -1, -1):
		var bit := _trail[i].distance_to(to)
		keep = i
		if bit >= rest:
			to = to.move_toward(_trail[i], rest)
			break
		rest -= bit
		to = _trail[i]
	if keep > 1:
		_trail = _trail.slice(keep - 1)
	var before := _p.global_position
	_p.velocity = Vector3.ZERO
	_p.global_position = before.move_toward(to, delta * 3.2)
	_drag_over(before.distance_to(_p.global_position))
	_look_after_it(delta)


func _look_after_it(delta: float) -> void:
	var at_it := _flat(_h.global_position - _p.global_position)
	_view(delta, _yaw_to(at_it) if at_it.length() > 0.3 else _yaw, 0.16, 0.78, 1.3)


## Cloth and heels over whatever the floor is made of there, and what they leave on it.
func _drag_over(moved: float) -> void:
	if _b.water != null and _b.water.tracks != null:
		_heels = _b.water.tracks.call(&"drag", _heels, _p.global_position)
	_slid += moved
	if _slid < 0.55:
		return
	_slid = _dice.randf_range(-0.2, 0.12)
	var clip: StringName = {&"glass": &"step_glass", &"plaster": &"step_glass", &"leaves": &"step_leaves", &"water": &"step_water"}.get(_b.surface_at(_p.global_position), &"rustle")
	Sfx.play(clip, _dice.randf_range(-17.0, -11.0), Sfx.rpitch(0.8, 0.12))
	if _dice.randf() < 0.3:
		Sfx.play(&"knock", _dice.randf_range(-22.0, -15.0), Sfx.rpitch(0.7, 0.15))
		Game.vibrate(18, 0.3)
	if clip == &"step_water":
		_b.ripple_at(_p.global_position, 1.2)


## Where you lie while it opens the front door: behind it, and out of the swing of the leaf, which would stop against you.
## From there the way out leads past it and not through it.
func _clear_of_the_door() -> Vector3:
	var d := _b.entry_door
	var way := _flat(_p.global_position - DOOR_STAND).normalized()
	if way == Vector3.ZERO:
		way = Vector3.FORWARD
	for i in 37:
		var at := DOOR_STAND + way.rotated(Vector3.UP, (i + 1) / 2 * (1 if i % 2 else -1) * PI / 18.0) * LEAD
		if _flat(at - d.global_position).length() > d.leaf_size.x + 0.44 and _from_line(DOOR_STAND, at, DOORSTEP) > 0.5 and _off_floor(at) < 0.1:
			return at
	return DOOR_STAND + way * LEAD


## And out.
func _throw_from(at: Vector3) -> void:
	if step != Step.THROW:
		_go(Step.THROW)
	_from = at
	time = 0.0
	Sfx.play(&"whoosh", -9.0, Sfx.rpitch(0.7))
	Game.vibrate(90, 0.8)


## The door is pulled open, and out you go: over the sill, down the steps.
func _slide(delta: float) -> void:
	var d := _b.entry_door
	if _from == Vector3.INF:
		# It pulls you round behind it by the arm first.
		var was := _p.global_position
		var arm := _flat(was - _h.global_position)
		var turn := arm.signed_angle_to(_flat(_behind - _h.global_position), Vector3.UP)
		arm = arm.normalized().rotated(Vector3.UP, clampf(turn, -1.1 / LEAD * delta, 1.1 / LEAD * delta)) * LEAD
		var near := _h.global_position + arm
		_p.global_position = was.move_toward(Vector3(near.x, was.y, near.z), delta * 1.3)
		_drag_over(was.distance_to(_p.global_position))
		_view(delta, _yaw_to(_flat(DOORSTEP - _p.global_position)), 0.12, 0.78, 1.3)
		var clear := _flat(_p.global_position - _behind).length() < 0.1
		if clear and not d.ai_busy and d.open_fraction() < 0.7 and time > 0.5:
			d.ai_open(1.1)
		if clear and d.open_fraction() >= 0.7:
			_throw_from(_p.global_position)
		elif time > 6.0:
			_cut()
		return
	if not d.ai_busy and d.open_fraction() < 0.78:      # held open until you are through
		d.ai_open(0.6)
	var out: Vector3 = _main.WAKE_SPOT
	var sill := DOORSTEP if _from.z < DOORSTEP.z else _from
	var first := _flat(sill - _from).length()
	var whole := first + _flat(out - sill).length()
	var t := clampf(time / 2.1, 0.0, 1.0)
	var gone := whole * (1.0 - (1.0 - t) * (1.0 - t))
	var at := _from.lerp(sill, gone / maxf(first, 0.01)) if gone < first else sill.lerp(out, (gone - first) / maxf(whole - first, 0.01))
	var under := _ray(Vector3(at.x, _p.global_position.y + 0.8, at.z), Vector3.DOWN * 2.0, 1)
	at.y = move_toward(_p.global_position.y, (under.position as Vector3).y if not under.is_empty() else 0.0, delta * 2.0)
	_drag_over(_flat(at - _p.global_position).length())
	_p.velocity = Vector3.ZERO
	_p.global_position = at
	_pull = move_toward(_pull, 0.0, delta * 1.6)
	_view(delta, 0.0 if at.z > 14.4 else _yaw, 0.05, 0.42, 1.3)      # past the frame first, or the wall beside it is all you see
	if at.z > 15.0 and not _landed:
		_landed = true
		Sfx.play(&"thud", -4.0, 0.7)
		Game.vibrate(130, 0.9)
		_p.shake(0.45 if Game.camera_motion else 0.0)
		if _p.flashlight_on:      # knocked out by the step
			_p._set_flashlight(false, true)
			Sfx.play(&"flashlight_click", -12.0, 0.9)
	if t >= 1.0:
		_go(Step.DOOR)
		_h._go(BACK_IN)


## On the ground, looking back at the door until it is shut. Then you get up.
func _lie(delta: float) -> void:
	_p.velocity = Vector3.ZERO
	if _on_step and _h.global_position.z > 13.6 and not _b.entry_door.ai_busy and _b.entry_door.open_fraction() < 0.78:
		_b.entry_door.ai_open(0.6)      # it has to get in itself first
	_view(delta, 0.0, 0.06, 0.42 if time < 1.4 else Player.EYE_CROUCH if _p.crouching else Player.EYE_STAND, 0.75)
	var facing := absf(angle_difference(_yaw, 0.0)) < 0.06
	if (_b.entry_door.open_fraction() < 0.01 and facing and time > 3.0) or time > 7.0:
		_finish(true)


## The short way: what the comfort switch asks for, and what is left when the way to the door is barred.
func _cut() -> void:
	_go(Step.CUT)
	(_main.overlays as Overlays).fade_to(1.0, 0.3)


## `seen`: you came out of that door with your eyes open, so you stay as you lie there.
func _finish(seen: bool) -> void:
	var at := _p.global_position
	var yaw := _p.rotation.y
	var pitch := _p._pitch
	var eye := _p._eye
	step = Step.FREE
	ended = &"out" if seen else &"cut"
	_free_you()
	_main._put_out(_count)
	if seen:
		_p.global_position = at
		_p.rotation.y = yaw
		_p._last_yaw = yaw
		_p._pitch = pitch
		_p._head.rotation.x = pitch
		_p._eye = eye
		_p._rig_basis = _p.cam.global_basis
	else:
		Sfx.play(&"thud", -4.0, 0.7)
		(_main.overlays as Overlays).fade_to(0.0, 1.6)
	Game.state = Game.State.PLAYING
	over.emit(ended)
	_main.saver.save()


# ------------------------------------------------------------ what you see and hear of it

## What it is heard doing while it has you (hunter.gd asks): breath in dB, how fast it breathes, and its hum in dB.
## Close to your ear, quicker while it is on something it likes. On its way to the door it hums again: for it this is over.
func voice() -> Vector3:
	if step >= Step.THROW:
		return Vector3(-14.0, 0.9, -80.0)
	var keen := maxf(shock, clampf(wants.worth(_hand, _h.genes), 0.0, 1.0) if _hand != &"" else 0.0)
	var slow := 0.05 * sin(time * 0.7)
	if step == Step.DRAG:
		return Vector3(-9.0, 1.0 + slow, -80.0 if time < 2.0 else -13.0)
	return Vector3(-3.0, lerpf(0.8, 1.25, keen) + slow, -80.0)


func _process(delta: float) -> void:
	if step != Step.FREE:
		_show_arm(delta)
		_show_hand(delta)
	if is_instance_valid(_load_prop) and is_instance_valid(Game.hunter):
		_put_in_hand(_load_prop, Game.hunter)
	if step != Step.FREE and is_instance_valid(_pack_prop) and _pack_prop.get_parent() == _h:
		_put_in_hand(_pack_prop, _h)


func _put_in_hand(thing: Node3D, h: Hunter) -> void:
	if h._body != null:
		thing.position = h._body.joint("hand_R") + Vector3(0.0, -0.09, -0.04)


## The arm it has hold of is drawn out towards it, and the torch goes with the arm. It is turned aside, so the beam lies
## along it and not in its face.
func _show_arm(delta: float) -> void:
	var k := smoothstep(0.0, 1.0, _pull)
	var jerk := sin(time * 21.0) * _tug * _tug * (1.0 if Game.camera_motion else 0.3)
	var high := smoothstep(0.35, 1.0, _pull)        # dragged, it is up over your head
	_p._rig.position += Vector3(0.03 * k, 0.05 * k + 0.10 * high + 0.008 * jerk, -0.07 * k - 0.05 * high)
	_p._rig.global_basis = _p._rig.global_basis * Basis.from_euler(Vector3(0.10 * k + 0.22 * high + 0.03 * jerk, -0.42 * k + 0.25 * high, -0.12 * k))
	# Dragged, your wrist is where its hand is: its arm is no longer than that, so yours is pulled up to meet it, elbow
	# down. Never so far that one could see where your arm ends.
	var dragged := step == Step.DRAG or (step == Step.THROW and _from == Vector3.INF)
	_lift = move_toward(_lift, 1.0 if dragged else 0.0, delta * 1.6)
	_p._rig.global_basis = _p._rig.global_basis * Basis.from_euler(Vector3(0.64 * smoothstep(0.0, 1.0, _lift), 0.0, 0.0))
	var wrist := _p.cam.to_local(_grip())
	if dragged:
		var gap := _p.cam.to_local(_h.to_global(_h._body.joint("hand_L"))) - (wrist + _meet)
		_meet += gap.limit_length(maxf(gap.length() - 0.07, 0.0)) * minf(1.0, delta * 7.0)
		_meet += (Vector3(0.09, -0.12, -0.33) - wrist - _meet) * minf(1.0, delta * 1.2)      # where it hangs by itself
		_meet = (wrist + _meet).clamp(Vector3(-0.12, -0.22, -0.42), Vector3(0.24, -0.12, -0.18)) - wrist
	else:
		_meet = _meet.move_toward(Vector3.ZERO, delta * 0.5)
	_p._rig.position += _meet


## Where its fingers are: round your wrist.
func _grip() -> Vector3:
	return _p._rig.global_transform * ARM


## Your free hand, with what is in it.
func _show_hand(delta: float) -> void:
	_hand_out = move_toward(_hand_out, 1.0 if _hand != &"" else 0.0, delta * 3.0)
	if _hand == &"" or not is_instance_valid(_prop):
		return
	var k := smoothstep(0.0, 1.0, _hand_out)
	var shiver := Vector3(sin(time * 13.0), sin(time * 17.0 + 1.0), 0.0) * 0.0016
	var at := Vector3(-0.20, -0.42, -0.14).lerp(Vector3(-0.09, -0.165, -0.45), k) + shiver
	var turn := Basis.from_euler(Vector3(0.5, -0.15, 0.0).lerp(Vector3(0.40, -0.12, -0.55), k))
	var held := _p._held
	held.left.visible = true
	held.left.transform = Transform3D(turn, at)
	held._shape(&"grab", clampf(1.12 - _girth * 7.5, 0.3, 1.0))
	held._shape(&"push", 0.0)
	held._shape(&"fling", 0.0)
	_prop.transform = Transform3D(turn * Basis(Vector3.BACK, -PI * 0.5), at + turn * Vector3(0.004, -0.020 - _girth * 0.5, -0.074))


## Its body while it has you (HunterBody asks once a frame): one hand on your wrist, the other and the face on whatever it
## is busy with, and how it stands says how it is.
func pose(h: Hunter, p: HunterBody.Pose, delta: float) -> void:
	var grip := h.to_local(_grip())
	var from := Vector3(-0.2, 1.35, -0.1)
	var way := (grip - from).normalized()
	p.hand[0] = grip - way * 0.07
	p.reach[0] = way
	p.palm[0] = Vector3(0.55, -0.7, 0.25)
	p.elbow[0] = Vector3(-1.0, -0.4, 0.2)
	p.curl[0] = 0.85
	p.shrug[0] = 0.15
	p.curl[1] = 0.35
	if step == Step.DRAG or step == Step.DOOR or (step == Step.THROW and _from == Vector3.INF):
		_pose_walking(h, p)
		return
	var t := h.state_time
	var bent := 1.0 if low else 0.0
	p.hips = Vector3(0.03 * sin(t * 0.9), lerpf(0.94, 0.62, bent), lerpf(0.02, 0.16, bent))
	p.pelvis = Vector3(lerpf(-0.12, -0.42, bent), 0.0, 0.04 * sin(t * 0.7) + 0.10 * wants.pain)
	p.knee_out = lerpf(0.25, 0.5, bent)
	# Where the face goes.
	var at := _gaze_at(h)
	_look = _look.lerp(at, 1.0 - exp(-delta * 3.5))
	var to := _look - Vector3(0.0, lerpf(1.5, 0.95, bent), -0.28)
	var yaw := clampf(atan2(-to.x, -to.z), -1.1, 1.1)
	var up := clampf(atan2(to.y, Vector2(to.x, to.z).length()), -0.9, 0.5)
	var close := 0.0 if _gaze == &"noise" else (1.0 if _gaze == &"hand" else 0.6)
	p.spine = Vector3(lerpf(-0.30, -0.62, bent) - 0.14 * close + minf(up, 0.0) * 0.25, yaw * 0.35, 0.05 * sin(t * 0.8) + 0.10 * wants.pain)
	p.head = Vector3(up, yaw, (0.10 + 0.22 * wants.curiosity(h.genes)) * sin(t * 0.55 + _gaze_left * 0.3))
	p.neck = 0.6
	p.jaw = 0.22 + 0.35 * wants.hunger * (0.6 + 0.4 * sin(t * 1.9)) + (0.2 if step == Step.TEAR else 0.0)
	# What its other hand does.
	var goal := Vector3(0.30, 1.35, -0.62)
	match _gaze:
		&"pack":
			goal = h.to_local(_pack_at()) + Vector3(0.05 * sin(t * 3.1), 0.05 * sin(t * 2.3), 0.06)
		&"hand":
			goal = h.to_local(_p.cam.global_transform * Vector3(-0.08, -0.12, -0.60))
			goal = goal.lerp(Vector3(0.25, 1.1, -0.40), 1.0 - smoothstep(0.4, _smell, _hand_time))
		&"torch":
			goal = h.to_local(_p._rig.global_transform * Vector3(-0.05, 0.03, -0.12))
		&"wound":
			goal = Vector3(-0.02, 1.02, -0.24)      # its own ribs
		&"noise":
			goal = Vector3(0.42, 1.0, -0.15)
		_:
			# Flat on the wall beside your head.
			var wall := _p.global_position - _face * (WALL - 0.05) - _face.cross(Vector3.UP) * 0.36 + Vector3.UP * (_p._eye + 0.02)
			goal = h.to_local(wall) if not low else Vector3(0.36, 0.45, -0.75)
	if _done > 0.0 or (not keeps.is_empty() and _gaze != &"hand" and _gaze != &"pack"):
		goal = Vector3(0.16, 1.18, -0.30)           # what it got goes to its mouth, or what is there
		p.curl[1] = 0.7
	p.hand[1] = goal
	p.reach[1] = (goal - Vector3(0.2, 1.35, -0.1)).normalized()
	p.palm[1] = Vector3(-0.6, -0.4, -0.5)
	p.elbow[1] = Vector3(1.0, -0.4, 0.2)


## On its way with you: bent into the pull, one arm back. Now and then it looks round.
func _pose_walking(h: Hunter, p: HunterBody.Pose) -> void:
	var t := h.state_time
	var back := step != Step.DOOR
	# You are low and behind it: that shoulder goes down and back to you.
	p.hips = Vector3(0.0, 0.79 if back else 0.88, 0.05)
	p.pelvis = Vector3(-0.16, 0.25, 0.10) if back else Vector3(-0.22, 0.0, 0.0)
	p.spine = Vector3(-0.22, 0.72, 0.42) if back else Vector3(-0.42, 0.0, 0.0)
	p.head = Vector3(0.16, 1.15 * smoothstep(0.72, 0.95, sin(t * 0.83)) if back else 0.0, 0.12)
	p.jaw = 0.3
	p.elbow[0] = Vector3(-0.8, 0.1, 0.8)
	if not back:
		p.hand[0] = Vector3(-0.33, 0.9, -0.12)
		p.reach[0] = Vector3(-0.1, -1.0, -0.3)
		p.palm[0] = Vector3(1.0, 0.0, 0.45)
		p.curl[0] = 0.4
	var door := _b.entry_door if step == Step.THROW else h._door
	if door != null:
		var at := h.to_local(door.handle_world())
		p.head = Vector3(-0.05, 0.4 * signf(at.x), 0.12)
		p.hand[1] = Vector3(at.x, 0.0, at.z).limit_length(0.72) + Vector3(0.0, at.y + 0.02, 0.10)
		p.reach[1] = Vector3(-0.4, -0.1, -1.0)
		p.palm[1] = Vector3(-0.3, -1.0, -0.4)
		p.elbow[1] = Vector3(1.0, -0.5, 0.3)
		p.curl[1] = 0.95
		return
	p.hand[1] = Vector3(0.36, 0.92, -0.12)
	p.reach[1] = Vector3(0.1, -1.0, -0.2)
	p.palm[1] = Vector3(-1.0, 0.0, 0.3)
	p.curl[1] = 0.8 if is_instance_valid(_pack_prop) and _pack_prop.get_parent() == h else 0.4


## In its own space.
func _gaze_at(h: Hunter) -> Vector3:
	match _gaze:
		&"pack":
			return h.to_local(_pack_at())
		&"hand":
			return h.to_local(_p.cam.global_transform * Vector3(-0.05, -0.15, -0.50))
		&"torch":
			return h.to_local(_p._rig.global_position)
		&"wound":
			return Vector3(-0.1, 0.9, -0.45)
		&"noise":
			return h.to_local(_noise_at)
	return h.to_local(_p.head_position())


# ------------------------------------------------------------ fingers and keys

## How hard you pull against it, 0..1.
func _struggle() -> float:
	if not Game.touch_ui:
		return _p._keyboard_move().length()
	var pulling := thumb()
	return minf(pulling[1].length(), 1.0) if not pulling.is_empty() else 0.0


## The thumb on the stick side: where it came down, and how far it is from there, in reaches of the stick. Empty: there is none.
func thumb() -> PackedVector2Array:
	for f: Dictionary in _fingers.values():
		if f.role == &"stick":
			return [f.at - f.travel, f.travel / (Hud.STICK_REACH * (_main.hud as Hud)._s)]
	return []


func _turn_eyes(px: Vector2, gain: float = 1.0) -> void:
	var k := 0.0042 * Game.look_sensitivity * gain
	_glance.x = clampf(_glance.x - px.x * k, -GLANCE.x, GLANCE.x)
	_glance.y = clampf(_glance.y - px.y * k, -GLANCE.y, GLANCE.y)


func _finger_down(index: int, at: Vector2) -> void:
	_fingers[index] = {"role": &"stick" if (_main.hud as Hud)._on_stick_side(at) else &"look", "travel": Vector2.ZERO, "at": at}


## The same buttons as ever, for what they are nearest to: the light is the light, the hand that throws holds out, and
## going limp lets the pack slide. A finger on a thing pulls it over. Pushed far up on the stick side, the thumb brings the
## free hand forward too, so whoever fights it finds that hand.
func _input(event: InputEvent) -> void:
	if step == Step.FREE or get_tree().paused:
		return
	var hud: Hud = _main.hud
	if Game.touch_ui:
		if event is InputEventScreenTouch:
			var touch := event as InputEventScreenTouch
			if not touch.pressed:
				var f: Dictionary = _fingers.get(touch.index, {})
				_fingers.erase(touch.index)
				if f.get("role") == &"look" and (f.travel as Vector2).length() < 40.0 * hud._s:
					pull_over(touch.position)
				return
			hud.wake()
			var on := hud.button_at(touch.position)
			if on != &"":
				hud._pressed_button = on
				hud._pressed_flash = 0.14
				_fingers[touch.index] = {"role": &"button"}      # however it slides on there, it is nothing else
			match on:
				&"light":
					torch()
				&"throw":
					hold_out()
				&"crouch":
					drop_pack()
				&"pause":
					(_main.overlays as Overlays).open_pause()
				_:
					_finger_down(touch.index, touch.position)
		elif event is InputEventScreenDrag:
			var drag := event as InputEventScreenDrag
			if not _fingers.has(drag.index):      # it was on the glass already when it got you
				_finger_down(drag.index, drag.position)
			var f: Dictionary = _fingers[drag.index]
			if f.role == &"button":
				return
			f.travel += drag.relative
			f.at = drag.position
			if f.role == &"look":
				_turn_eyes(drag.relative * 720.0 / maxf(hud.size.y, 1.0))
			elif not f.has("done") and f.travel.y < -110.0 * hud._s and -f.travel.y > absf(f.travel.x) * 1.6:
				f.done = true
				hold_out()
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_turn_eyes((event as InputEventMouseMotion).relative, 0.55)
	elif event is InputEventMouseButton and event.pressed:
		if (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			pull_over(_p._screen_center())
		elif (event as InputEventMouseButton).button_index == MOUSE_BUTTON_RIGHT:
			hold_out()
	elif event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).physical_keycode:
			KEY_F:
				torch()
			KEY_G:
				hold_out()
			KEY_C, KEY_CTRL:
				drop_pack()
			KEY_E:
				pull_over(_p._screen_center())


# ------------------------------------------------------------ kept between sessions (main.gd)

## While it has you the run says so itself (main.gd, `caught_at`). This is what stays when nobody is held.
func to_save() -> Dictionary:
	return {"wants": wants.to_save(), "keeps": keeps.duplicate(), "mercy": _mercy}


func from_save(d: Dictionary) -> void:
	wants.from_save(SaveFile.field(d, "wants", {}))
	keeps = SaveGame.items({"pack": SaveFile.field(d, "keeps", [])})
	_mercy = SaveFile.field(d, "mercy", 0.0)
