class_name HeavensLight
extends Resource
## What every part of the sky, and a sun in every place it can stand, does to the light in the building (tools/bake/heavens.py).
## Light adds up: `mix` weighs these by what the real sky does at this moment and leaves one lightmap and one light grid, in the same
## two shader globals the ordinary bake uses, so no surface needs to know.

const PATH := "res://assets/baked/heavens_light.res"
const SKY := 6                  # side0..4 and the ground stand first
const MOST := 32

@export var layout := 0
@export var size := 0                             ## Lightmap, texels across.
@export var cells := Vector3i.ONE
@export var origin := Vector4.ZERO                ## w = size of a cell
@export var ways := PackedVector3Array()          ## Where each traced sun stands.
@export var walls := PackedByteArray()
@export var spots := PackedByteArray()
@export var air := PackedByteArray()
@export var seen := PackedFloat32Array()

var ready := false
var _rd: RenderingDevice
var _air_shader: RID
var _walls_shader: RID
var _air_pipe: RID
var _walls_pipe: RID
var _air_set: RID
var _walls_set: RID
var _now: RID
var _air_out: RID
var _walls_out: RID
var _keep: Array[RID] = []
var _air_tex := Texture3DRD.new()
var _walls_tex := Texture2DRD.new()


static func load_for(shell_layout: int) -> HeavensLight:
	if not ResourceLoader.exists(PATH):
		return null
	var b := load(PATH) as HeavensLight
	if b == null or b.layout != shell_layout:
		push_warning("The light of the real sky was traced for a different building layout; see tools/bake/heavens.py.")
		return null
	return b


## On the render thread. `old` is the ordinary bake: it still knows what comes in through the front door.
func build(old_walls: RID, old_air: RID) -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		return
	var near := RDSamplerState.new()
	var soft := RDSamplerState.new()
	soft.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	soft.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	var s_near := _hold(_rd.sampler_create(near))
	var s_soft := _hold(_rd.sampler_create(soft))
	var tall := cells.y * cells.z * 6
	var air_in := _layers(cells.x, tall, SKY + ways.size(), RenderingDevice.DATA_FORMAT_E5B9G9R9_UFLOAT_PACK32, air)
	var walls_in := _layers(size, size, SKY, RenderingDevice.DATA_FORMAT_E5B9G9R9_UFLOAT_PACK32, walls)
	var spots_in := _layers(size, size, 1, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT, spots, RenderingDevice.TEXTURE_TYPE_2D)
	_air_out = _out(Vector3i(cells.x, cells.y, cells.z * 6))
	var bounce := _out(Vector3i(cells.x, cells.y, cells.z * 6))
	_walls_out = _out(Vector3i(size, size, 0))
	var zero := PackedByteArray()
	zero.resize(16 + MOST * 16)
	_now = _hold(_rd.storage_buffer_create(zero.size(), zero))
	_air_shader = _hold(_rd.shader_create_from_spirv((load("res://src/shaders/compute/heavens_air.glsl") as RDShaderFile).get_spirv()))
	_walls_shader = _hold(_rd.shader_create_from_spirv((load("res://src/shaders/compute/heavens_walls.glsl") as RDShaderFile).get_spirv()))
	_air_pipe = _rd.compute_pipeline_create(_air_shader)
	_walls_pipe = _rd.compute_pipeline_create(_walls_shader)
	_air_set = _rd.uniform_set_create([_tex(0, s_near, air_in), _tex(1, s_near, RenderingServer.texture_get_rd_texture(old_air)),
			_image(2, _air_out), _image(3, bounce), _buffer(4)], _air_shader, 0)
	_walls_set = _rd.uniform_set_create([_tex(0, s_near, walls_in), _tex(1, s_near, spots_in), _tex(2, s_soft, bounce),
			_tex(3, s_soft, RenderingServer.texture_get_rd_texture(old_walls)), _image(4, _walls_out), _buffer(5)], _walls_shader, 0)
	ready = _air_set.is_valid() and _walls_set.is_valid()
	# They live on the graphics card now.
	walls = PackedByteArray()
	spots = PackedByteArray()
	air = PackedByteArray()


func publish() -> void:
	_air_tex.texture_rd_rid = _air_out
	_walls_tex.texture_rd_rid = _walls_out
	RenderingServer.global_shader_parameter_set(&"air_light", _air_tex)
	RenderingServer.global_shader_parameter_set(&"shell_light", _walls_tex)


