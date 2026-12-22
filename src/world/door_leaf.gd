class_name DoorLeaf
extends RefCounted
## Joinery: a four-panel door the way one is put together. Two stiles and a
## muntin run up it, three rails across, and in each opening sits a raised panel
## behind a moulding. The same boards make a drawer.
##
## Vertex colour tells the paint what a scan cannot: red is how exposed an edge
## is (where paint goes first), green how deep in a corner (where dirt stays),
## blue whether the grain runs across, alpha a tone for each board.

const PAINT := preload("res://src/shaders/door.gdshader")

const STILE := 0.115
const MUNTIN := 0.1
const TOP_RAIL := 0.12
const LOCK_RAIL := [0.9, 1.1]      # from, to
const BOTTOM_RAIL := 0.25
const GAP := 0.008                 # under the door, so it can sag without digging in
const LEVER_HEIGHT := 1.0
## From the edge of an opening inwards: [distance, depth below the face, exposed, dirt].
## It starts deeper than the boards' eased edges, or light shows through the joint.
const MOULDING := [[0.0, 0.0028, 0.7, 0.1], [0.005, 0.0038, 0.75, 0.0], [0.013, 0.0085, 0.35, 0.35], [0.019, 0.0145, 0.0, 1.0],
	[0.032, 0.0145, 0.0, 0.8], [0.072, 0.006, 0.55, 0.12], [0.078, 0.0055, 0.25, 0.05]]

const COLORS := {
	&"door": Color(0.29, 0.345, 0.29),
	&"door_pale": Color(0.47, 0.455, 0.385),
}

static var _mats: Dictionary = {}     # paint colour, iron, puff -> material


## Dress a hinged body with a panelled leaf, its hinges and its handles.
## `seed` offsets the paint so no two doors have let go of it in the same places.
static func dress(d: Draggable, size: Vector3, mat: StringName, seed: float, tones: Array) -> void:
	var leaf := MeshInstance3D.new()
	leaf.name = "Leaf"
	leaf.mesh = _leaf(size, tones)
	leaf.material_override = paint(mat)
	leaf.set_instance_shader_parameter(&"seed", seed)
	leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	d.add_child(leaf)
	# Its shadow is a plank's: every lamp draws that again, so it is only a box.
	var shade := MeshInstance3D.new()
	shade.name = "Shade"
	shade.mesh = _box(Vector3(size.x, size.y - GAP, size.z * 0.8))
	shade.position = Vector3(size.x * 0.5, (size.y + GAP) * 0.5, 0.0)
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	d.add_child(shade)
	var iron := MeshInstance3D.new()
	iron.name = "Iron"
	iron.mesh = _iron(size)
	iron.material_override = metal()
	iron.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF     # it lies flat on the leaf, which has one
	d.add_child(iron)
	var lever := MeshInstance3D.new()
	lever.name = "Lever"
	lever.mesh = _lever(size.z * 0.5)
	lever.material_override = metal()
	lever.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lever.position = Vector3(size.x - 0.062, LEVER_HEIGHT, 0.0)
	d.add_child(lever)
	d.levers.append(lever)


static func paint(mat: StringName) -> ShaderMaterial:
	if not _mats.has(mat):
		_mats[mat] = Mats._shader_mat(PAINT, {
			"peel_tex": Mats.tex("wood_peeling_paint_weathered", "diff"), "peel_normal": Mats.tex("wood_peeling_paint_weathered", "nor_gl"),
			"paint": COLORS.get(mat, COLORS[&"door"]),
		})
	return _mats[mat]


## Steel that was plated once: dull, brown in the pits, bright where hands went.
static func metal() -> ShaderMaterial:
	if not _mats.has(&"iron"):
		_mats[&"iron"] = Mats._prop("rusty_metal_sheet", {"tint": Color(0.4, 0.4, 0.39), "tex_size": 0.42, "metallic": 0.75, "roughness_scale": 0.62, "grime": 0.7, "fade": 0.72})
	return _mats[&"iron"]


## Plaster dust shaken out of the frame: soft clouds that sink and thin out.
static func puff(amount: int, extents: Vector3, speed: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = amount
	p.lifetime = 2.2
	p.one_shot = true
	p.explosiveness = 0.92
	p.emitting = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = extents
	p.direction = Vector3.DOWN
	p.spread = 70.0
	p.initial_velocity_min = speed * 0.2
	p.initial_velocity_max = speed
	p.damping_min = 0.5
	p.damping_max = 1.1
	p.gravity = Vector3(0.0, -0.32, 0.0)
	p.angle_min = 0.0
	p.angle_max = 360.0
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.5
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.3))
	grow.add_point(Vector2(0.3, 0.8))
	grow.add_point(Vector2(1.0, 1.0))
	p.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.08, 0.45, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0.55), Color(1, 1, 1, 0)])
	p.color_ramp = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(0.2, 0.2)
	quad.material = _puff_mat()
	p.mesh = quad
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


