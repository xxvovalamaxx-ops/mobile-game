class_name Player
extends CharacterBody3D
## First-person body: walking, crouching, flashlight, the thumb-drag hand,
## looting, throwing, and the "hold still" breath sensing.
##
## Touch input arrives from the HUD (move_input, look, touch_begin/drag/end, tap).
## On desktop the same actions are driven by keyboard and mouse for testing.

const AIM_DOWN := -0.13
const HAND_REST := Vector3(0.144, -0.157, -0.365)     # the lens, seen from the eye; LENS in build_hand_torch.py
const MASK := 1 | (1 << 6) | (1 << 7)                   # world, body-only blockers, big loose props
const INTERACT_MASK := 1 | (1 << 3) | (1 << 4)          # world, draggables, pickups
const REACH := 2.4
const EYE_STAND := 1.62
const EYE_CROUCH := 0.95
const HEIGHT_STAND := 1.75
const HEIGHT_CROUCH := 1.1
const FLINCH_THRESHOLD := 0.55                          # rad/s of phone rotation

# The torch by day and by night (src/world/night.gd). At night it is an old bulb as a phone that sets its white by it would
# show it, and the camera opens up when it looks into depth.
var torch: float = Night.pick(11.5, 17.0)       # at full strength, a few metres off
var spill: float = Night.pick(1.0, 0.60)        # what leaves its glass sideways
var bulb: Color = Night.pick(Color(1.0, 0.97, 0.9), Color(1.0, 0.955, 0.905))
var wide_open: float = Night.pick(1.0, 1.3)

var move_input := Vector2.ZERO      # x strafe, y forward, length 0..1
var crouching := false
var flashlight_on := false
var torch_gone := false               # taken from you (the extra `lodger`)
var input_locked := true
var inventory: Array[StringName] = []
var has_pack := true
var grabbed: Draggable
var focus: Node3D                   # the Draggable or Pickup under the reticle
var focus_point := Vector3.ZERO
var cam: Camera3D

var _head: Node3D
var _rig: Node3D
var _rig_basis := Basis.IDENTITY
var _light: SpotLight3D
var _spill: SpotLight3D
var _bounce: OmniLight3D
var _beam: MeshInstance3D
var _held: HeldTorch
var _col: CollisionShape3D
var _capsule: CapsuleShape3D
var _pitch := 0.0
var _eye := EYE_STAND
var _step_dist := 0.0
var _focus_timer := 0.0
var _breath_cd := 0.0
var _looked_at := -10.0            # when the view was last swiped
var _motion := 0.0
var _mouse_travel := 0.0
var _mouse_grab := false
var _mouse_tap := false
var _shake := 0.0
var _feet: Area3D
var _want_velocity := Vector3.ZERO
var _sway := CameraMotion.new()
var _stride := 0.7                   # metres this step will take
var _last_yaw := 0.0
var _last_speed := 0.0
var _fall := 0.0                     # how fast it was dropping while off the floor
var _shake_clock := 0.0


