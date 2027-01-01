class_name HunterBody
extends Node3D
## The hunter's body, and everything that moves it.
##
## Once the child of the apartment upstairs; now 1.85 m of rope and scar with a
## shelf of fungus where its face was. Some habits are left (a hand along the
## wall at a child's height, a sway while it hums, fingertips on the door
## frames), and all of them stop dead when it hears you.
##
## The meshes, skeletons and maps come out of tools/models/build_hunter.py and
## hunter_head.py. There are no animation clips: each state is a pose (where the
## hips, hands and feet go, which way the head faces) and the poses are blended,
## with layers on top: a gait driven by the distance really covered, breath,
## frills that spread before the head turns, tendrils with a will of their own.
## Arms and legs are solved from hands and feet, so a hand can lie on a real
## wall and a planted foot stays planted.
##
## Everything here is in the hunter's own space: it faces -Z, its left is -X.

const MODEL := "res://assets/models/own/hunter/hunter.glb"
const HEAD := "res://assets/models/own/hunter/hunter_head.glb"
const MAPS := "res://assets/models/own/hunter/%s_%s.png"
const SKIN := preload("res://src/shaders/hunter_skin.gdshader")
const GROWTH := preload("res://src/shaders/hunter_growth.gdshader")
const SPIT := preload("res://src/shaders/hunter_spit.gdshader")
const SHADOW := preload("res://src/shaders/contact_shadow.gdshader")
const NEAR := 5.0           # metres: past this the middle mesh, past FAR the small one
const FAR := 13.0
const LAYER := 4            # drawn, lit and shadowed, but kept out of the rooms' reflection captures
const STEP := 0.72          # metres from one footfall to the next (Hunter._footsteps)
const TRAIL := 1.02         # the height a small child's hand runs along a wall
const JAW_REST := 0.60       # how far open the mouth was sculpted
const FRILLS := 12
const TENDRILS := 8
const L := 0
const R := 1
const SIDE: Array[float] = [-1.0, 1.0]
const TAGS: Array[String] = ["L", "R"]


## One way of standing. Angles in radians; +x leans back, -x leans forward.
class Pose:
	var hips := Vector3(0.0, 0.99, 0.02)        # where the middle of the pelvis is
	var pelvis := Vector3.ZERO
	var spine := Vector3.ZERO                   # shared out over three joints
	var head := Vector3.ZERO                    # which way the face points, whatever the back does
	var neck := 0.5                             # how far the neck follows the head
	var jaw := 0.25                             # 0 shut, 0.6 wide
	var aim := 0.0                              # how much the head turns to the last sound
	var hand: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var reach: Array[Vector3] = [Vector3.DOWN, Vector3.DOWN]        # where the fingers point
	var palm: Array[Vector3] = [Vector3.RIGHT, Vector3.LEFT]        # where the palm faces
	var elbow: Array[Vector3] = [Vector3(-0.5, 0.0, 1.0), Vector3(0.5, 0.0, 1.0)]
	var curl: Array[float] = [0.35, 0.35]
	var shrug: Array[float] = [0.0, 0.0]
	var foot: Array[Vector3] = [Vector3(-0.15, 0.094, 0.04), Vector3(0.15, 0.094, 0.04)]
	var knee_out := 0.20
	var knee_up := 0.0

	func ease_to(to: Pose, k: float) -> void:
		hips = hips.lerp(to.hips, k)
		pelvis = pelvis.lerp(to.pelvis, k)
		spine = spine.lerp(to.spine, k)
		head = head.lerp(to.head, k)
		neck = lerpf(neck, to.neck, k)
		jaw = lerpf(jaw, to.jaw, k)
		aim = lerpf(aim, to.aim, k)
		knee_out = lerpf(knee_out, to.knee_out, k)
		knee_up = lerpf(knee_up, to.knee_up, k)
		for i in 2:
			hand[i] = hand[i].lerp(to.hand[i], k)
			reach[i] = reach[i].lerp(to.reach[i], k)
			palm[i] = palm[i].lerp(to.palm[i], k)
			elbow[i] = elbow[i].lerp(to.elbow[i], k)
			curl[i] = lerpf(curl[i], to.curl[i], k)
			shrug[i] = lerpf(shrug[i], to.shrug[i], k)
			foot[i] = foot[i].lerp(to.foot[i], k)


var skeleton: Skeleton3D
var mesh: MeshInstance3D
var now := Pose.new()

var _bone: Dictionary = {}                  # name -> index
var _rest: Array[Quaternion] = []           # rest turn of each bone, in hunter space
var _at: Array[Vector3] = []                # rest place of each bone, in hunter space
var _parent: Array[int] = []
var _turn: Array[Quaternion] = []           # this frame: turn away from rest, in hunter space
var _pos: Array[Vector3] = []
var _hand_frame: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]
var _blob: MeshInstance3D
var _blob_mat: ShaderMaterial
var _to_skeleton := Transform3D.IDENTITY
var _clock := 0.0
var _walk := 0.0                            # 0 standing .. 1 walking, eased
var _head: Node3D                           # the growth, a mesh of its own on the head joint
var _head_bones: Skeleton3D
var _frill_rest: Array[Quaternion] = []
var _frill_hinge: Array[Vector3] = []       # in the head's space: turns a shelf back against the skull
var _frill: Array[float] = []               # -1 spread .. 1 pressed flat, each a little late
var _jaw_rest := Quaternion.IDENTITY
var _open_jaw := Quaternion.IDENTITY
var _jaw_axis := Vector3.RIGHT
var _whip: Array[Vector3] = []              # what each tendril is doing: bend about x, y, z
var _growths: Array[ShaderMaterial] = []
var _face := Vector2.ZERO                   # yaw and pitch of the head towards the last sound
var _wall_side := R
var _wall_wait := 0.0
var _wall_hit := {}
var _doorway := Vector3.INF                 # the opening it is passing through
var _drag := Vector3.ZERO
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	name = "Body"
	_rng.seed = 7


