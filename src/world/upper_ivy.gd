class_name UpperIvy
extends RefCounted
## Ivy that came over the broken edge of the roof and pours into the upper hall: the
## corridor's leaf and shader (HeroIvy), grown here at load time from a seed of its own.
## It hangs where there was something to hang from: the torn rim, the bars that still
## cross the hole, the top of the east wall; and it has crept out over the boards.

const GROUP := &"upper_ivy"
const STEP := 0.03
const NEAR := 2.8            ## Folded leaves up to here, measured to the middle of a clump,
const CELL := 2.6
const FAR := 0.8             ## and this share of them, two triangles each, from there on.
const SHADE := 0.35          ## What throws the shadow of them all.
const SKY := Vector3(8.22, 6.42, 6.30)       # the opening in the roof (tools/models/upper.py)
const HALF := Vector2(1.62, 1.28)
const WALL_X := 10.09

static var _rng := RandomNumberGenerator.new()
static var _clumps: Dictionary = {}          # Vector2i -> Array of HeroIvy records, one per leaf
static var _stems: SurfaceTool


static func build(b: Building) -> void:
	if b.for_baking:        # leaves move, so the baked light must not know them
		return
	var plant := load(HeroIvy.DATA) as HeroIvy
	if plant == null:
		return
	_rng.seed = 8206
	_clumps.clear()
	_stems = SurfaceTool.new()
	_stems.begin(Mesh.PRIMITIVE_TRIANGLES)
	_grow()
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	var stem := ShaderMaterial.new()
	stem.shader = HeroIvy.STEM
	stem.set_shader_parameter(&"bark_tex", Mats.tex("bark_brown_02", "diff"))
	stem.set_shader_parameter(&"bark_normal", Mats.tex("bark_brown_02", "nor_gl"))
	for m: ShaderMaterial in [blade, stem]:
		m.set_shader_parameter(&"sway", HeroIvy.SWAY)
		Mats._plants.append([m, HeroIvy.SWAY])
	var near := HeroIvy._near_mesh(table)
	var far := HeroIvy._far_mesh(table)
	b._zone = &"upper"
	for cell: Vector2i in _clumps:
		var rows: Array = _clumps[cell]
		if rows.size() < 12:
			continue
		var floats := PackedFloat32Array()
		for row: PackedFloat32Array in rows:
			floats.append_array(row)
		var at := _middle(cell)
		var room := AABB(Vector3(-1.5, -2.6, -1.5), Vector3(3.0, 4.0, 3.0))
		var shade := HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, SHADE), blade, at, room, 0.0, 0.0)
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		for mmi in [HeroIvy._show(b, near, floats, blade, at, room, 0.0, NEAR), HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, FAR), blade, at, room, NEAR, 0.0), shade]:
			mmi.remove_from_group(HeroIvy.GROUP)      # the corridor counts its own
			mmi.add_to_group(GROUP)
	var mi := MeshInstance3D.new()
	if Edition.light():
		# With simpler versions for a distance, which a mesh built here does not get by itself.
		_stems.index()
		var levels := ImporterMesh.new()
		levels.add_surface(Mesh.PRIMITIVE_TRIANGLES, _stems.commit_to_arrays())
		levels.generate_lods(25.0, 60.0, [])
		mi.mesh = levels.get_mesh()
		mi.lod_bias = 0.22
	else:
		mi.mesh = _stems.commit()
	mi.name = "stems"
	mi.material_override = stem
	mi.layers = Building.PLANT_LAYER
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(mi)
	_clumps.clear()


static func _middle(cell: Vector2i) -> Vector3:
	return Vector3(cell.x * CELL + CELL * 0.5, 5.2, cell.y * CELL + CELL * 0.5)


static func _r(lo: float, hi: float) -> float:
	return _rng.randf_range(lo, hi)


static func _wild(s: float) -> Vector3:
	return Vector3(_rng.randfn(0.0, s), _rng.randfn(0.0, s), _rng.randfn(0.0, s))


## A point on the torn rim, `back` metres behind it.
static func _rim(a: float, back: float) -> Vector3:
	var c := absf(cos(a)) / HALF.x
	var s := absf(sin(a)) / HALF.y
	var r := pow(pow(c, 2.8) + pow(s, 2.8), -1.0 / 2.8) + back
	return Vector3(SKY.x + cos(a) * r, SKY.y, SKY.z + sin(a) * r)