func _ready() -> void:
	collision_layer = 1 << 1
	collision_mask = MASK
	floor_max_angle = deg_to_rad(50.0)
	floor_snap_length = 0.4
	_capsule = CapsuleShape3D.new()
	_capsule.radius = 0.3
	_capsule.height = HEIGHT_STAND
	_col = CollisionShape3D.new()
	_col.shape = _capsule
	_col.position.y = HEIGHT_STAND * 0.5
	add_child(_col)

	# Feet: small loose things are kicked, not walked into.
	_feet = Area3D.new()
	_feet.collision_layer = 0
	_feet.collision_mask = Loose.SMALL
	var feet_shape := CollisionShape3D.new()
	var feet_cyl := CylinderShape3D.new()
	feet_cyl.radius = 0.33
	feet_cyl.height = 0.5
	feet_shape.shape = feet_cyl
	feet_shape.position.y = 0.25
	_feet.add_child(feet_shape)
	add_child(_feet)

	_head = Node3D.new()
	_head.position.y = EYE_STAND
	add_child(_head)
	cam = Camera3D.new()
	cam.fov = 62.0
	cam.near = 0.05
	cam.far = 90.0
	_head.add_child(cam)
	cam.make_current()

	# Flashlight rig trails the camera slightly so the beam has weight.
	# Its origin is the middle of the lens, which is where the model's is too
	# (tools/models/build_hand_torch.py poses the hand for exactly this spot).
	_rig = Node3D.new()
	_rig.position = HAND_REST
	cam.add_child(_rig)
	_held = Extras.kind(HeldTorch).new()
	_held.build(_beam_mesh(0.023, 0.15, 0.62))
	_rig.add_child(_held)
	cam.add_child(_held.left)

	# A hot centre with a wide, soft falloff, so the edges of the frame are dim
	# rather than black.
	_light = SpotLight3D.new()
	_light.position.z = -0.012
	_light.spot_range = 19.0
	_light.rotation.x = AIM_DOWN     # nobody holds a torch dead level: it falls on the floor ahead
	_light.spot_angle = Night.pick(36.0, 41.0)
	_light.spot_angle_attenuation = 0.9
	_light.spot_attenuation = 0.85
	_light.light_energy = torch
	_light.light_color = bulb
	_light.shadow_enabled = true
	_light.shadow_bias = 0.06
	_light.shadow_blur = 1.2
	_light.light_projector = load(Night.pick("res://assets/textures/cookie/torch_cookie.png", "res://assets/textures/cookie/torch_cookie_night.png"))
	_rig.add_child(_light)
	_spill = SpotLight3D.new()
	_spill.position.z = -0.012
	_spill.spot_range = 9.0
	_spill.rotation = Vector3(AIM_DOWN, 0.13, 0.0)     # the hand is on the right: turned in, both walls get their share
	_spill.spot_angle = Night.pick(78.0, 80.0)
	_spill.spot_angle_attenuation = 1.3
	_spill.spot_attenuation = 1.3
	_spill.light_energy = spill
	_spill.light_color = bulb
	_spill.shadow_enabled = false
	_rig.add_child(_spill)
	for lamp: Light3D in [_light, _spill]:      # what is held has a lamp of its own
		lamp.light_cull_mask &= ~HeldTorch.LAYER
	# Light the walls throw back: a soft lamp that sits wherever the beam lands,
	# so the torch fills a room the way a real one does.
	_bounce = OmniLight3D.new()
	_bounce.top_level = true
	_bounce.omni_range = Night.pick(6.0, 9.0)
	_bounce.omni_attenuation = 1.1
	_bounce.light_specular = 0.0
	_bounce.light_color = Night.pick(Color(0.97, 0.98, 0.9), Color(0.96, 0.92, 0.84))      # it has been on wet plaster since
	_bounce.shadow_enabled = false
	add_child(_bounce)
	# The beam itself, hanging in the damp air.
	_beam = MeshInstance3D.new()
	_beam.mesh = _beam_mesh(0.023, 1.05, 5.6)
	_beam.material_override = Mats.get_mat(&"beam")
	_beam.position.z = -0.002
	_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_beam.rotation.x = AIM_DOWN
	_rig.add_child(_beam)
	# Eyes used to the dark: just enough to make out what is within arm's reach
	# when the torch is off.
	var near := OmniLight3D.new()
	near.omni_range = 4.5
	near.omni_attenuation = 1.7
	near.light_energy = 0.0 if Heavens.on else (0.2 if Night.is_day() else 0.022)      # under the real sky the eye itself gets used to the dark (eye.gd)
	near.light_color = Color(0.605, 0.635, 0.615)       # as bright as it was, not blue: it turned grey paint and plaster teal at arm's length
	near.light_specular = 0.0
	near.shadow_enabled = false
	cam.add_child(near)
	_set_flashlight(not Night.is_day(), true)      # nobody walks up to that door in the dark without it

	# Dust in the beam: only visible where the light hits it.
	if Game.building != null:
		var motes := Game.building.dust_emitter(70, Vector3(3.0, 1.4, 3.0), 8.0)
		motes.one_shot = false
		motes.gravity = Vector3(0, -0.015, 0)
		motes.preprocess = 6.0
		motes.position = Vector3(0, 1.3, -2.2)
		add_child(motes)
		motes.emitting = true


