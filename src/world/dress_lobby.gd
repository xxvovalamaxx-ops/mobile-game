class_name DressLobby
extends RefCounted
## The waiting room, fifty years on. Every mark in it has a cause.
##
## The skylight went first. Rain and seed came in under it: a birch, ferns and
## moss stand exactly where the light falls, on tiles the roots have lifted.
## Ivy found the same hole, crossed the ceiling and dropped over the balcony.
## Everywhere else is dry, dusty and much as it was left, by people who waited
## here longer than they had meant to.

const BIRCH := Vector3(5.3, 0.0, 11.0)
const HOLE := Rect2(3.0, 10.0, 3.0, 2.5)          # the skylight, seen from above
const POOL := Vector2(3.95, 10.95)                 # where the drip has worn a hollow
const LIGHT := Vector3(4.9, 8.5, 11.2)            # where everything green is trying to get to
const NORTH := 8.1                                # faces of the lobby's walls
const EAST := 8.9
const WEST := 0.1
const DESK_TOP := 1.035

static var _chair: ArrayMesh


## Loose triangles, gathered by material and drawn as one mesh each.
class Stock:
	class Bin:
		var v := PackedVector3Array()
		var n := PackedVector3Array()
		var uv := PackedVector2Array()
		var ix := PackedInt32Array()

	var bins: Dictionary = {}
	var rng: RandomNumberGenerator
	var noise := FastNoiseLite.new()

	func _init(r: RandomNumberGenerator) -> void:
		rng = r
		noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		noise.frequency = 0.9
		noise.seed = 4

	func bin(mat: StringName) -> Bin:
		if not bins.has(mat):
			bins[mat] = Bin.new()
		return bins[mat]

	func point(b: Bin, p: Vector3, n: Vector3, uv: Vector2 = Vector2.ZERO) -> void:
		b.v.append(p)
		b.n.append(n)
		b.uv.append(uv)

	## A flat face. Corners run clockwise as seen from the side that shows.
	func face(mat: StringName, corners: PackedVector3Array) -> void:
		var b := bin(mat)
		var first := b.v.size()
		var n := (corners[2] - corners[0]).cross(corners[1] - corners[0]).normalized()
		for c in corners:
			point(b, c, n)
		for i in range(1, corners.size() - 1):
			b.ix.append_array([first, first + i, first + i + 1])

	## A round bar along a path, its thickness given at every point.
	func tube(mat: StringName, pts: PackedVector3Array, radii: PackedFloat32Array, sides: int) -> void:
		var b := bin(mat)
		var first := b.v.size()
		var count := pts.size()
		var side := Vector3.ZERO
		for i in count:
			var t := (pts[mini(i + 1, count - 1)] - pts[maxi(i - 1, 0)]).normalized()
			if i == 0:
				side = t.cross(Vector3.RIGHT if absf(t.x) < 0.8 else Vector3.BACK)
			side = (side - t * side.dot(t)).normalized()
			var up := t.cross(side)
			for k in sides:
				var a := TAU * k / sides
				var out := side * cos(a) + up * sin(a)
				point(b, pts[i] + out * radii[i], out)
		for i in count - 1:
			for k in sides:
				var a := first + i * sides + k
				var c := first + i * sides + (k + 1) % sides
				b.ix.append_array([a, a + sides, c + sides, a, c + sides, c])

	## A flat broken piece: any outline (x, z, clockwise from above), some thickness.
	func slab(mat: StringName, xf: Transform3D, outline: PackedVector2Array, thick: float) -> void:
		var top := PackedVector3Array()
		var bottom := PackedVector3Array()
		for p in outline:
			top.append(xf * Vector3(p.x, thick * 0.5, p.y))
			bottom.append(xf * Vector3(p.x, -thick * 0.5, p.y))
		face(mat, top)
		for i in outline.size():
			var j := (i + 1) % outline.size()
			face(mat, [top[j], top[i], bottom[i], bottom[j]])

	## An outline nobody cut: a few corners at uneven distances.
	func shard(size: float, corners: int = 0) -> PackedVector2Array:
		var out := PackedVector2Array()
		var n := corners if corners > 0 else rng.randi_range(3, 5)
		var a := rng.randf() * TAU
		for i in n:
			out.append(Vector2.from_angle(a + TAU * (i + rng.randf_range(-0.28, 0.28)) / n) * size * rng.randf_range(0.6, 1.0))
		return out

	## A surface over a grid: `at` gives the point for (0..1, 0..1). Shows on both
	## sides if its material does. `cell` picks a picture from the 4 x 2 sheet.
	func sheet(mat: StringName, across: int, down: int, at: Callable, cell: int = 0) -> void:
		var b := bin(mat)
		var first := b.v.size()
		for i in down + 1:
			for j in across + 1:
				var s := float(j) / across
				var t := float(i) / down
				point(b, at.call(s, t), slope(at, s, t), Vector2((cell % 4 + lerpf(0.012, 0.988, s)) * 0.25, (cell / 4 + lerpf(0.012, 0.988, t)) * 0.5))
		for i in down:
			for j in across:
				var a := first + i * (across + 1) + j
				var c := a + across + 1
				b.ix.append_array([a, a + 1, c + 1, a, c + 1, c])

	func slope(at: Callable, s: float, t: float) -> Vector3:
		var ds: Vector3 = at.call(minf(s + 0.02, 1.0), t) - at.call(maxf(s - 0.02, 0.0), t)
		var dt: Vector3 = at.call(s, minf(t + 0.02, 1.0)) - at.call(s, maxf(t - 0.02, 0.0))
		return dt.cross(ds).normalized()

	## The same with a thickness: moulded plywood.
	func plate(mat: StringName, across: int, down: int, at: Callable, thick: float) -> void:
		var under := func(s: float, t: float) -> Vector3:
			return at.call(1.0 - s, t) - slope(at, 1.0 - s, t) * thick
		sheet(mat, across, down, at)
		sheet(mat, across, down, under)
		var rim := PackedVector2Array()
		for j in across:
			rim.append(Vector2(float(j) / across, 0.0))
		for i in down:
			rim.append(Vector2(1.0, float(i) / down))
		for j in across:
			rim.append(Vector2(1.0 - float(j) / across, 1.0))
		for i in down:
			rim.append(Vector2(0.0, 1.0 - float(i) / down))
		for i in rim.size():
			var p := rim[i]
			var q := rim[(i + 1) % rim.size()]
			face(mat, [at.call(q.x, q.y), at.call(p.x, p.y), under.call(1.0 - p.x, p.y), under.call(1.0 - q.x, q.y)])

	## A sheet of paper lying in the x/z plane of `xf`, its corners lifting.
	func paper(xf: Transform3D, size: Vector2, cell: int, curl: float = 0.02) -> void:
		var lift := [rng.randf() * curl, rng.randf() * curl, rng.randf() * curl, rng.randf() * curl]
		var bow := rng.randf_range(0.0, curl * 0.5)
		sheet(&"lobby_paper", 3, 3, func(s: float, t: float) -> Vector3:
			var x := s * 2.0 - 1.0
			var y := t * 2.0 - 1.0
			var corner: float = lift[(1 if x > 0.0 else 0) + (2 if y > 0.0 else 0)]
			return xf * Vector3(x * size.x * 0.5, 0.002 + corner * x * x * y * y + bow * x * x, y * size.y * 0.5), cell)

	func mesh(only: StringName = &"") -> ArrayMesh:
		var out := ArrayMesh.new()
		for mat: StringName in bins:
			if only != &"" and mat != only:
				continue
			var g := bin(mat)
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = g.v
			arrays[Mesh.ARRAY_NORMAL] = g.n
			arrays[Mesh.ARRAY_TEX_UV] = g.uv
			arrays[Mesh.ARRAY_INDEX] = g.ix
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			out.surface_set_material(out.get_surface_count() - 1, Mats.get_mat(mat))
		return out

	func flush(b: Building, quiet: Array) -> void:
		for mat: StringName in bins:
			var mi := MeshInstance3D.new()
			mi.name = String(mat)
			mi.mesh = mesh(mat)
			mi.material_override = Mats.get_mat(mat)
			if quiet.has(mat):
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			b._put(mi)
		bins.clear()


static func dress(b: Building) -> void:
	_materials()
	var rng := RandomNumberGenerator.new()
	rng.seed = 1047
	var st := Stock.new(rng)
	_skylight(b, st, rng)
	_island(b, st, rng)
	_birch(b, st, rng)
	_ivy_curtain(b, st, rng)
	_balcony(b, st)
	_desk(b, st, rng)
	_behind_the_desk(b, st, rng)
	_waiting(b, st, rng)
	_fittings(b, st)
	_who_stayed(b, st, rng)
	_air(b, rng)
	st.flush(b, [&"lobby_pane", &"lobby_glass", &"lobby_paper", &"lobby_scratch", &"lobby_moss"])


