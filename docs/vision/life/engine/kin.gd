class_name Kin
extends Node3D
## Something that grew by itself: a body out of the life simulation, moved by rules and not by clips.
##
## There is one of these for every shape: two legs or four, six arms, half of somebody else on its back. It reads the bones it
## was born with, finds out what it stands on, and walks with that. Feet and the hands it walks on stay planted; everything it
## does not need for walking has a will of its own.
## Faces +Z in its own space (as the bodies were made).

const SKIN := preload("res://src/shaders/kin_skin.gdshader")
const HAIR := preload("res://src/shaders/kin_hair.gdshader")

var about: Dictionary
var skeleton: Skeleton3D
var body: MeshInstance3D
var stance := "stand"
var height := 1.7

var look_at_point := Vector3.INF      # world: what its heads turn to
var reach_for := Vector3.INF          # world: what its free hands go out to
var reach := 0.0                      # 0..1
var speed := 0.0                      # metres a second, as it really moves
var unrest := 1.0                     # how much the spare limbs move
var jaw_open := 0.25
var limp := 0.35
var ground := 0.0

var _n := 0
var _names: Array[String] = []
var _ix := {}
var _parent := PackedInt32Array()
var _p0 := PackedVector3Array()
var _q: Array[Quaternion] = []
var _p := PackedVector3Array()
var _own: Array[Quaternion] = []          # this frame's own turn of each bone, on top of its parent's
var _kids: Array[PackedInt32Array] = []   # everything that hangs on a bone, in order
var _phase := 0.0
var _t := 0.0
var _noise := FastNoiseLite.new()
var _seed := 0.0
var _legs: Array[Dictionary] = []
var _arms: Array[Dictionary] = []         # {a, b, c, side, walks, off, z, graft}
var _fingers: Array[Dictionary] = []
var _heads: Array[Dictionary] = []
var _halves: Array[Dictionary] = []
var _turn: Array[Quaternion] = []         # the heads, eased
var _stride := 0.6
var _hold: Array[float] = []
var _last := Vector3.INF
var _legl := 0.8
var _step_cb := Callable()


static func load_kin(path: String, who: String) -> Kin:
	var k := Kin.new()
	k._build(path, who)
	return k


