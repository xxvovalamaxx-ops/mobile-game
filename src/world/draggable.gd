class_name Draggable
extends AnimatableBody3D
## Anything the thumb moves: a door, a fridge door, a drawer.
##
## The finger sets how far it moves; how FAST it moves decides how loud it is.
## Slow is silent, fast screams. `value` is radians for hinges, metres for slides,
## and 0 is always closed.
##
## Whatever moves it (a hand, the hunter, a spring, its own swing) pushes with so
## many newtons, and what stands in its way holds so many (matter.gd). Less than
## the push: it goes, slower. More: it does not go.

enum Mode { HINGE, SLIDE }

const LAYER := (1 << 0) | (1 << 3)   # solid world + interact layer 4

signal unlocked

var mode: int = Mode.HINGE
var display_name := "Door"
var value := 0.0
var min_value := 0.0
var max_value := 1.75
var base_yaw := 0.0                   # hinge: yaw when closed
var base_pos := Vector3.ZERO          # closed position
var slide_axis := Vector3.BACK        # slide: direction it pulls out (parent space)
var leaf_size := Vector3(1.0, 2.0, 0.05)

# Feel.
var resistance := 1.0       # >1 needs more finger travel (heavy, rusted)
var quiet_speed := 0.55     # units/s below which it makes no noise at all
var loud_speed := 3.2       # units/s at which it is as loud as it gets
var min_loudness := 10.0
var max_loudness := 55.0
var stiction := 0.0         # finger travel needed before a stuck door breaks free
var pop_loudness := 0.0     # one-off noise at breakaway, scaled by how hard you pulled
var auto_close := 0.0       # rad/s: swings shut by itself when released
var coast := 0.85           # how much of a push it keeps once let go (0: stops dead)
var friction := 2.6         # units/s^2 it loses while swinging free
var locked := false
var key_item: StringName = &""
var loop_clip: StringName = &"creak_loop"
var pitch := 1.0
var follow := 20.0          # 1/s: how promptly its weight comes round to the finger
var sag := 0.0              # radians the free edge hangs low once it is off the latch
var levers: Array[Node3D] = []   # handles that turn before it opens
var sheds_dust := false     # hung in an old frame: a slam shakes it loose

# Systemic prop data.
var material: StringName = &"wood"
var tags: Array[StringName] = []
var state: StringName = &"intact"

var portal: RoomGraph.Portal
var solid := true           # false: interact layer only, bodies pass through
var held := false
var ai_busy := false
var ai_push := Matter.DRIFT       # newtons the hunter puts into it
var load := 0.0                   # newtons that held it back the last time it tried to move
var wedges: Array[Loose] = []     # what was set against it on purpose

var _pending := 0.0
var _speed := 0.0
var _stick := 0.0
var _stick_time := 0.0
var _free := false
var _noise_timer := 0.0
var _close_speed := 0.0
var _vel := 0.0             # signed speed of the last push, units/s
var _coasting := false
var _player_until := -1.0   # the player counts as the cause until this time
var _ai_target := 0.0
var _ai_rate := 0.0
var _loop: AudioStreamPlayer3D
var _grab_local := Vector3.ZERO

# What the eye gets on top of the real position: none of this moves the body.
const SHAKE_RATE := 56.0    # rad/s: how fast a struck leaf shivers
const SHAKE_DAMP := 13.0
const SHAKE_MOST := 0.016   # rad
const LEVER_FREE := 0.55    # how far down the handle must be before the bolt is clear

var _parts: Array = []      # [Node3D, its resting transform]
var _shiver := 0.0
var _shiver_speed := 0.0
var _posed := Vector2.ZERO  # the shiver and sag last applied
var _lever := 0.0           # 0 at rest .. 1 pressed right down
var _rattling := 0.0        # seconds left of somebody trying a locked handle
var _feel_again := 0.0      # held fast by a thing at rest: no need to ask every frame
var _told := false


