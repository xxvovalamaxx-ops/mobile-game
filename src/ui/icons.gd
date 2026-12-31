class_name HudInk
extends RefCounted
## Turns outlines into small smooth-edged 2D meshes: the rings and icons of the HUD.
##
## They are built once per screen size, with edges softened over exactly one
## physical pixel, and after that only moved and tinted: a frame costs the phone
## a handful of tiny draws and no geometry work. Every mesh is white ink over a
## thin dark halo, so it reads on a sunlit street as well as in the dark, and
## tinting it (`modulate`) colours the ink and leaves the halo black.

const UP := 16.0            # the polygon library rounds to a quarter unit: work larger
const HALO := 2.4           # reach of the dark edge
const HALO_ALPHA := 0.42

var px := 1.0               # one physical pixel, in icon units
var _v := PackedVector2Array()
var _c := PackedColorArray()
var _ink := PackedInt32Array()
var _halo := PackedInt32Array()


func _init(pixel: float) -> void:
	px = pixel


## Every mesh the HUD uses, by name. Sizes are in units of 1/720 screen height.
static func build_set(pixel: float) -> Dictionary:
	var out := {}
	for id: StringName in [&"ring", &"disc", &"stick", &"knob", &"arrow", &"light", &"rays", &"crouch",
			&"throw", &"pause", &"vitals", &"open", &"fist", &"point", &"lock", &"chevron"]:
		var ink := HudInk.new(pixel)
		ink.call("_" + id)
		out[id] = ink.mesh()
	return out


func mesh() -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _v
	arrays[Mesh.ARRAY_COLOR] = _c
	arrays[Mesh.ARRAY_INDEX] = _halo + _ink
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


# ------------------------------------------------------------ controls

func _ring() -> void:
	loop(circle(Vector2.ZERO, 35.0, 72), 1.7)


func _disc() -> void:
	fill(circle(Vector2.ZERO, 34.0, 64), [], 1.0, false)


func _stick() -> void:
	loop(circle(Vector2.ZERO, 81.0, 112), 1.8)


func _knob() -> void:
	fill(circle(Vector2.ZERO, 34.0, 64), [], 0.38, false)
	loop(circle(Vector2.ZERO, 34.5, 64), 1.2)


## Points right; the stick turns it to all four sides.
func _arrow() -> void:
	fill(round_off(PackedVector2Array([Vector2(71.5, 0.0), Vector2(64.0, -6.6), Vector2(64.0, 6.6)]), 0.5))


func _pause() -> void:
	loop(round_off(box(-17.0, -17.0, 34.0, 34.0), 2.0), 1.3)
	fill(round_off(box(-7.6, -8.6, 5.2, 17.2), 0.6))
	fill(round_off(box(2.4, -8.6, 5.2, 17.2), 0.6))


## The frame round the heartbeat and the slim one round the noise bar.
func _vitals() -> void:
	fill(box(0.0, 0.0, 200.0, 33.0), [], 0.16, false, Color.BLACK)
	fill(box(0.0, 36.0, 200.0, 10.0), [], 0.16, false, Color.BLACK)
	loop(box(0.0, 0.0, 200.0, 33.0), 1.0)
	loop(box(0.0, 36.0, 200.0, 10.0), 1.0)


# ------------------------------------------------------------ icons
# Drawn like the pictograms on an old enamel sign: one flat silhouette, with the
# inner edges cut out of it.

const TORCH_TILT := -PI * 0.25


func _light() -> void:
	var tube := round_off(PackedVector2Array([
		Vector2(-23.4, -3.9), Vector2(-1.6, -3.9), Vector2(0.4, -4.5), Vector2(2.4, -6.4), Vector2(5.0, -7.7), Vector2(8.3, -8.4),
		Vector2(8.3, 8.4), Vector2(5.0, 7.7), Vector2(2.4, 6.4), Vector2(0.4, 4.5), Vector2(-1.6, 3.9), Vector2(-23.4, 3.9),
	]), 0.7)
	var slot := capsule(Vector2(-9.0, 0.0), Vector2(-5.4, 0.0), 2.2)
	fill(turn(tube, TORCH_TILT), [turn(slot, TORCH_TILT)])
	fill(turn(capsule(Vector2(11.0, -7.6), Vector2(11.0, 7.6), 2.5), TORCH_TILT))