func head_position() -> Vector3:
	return cam.global_position if cam != null else global_position + Vector3.UP * EYE_STAND


func place(pos: Vector3, yaw: float) -> void:
	global_position = pos
	rotation = Vector3(0, yaw, 0)
	velocity = Vector3.ZERO
	_pitch = 0.0
	_head.rotation.x = 0.0
	_rig_basis = cam.global_basis
	release_grab()


# ------------------------------------------------------------ look / move

func look(delta_px: Vector2, gain: float = 1.0) -> void:
	if input_locked:
		return
	_looked_at = Game.now()
	var k := 0.0042 * Game.look_sensitivity * gain
	rotation.y -= delta_px.x * k
	_pitch = clampf(_pitch - delta_px.y * k, -1.45, 1.45)
	_head.rotation.x = _pitch


func toggle_flashlight() -> void:
	if input_locked or torch_gone:
		return
	_set_flashlight(not flashlight_on, false)


func _set_flashlight(on: bool, silent: bool) -> void:
	if torch_gone:
		on = false
	flashlight_on = on
	_light.visible = on
	_spill.visible = on
	_beam.visible = on
	_bounce.visible = on and TorchAir.now == null
	_held.lit = on
	if not silent:
		_held.click()
		Sfx.play(&"flashlight_click", -6.0, 1.0 if on else 0.9)
		NoiseBus.emit_noise(head_position(), 6.0, &"click", self, true)


## Somebody else has it now (the extra `lodger`).
func lose_torch() -> void:
	_set_flashlight(false, true)
	torch_gone = true
	_held.visible = false


func get_torch() -> void:
	torch_gone = false
	_held.visible = true
	_held.click()
	Sfx.play(&"pickup", -6.0, Sfx.rpitch())
	Game.vibrate(20, 0.4)


## Where the torch is and where it points, for whoever can see light. Nothing while it is off.
func torch_ray() -> Array[Vector3]:
	var ray: Array[Vector3] = []
	if flashlight_on:
		ray.assign([_light.global_position, -_light.global_basis.z])
	return ray


## An open cone along -Z: narrow at the lens, `far` wide at `length` metres.
func _beam_mesh(near: float, far: float, length: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SIDES := 28
	const RINGS := 6
	var tilt := (far - near) / length
	for r in RINGS + 1:
		var v := float(r) / RINGS
		for i in SIDES + 1:
			var a := TAU * float(i) / SIDES
			var out := Vector3(cos(a), sin(a), 0.0)
			st.set_uv(Vector2(float(i) / SIDES, v))
			st.set_normal((out + Vector3(0, 0, tilt)).normalized())
			st.add_vertex(out * lerpf(near, far, v) + Vector3(0, 0, -length * v))
	for r in RINGS:
		for i in SIDES:
			var k := r * (SIDES + 1) + i
			for j: int in [k, k + 1, k + SIDES + 1, k + 1, k + SIDES + 2, k + SIDES + 1]:
				st.add_index(j)
	return st.commit()


## Find where the beam lands and glow back from there. Near walls return more.
func _update_bounce(delta: float) -> void:
	if not flashlight_on:
		return
	var from := _light.global_position
	var aim := _light.global_basis
	var space := get_world_3d().direct_space_state
	var at := from - aim.z * 6.0
	var energy: float = Night.pick(0.5, 0.28)
	# The eye stops down for a wall in its face: the spot stays readable, never burnt white. It looks at the
	# middle of the beam and four places round it, so a door frame beside a dark doorway counts too.
	var least := wide_open
	var mean := 0.0
	for side: Vector2 in [Vector2.ZERO, Vector2(0.24, 0.0), Vector2(-0.24, 0.0), Vector2(0.0, 0.2), Vector2(0.0, -0.2)]:
		var way := (aim.x * side.x + aim.y * side.y - aim.z).normalized()
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way * 12.0, 1))
		var most := wide_open      # nothing near to dazzle it: it opens up, as a camera does
		if not hit.is_empty():
			var far := from.distance_to(hit.position)
			# How much light should land there, against how much would.
			most = clampf(lerpf(Night.pick(2.0, 1.7), Night.pick(5.6, 4.0), smoothstep(0.6, 6.0, far)) * pow(far, _light.spot_attenuation) / torch, 0.05, wide_open)
			if side == Vector2.ZERO:
				var off := minf(0.7, far * 0.4)
				at = (hit.position as Vector3) + (hit.normal as Vector3) * off
				# The closer this lamp has to sit to the wall, the fainter, or it burns a white patch of its own.
				energy = Night.pick(3.2, 1.55) / (1.0 + far * far * Night.pick(0.07, 0.05)) * pow(off / 0.7, 1.4)
		least = minf(least, most)
		mean += most * 0.2
	var glare := lerpf(least, mean, 0.35)
	var k := 1.0 - exp(-delta * 14.0)
	var eye := RealLight.lamp() * TorchAir.exposure()
	energy *= eye
	_light.light_energy = lerpf(_light.light_energy, torch * glare * eye, 1.0 - exp(-delta * 7.0))
	_spill.light_energy = lerpf(_spill.light_energy, spill * lerpf(0.35, 1.0, glare) * eye, 1.0 - exp(-delta * 7.0))
	_bounce.global_position = _bounce.global_position.lerp(at, k) if _bounce.global_position.distance_to(at) < 6.0 else at
	_bounce.light_energy = lerpf(_bounce.light_energy, energy, k)