## Materials only this room needs, kept in the shared cache so that merged trim
## can ask for them by name too.
static func _materials() -> void:
	if Mats._cache.has(&"lobby_tile"):
		return
	var own := {
		&"lobby_tile": Mats._prop("worn_tile_floor", {"tint": Color(0.86, 0.88, 0.84), "tex_size": 2.4, "grime": 0.35}),
		&"lobby_plaster": Mats._prop("damaged_plaster", {"tint": Color(0.72, 0.73, 0.67), "tex_size": 1.7, "grime": 0.45}),
		&"lobby_rust": Mats._prop("rusty_metal_sheet", {"tint": Color(0.5, 0.42, 0.36), "tex_size": 0.7, "metallic": 0.3, "grime": 0.4}),
		&"lobby_steel": Mats._prop("rusty_metal_sheet", {"tint": Color(0.78, 0.8, 0.74), "tex_size": 0.9, "metallic": 0.35, "roughness_scale": 0.7, "grime": 0.35, "fade": 0.55}),
		&"lobby_varnish": Mats._prop("plywood", {"tint": Color(0.47, 0.35, 0.25), "tex_size": 0.55, "roughness_scale": 0.75, "grime": 0.8, "upright_grain": true}),
		&"lobby_ply": Mats._prop("plywood", {"tint": Color(0.52, 0.44, 0.34), "tex_size": 0.5, "roughness_scale": 0.8, "grime": 0.7}),
		&"lobby_laminate": Mats._prop("grey_plaster_02", {"tint": Color(0.5, 0.56, 0.48), "tex_size": 1.3, "roughness_scale": 0.55, "grime": 0.75, "normal_strength": 0.35}),
		&"lobby_cork": Mats._prop("grey_plaster_02", {"tint": Color(0.4, 0.33, 0.25), "tex_size": 0.3, "grime": 0.6}),
		&"lobby_birch": Mats._organic("birch_bark", {"tint": Color(0.86, 0.85, 0.8), "tex_size": 0.36, "moss_amount": 0.12, "moss_tint": Color(0.5, 0.55, 0.32), "roughness": 0.8}),
		&"lobby_moss": Mats._organic("bark_brown_02", {"tint": Color(0.34, 0.29, 0.22), "tex_size": 0.3, "moss_amount": 0.8, "moss_tint": Color(0.47, 0.52, 0.27), "roughness": 1.0}),
		&"lobby_glass": Mats.flat(Color(0.17, 0.22, 0.2), 0.06),
		&"lobby_dark": Mats.flat(Color(0.02, 0.021, 0.02), 0.32),
		&"lobby_wax": Mats.flat(Color(0.6, 0.54, 0.4), 0.5),
		&"lobby_scratch": Mats.flat(Color(0.42, 0.41, 0.34), 1.0),
	}
	var pane := StandardMaterial3D.new()
	pane.albedo_color = Color(0.32, 0.38, 0.32, 0.38)
	pane.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pane.cull_mode = BaseMaterial3D.CULL_DISABLED
	pane.roughness = 0.3
	pane.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED      # dirt with the sky behind it
	own[&"lobby_pane"] = pane
	var sheets := StandardMaterial3D.new()
	sheets.albedo_texture = load("res://assets/textures/papers/papers_diff.png")
	sheets.cull_mode = BaseMaterial3D.CULL_DISABLED
	own[&"lobby_paper"] = Mats.model(sheets, Color(0.62, 0.6, 0.54))
	own[&"lobby_sky"] = Mats._shader_mat(load("res://src/shaders/skyhole.gdshader") as Shader, {})
	own[&"lobby_shaft"] = Mats._shader_mat(load("res://src/shaders/skyshaft.gdshader") as Shader, {})
	Mats._cache.merge(own)


# ---------------------------------------------------------------- helpers

## Something to bump into that draws nothing itself.
static func _solid(b: Building, lo: Vector3, hi: Vector3) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = (lo + hi) * 0.5
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = hi - lo
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b.add_child(body)


