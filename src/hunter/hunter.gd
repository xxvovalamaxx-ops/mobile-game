class_name Hunter
extends CharacterBody3D
## One of "the ones who stayed": blind, hears everything, lives here.
##
## It never knows where the player is. It hears noise events, guesses where they
## came from, and walks to where the sound WAS. It hums while it wanders and goes
## silent the moment it starts to listen. It is not killable; it is distracted,
## shut out, or overloaded by a bang right beside it.

enum State { DORMANT, WANDER, LISTEN, INVESTIGATE, HUNT, SEARCH, STUNNED, CATCHING }

const MASK := 1 | (1 << 6)
const BASE_THRESHOLD := 8.0
const WIND_COVER := 7.0            # what a gust at its height adds to what it cannot hear
const SPEED_WANDER := 0.85
const SPEED_INVESTIGATE := 1.7
const SPEED_HUNT := 3.3
const SPEED_SEARCH := 1.1
const HELD := 24.0                # newtons: a door that gives this much back is being held against it
const GIVE_UP_FOR := 55.0         # s before it tries a way it could not force again

var genes: HunterGenes = HunterGenes.sound_hunter()
var state: int = State.DORMANT
var state_time := 0.0
var enraged := 0.0                 # seconds left of "hunts harder" after a stun
var suspicion: Dictionary = {}     # room id -> how often it has heard things there
var last_heard_time := -100.0
var last_heard_pos := Vector3.ZERO
var staged_until := 0.0            # until then it stays upstairs (the opening beat)
var grace := 0.0                   # seconds it stands still and hears nothing: you have only just come back

var _path := PackedVector3Array()
var _path_i := 0
var _dest := Vector3.ZERO
var _stuck_time := 0.0
var _idle_time := 0.0
var _listen_len := 3.0
var _listen_level := 0.0
var _pending_pos := Vector3.ZERO
var _recent: Array[float] = []
var _search_center := Vector3.ZERO
var _search_left := 0.0
var _search_pause := 0.0
var _stun_pos := Vector3.ZERO
var _door: Draggable
var _door_timer := 0.0
var _door_opened := false
var _door_best := 0.0              # the furthest it has forced this door
var _strain := 0.0                 # seconds of pushing with nothing to show for it
var _heave := 0.0                  # clock of one shove after another
var _strain_on: Object             # what it was pushing against
var _given_up: Array = []          # [place, until when]: ways it could not force
var _reel := 0.0                   # seconds it is off balance after being hit
var _step_dist := 0.0
var _moving := false
var _occl_timer := 0.0
var _occl := {"db": 0.0, "cutoff": 20500.0}
var _tension_timer := 0.0
var _tension_target := 0.0

var _hum: AudioStreamPlayer3D
var _nails: AudioStreamPlayer3D
var _breath: AudioStreamPlayer3D
var _hum_db := -80.0
var _nails_db := -80.0
var _breath_db := -80.0

var _body: HunterBody
var _gait := 0.0
var _legs: Area3D


func _ready() -> void:
	collision_layer = 1 << 2
	collision_mask = MASK
	floor_max_angle = deg_to_rad(50.0)
	floor_snap_length = 0.4
	var col := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.8
	col.shape = capsule
	col.position.y = 0.9
	add_child(col)
	_build_body()
	# It does not step round a chair. Whatever is loose in its way gets
	# knocked aside, and you hear that from two rooms off.
	_legs = Area3D.new()
	_legs.collision_layer = 0
	_legs.collision_mask = Loose.BIG | Loose.SMALL
	var legs_shape := CollisionShape3D.new()
	var legs_cyl := CylinderShape3D.new()
	legs_cyl.radius = 0.4
	legs_cyl.height = 1.0
	legs_shape.shape = legs_cyl
	legs_shape.position.y = 0.5
	_legs.add_child(legs_shape)
	add_child(_legs)
	var mouth := Node3D.new()
	mouth.position = Vector3(0, 1.55, -0.3)
	add_child(mouth)
	_hum = Sfx.make_loop(mouth, &"hum_loop", 4.5)
	_nails = Sfx.make_loop(mouth, &"nails_loop", 3.0)
	_breath = Sfx.make_loop(mouth, &"breath_loop", 2.4)
	for p: AudioStreamPlayer3D in [_hum, _nails, _breath]:
		if p.stream != null:
			p.play(randf() * 2.0)
	NoiseBus.noise_emitted.connect(_on_noise)
	_set_state(State.DORMANT)


