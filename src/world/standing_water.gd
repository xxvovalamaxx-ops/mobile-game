class_name StandingWater
extends Node3D
## The extra "water": rain that has stood for years where the ground is low. One flat sheet for each place, over the floor
## that is there; nothing below it changes. Where it lies, how deep, what floats in it: tools/water/hollows.py, worked out
## from the floors themselves. What it mirrors: src/shaders/standing_water.gdshader.
##
## Beside the look it does three things. Feet in it ring and splash, and that splash is heard. The torch, turned on it,
## is thrown back up at the walls. And when the one upstairs walks through it, you hear that.

const DIR := "res://assets/textures/standing_water/"
const WATER := preload("res://src/shaders/standing_water.gdshader")
const RINGS := 6
const SPLASH_FROM := 2.5          # millimetres: less is a wet sole
const REACH := 7.0                # metres the thrown-back light carries
## ripple.png stays uncompressed: a compressed picture in front of a lamp lets nothing through on the Mobile renderer.

## What stands near each place and what it is open to. [foot x, z, thick, birch?, x and z at 3 m, thick there, height]
const STEMS := {
	"lobby": [[5.262, 11.004, 0.074, 1.0, 5.470, 11.062, 0.058, 6.2], [5.165, 10.930, 0.016, 0.0, 5.050, 10.960, 0.012, 4.2]],
	"yard": [[2.155, 16.982, 0.150, 1.0, 2.300, 17.005, 0.118, 10.0], [-1.3, 18.6, 0.135, 1.0, -1.33, 18.66, 0.105, 10.0], [-2.7, 15.3, 0.26, 0.0, -2.69, 15.35, 0.21, 10.0], [7.4, 25.2, 0.15, 1.0, 7.5, 25.2, 0.12, 10.0]],
}
const OPEN_TO := {"lobby": [Vector4(3.03, 10.03, 5.97, 12.47)], "corridor": [Vector4(7.0, 5.5, 8.75, 7.05)]}
const SPRINGS := {"lobby": Vector4(4.35, 10.03, 0.55, 0.0)}

## One place with water in it.
class Pool:
	var name := &""
	var rect := Rect2()
	var level := 0.0
	var sheet: MeshInstance3D
	var mat: ShaderMaterial
	var hollow: Image
	var rings := PackedVector4Array()
	var ringing := false
	var lo := Vector3.ZERO
	var hi := Vector3.ZERO

	## Millimetres of water at a spot; below 0 it is dry.
	func depth(x: float, z: float) -> float:
		if not rect.has_point(Vector2(x, z)):
			return -8.0
		var u := (x - rect.position.x) / rect.size.x * hollow.get_width()
		var v := (z - rect.position.y) / rect.size.y * hollow.get_height()
		return (hollow.get_pixel(clampi(int(u), 0, hollow.get_width() - 1), clampi(int(v), 0, hollow.get_height() - 1)).r - 0.25) * 32.0

var b: Building
var pools: Array[Pool] = []
var heard := 0                     # splashes that went out as noise (tests read this)
var thrown: SpotLight3D            # the torch's light, come back from the water

var _strength := 0.0
var _aim := Vector3.UP
var _wide := 12.0
var _look := 0.0
var _stride := 0.0
var _it_was := Vector3.ZERO
var _slapped := -10.0


## The one place it is plugged in: Building.assemble().
static func build(building: Building) -> StandingWater:
	var it := StandingWater.new()
	it.name = "StandingWater"
	it.b = building
	building.add_child(it)
	it._lay()
	return it


func _lay() -> void:
	b._wet()
	var said: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "hollows.json"))
	var mirrors: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "mirrors.json"))
	for place: String in said:
		_place(place, said[place], mirrors[place])
	thrown = SpotLight3D.new()
	thrown.shadow_enabled = false
	thrown.light_specular = 0.0
	thrown.light_projector = load(DIR + "ripple.png")
	thrown.spot_angle_attenuation = 0.8
	thrown.visible = false
	add_child(thrown)
	NoiseBus.noise_emitted.connect(_on_noise)


