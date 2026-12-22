class_name DressStreet
extends RefCounted
## The street in front of the clinic: the forest, its mist, and the face of the
## building it has eaten. The first ten seconds of the game.
##
## Almost everything here is built once into a few big meshes (one per material
## and side of the yard), so the whole forest costs a handful of draw calls and
## the half behind you is not drawn. Leaves are cards from one atlas of real
## boughs (tools/models/foliage_cards.py).

const FACE := 14.1                                  # z of the clinic's street wall
const TO_SUN := Vector3(-0.62, 0.5, 0.6)            # low, behind the forest on the left as you face the door
const CENTRE := Vector3(6.0, 0.0, 20.0)
const DOOR := Rect2(3.7, -0.2, 1.6, 2.42)           # x, y on the wall: nothing grows across these
const SIGN := Rect2(6.25, 2.75, 2.6, 0.62)
## Windows on the street wall: centre x, centre y, height, how much sky the room behind still gets.
const WINDOWS := [[1.95, 1.65, 1.3, 0.0], [7.75, 1.65, 1.3, 0.0], [11.35, 1.8, 1.1, 0.0], [14.35, 1.8, 1.1, 0.0],
	[1.95, 4.65, 1.3, 1.0], [4.75, 4.65, 1.3, 1.0], [7.75, 4.65, 1.3, 0.8], [11.35, 4.65, 1.3, 0.1], [14.35, 4.65, 1.3, 0.3]]
const WIN_W := 1.5

# Atlas cells, and how much of each cell's height is filled.
const BIRCH := 2          # 0 and 1 are broad leaves
const SHRUB := 3
const IVY := 4
const IVY_HANGING := 5
const FERN := 6
const CROWN := 7
const FILLED := {FERN: 0.52, SHRUB: 0.9}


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
	s._walls()
	s._porch()
	s._windows()
	s._mouldings()
	s._pipes()
	s._ivy_masses()
	s._yard()
	s._shelter()
	s._beds()
	s._forest()
	s._air()
	s._commit()


## Materials only the street uses, kept with the game's others.
func _materials() -> void:
	var list := Mats._cache
	if list.has(&"street_leaf"):
		return
	list[&"street_stone"] = Mats._prop("grey_plaster_02", {"tint": Color(0.6, 0.65, 0.56), "tex_size": 1.6, "grime": 0.9})
	list[&"street_wood"] = Mats._prop("weathered_brown_planks", {"tint": Color(0.52, 0.52, 0.47), "tex_size": 1.3, "grime": 0.8, "fade": 0.75})
	list[&"street_rust"] = Mats._prop("rusty_metal_sheet", {"tint": Color(0.5, 0.42, 0.35), "tex_size": 0.8, "grime": 0.7, "fade": 0.35})
	list[&"street_pipe"] = Mats._prop("green_metal_rust", {"tint": Color(1.1, 1.12, 1.08), "tex_size": 0.9, "grime": 0.7, "fade": 0.6})
	list[&"street_moss"] = Mats._organic("concrete_moss", {"tint": Color(0.5, 0.56, 0.3), "tex_size": 0.7, "moss_amount": 0.0, "roughness": 1.0, "normal_strength": 1.6})
	list[&"street_paint"] = Mats._prop("wood_peeling_paint_weathered", {"tint": Color(0.95, 0.98, 0.88), "tex_size": 0.9, "grime": 0.7, "upright_grain": true, "fade": 0.6})
	list[&"street_void"] = Mats._shader_mat(load("res://src/shaders/street_void.gdshader"), {})
	list[&"street_stain"] = Mats._shader_mat(load("res://src/shaders/street_stain.gdshader"), {})
	list[&"street_mist"] = Mats._shader_mat(load("res://src/shaders/street_mist.gdshader"), {})
	list[&"street_shaft"] = Mats._shader_mat(Mats.SHAFT, {"color": Color(1.0, 0.94, 0.7), "strength": 0.2})
	var bark: Shader = load("res://src/shaders/street_bark.gdshader")
	list[&"street_bark"] = Mats._shader_mat(bark, {"albedo_tex": Mats.tex("bark_brown_02", "diff"),
		"normal_tex": Mats.tex("bark_brown_02", "nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")})
	list[&"street_birch"] = Mats._shader_mat(bark, {"albedo_tex": load("res://assets/textures/street/birch_diff.jpg"),
		"normal_tex": load("res://assets/textures/street/birch_nor_gl.jpg"), "moss_albedo": Mats.tex("concrete_moss", "diff"),
		"tint": Color(0.93, 0.93, 0.9), "black_foot": 1.0})
	var leaf := ShaderMaterial.new()
	leaf.shader = load("res://src/shaders/foliage.gdshader")
	leaf.set_shader_parameter("atlas", load("res://assets/textures/street/foliage.png"))
	leaf.set_shader_parameter("to_sun", TO_SUN.normalized())
	list[&"street_leaf"] = leaf
	Mats._plants.append([leaf, 1.0])       # so gusts reach it like every other plant
	var glass := StandardMaterial3D.new()
	glass.vertex_color_use_as_albedo = true
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = 0.18
	glass.metallic_specular = 0.7
	list[&"street_glass"] = glass
	var plate := ShaderMaterial.new()
	plate.shader = Mats.MODEL
	plate.set_shader_parameter(&"albedo_tex", load("res://assets/textures/street/sign_diff.jpg"))
	plate.set_shader_parameter(&"arm_tex", load("res://assets/textures/street/sign_arm.jpg"))
	list[&"street_sign"] = plate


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
			if [&"street_wall", &"street_stone", &"street_wood", &"street_rust", &"street_pipe", &"street_moss", &"street_bark", &"street_birch", &"street_sign"].has(key[0]):
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		b._put(mi)


func _r(lo: float, hi: float) -> float:
	return rng.randf_range(lo, hi)


# ---------------------------------------------------------------- leaves

## One card from the atlas. `foot` is the middle of its lower edge, `up` and
## `right` its full height and width. `bulge` is the middle of the mass it
## belongs to: the normals point away from it, so the mass shades as one.
func _card(buf: Buf, cell: int, foot: Vector3, up: Vector3, right: Vector3, bulge: Vector3, open_foot: float, open_tip: float, age: float, sway: float) -> void:
	var filled: float = FILLED.get(cell, 1.0)
	up *= filled
	var u0 := float(cell % 4) * 0.25
	var v0 := float(cell / 4) * 0.5
	var from := buf.v.size()
	for k in 4:
		var x := float(k & 1)
		var y := float(k >> 1)
		var p := foot + right * (x - 0.5) + up * y
		var n := (p - bulge).normalized()
		buf.point(p, n, Vector2(u0 + 0.002 + x * 0.246, v0 + 0.498 - y * 0.496 * filled), Color(lerpf(open_foot, open_tip, y), age, sway * (y if cell != IVY_HANGING else 1.0 - y)))
	buf.i.append_array([from, from + 1, from + 3, from, from + 3, from + 2])


## A bough's worth of leaves growing along `dir`.
func _spray(buf: Buf, foot: Vector3, dir: Vector3, size: float, bulge: Vector3, open: float, sway: float, shadow: StringName = &"", birch: bool = false) -> void:
	var flat := dir.cross(Vector3.UP).normalized()
	if flat.length() < 0.5:
		flat = Vector3.RIGHT
	var right := flat.rotated(dir, _r(-1.15, 1.15))
	if birch:
		_card(buf, BIRCH, foot, dir * size, right * size, bulge, open * 0.7, open, _r(0.55, 1.0), sway * 1.3)
	else:
		_card(buf, rng.randi() % 2, foot, dir * size, right * size, bulge, open * 0.5, open, rng.randf() * 0.75, sway)
	if shadow != &"" and rng.randf() < 0.16:
		# Whole cards of leaves are dear to draw into the shadow map; a scrap this
		# shape lets the same sort of broken light through.
		var mid := foot + dir * size * 0.55
		var w := right * size * _r(0.2, 0.34)
		var h := dir * size * _r(0.22, 0.4)
		_buf(&"shade", shadow).face([mid - h, mid + w * 0.9 - h * 0.2, mid + w * 0.4 + h, mid - w * 0.7 + h * 0.5], right.cross(dir))