func ear_position() -> Vector3:
	return global_position + Vector3.UP * 1.5


func threshold() -> float:
	var t := BASE_THRESHOLD / maxf(genes.hearing, 0.1)
	match state:
		State.DORMANT:
			t *= 2.5
		State.LISTEN:
			t *= 0.6
		State.SEARCH:
			t *= 0.75
	if enraged > 0.0:
		t *= 0.8
	# Wind in the building covers you: walk when it blows.
	if Game.building != null:
		t += WIND_COVER * Game.building.gust
	return t


# ------------------------------------------------------------ hearing

func _on_noise(ev: Dictionary) -> void:
	if state == State.CATCHING or not Game.playing() or ev.source == self or grace > 0.0:
		return
	var level: float = NoiseBus.perceive(ev, ear_position()).level
	# A bang right beside it overloads its hearing: stunned now, furious after.
	if state != State.STUNNED and _deafened_by_a_bang() and ev.loudness >= 70.0 and level >= 62.0 and (ev.pos as Vector3).distance_to(global_position) < 4.0:
		_stun(ev.pos)
		return
	if state == State.STUNNED:
		return
	var thr := threshold()
	if level < thr:
		return
	_notice(ev.pos, _guess(ev.pos, level), level, thr)


func _deafened_by_a_bang() -> bool:
	return true


## Something gave you away at `pos`; `where` is where it thinks that was. What it does about it depends on
## what it was doing, and on how far `level` is over `thr`, the least it would have noticed.
func _notice(pos: Vector3, where: Vector3, level: float, thr: float) -> void:
	var now := Game.now()
	var room := Game.graph.room_at(pos)
	suspicion[room] = minf(float(suspicion.get(room, 0.0)) + clampf(level / 30.0, 0.2, 1.5), 6.0)
	last_heard_time = now
	last_heard_pos = where
	_recent.append(now)
	while _recent.size() > 0 and now - _recent[0] > 6.0:
		_recent.remove_at(0)
	var strong := level >= thr + 20.0
	if strong:
		_given_up.clear()          # heard that clearly, no door is shut for good
	var repeated := _recent.size() >= 3
	match state:
		State.DORMANT:
			_begin_listen(where, level)
		State.WANDER:
			if strong:
				_begin_hunt(where)
			else:
				_begin_listen(where, level)
		State.LISTEN:
			if strong or repeated:
				_begin_hunt(where)
			else:
				_begin_investigate(where)
		State.INVESTIGATE:
			if strong or repeated:
				_begin_hunt(where)
			else:
				_go(where)
		State.HUNT:
			_go(where)
		State.SEARCH:
			if strong or level >= thr + 8.0:
				_begin_hunt(where)
			else:
				_search_center = where
				_search_pause = 0.0
				_go(where)


## Where it thinks a sound came from. Loud sounds are pinpointed; faint ones are
## only roughly placed, so it is often a little wrong.
func _guess(pos: Vector3, level: float) -> Vector3:
	var err := clampf((32.0 - level) * 0.11, 0.0, 2.8)
	if err <= 0.01:
		return pos
	var off := Vector2.from_angle(randf() * TAU) * randf() * err
	return pos + Vector3(off.x, 0.0, off.y)


# ------------------------------------------------------------ states

func _set_state(s: int) -> void:
	state = s
	state_time = 0.0
	_door = null


func wake(staged: bool) -> void:
	if state != State.DORMANT:
		return
	_set_state(State.WANDER)
	_idle_time = 0.0
	if staged:
		staged_until = Game.now() + 18.0
	_pick_wander()


func _begin_listen(where: Vector3, level: float) -> void:
	_set_state(State.LISTEN)
	_pending_pos = where
	_listen_level = level
	_listen_len = randf_range(2.6, 3.8)
	velocity = Vector3.ZERO


func _begin_investigate(where: Vector3) -> void:
	_set_state(State.INVESTIGATE)
	_go(where)


