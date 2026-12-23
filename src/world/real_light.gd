class_name RealLight
extends Node3D
## Runs the extra "heavens": the clock, the one lamp that is sun or moon, the light they and the sky give in every room, the eye
## that gets used to it, and what the shaders are told (docs/swarm/HEAVENS.md has the table). Made by main.gd, only when the extra is on.

const CASTS := 1 << 15          # render layer of whatever throws a shadow in sun or moon
const LAMP_EYE := 60.0          # how far the eye is open in a room with nothing but the torch: there the torch looks as it was tuned
const LAMP_GIVES := 0.0055      # how bright that torch makes the room round you, in Heavens units
const EVERY := 0.25             # s between two sums of the light: the sun moves a fiftieth of a degree in that time

var beam := DirectionalLight3D.new()
var light: HeavensLight         # null: no trace for this building, or no graphics card (tests)
var seen := 1.0                 # how bright it is where the player stands
var here := 1.0                 # the same without the torch

var _main: Node3D
var _building: Building
var _env: Environment
var _sky: ShaderMaterial
var _plain: ProceduralSkyMaterial
var _parts := PackedFloat32Array()
var _power := 1.0               # what the picture of the light was divided by, to keep it in the range of half floats
var _since := 0.0
var _look: ImageTexture
var _look_power := 1.0
var _fresh := true
var _beam_mat := Mats.get_mat(&"beam") as ShaderMaterial
var _beam_strength: float = _beam_mat.get_shader_parameter(&"strength")


func _init(main: Node3D) -> void:
	name = "RealLight"
	_main = main
	_building = main.building
	_env = main._env


func _ready() -> void:
	beam.light_cull_mask = 0xFFFFF
	beam.shadow_caster_mask = CASTS
	beam.shadow_enabled = true
	beam.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	beam.directional_shadow_max_distance = 34.0
	beam.directional_shadow_split_1 = 0.28
	beam.directional_shadow_blend_splits = true
	beam.shadow_bias = 0.03
	beam.shadow_normal_bias = 0.8
	beam.shadow_blur = 0.9
	beam.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(beam)
	_main._sun.queue_free()
	_main._fill.queue_free()
	_walls_that_shade()
	for n in _main.find_children("*", "GeometryInstance3D", true, false):
		_let_it_shade(n)
	get_tree().node_added.connect(_let_it_shade)
	_main._lens_material.set_shader_parameter(&"rods", 0.0)
	if _building.baked != null and RenderingServer.get_rendering_device() != null:
		light = HeavensLight.load_for(_building.shell_layout())
	if light != null:
		var walls := _building.baked.atlas.get_rid()
		var air := _building.baked.air.get_rid()
		RenderingServer.call_on_render_thread(light.build.bind(walls, air))
		RenderingServer.call_on_render_thread(light.publish)
	RenderingServer.global_shader_parameter_set(&"real_sky", 1.0)
	_make_sky()
	_sum()
	_look_round(0.0)
	Eye.settle(seen)
	_tell()


func _exit_tree() -> void:
	Heavens.on = false
	RenderingServer.global_shader_parameter_set(&"real_sky", 0.0)


func _process(delta: float) -> void:
	if Game.playing() or _fresh:
		Heavens.tick(delta)
	_since += delta
	if _since > EVERY or _fresh:
		_since = 0.0
		_sum()
	_look_round(delta)
	Eye.adapt(seen, delta)
	_tell()
	_fresh = false


## Jump to an hour, for pictures and tests: the light and the eye are at once what they would be after a while there.
func set_hour(hour: float) -> void:
	Heavens.hour = hour
	Heavens.work_out()
	_sum()
	settle()


## The eye as it is after a few minutes in this very spot.
func settle() -> void:
	_look_round(0.0)
	Eye.settle(seen)
	_tell()


# ------------------------------------------------------------ what is lit by what

