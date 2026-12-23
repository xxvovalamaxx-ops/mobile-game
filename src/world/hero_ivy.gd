class_name HeroIvy
extends Resource
## The corridor's ivy. tools/models/corridor_ivy.py grows it and writes the
## leaves into this resource and the stems into ivy.glb beside it.
##
## Every 2 m of corridor is a MultiMesh of leaves: curled blades at arm's length,
## folded ones close by (both split between the two walls), two triangles each
## further off, and the same two triangles as the only thing that casts a shadow.

const DATA := "res://assets/models/own/corridor/ivy.tres"
const LEAF := "res://assets/models/own/corridor/ivy_leaf.png"
const MAP := "res://assets/models/own/corridor/ivy_map.png"
const SHADER := preload("res://src/shaders/hero_ivy.gdshader")
const STEM := preload("res://src/shaders/hero_ivy_stem.gdshader")
const GROUP := &"hero_ivy"

## Distances run from the camera to the middle of a chunk (its half of the corridor, close by).
const CLOSE := 1.15          ## Curled leaves up to here,
const NEAR := 3.0            ## folded ones up to here, two triangles beyond.
const STEMS := 2.0           ## Knotted stems are drawn up to here.
## Leaves are sorted by how much you see of them, so the buried ones get the cheap mesh.
const CLOSE_SHARE := 0.25    ## Up close: curled up to here in the order,
const NEAR_SHARE := 0.65     ## folded up to here, two triangles for the rest;
const FAR_SHARE := 0.7       ## Far off the last ones are left out,
const SHADOW_SHARE := 0.38   ## and a good third throw the shadow of all. (Shadows ignore visibility ranges.)
## The light edition: curled leaves only with your face to the wall, one more step between folded and flat,
## and from OFF on fewer than half, two chunks to a draw.
const LIGHT_CLOSE := 0.8
const MIDDLE := 1.9
const MIDDLE_SHARE := 0.19
const LAST_SHARE := 0.07
const OFF := 7.5
const OFF_SHARE := 0.42
const LIGHT_SHADOW := 0.28
const FEW := 150             ## Fewer leaves than this on one side are not worth more than one draw.
const SWAY := 0.03
const FLOATS := 20           ## Per leaf: transform 12, colour 4, custom 4.

## Corners of the near mesh, numbered as in `shapes`: 0-3 up the midrib, 4-9 the
## right half (9 is inside it), 10-15 the left half, 16-19 the far kite, 20 the
## middle of the finest blade, then its two rings of SPOKES.
const RIGHT := [0, 4, 5, 6, 7, 8, 2, 1, 0]
const LEFT := [0, 10, 11, 12, 13, 14, 2, 1, 0]
const SPOKES := 24

@export var leaves := PackedByteArray()        ## Half floats, FLOATS per leaf.
@export var shapes := PackedByteArray()        ## Floats: 8 kinds x 69 corners x (position, u, normal, v).
@export var chunks := PackedInt32Array()       ## Per chunk: first leaf and how many, on the north side, then the south.
@export var middles := PackedFloat32Array()    ## Middle of each chunk; its leaves are placed from there.