func _begin_hunt(where: Vector3) -> void:
	if state != State.HUNT:
		Sfx.play_at(&"shriek", ear_position(), -2.0, Sfx.rpitch(1.0, 0.06), 6.0)
	_set_state(State.HUNT)
	_go(where)


func _begin_search(center: Vector3) -> void:
	_set_state(State.SEARCH)
	_search_center = center
	var room := Game.graph.room_at(center)
	_search_left = (7.0 + float(suspicion.get(room, 0.0)) * 3.5) * genes.persistence
	if enraged > 0.0:
		_search_left *= 1.4
	_search_pause = 1.2
	_path = PackedVector3Array()
	_path_i = 0


## How hard it can push: as hard as it wants you.
func strength() -> float:
	var push := Matter.DRIFT
	match state:
		State.INVESTIGATE, State.SEARCH:
			push = Matter.LOOK
		State.HUNT:
			push = Matter.HUNT
	return push * (Matter.RAGE if enraged > 0.0 else 1.0)


## Something hit it. It needs no ears to know where that came from, and enough
## weight knocks it off its stride.
func struck(velocity_: Vector3, mass: float) -> void:
	if state == State.CATCHING or velocity_.length() < 1.0:
		return
	var from := Vector3(velocity_.x, 0.0, velocity_.z).normalized() * -4.0
	_reel = clampf((velocity_.length() * mass - 5.0) * 0.12, 0.0, 1.4)
	if state != State.STUNNED:
		_given_up.clear()
		_begin_hunt(global_position + from)


## It loses the thread and turns away (the director calls this, see there).
func give_up() -> void:
	_recent.clear()
	_set_state(State.WANDER)
	_idle_time = 1.2


func _stun(pos: Vector3) -> void:
	_set_state(State.STUNNED)
	_stun_pos = pos
	velocity = Vector3.ZERO
	Sfx.play_at(&"stun", ear_position(), 0.0, Sfx.rpitch(), 6.0)


func _catch() -> void:
	_set_state(State.CATCHING)
	velocity = Vector3.ZERO
	Sfx.play_at(&"shriek", ear_position(), 2.0, 1.2, 6.0)
	Game.caught.emit(Game.catches + 1)


## Called by the game once the player has been put outside.
func after_catch() -> void:
	global_position = Vector3(5.2, 0.05, 11.4)
	velocity = Vector3.ZERO
	_recent.clear()
	_set_state(State.WANDER)
	_idle_time = 2.5
	_path = PackedVector3Array()
	_path_i = 0


# ------------------------------------------------------------ per-frame

func _physics_process(delta: float) -> void:
	if grace > 0.0 and Game.playing():
		grace -= delta
		_stand(delta)
		if grace <= 0.0:
			_carry_on()
		_update_audio(delta)
		_animate(delta)
		_update_tension(delta)
		return
	state_time += delta
	enraged = maxf(0.0, enraged - delta)
	_moving = false
	if _reel > 0.0:
		_reel -= delta
		_stand(delta)
	elif Game.playing() or state == State.DORMANT:
		match state:
			State.WANDER:
				_tick_wander(delta)
			State.LISTEN:
				_stand(delta)
				if state_time > _listen_len:
					if _listen_level >= threshold() / 0.6 + 6.0:
						_begin_investigate(_pending_pos)
					else:
						_set_state(State.WANDER)
						_idle_time = randf_range(0.5, 1.5)
			State.INVESTIGATE:
				if _move(delta, SPEED_INVESTIGATE * genes.speed):
					_begin_search(_dest)
			State.HUNT:
				var hunt_speed := SPEED_HUNT * genes.speed * (1.12 if enraged > 0.0 else 1.0)
				if _move(delta, hunt_speed):
					_begin_search(_dest)
			State.SEARCH:
				_tick_search(delta)
			State.STUNNED:
				_stand(delta)
				if state_time > 4.0:
					enraged = 22.0
					_begin_hunt(_stun_pos)
			_:
				_stand(delta)
		_check_touch()
	else:
		_stand(delta)
	_update_audio(delta)
	_animate(delta)
	_update_tension(delta)