func toggle_crouch() -> void:
	if input_locked:
		return
	crouching = not crouching


func speed_for(mag: float) -> float:
	if crouching:
		return lerpf(0.0, 1.15, mag)
	if mag < 0.55:
		return lerpf(0.0, 1.35, mag / 0.55)
	if mag < 0.92:
		return lerpf(1.35, 2.5, (mag - 0.55) / 0.37)
	return 3.9


func _keyboard_move() -> Vector2:
	var v := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		v.y += 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		v.y -= 1.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		v.x += 1.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		v.x -= 1.0
	if v == Vector2.ZERO:
		return v
	var mag := 0.85
	if Input.is_physical_key_pressed(KEY_SHIFT):
		mag = 1.0
	elif Input.is_physical_key_pressed(KEY_ALT):
		mag = 0.5
	return v.normalized() * mag


func _physics_process(delta: float) -> void:
	_update_bounce(delta)
	var want := move_input
	if not Game.touch_ui:
		want = _keyboard_move()
	if input_locked:
		want = Vector2.ZERO
	var mag := minf(want.length(), 1.0)
	var target := Vector3.ZERO
	if mag > 0.06:
		var n := want / want.length()
		target = (global_basis * Vector3(n.x, 0.0, -n.y)).normalized() * speed_for(mag)
	var accel := 14.0 if is_on_floor() else 3.0
	velocity.x = move_toward(velocity.x, target.x, accel * delta)
	velocity.z = move_toward(velocity.z, target.z, accel * delta)
	if is_on_floor():
		velocity.y = 0.0
	else:
		velocity.y -= 14.0 * delta
	var before := global_position
	_want_velocity = Vector3(velocity.x, 0.0, velocity.z)
	move_and_slide()
	_land()
	_touch_loose()
	var moved := global_position - before
	moved.y = 0.0
	_footsteps(moved.length())

	# Crouch: body and eyes follow.
	var want_h := HEIGHT_CROUCH if crouching else HEIGHT_STAND
	_capsule.height = move_toward(_capsule.height, want_h, delta * 3.0)
	_col.position.y = _capsule.height * 0.5
	_eye = move_toward(_eye, EYE_CROUCH if crouching else EYE_STAND, delta * 3.2)

	if grabbed != null:
		if not is_instance_valid(grabbed) or grabbed.grab_point_world().distance_to(head_position()) > REACH + 0.9:
			release_grab()


## Chairs get shoved along, tins and bottles get kicked. Both are heard.
func _touch_loose() -> void:
	if _want_velocity.length() < 0.2:
		return
	for i in get_slide_collision_count():
		var l := get_slide_collision(i).get_collider() as Loose
		if l != null:
			l.shove(_want_velocity, true)
	for body in _feet.get_overlapping_bodies():
		var l := body as Loose
		if l != null:
			l.shove(_want_velocity * 1.15, true)


