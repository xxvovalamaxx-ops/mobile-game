class_name DressStreet
extends RefCounted
## What stands round the clinic's yard besides HeroFront's work: the carport, the railings to the road, the mist.
## Built once into a few big meshes, one per material and side of the yard.

const FACE := 14.1                                  # z of the clinic's street wall
const TO_SUN := Vector3(-0.62, 0.5, 0.6)            # low, behind the forest on the left as you face the door
const CENTRE := Vector3(6.0, 0.0, 20.0)


## Vertices on their way to becoming one mesh.
class Buf:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var t := PackedFloat32Array()
	var i := PackedInt32Array()

	func point(p: Vector3, normal: Vector3, at: Vector2 = Vector2.ZERO, color: Color = Color.WHITE) -> void:
		v.append(p)
		n.append(normal)
		uv.append(at)
		c.append(color)

	## A flat polygon facing `normal`, corners in order round the edge.
	func face(corners: PackedVector3Array, normal: Vector3, color: Color = Color.WHITE) -> void:
		var from := v.size()
		for p in corners:
			point(p, normal, Vector2.ZERO, color)
		for k in range(1, corners.size() - 1):
			tri(from, from + k, from + k + 1, normal)

	## Three corners, wound so the side `normal` points to is the one drawn.
	func tri(a: int, b: int, d: int, normal: Vector3) -> void:
		if (v[b] - v[a]).cross(v[d] - v[a]).dot(normal) > 0.0:
			i.append_array([a, d, b])
		else:
			i.append_array([a, b, d])

	func box(xf: Transform3D, size: Vector3) -> void:
		for axis in 3:
			for side: float in [-1.0, 1.0]:
				var normal := Vector3.ZERO
				normal[axis] = side
				var u := Vector3.ZERO
				u[(axis + 1) % 3] = size[(axis + 1) % 3] * 0.5
				var w := Vector3.ZERO
				w[(axis + 2) % 3] = size[(axis + 2) % 3] * 0.5
				var mid := normal * size[axis] * 0.5
				face([xf * (mid - u - w), xf * (mid + u - w), xf * (mid + u + w), xf * (mid - u + w)], (xf.basis * normal).normalized())

	func block(a: Vector3, b: Vector3) -> void:
		box(Transform3D(Basis.IDENTITY, (a + b) * 0.5), (b - a).abs())

	## A flat piece with any outline, `thick` deep, lying in the local xy plane.
	func plate(outline: PackedVector2Array, thick: float, xf: Transform3D, both: bool = true) -> void:
		var tris := Geometry2D.triangulate_polygon(outline)
		for side: float in ([1.0, -1.0] if both else [1.0]):
			var normal := (xf.basis * Vector3(0, 0, side)).normalized()
			var from := v.size()
			for p in outline:
				point(xf * Vector3(p.x, p.y, side * thick * 0.5), normal)
			for k in range(0, tris.size(), 3):
				tri(from + tris[k], from + tris[k + 1], from + tris[k + 2], normal)
		if thick <= 0.0:
			return
		var turn := 1.0 if Geometry2D.is_polygon_clockwise(outline) else -1.0
		for k in outline.size():
			var a := outline[k]
			var b := outline[(k + 1) % outline.size()]
			var out := (b - a).orthogonal() * -turn
			face([xf * Vector3(a.x, a.y, thick * 0.5), xf * Vector3(b.x, b.y, thick * 0.5), xf * Vector3(b.x, b.y, -thick * 0.5), xf * Vector3(a.x, a.y, -thick * 0.5)],
				(xf.basis * Vector3(out.x, out.y, 0.0)).normalized())

	## A limb through `path`. `flare` spreads the foot into buttress roots.
	func tube(path: PackedVector3Array, radii: PackedFloat32Array, sides: int, flare: float = 0.0, shade: float = 1.0, tile: float = 0.8) -> void:
		var side := (path[1] - path[0]).normalized().cross(Vector3(0.31, 0.12, 0.94)).normalized()
		var around := maxf(roundf(TAU * radii[0] / tile), 1.0)
		var along := 0.0
		var base := v.size()
		for r in path.size():
			var dir := (path[mini(r + 1, path.size() - 1)] - path[maxi(r - 1, 0)]).normalized()
			side = (side - dir * side.dot(dir)).normalized()
			var other := dir.cross(side)
			if r > 0:
				along += path[r].distance_to(path[r - 1])
			var foot := exp(-along * 3.2) * flare
			var up := clampf(path[r].y / 4.0, 0.0, 1.0)
			for k in sides + 1:
				var ang := TAU * float(k % sides) / float(sides)
				var out := side * cos(ang) + other * sin(ang)
				var wide := 1.0 + foot * (0.35 + 0.65 * maxf(cos(ang * 4.0 + 0.7), 0.0)) + 0.07 * sin(ang * 3.0 + along * 1.3)
				point(path[r] + out * radii[r] * wide, (out - dir * foot * -0.5).normalized(), Vector2(around * float(k) / float(sides), -along / tile),
					Color(shade * lerpf(0.55, 1.0, clampf(path[r].y * 1.4, 0.0, 1.0)), up, 0.0))
				var tangent := (other * cos(ang) - side * sin(ang)).normalized()
				t.append_array([tangent.x, tangent.y, tangent.z, 1.0])
		for r in path.size() - 1:
			for k in sides:
				var a := base + r * (sides + 1) + k
				var d := a + sides + 1
				var normal := n[a] + n[a + 1] + n[d]
				tri(a, a + 1, d + 1, normal)
				tri(a, d + 1, d, normal)


