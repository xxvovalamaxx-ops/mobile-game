class_name DressFlatLiving
extends RefCounted
## The family's living room and hall on an ordinary afternoon. Two of them had gone out to the shop.
##
## The table is laid for supper. A book lies open on the low table, face up, because its reader was
## coming back to it. The slippers are where the shoes were put on. Washing hangs by the stove, the
## shopping list is still on the counter. Somebody small had been told to wait, and sat by the door.
## Then fifty years: rain through one window, dust on all of it. Nobody packed, nobody ran, and nothing
## here says who is missing. (owner_17_hall_untouched.jpg, owner_18_living_room_untouched.jpg)
##
## Everything a hand could lift is a body of its own. Only what is too heavy to
## lift alone (sofa, dresser, bookcases, the laid table) stands still.

const F := Building.UP
const WEST := 9.1            # faces of the walls
const EAST := 15.9
const NORTH := 8.1
const SOUTH := 13.9
const TABLE := Vector3(14.52, F, 11.62)
const TABLE_TOP := F + 0.762
const SOFA := Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(9.94, F, 10.68))
const LOW := Transform3D(Basis(Vector3.UP, PI * 0.5 + 0.035), Vector3(11.10, F + 0.006, 10.74))      ## the low table, on the rug
const DRESSER := Transform3D(Basis.IDENTITY, Vector3(13.06, F, 8.382))
const HOOKS := Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.BACK, -0.012), Vector3(12.80, F + 1.68, 7.882))
const W_WINDOW := 11.35      # the balcony door, and the window beside it
const BROKEN := 14.35        # and the one the rain comes through
const HUSH := Color(0.0, 0.0, 0.0, 0.55)


static func dress(b: Building) -> void:
	# A private run of luck, so nothing here reshuffles the rooms after it.
	var kept := b._rng.state
	b._rng.seed = 1974
	_materials()
	HeroLiving.build(b)
	b._zone = &"flat_living"
	var marks := Home.Marks.new()
	_walls(b)
	_windows(b)
	_doorway(b)
	_supper(b, marks)
	_sofa(b, marks)
	_shelves(b, marks)
	_low_table(b, marks)
	_corner(b, marks)
	_dresser(b, marks)
	_kitchenette(b, marks)
	_washing(b, marks)
	_rain(b)
	_litter(b)
	marks.build()
	b._put(marks)
	_cobwebs(b)
	b._zone = &"flat_hall"
	var hall := Home.Marks.new()
	_hall(b, hall)
	_hall_litter(b)
	hall.build()
	b._put(hall)
	_thrift(b)
	b._rng.state = kept


## The torch draws everything that casts a shadow a second time. A fork's shadow is a smear under it,
## which the marks already draw; a curtain's is the wall it hangs on.
static func _thrift(b: Building) -> void:
	for zone: StringName in [&"flat_living", &"flat_hall"]:
		for n in (b._zones[zone] as Node3D).find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			if mi.mesh == null or mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				continue
			var long := mi.mesh.get_aabb().get_longest_axis_size()
			if long < 0.22 or String(mi.name).begins_with("curtain"):      # lace; the long drapes do throw one
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if long < 0.13 and mi.visibility_range_end == 0.0:
				mi.visibility_range_end = 6.0


static func _materials() -> void:
	if Mats._cache.has(&"home_top"):
		return
	Mats._cache[&"home_top"] = Mats._prop("grey_plaster_02", {"tint": Color(0.95, 0.92, 0.84), "tex_size": 1.1, "roughness_scale": 0.6, "grime": 0.75})
	Mats._cache[&"home_deal"] = Mats._prop("weathered_brown_planks", {"tint": Color(0.55, 0.5, 0.44), "tex_size": 0.8, "fade": 0.35})
	Mats._cache[&"home_paint"] = Mats._prop("wood_peeling_paint_weathered", {"tint": Color(1.5, 1.46, 1.32), "tex_size": 1.2, "grime": 0.7, "upright_grain": true, "fade": 0.8, "even": 0.3})


# ---------------------------------------------------------------- placing

## Something with a body, put down asleep. `tilt` leans it about its middle.
static func _stand(b: Building, vis: Node3D, size: Vector3, pos: Vector3, yaw: float, mat: StringName, mass: float, small: bool, called: String, round: bool = false, tilt: Basis = Basis.IDENTITY) -> Loose:
	var l := b._add_loose(vis, size, pos, yaw, mat, mass, small, round)
	l.basis = Basis(Vector3.UP, yaw) * tilt
	l.position.y -= 0.0035       # it stands, it does not hover: opened again tomorrow it has not moved
	l.display_name = called
	return l


static func _thing(b: Building, id: StringName, pos: Vector3, yaw: float = 0.0, tilt: Basis = Basis.IDENTITY) -> Loose:
	var l := Loose.from_item(id)
	l.transform = Transform3D(Basis(Vector3.UP, yaw) * tilt, pos + Vector3(0.0, l.size.y * 0.5 + 0.0005, 0.0))
	l.sleeping = true
	if l.size.y < 0.012:         # paper and cutlery: too thin for the torch to notice
		for g in l.find_children("*", "GeometryInstance3D", true, false):
			(g as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(l)
	b.loose.append(l)
	return l


## Swap a body's one shape for several: a box you can put things in.
## `walls` are [low corner, high corner] from the middle of its base.
static func _hollow(l: Loose, walls: Array) -> void:
	for c in l.get_children():
		if c is CollisionShape3D:
			c.queue_free()
			l.remove_child(c)
	for w: Array in walls:
		l.add_child(_box_shape(w[0], w[1], -l.size.y * 0.5))


static func _box_shape(lo: Vector3, hi: Vector3, lift: float = 0.0) -> CollisionShape3D:
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = (hi - lo).abs()
	cs.shape = box
	cs.position = (lo + hi) * 0.5 + Vector3.UP * lift
	return cs


## Standing furniture: a look, and as many boxes as it takes to be honest about it.
static func _fixed(b: Building, vis: Node3D, xf: Transform3D, boxes: Array) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.transform = xf
	for w: Array in boxes:
		body.add_child(_box_shape(w[0], w[1]))
	body.add_child(vis)
	body.add_to_group(&"nav")
	b._put(body)
	return body


static func _bar(b: Building, from: Vector3, to: Vector3, radius: float, mat: StringName) -> void:
	var cyl := CylinderMesh.new()
	cyl.top_radius = radius
	cyl.bottom_radius = radius
	cyl.height = from.distance_to(to)
	cyl.radial_segments = 8
	cyl.rings = 1
	var up := (to - from).normalized()
	var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.BACK).normalized()
	b._batch(cyl, Transform3D(Basis(side, up, side.cross(up)), (from + to) * 0.5), mat)


# ---------------------------------------------------------------- walls

static func _walls(b: Building) -> void:
	var gilt := _hung(b, "frame_gilt", &"landscape", Vector2(0.626, 0.47), Transform3D(Basis(Vector3.BACK, 0.028), Vector3(14.47, F + 1.76, NORTH + 0.020)))
	gilt.name = "Landscape"
	_hung(b, "frame_oval", &"ancestor", Vector2(0.222, 0.28), Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.BACK, -0.02), Vector3(12.92, F + 1.74, SOUTH - 0.020)))


static func _hung(b: Building, frame: String, cell: StringName, size: Vector2, xf: Transform3D) -> Node3D:
	var vis := Home.build("living/things", [frame])
	var pic := Home.print_of(cell, size)
	pic.position.z = 0.0075
	vis.add_child(pic)
	return b._deco(vis, xf)


# ---------------------------------------------------------------- windows

## Between hall and living room: the joiner of the corridor did the whole house (tools/models/corridor_doors.py).
static func _doorway(b: Building) -> void:
	var set_ := (load("res://assets/models/own/corridor/doors.glb") as PackedScene).instantiate()
	var mats := {"wood": HeroDoors.paint(false), "iron": HeroDoors.iron()}
	var from := set_.find_child("store", true, false) as MeshInstance3D
	var mi := MeshInstance3D.new()
	mi.name = "casing_living"
	mi.mesh = from.mesh
	mi.transform = Transform3D(Basis(Vector3.UP, PI), Vector3(11.55, F, 8.0)) * Transform3D(Basis.IDENTITY, -Vector3(13.05, 0.0, 4.6))
	for i in mi.mesh.get_surface_count():
		mi.set_surface_override_material(i, mats[mi.mesh.surface_get_material(i).resource_name])
	mi.lod_bias = 0.5
	b._deco(mi, mi.transform)
	set_.free()