## Coming off a ledge: the knees take it, and it is heard.
func _land() -> void:
	if not is_on_floor():
		_fall = maxf(_fall, -velocity.y)
		return
	if _fall > 2.4:
		_sway.land(_fall)
		Sfx.play(&"step_tile", lerpf(-12.0, 0.0, clampf(_fall / 7.0, 0.0, 1.0)), Sfx.rpitch(0.8))
		NoiseBus.emit_noise(global_position + Vector3.UP * 0.1, clampf(_fall * 7.0, 12.0, 45.0), &"step", self, true)
	_fall = 0.0


func _footsteps(distance: float) -> void:
	if distance <= 0.0001 or not is_on_floor():
		return
	var hspeed := Vector2(velocity.x, velocity.z).length()
	_step_dist += distance
	_stride = lerpf(0.5, 0.95, clampf(hspeed / 3.9, 0.0, 1.0))
	if _step_dist < _stride:
		return
	_step_dist = 0.0
	_sway.step()
	var loud := 0.0
	if hspeed < 1.4:
		loud = remap(hspeed, 0.0, 1.4, 5.0, 12.0)
	elif hspeed < 2.6:
		loud = remap(hspeed, 1.4, 2.6, 12.0, 21.0)
	else:
		loud = remap(hspeed, 2.6, 3.9, 21.0, 38.0)
	if crouching:
		loud *= 0.8
	else:
		loud += glass_carried()
	var surface: StringName = &"tile"
	if Game.building != null:
		surface = Game.building.surface_at(global_position)
	var clip: StringName = &"step_tile"
	var pitch := 1.0
	match surface:
		&"plaster":           # strewn by the extra `fallen`
			loud += Fallen.CRUNCH
			clip = &"step_glass"
			pitch = Fallen.GRIT
		&"glass":
			loud += 16.0
			clip = &"step_glass"
		&"leaves":
			loud -= 5.0
			clip = &"step_leaves"
		&"water":
			loud += 5.0
			clip = &"step_water"
			Game.building.ripple_at(global_position, clampf(hspeed / 2.0, 0.5, 1.4))
	loud = maxf(loud, 1.0)
	Sfx.play(clip, lerpf(-27.0, -3.0, clampf(loud / 45.0, 0.0, 1.0)), Sfx.rpitch(pitch, 0.1))
	NoiseBus.emit_noise(global_position + Vector3.UP * 0.1, loud, &"step", self, true)


## Bottles and jars knock together in the pack, unless you go carefully.
func glass_carried() -> float:
	var n := 0
	for id in inventory:
		if Items.def(id).get("material", &"") == &"glass":
			n += 1
	return minf(n * 1.5, 6.0)


func _process(delta: float) -> void:
	_head.position.y = _eye
	_move_camera(delta)
	# Flashlight lag.
	_rig_basis = _rig_basis.orthonormalized().slerp(cam.global_basis.orthonormalized(), clampf(delta * 13.0, 0.0, 1.0))
	_carry(delta)

	_focus_timer -= delta
	if _focus_timer <= 0.0:
		_focus_timer = 0.08
		_update_focus()
	_sense_stillness(delta)


## The hands: the rig moves as one, so the beam always leaves the lens.
func _carry(delta: float) -> void:
	var speed := Vector2(velocity.x, velocity.z).length()
	var crouched := clampf(inverse_lerp(EYE_STAND, EYE_CROUCH, _eye), 0.0, 1.0)
	_held.move(delta, speed, clampf(_step_dist / _stride, 0.0, 1.0), _sway._side, crouched, grabbed != null, Game.tension,
			1.0 if Game.camera_motion else 0.25)
	_rig.position = HAND_REST + _held.shift
	_rig.global_basis = _rig_basis * Basis.from_euler(_held.turn)


