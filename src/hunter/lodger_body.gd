extends Node3D
## The lodger's body, and everything that moves it.
##
## There are no animation clips. It has weight, and every movement comes from what pulls on what: the long right hand
## takes hold of the floor or of a door frame and the body has to come after it. A hand or a foot that is down stays
## exactly where it was put, in the world, whatever the body does. Head, jaws and flesh hang on springs and arrive late.
##
## The model is 21 bones. All numbers here are in its own space: it faces -Z, its right is +X.

signal landed(limb: int, at: Vector3, force: float)     # LEFT_FOOT.. : a foot or a hand came down
signal dripped(at: Vector3)                             # a drop let go of its mouth

enum { DORMANT, WANDER, LISTEN, INVESTIGATE, HUNT, SEARCH, STUNNED, CATCHING }        # as in Hunter.State
enum { LEFT_FOOT, RIGHT_FOOT, LEFT_HAND, RIGHT_HAND }

const SHADOW := preload("res://src/shaders/contact_shadow.gdshader")
const SKIN := preload("res://src/shaders/lodger_skin.gdshader")
const SPIT := preload("res://src/shaders/lodger_spit.gdshader")
const L := 0
const R := 1
const SIDE: Array[float] = [-1.0, 1.0]
const TAG: Array[String] = ["L", "R"]
const BACK := 0.42                          # the model leans out this far over its feet
const FINGERS: Array[Vector3] = [Vector3(-0.027, -0.344, -0.939), Vector3(-0.536, -0.255, -0.805)]      # in the model as it was made
const PALM: Array[Vector3] = [Vector3(-0.918, -0.382, 0.109), Vector3(-0.780, -0.328, 0.533)]
const SOLE: Array[Vector3] = [Vector3(-0.348, 0.0, -0.041), Vector3(0.430, 0.0, -0.161)]               # middle of the foot on the floor
const WRIST_UP := 0.105                     # the wrist over the floor when the hand lies on it
const THREADS := 8


## A value that wants to be somewhere, arrives late and swings past.
class Spring3:
	var x := Vector3.ZERO
	var v := Vector3.ZERO
	var f: float
	var z: float

	func _init(at: Vector3, hz: float, damp: float) -> void:
		x = at
		f = hz
		z = damp

	func to(goal: Vector3, dt: float) -> Vector3:
		var w := TAU * f
		var h := dt * 0.5
		for i in 2:
			v += h * (w * w * (goal - x) - 2.0 * z * w * v)
			x += h * v
		return x


class Limb:
	var at := Vector3.ZERO                  # world: where it lies, or is on its way
	var yaw := 0.0
	var down := true
	var e := 1.0                            # 0..1 through the air
	var from := Vector3.ZERO
	var from_yaw := 0.0
	var goal := Vector3.ZERO
	var begun := 0.0                        # where in the cycle it was lifted
	var timed := 0.0                        # a single step on the spot: seconds it takes
	var high := 0.08
	var floor_y := 0.0
	var asked := false
	var walks := false                      # a hand: it is on the floor, or on its way there
	var strain := 0.0                       # 1: the arm is as long as it gets


class Pose:
	var hips := Vector3(0.0, 1.03, 0.13)
	var pelvis := Vector3.ZERO
	var spine := Vector3.ZERO
	var head := Vector3.ZERO
	var aim := 0.0
	var jaw := Vector2(-0.30, -0.24)        # right half, left half: 0 is wide open as it was made, -0.6 shut
	var hand: Array[Vector3] = [Vector3(-0.42, 0.98, -0.34), Vector3(0.44, 0.74, -0.30)]
	var reach: Array[Vector3] = [Vector3(-0.1, -1.0, -0.45), Vector3(0.05, -1.0, -0.35)]
	var palm: Array[Vector3] = [Vector3(0.8, 0.0, 0.5), Vector3(-0.8, 0.0, 0.5)]
	var elbow: Array[Vector3] = [Vector3(-0.9, -0.2, 0.7), Vector3(0.9, -0.2, 0.8)]
	var curl: Array[float] = [0.35, 0.40]
	var ground: Array[float] = [0.0, 0.0]   # 1: this hand walks on the floor
	var stand: Array[Vector3] = [Vector3(-0.20, 0.0, 0.0), Vector3(0.24, 0.0, -0.05)]
	var knee := Vector3(0.45, 0.25, -1.0)

	func ease_to(to: Pose, k: float) -> void:
		hips = hips.lerp(to.hips, k)
		pelvis = pelvis.lerp(to.pelvis, k)
		spine = spine.lerp(to.spine, k)
		head = head.lerp(to.head, k)
		aim = lerpf(aim, to.aim, k)
		jaw = jaw.lerp(to.jaw, k)
		knee = knee.lerp(to.knee, k)
		for i in 2:
			hand[i] = hand[i].lerp(to.hand[i], k)
			reach[i] = reach[i].lerp(to.reach[i], k)
			palm[i] = palm[i].lerp(to.palm[i], k)
			elbow[i] = elbow[i].lerp(to.elbow[i], k)
			curl[i] = lerpf(curl[i], to.curl[i], k)
			ground[i] = move_toward(ground[i], to.ground[i], k * 0.6)
			stand[i] = stand[i].lerp(to.stand[i], k)


