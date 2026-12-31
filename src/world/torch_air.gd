class_name TorchAir
extends Node
## Extra `travels`: the torch's light goes on after it has hit something, as light does. Rays find what the beam and its wide
## skirt really fall on; each spot gives back its own colour to every cell of the building's air that it can see, and what
## the walls make of that goes on from cell to cell, round corners and through doors as far as they stand open
## (src/shaders/compute/torch_air.glsl). Every surface reads the result (torch_light_at in baked.gdshaderinc).
## Against two million traced photons it keeps 92 % of the light and is half a stop off where it is bright.
## It takes the place of the lamp that used to sit where the beam landed (Player._bounce).

const RINGS := [[0.0, 0.18, 1], [0.18, 0.55, 6], [0.55, 1.0, 11]]     # of the beam: from, to, rays
const SKIRT := [[0.0, 0.5, 5], [0.5, 1.0, 7]]
const MOST := 32
const STRAIGHT := 0.7           # tools/bake/README.md: the value that comes nearest to traced light
const STEPS := 3                # further bounces in a frame: thirty make a room, a sixth of a second
const FADE := 45                # frames until nothing is left once the torch is off

static var now: TorchAir        # the one that is at work, or null

var cells: TorchCells
var _rd: RenderingDevice
var _shader: RID
var _pipe: RID
var _sets: Array[RID] = []
var _air: RID
var _spots: RID
var _whole: RID
var _lit: RID
var _keep: Array[RID] = []
var _tex := Texture3DRD.new()
var _cookie: Image
var _turn := 0.0
var _left := 0
var _lamps: Array[SpotLight3D] = []
var _doors: Dictionary = {}     # Draggable -> how far it stood open when it was last looked at
var _ready_ := false


static func start(main: Node, player: Player, building: Building) -> TorchAir:
	if RenderingServer.get_rendering_device() == null or building.baked == null or not ResourceLoader.exists(TorchCells.PATH):
		return null
	var c := load(TorchCells.PATH) as TorchCells
	if c.layout != building.shell_layout():
		push_warning("The torch's cells belong to a different building layout; see tools/bake/torch_cells.py.")
		return null
	var t := TorchAir.new()
	t.name = "TorchAir"
	t.cells = c
	t._lamps = [player._light, player._spill]
	for d: Draggable in building.doors.values() + [building.entry_door]:
		if d != null:
			t._doors[d] = INF
	t._cookie = (player._light.light_projector as Texture2D).get_image()
	if t._cookie.is_compressed():
		t._cookie.decompress()
	t._cookie.resize(32, 32, Image.INTERPOLATE_LANCZOS)
	now = t
	main.add_child(t)
	RenderingServer.call_on_render_thread(t._build)
	return t


## How much brighter than before the torch is shown. Of a room lit by one torch a camera (and an eye) keeps the room, not the
## spot: in photographs of such rooms the middle of the picture is thirty times as bright as ours was, and the spot burns out.
## By daylight the day decides, and the torch is what it was.
static func exposure() -> float:
	if now == null:
		return 1.0
	if Heavens.on:
		return lerpf(1.0, 3.5, smoothstep(0.25, 1.0, Eye.open / RealLight.LAMP_EYE))
	return Night.pick(1.6, 3.5)


func _exit_tree() -> void:
	if now == self:
		now = null
	RenderingServer.global_shader_parameter_set(&"torch_air_on", 0.0)


func _process(_delta: float) -> void:
	if not _ready_:
		return
	if _tex.texture_rd_rid != _whole:
		_tex.texture_rd_rid = _whole
		RenderingServer.global_shader_parameter_set(&"torch_air", _tex)
	var spots := PackedFloat32Array()
	if _lamps[0].visible:
		spots = lit_spots()
		_left = FADE
	elif _left > 0:
		_left -= 1
	RenderingServer.global_shader_parameter_set(&"torch_air_on", 1.0 if _left > 0 else 0.0)
	if _left > 0:
		RenderingServer.call_on_render_thread(_go.bind(spots, _look_at_doors()))