## A smooth path through a few points, a new one about every `step` metres.
static func _path(through: Array, step: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in through.size() - 1:
		var p0: Vector3 = through[maxi(i - 1, 0)]
		var p1: Vector3 = through[i]
		var p2: Vector3 = through[i + 1]
		var p3: Vector3 = through[mini(i + 2, through.size() - 1)]
		var n := maxi(1, roundi(p1.distance_to(p2) / step))
		for k in n:
			out.append(p1.cubic_interpolate(p2, p0, p3, float(k) / n))
	out.append(through[through.size() - 1])
	return out


static func _taper(count: int, from: float, to: float, power: float = 1.0) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for i in count:
		out.append(lerpf(from, to, pow(float(i) / maxf(count - 1.0, 1.0), power)))
	return out


## One leaf growing from `at` along `dir`, its upper face towards `up`.
static func _leaf(b: Building, at: Vector3, dir: Vector3, up: Vector3, size: float, color: Color, cells: Array, sway: float, phase: float) -> void:
	var y := dir.normalized()
	var x := y.cross(up)
	if x.length() < 0.05:
		x = y.cross(Vector3.RIGHT)
	x = x.normalized()
	b._push_leaf(Basis(x, y, x.cross(y)).scaled_local(Vector3(size, size, 1.0)), at, color, b._cell(cells), sway, phase)


static func _wild(rng: RandomNumberGenerator, amount: float) -> Vector3:
	return Vector3(rng.randfn(0.0, amount), rng.randfn(0.0, amount), rng.randfn(0.0, amount))


## A small turned thing: a lamp foot, a candle. `profile` is radius, height.
static func _lathe(st: Stock, mat: StringName, at: Vector3, profile: Array, sides: int) -> void:
	var pts := PackedVector3Array()
	var radii := PackedFloat32Array()
	for i in profile.size():
		pts.append(at + Vector3.UP * ((profile[i] as Vector2).y + i * 0.0002))
		radii.append((profile[i] as Vector2).x)
	st.tube(mat, pts, radii, sides)


## Cut an outline in two along a line through `at`; keep the side `n` points to.
static func _cut(outline: PackedVector2Array, at: Vector2, n: Vector2) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in outline.size():
		var p := outline[i]
		var q := outline[(i + 1) % outline.size()]
		var dp := (p - at).dot(n)
		var dq := (q - at).dot(n)
		if dp >= 0.0:
			out.append(p)
		if (dp >= 0.0) != (dq >= 0.0):
			out.append(p.lerp(q, dp / (dp - dq)))
	return out


# ---------------------------------------------------------------- the roof

static func _skylight(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	var y := Building.TOP
	# The kerb, and round it the laths the rain has bared.
	for run: Array in [[Vector3(3.0, y, 10.0), Vector3(6.0, y, 10.0), Vector3.BACK], [Vector3(6.0, y, 12.5), Vector3(3.0, y, 12.5), Vector3.FORWARD],
			[Vector3(3.0, y, 12.5), Vector3(3.0, y, 10.0), Vector3.RIGHT], [Vector3(6.0, y, 10.0), Vector3(6.0, y, 12.5), Vector3.LEFT]]:
		var a: Vector3 = run[0]
		var c: Vector3 = run[1]
		var into: Vector3 = run[2]
		b._trim(a - Vector3.UP * 0.045 - into * 0.07, c + Vector3.UP * 0.2 + into * 0.03, &"lobby_rust")
		var along := (c - a).normalized()
		for i in int(a.distance_to(c) / 0.11):
			if rng.randf() < 0.4:
				continue
			var reach := rng.randf_range(0.15, 0.6)
			var spot := a + along * (i * 0.11 + 0.05) - into * (reach * 0.5 - rng.randf_range(-0.02, 0.1)) + Vector3.UP * rng.randf_range(-0.03, -0.012)
			b._trim_at(Transform3D(Basis(Vector3.UP, rng.randf_range(-0.07, 0.07)) * Basis(along, rng.randf_range(-0.05, 0.05)), spot),
				into.abs() * reach + along.abs() * 0.03 + Vector3.UP * 0.008, &"wood")
	var over := MeshInstance3D.new()
	var wide := QuadMesh.new()
	wide.size = Vector2(3.6, 3.1)
	over.name = "Sky"
	over.mesh = wide
	over.material_override = Mats.get_mat(&"lobby_sky")
	over.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	over.position = Vector3(4.5, y + 0.45, 11.25)
	over.rotation.x = PI * 0.5
	b._put(over)
	# Two glazing bars let go at one end and bent under their own weight.
	for bar: Array in [
			[Vector3(3.78, 6.24, 10.0), Vector3(3.79, 6.16, 10.5), Vector3(3.83, 5.86, 10.95), Vector3(3.9, 5.36, 11.2)],
			[Vector3(5.28, 6.24, 12.5), Vector3(5.3, 6.12, 11.95), Vector3(5.28, 5.78, 11.45), Vector3(5.2, 5.3, 11.2)]]:
		var pts := _path(bar, 0.12)
		st.tube(&"lobby_rust", pts, _taper(pts.size(), 0.024, 0.02), 4)
		for k in 3:
			# Splinters of glass still held by the putty.
			var i := rng.randi_range(2, pts.size() - 3)
			var along := (pts[i + 1] - pts[i]).normalized()
			var flat := along.cross(Vector3.UP).normalized() * (1.0 if k % 2 == 0 else -1.0)
			var w := rng.randf_range(0.08, 0.22)
			st.face(&"lobby_pane", [pts[i] - along * w * 0.7, pts[i] + flat * w, pts[i] + along * w * 0.8])
	# What is left of the panes: corners, mostly.
	var xs := [3.03, 3.78, 4.53, 5.28, 5.97]
	var zs := [10.03, 11.23, 12.47]
	for i in 4:
		for j in 2:
			for corner in 4:
				if rng.randf() < 0.62:
					continue
				var o := Vector3(xs[i] if corner % 2 == 0 else xs[i + 1], y + 0.115, zs[j] if corner < 2 else zs[j + 1])
				var u := Vector3((0.72 if corner % 2 == 0 else -0.72) * rng.randf_range(0.3, 1.0), 0, 0)
				var v := Vector3(0, 0, (1.15 if corner < 2 else -1.15) * rng.randf_range(0.15, 0.8))
				st.face(&"lobby_pane", [o, o + u, o + u * 0.62 + v * 0.2, o + u * 0.4 + v * 0.34, o + u * 0.24 + v * 0.75, o + v])
	# Rain still comes down the bent bar and into the puddle.
	b._drip(Vector3(3.9, 5.34, 11.2), &"lobby")

	# Under the hole: glass, crumbs of ceiling, the bars that came all the way.
	for i in 210:
		var p := Vector3(rng.randf_range(3.6, 5.5), 0.008, rng.randf_range(10.1, 11.7)) if i < 160 else Vector3(rng.randfn(4.5, 0.8), 0.008, rng.randfn(11.4, 0.6))
		var tilt := Basis(Vector3(rng.randf() - 0.5, 0, rng.randf() - 0.5).normalized(), rng.randf_range(0.0, 0.25))
		var flat := PackedVector3Array()
		for c in st.shard(0.012 + 0.045 * pow(rng.randf(), 2.5)):
			flat.append(p + tilt * Vector3(c.x, 0.0, c.y))
		st.face(&"lobby_glass", flat)
	for i in 80:
		# Ceiling falls from the edge of the hole, so it lies in a ring under it.
		var side := rng.randf() * TAU
		var p := Vector3(4.5 + cos(side) * 1.55 + rng.randfn(0.0, 0.2), 0.012, 11.25 + sin(side) * 1.3 + rng.randfn(0.0, 0.2))
		st.slab(&"lobby_plaster", Transform3D(Basis(Vector3(rng.randf() - 0.5, 0, rng.randf() - 0.5).normalized(), rng.randf_range(0.0, 0.25)) * Basis(Vector3.UP, rng.randf() * TAU), p),
			st.shard(0.02 + 0.09 * pow(rng.randf(), 2.6)), 0.02)
	for bar: Array in [[Vector3(5.75, 0.05, 11.9), Vector3(5.2, 0.06, 12.1), Vector3(4.75, 0.03, 12.0), Vector3(4.4, 0.02, 12.2)], [Vector3(5.95, 0.03, 10.3), Vector3(5.9, 0.12, 10.9), Vector3(5.98, 0.03, 11.6)]]:
		var pts := _path(bar, 0.16)
		st.tube(&"lobby_rust", pts, _taper(pts.size(), 0.022, 0.02), 4)
	# The wettest corner let go in one piece.
	for i in 26:
		var f := sqrt((i + 0.5) / 26.0)
		var a := i * 2.4
		var size := lerpf(0.26, 0.09, f) * rng.randf_range(0.8, 1.25)
		var p := Vector3(6.02 + cos(a) * f * 0.48, 0.19 * (1.0 - f) * rng.randf_range(0.6, 1.0) + 0.02, 12.32 + sin(a) * f * 0.42)
		st.slab(&"lobby_plaster", Transform3D(Basis(Vector3(rng.randf() - 0.5, 0.0, rng.randf() - 0.5).normalized(), rng.randf_range(0.05, 0.5)) * Basis(Vector3.UP, a), p), st.shard(size), rng.randf_range(0.022, 0.04))
	for i in 9:
		b._trim_at(Transform3D(Basis(Vector3.UP, rng.randf_range(0.0, PI)) * Basis(Vector3.BACK, rng.randf_range(-0.25, 0.25)), Vector3(6.0 + rng.randfn(0.0, 0.2), 0.13 + rng.randf() * 0.12, 12.3 + rng.randfn(0.0, 0.18))),
			Vector3(rng.randf_range(0.3, 0.75), 0.008, 0.03), &"wood")
	_solid(b, Vector3(5.75, 0.0, 12.05), Vector3(6.35, 0.4, 12.6))


# ---------------------------------------------------------------- the green island

## Soil the leaves turned into, moss on it, and the floor the roots broke.
static func _island(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	var rim := func(a: float) -> float:
		return 0.74 + 0.3 * st.noise.get_noise_2d(cos(a) * 0.9 + 7.0, sin(a) * 0.9)
	st.sheet(&"lobby_moss", 20, 5, func(s: float, t: float) -> Vector3:
		var a := -s * TAU            # this way round, so that it faces up
		var r: float = rim.call(a) * t
		var p := Vector3(BIRCH.x + cos(a) * r * 1.12, 0.0, BIRCH.z + sin(a) * r)
		p.y = 0.13 * pow(1.0 - t * t, 1.4) + 0.05 * (1.0 - t) * st.noise.get_noise_2d(p.x * 6.0, p.z * 6.0) + (0.006 if t < 0.99 else -0.01)
		return p)
	# The tiles are the floor's own, 60 cm square. Those round the roots have
	# cracked across and tipped up, highest towards the tree.
	for i in range(6, 11):
		for j in range(16, 21):
			var mid := Vector2(i + 0.5, j + 0.5) * 0.6
			var off := mid - Vector2(BIRCH.x, BIRCH.z)
			var far := off.length()
			if ((mid - POOL) / Vector2(0.95, 0.8)).length() < 1.0 or ((mid - Vector2(4.35, 10.15)) / Vector2(0.85, 0.6)).length() < 1.0:
				continue
			if far > 1.5 or (far > 1.05 and rng.randf() < 0.45) or mid.x > 5.75 and mid.y < 10.2:
				continue
			var square := PackedVector2Array([Vector2(-0.292, -0.292), Vector2(0.292, -0.292), Vector2(0.292, 0.292), Vector2(-0.292, 0.292)])
			var pieces := [square]
			for cut in (3 if far < 0.95 else rng.randi_range(1, 2)):
				var line := Vector2.from_angle(rng.randf() * TAU)
				var through := Vector2(rng.randf_range(-0.12, 0.12), rng.randf_range(-0.12, 0.12))
				var next := []
				for piece: PackedVector2Array in pieces:
					for side: float in [1.0, -1.0]:
						var part := _cut(piece, through + line * side * 0.004, line * side)
						if part.size() >= 3:
							next.append(part)
				pieces = next
			for piece: PackedVector2Array in pieces:
				if rng.randf() < 0.12:
					continue
				var c := Vector2.ZERO
				for p in piece:
					c += p / piece.size()
				var local := PackedVector2Array()
				for p in piece:
					local.append(p - c)
				var inward := Vector3(-off.x, 0.0, -off.y).normalized()
				var tip := (0.03 + 0.2 * rng.randf()) * clampf(1.6 - far, 0.15, 1.0)
				var turn := Basis(Vector3.UP.cross(inward).normalized(), -tip) * Basis(Vector3.UP, rng.randf_range(-0.06, 0.06))
				var high := 0.012 + tip * 0.17 + rng.randf() * 0.012
				st.slab(&"lobby_tile", Transform3D(turn, Vector3(mid.x + c.x, high, mid.y + c.y)), local, 0.034)
	# Moss follows the joints, where the water sits: small cushions in rows.
	for i in 40:
		var a := rng.randf() * TAU
		var r := 0.7 + absf(rng.randfn(0.0, 0.5))
		var at := Vector3(BIRCH.x - 0.15 + cos(a) * r, 0.0, BIRCH.z + 0.1 + sin(a) * r)
		var along := Vector3.RIGHT if rng.randf() < 0.5 else Vector3.BACK
		if along == Vector3.RIGHT:
			at.z = roundf(at.z / 0.6) * 0.6
		else:
			at.x = roundf(at.x / 0.6) * 0.6
		for k in rng.randi_range(4, 11):
			var c := at + along * rng.randfn(0.0, 0.16) + Vector3(rng.randfn(0.0, 0.022), 0.0, rng.randfn(0.0, 0.022))
			if c.x > 5.72 and c.z < 10.25:
				continue
			var wide := rng.randf_range(0.02, 0.062)
			var tall := wide * rng.randf_range(0.35, 0.6)
			st.sheet(&"lobby_moss", 6, 1, func(s: float, t: float) -> Vector3:
				var q := -s * TAU
				return c + Vector3(cos(q) * wide * t, 0.012 + tall * (1.0 - t), sin(q) * wide * t * 0.9))
	# Roots on their way out over the floor.
	for i in 8:
		var heading := i * TAU / 8.0 + rng.randf_range(-0.3, 0.3)
		var length := rng.randf_range(0.6, 1.35)
		var pts := PackedVector3Array([BIRCH + Vector3(cos(heading) * 0.03, 0.2, sin(heading) * 0.03)])
		var p := pts[0]
		var steps := ceili(length / 0.09)
		for k in steps:
			var s := float(k + 1) / steps
			heading += rng.randfn(0.0, 0.2)
			p += Vector3(cos(heading), 0.0, sin(heading)) * length / steps
			p.y = 0.15 * exp(-s * 2.6) + 0.018 * sin(s * 9.0 + i) - 0.004
			pts.append(p)
		st.tube(&"bark", pts, _taper(pts.size(), 0.026, 0.004, 0.7), 5)
	# Ferns in the wet, and nothing taller than the light allows.
	var beds: Dictionary = {}
	for f: Array in [[-0.46, 0.16, 1.5], [-0.3, -0.4, 1.25], [0.34, 0.27, 1.4], [0.33, -0.34, 1.3], [0.02, 0.48, 1.05], [0.04, -0.55, 1.1], [-0.68, -0.14, 0.85]]:
		var kind: String = Building.FERNS[rng.randi() % 4]
		if not beds.has(kind):
			beds[kind] = []
		(beds[kind] as Array).append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * float(f[2]) * rng.randf_range(0.92, 1.08)), BIRCH + Vector3(f[0], 0.05, f[1])))
	_ferns(b, beds)
	b._scatter("shrub_sorrel_01", Building.SORRELS, Rect2(4.6, 10.4, 1.4, 1.2), 0.06, 16, 1.4, 2.3)
	b._scatter("shrub_sorrel_01", Building.SORRELS, Rect2(3.7, 10.2, 2.1, 2.0), 0.0, 8, 1.1, 1.7)
	b._scatter("weed_plant_02", Building.WEEDS, Rect2(4.4, 10.3, 1.5, 1.4), 0.03, 4, 0.8, 1.2)