func _build(path: String, who: String) -> void:
	name = who
	about = JSON.parse_string(FileAccess.get_file_as_string(path + who + ".json"))
	var raw := FileAccess.get_file_as_bytes(path + who + ".bin")
	var d: Dictionary = about.data
	var f := func(k: String) -> PackedFloat32Array: return raw.slice(int(d[k][0]), int(d[k][0]) + int(d[k][1]) * 4).to_float32_array()
	var i := func(k: String) -> PackedInt32Array: return raw.slice(int(d[k][0]), int(d[k][0]) + int(d[k][1]) * 4).to_int32_array()
	stance = about.stance
	height = about.height
	_seed = float(hash(who) % 1000)
	_noise.seed = hash(who)
	_noise.frequency = 1.0
	_noise.fractal_octaves = 2
	skeleton = Skeleton3D.new()
	add_child(skeleton)
	_n = about.bones.size()
	for b: Array in about.bones:
		var at := Vector3(b[2][0], b[2][1], b[2][2])
		var j := skeleton.add_bone(String(b[0]).replace(":", "_") + "_%d" % _names.size())
		_names.append(b[0])
		if not _ix.has(b[0]): _ix[b[0]] = j
		_parent.append(int(b[1]))
		_p0.append(at)
		_own.append(Quaternion.IDENTITY)
		_q.append(Quaternion.IDENTITY)
		_kids.append(PackedInt32Array())
	_p = _p0.duplicate()
	for j in _n:
		var par := _parent[j]
		if par >= 0: skeleton.set_bone_parent(j, par)
		skeleton.set_bone_rest(j, Transform3D(Basis.IDENTITY, _p0[j] - (_p0[par] if par >= 0 else Vector3.ZERO)))
	for j in _n:
		var a := j
		while a >= 0:
			if a != j: _kids[a].append(j)
			a = _parent[a]
	skeleton.reset_bone_poses()
	var skin := Skin.new()
	for j in _n: skin.add_bind(j, Transform3D(Basis.IDENTITY, -_p0[j]))
	var mesh := ArrayMesh.new()
	var st := []
	st.resize(Mesh.ARRAY_MAX)
	var vec := func(a: PackedFloat32Array) -> PackedVector3Array:
		var o := PackedVector3Array(); o.resize(a.size() / 3)
		for v in o.size(): o[v] = Vector3(a[v * 3], a[v * 3 + 1], a[v * 3 + 2])
		return o
	var uvs: PackedFloat32Array = f.call("uv")
	var uv := PackedVector2Array(); uv.resize(uvs.size() / 2)
	for v in uv.size(): uv[v] = Vector2(uvs[v * 2], uvs[v * 2 + 1])
	st[Mesh.ARRAY_VERTEX] = vec.call(f.call("pos"))
	st[Mesh.ARRAY_NORMAL] = vec.call(f.call("nor"))
	st[Mesh.ARRAY_TEX_UV] = uv
	st[Mesh.ARRAY_BONES] = i.call("bone")
	st[Mesh.ARRAY_WEIGHTS] = f.call("wt")
	st[Mesh.ARRAY_INDEX] = i.call("tri")
	var tool := SurfaceTool.new()
	tool.create_from_arrays(st)
	tool.generate_tangents()
	tool.commit(mesh)
	mesh.surface_set_material(0, _skin_material(path + who))
	if d.has("hpos"):
		var hp: PackedVector3Array = vec.call(f.call("hpos"))
		var hu: PackedFloat32Array = f.call("huv")
		var hb: PackedInt32Array = i.call("hbone")
		var h := []
		h.resize(Mesh.ARRAY_MAX)
		var hn := PackedVector3Array(); var h2 := PackedVector2Array(); var bo := PackedInt32Array(); var we := PackedFloat32Array(); var co := PackedColorArray()
		for v in hp.size():
			hn.append((hp[v] - _p0[hb[v]]).normalized())
			h2.append(Vector2(hu[v * 3], hu[v * 3 + 1]))
			co.append(Color(fmod(hu[v * 3 + 2] * 0.618, 1.0), 0, 0))
			bo.append_array([hb[v], 0, 0, 0]); we.append_array([1.0, 0.0, 0.0, 0.0])
		h[Mesh.ARRAY_VERTEX] = hp; h[Mesh.ARRAY_NORMAL] = hn; h[Mesh.ARRAY_TEX_UV] = h2; h[Mesh.ARRAY_COLOR] = co; h[Mesh.ARRAY_BONES] = bo; h[Mesh.ARRAY_WEIGHTS] = we; h[Mesh.ARRAY_INDEX] = i.call("htri")
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, h)
		var hm := ShaderMaterial.new()
		hm.shader = HAIR
		hm.set_shader_parameter(&"tint", Vector3(about.haircol[0], about.haircol[1], about.haircol[2]))
		mesh.surface_set_material(1, hm)
	body = MeshInstance3D.new()
	body.mesh = mesh
	body.skin = skin
	body.layers = 4
	body.extra_cull_margin = 2.0
	skeleton.add_child(body)
	body.skeleton = body.get_path_to(skeleton)
	_read_limbs()