func _ready() -> void:
	collision_layer = LAYER if solid else (1 << 3)
	collision_mask = 0
	sync_to_physics = false
	base_pos = position
	_free = stiction <= 0.0
	for c in get_children():
		if c is Node3D and not (c is CollisionShape3D) and not (c is CollisionObject3D):
			_parts.append([c, (c as Node3D).transform])
	_loop = Sfx.make_loop(self, loop_clip, 2.5)
	_loop.position = _handle_local()
	_apply()


func open_fraction() -> float:
	var span := maxf(absf(max_value), absf(min_value))
	return clampf(absf(value) / maxf(span, 0.001), 0.0, 1.0)


func is_blocking() -> bool:
	return mode == Mode.HINGE and open_fraction() < 0.5


func handle_world() -> Vector3:
	return to_global(_handle_local())


func _handle_local() -> Vector3:
	if mode == Mode.HINGE:
		return Vector3(leaf_size.x * 0.85, leaf_size.y * 0.5, 0.0)
	return Vector3(0.0, leaf_size.y * 0.5, leaf_size.z * 0.5)


## Called when the player touches it. Returns false when it will not move.
func begin_grab(world_point: Vector3, has_key: bool) -> bool:
	if locked:
		if has_key:
			locked = false
			Sfx.play_at(&"unlock", handle_world(), -4.0)
			NoiseBus.emit_noise(handle_world(), 14.0, &"unlock", self, true)
			Game.say("Unlocked")
			unlocked.emit()
		else:
			Sfx.play_at(&"rattle", handle_world(), -3.0, Sfx.rpitch())
			NoiseBus.emit_noise(handle_world(), 20.0, &"rattle", self, true)
			Game.say("Locked")
			_rattling = 0.45
			_shiver_speed += 0.35
			return false
	held = true
	if not levers.is_empty() and is_zero_approx(value):
		Sfx.play_at(&"latch", handle_world(), -25.0, Sfx.rpitch(1.25))
	_grab_local = to_local(world_point)
	_told = false
	_feel_again = 0.0
	_pending = 0.0
	_close_speed = 0.0
	_vel = 0.0
	_coasting = false
	return true


## Letting go does not stop it: a door shoved hard keeps swinging until it
## runs out of push or hits something.
func end_grab() -> void:
	held = false
	_pending = 0.0
	_player_until = Game.now() + 3.0
	if coast > 0.0 and _free and absf(_vel) > quiet_speed * 0.4:
		_vel = clampf(_vel * coast, -loud_speed * 1.3, loud_speed * 1.3)
		_coasting = true
	else:
		_vel = 0.0


## True while it is moving because of something the player did.
func player_driven() -> bool:
	return held or Game.now() < _player_until


func grab_point_world() -> Vector3:
	return to_global(_grab_local)


## Add finger travel, in value units (radians or metres).
func request(delta_value: float) -> void:
	_pending += delta_value


## Screen-space direction (pixels per value unit) the grabbed point travels.
func screen_tangent(cam: Camera3D) -> Vector2:
	var eps := 0.02
	var p0 := cam.unproject_position(_world_point_at(value))
	var p1 := cam.unproject_position(_world_point_at(value + eps))
	return (p1 - p0) / eps


## +1 when increasing `value` moves the grabbed point away from the camera.
func away_sign(cam: Camera3D) -> float:
	var c := cam.global_position
	var d0 := _world_point_at(value).distance_to(c)
	var d1 := _world_point_at(value + 0.05).distance_to(c)
	return 1.0 if d1 >= d0 else -1.0


func _world_point_at(v: float) -> Vector3:
	var parent := get_parent() as Node3D
	var xf := _transform_for(v)
	if parent != null:
		xf = parent.global_transform * xf
	return xf * _grab_local


func _transform_for(v: float) -> Transform3D:
	if mode == Mode.HINGE:
		return Transform3D(Basis(Vector3.UP, base_yaw + v), base_pos)
	return Transform3D(Basis(Vector3.UP, base_yaw), base_pos + slide_axis * v)


