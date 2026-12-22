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
var _anim := 0.0

var _hum: AudioStreamPlayer3D
var _nails: AudioStreamPlayer3D
var _breath: AudioStreamPlayer3D
var _hum_db := -80.0
var _nails_db := -80.0
var _breath_db := -80.0

var _visual: Node3D
var _hips: Node3D
var _torso: Node3D
var _head: Node3D
var _arm_l: Node3D
var _arm_r: Node3D
var _elbow_l: Node3D
var _elbow_r: Node3D
var _leg_l: Node3D
var _leg_r: Node3D
var _shin_l: Node3D
var _shin_r: Node3D
var _gait := 0.0
var _squat := 1.0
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
	if state == State.CATCHING or not Game.playing() or ev.source == self:
		return
	var level: float = NoiseBus.perceive(ev, ear_position()).level
	# A bang right beside it overloads its hearing: stunned now, furious after.
	if state != State.STUNNED and ev.loudness >= 70.0 and level >= 62.0 and (ev.pos as Vector3).distance_to(global_position) < 4.0:
		_stun(ev.pos)
		return
	if state == State.STUNNED:
		return
	var thr := threshold()
	if level < thr:
		return
	var now := Game.now()
	var room := Game.graph.room_at(ev.pos)
	suspicion[room] = minf(float(suspicion.get(room, 0.0)) + clampf(level / 30.0, 0.2, 1.5), 6.0)
	last_heard_time = now
	var where := _guess(ev.pos, level)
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
	for body in _legs.get_overlapping_bodies():
		var l := body as Loose
		if l == null or l.small or l.carried:
			continue
		var to := l.global_position - global_position
		to.y = 0.0
		if to.normalized().dot(dir) > 0.15:
			total += Matter.drag(l)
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
		d.shoulder(clampf(strength() / Matter.HUNT, 0.25, 1.0))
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
	_step_dist = 0.0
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
	var moving := clampf(Vector2(velocity.x, velocity.z).length() / 1.2, 0.0, 1.0)
	_anim += delta
	# Targets. Limbs that hang down swing forward with +x; the spine and head,
	# which point up, lean forward with -x.
	var lean := -0.38
	var squat := 0.0
	var head := Vector3(0.25, sin(_anim * 0.45) * 0.3, 0.0)
	var arm_l := Vector3(0.12, 0.0, -0.08)
	var arm_r := Vector3(0.1, 0.0, 0.95)          # fingertips trailing along the wall
	var elbow_l := 0.3
	var elbow_r := 0.25
	match state:
		State.DORMANT:
			# Folded down on its haunches, facing the corner.
			squat = 1.0
			lean = -1.05
			head = Vector3(-0.35, 0.0, 0.0)
			arm_l = Vector3(0.75, 0.0, -0.1)
			arm_r = Vector3(0.75, 0.0, 0.1)
			elbow_l = 0.5
			elbow_r = 0.5
		State.WANDER:
			arm_l.x += sin(_gait) * 0.14 * moving
		State.LISTEN:
			# It straightens to its full height and goes perfectly still.
			lean = -0.12
			head = Vector3(0.1, sin(state_time * 0.7) * 0.75, sin(state_time * 1.1) * 0.4)
			arm_l = Vector3(0.1, 0.0, -0.1)
			arm_r = Vector3(0.1, 0.0, 0.13)
			elbow_l = 0.45
			elbow_r = 0.45
		State.INVESTIGATE:
			lean = -0.5
			head = Vector3(0.4, sin(_anim * 1.3) * 0.35, 0.0)
			arm_l = Vector3(1.1, 0.0, -0.15)
			arm_r = Vector3(1.1, 0.0, 0.15)
			elbow_l = 0.55
			elbow_r = 0.55
		State.HUNT:
			# Arms out in front, reaching for where the sound was.
			lean = -0.72
			head = Vector3(0.6, 0.0, 0.0)
			arm_l = Vector3(2.05 + sin(_gait) * 0.15, 0.0, -0.12)
			arm_r = Vector3(2.05 - sin(_gait) * 0.15, 0.0, 0.12)
			elbow_l = 0.4
			elbow_r = 0.4
		State.SEARCH:
			# Sweeping the air in front of it with both hands.
			lean = -0.58
			head = Vector3(0.45, sin(_anim * 1.6) * 0.55, sin(_anim * 0.9) * 0.2)
			arm_l = Vector3(1.65, sin(_anim * 1.9) * 0.7 - 0.2, -0.25)
			arm_r = Vector3(1.65, sin(_anim * 1.9 + 1.7) * 0.7 + 0.2, 0.25)
			elbow_l = 0.4
			elbow_r = 0.4
		State.STUNNED:
			# Hands clamped over its ears.
			lean = -0.9
			head = Vector3(-0.2, 0.0, sin(state_time * 24.0) * 0.12)
			arm_l = Vector3(2.5, 0.0, -0.35)
			arm_r = Vector3(2.5, 0.0, 0.35)
			elbow_l = 2.3
			elbow_r = 2.3
		State.CATCHING:
			lean = -0.6
			head = Vector3(0.5, 0.0, 0.0)
			arm_l = Vector3(2.1, 0.0, 0.1)
			arm_r = Vector3(2.1, 0.0, -0.1)
			elbow_l = 0.7
			elbow_r = 0.7
	var k := clampf(delta * 5.0, 0.0, 1.0)
	_squat = lerpf(_squat, squat, clampf(delta * 2.5, 0.0, 1.0))
	_torso.rotation.x = lerpf(_torso.rotation.x, lean + sin(_anim * 1.4) * 0.015, k)
	_head.rotation = _head.rotation.lerp(head, k)
	_arm_l.rotation = _arm_l.rotation.lerp(arm_l, k)
	_arm_r.rotation = _arm_r.rotation.lerp(arm_r, k)
	_elbow_l.rotation.x = lerpf(_elbow_l.rotation.x, elbow_l, k)
	_elbow_r.rotation.x = lerpf(_elbow_r.rotation.x, elbow_r, k)
	# Legs: a slow, careful gait driven by distance actually covered.
	var swing := sin(_gait) * 0.42 * moving
	var thigh_l := lerpf(0.3 + swing, 1.75, _squat)
	var thigh_r := lerpf(0.3 - swing, 1.75, _squat)
	var shin_l := lerpf(-0.55 - maxf(0.0, cos(_gait)) * 0.5 * moving, -2.45, _squat)
	var shin_r := lerpf(-0.55 - maxf(0.0, -cos(_gait)) * 0.5 * moving, -2.45, _squat)
	_leg_l.rotation.x = lerpf(_leg_l.rotation.x, thigh_l, k * 2.0)
	_leg_r.rotation.x = lerpf(_leg_r.rotation.x, thigh_r, k * 2.0)
	_shin_l.rotation.x = lerpf(_shin_l.rotation.x, shin_l, k * 2.0)
	_shin_r.rotation.x = lerpf(_shin_r.rotation.x, shin_r, k * 2.0)
	_visual.position.y = -0.56 * _squat + absf(sin(_gait)) * 0.02 * moving