static func _grow() -> void:
	# Heavy where the soil on the roof is deep, nearly bare in between: [angle, spread, shoots, longest].
	for mass: Array in [[0.35, 0.30, 13, 1.7], [1.95, 0.24, 11, 1.25], [2.75, 0.16, 5, 0.7], [3.55, 0.26, 12, 1.55], [5.25, 0.34, 15, 2.05], [4.55, 0.10, 4, 0.8], [1.10, 0.12, 4, 0.9]]:
		var phase := _r(0.0, TAU)
		for i: int in mass[2]:
			var a: float = mass[0] + _rng.randfn(0.0, mass[1] * 0.6)
			var from := _rim(a, _r(0.10, 0.45))
			var over := _rim(a, -0.03)
			var path := PackedVector3Array([from + Vector3.UP * _r(0.0, 0.05)])
			_walk(path, over + Vector3.UP * _r(0.0, 0.03))
			var length: float = mass[3] * (1.0 if i == 0 else pow(_r(0.15, 0.95), 1.15))
			_hang(path, length)
			_dress(path, phase + _rng.randfn(0.0, 0.15), 0.95, 1.0)
	# Two bars cross the hole from side to side; shoots went out along them and dropped.
	for i in 7:
		var x := SKY.x + _r(-1.3, 1.2)
		var at := Vector3(x, 6.19, SKY.z + 0.55) if i % 2 == 0 else Vector3(SKY.x - 0.62, 6.03, SKY.z + _r(-0.8, 0.9))
		var path := PackedVector3Array([at])
		_hang(path, _r(0.35, 1.15))
		_dress(path, _r(0.0, TAU), 0.85, 1.0)
	# Down the east wall, one layer over the other, thickest by the hole.
	for i in 24:
		var z := clampf(6.0 + _rng.randfn(0.0, 0.85), 4.85, 7.75)
		var full := exp(-pow((z - 5.6) / 1.0, 2.0))
		var path := PackedVector3Array([Vector3(WALL_X - _r(0.02, 0.06), 6.19, z)])
		var long := _r(0.35, 0.8) + 1.9 * full * _r(0.35, 1.0)
		_cling(path, minf(long, 0.75) if z > 6.0 and z < 7.5 else long)      # clear of the apartment's door
		_dress(path, _r(0.0, TAU), 0.88, 0.8)
	# Out over the boards round the lower hole, and a few ends that found the edge.
	for i in 6:
		var a := _r(1.7, 5.6)
		var out := Vector3(cos(a), 0.0, sin(a))
		var p := Vector3(7.85, 0.0, 6.3) + Vector3(out.x * 1.12, 0.0, out.z * 0.95)
		p.y = Building.UP + 0.022
		var way := (out.cross(Vector3.UP) * (1.0 if i % 2 == 0 else -1.0) + out * _r(0.0, 0.5)).normalized()
		var path := PackedVector3Array([p])
		for j in int(_r(12, 30)):
			way = (way + Vector3(_rng.randfn(0.0, 0.22), 0.0, _rng.randfn(0.0, 0.22))).normalized()
			path.append(path[-1] + way * STEP + Vector3.UP * (Building.UP + _r(0.016, 0.028) - path[-1].y))
		_dress(path, _r(0.0, TAU), 0.75, 0.9, true)


static func _walk(path: PackedVector3Array, to: Vector3) -> void:
	var from := path[-1]
	var n := maxi(2, int(from.distance_to(to) / STEP))
	for i in n:
		path.append(from.lerp(to, float(i + 1) / n) + _wild(0.004))


## Under its own weight: stiff where it leaves, then plumb, with a slow twist.
static func _hang(path: PackedVector3Array, length: float) -> void:
	var p := path[-1]
	var d := (p - path[-2]).normalized() if path.size() > 1 else Vector3.DOWN
	var flex := _r(0.05, 0.13)
	var turn := _r(0.0, TAU)
	var rate := _r(9.0, 20.0) * (1.0 if _rng.randf() < 0.5 else -1.0)
	var drift := Vector3(_rng.randfn(0.0, 0.05), 0.0, _rng.randfn(0.0, 0.05))
	for i in int(length / STEP):
		var run := i * STEP
		var want := (Vector3.DOWN + Vector3(cos(turn + rate * run), 0.0, sin(turn + rate * run)) * 0.15 + drift + (_wild(0.13) if _rng.randf() < 0.14 else Vector3.ZERO)).normalized()
		if length - run < 0.14:
			want = (want + Vector3(0.0, 0.8, 0.0) * (0.14 - length + run) / 0.14).normalized()
		d = d.lerp(want, 1.0 - exp(-STEP / flex)).normalized()
		p += d * STEP
		path.append(p)


## Down a wall it has hold of.
static func _cling(path: PackedVector3Array, length: float) -> void:
	var p := path[-1]
	var lean := _rng.randfn(0.0, 0.25)
	for i in int(length / STEP):
		lean = lerpf(lean, _rng.randfn(0.0, 0.5), 0.12)
		p += Vector3(0.0, -1.0, lean).normalized() * STEP
		p.x = WALL_X - 0.035 - 0.02 * sin(i * 0.31 + lean)
		path.append(p)