func _place(place: String, said: Dictionary, mirror: Dictionary) -> void:
	var p := Pool.new()
	p.name = StringName(place)
	p.rect = Rect2(said.rect[0], said.rect[1], said.rect[2], said.rect[3])
	p.level = said.level
	var hollow := load(DIR + place + "_hollow.png") as Texture2D
	p.hollow = hollow.get_image()
	if p.hollow.is_compressed():
		p.hollow.decompress()
	p.rings.resize(RINGS)
	p.rings.fill(Vector4(0.0, 0.0, -1.0, 0.0))
	p.lo = _v3(mirror.lo)
	p.hi = _v3(mirror.hi)
	var sides := PackedVector4Array()
	for s: Array in mirror.sides:
		sides.append(Vector4(s[0], s[1], s[2], s[3]))
	sides.resize(5)
	var stems := PackedVector4Array()
	var leans := PackedVector4Array()
	for t: Array in STEMS.get(place, []):
		stems.append(Vector4(t[0], t[1], t[2], t[3]))
		leans.append(Vector4(t[4], t[5], t[6], t[7]))
	stems.resize(4)
	leans.resize(4)
	var holes := PackedVector4Array(OPEN_TO.get(place, []))
	holes.resize(2)
	p.mat = Mats._shader_mat(WATER, {"hollow_tex": hollow, "mirror_tex": load(DIR + place + "_mirror.png"), "bark_tex": load("res://assets/textures/street/birch_diff.jpg"),
		"rect": Vector4(p.rect.position.x, p.rect.position.y, p.rect.size.x, p.rect.size.y), "lo": p.lo, "hi": p.hi, "sides": sides, "stems": stems, "leans": leans,
		"open_to": holes, "ripples": p.rings, "spring": SPRINGS.get(place, Vector4.ZERO), "night_glass": not Night.is_day()})
	if mirror.has("wall"):
		p.mat.set_shader_parameter(&"yard", true)
		p.mat.set_shader_parameter(&"wall", Vector4(mirror.wall[0], mirror.wall[1], mirror.wall[2], mirror.wall[3]))
		p.mat.set_shader_parameter(&"plane", mirror.plane)
	var out_there := place == "yard"
	b._zone = &"outside" if out_there else p.name
	p.sheet = MeshInstance3D.new()
	p.sheet.name = "Water_" + place
	p.sheet.mesh = _sheet(said.cells, p.level)
	p.sheet.material_override = p.mat
	p.sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if out_there:
		p.sheet.layers = Building.SUN_LAYERS
	b._put(p.sheet)
	_leaves(said.leaves, p, out_there)
	for w: Array in said.walk:
		b._surface(w[0], w[1], w[2], w[3], &"water")
	pools.append(p)