static func _puff_mat() -> Material:
	if not _mats.has(&"puff"):
		var ball := Gradient.new()
		ball.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		ball.colors = PackedColorArray([Color(1, 1, 1, 0.8), Color(1, 1, 1, 0.3), Color(1, 1, 1, 0)])
		var tex := GradientTexture2D.new()
		tex.gradient = ball
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(0.98, 0.5)
		tex.width = 64
		tex.height = 64
		var m := StandardMaterial3D.new()
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = Color(0.74, 0.7, 0.62, 0.2)
		m.albedo_texture = tex
		m.vertex_color_use_as_albedo = true
		m.roughness = 1.0
		m.metallic_specular = 0.0
		_mats[&"puff"] = m
	return _mats[&"puff"]


# ---------------------------------------------------------------- the leaf

static func _leaf(size: Vector3, tones: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := size.x
	var h := size.y - 0.004
	var half := size.z * 0.5
	var mid := w * 0.5
	var in0 := STILE
	var in1 := w - STILE
	var tone := func(i: int) -> float: return tones[i % tones.size()]
	# Stiles run the full height; rails sit between them, the muntin between rails.
	board(st, Vector3(0.0, GAP, -half), Vector3(in0, h, half), false, tone.call(0))
	board(st, Vector3(in1, GAP, -half), Vector3(w, h, half), false, tone.call(1))
	var lower := half - 0.0006     # shrunk a hair below the stiles, so the joints read
	board(st, Vector3(in0, h - TOP_RAIL, -lower), Vector3(in1, h, lower), true, tone.call(2))
	board(st, Vector3(in0, LOCK_RAIL[0], -lower), Vector3(in1, LOCK_RAIL[1], lower), true, tone.call(3))
	board(st, Vector3(in0, GAP, -lower), Vector3(in1, BOTTOM_RAIL, lower), true, tone.call(4))
	for span: Array in [[BOTTOM_RAIL, LOCK_RAIL[0]], [LOCK_RAIL[1], h - TOP_RAIL]]:
		var m0 := mid - MUNTIN * 0.5
		var m1 := mid + MUNTIN * 0.5
		board(st, Vector3(m0, span[0], -lower), Vector3(m1, span[1], lower), false, tone.call(1 + int(span[0] > 0.5) * 2))
		_panel(st, Vector2(in0, span[0]), Vector2(m0, span[1]), lower, tone.call(0))
		_panel(st, Vector2(m1, span[0]), Vector2(in1, span[1]), lower, tone.call(4))
	st.index()
	return st.commit()


## A sawn board, its long edges eased and a little worn. `across`: grain along X.
static func board(st: SurfaceTool, a: Vector3, b: Vector3, across: bool, tone: float) -> void:
	const EASE := 0.0024
	const BAND := 0.016
	var grain := 1.0 if across else 0.0
	for s: float in [-1.0, 1.0]:
		var z := b.z if s > 0.0 else a.z
		# [inset, depth, exposed] rings from the edge inwards.
		_rings(st, Vector2(a.x, a.y), Vector2(b.x, b.y), z, s, [[0.0, EASE, 1.0, 0.25], [EASE, 0.0, 0.85, 0.0], [BAND, 0.0, 0.12, 0.0]], grain, tone)
	var z0 := a.z + EASE
	var z1 := b.z - EASE
	var col := Color(0.7, 0.2, grain, tone)
	_quad(st, [Vector3(a.x, a.y, z0), Vector3(b.x, a.y, z0), Vector3(b.x, a.y, z1), Vector3(a.x, a.y, z1)], Vector3.DOWN, [col, col, col, col])
	_quad(st, [Vector3(a.x, b.y, z0), Vector3(b.x, b.y, z0), Vector3(b.x, b.y, z1), Vector3(a.x, b.y, z1)], Vector3.UP, [col, col, col, col])
	_quad(st, [Vector3(a.x, a.y, z0), Vector3(a.x, b.y, z0), Vector3(a.x, b.y, z1), Vector3(a.x, a.y, z1)], Vector3.LEFT, [col, col, col, col])
	_quad(st, [Vector3(b.x, a.y, z0), Vector3(b.x, b.y, z0), Vector3(b.x, b.y, z1), Vector3(b.x, a.y, z1)], Vector3.RIGHT, [col, col, col, col])


static func _panel(st: SurfaceTool, a: Vector2, b: Vector2, half: float, tone: float) -> void:
	for s: float in [-1.0, 1.0]:
		_rings(st, a, b, half * s, s, MOULDING, 0.0, tone)


## Mitred frames nested inside a rectangle, closed by a flat middle. Each ring
## is [distance in from the edge, depth below `z`, exposed, dirt].
static func _rings(st: SurfaceTool, a: Vector2, b: Vector2, z: float, side: float, rings: Array, grain: float, tone: float) -> void:
	var loops: Array = []
	var cols: Array = []
	for r: Array in rings:
		var i: float = r[0]
		var d := z - side * float(r[1])
		loops.append([Vector3(a.x + i, a.y + i, d), Vector3(b.x - i, a.y + i, d), Vector3(b.x - i, b.y - i, d), Vector3(a.x + i, b.y - i, d)])
		cols.append(Color(r[2], r[3], grain, tone))
	var face := Vector3(0.0, 0.0, side)
	for k in loops.size() - 1:
		for e in 4:
			var f := (e + 1) % 4
			_quad(st, [loops[k][e], loops[k][f], loops[k + 1][f], loops[k + 1][e]], face, [cols[k], cols[k], cols[k + 1], cols[k + 1]])
	var last: Array = loops[loops.size() - 1]
	var c: Color = cols[cols.size() - 1]
	_quad(st, last, face, [c, c, c, c])


## `toward` is roughly the way it faces; the real normal and the winding follow.
static func _quad(st: SurfaceTool, p: Array, toward: Vector3, cols: Array) -> void:
	var n := ((p[2] as Vector3) - (p[0] as Vector3)).cross((p[3] as Vector3) - (p[1] as Vector3)).normalized()
	var order := [0, 2, 1, 0, 3, 2]     # clockwise seen from the front
	if n.dot(toward) < 0.0:
		n = -n
		order = [0, 1, 2, 0, 2, 3]
	for i: int in order:
		st.set_color(cols[i])
		st.set_normal(n)
		st.add_vertex(p[i])


# ---------------------------------------------------------------- the iron

static func _add(st: SurfaceTool, mesh: Mesh, xf: Transform3D) -> void:
	st.append_from(mesh, 0, xf)


static func _box(size: Vector3) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = size
	return m


static func _rod(radius: float, length: float, end: float = -1.0, sides: int = 10) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.bottom_radius = radius
	m.top_radius = radius if end < 0.0 else end
	m.height = length
	m.radial_segments = sides
	m.rings = 0
	return m


## Hinges, kick plates, handle plates with their keyholes, and the bolt.
static func _iron(size: Vector3) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := size.z * 0.5
	# Knuckles stand proud on the side it opens to.
	for y: float in [0.24, 1.02, size.y - 0.26]:
		_add(st, _rod(0.0085, 0.096), Transform3D(Basis.IDENTITY, Vector3(0.004, y, -half - 0.005)))
		for tip: float in [-1.0, 1.0]:
			_add(st, _rod(0.0065, 0.012, 0.003, 8), Transform3D(Basis(Vector3.RIGHT, 0.0 if tip > 0.0 else PI), Vector3(0.004, y + tip * 0.054, -half - 0.005)))
		_add(st, _box(Vector3(0.036, 0.092, 0.0025)), Transform3D(Basis.IDENTITY, Vector3(0.024, y, -half - 0.0008)))
	var x := size.x - 0.062
	for s: float in [-1.0, 1.0]:
		# A plate where a thousand years of shoes went, and four screws in it.
		_add(st, _box(Vector3(size.x - 0.07, 0.19, 0.0024)), Transform3D(Basis.IDENTITY, Vector3(size.x * 0.5, 0.122, s * (half + 0.0012))))
		var out := Basis(Vector3.RIGHT, s * PI * 0.5)
		for sx: float in [0.06, size.x - 0.06]:
			for sy: float in [0.045, 0.2]:
				_add(st, _rod(0.0055, 0.003, 0.0035, 6), Transform3D(out, Vector3(sx, sy, s * (half + 0.0038))))
		_add(st, _box(Vector3(0.044, 0.215, 0.0044)), Transform3D(Basis.IDENTITY, Vector3(x, LEVER_HEIGHT - 0.045, s * (half + 0.0022))))
		_add(st, _rod(0.0165, 0.007, 0.0135, 14), Transform3D(out, Vector3(x, LEVER_HEIGHT, s * (half + 0.0075))))
		_add(st, _rod(0.0095, 0.004, 0.0085, 10), Transform3D(out, Vector3(x, LEVER_HEIGHT - 0.085, s * (half + 0.006))))
		for sy: float in [0.052, -0.142]:
			_add(st, _rod(0.0045, 0.003, 0.003, 6), Transform3D(out, Vector3(x, LEVER_HEIGHT + sy, s * (half + 0.0055))))
	# The lock case in the free edge, and the bolt that catches.
	_add(st, _box(Vector3(0.003, 0.17, 0.022)), Transform3D(Basis.IDENTITY, Vector3(size.x + 0.0008, LEVER_HEIGHT - 0.03, 0.0)))
	_add(st, _box(Vector3(0.011, 0.02, 0.011)), Transform3D(Basis.IDENTITY, Vector3(size.x + 0.005, LEVER_HEIGHT, 0.0)))
	return st.commit()


## Both handles on one spindle, turning about their own origin.
static func _lever(half: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: float in [-1.0, 1.0]:
		var z := s * (half + 0.047)
		_add(st, _rod(0.0078, 0.05), Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0.0, 0.0, s * (half + 0.024))))
		var knee := SphereMesh.new()
		knee.radius = 0.0098
		knee.height = 0.0196
		knee.radial_segments = 8
		knee.rings = 4
		_add(st, knee, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, z)))
		# The grip: two tapering lengths with a slight droop, towards the hinge side.
		var flat := Basis.IDENTITY.scaled(Vector3(1.0, 1.0, 0.72))
		_add(st, _rod(0.0092, 0.064, 0.0078), Transform3D(flat * Basis(Vector3.BACK, PI * 0.5 + 0.05), Vector3(-0.032, -0.0016, z)))
		_add(st, _rod(0.0078, 0.054, 0.0088), Transform3D(flat * Basis(Vector3.BACK, PI * 0.5 + 0.17), Vector3(-0.0895, -0.0078, z)))
		_add(st, knee, Transform3D(Basis.IDENTITY.scaled(Vector3(0.9, 0.9, 0.65)), Vector3(-0.116, -0.0124, z)))
	return st.commit()


