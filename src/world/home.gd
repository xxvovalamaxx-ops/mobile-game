class_name Home
extends RefCounted
## Our own household models (tools/models/living_*.py) and how to place them:
## boxes, furniture, clothes, tableware. Any room may use them.
##
## A set is one GLB holding many pieces that share one set of baked maps:
##   Home.part("living/wood", "chair_a")        one piece, ready to add
##   Home.build("cardboard_box/cardboard_box", ["open", "packing"])

const OWN := "res://assets/models/own/"
const SKIN := preload("res://src/shaders/home.gdshader")
const LACE := preload("res://src/shaders/lace.gdshader")
const LINEN := preload("res://src/shaders/linen.gdshader")
const SHEER := preload("res://src/shaders/lace_sheer.gdshader")
const MARK := preload("res://src/shaders/soft_mark.gdshader")

## What the fine grain over each atlas is, how often it repeats, how deep it goes.
const FINE := {
	"cardboard_box/cardboard_box": ["detail_grain", 13.0, 0.8], "living/case": ["detail_grain", 12.0, 0.6], "living/sofa": ["detail_weave", 54.0, 0.45],
	"living/worn": ["detail_weave", 18.0, 0.9], "living/wood": ["detail_grain", 12.0, 0.45], "living/things": ["detail_grain", 12.0, 0.3], "living/prints": ["detail_grain", 9.0, 0.5], "living/rug": ["detail_weave", 30.0, 0.5], "living/hall": ["detail_grain", 12.0, 0.4], "living/still": ["detail_grain", 18.0, 0.4],
}
## How much of its painted brightness each set keeps: enamel, china and cream wool burn out under
## the torch at arm's length if they are as light as they were when new. The rest is dust.
const TONE := {
	"fridge/fridge_body": 0.40, "fridge/fridge_door": 0.40, "living/worn": 0.46, "living/things": 0.52, "living/wood": 0.70, "living/case": 0.60, "living/hall": 0.66, "living/still": 0.72, "living/rug": 0.80,
	"living/sofa": 0.95, "living/prints": 0.70, "cardboard_box/cardboard_box": 0.72,
}
## Cells of living/prints (tools/models/living_prints.py): x, y, w, h of 1024.
const CELLS := {
	&"landscape": Rect2(0, 0, 512, 384), &"ancestor": Rect2(512, 0, 256, 320), &"family": Rect2(768, 0, 256, 192), &"children": Rect2(768, 192, 192, 192),
	&"drawing": Rect2(0, 384, 320, 256), &"map": Rect2(320, 384, 448, 320), &"news": Rect2(768, 384, 256, 320), &"dial": Rect2(512, 704, 256, 96),
	&"wedding": Rect2(0, 832, 160, 192), &"house": Rect2(160, 832, 144, 176),
}

static var _pieces: Dictionary = {}     # "set/piece" -> Mesh
static var _mats: Dictionary = {}


static func piece(set_name: String, id: String) -> Mesh:
	var key := set_name + "/" + id
	if not _pieces.has(key):
		var root := (load(OWN + set_name + ".glb") as PackedScene).instantiate()
		for n in root.find_children("*", "MeshInstance3D", true, false):
			_pieces[set_name + "/" + String(n.name)] = (n as MeshInstance3D).mesh
		root.free()
	return _pieces.get(key)


static func skin(set_name: String) -> ShaderMaterial:
	if _mats.has(set_name):
		return _mats[set_name]
	var m := ShaderMaterial.new()
	m.shader = SKIN
	var maps := OWN + set_name
	m.set_shader_parameter(&"albedo_tex", load(maps + "_diff_1k.jpg"))
	if ResourceLoader.exists(maps + "_nor_gl_1k.jpg"):
		m.set_shader_parameter(&"normal_tex", load(maps + "_nor_gl_1k.jpg"))
		m.set_shader_parameter(&"arm_tex", load(maps + "_arm_1k.jpg"))
	else:
		m.set_shader_parameter(&"arm_tex", _plain(Color(1.0, 0.8, 0.0)))
	var tone := float(TONE.get(set_name, 1.0))
	m.set_shader_parameter(&"tint", (Color(tone, tone * 0.93, tone * 0.78) if set_name.begins_with("fridge") else Color(tone, tone, tone)).linear_to_srgb())
	var fine: Array = FINE.get(set_name, ["detail_grain", 12.0, 0.4])
	m.set_shader_parameter(&"detail_tex", load(OWN + "living/%s.png" % fine[0]))
	m.set_shader_parameter(&"detail_repeats", fine[1])
	m.set_shader_parameter(&"detail", fine[2])
	_mats[set_name] = m
	return m