var skeleton: Skeleton3D
var mesh: MeshInstance3D
var now := Pose.new()
var ask_up := 1.24                         # how high over its floor it holds the open hand: under the eyes of whoever stands there, in their light
var wants: Array = [null, null]             # a place in the world this hand should be on (Vector3), or nothing
var gaze := Vector3.INF                     # what it looks at, in the world
var gait := 0.0                             # cycles walked

var _bone: Dictionary = {}
var _at: Array[Vector3] = []
var _parent: Array[int] = []
var _turn: Array[Quaternion] = []
var _pos: Array[Vector3] = []
var _rest_frame: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]
var _limbs: Array[Limb] = []
var _flat: Array[float] = [0.0, 0.0]        # how much the hand is one that stands on the floor
var _wrist: Array[Quaternion] = [Quaternion.IDENTITY, Quaternion.IDENTITY]
var _hold: Array[float] = [0.0, 0.0]        # how much of the hand's place is the thing it holds
var _held: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _half := Quaternion(Vector3.UP, PI)     # the model looks the other way
var _clock := 0.0
var _walk := 0.0
var _s_hips := Spring3.new(Vector3(0.0, 1.03, 0.13), 1.9, 0.52)
var _s_pelvis := Spring3.new(Vector3.ZERO, 1.7, 0.55)
var _s_spine := Spring3.new(Vector3.ZERO, 1.6, 0.50)
var _s_head := Spring3.new(Vector3.ZERO, 1.5, 0.48)
var _s_jaw := Spring3.new(Vector3(-0.30, -0.24, 0.0), 3.3, 0.24)
var _s_hand: Array[Spring3] = [Spring3.new(Vector3.ZERO, 1.8, 0.55), Spring3.new(Vector3.ZERO, 1.5, 0.52)]
var _s_flesh := Spring3.new(Vector3.ZERO, 3.6, 0.20)
var _chest_was := Vector3.ZERO
var _chest_v := Vector3.ZERO
var _skin: ShaderMaterial
var _spit: ShaderMaterial
var _blob: MeshInstance3D
var _blob_mat: ShaderMaterial
var _threads: Array[Dictionary] = []
var _new := true
var _rng := RandomNumberGenerator.new()


func build(scene: Node3D, maps: Dictionary, layer := 4) -> void:
	_rng.seed = 11
	add_child(scene)
	scene.transform = Transform3D(Basis(_half), Vector3(0.0, 0.0, -BACK))
	skeleton = scene.find_children("*", "Skeleton3D", true, false)[0]
	for player in scene.find_children("*", "AnimationPlayer", true, false):
		player.queue_free()
	mesh = scene.find_children("*", "MeshInstance3D", true, false)[0]
	mesh.layers = layer
	mesh.extra_cull_margin = 0.8
	_skin = ShaderMaterial.new()
	_skin.shader = SKIN
	for key: String in maps:
		_skin.set_shader_parameter(key, maps[key])
	mesh.set_surface_override_material(0, _skin)
	if mesh.get_surface_override_material_count() > 1:      # two dark wet balls
		var eyes := StandardMaterial3D.new()
		eyes.albedo_color = Color(0.011, 0.008, 0.006)
		eyes.roughness = 0.07
		mesh.set_surface_override_material(1, eyes)
	for i in skeleton.get_bone_count():
		_bone[skeleton.get_bone_name(i)] = i
		var g := skeleton.get_bone_global_rest(i).origin
		_at.append(_half * g + Vector3(0.0, 0.0, -BACK))
		_parent.append(skeleton.get_bone_parent(i))
	_turn.resize(_at.size())
	_pos.resize(_at.size())
	for s in 2:
		_rest_frame[s] = _frame(FINGERS[s], PALM[s])
	for i in 4:
		_limbs.append(Limb.new())
	_make_shadow(layer)
	_make_threads(layer)


## y along `along`, z towards `towards`, x across.
static func _frame(along: Vector3, towards: Vector3) -> Basis:
	var y := along.normalized()
	var z := towards - y * towards.dot(y)
	if z.length_squared() < 1e-8:
		z = y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP)
	z = z.normalized()
	return Basis(y.cross(z), y, z)


static func _euler(v: Vector3) -> Quaternion:
	return Basis.from_euler(v).get_rotation_quaternion()


func joint(bone: String) -> Vector3:
	return _pos[_bone[bone]]


## Where a direction of the model points now that this bone is turned.
func facing(bone: String, way: Vector3) -> Vector3:
	return _turn[_bone[bone]] * way


# ------------------------------------------------------------ what it does with itself

