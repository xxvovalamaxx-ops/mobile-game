class_name Water
extends Node3D
## Everything wet that moves: puddles and the rings on them, drips and their
## splashes, water running down a wall and falling from the skylight, and the
## footprints of whoever last stepped out of it. The look is in floor.gdshader
## and the water_*.gdshader files; this decides where and when.

const RUN := preload("res://src/shaders/water_run.gdshader")
const FALL := preload("res://src/shaders/water_fall.gdshader")
const SPLASH := preload("res://src/shaders/water_splash.gdshader")
const PRINT := preload("res://src/shaders/water_print.gdshader")

const PUDDLES := 6             # per room; the floor shader has the same limits
const RINGS := 6
const RING_LIFE := 3.2
const PRINTS := 36
const BOOT := 0                # kinds of footprint
const BARE := 1
const PRINT_SIZE := [Vector2(0.115, 0.3), Vector2(0.17, 0.36)]
const DRIES := [0.87, 0.91]        # what is left of the wet on a sole after one step
const WASHED := 0.25               # soles wetter than this print wet, and smell of nothing (tracks.gd)
const PRINT_LIFE := [9.0, 15.0]     # its feet are bigger and hold more
const HUNTER_STRIDE := 0.72
const DEEP := 0.35             # from here on a foot goes in and comes out wet

var b: Building
var prints := 0                # footprints left so far (tests read this)
var tracks: Node3D             # the extra `tracks`: what the floors remember of dry feet as well
var splashes := 0

var _puddles: Dictionary = {}  # room -> PackedVector4Array
var _rings: Dictionary = {}    # room -> PackedVector4Array
var _drips: Array[Dictionary] = []
var _falls: Array[Dictionary] = []
var _splash_pool: Array[MeshInstance3D] = []
var _splash_age := PackedFloat32Array()
var _marks: MultiMesh
var _mark_data: Array[Color] = []
var _mark_left := PackedFloat32Array()    # seconds until dry, 0 = free
var _mark_life := PackedFloat32Array()
var _mark_wet := PackedFloat32Array()
var _next_mark := 0
var _wet_feet := {BOOT: 0.0, BARE: 0.0}
var _foot := {BOOT: 1.0, BARE: 1.0}       # which side comes next
var _hunter_last := Vector3.ZERO
var _hunter_dist := 0.0
var _stirred: Dictionary = {}  # loose thing -> when it may ring the water again
var _rng := RandomNumberGenerator.new()   # its own, so the building's dice stay as they were


func setup(building: Building) -> void:
	b = building
	name = "Water"
	_rng.seed = 41
	for room: StringName in b.floors:
		var mat: ShaderMaterial = b.floors[room]
		var scan := (mat.get_shader_parameter("albedo_tex") as Texture2D).resource_path
		if scan.contains("worn_tile_floor"):
			mat.set_shader_parameter("tiles", Vector3(4.0, 0.0, 0.0))
		elif scan.contains("dirty_tiles"):
			mat.set_shader_parameter("tiles", Vector3(10.0, 0.94, 0.74))
			mat.set_shader_parameter("wall_tone", Vector3(0.42, 0.38, 0.24))
		if room == &"lobby" or room == &"stairs":
			mat.set_shader_parameter("room_top", Building.TOP)
	_build_splashes()
	_build_marks()
	NoiseBus.noise_emitted.connect(_on_noise)
	var zone := b._zone
	# Out of the end of the corridor's pipe, down the bare wall past the kitchen door.
	b._zone = &"corridor"
	run_down(Vector3(13.05, 2.8, 7.893), Vector3.FORWARD, 0.7)
	puddle(&"corridor", Vector2(13.15, 7.6), Vector2(0.75, 0.42))
	# Off the broken rim of the skylight, six metres down.
	b._zone = &"lobby"
	fall_from(Vector3(4.35, Building.TOP, 10.03), &"lobby")
	puddle(&"lobby", Vector2(4.35, 10.15), Vector2(0.8, 0.55))
	b._zone = zone


# ---------------------------------------------------------------- puddles and rings