## Only drawn while the torch is lit, so the icon itself says so.
func _rays() -> void:
	for ray: PackedVector2Array in [
		PackedVector2Array([Vector2(16.6, 0.0), Vector2(24.2, 0.0)]),
		PackedVector2Array([Vector2(16.0, -5.8), Vector2(22.2, -9.8)]),
		PackedVector2Array([Vector2(16.0, 5.8), Vector2(22.2, 9.8)]),
	]:
		fill(turn(capsule(ray[0], ray[1], 1.5), TORCH_TILT))


func _crouch() -> void:
	fill(circle(Vector2(-6.6, -15.8), 4.7, 28))
	fill(round_off(PackedVector2Array([
		# shoulders, the bent back, the seat
		Vector2(-3.8, -11.7), Vector2(-1.3, -13.6), Vector2(1.3, -14.1), Vector2(4.6, -13.0), Vector2(8.3, -10.0),
		Vector2(11.6, -5.4), Vector2(13.9, -0.4), Vector2(14.6, 3.8), Vector2(13.7, 7.1), Vector2(11.7, 10.0), Vector2(9.5, 12.2),
		# the kneeling leg
		Vector2(9.6, 13.7), Vector2(16.3, 13.7), Vector2(16.4, 20.4), Vector2(13.8, 20.4), Vector2(13.6, 18.2), Vector2(6.2, 18.9),
		Vector2(3.4, 18.4), Vector2(2.2, 16.2), Vector2(2.5, 13.6), Vector2(3.8, 9.6), Vector2(3.6, 8.3),
		# the raised knee and the planted foot
		Vector2(0.4, 8.4), Vector2(-2.3, 7.8), Vector2(-1.2, 12.8), Vector2(0.0, 17.4), Vector2(0.0, 20.5), Vector2(-7.8, 20.5),
		Vector2(-7.6, 18.0), Vector2(-4.2, 17.2), Vector2(-5.4, 11.8), Vector2(-7.0, 7.6), Vector2(-7.9, 4.4), Vector2(-7.0, 2.9),
		Vector2(-5.2, 2.2), Vector2(4.4, 1.7),
		# the arm, reaching for the floor
		Vector2(4.0, 0.2), Vector2(0.2, -5.6), Vector2(-1.7, -2.9), Vector2(-4.9, -0.4), Vector2(-10.4, 3.6), Vector2(-10.5, 8.2),
		Vector2(-12.7, 8.2), Vector2(-13.1, 5.0), Vector2(-14.6, 3.7), Vector2(-10.4, 0.6), Vector2(-7.5, -2.4), Vector2(-5.5, -5.9),
		Vector2(-4.7, -9.2),
	]), 0.75))


## A bottle leaving the hand.
func _throw() -> void:
	const TILT := 0.62
	fill(turn(round_off(PackedVector2Array([
		Vector2(-1.9, -17.0), Vector2(1.9, -17.0), Vector2(1.9, -8.8), Vector2(5.1, -4.4), Vector2(5.1, 0.6), Vector2(-5.1, 0.6),
		Vector2(-5.1, -4.4), Vector2(-1.9, -8.8),
	]), 0.7), TILT))
	fill(turn(round_off(box(-5.1, 2.2, 10.2, 9.8), 1.0), TILT))
	for streak: PackedVector2Array in [
		PackedVector2Array([Vector2(-15.0, -7.0), Vector2(-7.6, -9.6)]),
		PackedVector2Array([Vector2(-19.0, 1.2), Vector2(-11.6, -1.4)]),
		PackedVector2Array([Vector2(-20.0, 9.6), Vector2(-14.4, 7.6)]),
	]:
		fill(capsule(streak[0], streak[1], 1.5))


# ------------------------------------------------------------ the hand

## Open: this can be pushed or pulled.
func _open() -> void:
	fill(round_off(merge([
		PackedVector2Array([Vector2(-5.9, -1.0), Vector2(5.9, 0.0), Vector2(5.8, 5.6), Vector2(3.8, 10.4), Vector2(-3.2, 10.4), Vector2(-5.9, 6.4)]),
		capsule(Vector2(-4.5, 1.0), Vector2(-5.5, -7.6), 2.6),
		capsule(Vector2(-1.4, 0.0), Vector2(-1.6, -10.2), 2.6),
		capsule(Vector2(1.6, 0.0), Vector2(2.2, -9.4), 2.6),
		capsule(Vector2(4.6, 1.6), Vector2(5.9, -6.0), 2.4),
		capsule(Vector2(-3.4, 6.4), Vector2(-9.6, 0.4), 2.7),
	]), 0.25))


