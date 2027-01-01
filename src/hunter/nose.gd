extends RefCounted
## The hunter's nose (the extra `tracks`). It reads one thing only: the prints on the floor and the draught over them
## (src/world/tracks.gd), the same ones you can see. It never asks where you are.
##
## Hunter hands over to it while it wanders and while it searches (`leads`), and takes over again the moment a sound
## comes in: ears before nose. What you see of it, in this order: the humming stops, the head goes down to the floor and
## swings, it takes the line, now and then the wrong way first, and turns round when it gets weaker. Where the line ends
## it stops with its head up, goes on a little the way you went, casts to the left and to the right, wider each time, and
## back to the last place it was sure of. Then it has it again, or it has lost it. How often it loses it comes from the
## prints alone: an old line has holes in it.

enum { OFF, STOP, FOLLOW, CAST, WIND }

const EVERY := 0.2             # seconds between two breaths while it is not after anything
const PICK_UP := 0.32          # as strong as this it notices a print while it is thinking of something else
const KEEN := 0.30             # and this is enough once it is on the line
const PASSING := 0.5           # metres around its feet, on its way somewhere: it has to cross your line (you leave a print every 0.8)
const STANDING := 1.35         # and when it stands about, which is when it puts its nose down
const AHEAD := 1.35            # the same on the line
const CASTS := 8.0             # how often it looks for the end of a lost line before it lets it be
const SLOW := 0.85             # m/s on a line it can hardly make out
const SURE := 1.5              # and on a fresh one: a little faster than you creep, a good deal slower than you walk

var mode := OFF
# What happened so far (tests read these).
var picked := 0                # lines taken up
var found := 0                 # lines lost and found again
var lost := 0                  # and given up
var turned := 0                # times it had set out the wrong way
var winds := 0                 # times it was the air that told it
var followed := 0              # prints gone along

var _h: Hunter
var _map: Tracks
var _look := 0.0
var _wait := 0.0
var _last := 0.0               # when it was last asked
var _heard := -100.0
var _rest := -100.0            # until then it does not care
var _known := -100.0           # made up to then: it has been along those and nobody was there
var _since := -100.0           # when the print was made that it smells now
var _spot := Vector3.ZERO      # and where that is
var _way := Vector3.FORWARD    # the way you went there
var _back := false             # it follows the line to where it came from
var _wrong := 0.0              # metres until it notices
var _strong := 0.0
var _tries := 0
var _side := 1.0
var _swing := 0.0
var _to := Vector3.ZERO
var _gap := 0.0                # the voice: seconds to the next change
var _pulls := 0
var _in := false
var _db := -80.0


func _init(hunter: Hunter) -> void:
	_h = hunter


func _dice() -> RandomNumberGenerator:
	return _map.dice()


## Asked every tick while it wanders or searches. True: the nose moves it this time.
func leads(delta: float) -> bool:
	if _map == null:
		if Game.building == null or Game.building.water == null:
			return false
		_map = Game.building.water.tracks as Tracks
		if _map == null:
			return false
	var now := Game.now()
	if _h.last_heard_time > _heard or now - _last > 0.3 or (mode != OFF and _h.state != Hunter.State.SEARCH):
		# Something else has had it in the meantime: a sound, the music box, the director's mercy.
		if mode != OFF:
			if _h.state != Hunter.State.SEARCH:
				_known = maxf(_known, _since)      # it was taken off this line, it does not take it up again where it lay
			_drop(3.0 if _h.state == Hunter.State.SEARCH else 9.0)
		_heard = _h.last_heard_time
	_last = now
	_swing += delta
	match mode:
		OFF:
			return _notice(delta, now)
		STOP:
			_wait -= delta
			_h._stand(delta)
			_face(_spot, delta * 2.2)
			if _wait <= 0.0:
				mode = FOLLOW
				_look = 0.0
				_to = Vector3.INF
		FOLLOW:
			_follow(delta)
		CAST:
			_cast(delta)
		WIND:
			_upwind(delta)
	return true


func _drop(rest: float) -> void:
	mode = OFF
	_rest = Game.now() + rest


## It has just had whoever made them in its hand: none of what lies there says anything new, nor what is added in the next `seconds`.
func let_be(seconds: float) -> void:
	_known = maxf(_known, Game.now() + seconds)
	_drop(seconds)


## Half asleep it smells no better than it hears.
func _least(at_ease: float) -> float:
	return at_ease * lerpf(1.0, Hunter.GROGGY, _h.drowsy / Hunter.DROWSY) * (0.85 if _h.enraged > 0.0 else 1.0) / maxf(_h.genes.smell, 0.1)


