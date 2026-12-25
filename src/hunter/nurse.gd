class_name Nurse
extends Hunter
## The night nurse. Everything the child is, turned round: she hardly hears, and she sees light.
##
## She sees your torch, and she sees the patch of wall it lands on, so the beam can also send her
## the wrong way. In the dark she knows only what is within reach. Shine it into her eyes from
## close by and she cannot look away: that holds her for four seconds, and then she comes.

const LOOK_EVERY := 0.2
const SEES := 1 | Draggable.LAYER        # walls and doors are in the way, chairs are not
const FAR := 17.0                        # a torch further off than this is only a glow
const BEHIND := -0.35                    # she has eyes on her temples: only straight behind her is blind
const THRESHOLD := 10.0
const NEAR_DARK := 2.3                   # without any light she sees you only this close
const NEAR_CROUCHED := 1.3
const DAZZLE_RANGE := 4.5
const DAZZLE_ANGLE := 0.976              # within about 12 degrees of the middle of the beam
const DAZZLE_TIME := 0.6
const STARES := 1.1                      # seconds between one thought and the next: she stops, then comes, then hunts

var glare := 0.0                         # how long the beam has been in her eyes
var _look := 0.0
var _next_thought := 0.0
var _hers: Node3D                       # her own body (nurse_body.gd); until it is there she borrows the child's


func _init() -> void:
	genes = HunterGenes.light_hunter()


func eye_position() -> Vector3:
	return global_position + Vector3.UP * 1.75


## Nor does the music box: it was never hers.
func hear_tune(_pos: Vector3, _loudness: float) -> void:
	pass


## Glass bursting beside her does nothing: that is the child's weakness, not hers.
func _deafened_by_a_bang() -> bool:
	return false


func _physics_process(delta: float) -> void:
	_look -= delta
	if _look <= 0.0:
		_look += LOOK_EVERY
		_see()
	super(delta)


func _see() -> void:
	if not Game.playing() or grace > 0.0 or state == State.CATCHING or state == State.STUNNED or Game.player == null:
		glare = 0.0
		return
	var ray := Game.player.torch_ray()
	if _in_her_eyes(ray):
		glare += LOOK_EVERY
		if glare >= DAZZLE_TIME and enraged <= 0.0:
			glare = 0.0
			_stun(Game.player.global_position)
			return
	else:
		glare = 0.0
	var seen := sight(ray)
	# Asleep, she needs the light nearly on her.
	var least := THRESHOLD * (3.0 if state == State.DORMANT else 0.7 if state == State.SEARCH else 1.0)
	if not seen.is_empty() and seen.level >= least and Game.now() >= _next_thought:
		_next_thought = Game.now() + (LOOK_EVERY if state == State.HUNT else STARES)
		_notice(seen.pos, seen.pos, seen.level, least)


## What of you she can see from here: {pos, level}, the brightest thing only, or nothing.
func sight(ray: Array[Vector3]) -> Dictionary:
	var you := Game.player.head_position()
	if ray.is_empty():
		var near := NEAR_CROUCHED if Game.player.crouching else NEAR_DARK
		if eye_position().distance_to(you) < near and _in_view(you):
			return {"pos": Game.player.global_position, "level": 34.0}
		return {}
	var best := {}
	if _in_view(ray[0]):
		var away := eye_position().distance_to(ray[0])
		var at_her := ray[1].dot((eye_position() - ray[0]).normalized()) > 0.8
		var level := (52.0 if at_her else 34.0) * (1.0 - away / FAR)
		best = {"pos": Game.player.global_position, "level": level}
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(ray[0], ray[0] + ray[1] * FAR, SEES))
	if not hit.is_empty():
		var patch: Vector3 = hit.position + hit.normal * 0.08
		var bright := 30.0 * (1.0 - ray[0].distance_to(patch) / FAR) * (1.0 - eye_position().distance_to(patch) / FAR)
		if bright > float(best.get("level", 0.0)) and _in_view(patch):
			best = {"pos": patch, "level": bright}
	return best


func _in_her_eyes(ray: Array[Vector3]) -> bool:
	if ray.is_empty():
		return false
	var to := eye_position() - ray[0]
	return to.length() < DAZZLE_RANGE and ray[1].dot(to.normalized()) > DAZZLE_ANGLE and _in_view(ray[0])


func _in_view(at: Vector3) -> bool:
	var to := at - eye_position()
	if to.length() > 0.6 and (-global_basis.z).dot(to.normalized()) < BEHIND:
		return false
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(eye_position(), at, SEES)).is_empty()


## She does not hum and drags no nails: bare feet, and a breath through skin where a mouth was.
func _update_audio(delta: float) -> void:
	super(delta)
	_hum.volume_db = -80.0
	_nails.volume_db = -80.0
	_breath.pitch_scale *= 0.7


func _build_body() -> void:
	var own := "res://src/hunter/nurse_body.gd"
	if not ResourceLoader.exists(own):
		super()                          # her own is still being sculpted
		return
	_hers = (load(own) as GDScript).new()
	add_child(_hers)
	_hers.call(&"build")


func _animate(delta: float) -> void:
	if _hers == null:
		super(delta)
	else:
		_hers.call(&"animate", self, delta)
