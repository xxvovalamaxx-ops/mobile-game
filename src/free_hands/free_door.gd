class_name FreeDoor
extends Draggable
## A door that feels what stands in its way.
##
## Whatever moves it (a hand, the hunter, a spring, its own swing) pushes with so many newtons, and what
## stands in its way holds so many (matter.gd). Less than the push: it goes, slower. More: it does not go.

const LEAST := 0.12         # what gives at all gives this share of the speed
const HAIR := 0.0005        # rad: nearer than this it is there

var ai_push := Matter.DRIFT       # newtons the hunter puts into it
var load := 0.0                   # newtons that held it back the last time it tried to move
var wedges: Array[FreeLoose] = [] # what was set against it on purpose

var _share := 1.0           # of this step's movement, how much is left with things in the way
var _shared := Vector2(INF, -1.0)     # where to, and in which step, that was worked out
var _from := 0.0
var _stepping := false
var _feel_again := 0.0      # held fast by a thing at rest: no need to ask every frame
var _told := false


func begin_grab(world_point: Vector3, has_key: bool) -> bool:
	_told = false
	_feel_again = 0.0
	return super(world_point, has_key)


func ai_open(seconds: float = 1.6) -> void:
	super(seconds)
	if ai_busy and not _free:
		# Rusted into its frame: it does not ease it, it breaks it loose.
		_free = true
		state = &"opened"
		Sfx.play_at(&"pop", handle_world(), 1.0, Sfx.rpitch(0.9))
		_shiver_speed += 0.8


## It has had enough of this door, and lets it stand as it is.
func ai_stop() -> void:
	ai_busy = false
	load = 0.0


## A shoulder against the leaf, with `push` newtons in it. What was set against it is worked loose: a
## lot by what it can hardly bear, little by what it can.
func shoulder(push: float) -> void:
	var k := clampf(push / (Matter.HUNT * Matter.HEAVE), 0.25, 1.0)
	Sfx.play_at(&"thud", handle_world(), lerpf(-9.0, 3.0, k), Sfx.rpitch(lerpf(1.0, 0.78, k)), 5.0)
	_shiver_speed += lerpf(0.3, 0.95, k)
	Game.vibrate(24, 0.3)
	if sheds_dust:
		_shed_dust(k)
	for l in wedges:
		if is_instance_valid(l):
			l.jam_hold *= 1.0 - 0.05 * minf(1.0, pow(push / maxf(l.jam_hold, 1.0), 3.0))


## Newtons behind whatever is moving it now.
func _push() -> float:
	if ai_busy:
		return ai_push
	if held:
		return Matter.HAND
	if _coasting:
		return Matter.SWING * absf(_vel) + 6.0
	return Matter.CLOSER


## How much of its way towards `target` it gets this step with things standing there, 0..1.
func _share_to(target: float) -> float:
	var now := Vector2(target, Engine.get_physics_frames())
	if now == _shared:
		return _share
	_shared = now
	if _feel_again > 0.0 and not ai_busy and not held:
		_share = 0.0
		return 0.0
	var push := _push()
	load = Matter.load_on(self, target, push) if solid else 0.0
	if ai_busy:
		# Your thumb on the other side of it, or your back.
		if held:
			load += Matter.HAND
		if _stands_in_way(Game.player, target):
			load += Matter.BODY
	_share = 1.0 if load <= 0.0 else Matter.give(load, push)
	if _share <= 0.0:
		_feel_again = 0.25
		if held and not _told and absf(target - value) > 0.002:
			_told = true
			Game.say("Something is against it")
	else:
		_share = maxf(_share, LEAST)
	return _share


func _physics_process(delta: float) -> void:
	_feel_again = maxf(0.0, _feel_again - delta)
	super(delta)


## A door will not swing through the player or the hunter, nor through what holds it. Only the hunter,
## leaning on it, can push the player back with it: then they are a load like any other.
func _blocked(candidate: float) -> bool:
	if _stands_in_way(Game.hunter, candidate) or (not ai_busy and _stands_in_way(Game.player, candidate)):
		return true
	var share := _share_to(candidate)
	if share <= 0.0:
		return true
	_from = value
	if share < 1.0 and held and absf(candidate - value) > HAIR and (candidate == 0.0 or candidate == max_value or candidate == min_value):
		# Pressed home against something soft: it creeps there, and never bangs into its stop.
		value += (candidate - value) * share
		super._apply()
		if not wedges.is_empty():
			Matter.drag_wedges(self, _from)
		return true
	if _coasting:
		_vel *= lerpf(1.0, share, 0.5)
	_stepping = true
	return false


func _apply() -> void:
	if not _stepping:
		super()
		return
	_stepping = false
	if _share < 1.0 and absf(value - _from) > HAIR:
		value = _from + (value - _from) * _share
	super()
	if not wedges.is_empty():
		Matter.drag_wedges(self, _from)


## The spring says it is shut before it has asked what is in the way.
func _on_shut(speed: float, by_player: bool = held) -> void:
	if absf(value) > HAIR and _share_to(0.0) < 1.0:
		return
	super(speed, by_player)


func _hit_stop(speed: float) -> void:
	if absf(value - max_value) < HAIR or absf(value - min_value) < HAIR or is_zero_approx(value):
		super(speed)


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
