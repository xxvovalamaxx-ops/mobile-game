class_name FreeHand
extends HeldTorch
## The free hand, when it holds real things. What goes into the pack is seen to go (`stow`), what is
## thrown leaves from the fingers (`fling`), and what is carried is a body of its own that the hand is
## kept on (`hold`).

const LET_GO := 0.15            # s into a throw: the fingers open

var aside := 0.0                # 0..1: both arms are round something, the torch sticks out past it
var palm := Vector3.ZERO        # where the middle of a held thing is, seen from the camera

var _thing: Node3D              # in the fingers, on its way to the pack or out of the hand
var _thing_from := Transform3D.IDENTITY     # where it lay
var _girth := 0.07              # how thick what it closes on is
var _on := 0.0                  # 0..1: how much of the hand is on what is carried
var _want_on := false
var _on_at := Transform3D.IDENTITY
var _on_flat := 0.0


func reach(at: Vector3) -> void:
	_drop_thing()
	super(at)


## The same, and it comes back with the thing in it. `thing` is a copy to look at,
## `from` where the real one lay in the world.
func stow(thing: Node3D, from: Transform3D, girth: float) -> void:
	reach(left.get_parent_node_3d().to_local(from.origin))
	_take_thing(thing, girth)
	_thing_from = from


## `thing` is what the hand throws; it is let go at LET_GO. Nothing: an empty swing.
func fling(thing: Node3D = null, girth: float = 0.07) -> void:
	_drop_thing()
	super()
	if thing != null:
		_take_thing(thing, girth)
		_thing_from = Transform3D(Basis.IDENTITY, Vector3.INF)


## Kept on a thing that is carried. `at` is its middle seen from the camera, `half`
## how far it is from there to the side the hand is on. Say it every frame.
func hold(at: Vector3, half: float, both: bool) -> void:
	_want_on = true
	_girth = half * 2.0
	_on_flat = 0.35 if both else 0.0
	# Thumb up, palm against its left side, the arm coming in from below.
	var b := Basis.from_euler(Vector3(0.42, -0.20, 0.0)) * Basis(Vector3.UP, Vector3.LEFT, Vector3.BACK)
	_on_at = Transform3D(b, at - b * _seat(half))


## From the wrist to the middle of what lies in the palm.
static func _seat(half: float) -> Vector3:
	return Vector3(0.004, -0.020 - half, -0.074)


func _take_thing(thing: Node3D, girth: float) -> void:
	_thing = thing
	_girth = girth
	left.add_child(thing)
	thing.top_level = true
	thing.visible = false


func _drop_thing() -> void:
	if _thing != null and is_instance_valid(_thing):
		_thing.queue_free()
	_thing = null


func move(delta: float, speed: float, phase: float, side: float, crouched: float, pushing: bool, fear: float, sway: float) -> void:
	super(delta, speed, phase, side, crouched, pushing, fear, sway)
	if aside <= 0.0:
		return
	# Out past what both arms are round. It turns about the wrist, not about the lens.
	var about := Vector3(0.075, -0.015, 0.165)
	var was := Basis.from_euler(turn)
	turn += Vector3(0.03, -0.38, -0.10) * aside
	shift += Vector3(0.075, -0.030, 0.050) * aside + was * about - Basis.from_euler(turn) * about


## As in HeldTorch, but it goes to where the thing really is, closes only as far as that lets it, and
## stays on what is carried.
func _free_hand(delta: float) -> float:
	const AWAY := Vector3(-0.20, -0.40, -0.12)
	_on = move_toward(_on, 1.0 if _want_on else 0.0, delta * 5.0)
	_want_on = false
	var at := AWAY
	var way := Vector3(0.5, -0.15, 0.0)
	var busy := 0.0
	var grab := 0.25
	var flat := 0.0
	var open := 0.0
	if _task != &"":
		_task_time += delta
		var t := _task_time / (0.62 if _task == &"pick" else 0.52)
		if t >= 1.0:
			_task = &""
			_drop_thing()
		elif _task == &"pick":
			# Out quickly, closed at the far point, back slower with it.
			busy = smoothstep(0.0, 0.32, t) * smoothstep(1.0, 0.48, t)
			# Towards it, as far as an arm goes; the rest of the way it comes to the hand.
			var ahead := _task_at / maxf(-_task_at.z, 0.3) * 0.46
			var goal := Vector3(clampf(ahead.x - 0.07, -0.22, 0.07), clampf(ahead.y - 0.07, -0.26, -0.13), -0.46)
			at = AWAY.lerp(goal, busy)
			way = Vector3(0.5, -0.15, 0.0).lerp(Vector3(0.36, -0.16, -0.45), busy)
			grab = lerpf(0.05, _closed(), smoothstep(0.24, 0.42, t))
		else:
			busy = smoothstep(0.0, 0.12, t) * smoothstep(1.0, 0.62, t)
			var swing := smoothstep(0.10, 0.42, t)
			at = AWAY.lerp(Vector3(-0.22, -0.10, -0.26).lerp(Vector3(-0.07, -0.205, -0.42), swing), busy)
			way = Vector3(1.30, -0.1, 0.2).lerp(Vector3(0.38, -0.22, -0.25), swing)
			grab = _closed() * (1.0 - smoothstep(0.24, 0.36, t))
			open = smoothstep(0.24, 0.40, t)
	if _push > 0.01 and _push > busy:
		var lean := sin(_clock * 9.0) * 0.0015
		at = AWAY.lerp(Vector3(-0.125, -0.205, -0.385 + lean), _push)
		way = Vector3(0.5, -0.15, 0.0).lerp(Vector3(0.95, -0.28, -0.12), _push)
		flat = _push
		grab = 0.0
	var pose := Transform3D(Basis.from_euler(way), at)
	if _on > 0.0 and _task != &"throw":
		var k := smoothstep(0.0, 1.0, _on) * (1.0 - busy)
		pose = Transform3D(pose.basis.slerp(_on_at.basis.orthonormalized(), k), at.lerp(_on_at.origin, k))
		grab = lerpf(grab, _closed() * (1.0 - _on_flat), k)
		flat = maxf(flat, _on_flat * k)
	left.visible = busy > 0.01 or _push > 0.01 or _on > 0.01
	palm = pose * _seat(_girth * 0.5)
	if _thing != null:
		_move_thing(pose)
	if left.visible:
		left.transform = pose
		_shape(&"grab", grab)
		_shape(&"push", flat)
		_shape(&"fling", open)
	return busy


## Fingers close as far as what they close on lets them.
func _closed() -> float:
	return clampf(1.12 - _girth * 7.5, 0.3, 1.0)


## A copy of the thing itself: from where it lay into the fingers, and then with
## them. In a throw it is there from the start and gone when it is let go.
func _move_thing(pose: Transform3D) -> void:
	var eye := left.get_parent_node_3d().global_transform
	var held := eye * Transform3D(pose.basis * Basis(Vector3.BACK, -PI * 0.5), palm)
	_thing.visible = true
	if _task == &"throw":
		_thing.global_transform = held
		if _task_time >= LET_GO:
			_drop_thing()
		return
	var k := smoothstep(0.12, 0.40, _task_time / 0.62)
	var from := _thing_from
	_thing.global_transform = Transform3D(from.basis.orthonormalized().slerp(held.basis.orthonormalized(), k), from.origin.lerp(held.origin, k))