## Steps, turns, stops and breath, on the camera only: the neck above carries
## the height and the aim, so none of this ever changes where you look.
func _move_camera(delta: float) -> void:
	var flat := global_basis.inverse() * Vector3(velocity.x, 0.0, velocity.z)
	var turned := angle_difference(_last_yaw, rotation.y)
	_last_yaw = rotation.y
	var ahead := -flat.z
	var push := (ahead - _last_speed) / maxf(delta, 0.001)
	_last_speed = ahead
	if absf(turned) > 0.7:      # put somewhere else, not turned
		turned = 0.0
		push = 0.0
	if _sway.breathe(delta, Vector2(flat.x, flat.z).length(), Game.tension) and not input_locked:
		_breathe_out()
	if Game.camera_motion:
		var crouched := clampf(inverse_lerp(EYE_STAND, EYE_CROUCH, _eye), 0.0, 1.0)
		_sway.update(delta, clampf(_step_dist / _stride, 0.0, 1.0), Vector2(flat.x, flat.z).length(), crouched,
				turned / maxf(delta, 0.001), push, flat.x, Game.tension)
	else:
		_sway.still()
	# Thrown about, not buzzed: a few slow swings that die away.
	_shake = maxf(0.0, _shake - delta * 1.4)
	_shake_clock += delta
	var jolt := Vector3(sin(_shake_clock * 31.0), sin(_shake_clock * 23.0 + 1.0), sin(_shake_clock * 27.0 + 2.2)) * 0.045 * _shake * _shake
	cam.position = _sway.move
	cam.rotation = _sway.tilt + (jolt if Game.camera_motion else Vector3.ZERO)


## Nobody can stop breathing. At rest it carries less than a metre, and only to
## something that is already listening; out of breath it carries across a room.
func _breathe_out() -> void:
	var loud := lerpf(lerpf(5.0, 7.0, Game.tension), 16.0, _sway.winded)
	NoiseBus.emit_noise(head_position(), loud, &"breath", self, loud >= 10.0)


func shake(amount: float) -> void:
	_shake = amount


# ------------------------------------------------------------ hold still

## Moving the phone is moving your body: a flinch is a breath it can hear.
## It counts only while it is close by and listening: a bus going over a bump is
## nobody's fault. A swipe to look round does not count either.
func _sense_stillness(delta: float) -> void:
	_breath_cd -= delta
	var raw := 0.0
	if Game.touch_ui:
		raw = Input.get_gyroscope().length()
	else:
		raw = (_mouse_travel / maxf(delta, 0.001)) * 0.0004
	_mouse_travel = 0.0
	_motion = lerpf(_motion, raw, clampf(delta * 12.0, 0.0, 1.0))
	if not Game.hold_still_enabled or input_locked or not must_hold_still() or Game.now() - _looked_at < 0.35:
		return
	var flinch := _motion - FLINCH_THRESHOLD
	if flinch > 0.0 and _breath_cd <= 0.0:
		_breath_cd = 0.3
		NoiseBus.emit_noise(head_position(), clampf(9.0 + flinch * 16.0, 9.0, 16.0), &"breath", self, true)


## Something near on this floor has stopped to listen, or is feeling about for you.
func must_hold_still() -> bool:
	var h := Game.hunter
	if h == null or not is_instance_valid(h) or not (h.state == Hunter.State.LISTEN or h.state == Hunter.State.SEARCH):
		return false
	var to := h.global_position - global_position
	return absf(to.y) < 1.5 and Vector2(to.x, to.z).length() < 6.0


# ------------------------------------------------------------ interaction

func _ray(screen_pos: Vector2) -> Dictionary:
	var from := cam.project_ray_origin(screen_pos)
	var to := from + cam.project_ray_normal(screen_pos) * REACH
	var q := PhysicsRayQueryParameters3D.create(from, to, INTERACT_MASK)
	q.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_ray(q)


## Nearest interactable under a screen point; `fuzz` widens the search for thumbs.
func pick(screen_pos: Vector2, fuzz: float = 0.0) -> Dictionary:
	var offsets: Array[Vector2] = [Vector2.ZERO]
	if fuzz > 0.0:
		for i in 6:
			offsets.append(Vector2.from_angle(i * TAU / 6.0) * fuzz)
	for off in offsets:
		var hit := _ray(screen_pos + off)
		if hit.is_empty():
			continue
		var node := hit.collider as Node3D
		if node is Draggable or node is Pickup or (node is Loose and (node as Loose).item_id != &""):
			return {"node": node, "point": hit.position}
	return {}


