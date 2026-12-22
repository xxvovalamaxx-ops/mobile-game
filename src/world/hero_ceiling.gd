class_name HeroCeiling
extends RefCounted
## The corridor's lid: sagging plaster, the two holes, the beams, and all that is
## fixed up there (pipes, fittings, cables, the torn doorway at the far end).
## Modelled in tools/models/corridor_ceiling.py; everything here only places it.

const CERAMIC := preload("res://src/shaders/hero_ceiling.gdshader")
const SERVICES := preload("res://src/shaders/hero_services.gdshader")
const HAZE := preload("res://src/shaders/hero_haze.gdshader")
const MARKS := preload("res://assets/models/own/corridor/ceiling_marks.png")

## Closer than this to the middle of a stretch of ceiling, its full detail is drawn.
const NEAR := 5.6

## The second hole, where the daylight gets in: middle, and size along x and z.
const SKY_AT := Vector3(6.99, 3.125, 6.6)
const SKY_SIZE := Vector2(1.02, 1.12)
const SKY_POWER := 5.0
## The way out you cannot take: middle of the opening, and its width and height.
const DOOR_AT := Vector3(15.857, 1.2, 6.75)
const DOOR_SIZE := Vector2(1.5, 2.5)


static func build(b: Building) -> void:
	_forget_far_window(b)
	var plaster := Mats._shader_mat(CERAMIC, {
		"base_albedo": Mats.tex("grey_plaster_02", "diff"), "base_normal": Mats.tex("grey_plaster_02", "nor_gl"),
		"skin_albedo": Mats.tex("worn_mossy_plasterwall", "diff"), "skin_normal": Mats.tex("worn_mossy_plasterwall", "nor_gl"),
		"moss_albedo": Mats.tex("concrete_moss", "diff"), "marks_tex": MARKS,
		"tint": Color(0.80, 0.78, 0.70), "skin_tint": Color(1.0, 0.98, 0.88), "sky_power": SKY_POWER})
	var timber := Mats._shader_mat(CERAMIC, {
		"base_albedo": Mats.tex("weathered_brown_planks", "diff"), "base_normal": Mats.tex("weathered_brown_planks", "nor_gl"),
		"skin_albedo": Mats.tex("weathered_brown_planks", "diff"), "skin_normal": Mats.tex("weathered_brown_planks", "nor_gl"),
		"timber": true, "tint": Color(0.95, 0.88, 0.78), "sky_power": SKY_POWER})
	var metal := Mats._shader_mat(SERVICES, {
		"rust_albedo": Mats.tex("rusty_metal_sheet", "diff"), "rust_normal": Mats.tex("rusty_metal_sheet", "nor_gl")})
	var mats := {"plaster": plaster, "timber": timber, "metal": metal}
	for mi in Hero.place(b, "corridor", "ceiling", mats, &"corridor", [&"ceiling"]):
		if String(mi.name).ends_with("_near"):
			mi.visibility_range_end = NEAR
			mi.visibility_range_end_margin = 0.4
		else:
			mi.visibility_range_begin = NEAR
			mi.visibility_range_begin_margin = 0.4
	Hero.place(b, "corridor", "services", mats)
	_outdoors(b)


## The boarded window at the far end stays on the light bake's list, since that is
## where the light comes from, but nobody sees it: the torn doorway stands there now.
static func _forget_far_window(b: Building) -> void:
	b._zone = &"far_window"
	b._window(Vector3(15.895, 1.7, 6.75), Vector3.LEFT, 1.2, 1.3, 2.6, false)
	for key: Array in b._trims.keys():
		if key[0] == &"far_window":
			b._trims.erase(key)
	for n: Node in (b._zones[&"far_window"] as Node3D).get_children():
		if not n is Light3D:
			n.free()
	b._zone = &"corridor"


static func _card(b: Building, mat: Material, size: Vector2, xf: Transform3D) -> void:
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = size
	mi.mesh = quad
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # which also hides it from the light bake
	mi.transform = xf
	b._put(mi)


## The sky over the second hole and the dust it lights; the mist beyond the doorway.
static func _outdoors(b: Building) -> void:
	b._zone = &"corridor"
	var down := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)
	var back := Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT)
	_card(b, Mats._shader_mat(HAZE, {"sky": true, "mist": Color(0.86, 0.95, 0.96), "power": 1.5}), SKY_SIZE, Transform3D(down, SKY_AT))
	_card(b, Mats._shader_mat(HAZE, {"middle": DOOR_AT.z}), DOOR_SIZE, Transform3D(back, DOOR_AT))
	# One sheet of lit dust under the hole, one spilling in through the doorway.
	var dust := {"slats": 0.0, "strength": 0.10, "color": Color(0.62, 0.74, 0.76)}
	_card(b, Mats._shader_mat(Mats.SHAFT, dust), Vector2(1.5, 2.0), Transform3D(back, Vector3(6.99, 2.02, 6.62)))
	dust = {"slats": 0.0, "strength": 0.07, "color": Color(0.45, 0.58, 0.64)}
	_card(b, Mats._shader_mat(Mats.SHAFT, dust), Vector2(2.1, 2.6), Transform3D(back, Vector3(15.3, 1.25, 6.75)))
