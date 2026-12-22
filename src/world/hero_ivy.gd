class_name HeroIvy
extends Resource
## The corridor's ivy. tools/models/corridor_ivy.py grows it and writes the
## leaves into this resource and the stems into ivy.glb beside it.
##
## Every 2 m of corridor is one MultiMesh of leaves: folded blades with stalks
## close by, two triangles each further off, and the same two triangles as the
## only thing that casts a shadow.

const DATA := "res://assets/models/own/corridor/ivy.tres"
const LEAF := "res://assets/models/own/corridor/ivy_leaf.png"
const MAP := "res://assets/models/own/corridor/ivy_map.png"
const SHADER := preload("res://src/shaders/hero_ivy.gdshader")
const STEM := preload("res://src/shaders/hero_ivy_stem.gdshader")
const GROUP := &"hero_ivy"

const NEAR := 4.0            ## Folded leaves up to here (camera to the middle of the chunk), flat ones beyond.
const SHADOWS := 9.0         ## Leaves cast the torch's shadows up to here.
const FAR_SHARE := 0.8       ## Of the leaves drawn far off: the last ones are buried under the others.
const SWAY := 0.03
const FLOATS := 20           ## Per leaf: transform 12, colour 4, custom 4.

## Corners of the near mesh, numbered as in `shapes`: 0-3 up the midrib, 4-9 the
## right half (9 is inside it), 10-15 the left half, 16-19 the far kite.
const RIGHT := [0, 4, 5, 6, 7, 8, 2, 1, 0]
const LEFT := [0, 10, 11, 12, 13, 14, 2, 1, 0]

@export var leaves := PackedByteArray()        ## Half floats, FLOATS per leaf.
@export var shapes := PackedByteArray()        ## Floats: 8 kinds x 20 corners x (position, u, normal, v).
@export var chunks := PackedInt32Array()       ## First leaf and number of leaves, per chunk.
@export var middles := PackedFloat32Array()    ## Middle of each chunk; its leaves are placed from there.


static func build(b: Building) -> void:
	# Leaves move, so the baked light must not know them.
	if b.for_baking:
		return
	var plant := load(DATA) as HeroIvy
	if plant == null:
		push_warning("Missing the corridor's ivy: run tools/models/corridor_ivy.py")
		return
	var blade := ShaderMaterial.new()
	blade.shader = SHADER
	blade.set_shader_parameter(&"leaf_tex", load(LEAF))
	blade.set_shader_parameter(&"map_tex", load(MAP))
	var table := PackedVector4Array()
	var raw := plant.shapes.to_float32_array()
	for i in raw.size() / 4:
		table.append(Vector4(raw[i * 4], raw[i * 4 + 1], raw[i * 4 + 2], raw[i * 4 + 3]))
	blade.set_shader_parameter(&"shapes", table)
	var stem := ShaderMaterial.new()
	stem.shader = STEM
	stem.set_shader_parameter(&"bark_tex", Mats.tex("bark_brown_02", "diff"))
	for m: ShaderMaterial in [blade, stem]:
		m.set_shader_parameter(&"sway", SWAY)
		Mats._plants.append([m, SWAY])      # a draught moves it: Mats.set_wind

	var near := _near_mesh(table)
	var far := _far_mesh(table)
	for c in plant.chunks.size() / 2:
		var first := plant.chunks[c * 2]
		var count := plant.chunks[c * 2 + 1]
		# The image class turns half floats into floats all at once.
		var halves := Image.create_from_data(FLOATS / 4, count, false, Image.FORMAT_RGBAH, plant.leaves.slice(first * FLOATS * 2, (first + count) * FLOATS * 2))
		halves.convert(Image.FORMAT_RGBAF)
		var floats := halves.get_data().to_float32_array()
		var some := ceili(count * FAR_SHARE)
		var close := _swarm(near, floats, count)
		var away := _swarm(far, floats.slice(0, some * FLOATS), some)
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		_show(b, close, blade, at, 0.0, NEAR, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
		_show(b, away, blade, at, NEAR, 0.0, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
		_show(b, away, blade, at, 0.0, SHADOWS, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	for mi in Hero.place(b, "corridor", "ivy", {"stem": stem}):
		mi.layers = Building.PLANT_LAYER
		mi.extra_cull_margin = 0.2
		mi.add_to_group(GROUP)


static func _show(b: Building, mm: MultiMesh, mat: Material, at: Vector3, from: float, to: float, shadow: GeometryInstance3D.ShadowCastingSetting) -> void:
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.position = at
	mmi.layers = Building.PLANT_LAYER
	mmi.cast_shadow = shadow
	mmi.visibility_range_begin = from
	mmi.visibility_range_end = to
	mmi.custom_aabb = AABB(Vector3(-1.2, -1.7, -1.75), Vector3(2.4, 3.6, 3.5))
	mmi.add_to_group(GROUP)
	b._put(mmi)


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
static func _near_mesh(table: PackedVector4Array) -> ArrayMesh:
	var index := PackedInt32Array()
	for i in RIGHT.size() - 1:
		index.append_array([9, RIGHT[i + 1], RIGHT[i]])
		index.append_array([15, LEFT[i], LEFT[i + 1]])
	index.append_array([8, 2, 3, 14, 3, 2])
	var ids := PackedVector2Array()
	for i in 16:
		ids.append(Vector2(i, 0))
	for t: float in [0.0, 0.5, 1.0]:
		ids.append_array([Vector2(t, -1), Vector2(t, 1)])
	for k: int in [16, 18]:
		index.append_array([k, k + 1, k + 3, k, k + 3, k + 2])
	return _numbered(table, ids, index)


static func _far_mesh(table: PackedVector4Array) -> ArrayMesh:
	var ids := PackedVector2Array([Vector2(16, 0), Vector2(17, 0), Vector2(18, 0), Vector2(19, 0)])
	return _numbered(table, ids, PackedInt32Array([0, 2, 1, 0, 3, 2]))


## A mesh whose corners carry their number; the shader looks up the rest.
static func _numbered(table: PackedVector4Array, ids: PackedVector2Array, index: PackedInt32Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	for id in ids:
		var p := table[int(id.x) * 2] if id.y == 0.0 else Vector4(0, -id.x * 0.5, 0, 0)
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