## Undergrowth: a dome of shrubs, ferns at its foot, boughs arching out of it.
func _brush(part: StringName, at: Vector3, size: float, rough: bool = false) -> void:
	var buf := _buf(&"street_leaf", part)
	var bulge := at - Vector3(0, size * 0.45, 0)
	var turn := rng.randf() * PI
	for k in (3 if rough else 5):
		var yaw := turn + PI * float(k) / (3.0 if rough else 5.0)
		var right := Vector3(cos(yaw), 0, sin(yaw))
		var off := right.cross(Vector3.UP) * _r(-0.3, 0.3) * size
		_card(buf, SHRUB, at + off - Vector3(0, 0.04, 0), Vector3(_r(-0.12, 0.12), 1.0, _r(-0.12, 0.12)) * size * _r(0.8, 1.05), right * size * _r(0.95, 1.25), bulge, 0.16, 0.85, rng.randf() * 0.5, 0.025)
	for k in (4 if rough else 9):
		var ang := TAU * float(k) / (4.0 if rough else 9.0) + rng.randf()
		var dir := Vector3(cos(ang), _r(0.45, 1.5), sin(ang)).normalized()
		_spray(buf, at + Vector3(cos(ang), 0, sin(ang)) * size * 0.12 + Vector3(0, size * 0.05, 0), dir, size * _r(0.65, 0.95), bulge, 0.8, 0.03)
	if not rough:
		for k in 5:
			var ang := TAU * float(k) / 5.0 + rng.randf()
			_fern(part, at + Vector3(cos(ang), 0, sin(ang)) * size * _r(0.5, 0.75), size * _r(0.55, 0.8), ang)


func _fern(part: StringName, at: Vector3, size: float, facing: float = -1.0) -> void:
	var yaw := (facing if facing >= 0.0 else rng.randf() * TAU) + _r(-0.4, 0.4)
	for k in 2:
		var right := Vector3(cos(yaw + k * 1.35), 0, sin(yaw + k * 1.35))
		_card(_buf(&"street_leaf", part), FERN, at - Vector3(0, 0.02, 0), Vector3(_r(-0.2, 0.2), 1.0, _r(-0.2, 0.2)) * size, right * size * 1.15, at - Vector3(0, size * 0.6, 0), 0.25, 0.95, rng.randf() * 0.4, 0.015)


# ---------------------------------------------------------------- trees

## A tree near enough to walk round. `low` is where its boughs start (0..1).
## Returns the line its trunk follows.
func tree(part: StringName, base: Vector3, height: float, radius: float, reach: float, low: float, climbed: float = 0.0, birch: bool = false) -> PackedVector3Array:
	var bark := _buf(&"street_birch" if birch else &"street_bark", part)
	var twigs := _buf(&"street_bark", part)
	var leaf := _buf(&"street_leaf", part)
	var lean := Vector3(_r(-1, 1), 0, _r(-1, 1)) * height * (0.09 if birch else 0.05)
	var wob := Vector3(_r(-1, 1), 0, _r(-1, 1)) * radius * 1.1
	var path := PackedVector3Array()
	var radii := PackedFloat32Array()
	for f: float in [0.0, 0.02, 0.05, 0.1, 0.19, 0.32, 0.47, 0.64, 0.82, 1.0]:
		path.append(base + Vector3(0, f * height - 0.05, 0) + lean * f * f + wob * sin(f * 5.0))
		radii.append(maxf(radius * (1.0 - 0.8 * f), 0.02))
	bark.tube(path, radii, 11, 0.6 if birch else 1.0, 1.0, 0.55 if birch else 0.8)
	for k in 5:
		_root(bark, base, TAU * float(k) / 5.0 + _r(-0.4, 0.4), radius, radius * _r(3.0, 6.0))
	var bulge := base + Vector3(0, height * (low * 0.6 + 0.35), 0)
	var ang := rng.randf() * TAU
	var boughs := 9
	var on := 9 if birch else 13
	for k in boughs:
		var f := lerpf(low, 0.93, float(k) / float(boughs - 1))
		ang += 2.4 + _r(-0.35, 0.35)
		var from := _along(path, f)
		var out := Vector3(cos(ang), 0, sin(ang))
		var far := reach * lerpf(1.1, 0.45, (f - low) / maxf(1.0 - low, 0.1)) * _r(0.8, 1.15)
		var limb := PackedVector3Array()
		var limb_r := PackedFloat32Array()
		var side := out.cross(Vector3.UP) * _r(-0.25, 0.25) * far
		for s in 5:
			var g := float(s) / 4.0
			# Birches reach up and let their ends hang.
			var rise := far * ((1.1 * g - 0.95 * g * g) if birch else (0.55 * g - 0.32 * g * g))
			limb.append(from + out * far * g + side * sin(g * 3.0) + Vector3(0, rise, 0))
			limb_r.append(maxf(radius * (1.0 - 0.8 * f) * lerpf(0.5, 0.06, g), 0.008))
		twigs.tube(limb, limb_r, 5, 0.0, 0.8)
		var height_open := lerpf(0.55, 1.0, float(k) / float(boughs - 1))
		for s in on:
			var g := lerpf(0.3, 1.0, float(s) / float(on - 1))
			var dir := (out * _r(0.3, 1.1) + out.cross(Vector3.UP) * _r(-1.1, 1.1) + Vector3(0, _r(-1.3, 0.2) if birch else _r(-0.45, 0.6), 0)).normalized()
			_spray(leaf, _along(limb, g), dir, _r(0.85, 1.45) * clampf(reach / 3.2, 0.7, 1.15), bulge, height_open * lerpf(0.6, 1.0, g), 0.05, part, birch)
	for k in 12:
		var a := TAU * float(k) / 12.0
		_spray(leaf, path[-1] - Vector3(0, _r(0.0, 1.6), 0), Vector3(cos(a), _r(0.2, 1.4), sin(a)).normalized(), _r(1.0, 1.7), bulge, 1.0, 0.06, part, birch)
	# What climbs it.
	var h := 0.1
	while h < climbed:
		var f := h / height
		var at := _along(path, f)
		var r := radius * (1.0 - 0.8 * f) + 0.05
		for k in 3:
			if rng.randf() < h / climbed * 0.7:
				continue
			var a := TAU * (float(k) / 3.0) + h * 1.7
			var out := Vector3(cos(a), _r(-0.1, 0.25), sin(a)).normalized()
			var size := _r(0.5, 0.75) * lerpf(1.1, 0.7, h / climbed)
			_card(leaf, IVY, at + out * r - Vector3(0, size * 0.5, 0), Vector3(0, size, 0) + out * size * 0.12, out.cross(Vector3.UP).normalized() * size, at - Vector3(0, 0.3, 0), 0.5, 0.9, rng.randf() * 0.2, 0.006)
		h += 0.34
	return path


func _along(path: PackedVector3Array, f: float) -> Vector3:
	# By height for trunks (they are cut finer near the ground), by order for limbs.
	if path.size() == 10:
		var y := lerpf(path[0].y, path[-1].y, clampf(f, 0.0, 1.0))
		for k in 9:
			if y <= path[k + 1].y:
				return path[k].lerp(path[k + 1], (y - path[k].y) / maxf(path[k + 1].y - path[k].y, 0.001))
		return path[-1]
	var s := clampf(f, 0.0, 1.0) * float(path.size() - 1)
	var i := mini(int(s), path.size() - 2)
	return path[i].lerp(path[i + 1], s - float(i))


func _root(bark: Buf, base: Vector3, ang: float, radius: float, length: float) -> void:
	var path := PackedVector3Array()
	var radii := PackedFloat32Array()
	var p := base + Vector3(cos(ang), 0, sin(ang)) * radius * 0.7
	for k in 6:
		var f := float(k) / 5.0
		path.append(Vector3(p.x, lerpf(radius * 0.3, -0.05, pow(f, 0.6)) + (0.02 if k % 2 == 1 else 0.0), p.z))
		radii.append(lerpf(radius * 0.26, 0.015, f))
		ang += _r(-0.45, 0.45)
		p += Vector3(cos(ang), 0, sin(ang)) * length / 5.0
	bark.tube(path, radii, 5, 0.0, 0.9)