## Add up the light of this moment.
func _sum() -> void:
	var most := 1e-9
	for s in Heavens.sides:
		most = maxf(most, maxf(s.x, maxf(s.y, s.z)))
	most = maxf(most, 0.3 * maxf(Heavens.sun_beam.x, Heavens.moon_beam.x))
	_power = pow(2.0, roundf(log(most) / log(2.0)))
	if light != null:
		_parts = light.weigh(Heavens.sides, Heavens.ground, [[Heavens.sun_dir, Heavens.sun_beam], [Heavens.moon_dir, Heavens.moon_beam]])
		var scaled := PackedFloat32Array()
		scaled.resize(HeavensLight.MOST * 4)
		for i in _parts.size():
			scaled[i] = _parts[i] if i % 4 == 3 else _parts[i] / _power
		RenderingServer.call_on_render_thread(light.mix.bind(scaled, _parts.size() / 4))
	_paint_look()


## How bright it is round the player, and with the torch.
func _look_round(delta: float) -> void:
	var p := Game.player.head_position() if Game.player != null else Vector3(4.5, 1.6, 18.0)
	var out := Heavens.card(Vector3.UP) + Heavens.sun_beam * maxf(Heavens.sun_dir.y, 0.0) * 0.6 + Heavens.moon_beam * maxf(Heavens.moon_dir.y, 0.0) * 0.6
	var level := out.dot(Vector3(0.2126, 0.7152, 0.0722)) * 0.7
	if _building.graph.is_inside(p) or p.z < 13.9:
		var door := _building.entry_door.open_fraction() if _building.entry_door != null else 0.0
		var inside := light.seen_at(p, _parts) if light != null else level * 0.01
		# Through the open door the street lights the first steps.
		level = lerpf(inside, maxf(inside, level * 0.35 * door), smoothstep(9.5, 13.6, p.z))
	here = level if delta == 0.0 else lerpf(here, level, 1.0 - exp(-delta * 3.0))
	seen = here + (LAMP_GIVES if Game.player != null and Game.player.flashlight_on else 0.0)


## How strong the torch and all that hangs on it look to the eye, against how they were tuned. 1 without the extra.
static func lamp() -> float:
	return clampf(Eye.open / LAMP_EYE, 0.0, 6.0) if Heavens.on else 1.0


func _tell() -> void:
	var eye := Eye.open
	var by_sun := Heavens.sun_beam.length() * 0.2 > Heavens.moon_beam.length()
	var dir := Heavens.sun_dir if by_sun else Heavens.moon_dir
	var lit := Eye.held((Heavens.sun_beam if by_sun else Heavens.moon_beam) * eye)
	var most := maxf(lit.x, maxf(lit.y, lit.z))
	beam.visible = most > 0.002 and dir.y > -0.02
	if beam.visible:
		beam.basis = Basis.looking_at(-dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT)
		beam.light_color = Color(lit.x / most, lit.y / most, lit.z / most).linear_to_srgb()
		beam.light_energy = most
	var card := Heavens.card(Vector3.UP) * eye
	var c := Heavens.cards()
	RenderingServer.global_shader_parameter_set(&"beam_dir", dir)
	RenderingServer.global_shader_parameter_set(&"beam_light", lit if beam.visible else Vector3.ZERO)
	RenderingServer.global_shader_parameter_set(&"sky_red", c[0] * eye)
	RenderingServer.global_shader_parameter_set(&"sky_green", c[1] * eye)
	RenderingServer.global_shader_parameter_set(&"sky_blue", c[2] * eye)
	RenderingServer.global_shader_parameter_set(&"sky_look_power", _look_power * eye)
	RenderingServer.global_shader_parameter_set(&"sky_left", card)
	RenderingServer.global_shader_parameter_set(&"as_day", 1.0 - _wet())
	var door := _building.entry_door.open_fraction() if _building.entry_door != null else 0.0
	var street := (Heavens.look(Vector3(0.0, 0.15, 1.0).normalized()) + Heavens.ground).dot(Vector3(0.2126, 0.7152, 0.0722)) * 0.5
	if light != null:
		BakedLight.set_levels(_power * eye, street * eye * door, 0.0, true)
	else:
		BakedLight.set_levels(card.y * 0.4, street * eye * door, 0.0, _building.baked != null)
	_main._lens_material.set_shader_parameter(&"rods", Eye.rods)
	var strength := lamp()
	_beam_mat.set_shader_parameter(&"strength", _beam_strength * strength)
	if Game.player != null:
		Game.player._held.dim(strength)
	_show_sky(eye)
	# The air: outside it shines with the light in it, inside with what there is in the room.
	# Not the slow mix of main.gd: an eye that opens for the room would see the street's bright air hang in it.
	var p := Game.player.global_position if Game.player != null else Vector3(4.5, 0.0, 18.0)
	var m := smoothstep(14.4, 13.3, p.z) if p.x > 0.0 and p.x < 16.0 else 0.0
	var far := (Heavens.look(Vector3(0.0, 0.08, 1.0).normalized()) + Heavens.look(Vector3(1.0, 0.08, 0.0).normalized()) + Heavens.look(Vector3(-1.0, 0.08, 0.0).normalized())) / 3.0
	var fog := (far * eye).lerp(Vector3.ONE * here * eye * 0.12, m)
	# Clear air, as it is: in a real room nobody sees any between himself and the wall. The yard's mist is yard_sky.gd's.
	_env.fog_density = lerpf(0.0035, 0.007, m)
	_env.fog_light_color = Color(minf(fog.x, 2.0), minf(fog.y, 2.0), minf(fog.z, 2.0)).linear_to_srgb()
	_env.ambient_light_color = Color(card.x, card.y, card.z).linear_to_srgb()
	_env.ambient_light_energy = lerpf(0.55, 0.0, m)