static func _windows(b: Building) -> void:
	# Something to stand things on; what is seen of it are the boards of living_window.py.
	for ledge: Array in [[Vector3(BROKEN - 0.86, F + 0.568, 13.66), Vector3(BROKEN + 0.86, F + 0.604, SOUTH)], [Vector3(15.68, F + 0.568, 10.04), Vector3(EAST, F + 0.604, 11.76)], [Vector3(10.55, F + 0.717, 13.66), Vector3(11.33, F + 0.753, SOUTH)]]:
		b._mesh_of(b._box(ledge[0], ledge[1], &"casing", true, 1, false)).visible = false
	var sash := HeroLiving.parts("window")
	for w: Array in [["sill_wide", Vector3(BROKEN, F + 0.604, SOUTH), PI], ["sill_wide", Vector3(EAST, F + 0.604, 10.9), -PI * 0.5], ["sill_half", Vector3(10.95, F + 0.753, SOUTH), PI]]:
		var board := MeshInstance3D.new()
		board.name = w[0]
		board.mesh = sash[w[0]][0]
		board.material_override = HeroLiving.material()
		b._deco(board, Transform3D(Basis(Vector3.UP, w[2]), w[1]))
	# [piece, corner of its rod, yaw, width of the panel compared with the model, how rotten].
	for c: Array in [["curtain_b", Vector3(15.20, F + 2.44, SOUTH), PI, 0.92, 0.75], ["curtain_c", Vector3(13.92, F + 2.44, SOUTH), PI, 1.0, 0.8],
			["curtain_a", Vector3(EAST, F + 2.44, 10.02), -PI * 0.5, 0.95, 0.55], ["curtain_c", Vector3(EAST, F + 2.44, 11.36), -PI * 0.5, 1.0, 0.5]]:
		var cloth := Home.lace(c[0], 0.07 if c[4] < 0.7 else 0.13, c[4])
		cloth.layers = Building.PLANT_LAYER          # they move, so only the torch may shadow them
		b._deco(cloth, Transform3D(Basis(Vector3.UP, c[2]).scaled_local(Vector3(c[3], 1.0, 1.0)), (c[1] as Vector3) + Basis(Vector3.UP, c[2]) * Vector3(0.0, 0.0, 0.062)))      # clear of the casing
	# At the balcony the long ones, linen, down to the floor. Drawn back: it was afternoon.
	for d: Array in [["drape_a", 12.47, 1.0], ["drape_b", 10.60, 0.94]]:
		var drape := Home.drape(d[0])
		drape.layers = Building.PLANT_LAYER
		b._deco(drape, Transform3D(Basis(Vector3.UP, PI).scaled_local(Vector3(d[2], 1.0, 1.0)), Vector3(d[1], F + 2.44, SOUTH - 0.055)))
	for rod: Array in [[Vector3(10.16, F + 2.445, 13.775), Vector3(12.56, F + 2.445, 13.775), 0.012], [Vector3(13.40, F + 2.445, 13.785), Vector3(15.28, F + 2.425, 13.785), 0.009], [Vector3(15.785, F + 2.445, 9.95), Vector3(15.785, F + 2.445, 11.84), 0.009]]:
		_bar(b, rod[0], rod[1], rod[2], &"home_deal")
		for end: Vector3 in [rod[0], rod[1]]:
			var ball := SphereMesh.new()
			ball.radius = float(rod[2]) * 2.1
			ball.height = float(rod[2]) * 4.2
			ball.radial_segments = 12
			ball.rings = 6
			b._batch(ball, Transform3D(Basis.IDENTITY, end), &"home_deal")
	# On the window board by the balcony: a plant that did not wait.
	var pot := _stand(b, Home.build("living/things", ["pot"]), Vector3(0.138, 0.115, 0.138), Vector3(11.10, F + 0.753, 13.775), 0.4, &"glass", 1.1, true, "Flowerpot", true)
	pot.loud_scale = 0.9
	for i in 7:
		var a := b._rng.randf() * TAU
		var foot := Vector3(11.10 + cos(a) * 0.02, F + 0.855, 13.775 + sin(a) * 0.02)
		_bar(b, foot, foot + Vector3(cos(a) * 0.06, b._rng.randf_range(0.08, 0.2), sin(a) * 0.05), 0.0018, &"bark")


# ---------------------------------------------------------------- the table

