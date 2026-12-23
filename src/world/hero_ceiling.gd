class_name HeroCeiling
extends RefCounted
## The corridor's lid: sagging plaster on laths, the beams, the hole where the slab
## came down and the larger one in the roof above it, and all that is fixed up there
## (pipes, fittings, cables, roots, the torn doorway at the far end).
## Modelled in tools/models/corridor_ceiling.py; everything here only places it.

const LID := preload("res://src/shaders/hero_ceiling.gdshader")
const SERVICES := preload("res://src/shaders/hero_services.gdshader")
const SKYLINE := preload("res://src/shaders/hero_skyline.gdshader")
const MARKS := preload("res://assets/models/own/corridor/ceiling_marks.png")
const BROKEN := preload("res://assets/models/own/corridor/broken_concrete_diff.jpg")
const BROKEN_N := preload("res://assets/models/own/corridor/broken_concrete_nor_gl.jpg")

## Closer than this to the middle of a thing, its full detail is drawn.
const NEAR := 3.6
## How bright the sky is on the broken edges until the light is baked.
const SKY_POWER := 2.6
## The opening of the far doorway in the wall behind the torn plaster.
const DOORWAY := AABB(Vector3(15.95, -0.1, 5.5), Vector3(0.20, 2.35, 1.6))
## The wing beyond it is drawn whole from closer than this to its middle: some six metres from the doorway.
const WING_NEAR := 7.4


static func build(b: Building) -> void:
	_clear_flat(b)
	_forget_far_window(b)
	var mats := materials()
	for mi in Hero.place(b, "corridor", "ceiling", mats, &"corridor", [&"ceiling"]):
		if String(mi.name).begins_with("lid"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_plain_shadows(b)
	var fixed := Hero.place(b, "corridor", "services", mats)
	_by_distance(fixed)
	# The plaster round the far doorway is a wall's, greener and damper than the ceiling's.
	var wall := _plaster({"tint": Color(0.68, 0.70, 0.62), "skin_tint": Color(0.80, 0.815, 0.72)})
	for mi in fixed:
		for i in mi.mesh.get_surface_count():
			if String(mi.name).begins_with("way_out") and mi.get_surface_override_material(i) == mats["plaster"]:
				mi.set_surface_override_material(i, wall)
	_outdoors(b)
	_wing(b)
	b._zone = &"corridor"


## The rim of the hole in the roof and the skyline above it: the stand-in from before the
## upper hall had its own (dress_upper.gd). Nothing calls it now.
static func roof(b: Building) -> void:
	var mats := materials()
	mats["plaster"] = _plaster({"sky_at": Vector3(7.9, 9.4, 6.3), "sky_half": Vector2(3.0, 3.0), "opening": Vector4(7.9, 6.3, 1.0, 1.0)})
	_by_distance(Hero.place(b, "corridor", "roof", mats, &"upper"))
	b._zone = &"upper"
	var hole := Building.COLLAPSE_ROOF
	var down := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)
	_card(b, Mats._shader_mat(SKYLINE, {}), hole.size + Vector2(0.5, 0.5), Transform3D(down, Vector3(hole.get_center().x, Building.TOP + 0.24, hole.get_center().y)))