## The hunter opens doors itself: slowly, with an audible creak.
func ai_open(seconds: float = 1.6) -> void:
	if mode != Mode.HINGE or locked:
		return
	ai_busy = true
	_coasting = false
	_vel = 0.0
	_ai_target = max_value * 0.8 if absf(max_value) > absf(min_value) else min_value * 0.8
	_ai_rate = absf(_ai_target - value) / maxf(seconds, 0.1)


## It has had enough of this door, and lets it stand as it is.
func ai_stop() -> void:
	ai_busy = false
	load = 0.0


## A shoulder against the leaf, with `push` newtons in it. What was set against it
## is worked loose: a lot by what it can hardly bear, little by what it can.
func shoulder(push: float) -> void:
	var k := clampf(push / (Matter.HUNT * Matter.HEAVE), 0.25, 1.0)
	Sfx.play_at(&"thud", handle_world(), lerpf(-9.0, 3.0, k), Sfx.rpitch(lerpf(1.0, 0.78, k)), 5.0)
	_shiver_speed += lerpf(0.3, 0.95, k)
	if sheds_dust:
		_shed_dust(k)
	for l in wedges:
		if is_instance_valid(l):
			l.jam_hold *= 1.0 - 0.05 * minf(1.0, pow(push / maxf(l.jam_hold, 1.0), 3.0))


func force_closed() -> void:
	value = 0.0
	_speed = 0.0
	_pending = 0.0
	_close_speed = 0.0
	_vel = 0.0
	_coasting = false
	ai_busy = false
	_apply()