## Standing water on a room's floor.
func puddle(room: StringName, center: Vector2, radius: Vector2) -> void:
	var mat: ShaderMaterial = b.floors.get(room)
	var list: PackedVector4Array = _puddles.get(room, PackedVector4Array())
	if mat == null or list.size() >= PUDDLES:
		return
	list.append(Vector4(center.x, center.y, radius.x, radius.y))
	_puddles[room] = list
	var padded := list.duplicate()
	padded.resize(PUDDLES)
	mat.set_shader_parameter("puddles", padded)


## How far a point is under water: 0 dry, 1 the middle of a puddle. The same
## bowl the floor shader draws, without the ragged edge.
func depth_at(pos: Vector3) -> float:
	if pos.y > Building.UP - 0.6:
		return 0.0
	var deepest := 0.0
	for p: Vector4 in _puddles.get(b.graph.room_at(pos), PackedVector4Array()):
		var r := Vector2((pos.x - p.x) / p.z, (pos.z - p.y) / p.w).length()
		deepest = maxf(deepest, 1.0 - smoothstep(0.4, 1.3, r))
	return deepest


## Rings spreading from a point on a room's floor.
func ring(pos: Vector3, strength: float, room: StringName = &"") -> void:
	if room == &"":
		room = b.graph.room_at(pos)
	var mat: ShaderMaterial = b.floors.get(room)
	if mat == null:
		return
	var rings: PackedVector4Array = _rings.get(room, PackedVector4Array())
	while rings.size() < RINGS:
		rings.append(Vector4(0.0, 0.0, -1.0, 0.0))
	var slot := 0
	for i in rings.size():
		var at := rings[i]
		if at.z >= 0.0 and at.z < 0.1 and Vector2(at.x - pos.x, at.y - pos.z).length() < 0.3:
			# The same foot, reported twice.
			rings[i].w = maxf(at.w, strength)
			_rings[room] = rings
			return
		if at.z < 0.0:
			slot = i
		elif rings[slot].z >= 0.0 and at.z > rings[slot].z:
			slot = i
	rings[slot] = Vector4(pos.x, pos.z, 0.0, strength)
	_rings[room] = rings
	mat.set_shader_parameter("ripples", rings)


## Something went into the water: rings, and a splash if it went in hard.
func disturb(pos: Vector3, strength: float, room: StringName = &"") -> void:
	ring(pos, strength, room)
	if strength > 0.55:
		splash(Vector3(pos.x, 0.004, pos.z), clampf(strength, 0.6, 1.8))


func live_rings(room: StringName) -> int:
	var n := 0
	for r: Vector4 in _rings.get(room, PackedVector4Array()):
		if r.z >= 0.0:
			n += 1
	return n


func _age_rings(delta: float) -> void:
	for room: StringName in _rings:
		var rings: PackedVector4Array = _rings[room]
		var live := false
		for i in rings.size():
			if rings[i].z >= 0.0:
				rings[i].z += delta
				if rings[i].z > RING_LIFE:
					rings[i].z = -1.0
				live = true
		if live:
			_rings[room] = rings
			(b.floors[room] as ShaderMaterial).set_shader_parameter("ripples", rings)


# ---------------------------------------------------------------- falling water

## Water coming through the ceiling one drop at a time. `catch_height` > 0: a
## bucket stands under it, for as long as nobody kicks the bucket away.
func drip(pos: Vector3, room: StringName, catch_height: float, first: float) -> void:
	var drop := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.008
	sm.height = 0.022
	sm.radial_segments = 6
	sm.rings = 3
	drop.mesh = sm
	drop.material_override = Mats.get_mat(&"water_drop")
	drop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	drop.visible = false
	add_child(drop)
	_drips.append({"pos": pos, "room": room, "catch": catch_height, "drop": drop, "wait": first, "speed": -1.0, "land": 0.012})