func _wet() -> float:
	return clampf(Heavens.rain * 3.0, 0.0, 1.0)


# ------------------------------------------------------------ the sky

func _make_sky() -> void:
	_sky = Heavens.sky_material()
	if _sky != null:
		_env.sky.sky_material = _sky
		_env.sky.radiance_size = Sky.RADIANCE_SIZE_32
		_env.sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	else:
		_plain = _env.sky.sky_material as ProceduralSkyMaterial
		_plain.sun_angle_max = 1.0
	_env.fog_sky_affect = 0.0


func _show_sky(eye: float) -> void:
	if _sky != null:
		Heavens.show(_sky, eye)
		return
	var side := (Heavens.sides[0] + Heavens.sides[1] + Heavens.sides[3] + Heavens.sides[4]) * 0.25
	for entry: Array in [["sky_top_color", Heavens.sides[2]], ["sky_horizon_color", side], ["ground_horizon_color", side], ["ground_bottom_color", Heavens.ground]]:
		var v: Vector3 = entry[1] * eye
		_plain.set(entry[0], Color(minf(v.x, 2.0), minf(v.y, 2.0), minf(v.z, 2.0)).linear_to_srgb())


## A small picture of the sky for windows, puddles and glass (HEAVENS.md: `sky_look`). A few rows at a time.
func _paint_look() -> void:
	const W := 64
	const H := 32
	if _look == null:
		_look_img = Image.create(W, H, false, Image.FORMAT_RGBH)
		_row = 0
	var rows := H if _look == null else 4
	if _row == 0:
		_look_next = maxf((Heavens.look(Vector3(0, 0.3, 1).normalized()) + Heavens.look(Vector3.UP)).y * 0.5, 1e-9)
	for i in rows:
		var up := cos(pow((_row + 0.5) / H, 2.0) * PI * 0.5)
		var flat := sqrt(1.0 - up * up)
		for x in W:
			var a := ((x + 0.5) / W - 0.5) * TAU
			var v := Heavens.look(Vector3(sin(a) * flat, up, cos(a) * flat)) / _look_next
			_look_img.set_pixel(x, _row, Color(v.x, v.y, v.z))
		_row += 1
		if _row == H:
			_row = 0
			_look_power = _look_next
			if _look == null:
				_look = ImageTexture.create_from_image(_look_img)
				RenderingServer.global_shader_parameter_set(&"sky_look", _look)
			else:
				_look.update(_look_img)
			return