var b: Building
var bufs: Dictionary = {}       # [material, part] -> Buf
var rng := RandomNumberGenerator.new()


static func dress(building: Building) -> void:
	var s := DressStreet.new()
	s.b = building
	s.rng.seed = 412
	s._materials()
	HeroFront.build(building)
	s._yard()
	s._shelter()
	s._air()
	s._commit()


## Materials only the street uses, kept with the game's others.
func _materials() -> void:
	var list := Mats._cache
	if list.has(&"street_mist"):
		return
	list[&"street_stone"] = Mats._prop("grey_plaster_02", {"tint": Color(0.6, 0.65, 0.56), "tex_size": 1.6, "grime": 0.9})
	list[&"street_wood"] = Mats._prop("weathered_brown_planks", {"tint": Color(0.52, 0.52, 0.47), "tex_size": 1.3, "grime": 0.8, "fade": 0.75})
	list[&"street_rust"] = Mats._prop("rusty_metal_sheet", {"tint": Color(0.5, 0.42, 0.35), "tex_size": 0.8, "grime": 0.7, "fade": 0.35})
	list[&"street_moss"] = Mats._organic("concrete_moss", {"tint": Color(0.5, 0.56, 0.3), "tex_size": 0.7, "moss_amount": 0.0, "roughness": 1.0, "normal_strength": 1.6})
	list[&"street_mist"] = Mats._shader_mat(load("res://src/shaders/street_mist.gdshader"), {})
	list[&"street_shaft"] = Mats._shader_mat(Mats.SHAFT, {"color": Color(1.0, 0.98, 0.9), "strength": 0.10})


func _buf(mat: StringName, part: StringName = &"front") -> Buf:
	var key := [mat, part]
	if not bufs.has(key):
		bufs[key] = Buf.new()
	return bufs[key]