# ---------------------------------------------------------------- a drawer

## The tray: a moulded front standing proud of a plain box.
static func drawer_box(width: float, depth: float, height: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := width * 0.5
	var side := height * 0.75
	board(st, Vector3(-w - 0.015, 0.0, -0.015), Vector3(w + 0.015, height, 0.009), true, 0.5)
	_rings(st, Vector2(-w + 0.012, 0.027), Vector2(w - 0.012, height - 0.027), 0.009, 1.0,
			[[0.0, -0.0006, 0.6, 0.6], [0.004, -0.006, 1.0, 0.0], [0.016, -0.007, 0.2, 0.0]], 1.0, 0.7)
	board(st, Vector3(-w, 0.0, -depth), Vector3(w, 0.02, -0.015), true, 0.3)
	board(st, Vector3(-w - 0.01, 0.0, -depth), Vector3(-w + 0.006, side, -0.015), false, 0.4)
	board(st, Vector3(w - 0.006, 0.0, -depth), Vector3(w + 0.01, side, -0.015), false, 0.6)
	board(st, Vector3(-w, 0.0, -depth - 0.008), Vector3(w, side, -depth + 0.008), true, 0.2)
	st.index()
	return st.commit()


## A bail pull: two posts and the bar that hangs between them.
static func drawer_pull(height: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var y := height * 0.55
	_add(st, _box(Vector3(0.15, 0.034, 0.003)), Transform3D(Basis.IDENTITY, Vector3(0.0, y, 0.0175)))
	for s: float in [-1.0, 1.0]:
		_add(st, _rod(0.006, 0.026, 0.005, 8), Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(s * 0.052, y + 0.004, 0.03)))
		_add(st, _rod(0.0042, 0.022, 0.0042, 8), Transform3D(Basis.IDENTITY, Vector3(s * 0.052, y - 0.006, 0.041)))
	_add(st, _rod(0.0048, 0.112, 0.0048, 8), Transform3D(Basis(Vector3.BACK, PI * 0.5), Vector3(0.0, y - 0.017, 0.041)))
	return st.commit()
