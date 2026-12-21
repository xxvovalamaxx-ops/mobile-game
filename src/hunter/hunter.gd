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
const SPEED_WANDER := 0.85
const SPEED_INVESTIGATE := 1.7
const SPEED_HUNT := 3.3
const SPEED_SEARCH := 1.1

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
	# Every time it has thrown you out it is a little more alert.
	t *= 1.0 - 0.08 * minf(float(Game.catches), 3.0)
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
	if Game.playing() or state == State.DORMANT:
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
		_door_timer = genes.door_patience * (0.6 if state == State.HUNT else 1.0)
		_door_opened = false
		Sfx.play_at(&"rattle", blocking.handle_world(), -5.0, Sfx.rpitch(0.9))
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


func _blocking_door(dir: Vector3) -> Draggable:
	for d: Draggable in Game.building.doors.values():
		if not d.is_blocking() or d.ai_busy or d.portal == null:
			continue
		var to := d.portal.pos - global_position
		if absf(to.y - 1.0) > 1.6:
			continue
		to.y = 0.0
		if to.length() < 1.3 and to.normalized().dot(dir) > 0.35:
			return d
	return null


## It opens doors itself: a rattle at the handle, then a slow creak.
func _work_door(delta: float) -> void:
	_stand(delta)
	_door_timer -= delta
	if not _door_opened and _door_timer <= 0.0:
		_door.locked = false
		_door.ai_open(1.5)
		_door_opened = true
	if _door_opened and not _door.is_blocking():
		_door = null
	elif _door_timer < -4.0:
		_door = null


func _footsteps(step: float, speed: float) -> void:
	_step_dist += step
	_gait += step / 0.72 * PI
	if _step_dist < 0.72:
		return
	_step_dist = 0.0
	var k := clampf(speed / SPEED_HUNT, 0.0, 1.0)
	Sfx.play_at(&"hunter_step", global_position + Vector3.UP * 0.1, lerpf(-15.0, -3.0, k), Sfx.rpitch(lerpf(0.9, 1.15, k), 0.1), 3.0)
	Game.building.ceiling_dust(global_position)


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
	if Vector2(delta_pos.x, delta_pos.z).length() < reach:
		_catch()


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
			arm_l = Vector3(0.1, 0.0, -0.3)
			arm_r = Vector3(0.1, 0.0, 0.3)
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

