class_name BedKit
extends RefCounted
## The bedroom's own models (tools/models/bed_*.py) and what they are made of.
## Every piece is a mesh by name out of a few files; furniture and cloth know their
## own shape through a second UV (shape.jpg, folds.jpg), small things share one atlas.

const DIR := "res://assets/models/own/bedroom/"
const FILES := ["still", "furniture", "keepsakes", "frame", "webs"]
const HOME := preload("res://src/shaders/bed_wood.gdshader")
const CLOTH := preload("res://src/shaders/bed_cloth.gdshader")
const WEB := preload("res://src/shaders/bed_web.gdshader")
const GLASS := preload("res://src/shaders/bed_glass.gdshader")
const MARK := preload("res://src/shaders/bed_mark.gdshader")
const SHADE := preload("res://src/shaders/bed_shade.gdshader")
const MIRROR := preload("res://src/shaders/bed_mirror.gdshader")
const SIGHT := 9.0           ## further off than this nobody is looking into the room
const SMALL_SIGHT := 5.0

static var _meshes: Dictionary = {}     # piece -> [Mesh, file]
static var _mats: Dictionary = {}


static func mesh(id: String) -> Mesh:
	if _meshes.is_empty():
		for file: String in FILES:
			var scene := load(DIR + file + ".glb") as PackedScene
			if scene == null:
				push_warning("Missing bedroom models: " + file)
				continue
			var root := scene.instantiate()
			for n in root.find_children("*", "MeshInstance3D", true, false):
				_meshes[String(n.name)] = [(n as MeshInstance3D).mesh, file]
			root.free()
	return _meshes[id][0] if _meshes.has(id) else null