## Ferns straight under the sky need a deeper green than the ones that stand in
## the dark rooms, or they burn out.
static func _ferns(b: Building, beds: Dictionary) -> void:
	for kind: String in beds:
		var piece := Props.plant_piece("fern_02", kind, 0.45)
		if piece.is_empty():
			continue
		var spots: Array = beds[kind]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = piece.mesh
		mm.instance_count = spots.size()
		for i in spots.size():
			mm.set_instance_transform(i, (spots[i] as Transform3D) * (piece.xform as Transform3D))
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.material_override = Mats.plant("fern_02", Color(0.86, 0.94, 0.66))
		mmi.layers = Building.PLANT_LAYER
		b._put(mmi)


## A birch: the first tree to find any hole in any roof.
static func _birch(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = BIRCH + Vector3(0.04, 2.2, 0.0)
	var cs := CollisionShape3D.new()
	var shape := CylinderShape3D.new()
	shape.radius = 0.1
	shape.height = 4.4
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b.add_child(body)

	var trunk := _path([BIRCH + Vector3(0, 0.0, 0), BIRCH + Vector3(-0.03, 0.4, 0.0), BIRCH + Vector3(0.0, 1.2, 0.02), BIRCH + Vector3(0.11, 2.1, 0.03), BIRCH + Vector3(0.2, 3.1, 0.06),
		BIRCH + Vector3(0.19, 4.2, 0.12), BIRCH + Vector3(0.08, 5.3, 0.2), BIRCH + Vector3(-0.02, 6.3, 0.26), BIRCH + Vector3(-0.02, 7.2, 0.3)], 0.14)
	var radii := PackedFloat32Array()
	for p in trunk:
		radii.append(0.05 * pow(1.0 - p.y / 7.6, 0.8) + 0.03 * exp(-p.y / 0.12) + 0.003 * st.noise.get_noise_1d(p.y * 3.0))
	st.tube(&"lobby_birch", trunk, radii, 10)
	# Two more from the same root, thinner, still brown.
	var second := _path([BIRCH + Vector3(-0.06, 0.05, -0.04), BIRCH + Vector3(-0.16, 0.7, -0.08), BIRCH + Vector3(-0.2, 1.6, -0.12), BIRCH + Vector3(-0.24, 2.6, -0.06), BIRCH + Vector3(-0.2, 3.6, 0.04)], 0.14)
	st.tube(&"bark", second, _taper(second.size(), 0.02, 0.005), 6)
	var third := _path([BIRCH + Vector3(0.07, 0.05, -0.06), BIRCH + Vector3(0.2, 0.6, -0.12), BIRCH + Vector3(0.27, 1.3, -0.1), BIRCH + Vector3(0.3, 1.9, -0.04)], 0.14)
	st.tube(&"bark", third, _taper(third.size(), 0.013, 0.004), 5)

	var turn := rng.randf() * TAU
	for i in range(14, trunk.size() - 1):
		turn += 2.4
		if rng.randf() < 0.22:
			continue
		var h := trunk[i].y
		var length := (lerpf(0.5, 0.95, smoothstep(1.2, 3.6, h)) if h < 4.4 else lerpf(0.95, 0.5, (h - 4.4) / 2.8)) * rng.randf_range(0.7, 1.15)
		_bough(b, st, rng, trunk[i], Vector3(cos(turn), rng.randf_range(0.35, 0.95), sin(turn)), length, 0.004 + radii[i] * 0.2)
	for i in range(7, second.size()):
		turn += 2.4
		_bough(b, st, rng, second[i], Vector3(cos(turn), 0.7, sin(turn)), rng.randf_range(0.25, 0.5), 0.005)
	for i in range(4, third.size()):
		turn += 2.4
		_bough(b, st, rng, third[i], Vector3(cos(turn), 0.7, sin(turn)), rng.randf_range(0.2, 0.36), 0.004)


## A thin branch reaching for the hole, twigs to either side, leaves in ranks.
static func _bough(b: Building, st: Stock, rng: RandomNumberGenerator, from: Vector3, dir: Vector3, length: float, radius: float) -> void:
	var steps := maxi(3, ceili(length / 0.1))
	var pts := PackedVector3Array([from])
	var d := dir.normalized()
	var p := from
	var phase := from.y * 1.7
	for i in steps:
		var t := float(i + 1) / steps
		d = (d + (LIGHT - p).normalized() * 0.05 + Vector3.DOWN * 0.08 * t + _wild(rng, 0.08)).normalized()
		p += d * length / steps
		if p.y > Building.TOP - 0.1 and not HOLE.grow(-0.1).has_point(Vector2(p.x, p.z)):
			break
		pts.append(p)
		if t < 0.2:
			continue
		var side := d.cross(Vector3.UP).normalized() * (1.0 if i % 2 == 0 else -1.0)
		var out := (d * 0.8 + side + Vector3.DOWN * rng.randf_range(-0.15, 0.35)).normalized()
		var reach := rng.randf_range(0.06, 0.2) * (1.1 - 0.4 * t)
		var flat := out.cross(LIGHT - p).normalized()
		b._push_leaf(Basis(flat * 0.0045, out * reach, flat.cross(out)), p, Color(0.055, 0.04, 0.025), -1.0, 0.35, phase, 0.35)
		for k in 4:
			var tip := (out if k == 3 else (out * 0.7 + out.cross(Vector3.UP) * (1.0 if k % 2 == 0 else -1.0))) + Vector3.DOWN * rng.randf_range(0.15, 0.9)
			_leaf(b, p + out * reach * (0.35 + 0.22 * k), tip, Vector3.UP + _wild(rng, 0.35), rng.randf_range(0.045, 0.082),
				b._leaf_color(rng.randf() < 0.03) * Color(1.25, 1.2, 0.75), Building.IVY_CELLS, 0.35, phase + rng.randf() * 0.4)
	st.tube(&"bark", pts, _taper(pts.size(), radius, 0.002), 4)


# ---------------------------------------------------------------- the ivy

## One plant: in over the lip of the skylight, across the ceiling, and down in
## front of the balcony almost to the floor.
static func _ivy_curtain(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	const TOP_Y := 6.17
	const FLOOR_Y := 0.35
	var mid := 5.3
	# How wide the hanging part is at a height, 0 at the ceiling and 1 at its foot.
	var half := func(t: float) -> float:
		return lerpf(0.76, 0.32, pow(t, 1.35)) + 0.07 * st.noise.get_noise_1d(t * 6.0 + 30.0)
	var sag := func(t: float) -> float:
		return 0.1 * sin(t * 7.0) * (0.4 + t)
	# A dark thickness behind the leaves, so the wall does not show through.
	st.sheet(&"canopy", 6, 16, func(s: float, t: float) -> Vector3:
		var y := lerpf(TOP_Y, 1.5, t)
		var u := s * 2.0 - 1.0
		return Vector3(mid + sag.call(t * 0.8) + u * half.call(t * 0.8) * 0.72, y, 8.2 + 0.1 * (1.0 - u * u) + 0.05 * st.noise.get_noise_2d(u * 2.0, y * 1.6)))
	st.sheet(&"canopy", 6, 6, func(s: float, t: float) -> Vector3:
		var u := s * 2.0 - 1.0
		return Vector3(lerpf(5.0, mid, t) + u * lerpf(0.85, 0.45, t) * 0.75, TOP_Y - 0.02 - 0.09 * (1.0 - u * u), lerpf(10.02, 8.26, t)))
	for i in 4400:
		var t := rng.randf()
		var y := lerpf(TOP_Y + 0.02, FLOOR_Y, t)
		var u := clampf(rng.randfn(0.0, 0.52), -1.25, 1.25)
		# Down at its foot it is separate stems, not a curtain.
		if t > 0.62:
			u = roundf(u * 2.4) / 2.4 + rng.randfn(0.0, 0.1)
		var x: float = mid + sag.call(t) + u * half.call(t)
		var deep := rng.randf()
		var z := 8.17 + 0.05 + (0.17 * (1.0 - minf(u * u, 1.0)) + 0.05) * deep
		if absf(y - 3.15) < 0.35 or absf(y - 4.2) < 0.2:
			z += 0.05                 # out over the slab and the rail
		var out := Vector3(u * 0.7, 0.45, 1.0)
		_leaf(b, Vector3(x, y, z), Vector3(rng.randfn(u * 0.35, 0.35), -1.0, rng.randf_range(0.05, 0.6)), out + _wild(rng, 0.3), rng.randf_range(0.055, 0.098),
			b._leaf_color(rng.randf() < 0.025) * lerpf(0.55, 1.9, deep) * Color(0.85, 1.05, 0.85), Building.IVY_CELLS, 0.1 + 0.25 * t, x * 2.0)
	for i in 900:
		var t := rng.randf()
		var u := clampf(rng.randfn(0.0, 0.5), -1.3, 1.3)
		var at := Vector3(lerpf(5.0, mid, t) + u * lerpf(0.9, 0.55, t), TOP_Y - rng.randf_range(0.0, 0.13) * (1.2 - minf(u * u, 1.0)), lerpf(10.08, 8.2, t))
		_leaf(b, at, Vector3(rng.randfn(u * 0.5, 0.5), rng.randf_range(-0.9, -0.1), rng.randf_range(-1.0, 0.3)), Vector3.DOWN + _wild(rng, 0.3), rng.randf_range(0.055, 0.095),
			b._leaf_color(rng.randf() < 0.03) * 1.7, Building.IVY_CELLS, 0.08, at.x)
	# The old stems that carry it.
	for i in 5:
		var u := -0.8 + i * 0.4
		var stem := _path([Vector3(4.95 + u * 0.8, 6.5, 10.15), Vector3(4.97 + u * 0.8, 6.14, 9.95), Vector3(mid + u * 0.5, 6.1, 8.5), Vector3(mid + u * 0.5, 5.8, 8.24), Vector3(mid + u * 0.42 + 0.05, 4.3, 8.26),
			Vector3(mid + u * 0.34, 3.2, 8.27), Vector3(mid + u * 0.3 - 0.06, 2.0, 8.16), Vector3(mid + u * 0.3 + rng.randf_range(-0.1, 0.1), 0.0, 8.14)], 0.2)
		for k in range(1, stem.size() - 1):
			stem[k] += _wild(rng, 0.014)
		st.tube(&"bark", stem, _taper(stem.size(), 0.02, 0.009), 5)
	for i in 16:
		var u := rng.randf_range(-1.0, 1.0)
		b._strand(Vector3(mid + u * 0.5, rng.randf_range(1.6, 3.1), 8.24), rng.randf_range(0.5, 1.4), false)
	# At the hole itself a few new shoots hang in the light.
	for run: Array in [[Vector3(3.04, TOP_Y, 10.05), Vector3(3.5, TOP_Y, 10.05), 12, 2.4], [Vector3(3.04, TOP_Y, 10.05), Vector3(3.04, TOP_Y, 11.0), 14, 1.9], [Vector3(4.6, TOP_Y, 10.03), Vector3(5.95, TOP_Y, 10.03), 26, 1.0],
			[Vector3(5.95, TOP_Y, 10.1), Vector3(5.95, TOP_Y, 11.2), 16, 1.3]]:
		b._drape(run[0], run[1], run[2], run[3])
	for i in 260:
		var side := rng.randf()
		var at := Vector3(3.02 - absf(rng.randfn(0.0, 0.16)), TOP_Y - rng.randf() * 0.05, 10.0 + side * 1.4) if i % 2 == 0 else Vector3(5.98 + absf(rng.randfn(0.0, 0.16)), TOP_Y - rng.randf() * 0.05, 10.0 + side * 1.6)
		_leaf(b, at, _wild(rng, 0.6) + Vector3.DOWN * 0.4, Vector3.DOWN, rng.randf_range(0.045, 0.08), b._leaf_color(rng.randf() < 0.05), Building.IVY_CELLS, 0.08, side * 5.0)


## Painted steel, the sort every public building was given.
static func _balcony(b: Building, st: Stock) -> void:
	var up := Building.UP
	b._trim(Vector3(0.1, up - 0.21, 8.1), Vector3(8.9, up + 0.015, 8.17), &"concrete")
	b._trim(Vector3(0.1, up - 0.03, 8.1), Vector3(8.9, up + 0.03, 8.2), &"concrete")
	for bar: Array in [[up + 1.02, 0.024, 7], [up + 0.86, 0.011, 5], [up + 0.12, 0.013, 5]]:
		st.tube(&"lobby_steel", PackedVector3Array([Vector3(0.1, bar[0], 8.0), Vector3(3.0, bar[0], 8.0), Vector3(6.0, bar[0], 8.0), Vector3(8.9, bar[0], 8.0)]), _taper(4, bar[1], bar[1]), bar[2])
	for i in 7:
		var x := 0.18 + i * 1.44
		st.tube(&"lobby_steel", PackedVector3Array([Vector3(x, up, 8.0), Vector3(x, up + 1.02, 8.0)]), _taper(2, 0.019, 0.019), 6)
	for i in 66:
		var x := 0.18 + i * 0.1309
		if i % 11 == 0:
			continue
		var bent := 0.05 if i == 23 or i == 24 else 0.0
		st.tube(&"lobby_steel", PackedVector3Array([Vector3(x, up + 0.12, 8.0), Vector3(x + bent, up + 0.5, 8.0 + bent), Vector3(x, up + 0.86, 8.0)]), _taper(3, 0.0065, 0.0065), 4)


# ---------------------------------------------------------------- the desk

static func _desk(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	_solid(b, Vector3(5.72, 0.98, 9.34), Vector3(EAST, DESK_TOP, 10.18))
	_solid(b, Vector3(5.8, 0.0, 10.02), Vector3(EAST, 0.98, 10.11))
	_solid(b, Vector3(5.8, 0.0, 9.4), Vector3(5.88, 0.98, 10.04))
	_solid(b, Vector3(6.1, 0.0, 9.42), Vector3(7.0, 0.6, 10.0))
	# Laminate on chipboard, a steel edge that has sprung at the corner.
	b._trim(Vector3(5.72, 1.0, 9.34), Vector3(EAST, DESK_TOP, 10.17), &"lobby_laminate")
	b._trim(Vector3(5.75, 0.985, 9.36), Vector3(EAST, 1.0, 10.15), &"wood")
	b._trim(Vector3(6.05, 0.992, 10.168), Vector3(EAST, DESK_TOP + 0.003, 10.176), &"lobby_steel")
	b._trim_at(Transform3D(Basis(Vector3.UP, 0.09) * Basis(Vector3.BACK, 0.03), Vector3(5.89, 1.012, 10.187)), Vector3(0.33, 0.044, 0.005), &"lobby_steel")
	b._trim(Vector3(5.712, 0.992, 9.34), Vector3(5.721, DESK_TOP + 0.003, 10.17), &"lobby_steel")
	# Upright boards, tongue and groove; two have gone at the wet end.
	b._trim(Vector3(5.84, 0.0, 10.02), Vector3(EAST, 0.1, 10.085), &"lobby_dark")
	b._trim(Vector3(6.4, 0.0, 10.02), Vector3(EAST, 0.985, 10.084), &"wood")
	b._trim(Vector3(5.83, 0.1, 10.0), Vector3(6.4, 0.985, 10.03), &"lobby_dark")
	var x := 5.8
	var n := 0
	while x < EAST - 0.02:
		var w := minf(0.0935, EAST - x)
		if n == 4:
			b._trim(Vector3(x, 0.62, 10.086), Vector3(x + w, 0.985, 10.1), &"lobby_varnish")
		elif n == 5:
			b._trim_at(Transform3D(Basis(Vector3.BACK, 0.07) * Basis(Vector3.RIGHT, -0.05), Vector3(x + w * 0.5 + 0.02, 0.53, 10.115)), Vector3(w, 0.84, 0.014), &"lobby_varnish")
		else:
			b._trim(Vector3(x, 0.1, 10.086), Vector3(x + w, 0.985, 10.1 + rng.randf_range(0.0, 0.004)), &"lobby_varnish")
		x += 0.1
		n += 1
	for i in 7:
		b._trim(Vector3(5.796 + rng.randf_range(0.0, 0.003), 0.1, 9.4 + i * 0.1), Vector3(5.812, 0.985, 9.4 + i * 0.1 + 0.0935), &"lobby_varnish")
	b._trim(Vector3(5.81, 0.1, 9.4), Vector3(5.83, 0.985, 10.09), &"lobby_dark")
	b._trim(Vector3(5.79, 0.1, 10.088), Vector3(5.815, 0.985, 10.108), &"lobby_varnish")
	# Staff side: a cupboard under the drawer, and shelves that have sagged.
	b._trim(Vector3(6.1, 0.08, 9.45), Vector3(7.0, 0.6, 10.02), &"wood")
	for px: float in [6.08, 7.0]:
		b._trim(Vector3(px, 0.0, 9.42), Vector3(px + 0.02, 0.985, 10.03), &"lobby_varnish")
	for px: float in [6.11, 6.555]:
		b._trim(Vector3(px, 0.1, 9.42), Vector3(px + 0.435, 0.59, 9.45), &"lobby_varnish")
	b._trim_at(Transform3D(Basis(Vector3.BACK, -0.02), Vector3(7.95, 0.5, 9.75)), Vector3(1.84, 0.02, 0.55), &"wood")
	for i in 15:
		var tall := rng.randf_range(0.22, 0.3)
		b._trim_at(Transform3D(Basis(Vector3.BACK, 0.015 * (i % 5)), Vector3(7.09 + i * 0.072, 0.53 + tall * 0.5 - i * 0.0015, 9.8)), Vector3(rng.randf_range(0.03, 0.065), tall, 0.23), [&"lobby_dark", &"cloth", &"lobby_cork"][i % 3])

	# On it: a lamp, a telephone off its hook, and the book everyone signed.
	var foot := Vector3(7.98, DESK_TOP, 9.62)
	_lathe(st, &"lobby_dark", foot, [Vector2(0.09, 0.0), Vector2(0.09, 0.012), Vector2(0.075, 0.022), Vector2(0.02, 0.03), Vector2(0.012, 0.05), Vector2(0.0, 0.052)], 14)
	var neck := _path([foot + Vector3(0, 0.03, 0), foot + Vector3(0.015, 0.2, 0.0), foot + Vector3(0.0, 0.36, 0.01), foot + Vector3(-0.09, 0.455, 0.03), foot + Vector3(-0.2, 0.435, 0.05)], 0.045)
	st.tube(&"lobby_dark", neck, _taper(neck.size(), 0.0075, 0.0065), 6)
	var nod := (Vector3(-0.42, -0.86, 0.12)).normalized()
	var cap := foot + Vector3(-0.19, 0.45, 0.05)
	var shade := PackedVector3Array()
	for h: float in [0.0, 0.004, 0.03, 0.06, 0.075, 0.13]:
		shade.append(cap + nod * h)
	st.tube(&"lobby_steel", shade, PackedFloat32Array([0.0, 0.026, 0.032, 0.05, 0.078, 0.1]), 14)
	var across := nod.cross(Vector3.BACK).normalized()
	var dish := PackedVector3Array()
	for k in 14:
		var a := -TAU * k / 14.0
		dish.append(cap + nod * 0.115 + (across * cos(a) + nod.cross(across) * sin(a)) * 0.094)
	st.face(&"lobby_dark", dish)
	dish.reverse()
	st.face(&"lobby_dark", dish)

	var phone := Transform3D(Basis(Vector3.UP, 0.35), Vector3(8.42, DESK_TOP, 9.86))
	var low := [Vector3(-0.1, 0, 0.1), Vector3(0.1, 0, 0.1), Vector3(0.1, 0, -0.1), Vector3(-0.1, 0, -0.1)]
	var high := [Vector3(-0.075, 0.06, 0.05), Vector3(0.075, 0.06, 0.05), Vector3(0.075, 0.105, -0.07), Vector3(-0.075, 0.105, -0.07)]
	for i in 4:
		var j := (i + 1) % 4
		st.face(&"lobby_dark", [phone * (low[i] as Vector3), phone * (high[i] as Vector3), phone * (high[j] as Vector3), phone * (low[j] as Vector3)])
	st.face(&"lobby_dark", [phone * (high[0] as Vector3), phone * (high[3] as Vector3), phone * (high[2] as Vector3), phone * (high[1] as Vector3)])
	_lathe(st, &"lobby_steel", phone * Vector3(0, 0.072, 0.0), [Vector2(0.044, 0.0), Vector2(0.044, 0.016), Vector2(0.016, 0.02), Vector2(0.0, 0.021)], 12)
	var lie := Transform3D(Basis(Vector3.UP, 1.1), Vector3(8.13, DESK_TOP + 0.027, 9.98))
	st.tube(&"lobby_dark", PackedVector3Array([lie * Vector3(-0.115, 0, 0), lie * Vector3(-0.11, 0, 0), lie * Vector3(-0.075, 0.002, 0), lie * Vector3(-0.05, 0.016, 0), lie * Vector3(0.0, 0.02, 0), lie * Vector3(0.05, 0.016, 0), lie * Vector3(0.075, 0.002, 0), lie * Vector3(0.11, 0, 0), lie * Vector3(0.115, 0, 0)]),
		PackedFloat32Array([0.0, 0.026, 0.026, 0.013, 0.011, 0.013, 0.026, 0.026, 0.0]), 8)
	var cord := _path([phone * Vector3(-0.1, 0.02, 0.03), Vector3(8.27, DESK_TOP + 0.006, 9.99), Vector3(8.23, DESK_TOP + 0.006, 10.07), lie * Vector3(0.12, -0.01, 0)], 0.018)
	st.tube(&"lobby_dark", cord, _taper(cord.size(), 0.004, 0.004), 4)

	# The entries stop part way down the page.
	var book := Transform3D(Basis(Vector3.UP, 0.16), Vector3(6.98, DESK_TOP, 9.68))
	b._trim_at(book * Transform3D(Basis.IDENTITY, Vector3(0, 0.004, 0)), Vector3(0.47, 0.008, 0.32), &"lobby_dark")
	for side: float in [-1.0, 1.0]:
		st.sheet(&"lobby_paper", 6, 1, func(s: float, t: float) -> Vector3:
			var u := s if side > 0.0 else 1.0 - s
			return book * Vector3(side * u * 0.225, 0.01 + 0.03 * sin(minf(u * 1.5 + 0.12, 1.0) * PI) * (1.0 - u * 0.45) + 0.008 * (1.0 - u), (t - 0.5) * 0.3), 6)
	for i in 5:
		st.paper(Transform3D(Basis(Vector3.UP, 0.2 + rng.randf_range(-0.12, 0.12)), Vector3(6.02, DESK_TOP + 0.002 + i * 0.006, 9.72)), Vector2(0.21, 0.29), [0, 5, 0, 1, 0][i], 0.02)
	for p: Array in [[Vector3(6.6, 0, 9.96), 2.2, 5], [Vector3(7.36, 0, 9.98), 0.5, 0], [Vector3(7.45, 0, 9.5), -0.3, 1]]:
		st.paper(Transform3D(Basis(Vector3.UP, p[1]), (p[0] as Vector3) + Vector3.UP * (DESK_TOP + 0.002)), Vector2(0.21, 0.29), p[2], 0.03)
	b._litter(Rect2(5.76, 9.5, 1.2, 0.6), 7, false, DESK_TOP)
	b._drift(Rect2(5.85, 10.12, 1.6, 0.34), 90, 0.05, Vector3.FORWARD)


## The wall behind reception: an open cupboard, and somebody's count of days.
static func _behind_the_desk(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	var x0 := 7.86
	var x1 := 8.78
	var deep := NORTH + 0.32
	_solid(b, Vector3(x0, 0.0, NORTH), Vector3(x1, 1.95, deep))
	b._trim(Vector3(x0, 0.0, NORTH), Vector3(x1, 1.92, NORTH + 0.015), &"wood")
	for x: float in [x0, x0 + 0.45, x1 - 0.022]:
		b._trim(Vector3(x, 0.0, NORTH), Vector3(x + 0.022, 1.92, deep), &"lobby_varnish")
	b._trim(Vector3(x0 - 0.02, 1.92, NORTH), Vector3(x1 + 0.02, 1.95, deep + 0.02), &"lobby_varnish")
	b._trim(Vector3(x0, 0.0, NORTH), Vector3(x1, 0.08, deep - 0.02), &"lobby_varnish")
	for i in 5:
		var y := 0.08 + i * 0.37
		b._trim(Vector3(x0, y, NORTH), Vector3(x0 + 0.46, y + 0.02, deep - 0.01), &"wood")
		if i != 3:
			b._trim(Vector3(x0 + 0.46, y, NORTH), Vector3(x1, y + 0.02, deep - 0.01), &"wood")
	b._trim_at(Transform3D(Basis(Vector3.BACK, -0.42), Vector3(x0 + 0.68, 1.08, NORTH + 0.16)), Vector3(0.46, 0.02, 0.28), &"wood")
	for shelf in 5:
		for bay in 2:
			var from := x0 + 0.04 + bay * 0.45
			var y := 0.1 + shelf * 0.37
			var x := from
			while x < from + rng.randf_range(0.0, 0.36):
				# Files, leaning on each other where some were taken out.
				var w := rng.randf_range(0.025, 0.06)
				var tall := rng.randf_range(0.22, 0.31)
				b._trim_at(Transform3D(Basis(Vector3.BACK, rng.randf_range(-0.02, 0.09)), Vector3(x + w * 0.5, y + tall * 0.5, NORTH + 0.17)), Vector3(w, tall, 0.22), [&"lobby_dark", &"cloth", &"lobby_cork", &"cloth"][rng.randi() % 4])
				x += w + 0.004
	# Fives, scratched in rows with a key. They get shorter, then they stop.
	for row in 7:
		var x := 6.55 + rng.randf_range(-0.05, 0.07)
		for group in ([8, 7, 8, 8, 6, 5, 2][row] as int):
			var tall := lerpf(0.075, 0.05, row / 7.0)
			for k in (5 if row < 6 or group == 0 else 3):
				var from := Vector3(x + k * 0.019, 1.78 - row * 0.105 - rng.randf_range(0.0, 0.008), NORTH + 0.003)
				var to := from + Vector3(rng.randf_range(-0.004, 0.004), tall * rng.randf_range(0.9, 1.1), 0)
				if k == 4:
					from = Vector3(x - 0.012, 1.785 - row * 0.105, NORTH + 0.003)
					to = from + Vector3(0.088, tall * 0.85, 0)
				var fat := Vector3(0.0022, -0.0018, 0)
				st.face(&"lobby_scratch", [from - fat, to - fat, to + fat, from + fat])
			x += rng.randf_range(0.115, 0.145)


# ---------------------------------------------------------------- the waiting room

## A stacking chair: bent steel tube, two pieces of moulded plywood.
static func _chair_mesh() -> ArrayMesh:
	if _chair == null:
		var st := Stock.new(RandomNumberGenerator.new())
		for s: float in [-1.0, 1.0]:
			var side := _path([Vector3(0.205 * s, 0.0, 0.23), Vector3(0.19 * s, 0.22, 0.2), Vector3(0.18 * s, 0.4, 0.17), Vector3(0.178 * s, 0.43, 0.12), Vector3(0.178 * s, 0.425, -0.1)], 0.09)
			st.tube(&"lobby_steel", side, _taper(side.size(), 0.0115, 0.0115), 6)
			var back := _path([Vector3(0.205 * s, 0.0, -0.25), Vector3(0.19 * s, 0.25, -0.19), Vector3(0.18 * s, 0.44, -0.17), Vector3(0.178 * s, 0.62, -0.19), Vector3(0.176 * s, 0.82, -0.25)], 0.11)
			st.tube(&"lobby_steel", back, _taper(back.size(), 0.0115, 0.0115), 6)
		for bar: Array in [[0.2, 0.2], [0.24, -0.192], [0.425, -0.1], [0.42, 0.13]]:
			st.tube(&"lobby_steel", PackedVector3Array([Vector3(-0.19, bar[0], bar[1]), Vector3(0.19, bar[0], bar[1])]), _taper(2, 0.008, 0.008), 5)
		# The seat dips and rolls over at the front; the back rest is a shallow curve.
		st.plate(&"lobby_ply", 5, 6, func(s: float, t: float) -> Vector3:
			var u := s * 2.0 - 1.0
			var v := t * 2.0 - 1.0
			var wide := 0.205 * (1.0 - 0.1 * pow(absf(v), 6.0))
			return Vector3(u * wide, 0.452 - 0.012 * (1.0 - u * u) - 0.03 * pow(maxf(v - 0.45, 0.0) / 0.55, 2.0) + 0.012 * maxf(-v, 0.0), v * 0.205 * (1.0 - 0.07 * pow(absf(u), 6.0)) + 0.01), 0.011)
		st.plate(&"lobby_ply", 5, 3, func(s: float, t: float) -> Vector3:
			var u := s * 2.0 - 1.0
			var y := lerpf(0.84, 0.64, t)
			var tall := 1.0 - 0.09 * pow(absf(u), 5.0)
			return Vector3(u * 0.21, 0.74 + (y - 0.74) * tall, -0.182 - (y - 0.64) * 0.3 - 0.028 * (1.0 - u * u) + 0.012), 0.01)
		_chair = st.mesh()
	return _chair


static func _seat(b: Building, pos: Vector3, yaw: float, lying: bool = false) -> Loose:
	var vis := Node3D.new()
	var mi := MeshInstance3D.new()
	mi.mesh = _chair_mesh()
	vis.add_child(mi)
	var l := b._add_loose(vis, Vector3(0.43, 0.84, 0.5), pos, yaw, &"wood", 4.0, false, false, lying)
	l.display_name = "Chair"
	return l


static func _waiting(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	for i in 5:
		_seat(b, Vector3(0.47 + rng.randf_range(0.0, 0.03), 0.0, 8.8 + i * 0.56), PI * 0.5 + rng.randf_range(-0.06, 0.06))
	_seat(b, Vector3(1.2, 0.0, 10.35), 0.7, true)
	# The rail that kept their backs off the paint.
	b._trim(Vector3(WEST, 0.7, 8.3), Vector3(WEST + 0.022, 0.84, 11.6), &"lobby_ply")

	# The notice board: where people put up the faces of whoever had not come.
	var board := Transform3D(Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.BACK, 0.02), Vector3(WEST, 1.66, 9.0))
	b._trim_at(board * Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.012)), Vector3(1.2, 0.86, 0.02), &"lobby_cork")
	for e: Array in [[Vector3(0, 0.44, 0.018), Vector3(1.26, 0.04, 0.036)], [Vector3(0, -0.44, 0.018), Vector3(1.26, 0.04, 0.036)], [Vector3(0.61, 0, 0.018), Vector3(0.04, 0.86, 0.036)], [Vector3(-0.61, 0, 0.018), Vector3(0.04, 0.86, 0.036)]]:
		b._trim_at(board * Transform3D(Basis.IDENTITY, e[0]), e[1], &"lobby_varnish")
	var upright := Basis(Vector3.RIGHT, PI * 0.5)
	for card: Array in [
			[-0.45, 0.2, 0.17, 0.23, 3, 0.06], [-0.22, 0.24, 0.14, 0.18, 4, -0.08], [-0.02, 0.16, 0.21, 0.29, 0, 0.03], [0.22, 0.25, 0.15, 0.2, 3, 0.1], [0.44, 0.15, 0.22, 0.3, 1, -0.05],
			[-0.42, -0.14, 0.21, 0.28, 1, -0.04], [-0.14, -0.17, 0.3, 0.23, 2, 0.05], [0.15, -0.14, 0.13, 0.17, 4, -0.12], [0.47, -0.22, 0.14, 0.18, 3, 0.07]]:
		var z := 0.024 + rng.randf_range(0.0, 0.006)
		st.paper(board * Transform3D(Basis(Vector3.BACK, card[5]) * upright, Vector3(card[0], card[1], z)), Vector2(card[2], card[3]), card[4], 0.09)
		b._trim_at(board * Transform3D(Basis.IDENTITY, Vector3(card[0], float(card[1]) + float(card[3]) * 0.42, z + 0.006)), Vector3(0.011, 0.011, 0.012), &"lobby_steel")
	# Some let go, and lie where they fell.
	for p: Array in [[Vector3(1.0, 0.02, 9.3), 0.4, 3], [Vector3(0.9, 0.03, 8.62), -0.9, 1], [Vector3(1.35, 0.02, 8.9), 1.9, 4]]:
		st.paper(Transform3D(Basis(Vector3.UP, p[1]), p[0]), Vector2(0.17, 0.22), p[2], 0.03)
	b._deco(Props.build("wall_clock", "", 0.56), Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(WEST + 0.004, 2.5, 9.55)))

	# The front door lets the leaves in; the draught takes them to this wall.
	b._drift(Rect2(0.12, 8.3, 0.85, 3.5), 560, 0.13, Vector3.LEFT)
	b._drift(Rect2(0.15, 8.14, 2.0, 0.4), 90, 0.06, Vector3.FORWARD)
	b._drift(Rect2(0.2, 13.35, 3.4, 0.5), 150, 0.08, Vector3.BACK)
	b._drift(Rect2(5.3, 13.4, 1.6, 0.46), 80, 0.07, Vector3.BACK)


## The parts of a building nobody looks at until they stop working.
static func _fittings(b: Building, st: Stock) -> void:
	b._skirting(Vector3(0.1, 0, NORTH), Vector3(2.36, 0, NORTH), Vector3.BACK)
	b._skirting(Vector3(4.64, 0, NORTH), Vector3(7.86, 0, NORTH), Vector3.BACK)
	b._skirting(Vector3(WEST, 0, 8.1), Vector3(WEST, 0, 13.9), Vector3.RIGHT)
	b._skirting(Vector3(EAST, 0, 10.18), Vector3(EAST, 0, 13.9), Vector3.LEFT)
	b._skirting(Vector3(0.1, 0, 13.9), Vector3(3.8, 0, 13.9), Vector3.FORWARD)
	b._skirting(Vector3(5.2, 0, 13.9), Vector3(8.9, 0, 13.9), Vector3.FORWARD)
	# Radiators under the windows, on the pipes that fed them.
	for x: float in [1.95, 7.75]:
		for i in 14:
			var at := x - 0.52 + i * 0.08
			b._trim(Vector3(at - 0.03, 0.14, 13.76), Vector3(at + 0.03, 0.74, 13.86), &"lobby_steel")
			b._trim(Vector3(at - 0.018, 0.17, 13.735), Vector3(at + 0.018, 0.71, 13.76), &"lobby_steel")
		for y: float in [0.19, 0.69]:
			st.tube(&"lobby_steel", PackedVector3Array([Vector3(x - 0.75, y, 13.81), Vector3(x + 0.6, y, 13.81)]), _taper(2, 0.017, 0.017), 6)
		st.tube(&"lobby_steel", PackedVector3Array([Vector3(x - 0.72, 0.0, 13.81), Vector3(x - 0.72, 0.7, 13.81)]), _taper(2, 0.014, 0.014), 6)
	# A switch by the corridor door, and the conduit it hangs on.
	st.tube(&"lobby_steel", PackedVector3Array([Vector3(4.86, 1.38, 8.112), Vector3(4.86, 2.98, 8.112)]), _taper(2, 0.01, 0.01), 5)
	b._trim(Vector3(4.815, 1.27, NORTH), Vector3(4.905, 1.4, NORTH + 0.03), &"lobby_steel")
	b._trim(Vector3(4.85, 1.32, NORTH + 0.03), Vector3(4.87, 1.355, NORTH + 0.042), &"lobby_dark")
	# A mat inside the front door.
	b._trim(Vector3(3.98, 0.0, 13.25), Vector3(5.0, 0.012, 13.82), &"lobby_cork")


static func _candle(st: Stock, rng: RandomNumberGenerator, at: Vector3) -> void:
	var r := rng.randf_range(0.016, 0.026)
	var h := 0.012 + 0.07 * pow(rng.randf(), 1.6)
	_lathe(st, &"lobby_wax", at, [Vector2(r * 1.9, 0.0), Vector2(r * 1.7, 0.004), Vector2(r * 1.05, 0.009), Vector2(r, h), Vector2(r * 0.7, h + 0.002), Vector2(0.0, h + 0.0022)], 8)


## They took turns: one at the window, looking out between the boards; one
## asleep behind the desk, where the door cannot see.
static func _who_stayed(b: Building, st: Stock, rng: RandomNumberGenerator) -> void:
	var watch := _seat(b, Vector3(1.72, 0.0, 13.18), 0.15)
	var blanket := Stock.new(rng)
	blanket.plate(&"cloth", 4, 7, func(s: float, t: float) -> Vector3:
		# Thrown over the back of the chair, one side longer than the other.
		var x := (s - 0.5) * 0.4 + 0.012 * sin(t * 9.0)
		var hang := (t - 0.42) * 0.95
		var y := 0.855 - maxf(absf(hang) - 0.02, 0.0) + 0.01 * sin(s * 11.0)
		return Vector3(x, y - 0.42, -0.245 + clampf(hang * -1.2, -0.045, 0.045) + 0.008 * sin(s * 14.0 + t * 5.0)), 0.012)
	var cover := MeshInstance3D.new()
	cover.mesh = blanket.mesh()
	cover.layers = Building.MOVING_LAYER
	watch.add_child(cover)
	for at: Vector3 in [Vector3(2.35, 0, 13.52), Vector3(2.44, 0, 13.6), Vector3(2.3, 0, 13.63)]:
		_candle(st, rng, at)
	_lathe(st, &"lobby_rust", Vector3(2.6, 0, 13.5), [Vector2(0.037, 0.0), Vector2(0.039, 0.004), Vector2(0.037, 0.008), Vector2(0.037, 0.1), Vector2(0.039, 0.104), Vector2(0.034, 0.105), Vector2(0.0, 0.1052)], 12)

	st.sheet(&"cloth", 14, 8, func(s: float, t: float) -> Vector3:
		var edge := minf(minf(s, 1.0 - s), minf(t, 1.0 - t))
		var y := 0.075 * smoothstep(0.0, 0.12, edge) * (0.75 + 0.5 * st.noise.get_noise_2d(s * 4.0, t * 3.0)) + 0.006
		return Vector3(6.35 + s * 1.05 + 0.02 * sin(t * 9.0), y, 8.17 + t * 0.6 + 0.015 * sin(s * 11.0)))
	b._trim_at(Transform3D(Basis(Vector3.UP, 0.12) * Basis(Vector3.BACK, 0.06), Vector3(6.46, 0.1, 8.47)), Vector3(0.24, 0.08, 0.4), &"cloth")
	for at: Vector3 in [Vector3(7.5, 0, 8.3), Vector3(7.56, 0, 8.24), Vector3(5.83, DESK_TOP, 9.46), Vector3(5.9, DESK_TOP, 9.4), Vector3(5.8, DESK_TOP, 9.4)]:
		_candle(st, rng, at)
	st.paper(Transform3D(Basis(Vector3.UP, 0.3), Vector3(6.8, 0.095, 8.4)), Vector2(0.15, 0.2), 4, 0.02)


# ---------------------------------------------------------------- light and dust

static func _air(b: Building, rng: RandomNumberGenerator) -> void:
	# The beam: one broad blade for the body of it, and narrow ones where the
	# bars and the leaves have cut it up. They open out a little on the way down.
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var ix := PackedInt32Array()
	for blade: Array in [[4.5, 11.25, 2.7, 1.0], [3.45, 10.6, 0.7, 0.5], [3.95, 11.9, 0.5, 0.75], [4.2, 10.7, 0.8, 0.65], [4.75, 11.5, 0.45, 1.0], [5.05, 10.5, 0.7, 0.75], [5.45, 11.4, 0.6, 0.6]]:
		var top := Vector3(blade[0], Building.TOP + 0.1, blade[1])
		var foot := Vector3(4.5 + (top.x - 4.5) * 1.2 - 0.1, 0.02, 11.25 + (top.z - 11.25) * 1.2 + 0.18)
		var axis := (top - foot).normalized()
		var first := v.size()
		for end in 2:
			for side in 2:
				v.append(top if end == 0 else foot)
				n.append(axis)
				uv.append(Vector2(side, end))
				uv2.append(Vector2(float(blade[2]) * (1.0 if end == 0 else 1.3), float(blade[3]) + rng.randf() * 0.01))
		ix.append_array([first, first + 1, first + 3, first, first + 3, first + 2])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.custom_aabb = AABB(Vector3(2.6, 0.0, 9.4), Vector3(3.8, 6.4, 3.8))
	var shaft := MeshInstance3D.new()
	shaft.name = "Skyshaft"
	shaft.mesh = mesh
	shaft.material_override = Mats.get_mat(&"lobby_shaft")
	shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(shaft)

	# Dust turning over in it. It shines by the skylight, not by the torch.
	var motes := b.dust_emitter(90, Vector3(1.25, 2.7, 1.05), 11.0)
	motes.position = Vector3(4.5, 3.0, 11.3)
	motes.one_shot = false
	motes.gravity = Vector3(0, -0.015, 0)
	motes.preprocess = 9.0
	motes.scale_amount_min = 0.4
	motes.scale_amount_max = 1.3
	var glint := (motes.mesh as QuadMesh).material as StandardMaterial3D
	glint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glint.albedo_color = Color(0.62, 0.68, 0.58, 0.55)
	# Round, and gone before one can drift across the lens.
	var dot := GradientTexture2D.new()
	dot.gradient = Gradient.new()
	dot.gradient.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	dot.fill = GradientTexture2D.FILL_RADIAL
	dot.fill_from = Vector2(0.5, 0.5)
	dot.fill_to = Vector2(1.0, 0.5)
	dot.width = 16
	dot.height = 16
	glint.albedo_texture = dot
	glint.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
	glint.distance_fade_min_distance = 0.5
	glint.distance_fade_max_distance = 1.8
	b._put(motes)
	motes.emitting = true