func _skin_material(stem: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SKIN
	for k: String in ["color", "normal", "surface"]:
		var img := Image.load_from_file(stem + "_" + k + ".jpg")
		img.generate_mipmaps()
		m.set_shader_parameter(k + "_tex", ImageTexture.create_from_image(img))
	return m


func _bone(n: String) -> int:
	return _ix.get(n, -1)


func _read_limbs() -> void:
	var rootz := _p0[0].z
	for s in 2:
		var tag: String = ["L", "R"][s]
		_legs.append({a = _bone("upperleg01." + tag), b = _bone("lowerleg01." + tag), c = _bone("foot." + tag), side = s, off = 0.5 * s})
	var z := (_p0[_legs[0].c].z + _p0[_legs[1].c].z) * 0.5
	for l in _legs:
		l.home = Vector3(_p0[l.c].x, _p0[l.c].y, z)
	_legl = _p0[_legs[0].a].distance_to(_p0[_legs[0].b]) + _p0[_legs[0].b].distance_to(_p0[_legs[0].c])
	var az := (_p0[_bone("wrist.L")].z + _p0[_bone("wrist.R")].z) * 0.5
	for s in 2:
		var tag: String = ["L", "R"][s]
		var a := {a = _bone("upperarm01." + tag), b = _bone("lowerarm01." + tag), c = _bone("wrist." + tag), side = s, graft = -1}
		a.walks = stance != "stand" or _p0[a.c].y < 0.12 * float(about.scale)
		a.off = [0.72, 0.22][s] if stance != "crawl" else 0.5 * s
		a.home = Vector3(_p0[a.c].x, _p0[a.c].y, az)
		_arms.append(a)
		_add_fingers("", tag, s, _arms.size() - 1)
	for g in about.grafts.size():
		var gr: Dictionary = about.grafts[g]
		var pre := "g%d:" % g
		if gr.part == "arm" or gr.part == "half":
			for s in 2:
				var tag: String = ["L", "R"][s]
				if _bone(pre + "wrist." + tag) < 0: continue
				var a := {a = _bone(pre + "upperarm01." + tag), b = _bone(pre + "lowerarm01." + tag), c = _bone(pre + "wrist." + tag), side = s, graft = g}
				a.walks = _p0[a.c].y < 0.1 * float(about.scale) + 0.02
				a.off = fmod(0.37 * (g + 1) + 0.5 * s, 1.0)
				a.home = _p0[a.c]
				_arms.append(a)
				_add_fingers(pre, tag, s, _arms.size() - 1)
		if gr.part == "half":
			_halves.append({root = int(gr.base), spines = [_bone(pre + "spine03"), _bone(pre + "spine02"), _bone(pre + "spine01")], seed = 31.0 * g})
	for h: Dictionary in about.faces:
		var hb := int(h.head)
		var chain := [hb]
		var par := _parent[hb]
		while par >= 0 and chain.size() < 3 and String(_names[par]).contains("neck"):
			chain.push_front(par)
			par = _parent[par]
		_heads.append({chain = chain, head = hb, jaw = int(h.jaw), fwd = Vector3(h.fwd[0], h.fwd[1], h.fwd[2]), up = Vector3(h.up[0], h.up[1], h.up[2]), seed = 17.0 * _heads.size()})
		_turn.append(Quaternion.IDENTITY)
	for a in _arms: _hold.append(0.0)
	_stride = clampf(_legl * (0.8 if stance == "stand" else 0.55), 0.18, 1.1)


func _add_fingers(pre: String, tag: String, s: int, arm: int) -> void:
	var w := _p0[_bone(pre + "wrist." + tag)]
	var across := _p0[_bone(pre + "finger2-1." + tag)] - _p0[_bone(pre + "finger5-1." + tag)]
	for k in range(1, 6):
		var a := _bone(pre + "finger%d-1.%s" % [k, tag])
		var b := _bone(pre + "finger%d-2.%s" % [k, tag])
		var c := _bone(pre + "finger%d-3.%s" % [k, tag])
		var along := (_p0[b] - _p0[a]).normalized()
		var back := across.cross(_p0[_bone(pre + "finger3-1." + tag)] - w).normalized() * (1.0 if s == 0 else -1.0)
		_fingers.append({a = a, b = b, c = c, axis = along.cross(-back).normalized(), k = k, arm = arm})


func _wave(speed_: float, lane: float) -> float:
	return _noise.get_noise_2d(_t * speed_ + _seed, lane * 13.7 + _seed) * 1.8


func _fk(list: PackedInt32Array) -> void:
	for j in list:
		var par := _parent[j]
		_q[j] = _q[par] * _own[j]
		_p[j] = _p[par] + _q[par] * (_p0[j] - _p0[par])


## Two bones to a place, the joint between them kept on the side it is on.
func _ik(a: int, b: int, c: int, to: Vector3, pole: Vector3, end := Quaternion(0, 0, 0, 0)) -> void:
	var l1 := _p0[a].distance_to(_p0[b])
	var l2 := _p0[b].distance_to(_p0[c])
	var way := to - _p[a]
	var dist := clampf(way.length(), absf(l1 - l2) + 0.01, (l1 + l2) * 0.997)
	var dir := way.normalized()
	var x := (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
	var h := sqrt(maxf(0.0, l1 * l1 - x * x))
	var side := pole - dir * pole.dot(dir)
	if side.length() < 1e-4: side = Vector3.UP - dir * dir.y
	var mid := _p[a] + dir * x + side.normalized() * h
	var tip := _p[a] + dir * dist
	_q[a] = Quaternion((_q[a] * (_p0[b] - _p0[a])).normalized(), (mid - _p[a]).normalized()) * _q[a]
	_own[b] = Quaternion.IDENTITY
	_p[b] = mid
	_q[b] = _q[a]
	_q[b] = Quaternion((_q[b] * (_p0[c] - _p0[b])).normalized(), (tip - mid).normalized()) * _q[b]
	_p[c] = tip
	_q[c] = _q[b] * _own[c] if end.length_squared() < 0.5 else end
	for j in _kids[a]:
		if j == b or j == c: continue
		var par := _parent[j]
		_q[j] = _q[par] * _own[j]
		_p[j] = _p[par] + _q[par] * (_p0[j] - _p0[par])


## The phase of one foot: how far along its step it is, and how high.
func _foot(off: float, lift: float, stride: float, go: float) -> Vector3:
	var ph := fposmod(_phase + off, 1.0)
	var duty := 0.62
	if ph < duty:
		return Vector3(0.0, 0.0, lerpf(0.5, -0.5, ph / duty) * stride) * go
	var s := (ph - duty) / (1.0 - duty)
	return Vector3(0.0, sin(s * PI) * lift, lerpf(-0.5, 0.5, s * s * (3.0 - 2.0 * s)) * stride) * go


func animate(delta: float) -> void:
	_t += delta
	var go := clampf(speed / 0.35, 0.0, 1.0)
	_phase = fposmod(_phase + speed * delta * 0.62 / _stride, 1.0)
	var inv := global_transform.affine_inverse()
	var scale_ := float(about.scale)
	for j in _n: _own[j] = Quaternion.IDENTITY
	# the trunk: it rocks over whichever foot carries, sags on the bad side, breathes
	var beat := _phase * TAU
	var breath := sin(_t * 1.7 + _seed)
	var bob := (-absf(sin(beat)) * 0.03 - maxf(0.0, sin(beat)) * 0.05 * limp) * _legl * go
	var sway := sin(beat + 0.6) * 0.045 * _legl * go
	_p[0] = _p0[0] + Vector3(sway + _wave(0.25, 1.0) * 0.012, bob + breath * 0.004 * scale_, 0.0)
	_q[0] = Quaternion.from_euler(Vector3(_wave(0.3, 2.0) * 0.03, sin(beat) * 0.10 * go + _wave(0.2, 3.0) * 0.04, -sin(beat + 0.4) * 0.07 * go - 0.05 * limp * maxf(0.0, sin(beat)) * go))
	var sp := ["spine05", "spine04", "spine03", "spine02", "spine01"]
	for k in sp.size():
		var j := _bone(sp[k])
		if j > 0:
			_own[j] = Quaternion.from_euler(Vector3(breath * 0.008 + _wave(0.35, 5.0 + k) * 0.03 * unrest, -sin(beat - 0.3 * k) * 0.035 * go, sin(beat - 0.25 * k) * 0.025 * go + _wave(0.28, 11.0 + k) * 0.025 * unrest))
	for h in _halves:
		for k in 3:
			if h.spines[k] >= 0:
				_own[h.spines[k]] = Quaternion.from_euler(Vector3(_wave(0.42, h.seed + k), _wave(0.37, h.seed + 4 + k), _wave(0.33, h.seed + 8 + k)) * 0.16 * unrest)
	# hands that are free: every one at its own pace
	for n in _arms.size():
		var a := _arms[n]
		var lane := 40.0 + n * 7.0
		var swing := 0.0
		if a.graft < 0 and not a.walks:
			swing = sin(beat + (PI if a.side == 0 else 0.0)) * 0.16 * go
		var w := unrest * (0.34 if a.graft >= 0 else 0.10)
		_own[a.a] = Quaternion.from_euler(Vector3(_wave(0.38, lane) * w + swing, _wave(0.31, lane + 1) * w, _wave(0.35, lane + 2) * w))
		_own[a.b] = Quaternion.from_euler(Vector3(_wave(0.5, lane + 3) * w * 1.2 - absf(swing) * 0.4, _wave(0.44, lane + 4) * w, 0.0))
		_own[a.c] = Quaternion.from_euler(Vector3(_wave(0.6, lane + 5), _wave(0.55, lane + 6), _wave(0.5, lane + 7)) * w * 1.3)
	for q in _fingers:
		var a := _arms[q.arm]
		var c: float = (0.10 + 0.32 * _wave(0.9, 90.0 + q.arm * 3.0 + q.k * 0.13)) * unrest if not a.walks else 0.0
		c = lerpf(c, -0.10 + 0.22 * _wave(1.4, 60.0 + q.arm + q.k * 0.2), _hold[q.arm])
		var turn := Quaternion(q.axis, c)
		_own[q.a] = turn; _own[q.b] = turn; _own[q.c] = turn
	# jaws
	for h in _heads:
		var ax: Vector3 = h.up.cross(h.fwd).normalized()
		_own[h.jaw] = Quaternion(ax, 0.10 * (jaw_open * 3.0 - 0.6) + 0.10 * _wave(0.8, 200.0 + h.seed) + 0.03 * breath)
	_fk(_kids[0])
	# heads, one bone after the other, each a little of the way
	for n in _heads.size():
		var h := _heads[n]
		var want := Quaternion.IDENTITY
		var from: Vector3 = (_q[_parent[h.chain[0]]] * h.fwd).normalized()
		var to := from
		if look_at_point.is_finite():
			to = (inv * look_at_point - _p[h.head]).normalized()
		to = (to + Vector3(_wave(0.5, 300.0 + h.seed), _wave(0.45, 310.0 + h.seed), 0.0) * (0.16 if n == 0 else 0.4)).normalized()
		var ang := from.angle_to(to)
		if ang > 0.01 and ang < 3.1:
			want = Quaternion(from.cross(to).normalized(), minf(ang, 1.25 if n == 0 else 0.9))
		var tick := 1.0 if _wave(1.3, 400.0 + h.seed) > (-0.1 if n > 0 else -0.6) else 0.08          # it does not follow smoothly: it stops, then is there
		_turn[n] = _turn[n].slerp(want, clampf(delta * 3.4 * tick, 0.0, 1.0))
		var part := Quaternion.IDENTITY.slerp(_turn[n], 1.0 / h.chain.size())
		for b: int in h.chain:
			_q[b] = part * _q[b]
			for j in _kids[b]:
				var par := _parent[j]
				_q[j] = _q[par] * _own[j]
				_p[j] = _p[par] + _q[par] * (_p0[j] - _p0[par])
	# what carries it
	for l in _legs:
		var lift := _legl * (0.16 if stance == "stand" else 0.22) * (1.0 - 0.6 * limp * (1.0 if l.side == 0 else 0.0))
		var at: Vector3 = l.home + _foot(l.off, lift, _stride * (1.0 - 0.25 * limp * (1.0 if l.side == 0 else 0.0)), go)
		at.z += (_p0[l.c].z - l.home.z) * (1.0 - go)
		var knee := _p0[l.b] - (_p0[l.a] + _p0[l.c]) * 0.5
		if knee.length() < 0.03: knee = Vector3(0.0, 0.0, 1.0)
		var heel := fposmod(_phase + l.off, 1.0)
		var tip := (clampf((heel - 0.45) / 0.2, 0.0, 1.0) - clampf((heel - 0.72) / 0.2, 0.0, 1.0)) * 0.5 * go
		_ik(l.a, l.b, l.c, at, _q[0] * knee, Quaternion(Vector3.RIGHT, tip) if stance != "crawl" else Quaternion.IDENTITY)
	for n in _arms.size():
		var a := _arms[n]
		var bend := _p0[a.b] - (_p0[a.a] + _p0[a.c]) * 0.5
		if bend.length() < 0.02: bend = Vector3(0.0, 0.0, -1.0)
		if a.walks:
			var at: Vector3 = a.home + _foot(a.off, _legl * 0.2, _stride * (1.6 if stance == "crawl" else 1.0), go)
			if a.graft < 0: at.z += (_p0[a.c].z - a.home.z) * (1.0 - go)
			_ik(a.a, a.b, a.c, at, _q[0] * bend, Quaternion.IDENTITY)
			continue
		# reaching: not all at once, and not all of them mean it
		var eager := clampf(reach * 1.5 - 0.5 * fposmod(0.61 * n, 1.0), 0.0, 1.0) if reach_for.is_finite() else 0.0
		_hold[n] = move_toward(_hold[n], eager, delta * 0.8)
		if _hold[n] > 0.001:
			var k := _hold[n] * _hold[n] * (3.0 - 2.0 * _hold[n])
			var len := _p0[a.a].distance_to(_p0[a.b]) + _p0[a.b].distance_to(_p0[a.c])
			var goal := inv * reach_for + Vector3(_wave(0.6, 500.0 + n), _wave(0.7, 510.0 + n), _wave(0.5, 520.0 + n)) * 0.16
			var off := goal - _p[a.a]
			goal = _p[a.a] + off.normalized() * minf(off.length(), len * (0.86 + 0.08 * _wave(0.6, 530.0 + n)))
			_ik(a.a, a.b, a.c, _p[a.c].lerp(goal, k), _q[a.a] * bend + Vector3(0.0, -0.05, 0.0))
	for j in _n:
		var par := _parent[j]
		if par < 0:
			skeleton.set_bone_pose(j, Transform3D(Basis(_q[j]), _p[j]))
		else:
			var iq := _q[par].inverse()
			skeleton.set_bone_pose_rotation(j, iq * _q[j])
			skeleton.set_bone_pose_position(j, iq * (_p[j] - _p[par]))


## Goes on towards a place, turning as it goes. Stops and starts, as something with a bad leg does.
func walk_to(to: Vector3, pace: float, delta: float) -> bool:
	var off := to - global_position
	off.y = 0.0
	if off.length() < 0.12:
		speed = move_toward(speed, 0.0, delta * 1.5)
		return true
	var yaw := atan2(off.x, off.z)
	rotation.y = rotate_toward(rotation.y, yaw, delta * 1.3)
	var want := pace * (0.65 + 0.35 * sin(_phase * TAU * 2.0 + 0.8)) * (1.0 if _wave(0.45, 700.0) > -0.55 else 0.15)
	speed = lerpf(speed, want, clampf(delta * 5.0, 0.0, 1.0))
	global_position += global_basis.z.normalized() * speed * delta
	return false