var _look_img: Image
var _look_next := 1.0
var _row := 0


# ------------------------------------------------------------ shadows

func _let_it_shade(n: Node) -> void:
	var g := n as GeometryInstance3D
	if g == null or g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or g.has_meta(&"hero") or g.has_meta(&"shell") or g.is_in_group(&"no_sun_shadow"):
		return
	# The yard says for itself what throws a shadow (DressStreet and its kin): the front's flat faces have no holes for windows.
	var yard: Node = _building._zones.get(&"outside")
	if yard != null and yard.is_ancestor_of(g):
		return
	g.layers |= CASTS


## The walls, floors and roof as the sun meets them: every box of the shell with its real holes. Never drawn, always there, whatever
## rooms are hidden just now, so no light comes through a wall nobody looks at.
func _walls_that_shade() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var holes: Array[Dictionary] = []
	for w: Dictionary in _building.window_spots:
		if (w.center as Vector3).distance_to(Vector3(15.895, 1.7, 6.3)) > 0.05:      # behind that one lies the fallen wing
			holes.append(w)
	for l: Dictionary in _building.bake_lights:
		if absf((l.facing as Vector3).x) > 0.9:      # the bricks missing from the exam room's wall
			holes.append({"center": Vector3(0.105, l.at.y, l.at.z), "normal": l.facing, "size": l.size})
	for s: Dictionary in _building.shell:
		var lo: Vector3 = s.a
		var size: Vector3 = s.b - s.a
		for side: Array in Building.SIDES:
			var n: Vector3 = side[0]
			var corner := lo + size * n.max(Vector3.ZERO)
			var u := size * (side[1] as Vector3)
			var v := size * (side[2] as Vector3)
			for part in _uncut(corner, u, v, n, holes):
				for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
					var at := part.position + part.size * c
					st.set_normal(n)
					st.add_vertex(corner + u * at.x + v * at.y)
	var mi := MeshInstance3D.new()
	mi.name = "WallsForTheSun"
	mi.mesh = st.commit()
	var both := StandardMaterial3D.new()
	both.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = both
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	mi.layers = CASTS
	mi.add_to_group(&"no_sun_shadow")
	add_child(mi)


## What is left of a face, in shares of u and v, once the windows are cut out of it (tools/bake/bake.py does the same).
func _uncut(corner: Vector3, u: Vector3, v: Vector3, n: Vector3, holes: Array[Dictionary]) -> Array[Rect2]:
	var parts: Array[Rect2] = [Rect2(0, 0, 1, 1)]
	var lu := u.length()
	var lv := v.length()
	if lu < 0.001 or lv < 0.001:
		return []
	for w in holes:
		var wn: Vector3 = w.normal
		if absf(wn.dot(n)) < 0.99:
			continue
		var to := (w.center as Vector3) - corner
		var behind := to.dot(wn)
		if behind < -0.02 or behind > 0.25:
			continue
		var right := Vector3.UP.cross(wn)
		var half := Vector2(absf(right.dot(u / lu)) * w.size.x + absf(u.y / lu) * w.size.y, absf(right.dot(v / lv)) * w.size.x + absf(v.y / lv) * w.size.y) * 0.5
		var mid := Vector2(to.dot(u / lu), to.dot(v / lv))
		var hole := Rect2((mid - half) / Vector2(lu, lv), half * 2.0 / Vector2(lu, lv))
		var left: Array[Rect2] = []
		for p in parts:
			var x := p.intersection(hole)
			if not x.has_area():
				left.append(p)
				continue
			for q: Rect2 in [Rect2(p.position.x, p.position.y, x.position.x - p.position.x, p.size.y), Rect2(x.end.x, p.position.y, p.end.x - x.end.x, p.size.y),
					Rect2(x.position.x, p.position.y, x.size.x, x.position.y - p.position.y), Rect2(x.position.x, x.end.y, x.size.x, p.end.y - x.end.y)]:
				if q.size.x > 1e-5 and q.size.y > 1e-5:
					left.append(q)
		parts = left
	return parts