## Where the light of both lamps lands, three times four numbers each (see `Lit` in torch_air.glsl).
func lit_spots() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var space := _lamps[0].get_world_3d().direct_space_state
	_turn = fmod(_turn + 0.618034, 1.0)
	for l in 2:
		var lamp := _lamps[l]
		var from := lamp.global_position
		var to := lamp.global_basis.orthonormalized()
		var angle := deg_to_rad(lamp.spot_angle)
		var energy := lamp.light_energy
		if energy <= 0.0:
			continue
		var color := lamp.light_color.srgb_to_linear()
		for ring: Array in (RINGS if l == 0 else SKIRT):
			var a0 := angle * float(ring[0])
			var a1 := angle * float(ring[1])
			var wide := TAU * (cos(a0) - cos(a1)) / float(ring[2])          # solid angle of one ray
			var off := acos((cos(a0) + cos(a1)) * 0.5) if ring[0] > 0.0 else 0.0
			for i in int(ring[2]):
				var turn := TAU * (float(i) + _turn) / float(ring[2])
				var way := (to.x * cos(turn) + to.y * sin(turn)) * sin(off) - to.z * cos(off)
				var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way * lamp.spot_range, 1))
				if hit.is_empty():
					continue
				var at: Vector3 = hit.position
				var n: Vector3 = hit.normal
				var far := maxf(from.distance_to(at), 0.05)
				var slant := maxf(-way.dot(n), 0.0)
				if slant < 0.01:
					continue
				var power := energy * _falls_off(lamp, far, off) * wide * far * far / PI
				if l == 0:
					var r := tan(off) / tan(angle) * 0.5
					power *= _cookie.get_pixel(clampi(int((0.5 + r * cos(turn)) * 32.0), 0, 31), clampi(int((0.5 - r * sin(turn)) * 32.0), 0, 31)).srgb_to_linear().r
				var tint := tint_at(at, n)
				out.append_array([at.x, at.y, at.z, wide * far * far / maxf(slant, 0.15) / PI, n.x, n.y, n.z, 0.0,
						tint.r * color.r * power, tint.g * color.g * power, tint.b * color.b * power, 0.0])
	return out


## The engine's own rule for a spot lamp (scene_forward_lights_inc.glsl), so that what goes on is what is seen.
static func _falls_off(lamp: SpotLight3D, far: float, off: float) -> float:
	var near := pow(far / lamp.spot_range, 4.0)
	near = pow(maxf(1.0 - near, 0.0), 2.0) * pow(maxf(far, 0.0001), -lamp.spot_attenuation)
	var edge := cos(deg_to_rad(lamp.spot_angle))
	var rim := maxf((1.0 - maxf(cos(off), edge)) / (1.0 - edge), 0.0001)
	return near * (1.0 - pow(rim, lamp.spot_angle_attenuation))


## The colour, in linear light, of the surface at a point that looks along `n`.
func tint_at(at: Vector3, n: Vector3) -> Color:
	var c := Vector3i(((at + n * cells.size * 0.4 - cells.origin) / cells.size).floor()).clamp(Vector3i.ZERO, cells.cells - Vector3i.ONE)
	var k := n.abs().max_axis_index()
	var way := k * 2 + (1 if n[k] > 0.0 else 0)       # going into the surface
	var i := (c.x + cells.cells.x * (c.y + cells.cells.y * (c.z + cells.cells.z * way))) * 3
	return Color8(cells.tints[i], cells.tints[i + 1], cells.tints[i + 2])


## Which cells a door fills now. Returns the whole air anew if any door has moved, else nothing.
func _look_at_doors() -> PackedByteArray:
	var moved := false
	for d: Draggable in _doors:
		if is_instance_valid(d) and absf(d.value - float(_doors[d])) > 0.02:
			_doors[d] = d.value
			moved = true
	if not moved:
		return PackedByteArray()
	var out := cells.air.duplicate()
	for d: Draggable in _doors:
		if is_instance_valid(d):
			close_off(out, d)
	return out


func close_off(out: PackedByteArray, d: Draggable) -> void:
	for n in d.get_children():
		var shape := n as CollisionShape3D
		if shape == null or not shape.shape is BoxShape3D:
			continue
		var box := (shape.shape as BoxShape3D).size
		var thin := box.min_axis_index()
		if box[thin] > 0.15 or box[(thin + 1) % 3] < 0.4 or box[(thin + 2) % 3] < 0.4:
			continue
		var xf := shape.global_transform
		var looks := xf.basis[thin].normalized().abs()
		var u := (thin + 1) % 3
		var v := (thin + 2) % 3
		var nu := ceili(box[u] / 0.11)
		var nv := ceili(box[v] / 0.11)
		for i in nu:
			for j in nv:
				var p := Vector3.ZERO
				p[u] = ((float(i) + 0.5) / nu - 0.5) * box[u]
				p[v] = ((float(j) + 0.5) / nv - 0.5) * box[v]
				var c := Vector3i(((xf * p - cells.origin) / cells.size).floor())
				if c.x < 0 or c.y < 0 or c.z < 0 or c.x >= cells.cells.x or c.y >= cells.cells.y or c.z >= cells.cells.z:
					continue
				var at := (c.x + cells.cells.x * (c.y + cells.cells.y * c.z)) * 4
				for k in 3:
					out[at + k] = mini(out[at + k], int(255.0 * (1.0 - looks[k])))


