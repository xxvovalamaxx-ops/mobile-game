class_name HeldTorch
extends Node3D
## The black torch and the bare hand round it (tools/models/build_hand_torch.py).
## The origin is the middle of the lens and the beam leaves along -Z.
##
## Nothing here casts a shadow: the lamp sits in the lens, and a hand-shaped
## hole in the beam would give it away.
##
## `move` works out how the hands carry themselves: the player moves the whole
## rig by `shift` and `turn`, so lens, beam and light stay one thing, and the
## fingers follow through blend shapes made from the same skeleton as the grip.
##
## The free hand holds real things. What goes into the pack is seen to go (`stow`),
## what is thrown leaves from the fingers (`fling`), and what is carried is a body
## of its own that the hand is kept on (`hold`).

const DIR := "res://assets/models/own/hand_torch/"
const MODEL := preload(DIR + "hand_torch.glb")
const SKIN := preload("res://src/shaders/skin.gdshader")
const METAL := preload("res://src/shaders/held_metal.gdshader")
const LAYER := 1 << 11          # only what is held: `_fill` lights this and nothing else
const WARM := Color(1.0, 0.95, 0.85)
const LET_GO := 0.15            # s into a throw: the fingers open

var lit := false:
	set(on):
		lit = on
		lens.emission_enabled = on
		glare.visible = on
		_fill.visible = on
var lens := StandardMaterial3D.new()
var glare := MeshInstance3D.new()
var hand: MeshInstance3D
var left := Node3D.new()        # the free hand; the player hangs it on the camera
var shift := Vector3.ZERO       # metres, from where the torch is held at rest
var turn := Vector3.ZERO        # radians: down/up, left/right, roll

var _left_hand: MeshInstance3D
var _shapes := {}               # blend shape name -> [mesh, index]
var _clock := 0.0
var _run := 0.0
var _going := 0.0
var _low := 0.0
var _push := 0.0
var _press := 0.0
var _regrip := 0.0
var _task := &""                # what the free hand is busy with: pick, throw
var _task_time := 0.0
var _task_at := Vector3.ZERO
var aside := 0.0                # 0..1: both arms are round something, the torch sticks out past it
var palm := Vector3.ZERO        # where the middle of a held thing is, seen from the camera

var _thing: Node3D              # in the fingers, on its way to the pack or out of the hand
var _thing_from := Transform3D.IDENTITY     # where it lay
var _girth := 0.07              # how thick what it closes on is
var _on := 0.0                  # 0..1: how much of the hand is on what is carried
var _want_on := false
var _on_at := Transform3D.IDENTITY
var _on_flat := 0.0

var _fill := OmniLight3D.new()


## `flare` is the first stretch of the beam, drawn thicker so you see where it starts.
func build(flare: Mesh) -> void:
	var held := MODEL.instantiate() as Node3D
	add_child(held)
	lens.albedo_texture = load(DIR + "torch_albedo.png")
	lens.roughness = 0.2
	lens.metallic = 0.85
	lens.emission = WARM
	lens.emission_energy_multiplier = 6.0
	for mi: MeshInstance3D in held.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# The version with a quarter of the triangles strays by half a millimetre (tools/stray).
		mi.lod_bias = 0.18 if Edition.light() else 128.0
		mi.layers = Building.MOVING_LAYER | LAYER
		match String(mi.name):
			"Hand":
				hand = mi
				mi.material_override = skin(1.0)
			"Left":
				_left_hand = mi
				mi.material_override = skin(0.0)
				mi.layers = LAYER       # not in the beam: held up to the lens it would burn white
				left.visible = false
			"Torch":
				mi.material_override = metal(1.0)
			"Lens":
				mi.material_override = lens
			"Glass":
				mi.material_override = _glass()
	for mi: MeshInstance3D in [hand, _left_hand]:
		for i in mi.mesh.get_blend_shape_count():
			_shapes[mi.mesh.get_blend_shape_name(i)] = [mi, i]
	_left_hand.reparent(left, false)
	_add_glare(flare)
	# What the lit room gives back to the hand. The real bounce lamp sits out at
	# the wall, too far to pick knuckles and knurling out of the dark.
	_fill.position = Vector3(-0.28, 0.42, -0.16)
	_fill.omni_range = 1.5
	_fill.omni_attenuation = 1.0
	_fill.light_energy = 0.13       # it sits behind the lamp: in shadow, seen by what the room gives back
	_fill.light_color = Color(0.93, 0.95, 0.96)
	_fill.light_cull_mask = LAYER
	_fill.shadow_enabled = false
	add_child(_fill)
	lit = false