func _screen_center() -> Vector2:
	return get_viewport().get_visible_rect().size * 0.5


func _update_focus() -> void:
	if input_locked:
		focus = null
		return
	var hit := pick(_screen_center(), 26.0)
	if hit.is_empty():
		focus = null
	else:
		focus = hit.node
		focus_point = hit.point


func has_item(id: StringName) -> bool:
	return inventory.has(id)


## A finger went down at `screen_pos`. True when it grabbed something draggable.
func touch_begin(screen_pos: Vector2) -> bool:
	if input_locked or grabbed != null:
		return false
	var hit := pick(screen_pos, 30.0)
	if hit.is_empty() or not (hit.node is Draggable):
		return false
	var d := hit.node as Draggable
	if not d.begin_grab(hit.point, d.key_item != &"" and has_item(d.key_item)):
		return false
	grabbed = d
	Game.vibrate(12, 0.3)
	return true


func grab_drag(rel: Vector2) -> void:
	if grabbed == null or input_locked:
		return
	var vp_h := get_viewport().get_visible_rect().size.y
	var tangent := grabbed.screen_tangent(cam)
	var t_len := tangent.length()
	var dv := 0.0
	# Screen travel for one unit of movement when the object moves in depth.
	var span := vp_h * (0.35 if grabbed.mode == Draggable.Mode.HINGE else 0.9)
	if t_len > vp_h * 0.06:
		# The object follows the finger along its arc on screen (never faster
		# than the depth mapping, so there is no jump between the two).
		dv = rel.dot(tangent / t_len) / maxf(t_len, span * 0.6)
	else:
		# Moving mostly in depth: up pushes away, down pulls towards you.
		dv = (-rel.y / span) * grabbed.away_sign(cam)
	grabbed.request(clampf(dv, -0.6, 0.6))


func touch_end() -> void:
	release_grab()


func release_grab() -> void:
	if grabbed != null and is_instance_valid(grabbed):
		grabbed.end_grab()
	grabbed = null
	_mouse_grab = false


## A short tap: take the thing, read the note, try the lock.
func tap(screen_pos: Vector2) -> void:
	if input_locked:
		return
	var hit := pick(screen_pos, 30.0)
	var node: Node3D = hit.get("node")
	if node == null and focus != null and is_instance_valid(focus):
		node = focus
	if node is Pickup:
		_collect(node as Pickup)
	elif node is Loose:
		_collect_loose(node as Loose)
	elif node is Draggable:
		var d := node as Draggable
		if d.locked and d.begin_grab(d.handle_world(), d.key_item != &"" and has_item(d.key_item)):
			d.end_grab()


func capacity() -> int:
	return 12 if has_pack else 3


func _collect(p: Pickup) -> void:
	if p.has_method(&"taken_by"):      # it is somebody's, and says itself what happens (lodger.gd)
		p.call(&"taken_by", self)
		focus = null
		return
	if p.is_pack:
		for id in p.pack_items:
			inventory.append(id)
		has_pack = true
		Sfx.play(&"pickup", -3.0, 0.8)
		Game.say("Pack recovered")
		p.queue_free()
		focus = null
		return
	var d := Items.def(p.item_id)
	if Items.has_tag(p.item_id, &"readable"):
		Sfx.play(&"paper", -6.0, Sfx.rpitch())
		var title: String = d.get("name", "")
		if not Game.notes_read.has(title):
			Game.notes_read.append(title)
		Game.note_opened.emit(title, d.get("text", ""))
		return
	if inventory.size() >= capacity():
		Game.say("No room" if has_pack else "No pack - hands full")
		return
	inventory.append(p.item_id)
	_held.reach(cam.to_local(p.global_position))
	Sfx.play(&"pickup", -6.0, Sfx.rpitch())
	NoiseBus.emit_noise(p.global_position, 3.0, &"pickup", self, true)
	Game.say(Items.display_name(p.item_id))
	Game.vibrate(10, 0.25)
	p.queue_free()
	focus = null