static func build(b: Building) -> void:
	# Leaves move, so the baked light must not know them.
	if b.for_baking:
		return
	var plant := load(DATA) as HeroIvy
	if plant == null:
		push_warning("Missing the corridor's ivy: run tools/models/corridor_ivy.py")
		return
	var table := plant.table()
	var blade := _blade(table)
	var stem := ShaderMaterial.new()
	stem.shader = STEM
	stem.set_shader_parameter(&"bark_tex", Mats.tex("bark_brown_02", "diff"))
	stem.set_shader_parameter(&"bark_normal", Mats.tex("bark_brown_02", "nor_gl"))
	for m: ShaderMaterial in [blade, stem]:
		m.set_shader_parameter(&"sway", SWAY)
		Mats._plants.append([m, SWAY])      # a draught moves it: Mats.set_wind

	var close := _close_mesh(table)
	var near := _near_mesh(table)
	var far := _far_mesh(table)
	var shade := PackedFloat32Array()
	var fewest := PackedFloat32Array()
	var singles: Array[MultiMeshInstance3D] = []
	var light := Edition.light()
	for c in plant.chunks.size() / 4:
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		var most := PackedFloat32Array()
		for side in 2:
			var first := plant.chunks[c * 4 + side * 2]
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count == 0:
				continue
			var floats := _creeping(plant.unpack(first, count), at)
			most.append_array(_part(floats, 0.0, FAR_SHARE))
			var sparse := _part(floats, 0.0, OFF_SHARE)
			for i in sparse.size() / FLOATS:
				sparse[i * FLOATS + 3] += (c % 2) * 2.0      # two chunks are one, that far off
			fewest.append_array(sparse)
			var some := _part(floats, 0.0, LIGHT_SHADOW if light else SHADOW_SHARE)
			for i in some.size() / FLOATS:
				some[i * FLOATS + 3] += (c % 2) * 2.0      # two chunks share one shadow
			shade.append_array(some)
			var room := AABB(Vector3(-1.2, -1.7, -1.75 + side * 1.65), Vector3(2.4, 3.6, 1.85))
			if count < FEW:
				_show(b, near, floats, blade, at, room, 0.0, NEAR)
				continue
			var close_to := LIGHT_CLOSE if light else CLOSE
			_show(b, close, _part(floats, 0.0, CLOSE_SHARE), blade, at, room, 0.0, close_to)
			_show(b, near, _part(floats, CLOSE_SHARE, NEAR_SHARE), blade, at, room, 0.0, close_to)
			if not light:
				_show(b, near, _part(floats, 0.0, NEAR_SHARE), blade, at, room, CLOSE, NEAR)
				_show(b, far, _part(floats, NEAR_SHARE, 1.0), blade, at, room, 0.0, NEAR)
				continue
			_show(b, far, _part(floats, NEAR_SHARE, 1.0), blade, at, room, 0.0, close_to)
			_show(b, near, _part(floats, 0.0, MIDDLE_SHARE), blade, at, room, LIGHT_CLOSE, MIDDLE)
			_show(b, far, _part(floats, MIDDLE_SHARE, 1.0), blade, at, room, LIGHT_CLOSE, MIDDLE)
			_show(b, near, _part(floats, 0.0, LAST_SHARE), blade, at, room, MIDDLE, NEAR)
			_show(b, far, _part(floats, LAST_SHARE, 1.0), blade, at, room, MIDDLE, NEAR)
		singles.append(_show(b, far, most, blade, at, AABB(Vector3(-1.2, -1.7, -1.75), Vector3(2.4, 3.6, 3.5)), NEAR, 0.0))
		if c % 2 == 1 and light:
			var pair := _show(b, far, fewest, blade, at - Vector3(2, 0, 0), AABB(Vector3(-1.2, -1.7, -1.75), Vector3(4.4, 3.6, 3.5)), OFF, 0.0)
			for one in singles:
				if one != null and pair != null:
					one.visibility_parent = one.get_path_to(pair)      # drawn exactly while the pair is not
			singles.clear()
			fewest.clear()
		if c % 2 == 1:
			var dark := _show(b, far, shade, blade, at - Vector3(2, 0, 0), AABB(Vector3(-1.2, -1.7, -1.75), Vector3(4.4, 3.6, 3.5)), 0.0, 0.0)
			if dark != null:
				dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			shade.clear()
	# Stems: knots and hair roots within reach, plain ones beyond, and a third set for shadows.
	for mi in Hero.place(b, "corridor", "ivy", {"stem": stem}):
		var bits := String(mi.name).split("_")      # stems_near_3
		mi.layers = Building.PLANT_LAYER
		mi.add_to_group(GROUP)
		if bits[1] == "shade":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			lighter(mi)
			continue
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# The same box for both, so one goes exactly where the other comes.
		mi.custom_aabb = AABB(Vector3(int(bits[2]) * 2.0 - 0.2, 0.0, 4.6), Vector3(2.4, 3.4, 3.4))
		if bits[1] == "near":
			lighter(mi)
			mi.visibility_range_end = STEMS
		else:
			mi.visibility_range_begin = STEMS