## Leaves by turns left and right, smaller and paler towards the tip, and the stem itself.
static func _dress(path: PackedVector3Array, phase: float, lush: float, light: float, flat := false) -> void:
	var top := path[0].y
	var run := (path.size() - 1) * STEP
	var base := minf(_r(0.050, 0.074), 0.036 + 0.038 * minf(run / 0.5, 1.0))
	var side := 1.0 if _rng.randf() < 0.5 else -1.0
	var facing := _r(0.0, TAU)
	var at := _r(0.0, 0.03)
	var thread := _r(0.03, 0.12) * minf(run / 0.5, 1.0)
	while at < run - thread:
		var i := mini(int(at / STEP), path.size() - 2)
		var node := path[i].lerp(path[i + 1], at / STEP - i)
		var along := (path[i + 1] - path[i]).normalized()
		var left := run - at
		var size := clampf(base * (0.32 + 0.68 * smoothstep(0.0, 0.40, left)) * exp(_rng.randfn(0.0, 0.17)), 0.013, 0.088)
		at += size * _r(0.46, 0.76) + 0.004
		side = -side
		if _rng.randf() > lush:
			continue
		var lamp := (SKY + Vector3(0.0, 1.8, 0.0) - node).normalized()
		var turn := facing + at * 1.6
		var face := (Vector3(cos(turn), 0.15, sin(turn)) * 0.75 + lamp * 0.42 + Vector3.UP * 0.20 + _wild(0.24)).normalized()
		if node.x > WALL_X - 0.12:
			face = (Vector3.LEFT * 0.9 + lamp * 0.35 + _wild(0.26)).normalized()
		var out := along.cross(face)
		out = out.normalized() * side if out.length() > 0.1 else _wild(1.0).normalized()
		var tip := Vector3.DOWN * 0.85 + out * 0.55 + _wild(0.20)
		if flat:
			face = (Vector3.UP * 0.85 + lamp * 0.3 + _wild(0.28)).normalized()
			out = along.cross(Vector3.UP).normalized() * side
			tip = out + along * 0.4 + _wild(0.18)
		if absf(tip.normalized().dot(face)) > 0.92:
			tip += out
		tip = (tip - face * tip.dot(face)).normalized()
		var turned := Basis(tip.cross(face), tip, face)
		var stalk := size * _r(0.55, 1.3)
		var foot := node + (out * 0.55 + face * 0.62 + Vector3.UP * 0.18) * stalk
		var young := maxf(1.0 - smoothstep(0.02, 0.30, left), _r(0.0, 0.25)) * _r(0.4, 0.8)
		var pick := _rng.randf()
		var kind := 0
		if size < 0.027 or (young > 0.75 and size < 0.045):
			kind = 3
		elif pick < 0.035:
			kind = 6
		elif pick < 0.075:
			kind = 7
		elif pick < 0.15:
			kind = 5
		elif pick < 0.27:
			kind = 4
		else:
			kind = [0, 0, 1, 2, 2][_rng.randi() % 5]
		var cell := Vector2i(int(foot.x / CELL), int(foot.z / CELL))
		var o := foot - _middle(cell)
		var hold := turned.transposed() * (node - foot) / size
		var row := PackedFloat32Array([turned.x.x * size, turned.y.x * size, turned.z.x * size, o.x, turned.x.y * size, turned.y.y * size, turned.z.y * size, o.y,
			turned.x.z * size, turned.y.z * size, turned.z.z * size, o.z, hold.x, hold.y, hold.z, light * _r(0.65, 1.0),
			kind + minf(young, 0.95), 0.0 if flat else maxf(top - node.y, 0.0), phase, _r(0.62, 1.02)])
		if not _clumps.has(cell):
			_clumps[cell] = []
		(_clumps[cell] as Array).append(row)
	_tube(path, 0.0026 if run > 0.7 else 0.0019, 0.0007, phase, flat)


static func _tube(path: PackedVector3Array, r0: float, r1: float, phase: float, flat: bool) -> void:
	var rings: Array[PackedVector3Array] = []
	for i in range(0, path.size(), 2):
		var d := (path[mini(i + 1, path.size() - 1)] - path[maxi(i - 1, 0)]).normalized()
		var u := d.cross(Vector3(0.31, 0.2, 0.93)).normalized()
		var v := d.cross(u)
		var r := lerpf(r0, r1, float(i) / path.size())
		rings.append(PackedVector3Array([path[i], u * r, (-0.5 * u + 0.87 * v) * r, (-0.5 * u - 0.87 * v) * r]))
	var bark := Color(0.075, 0.055, 0.036)
	for i in rings.size() - 1:
		for k in 3:
			for c: Array in [[i, k], [i, (k + 1) % 3], [i + 1, k], [i, (k + 1) % 3], [i + 1, (k + 1) % 3], [i + 1, k]]:
				var ring := rings[c[0]]
				_stems.set_normal(ring[1 + c[1]].normalized())
				_stems.set_color(bark.lerp(Color(0.085, 0.10, 0.045), float(c[0]) / rings.size()))
				_stems.set_uv(Vector2(float(c[1]) / 3.0, c[0] * STEP * 2.0 * 8.0))
				_stems.set_uv2(Vector2(0.0 if flat else maxf(path[0].y - ring[0].y, 0.0), phase))
				_stems.set_tangent(Plane(0, 1, 0, 1))
				_stems.add_vertex(ring[0] + ring[1 + c[1]])
