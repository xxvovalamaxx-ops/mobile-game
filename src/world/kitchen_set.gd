class_name KitchenSet
extends RefCounted
## The kitchen's modelled parts (tools/models/kitchen_*.py) and what they are made of.
## Each set is one GLB and one atlas in assets/models/own/kitchen/.

const DIR := "res://assets/models/own/kitchen/"
const SHADER := preload("res://src/shaders/kitchen.gdshader")
const WATER := preload("res://src/shaders/kitchen_water.gdshader")
const SHELL := preload("res://src/shaders/kitchen_shell.gdshader")
## The maps hold what the things really reflect (old enamel 0.35, tile 0.4). The torch and the
## exposure are set for darker rooms than that, and burn it white: this brings each set down
## to where it holds its colour in the beam. Turn these up together if the torch comes down.
const GAIN := {"sink": 0.42, "worktop": 0.42, "tiles": 0.40, "base": 0.95, "uppers": 0.95, "cooker": 0.44, "floor": 0.72, "walls": 0.64}
## The scan that carries each set's finest grain: [scan, metres to a repeat, its mean, colour, bump].
const GRAIN := {
	"sink": ["rusty_metal_sheet", 0.22, 0.17, 0.18, 0.55],
	"worktop": ["grey_plaster_02", 0.3, 0.25, 0.4, 0.8],
	"tiles": ["grey_plaster_02", 0.35, 0.25, 0.15, 0.25],
	"base": ["wood_peeling_paint_weathered", 0.62, 0.09, 0.22, 0.75, true],
	"uppers": ["wood_peeling_paint_weathered", 0.62, 0.09, 0.22, 0.75, true],
	"cooker": ["rusty_metal_sheet", 0.25, 0.17, 0.25, 0.5],
	"floor": ["grey_plaster_02", 0.33, 0.25, 0.45, 0.9],
}

## Where water stands on the kitchen's floor: x, z, radii. What lies there is soaked.
static var pools := PackedVector4Array([Vector4(12.02, 10.55, 0.95, 1.2), Vector4(0, 0, 0, 0)])

static var _mats: Dictionary = {}
static var _parts: Dictionary = {}     # set -> { node name -> [Mesh, Transform3D] }


static func parts(set_name: String) -> Dictionary:
	if not _parts.has(set_name):
		var out := {}
		var root := (load(DIR + set_name + ".glb") as PackedScene).instantiate()
		var found: Array = []
		Props._collect(root, Transform3D.IDENTITY, found)
		root.free()
		for p: Dictionary in found:
			out[p.name] = [p.mesh, p.xform]
		_parts[set_name] = out
	return _parts[set_name]


static func material(set_name: String) -> ShaderMaterial:
	if _mats.has(set_name):
		return _mats[set_name]
	var m := ShaderMaterial.new()
	if set_name == "water":
		m.shader = WATER
		m.set_shader_parameter(&"noise_tex", Mats.noise())
		m.set_shader_parameter(&"bowl", Vector4(1.5, 0.36, 0.33, 0.175))
	elif set_name == "walls" or set_name == "ceiling":
		if set_name == "ceiling":
			return material("walls")
		m.shader = SHELL
		m.set_shader_parameter(&"pools", pools)      # plaster that came down lies in it too
		m.set_shader_parameter(&"gain", GAIN["walls"])
		m.set_shader_parameter(&"noise_tex", Mats.noise())
		for part: Array in [["paint", "blue_plaster_weathered_2k"], ["stone", "plastered_stone_wall_2k"]]:
			m.set_shader_parameter(part[0] + "_albedo", Mats.tex(part[1], "diff"))
			m.set_shader_parameter(part[0] + "_normal", Mats.tex(part[1], "nor_gl"))
		m.set_shader_parameter(&"moss_albedo", Mats.tex("concrete_moss", "diff"))
		m.set_shader_parameter(&"craze_tex", load(HeroWalls.DIR + "walls_craze.png"))
		m.set_shader_parameter(&"craze_normal", load(HeroWalls.DIR + "walls_craze_nrm.png"))
	else:
		m.shader = SHADER
		m.set_shader_parameter(&"albedo_tex", load(DIR + set_name + "_diff.jpg"))
		m.set_shader_parameter(&"normal_tex", load(DIR + set_name + "_nor_gl.jpg"))
		m.set_shader_parameter(&"arm_tex", load(DIR + set_name + "_arm.jpg"))
		var g: Array = GRAIN[set_name]
		m.set_shader_parameter(&"detail_albedo", Mats.tex(g[0], "diff"))
		m.set_shader_parameter(&"detail_normal", Mats.tex(g[0], "nor_gl"))
		var g0 := float(GAIN[set_name])
		m.set_shader_parameter(&"tint", Color(g0, g0, g0).linear_to_srgb())     # a colour, because the light bake reads it
		m.set_shader_parameter(&"detail_size", g[1])
		m.set_shader_parameter(&"detail_turn", g.size() > 5)
		m.set_shader_parameter(&"detail_mean", g[2])
		m.set_shader_parameter(&"detail_colour", g[3])
		m.set_shader_parameter(&"detail_bump", g[4])
		if set_name in ["floor", "tiles"]:      # the tiles, and those that fell off the wall among them
			m.set_shader_parameter(&"pools", pools)
	_mats[set_name] = m
	return m


## What the floor lies in, and what has washed over it since.
static func mud() -> Material:
	if not _mats.has("mud"):
		_mats["mud"] = Mats._organic("mud_forest", {"tint": Color(0.42, 0.38, 0.32), "tex_size": 1.1, "moss_amount": 0.06, "moss_tint": Color(0.34, 0.34, 0.24), "roughness": 0.9})
	return _mats["mud"]


## What the tiles were stuck to.
static func mortar() -> Material:
	if not _mats.has("mortar"):
		_mats["mortar"] = Mats._prop("cracked_concrete_wall", {"tint": Color(0.29, 0.285, 0.265), "tex_size": 0.55, "normal_strength": 1.6, "grime": 0.8})
	return _mats["mortar"]


## One node of a set, ready to be added. Its place in the wall's frame is in its transform.
static func piece(set_name: String, id: String) -> MeshInstance3D:
	var p: Array = parts(set_name)[id]
	var mi := MeshInstance3D.new()
	mi.name = id
	mi.mesh = p[0]
	mi.transform = p[1]
	if id.begins_with("bed"):
		mi.material_override = mortar()
	elif id == "floor_mud":
		mi.material_override = mud()
	elif id == "floor_water":
		if not _mats.has("pool"):
			_mats["pool"] = material("water").duplicate()
			(_mats["pool"] as ShaderMaterial).set_shader_parameter(&"bowl", Vector4(12.02, 10.55, 0.80, 1.05))      # ground() in kitchen_floor.py
			(_mats["pool"] as ShaderMaterial).set_shader_parameter(&"deepest", 7.5)
			(_mats["pool"] as ShaderMaterial).set_shader_parameter(&"hollow", true)
		mi.material_override = _mats["pool"]
	else:
		mi.material_override = material("water" if id == "water" else set_name)
	return mi