func _stand(delta: float) -> void:
	velocity.x = move_toward(velocity.x, 0.0, 10.0 * delta)
	velocity.z = move_toward(velocity.z, 0.0, 10.0 * delta)
	_fall_and_slide(delta)


func _fall_and_slide(delta: float) -> void:
	if is_on_floor():
		velocity.y = 0.0
	else:
		velocity.y -= 14.0 * delta
	move_and_slide()


func _tick_wander(delta: float) -> void:
	if _idle_time > 0.0:
		_idle_time -= delta
		_stand(delta)
		if _idle_time <= 0.0:
			_pick_wander()
	elif _move(delta, SPEED_WANDER * genes.speed):
		_idle_time = randf_range(1.5, 4.5)


## Back to where it was going. The way there is found again rather than saved:
## it may have been moved, and doors may stand differently.
func _carry_on() -> void:
	var resting := (state == State.WANDER and _idle_time > 0.0) or (state == State.SEARCH and _search_pause > 0.0)
	if _path.is_empty() and not resting and state in [State.WANDER, State.INVESTIGATE, State.HUNT, State.SEARCH]:
		_go(_dest)


func _pick_wander() -> void:
	if Game.director != null:
		_go(Game.director.pick_wander_point(self))


func _tick_search(delta: float) -> void:
	_search_left -= delta
	if _search_left <= 0.0:
		var room := Game.graph.room_at(_search_center)
		suspicion[room] = float(suspicion.get(room, 0.0)) * 0.6
		_set_state(State.WANDER)
		_idle_time = 0.5
		if Game.director != null:
			Game.director.on_search_ended()
		return
	if _search_pause > 0.0:
		_search_pause -= delta
		_stand(delta)
		return
	if _move(delta, SPEED_SEARCH * genes.speed):
		_search_pause = randf_range(0.8, 1.8)
		var room := Game.graph.room_at(_search_center)
		for attempt in 6:
			var off := Vector2.from_angle(randf() * TAU) * randf_range(1.0, 3.2)
			var p := _search_center + Vector3(off.x, 0.0, off.y)
			if Game.graph.room_at(p) == room:
				_go(p)
				return
		_go(_search_center)


# ------------------------------------------------------------ movement

func _go(pos: Vector3) -> void:
	_dest = Game.building.snap_to_nav(pos)
	_path = Game.building.find_path(global_position, _dest)
	_path_i = 1 if _path.size() > 1 else 0
	_stuck_time = 0.0
	_stop_short()


## A way it could not force is as far as it goes, for a while: it walks up to it
## and no further.
func _stop_short() -> void:
	for i in range(_given_up.size() - 1, -1, -1):
		if Game.now() > float(_given_up[i][1]):
			_given_up.remove_at(i)
	if _given_up.is_empty():
		return
	var from := global_position
	for i in range(_path_i, _path.size()):
		for no: Array in _given_up:
			var at: Vector3 = no[0]
			if absf(from.y - at.y) > 1.6 and absf(_path[i].y - at.y) > 1.6:
				continue
			var near := Geometry3D.get_closest_point_to_segment(Vector3(at.x, 0.0, at.z), Vector3(from.x, 0.0, from.z), Vector3(_path[i].x, 0.0, _path[i].z))
			if Vector2(near.x - at.x, near.z - at.z).length() > 0.5:
				continue
			var back := from - _path[i]
			back.y = 0.0
			# An arm's length before it, or right here when it is nearer than that.
			var short := Vector3(near.x, from.y, near.z) + back.normalized() * minf(1.0, Vector2(near.x - from.x, near.z - from.z).length())
			_path.resize(i + 1)
			_path[i] = short
			_dest = short
			return
		from = _path[i]


## It has pushed as long as it cares to. It goes back to listening, or to
## wherever else it might be, and leaves this way alone for a while.
func _give_up_on(at: Vector3) -> void:
	_given_up.append([at, Game.now() + GIVE_UP_FOR])
	_strain = 0.0
	_strain_on = null
	_door = null
	if state == State.WANDER:
		_path = PackedVector3Array()
		_path_i = 0
		_idle_time = randf_range(1.2, 2.4)
	else:
		_begin_search(global_position)