func _update_drips(delta: float) -> void:
	for d: Dictionary in _drips:
		var drop: MeshInstance3D = d.drop
		if float(d.speed) < 0.0:
			d.wait = float(d.wait) - delta
			# It swells and sags before it lets go.
			var swell := clampf(1.0 - float(d.wait) / 0.9, 0.0, 1.0)
			drop.visible = swell > 0.0
			drop.scale = Vector3(0.7, 0.5 + 0.8 * swell, 0.7) * maxf(swell, 0.01)
			drop.position = (d.pos as Vector3) - Vector3(0.0, 0.011 * drop.scale.y, 0.0)
			if float(d.wait) <= 0.0:
				d.speed = 0.0
				d.land = float(d.catch) if float(d.catch) > 0.0 and _bucket_under(d.pos) else 0.012
			continue
		d.speed = float(d.speed) + 9.8 * delta
		drop.position.y -= float(d.speed) * delta
		drop.scale = Vector3(0.62, 1.0 + minf(float(d.speed), 4.0) * 0.3, 0.62)      # longer, and it is a white needle
		var land: float = d.land
		if drop.position.y <= land:
			drop.visible = false
			d.speed = -1.0
			d.wait = _rng.randf_range(1.3, 4.2)
			var at := Vector3(drop.position.x, land, drop.position.z)
			var caught := land > 0.02
			Sfx.play_at(&"drip", at, -9.0, Sfx.rpitch(0.8 if caught else 1.0, 0.25), 2.0)
			splash(at, 0.6 if caught else 1.0)
			if not caught:
				ring(at, 1.0, d.room)


func _bucket_under(pos: Vector3) -> bool:
	for l in b.loose:
		if is_instance_valid(l) and l.material == &"wood" and l.global_transform.basis.y.y > 0.8 \
				and Vector2(l.global_position.x - pos.x, l.global_position.z - pos.z).length() < 0.16:
			return true
	return false


## A thread of water that never quite stops, falling from an edge to the floor.
func fall_from(top: Vector3, room: StringName) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(1.0, 1.0)
	# The shader stretches it; tell the engine where it really is.
	quad.custom_aabb = AABB(Vector3(-0.05, -top.y, -0.05), Vector3(0.1, top.y, 0.1))
	var drops: Shader = load("res://src/shaders/water_fall_lit.gdshader") if Extras.on(&"heavens") else FALL
	_strip(quad, drops, {"span": Vector2(0.12, top.y)}, Transform3D(Basis.IDENTITY, top))
	(b.floors[room] as ShaderMaterial).set_shader_parameter("spring", Vector4(top.x, top.z, 0.55, 0.0))
	_falls.append({"at": Vector3(top.x, 0.004, top.z), "wait": 0.5})


## Water running down a wall from `top`; `out` faces the room.
func run_down(top: Vector3, out: Vector3, width: float) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(width, top.y)
	_strip(quad, RUN, {"span": quad.size, "seed": fposmod(top.x * 0.37, 1.0)},
		Transform3D(Basis.looking_at(-out, Vector3.UP), top - Vector3(0.0, top.y * 0.5, 0.0)))


func _strip(mesh: Mesh, shader: Shader, params: Dictionary, xf: Transform3D) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = Mats._shader_mat(shader, params)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.transform = xf
	b._put(mi)


func _update_falls(delta: float) -> void:
	for f: Dictionary in _falls:
		f.wait = float(f.wait) - delta
		if float(f.wait) > 0.0:
			continue
		f.wait = _rng.randf_range(0.16, 0.5)
		if Game.player != null and Game.player.global_position.distance_to(f.at) < 11.0:
			var off := Vector3(_rng.randfn(0.0, 0.012), 0.0, _rng.randfn(0.0, 0.012))
			splash((f.at as Vector3) + off, _rng.randf_range(0.55, 1.05))
			if _rng.randf() < 0.3:
				Sfx.play_at(&"drip", f.at, -19.0, Sfx.rpitch(1.25, 0.3), 2.0)


# ---------------------------------------------------------------- splashes

func _build_splashes() -> void:
	var mesh := _splash_mesh()
	var mat := ShaderMaterial.new()
	mat.shader = SPLASH
	for i in 6:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
		_splash_pool.append(mi)
		_splash_age.append(-1.0)


## A crown of 14 points and nine droplets, about 100 triangles.
func _splash_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim: Array[float] = []
	for i in 14:
		rim.append(_rng.randf() if i % 2 == 0 else _rng.randf() * 0.3)
	for i in 14:
		for c: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
			var k := (i + c.x) % 14
			st.set_color(Color(rim[k], 0.0, 0.0))
			st.set_uv(Vector2(0.0, c.y))
			st.set_uv2(Vector2.from_angle(TAU * k / 14.0))
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3.ZERO)
	var tips := [Vector3.UP, Vector3.DOWN]
	var belt := [Vector3.RIGHT, Vector3.BACK, Vector3.LEFT, Vector3.FORWARD]
	for i in 9:
		var dir := Vector2.from_angle(TAU * (i + _rng.randf() * 0.8) / 9.0)
		var color := Color(0.0, _rng.randf_range(0.08, 0.38), _rng.randf_range(0.4, 0.82))
		var size := _rng.randf_range(0.0022, 0.0045)
		for side in 4:
			for tip: Vector3 in tips:
				for v: Vector3 in [tip, belt[side], belt[(side + 1) % 4]]:
					st.set_color(color)
					st.set_uv(Vector2(1.0, 0.0))
					st.set_uv2(dir)
					st.set_normal(v)
					st.add_vertex(v * size)
	var mesh := st.commit()
	mesh.custom_aabb = AABB(Vector3(-0.4, -0.05, -0.4), Vector3(0.8, 0.6, 0.8))
	return mesh


