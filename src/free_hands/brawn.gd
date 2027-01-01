class_name Brawn
extends RefCounted
## What the one who stayed can shift, and for how long it tries. The child and the nurse share it
## (free_hunter.gd, free_nurse.gd): both push with so many newtons, and what stands in their way holds
## so many (matter.gd). Nothing here knows what a barricade is.

const HELD := 24.0                # newtons: a door that gives this much back is being held against it
const GIVE_UP_FOR := 55.0         # s before it tries a way it could not force again
const REACH := 1.1                # m: no further off than this could it touch anybody

var given_up: Array = []          # [place, until when]: ways it could not force
var strain := 0.0                 # seconds of pushing with nothing to show for it
var strain_on: Object             # what it was pushing against
var heave := 0.0                  # clock of one shove after another
var reel := 0.0                   # seconds it is off balance after being hit
var blows := 0                    # shoulders it has put into doors: what makes arms (neighbours.gd)

var _h: Hunter
var _door_best := 0.0             # the furthest it has forced this door


func _init(hunter: Hunter) -> void:
	_h = hunter


static func of(hunter: Hunter) -> Brawn:
	if hunter is FreeHunter:
		return (hunter as FreeHunter).brawn
	return (hunter as FreeNurse).brawn if hunter is FreeNurse else null


## How hard it can push: as hard as it wants you, with the arms it has.
func strength() -> float:
	var push := Matter.DRIFT
	match _h.state:
		Hunter.State.INVESTIGATE, Hunter.State.SEARCH:
			push = Matter.LOOK
		Hunter.State.HUNT:
			push = Matter.HUNT
	return push * _h.genes.strength * (Matter.RAGE if _h.enraged > 0.0 else 1.0)


## Something hit it. It needs no ears to know where that came from, and enough
## weight knocks it off its stride.
static func struck(hunter: Hunter, velocity: Vector3, mass: float) -> void:
	var b := of(hunter)
	if b == null or hunter.state == Hunter.State.CATCHING or hunter.grace > 0.0 or velocity.length() < 1.0:
		return
	var from := Vector3(velocity.x, 0.0, velocity.z).normalized() * -4.0
	b.reel = clampf((velocity.length() * mass - 5.0) * 0.12, 0.0, 1.4)
	if hunter.state != Hunter.State.STUNNED:
		b.given_up.clear()
		hunter.tune_until = -1.0
		hunter._begin_hunt(hunter.global_position + from)


## True while it is finding its feet again: then it does nothing else.
func reeling(delta: float) -> bool:
	if reel <= 0.0 or _h.grace > 0.0:
		return false
	reel -= delta
	_h.state_time += delta
	_h.enraged = maxf(0.0, _h.enraged - delta)
	_h.drowsy = maxf(0.0, _h.drowsy - delta)
	_h._moving = false
	_h._stand(delta)
	_h._update_audio(delta)
	_h._animate(delta)
	_h._update_tension(delta)
	return true


## Heard that clearly, no door is shut for good.
func heard(level: float, thr: float) -> void:
	if level >= thr + 20.0:
		given_up.clear()


## Before it turns to something else: a door it was still pushing at is left as it is.
func let_go() -> void:
	var d := _h._door as FreeDoor
	if d != null and d.ai_busy and d.load >= HELD:
		d.ai_stop()


# ------------------------------------------------------------ ways it could not force

## A way it could not force is as far as it goes, for a while: it walks up to it
## and no further.
func stop_short() -> void:
	for i in range(given_up.size() - 1, -1, -1):
		if Game.now() > float(given_up[i][1]):
			given_up.remove_at(i)
	if given_up.is_empty():
		return
	var path := _h._path
	var from := _h.global_position
	for i in range(_h._path_i, path.size()):
		for no: Array in given_up:
			var at: Vector3 = no[0]
			if absf(from.y - at.y) > 1.6 and absf(path[i].y - at.y) > 1.6:
				continue
			var near := Geometry3D.get_closest_point_to_segment(Vector3(at.x, 0.0, at.z), Vector3(from.x, 0.0, from.z), Vector3(path[i].x, 0.0, path[i].z))
			if Vector2(near.x - at.x, near.z - at.z).length() > 0.5:
				continue
			var back := from - path[i]
			back.y = 0.0
			# An arm's length before it, or right here when it is nearer than that.
			var short := Vector3(near.x, from.y, near.z) + back.normalized() * minf(1.0, Vector2(near.x - from.x, near.z - from.z).length())
			path.resize(i + 1)
			path[i] = short
			_h._path = path
			_h._dest = short
			return
		from = path[i]