# ------------------------------------------------------------ body

const BODY_LAYER := 4      # drawn, lit and shadowed, but kept out of the rooms' reflection captures

## Stand-in body built from primitives, jointed so it can be posed: tall,
## starved, hunched, arms long enough to reach its knees. A human face with no
## eyes left in it and ears that have become the point of it. The building has
## grown over it the way it grew over everything else: moss on whatever faces
## up, brackets of fungus down one side, ivy across the back, roots trailing.
## Standing still against an overgrown wall it should be hard to find.
## The real model and rig come from Blender; the silhouette and poses are the brief.
func _build_body() -> void:
	_visual = Node3D.new()
	add_child(_visual)
	var rng := RandomNumberGenerator.new()
	rng.seed = 9413
	var skin := Mats.get_mat(&"skin")
	var growth := Mats.get_mat(&"growth")
	var fungus := Mats.get_mat(&"fungus")
	var dark := Mats.flat(Color(0.028, 0.025, 0.02), 0.9)
	_hips = Node3D.new()
	_hips.position = Vector3(0, 0.98, 0.02)
	_visual.add_child(_hips)
	var pelvis := _part(_hips, _ball(0.11, 0.19), Vector3(0, 0.0, 0), skin)
	pelvis.scale = Vector3(1.2, 1.0, 0.8)

	# Legs: all shin and knee.
	var legs: Array[Node3D] = []
	for x: float in [-0.09, 0.09]:
		var thigh := Node3D.new()
		thigh.position = Vector3(x, 0.0, 0.0)
		_hips.add_child(thigh)
		_part(thigh, _taper(0.062, 0.042, 0.5), Vector3(0, -0.25, 0), skin)
		var shin := Node3D.new()
		shin.position = Vector3(0, -0.5, 0)
		thigh.add_child(shin)
		_part(shin, _ball(0.05, 0.1), Vector3(0, 0.0, -0.012), skin)                   # knee
		_part(shin, _taper(0.044, 0.027, 0.47), Vector3(0, -0.235, 0), skin)
		var foot := _part(shin, _capsule(0.034, 0.25), Vector3(0, -0.475, -0.08), skin)
		foot.rotation.x = PI * 0.5
		foot.scale = Vector3(1.15, 1.0, 0.6)
		legs.append(thigh)
		legs.append(shin)
	_leg_l = legs[0]
	_shin_l = legs[1]
	_leg_r = legs[2]
	_shin_r = legs[3]

	# Spine, a ribcage with nothing under it, shoulders.
	_torso = Node3D.new()
	_hips.add_child(_torso)
	_part(_torso, _capsule(0.07, 0.36), Vector3(0, 0.16, 0.015), skin)
	var ribs := _part(_torso, _ball(0.14, 0.36), Vector3(0, 0.44, 0.0), skin)
	ribs.scale = Vector3(1.1, 1.0, 0.6)
	for side: float in [-1.0, 1.0]:
		var collar := _part(_torso, _capsule(0.014, 0.24), Vector3(side * 0.11, 0.585, -0.06), skin)
		collar.rotation = Vector3(0.0, side * 0.35, PI * 0.5 + side * 0.18)
	var yoke := _part(_torso, _capsule(0.042, 0.5), Vector3(0, 0.6, 0.0), skin)
	yoke.rotation.z = PI * 0.5
	for i in 7:
		_part(_torso, _ball(0.024, 0.05), Vector3(0, 0.08 + i * 0.085, 0.085 + sin(i * 0.55) * 0.035), skin)

	# What has grown on it: moss, heavier on one shoulder.
	for g: Array in [[Vector3(0.08, 0.5, 0.12), 0.13], [Vector3(-0.12, 0.6, 0.1), 0.09], [Vector3(0.2, 0.63, 0.05), 0.12],
			[Vector3(0.04, 0.3, 0.11), 0.085], [Vector3(0.27, 0.57, 0.0), 0.075], [Vector3(0.13, 0.71, 0.06), 0.07], [Vector3(-0.2, 0.62, 0.03), 0.06]]:
		var r: float = g[1]
		var blob := _part(_torso, _ball(r, r * 1.5), g[0], growth)
		blob.rotation = Vector3(g[0].x * 3.0, g[0].y * 5.0, g[0].z * 7.0)
		blob.scale = Vector3(1.0, 0.75, 0.85)
	# Brackets, stacked the way they stack on a dead trunk.
	for sh: Array in [[Vector3(0.15, 0.4, 0.14), 0.5, 0.1], [Vector3(0.19, 0.47, 0.11), 0.75, 0.085], [Vector3(0.22, 0.54, 0.08), 1.0, 0.07],
			[Vector3(-0.07, 0.34, 0.14), -0.4, 0.075], [Vector3(-0.1, 0.42, 0.12), -0.6, 0.06], [Vector3(0.27, 0.64, 0.04), 1.2, 0.06]]:
		_bracket(_torso, sh[0], sh[1], sh[2], fungus, dark)

	# Neck and head, carried low and forward.
	var neck := _part(_torso, _capsule(0.034, 0.24), Vector3(0, 0.7, -0.04), skin)
	neck.rotation.x = -0.5
	_head = Node3D.new()
	_head.position = Vector3(0, 0.78, -0.085)
	_torso.add_child(_head)
	var skull := _part(_head, _ball(0.098, 0.23), Vector3(0, 0.1, 0.01), skin)
	skull.scale = Vector3(0.86, 1.0, 1.14)
	var jaw := _part(_head, _ball(0.05, 0.11), Vector3(0, 0.015, -0.04), skin)          # hangs open
	jaw.scale = Vector3(0.95, 1.0, 1.1)
	# No eyes: the skin simply carries on where they were. A lipless mouth,
	# always open, because it breathes through it.
	var mouth := _part(_head, _ball(0.026, 0.05), Vector3(0, 0.028, -0.082), dark)
	mouth.scale = Vector3(1.0, 0.8, 0.6)
	for x: float in [-0.036, 0.036]:
		var socket := _part(_head, _ball(0.02, 0.03), Vector3(x, 0.115, -0.086), skin)   # a healed-over hollow
		socket.scale = Vector3(1.0, 0.7, 0.3)
	for x: float in [-1.0, 1.0]:
		var ear := _part(_head, _ball(0.05, 0.1), Vector3(x * 0.09, 0.1, 0.02), skin)
		ear.scale = Vector3(0.2, 1.1, 1.0)
		ear.rotation = Vector3(0.0, x * -0.55, 0.0)
	var crown := _part(_head, _ball(0.07, 0.09), Vector3(0.02, 0.19, 0.035), growth)
	crown.scale = Vector3(1.1, 0.7, 1.2)
	_bracket(_head, Vector3(0.06, 0.14, 0.085), 0.4, 0.045, fungus, dark)

	# Arms that end below the knee, fingers that end below that.
	var arms: Array[Node3D] = []
	for x: float in [-0.25, 0.25]:
		var shoulder := Node3D.new()
		shoulder.position = Vector3(x, 0.6, 0.0)
		_torso.add_child(shoulder)
		_part(shoulder, _ball(0.052, 0.1), Vector3.ZERO, skin)
		_part(shoulder, _taper(0.044, 0.03, 0.42), Vector3(0, -0.21, 0), skin)
		var elbow := Node3D.new()
		elbow.position = Vector3(0, -0.42, 0)
		shoulder.add_child(elbow)
		_part(elbow, _ball(0.036, 0.07), Vector3.ZERO, skin)
		_part(elbow, _taper(0.032, 0.02, 0.46), Vector3(0, -0.23, 0), skin)
		var palm := _part(elbow, _ball(0.036, 0.11), Vector3(0, -0.49, 0), skin)
		palm.scale = Vector3(1.0, 1.0, 0.4)
		for f in 4:
			var spread := (f - 1.5) * 0.11
			var knuckle := Node3D.new()
			knuckle.position = Vector3(-0.024 + f * 0.016, -0.53, 0.0)
			knuckle.rotation = Vector3(0.25, 0.0, spread)
			elbow.add_child(knuckle)
			_part(knuckle, _capsule(0.007, 0.11), Vector3(0, -0.05, 0), skin)
			var tip := _part(knuckle, _capsule(0.0055, 0.11), Vector3(0, -0.142, 0.016), dark)   # the nail it drags
			tip.rotation.x = 0.35
		arms.append(shoulder)
		arms.append(elbow)
	_arm_l = arms[0]
	_elbow_l = arms[1]
	_arm_r = arms[2]
	_elbow_r = arms[3]

	# Roots: trailing from the shoulders and the back of the head, one down the heavier arm.
	for i in 13:
		var from := Vector3(rng.randf_range(-0.2, 0.3), rng.randf_range(0.38, 0.68), rng.randf_range(0.06, 0.15))
		var length := rng.randf_range(0.16, 0.6)
		var root := _part(_torso, _capsule(rng.randf_range(0.004, 0.008), length), from + Vector3(0, -length * 0.5, 0.01), dark)
		root.rotation = Vector3(rng.randf_range(-0.15, 0.2), 0.0, rng.randf_range(-0.14, 0.14))
	for i in 5:
		var length := rng.randf_range(0.12, 0.34)
		_part(_head, _capsule(0.004, length), Vector3(rng.randf_range(-0.06, 0.08), 0.12 - length * 0.5, rng.randf_range(0.07, 0.1)), dark)
	_part(_elbow_r, _capsule(0.006, 0.36), Vector3(0.026, -0.2, 0.024), dark)
	_part(_arm_r, _capsule(0.007, 0.3), Vector3(0.03, -0.2, 0.03), dark)

	# Ivy, the same that covers the walls it stands against.
	# It is more shroud than body: only the hands, the shins and the open
	# mouth come out of it.
	var shroud: Array = []
	_mantle(shroud, Vector3(0.02, 0.46, 0.0), Vector3(0.23, 0.31, 0.17), 210, 1.0, rng)
	_mantle(shroud, Vector3(0.0, 0.08, 0.0), Vector3(0.16, 0.2, 0.13), 70, 1.0, rng)
	for i in 16:
		var ang := rng.randf() * TAU
		_trail(shroud, Vector3(cos(ang) * 0.2 + 0.03, rng.randf_range(0.3, 0.66), sin(ang) * 0.14), rng.randf_range(0.3, 0.8), rng)
	_cloud(_torso, shroud)
	var hood: Array = []
	_mantle(hood, Vector3(0.0, 0.125, 0.02), Vector3(0.1, 0.115, 0.125), 80, 0.6, rng)
	for i in 5:
		_trail(hood, Vector3(rng.randf_range(-0.09, 0.09), 0.12, rng.randf_range(0.02, 0.12)), rng.randf_range(0.2, 0.45), rng)
	_cloud(_head, hood)
	for arm: Node3D in [_arm_l, _arm_r]:
		var sleeve: Array = []
		_mantle(sleeve, Vector3(0.0, -0.15, 0.0), Vector3(0.06, 0.22, 0.06), 26 if arm == _arm_r else 14, 1.0, rng)
		_trail(sleeve, Vector3(0.02, -0.2, 0.03), 0.4, rng)
		_cloud(arm, sleeve)
	var cuff: Array = []
	_mantle(cuff, Vector3(0.0, -0.12, 0.0), Vector3(0.045, 0.16, 0.045), 12, 1.0, rng)
	_cloud(_elbow_r, cuff)

	# Everything that hangs off one joint is drawn as one mesh per material.
	var joints: Array[Node3D] = [_hips, _torso, _head, _arm_l, _arm_r, _elbow_l, _elbow_r, _leg_l, _leg_r, _shin_l, _shin_r]
	for joint in joints:
		var by_mat := {}
		_gather(joint, Transform3D.IDENTITY, joints, by_mat)
		for mat: Material in by_mat:
			var mi := MeshInstance3D.new()
			mi.mesh = (by_mat[mat] as SurfaceTool).commit()
			mi.material_override = mat
			joint.add_child(mi)
	for mi in _visual.find_children("*", "GeometryInstance3D", true, false):
		(mi as GeometryInstance3D).layers = BODY_LAYER