static func _v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## Only where it is wet: strips of the floor, two triangles each.
static func _sheet(cells: Array, level: float) -> ArrayMesh:
	var at := PackedVector3Array()
	var up := PackedVector3Array()
	var index := PackedInt32Array()
	for c: Array in cells:
		var n := at.size()
		for k: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			at.append(Vector3(float(c[0]) + float(c[2]) * k.x, level, float(c[1]) + float(c[3]) * k.y))
			up.append(Vector3.UP)
		index.append_array([n, n + 1, n + 2, n, n + 2, n + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = up
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## What the wind blew in: afloat until it reached a shore, and soaked flat there.
func _leaves(spots: Array, p: Pool, out_there: bool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 311 + spots.size()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	mm.instance_count = spots.size()
	for i in spots.size():
		var s: Array = spots[i]
		var size: float = 0.062 * float(s[3])
		var tilt := Vector3(rng.randfn(0.0, 0.05), 1.0, rng.randfn(0.0, 0.05)).normalized()
		var frame := HeroFloor._turned(tilt, s[2])
		mm.set_instance_transform(i, Transform3D(frame.scaled_local(Vector3.ONE * size), Vector3(s[0], p.level + rng.randf_range(0.003, 0.007), s[1])))
		var tone := 0.42 + 0.5 * pow(rng.randf(), 1.6)
		mm.set_instance_color(i, Color(tone, tone * 0.96, tone * rng.randf_range(0.78, 0.98), 1.0))
		mm.set_instance_custom_data(i, Color(rng.randi() % 8 / 8.0 + 0.01, rng.randf_range(-0.25, 0.35), rng.randf_range(0.0, 0.12), 0.98))
	var mat := Mats._shader_mat(HeroFloor.LITTER, {"albedo_tex": load(HeroFloor.TEX % "leaves_diff"), "normal_tex": load(HeroFloor.TEX % "leaves_nor"), "pools": false, "bright": 1.6 if out_there else 1.0})
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "Afloat_" + String(p.name)
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if out_there:
		mmi.layers = Building.SUN_LAYERS
	b._put(mmi)


# ---------------------------------------------------------------- where it is

## Millimetres of water at a point on the ground floor; below 0: dry.
func depth_at(pos: Vector3) -> float:
	if pos.y > 1.5:
		return -8.0
	var most := -8.0
	for p in pools:
		if p.rect.has_point(Vector2(pos.x, pos.z)):
			most = maxf(most, p.depth(pos.x, pos.z))
	return most


func pool_at(pos: Vector3) -> Pool:
	for p in pools:
		if pos.y < 1.5 and p.rect.has_point(Vector2(pos.x, pos.z)) and p.depth(pos.x, pos.z) > 0.0:
			return p
	return null


# ---------------------------------------------------------------- what goes into it

func ring(p: Pool, pos: Vector3, strength: float) -> void:
	var slot := 0
	for i in RINGS:
		var at := p.rings[i]
		if at.z >= 0.0 and at.z < 0.1 and Vector2(at.x - pos.x, at.y - pos.z).length() < 0.3:
			return
		if at.z < 0.0:
			slot = i
		elif p.rings[slot].z >= 0.0 and at.z > p.rings[slot].z:
			slot = i
	p.rings[slot] = Vector4(pos.x, pos.z, 0.0, strength)
	p.ringing = true


## A foot in it. The step itself has been heard already (NoiseBus "step"); this is the water, which gives way with a slap
## when you walk and hardly at all when you creep.
func _on_noise(ev: Dictionary) -> void:
	var pos: Vector3 = ev.pos
	if ev.kind == &"step" and ev.source is Player:
		var body := ev.source as Player
		var mm := depth_at(body.global_position)
		var p := pool_at(body.global_position)
		if p == null or mm < SPLASH_FROM:
			return
		var speed := Vector2(body.velocity.x, body.velocity.z).length()
		ring(p, body.global_position, clampf(speed / 2.0, 0.4, 1.4))
		if speed < 1.4:
			return
		b.water.splash(Vector3(body.global_position.x, p.level + 0.004, body.global_position.z), clampf(speed * 0.4, 0.6, 1.6))
		if Game.now() - _slapped < 0.8:
			return      # one slap for a few quick steps
		_slapped = Game.now()
		heard += 1
		NoiseBus.emit_noise(pos, float(ev.loudness) + clampf(mm * 0.5, 1.0, 6.0), &"splash", ev.source, true)
	elif ev.source is Thrown and pos.y < 0.35:
		var p := pool_at(pos)
		if p != null:
			ring(p, pos, 1.5)


## It walks barefoot through the same water, and does not care who hears.
func _follow_hunter() -> void:
	var it := Game.hunter
	if it == null or not is_instance_valid(it):
		return
	var way := it.global_position - _it_was
	_it_was = it.global_position
	way.y = 0.0
	if way.length() > 1.0:
		_stride = 0.0
		return
	_stride += way.length()
	if _stride < Water.HUNTER_STRIDE:
		return
	_stride = 0.0
	var p := pool_at(it.global_position)
	if p != null and p.depth(it.global_position.x, it.global_position.z) > SPLASH_FROM:
		ring(p, it.global_position, 1.0)
		b.water.splash(Vector3(it.global_position.x, p.level + 0.004, it.global_position.z), 0.9)
		Sfx.play_at(&"step_water", it.global_position + Vector3.UP * 0.1, -10.0, Sfx.rpitch(0.85, 0.1), 3.0)


func _physics_process(delta: float) -> void:
	_follow_hunter()
	for p in pools:
		if not p.ringing:
			continue
		p.ringing = false
		for i in RINGS:
			if p.rings[i].z >= 0.0:
				p.rings[i].z += delta
				if p.rings[i].z > Water.RING_LIFE:
					p.rings[i].z = -1.0
				else:
					p.ringing = true
		p.mat.set_shader_parameter(&"ripples", p.rings)


# ---------------------------------------------------------------- the torch in it

static func _tone(c: Color) -> Vector3:
	var l := c.srgb_to_linear()
	return Vector3(l.r, l.g, l.b)


func _process(delta: float) -> void:
	var who := Game.player
	if who == null or not is_instance_valid(who):
		return
	var torch := who.get("_light") as SpotLight3D
	var at := Vector4.ZERO
	var to := Vector4(0.0, 0.0, -1.0, 0.77)
	var lit := torch != null and torch.is_visible_in_tree()
	var spill := who.get("_spill") as SpotLight3D
	var glow := who.get("_bounce") as OmniLight3D
	if lit:
		var from := torch.global_position
		var dir := -torch.global_basis.z.normalized()
		at = Vector4(from.x, from.y, from.z, torch.light_energy)
		to = Vector4(dir.x, dir.y, dir.z, cos(deg_to_rad(torch.spot_angle)))
	var it := Game.hunter
	var its_room := b.graph.room_at(it.global_position + Vector3.UP * 0.5) if it != null and is_instance_valid(it) else &""
	var air := who.get_world_3d().environment
	var haze := Vector4.ZERO
	if air != null and air.fog_enabled:
		var c := _tone(air.fog_light_color) * air.fog_light_energy
		haze = Vector4(c.x, c.y, c.z, air.fog_density)
	for p in pools:
		if not p.sheet.is_visible_in_tree():
			continue
		p.mat.set_shader_parameter(&"haze", haze)
		p.mat.set_shader_parameter(&"torch_at", at)
		p.mat.set_shader_parameter(&"torch_to", to)
		p.mat.set_shader_parameter(&"draught", b.gust)
		if lit:
			p.mat.set_shader_parameter(&"torch_tone", _tone(torch.light_color))
			p.mat.set_shader_parameter(&"torch_spill", spill.light_energy)
			p.mat.set_shader_parameter(&"glow_at", Vector4(glow.global_position.x, glow.global_position.y, glow.global_position.z, glow.light_energy if glow.visible else 0.0))
			p.mat.set_shader_parameter(&"glow_tone", _tone(glow.light_color))
		p.mat.set_shader_parameter(&"walker", Vector4(it.global_position.x, it.global_position.z, 1.95, 1.0) if p.name == its_room else Vector4.ZERO)
	_throw_back(delta, torch if lit else null)


## The part of the beam that falls on water goes on, mirrored: a second lamp as far under the floor as the torch is over
## it, with what the water sends back of it (a few hundredths looking down, a third at a flat angle) and only as wide as
## the water it hits.
func _throw_back(delta: float, torch: SpotLight3D) -> void:
	_look -= delta
	if _look <= 0.0:
		_look = 0.07
		_strength = 0.0
		if torch != null:
			_find_water(torch)
	var want := _strength
	if thrown.visible or want > 0.002:
		var now := Time.get_ticks_msec() * 0.001
		var restless := 1.0 + 0.10 * sin(now * 5.3) * sin(now * 1.7 + 0.6) + 0.05 * sin(now * 11.0)
		thrown.light_energy = lerpf(thrown.light_energy, want * restless, clampf(delta * 14.0, 0.0, 1.0))
		thrown.visible = thrown.light_energy > 0.01
	if torch != null and want > 0.0:
		var from := torch.global_position
		thrown.global_position = Vector3(from.x, -from.y + 2.0 * _aim.y, from.z)
		var dir := Vector3(_aim.x - from.x, from.y - _aim.y, _aim.z - from.z).normalized()
		thrown.basis = Basis.looking_at(dir, Vector3.RIGHT if absf(dir.y) > 0.95 else Vector3.UP)
		thrown.light_color = torch.light_color * Color(1.0, 0.97, 0.90)
		thrown.spot_angle = lerpf(thrown.spot_angle, _wide, clampf(delta * 8.0, 0.0, 1.0))
		thrown.spot_attenuation = torch.spot_attenuation
		thrown.spot_range = from.distance_to(_aim) + REACH


const RAYS := [[0.0, 1], [0.22, 6], [0.45, 9], [0.70, 12], [0.92, 14]]

func _find_water(torch: SpotLight3D) -> void:
	var from := torch.global_position
	var ahead := -torch.global_basis.z.normalized()
	var side := torch.global_basis.x.normalized()
	var over := torch.global_basis.y.normalized()
	var edge := cos(deg_to_rad(torch.spot_angle))
	var all := 0.0
	var got := 0.0
	var middle := Vector3.ZERO
	var hits: Array[Vector3] = []
	for circle: Array in RAYS:
		var away: float = deg_to_rad(torch.spot_angle) * float(circle[0])
		for k in int(circle[1]):
			var turn := TAU * (k + 0.5 * float(circle[0])) / float(circle[1])
			var dir := ahead * cos(away) + (side * cos(turn) + over * sin(turn)) * sin(away)
			var cone := clampf((cos(away) - edge) / (1.0 - edge), 0.0, 1.0)
			var share := (cone * cone + 0.02) * maxf(float(circle[0]), 0.1)
			all += share
			if dir.y > -0.02:
				continue
			var spot := from + dir * (from.y / -dir.y)
			if spot.distance_to(from) > 9.0:
				continue
			var p := pool_at(spot)
			if p == null or not p.sheet.is_visible_in_tree():
				continue
			var g := 1.0 + dir.y
			var back := (0.035 + 0.95 * pow(g, 3.4)) * smoothstep(0.0, 2.0, p.depth(spot.x, spot.z))
			spot.y = p.level
			got += share * back
			middle += spot * share * back
			hits.append(spot)
	if got <= 0.0 or all <= 0.0:
		return
	_aim = middle / got
	# As bright as the beam in its middle, and as wide as the patch it comes from: the share it covers is in the width.
	var far := (_aim - from).normalized()
	var widest := 0.05
	for h in hits:
		widest = maxf(widest, (h - from).normalized().angle_to(far))
	_wide = clampf(rad_to_deg(widest) * 1.15, 5.0, 38.0)
	var covered := (1.0 - cos(deg_to_rad(_wide))) / (1.0 - edge)
	# Two and a half times what the sum says: beside the lamp's own spill the true amount is there, but nobody would see it.
	_strength = torch.light_energy * minf(2.5 * got / all / maxf(covered, 0.02), 0.35)