## Out of reach: a trunk, and a crown of a few big cards turned to the yard.
func _far(part: StringName, base: Vector3, height: float, bare: bool) -> void:
	var lean := Vector3(_r(-1, 1), 0, _r(-1, 1)) * height * 0.05
	var r := height * _r(0.014, 0.024)
	_buf(&"street_bark", part).tube([base - Vector3(0, 0.2, 0), base + Vector3(0, 0.7, 0), base + Vector3(0, height * 0.45, 0) + lean * 0.3, base + Vector3(0, height * 0.95, 0) + lean],
		[r * 1.7, r, r * 0.72, r * 0.2], 6)
	if bare:
		return
	var leaf := _buf(&"street_leaf", part)
	var to := (CENTRE - base) * Vector3(1, 0, 1)
	var bulge := base + Vector3(0, height * 0.55, 0) - to.normalized() * 3.0
	for k in 9:
		var f := float(k) / 8.0
		var size := _r(3.6, 5.6) * lerpf(1.1, 0.75, f)
		var yaw := atan2(to.x, to.z) + _r(-0.5, 0.5)
		var right := Vector3(cos(yaw), 0, -sin(yaw)).rotated(Vector3(sin(yaw), 0, cos(yaw)), rng.randf() * TAU)
		var up := Vector3(sin(yaw), 0, cos(yaw)).cross(right)
		var mid := base + lean * f + Vector3(_r(-2.6, 2.6) * (1.0 - 0.5 * f), height * lerpf(0.42, 1.0, f), _r(-2.6, 2.6) * (1.0 - 0.5 * f))
		_card(leaf, CROWN, mid - up * size * 0.5, up * size, right * size, bulge, lerpf(0.4, 0.95, f), lerpf(0.4, 0.95, f), rng.randf() * 0.6, 0.02)


## Which mesh a spot belongs to, so the forest behind you can be skipped.
func _part(p: Vector3) -> StringName:
	if p.z < 13.0 and p.x > -1.0 and p.x < 17.0:
		return &"back"
	return &"west" if p.x < 1.5 and p.z < 23.0 else (&"east" if p.x > 11.5 and p.z < 23.0 else &"south")


func _forest() -> void:
	# The nearest are placed by hand: they frame the door, and carry the shade.
	var by_path := PackedVector3Array()
	# [foot, height, radius, reach, where the boughs start, how far ivy has climbed it, birch]
	for t: Array in [[Vector3(1.7, 0, 18.9), 12.0, 0.135, 2.5, 0.33, 0.0, true], [Vector3(-2.3, 0, 15.9), 13.0, 0.25, 3.4, 0.34, 4.6, false], [Vector3(-3.3, 0, 18.7), 12.0, 0.15, 2.6, 0.34, 0.0, true],
			[Vector3(-5.4, 0, 16.4), 14.0, 0.3, 3.5, 0.34, 0.0, false], [Vector3(-4.7, 0, 21.4), 12.5, 0.27, 3.5, 0.32, 3.0, false], [Vector3(0.1, 0, 24.8), 12.5, 0.16, 2.8, 0.34, 0.0, true],
			[Vector3(10.4, 0, 22.3), 11.5, 0.23, 3.2, 0.36, 0.0, false], [Vector3(15.7, 0, 16.6), 11.0, 0.25, 3.2, 0.36, 3.0, false], [Vector3(17.2, 0, 20.8), 12.0, 0.15, 2.6, 0.34, 0.0, true],
			[Vector3(19.4, 0, 22.0), 12.5, 0.31, 3.5, 0.32, 0.0, false], [Vector3(20.9, 0, 17.0), 14.0, 0.34, 3.7, 0.32, 0.0, false], [Vector3(6.9, 0, 25.4), 14.0, 0.3, 3.7, 0.4, 3.6, false]]:
		b._tree(t[0], t[1], t[2], true)
		var trunk := tree(_part(t[0]), t[0], t[1], t[2], t[3], t[4], t[5], t[6])
		if by_path.is_empty():
			by_path = trunk
	# The birch by the path puts its boughs across the front of the house.
	for bough: Array in [[0.235, Vector3(2.3, 1.15, -1.0), 20], [0.29, Vector3(1.5, 1.2, -1.5), 16], [0.26, Vector3(-1.6, 1.0, -0.9), 14], [0.3, Vector3(0.9, 1.3, 1.0), 12]]:
		var from := _along(by_path, bough[0])
		var reach: Vector3 = bough[1]
		var limb := PackedVector3Array()
		for k in 6:
			var g := float(k) / 5.0
			limb.append(from + Vector3(reach.x * g, reach.y * (1.75 * g - 1.15 * g * g) + _r(-0.04, 0.04), reach.z * g + _r(-0.06, 0.06)))
		_buf(&"street_bark", &"west").tube(limb, [0.026, 0.02, 0.015, 0.011, 0.007, 0.004], 5, 0.0, 0.9)
		for k in int(bough[2]):
			var g := lerpf(0.25, 1.0, float(k) / float(int(bough[2]) - 1))
			_spray(_buf(&"street_leaf", &"west"), _along(limb, g), (reach.normalized() * _r(0.1, 0.8) + Vector3(_r(-0.6, 0.6), _r(-1.0, 0.25), _r(-0.6, 0.6))).normalized(), _r(0.4, 0.75), limb[3] + Vector3(0, 0.9, 0), lerpf(0.8, 1.0, g), 0.03, &"", true)
	# Undergrowth, thickest where nobody ever walked.
	for u: Array in [[Vector3(-1.4, 0, 14.6), 1.1], [Vector3(-3.6, 0, 15.2), 1.6], [Vector3(-1.4, 0, 17.4), 0.8], [Vector3(-4.6, 0, 18.4), 1.4], [Vector3(-5.6, 0, 20.4), 1.8], [Vector3(-3.0, 0, 21.6), 1.2],
			[Vector3(0.35, 0, 14.75), 0.85], [Vector3(3.05, 0, 14.6), 0.5], [Vector3(6.6, 0, 14.75), 0.85], [Vector3(7.8, 0, 14.85), 0.95], [Vector3(8.9, 0, 15.1), 1.05], [Vector3(9.7, 0, 16.4), 0.8], [Vector3(14.6, 0, 15.2), 1.3],
			[Vector3(16.8, 0, 15.3), 1.5], [Vector3(18.7, 0, 15.6), 1.9], [Vector3(20.6, 0, 19.4), 2.0], [Vector3(16.0, 0, 19.0), 1.3], [Vector3(19.6, 0, 23.6), 1.9],
			[Vector3(0.9, 0, 20.4), 0.75], [Vector3(-0.9, 0, 20.2), 1.0], [Vector3(2.0, 0, 24.3), 1.2], [Vector3(8.6, 0, 24.2), 1.4], [Vector3(13.4, 0, 24.0), 1.6], [Vector3(-1.6, 0, 24.2), 1.5], [Vector3(16.2, 0, 24.5), 1.7]]:
		_brush(_part(u[0]), u[0], u[1])
	for k in 46:
		var ang := float(k) / 46.0 * TAU
		var p := CENTRE + Vector3(cos(ang) * _r(17.5, 25.0), 0, sin(ang) * _r(7.6, 17.0))
		if p.z > FACE - 3.0 and (p.z > 24.5 or p.x < -7.0 or p.x > 23.0):
			_brush(_part(p), p, _r(1.7, 3.0), true)
	for k in 22:
		var p := Vector3(_r(-16.0, -2.0), 0, _r(0.0, 13.5))
		_brush(&"west", p, _r(1.1, 2.4), true)
	# The forest beyond, row behind row into the mist.
	for k in 130:
		var p := Vector3(_r(-29.0, 45.0), 0, _r(-14.0, 45.0))
		if (p.x > -8.0 and p.x < 24.5 and p.z < 28.5 and p.z > 13.0) or (p.x > -4.0 and p.x < 20.0 and p.z <= 13.0) or (p.x > 24.5 and p.z < 0.0):
			continue
		_far(_part(p), p, _r(11.0, 18.0), k % 5 < 2)
	for k in 9:
		# Crowns that stand over the roof.
		_far(&"back", Vector3(-3.0 + k * 2.7 + _r(-1.0, 1.0), 0, _r(-9.0, -3.0)), _r(13.0, 18.0), false)


# ---------------------------------------------------------------- the face of the building