func _notice(delta: float, now: float) -> bool:
	_look -= delta
	if _look > 0.0 or now < _rest or _h._door != null:
		return false
	_look = EVERY
	var idle := _h.state == Hunter.State.WANDER
	if idle and (now < _h.staged_until or (Game.director != null and Game.director.breather > 0.0)):
		return false
	var stands := (_h._idle_time if idle else _h._search_pause) > 0.0
	var i := _map.along(_h.global_position, STANDING if stands else PASSING, _least(PICK_UP), _known)
	if i >= 0:
		_leave_off(idle)
		picked += 1
		_take(i)
		mode = STOP
		_wait = _dice().randf_range(0.9, 1.7)
		_back = _dice().randf() < 0.4      # two prints, a second apart: nobody can tell which came first
		_wrong = _dice().randf_range(1.8, 4.0)
		return true
	var puff := _map.whiff(_h.global_position) if idle else {}
	if puff.is_empty():
		return false
	_leave_off(true)
	winds += 1
	mode = WIND
	_wait = _dice().randf_range(1.1, 1.9)
	_spot = puff.from
	_way = puff.up
	_since = _known
	return true


## Whatever it was at. The hum is cut off by that, as it is by a sound.
func _leave_off(idle: bool) -> void:
	if idle:
		_h._begin_search(_h.global_position)
	_h.velocity = Vector3.ZERO


func _take(i: int) -> void:
	_way = _map.toes(i)
	_since = _map.born(i)
	_spot = _map.place(i)
	_strong = _map.scent(i)
	followed += 1


func _face(at: Vector3, k: float) -> void:
	var to := at - _h.global_position
	if Vector2(to.x, to.z).length() > 0.15:
		_h.rotation.y = lerp_angle(_h.rotation.y, atan2(-to.x, -to.z), clampf(k, 0.0, 1.0))


# ------------------------------------------------------------ on the line

func _follow(delta: float) -> void:
	_h.state_time = minf(_h.state_time, 3.0)      # as long as it finds the next one this search has only just begun (director.gd)
	_look -= delta
	if _look <= 0.0:
		_look = 0.12
		var i := _map.along(_h.global_position, AHEAD, _least(KEEN), _since, _back)
		if i >= 0:
			var was := _spot
			_take(i)
			if _back:
				_wrong -= was.distance_to(_spot)
			_go_near(_spot)
			if _back and _wrong <= 0.0:
				_turn_round()
				return
		elif _to == Vector3.INF:
			_go_near(_spot)
	var speed := lerpf(SLOW, SURE, smoothstep(KEEN, 0.85, _strong)) * _h.genes.speed
	if _h._move(delta, speed):
		if _back:
			_turn_round()      # where the line begins
		else:
			_lose()


## Weaker with every step: the other way, then.
func _turn_round() -> void:
	turned += 1
	_back = false
	mode = STOP
	_wait = _dice().randf_range(0.45, 0.9)
	_spot = _h.global_position + (_h.global_basis.z).slide(Vector3.UP).normalized()


## It does not walk on the prints, it weaves over them.
func _go_near(at: Vector3) -> void:
	_side = -_side
	_to = at + _way.cross(Vector3.UP) * _side * _dice().randf_range(0.05, 0.24)
	_h._go(_to)


# ------------------------------------------------------------ and off it

func _lose() -> void:
	mode = CAST
	_tries = 0
	_wait = _dice().randf_range(0.6, 1.2)
	_side = -1.0 if _dice().randf() < 0.5 else 1.0
	_look = 0.0


func _cast(delta: float) -> void:
	_look -= delta
	if _look <= 0.0:
		_look = 0.12
		var i := _map.along(_h.global_position, AHEAD, _least(KEEN), _since)
		if i >= 0:
			found += 1
			_take(i)
			mode = STOP
			_wait = _dice().randf_range(0.15, 0.4)
			return
	if _wait > 0.0:
		_wait -= delta
		_h._stand(delta)
		if _wait <= 0.0:
			_next_cast()
	elif _h._move(delta, Hunter.SPEED_SEARCH * 1.1 * _h.genes.speed):
		_wait = _dice().randf_range(0.25, 0.8)


func _next_cast() -> void:
	_tries += 1
	if _tries > int(roundf(CASTS * _h.genes.persistence)):
		_give_up()
		return
	if _tries == 4:
		_h._go(_spot)      # from the beginning
		return
	_side = -_side
	for attempt in 8:
		var angle := _side * _dice().randf_range(0.7, 1.9)
		var far := 0.9 + 0.24 * _tries + _dice().randf_range(-0.2, 0.3)
		if _tries == 1 or _tries == 5:      # straight on, and later on straight on again, further
			angle = _dice().randf_range(-0.3, 0.3)
			far = _dice().randf_range(0.9, 1.4) if _tries == 1 else _dice().randf_range(1.8, 2.6)
		var at := _spot + _way.rotated(Vector3.UP, angle) * far
		var stand := Game.building.snap_to_nav(at)
		if stand.distance_to(at) < 0.5 and _map.open_between(_spot, stand):
			_h._go(stand)
			return
	_h._go(_spot)