func _pose_for(h: Node3D, speed: float) -> Pose:
	var p := Pose.new()
	var t: float = h.state_time
	var slow := sin(_clock * 0.62)
	match int(h.state):
		DORMANT:
			# It squats with its forehead almost on the floor, both hands flat, and does not sleep.
			p.hips = Vector3(0.0, 0.50, 0.30)
			p.pelvis = Vector3(-0.50, 0.0, 0.0)
			p.spine = Vector3(-0.72, 0.14, 0.06)
			p.head = Vector3(-1.05, 0.22, 0.16)
			p.jaw = Vector2(-0.66, -0.62)
			p.ground = [1.0, 1.0]
			p.stand = [Vector3(-0.27, 0.0, 0.10), Vector3(0.31, 0.0, 0.05)]
			p.knee = Vector3(0.8, 0.5, -0.8)
		WANDER:
			p.pelvis = Vector3(-0.05, 0.0, 0.0)
			p.spine = Vector3(-0.10, 0.10 * slow, 0.03 * slow)
			p.head = Vector3(-0.10, 0.34 * sin(_clock * 0.41), 0.07)
			p.jaw = Vector2(-0.40, -0.34)
		LISTEN:
			# Stopped in the middle of the step. Only the jaws go on hanging. Then the head comes round.
			p.hips = Vector3(0.0, 1.06, 0.12)
			p.spine = Vector3(0.06, 0.0, 0.0)
			p.head = Vector3(0.05, 0.0, 0.20 * smoothstep(0.9, 1.8, t))
			p.aim = smoothstep(0.35, 1.1, t)
			p.jaw = Vector2(-0.52, -0.40).lerp(Vector2(-0.18, -0.34), smoothstep(1.0, 1.9, t))
		INVESTIGATE:
			p.hips = Vector3(0.0, 0.98, 0.13)
			p.pelvis = Vector3(-0.12, 0.0, 0.0)
			p.spine = Vector3(-0.18, -0.08, 0.0)
			p.head = Vector3(0.10, 0.0, 0.10)
			p.aim = 0.9
			p.jaw = Vector2(-0.22, -0.28)
			p.hand[L] = Vector3(-0.30, 1.22, -0.82)
			p.reach[L] = Vector3(0.10, 0.10, -1.0)
			p.palm[L] = Vector3(0.25, -1.0, -0.2)
			p.elbow[L] = Vector3(-1.0, -0.5, 0.2)
			p.curl[L] = 0.10
		HUNT:
			# Down on its hands. The right one goes far out, the floor is dragged past under it, the rest has to follow.
			p.hips = Vector3(0.0, 0.75, 0.28)
			p.pelvis = Vector3(-0.76, 0.0, 0.0)
			p.spine = Vector3(-0.50, 0.0, 0.10)
			p.head = Vector3(0.40, 0.0, 0.08)
			p.aim = 0.85
			p.jaw = Vector2(0.10, 0.02)
			p.ground = [1.0, 1.0]
			p.stand = [Vector3(-0.23, 0.0, 0.16), Vector3(0.28, 0.0, 0.10)]
			p.knee = Vector3(0.7, 0.4, -0.9)
		SEARCH:
			# On three: the left hand wipes the floor for what must have been dropped.
			p.hips = Vector3(0.04 * slow, 0.76, 0.26)
			p.pelvis = Vector3(-0.70, 0.0, 0.0)
			p.spine = Vector3(-0.48, 0.22 * sin(_clock * 0.9), 0.0)
			p.head = Vector3(-0.12, 0.34 * sin(_clock * 0.9 + 0.5), 0.14 * slow)
			p.jaw = Vector2(-0.30, -0.22)
			p.ground = [0.0, 1.0]
			p.hand[L] = Vector3(-0.26 + 0.30 * sin(_clock * 1.3), 0.14 + 0.02 * sin(_clock * 3.1), -0.92 + 0.10 * cos(_clock * 1.3))
			p.reach[L] = Vector3(0.35 * cos(_clock * 1.3), -0.12, -1.0)
			p.palm[L] = Vector3(0.0, -1.0, 0.0)
			p.elbow[L] = Vector3(-1.0, 0.4, 0.4)
			p.curl[L] = 0.12
			p.stand = [Vector3(-0.23, 0.0, 0.14), Vector3(0.28, 0.0, 0.08)]
			p.knee = Vector3(0.7, 0.4, -0.9)
		STUNNED:
			p.hips = Vector3(0.0, 0.92, 0.24)
			p.pelvis = Vector3(-0.22, 0.0, 0.0)
			p.spine = Vector3(-0.34, 0.12 * sin(t * 2.3), 0.10 * sin(t * 3.1))
			p.head = Vector3(-0.35, 0.3 * sin(t * 2.7), 0.2 * sin(t * 3.7))
			p.jaw = Vector2(0.05, -0.10)
			for s in 2:
				p.hand[s] = Vector3(SIDE[s] * 0.20, 1.45, -0.72)
				p.reach[s] = Vector3(-SIDE[s] * 0.5, 0.7, 0.3)
				p.palm[s] = Vector3(-SIDE[s], 0.0, 0.5)
				p.elbow[s] = Vector3(SIDE[s], -0.4, -0.2)
		CATCHING:
			# The open hand.
			p.hips = Vector3(0.0, 0.99, 0.10)
			p.pelvis = Vector3(-0.10, 0.0, 0.0)
			p.spine = Vector3(-0.20, 0.12, 0.0)
			p.head = Vector3(0.05, 0.0, 0.16)
			p.aim = 1.0
			p.jaw = Vector2(-0.34, -0.42)
			# The left one: your torch is in your right hand, so that is the side your light is on, and its mouth stays clear of the arm.
			p.hand[L] = Vector3(-0.24, ask_up, -0.79)
			p.reach[L] = Vector3(0.36, -0.53, -0.73)     # the fingers hang a little: you look into the palm
			p.palm[L] = Vector3(0.10, 0.76, -0.64)
			p.elbow[L] = Vector3(-0.9, -0.7, 0.1)
			p.curl[L] = 0.08
	# Upright it gets lower the faster it goes: the weight wants to be over the next foot.
	var fast := smoothstep(0.9, 2.2, speed) * (1.0 - p.ground[R])
	p.hips.y -= 0.06 * fast
	p.pelvis.x -= 0.16 * fast
	return p