func _porch() -> void:
	var stone := _buf(&"street_stone")
	var rust := _buf(&"street_rust")
	var moss := _buf(&"street_moss")
	# Threshold, then the slab over the door: a heavy thing, broken off at one corner.
	stone.block(Vector3(3.82, -0.03, 14.06), Vector3(5.18, 0.012, 14.34))
	var lie := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)
	var lip := PackedVector2Array([Vector2(2.95, 14.05), Vector2(6.05, 14.05), Vector2(6.05, 15.2), Vector2(5.9, 15.34), Vector2(5.66, 15.38), Vector2(5.52, 15.52), Vector2(5.2, 15.5), Vector2(2.95, 15.52)])
	stone.plate(lip, 0.2, Transform3D(lie, Vector3(0, 2.68, 0)))
	stone.plate([Vector2(3.05, 14.05), Vector2(5.95, 14.05), Vector2(5.95, 15.1), Vector2(5.4, 15.4), Vector2(3.05, 15.42)], 0.07, Transform3D(lie, Vector3(0, 2.55, 0)))
	moss.plate([Vector2(2.93, 14.05), Vector2(6.0, 14.05), Vector2(6.06, 15.1), Vector2(5.7, 15.33), Vector2(5.5, 15.5), Vector2(4.3, 15.46), Vector2(2.94, 15.54)], 0.05, Transform3D(lie, Vector3(0, 2.795, 0)))
	# Moss hangs over the front edge in a torn fringe.
	_fringe(moss, Vector3(2.95, 2.82, 15.53), Vector3(5.24, 2.82, 15.51), 0.13)
	_fringe(moss, Vector3(2.94, 2.82, 14.1), Vector3(2.94, 2.82, 15.52), 0.13)
	for k in 4:
		var x := 5.5 + k * 0.13
		_rod(rust, Vector3(x, 2.68, 15.2), Vector3(x + _r(-0.05, 0.08), 2.68 - _r(0.0, 0.12), 15.58 - k * 0.05), 0.008)
	# Low walls either side of the step, with caps the moss has taken.
	for x: float in [3.18, 5.82]:
		stone.block(Vector3(x - 0.15, -0.1, 14.1), Vector3(x + 0.15, 0.58, 15.42))
		stone.block(Vector3(x - 0.21, 0.58, 14.1), Vector3(x + 0.21, 0.67, 15.48))
		stone.block(Vector3(x - 0.2, -0.1, 15.1), Vector3(x + 0.2, 0.62, 15.46))
		moss.plate([Vector2(x - 0.2, 14.15), Vector2(x + 0.17, 14.2), Vector2(x + 0.21, 14.9), Vector2(x + 0.12, 15.3), Vector2(x + 0.19, 15.49), Vector2(x - 0.21, 15.48), Vector2(x - 0.14, 14.8)], 0.035, Transform3D(lie, Vector3(0, 0.68, 0)))
		_fringe(moss, Vector3(x - 0.21, 0.69, 15.485), Vector3(x + 0.21, 0.69, 15.485), 0.12)
		_fringe(moss, Vector3(x + 0.212 * signf(4.5 - x), 0.69, 14.1), Vector3(x + 0.212 * signf(4.5 - x), 0.69, 15.48), 0.1)
		b._blocker(Vector3(x - 0.2, 0, 14.1), Vector3(x + 0.2, 0.68, 15.48), false)
	# The sign, white enamel. It hangs by one end.
	var hang := Transform3D(Basis(Vector3.BACK, -0.022) * Basis(Vector3.RIGHT, 0.05), Vector3(7.55, 3.06, 14.21))
	var sign_buf := _buf(&"street_sign")
	var half := Vector2(1.28, 0.24)
	for k in 4:
		var x := float(k & 1)
		var y := float(k >> 1)
		sign_buf.point(hang * Vector3((x - 0.5) * half.x * 2.0, (y - 0.5) * half.y * 2.0, 0.0), hang.basis.z, Vector2(x, 1.0 - y))
		sign_buf.t.append_array([hang.basis.x.x, hang.basis.x.y, hang.basis.x.z, 1.0])
	sign_buf.i.append_array([0, 3, 1, 0, 2, 3])
	for edge: Array in [[Vector3(0, half.y, -0.012), Vector3(half.x * 2 + 0.03, 0.022, 0.04)], [Vector3(0, -half.y, -0.012), Vector3(half.x * 2 + 0.03, 0.022, 0.04)],
			[Vector3(-half.x, 0, -0.012), Vector3(0.022, half.y * 2, 0.04)], [Vector3(half.x, 0, -0.012), Vector3(0.022, half.y * 2, 0.04)], [Vector3(0, 0, -0.012), Vector3(half.x * 2, half.y * 2, 0.012)]]:
		rust.box(hang * Transform3D(Basis.IDENTITY, edge[0]), edge[1])
	for x: float in [-1.0, 1.0]:
		rust.block(Vector3(7.55 + x - 0.02, 3.2, 14.1), Vector3(7.55 + x + 0.02, 3.25, 14.21))
	# A lamp on a bent arm, dark since the power went.
	var arm := PackedVector3Array([Vector3(5.5, 2.24, 14.1), Vector3(5.5, 2.33, 14.18), Vector3(5.5, 2.36, 14.3), Vector3(5.49, 2.3, 14.4), Vector3(5.48, 2.22, 14.42)])
	rust.tube(arm, [0.013, 0.013, 0.013, 0.013, 0.013], 6)
	rust.block(Vector3(5.45, 2.17, 14.1), Vector3(5.55, 2.32, 14.122))
	var shade := PackedVector3Array([Vector3(5.48, 2.24, 14.42), Vector3(5.478, 2.2, 14.425), Vector3(5.47, 2.15, 14.43), Vector3(5.46, 2.08, 14.445)])
	_buf(&"street_pipe").tube(shade, [0.03, 0.045, 0.1, 0.15], 12)
	_buf(&"street_pipe").tube([shade[3], shade[2], shade[1]], [0.146, 0.092, 0.03], 12)


## A torn skirt of moss hanging down a face, from `a` to `z` along its top.
func _fringe(moss: Buf, a: Vector3, z: Vector3, depth: float) -> void:
	var along := z - a
	var out := PackedVector2Array([Vector2(0, 0), Vector2(along.length(), 0)])
	var x := along.length()
	var deep := _r(0.3, 0.8)
	while x > 0.0:
		out.append(Vector2(x, -depth * deep))
		deep = clampf(deep + _r(-0.35, 0.35), 0.18, 1.0) if rng.randf() < 0.85 else _r(1.0, 1.9)
		x -= _r(0.025, 0.11)
	out.append(Vector2(0, -depth * 0.4))
	var u := along.normalized()
	moss.plate(out, 0.024, Transform3D(Basis(u, Vector3.UP, u.cross(Vector3.UP)), a))


## The clinic's street walls come as some forty boxes. Drawn as one mesh they
## look the same; the boxes stay for their colliders and the light bake.
func _walls() -> void:
	if b.for_baking:
		return
	var plaster := Mats.get_mat(&"facade").duplicate() as ShaderMaterial
	plaster.set_shader_parameter("tint", Color(0.8, 0.8, 0.66))
	plaster.set_shader_parameter("peel", 0.62)
	Mats._cache[&"street_wall"] = plaster
	var buf := _buf(&"street_wall")
	for s: Dictionary in b.shell:
		if s.facade:
			buf.block(s.a, s.b)
			(s.mesh as MeshInstance3D).visible = false
	# Runs under every sill and along the cornice, green damp along the foot.
	var stain := _buf(&"street_stain")
	var marks: Array = [[-0.1, 16.1, 4.7, 6.1, 0.8], [2.95, 3.75, 0.4, 2.55, 0.8], [5.25, 6.05, 0.4, 2.55, 0.8]]
	for w: Array in WINDOWS:
		if float(w[1]) < 3.0:
			continue
		marks.append([float(w[0]) - 0.95, float(w[0]) + 0.95, float(w[1]) - float(w[2]) * 0.5 - 1.7, float(w[1]) - float(w[2]) * 0.5 - 0.08, 0.95])
	for x: Array in [[-0.1, 3.75], [5.25, 16.1]]:
		marks.append([x[0], x[1], 2.0, 0.3, 0.55])      # and up from the ground
	for m: Array in marks:
		# UV.y is 0 where the water starts and 1 where it has dried out.
		var from := stain.v.size()
		for k in 4:
			stain.point(Vector3(m[1] if k & 1 else m[0], m[3] if k >> 1 else m[2], FACE + 0.004), Vector3.BACK, Vector2(k & 1, 1 - (k >> 1)), Color(1, 1, 1, m[4]))
		stain.tri(from, from + 1, from + 3, Vector3.BACK)
		stain.tri(from, from + 3, from + 2, Vector3.BACK)
	# The forest floor goes on past the corners of the building.
	for x: Array in [[-30.0, -0.1], [16.1, 46.0]]:
		_buf(&"ground", &"west" if x[0] < 0.0 else &"east").face([Vector3(x[0], -0.02, -16.0), Vector3(x[1], -0.02, -16.0), Vector3(x[1], -0.02, FACE), Vector3(x[0], -0.02, FACE)], Vector3.UP)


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