## A piece dressed in its materials, its origin where the model has it.
static func piece(id: String, shadows: bool = true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = id
	mi.mesh = mesh(id)
	if mi.mesh == null:
		push_warning("Missing piece: " + id)
		return mi
	var file: String = _meshes[id][1]
	for i in mi.mesh.get_surface_count():
		var own := mi.mesh.surface_get_material(i)
		var key := own.resource_name.trim_prefix("m_") if own != null else ""
		if id in ["shade", "tumbler", "webs"]:
			key = id
		elif file == "keepsakes" or file == "frame":
			key = file
		mi.set_surface_override_material(i, mat(StringName(key)))
	mi.visibility_range_end = SIGHT
	if id != "webs":
		mi.lod_bias = 0.55      # from the hall or across the room a simpler one will do; beside it nothing changes
	if not shadows:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## The same inside a holder that knows its size, as Building._add_loose wants it.
static func thing(id: String) -> Node3D:
	var holder := Node3D.new()
	holder.name = id
	var mi := piece(id)
	holder.add_child(mi)
	var box := mi.mesh.get_aabb() if mi.mesh != null else AABB(Vector3.ZERO, Vector3.ONE * 0.1)
	if maxf(box.size.x, maxf(box.size.y, box.size.z)) < 0.3:
		mi.visibility_range_end = SMALL_SIGHT
	holder.set_meta(&"size", Vector3(box.size.x, box.end.y, box.size.z).max(Vector3.ONE * 0.008))
	return holder


static func _tex(file: String) -> Texture2D:
	return load(DIR + file) as Texture2D


static func _home(params: Dictionary) -> ShaderMaterial:
	var p := {"shape_tex": _tex("shape.jpg")}
	p.merge(params, true)
	return Mats._shader_mat(HOME, p)


static func _cloth(params: Dictionary) -> ShaderMaterial:
	var p := {"shape_tex": _tex("folds.jpg"), "weave_tex": _tex("weave_nor_gl.png")}
	p.merge(params, true)
	return Mats._shader_mat(CLOTH, p)


static func mat(id: StringName) -> Material:
	if _mats.has(id):
		return _mats[id]
	var veneer := {"albedo_tex": _tex("veneer_diff.jpg"), "normal_tex": _tex("veneer_nor_gl.jpg"), "tex_size": Vector2(1.0, 0.5)}
	var deal := {"albedo_tex": Mats.tex("weathered_brown_planks", "diff"), "normal_tex": Mats.tex("weathered_brown_planks", "nor_gl"), "tex_size": Vector2(1.1, 1.1)}
	var iron := {"albedo_tex": Mats.tex("rusty_metal_sheet", "diff"), "normal_tex": Mats.tex("rusty_metal_sheet", "nor_gl"), "tex_size": Vector2(0.45, 0.45)}
	var m: Material
	match id:
		&"wood":
			m = _home(veneer.merged({"tint": Color(0.60, 0.535, 0.50), "bare": Color(0.25, 0.195, 0.135), "wear": 0.52, "cloud": 0.22, "dust": 1.0, "rough": 0.46}))
		&"inside":
			m = _home(deal.merged({"tint": Color(0.92, 0.84, 0.72), "wear": 0.0, "cloud": 0.0, "dust": 0.8, "rough": 0.9}))
		&"paint":
			m = _home(iron.merged({"tint": Color(0.52, 0.42, 0.36), "coat": Color(0.41, 0.39, 0.325, 1.0), "wear": 0.68, "cloud": 0.0, "dust": 0.75, "rough": 0.45}))
		&"iron":
			m = _home(iron.merged({"tint": Color(0.40, 0.33, 0.29), "wear": 0.2, "cloud": 0.0, "rough": 0.9, "metallic": 0.3}))
		&"brass":
			m = _home(iron.merged({"tint": Color(0.62, 0.50, 0.30), "bare": Color(0.30, 0.22, 0.12), "wear": 0.25, "cloud": 0.5, "dust": 0.6, "rough": 0.38, "metallic": 0.8}))
		&"mirror":
			m = Mats._shader_mat(MIRROR, {})
		&"cushion":
			m = Mats._shader_mat(HOME, {"shape_tex": _tex("shape.jpg"), "albedo_tex": _tex("quilt_print.jpg"), "normal_tex": _tex("weave_nor_gl.png"), "tex_size": Vector2(0.45, 0.45), "tint": Color(0.80, 0.70, 0.62), "wear": 0.3, "cloud": 0.0, "dust": 0.8, "rough": 0.95})
		&"sheet":
			m = _cloth({"tint": Color(0.52, 0.485, 0.40), "stain": 0.9})
		&"quilt":
			m = _cloth({"albedo_tex": _tex("quilt_print.jpg"), "print_size": 0.7, "tint": Color(0.80, 0.70, 0.58), "stain": 0.75, "quilted": 1.0, "fade": 0.05})
		&"spread":
			m = _cloth({"albedo_tex": _tex("quilt_print.jpg"), "print_size": 0.7, "tint": Color(0.62, 0.575, 0.485), "stain": 0.75, "fade": 0.35})
		&"dress":
			m = _cloth({"albedo_tex": _tex("quilt_print.jpg"), "print_size": 0.34, "tint": Color(0.92, 0.76, 0.66), "stain": 0.5, "fade": 0.05})
		&"wool":
			m = _cloth({"tint": Color(0.27, 0.27, 0.28), "stain": 0.3, "weave": 1.6})
		&"cream":
			m = _cloth({"tint": Color(0.46, 0.41, 0.32), "stain": 0.7})
		&"shirt":
			m = _cloth({"tint": Color(0.36, 0.385, 0.40), "stain": 0.6, "dusty": 0.7})
		&"stripe":
			m = _cloth({"tint": Color(0.50, 0.455, 0.36), "stain": 0.85, "stripes": 1.0})
		&"rug":
			m = _cloth({"albedo_tex": _tex("rug_print.jpg"), "print_size": 1.0, "tint": Color(0.46, 0.36, 0.30), "stain": 0.9, "weave": 1.8, "fade": 0.05, "dusty": 0.45})
		&"webs":
			m = Mats._shader_mat(WEB, {"web_tex": _tex("web.png")})
		&"tumbler":
			m = Mats._shader_mat(GLASS, {})
		&"keepsakes":
			m = Mats._shader_mat(Mats.MODEL, {"albedo_tex": _tex("keepsakes_diff.jpg"), "normal_tex": _tex("keepsakes_nor_gl.jpg"), "arm_tex": _tex("keepsakes_arm.jpg"), "roughness": 1.0, "metallic": 1.0, "tint": Color(0.74, 0.715, 0.655)})
		&"frame":
			m = Mats._shader_mat(Mats.MODEL, {"albedo_tex": _tex("frame_diff.jpg"), "normal_tex": _tex("frame_nor_gl.jpg"), "arm_tex": _tex("frame_arm.jpg"), "roughness": 1.0, "metallic": 0.0, "tint": Color(0.60, 0.57, 0.49)})
		&"scar":
			m = Mats._shader_mat(MARK, {"albedo_tex": _tex("scar_diff.png"), "normal_tex": _tex("scar_nor_gl.png")})
		&"shade":
			m = Mats._shader_mat(SHADE, {"patch_only": false, "shade_tex": _tex("shade.png")})
		&"patch":
			m = Mats._shader_mat(SHADE, {})
		_:
			push_warning("No bedroom material called " + id)
			m = Mats.flat(Color(1, 0, 1))
	_mats[id] = m
	return m


## A soft dark patch under something that can be moved. It is there while the thing
## lies still, and gone as soon as it is picked up or pushed.
static func ground(l: Loose, spread: float = 1.35) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "Shade"
	var plane := PlaneMesh.new()
	plane.size = Vector2(l.size.x, l.size.z) * spread + Vector2.ONE * 0.05
	mi.mesh = plane
	mi.material_override = mat(&"patch")
	mi.position.y = -l.size.y * 0.5 + 0.003
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.layers = Building.MOVING_LAYER
	mi.visibility_range_end = SMALL_SIGHT
	l.add_child(mi)
	l.sleeping_state_changed.connect(func() -> void: mi.visible = l.sleeping)