func _commit() -> void:
	b._zone = &"outside"
	for key: Array in bufs:
		var buf: Buf = bufs[key]
		if buf.i.is_empty():
			continue
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = buf.v
		arrays[Mesh.ARRAY_NORMAL] = buf.n
		arrays[Mesh.ARRAY_TEX_UV] = buf.uv
		arrays[Mesh.ARRAY_COLOR] = buf.c
		if buf.t.size() == buf.v.size() * 4:
			arrays[Mesh.ARRAY_TANGENT] = buf.t
		arrays[Mesh.ARRAY_INDEX] = buf.i
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.resource_name = "%s %s" % key
		var mi := MeshInstance3D.new()
		mi.name = "Street_%s_%s" % key
		mi.mesh = mesh
		mi.layers = Building.SUN_LAYERS
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if key[0] == &"shade":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		else:
			mi.material_override = Mats.get_mat(key[0])
			if [&"street_stone", &"street_wood", &"street_rust", &"street_moss"].has(key[0]):
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		b._put(mi)


func _r(lo: float, hi: float) -> float:
	return rng.randf_range(lo, hi)


# ---------------------------------------------------------------- leaves

# ---------------------------------------------------------------- trees

# ---------------------------------------------------------------- the face of the building

func _rod(buf: Buf, from: Vector3, to: Vector3, r: float) -> void:
	buf.tube([from, to], [r, r], 5)


## A plank whose ends have rotted to a ragged edge.
func _plank(buf: Buf, xf: Transform3D, length: float, width: float, thick: float) -> void:
	var out := PackedVector2Array()
	for side: float in [1.0, -1.0]:
		var bite := _r(0.02, 0.14) if rng.randf() < 0.55 else 0.008
		for k in 4:
			var y := (float(k) / 3.0 - 0.5) * width * side
			out.append(Vector2(side * (length * 0.5 - rng.randf() * bite), y))
	buf.plate(out, thick, xf)


# ---------------------------------------------------------------- ivy

# ---------------------------------------------------------------- the yard

func _yard() -> void:
	b._blocker(Vector3(0.85, HeroFront.YARD, 15.0), Vector3(2.65, 0.65, 15.6), false)      # the bench
	_fence(_buf(&"street_stone"), _buf(&"street_rust"))


## What was a roof over the ambulance bay: posts, rafters, and sheets that slid
## when the front corner gave way.
func _shelter() -> void:
	var wood := _buf(&"street_wood", &"east")
	var tin := _buf(&"street_rust", &"east")
	var moss := _buf(&"street_moss", &"east")
	var corner := [Vector3(10.35, 2.62, 14.3), Vector3(14.0, 2.55, 14.3), Vector3(10.35, 2.3, 18.7), Vector3(14.0, 1.5, 18.5)]
	var on := func(u: float, v: float) -> Vector3:
		var sag := -0.16 * sin(u * PI) * sin(v * PI)
		return (corner[0] as Vector3).lerp(corner[1], u).lerp((corner[2] as Vector3).lerp(corner[3], u), v) + Vector3(0, sag, 0)
	for p: Array in [[0.03, 0.97], [0.97, 0.94], [0.03, 0.5], [0.97, 0.45]]:
		var top: Vector3 = on.call(p[0], p[1])
		var foot := Vector3(top.x + _r(-0.12, 0.12), -0.1, top.z + _r(-0.1, 0.1))
		if p[0] > 0.5 and p[1] > 0.9:
			foot.x += 0.75       # the post that kicked out
		var up := (top - foot).normalized()
		var side := up.cross(Vector3.BACK).normalized()
		wood.box(Transform3D(Basis(side, up, side.cross(up)), (top + foot) * 0.5), Vector3(0.12, top.distance_to(foot), 0.12))
		b._blocker(Vector3(foot.x - 0.08, 0, foot.z - 0.08), Vector3(foot.x + 0.08, 2.0, foot.z + 0.08), false)
	for k in 5:
		_beam(wood, on.call(k / 4.0, 0.0) + Vector3(0, -0.07, 0), on.call(k / 4.0, 1.0) + Vector3(0, -0.07, 0), 0.06, 0.11)
	for v: float in [0.02, 0.5, 0.98]:
		_beam(wood, on.call(0.0, v) + Vector3(0, -0.15, 0), on.call(1.0, v) + Vector3(0, -0.15, 0), 0.08, 0.12)
	for row in 7:
		for col in 9:
			if rng.randf() < (0.1 if col < 6 else 0.28):
				continue
			var u := (col + 0.5) / 9.0
			var v := (row + 0.5) / 7.0
			var p: Vector3 = on.call(u, v)
			var x_dir := ((on.call(minf(u + 0.05, 1.0), v) as Vector3) - (on.call(maxf(u - 0.05, 0.0), v) as Vector3)).normalized()
			var z_dir := ((on.call(u, minf(v + 0.05, 1.0)) as Vector3) - (on.call(u, maxf(v - 0.05, 0.0)) as Vector3)).normalized()
			var up := z_dir.cross(x_dir).normalized()
			var xf := Transform3D(Basis(x_dir, up, x_dir.cross(up)).rotated(up, _r(-0.05, 0.05)).rotated(x_dir, 0.03), p + up * (0.03 + _r(0.0, 0.015)))
			var slab := Vector3(0.43, 0.014, 0.74)
			(tin if (row + col * 3) % 4 != 0 else wood).box(xf, slab)
			if rng.randf() < 0.75:
				moss.plate([Vector2(-0.2, -0.3), Vector2(_r(-0.05, 0.1), -0.36), Vector2(0.21, _r(-0.3, -0.1)), Vector2(0.18, 0.2), Vector2(_r(-0.1, 0.1), 0.35), Vector2(-0.22, _r(0.0, 0.3))], 0.02,
					xf * Transform3D(Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN), Vector3(0, 0.018, 0)))