func _windows() -> void:
	var stone := _buf(&"street_stone")
	var paint := _buf(&"street_paint")
	var wood := _buf(&"street_wood")
	var rust := _buf(&"street_rust")
	for i in WINDOWS.size():
		var x: float = WINDOWS[i][0]
		var y: float = WINDOWS[i][1]
		var hh: float = float(WINDOWS[i][2]) * 0.5
		var hw := WIN_W * 0.5
		_buf(&"street_void").face([Vector3(x - hw, y - hh, FACE + 0.006), Vector3(x + hw, y - hh, FACE + 0.006), Vector3(x + hw, y + hh, FACE + 0.006), Vector3(x - hw, y + hh, FACE + 0.006)],
			Vector3.BACK, Color(WINDOWS[i][3], 0, 0))
		# A stone surround standing proud of the wall gives the opening its depth.
		stone.block(Vector3(x - hw - 0.15, y - hh, FACE), Vector3(x - hw, y + hh, FACE + 0.13))
		stone.block(Vector3(x + hw, y - hh, FACE), Vector3(x + hw + 0.15, y + hh, FACE + 0.13))
		stone.block(Vector3(x - hw - 0.2, y + hh, FACE), Vector3(x + hw + 0.2, y + hh + 0.17, FACE + 0.16))
		stone.box(Transform3D(Basis(Vector3.BACK, _r(-0.012, 0.012)), Vector3(x, y - hh - 0.05, FACE + 0.13)), Vector3(WIN_W + 0.46, 0.1, 0.27))
		_sash(paint, x, y, hw, hh, i)
		if y < 3.0:
			# Bars, then the boards somebody nailed over them from the outside.
			for k in 6:
				if rng.randf() < 0.17:
					continue
				var bx := x - hw + 0.14 + k * (WIN_W - 0.28) / 5.0
				_rod(rust, Vector3(bx, y - hh, FACE + 0.085), Vector3(bx + (_r(-0.1, 0.1) if rng.randf() < 0.25 else 0.0), y + hh, FACE + 0.085), 0.009)
			for f: float in [-0.55, 0.55]:
				rust.block(Vector3(x - hw, y + hh * f - 0.012, FACE + 0.075), Vector3(x + hw, y + hh * f + 0.012, FACE + 0.081))
			var top := y + hh - 0.16
			for k in 5:
				var at := top - k * (hh * 2.0 - 0.28) / 4.0
				var luck := rng.randf()
				if luck < 0.2:
					continue
				var slope := _r(-0.05, 0.05)
				var off := _r(-0.06, 0.06)
				var length := 1.86
				if luck < 0.36:
					# Come away at one end and swung down on the last nail.
					slope = _r(0.35, 0.6) * (1.0 if rng.randf() < 0.5 else -1.0)
				elif luck < 0.52:
					length = _r(0.8, 1.15)
					off = (hw + 0.1 - length * 0.5) * (1.0 if rng.randf() < 0.5 else -1.0)
				_plank(wood, Transform3D(Basis(Vector3.BACK, slope) * Basis(Vector3.UP, _r(-0.02, 0.02)), Vector3(x + off, at, FACE + 0.155 + _r(0.0, 0.02))), length, _r(0.15, 0.23), 0.026)
	# A bough has found its own way out of one of them.
	var limb := PackedVector3Array([Vector3(11.1, 4.2, 14.12), Vector3(11.25, 4.5, 14.6), Vector3(11.6, 5.0, 15.0), Vector3(11.8, 5.7, 15.2)])
	_buf(&"street_bark").tube(limb, [0.07, 0.055, 0.035, 0.012], 6, 0.0, 0.7)
	for k in 12:
		_spray(_buf(&"street_leaf"), _along(limb, _r(0.2, 1.0)), Vector3(_r(-0.9, 0.9), _r(-0.3, 1.0), _r(0.2, 1.0)).normalized(), _r(0.6, 1.0), Vector3(11.4, 4.4, 14.0), 0.9, 0.03)


## Frame, glazing bars, and whatever glass is left in them.
func _sash(paint: Buf, x: float, y: float, hw: float, hh: float, i: int) -> void:
	var z0 := FACE + 0.012
	var z1 := FACE + 0.055
	paint.block(Vector3(x - hw, y - hh, z0), Vector3(x - hw + 0.06, y + hh, z1))
	paint.block(Vector3(x + hw - 0.06, y - hh, z0), Vector3(x + hw, y + hh, z1))
	paint.block(Vector3(x - hw, y + hh - 0.06, z0), Vector3(x + hw, y + hh, z1))
	paint.block(Vector3(x - hw, y - hh, z0), Vector3(x + hw, y - hh + 0.07, z1))
	# Three lights wide: stout mullions between, thin bars across, some broken away.
	var gone := rng.randi() % 6 if y > 3.0 else 9
	for k in 2:
		var bx := x - hw + WIN_W * float(k + 1) / 3.0
		paint.block(Vector3(bx - 0.035, y - hh, z0), Vector3(bx + 0.035, y + hh, z1 + 0.012))
	for col in 3:
		var a := x - hw + WIN_W * col / 3.0 + 0.035
		var c := x - hw + WIN_W * (col + 1) / 3.0 - 0.035
		for row in 3:
			var lo := y - hh + 0.06 + (hh * 2.0 - 0.12) * row / 3.0
			var hi := lo + (hh * 2.0 - 0.12) / 3.0
			if row > 0:
				if gone == col * 2 + row - 1:
					paint.box(Transform3D(Basis(Vector3.BACK, _r(0.25, 0.5)), Vector3((a + c) * 0.5, lo - 0.08, FACE + 0.035)), Vector3(c - a, 0.026, 0.026))
				else:
					paint.block(Vector3(a, lo - 0.013, z0), Vector3(c, lo + 0.013, z1 - 0.01))
			_pane(Vector2(a, lo + 0.012), Vector2(c, hi - 0.012), rng.randf() + (0.08 if i > 3 else 0.0))


## One pane between corners `a` and `c`: whole if luck is high, else teeth round the edge.
func _pane(a: Vector2, c: Vector2, luck: float) -> void:
	var glass := _buf(&"street_glass")
	var z := FACE + 0.03
	var dirt := rng.randf() * rng.randf()
	var film := Color(0.05 + 0.14 * dirt, 0.07 + 0.16 * dirt, 0.055 + 0.12 * dirt, 0.35 + 0.4 * dirt)
	if luck > 0.72:
		glass.face([Vector3(a.x, a.y, z), Vector3(c.x, a.y, z), Vector3(c.x, c.y, z), Vector3(a.x, c.y, z)], Vector3.BACK, film)
		return
	if luck < 0.3:
		return
	# The hole: off centre, its rim uneven, and in places right out to the frame.
	var mid := Vector2(lerpf(a.x, c.x, _r(0.25, 0.75)), lerpf(a.y, c.y, _r(0.25, 0.75)))
	var rim: Array[Vector2] = []
	var hole: Array[Vector2] = []
	var ang := rng.randf()
	var full := ang + TAU
	var deep := _r(0.3, 0.9)
	while ang < full - 0.12:
		var d := Vector2(cos(ang), sin(ang))
		var t := 9.0
		for axis in 2:
			if absf(d[axis]) > 0.001:
				t = minf(t, ((c[axis] if d[axis] > 0.0 else a[axis]) - mid[axis]) / d[axis])
		rim.append(mid + d * t)
		if rng.randf() < 0.4:
			deep = _r(0.25, 1.0)
		hole.append(mid + d * t * clampf(deep + _r(-0.12, 0.12), 0.2, 1.0))
		ang += _r(0.16, 0.7)
	var pale := Color(film.r * 1.3, film.g * 1.3, film.b * 1.3, maxf(film.a, 0.5))
	for k in rim.size():
		var j := (k + 1) % rim.size()
		glass.face([Vector3(rim[k].x, rim[k].y, z), Vector3(rim[j].x, rim[j].y, z), Vector3(hole[j].x, hole[j].y, z), Vector3(hole[k].x, hole[k].y, z)], Vector3.BACK, pale)