## Walk the current path. Returns true on arrival.
func _move(delta: float, speed: float) -> bool:
	if _door != null:
		_work_door(delta)
		return false
	if _path_i >= _path.size():
		_stand(delta)
		return true
	var to := _path[_path_i] - global_position
	to.y = 0.0
	var dist := to.length()
	if dist < 0.3:
		_path_i += 1
		if _path_i >= _path.size():
			_stand(delta)
			return true
		return false
	var dir := to / dist
	var blocking := _blocking_door(dir)
	if blocking != null:
		_door = blocking
		if _strain_on != blocking:
			_strain = 0.0
			_strain_on = blocking
		_door_timer = genes.door_patience * (0.6 if state == State.HUNT else 1.0)
		_door_opened = false
		Sfx.play_at(&"rattle", blocking.handle_world(), -5.0, Sfx.rpitch(0.9))
		_stand(delta)
		return false
	# What stands in the way it does not go round. It leans into it, and a pile that
	# weighs enough does not move.
	var pile := _load_ahead(dir)
	if pile > 0.0:
		speed *= _push_through(pile, delta)
		if speed <= 0.0:
			_stand(delta)
			return false
	velocity.x = move_toward(velocity.x, dir.x * speed, 9.0 * delta)
	velocity.z = move_toward(velocity.z, dir.z * speed, 9.0 * delta)
	rotation.y = lerp_angle(rotation.y, atan2(-dir.x, -dir.z), clampf(delta * 6.0, 0.0, 1.0))
	var before := global_position
	_fall_and_slide(delta)
	var moved := global_position - before
	moved.y = 0.0
	var step := moved.length()
	_moving = step > 0.002
	_footsteps(step, speed)
	if _moving:
		_shove_loose()
	# Stuck on furniture: repath, then give up on this waypoint.
	if step < speed * delta * 0.25:
		_stuck_time += delta
		if _stuck_time > 2.4:
			_path_i += 1
			_stuck_time = 0.0
		elif _stuck_time > 1.0 and _stuck_time - delta <= 1.0:
			var keep := _dest
			_go(keep)
			_stuck_time = 1.01
	else:
		_stuck_time = 0.0
	return false


## Newtons of big loose things right in front of it.
func _load_ahead(dir: Vector3) -> float:
	var total := 0.0
	var seen: Array = []
	for body in _legs.get_overlapping_bodies():
		var l := body as Loose
		if l == null or l.small or l.carried or seen.has(l):
			continue
		var to := l.global_position - global_position
		to.y = 0.0
		if to.normalized().dot(dir) > 0.15:
			total += Matter.drag(l, seen)
	return total


## The share of its speed that is left with `pile` newtons against its legs, and
## 0 while that is more than it can shift.
func _push_through(pile: float, delta: float) -> float:
	_heave += delta
	var push := strength()
	if pile > push * 0.7:
		# Not a steady push any more but one heave after another.
		push *= Matter.HEAVE if fmod(_heave, 1.1) < 0.4 else 0.7
	var share := Matter.give(pile, push)
	if share > 0.0:
		_strain = maxf(0.0, _strain - delta)
		return maxf(share, 0.12)
	if _strain_on != _legs:
		_strain = 0.0
		_strain_on = _legs
	_strain += delta
	if _strain > _patience():
		_give_up_on(global_position - global_basis.z * 0.5)
	return 0.0


## How long it goes on pushing at what does not move.
func _patience() -> float:
	match state:
		State.WANDER:
			return 2.6
		State.HUNT:
			return 8.0 if enraged <= 0.0 else 12.0
	return 4.6


func _shove_loose() -> void:
	var flat := Vector3(velocity.x, 0.0, velocity.z)
	var speed := flat.length()
	if speed < 0.25:
		return
	for body in _legs.get_overlapping_bodies():
		var l := body as Loose
		if l == null or l.carried:
			continue
		# Aside as much as along, so it clears its own path.
		var away := l.global_position - global_position
		away.y = 0.0
		var push := (flat / speed + away.normalized() * 0.8).normalized() * speed * (1.3 if l.small else 1.0)
		l.shove(push, false)