func _gather(node: Node3D, xf: Transform3D, joints: Array[Node3D], by_mat: Dictionary) -> void:
	for child in node.get_children():
		if not child is Node3D or joints.has(child) or child is MultiMeshInstance3D:
			continue
		var c := child as Node3D
		var cx := xf * c.transform
		_gather(c, cx, joints, by_mat)
		if c is MeshInstance3D:
			var mat := (c as MeshInstance3D).material_override
			if not by_mat.has(mat):
				var st := SurfaceTool.new()
				st.begin(Mesh.PRIMITIVE_TRIANGLES)
				by_mat[mat] = st
			(by_mat[mat] as SurfaceTool).append_from((c as MeshInstance3D).mesh, 0, cx)
		node.remove_child(c)
		c.free()


## A shelf fungus: pale and ridged above the dark gills.
func _bracket(parent: Node3D, pos: Vector3, yaw: float, radius: float, top: Material, under: Material) -> void:
	var cap := CylinderMesh.new()
	cap.top_radius = radius * 0.86
	cap.bottom_radius = radius
	cap.height = radius * 0.22
	cap.radial_segments = 9
	cap.rings = 1
	var m := _part(parent, cap, pos, top)
	m.rotation = Vector3(0.35, yaw, 0.12)
	m.scale = Vector3(1.0, 1.0, 0.72)
	var gills := CylinderMesh.new()
	gills.top_radius = radius * 0.97
	gills.bottom_radius = radius * 0.5
	gills.height = radius * 0.2
	gills.radial_segments = 9
	gills.rings = 1
	var g := MeshInstance3D.new()
	g.mesh = gills
	g.material_override = under
	g.position.y = -radius * 0.2
	m.add_child(g)