## It has been along this one. Only what is newer will do from now on.
func _give_up() -> void:
	lost += 1
	_known = maxf(_known, _since)
	_h._begin_search(_h.global_position)
	_drop(_dice().randf_range(10.0, 18.0))


# ------------------------------------------------------------ on the air

## It does not say who, or how far: only from where. Into the wind, through the door, and there it casts about.
func _upwind(delta: float) -> void:
	_h.state_time = minf(_h.state_time, 3.0)
	if _wait > 0.0:
		_wait -= delta
		_h._stand(delta)
		_face(_spot, delta * 1.6)
		if _wait <= 0.0:
			_h._go(_spot + _way * 1.5)
		return
	_look -= delta
	if _look <= 0.0:
		_look = 0.15
		var i := _map.along(_h.global_position, STANDING, _least(KEEN), _known)
		if i >= 0:
			picked += 1
			_take(i)
			mode = STOP
			_wait = _dice().randf_range(0.3, 0.7)
			_back = false
			return
	if _h._move(delta, Hunter.SPEED_SEARCH * _h.genes.speed):
		_spot = _h.global_position
		_lose()


# ------------------------------------------------------------ what you see and hear of it

## The body calls this with the pose it is about to take (hunter_body.gd).
func pose(p: HunterBody.Pose) -> void:
	if mode == OFF or _h.state != Hunter.State.SEARCH:
		return
	p.aim = 0.0
	if mode == WIND or (mode == CAST and _wait > 0.0):
		# Head up, and it turns from side to side in small jerks: where did it go?
		var turn := sin(_swing * 1.9) + 0.4 * sin(_swing * 5.3)
		p.hips = Vector3(0.0, 0.93, 0.05)
		p.pelvis = Vector3(-0.12, 0.0, 0.0)
		p.spine = Vector3(-0.26, turn * 0.10, 0.0)
		p.head = Vector3(0.40, turn * (0.55 if mode == CAST else 0.22), 0.0)
		p.jaw = 0.46
		for s in 2:
			var x := HunterBody.SIDE[s]
			p.hand[s] = Vector3(x * 0.34, 0.86, -0.20)
			p.reach[s] = Vector3(x * 0.15, -1.0, -0.45)
			p.curl[s] = 0.30
		return
	# Down on the floor, face first, one hand feeling ahead and the other holding it up. It swings wide when it is unsure.
	var unsure := 1.0 if mode == CAST else clampf(1.0 - _strong, 0.2, 0.9)
	var across := sin(_swing * lerpf(4.2, 2.6, unsure))
	p.hips = Vector3(0.0, 0.70, 0.24)
	p.pelvis = Vector3(-0.62, 0.0, 0.0)
	p.spine = Vector3(-1.05, across * lerpf(0.10, 0.34, unsure), 0.0)
	p.head = Vector3(-0.62, across * lerpf(0.22, 0.75, unsure), across * 0.12)
	p.neck = 0.6
	p.jaw = 0.30
	p.knee_out = 0.42
	for s in 2:
		var x := HunterBody.SIDE[s]
		p.hand[s] = Vector3(x * 0.30 + across * 0.10, 0.16 + 0.10 * maxf(0.0, across * x), -0.62 - 0.08 * across * x)
		p.reach[s] = Vector3(x * 0.15, -0.55, -1.0)
		p.palm[s] = Vector3(-x * 0.2, -1.0, 0.2)
		p.elbow[s] = Vector3(x, 0.2, 0.4)
		p.curl[s] = 0.24


## Its own breath, the recording it always had, let through in short pulls: two to five quick ones, then a long one out.
## After Hunter has said how loud everything is.
func voice(delta: float) -> void:
	if mode == OFF or _h.state != Hunter.State.SEARCH or _map == null:
		_db = -34.0
		return
	_gap -= delta
	if _gap <= 0.0:
		if _pulls <= 0:
			_in = false
			_pulls = Sfx.rng.randi_range(2, 5)
			_gap = Sfx.rng.randf_range(0.5, 1.3) * (0.6 if mode == CAST else 1.0)
		else:
			_in = not _in
			_gap = Sfx.rng.randf_range(0.09, 0.15) if _in else Sfx.rng.randf_range(0.05, 0.10)
			if not _in:
				_pulls -= 1
	var resting := not _in and _gap > 0.12
	_db = move_toward(_db, -2.0 if _in else (-15.0 if resting else -34.0), delta * 420.0)
	_h._breath.volume_db = _db + float(_h._occl.db)
	_h._breath.pitch_scale = 2.1 if _in else (0.95 if resting else 1.6)