func splash(pos: Vector3, power: float) -> void:
	splashes += 1
	var slot := 0
	for i in _splash_age.size():
		if _splash_age[i] < 0.0:
			slot = i
			break
		if _splash_age[i] > _splash_age[slot]:
			slot = i
	var mi := _splash_pool[slot]
	mi.position = pos
	mi.rotation.y = _rng.randf() * TAU
	mi.set_instance_shader_parameter(&"power", power)
	mi.set_instance_shader_parameter(&"age", 0.0)
	mi.visible = true
	_splash_age[slot] = 0.0


func _update_splashes(delta: float) -> void:
	for i in _splash_age.size():
		if _splash_age[i] < 0.0:
			continue
		_splash_age[i] += delta
		if _splash_age[i] > 0.62:
			_splash_age[i] = -1.0
			_splash_pool[i].visible = false
		else:
			_splash_pool[i].set_instance_shader_parameter(&"age", _splash_age[i])


# ---------------------------------------------------------------- wet feet

func _build_marks() -> void:
	var quad := QuadMesh.new()
	quad.orientation = PlaneMesh.FACE_Y
	quad.size = Vector2.ONE
	_marks = MultiMesh.new()
	_marks.transform_format = MultiMesh.TRANSFORM_3D
	_marks.use_custom_data = true
	_marks.mesh = quad
	_marks.instance_count = PRINTS
	_marks.visible_instance_count = 0
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = _marks
	mmi.material_override = Mats._shader_mat(PRINT, {})
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.custom_aabb = AABB(Vector3(0, 0, -1), Vector3(16, 6.5, 21))
	add_child(mmi)
	for i in PRINTS:
		_marks.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.001), Vector3(0, -1, 0)))
		_mark_data.append(Color(0, 0, 0, 1))
		_mark_left.append(0.0)
		_mark_life.append(1.0)
		_mark_wet.append(0.0)


## A foot came down. In water it gets wet; out of it, it says so for a while.
func step(pos: Vector3, forward: Vector3, kind: int, speed: float) -> void:
	if tracks != null:
		tracks.step(pos, forward, kind, speed)
	if depth_at(pos) > DEEP:
		_wet_feet[kind] = 1.0
		disturb(pos, clampf(speed / 2.0, 0.5, 1.4))
		return
	var wet: float = _wet_feet[kind]
	if wet < WASHED:
		return
	_wet_feet[kind] = wet * float(DRIES[kind])
	var level := Building.UP if pos.y > Building.UP - 0.6 else 0.0
	var flat := Vector3(forward.x, 0.0, forward.z)
	if absf(pos.y - level) > 0.15 or flat.length() < 0.01:
		return      # on the stairs, or standing still
	flat = flat.normalized()
	var side: float = _foot[kind]
	_foot[kind] = -side
	var right := flat.cross(Vector3.UP)
	var toe_out := flat.rotated(Vector3.UP, -side * 0.12)
	var size: Vector2 = PRINT_SIZE[kind]
	var i := _next_mark
	_next_mark = (i + 1) % PRINTS
	var across := toe_out.cross(Vector3.UP)
	_marks.set_instance_transform(i, Transform3D(Basis(across * size.x, Vector3.UP, -toe_out * size.y),
		Vector3(pos.x, level + 0.0045 + i * 0.00004, pos.z) + right * side * size.x * 0.8))
	_mark_data[i] = Color(wet, float(kind), _rng.randf(), side)
	_marks.set_instance_custom_data(i, _mark_data[i])
	_mark_wet[i] = wet
	_mark_life[i] = PRINT_LIFE[kind] * (0.45 + 0.55 * wet)
	_mark_left[i] = _mark_life[i]
	_marks.visible_instance_count = PRINTS
	prints += 1