func _mouldings() -> void:
	var stone := _buf(&"street_stone")
	# A plinth, which also closes the finger-wide gap between wall and ground.
	for span: Array in [[-0.14, 3.72], [5.28, 16.14]]:
		var from: float = span[0]
		while from < float(span[1]) - 0.05:
			var to := minf(from + _r(1.1, 2.4), span[1])
			var y := 0.36 + _r(-0.012, 0.012)
			stone.block(Vector3(from, -0.12, FACE), Vector3(to - 0.012, y, FACE + 0.05))
			stone.box(Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3((from + to) * 0.5, y, FACE + 0.02)), Vector3(to - from - 0.012, 0.05, 0.06))
			from = to
	for side: Array in [[-0.1, -1.0], [16.1, 1.0]]:
		stone.block(Vector3(side[0], -0.12, 0.0), Vector3(float(side[0]) + float(side[1]) * 0.05, 0.36, FACE + 0.05))
	# The cornice, with bites out of it.
	var x := -0.35
	while x < 16.35:
		var to := minf(x + _r(0.6, 1.7), 16.35)
		var luck := rng.randf()
		if luck > 0.1:
			var tilt := Transform3D(Basis(Vector3.BACK, _r(-0.006, 0.006)), Vector3((x + to) * 0.5, 0, 0))
			var w := to - x - 0.012
			stone.box(tilt * Transform3D(Basis.IDENTITY, Vector3(0, 6.02, FACE + 0.045)), Vector3(w, 0.1, 0.09))
			if luck > 0.2:
				stone.box(tilt * Transform3D(Basis.IDENTITY, Vector3(0, 6.15, FACE + 0.1)), Vector3(w, 0.16, 0.2))
			if luck > 0.3:
				stone.box(tilt * Transform3D(Basis.IDENTITY, Vector3(0, 6.31, FACE + 0.16)), Vector3(w, 0.15, 0.34))
				stone.box(tilt * Transform3D(Basis.IDENTITY, Vector3(0, 6.41, FACE + 0.18)), Vector3(w, 0.06, 0.42))
				if rng.randf() < 0.6:
					_fringe(_buf(&"street_moss"), Vector3(x + 0.03, 6.45, FACE + 0.395), Vector3(to - 0.05, 6.45, FACE + 0.395), 0.13)
			else:
				for k in 3:
					var bx := _r(x, to)
					_rod(_buf(&"street_rust"), Vector3(bx, 6.28, FACE), Vector3(bx + _r(-0.05, 0.05), 6.28 - _r(0.0, 0.1), FACE + _r(0.15, 0.32)), 0.007)
		# The parapet above it stands to a different height every metre.
		var high := 6.4 + maxf(_r(-0.45, 0.4), 0.0)
		if high > 6.45:
			stone.block(Vector3(x, 6.38, FACE - 0.22), Vector3(to, high, FACE + 0.02))
		x = to


func _pipes() -> void:
	var rust := _buf(&"street_rust")
	var tin := _buf(&"street_pipe")
	for p: Array in [[6.15, 0.3, 6.0], [2.98, 3.3, 6.0], [15.75, 0.3, 6.0]]:
		var x: float = p[0]
		var foot: float = p[1]
		var top: float = p[2]
		tin.tube([Vector3(x, foot, FACE + 0.1), Vector3(x + 0.01, (foot + top) * 0.5, FACE + 0.1), Vector3(x, top - 0.1, FACE + 0.1), Vector3(x, top + 0.12, FACE + 0.28)], [0.05, 0.05, 0.05, 0.05], 8)
		tin.block(Vector3(x - 0.13, top - 0.28, FACE), Vector3(x + 0.13, top - 0.06, FACE + 0.2))
		var y := foot + 0.5
		while y < top - 0.4:
			tin.tube([Vector3(x, y, FACE + 0.1), Vector3(x, y + 0.07, FACE + 0.1)], [0.062, 0.062], 8)
			rust.block(Vector3(x - 0.09, y + 0.02, FACE), Vector3(x + 0.09, y + 0.05, FACE + 0.06))
			y += 1.55
		if foot < 1.0:
			tin.tube([Vector3(x, foot + 0.04, FACE + 0.1), Vector3(x, foot - 0.1, FACE + 0.14), Vector3(x, foot - 0.18, FACE + 0.3)], [0.052, 0.052, 0.056], 8)
	# The length that came off the broken one, against the wall where it fell.
	tin.tube([Vector3(2.84, 0.03, 14.85), Vector3(2.6, 2.1, 14.32)], [0.05, 0.05], 8)


# ---------------------------------------------------------------- ivy

func _ivy_masses() -> void:
	var front := [DOOR, SIGN, Rect2(2.9, 2.4, 3.2, 0.5)]
	# One end of the clinic is gone under it, from the ground to the roof.
	_heap(8.9, 11.6, 7.0, 0.8)
	_heap(12.3, 13.7, 6.9, 0.45)
	_heap(14.9, 16.2, 6.9, 0.6)
	# [foot x, height, width, thickness]
	for s: Array in [[0.05, 5.6, 0.42, 0.7], [0.5, 2.6, 0.4, 0.6], [3.3, 2.3, 0.22, 0.4], [5.75, 2.2, 0.2, 0.4], [6.25, 6.4, 0.24, 0.5], [8.4, 5.4, 0.45, 0.7], [11.4, 4.4, 0.5, 0.7]]:
		_ivy(Vector3(0, 0, FACE), Vector3.RIGHT, Vector3.BACK, s[0], s[1], s[2], s[3], front)
	# Round the corners, where nobody comes close.
	for z: float in [13.4, 11.2, 8.8]:
		_ivy(Vector3(-0.1, 0, 0), Vector3.BACK, Vector3.LEFT, z, _r(4.0, 6.8), 0.9, 0.35, [])
		_ivy(Vector3(16.1, 0, 0), Vector3.BACK, Vector3.RIGHT, z, _r(4.0, 6.8), 0.9, 0.35, [])
	var leaf := _buf(&"street_leaf")
	# Trailing off the slab over the door, and over the edge of the roof.
	for k in 9:
		var x := lerpf(3.0, 6.0, float(k) / 8.0) + _r(-0.12, 0.12)
		if absf(x - 4.4) < 0.75:
			continue
		var size := _r(0.4, 0.75)
		_card(leaf, IVY_HANGING, Vector3(x, 2.84 - size, 15.57 - maxf(x - 5.3, 0.0) * 0.3), Vector3(0, size, -0.05), Vector3(size, 0, _r(-0.12, 0.12)), Vector3(x, 2.8, 14.3), 0.8, 0.95, rng.randf() * 0.4, 0.02)
	for k in 9:
		var x := _r(5.0, 6.1) if k % 2 == 0 else _r(3.0, 3.7)
		_card(leaf, IVY, Vector3(x, 2.84, _r(14.7, 15.4)), Vector3(0, 0.2, -0.5), Vector3(_r(0.5, 0.7), 0.05, 0), Vector3(x, 1.9, 14.5), 0.9, 0.6, rng.randf() * 0.4, 0.006)
	for k in 26:
		var x := _r(-0.3, 16.3)
		var size := _r(0.6, 1.5) * (0.6 if x < 8.0 else 1.0)
		_card(leaf, IVY_HANGING, Vector3(x, 6.52 - size, FACE + 0.43), Vector3(0, size, -0.06), Vector3(size * 0.8, 0, _r(-0.15, 0.15)), Vector3(x, 6.4, FACE - 0.4), 0.75, 1.0, rng.randf() * 0.5, 0.03)
	for k in 12:
		_brush(&"front", Vector3(_r(-0.2, 16.2), 6.42, FACE - _r(0.1, 0.9)), _r(0.5, 1.1), true)
	for x: float in [1.1, 9.9, 14.1]:
		# Seeds that landed in the gutter.
		var root := Vector3(x, 6.4, 13.8)
		var tip := root + Vector3(_r(-0.4, 0.4), _r(1.6, 2.6), _r(0.1, 0.6))
		_buf(&"street_birch").tube([root, root.lerp(tip, 0.5) + Vector3(0.1, 0, 0), tip], [0.04, 0.028, 0.008], 5, 0.0, 1.0, 0.4)
		for k in 14:
			_spray(leaf, root.lerp(tip, _r(0.25, 1.0)), Vector3(_r(-1, 1), _r(-0.6, 0.8), _r(-1, 1)).normalized(), _r(0.55, 0.95), root.lerp(tip, 0.4), 0.95, 0.05, &"", true)


