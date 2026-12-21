class_name Draggable
extends AnimatableBody3D
## Anything the thumb moves: a door, a fridge door, a drawer.
##
## The finger sets how far it moves; how FAST it moves decides how loud it is.
## Slow is silent, fast screams. `value` is radians for hinges, metres for slides,
## and 0 is always closed.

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

# Systemic prop data.
var material: StringName = &"wood"
var tags: Array[StringName] = []
var state: StringName = &"intact"

var portal: RoomGraph.Portal
var solid := true           # false: interact layer only, bodies pass through
var held := false
var ai_busy := false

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


func _ready() -> void:
	collision_layer = LAYER if solid else (1 << 3)
	collision_mask = 0
	sync_to_physics = false
	base_pos = position
	_free = stiction <= 0.0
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
			return false
	held = true
	_grab_local = to_local(world_point)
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

	if ai_busy:
		target = move_toward(value, _ai_target, _ai_rate * delta)
		driven = true
		if is_equal_approx(target, _ai_target):
			ai_busy = false
	elif held:
		var step := _pending / resistance
		_pending = 0.0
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
			step = 0.0
		elif absf(step) < 0.0001:
			_stick_time = 0.0
		target = clampf(value + step, min_value, max_value)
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
			_on_shut(_close_speed)
			_close_speed = 0.0

	if driven and target != value:
		if mode == Mode.HINGE and _blocked(target):
			target = value
			_close_speed = 0.0
			_vel = 0.0
			_coasting = false
		else:
			# Hitting the stop hard is its own noise.
			if held and (target == max_value or target == min_value) and target != 0.0:
				var hit := absf(target - value) / delta
				if hit > loud_speed * 0.5:
					Sfx.play_at(&"thud", handle_world(), -6.0, Sfx.rpitch(1.1))
					NoiseBus.emit_noise(handle_world(), minf(max_loudness, 30.0 + hit * 5.0), &"slam", self, true)
			if held and is_zero_approx(target) and absf(value) > 0.02:
				_on_shut(absf(target - value) / delta)
			value = target
			_apply()
			if stop_speed > 0.0:
				_hit_stop(stop_speed)

	var inst := absf(value - old) / delta
	_speed = lerpf(_speed, inst, clampf(delta * 14.0, 0.0, 1.0))
	_update_sound(delta)


## It swung free into the frame or the wall behind it.
func _hit_stop(speed: float) -> void:
	if is_zero_approx(value):
		_on_shut(speed)
		return
	var t := clampf(inverse_lerp(quiet_speed, loud_speed, speed), 0.0, 1.0)
	if t <= 0.0:
		return
	Sfx.play_at(&"thud", handle_world(), lerpf(-18.0, -2.0, t), Sfx.rpitch(1.1))
	NoiseBus.emit_noise(handle_world(), lerpf(min_loudness, max_loudness * 0.9, t), &"slam", self, player_driven())


func _on_shut(speed: float) -> void:
	var t := clampf(inverse_lerp(quiet_speed, loud_speed, speed), 0.0, 1.0)
	if mode == Mode.HINGE:
		Sfx.play_at(&"thud", handle_world(), lerpf(-20.0, 0.0, t), Sfx.rpitch(0.95))
	else:
		Sfx.play_at(&"latch", handle_world(), lerpf(-22.0, -4.0, t), Sfx.rpitch(0.9))
	NoiseBus.emit_noise(handle_world(), lerpf(4.0, max_loudness * 0.8, t), &"shut", self, held or _coasting)


func _update_sound(delta: float) -> void:
	var t := clampf(inverse_lerp(quiet_speed * 0.35, loud_speed, _speed), 0.0, 1.0)
	if _loop != null and _loop.stream != null:
		if t > 0.001:
			if not _loop.playing:
				_loop.play(randf() * 0.5)
			_loop.volume_db = lerpf(-34.0, 4.0, pow(t, 0.6))
			_loop.pitch_scale = pitch * lerpf(0.7, 1.35, t)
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


## A door will not swing through the player or the hunter.
func _blocked(candidate: float) -> bool:
	var parent := get_parent() as Node3D
	var xf := _transform_for(candidate)
	if parent != null:
		xf = parent.global_transform * xf
	var inv := xf.affine_inverse()
	for body: Node3D in [Game.player, Game.hunter]:
		if body == null or not is_instance_valid(body):
			continue
		var local := inv * body.global_position
		var r := 0.36
		if local.y < -1.9 or local.y > leaf_size.y:
			continue
		if local.x > -r and local.x < leaf_size.x + r and absf(local.z) < leaf_size.z * 0.5 + r:
			# Already overlapping? Let it move away from the body, never into it.
			var now_local := global_transform.affine_inverse() * body.global_position
			if absf(local.z) < absf(now_local.z):
				return true
	return false
