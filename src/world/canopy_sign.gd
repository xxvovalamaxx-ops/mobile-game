class_name CanopySign
extends Node3D
## An extra (`sign`, docs/swarm/ADDONS.md): the clinic's name in letters of enamelled iron on the edge of the canopy.
## The T that closed DISTRICT is gone, with its clean shadow left on the bars. The 4 has turned over and hangs from its
## last bolt: the wind moves it, and now and then it ticks against the bar behind it. Model: tools/models/canopy_sign.py.
##
## The old sign on the wall stays where it is. The yard does not know about this one: nothing of it is made with the
## switch off, and with it on it brings its own light, shadow, drips and sound.

const DIR := "res://assets/models/own/sign/"
## As the model script prints them: the bolt the 4 hangs from, and how it has turned to hang still.
const BOLT := Vector3(5.8620, 3.1844, 15.6750)
const REST := -2.2653
const SWING := 7.1              # how fast it swings by itself, radians a second
const FRICTION := 1.3           # a rusty bolt: it soon stops again
const STOP := -0.030            # radians past rest at which it meets the bar
const HEARD := 16.0             # metres: beyond this nobody hears it, and it need not move
## Where water gathers: along the lower bar and under the feet of the letters. [x, y, z]
const DRIPS := [[2.95, 3.115], [3.14, 3.10], [3.43, 3.115], [3.71, 3.11], [4.02, 3.105], [4.30, 3.16], [4.44, 3.16], [4.79, 3.10], [5.02, 3.095], [5.27, 3.09], [5.48, 3.095], [5.70, 3.085], [6.02, 3.15]]

static var _mat: ShaderMaterial

var _loose: MeshInstance3D
var _b: Building
var _angle := 0.0
var _speed := 0.0
var _quiet := 0.0
var _clock := 0.0


static func build(b: Building) -> void:
	var scene := load(DIR + "sign.glb") as PackedScene
	if scene == null:
		push_warning("Missing model: sign.glb")
		return
	var s := CanopySign.new()
	s.name = "CanopySign"
	s._b = b
	var root := scene.instantiate()
	for from: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var mi := MeshInstance3D.new()
		mi.name = String(from.name)
		mi.mesh = from.mesh
		mi.material_override = _iron()
		mi.layers = Building.SUN_LAYERS
		s.add_child(mi)
		if from.name == &"hanging":
			s._loose = mi
	root.free()
	s._loose.position = BOLT
	s._loose.rotation.z = REST
	s.add_child(_drips())
	var was := b._zone
	b._zone = &"outside"
	b._put(s)
	b._zone = was


## Under the real sky the yard melts everything it finds into a few plain lumps for the shadow, once, at the start. One of
## these letters moves, so they stay out of sight until that is done and then throw their own.
func _ready() -> void:
	if not Extras.on(&"heavens"):
		return
	var letters := find_children("*", "MeshInstance3D", false, false).filter(func(m: Node) -> bool: return m.name != &"Drips")
	for m: MeshInstance3D in letters:
		m.visible = false
		m.layers |= RealLight.CASTS
	await get_tree().process_frame
	await get_tree().process_frame
	for m: MeshInstance3D in letters:
		m.visible = true


static func _iron() -> ShaderMaterial:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://src/shaders/canopy_sign.gdshader")
		for map: String in ["albedo", "normal", "orm"]:
			_mat.set_shader_parameter(map + "_tex", load(DIR + "sign_%s.png" % map))
	return _mat


## One mesh of quads; the shader makes them gather, fall and break. By a dry day there is nothing to see of them.
static func _drips() -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in DRIPS.size():
		for splash in 2:
			for k: int in [0, 1, 3, 0, 3, 2]:
				st.set_uv(Vector2(k & 1, k >> 1))
				st.set_uv2(Vector2(splash, fposmod(i * 0.618 + 0.13, 1.0)))
				st.set_normal(Vector3.BACK)
				st.add_vertex(Vector3(DRIPS[i][0], DRIPS[i][1], 15.69))
	var mi := MeshInstance3D.new()
	mi.name = "Drips"
	mi.mesh = st.commit()
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/canopy_drips.gdshader")
	mi.material_override = m
	mi.layers = Building.SUN_LAYERS
	mi.custom_aabb = AABB(Vector3(2.7, -0.3, 15.4), Vector3(3.6, 3.7, 0.6))
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _process(delta: float) -> void:
	if Game.player == null or not is_instance_valid(Game.player) or Game.player.global_position.distance_squared_to(BOLT) > HEARD * HEARD:
		return
	delta = minf(delta, 0.05)
	_clock += delta
	_quiet -= delta
	# A breath of air that is always there, and the gust that goes through the building.
	var air := sin(_clock * 0.71) * sin(_clock * 1.93 + 1.0) + 0.5 * sin(_clock * 5.3)
	var push := air * (0.9 + 3.0 * _b.gust) - 0.9 * _b.gust
	_speed += (push - SWING * SWING * sin(_angle) - FRICTION * _speed) * delta
	_angle += _speed * delta
	if _angle < STOP:
		var hit := absf(_speed)
		_angle = STOP
		_speed = hit * 0.35
		if hit > 0.05 and _quiet <= 0.0:
			_quiet = 0.22
			var hard := clampf(hit / 0.6, 0.0, 1.0)
			Sfx.play_at(&"tin", _loose.global_position, lerpf(-33.0, -21.0, hard), Sfx.rpitch(1.55, 0.06), 2.5)
	_loose.rotation.z = REST + _angle