## You stand inside the box of a stretch of stems, so the engine never takes a simpler version of
## them. The first one has half the triangles and strays by a millimetre or two (tools/stray).
static func lighter(mi: MeshInstance3D) -> void:
	if not Edition.light():
		return
	var out := ArrayMesh.new()
	for s in mi.mesh.get_surface_count():
		var arrays := mi.mesh.surface_get_arrays(s)
		var levels: Array = RenderingServer.mesh_get_surface(mi.mesh.get_rid(), s).get("lods", [])
		if not levels.is_empty():
			arrays[Mesh.ARRAY_INDEX] = ShadeBody.unpack(levels[0].index_data, (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.surface_set_material(s, mi.mesh.surface_get_material(s))
	mi.mesh = out


## The image class turns half floats into floats all at once.
func unpack(first: int, count: int) -> PackedFloat32Array:
	var halves := Image.create_from_data(FLOATS / 4, count, false, Image.FORMAT_RGBAH, leaves.slice(first * FLOATS * 2, (first + count) * FLOATS * 2))
	halves.convert(Image.FORMAT_RGBAF)
	return halves.get_data().to_float32_array()


func table() -> PackedVector4Array:
	var out := PackedVector4Array()
	var raw := shapes.to_float32_array()
	for i in raw.size() / 4:
		out.append(Vector4(raw[i * 4], raw[i * 4 + 1], raw[i * 4 + 2], raw[i * 4 + 3]))
	return out


static func _blade(corners: PackedVector4Array) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter(&"leaf_tex", load(LEAF))
	m.set_shader_parameter(&"map_tex", load(MAP))
	var rows := Image.create_from_data(corners.size() / 8, 8, false, Image.FORMAT_RGBAF, corners.to_byte_array())
	m.set_shader_parameter(&"shapes", ImageTexture.create_from_image(rows))
	return m


## What runs out over the tiles is starved and trodden: its leaves are 5 cm, not hand-sized.
static func _creeping(floats: PackedFloat32Array, at: Vector3) -> PackedFloat32Array:
	for i in range(0, floats.size(), FLOATS):
		var z := floats[i + 11] + at.z
		if floats[i + 7] + at.y < 0.16 and z > 4.98 and z < 7.62:
			for k in 12:
				if k % 4 != 3:
					floats[i + k] *= 0.45
	return floats


## The records from one share of the way down the list to another.
static func _part(floats: PackedFloat32Array, from: float, to: float) -> PackedFloat32Array:
	var count := floats.size() / FLOATS
	return floats.slice(roundi(count * from) * FLOATS, roundi(count * to) * FLOATS)


static func _show(b: Building, mesh: ArrayMesh, floats: PackedFloat32Array, mat: Material, at: Vector3, room: AABB, from: float, to: float) -> MultiMeshInstance3D:
	if floats.is_empty():
		return null
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = _swarm(mesh, floats, floats.size() / FLOATS)
	mmi.material_override = mat
	mmi.position = at
	mmi.layers = Building.PLANT_LAYER
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.visibility_range_begin = from
	mmi.visibility_range_end = to
	mmi.custom_aabb = room
	mmi.add_to_group(GROUP)
	b._put(mmi)
	return mmi


static func _swarm(mesh: ArrayMesh, floats: PackedFloat32Array, count: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	mm.buffer = floats
	return mm


## The blade in 18 triangles, folded at the midrib and creased along the side
## lobes, and the stalk in 4.
static func _near_mesh(corners: PackedVector4Array) -> ArrayMesh:
	var index := PackedInt32Array()
	for i in RIGHT.size() - 1:
		index.append_array([9, RIGHT[i + 1], RIGHT[i]])
		index.append_array([15, LEFT[i], LEFT[i + 1]])
	index.append_array([8, 2, 3, 14, 3, 2])
	var ids := PackedVector2Array()
	for i in 16:
		ids.append(Vector2(i, 0))
	_stalk(ids, index, 2)
	return _numbered(corners, ids, index)


## The blade as it is seen with your nose to it: 48 triangles that follow the curl.
static func _close_mesh(corners: PackedVector4Array) -> ArrayMesh:
	var index := PackedInt32Array()
	var ids := PackedVector2Array()
	for i in 1 + SPOKES * 2:
		ids.append(Vector2(20 + i, 0))
	# Every spoke on the edge, every other one half way in.
	for i in range(0, SPOKES, 2):
		var a := 1 + i
		var b := 1 + (i + 2) % SPOKES
		var edge := a + SPOKES
		index.append_array([0, b, a, a, edge + 1, edge, a, b, edge + 1, b, b + SPOKES, edge + 1])
	_stalk(ids, index, 4)
	return _numbered(corners, ids, index)


## The stalk is a ribbon; the shader bends it to the stem.
static func _stalk(ids: PackedVector2Array, index: PackedInt32Array, pieces: int) -> void:
	for i in pieces + 1:
		var k := ids.size()
		ids.append_array([Vector2(float(i) / pieces, -1), Vector2(float(i) / pieces, 1)])
		if i < pieces:
			index.append_array([k, k + 1, k + 3, k, k + 3, k + 2])


static func _far_mesh(corners: PackedVector4Array) -> ArrayMesh:
	var ids := PackedVector2Array([Vector2(16, 0), Vector2(17, 0), Vector2(18, 0), Vector2(19, 0)])
	return _numbered(corners, ids, PackedInt32Array([0, 2, 1, 0, 3, 2]))


## A mesh whose corners carry their number; the shader looks up the rest.
static func _numbered(corners: PackedVector4Array, ids: PackedVector2Array, index: PackedInt32Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	for id in ids:
		var p := corners[int(id.x) * 2] if id.y == 0.0 else Vector4(0, -id.x * 0.5, 0, 0)
		verts.append(Vector3(p.x, p.y, p.z))
		normals.append(Vector3.BACK)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = ids
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.resource_name = "ivy_leaf"
	return mesh