# ---- on the render thread

func _build() -> void:
	_rd = RenderingServer.get_rendering_device()
	var n := cells.cells
	var near := _hold(_rd.sampler_create(RDSamplerState.new()))
	_air = _solid(n, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, cells.air)
	var rgba := PackedByteArray()
	var count := cells.tints.size() / 3
	rgba.resize(count * 4)
	for i in count:
		rgba[i * 4] = cells.tints[i * 3]
		rgba[i * 4 + 1] = cells.tints[i * 3 + 1]
		rgba[i * 4 + 2] = cells.tints[i * 3 + 2]
	var tints := _solid(Vector3i(n.x, n.y, n.z * 6), RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, rgba)
	var tall := Vector3i(n.x, n.y, n.z * 6)
	_spots = _solid(tall, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT)
	var a := _solid(tall, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT)
	var b := _solid(tall, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT)
	_whole = _solid(tall, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT)
	var zero := PackedByteArray()
	zero.resize(16 + MOST * 48)
	_lit = _hold(_rd.storage_buffer_create(zero.size(), zero))
	_shader = _hold(_rd.shader_create_from_spirv((load("res://src/shaders/compute/torch_air.glsl") as RDShaderFile).get_spirv()))
	_pipe = _rd.compute_pipeline_create(_shader)
	for pair: Array in [[a, b], [b, a]]:
		_sets.append(_rd.uniform_set_create([_tex_at(0, near, _air), _tex_at(1, near, tints), _image(2, _spots), _image(3, pair[0]), _image(4, pair[1]),
				_image(5, _whole), _buffer(6, _lit)], _shader, 0))
	_ready_ = _sets[0].is_valid() and _sets[1].is_valid()


func _go(spots: PackedFloat32Array, air: PackedByteArray) -> void:
	if not _ready_:
		return
	if not air.is_empty():
		_rd.texture_update(_air, 0, air)
	var head := PackedInt32Array([spots.size() / 12, 0, 0, 0]).to_byte_array()
	head.append_array(spots.to_byte_array())
	_rd.buffer_update(_lit, 0, head.size(), head)
	var most := 0.0
	for i in spots.size() / 12:
		most = maxf(most, spots[i * 12 + 8])
	var list := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(list, _pipe)
	_job(list, 0, 0, Vector4(0.5, most * 0.0004, STRAIGHT, 0.0))
	var turn := 0
	for i in STEPS + STEPS % 2:            # an even number: the last one written is again the first
		_job(list, turn, 1, Vector4(0.0, 0.0, STRAIGHT, 0.0))
		turn = 1 - turn
	_job(list, 0, 2, Vector4.ZERO)
	_rd.compute_list_end()


func _job(list: int, set_: int, job: int, how: Vector4) -> void:
	var n := cells.cells
	var push := PackedInt32Array([n.x, n.y, n.z, job]).to_byte_array()
	push.append_array(PackedFloat32Array([cells.origin.x, cells.origin.y, cells.origin.z, cells.size, how.x, how.y, how.z, how.w]).to_byte_array())
	_rd.compute_list_bind_uniform_set(list, _sets[set_], 0)
	_rd.compute_list_set_push_constant(list, push, push.size())
	_rd.compute_list_dispatch(list, ceili(n.x / 5.0), ceili(n.y / 13.0), ceili(n.z / 2.0))
	_rd.compute_list_add_barrier(list)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _rd != null:
		_tex.texture_rd_rid = RID()
		for i in range(_keep.size() - 1, -1, -1):
			_rd.free_rid(_keep[i])


func _hold(r: RID) -> RID:
	_keep.append(r)
	return r


func _solid(wide: Vector3i, format: RenderingDevice.DataFormat, data := PackedByteArray()) -> RID:
	var f := RDTextureFormat.new()
	f.width = wide.x
	f.height = wide.y
	f.depth = wide.z
	f.texture_type = RenderingDevice.TEXTURE_TYPE_3D
	f.format = format
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	if data.is_empty():
		f.usage_bits |= RenderingDevice.TEXTURE_USAGE_STORAGE_BIT
	var made := _hold(_rd.texture_create(f, RDTextureView.new(), [] if data.is_empty() else [data]))
	if data.is_empty():
		_rd.texture_clear(made, Color(0, 0, 0, 0), 0, 1, 0, 1)
	return made


func _tex_at(binding: int, sampler: RID, tex: RID) -> RDUniform:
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


func _buffer(binding: int, buffer: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding = binding
	u.add_id(buffer)
	return u