## The kitchen, the exam room and the ward have the same ceiling, made by the same hands
## (room_ceilings.py): a level lid in place of the flat one, the plates of paint that hang off
## it, and the steel where the slab has burst. `lid`: x, z, length and width of its map of
## stains. The ward's hangs just `under` the flat one, which is the roof of the rooms next door too.
static func room(b: Building, set_name: String, zone: StringName, lid: Vector4, under: bool = false) -> void:
	var mats := {"plaster": _plaster({"marks_tex": load("res://assets/models/own/%s/lid_marks.png" % set_name), "lid": lid, "sky_power": 0.0}), "timber": materials()["timber"]}
	(mats["timber"] as ShaderMaterial).set_shader_parameter(&"sky_power", 0.0)
	var stands_for: Array[StringName] = []
	if not under:
		_only_tops(b, Rect2(lid.x, lid.y, lid.z, lid.w))
		stands_for = [&"ceiling"]
	var flake: ShaderMaterial = (mats["plaster"] as ShaderMaterial).duplicate()
	flake.set_shader_parameter(&"loose", true)
	for mi in Hero.place(b, set_name, "ceiling" if under else "lid", mats, zone, stands_for) + Hero.place(b, set_name, "flakes", {"metal": materials()["metal"], "": flake}, zone):
		mi.lod_bias = 0.6 if under else 0.25      # seen from 1.3 m at the nearest, and flat: the simpler versions come early, but the ward's is all one piece
		if String(mi.name).begins_with("lid"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # nothing stands behind it


static func _plaster(more: Dictionary = {}) -> ShaderMaterial:
	var p := {
		"base_albedo": Mats.tex("grey_plaster_02", "diff"), "base_normal": Mats.tex("grey_plaster_02", "nor_gl"),
		"skin_albedo": Mats.tex("worn_mossy_plasterwall", "diff"), "skin_normal": Mats.tex("worn_mossy_plasterwall", "nor_gl"),
		"moss_albedo": Mats.tex("concrete_moss", "diff"), "marks_tex": MARKS, "broken_albedo": BROKEN, "broken_normal": BROKEN_N,
		"tint": Color(0.74, 0.745, 0.70), "skin_tint": Color(0.92, 0.915, 0.84), "sky_power": SKY_POWER}
	p.merge(more, true)
	return Mats._shader_mat(LID, p)


## By the names they have in Blender.
static func materials() -> Dictionary:
	return {
		"plaster": _plaster(),
		"timber": Mats._shader_mat(LID, {
			"base_albedo": Mats.tex("weathered_brown_planks", "diff"), "base_normal": Mats.tex("weathered_brown_planks", "nor_gl"),
			"skin_albedo": Mats.tex("weathered_brown_planks", "diff"), "skin_normal": Mats.tex("weathered_brown_planks", "nor_gl"),
			"timber": true, "tint": Color(0.88, 0.86, 0.80), "sky_power": SKY_POWER}),
		"metal": Mats._shader_mat(SERVICES, {
			"rust_albedo": Mats.tex("rusty_metal_sheet", "diff"), "rust_normal": Mats.tex("rusty_metal_sheet", "nor_gl")}),
	}


## Things modelled twice, "_near" and "_far", take turns. Neither throws a shadow: a hidden
## copy of the light one does that at any distance, and it is the one the light bake sees.
static func _by_distance(made: Array[MeshInstance3D]) -> void:
	for mi in made:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if String(mi.name).ends_with("_near"):
			mi.visibility_range_end = NEAR
			mi.visibility_range_end_margin = 0.3
			continue
		var shade := MeshInstance3D.new()
		shade.mesh = mi.mesh
		shade.transform = mi.transform
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		for i in mi.mesh.get_surface_count():
			shade.set_surface_override_material(i, mi.get_surface_override_material(i))
		mi.add_sibling(shade)
		mi.visibility_range_begin = NEAR
		mi.visibility_range_begin_margin = 0.3


## What keeps the torch from shining through the beams and the slab: a few boxes inside
## them, never drawn, instead of thirty thousand triangles of plaster drawn twice.
static func _plain_shadows(b: Building) -> void:
	var hole := Building.COLLAPSE.grow(0.02)
	var boxes: Array[AABB] = [
		AABB(Vector3(0.0, 3.125, 4.6), Vector3(hole.position.x, 0.06, 3.4)), AABB(Vector3(hole.end.x, 3.125, 4.6), Vector3(16.0 - hole.end.x, 0.06, 3.4)),
		AABB(Vector3(hole.position.x, 3.125, 4.6), Vector3(hole.size.x, 0.06, hole.position.y - 4.6)), AABB(Vector3(hole.position.x, 3.125, hole.end.y), Vector3(hole.size.x, 0.06, 8.0 - hole.end.y))]
	for x: float in [1.6, 6.0, 10.0, 14.15]:
		boxes.append(AABB(Vector3(x - 0.12, 2.745, 4.7), Vector3(0.24, 0.38, 3.2)))
	b._zone = &"corridor"
	for box in boxes:
		var mi := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = box.size
		mi.mesh = mesh
		mi.material_override = Mats.get_mat(&"concrete")
		mi.position = box.get_center()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b._put(mi)


## The flat boxes stay for collisions, sound and the light bake, but without a bake
## they are also what is drawn, and a flat ceiling would show through every crack.
static func _clear_flat(b: Building) -> void:
	_only_tops(b, Rect2(-0.2, 4.4, 16.4, 3.8))
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		var mi := s.mesh as MeshInstance3D
		var in_corridor := lo.x > -0.2 and hi.x < 16.2 and lo.z >= 4.4 and hi.z <= 8.2
		if in_corridor and is_equal_approx(lo.y, 2.7):
			mi.mesh = null            # a beam: ours covers all of it


## The slab over a room (x, z): only its top is left of it, the floor upstairs.
static func _only_tops(b: Building, over: Rect2) -> void:
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		if lo.y > 2.95 and hi.y < 3.3 and over.encloses(Rect2(lo.x, lo.z, hi.x - lo.x, hi.z - lo.z)):
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			var half := (hi - lo) * 0.5
			for c: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
				st.set_normal(Vector3.UP)
				st.add_vertex(Vector3(c.x * half.x, half.y, c.y * half.z))
			(s.mesh as MeshInstance3D).mesh = st.commit()


## The boarded window at the far end stays on the light bake's list, since that is
## where the light comes from, but nobody sees it: the torn doorway stands there now.
static func _forget_far_window(b: Building) -> void:
	b._zone = &"far_window"
	b._window(Vector3(15.895, 1.7, 6.3), Vector3.LEFT, 1.2, 1.3, 2.6, false)
	for key: Array in b._trims.keys():
		if key[0] == &"far_window":
			b._trims.erase(key)
	for n: Node in (b._zones[&"far_window"] as Node3D).get_children():
		if not n is Light3D:
			n.free()


static func _card(b: Building, mat: Material, size: Vector2, xf: Transform3D) -> void:
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = size
	mi.mesh = quad
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # which also hides it from the light bake
	mi.transform = xf
	b._put(mi)


## The dust the sky lights up under the hole.
static func _outdoors(b: Building) -> void:
	var back := Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT)
	b._zone = &"corridor"
	var hole := Building.COLLAPSE.get_center()
	_card(b, Mats._shader_mat(Mats.SHAFT, {"slats": 0.0, "strength": 0.05, "color": Color(0.70, 0.80, 0.82)}), Vector2(1.5, 3.1), Transform3D(back, Vector3(hole.x, 1.55, hole.y)))