## It has pushed as long as it cares to. It goes back to listening, or to
## wherever else it might be, and leaves this way alone for a while.
func give_up_on(at: Vector3) -> void:
	given_up.append([at, Game.now() + GIVE_UP_FOR])
	strain = 0.0
	strain_on = null
	_h._door = null
	if _h.state == Hunter.State.WANDER:
		_h._path = PackedVector3Array()
		_h._path_i = 0
		_h._idle_time = randf_range(1.2, 2.4)
	else:
		_h._begin_search(_h.global_position)


## How long it goes on pushing at what does not move.
func patience() -> float:
	match _h.state:
		Hunter.State.WANDER:
			return 2.6
		Hunter.State.HUNT:
			return 8.0 if _h.enraged <= 0.0 else 12.0
	return 4.6


# ------------------------------------------------------------ things in its way

## What stands in the way it does not go round. It leans into it, and a pile that weighs enough does not
## move. Returns what is left of `speed`; 0 while it gets nowhere.
func wade(delta: float, speed: float) -> float:
	if _h._door != null or _h._path_i >= _h._path.size():
		return speed
	var to := _h._path[_h._path_i] - _h.global_position
	to.y = 0.0
	if to.length() < 0.3:
		return speed
	var dir := to.normalized()
	var pile := _load_ahead(dir)
	if pile <= 0.0 or _h._blocking_door(dir) != null:
		return speed
	return speed * _push_through(pile, delta)


## Newtons of big loose things right in front of it.
func _load_ahead(dir: Vector3) -> float:
	var total := 0.0
	var seen: Array = []
	for body in _h._legs.get_overlapping_bodies():
		var l := body as FreeLoose
		if l == null or l.small or l.carried or seen.has(l):
			continue
		var to := l.global_position - _h.global_position
		to.y = 0.0
		if to.normalized().dot(dir) > 0.15:
			total += Matter.drag(l, seen)
	return total


## The share of its speed that is left with `pile` newtons against its legs, and
## 0 while that is more than it can shift.
func _push_through(pile: float, delta: float) -> float:
	heave += delta
	var push := strength()
	if pile > push * 0.7:
		# Not a steady push any more but one heave after another.
		push *= Matter.HEAVE if fmod(heave, 1.1) < 0.4 else 0.7
	var share := Matter.give(pile, push)
	if share > 0.0:
		strain = maxf(0.0, strain - delta)
		return maxf(share, 0.12)
	if strain_on != _h._legs:
		strain = 0.0
		strain_on = _h._legs
	strain += delta
	if strain > patience():
		give_up_on(_h.global_position - _h.global_basis.z * 0.5)
	return 0.0


## It opens doors itself: a rattle at the handle, then a slow creak. A door that
## is held against it gets the shoulder: slower, a great deal louder, and only for
## as long as it cares to.
func work_door(delta: float) -> void:
	var d := _h._door as FreeDoor
	if strain_on != d:
		strain = 0.0
		strain_on = d
	_h._stand(delta)
	_h._door_timer -= delta
	if not _h._door_opened and _h._door_timer <= 0.0:
		d.locked = false
		d.ai_push = strength()
		d.ai_open(1.5)
		_h._door_opened = true
		_door_best = absf(d.value)
		heave = 0.6
	if not _h._door_opened:
		return
	if not d.is_blocking():
		_h._door = null
		strain = 0.0
	elif d.load >= HELD:
		_shoulder(d, delta)
	elif _h._door_timer < -4.0:
		_h._door = null


func _shoulder(d: FreeDoor, delta: float) -> void:
	heave += delta
	if heave >= 1.1:
		heave = 0.0
		blows += 1
		d.shoulder(strength() * Matter.HEAVE)
	d.ai_push = strength() * (Matter.HEAVE if heave < 0.4 else 0.7)
	if not d.ai_busy:
		d.ai_open(1.5)
	if absf(d.value) > _door_best + 0.03:
		_door_best = absf(d.value)
		strain = maxf(0.0, strain - 1.0)
	else:
		strain += delta
	if strain > patience():
		d.ai_stop()
		give_up_on(d.portal.pos)


## Glass on the floor does not care whose foot it is.
func crunch(speed: float) -> void:
	if Game.building.surface_at(_h.global_position) == &"glass":
		Sfx.play_at(&"step_glass", _h.global_position + Vector3.UP * 0.05, lerpf(-7.0, 0.0, clampf(speed / Hunter.SPEED_HUNT, 0.0, 1.0)), Sfx.rpitch(0.9, 0.1), 4.0)


## Its arms are long, but they do not go through a wall or a shut door.
func walled_off() -> bool:
	var p := Game.player
	if p == null or Vector2(p.global_position.x - _h.global_position.x, p.global_position.z - _h.global_position.z).length() > REACH:
		return false
	var high := minf(1.25, p.head_position().y - p.global_position.y)
	var q := PhysicsRayQueryParameters3D.create(_h.global_position + Vector3.UP * 1.25, p.global_position + Vector3.UP * high, 1)
	return not _h.get_world_3d().direct_space_state.intersect_ray(q).is_empty()