func _beam(buf: Buf, from: Vector3, to: Vector3, wide: float, high: float) -> void:
	var z := (to - from).normalized()
	var x := Vector3.UP.cross(z).normalized()
	buf.box(Transform3D(Basis(x, z.cross(x), z), (from + to) * 0.5), Vector3(wide, high, from.distance_to(to)))


## The railings between the yard and the road, and the gate nobody shut.
func _fence(stone: Buf, rust: Buf) -> void:
	const Z := 23.3
	for x: float in [3.2, 5.8]:
		stone.block(Vector3(x - 0.24, -0.1, Z - 0.24), Vector3(x + 0.24, 1.95, Z + 0.24))
		stone.block(Vector3(x - 0.31, 1.95, Z - 0.31), Vector3(x + 0.31, 2.06, Z + 0.31))
		stone.block(Vector3(x - 0.2, 2.06, Z - 0.2), Vector3(x + 0.2, 2.2, Z + 0.2))
		b._blocker(Vector3(x - 0.24, 0, Z - 0.24), Vector3(x + 0.24, 2.2, Z + 0.24), false)
	b._blocker(Vector3(-6.0, 0, Z - 0.05), Vector3(3.0, 1.5, Z + 0.05), false)
	b._blocker(Vector3(6.0, 0, Z - 0.05), Vector3(22.0, 1.5, Z + 0.05), false)
	var x := -6.0
	while x < 21.5:
		if x > 2.0 and x < 6.0:
			x = 6.04
		var w := minf(2.3, 2.96 - x) if x < 2.96 else 2.3
		if w > 0.4:
			var lean := _r(-0.07, 0.07) if rng.randf() < 0.7 else _r(0.2, 0.4)
			_railing(rust, Transform3D(Basis(Vector3.RIGHT, lean), Vector3(x, -0.05, Z)), w, 1.5)
		x += maxf(w, 0.4)
	_railing(rust, Transform3D(Basis(Vector3.UP, 1.15) * Basis(Vector3.BACK, -0.05), Vector3(3.48, 0.02, Z)), 1.15, 1.75)
	_railing(rust, Transform3D(Basis(Vector3.UP, 2.6) * Basis(Vector3.RIGHT, -PI * 0.5 + 0.05), Vector3(6.4, 0.05, Z + 1.7)), 1.15, 1.75)


