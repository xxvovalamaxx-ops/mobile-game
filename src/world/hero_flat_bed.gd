class_name HeroFlatBed
extends RefCounted
## The bedroom's walls under their four papers, its broken ceiling, what fell from it,
## and its floorboards (tools/models/bed_shell.py). As in the ward: the flat walls stay
## behind the sculpted ones, the flat floor keeps its collisions and its sound.

const DIR := "res://assets/models/own/bedroom/shell_%s.glb"
const SHADER := preload("res://src/shaders/bed_shell.gdshader")
const LOD := {"walls": 0.24, "ceiling": 0.2, "heap": 0.3, "floor": 0.25}

static var _material: ShaderMaterial


static func material() -> ShaderMaterial:
	if _material != null:
		return _material
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter(&"gain", 0.60)
	m.set_shader_parameter(&"noise_tex", Mats.noise())
	for part: Array in [["paint", "blue_plaster_weathered_2k"], ["stone", "plastered_stone_wall_2k"], ["plank", "weathered_brown_planks"]]:
		m.set_shader_parameter(part[0] + "_albedo", Mats.tex(part[1], "diff"))
		m.set_shader_parameter(part[0] + "_normal", Mats.tex(part[1], "nor_gl"))
	m.set_shader_parameter(&"moss_albedo", Mats.tex("concrete_moss", "diff"))
	m.set_shader_parameter(&"craze_tex", load(HeroWalls.DIR + "walls_craze.png"))
	m.set_shader_parameter(&"craze_normal", load(HeroWalls.DIR + "walls_craze_nrm.png"))
	for age: String in ["old", "mid", "new"]:
		m.set_shader_parameter("print_" + age, load(BedKit.DIR + "print_%s.jpg" % age))
	_material = m
	return m


static func build(b: Building) -> void:
	b._zone = &"flat_bed"
	for set_name: String in LOD:
		if set_name == "floor":
			if b.for_baking:        # the light still has to land on something
				continue
			b.hero_kinds.append([&"flat_bed", &"floor"])
			for s: Dictionary in b.shell:
				if b.floors.has(&"store_roof") and (s.mesh as MeshInstance3D).material_override == b.floors[&"store_roof"]:
					(s.mesh as MeshInstance3D).visible = false      # as long as there is no bake to swap the shell
		var root := (load(DIR % set_name) as PackedScene).instantiate()
		var found: Array = []
		Props._collect(root, Transform3D.IDENTITY, found)
		root.free()
		for p: Dictionary in found:
			var mi := MeshInstance3D.new()
			mi.name = "Bed_" + String(p.name)
			mi.mesh = p.mesh
			mi.transform = p.xform
			mi.material_override = material()
			mi.lod_bias = LOD[set_name]
			if set_name != "heap":
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # the flat box behind throws it
			b._put(mi)