func _physics_process(delta: float) -> void:
	var old := value
	var target := value
	var driven := false
	var stop_speed := 0.0
	var shut_speed := -1.0      # it comes home by itself this frame, unless something is in the way

	if ai_busy:
		if _on_latch():
			_settle_parts(delta)
			return
		if not _free:
			# Rusted into its frame: it does not ease it, it breaks it loose.
			_free = true
			state = &"opened"
			Sfx.play_at(&"pop", handle_world(), 1.0, Sfx.rpitch(0.9))
			_shiver_speed += 0.8
		target = move_toward(value, _ai_target, _ai_rate * delta)
		driven = true
		if is_equal_approx(target, _ai_target):
			ai_busy = false
	elif held:
		# It has weight: the leaf comes after the finger, never with it. All the
		# travel arrives, only a moment later.
		var share := 1.0
		if _on_latch():
			share = 0.0
		elif _free:
			share = 1.0 - exp(-delta * follow / resistance)
		var step := _pending * share / resistance
		_pending -= _pending * share
		if not _free:
			# Rusted shut: pull has to build up before it gives.
			_stick += absf(step)
			_stick_time += delta
			if _stick >= stiction:
				_free = true
				var pull_speed := _stick / maxf(_stick_time, 0.05)
				var t := clampf(inverse_lerp(quiet_speed * 0.6, loud_speed * 0.7, pull_speed), 0.0, 1.0)
				var loud := lerpf(pop_loudness * 0.22, pop_loudness, t)
				Sfx.play_at(&"pop", handle_world(), lerpf(-16.0, 2.0, t), Sfx.rpitch(lerpf(0.85, 1.05, t)))
				NoiseBus.emit_noise(handle_world(), loud, &"pop", self, true)
				state = &"opened"
				_shiver_speed += lerpf(0.15, 0.85, t)
			step = 0.0
		elif absf(step) < 0.0001:
			_stick_time = 0.0
		target = clampf(value + step, min_value, max_value)
		if target != value + step:
			_pending = 0.0
		_vel = lerpf(_vel, (target - value) / delta, 0.4)
		driven = true
	elif _coasting:
		_vel = move_toward(_vel, 0.0, friction * delta)
		target = value + _vel * delta
		if target >= max_value or target <= min_value:
			target = clampf(target, min_value, max_value)
			stop_speed = absf(_vel)
			_vel = 0.0
		if absf(_vel) < 0.03:
			_coasting = false
		driven = true
	elif auto_close > 0.0 and absf(value) > 0.001:
		_close_speed = minf(_close_speed + auto_close * delta * 1.5, auto_close)
		target = move_toward(value, 0.0, _close_speed * delta)
		driven = true
		if is_zero_approx(target):
			shut_speed = _close_speed
	elif not levers.is_empty() and value != 0.0 and absf(value) < 0.014:
		# Left all but shut: the bolt finds the plate by itself.
		target = 0.0
		driven = true
		shut_speed = 0.0

	var stopped := false
	if driven and target != value and mode == Mode.HINGE:
		stopped = _blocked(target)
		if not stopped:
			var eased := _against_load(target, delta)
			stopped = eased == value
			target = eased
	if stopped or (driven and target != value):
		if stopped:
			target = value
			if absf(_vel) > quiet_speed:
				_shiver_speed -= signf(_vel) * 0.3
			_close_speed = 0.0
			_vel = 0.0
			_pending = 0.0
			_coasting = false
		else:
			# Hitting the stop hard is its own noise.
			if held and (target == max_value or target == min_value) and target != 0.0:
				var hit := absf(target - value) / delta
				if hit > loud_speed * 0.5:
					Sfx.play_at(&"thud", handle_world(), -6.0, Sfx.rpitch(1.1))
					_shiver_speed -= signf(target) * 0.6
					NoiseBus.emit_noise(handle_world(), minf(max_loudness, 30.0 + hit * 5.0), &"slam", self, true)
			if held and is_zero_approx(target) and absf(value) > 0.02:
				_on_shut(absf(target - value) / delta)
			elif held and is_zero_approx(target) and not levers.is_empty():
				Sfx.play_at(&"latch", handle_world(), -21.0, Sfx.rpitch(0.85))     # eased home
			var was := value
			value = target
			_apply()
			if not wedges.is_empty():
				Matter.drag_wedges(self, was)
			if stop_speed > 0.0:
				_hit_stop(stop_speed)
			if shut_speed >= 0.0 and is_zero_approx(value):
				_on_shut(shut_speed)
				_close_speed = 0.0

	var inst := absf(value - old) / delta
	_speed = lerpf(_speed, inst, clampf(delta * 14.0, 0.0, 1.0))
	# Forced faster than its hinges like, it shudders all the way round.
	if _speed > quiet_speed and driven and mode == Mode.HINGE:
		_shiver_speed += randf_range(-1.0, 1.0) * clampf(inverse_lerp(quiet_speed, loud_speed, _speed), 0.0, 1.0) * 0.16
	_update_sound(delta)
	_settle_parts(delta)


## Newtons behind whatever is moving it now.
func _push() -> float:
	if ai_busy:
		return ai_push
	if held:
		return Matter.HAND
	if _coasting:
		return Matter.SWING * absf(_vel) + 6.0
	return Matter.CLOSER


## How far it really gets towards `target` with things standing in its way.
func _against_load(target: float, delta: float) -> float:
	_feel_again -= delta
	if _feel_again > 0.0 and not ai_busy and not held:
		return value
	var push := _push()
	load = Matter.load_on(self, target, push) if solid else 0.0
	if ai_busy:
		# Your thumb on the other side of it, or your back.
		if held:
			load += Matter.HAND
		if _stands_in_way(Game.player, target):
			load += Matter.BODY
	if load <= 0.0:
		return target
	var share := Matter.give(load, push)
	if share <= 0.0:
		_feel_again = 0.25
		if held and not _told and absf(target - value) > 0.002:
			_told = true
			Game.say("Something is against it")
		return value
	if _coasting:
		_vel *= lerpf(1.0, share, 0.5)
	return value + (target - value) * maxf(share, 0.12)


## True while the bolt still sits in the frame because the handle is not down.
func _on_latch() -> bool:
	return not levers.is_empty() and is_zero_approx(value) and _lever < LEVER_FREE