## Closed: holding it.
func _fist() -> void:
	for i in 4:
		fill(capsule(Vector2(-4.8 + i * 3.2, -4.0 + absf(i - 1.4) * 0.5), Vector2(-4.8 + i * 3.2, 1.0), 2.6))
	fill(round_off(merge([
		capsule(Vector2(-5.6, 3.6), Vector2(1.4, 3.9), 2.7),
		PackedVector2Array([Vector2(-5.4, 4.4), Vector2(6.0, 3.4), Vector2(4.4, 9.2), Vector2(-3.4, 9.2)]),
	]), 0.4))


## One finger: tap to take or to read.
func _point() -> void:
	fill(capsule(Vector2(-4.8, 1.0), Vector2(-4.8, -10.0), 2.7))
	for i in 3:
		fill(capsule(Vector2(-1.5 + i * 3.1, -2.6 + i * 0.5), Vector2(-1.5 + i * 3.1, 1.4), 2.5))
	fill(round_off(merge([
		capsule(Vector2(-7.4, 1.0), Vector2(-4.4, 6.0), 2.6),
		PackedVector2Array([Vector2(-6.0, 3.2), Vector2(6.0, 3.6), Vector2(4.6, 9.6), Vector2(-2.8, 9.6)]),
	]), 0.4))


func _lock() -> void:
	fill(round_off(box(-6.0, -1.0, 12.0, 9.6), 1.0), [capsule(Vector2(0.0, 2.8), Vector2(0.0, 4.8), 1.8)])
	var bow := PackedVector2Array([Vector2(-3.7, -2.4), Vector2(-3.7, -5.0)])
	for i in 9:
		bow.append(Vector2(0.0, -5.0) + Vector2.from_angle(PI + PI * i / 8.0) * 3.7)
	bow.append(Vector2(3.7, -2.4))
	fill(stroke(bow, 1.6))


## Points right.
func _chevron() -> void:
	fill(stroke(PackedVector2Array([Vector2(-1.4, -3.4), Vector2(1.4, 0.0), Vector2(-1.4, 3.4)]), 1.3))


# ------------------------------------------------------------ shapes

static func box(x: float, y: float, w: float, h: float) -> PackedVector2Array:
	return PackedVector2Array([Vector2(x, y), Vector2(x + w, y), Vector2(x + w, y + h), Vector2(x, y + h)])