static func _supper(b: Building, marks: Home.Marks) -> void:
	var vis := Node3D.new()
	vis.add_child(Home.part("living/wood", "table"))
	vis.add_child(Home.lace("table_cloth", 0.0, 0.38))
	_fixed(b, vis, Transform3D(Basis(Vector3.UP, 0.035), TABLE), [[Vector3(-0.64, 0.0, -0.40), Vector3(0.64, 0.7605, 0.40)]])
	marks.add(TABLE, Vector3.UP, Vector2(1.75, 1.25), HUSH, 0.85, false)
	# Where each of them sat: [seat's middle on the table's edge, which way they faced].
	for seat: Array in [[Vector3(-0.20, 0.0, -0.40), 0.0, &"father"], [Vector3(0.24, 0.0, 0.40), PI, &"mother"], [Vector3(0.64, 0.0, 0.02), -PI * 0.5, &"older"], [Vector3(-0.64, 0.0, 0.03), PI * 0.5, &"smallest"]]:
		var face := Basis(Vector3.UP, seat[1] + b._rng.randf_range(-0.05, 0.05))
		var at := TABLE + (seat[0] as Vector3)
		at.y = TABLE_TOP
		var who: StringName = seat[2]
		_thing(b, &"plate", at + face * Vector3(0.0, 0.0, 0.165), b._rng.randf() * TAU)
		for tool: Array in [["fork", 0.165, 0.10], ["knife", -0.155, -0.06]]:           # no spoons: the four of them hang in a row, forty steps from here
			var lie: Vector3 = at + face * Vector3(tool[1], 0.0, 0.16)
			var turn: float = seat[1] + PI + float(tool[2]) * b._rng.randf_range(0.4, 1.6)
			var piece := _stand(b, Home.build("living/things", [tool[0]]), Vector3(0.024, 0.012, 0.21), lie, turn, &"metal", 0.05, true, (tool[0] as String).capitalize())
			(piece.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if who == &"smallest":
			_thing(b, &"cup", at + face * Vector3(-0.13, 0.0, 0.31), 2.2)      # a cup: glasses got broken
		else:
			_thing(b, &"tumbler", at + face * Vector3(-0.15, 0.0, 0.32))
	_stand(b, Home.build("living/things", ["jug"]), Vector3(0.15, 0.22, 0.15), TABLE + Vector3(0.10, 0.762, -0.04), 2.3, &"metal", 0.7, true, "Enamel jug", true)
	_thing(b, &"candles", TABLE + Vector3(-0.12, 0.763, 0.06), 0.7)
	# Wax crayons at the smallest place, one of them on the floor. The drawing went on the fridge.
	for c: Array in [[Vector3(-0.38, 0.768, -0.22), 0.3, Color(0.16, 0.030, 0.022)], [Vector3(-0.33, 0.768, -0.25), 1.9, Color(0.030, 0.055, 0.115)], [Vector3(-0.41, 0.768, -0.29), 2.6, Color(0.185, 0.125, 0.020)], [Vector3(-0.92, 0.006, -0.42), 0.9, Color(0.040, 0.080, 0.030)]]:
		var stick := CylinderMesh.new()
		stick.top_radius = 0.0022
		stick.bottom_radius = 0.0042
		stick.height = b._rng.randf_range(0.045, 0.072)
		stick.radial_segments = 8
		stick.rings = 1
		var wax := MeshInstance3D.new()
		wax.mesh = stick
		wax.material_override = Mats.flat(c[2], 0.7)
		wax.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b._deco(wax, Transform3D(Basis(Vector3.UP, c[1]) * Basis(Vector3.BACK, PI * 0.5), TABLE + (c[0] as Vector3)))
	# Chairs pushed in, as one leaves them; the smallest one's stands out, turned to the window.
	for c: Array in [["chair_a", Vector3(-0.22, 0.0, -0.60), 0.04], ["chair_b", Vector3(0.25, 0.0, 0.62), PI - 0.05], ["chair_a", Vector3(0.86, 0.0, 0.03), -PI * 0.5 + 0.03], ["chair_b", Vector3(-1.02, 0.0, -0.10), PI * 0.5 - 0.62]]:
		marks.under(_stand(b, Home.build("living/wood", [c[0]]), Vector3(0.40, 0.87, 0.46), TABLE + (c[1] as Vector3), c[2], &"wood", 4.2, false, "Chair"), F, 0.5, 1.15)
	var lamp := Home.part("living/things", "pendant", _shade())
	b._deco(lamp, Transform3D(Basis(Vector3.BACK, 0.035) * Basis(Vector3.UP, 0.7), Vector3(TABLE.x - 0.04, Building.TOP - 0.002, TABLE.z)))


## The lamp's opal glass lets the window through.
static func _shade() -> ShaderMaterial:
	if not Home._mats.has("shade"):
		var m := Home.skin("living/things").duplicate() as ShaderMaterial
		m.set_shader_parameter(&"through", 0.55)
		Home._mats["shade"] = m
	return Home._mats["shade"]


# ---------------------------------------------------------------- the sofa

static func _sofa(b: Building, marks: Home.Marks) -> void:
	var rug := Home.part("living/rug", "rug")
	rug.lod_bias = 3.0
	rug.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._deco(rug, Transform3D(Basis(Vector3.UP, -0.022), Vector3(11.16, F + 0.001, 10.80)))
	marks.add(Vector3(11.16, F, 10.80), Vector3.UP, Vector2(2.12, 3.02), Color(0, 0, 0, 0.5), 0.12, false)
	var vis := Node3D.new()
	for id: String in ["sofa", "throw"]:
		var part := Home.part("living/sofa", id)
		part.lod_bias = 0.8
		vis.add_child(part)
	_fixed(b, vis, SOFA, [[Vector3(-0.90, 0.0, -0.40), Vector3(0.90, 0.47, 0.44)], [Vector3(-1.11, 0.0, -0.45), Vector3(-0.89, 0.64, 0.45)], [Vector3(0.89, 0.0, -0.45), Vector3(1.11, 0.64, 0.45)], [Vector3(-0.90, 0.0, -0.46), Vector3(0.90, 0.86, -0.18)]])
	marks.add(SOFA.origin + Vector3(0.03, 0.009, 0), Vector3.UP, Vector2(1.25, 2.55), Color(0, 0, 0, 0.75), 0.5, false)
	marks.add(Vector3(WEST + 0.004, F + 0.5, 10.68), Vector3.RIGHT, Vector2(2.7, 1.3), Color(0, 0, 0, 0.5), 0.5, false)
	_stand(b, Home.build("living/sofa", ["cushion"]), Vector3(0.42, 0.17, 0.42), SOFA * Vector3(0.62, 0.60, 0.10), PI * 0.5 - 0.35, &"cloth", 0.5, true, "Cushion", false, Basis(Vector3.RIGHT, 1.02)).position.y = F + 0.665


## The two bookcases behind the sofa: what they read, whom they loved. The low shelves nobody sees.
static func _shelves(b: Building, marks: Home.Marks) -> void:
	var turned := Basis(Vector3.UP, PI * 0.5)
	for k in 2:
		var at := Transform3D(turned * Basis(Vector3.BACK, 0.004 if k == 0 else -0.006), Vector3(WEST + 0.185, F, 10.195 + k * 0.995))
		var boxes: Array = [[Vector3(-0.49, 0.0, -0.145), Vector3(-0.468, 1.98, 0.145)], [Vector3(0.468, 0.0, -0.145), Vector3(0.49, 1.98, 0.145)], [Vector3(-0.50, 1.976, -0.145), Vector3(0.50, 2.0, 0.16)], [Vector3(-0.47, 0.0, -0.145), Vector3(0.47, 1.98, -0.137)]]
		for y: float in [0.075, 0.470, 0.845, 1.206, 1.583]:
			boxes.append([Vector3(-0.47, y, -0.14), Vector3(0.47, y + 0.0205, 0.145)])
		_fixed(b, Home.part("living/still", "bookcase"), at, boxes)
		marks.add(at.origin + Vector3(0.06, 0, 0), Vector3.UP, Vector2(0.5, 1.15), Color(0, 0, 0, 0.7), 0.4, false)
		var low := 0.867
		var mid := 1.2275
		var high := 1.6045
		# Rows of books and lying ones: [piece, along the shelf, which shelf, out from the back, turned by].
		for g: Array in ([["row_a", -0.24, high, -0.03, 0.0], ["stack_b", 0.22, low, -0.01, 0.15], ["row_c", -0.27, low, -0.03, 0.0], ["stack_a", 0.06, mid, 0.0, -0.1]] if k == 0
				else [["row_b", 0.31, high, -0.03, 0.0], ["row_a", 0.24, low, -0.035, 0.0], ["stack_a", -0.29, low, 0.0, 0.2], ["stack_b", -0.05, high, 0.0, 0.05]]):
			var size := Home.piece("living/still", g[0]).get_aabb().size
			var books := _stand(b, Home.build("living/still", [g[0]]), size, at * Vector3(g[1], g[2], g[3]) + Vector3.UP * 0.001, PI * 0.5 + float(g[4]), &"wood", size.x * size.y * size.z * 420.0, true, "Books")
			books.loud_scale = 0.8
		for f: Array in ([["photo_big", &"family", Vector2(0.15, 0.1125), 0.20, high, 0.12], ["photo_small", &"wedding", Vector2(0.080, 0.096), 0.36, high, -0.2], ["photo_mid", &"children", Vector2(0.105, 0.105), -0.26, mid, 0.18]] if k == 0
				else [["photo_mid", &"wedding", Vector2(0.105, 0.105), -0.30, mid, 0.1], ["photo_big", &"children", Vector2(0.15, 0.1125), -0.02, mid, -0.12], ["photo_small", &"house", Vector2(0.080, 0.096), -0.32, high, 0.25]]):
			_photo(b, f[0], f[1], f[2], at * Vector3(f[3], f[4], 0.055), PI * 0.5 + float(f[5]), 0.12)       # further back and the big ones go over
		_thing(b, &"family_photo" if k == 0 else &"letters", at * Vector3(-0.02, low, 0.05) if k == 0 else at * Vector3(0.28, mid, 0.03), PI * 0.5 + 0.3)
		if k == 1:
			_thing(b, &"cup", at * Vector3(0.13, high, 0.03), 1.0)
			_thing(b, &"tumbler", at * Vector3(0.06, low, 0.06))


## A book left open for an hour, the remote, a cup gone dry; slippers on the rug where the shoes were put on.
static func _low_table(b: Building, marks: Home.Marks) -> void:
	_fixed(b, Home.part("living/still", "coffee_table"), LOW, [[Vector3(-0.58, 0.40, -0.30), Vector3(0.58, 0.43, 0.30)], [Vector3(-0.535, 0.125, -0.255), Vector3(0.535, 0.143, 0.255)], [Vector3(-0.565, 0.0, -0.285), Vector3(-0.505, 0.40, 0.285)], [Vector3(0.505, 0.0, -0.285), Vector3(0.565, 0.40, 0.285)]])
	marks.add(LOW.origin + Vector3(0, 0.006, 0), Vector3.UP, Vector2(0.86, 1.42), Color(0, 0, 0, 0.62), 0.5, false)
	var top := func(x: float, z: float) -> Vector3: return LOW * Vector3(x, 0.4305, z)
	_stand(b, Home.build("living/still", ["open_book"]), Vector3(0.31, 0.030, 0.222), top.call(0.24, 0.02), PI * 0.5 + 0.30, &"cloth", 0.5, true, "Book, left open")
	_stand(b, Home.build("living/still", ["remote"]), Vector3(0.047, 0.019, 0.168), top.call(-0.30, 0.06), PI * 0.5 + 1.05, &"wood", 0.12, true, "Remote control")
	_thing(b, &"cup", top.call(-0.02, -0.17), 0.6)
	_thing(b, &"road_map", LOW * Vector3(0.18, 0.1435, 0.02), 1.72)
	for s: Array in [["slipper_l", Vector3(11.66, 0.0, 11.36), -0.42], ["slipper_r", Vector3(11.80, 0.0, 11.30), -0.60]]:
		var on := (s[1] as Vector3) + Vector3.UP * (F + 0.0085)
		var slipper := _stand(b, Home.build("living/still", [s[0]]), Vector3(0.10, 0.07, 0.27), on, float(s[2]), &"cloth", 0.18, true, "Slipper")
		marks.under(slipper, F + 0.0085, 0.55, 1.15)


## By the balcony: the dead plant on its little table; under the picture the television, turned to the sofa.
static func _corner(b: Building, marks: Home.Marks) -> void:
	var side := Vector3(9.43, F, 12.46)
	_fixed(b, Home.part("living/still", "side_table"), Transform3D(Basis(Vector3.UP, 0.03), side), [[Vector3(-0.24, 0.41, -0.24), Vector3(0.24, 0.50, 0.24)], [Vector3(-0.23, 0.0, -0.23), Vector3(-0.19, 0.42, 0.23)], [Vector3(0.19, 0.0, -0.23), Vector3(0.23, 0.42, 0.23)]])
	marks.add(side, Vector3.UP, Vector2(0.78, 0.78), Color(0, 0, 0, 0.65), 0.5, false)
	marks.add(Vector3(WEST + 0.004, F + 0.85, 12.46), Vector3.RIGHT, Vector2(0.95, 1.5), Color(0, 0, 0, 0.35), 0.6, false)
	var dead := _stand(b, Home.build("living/still", ["dead_plant"]), Vector3(0.32, 0.268, 0.32), side + Vector3(0.0, 0.501, 0.0), 0.8, &"glass", 9.0, false, "Dead plant", true)
	dead.loud_scale = 1.0
	var tv := Transform3D(Basis(Vector3.UP, PI), Vector3(13.09, F, 13.655))
	_fixed(b, Home.part("living/still", "tv_cabinet"), tv, [[Vector3(-0.62, 0.0, -0.20), Vector3(0.0, 0.48, 0.20)], [Vector3(0.0, 0.456, -0.20), Vector3(0.62, 0.48, 0.21)], [Vector3(0.0, 0.0, -0.20), Vector3(0.62, 0.07, 0.20)], [Vector3(0.596, 0.0, -0.20), Vector3(0.62, 0.48, 0.20)], [Vector3(0.0, 0.0, -0.20), Vector3(0.62, 0.48, -0.19)]])
	marks.add(tv.origin + Vector3(0, 0, -0.04), Vector3.UP, Vector2(1.55, 0.80), Color(0, 0, 0, 0.68), 0.5, false)
	marks.add(Vector3(13.09, F + 0.45, SOUTH - 0.004), Vector3.FORWARD, Vector2(1.5, 1.3), Color(0, 0, 0, 0.4), 0.5, false)
	_stand(b, Home.build("living/still", ["tv"]), Vector3(0.94, 0.62, 0.20), Vector3(13.03, F + 0.481, 13.64), PI + 0.34, &"glass", 9.5, false, "Television")


## Washing by the stove, where it dried fastest. It has been dry for fifty years.
static func _washing(b: Building, marks: Home.Marks) -> void:
	var horse := _stand(b, Home.build("living/still", ["horse"]), Vector3(1.06, 0.93, 0.62), Vector3(14.50, F, 8.60), 0.09, &"metal", 3.6, false, "Clothes horse, washing on it")
	marks.under(horse, F, 0.42, 1.1)


static func _cobwebs(b: Building) -> void:
	const T := Building.TOP - 0.03
	const W := WEST + 0.014
	const S := SOUTH - 0.022
	const N := NORTH + 0.014
	_webs(b, [
		# the ceiling's corners
		[1, Vector3(W, T, S), Vector3(W, T, 12.95), Vector3(9.95, T, S), 0.12], [0, Vector3(W, T, S), Vector3(W, 5.35, S), Vector3(9.85, T, S), 0.03], [1, Vector3(W, T, N), Vector3(9.85, T, N), Vector3(W, T, 8.95), 0.11], [0, Vector3(W, T, N), Vector3(W, 5.30, N), Vector3(W, T, 8.85), 0.03],
		[1, Vector3(15.87, T, N), Vector3(15.05, T, N), Vector3(15.87, T, 8.85), 0.10],
		# the bookcases: from top to wall, across the empty ends of the shelves
		[1, Vector3(W, F + 2.0, 9.70), Vector3(W, F + 2.55, 9.55), Vector3(9.40, F + 2.0, 9.72), 0.05], [0, Vector3(9.405, F + 1.58, 10.66), Vector3(9.405, F + 1.58, 10.36), Vector3(9.40, F + 1.25, 10.665), 0.02], [1, Vector3(9.405, F + 1.21, 11.655), Vector3(9.40, F + 0.90, 11.66), Vector3(9.32, F + 1.21, 11.30), 0.04],
		[0, Vector3(9.405, F + 1.97, 10.715), Vector3(9.405, F + 1.97, 11.10), Vector3(9.395, F + 1.63, 10.72), 0.02], [1, Vector3(W, F + 1.98, 11.68), Vector3(9.40, F + 1.96, 11.68), Vector3(W, F + 1.30, 12.10), 0.07],
		# the sofa's arm to the floor and to the plant's table, the plant to the wall
		[1, Vector3(10.33, F + 0.30, 11.79), Vector3(10.33, F + 0.03, 11.80), Vector3(9.90, F + 0.24, 11.79), 0.03], [0, Vector3(9.66, F + 0.42, 12.24), Vector3(9.66, F + 0.04, 12.22), Vector3(9.60, F + 0.50, 11.80), 0.06], [1, Vector3(W, F + 1.35, 12.48), Vector3(9.40, F + 1.28, 12.46), Vector3(W, F + 0.80, 12.85), 0.05],
		# the low table's legs, the television, the drapes
		[0, Vector3(11.34, F + 0.13, 11.24), Vector3(11.34, F + 0.40, 11.26), Vector3(11.36, F + 0.13, 10.95), 0.02], [1, Vector3(13.45, F + 1.05, 13.72), Vector3(13.52, F + 0.50, 13.80), Vector3(13.42, F + 1.45, S), 0.05], [0, Vector3(12.18, F + 2.36, 13.80), Vector3(12.18, F + 1.95, 13.80), Vector3(11.80, F + 2.36, 13.82), 0.03],
		# the lamp's chain, the washing, under the dresser's cornice
		[0, Vector3(14.48, T - 0.10, 11.62), Vector3(14.10, T, 11.35), Vector3(14.48, T - 0.42, 11.62), 0.05], [1, Vector3(14.02, F + 0.92, 8.55), Vector3(13.70, F + 1.10, N), Vector3(14.02, F + 0.50, 8.44), 0.06], [0, Vector3(13.72, F + 1.94, 8.42), Vector3(13.72, F + 1.60, 8.40), Vector3(13.98, F + 2.02, N), 0.04]])


# ---------------------------------------------------------------- the dresser

static func _dresser(b: Building, marks: Home.Marks) -> void:
	var w := 0.62
	var body := _fixed(b, Home.part("living/wood", "dresser"), DRESSER, [
		[Vector3(-w, 0.0, -0.23), Vector3(-w + 0.02, 0.88, 0.23)], [Vector3(w - 0.02, 0.0, -0.23), Vector3(w, 0.88, 0.23)], [Vector3(-w, 0.05, -0.23), Vector3(w, 0.108, 0.21)], [Vector3(-w, 0.38, -0.23), Vector3(w, 0.395, 0.16)],
		[Vector3(-w, 0.684, -0.23), Vector3(w, 0.702, 0.22)], [Vector3(-0.011, 0.1, -0.23), Vector3(0.011, 0.88, 0.22)], [Vector3(-w, 0.10, -0.23), Vector3(w, 1.95, -0.222)], [Vector3(-w - 0.01, 0.88, -0.23), Vector3(w + 0.01, 0.909, 0.245)],
		[Vector3(-w, 0.909, -0.23), Vector3(-w + 0.03, 2.0, 0.08)], [Vector3(w - 0.03, 0.909, -0.23), Vector3(w, 2.0, 0.08)], [Vector3(-w, 1.112, -0.23), Vector3(w, 1.13, 0.06)], [Vector3(-w, 1.39, -0.23), Vector3(w, 1.403, 0.045)],
		[Vector3(-w, 1.65, -0.23), Vector3(w, 1.663, 0.045)], [Vector3(-w - 0.03, 1.94, -0.23), Vector3(w + 0.03, 2.024, 0.11)]])
	marks.add(DRESSER.origin + Vector3(0, 0, 0.05), Vector3.UP, Vector2(1.6, 0.86), Color(0, 0, 0, 0.7), 0.6, false)
	for d: Array in [["door_l", Vector3(-0.605, 0.104, 0.23), false, 0.578, 0.0], ["door_r", Vector3(0.605, 0.104, 0.23), true, 0.578, 0.0], ["glazed_l", Vector3(-0.605, 1.132, 0.08), false, 0.80, 0.0], ["glazed_r", Vector3(0.605, 1.132, 0.08), true, 0.80, 0.22]]:
		var glazed: bool = (d[0] as String).begins_with("glazed")
		var leaf := _hinged(b, body, Home.part("living/wood", d[0]), d[1], d[2], Vector3(0.585, d[3], 0.02), "Glass door" if glazed else "Cupboard")
		leaf.value = d[4]
		if glazed:
			leaf.tags = [&"fragile"]
			for pane: Array in [[0.167, 0.166, 0.236, 0.234], [0.418, 0.166, 0.236, 0.234], [0.167, 0.4125, 0.236, 0.23], [0.418, 0.4125, 0.236, 0.23], [0.167, 0.65, 0.236, 0.216], [0.418, 0.65, 0.236, 0.216]]:
				if d[2] and pane[0] > 0.3 and pane[1] < 0.2:
					continue        # the pane by the knob went long before all this
				var glass := MeshInstance3D.new()
				var quad := QuadMesh.new()
				quad.size = Vector2(pane[2], pane[3])
				glass.mesh = quad
				glass.material_override = Home.glass(0.24)
				glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				glass.position = Vector3(pane[0], pane[1], 0.0095 if d[2] else -0.0095)
				leaf.add_child(glass)
	# Two drawers: one with the good candles and the letters, one that sticks.
	var tray := _slide(b, body, Home.part("living/wood", "drawer"), Vector3(-0.305, 0.705, 0.229), Vector3(0.56, 0.13, 0.40), "Drawer")
	b._item(&"candles", Vector3(-0.12, 0.022, -0.16), 1.2, tray)
	b._item(&"letters", Vector3(0.14, 0.022, -0.20), 0.3, tray)
	var other := _slide(b, body, Home.part("living/wood", "drawer"), Vector3(0.305, 0.705, 0.229), Vector3(0.56, 0.13, 0.40), "Drawer")
	other.value = 0.045
	b._item(&"good_knife", Vector3(-0.05, 0.022, -0.16), 1.5, other)
	# The china for good days.
	var at := func(x: float, y: float, z: float) -> Vector3: return DRESSER * Vector3(x, y, z)
	_thing(b, &"plate_stack", at.call(-0.38, 1.13, -0.08))
	for c: Array in [[-0.17, 1.13, -0.05, 0.3], [-0.01, 1.13, -0.12, 2.0], [0.44, 1.13, -0.10, 4.0], [0.20, 1.403, -0.10, 1.0]]:
		_thing(b, &"cup", at.call(c[0], c[1], c[2]), c[3])
	for c: Array in [[0.32, 1.403, -0.12], [0.40, 1.403, -0.06], [0.47, 1.403, -0.13]]:
		_thing(b, &"tumbler", at.call(c[0], c[1], c[2]))
	var books := _stand(b, Home.build("living/things", ["books"]), Vector3(0.24, 0.20, 0.13), at.call(-0.38, 1.403, -0.11), 0.0, &"wood", 3.4, true, "Books")
	books.loud_scale = 0.8
	_thing(b, &"radio", at.call(-0.26, 0.910, 0.02), 0.10)
	_photo(b, "photo_big", &"family", Vector2(0.15, 0.1125), at.call(0.22, 0.910, -0.06), -0.25, 0.12)
	_thing(b, &"tumbler", at.call(0.44, 0.910, 0.04))


## A hinged leaf on a piece of furniture. `right`: hung on its right-hand side.
static func _hinged(b: Building, on: Node3D, vis: Node3D, at: Vector3, right: bool, size: Vector3, called: String) -> Draggable:
	var d := Draggable.new()
	d.name = vis.name.capitalize().replace(" ", "")
	d.mode = Draggable.Mode.HINGE
	d.display_name = called
	d.position = at
	d.base_yaw = PI if right else 0.0
	d.leaf_size = size
	d.min_value = 0.0 if right else -1.95
	d.max_value = 1.95 if right else 0.0
	d.max_loudness = 32.0
	d.min_loudness = 5.0
	d.pitch = 1.35
	b._prop(d, &"wood", [&"container"], &"intact")
	d.add_child(vis)
	var half := size.z * (0.5 if right else -0.5)
	d.add_child(_box_shape(Vector3(0.0, 0.0, half - size.z * 0.5), Vector3(size.x, size.y, half + size.z * 0.5)))
	d.solid = false         # small doors give way; they never trap anybody
	on.add_child(d)
	b.draggables.append(d)
	return d


## A drawer with our own model for a face.
static func _slide(b: Building, on: Node3D, vis: Node3D, at: Vector3, inside: Vector3, called: String) -> Draggable:
	var d := Draggable.new()
	d.name = "Drawer"
	d.mode = Draggable.Mode.SLIDE
	d.display_name = called
	d.position = at
	d.slide_axis = Vector3.BACK
	d.leaf_size = Vector3(inside.x, inside.y, 0.03)
	d.max_value = inside.z * 0.82
	d.quiet_speed = 0.32
	d.loud_speed = 1.6
	d.min_loudness = 6.0
	d.max_loudness = 40.0
	d.friction = 7.0
	d.loop_clip = &"slide_loop"
	b._prop(d, &"wood", [&"container"], &"intact")
	d.add_child(vis)
	d.add_child(_box_shape(Vector3(-inside.x * 0.5, 0.0, -0.02), Vector3(inside.x * 0.5, inside.y, 0.0)))
	d.add_child(_box_shape(Vector3(-inside.x * 0.5, 0.0, -inside.z), Vector3(inside.x * 0.5, 0.02, 0.0)))
	d.solid = false
	on.add_child(d)
	b.draggables.append(d)
	return d


## A photograph on its strut. `lean` 1.45 lies on its back. No `cell`: an empty frame.
static func _photo(b: Building, frame: String, cell: StringName, size: Vector2, pos: Vector3, yaw: float, lean: float) -> Loose:
	var tall := size.y + 0.034
	var vis := Node3D.new()
	vis.name = frame + String(cell)
	var part := Home.part("living/things", frame)
	part.position.y = tall * 0.5
	vis.add_child(part)
	if cell != &"":
		var pic := Home.print_of(cell, size)
		pic.position = Vector3(0.0, tall * 0.5, 0.0045)
		vis.add_child(pic)
	var l := _stand(b, vis, Vector3(size.x + 0.034, tall, 0.026), pos, yaw, &"wood", 0.22, true, "Empty frame" if cell == &"" else "Photograph", false, Basis(Vector3.RIGHT, -lean))
	l.position.y = pos.y + cos(lean) * tall * 0.5 + sin(lean) * 0.013 + 0.002
	return l


# ---------------------------------------------------------------- the kitchen corner

static func _kitchenette(b: Building, marks: Home.Marks) -> void:
	# The same district works made this as the staff kitchen downstairs: its doors, its drawers, its cooker.
	b._box(Vector3(15.37, F + 0.09, 8.16), Vector3(EAST, F + 0.86, 9.28), &"home_deal")
	b._trim(Vector3(15.43, F, 8.16), Vector3(15.45, F + 0.09, 9.28), &"black")
	b._box(Vector3(15.30, F + 0.86, 8.13), Vector3(EAST, F + 0.895, 9.30), &"home_top")
	var fronts := KitchenSet.parts("base")
	var turned := Basis(Vector3.UP, -PI * 0.5)
	for f: Array in [["door_2", Vector3(15.365, F + 0.10, 8.18), 0.0], ["door_4", Vector3(15.365, F + 0.10, 8.77), -0.42], ["drawer_2", Vector3(15.365, F + 0.695, 8.18), 0.0], ["drawer_4", Vector3(15.33, F + 0.695, 8.77), 0.0]]:
		var front := MeshInstance3D.new()
		front.mesh = fronts[f[0]][0]
		front.material_override = KitchenSet.material("base")
		front.lod_bias = 0.6
		b._deco(front, Transform3D(turned * Basis(Vector3.UP, f[2]), f[1]))
	var cooker := MeshInstance3D.new()
	cooker.mesh = KitchenSet.parts("cooker")["cooker"][0]
	cooker.material_override = KitchenSet.material("cooker")
	cooker.lod_bias = 0.6
	cooker.position = Vector3(-3.37, 0.0, 0.0)
	_fixed(b, cooker, Transform3D(Basis(Vector3.UP, -PI * 0.5 + 0.02), Vector3(15.87, F, 9.64)), [[Vector3(-0.29, 0.0, 0.0), Vector3(0.29, 0.90, 0.58)]])
	b._loose("pot_enamel_01", Vector3(15.50, F + 0.905, 9.52), 0.7, &"metal", 1.4, true, true).display_name = "Saucepan"
	marks.add(Vector3(15.52, F, 9.02), Vector3.UP, Vector2(0.95, 2.0), Color(0, 0, 0, 0.6), 0.5, false)
	b._trim(Vector3(15.68, F + 1.42, 8.2), Vector3(EAST, F + 1.445, 9.25), &"wood")
	b._box(Vector3(15.68, F + 1.42, 8.2), Vector3(EAST, F + 1.444, 9.25), &"wood", true, 1, false)
	_thing(b, &"coffee", Vector3(15.78, F + 1.446, 8.98), 2.2 - PI)
	_thing(b, &"cup", Vector3(15.76, F + 1.446, 8.55), 1.0)
	# Washed, and put to dry upside down; and what they went out for.
	_thing(b, &"plate_stack", Vector3(15.62, F + 0.897, 8.40), 0.6)
	_thing(b, &"cup", Vector3(15.44, F + 0.897, 8.62), 0.4, Basis(Vector3.RIGHT, PI))
	b._item(&"note_list", Vector3(15.50, F + 0.899, 9.02), -PI * 0.5 + 0.25)
	_fridge(b, marks)


## They all stood in front of it every day; so that is where the drawing went.
static func _fridge(b: Building, marks: Home.Marks) -> void:
	var lo := Vector3(15.15, F, 12.90)
	var hi := Vector3(EAST, F + 1.8, 13.70)
	marks.add(Vector3(15.52, F, 13.32), Vector3.UP, Vector2(1.0, 1.0), Color(0, 0, 0, 0.7), 0.5, false)
	for wall: Array in [[Vector3(hi.x - 0.04, lo.y, lo.z), hi], [lo, Vector3(hi.x, lo.y + 0.05, hi.z)], [Vector3(lo.x, hi.y - 0.05, lo.z), hi], [lo, Vector3(hi.x, hi.y, lo.z + 0.04)], [Vector3(lo.x, lo.y, hi.z - 0.04), hi],
			[Vector3(lo.x + 0.05, lo.y + 0.72, lo.z), Vector3(hi.x, lo.y + 0.735, hi.z)], [Vector3(lo.x + 0.05, lo.y + 1.18, lo.z), Vector3(hi.x, lo.y + 1.195, hi.z)]]:
		b._mesh_of(b._box(wall[0], wall[1], &"metal")).visible = false
	b._deco(Home.part("fridge/fridge", "body", Home.skin("fridge/fridge_body")), Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(lo.x - 0.03, lo.y + 0.03, lo.z)))
	var d := Draggable.new()
	d.name = "FlatFridgeDoor"
	d.mode = Draggable.Mode.HINGE
	d.display_name = "Fridge"
	d.position = Vector3(lo.x - 0.03, lo.y + 0.03, lo.z)
	d.base_yaw = -PI * 0.5
	d.leaf_size = Vector3(hi.z - lo.z, 1.74, 0.06)
	d.min_value = -1.9
	d.max_value = 0.0
	d.resistance = 1.4
	d.stiction = 0.25
	d.pop_loudness = 58.0
	d.quiet_speed = 0.4
	d.loud_speed = 2.2
	d.min_loudness = 12.0
	d.max_loudness = 60.0
	d.loop_clip = &"screech_loop"
	d.coast = 0.0
	b._prop(d, &"metal", [&"container", &"sealed", &"heavy", &"loud"], &"rusted")
	d.add_child(_box_shape(Vector3(0.0, 0.0, -0.03), Vector3(d.leaf_size.x, d.leaf_size.y, 0.03)))
	d.add_child(Home.part("fridge/fridge", "door", Home.skin("fridge/fridge_door")))
	var art := Home.print_of(&"drawing", Vector2(0.27, 0.216), 0.012)
	art.name = "Drawing"
	art.position = Vector3(0.27, 1.10, 0.0335)
	art.rotation.z = -0.045
	d.add_child(art)
	for corner: Vector3 in [Vector3(0.155, 1.193, 0.036), Vector3(0.385, 1.188, 0.046)]:
		var magnet := MeshInstance3D.new()
		var disc := CylinderMesh.new()
		disc.top_radius = 0.010
		disc.bottom_radius = 0.012
		disc.height = 0.007
		disc.radial_segments = 12
		magnet.mesh = disc
		magnet.rotation.x = PI * 0.5
		magnet.position = corner
		magnet.material_override = Mats.flat(Color(0.42, 0.10, 0.08) if corner.x < 0.2 else Color(0.12, 0.16, 0.24), 0.4)
		d.add_child(magnet)
	b.add_child(d)
	b.draggables.append(d)
	b._item(&"jar_peaches", Vector3(15.60, F + 0.736, 13.22), 0.4)
	b._item(&"bottle", Vector3(15.66, F + 0.736, 13.46), 1.0)


# ---------------------------------------------------------------- where the rain came in

## Three panes gone and the ceiling after them. Under it all the boards have gone black and
## cupped (living_shell.py) and moss has the wall; three steps away there is only dust.
static func _rain(b: Building) -> void:
	_shards(b, Rect2(13.62, 13.64, 1.4, 0.2), F + 0.606, 14)
	_shards(b, Rect2(13.5, 12.95, 1.7, 0.9), F + 0.007, 34)
	for i in 6:         # the green between them is in the boards' own shader
		var near := pow(b._rng.randf(), 1.8)
		Greens.moss(b, Vector3(BROKEN + b._rng.randfn(0.0, 0.42), F + 0.002, SOUTH - 0.05 - near * 1.05), Vector3.UP)
	for i in 3:
		Greens.moss(b, Vector3(BROKEN + b._rng.randf_range(-0.75, 0.75), F + 0.05 + b._rng.randf() * 0.42, SOUTH - 0.014), Vector3.FORWARD)
	for i in 2:
		Greens.moss(b, Vector3(BROKEN + b._rng.randf_range(-0.7, 0.7), F + 0.604, 13.78), Vector3.UP, "b" if i % 2 else "a")
	Greens.ledge(b, Vector3(14.62, F + 0.604, 13.662), Vector3.FORWARD)
	Greens.ledge(b, Vector3(14.05, F + 0.604, 13.662), Vector3.FORWARD, "moss_d", 0.8)
	Greens.on(b, "fern_b", Vector3(14.86, F + 0.604, 13.80), Vector3.UP, 1.0)
	Greens.on(b, "ivy_b", Vector3(13.95, F + 0.004, 13.62), Vector3.UP, 2.0)
	Greens.on(b, "fern_c", Vector3(14.78, F - 0.01, 13.66), Vector3.UP, 0.4, 0.8)
	Greens.on(b, "grass_a", Vector3(13.86, F, 13.40), Vector3.UP, 0.9)


static func _shards(b: Building, rect: Rect2, y: float, count: int) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in count:
		var at := Vector3(rect.position.x + b._rng.randf() * rect.size.x, y, rect.position.y + b._rng.randf() * rect.size.y)
		var r := b._rng.randf_range(0.012, 0.05)
		var a := b._rng.randf() * TAU
		var pts: Array[Vector3] = []
		for k in 3:
			pts.append(at + Vector3(cos(a + k * 2.1) * r, b._rng.randf() * r * 0.22, sin(a + k * 2.1) * r * b._rng.randf_range(0.35, 1.0)))
		for p in pts:
			st.add_vertex(p)
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = Home.glass(0.5)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(mi)


# ---------------------------------------------------------------- the hall

## By the front door (owner_17_hall_untouched.jpg): the coats they did not need that day, the shoes
## they did not put on, the keys nobody took because somebody was at home.
static func _hall(b: Building, marks: Home.Marks) -> void:
	b._deco(Home.part("living/hall", "hooks"), HOOKS)
	for c: Array in [[&"coat_man", Vector3(-0.195, 0.002, 0.030)], [&"scarf", Vector3(0.0, 0.020, 0.088)], [&"coat_woman", Vector3(0.165, 0.002, 0.032)]]:
		_hang(b, c[0], HOOKS * Transform3D(Basis.IDENTITY, c[1]))
	# The low one, put up at the height of somebody of five. That coat was never needed again.
	var faded := Home.skin("living/wood").duplicate() as ShaderMaterial
	faded.set_shader_parameter(&"tint", Color(0.66, 0.50, 0.44))        # it was the blue of a toy
	var low := Transform3D(Basis(Vector3.UP, PI), Vector3(13.42, F + 1.10, 7.882))
	b._deco(Home.part("living/wood", "low_hook", faded), low)
	_hang(b, &"coat_small", low * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.003, 0.002)))
	# The mat, and on it everybody's other shoes, heels to the wall.
	b._deco(Home.part("living/hall", "mat"), Transform3D(Basis(Vector3.UP, PI + 0.022), Vector3(12.82, F + 0.002, 7.625)))
	marks.add(Vector3(12.82, F, 7.63), Vector3.UP, Vector2(1.3, 0.62), Color(0, 0, 0, 0.55), 0.35, false)
	var old := Home.skin("living/worn").duplicate() as ShaderMaterial      # a second pair of hers, browner
	old.set_shader_parameter(&"tint", Color(0.33, 0.24, 0.165).linear_to_srgb())
	for s: Array in [["boot_r", 13.255, 0.04, Vector3(0.105, 0.17, 0.30)], ["boot_l", 13.130, -0.07, Vector3(0.105, 0.17, 0.30)], ["shoe_r", 12.955, 0.03, Vector3(0.085, 0.085, 0.25)], ["shoe_l", 12.858, -0.02, Vector3(0.085, 0.085, 0.25)],
			["shoe_r", 12.700, 0.16, Vector3(0.085, 0.085, 0.25), old], ["shoe_l", 12.590, 0.05, Vector3(0.085, 0.085, 0.25), old], ["small_r", 12.435, -0.06, Vector3(0.075, 0.09, 0.22)], ["small_l", 12.350, 0.10, Vector3(0.075, 0.09, 0.22)]]:
		var look := Home.build("living/worn", [s[0]])
		if s.size() > 4:
			(look.get_child(0) as MeshInstance3D).material_override = s[4]
		var shoe := _stand(b, look, s[3], Vector3(s[1], F + 0.011, 7.665 - (0.02 if s[0] == "shoe_l" else 0.0)), PI + float(s[2]), &"wood", 0.4, true, "Shoe")
		marks.under(shoe, F + 0.011, 0.55, 1.2)
	_chest(b, marks)
	# The lamp, the switch by the door, a view of somewhere over the chest.
	b._deco(Home.part("living/hall", "lamp", _glass_lamp()), Transform3D(Basis(Vector3.UP, 0.5), Vector3(11.90, Building.TOP - 0.021, 6.30)))
	b._deco(Home.part("living/hall", "switch"), Transform3D(Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.BACK, 0.02), Vector3(10.322, F + 1.22, 7.56)))
	_hung(b, "photo_big", &"landscape", Vector2(0.15, 0.1125), Transform3D(Basis(Vector3.BACK, -0.03).scaled(Vector3(2.1, 2.1, 1.2)), Vector3(10.86, F + 1.60, 4.728)))
	# Somebody small sat down behind the door, out of the draught, and waited. The dust was thinner there once.
	marks.add(Vector3(10.52, F + 0.001, 5.62), Vector3.UP, Vector2(0.26, 0.30), Color(0.075, 0.052, 0.034, 0.5), 0.6, true, 0.10)
	marks.under(_thing(b, &"rabbit", Vector3(10.47, F, 5.95), PI * 0.5 - 0.2), F, 0.62, 1.05)
	const S := 7.884
	const N := 4.716
	const T := Building.TOP - 0.03
	_webs(b, [
		# where walls meet the ceiling, and across the doors nobody has opened
		[1, Vector3(10.32, T, S), Vector3(10.32, T, 7.0), Vector3(11.05, T, S), 0.10], [0, Vector3(10.32, T, S), Vector3(10.32, 5.45, S), Vector3(10.95, T, S), 0.03], [1, Vector3(10.32, T, N), Vector3(10.95, T, N), Vector3(10.32, T, 5.45), 0.12],
		[0, Vector3(10.32, T, N), Vector3(10.32, 5.35, N), Vector3(10.33, T, 5.40), 0.03], [0, Vector3(12.10, 5.24, S), Vector3(12.10, 4.72, S - 0.02), Vector3(11.55, 5.26, S), 0.02], [1, Vector3(13.35, T, S), Vector3(12.62, T, S), Vector3(13.35, T, 7.20), 0.10],
		# from the hooks to the wall, from the coats to each other
		[0, Vector3(12.54, F + 1.72, 7.87), Vector3(12.54, F + 2.12, S), Vector3(12.22, F + 1.70, S), 0.02], [1, Vector3(13.07, F + 1.74, 7.82), Vector3(13.40, F + 1.96, S), Vector3(13.09, F + 1.40, 7.80), 0.05],
		# the chest: to the wall, under its top, round the bowl
		[1, Vector3(11.14, F + 0.80, 4.74), Vector3(11.14, F + 0.80, 5.06), Vector3(11.17, F + 1.34, N), 0.06], [0, Vector3(11.145, F + 0.02, 4.74), Vector3(11.145, F + 0.62, 4.76), Vector3(11.44, F + 0.02, N), 0.04], [0, Vector3(10.70, F + 0.885, 4.80), Vector3(10.60, F + 1.28, N), Vector3(10.90, F + 0.82, 4.74), 0.02],
		# the lamp
		[1, Vector3(11.90, T - 0.02, 6.30), Vector3(12.09, T - 0.05, 6.30), Vector3(12.55, T + 0.01, 6.85), 0.10], [0, Vector3(11.74, T - 0.05, 6.22), Vector3(11.30, T + 0.01, 5.95), Vector3(11.78, T - 0.09, 6.42), 0.05]])


## Beside the door, with what people empty out of their pockets.
static func _chest(b: Building, marks: Home.Marks) -> void:
	var at := Transform3D(Basis(Vector3.UP, 0.012), Vector3(10.86, F, 4.930))
	var body := _fixed(b, Home.part("living/hall", "chest"), at, [[Vector3(-0.28, 0.0, -0.20), Vector3(0.28, 0.632, 0.20)], [Vector3(-0.294, 0.772, -0.214), Vector3(0.294, 0.80, 0.214)], [Vector3(-0.28, 0.6, -0.20), Vector3(-0.262, 0.79, 0.19)], [Vector3(0.262, 0.6, -0.20), Vector3(0.28, 0.79, 0.19)]])
	marks.add(at.origin + Vector3(0.0, 0.0, 0.05), Vector3.UP, Vector2(0.82, 0.66), Color(0, 0, 0, 0.68), 0.5, false)
	marks.add(Vector3(10.86, F + 0.50, 4.708), Vector3.BACK, Vector2(0.9, 1.3), Color(0, 0, 0, 0.45), 0.5, false)
	var tray := _slide(b, body, Home.part("living/hall", "chest_drawer"), Vector3(0.0, 0.644, 0.199), Vector3(0.50, 0.105, 0.33), "Drawer")
	tray.value = 0.035
	b._item(&"road_map", Vector3(-0.04, 0.014, -0.16), 0.08, tray)
	b._item(&"candles", Vector3(0.17, 0.014, -0.10), 1.35, tray)
	var bowl := _stand(b, Home.build("living/hall", ["bowl"]), Vector3(0.235, 0.088, 0.235), at * Vector3(-0.115, 0.802, -0.045), 0.6, &"glass", 0.9, true, "Bowl of keys", true)
	bowl.loud_scale = 0.9
	_stand(b, Home.build("living/hall", ["sunglasses"]), Vector3(0.145, 0.03, 0.055), at * Vector3(0.045, 0.802, 0.115), -0.22, &"wood", 0.04, true, "Sunglasses")
	_stand(b, Home.build("living/hall", ["keyring"]), Vector3(0.10, 0.010, 0.075), at * Vector3(0.190, 0.802, 0.055), 0.5, &"metal", 0.06, true, "House keys")


static func _glass_lamp() -> ShaderMaterial:
	if not Home._mats.has("bowl"):
		var m := Home.skin("living/hall").duplicate() as ShaderMaterial
		m.set_shader_parameter(&"through", 0.35)
		Home._mats["bowl"] = m
	return Home._mats["bowl"]


## Cobwebs with the bedroom's picture (tools/models/bed_webs.py): [0 a wheel or 1 a felted sheet, the
## corner it was begun in, the two ends it is held by, how far it sags]. One mesh for each zone.
static func _webs(b: Building, hung: Array) -> void:
	if b.for_baking:
		return
	const N := 6
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w: Array in hung:
		var o: Vector3 = w[1]
		var a := (w[2] as Vector3) - o
		var c := (w[3] as Vector3) - o
		var point := func(i: int, k: int) -> void:
			var u := float(i) / N
			var v := float(k) / N
			st.set_uv(Vector2((u * 0.995 + float(w[0])) * 0.5, 1.0 - v))
			st.set_normal(a.cross(c).normalized())
			st.add_vertex(o + a * u + c * v + Vector3.DOWN * float(w[4]) * 4.0 * u * v + a.cross(c).normalized() * 0.02 * sin(u * 5.0 + v * 3.0) * u * v)
		for i in N:
			for k in N - i:
				for q: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1)]:
					point.call(i + q.x, k + q.y)
				if i + k < N - 1:
					for q: Vector2i in [Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1)]:
						point.call(i + q.x, k + q.y)
	var mi := MeshInstance3D.new()
	mi.name = "Webs"
	mi.mesh = st.commit()
	if not Home._mats.has("webs"):
		Home._mats["webs"] = BedKit.mat(&"webs").duplicate()
		(Home._mats["webs"] as ShaderMaterial).set_shader_parameter(&"grey", 0.55)
	mi.material_override = Home._mats["webs"]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.layers = Building.PLANT_LAYER
	b._put(mi)


## Hanging: it stays where it is until a hand takes it.
static func _hang(b: Building, id: StringName, xf: Transform3D) -> void:
	var l := Loose.from_item(id)
	l.freeze = true
	l.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
	var hem: float = (l.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.get_aabb().position.y
	l.transform = Transform3D(xf.basis, xf.origin + Vector3(0.0, hem + l.size.y * 0.5, 0.0))
	for g in l.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).lod_bias = 0.7
	b._put(l)
	b.loose.append(l)


# ---------------------------------------------------------------- what fell, blew in and was trodden

const CHALK := [Color(0.30, 0.272, 0.215), Color(0.215, 0.19, 0.148), Color(0.165, 0.145, 0.112), Color(0.33, 0.29, 0.20), Color(0.10, 0.076, 0.052), Color(0.115, 0.06, 0.042)]


## One leaf for HeroWard._lay: [place, up, turn, size, kind, curl, fold, wet, light, face down].
static func _leaf(r: RandomNumberGenerator, p: Vector3, tilt: float, wet: float) -> Array:
	var up := Vector3(r.randfn(0.0, tilt), 1.0, r.randfn(0.0, tilt)).normalized()
	return [p, up, r.randf() * TAU, r.randf_range(0.045, 0.105), r.randi() % 8, r.randf_range(-0.6, 1.8), r.randf_range(0.05, 0.7), wet, r.randf_range(0.6, 1.0), r.randf() < 0.4]


static func _drop_leaves(b: Building, beds: Array) -> void:
	var m := ShaderMaterial.new()
	m.shader = HeroFloor.LITTER
	m.set_shader_parameter(&"albedo_tex", load(HeroFloor.TEX % "leaves_diff"))
	m.set_shader_parameter(&"normal_tex", load(HeroFloor.TEX % "leaves_nor"))
	var close := HeroFloor._leaf_mesh([0.0, 0.17, 0.42, 0.72, 1.0], [0.0, 0.98, 1.0, 0.76, 0.0])
	var far := HeroFloor._leaf_mesh([0.0, 0.4, 1.0], [0.0, 1.05, 0.0])
	for rows: Array in beds:
		HeroWard._lay(b, m, rows, close, 1, 0.0, 2.4, false)
		HeroWard._lay(b, m, rows, far, 1, 2.4, 12.0, false)


## Heaps of crumbs: [middle, spread along x and z, how many, biggest, which of CHALK it mostly is].
static func _drop_crumbs(b: Building, heaps: Array, lo: Vector3, hi: Vector3) -> void:
	var bits: Array = []
	for h: Array in heaps:
		for i in int(h[2]):
			var off := Vector2(b._rng.randfn(0.0, 0.6), b._rng.randfn(0.0, 0.6)) * (h[1] as Vector2)
			var p: Vector3 = (h[0] as Vector3) + Vector3(off.x, 0.0, off.y)
			p.x = clampf(p.x, lo.x, hi.x)
			p.z = clampf(p.z, lo.z, hi.z)
			var size := lerpf(0.005, float(h[3]), pow(b._rng.randf(), 4.0))
			var tone: Color = CHALK[h[4] if b._rng.randf() < 0.6 else b._rng.randi() % CHALK.size()]
			bits.append([p + Vector3(0, size * 0.16, 0), size, b._rng.randf_range(0.2, 0.7), tone, 0.8])
	HeroWard.crumbs(b, bits, b._rng)


## Scales of distemper off the ceiling and scraps of paper: saucers with a broken rim, some face down.
## [middle, spread along x and z, how many, biggest].
static func _drop_flakes(b: Building, heaps: Array, lo: Vector3, hi: Vector3, level: Callable = Callable()) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim: Array[Vector3] = []
	for i in 7:
		var a := i * TAU / 7.0
		rim.append(Vector3(cos(a), 0.0, sin(a)) * [0.50, 0.36, 0.47, 0.30, 0.52, 0.41, 0.33][i] + Vector3.UP * [0.16, 0.05, 0.02, 0.10, 0.22, 0.04, 0.09][i])
	st.set_smooth_group(0)
	for i in 7:
		for p: Vector3 in [Vector3(0.03, 0.0, -0.02), rim[i], rim[(i + 1) % 7]]:
			st.add_vertex(p)
	st.generate_normals()
	var rows: Array = []
	var r := b._rng
	for h: Array in heaps:
		for i in int(h[2]):
			var off := Vector2(r.randfn(0.0, 0.6), r.randfn(0.0, 0.6)) * (h[1] as Vector2)
			var p := ((h[0] as Vector3) + Vector3(off.x, 0.0, off.y))
			if h.size() > 4:        # on a table or a seat, and only there
				var room := (h[4] as Vector2) * 0.5
				p.x = h[0].x + clampf(off.x, -room.x, room.x)
				p.z = h[0].z + clampf(off.y, -room.y, room.y)
			else:
				p = p.clamp(lo, hi)
			if level.is_valid():
				p.y += level.call(p.x, p.z)
			rows.append([p, lerpf(0.010, float(h[3]), pow(r.randf(), 2.6))])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = st.commit()
	mm.instance_count = rows.size()
	for i in rows.size():
		var over := r.randf() < 0.45
		var frame := HeroFloor._turned(Vector3(r.randfn(0.0, 0.09), 1.0, r.randfn(0.0, 0.09)).normalized(), r.randf() * TAU)
		var size: float = rows[i][1]
		var flat_ := frame.scaled_local(Vector3(1.0, (-1.0 if over else 1.0) * r.randf_range(0.4, 1.1), r.randf_range(0.55, 1.0)) * size)
		mm.set_instance_transform(i, Transform3D(flat_, (rows[i][0] as Vector3) + Vector3.UP * (size * (0.20 if over else 0.02) + 0.002)))
		var tone := r.randf_range(0.6, 1.0)
		var c: Color = [Color(0.27, 0.252, 0.205), Color(0.25, 0.222, 0.165), Color(0.175, 0.15, 0.112), Color(0.30, 0.285, 0.24)][r.randi() % 4]
		mm.set_instance_color(i, Color(c.r * tone, c.g * tone, c.b * tone, 0.9))
	var m := Mats._shader_mat(HeroFloor.CRUMB, {})
	HeroFloor._show(b, mm, m, 0.0, 9.0, false)


static func _litter(b: Building) -> void:
	_drop_flakes(b, [[Vector3(12.4, F, 11.4), Vector2(3.4, 2.8), 230, 0.050], [Vector3(14.4, F, 12.9), Vector2(1.2, 0.9), 150, 0.075], [Vector3(9.3, F, 11.0), Vector2(0.16, 2.6), 60, 0.045],
		[Vector3(12.0, F, 13.78), Vector2(2.8, 0.10), 80, 0.06], [Vector3(13.2, F, 8.25), Vector2(2.4, 0.12), 60, 0.05], [Vector3(10.1, F, 9.0), Vector2(0.4, 0.4), 40, 0.06],
		[Vector3(11.10, F + 0.437, 10.74), Vector2(0.35, 0.7), 26, 0.030, Vector2(0.52, 1.08)], [Vector3(10.16, F + 0.476, 10.68), Vector2(0.3, 1.0), 40, 0.034, Vector2(0.36, 1.66)], [Vector3(9.94, F + 0.660, 9.68), Vector2(0.3, 0.1), 8, 0.022, Vector2(0.6, 0.10)],
		[Vector3(11.3, F + 0.010, 10.8), Vector2(1.2, 1.9), 60, 0.036, Vector2(1.6, 2.6)], [Vector3(14.52, F + 0.764, 11.62), Vector2(0.7, 0.5), 30, 0.028, Vector2(1.1, 0.66)], [Vector3(13.09, F + 0.482, 13.60), Vector2(0.7, 0.2), 14, 0.024, Vector2(1.1, 0.25)]], Vector3(9.14, F, 8.15), Vector3(15.85, F, 13.85))
	var r := b._rng
	var wet_end: Array = []
	var dry_end: Array = []
	# Through the broken panes: a bank under the sill, more against the fridge and the skirting, a trail inwards.
	for i in 210:
		var off := absf(r.randfn(0.0, 0.42))
		var x := BROKEN + r.randfn(0.0, 0.52)
		wet_end.append(_leaf(r, Vector3(clampf(x, 12.6, 15.1), F + 0.006 + 0.06 * exp(-off * 5.0) * r.randf(), SOUTH - 0.05 - off), 0.35, 0.7 * exp(-off * 1.5)))
	for i in 60:
		wet_end.append(_leaf(r, Vector3(15.10 - absf(r.randfn(0.0, 0.10)), F + 0.008 + 0.04 * r.randf(), r.randf_range(12.8, 13.8)), 0.6, 0.5))
	for i in 26:
		wet_end.append(_leaf(r, Vector3(BROKEN + r.randf_range(-0.7, 0.7), F + 0.612, r.randf_range(13.69, 13.84)), 0.5, 0.6))
	for i in 70:
		wet_end.append(_leaf(r, Vector3(r.randf_range(11.6, 15.7), F + 0.007, 13.84 - absf(r.randfn(0.0, 0.10))), 0.45, 0.2))
	for i in 95:
		var t := pow(r.randf(), 0.8)
		dry_end.append(_leaf(r, Vector3(lerpf(14.2, 9.4, t) + r.randfn(0.0, 0.7), F + 0.006, lerpf(13.0, 9.2, t * r.randf()) + r.randfn(0.0, 0.5)).clamp(Vector3(9.2, F, 8.25), Vector3(15.6, F + 0.02, 13.8)), 0.2, 0.0))
	for i in 44:          # and what the draught swept under things
		var foot: Vector3 = [Vector3(10.06, F, 10.4), Vector3(9.7, F, 11.6), Vector3(13.0, F, 12.5), Vector3(15.3, F, 10.4)][r.randi() % 4]
		dry_end.append(_leaf(r, foot + Vector3(r.randfn(0.0, 0.16), 0.007 + 0.02 * r.randf(), r.randfn(0.0, 0.5)), 0.4, 0.0))
	_drop_leaves(b, [wet_end, dry_end])
	_drop_crumbs(b, [[Vector3(14.75, F, 13.15), Vector2(0.55, 0.62), 420, 0.055, 0], [Vector3(15.0, F, 12.6), Vector2(0.5, 0.4), 130, 0.035, 1], [Vector3(BROKEN, F + 0.604, 13.77), Vector2(0.7, 0.05), 90, 0.018, 1],
		[Vector3(12.6, F, 13.82), Vector2(1.6, 0.05), 150, 0.026, 0], [Vector3(9.18, F, 9.0), Vector2(0.06, 0.6), 90, 0.03, 3], [Vector3(15.8, F, 11.0), Vector2(0.06, 0.9), 120, 0.028, 1], [Vector3(14.1, F, 8.2), Vector2(0.9, 0.06), 120, 0.03, 0],
		[Vector3(10.1, F, 9.1), Vector2(0.45, 0.35), 90, 0.03, 0], [Vector3(12.5, F, 10.6), Vector2(2.6, 2.0), 190, 0.012, 2], [Vector3(12.2, F, 13.4), Vector2(0.4, 0.3), 70, 0.028, 0]],
		Vector3(9.14, F, 8.15), Vector3(15.85, F, 13.85))


static func _hall_litter(b: Building) -> void:
	var r := b._rng
	_drop_flakes(b, [[Vector3(14.5, F, 6.5), Vector2(1.7, 1.6), 190, 0.085], [Vector3(12.2, F, 6.2), Vector2(2.0, 1.6), 90, 0.045], [Vector3(12.6, F, 4.80), Vector2(2.4, 0.08), 60, 0.05], [Vector3(11.2, F, 7.80), Vector2(0.9, 0.06), 24, 0.04]],
		Vector3(10.34, F, 4.76), Vector3(15.85, F, 7.86), HeroLiving.heap_at)
	var rows: Array = []
	for i in 120:         # on the heap itself, in its hollows
		var p := Vector3(r.randf_range(13.6, 15.8), F, r.randf_range(5.2, 7.8))
		p.y += HeroLiving.heap_at(p.x, p.z) + 0.012
		rows.append(_leaf(r, p, 0.45, 0.6))
	for i in 260:
		var far := pow(r.randf(), 0.6)
		var x := lerpf(12.0, 15.8, far) + r.randfn(0.0, 0.25)
		var side := 1.0 if r.randf() < 0.5 else -1.0
		var z := 6.3 + side * (1.52 - absf(r.randfn(0.0, lerpf(0.18, 0.75, far))))
		rows.append(_leaf(r, Vector3(clampf(x, 10.5, 15.8), F + 0.006 + 0.03 * r.randf() * far, clampf(z, 4.78, 7.84)), 0.35, 0.6 * far * far))
	for i in 26:
		rows.append(_leaf(r, Vector3(r.randf_range(10.4, 12.6), F + 0.006, r.randf_range(4.8, 7.8)), 0.2, 0.0))
	_drop_leaves(b, [rows])
	_drop_crumbs(b, [[Vector3(14.6, F, 6.5), Vector2(1.0, 1.1), 420, 0.06, 0], [Vector3(14.7, F, 7.82), Vector2(1.0, 0.05), 130, 0.035, 1], [Vector3(14.6, F, 4.8), Vector2(1.1, 0.06), 140, 0.035, 1], [Vector3(10.4, F, 5.4), Vector2(0.07, 0.6), 60, 0.022, 3],
		[Vector3(11.5, F, 6.3), Vector2(1.2, 1.2), 90, 0.011, 2]], Vector3(10.34, F, 4.74), Vector3(15.85, F, 7.86))