func _blocking_door(dir: Vector3) -> Draggable:
	for d: Draggable in Game.building.doors.values():
		if not d.is_blocking() or (d.ai_busy and d.load < HELD) or d.portal == null:
			continue
		var to := d.portal.pos - global_position
		if absf(to.y - 1.0) > 1.6:
			continue
		to.y = 0.0
		if to.length() < 1.3 and to.normalized().dot(dir) > 0.35 and _path_goes_through(d.portal.pos):
			return d
	return null


## Only doors on its way: walking past a locked one must not open it.
func _path_goes_through(at: Vector3) -> bool:
	var from := global_position
	for i in range(_path_i, mini(_path_i + 4, _path.size())):
		var to := _path[i]
		var near := Geometry3D.get_closest_point_to_segment(Vector3(at.x, from.y, at.z), from, Vector3(to.x, from.y, to.z))
		if Vector2(near.x - at.x, near.z - at.z).length() < 0.45:
			return true
		from = Vector3(to.x, from.y, to.z)
	return false


## It opens doors itself: a rattle at the handle, then a slow creak. A door that
## is held against it gets the shoulder: slower, a great deal louder, and only for
## as long as it cares to.
func _work_door(delta: float) -> void:
	_stand(delta)
	_door_timer -= delta
	if not _door_opened and _door_timer <= 0.0:
		_door.locked = false
		_door.ai_push = strength()
		_door.ai_open(1.5)
		_door_opened = true
		_door_best = absf(_door.value)
		_heave = 0.6
	if not _door_opened:
		return
	if not _door.is_blocking():
		_door = null
		_strain = 0.0
	elif _door.load >= HELD:
		_shoulder(delta)
	elif _door_timer < -4.0:
		_door = null


func _shoulder(delta: float) -> void:
	var d := _door
	_heave += delta
	if _heave >= 1.1:
		_heave = 0.0
		d.shoulder(strength() * Matter.HEAVE)
		Game.vibrate(24, 0.3)
	d.ai_push = strength() * (Matter.HEAVE if _heave < 0.4 else 0.7)
	if not d.ai_busy:
		d.ai_open(1.5)
	if absf(d.value) > _door_best + 0.03:
		_door_best = absf(d.value)
		_strain = maxf(0.0, _strain - 1.0)
	else:
		_strain += delta
	if _strain > _patience():
		d.ai_stop()
		_give_up_on(d.portal.pos)


func _footsteps(step: float, speed: float) -> void:
	_step_dist += step
	_gait += step / 0.72 * PI
	if _step_dist < 0.72:
		return
	_step_dist = fmod(_step_dist, 0.72)      # keep in step with the feet
	var k := clampf(speed / SPEED_HUNT, 0.0, 1.0)
	Sfx.play_at(&"hunter_step", global_position + Vector3.UP * 0.1, lerpf(-15.0, -3.0, k), Sfx.rpitch(lerpf(0.9, 1.15, k), 0.1), 3.0)
	Game.building.ceiling_dust(global_position)
	# Glass on the floor does not care whose foot it is.
	if Game.building.surface_at(global_position) == &"glass":
		Sfx.play_at(&"step_glass", global_position + Vector3.UP * 0.05, lerpf(-7.0, 0.0, k), Sfx.rpitch(0.9, 0.1), 4.0)


func _check_touch() -> void:
	var p := Game.player
	if p == null or state == State.STUNNED or state == State.CATCHING or p.input_locked:
		return
	var delta_pos := p.global_position - global_position
	if absf(delta_pos.y) > 1.4:
		return
	var reach := 0.75
	match state:
		State.DORMANT:
			reach = 0.55
		State.SEARCH:
			reach = 1.0
		State.HUNT:
			reach = 0.95
	if Vector2(delta_pos.x, delta_pos.z).length() < reach and not _walled_off(p):
		_catch()


## Its arms are long, but they do not go through a wall or a shut door.
func _walled_off(p: Player) -> bool:
	var high := minf(1.25, p.head_position().y - p.global_position.y)
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 1.25, p.global_position + Vector3.UP * high, 1)
	return not get_world_3d().direct_space_state.intersect_ray(q).is_empty()


# ------------------------------------------------------------ audio / look / tension