## Leaves lying over a part of the body like tiles, tips down. `front` is how
## much of the face side is covered: 1 all round, 0 the back half only.
func _mantle(into: Array, center: Vector3, radii: Vector3, count: int, front: float, rng: RandomNumberGenerator) -> void:
	for i in count:
		var n := Vector3(rng.randfn(0.1, 0.8), rng.randfn(0.15, 0.6), rng.randfn(0.25, 0.8)).normalized()
		if n.z < -0.2 and rng.randf() > front:
			n.z = -n.z
		var out := (n / radii).normalized()
		var down := (Vector3.DOWN + Vector3(rng.randf_range(-0.6, 0.6), 0.0, rng.randf_range(-0.3, 0.3))).normalized()
		var y := (down - out * down.dot(out)).normalized()
		var s := rng.randf_range(0.055, 0.1)
		var b := Basis(y.cross(out).normalized(), y, out) * Basis(Vector3.RIGHT, rng.randf_range(-0.7, 0.05))
		into.append([Transform3D(b.scaled_local(Vector3(s, s, 1.0)), center + n * radii * rng.randf_range(0.96, 1.15)), _leaf_tint(rng), 0.3, rng.randf() * TAU])


## A creeper hanging off it: leaves down a line that swings when it moves.
func _trail(into: Array, top: Vector3, length: float, rng: RandomNumberGenerator) -> void:
	var phase := rng.randf() * TAU
	var drift := Vector3(rng.randf_range(-0.12, 0.12), 0.0, rng.randf_range(-0.05, 0.12))
	var steps := int(length / 0.055)
	for i in steps:
		var t := float(i) / float(steps)
		var p := top + Vector3.DOWN * length * t + drift * t * t
		var s := rng.randf_range(0.045, 0.08) * (1.0 - t * 0.35)
		var b := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, PI + rng.randf_range(-0.9, 0.9))
		into.append([Transform3D(b.scaled_local(Vector3(s, s, 1.0)), p), _leaf_tint(rng), 0.3 + t * 0.9, phase])