## Handle, shiver and sag. Does nothing at all once everything is where it was.
func _settle_parts(delta: float) -> void:
	if not levers.is_empty():
		var press := 1.0 if (held or ai_busy) and absf(value) < 0.07 else 0.0
		if _rattling > 0.0:
			_rattling -= delta
			press = 0.3 * absf(sin(_rattling * 34.0))
		if _lever != press:
			_lever = move_toward(_lever, press, delta * (16.0 if press > _lever else 8.0))
			for l in levers:
				l.rotation.z = _lever * 0.62
	if _shiver != 0.0 or _shiver_speed != 0.0:
		for i in 2:
			_shiver_speed -= (_shiver * SHAKE_RATE * SHAKE_RATE + _shiver_speed * SHAKE_DAMP) * delta * 0.5
			_shiver = clampf(_shiver + _shiver_speed * delta * 0.5, -SHAKE_MOST, SHAKE_MOST)
		if absf(_shiver) < 0.00004 and absf(_shiver_speed) < 0.004:
			_shiver = 0.0
			_shiver_speed = 0.0
	# The frame carries it while it is shut; off the latch it hangs from its hinges.
	var pose := Vector2(_shiver, -sag * smoothstep(0.0, 0.12, absf(value)))
	if pose == _posed:
		return
	_posed = pose
	var lean := Transform3D(Basis(Vector3.UP, pose.x) * Basis(Vector3.BACK, pose.y), Vector3.ZERO)
	if mode == Mode.SLIDE:
		lean = Transform3D(Basis.IDENTITY, Vector3(pose.x * 0.12, 0.0, 0.0))
	for part: Array in _parts:
		if is_instance_valid(part[0]):
			(part[0] as Node3D).transform = lean * (part[1] as Transform3D)


## It swung free into the frame or the wall behind it.
func _hit_stop(speed: float) -> void:
	if is_zero_approx(value):
		_on_shut(speed, player_driven())
		return
	var t := clampf(inverse_lerp(quiet_speed, loud_speed, speed), 0.0, 1.0)
	if t <= 0.0:
		return
	Sfx.play_at(&"thud", handle_world(), lerpf(-18.0, -2.0, t), Sfx.rpitch(1.1))
	NoiseBus.emit_noise(handle_world(), lerpf(min_loudness, max_loudness * 0.9, t), &"slam", self, player_driven())
	# And comes back a little off the wall.
	_shiver_speed -= signf(value) * lerpf(0.15, 0.8, t)
	_vel = -signf(value) * speed * 0.16
	_coasting = true


func _on_shut(speed: float, by_player: bool = held) -> void:
	var t := clampf(inverse_lerp(quiet_speed, loud_speed, speed), 0.0, 1.0)
	if mode == Mode.HINGE:
		Sfx.play_at(&"thud", handle_world(), lerpf(-20.0, 0.0, t), Sfx.rpitch(0.95))
		_shiver_speed += lerpf(0.06, 0.95, t)
		if not levers.is_empty():
			# The bolt rides up the strike plate, flicks the handle, and drops home.
			_lever = lerpf(0.12, 0.4, t)
			Sfx.play_at(&"latch", handle_world(), lerpf(-19.0, -5.0, t), Sfx.rpitch(0.78))
		if sheds_dust and t > 0.12:
			_shed_dust(t)
	else:
		Sfx.play_at(&"latch", handle_world(), lerpf(-22.0, -4.0, t), Sfx.rpitch(0.9))
	NoiseBus.emit_noise(handle_world(), lerpf(4.0, max_loudness * 0.8, t), &"shut", self, by_player)


## A thousand years of plaster dust let go of the frame all at once.
func _shed_dust(t: float) -> void:
	var holder := get_parent() as Node3D
	if holder == null:
		return
	var p := DoorLeaf.puff(int(lerpf(7.0, 22.0, t)), Vector3(leaf_size.x * 0.5, 0.012, 0.12), lerpf(0.25, 1.1, t))
	p.transform = _transform_for(0.0) * Transform3D(Basis.IDENTITY, Vector3(leaf_size.x * 0.5, leaf_size.y - 0.01, 0.0))
	holder.add_child(p)
	p.emitting = true
	get_tree().create_timer(3.2, false).timeout.connect(p.queue_free)