# ------------------------------------------------------------ every frame

func animate(h: Node3D, delta: float) -> void:
	delta = minf(delta, 0.05)
	_clock += delta
	var vel: Vector3 = h.velocity
	vel.y = 0.0
	var speed := vel.length()
	_walk = lerpf(_walk, smoothstep(0.05, 0.45, speed), 1.0 - exp(-delta * 6.0))
	var quick := 3.2
	match int(h.state):
		HUNT, CATCHING:
			quick = 6.0
		LISTEN:
			quick = 3.5 * smoothstep(0.30, 0.9, h.state_time)
		DORMANT:
			quick = 1.6
	now.ease_to(_pose_for(h, speed), 1.0 - exp(-delta * quick))
	if _new:
		_place_all(h)
	_steps(h, vel, speed, delta)
	_solve(h, speed, delta)
	_dress(h, delta)


func _place_all(h: Node3D) -> void:
	_new = false
	for i in 4:
		var l := _limbs[i]
		l.at = _floor_under(h, h.to_global(_home(i)))
		l.yaw = h.global_rotation.y
		l.goal = l.at
	for s in 2:
		_s_hand[s].x = h.to_global(now.hand[s])


## Where this limb would stand if it stood still.
func _home(i: int) -> Vector3:
	if i <= RIGHT_FOOT:
		return now.stand[i]
	if now.hips.y < 0.62:
		return Vector3(-0.34, 0.0, -0.34) if i == LEFT_HAND else Vector3(0.36, 0.0, -0.46)
	return Vector3(-0.29, 0.0, -0.52) if i == LEFT_HAND else Vector3(0.31, 0.0, -0.70)