## Placeholder body built from primitives, jointed so it can be posed: tall,
## hunched, arms long enough to reach its knees. A human face with no eyes left
## in it and ears that have become the point of it. Growth across the back.
## The real model and rig come from Blender; the silhouette and poses are the brief.
func _build_body() -> void:
	_visual = Node3D.new()
	add_child(_visual)
	var skin := Mats.get_mat(&"skin")
	var growth := Mats.get_mat(&"growth")
	var dark := Mats.flat(Color(0.045, 0.04, 0.035), 0.95)
	_hips = Node3D.new()
	_hips.position = Vector3(0, 0.98, 0.02)
	_visual.add_child(_hips)
	var pelvis := _part(_hips, _ball(0.13, 0.2), Vector3(0, 0.0, 0), skin)
	pelvis.scale = Vector3(1.15, 1.0, 0.85)

	# Legs.
	var legs: Array[Node3D] = []
	for x: float in [-0.1, 0.1]:
		var thigh := Node3D.new()
		thigh.position = Vector3(x, 0.0, 0.0)
		_hips.add_child(thigh)
		_part(thigh, _capsule(0.062, 0.52), Vector3(0, -0.25, 0), skin)
		var shin := Node3D.new()
		shin.position = Vector3(0, -0.5, 0)
		thigh.add_child(shin)
		_part(shin, _capsule(0.045, 0.5), Vector3(0, -0.24, 0), skin)
		var foot := BoxMesh.new()
		foot.size = Vector3(0.085, 0.045, 0.25)
		_part(shin, foot, Vector3(0, -0.47, -0.07), skin)
		legs.append(thigh)
		legs.append(shin)
	_leg_l = legs[0]
	_shin_l = legs[1]
	_leg_r = legs[2]
	_shin_r = legs[3]

	# Spine, ribs, shoulders.
	_torso = Node3D.new()
	_hips.add_child(_torso)
	_part(_torso, _capsule(0.105, 0.4), Vector3(0, 0.17, 0), skin)
	var ribs := _part(_torso, _ball(0.175, 0.42), Vector3(0, 0.43, -0.01), skin)
	ribs.scale = Vector3(1.12, 1.0, 0.82)
	var yoke := _part(_torso, _capsule(0.055, 0.5), Vector3(0, 0.6, 0.0), skin)
	yoke.rotation.z = PI * 0.5
	for i in 6:
		_part(_torso, _ball(0.028, 0.05), Vector3(0, 0.1 + i * 0.095, 0.115 + sin(i * 0.6) * 0.03), skin)

	# What grows on it: heavier on one shoulder, trailing roots.
	for g: Array in [[Vector3(0.07, 0.5, 0.14), 0.15], [Vector3(-0.12, 0.6, 0.12), 0.1], [Vector3(0.2, 0.63, 0.06), 0.13],
			[Vector3(0.05, 0.3, 0.13), 0.1], [Vector3(0.27, 0.56, 0.0), 0.08], [Vector3(0.13, 0.72, 0.07), 0.07]]:
		var r: float = g[1]
		var blob := _part(_torso, _ball(r, r * 1.5), g[0], growth)
		blob.rotation = Vector3(g[0].x * 3.0, g[0].y * 5.0, g[0].z * 7.0)
		blob.scale = Vector3(1.0, 0.8, 0.9)
	for sh: Array in [[Vector3(0.12, 0.44, 0.22), 0.5, 0.11], [Vector3(-0.06, 0.36, 0.2), -0.4, 0.08], [Vector3(0.22, 0.6, 0.15), 0.9, 0.09]]:
		var shelf := CylinderMesh.new()
		shelf.top_radius = sh[2]
		shelf.bottom_radius = float(sh[2]) * 0.55
		shelf.height = 0.03
		shelf.radial_segments = 10
		var m := _part(_torso, shelf, sh[0], Mats.flat(Color(0.2, 0.17, 0.12), 0.95))
		m.rotation = Vector3(0.6, sh[1], 0.0)
	for rt: Array in [[Vector3(0.14, 0.32, 0.17), 0.42], [Vector3(0.02, 0.22, 0.15), 0.3], [Vector3(0.24, 0.5, 0.08), 0.5], [Vector3(-0.1, 0.5, 0.13), 0.26]]:
		var root_len: float = rt[1]
		_part(_torso, _capsule(0.007, root_len), (rt[0] as Vector3) + Vector3(0, -root_len * 0.5, 0.02), dark)

	# Neck and head.
	var neck := _part(_torso, _capsule(0.042, 0.2), Vector3(0, 0.7, -0.035), skin)
	neck.rotation.x = -0.45
	_head = Node3D.new()
	_head.position = Vector3(0, 0.77, -0.075)
	_torso.add_child(_head)
	var skull := _part(_head, _ball(0.096, 0.235), Vector3(0, 0.1, 0.0), skin)
	skull.scale = Vector3(0.9, 1.0, 1.05)
	_part(_head, _ball(0.062, 0.12), Vector3(0, 0.03, -0.045), skin)                    # jaw
	# No eyes: the skin simply carries on where they were. A lipless mouth,
	# always slightly open, because it breathes through it.
	var mouth := BoxMesh.new()
	mouth.size = Vector3(0.042, 0.009, 0.02)
	_part(_head, mouth, Vector3(0, 0.014, -0.099), dark)
	for x: float in [-0.086, 0.086]:
		var ear := _part(_head, _ball(0.026, 0.052), Vector3(x, 0.09, 0.012), skin)
		ear.scale = Vector3(0.3, 1.25, 0.8)

	# Arms.
	var arms: Array[Node3D] = []
	for x: float in [-0.25, 0.25]:
		var shoulder := Node3D.new()
		shoulder.position = Vector3(x, 0.6, 0.0)
		_torso.add_child(shoulder)
		_part(shoulder, _capsule(0.042, 0.46), Vector3(0, -0.21, 0), skin)
		var elbow := Node3D.new()
		elbow.position = Vector3(0, -0.42, 0)
		shoulder.add_child(elbow)
		_part(elbow, _capsule(0.034, 0.47), Vector3(0, -0.22, 0), skin)
		var palm := BoxMesh.new()
		palm.size = Vector3(0.066, 0.1, 0.026)
		_part(elbow, palm, Vector3(0, -0.49, 0), skin)
		for f in 4:
			var finger := BoxMesh.new()
			finger.size = Vector3(0.012, 0.15, 0.012)
			var fm := _part(elbow, finger, Vector3(-0.027 + f * 0.018, -0.6, 0.0), skin)
			fm.rotation.z = (f - 1.5) * 0.09
		arms.append(shoulder)
		arms.append(elbow)
	_arm_l = arms[0]
	_elbow_l = arms[1]
	_arm_r = arms[2]
	_elbow_r = arms[3]
	# A root has grown down the heavier arm.
	_part(_elbow_r, _capsule(0.006, 0.34), Vector3(0.03, -0.2, 0.03), dark)


func _ball(radius: float, height: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = radius
	m.height = height
	m.radial_segments = 14
	m.rings = 7
	return m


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