## Thumb down on the switch.
func click() -> void:
	_press = 1.0


## The free hand goes out for something. `at` is where it lies, seen from the camera.
func reach(at: Vector3) -> void:
	_drop_thing()
	_start(&"pick", at)


## The same, and it comes back with the thing in it. `thing` is a copy to look at,
## `from` where the real one lay in the world.
func stow(thing: Node3D, from: Transform3D, girth: float) -> void:
	reach(left.get_parent_node_3d().to_local(from.origin))
	_take_thing(thing, girth)
	_thing_from = from


## `thing` is what the hand throws; it is let go at LET_GO. Nothing: an empty swing.
func fling(thing: Node3D = null, girth: float = 0.07) -> void:
	_drop_thing()
	_start(&"throw", Vector3.ZERO)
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


func _start(task: StringName, at: Vector3) -> void:
	_task = task
	_task_time = 0.0
	_task_at = at


## One frame of carrying. `phase` runs 0..1 through a step, `side` is the foot it lands on,
## `sway` is 1 with camera motion on and small with it off.
func move(delta: float, speed: float, phase: float, side: float, crouched: float, pushing: bool, fear: float, sway: float) -> void:
	delta = minf(delta, 0.05)
	_clock += delta
	var soft := 1.0 - exp(-delta * 7.0)
	_going = lerpf(_going, clampf(speed / 2.4, 0.0, 1.0), soft)
	_run = lerpf(_run, smoothstep(2.7, 3.7, speed), soft)
	_low = lerpf(_low, crouched, soft)
	_push = lerpf(_push, 1.0 if pushing else 0.0, 1.0 - exp(-delta * 11.0))
	_press = move_toward(_press, 0.0, delta * 5.0)
	# Every so often the fingers settle on the grip again.
	var again := fmod(_clock, 11.3)
	_regrip = sin(PI * again / 0.7) if again < 0.7 and _going < 0.3 else 0.0

	# A hand on the end of an arm is never still; walking swings it, running throws it.
	var tremor := Vector3(sin(_clock * 1.13) + 0.5 * sin(_clock * 2.71 + 1.0), sin(_clock * 0.87 + 2.0) + 0.5 * sin(_clock * 2.23), 0.0)
	var step := sin(PI * phase) * side
	var fall := -cos(TAU * (phase - 0.18))
	var busy := _free_hand(delta)
	shift = Vector3(tremor.x * 0.0008, tremor.y * 0.0009, 0.0) * (1.0 + fear)
	shift += Vector3(-step * lerpf(0.0055, 0.015, _run), -fall * lerpf(0.0035, 0.011, _run), step * _run * 0.012) * _going * sway
	shift += Vector3(-0.012, 0.002, 0.026) * _run + Vector3(-0.006, 0.010, 0.018) * _low * (1.0 - _run)
	shift += Vector3(0.026, -0.020, 0.030) * _push + Vector3(0.016, -0.012, 0.022) * busy
	shift += Vector3(0.075, -0.030, 0.050) * aside
	turn = Vector3(tremor.y * 0.0016, tremor.x * 0.0018, tremor.x * 0.002) * (1.0 + fear)
	turn += Vector3(fall * lerpf(0.004, 0.026, _run), step * lerpf(0.005, 0.022, _run), -step * lerpf(0.010, 0.035, _run)) * _going * sway
	turn += Vector3(-0.055, 0.045, 0.02) * _run + Vector3(0.02, 0.0, 0.035) * _low
	turn += Vector3(-0.015, -0.055, -0.05) * _push + Vector3(-0.02, 0.03, -0.03) * busy
	turn += Vector3(0.03, -0.38, -0.10) * aside
	# It turns about the wrist, not about the lens.
	var about := Vector3(0.075, -0.015, 0.165)
	shift += about - Basis.from_euler(turn) * about

	var tight := clampf(_run * 0.75 + _low * 0.25 + fear * 0.5 + _regrip * 0.8, 0.0, 1.0)
	_shape(&"squeeze", tight)
	_shape(&"loose", (0.22 + 0.16 * sin(_clock * 0.61)) * (1.0 - tight) * (1.0 - _press))
	_shape(&"press", sin(PI * clampf(_press, 0.0, 1.0)))


