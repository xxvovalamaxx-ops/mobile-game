class_name HeroWalls
extends RefCounted
## The ground-floor corridor's walls as real sheets of paint, plaster, brick and
## concrete (tools/models/corridor_walls.py), in place of the flat faces.

const DIR := "res://assets/models/own/corridor/"
const NEAR := 3.3      # metres from the middle of a piece at which its fine mesh takes over
const BACK_OFF := {"n": Vector3.FORWARD, "s": Vector3.BACK, "e": Vector3.RIGHT, "w": Vector3.LEFT}     # into each wall


static func build(b: Building) -> void:
	var placed := Hero.place(b, "corridor", "walls", {"walls": material()}, &"corridor", [&"wall"])
	_seal(b)
	# Which copy shows is measured from the middle of its box: give both copies the same box,
	# or there is a distance at which neither does.
	var boxes := {}
	for mi in placed:
		var stretch := String(mi.name).trim_suffix("_far")
		boxes[stretch] = (boxes[stretch] as AABB).merge(mi.mesh.get_aabb()) if boxes.has(stretch) else mi.mesh.get_aabb()
	for mi in placed:
		mi.custom_aabb = boxes[String(mi.name).trim_suffix("_far")]
		var called := String(mi.name)
		if called.ends_with("_far"):
			mi.visibility_range_begin = NEAR
			# The coarse copy throws every shadow, near or far: the torch's shadow map shows
			# nothing under two centimetres, and the fine mesh would be drawn a second time for it.
			# It stands a little back in the wall, or it would shade the fine one it stands for.
			var shade := MeshInstance3D.new()
			shade.name = called + "_shade"
			shade.mesh = mi.mesh
			shade.transform = mi.transform.translated(BACK_OFF[called[0]] * 0.012)
			shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			b._zone = &"corridor"
			b._put(shade)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif not (called in ["skirting", "fillers"]):
			mi.visibility_range_end = NEAR
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Where two sculpted sheets meet, at the pillars and over the doors, a slanting look finds a hairline
## gap and the bright room behind it. Dark strips inside the wall close them: one mesh, never lit.
static func _seal(b: Building) -> void:
	var v := PackedVector3Array()
	for side: Array in [[4.655, [3.5, 4.6, 6.6, 7.7, 8.5, 9.6, 12.5, 13.6]], [7.945, [3.5, 4.6, 6.6, 7.7, 11.0, 12.1]]]:
		var strips: Array = []
		for i in range(0, (side[1] as Array).size(), 2):      # over each door, from jamb to jamb
			strips.append([side[1][i] - 0.07, side[1][i + 1] + 0.07, 2.12])
		for x: float in [1.6, 6.0, 10.0, 14.15]:
			strips.append([x - 0.22, x + 0.22, 0.0])
		for s: Array in strips:
			var z: float = side[0]
			for c: Vector2 in [Vector2(s[0], s[2]), Vector2(s[1], s[2]), Vector2(s[1], 3.0), Vector2(s[0], s[2]), Vector2(s[1], 3.0), Vector2(s[0], 3.0)]:
				v.append(Vector3(c.x, c.y, z))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var dark := StandardMaterial3D.new()
	dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dark.cull_mode = BaseMaterial3D.CULL_DISABLED
	dark.albedo_color = Color(0.012, 0.011, 0.009)
	var mi := MeshInstance3D.new()
	mi.name = "seams"
	mi.mesh = mesh
	mi.material_override = dark
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._zone = &"corridor"
	b._put(mi)


## The same material for the walls of tools/models/room_walls.py: each room's own maps, and what its air did to them.
const ROOMS := {
	# Shut for fifty years: greyer, and as dark over the hung ceiling as just under it.
	"store": {"file": "plaster", "tint": Vector3(0.66, 0.61, 0.53), "air_top": 2.25, "skirt": 0.124, "chalk": 1.0, "smear": 0.9},
	# Greasy by the nest and round the door, where it has felt its way for years.
	"ward": {"file": "plaster", "tint": Vector3(0.77, 0.83, 0.8), "foot": Building.UP, "skirt": 0.146, "chalk": 1.0, "DADO": 1.28, "dado": 1.0, "smear": 0.75, "verdure": 0.6,
		"grease": [Vector4(0.9, 3.95, -0.1, 1.25), Vector4(2.2, 4.45, 4.5, 0.6), Vector4(3.8, 4.45, 4.5, 0.6)]},
	# One colour from the floor to the glass, washed pale by the rain.
	"lobby": {"file": "plaster", "tint": Vector3(0.76, 0.76, 0.75), "dado": 0.0, "DADO": -9.0, "chalk": 1.0, "smear": 0.7, "verdure": 0.55},
}


static var _of: Dictionary = {}


static func of(room: String) -> ShaderMaterial:
	if _of.has(room):
		return _of[room]
	var m := material()
	_of[room] = m
	for key: String in ROOMS[room]:
		if key != "file":
			m.set_shader_parameter(key, ROOMS[room][key])
	for part: String in ["mask", "relief"]:
		m.set_shader_parameter(part + "_tex", load("res://assets/models/own/%s/%s_%s.png" % [room, ROOMS[room].file, part]))
	return m


static func material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://src/shaders/hero_walls.gdshader")
	m.set_shader_parameter("noise_tex", Mats.noise())
	for part: Array in [["paint", "blue_plaster_weathered_2k"], ["plaster", "plastered_wall_2k"], ["stone", "plastered_stone_wall_2k"]]:
		m.set_shader_parameter(part[0] + "_albedo", Mats.tex(part[1], "diff"))
		m.set_shader_parameter(part[0] + "_normal", Mats.tex(part[1], "nor_gl"))
	m.set_shader_parameter("moss_albedo", Mats.tex("concrete_moss", "diff"))
	m.set_shader_parameter("mask_tex", load(DIR + "walls_mask.png"))
	m.set_shader_parameter("relief_tex", load(DIR + "walls_relief.png"))
	m.set_shader_parameter("craze_tex", load(DIR + "walls_craze.png"))
	m.set_shader_parameter("craze_normal", load(DIR + "walls_craze_nrm.png"))
	return m