func build() -> void:
	var scene := (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(scene)
	skeleton = scene.find_children("*", "Skeleton3D", true, false)[0]
	var skin := _material(SKIN, _maps("hunter"))
	var both := Shader.new()
	both.code = SKIN.code.replace("cull_back", "cull_disabled")
	var jeans := _material(both, _maps("hunter"))
	jeans.set_shader_parameter("tint", Vector3(0.72, 0.70, 0.64))
	var growth := _material(GROWTH, _maps("growth"))
	if not Night.is_day():
		growth.set_shader_parameter(&"tint", Vector3(0.285, 0.305, 0.305))
		growth.set_shader_parameter(&"bled", 0.38)
	_growths = [growth]
	var dress := {"body": skin, "jeans": jeans, "growth": growth, "spit": _material(SPIT, {})}
	_sizes(scene, dress)
	_head = (load(HEAD) as PackedScene).instantiate() as Node3D
	add_child(_head)
	_head_bones = _head.find_children("*", "Skeleton3D", true, false)[0]
	_sizes(_head, dress)
	_read_skeleton()
	_read_head()
	_make_shadow()
	now.hand = [Vector3(-0.30, 0.85, -0.1), Vector3(0.30, 0.85, -0.1)]


static func _maps(kind: String) -> Dictionary:
	return {"color_tex": load(MAPS % [kind, "color"]), "normal_tex": load(MAPS % [kind, "normal"]), "surface_tex": load(MAPS % [kind, "surface"])}


## Each mesh comes in three sizes, shown by distance.
func _sizes(scene: Node3D, dress: Dictionary) -> void:
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		mi.layers = LAYER
		mi.extra_cull_margin = 0.4
		for i in mi.mesh.get_surface_count():
			var made := mi.mesh.surface_get_material(i)
			var id := String(made.resource_name) if made != null else "body"
			mi.set_surface_override_material(i, dress.get(id, dress["body"]))
		var size := String(mi.name)
		# A shadow pays no heed to distances, so all three used to throw it, always. The plainest does it for
		# them: it is the stoutest, and what the other two threw lay inside its shadow.
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if size.ends_with("far") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if size.ends_with("near"):
			mi.visibility_range_end = NEAR
			mi.visibility_range_end_margin = 0.4
			if scene != _head:
				mesh = mi
		elif size.ends_with("mid"):
			mi.visibility_range_begin = NEAR
			mi.visibility_range_begin_margin = 0.4
			mi.visibility_range_end = FAR
			mi.visibility_range_end_margin = 0.6
		else:
			mi.visibility_range_begin = FAR
			mi.visibility_range_begin_margin = 0.6


static func _material(shader: Shader, params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	for key: String in params:
		m.set_shader_parameter(key, params[key])
	return m


func _read_skeleton() -> void:
	var to_me := Transform3D.IDENTITY
	var n: Node3D = skeleton
	while n != self:
		to_me = n.transform * to_me
		n = n.get_parent() as Node3D
	_to_skeleton = to_me.affine_inverse()
	for i in skeleton.get_bone_count():
		_bone[skeleton.get_bone_name(i).replace(".", "_")] = i
		var g := to_me * skeleton.get_bone_global_rest(i)
		_rest.append(g.basis.get_rotation_quaternion())
		_at.append(g.origin)
		_parent.append(skeleton.get_bone_parent(i))
	_turn.resize(_rest.size())
	_pos.resize(_rest.size())
	for s in 2:
		var fingers := (_at[_b("middle0", s)] - _at[_b("hand", s)]).normalized()
		var across := (_at[_b("index0", s)] - _at[_b("ring0", s)]).normalized()
		var palm := fingers.cross(across)
		if palm.x * SIDE[s] > 0.0:           # at rest the palms look in at the thighs
			palm = -palm
		_hand_frame[s] = _frame(fingers, palm)


func _read_head() -> void:
	_frill.resize(FRILLS)
	_whip.resize(TENDRILS)
	for i in FRILLS:
		var b := _head_bones.find_bone("frill_%d" % i)
		var rest := _head_bones.get_bone_global_rest(b)
		_frill_rest.append(_head_bones.get_bone_rest(b).basis.get_rotation_quaternion())
		var along := rest.basis.y.normalized()
		var hinge := along.cross(Vector3(0.0, 0.25, 1.0)).normalized()
		_frill_hinge.append((rest.basis.get_rotation_quaternion().inverse() * hinge).normalized())
	var jaw := _head_bones.find_bone("jaw")
	_jaw_rest = _head_bones.get_bone_rest(jaw).basis.get_rotation_quaternion()
	_jaw_axis = _head_bones.get_bone_global_rest(jaw).basis.get_rotation_quaternion().inverse() * Vector3.RIGHT


func _make_shadow() -> void:
	_blob_mat = ShaderMaterial.new()
	_blob_mat.shader = SHADOW
	_blob_mat.render_priority = -1
	var quad := QuadMesh.new()
	quad.size = Vector2(1.8, 1.8)
	quad.orientation = PlaneMesh.FACE_Y
	_blob = MeshInstance3D.new()
	_blob.mesh = quad
	_blob.material_override = _blob_mat
	_blob.layers = LAYER
	_blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_blob.position.y = 0.018
	add_child(_blob)


func _b(bone: String, side: int) -> int:
	return _bone[bone + "_" + TAGS[side]]


## y along `along`, z towards `towards`, x across.
static func _frame(along: Vector3, towards: Vector3) -> Basis:
	var y := along.normalized()
	var z := towards - y * towards.dot(y)
	if z.length_squared() < 1e-8:
		z = y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP)
	z = z.normalized()
	return Basis(y.cross(z), y, z)


# ------------------------------------------------------------ poses

func _pose_for(h: Hunter, delta: float) -> Pose:
	var p := Pose.new()
	var t := h.state_time
	# Arms that hang a little away from the body, hands half open.
	for s in 2:
		var x := SIDE[s]
		p.hand[s] = Vector3(x * 0.33, 0.885, -0.10)
		p.reach[s] = Vector3(x * 0.10, -1.0, -0.30)
		p.palm[s] = Vector3(-x, 0.0, 0.45)
		p.curl[s] = 0.42
	match h.state:
		Hunter.State.DORMANT:
			# Curled up as small as it goes, growth on its knees, arms round its shins.
			p.hips = Vector3(0.0, 0.17, 0.16)
			p.pelvis = Vector3(0.05, 0.0, 0.05)
			p.spine = Vector3(-0.95, 0.0, 0.08)
			p.head = Vector3(-0.85, 0.25, 0.16)
			p.jaw = 0.14
			p.knee_out = 0.10
			p.knee_up = 1.3
			for s in 2:
				var x := SIDE[s]
				p.foot[s] = Vector3(x * 0.09, 0.094, -0.24 + 0.03 * x)
				p.hand[s] = Vector3(-x * 0.05, 0.24 + 0.05 * x, -0.42)
				p.reach[s] = Vector3(-x, -0.25, 0.25)
				p.palm[s] = Vector3(-x * 0.2, 0.0, 1.0)
				p.elbow[s] = Vector3(x, -0.1, 0.1)
				p.curl[s] = 0.60
				p.shrug[s] = 0.15
		Hunter.State.WANDER:
			# Humming to itself: a sway from foot to foot, the head tipping with it.
			var sway := sin(_clock * 1.15)
			p.hips = Vector3(0.035 * sway * (1.0 - _walk), 0.915, 0.05)
			p.pelvis = Vector3(-0.14, 0.0, 0.045 * sway)
			p.spine = Vector3(-0.34, sin(_clock * 0.31) * 0.08, -0.075 * sway)
			p.head = Vector3(0.10, sin(_clock * 0.45) * 0.26, -0.16 * sway + 0.05)
			p.jaw = 0.24
			_feel_wall(h, p, delta)
			_feel_doorway(h, p)
		Hunter.State.LISTEN:
			# Upright, weight forward, and then nothing moves but the growth.
			p.hips = Vector3(0.0, 0.975, 0.02)
			p.pelvis = Vector3(-0.05, 0.0, 0.0)
			p.spine = Vector3(-0.12, 0.0, 0.0)
			p.head = Vector3(0.20, 0.0, 0.16 * smoothstep(1.0, 1.7, t))
			p.aim = smoothstep(0.6, 1.4, t)
			p.jaw = 0.60
			p.knee_out = 0.30
			for s in 2:
				var x := SIDE[s]
				p.foot[s] = Vector3(x * 0.19, 0.094, 0.02 - 0.05 * x)
				p.hand[s] = Vector3(x * 0.41, 0.93, -0.14)
				p.reach[s] = Vector3(x * 0.12, -1.0, -0.35)
				p.curl[s] = 0.40
		Hunter.State.INVESTIGATE:
			p.hips = Vector3(0.0, 0.90, 0.08)
			p.pelvis = Vector3(-0.18, 0.0, 0.0)
			p.spine = Vector3(-0.46, 0.0, 0.0)
			p.head = Vector3(0.14, 0.0, 0.14)
			p.aim = 0.85
			p.jaw = 0.36
			for s in 2:
				var x := SIDE[s]
				p.hand[s] = Vector3(x * (0.24 + 0.05 * sin(_clock * 1.3 + x)), 1.02 + 0.08 * x, -0.60 + 0.10 * x)
				p.reach[s] = Vector3(x * 0.1, 0.0, -1.0)
				p.palm[s] = Vector3(-x * 0.25, -1.0, -0.25)
				p.elbow[s] = Vector3(x, -0.6, 0.3)
				p.curl[s] = 0.34
		Hunter.State.HUNT:
			# It folds down and comes on low, hands raking ahead. The head does not
			# bob; the growth is pressed flat and the mouth is wide open.
			p.hips = Vector3(0.0, 0.79, 0.18)
			p.pelvis = Vector3(-0.42, 0.0, 0.0)
			p.spine = Vector3(-0.62, 0.0, 0.0)
			p.head = Vector3(0.26, 0.0, 0.10)
			p.neck = 0.45
			p.aim = 0.8
			p.jaw = 0.66
			p.knee_out = 0.40
			for s in 2:
				var x := SIDE[s]
				p.hand[s] = Vector3(x * 0.27, 0.82, -0.62)
				p.reach[s] = Vector3(x * 0.10, -0.10, -1.0)
				p.palm[s] = Vector3(-x * 0.25, -1.0, -0.15)
				p.elbow[s] = Vector3(x, 0.35, 0.35)
				p.curl[s] = 0.45
				p.shrug[s] = 0.24
		Hunter.State.SEARCH:
			# Feeling for it: over the floor, along whatever is there, through the air.
			p.hips = Vector3(0.05 * sin(_clock * 0.8), 0.83, 0.13)
			p.pelvis = Vector3(-0.30, 0.0, 0.0)
			p.spine = Vector3(-0.56, sin(_clock * 0.9) * 0.28, 0.0)
			p.head = Vector3(0.06, sin(_clock * 0.9 + 0.6) * 0.40, sin(_clock * 0.7) * 0.25)
			p.aim = 0.35
			p.jaw = 0.34
			p.knee_out = 0.34
			for s in 2:
				var x := SIDE[s]
				var a := _clock * 1.7 + x * 1.1
				p.hand[s] = Vector3(x * 0.24 + sin(a) * 0.24, 0.78 + 0.26 * sin(a * 0.61 + x), -0.60 + cos(a) * 0.10)
				p.reach[s] = Vector3(sin(a + 0.5) * 0.5, -0.30, -1.0)
				p.palm[s] = Vector3(-x * 0.3, -1.0, -0.35)
				p.elbow[s] = Vector3(x, 0.1, 0.3)
				p.curl[s] = 0.26 + 0.16 * sin(_clock * 5.0 + x)
		Hunter.State.STUNNED:
			# Bent over the pain, hands clamped to the sides of its head (see _solve_arms).
			p.hips = Vector3(0.0, 0.74, 0.14)
			p.pelvis = Vector3(-0.32, 0.0, 0.0)
			p.spine = Vector3(-0.80, sin(t * 2.3) * 0.15, sin(t * 3.1) * 0.12)
			p.head = Vector3(-0.85, sin(t * 2.7) * 0.2, sin(t * 3.7) * 0.2)
			p.jaw = 0.72
			p.knee_out = 0.35
			for s in 2:
				p.elbow[s] = Vector3(SIDE[s], -0.3, -0.5)
				p.curl[s] = 0.5
				p.shrug[s] = 0.35
		Hunter.State.CATCHING:
			p.hips = Vector3(0.0, 0.93, -0.04)
			p.pelvis = Vector3(-0.22, 0.0, 0.0)
			p.spine = Vector3(-0.40, 0.0, 0.0)
			p.head = Vector3(0.24, 0.0, 0.22)
			p.jaw = 0.78
			for s in 2:
				var x := SIDE[s]
				p.hand[s] = Vector3(x * 0.20, 1.40, -0.66)
				p.reach[s] = Vector3(-x * 0.1, 0.35, -1.0)
				p.palm[s] = Vector3(-x * 0.8, -0.1, -0.6)
				p.elbow[s] = Vector3(x, -0.3, 0.2)
				p.curl[s] = 0.42
				p.shrug[s] = 0.28
	if h.nose != null:
		h.nose.pose(p)
	if h._door != null:
		_work_handle(h, p)
	if Caught.held():
		Caught.now.pose(h, p, delta)
	return p


## Wandering, it reads the building with one hand, the way it did when it was
## small: whichever wall is in reach, at the height it always was.
func _feel_wall(h: Hunter, p: Pose, delta: float) -> void:
	_wall_wait -= delta
	if _wall_wait <= 0.0:
		_wall_wait = 0.12
		_wall_hit = _touch(h, _wall_side)
		if _wall_hit.is_empty():
			var other := _touch(h, 1 - _wall_side)
			if not other.is_empty():
				_wall_side = 1 - _wall_side
				_wall_hit = other
	var s := _wall_side
	var x := SIDE[s]
	if not _wall_hit.is_empty():
		var n := (h.global_basis.inverse() * (_wall_hit.normal as Vector3)).normalized()
		var at := h.to_local(_wall_hit.position)
		p.hand[s] = Vector3(at.x, TRAIL + 0.04 * sin(_clock * 0.9), at.z + 0.10) + n * 0.035
		p.reach[s] = Vector3(0.0, 0.25 + 0.15 * sin(_clock * 0.9 + 1.0), -1.0) - n * 0.12
		p.palm[s] = -n
		p.elbow[s] = Vector3(x * 0.3, -1.0, 0.6)
		p.curl[s] = 0.10 + 0.07 * sin(_clock * 2.1)
		# It leans over to keep in touch rather than let go.
		var far := clampf(absf(at.x) - 0.74, 0.0, 0.40)
		p.hips.x += x * far * 0.45
		p.spine.z -= x * (0.05 + far * 0.75)
	else:
		# Nothing there: the hand goes on ahead of it, asking.
		p.hand[s] = Vector3(x * (0.36 + 0.05 * sin(_clock * 0.8)), 1.00 + 0.05 * sin(_clock * 0.6), -0.44)
		p.reach[s] = Vector3(x * 0.55, 0.0, -1.0)
		p.palm[s] = Vector3(x * 0.2, -1.0, -0.3)
		p.elbow[s] = Vector3(x * 0.6, -0.8, 0.5)
		p.curl[s] = 0.22


func _touch(h: Hunter, side: int) -> Dictionary:
	var from := h.global_position + Vector3.UP * (TRAIL + 0.02)
	var to := from + h.global_basis * Vector3(SIDE[side] * 1.12, 0.0, -0.20)
	var q := PhysicsRayQueryParameters3D.create(from, to, 1, [h.get_rid()])
	return h.get_world_3d().direct_space_state.intersect_ray(q)


## Going through a doorway, the free hand finds the frame, as it did when the
## frame was taller than it was.
func _feel_doorway(h: Hunter, p: Pose) -> void:
	_doorway = Vector3.INF
	if Game.graph == null:
		return
	var nearest := 1.25
	for portal: RoomGraph.Portal in Game.graph.portals.values():
		var to := h.to_local(portal.pos)
		var far := Vector2(to.x, to.z).length()
		if portal.walkable and far < nearest and to.y > 0.3 and to.y < 1.8:
			nearest = far
			_doorway = to
	if _doorway == Vector3.INF:
		return
	var near := smoothstep(1.25, 0.55, nearest)
	if _doorway.z < 0.25:
		var s := 1 - _wall_side
		p.hand[s] = p.hand[s].lerp(Vector3(_doorway.x + SIDE[s] * 0.42, 1.36, minf(_doorway.z, -0.22)), near)
		p.reach[s] = p.reach[s].lerp(Vector3(SIDE[s] * 0.2, 0.7, -0.8), near)
		p.palm[s] = p.palm[s].lerp(Vector3(SIDE[s], 0.0, -0.3), near)
		p.elbow[s] = p.elbow[s].lerp(Vector3(SIDE[s], -0.4, -0.3), near)
		p.curl[s] = lerpf(p.curl[s], 0.14, near)


## At a shut door: one hand on the handle, the other flat on the wood.
func _work_handle(h: Hunter, p: Pose) -> void:
	var at := h.to_local(h._door.handle_world())
	var s := L if at.x < 0.0 else R
	var o := 1 - s
	var flat := Vector3(at.x, 0.0, at.z)
	flat = flat.limit_length(0.72)
	p.hips = Vector3(0.0, 0.94, 0.04)
	p.pelvis = Vector3(-0.12, 0.0, 0.0)
	p.spine = Vector3(-0.32, 0.0, 0.10 * SIDE[s])
	p.head = Vector3(-0.10, SIDE[s] * 0.9, 0.16)      # an ear to the wood
	p.aim = 0.0
	var pull := 0.03 * sin(_clock * 17.0) if not h._door_opened else -0.10
	p.hand[s] = Vector3(flat.x, at.y + 0.02, flat.z + 0.10 + pull)
	p.reach[s] = Vector3(-SIDE[s] * 0.4, -0.1, -1.0)
	p.palm[s] = Vector3(-SIDE[s] * 0.3, -1.0, -0.4)
	p.elbow[s] = Vector3(SIDE[s], -0.5, 0.3)
	p.curl[s] = 0.95
	p.hand[o] = Vector3(SIDE[o] * 0.20, 1.40, minf(flat.z + 0.06, -0.34))
	p.reach[o] = Vector3(0.0, 1.0, -0.25)
	p.palm[o] = Vector3(0.0, 0.0, -1.0)
	p.elbow[o] = Vector3(SIDE[o], -0.8, 0.2)
	p.curl[o] = 0.06


# ------------------------------------------------------------ every frame

func animate(h: Hunter, delta: float) -> void:
	_clock += delta
	var speed := Vector2(h.velocity.x, h.velocity.z).length()
	_walk = lerpf(_walk, clampf(speed / 0.6, 0.0, 1.0), 1.0 - exp(-delta * 7.0))
	var quick := 4.0
	match h.state:
		Hunter.State.HUNT, Hunter.State.STUNNED, Hunter.State.CATCHING:
			quick = 9.0
		Hunter.State.LISTEN:
			# Caught in the middle of whatever it was doing. Then it stands up.
			quick = 4.5 * smoothstep(0.35, 0.9, h.state_time)
		Hunter.State.DORMANT:
			quick = 2.0
	now.ease_to(_pose_for(h, delta), 1.0 - exp(-delta * quick))
	_listen(h, delta)
	_solve(h, speed)
	_drag = _drag.lerp(-(h.global_basis.inverse() * h.velocity).limit_length(3.5) * 0.045, 1.0 - exp(-delta * 5.0))
	_grow(h, delta)


## Where the last sound came from, as the head sees it.
func _listen(h: Hunter, delta: float) -> void:
	var yaw := 0.0
	var pitch := 0.0
	if h.last_heard_time > -50.0:
		var to := h.to_local(h.last_heard_pos + Vector3.UP * 0.9) - Vector3(0.0, 1.6, -0.1)
		yaw = clampf(atan2(-to.x, -to.z), -1.25, 1.25)
		pitch = clampf(atan2(to.y, Vector2(to.x, to.z).length()), -0.6, 0.45)
	_face = _face.lerp(Vector2(yaw, pitch), 1.0 - exp(-delta * 4.5))


## The growth has a life of its own: it opens at a sound before the head turns,
## the side nearest the sound most; it quivers with the breath; it lies flat
## when it runs. The tendrils grope, stop when it listens, stream when it runs.
func _grow(h: Hunter, delta: float) -> void:
	var goal := 0.0
	var shake := 0.03
	var grope := 0.30
	match h.state:
		Hunter.State.LISTEN:
			goal = -0.24
			shake = 0.012
			grope = 0.02
		Hunter.State.HUNT:
			goal = 0.42
			shake = 0.05
			grope = 0.16
		Hunter.State.INVESTIGATE, Hunter.State.SEARCH:
			goal = -0.10
			shake = 0.045
			grope = 0.42
		Hunter.State.STUNNED:
			goal = 0.55
			shake = 0.10
			grope = 0.60
		Hunter.State.CATCHING:
			goal = -0.34
			shake = 0.08
		Hunter.State.DORMANT:
			goal = 0.20
			shake = 0.008
			grope = 0.08
	var breath := sin(_clock * 1.7)
	for i in FRILLS:
		var x := -1.0 if i >= 7 else 1.0          # shelves 7..11 are on its left
		var near := goal
		if h.state == Hunter.State.LISTEN:
			near *= 1.0 - 0.55 * x * signf(_face.x) * minf(absf(_face.x), 1.0)
		var lag := 9.0 - 0.45 * float(i % 5)
		_frill[i] = lerpf(_frill[i], near, 1.0 - exp(-delta * lag))
		var a := _frill[i] + breath * 0.018 + shake * sin(_clock * (7.0 + i * 1.3) + i * 2.1) * sin(_clock * 1.9 + i)
		_head_bones.set_bone_pose_rotation(_head_bones.find_bone("frill_%d" % i), _frill_rest[i] * Quaternion(_frill_hinge[i], a))
	_head_bones.set_bone_pose_rotation(_head_bones.find_bone("jaw"), _jaw_rest * _open_jaw)
	var pull := _drag * 4.0
	for i in TENDRILS:
		var ph := i * 1.7
		var want := Vector3(sin(_clock * (0.9 + i * 0.07) + ph) * grope + pull.z, sin(_clock * 0.6 + ph * 2.0) * grope * 0.7, sin(_clock * (0.75 + i * 0.05) + ph * 1.3) * grope - pull.x)
		_whip[i] = _whip[i].lerp(want, 1.0 - exp(-delta * 4.0))
	for m in _growths:
		m.set_shader_parameter("quiver", 1.0 if h.state != Hunter.State.LISTEN else 0.35)
		m.set_shader_parameter("spill", 0.48 if is_instance_valid(Game.player) and Game.player.flashlight_on else 0.0)


static func _euler(v: Vector3) -> Quaternion:
	return Basis.from_euler(v).get_rotation_quaternion()


func _place(i: int, turn: Quaternion) -> void:
	_turn[i] = turn.normalized()
	var p := _parent[i]
	_pos[i] = _pos[p] + _turn[p] * (_at[i] - _at[p])


func _solve(h: Hunter, speed: float) -> void:
	var asleep := h.state == Hunter.State.DORMANT
	var breath := sin(_clock * (0.9 if asleep else 1.7 if speed < 2.0 else 6.0))
	if h.state == Hunter.State.LISTEN:
		breath = 0.0
	var fast := smoothstep(1.4, 3.0, speed)
	var cycle := h._gait / TAU
	var beat := h._gait
	# Hips: they drop onto each foot, a little harder on the right.
	var bob := (cos(beat * 2.0) * lerpf(0.016, 0.030, fast) - 0.010 * sin(beat)) * _walk
	var hips: int = _bone["hips"]
	_turn[hips] = _euler(now.pelvis + Vector3(0.0, -cos(beat) * lerpf(0.10, 0.22, fast), sin(beat) * 0.055) * _walk)
	_pos[hips] = now.hips + Vector3(sin(beat) * 0.028 * _walk, bob, 0.0)
	var spine := now.spine + Vector3(breath * (0.045 if asleep else 0.014), cos(beat) * lerpf(0.14, 0.34, fast) * _walk, -sin(beat) * 0.05 * _walk)
	if h.state == Hunter.State.STUNNED:
		spine += Vector3(sin(h.state_time * 41.0), 0.0, sin(h.state_time * 37.0)) * 0.025
	var part := _euler(spine / 3.0)
	for b: String in ["spine1", "spine2", "chest"]:
		var i: int = _bone[b]
		_place(i, _turn[_parent[i]] * part)
	var chest := _turn[_bone["chest"]]
	# The face keeps its own heading, whatever the back is doing.
	var look := now.head + Vector3(_face.y, _face.x, 0.0) * now.aim
	var head_turn := _euler(look)
	_place(_bone["neck"], chest.slerp(head_turn, now.neck))
	_place(_bone["head"], head_turn)
	var open := now.jaw + (0.02 * breath if h.state != Hunter.State.LISTEN else 0.0) - JAW_REST
	if h.state == Hunter.State.HUNT or h.state == Hunter.State.STUNNED:
		open += 0.05 * sin(_clock * 19.0) * sin(_clock * 4.3)
	_place(_bone["jaw"], head_turn * Quaternion(Vector3.RIGHT, -open))
	_open_jaw = Quaternion(_jaw_axis, -open)
	_head.transform = Transform3D(Basis(head_turn), _pos[_bone["head"]])
	_solve_arms(h, chest, beat)
	_solve_legs(h, cycle, fast)
	for i in TENDRILS:
		for k in 3:
			var b: int = _bone["tendril%d_%d" % [i, k]]
			var w := _whip[i] * (0.45 + 0.40 * k) + Vector3(sin(_clock * 2.3 + i + k * 0.9), 0.0, cos(_clock * 1.9 + i * 2.0 + k * 0.9)) * 0.07
			_place(b, _turn[_parent[b]] * _euler(w))
	_write()


func _solve_arms(h: Hunter, chest: Quaternion, beat: float) -> void:
	for s in 2:
		var x := SIDE[s]
		var clav := _b("clav", s)
		_place(clav, chest * Quaternion(Vector3.BACK, x * now.shrug[s]))
		var arm := _b("arm", s)
		var fore := _b("fore", s)
		var hand := _b("hand", s)
		var target := now.hand[s]
		var swing := sin(beat) * x * _walk           # opposite to the leg on its side
		match h.state:
			Hunter.State.HUNT:
				# Each hand reaches far ahead, comes down and draws the floor past.
				target += Vector3(x * 0.05 * swing, maxf(cos(beat) * x, -0.45) * 0.26 * _walk, 0.28 * swing)
			Hunter.State.STUNNED:
				var skull: int = _bone["head"]
				target = _pos[skull] + _turn[skull] * Vector3(x * 0.13, 0.00, 0.02)
				now.palm[s] = _turn[_bone["head"]] * Vector3(-x, 0.0, 0.0)
				now.reach[s] = _turn[_bone["head"]] * Vector3(0.0, 0.8, 0.6)
			Hunter.State.WANDER:
				if s != _wall_side:
					target.z += swing * 0.16
		_pos[arm] = _pos[clav] + _turn[clav] * (_at[arm] - _at[clav])
		_limb(arm, fore, hand, target, now.elbow[s])
		var grip := (_frame(now.reach[s], now.palm[s]) * _hand_frame[s].transposed()).get_rotation_quaternion()
		var axis := (_at[hand] - _at[fore]).normalized()
		var bend := _turn[fore].inverse() * grip
		if bend.w < 0.0:
			bend = -bend
		# Split the turn of the hand into the roll along the forearm, half of which
		# the forearm takes up so the wrist does not wring, and the bend, which has a limit.
		var along := Vector3(bend.x, bend.y, bend.z).dot(axis)
		var roll := clampf(2.0 * atan2(along, bend.w), -1.9, 1.9)
		var twist := Quaternion(axis, roll)
		var tip := (bend * Quaternion(axis, 2.0 * atan2(along, bend.w)).inverse()).normalized()
		if tip.w < 0.0:
			tip = -tip
		var angle := tip.get_angle()
		if angle > 1.1:
			tip = Quaternion.IDENTITY.slerp(tip, 1.1 / angle)
		_place(hand, _turn[fore] * tip * twist)
		_place(_b("twist", s), _turn[fore] * Quaternion(axis, roll * 0.55))
		var toward_palm := _hand_frame[s].z
		for f: String in ["index", "middle", "ring"]:
			var c := now.curl[s] + (0.0 if h.state == Hunter.State.LISTEN else 0.05 * sin(_clock * 1.3 + f.length() * 1.7 + x))
			var i0 := _b(f + "0", s)
			var hinge := (_at[_b(f + "1", s)] - _at[i0]).normalized().cross(toward_palm).normalized()
			_place(i0, _turn[hand] * Quaternion(hinge, c * 0.8))
			_place(_b(f + "1", s), _turn[i0] * Quaternion(hinge, c * 1.25))
		var t0 := _b("thumb0", s)
		var t_hinge := (_at[_b("thumb1", s)] - _at[t0]).normalized().cross(toward_palm).normalized()
		_place(t0, _turn[hand] * Quaternion(t_hinge, now.curl[s] * 0.45))
		_place(_b("thumb1", s), _turn[t0] * Quaternion(t_hinge, now.curl[s] * 0.7))


## The gait. A cycle is two steps of STEP metres; while a foot is down it moves
## back exactly as fast as the ground does, so it never skates.
func _solve_legs(h: Hunter, cycle: float, fast: float) -> void:
	var duty := lerpf(0.60, 0.44, fast)
	var span := duty * STEP * 2.0
	var press := Vector2.ONE
	var spots: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
	var slope := Vector3.UP
	if h.is_on_floor():
		slope = h.global_basis.inverse() * h.get_floor_normal()
	var hips: int = _bone["hips"]
	for s in 2:
		var x := SIDE[s]
		var phase := fposmod(cycle + (0.0 if s == L else 0.5), 1.0)
		var z := 0.0
		var lift := 0.0
		var tip := 0.0                        # foot pitch: + toes up
		if phase < duty:
			var e := phase / duty
			z = (e - 0.5) * span
			tip = 0.22 * smoothstep(0.14, 0.0, e) - 0.70 * smoothstep(0.55, 1.0, e)
		else:
			var e := (phase - duty) / (1.0 - duty)
			z = (0.5 - e * e * (3.0 - 2.0 * e)) * span
			lift = sin(PI * e) * lerpf(0.055 if s == L else 0.035, 0.13, fast)
			tip = lerpf(-0.70, 0.22, smoothstep(0.0, 0.8, e))
		tip *= _walk
		var foot := now.foot[s] + Vector3(0.0, lift, z) * _walk
		foot.x = lerpf(foot.x, x * 0.085, _walk * 0.7)
		var level := Quaternion(Vector3.UP, -x * now.knee_out * 0.4)
		# Rolling over the ball of the foot raises the heel; the ball itself stays
		# exactly where it was put down.
		if tip < 0.0:
			var ball := _at[_b("toe", s)] - _at[_b("foot", s)]
			foot += level * (ball - Quaternion(Vector3.RIGHT, tip) * ball)
		else:
			foot.y += tip * 0.03
		foot.y -= (slope.x * foot.x + slope.z * foot.z) / maxf(slope.y, 0.5)
		var leg := _b("leg", s)
		var ankle := _b("foot", s)
		_pos[leg] = _pos[hips] + _turn[hips] * (_at[leg] - _at[hips])
		_limb(leg, _b("shin", s), ankle, foot, Vector3(x * now.knee_out, now.knee_up, -1.0))
		_turn[ankle] = level * Quaternion(Vector3.RIGHT, tip)
		_place(_b("toe", s), level * Quaternion(Vector3.RIGHT, maxf(tip, tip * 0.15)))
		spots[s] = Vector2(foot.x, foot.z - 0.06)
		press[s] = clampf(1.0 - (foot.y - 0.094) * 7.0, 0.15, 1.0)
	_blob_mat.set_shader_parameter("foot_l", spots[L])
	_blob_mat.set_shader_parameter("foot_r", spots[R])
	_blob_mat.set_shader_parameter("press", press)
	var low := smoothstep(0.88, 0.25, now.hips.y)
	_blob_mat.set_shader_parameter("body", Vector3(0.0, now.hips.z * 0.6 - 0.16 * low, lerpf(0.44, 0.66, low)))
	_blob_mat.set_shader_parameter("strength", lerpf(0.62, 0.8, low))
	if slope.y > 0.5:
		var fw := (Vector3.FORWARD - slope * slope.dot(Vector3.FORWARD)).normalized()
		_blob.basis = Basis(fw.cross(slope).normalized(), slope, -fw)


## Two bones to a point, the middle joint pushed towards `pole`.
func _limb(a: int, b: int, c: int, target: Vector3, pole: Vector3) -> void:
	var l1 := _at[a].distance_to(_at[b])
	var l2 := _at[b].distance_to(_at[c])
	var from := _pos[a]
	var to := target - from
	var d := clampf(to.length(), absf(l1 - l2) + 0.05, (l1 + l2) * 0.997)
	var dir := to.normalized()
	var side := pole - dir * pole.dot(dir)
	side = side.normalized() if side.length_squared() > 1e-6 else dir.cross(Vector3.RIGHT).normalized()
	var along := (d * d + l1 * l1 - l2 * l2) / (2.0 * d)
	var mid := from + dir * along + side * sqrt(maxf(l1 * l1 - along * along, 0.0))
	var end := from + dir * d
	# The same frames in the rest pose, which is always a little bent.
	var r_dir := (_at[c] - _at[a]).normalized()
	var r_out := _at[b] - _at[a]
	var r_bend := r_dir.cross((r_out - r_dir * r_out.dot(r_dir)).normalized())
	var bend := dir.cross(side)
	_turn[a] = (_frame(mid - from, bend) * _frame(_at[b] - _at[a], r_bend).transposed()).get_rotation_quaternion()
	_pos[b] = mid
	_turn[b] = (_frame(end - mid, bend) * _frame(_at[c] - _at[b], r_bend).transposed()).get_rotation_quaternion()
	_pos[c] = end


func _write() -> void:
	for i in _turn.size():
		var p := _parent[i]
		if p < 0:
			skeleton.set_bone_pose_position(i, _to_skeleton * _pos[i])
			skeleton.set_bone_pose_rotation(i, (_to_skeleton.basis.get_rotation_quaternion() * _turn[i] * _rest[i]).normalized())
		else:
			skeleton.set_bone_pose_rotation(i, ((_turn[p] * _rest[p]).inverse() * _turn[i] * _rest[i]).normalized())


## Where a joint is now, in the hunter's space.
func joint(bone: String) -> Vector3:
	return _pos[_bone[bone]]