static func _plain(color: Color) -> ImageTexture:
	var img := Image.create(4, 4, false, Image.FORMAT_RGB8)
	img.fill(color)
	return ImageTexture.create_from_image(img)


static func part(set_name: String, id: String, mat: Material = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = id
	mi.mesh = piece(set_name, id)
	mi.material_override = mat if mat != null else skin(set_name)
	return mi


## Several pieces of one set as one visual, its base at the origin.
static func build(set_name: String, ids: Array) -> Node3D:
	var holder := Node3D.new()
	holder.name = "_".join(PackedStringArray(ids))
	for id: String in ids:
		holder.add_child(part(set_name, id))
	return holder


## A picture from the prints atlas, facing +z, its middle at the origin.
static func print_of(cell: StringName, size: Vector2, bow: float = 0.0) -> MeshInstance3D:
	var key := "print %s %v %.3f" % [cell, size, bow]
	if not _pieces.has(key):
		var r: Rect2 = CELLS[cell]
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var steps := 8 if bow != 0.0 else 1
		for i in steps:
			for c: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
				var u := (i + c.x) / steps
				st.set_uv(Vector2(r.position.x + 1.0 + u * (r.size.x - 2.0), r.end.y - 1.0 - c.y * (r.size.y - 2.0)) / 1024.0)
				st.add_vertex(Vector3((u - 0.5) * size.x, (c.y - 0.5) * size.y, bow * (4.0 * (u - 0.5) * (u - 0.5) + 0.5 * absf(c.y - 0.5) * u)))
		st.index()
		st.generate_normals()
		st.generate_tangents()
		_pieces[key] = st.commit()
	var mi := MeshInstance3D.new()
	mi.name = "Print"
	mi.mesh = _pieces[key]
	mi.material_override = skin("living/prints")
	return mi


## Lace cloth; `sway` in metres makes it a curtain.
static func lace(id: String, sway: float = 0.0, rot: float = 0.45) -> MeshInstance3D:
	var key := "lace %.3f %.2f" % [sway, rot]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = SHEER if sway > 0.0 else LACE
		m.set_shader_parameter(&"field_tex", load(OWN + "living/lace_field.png"))
		m.set_shader_parameter(&"edge_tex", load(OWN + "living/lace_edge.png"))
		m.set_shader_parameter(&"noise_tex", Mats.noise())
		m.set_shader_parameter(&"sway", sway)
		m.set_shader_parameter(&"rot", rot)
		_mats[key] = m
	return part("living/lace", id, _mats[key])


## The long curtains: linen, thick enough to throw a shadow, thin enough to glow when the sun stands behind it.
static func drape(id: String) -> MeshInstance3D:
	if not _mats.has("lace linen"):
		var m := ShaderMaterial.new()
		m.shader = LINEN
		m.set_shader_parameter(&"noise_tex", Mats.noise())
		m.set_shader_parameter(&"weave_tex", load(OWN + "living/detail_weave.png"))
		_mats["lace linen"] = m
	var mi := part("living/lace", id, _mats["lace linen"])
	mi.lod_bias = 1.5
	return mi


## Curtains answer the same gusts as the leaves.
static func set_wind(amount: float) -> void:
	for key: String in _mats:
		if key.begins_with("lace"):
			(_mats[key] as ShaderMaterial).set_shader_parameter(&"gust", amount)


## Old glass with dust on it: a tumbler, a pane.
static func glass(dirt: float = 0.3) -> StandardMaterial3D:
	var key := "glass %.2f" % dirt
	if not _mats.has(key):
		var g := StandardMaterial3D.new()
		g.albedo_color = Color(0.5, 0.52, 0.46, dirt)
		g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		g.roughness = 0.16
		g.metallic_specular = 0.7
		g.cull_mode = BaseMaterial3D.CULL_DISABLED
		_mats[key] = g
	return _mats[key]


## What an item looks like in the hand, on the table and in the air (Items.build_visual).
static func item(id: String) -> Node3D:
	var root := Node3D.new()
	root.name = id
	match id:
		"suitcase":
			root.add_child(part("living/case", "base"))
			var lid := part("living/case", "lid")
			lid.position = Vector3(0, 0.135, -0.215)
			root.add_child(lid)
		"radio":
			root.add_child(part("living/things", "radio"))
			var dial := print_of(&"dial", Vector2(0.222, 0.058))
			dial.position = Vector3(0, 0.0678, 0.0818)
			root.add_child(dial)
		"family_photo":
			var photo := print_of(&"family", Vector2(0.15, 0.1125), 0.006)
			photo.rotation.x = -PI * 0.5
			photo.position.y = 0.002
			root.add_child(photo)
		"road_map":
			var sheet := print_of(&"map", Vector2(0.42, 0.30), 0.010)
			sheet.rotation.x = -PI * 0.5
			sheet.position.y = 0.003
			root.add_child(sheet)
		"child_scarf":
			root.add_child(part("living/worn", "small_scarf"))
		"rabbit":
			root.add_child(part("living/worn", "rabbit"))
		"coat_man", "coat_woman", "coat_boy", "scarf":
			# Modelled hanging from the hook; as a thing in the world it stands on its hem.
			var worn := part("living/worn", id)
			worn.position.y = -worn.mesh.get_aabb().position.y
			root.add_child(worn)
		"plate_stack":
			for i in 4:
				var one := part("living/things", "plate")
				one.position = Vector3(0.002 * (i % 2), 0.0092 * i, -0.0015 * (i % 3))
				one.rotation.y = i * 1.9
				root.add_child(one)
		"tumbler":
			root.add_child(part("living/things", "tumbler", glass(0.36)))
		_:
			root.add_child(part("living/things", id))
	return root


# ---------------------------------------------------------------- marks

## Soft rectangles on floors and walls, all in one draw call.
class Marks extends MultiMeshInstance3D:
	const FAR := Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), Vector3(0, -50, 0))
	var _list: Array = []               # [Transform3D, Color, Color] until built
	var _under: Array = []              # [Loose, index, size, floor height, strength]

	## Lies on the surface whose normal is `up`; `size` in metres.
	func add(at: Vector3, up: Vector3, size: Vector2, color: Color, soft: float, lit: bool, turn: float = 0.0) -> int:
		var side := Vector3.RIGHT if absf(up.y) > 0.9 else Vector3.UP.cross(up).normalized()
		var basis := Basis(side, up.cross(side).normalized(), up).rotated(up, turn)
		_list.append([Transform3D(basis.scaled_local(Vector3(size.x, size.y, 1.0)), at + up * 0.0025), color, Color(soft, 1.0 if lit else 0.0, 0.0)])
		return _list.size() - 1

	## The shade under something that can be moved. It goes when the thing goes,
	## and is back where it comes to rest if that is on the same floor.
	func under(l: Loose, floor_y: float, strength: float = 0.62, grow: float = 1.35) -> void:
		var i := add(l.position, Vector3.UP, Vector2.ONE, Color(0, 0, 0, strength), 0.75, false)
		_under.append([l, i, l.size, floor_y, grow])

	func build() -> void:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		var quad := QuadMesh.new()
		quad.size = Vector2.ONE
		mm.mesh = quad
		mm.instance_count = _list.size()
		for i in _list.size():
			mm.set_instance_transform(i, _list[i][0])
			mm.set_instance_color(i, _list[i][1])
			mm.set_instance_custom_data(i, _list[i][2])
		multimesh = mm
		var m := ShaderMaterial.new()
		m.shader = MARK
		m.set_shader_parameter(&"noise_tex", Mats.noise())
		material_override = m
		cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Rooms are far smaller than this, and things carry their shade about.
		custom_aabb = AABB(Vector3(8, 3, 4), Vector3(9, 4, 11))
		for u: Array in _under:
			_place(u)
			(u[0] as Loose).sleeping_state_changed.connect(_place.bind(u))
			(u[0] as Loose).tree_exiting.connect(_gone.bind(u))

	func _gone(u: Array) -> void:
		multimesh.set_instance_transform(u[1], FAR)

	func _place(u: Array) -> void:
		var l := u[0] as Loose
		if not is_instance_valid(l) or not l.sleeping:
			_gone(u)
			return
		var b := l.transform.basis
		var half: Vector3 = (u[2] as Vector3) * 0.5
		var reach := Vector3(absf(b.x.x) * half.x + absf(b.y.x) * half.y + absf(b.z.x) * half.z, absf(b.x.y) * half.x + absf(b.y.y) * half.y + absf(b.z.y) * half.z,
			absf(b.x.z) * half.x + absf(b.y.z) * half.y + absf(b.z.z) * half.z)
		if absf(l.position.y - reach.y - float(u[3])) > 0.05:
			_gone(u)
			return
		# Upright, it can turn with the thing; tipped over, the box round it will do.
		var turn := 0.0
		var size := Vector2(reach.x, reach.z)
		if b.y.y > 0.95:
			turn = b.get_euler().y
			size = Vector2(half.x, half.z)
		size = size * 2.0 * float(u[4]) + Vector2.ONE * 0.03
		var flat := Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP).rotated(Vector3.UP, turn)
		multimesh.set_instance_transform(u[1], Transform3D(flat.scaled_local(Vector3(size.x, size.y, 1.0)), Vector3(l.position.x, float(u[3]) + 0.0025, l.position.z)))