func _update_audio(delta: float) -> void:
	var hum := -80.0
	var nails := -80.0
	var breath := -80.0
	var breath_pitch := 1.0
	match state:
		State.DORMANT:
			breath = -22.0
			breath_pitch = 0.75
		State.WANDER:
			hum = -6.0
			if _moving:
				nails = -15.0
		State.LISTEN:
			breath = -15.0
		State.INVESTIGATE:
			breath = -12.0
			if _moving:
				nails = -11.0
		State.SEARCH:
			breath = -9.0
			breath_pitch = 1.15
			if _moving:
				nails = -13.0
		State.HUNT:
			breath = -5.0
			breath_pitch = 1.6
		State.STUNNED:
			breath = -8.0
			breath_pitch = 1.9
	# The hum cuts off fast and returns slowly: silence is the warning.
	_hum_db = move_toward(_hum_db, hum, delta * (500.0 if hum < _hum_db else 30.0))
	_nails_db = move_toward(_nails_db, nails, delta * 160.0)
	_breath_db = move_toward(_breath_db, breath, delta * 120.0)
	_occl_timer -= delta
	if _occl_timer <= 0.0:
		_occl_timer = 0.15
		_occl = Sfx.occlusion(ear_position())
	_hum.volume_db = _hum_db + _occl.db
	_nails.volume_db = _nails_db + _occl.db
	_breath.volume_db = _breath_db + _occl.db
	_breath.pitch_scale = breath_pitch
	for p: AudioStreamPlayer3D in [_hum, _nails, _breath]:
		p.attenuation_filter_cutoff_hz = _occl.cutoff


func _update_tension(delta: float) -> void:
	_tension_timer -= delta
	if _tension_timer <= 0.0 and Game.player != null and Game.graph != null:
		_tension_timer = 0.2
		var wd := Game.graph.walk_distance(global_position, Game.player.global_position)
		var prox := clampf(1.0 - wd / 16.0, 0.0, 1.0)
		var k := 0.0
		match state:
			State.WANDER:
				k = 0.55
			State.LISTEN:
				k = 0.8
			State.INVESTIGATE:
				k = 0.85
			State.SEARCH:
				k = 0.95
			State.HUNT:
				k = 1.0
				prox = maxf(prox, 0.75)
			State.STUNNED:
				k = 0.6
			State.CATCHING:
				k = 1.0
				prox = 1.0
		_tension_target = prox * k
		if not Game.graph.is_inside(Game.player.global_position):
			_tension_target *= 0.3
	Game.tension = lerpf(Game.tension, _tension_target, clampf(delta * 2.0, 0.0, 1.0))


func _animate(delta: float) -> void:
	_body.animate(self, delta)


# ------------------------------------------------------------ body

## The sculpted body, its skeleton and every movement live in hunter_body.gd.
func _build_body() -> void:
	_body = HunterBody.new()
	add_child(_body)
	_body.build()


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

## Its fields as they are, by the names they have here.
const KEPT: Array[StringName] = [&"state_time", &"enraged", &"last_heard_time", &"last_heard_pos", &"staged_until", &"_dest", &"_idle_time",
	&"_listen_len", &"_listen_level", &"_pending_pos", &"_search_center", &"_search_left", &"_search_pause", &"_stun_pos"]


func to_save() -> Dictionary:
	var d := {"at": global_position, "yaw": rotation.y, "state": state, "suspicion": suspicion.duplicate(), "recent": _recent.duplicate()}
	for key in KEPT:
		d[String(key)] = get(key)
	return d


func from_save(d: Dictionary) -> void:
	global_position = SaveFile.field(d, "at", global_position)
	rotation = Vector3(0.0, SaveFile.field(d, "yaw", rotation.y), 0.0)
	velocity = Vector3.ZERO
	state = clampi(SaveFile.field(d, "state", state), 0, State.size() - 1)
	for key in KEPT:
		set(key, SaveFile.field(d, String(key), get(key)))
	suspicion.clear()
	var heard: Dictionary = SaveFile.field(d, "suspicion", {})
	for room: Variant in heard:
		if Game.graph.rooms.has(room):
			suspicion[room] = SaveFile.field(heard, room, 0.0)
	_recent.clear()
	for at: Variant in SaveFile.field(d, "recent", []):
		if at is float:
			_recent.append(at)
	_door = null
	_path = PackedVector3Array()
	_path_i = 0
	_stuck_time = 0.0
