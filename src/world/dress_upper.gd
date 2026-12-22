class_name DressUpper
extends RefCounted
## The upper hall where the roof came down and went on through the floor, and the
## stairs that lead up to it. Modelled in tools/models/upper.py; the towers beyond the
## roof in tools/models/upper_towers.py. The torn slab as it is seen from the corridor
## belongs to hero_ceiling.gd: this lies on top of it and finishes the view upwards.

const STONE := preload("res://src/shaders/upper_stone.gdshader")
const WOOD := preload("res://src/shaders/upper_wood.gdshader")
const IRON := preload("res://src/shaders/upper_iron.gdshader")
## Stones in paste: made for the ceiling downstairs and shared with it.
const BROKEN := "res://assets/models/own/corridor/broken_concrete_%s.jpg"


static func dress(b: Building) -> void:
	var mats := materials()
	_drop_flat(b)
	Hero.place(b, "upper", "floor", mats, &"upper", [&"floor"])
	Hero.place(b, "upper", "lid", mats, &"upper", [&"ceiling"])
	Hero.place(b, "upper", "rubble", mats, &"upper")
	b._zone = &"upper"


static func stairs(b: Building) -> void:
	Hero.place(b, "upper", "stairs", materials(true), &"stairs")
	b._zone = &"stairs"


## By the names they have in Blender.
static func materials(steps := false) -> Dictionary:
	var stone := {
		"base_albedo": Mats.tex("grey_plaster_02", "diff"), "base_normal": Mats.tex("grey_plaster_02", "nor_gl"),
		"skin_albedo": Mats.tex("worn_mossy_plasterwall", "diff"), "skin_normal": Mats.tex("worn_mossy_plasterwall", "nor_gl"),
		"broken_albedo": _broken("diff"), "broken_normal": _broken("nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")}
	if steps:
		stone["tread"] = 1.0
	return {
		"stone": Mats._shader_mat(STONE, stone),
		"wood": Mats._shader_mat(WOOD, {
			"plank_albedo": Mats.tex("weathered_brown_planks", "diff"), "plank_normal": Mats.tex("weathered_brown_planks", "nor_gl"),
			"paint_albedo": Mats.tex("wood_peeling_paint_weathered", "diff"), "moss_albedo": Mats.tex("concrete_moss", "diff")}),
		"iron": Mats._shader_mat(IRON, {
			"rust_albedo": Mats.tex("rusty_metal_sheet", "diff"), "rust_normal": Mats.tex("rusty_metal_sheet", "nor_gl")}),
	}


static func _broken(map: String) -> Texture2D:
	var path := BROKEN % map
	return load(path) if ResourceLoader.exists(path) else Mats.tex("grey_plaster_02", map)


## Without a bake the flat boxes are also what is drawn. They stay for collisions,
## sound and the light, but nobody should see them through the cracks.
static func _drop_flat(b: Building) -> void:
	if b.for_baking:
		return
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var hi: Vector3 = s.b
		var mi := s.mesh as MeshInstance3D
		var here := hi.x < 10.3 and hi.z < 8.2 and not (hi.x < 6.1 and hi.z < 4.7)      # the ward's own stay
		if here and ((is_equal_approx(hi.y, Building.UP) and lo.y > Building.H + 0.07) or lo.y >= Building.TOP):
			mi.visible = false