## Where the other hand is. It comes from below, does its one thing, and is gone. Returns how busy it is, 0..1.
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


func _shape(key: StringName, amount: float) -> void:
	if _shapes.has(key):
		(_shapes[key][0] as MeshInstance3D).set_blend_shape_value(_shapes[key][1], amount)


## Skin and metal with their own maps. `shade` is how much of the grip's baked shade to keep.
static func skin(shade: float) -> ShaderMaterial:
	return _surface(SKIN, "skin", shade)


static func metal(shade: float) -> ShaderMaterial:
	return _surface(METAL, "torch", shade)


static func _surface(shader: Shader, maps: String, shade: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter(&"albedo_tex", load(DIR + maps + "_albedo.png"))
	m.set_shader_parameter(&"normal_tex", load(DIR + maps + "_normal.png"))
	m.set_shader_parameter(&"orm_tex", load(DIR + maps + "_orm.png"))
	m.set_shader_parameter(&"shade_amount", shade)
	return m


## The pane in front of the bowl: clear in the middle, dirt packed round the rim.
func _glass() -> StandardMaterial3D:
	var dirt := Gradient.new()
	dirt.colors = PackedColorArray([Color(0.42, 0.40, 0.34, 0.10), Color(0.36, 0.33, 0.27, 0.16), Color(0.20, 0.17, 0.12, 0.62)])
	dirt.offsets = PackedFloat32Array([0.0, 0.74, 0.96])
	var page := GradientTexture2D.new()
	page.gradient = dirt
	page.fill = GradientTexture2D.FILL_RADIAL
	page.fill_from = Vector2(0.5, 0.5)
	page.fill_to = Vector2(1.0, 0.5)
	page.width = 64
	page.height = 64
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = page
	m.roughness = 0.08
	m.metallic_specular = 0.6
	return m


## The lens itself faces away from the player, so its glow is shown by the damp
## air in front of it: a soft disc that peeks out round the rim, and the flare.
func _add_glare(flare: Mesh) -> void:
	var fade := Gradient.new()
	fade.colors = PackedColorArray([WARM, Color(0.30, 0.28, 0.24), Color(0.05, 0.047, 0.04), Color.BLACK])
	fade.offsets = PackedFloat32Array([0.0, 0.34, 0.62, 1.0])
	var disc := GradientTexture2D.new()
	disc.gradient = fade
	disc.fill = GradientTexture2D.FILL_RADIAL
	disc.fill_from = Vector2(0.5, 0.5)
	disc.fill_to = Vector2(1.0, 0.5)
	disc.width = 64
	disc.height = 64
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_texture = disc
	mat.albedo_color = Color(0.55, 0.55, 0.55)
	var quad := QuadMesh.new()
	quad.size = Vector2(0.17, 0.17)
	glare.mesh = quad
	glare.material_override = mat
	glare.position.z = -0.012
	glare.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(glare)
	var cone := MeshInstance3D.new()
	cone.mesh = flare
	var thick := Mats.get_mat(&"beam").duplicate() as ShaderMaterial
	thick.set_shader_parameter(&"strength", 0.13)
	cone.material_override = thick
	cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glare.add_child(cone)