func _railing(rust: Buf, xf: Transform3D, width: float, height: float) -> void:
	for y: float in [0.16, height - 0.22]:
		rust.box(xf * Transform3D(Basis.IDENTITY, Vector3(width * 0.5, y, 0)), Vector3(width, 0.04, 0.02))
	rust.box(xf * Transform3D(Basis.IDENTITY, Vector3(0.02, height * 0.5, 0)), Vector3(0.05, height, 0.05))
	var x := 0.15
	while x < width - 0.04:
		if rng.randf() > 0.1:
			var top := height * _r(0.97, 1.0)
			var bend := _r(-0.05, 0.05) if rng.randf() < 0.2 else 0.0
			rust.box(xf * Transform3D(Basis(Vector3.BACK, bend), Vector3(x, top * 0.5, 0)), Vector3(0.017, top, 0.017))
		x += 0.145


# ---------------------------------------------------------------- mist and light

func _air() -> void:
	var mist := _buf(&"street_mist", &"air")
	# [middle, width, height, thickness]: sheets facing the yard, row behind row.
	for s: Array in [[Vector3(6, 0, 27.0), 44.0, 3.4, 0.45], [Vector3(2, 0, 32.0), 60.0, 6.5, 0.8], [Vector3(10, 0, 39.0), 80.0, 12.0, 0.95],
			[Vector3(-9.5, 0, 12.0), 20.0, 2.6, 0.45], [Vector3(-12.5, 0, 6.0), 26.0, 6.0, 0.75], [Vector3(-16.0, 0, -2.0), 36.0, 13.0, 0.95],
			[Vector3(-8.5, 0, 17.0), 24.0, 2.6, 0.40], [Vector3(-15, 0, 16.0), 44.0, 7.5, 0.85], [Vector3(24.5, 0, 17.0), 24.0, 3.0, 0.45], [Vector3(31.0, 0, 16.0), 44.0, 8.0, 0.85]]:
		var mid: Vector3 = s[0]
		var to := (CENTRE - mid) * Vector3(1, 0, 1)
		var right := (Vector3(0, 0, 1) if mid.z > 14.0 and absf(to.x) > absf(to.z) else Vector3(1, 0, 0)) * float(s[1]) * 0.5
		var from := mist.v.size()
		for k in 4:
			mist.point(mid + right * (1.0 if k & 1 else -1.0) + Vector3(0, HeroFront.YARD - 0.1 + float(s[2]) * float(k >> 1), 0), to.normalized(), Vector2(k & 1, 1 - (k >> 1)), Color(1, 1, 1, s[3]))
		mist.i.append_array([from, from + 1, from + 3, from, from + 3, from + 2])
	# Where the cloud is thinnest: a few long pale blades in the trees on the left, all leaning the same way.
	var shaft := _buf(&"street_shaft", &"air")
	var sun := TO_SUN.normalized()
	for s: Array in [[Vector3(-3.6, 0, 13.4), 1.3, 12.0], [Vector3(-5.8, 0, 11.6), 2.2, 14.0], [Vector3(-9.0, 0, 9.5), 2.6, 15.0], [Vector3(-7.0, 0, 15.5), 1.8, 13.0]]:
		var foot: Vector3 = s[0]
		for roll: float in [0.0, 1.1]:
			var side := sun.cross(Vector3.UP).normalized().rotated(sun, roll) * float(s[1]) * 0.5
			var from := shaft.v.size()
			for k in 4:
				shaft.point(foot + side * (1.0 if k & 1 else -1.0) + sun * float(s[2]) * float(k >> 1), side.cross(sun).normalized(), Vector2(k & 1, 1 - (k >> 1)))
			shaft.i.append_array([from, from + 1, from + 3, from, from + 3, from + 2])