func _leaf_tint(rng: RandomNumberGenerator) -> Color:
	var g := rng.randf_range(0.035, 0.095)
	if rng.randf() < 0.2:
		return Color(g * 1.5, g, g * 0.4)
	return Color(g * rng.randf_range(0.45, 0.7), g, g * rng.randf_range(0.2, 0.4))


func _cloud(parent: Node3D, leaves: Array) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	quad.center_offset = Vector3(0, 0.5, 0)
	mm.mesh = quad
	mm.instance_count = leaves.size()
	for i in leaves.size():
		mm.set_instance_transform(i, leaves[i][0])
		mm.set_instance_color(i, leaves[i][1])
		mm.set_instance_custom_data(i, Color([2.0, 3.0, 6.0, 2.0, 5.0][i % 5], leaves[i][2], leaves[i][3], 0.0))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = Mats.get_mat(&"leaf")
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mmi)


func _ball(radius: float, height: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = radius
	m.height = height
	m.radial_segments = 14
	m.rings = 7
	return m


## A limb segment that thins toward the far joint.
func _taper(top: float, bottom: float, length: float) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = top
	c.bottom_radius = bottom
	c.height = length
	c.radial_segments = 9
	c.rings = 2
	return c


func _capsule(radius: float, height: float) -> CapsuleMesh:
	var c := CapsuleMesh.new()
	c.radius = radius
	c.height = height
	c.radial_segments = 10
	c.rings = 4
	return c


func _part(parent: Node3D, mesh: Mesh, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi
