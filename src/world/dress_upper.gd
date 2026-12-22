class_name DressUpper
extends RefCounted
## The upper hall where the roof came down and went on through the floor, and the
## stairs that lead up to it. Modelled in tools/models/upper.py; the towers beyond the
## roof in tools/models/upper_towers.py. The torn slab as it is seen from the corridor
## belongs to hero_ceiling.gd: this lies on top of it and finishes the view upwards.

const STONE := preload("res://src/shaders/upper_stone.gdshader")
const WOOD := preload("res://src/shaders/upper_wood.gdshader")
const IRON := preload("res://src/shaders/upper_iron.gdshader")
const TOWERS := preload("res://src/shaders/upper_towers.gdshader")
const RAIN := preload("res://src/shaders/upper_rain.gdshader")
const OPENING := Vector2(8.22, 6.30)      ## Middle of the hole in the roof as it is modelled, wider than the cut in the shell.
## Stones in paste: made for the ceiling downstairs and shared with it.
const BROKEN := "res://assets/models/own/corridor/broken_concrete_%s.jpg"


const OWN := "res://assets/models/own/upper/%s"
const NEAR := 2.5            ## Metres from the middle of a stretch of wall at which its fine mesh takes over.
## The well: rise per metre of z, z where the steps start, z where they end.
const CLIMB := Vector4(Building.UP / 4.25, 4.5, 0.25, 1.0)


static func dress(b: Building) -> void:
	var mats := materials()
	_walls(b, "walls_up", &"upper", wall_material("up", Building.UP))
	_quiet(Hero.place(b, "upper", "floor", mats, &"upper", [&"floor"]))
	_quiet(Hero.place(b, "upper", "lid", mats, &"upper", [&"ceiling"]), ["bars"])
	_quiet(Hero.place(b, "upper", "rubble", mats.merged({"stone": mats["rubble"]}, true), &"upper"), ["heaps"])
	_quiet(Hero.place(b, "upper", "radiator", mats, &"upper"))
	_casings(b)
	_under(b)
	_green(b)
	_sky(b)
	_rain(b)
	UpperIvy.build(b)
	_heaps(b, mats["rubble"])
	b._zone = &"upper"


## The flight, what is nailed to it, and the walls it climbs between.
static func stairs(b: Building) -> void:
	_drop_flat(b)
	_walls(b, "walls_low", &"stairs", wall_material("low", 0.0, CLIMB))
	_walls(b, "walls_well", &"stairs", wall_material("up", Building.UP))
	_quiet(Hero.place(b, "upper", "balcony", materials(), &"lobby"), ["railing"])
	_quiet(Hero.place(b, "upper", "stairs", materials(true), &"stairs"), ["grit", "guard"])
	_quiet(Hero.place(b, "upper", "nook", materials(), &"stairs", [&"ceiling"]))
	_quiet(Hero.place(b, "upper", "tiles", {"stone": tile_material()}, &"stairs", [&"floor"]))
	b._zone = &"stairs"


## The torch draws everything that casts a shadow a second time. What has nothing behind it to
## throw a shadow on does without; the flight borrows the shadow of sixteen plain boxes.
static func _quiet(placed: Array[MeshInstance3D], but: Array = []) -> void:
	for mi in placed:
		if mi.name == &"shade":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		elif not but.has(String(mi.name)):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The corridor's own joinery round the ward's door and the apartment's: the same men hung them all.
static func _casings(b: Building) -> void:
	var set_ := (load("res://assets/models/own/corridor/doors.glb") as PackedScene).instantiate()
	var mats := {"wood": HeroDoors.paint(false), "iron": HeroDoors.iron()}
	b._zone = &"upper"
	for c: Array in [["store", Vector3(13.05, 0, 4.6), Transform3D(Basis.from_scale(Vector3(1.2 / 1.1, 1, 1)), Vector3(3.0, Building.UP, 4.6))],
			["passage", Vector3(9.05, 0, 4.6), Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(10.2, Building.UP, 6.75))]]:
		var from := set_.find_child(c[0], true, false) as MeshInstance3D
		var mi := MeshInstance3D.new()
		mi.name = "casing_" + c[0]
		mi.mesh = from.mesh
		mi.transform = (c[2] as Transform3D) * Transform3D(Basis.IDENTITY, -(c[1] as Vector3))
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, mats[mi.mesh.surface_get_material(i).resource_name])
		b._put(mi)
	set_.free()


## The corridor is the heaviest room there is. From the hall it only shows through the hole, near the
## hole, and from the stairs through the door at their foot: so only what stands by those two is
## drawn, and from further off the hole is plain dark. True if any of it is to be drawn.
static func corridor_from(b: Building, room: StringName, p: Vector3) -> bool:
	var on := true
	var part := false
	if room == &"upper_hall":
		on = p.z < 0.9 or Vector2(p.x - 7.85, p.z - 6.3).length() < 3.9
		part = true
	elif room == &"stairs":
		part = p.y > 1.0
	if is_instance_valid(_dark):
		_dark.visible = not on
	if part != _spared:
		_spared = part
		if part:
			_away.clear()
			_coarse.clear()
			_shades.clear()
			for n in (b._zones[&"corridor"] as Node3D).find_children("*", "GeometryInstance3D", true, false):
				var g := n as GeometryInstance3D
				var box := g.global_transform * g.get_aabb()
				if not g.visible:
					continue
				_shades[g] = g.cast_shadow
				if box.end.x < 5.7 or box.position.x > 10.1 or g.visibility_range_end > 0.0:
					_away.append(g)          # out of sight, or a copy for noses held against it
				elif g.visibility_range_begin > 0.0:
					_coarse[g] = g.visibility_range_begin
		for g in _away:
			if is_instance_valid(g):
				(g as GeometryInstance3D).visible = not part
		for g: Variant in _shades:
			if is_instance_valid(g):       # nobody can tell a shadow down there from the dark
				(g as GeometryInstance3D).cast_shadow = _shades[g] if not part or _shades[g] == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for g: Variant in _coarse:
			if is_instance_valid(g):
				(g as GeometryInstance3D).visibility_range_begin = 0.0 if part else float(_coarse[g])
	if is_instance_valid(_gloom):
		_gloom.visible = not (b._zones[&"flat_hall"] as Node3D).visible
	return on


static var _away: Array = []         # what of the corridor is hidden while you are upstairs
static var _coarse: Dictionary = {}   # copies meant for a distance, and where they begin when you are down there
static var _shades: Dictionary = {}
static var _spared := false
static var _gloom: MeshInstance3D     # behind the apartment's door while the apartment is not drawn
static var _dark: MeshInstance3D


static func _under(b: Building) -> void:
	_dark = MeshInstance3D.new()
	var quad := PlaneMesh.new()
	quad.size = Vector2(1.9, 1.6)
	_dark.mesh = quad
	_dark.material_override = Mats.flat(Color(0.004, 0.005, 0.005), 1.0)
	_spared = false
	_away.clear()
	_dark.position = Vector3(7.85, Building.H - 0.05, 6.3)
	_dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_dark.visible = false
	b._zone = &"upper"
	b._put(_dark)
	_gloom = MeshInstance3D.new()
	var tall := QuadMesh.new()
	tall.size = Vector2(1.5, 2.3)
	_gloom.mesh = tall
	_gloom.material_override = _dark.material_override
	_gloom.transform = Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(10.42, Building.UP + 1.1, 6.75))
	_gloom.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(_gloom)


## The corridor's wall shader over our own two maps (tools/models/upper_walls.py).
static func wall_material(storey: String, foot: float, climb := Vector4.ZERO) -> ShaderMaterial:
	var m := HeroWalls.material()
	m.set_shader_parameter(&"mask_tex", load(OWN % "walls_%s_mask.png" % storey))
	m.set_shader_parameter(&"relief_tex", load(OWN % "walls_%s_relief.png" % storey))
	m.set_shader_parameter(&"foot", foot)
	m.set_shader_parameter(&"climb", climb)
	m.set_shader_parameter(&"verdure", 0.55)
	return m


## Every stretch is there twice, fine and coarse, and takes turns by distance (as in hero_walls.gd).
static func _walls(b: Building, file: String, room: StringName, mat: Material) -> void:
	var placed := Hero.place(b, "upper", file, {"walls": mat}, room, [&"wall"])
	var boxes := {}
	for mi in placed:
		var stretch := String(mi.name).trim_suffix("_far")
		boxes[stretch] = (boxes[stretch] as AABB).merge(mi.mesh.get_aabb()) if boxes.has(stretch) else mi.mesh.get_aabb()
	for mi in placed:
		var called := String(mi.name)
		mi.custom_aabb = boxes[called.trim_suffix("_far")]
		if called.ends_with("shade"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			continue
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if called.ends_with("_far"):
			mi.visibility_range_begin = NEAR
		elif boxes.has(called) and called.length() == 3:      # la0, not "skirting" or "fillers"
			mi.visibility_range_end = NEAR


## The sky over the torn roof, with the towers that stand round the clinic; and the light it lets down.
static func _sky(b: Building) -> void:
	b._zone = &"upper"
	var towers := Mats._shader_mat(TOWERS, {"towers": load(OWN % "towers.png")})
	HeroCeiling._card(b, towers, Vector2(4.4, 3.7), Transform3D(Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN), Vector3(OPENING.x, Building.TOP + 0.30, OPENING.y)))
	for yaw: float in [0.35, 0.35 + PI * 0.5]:
		HeroCeiling._card(b, Mats._shader_mat(Mats.SHAFT, {"slats": 0.0, "strength": 0.02, "color": Color(0.70, 0.80, 0.82)}), Vector2(2.7, 3.1),
			Transform3D(Basis(Vector3.UP, yaw), Vector3(OPENING.x, Building.UP + 1.55, OPENING.y)))


## Fifty years of rain still finds its way down: from the bars, the roots and the rim, to the boards
## or on through the second hole to the corridor's puddle.
static func _rain(b: Building) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var quad := QuadMesh.new()
	quad.size = Vector2(0.0045, 1.0)
	mm.mesh = quad
	mm.instance_count = 46
	for i in mm.instance_count:
		var a := rng.randf() * TAU
		var r := pow(rng.randf(), 0.35)
		var at := Vector3(OPENING.x + cos(a) * r * 1.62, Building.TOP + rng.randf_range(-0.25, 0.1), OPENING.y + sin(a) * r * 1.25)
		var through := Building.COLLAPSE.grow(-0.08).has_point(Vector2(at.x, at.z))
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
		mm.set_instance_custom_data(i, Color(rng.randf(), at.y - (0.02 if through else Building.UP + 0.02), rng.randf_range(0.25, 0.8), rng.randf_range(0.25, 0.6)))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = Mats._shader_mat(RAIN, {})
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(6.4, 0.0, 4.8), Vector3(3.7, 6.5, 3.0))
	b._zone = &"upper"
	b._put(mi)


## What took root where the rain comes in: along both broken edges, on the heaps, in the nook.
static func _green(b: Building) -> void:
	b._zone = &"upper"
	for f: Array in [[7.02, 0.0, 6.72, 0.62], [7.08, 0.0, 5.62, 0.48], [8.72, 0.0, 5.60, 0.55], [8.60, 0.0, 6.98, 0.70], [5.05, 0.16, 7.55, 0.62], [9.72, 0.12, 7.78, 0.50],
			[6.55, 3.22, 6.9, 0.8], [7.3, 3.22, 7.72, 0.7], [9.6, 3.22, 7.5, 0.8], [9.95, 3.22, 6.0, 0.7], [8.9, 3.22, 4.95, 0.8], [6.7, 3.22, 5.2, 0.7]]:
		b._plant("fern_02", Building.FERNS[int(f[0] * 7.0) % 4], Vector3(f[0], Building.UP + f[1], f[2]), f[3], false, f[0] * 5.0)
	# Over the lips themselves, leaning out into the light.
	for a: float in [0.4, 1.35, 2.5, 3.6, 4.4, 5.5]:
		var c := Vector3(cos(a), 0.0, sin(a))
		Greens.ledge(b, Vector3(7.85 + c.x * 0.70, Building.UP + 0.01, 6.30 + c.z * 0.56), -c, "fern_d" if int(a * 10.0) % 2 == 0 else "moss_d", 0.9)
		Greens.ledge(b, Vector3(OPENING.x + c.x * 1.66, Building.TOP + 0.21, OPENING.y + c.z * 1.32), -c, "moss_d" if int(a * 10.0) % 2 == 0 else "fern_d", 1.1)
	for m: Array in [[7.0, 6.2], [7.15, 5.75], [8.62, 6.2], [8.3, 5.66], [7.6, 6.95], [8.2, 6.96], [9.0, 5.3], [6.4, 5.0], [9.4, 7.2]]:
		Greens.moss(b, Vector3(m[0], Building.UP + 0.004, m[1]))
	b._zone = &"stairs"
	for m: Array in [[6.5, -0.4], [7.3, -0.55], [8.3, 0.1], [8.25, 2.4], [9.7, 3.9], [9.75, 1.9], [8.4, 4.2]]:
		Greens.moss(b, Vector3(m[0], 0.003, m[1]))


## What a body bumps into and the hunter walks round. The lanes stay open: 1.1 m north of the
## hole, 1.1 m south of it, and past both heaps. Loose pieces can be picked up and thrown.
static func _heaps(b: Building, stone: Material) -> void:
	for h: Array in [[Vector3(4.55, Building.UP, 6.95), Vector3(6.1, Building.UP + 0.42, 7.92)], [Vector3(9.25, Building.UP, 7.45), Vector3(10.05, Building.UP + 0.36, 7.92)]]:
		_solid(b, h[0], h[1])
	if b.for_baking:
		return
	var set_ := (load(OWN % "lumps.glb") as PackedScene).instantiate()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var spots := [Vector3(6.35, 0, 6.9), Vector3(6.55, 0, 7.45), Vector3(4.35, 0, 6.75), Vector3(9.05, 0, 7.35), Vector3(6.6, 0, 5.15)]
	for i in spots.size():
		var from := set_.find_child("lump_%d" % i, true, false) as MeshInstance3D
		var vis := Node3D.new()
		var mi := MeshInstance3D.new()
		mi.mesh = from.mesh
		mi.material_override = stone
		vis.add_child(mi)
		var size := from.mesh.get_aabb().size
		var lump := b._add_loose(vis, size, (spots[i] as Vector3) + Vector3.UP * Building.UP, rng.randf() * TAU, &"stone", size.x * size.y * size.z * 1400.0, true, false)
		lump.display_name = "Piece of concrete"
	set_.free()


static func _solid(b: Building, from: Vector3, to: Vector3) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = (from + to) * 0.5
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = to - from
	cs.shape = shape
	body.add_child(cs)
	body.add_to_group(&"nav")
	b.add_child(body)


## By the names they have in Blender.
static func materials(steps := false) -> Dictionary:
	var stone := _stone()
	if steps:
		stone["tread"] = 1.0
	return {
		"stone": Mats._shader_mat(STONE, stone),
		"wood": Mats._shader_mat(WOOD, {
			"plank_albedo": Mats.tex("weathered_brown_planks", "diff"), "plank_normal": Mats.tex("weathered_brown_planks", "nor_gl"),
			"paint_albedo": Mats.tex("wood_peeling_paint_weathered", "diff"), "moss_albedo": Mats.tex("concrete_moss", "diff")}),
		"rubble": Mats._shader_mat(STONE, stone.merged({"tint": Color(0.60, 0.59, 0.55), "skin_tint": Color(0.62, 0.62, 0.55), "moss_amount": 1.5, "grime": 0.55}, true)),
		"iron": Mats._shader_mat(IRON, {
			"rust_albedo": Mats.tex("rusty_metal_sheet", "diff"), "rust_normal": Mats.tex("rusty_metal_sheet", "nor_gl")}),
	}


static func _stone(more: Dictionary = {}) -> Dictionary:
	return {
		"base_albedo": Mats.tex("grey_plaster_02", "diff"), "base_normal": Mats.tex("grey_plaster_02", "nor_gl"),
		"skin_albedo": Mats.tex("worn_mossy_plasterwall", "diff"), "skin_normal": Mats.tex("worn_mossy_plasterwall", "nor_gl"),
		"broken_albedo": _broken("diff"), "broken_normal": _broken("nor_gl"), "moss_albedo": Mats.tex("concrete_moss", "diff")}.merged(more, true)


static func tile_material() -> ShaderMaterial:
	return Mats._shader_mat(STONE, _stone({"tint": Color(0.50, 0.49, 0.44), "tex_size": 0.9, "grime": 0.6}))


static func _broken(map: String) -> Texture2D:
	var path := BROKEN % map
	return load(path) if ResourceLoader.exists(path) else Mats.tex("grey_plaster_02", map)


## Without a bake for this layout the flat boxes are also what is drawn. They stay for collisions,
## sound and the light, but lose every face that looks into these rooms: sculpted ones stand there.
static func _drop_flat(b: Building) -> void:
	if b.for_baking:
		return
	for s: Dictionary in b.shell:
		var lo: Vector3 = s.a
		var size: Vector3 = s.b - s.a
		if s.facade or lo.x > 10.3 or lo.z > 8.3:
			continue
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var lost := false
		var middle := lo + size * 0.5
		for side: Array in Building.SIDES:
			var n: Vector3 = side[0]
			var u: Vector3 = size * (side[1] as Vector3)
			var v: Vector3 = size * (side[2] as Vector3)
			var corner := lo + size * n.max(Vector3.ZERO)
			var ours := false
			for i in 3:
				for k in 3:
					var room := b.graph.room_at(corner + u * (0.1 + 0.4 * i) + v * (0.1 + 0.4 * k) + n * 0.17)
					ours = ours or room == &"upper_hall" or (room == &"stairs" and n.y < 0.5)
			if ours:
				lost = true
				continue
			var flip := u.cross(v).dot(n) > 0.0
			for c: Vector2 in ([Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)] if flip
					else [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]):
				st.set_normal(n)
				st.add_vertex(corner + u * c.x + v * c.y - middle)
		if lost:
			(s.mesh as MeshInstance3D).mesh = st.commit()