## Beyond the far doorway the corridor went on, and that wing has come down (tools/models/corridor_wing.py).
## Its bare bulk throws the shadows, in one draw: near or far, for a shadow knows no distances.
static func _wing(b: Building) -> void:
	if b.for_baking:
		return
	var mats := materials()
	mats["plaster"] = _plaster({"tint": Color(0.68, 0.70, 0.62), "skin_tint": Color(0.80, 0.815, 0.72)})
	for key: String in mats:
		(mats[key] as ShaderMaterial).set_shader_parameter(&"buried", true)
	for mi in Hero.place(b, "corridor", "wing", mats):
		if String(mi.name).ends_with("_shade"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			mi.material_override = Mats.get_mat(&"concrete")
			continue
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if String(mi.name).ends_with("_near"):
			mi.visibility_range_end = WING_NEAR
		else:
			mi.visibility_range_begin = WING_NEAR


## So nothing flat may stand in that doorway any more, neither to be seen nor to stop the torch: the
## filler that closed it and the outer wall behind it. Their colliders and the light bake keep them.
## Called when the walls have got their light, for that hands them their meshes anew.
static func open_far_end(b: Building) -> void:
	if b.for_baking:
		return
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		if lo.x > 15.85 and lo.y < 0.1 and lo.z >= 4.4 and hi.z <= 8.2 and is_instance_valid(s.mesh):
			(s.mesh as MeshInstance3D).mesh = null
	for mi in b.hero_meshes:
		if String(mi.get_meta(&"hero")) == "corridor_walls_fillers":
			mi.mesh = _without(mi.mesh, mi.transform, DOORWAY)


## A mesh less the triangles that lie wholly inside `gap`.
static func _without(mesh: Mesh, xf: Transform3D, gap: AABB) -> ArrayMesh:
	var out := ArrayMesh.new()
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var from: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var kept := PackedInt32Array()
		for t in range(0, from.size(), 3):
			if not (gap.has_point(xf * at[from[t]]) and gap.has_point(xf * at[from[t + 1]]) and gap.has_point(xf * at[from[t + 2]])):
				kept.append_array([from[t], from[t + 1], from[t + 2]])
		arrays[Mesh.ARRAY_INDEX] = kept
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.surface_set_material(i, mesh.surface_get_material(i))
	return out