func _update_sound(delta: float) -> void:
	var t := clampf(inverse_lerp(quiet_speed * 0.35, loud_speed, _speed), 0.0, 1.0)
	# Every hinge has its bad places, and they are always in the same part of
	# the swing. Slowly, only those speak; fast, it is one long complaint.
	var rough := 0.5 + 0.5 * sin(value * 21.0 + base_pos.x) * sin(value * 8.3 + base_pos.z)
	if _loop != null and _loop.stream != null:
		if t > 0.001:
			if not _loop.playing:
				_loop.play(randf() * 0.5)
			_loop.volume_db = lerpf(-34.0, 4.0, pow(t, 0.6)) + lerpf(-9.0 * (1.0 - t), 1.5, rough)
			_loop.pitch_scale = pitch * lerpf(0.7, 1.35, t) * lerpf(0.93, 1.09, rough)
		elif _loop.playing:
			_loop.volume_db = move_toward(_loop.volume_db, -80.0, delta * 220.0)
			if _loop.volume_db <= -70.0:
				_loop.stop()
	# Noise events only above the quiet speed: slow really is silent.
	# The hunter opening a door is heard by the player but is not a gameplay noise.
	_noise_timer -= delta
	if _speed > quiet_speed and _noise_timer <= 0.0 and not ai_busy:
		_noise_timer = 0.2
		var k := clampf(inverse_lerp(quiet_speed, loud_speed, _speed), 0.0, 1.0)
		NoiseBus.emit_noise(handle_world(), lerpf(min_loudness, max_loudness, k), &"creak", self, held or _coasting)


func _apply() -> void:
	transform = _transform_for(value)
	if portal != null:
		portal.open = open_fraction()


## A door will not swing through the player or the hunter. Only the hunter,
## leaning on it, can push the player back with it: then they are a load.
func _blocked(candidate: float) -> bool:
	return _stands_in_way(Game.hunter, candidate) or (not ai_busy and _stands_in_way(Game.player, candidate))


func _stands_in_way(body: Node3D, candidate: float) -> bool:
	if body == null or not is_instance_valid(body):
		return false
	var parent := get_parent() as Node3D
	var xf := _transform_for(candidate)
	if parent != null:
		xf = parent.global_transform * xf
	var local := xf.affine_inverse() * body.global_position
	var r := 0.36
	if local.y < -1.9 or local.y > leaf_size.y:
		return false
	if local.x > -r and local.x < leaf_size.x + r and absf(local.z) < leaf_size.z * 0.5 + r:
		# Already overlapping? Let it move away from the body, never into it.
		var now_local := global_transform.affine_inverse() * body.global_position
		return absf(local.z) < absf(now_local.z)
	return false


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func to_save() -> Dictionary:
	return {
		"value": value, "locked": locked, "free": _free, "state": state, "swing": _vel if _coasting else 0.0,
		"blame": _player_until if Game.now() < _player_until else -1.0,
	}


func from_save(d: Dictionary) -> void:
	value = clampf(SaveFile.field(d, "value", value), min_value, max_value)
	locked = SaveFile.field(d, "locked", locked)
	_free = SaveFile.field(d, "free", _free)
	state = SaveFile.field(d, "state", state)
	_vel = SaveFile.field(d, "swing", 0.0)
	_coasting = _vel != 0.0
	_player_until = SaveFile.field(d, "blame", -1.0)
	_apply()
	# Put there, not swung there: a door that arrives within one step throws
	# whatever leans on it across the room.
	for mode_now: int in [PhysicsServer3D.BODY_MODE_STATIC, PhysicsServer3D.BODY_MODE_KINEMATIC]:
		PhysicsServer3D.body_set_mode(get_rid(), mode_now)
		PhysicsServer3D.body_set_state(get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, global_transform)