func _floor_under(h: Node3D, at: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(Vector3(at.x, h.global_position.y + 0.75, at.z), Vector3(at.x, h.global_position.y - 0.75, at.z), 1)
	if h is CollisionObject3D:
		q.exclude = [h.get_rid()]
	var hit := h.get_world_3d().direct_space_state.intersect_ray(q)
	return hit.position if not hit.is_empty() else Vector3(at.x, h.global_position.y, at.z)


## Who lifts when. On two feet: a long step on the left, a short one on the right. On the hands: the right hand, the left
## foot, the left hand late, the right foot last, so that everything hangs on the right arm once in every round.
func _steps(h: Node3D, vel: Vector3, speed: float, delta: float) -> void:
	var hands := maxf(now.ground[L], now.ground[R])
	var stride := lerpf(1.22, 1.75, hands) * (1.0 + 0.10 * clampf(speed - 1.0, 0.0, 1.5))
	var lift: Array[float] = [0.02, 0.55, 0.50, 0.0]
	var duty: Array[float] = [0.62, 0.66, 0.60, 0.56]
	if hands > 0.5:
		lift = [0.26, 0.76, 0.40, 0.0]
		duty = [0.52, 0.54, 0.34, 0.46]
	if speed > 0.06:
		gait += speed * delta / stride
	var flying := 0
	for l in _limbs:
		flying += 0 if l.down else 1
	for i in 4:
		var l := _limbs[i]
		var hand := i >= LEFT_HAND
		if hand and now.ground[i - LEFT_HAND] < 0.5:
			l.down = true
			l.walks = false
			l.at = _s_hand[i - LEFT_HAND].x
			l.yaw = h.global_rotation.y
			continue
		if hand and not l.walks:                         # out of the air, down to the floor
			l.walks = true
			_lift(l, 0.0, 0.42)
		var home := h.to_global(_home(i))
		var air := 1.0 - duty[i]
		var ph := fposmod(gait - lift[i], 1.0)
		var left := 0.0                                  # seconds until it is down again
		if l.down:
			var off := Vector2(home.x - l.at.x, home.z - l.at.z).length()
			if l.strain > (0.985 if hand else 0.99) and speed > 0.12 and ph > air + (0.0 if hand else 0.25 * duty[i]):      # it is as long as it gets: it has to let go
				_lift(l, ph - 1.0, 0.0)
				flying += 1
			elif speed > 0.12 and ph < air * 0.6:
				_lift(l, ph, 0.0)
				flying += 1
			elif speed <= 0.12 and flying == 0 and (off > 0.17 or absf(angle_difference(l.yaw, h.global_rotation.y)) > 0.45):
				_lift(l, 0.0, 0.62 if not hand else 0.75)
				flying += 1
			else:
				continue
		if l.timed > 0.0:
			l.e = minf(l.e + delta / l.timed, 1.0)
			left = (1.0 - l.e) * l.timed
		else:
			if speed < 0.10:                             # it stopped in the middle of a step: put it down
				l.e = minf(l.e + delta / 0.5, 1.0)
			else:
				var at_ph := ph - 1.0 if l.begun < 0.0 and ph >= 1.0 + l.begun - 0.01 else ph
				var e := clampf((at_ph - l.begun) / maxf(air - l.begun, 0.05), l.e, 1.0) if at_ph < air + 0.2 else 1.0
				l.e = minf(e, l.e + delta / 0.20)            # when it changes its gait the step is still finished
			left = (1.0 - l.e) * air * stride / maxf(speed, 0.3)
		# It comes down where the body will want it, half a step ahead.
		if l.e < 0.8:
			var ahead := vel * (left + 0.5 * duty[i] * stride / maxf(speed, 0.3) * (1.0 if speed > 0.12 else 0.0))
			var spin: float = h.get("turning") if h.get("turning") != null else 0.0
			var goal := h.global_position + (home - h.global_position).rotated(Vector3.UP, clampf(spin * left, -0.6, 0.6)) + ahead.limit_length(1.15)
			if not l.asked and l.e > 0.35:
				l.asked = true
				l.floor_y = _floor_under(h, goal).y
			goal.y = l.floor_y if l.asked else h.global_position.y
			l.goal = l.goal.lerp(goal, 1.0 - exp(-delta * 14.0)) if l.e > 0.02 else goal
		var k := l.e * l.e * (3.0 - 2.0 * l.e)
		l.at = l.from.lerp(l.goal, k)
		var arc := sin(PI * pow(l.e, 0.85))
		l.at.y += arc * l.high * (1.5 if hand else 1.0 - 0.55 * hands)
		if not hand:                                     # low down the knee has no room under it: the leg comes round the side
			l.at += h.global_basis.x * SIDE[i] * arc * 0.17 * hands
		l.yaw = lerp_angle(l.from_yaw, h.global_rotation.y, k)
		if l.e >= 1.0:
			l.down = true
			l.at = l.goal
			var force := clampf(0.35 + 0.35 * speed, 0.35, 1.3) * (1.25 if i == RIGHT_HAND else 0.7 if i == LEFT_HAND else 1.0)
			# What comes down shakes everything that hangs on it.
			_s_hips.v += Vector3(0.0, -0.42 * force, 0.0)
			_s_spine.v += Vector3(-0.55 * force, 0.0, (0.35 if i % 2 == 0 else -0.35) * force)
			_s_head.v += Vector3(-0.9 * force, 0.0, _rng.randf_range(-0.5, 0.5) * force)
			_s_jaw.v += Vector3(2.4 * force, 1.9 * force, 0.0)
			landed.emit(i, l.at, force)


func _lift(l: Limb, ph: float, seconds: float) -> void:
	l.down = false
	l.asked = false
	l.e = 0.0
	l.from = l.at
	l.from_yaw = l.yaw
	l.goal = l.at
	l.begun = ph
	l.timed = seconds
	l.high = _rng.randf_range(0.055, 0.085) + 0.05 * _walk


func _place(i: int, turn: Quaternion) -> void:
	_turn[i] = turn.normalized()
	var p := _parent[i]
	_pos[i] = _pos[p] + _turn[p] * (_at[i] - _at[p])


func _solve(h: Node3D, speed: float, delta: float) -> void:
	var inv := h.global_transform.affine_inverse()
	var foot: Array[Vector3] = [inv * _limbs[LEFT_FOOT].at, inv * _limbs[RIGHT_FOOT].at]
	var calm := 1.0 if h.state != LISTEN else 0.25
	var breath := sin(_clock * (1.5 if speed < 1.5 else 3.4)) * calm
	var hands := maxf(now.ground[L], now.ground[R])
	# The weight goes to whatever is down.
	var bear := Vector3.ZERO
	var n := 0.0
	for i in 4:
		if i >= LEFT_HAND and now.ground[i - LEFT_HAND] < 0.5:
			continue
		var l := _limbs[i]
		var w := 1.0 if l.down else 0.12
		var at := inv * l.at
		bear += Vector3(at.x, at.y, 0.0) * w
		n += w
	bear /= maxf(n, 0.01)
	var turn_once := TAU * gait
	var surge := sin(turn_once - 2.2) * lerpf(0.035, 0.11, hands) * _walk        # it is pulled along, not driven
	var goal := now.hips + Vector3(clampf(bear.x, -0.16, 0.16) * 0.55, bear.y + 0.012 * breath, -surge)
	# Never higher than the legs are long.
	for s in 2:
		var ankle := foot[s] + (_at[_bone["ft" + TAG[s]]] - SOLE[s])
		var flat := Vector2(goal.x + SIDE[s] * 0.15 - ankle.x, goal.z - ankle.z).length()
		goal.y = minf(goal.y, ankle.y + sqrt(maxf(0.97 - flat * flat, 0.09)) + 0.04)
	var hips := _s_hips.to(goal, delta)
	var step := cos(turn_once)
	var pelvis := _s_pelvis.to(now.pelvis + Vector3(0.0, -0.13 * step, 0.055 * step) * _walk, delta)
	# The shoulder on the side of the planted hand goes down to it, the other one swings out.
	var hang := 0.0
	if hands > 0.5:
		hang = (0.16 if _limbs[RIGHT_HAND].down else -0.04) - (0.22 if _limbs[LEFT_HAND].down else 0.0)
	var spine := _s_spine.to(now.spine + Vector3(0.020 * breath, (0.17 * step + 0.30 * hang) * _walk, -hang * 0.6 - 0.05 * step * _walk), delta)
	var b0: int = _bone["hips"]
	_turn[b0] = _euler(pelvis)
	_pos[b0] = hips
	_place(_bone["waist"], _turn[b0] * _euler(spine * 0.42))
	_place(_bone["chest"], _turn[_bone["waist"]] * _euler(spine * 0.58))
	var chest := _turn[_bone["chest"]]
	# The head keeps to its own business, late.
	var face := Vector3.ZERO
	if gaze != Vector3.INF:
		var to := inv * gaze - _pos[_bone["chest"]] - Vector3(0.0, 0.25, -0.35)
		face = Vector3(clampf(atan2(to.y, Vector2(to.x, to.z).length()), -0.9, 0.5), clampf(atan2(-to.x, -to.z), -1.1, 1.1), 0.0)
	var look := _s_head.to(now.head + face * now.aim + Vector3(0.02 * breath, 0.0, 0.0), delta)
	var turned := _euler(look)
	_place(_bone["neck"], chest.slerp(turned, 0.52))
	_place(_bone["head"], chest.slerp(turned, 0.90))
	# How the chest is thrown about is what the jaws, the flesh and the slime feel.
	var at_now := h.global_transform * (_pos[_bone["chest"]] + chest * Vector3(0.0, 0.2, -0.3))
	var v := (at_now - _chest_was) / delta if _chest_was != Vector3.ZERO else Vector3.ZERO
	v = v.limit_length(6.0)
	var pull := ((v - _chest_v) / delta).limit_length(40.0)
	_chest_was = at_now
	_chest_v = _chest_v.lerp(v, 0.6)
	_s_flesh.to(inv.basis * pull * -0.0011, delta)
	_s_jaw.v += Vector3(pull.y, pull.y, 0.0) * delta * 0.10
	var restless := Vector3(sin(_clock * 2.9) * sin(_clock * 0.7), sin(_clock * 3.7 + 1.0) * sin(_clock * 0.53), 0.0) * 0.045 * calm
	var jaw := _s_jaw.to(Vector3(now.jaw.x, now.jaw.y, 0.0) + restless + Vector3(0.03, 0.03, 0.0) * breath, delta)
	var head: Quaternion = _turn[_bone["head"]]
	var a := clampf(jaw.x, -0.72, 0.42)
	var b := clampf(jaw.y, -0.72, 0.42)
	_place(_bone["jawR"], head * Quaternion(Vector3.UP, -0.22 * a) * Quaternion(Vector3.RIGHT, -a))
	_place(_bone["jawL"], head * Quaternion(Vector3.UP, 0.22 * b) * Quaternion(Vector3.RIGHT, -b))
	for s in 2:
		_solve_leg(s, foot[s], inv, h)
		_solve_arm(s, inv, h, delta)
	_write()


func _solve_leg(s: int, sole: Vector3, _inv: Transform3D, h: Node3D) -> void:
	var l := _limbs[s]
	var th: int = _bone["th" + TAG[s]]
	var sh: int = _bone["shi" + TAG[s]]
	var ft: int = _bone["ft" + TAG[s]]
	var hips: int = _bone["hips"]
	var level := Quaternion(Vector3.UP, l.yaw - h.global_rotation.y)
	# It peels off the floor heel first and comes down flat, all at once.
	var tip := 0.0 if l.down else -0.55 * (1.0 - 0.6 * maxf(now.ground[L], now.ground[R])) * sin(PI * minf(l.e * 1.25, 1.0))
	var turn := level * Quaternion(Vector3.RIGHT, tip)
	_pos[th] = _pos[hips] + _turn[hips] * (_at[th] - _at[hips])
	var ankle := sole + turn * (_at[ft] - SOLE[s])
	l.strain = _pos[th].distance_to(ankle) / (_at[th].distance_to(_at[sh]) + _at[sh].distance_to(_at[ft]))
	if not l.down:                                       # and it does not fold up like paper
		var away := ankle - _pos[th]
		if away.length() < 0.46:
			ankle = _pos[th] + (away + Vector3(SIDE[s] * 0.10, 0.0, 0.0)).normalized() * 0.46
	_limb(th, sh, ft, ankle, Vector3(SIDE[s] * now.knee.x, now.knee.y + 0.25, now.knee.z))
	_turn[ft] = turn


func _solve_arm(s: int, inv: Transform3D, h: Node3D, delta: float) -> void:
	var ua: int = _bone["ua" + TAG[s]]
	var fa: int = _bone["fa" + TAG[s]]
	var hd: int = _bone["hd" + TAG[s]]
	var fg: int = _bone["fg" + TAG[s]]
	var chest: int = _bone["chest"]
	var x := SIDE[s]
	_pos[ua] = _pos[chest] + _turn[chest] * (_at[ua] - _at[chest])
	var l := _limbs[LEFT_HAND + s]
	# Hanging: it swings after the body.
	var swing := Vector3(0.0, 0.0, 0.17 * x * cos(TAU * gait)) * _walk * (1.0 - now.ground[s])
	var free := inv * _s_hand[s].to(h.global_transform * (now.hand[s] + swing + _turn[chest] * Vector3.ZERO), delta)
	var target := free
	var reach := now.reach[s]
	var palm := now.palm[s]
	var pole := now.elbow[s]
	var curl := now.curl[s]
	_flat[s] = move_toward(_flat[s], 1.0 if l.walks else 0.0, delta * 2.6)
	var g := smoothstep(0.0, 1.0, _flat[s])
	if l.walks:
		var wrist := l.at + Vector3.UP * WRIST_UP * g
		_s_hand[s].x = wrist                             # let go of, it starts from here
		_s_hand[s].v = Vector3.ZERO
		target = inv * wrist
	if g > 0.0:
		var out := Quaternion(Vector3.UP, l.yaw - h.global_rotation.y - x * 0.22)
		var up := 0.0 if l.down else sin(PI * l.e)
		reach = reach.lerp(out * Vector3(0.0, -0.10 - 0.75 * up, -1.0), g)
		palm = palm.lerp(out * Vector3(0.0, -1.0, 0.10 + 0.6 * up), g)
		pole = pole.lerp(Vector3(x * 1.0, 0.25, 0.75), g)
		curl = lerpf(curl, 0.05 + 0.45 * up, g)
	# Something in the world it has got hold of.
	var got: bool = wants[s] != null
	if got:
		_held[s] = wants[s].at
	_hold[s] = move_toward(_hold[s], 1.0 if got else 0.0, delta * (4.5 if got else 2.2))
	if _hold[s] > 0.0:
		var k := smoothstep(0.0, 1.0, _hold[s])
		target = target.lerp(inv * _held[s], k)
		if got:
			reach = reach.lerp(inv.basis * (wants[s].reach as Vector3), k)
			palm = palm.lerp(inv.basis * (wants[s].palm as Vector3), k)
			curl = lerpf(curl, wants[s].get("curl", 0.5), k)
	l.strain = _pos[ua].distance_to(target) / (_at[ua].distance_to(_at[fa]) + _at[fa].distance_to(_at[hd])) if l.walks else 0.0
	_limb(ua, fa, hd, target, _turn[chest].slerp(Quaternion.IDENTITY, 0.5) * pole)
	var grip := (_frame(reach, palm) * _rest_frame[s].transposed()).get_rotation_quaternion()
	# The wrist has its limits: what it cannot turn, the forearm would, so it stops there.
	var bend := (_turn[fa].inverse() * grip).normalized()
	if bend.w < 0.0:
		bend = -bend
	var angle := bend.get_angle()
	if angle > 1.75:
		bend = Quaternion.IDENTITY.slerp(bend, 1.75 / angle)
	# and it turns only as fast as a wrist can
	var far := _wrist[s].angle_to(bend)
	_wrist[s] = _wrist[s].slerp(bend, minf(1.0, 8.0 * delta / maxf(far, 0.001))).normalized()
	_place(hd, _turn[fa] * _wrist[s])
	var hinge := FINGERS[s].cross(PALM[s]).normalized()
	_place(fg, _turn[hd] * Quaternion(hinge, curl + 0.05 * sin(_clock * 1.7 + x * 2.0)))


## Two bones to a point, the middle joint pushed towards `pole`.
func _limb(a: int, b: int, c: int, target: Vector3, pole: Vector3) -> void:
	var l1 := _at[a].distance_to(_at[b])
	var l2 := _at[b].distance_to(_at[c])
	var from := _pos[a]
	var to := target - from
	var d := clampf(to.length(), absf(l1 - l2) + 0.08, (l1 + l2) * 0.992)
	var dir := to.normalized()
	var side := pole - dir * pole.dot(dir)
	side = side.normalized() if side.length_squared() > 1e-6 else dir.cross(Vector3.RIGHT).normalized()
	var along := (d * d + l1 * l1 - l2 * l2) / (2.0 * d)
	var mid := from + dir * along + side * sqrt(maxf(l1 * l1 - along * along, 0.0))
	var end := from + dir * d
	var r_dir := (_at[c] - _at[a]).normalized()
	var r_out := _at[b] - _at[a]
	var r_bend := r_dir.cross((r_out - r_dir * r_out.dot(r_dir)).normalized())
	var bend := dir.cross(side)
	_turn[a] = (_frame(mid - from, bend) * _frame(_at[b] - _at[a], r_bend).transposed()).get_rotation_quaternion()
	_pos[b] = mid
	_turn[b] = (_frame(end - mid, bend) * _frame(_at[c] - _at[b], r_bend).transposed()).get_rotation_quaternion()
	_pos[c] = end


func _write() -> void:
	var back := _half.inverse()
	for i in _turn.size():
		var p := _parent[i]
		var turn := back * _turn[i] * _half
		if p < 0:
			skeleton.set_bone_pose_position(i, back * (_pos[i] + Vector3(0.0, 0.0, BACK)))
			skeleton.set_bone_pose_rotation(i, turn.normalized())
		else:
			skeleton.set_bone_pose_rotation(i, ((back * _turn[p] * _half).inverse() * turn).normalized())


# ------------------------------------------------------------ what hangs on it

func _make_shadow(layer: int) -> void:
	_blob_mat = ShaderMaterial.new()
	_blob_mat.shader = SHADOW
	_blob_mat.render_priority = -1
	var quad := QuadMesh.new()
	quad.size = Vector2(2.6, 2.6)
	quad.orientation = PlaneMesh.FACE_Y
	_blob = MeshInstance3D.new()
	_blob.mesh = quad
	_blob.material_override = _blob_mat
	_blob.layers = layer
	_blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_blob_mat.set_shader_parameter("width", 2.6)
	add_child(_blob)


## Threads of slime. The first four run between the upper jaw and the halves below and tear when the mouth opens too far;
## the others hang, grow longer, and let go of a drop.
func _make_threads(layer: int) -> void:
	var top: Array[Vector3] = [Vector3(0.153, 1.690, -0.705), Vector3(0.060, 1.700, -0.690), Vector3(0.175, 1.700, -0.640), Vector3(0.020, 1.705, -0.630)]
	var low: Array[Vector3] = [Vector3(0.175, 1.440, -0.780), Vector3(0.000, 1.450, -0.780), Vector3(0.190, 1.520, -0.660), Vector3(-0.010, 1.530, -0.650)]
	var free: Array = [["jawR", Vector3(0.183, 1.405, -0.770)], ["jawL", Vector3(-0.015, 1.412, -0.786)], ["head", Vector3(0.110, 1.690, -0.715)], ["jawL", Vector3(0.010, 1.490, -0.700)]]
	for i in THREADS:
		if i < 4:
			_threads.append({"a": "head", "pa": top[i], "b": "jawR" if i % 2 == 0 else "jawL", "pb": low[i], "whole": _rng.randf_range(0.0, 1.0), "torn": 0.0, "limit": _rng.randf_range(0.24, 0.36)})
		else:
			_threads.append({"a": free[i - 4][0], "pa": free[i - 4][1], "long": _rng.randf_range(0.02, 0.12), "most": _rng.randf_range(0.10, 0.24), "pace": _rng.randf_range(0.010, 0.028), "end": Spring3.new(Vector3.ZERO, 1.3, 0.12), "new": true})
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const ROUND := 5
	const LONG := 14
	for i in THREADS:
		for k in LONG + 1:
			for r in ROUND:
				var a := TAU * r / ROUND
				st.set_normal(Vector3(cos(a), 0.0, sin(a)))
				st.set_uv(Vector2(i, float(k) / LONG))
				st.add_vertex(Vector3.ZERO)
	for i in THREADS:
		for k in LONG:
			for r in ROUND:
				var o := i * (LONG + 1) * ROUND
				var p := o + k * ROUND + r
				var q := o + k * ROUND + (r + 1) % ROUND
				for v: int in [p, q, q + ROUND, p, q + ROUND, p + ROUND]:
					st.add_index(v)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	_spit = ShaderMaterial.new()
	_spit.shader = SPIT
	mi.material_override = _spit
	mi.layers = layer
	mi.custom_aabb = AABB(Vector3(-1.5, 0.0, -1.8), Vector3(3.0, 2.4, 3.0))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _on(bone: String, at: Vector3) -> Vector3:
	var i: int = _bone[bone]
	return _pos[i] + _turn[i] * (at - _at[i])


func _dress(h: Node3D, delta: float) -> void:
	var inv := h.global_transform.affine_inverse()
	var from := PackedVector4Array()
	var to := PackedVector4Array()
	for t in _threads:
		var a := _on(t.a, t.pa)
		if t.has("b"):
			var b := _on(t.b, t.pb)
			var far: float = a.distance_to(b)
			if t.torn <= 0.0 and far > t.limit:
				t.torn = _rng.randf_range(2.5, 7.0)
				dripped.emit(h.global_transform * b)
			t.torn = maxf(t.torn - delta, 0.0)
			t.whole = lerpf(t.whole, 0.0 if t.torn > 0.0 else 1.0, 1.0 - exp(-delta * (16.0 if t.torn > 0.0 else 1.2)))
			from.append(Vector4(a.x, a.y, a.z, 0.0011 * t.whole * sqrt(0.16 / maxf(far, 0.05))))
			to.append(Vector4(b.x, b.y, b.z, 0.10 * maxf(0.24 - far, 0.0)))
		else:
			var hang: Spring3 = t.end
			var goal: Vector3 = h.global_transform * a + Vector3.DOWN * float(t.long)
			if t.new:
				t.new = false
				hang.x = goal
				hang.v = _chest_v
			hang.f = 0.5 / sqrt(maxf(t.long, 0.02))
			hang.to(goal, delta)
			t.long += t.pace * delta * (1.0 + 3.0 * smoothstep(0.6, 1.0, t.long / t.most))
			var away: Vector3 = (hang.x - h.global_transform * a).limit_length(float(t.long) * 1.25)      # it does not stretch like rubber
			hang.x = h.global_transform * a + away
			var e := inv * hang.x
			if t.long > t.most:
				dripped.emit(hang.x)
				t.long = _rng.randf_range(0.015, 0.05)
				t.most = _rng.randf_range(0.10, 0.26)
				t.new = true
			from.append(Vector4(a.x, a.y, a.z, 0.0013))
			to.append(Vector4(e.x, e.y, e.z, -(0.0022 + 0.012 * t.long)))      # below nought: a drop hangs at the end
	_spit.set_shader_parameter("from", from)
	_spit.set_shader_parameter("to", to)
	_skin.set_shader_parameter("breath", 0.5 + 0.5 * sin(_clock * (1.5 if _walk < 0.5 else 3.0)))
	_skin.set_shader_parameter("flesh", _half.inverse() * _s_flesh.x.limit_length(0.05))
	var fl := inv * _limbs[LEFT_FOOT].at
	var fr := inv * _limbs[RIGHT_FOOT].at
	_blob.position.y = 0.018 + minf(fl.y, fr.y)
	_blob_mat.set_shader_parameter("foot_l", Vector2(fl.x, fl.z))
	_blob_mat.set_shader_parameter("foot_r", Vector2(fr.x, fr.z))
	_blob_mat.set_shader_parameter("press", Vector2(1.0 if _limbs[LEFT_FOOT].down else 0.3, 1.0 if _limbs[RIGHT_FOOT].down else 0.3))
	_blob_mat.set_shader_parameter("body", Vector3(_pos[0].x, -0.15, 0.95))
	_blob_mat.set_shader_parameter("strength", 0.7)