## On the render thread. `parts` is what `weigh` returned.
func mix(parts: PackedFloat32Array, count: int) -> void:
	if not ready:
		return
	var head := PackedInt32Array([count, SKY, 0, 0]).to_byte_array()
	head.append_array(parts.to_byte_array())
	_rd.buffer_update(_now, 0, head.size(), head)
	var grid := PackedInt32Array([cells.x, cells.y, cells.z, 0]).to_byte_array()
	var list := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(list, _air_pipe)
	_rd.compute_list_bind_uniform_set(list, _air_set, 0)
	_rd.compute_list_set_push_constant(list, grid, grid.size())
	_rd.compute_list_dispatch(list, ceili(cells.x / 5.0), ceili(cells.y / 13.0), cells.z)
	_rd.compute_list_add_barrier(list)
	grid.append_array(PackedFloat32Array([origin.x, origin.y, origin.z, origin.w]).to_byte_array())
	_rd.compute_list_bind_compute_pipeline(list, _walls_pipe)
	_rd.compute_list_bind_uniform_set(list, _walls_set, 0)
	_rd.compute_list_set_push_constant(list, grid, grid.size())
	_rd.compute_list_dispatch(list, ceili(size / 8.0), ceili(size / 8.0), 1)
	_rd.compute_list_end()


## The parts of the sky that matter now, each with its brightness: [r, g, b, which] over and over, sky first.
## A sun between traced places is shared out among those round it, smoothly, so nothing ever jumps.
func weigh(sides: PackedVector3Array, ground: Vector3, bodies: Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for i in 5:
		out.append_array([sides[i].x, sides[i].y, sides[i].z, float(i)])
	out.append_array([ground.x, ground.y, ground.z, 5.0])
	for body: Array in bodies:
		var at: Vector3 = body[0]
		var beam: Vector3 = body[1]
		if beam.x + beam.y + beam.z <= 0.0:
			continue
		var found: Array[Vector2] = []
		var sum := 0.0
		for i in ways.size():
			var c := at.dot(ways[i])
			if c > REACH:
				var w := pow((c - REACH) / (1.0 - REACH), 3.0)
				found.append(Vector2(i, w))
				sum += w
		for f in found:
			if out.size() < MOST * 4:
				var share := f.y / sum
				out.append_array([beam.x * share, beam.y * share, beam.z * share, SKY + f.x])
	return out

const REACH := 0.88             # cosine of how far a traced sun still counts: 28 degrees


## How bright the air is round a point, for the eye. Same unit as Heavens.
func seen_at(p: Vector3, parts: PackedFloat32Array) -> float:
	var blocks := Vector3i(ceili(cells.x / 4.0), ceili(cells.y / 4.0), ceili(cells.z / 4.0))
	var c := Vector3i(((p - Vector3(origin.x, origin.y, origin.z)) / (origin.w * 4.0)).floor()).clamp(Vector3i.ZERO, blocks - Vector3i.ONE)
	var at := c.x + blocks.x * (c.y + blocks.y * c.z)
	var whole := blocks.x * blocks.y * blocks.z
	var out := 0.0
	for i in parts.size() / 4:
		out += seen[int(parts[i * 4 + 3]) * whole + at] * (parts[i * 4] * 0.2126 + parts[i * 4 + 1] * 0.7152 + parts[i * 4 + 2] * 0.0722)
	return out


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _rd != null:
		_air_tex.texture_rd_rid = RID()
		_walls_tex.texture_rd_rid = RID()
		for i in range(_keep.size() - 1, -1, -1):
			_rd.free_rid(_keep[i])


func _hold(r: RID) -> RID:
	_keep.append(r)
	return r


func _layers(w: int, h: int, count: int, format: RenderingDevice.DataFormat, data: PackedByteArray, type := RenderingDevice.TEXTURE_TYPE_2D_ARRAY) -> RID:
	var f := RDTextureFormat.new()
	f.width = w
	f.height = h
	f.array_layers = count
	f.texture_type = type
	f.format = format
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT
	var one := data.size() / count
	var parts: Array[PackedByteArray] = []
	for i in count:
		parts.append(data.slice(i * one, (i + 1) * one))
	return _hold(_rd.texture_create(f, RDTextureView.new(), parts))


func _out(wide: Vector3i) -> RID:
	var f := RDTextureFormat.new()
	f.width = wide.x
	f.height = wide.y
	f.depth = maxi(wide.z, 1)
	f.texture_type = RenderingDevice.TEXTURE_TYPE_3D if wide.z > 0 else RenderingDevice.TEXTURE_TYPE_2D
	f.format = RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	return _hold(_rd.texture_create(f, RDTextureView.new()))


func _tex(binding: int, sampler: RID, tex: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	u.binding = binding
	u.add_id(sampler)
	u.add_id(tex)
	return u


func _image(binding: int, tex: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
	u.binding = binding
	u.add_id(tex)
	return u


func _buffer(binding: int) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding = binding
	u.add_id(_now)
	return u