## Ivy so old it stands off the wall like a hedge: a dark heart, and a swollen
## skin of leaves over it whose cards follow the swelling.
func _heap(x0: float, x1: float, height: float, deep: float) -> void:
	var leaf := _buf(&"street_leaf")
	var bulk := FastNoiseLite.new()
	bulk.seed = 9
	bulk.frequency = 0.55
	var wide := x1 - x0
	var swell := func(u: float, y: float) -> float:
		var side := 1.0 - pow(absf(u * 2.0 - 1.0), 2.4)
		var up := 0.75 + 0.35 * sin(y * 1.1 + x0) * bulk.get_noise_2d(x0, y) + (0.35 if y > height - 1.3 else 0.0) + 0.3 * exp(-y * 1.4)
		return deep * maxf(side, 0.0) * up * (1.0 + 0.9 * bulk.get_noise_2d(u * wide * 1.7 + x0, y * 1.7))
	var y := 0.0
	while y < height:
		var u := 0.0
		while u < 1.0:
			for skin in 3:
				var pu := u + _r(-0.5, 0.5) * 0.26 / wide
				var py := y + _r(-0.16, 0.16)
				# The outline wanders in and out, and frays; it is broadest at the foot.
				var waist := 0.2 * sin(clampf(py / height, 0.0, 1.0) * PI)
				if pu < waist + 0.3 * bulk.get_noise_2d(py * 1.6, x0 * 3.0) + _r(-0.06, 0.03) or pu > 1.0 - waist * 0.6 + 0.3 * bulk.get_noise_2d(py * 1.6, x0 * 7.0) + _r(-0.03, 0.06):
					continue
				if _covers([SIGN], x0 + pu * wide, py, 0.22) or _covers([Rect2(8.0, 3.9, 0.55, 1.4)], x0 + pu * wide, py, 0.2):
					continue
				var d: float = swell.call(pu, py)
				var tilt := Vector3((d - float(swell.call(pu + 0.12, py))) / (0.12 * wide), (d - float(swell.call(pu, py + 0.3))) / 0.3 + 0.25, 1.0).normalized()
				var p := Vector3(x0 + pu * wide, py, FACE + 0.05 + d * (0.45 if skin == 0 else _r(0.8, 1.08)))
				var size := _r(0.6, 0.85) if skin == 0 else _r(0.42, 0.72)
				var up := (Vector3.UP - tilt * tilt.y).normalized().rotated(tilt, _r(-0.5, 0.5))
				up = (up + tilt * _r(-0.3, 0.1)).normalized() * size
				var right := up.cross(tilt).normalized() * size + tilt * _r(-0.25, 0.25) * size
				# Hollows are dark, shoulders catch the light.
				var hollow := clampf(0.68 + 1.3 * bulk.get_noise_2d(pu * wide * 1.7 + x0, py * 1.7), 0.28, 1.0)
				var open := 0.18 if skin == 0 else _r(0.7, 1.0) * hollow
				_card(leaf, IVY if rng.randf() < 0.8 else IVY_HANGING, p - up * 0.5, up, right, p - tilt * 0.8, open * 0.6, open, rng.randf() * 0.25, 0.008)
			u += 0.27 / wide
		y += 0.27
	for k in 3:
		# The stems that fed it, thick as an arm where they leave the ground.
		var x := lerpf(x0, x1, (k + 0.5) / 3.0)
		_buf(&"street_bark").tube([Vector3(x, -0.05, FACE + deep * 0.9), Vector3(x + _r(-0.1, 0.1), 0.6, FACE + deep * 0.6), Vector3(x + _r(-0.3, 0.3), 1.8, FACE + 0.1)], [0.06, 0.045, 0.03], 6, 0.3, 0.6)


## One plant climbing a wall: a woody stem, a dark mat close in, and lighter
## leaf over it, thick at the foot and thinning as it spreads and climbs.
func _ivy(origin: Vector3, u: Vector3, normal: Vector3, x: float, height: float, width: float, thick: float, keep_out: Array) -> void:
	var leaf := _buf(&"street_leaf")
	var path := PackedVector3Array()
	var radii := PackedFloat32Array()
	var y := -0.05
	var at := x
	var heading := 0.0
	while y < height:
		var f := clampf(y / height, 0.0, 1.0)
		heading = heading * 0.8 + _r(-0.12, 0.12)
		at = clampf(at + heading, x - width, x + width)
		if not keep_out.is_empty():
			at = clampf(at, 0.0, 16.0)
			if y < DOOR.end.y + 0.1:
				at = minf(at, DOOR.position.x) if x < DOOR.position.x + 0.8 else maxf(at, DOOR.end.x)
		path.append(origin + u * at + Vector3(0, y, 0) + normal * 0.035)
		radii.append(lerpf(0.045, 0.012, f))
		var spread := width * (0.45 + 0.75 * sin(clampf(f * 0.85 + 0.12, 0.0, 1.0) * PI))
		for k in roundi(5.0 * width * lerpf(1.25, 0.55, f)) + 1:
			var side := clampf(rng.randfn(0.0, 0.5), -1.2, 1.2)
			var px := at + side * spread
			var py := y + _r(-0.2, 0.2)
			var size := _r(0.42, 0.78) * lerpf(1.15, 0.75, f)
			if not keep_out.is_empty() and (px < 0.08 or px > 15.92):
				continue
			var inner := k % 2 == 0
			if _covers(keep_out, px, py, size * 0.42):
				continue
			if normal == Vector3.BACK and _over_glass(px, py) and rng.randf() < 0.72:
				continue
			var lift := thick * (1.0 - absf(side) * 0.6) * lerpf(1.0, 0.5, f) * (0.05 if inner else _r(0.1, 0.26)) + 0.03
			var p := origin + u * px + Vector3(0, py, 0) + normal * lift
			var up := Vector3(_r(-0.35, 0.35) * u.x, 1.0, _r(-0.35, 0.35) * u.z).normalized() * size + normal * _r(-0.22, 0.1) * size
			var right := up.cross(normal).normalized() * size + normal * _r(-0.25, 0.25) * size
			var open := 0.42 if inner else _r(0.75, 1.0)
			_card(leaf, IVY, p - up * 0.5, up, right, p - normal * 0.5 - Vector3(0, 0.35, 0) - u * side * 0.3, open * 0.8, open, rng.randf() * 0.25, 0.006)
		y += 0.2
	if path.size() > 2:
		_buf(&"street_bark").tube(path, radii, 5, 0.0, 0.7)


func _covers(rects: Array, x: float, y: float, margin: float) -> bool:
	for r: Rect2 in rects:
		if r.grow(margin).has_point(Vector2(x, y)):
			return true
	return false


func _over_glass(x: float, y: float) -> bool:
	for w: Array in WINDOWS:
		if absf(x - float(w[0])) < WIN_W * 0.5 and absf(y - float(w[1])) < float(w[2]) * 0.5:
			return true
	return false


# ---------------------------------------------------------------- the yard