static func circle(c: Vector2, r: float, n: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n:
		out.append(c + Vector2.from_angle(TAU * i / n) * r)
	return out


static func turn(points: PackedVector2Array, angle: float) -> PackedVector2Array:
	return Transform2D(angle, Vector2.ZERO) * points


static func capsule(a: Vector2, b: Vector2, w: float) -> PackedVector2Array:
	return stroke(PackedVector2Array([a, b]), w)


## The outline of a round-ended pen stroke.
static func stroke(points: PackedVector2Array, w: float) -> PackedVector2Array:
	return _scaled(Geometry2D.offset_polyline(_scaled(points, UP), w * 0.5 * UP, Geometry2D.JOIN_ROUND, Geometry2D.END_ROUND)[0], 1.0 / UP)


## Rounds the outer corners by `r`. The inner ones stay crisp: rounding them
## would close the narrow gaps that make a figure readable.
static func round_off(points: PackedVector2Array, r: float) -> PackedVector2Array:
	var p := _scaled(points, UP)
	for d: float in [-r, r]:
		p = _largest(Geometry2D.offset_polygon(p, d * UP, Geometry2D.JOIN_ROUND))
	# Inner corners come back as a knot of points, which would smear the soft edge.
	var out := PackedVector2Array()
	for i in p.size():
		if out.is_empty() or (p[i].distance_to(out[-1]) > 0.2 * UP and (i < p.size() - 1 or p[i].distance_to(out[0]) > 0.2 * UP)):
			out.append(p[i])
	return _scaled(out, 1.0 / UP)


static func merge(parts: Array) -> PackedVector2Array:
	var p := _scaled(parts[0], UP)
	for i in range(1, parts.size()):
		p = _largest(Geometry2D.merge_polygons(p, _scaled(parts[i], UP)))
	return _scaled(p, 1.0 / UP)


static func _largest(polygons: Array[PackedVector2Array]) -> PackedVector2Array:
	var best := PackedVector2Array()
	for p in polygons:
		if absf(_area(p)) > absf(_area(best)):
			best = p
	return best


static func _scaled(points: PackedVector2Array, k: float) -> PackedVector2Array:
	return Transform2D(0.0, Vector2(k, k), 0.0, Vector2.ZERO) * points


static func _area(p: PackedVector2Array) -> float:
	var a := 0.0
	for i in p.size():
		a += p[i].cross(p[(i + 1) % p.size()])
	return a * 0.5


# ------------------------------------------------------------ mesh building

## A filled outline. `holes` are cut out of it.
func fill(outline: PackedVector2Array, holes: Array = [], alpha: float = 1.0, halo: bool = true, tint: Color = Color.WHITE) -> void:
	var solid: Array[PackedVector2Array] = [outline]
	for hole: PackedVector2Array in holes:
		# Triangles cannot go round a hole, so the shape is parted down its middle.
		var x := 0.0
		for p in hole:
			x += p.x / hole.size()
		var next: Array[PackedVector2Array] = []
		for piece in solid:
			for half: PackedVector2Array in [box(x - 500.0, -500.0, 500.0, 1000.0), box(x, -500.0, 500.0, 1000.0)]:
				for part in Geometry2D.intersect_polygons(_scaled(piece, UP), _scaled(half, UP)):
					for cut in Geometry2D.clip_polygons(part, _scaled(hole, UP)):
						next.append(_scaled(cut, 1.0 / UP))
		solid = next
	var ink := Color(tint, alpha)
	for piece in solid:
		var base := _v.size()
		_v.append_array(piece)
		for i in piece.size():
			_c.append(ink)
		for i in Geometry2D.triangulate_polygon(piece):
			_ink.append(base + i)
	var edges: Array = [outline]
	edges.append_array(holes)
	for i in edges.size():
		var side := 1.0 if i == 0 else -1.0
		_band(_ink, edges[i], [0.0, px * side], [ink, Color(ink, 0.0)])
		if halo:
			_band(_halo, edges[i], [0.0, HALO * side], [Color(0, 0, 0, HALO_ALPHA), Color(0, 0, 0, 0)], Vector2(0.0, 0.5))


## A closed line of width `w`.
func loop(points: PackedVector2Array, w: float, alpha: float = 1.0) -> void:
	# Thinner than a pixel: keep a pixel and make it fainter, or it flickers out.
	var a := alpha * minf(1.0, w / px)
	var half := maxf(w, px) * 0.5
	var soft := px * 0.5
	var ink := Color(1, 1, 1, a)
	var off := Color(1, 1, 1, 0)
	_band(_ink, points, [-half - soft, -half + soft, half - soft, half + soft], [off, ink, ink, off])
	var dark := Color(0, 0, 0, HALO_ALPHA)
	var none := Color(0, 0, 0, 0)
	_band(_halo, points, [-half - HALO, 0.0, half + HALO], [none, dark, none])


## Strips running along a closed outline, at the given distances outwards from it.
func _band(to: PackedInt32Array, points: PackedVector2Array, offsets: Array, colors: Array, shift: Vector2 = Vector2.ZERO) -> void:
	var n := points.size()
	var rows := offsets.size()
	var base := _v.size()
	var out := 1.0 if _area(points) > 0.0 else -1.0
	for i in n:
		var d0 := (points[i] - points[(i + n - 1) % n]).normalized()
		var d1 := (points[(i + 1) % n] - points[i]).normalized()
		var normal := (Vector2(d0.y, -d0.x) + Vector2(d1.y, -d1.x)).normalized()
		# Longer at corners, so the strip keeps its width round them.
		normal *= out / maxf(0.5, normal.dot(Vector2(d1.y, -d1.x)))
		for r in rows:
			_v.append(points[i] + normal * float(offsets[r]) + shift)
			_c.append(colors[r])
	for i in n:
		var a := base + i * rows
		var b := base + ((i + 1) % n) * rows
		for r in rows - 1:
			to.append_array(PackedInt32Array([a + r, b + r, b + r + 1, a + r, b + r + 1, a + r + 1]))