func live_prints() -> int:
	var n := 0
	for left in _mark_left:
		if left > 0.0:
			n += 1
	return n


func _dry_marks(delta: float) -> void:
	if _marks.visible_instance_count == 0:
		return
	var any := false
	for i in PRINTS:
		if _mark_left[i] <= 0.0:
			continue
		any = true
		_mark_left[i] = maxf(0.0, _mark_left[i] - delta)
		# Clear for most of its life, then gone quickly.
		_mark_data[i].r = _mark_wet[i] * smoothstep(0.0, 0.7, _mark_left[i] / _mark_life[i])
		_marks.set_instance_custom_data(i, _mark_data[i])
	if not any:
		_marks.visible_instance_count = 0


## The player's steps are announced; so is anything thrown that lands.
func _on_noise(ev: Dictionary) -> void:
	var who: Object = ev.source
	var pos: Vector3 = ev.pos
	if ev.kind == &"step" and who is Player:
		var body := who as Player
		step(body.global_position, body.velocity, BOOT, Vector2(body.velocity.x, body.velocity.z).length())
	elif who is Thrown and pos.y < 0.35 and depth_at(pos) > 0.2:
		disturb(pos, 1.5)


func _follow_hunter() -> void:
	var it := Game.hunter
	if it == null or not is_instance_valid(it):
		return
	var moved := it.global_position - _hunter_last
	_hunter_last = it.global_position
	moved.y = 0.0
	if moved.length() > 1.0:
		_hunter_dist = 0.0      # it was put somewhere, it did not walk
		return
	_hunter_dist += moved.length()
	if _hunter_dist >= HUNTER_STRIDE:
		_hunter_dist = 0.0
		step(it.global_position, moved, BARE, moved.length() * Engine.physics_ticks_per_second)


## Kicked tins, shoved chairs, a bucket going over: they ring the water too.
func _stir() -> void:
	var now := Game.now()
	for l in b.loose:
		if not is_instance_valid(l) or l.sleeping or l.global_position.y > l.size.length() * 0.5 + 0.08:
			continue
		var speed := l.linear_velocity.length()
		if speed < 0.3 or now < float(_stirred.get(l, 0.0)) or depth_at(l.global_position) < 0.2:
			continue
		_stirred[l] = now + 0.22
		disturb(l.global_position, clampf(speed * (0.35 if l.small else 0.5), 0.3, 1.5))


func tick(delta: float) -> void:
	_update_drips(delta)
	_update_falls(delta)
	_update_splashes(delta)
	_age_rings(delta)
	_follow_hunter()
	_stir()
	_dry_marks(delta)


# ---------------------------------------------------------------- what it mirrors

## The captures cannot hold the torch or anything that walks, so the water is
## told where they are.
func _process(_delta: float) -> void:
	var p := Game.player
	if p == null or not is_instance_valid(p):
		return
	var torch := p.get("_light") as SpotLight3D
	var at := Vector4.ZERO
	var to := Vector4(0.0, 0.0, -1.0, 0.77)
	if torch != null and torch.is_visible_in_tree():
		var from := torch.global_position
		var dir := -torch.global_basis.z.normalized()
		at = Vector4(from.x, from.y, from.z, torch.light_energy)
		to = Vector4(dir.x, dir.y, dir.z, cos(deg_to_rad(torch.spot_angle)))
	var yard: ShaderMaterial = HeroFront._mats.get("ground")
	if yard != null and p.global_position.z > 12.0:
		yard.set_shader_parameter("torch_at", at)
		yard.set_shader_parameter("torch_to", to)
	var it := Game.hunter
	var its_room := b.graph.room_at(it.global_position + Vector3.UP * 0.5) if it != null and is_instance_valid(it) else &""
	for room: StringName in _puddles:
		var mat: ShaderMaterial = b.floors[room]
		mat.set_shader_parameter("torch_at", at)
		mat.set_shader_parameter("torch_to", to)
		mat.set_shader_parameter("draught", b.gust)
		mat.set_shader_parameter("walker", Vector4(it.global_position.x, it.global_position.z, 1.95, 1.0) if room == its_room else Vector4.ZERO)