func _yard() -> void:
	var stone := _buf(&"street_stone")
	var rust := _buf(&"street_rust")
	var wood := _buf(&"street_wood")
	# The path: big slabs the roots have cracked and shuffled.
	var lie := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)
	var grid: Array[Vector2] = []
	const COLS := 3
	const ROWS := 9
	for row in ROWS + 1:
		for col in COLS + 1:
			grid.append(Vector2(3.5 + col * 0.68 + _r(-0.15, 0.15), 15.05 + row * 0.86 + _r(-0.16, 0.16)))
	for row in ROWS:
		for col in COLS:
			if col != 1 and rng.randf() < 0.14:
				continue
			var at := row * (COLS + 1) + col
			var quad := [grid[at], grid[at + 1], grid[at + COLS + 2], grid[at + COLS + 1]]
			var pieces := [quad]
			if rng.randf() < 0.45:
				var s0 := (quad[0] as Vector2).lerp(quad[1], _r(0.3, 0.7))
				var s1 := (quad[2] as Vector2).lerp(quad[3], _r(0.3, 0.7))
				pieces = [[quad[0], s0, s1, quad[3]], [s0, quad[1], quad[2], s1]]
			for piece: Array in pieces:
				var mid := Vector2.ZERO
				for p: Vector2 in piece:
					mid += p * 0.25
				var rim := PackedVector2Array()
				for p: Vector2 in piece:
					rim.append((p - mid) * (1.0 - 0.03 / maxf(p.distance_to(mid), 0.1)))
				stone.plate(rim, 0.07, Transform3D(Basis(Vector3.BACK, _r(-0.022, 0.022)) * Basis(Vector3.RIGHT, _r(-0.022, 0.022)) * lie, Vector3(mid.x, -0.034 + _r(-0.006, 0.006), mid.y)))
	# A bench under the window, one slat short.
	for x: float in [1.22, 2.42]:
		stone.block(Vector3(x - 0.05, -0.05, 15.12), Vector3(x + 0.05, 0.4, 15.5))
		stone.box(Transform3D(Basis(Vector3.RIGHT, -0.16), Vector3(x, 0.6, 15.1)), Vector3(0.08, 0.56, 0.07))
	for k in 4:
		if k == 2:
			_plank(wood, Transform3D(Basis(Vector3.UP, 0.12) * Basis(Vector3.BACK, 0.38) * Basis(Vector3.RIGHT, PI * 0.5), Vector3(1.65, 0.22, 15.36)), 0.95, 0.085, 0.032)
			continue
		_plank(wood, Transform3D(Basis(Vector3.BACK, _r(-0.012, 0.012)) * Basis(Vector3.RIGHT, PI * 0.5), Vector3(1.82, 0.42, 15.16 + k * 0.1)), 1.66, 0.088, 0.032)
	for k in 3:
		_plank(wood, Transform3D(Basis(Vector3.BACK, _r(-0.02, 0.02)) * Basis(Vector3.RIGHT, -0.16), Vector3(1.82, 0.54 + k * 0.13, 15.135 - k * 0.02)), 1.66, 0.1, 0.03)
	b._blocker(Vector3(1.0, 0, 15.0), Vector3(2.65, 0.85, 15.55), false)
	_fence(stone, rust)


## Scanned plants, only where you can walk up to them; further off they are cards.
## Massed against the walls, by the car and where you come in.
func _beds() -> void:
	var spots: Dictionary = {}     # [model, variant] -> Array[Transform3D]
	# [where, ferns, nettles, weeds]
	for bed: Array in [[Rect2(-0.4, 14.5, 1.4, 1.2), 3, 3, 1], [Rect2(6.3, 14.6, 2.9, 1.5), 5, 5, 2], [Rect2(8.4, 16.4, 1.7, 2.8), 5, 2, 2], [Rect2(0.2, 18.8, 2.5, 2.2), 5, 2, 2],
			[Rect2(-2.0, 16.0, 4.0, 2.6), 3, 2, 2], [Rect2(6.2, 17.0, 2.4, 4.6), 3, 1, 3], [Rect2(10.4, 18.9, 3.4, 1.6), 3, 2, 1], [Rect2(3.2, 15.2, 2.6, 6.8), 0, 0, 5]]:
		for kind in 3:
			var model: String = ["fern_02", "nettle_plant", "weed_plant_02"][kind]
			var variants: Array = [Building.FERNS, Building.NETTLES, Building.WEEDS][kind]
			var size: Vector2 = [Vector2(0.85, 1.45), Vector2(2.6, 4.0), Vector2(1.0, 2.0)][kind]
			var area: Rect2 = bed[0]
			for k in int(bed[kind + 1]):
				var key := [model, variants[rng.randi() % 2]]
				if not spots.has(key):
					spots[key] = []
				(spots[key] as Array).append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * _r(size.x, size.y)),
					Vector3(area.position.x + rng.randf() * area.size.x, -0.015, area.position.y + rng.randf() * area.size.y)))
	b._zone = &"outside"
	for key: Array in spots:
		var piece := Props.plant_piece(key[0], key[1], 0.35)
		if piece.is_empty():
			continue
		var list: Array = spots[key]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = piece.mesh
		mm.instance_count = list.size()
		for i in list.size():
			mm.set_instance_transform(i, (list[i] as Transform3D) * (piece.xform as Transform3D))
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.material_override = Mats.plant(key[0], Color(0.84, 0.92, 0.72))     # out here they stand in real daylight
		mmi.layers = Building.SUN_LAYERS
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b._put(mmi)


## What was a roof over the ambulance bay: posts, rafters, and sheets that slid
## when the front corner gave way.
func _shelter() -> void:
	var wood := _buf(&"street_wood", &"east")
	var tin := _buf(&"street_rust", &"east")
	var moss := _buf(&"street_moss", &"east")
	var leaf := _buf(&"street_leaf", &"east")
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
	for k in 15:
		var u := float(k) / 14.0
		var p: Vector3 = on.call(u, 1.0)
		var size := _r(0.3, 0.7)
		_card(leaf, IVY_HANGING, p + Vector3(0, 0.08 - size, 0.05), Vector3(0, size, -0.03), Vector3(size, 0, 0), p - Vector3(0, 0, 1), 0.7, 0.9, _r(0.0, 0.3), 0.025)
		var q: Vector3 = on.call(0.0, u)
		size = _r(0.25, 0.6)
		_card(leaf, IVY_HANGING, q + Vector3(-0.05, 0.08 - size, 0), Vector3(0, size, 0), Vector3(0, 0, size), q + Vector3(1, 0, 0), 0.7, 0.9, _r(0.0, 0.3), 0.025)
	for k in 16:
		var p: Vector3 = on.call(rng.randf(), rng.randf() * 0.7)
		_card(leaf, IVY, p + Vector3(0, 0.06, 0.3), Vector3(0, 0.12, -0.7), Vector3(0.7, 0, 0), p - Vector3(0, 1, 0), 0.85, 0.95, rng.randf() * 0.3, 0.005)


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
	for s: Array in [[Vector3(6, 0, 27.0), 44.0, 3.4, 0.5], [Vector3(2, 0, 32.0), 60.0, 5.5, 0.75], [Vector3(10, 0, 39.0), 70.0, 9.0, 0.95],
			[Vector3(-11.0, 0, 10.0), 21.0, 3.6, 0.7], [Vector3(-14.0, 0, 3.0), 28.0, 7.0, 0.95], [Vector3(-8.5, 0, 17.0), 24.0, 3.0, 0.55], [Vector3(-14, 0, 16.0), 40.0, 6.0, 0.85], [Vector3(24.5, 0, 17.0), 24.0, 3.0, 0.5], [Vector3(30.0, 0, 16.0), 40.0, 6.0, 0.85]]:
		var mid: Vector3 = s[0]
		var to := (CENTRE - mid) * Vector3(1, 0, 1)
		var right := (Vector3(0, 0, 1) if mid.z > 14.0 and absf(to.x) > absf(to.z) else Vector3(1, 0, 0)) * float(s[1]) * 0.5
		var from := mist.v.size()
		for k in 4:
			mist.point(mid + right * (1.0 if k & 1 else -1.0) + Vector3(0, -0.1 + float(s[2]) * float(k >> 1), 0), to.normalized(), Vector2(k & 1, 1 - (k >> 1)), Color(1, 1, 1, s[3]) if mid.x < -5.0 else Color(0.84, 0.88, 0.9, s[3]))
		mist.i.append_array([from, from + 1, from + 3, from, from + 3, from + 2])
	# Where the sun gets through: a few long blades, all leaning the same way.
	var shaft := _buf(&"street_shaft", &"air")
	var sun := TO_SUN.normalized()
	for s: Array in [[Vector3(-1.2, 0, 15.6), 1.5, 11.0], [Vector3(-3.4, 0, 14.4), 1.2, 12.0], [Vector3(-5.6, 0, 12.0), 2.2, 14.0], [Vector3(-9.0, 0, 9.5), 2.6, 15.0],
			[Vector3(9.4, 0, 21.0), 1.7, 13.0], [Vector3(14.0, 0, 20.0), 1.4, 12.0], [Vector3(4.6, 0, 25.6), 1.8, 13.0], [Vector3(-1.0, 0, 27.0), 2.0, 14.0]]:
		var foot: Vector3 = s[0]
		for roll: float in [0.0, 1.1]:
			var side := sun.cross(Vector3.UP).normalized().rotated(sun, roll) * float(s[1]) * 0.5
			var from := shaft.v.size()
			for k in 4:
				shaft.point(foot + side * (1.0 if k & 1 else -1.0) + sun * float(s[2]) * float(k >> 1), side.cross(sun).normalized(), Vector2(k & 1, 1 - (k >> 1)))
			shaft.i.append_array([from, from + 1, from + 3, from, from + 3, from + 2])