## A loose thing that is also loot (the bottles stood in doorways).
func _collect_loose(l: Loose) -> void:
	if inventory.size() >= capacity():
		Game.say("No room" if has_pack else "No pack - hands full")
		return
	inventory.append(l.item_id)
	_held.reach(cam.to_local(l.global_position))
	Sfx.play(&"pickup", -6.0, Sfx.rpitch())
	NoiseBus.emit_noise(l.global_position, 3.0, &"pickup", self, true)
	Game.say(Items.display_name(l.item_id))
	Game.vibrate(10, 0.25)
	l.queue_free()
	focus = null


func can_throw() -> bool:
	for id in inventory:
		if Items.has_tag(id, &"throwable"):
			return true
	return false


func throw_item() -> void:
	if input_locked:
		return
	var idx := inventory.find(&"bottle")
	if idx == -1:
		for i in inventory.size():
			if Items.has_tag(inventory[i], &"throwable"):
				idx = i
				break
	if idx == -1:
		return
	var id: StringName = inventory[idx]
	inventory.remove_at(idx)
	_held.fling()
	var t := Thrown.create(id)
	get_parent().add_child(t)
	t.global_position = cam.global_position + cam.global_basis * Vector3(0.12, -0.12, -0.45)
	t.linear_velocity = -cam.global_basis.z * 9.5 + Vector3.UP * 2.2 + velocity * 0.5
	Sfx.play(&"whoosh", -10.0, Sfx.rpitch())


## The hunter keeps the pack. Pocket items (keys) stay with you.
func take_pack() -> Array[StringName]:
	var lost: Array[StringName] = []
	if not has_pack:
		return lost
	var kept: Array[StringName] = []
	for id in inventory:
		if Items.has_tag(id, &"pocket"):
			kept.append(id)
		else:
			lost.append(id)
	inventory = kept
	has_pack = false
	return lost


# ------------------------------------------------------------ desktop input

func _unhandled_input(event: InputEvent) -> void:
	if Game.touch_ui or not Game.playing():
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var rel: Vector2 = (event as InputEventMouseMotion).relative
		_mouse_travel += rel.length()
		if _mouse_grab:
			grab_drag(rel)
		else:
			look(rel, 0.55)
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
					return
				_mouse_grab = touch_begin(_screen_center())
				_mouse_tap = not _mouse_grab
			else:
				if _mouse_grab:
					touch_end()
				elif _mouse_tap:
					tap(_screen_center())
				_mouse_tap = false
		elif mb.button_index == MOUSE_BUTTON_RIGHT and mb.pressed:
			throw_item()
	elif event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).physical_keycode:
			KEY_F:
				toggle_flashlight()
			KEY_C, KEY_CTRL:
				toggle_crouch()
			KEY_G:
				throw_item()
			KEY_E:
				tap(_screen_center())


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func to_save() -> Dictionary:
	return {
		"at": global_position, "yaw": rotation.y, "pitch": _pitch, "crouching": crouching, "torch": flashlight_on,
		"pack": inventory.duplicate(), "has_pack": has_pack, "winded": _sway.winded,
	}


func from_save(d: Dictionary) -> void:
	place(SaveFile.field(d, "at", global_position), SaveFile.field(d, "yaw", rotation.y))
	_pitch = clampf(SaveFile.field(d, "pitch", 0.0), -1.45, 1.45)
	_head.rotation.x = _pitch
	_last_yaw = rotation.y
	# Down at once: there may be no room to stand up here.
	crouching = SaveFile.field(d, "crouching", false)
	_eye = EYE_CROUCH if crouching else EYE_STAND
	_head.position.y = _eye
	_capsule.height = HEIGHT_CROUCH if crouching else HEIGHT_STAND
	_col.position.y = _capsule.height * 0.5
	_rig_basis = cam.global_basis
	_fall = 0.0
	has_pack = SaveFile.field(d, "has_pack", true)
	inventory = SaveGame.items(d)
	_sway.winded = clampf(SaveFile.field(d, "winded", 0.0), 0.0, 1.0)
	_set_flashlight(SaveFile.field(d, "torch", false), true)
