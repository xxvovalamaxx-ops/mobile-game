class_name DressFlatLiving
extends RefCounted
## The apartment's living room and the near half of its hall: one hour, stopped.
##
## Read it in the order it happened. Four people were at supper. Somebody ran in;
## chairs went back, one went over. They had an hour. The map came out, and the
## suitcase: one side of it folded, the other thrown. The plates were wrapped,
## the photographs taken down, a drawer pulled right out and left where it fell.
## The smallest one's scarf was put ready on the box by the door. Then they ran.
## Nothing here says who was missing: three spoons, one pair of shoes, one hook.
##
## Everything a hand could lift is a body of its own. Only what is too heavy to
## lift alone (sofa, dresser, the laid table) stands still.

const F := Building.UP
const WEST := 9.1            # faces of the walls
const EAST := 15.9
const NORTH := 8.1
const SOUTH := 13.9
const TABLE := Vector3(12.98, F, 12.32)
const TABLE_TOP := F + 0.762
const SOFA := Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(9.60, F, 10.36))
const DRESSER := Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(9.345, F, 12.58))
const HOOKS := Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.BACK, -0.012), Vector3(12.80, F + 1.68, 7.882))
const W_WINDOW := 11.35      # still whole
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
	_supper(b, marks)
	_sofa(b, marks)
	_dresser(b, marks)
	_kitchenette(b, marks)
	_rain(b)
	_litter(b)
	marks.build()
	b._put(marks)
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
			if long < 0.22 or String(mi.name).begins_with("curtain"):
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
	l.display_name = called
	return l


static func _thing(b: Building, id: StringName, pos: Vector3, yaw: float = 0.0, tilt: Basis = Basis.IDENTITY) -> Loose:
	var l := Loose.from_item(id)
	l.transform = Transform3D(Basis(Vector3.UP, yaw) * tilt, pos + Vector3(0.0, l.size.y * 0.5 + 0.002, 0.0))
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
	# Two still hang. The rest were taken down in a minute, nails and all.
	var gilt := _hung(b, "frame_gilt", &"landscape", Vector2(0.626, 0.47), Transform3D(Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.BACK, 0.035), Vector3(WEST + 0.020, F + 1.78, 10.28)))
	gilt.name = "Landscape"
	_hung(b, "frame_oval", &"ancestor", Vector2(0.222, 0.28), Transform3D(Basis(Vector3.UP, PI) * Basis(Vector3.BACK, -0.02), Vector3(12.86, F + 1.72, SOUTH - 0.020)))
	# The nails stayed. (The paler paper where the pictures hung is in living_shell.gdshader, GAPS.)
	for nail: Array in [[Vector3(WEST, F + 2.09, 9.42), Vector3.RIGHT], [Vector3(WEST, F + 1.72, 11.02), Vector3.RIGHT], [Vector3(WEST, F + 2.17, 11.06), Vector3.RIGHT], [Vector3(EAST, F + 1.85, 12.28), Vector3.LEFT], [Vector3(10.05, F + 1.99, SOUTH), Vector3.FORWARD]]:
		_bar(b, nail[0], (nail[0] as Vector3) + (nail[1] as Vector3) * 0.038 + Vector3.UP * 0.007, 0.0017, &"metal")


static func _hung(b: Building, frame: String, cell: StringName, size: Vector2, xf: Transform3D) -> Node3D:
	var vis := Home.build("living/things", [frame])
	var pic := Home.print_of(cell, size)
	pic.position.z = 0.0075
	vis.add_child(pic)
	return b._deco(vis, xf)


# ---------------------------------------------------------------- windows

static func _windows(b: Building) -> void:
	for x: float in [W_WINDOW, BROKEN]:
		b._box(Vector3(x - 0.86, F + 0.568, 13.66), Vector3(x + 0.86, F + 0.604, SOUTH), &"casing", true, 1, false)
	b._box(Vector3(15.68, F + 0.568, 10.04), Vector3(EAST, F + 0.604, 11.76), &"casing", true, 1, false)
	# [piece, corner of its rod, yaw, width of the panel compared with the model].
	for c: Array in [["curtain_a", Vector3(12.24, F + 2.44, SOUTH), PI, 1.0, 0.45], ["curtain_b", Vector3(10.90, F + 2.44, SOUTH), PI, 1.0, 0.5],
			["curtain_b", Vector3(15.20, F + 2.44, SOUTH), PI, 0.92, 0.75], ["curtain_c", Vector3(13.92, F + 2.44, SOUTH), PI, 1.0, 0.8],
			["curtain_a", Vector3(EAST, F + 2.44, 10.02), -PI * 0.5, 0.95, 0.55], ["curtain_c", Vector3(EAST, F + 2.44, 11.36), -PI * 0.5, 1.0, 0.5]]:
		var cloth := Home.lace(c[0], 0.07 if c[4] < 0.7 else 0.13, c[4])
		cloth.layers = Building.PLANT_LAYER          # they move, so only the torch may shadow them
		b._deco(cloth, Transform3D(Basis(Vector3.UP, c[2]).scaled_local(Vector3(c[3], 1.0, 1.0)), (c[1] as Vector3) + Basis(Vector3.UP, c[2]) * Vector3(0.0, 0.0, 0.062)))      # clear of the casing
	for rod: Array in [[Vector3(10.42, F + 2.445, 13.785), Vector3(12.30, F + 2.445, 13.785)], [Vector3(13.40, F + 2.445, 13.785), Vector3(15.28, F + 2.425, 13.785)], [Vector3(15.785, F + 2.445, 9.95), Vector3(15.785, F + 2.445, 11.84)]]:
		_bar(b, rod[0], rod[1], 0.009, &"metal")
		for end: Vector3 in [rod[0], rod[1]]:
			var ball := SphereMesh.new()
			ball.radius = 0.019
			ball.height = 0.038
			ball.radial_segments = 10
			ball.rings = 5
			b._batch(ball, Transform3D(Basis.IDENTITY, end), &"metal")
	# The wireless, on the sill where the reception was; behind it a plant that did not wait.
	_thing(b, &"radio", Vector3(11.12, F + 0.604, 13.772), PI + 0.10)
	var pot := _stand(b, Home.build("living/things", ["pot"]), Vector3(0.138, 0.115, 0.138), Vector3(11.72, F + 0.604, 13.77), 0.4, &"glass", 1.1, true, "Flowerpot", true)
	pot.loud_scale = 0.9
	for i in 7:
		var a := b._rng.randf() * TAU
		var foot := Vector3(11.72 + cos(a) * 0.02, F + 0.71, 13.77 + sin(a) * 0.02)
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
		_thing(b, &"supper_plate", at + face * Vector3(0.0, 0.0, 0.165), b._rng.randf() * TAU)
		for tool: Array in [["fork", 0.165, 0.10], ["knife", -0.155, -0.06], ["spoon", -0.192, 0.05]]:
			if tool[0] == "spoon" and who != &"mother":
				continue           # three of them are laid in a row, one floor up and forty steps from here
			var lie: Vector3 = at + face * Vector3(tool[1], 0.0, 0.16)
			var turn: float = seat[1] + PI + float(tool[2]) * b._rng.randf_range(0.4, 1.6)
			if who == &"older" and tool[0] == "fork":
				lie = at + face * Vector3(0.02, 0.022, 0.13)       # put down on the plate, half a mouthful on it
				turn += 0.7
			var piece := _stand(b, Home.build("living/things", [tool[0]]), Vector3(0.024, 0.012, 0.21), lie, turn, &"metal", 0.05, true, (tool[0] as String).capitalize())
			(piece.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if who == &"smallest":
			_thing(b, &"cup", at + face * Vector3(-0.13, 0.0, 0.31), 2.2)      # a cup: glasses got broken
		elif who == &"father":
			_thing(b, &"tumbler", at + face * Vector3(-0.17, 0.0, 0.33), 1.0, Basis(Vector3.RIGHT, PI * 0.5) * Basis(Vector3.UP, 0.4)).position.y = TABLE_TOP + 0.034
		else:
			_thing(b, &"tumbler", at + face * Vector3(-0.15, 0.0, 0.32))
	_stand(b, Home.build("living/things", ["jug"]), Vector3(0.15, 0.22, 0.15), Vector3(13.10, TABLE_TOP, 12.27), 2.3, &"metal", 0.7, true, "Enamel jug", true)
	_thing(b, &"road_map", Vector3(12.86, TABLE_TOP + 0.001, 12.40), 0.62)
	# Chairs: three pushed back, one that went over with whoever was on it.
	for c: Array in [["chair_a", Vector3(12.70, F, 11.46), 0.42], ["chair_b", Vector3(13.32, F, 13.24), PI + 0.24], ["chair_a", Vector3(14.16, F, 12.24), -PI * 0.5 - 0.36]]:
		marks.under(_stand(b, Home.build("living/wood", [c[0]]), Vector3(0.40, 0.87, 0.46), c[1], c[2], &"wood", 4.2, false, "Chair"), F, 0.5, 1.15)
	var fallen := _stand(b, Home.build("living/wood", ["chair_b"]), Vector3(0.40, 0.87, 0.46), Vector3(11.92, F, 12.02), 1.15, &"wood", 4.2, false, "Chair", false, Basis(Vector3.RIGHT, -PI * 0.5 - 0.05))
	fallen.position.y = F + 0.249
	marks.under(fallen, F, 0.5, 1.0)
	# A plate went with it.
	for piece: Dictionary in Shatter.cut(&"plate"):
		var bit := MeshInstance3D.new()
		bit.mesh = piece.mesh
		bit.material_override = Mats.flat(Color(0.62, 0.59, 0.51), 0.45)
		bit.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var a := b._rng.randf() * TAU
		var far := 0.05 + 0.30 * b._rng.randf()
		var flat := (piece.at as Transform3D).basis * Basis(Vector3.RIGHT, b._rng.randf_range(-0.2, 0.2))
		b._deco(bit, Transform3D(flat, Vector3(12.02 + cos(a) * far, F + 0.006, 11.48 + sin(a) * far * 0.8)))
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
	var vis := Node3D.new()
	var frame := Home.part("living/sofa", "sofa")
	frame.lod_bias = 0.8
	vis.add_child(frame)
	vis.add_child(Home.lace("throw", 0.0, 0.5))
	_fixed(b, vis, SOFA, [[Vector3(-0.83, 0.0, -0.32), Vector3(0.83, 0.475, 0.42)], [Vector3(-0.955, 0.0, -0.39), Vector3(-0.82, 0.62, 0.41)], [Vector3(0.82, 0.0, -0.39), Vector3(0.955, 0.62, 0.41)], [Vector3(-0.84, 0.0, -0.42), Vector3(0.84, 0.83, -0.22)]])
	marks.add(SOFA.origin + Vector3(0.03, 0, 0), Vector3.UP, Vector2(1.22, 2.35), Color(0, 0, 0, 0.72), 0.6, false)
	# The suitcase. The lid leans on the back of the sofa.
	var case_ := Home.build("living/case", ["base", "lid", "folded", "thrown"])
	var lid := case_.get_node("lid") as Node3D
	lid.position = Vector3(0.0, 0.135, -0.215)
	lid.rotation.x = -deg_to_rad(101.0)
	var l := _stand(b, case_, Vector3(0.64, 0.14, 0.43), SOFA * Vector3(-0.30, 0.476, 0.09), PI * 0.5 + 0.13, &"wood", 6.5, true, "Suitcase", false, Basis(Vector3.RIGHT, 0.03))
	_hollow(l, [[Vector3(-0.32, 0.0, -0.215), Vector3(0.32, 0.12, 0.215)], [Vector3(-0.32, 0.135, -0.30), Vector3(0.32, 0.55, -0.235)]])
	l.as_item(&"suitcase")
	_stand(b, Home.build("living/sofa", ["cushion"]), Vector3(0.40, 0.16, 0.40), SOFA * Vector3(-0.60, 0.60, -0.10), PI * 0.5, &"cloth", 0.5, true, "Cushion", false, Basis(Vector3.BACK, 0.5) * Basis(Vector3.RIGHT, 1.15)).position.y = F + 0.655


# ---------------------------------------------------------------- the dresser

static func _dresser(b: Building, marks: Home.Marks) -> void:
	var w := 0.62
	var body := _fixed(b, Home.part("living/wood", "dresser"), DRESSER, [
		[Vector3(-w, 0.0, -0.23), Vector3(-w + 0.02, 0.88, 0.23)], [Vector3(w - 0.02, 0.0, -0.23), Vector3(w, 0.88, 0.23)], [Vector3(-w, 0.05, -0.23), Vector3(w, 0.108, 0.21)], [Vector3(-w, 0.38, -0.23), Vector3(w, 0.395, 0.16)],
		[Vector3(-w, 0.684, -0.23), Vector3(w, 0.702, 0.22)], [Vector3(-0.011, 0.1, -0.23), Vector3(0.011, 0.88, 0.22)], [Vector3(-w, 0.10, -0.23), Vector3(w, 1.95, -0.222)], [Vector3(-w - 0.01, 0.88, -0.23), Vector3(w + 0.01, 0.909, 0.245)],
		[Vector3(-w, 0.909, -0.23), Vector3(-w + 0.03, 2.0, 0.08)], [Vector3(w - 0.03, 0.909, -0.23), Vector3(w, 2.0, 0.08)], [Vector3(-w, 1.112, -0.23), Vector3(w, 1.13, 0.06)], [Vector3(-w, 1.39, -0.23), Vector3(w, 1.403, 0.045)],
		[Vector3(-w, 1.65, -0.23), Vector3(w, 1.663, 0.045)], [Vector3(-w - 0.03, 1.94, -0.23), Vector3(w + 0.03, 2.024, 0.11)]])
	marks.add(DRESSER.origin + Vector3(0.05, 0, 0), Vector3.UP, Vector2(0.86, 1.6), Color(0, 0, 0, 0.7), 0.6, false)
	for d: Array in [["door_l", Vector3(-0.605, 0.104, 0.23), false, 0.578, 0.0], ["door_r", Vector3(0.605, 0.104, 0.23), true, 0.578, 0.34], ["glazed_l", Vector3(-0.605, 1.132, 0.08), false, 0.80, 0.0], ["glazed_r", Vector3(0.605, 1.132, 0.08), true, 0.80, 0.95]]:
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
	# One drawer still runs. The other is on the floor.
	var tray := _slide(b, body, Home.part("living/wood", "drawer"), Vector3(-0.305, 0.705, 0.229), Vector3(0.56, 0.13, 0.40), "Drawer")
	b._item(&"candles", Vector3(-0.12, 0.022, -0.16), 1.2, tray)
	b._item(&"letters", Vector3(0.14, 0.022, -0.20), 0.3, tray)
	var out := Node3D.new()
	out.name = "drawer"
	var box := Home.part("living/wood", "drawer")
	box.position.z = 0.20
	out.add_child(box)
	var dropped := _stand(b, out, Vector3(0.584, 0.158, 0.42), Vector3(10.42, F, 12.02), PI * 0.5 + 0.52, &"wood", 2.1, true, "Drawer")
	_hollow(dropped, [[Vector3(-0.29, 0.0, -0.20), Vector3(0.29, 0.02, 0.20)], [Vector3(-0.29, 0.0, 0.18), Vector3(0.29, 0.155, 0.20)], [Vector3(-0.29, 0.0, -0.20), Vector3(0.29, 0.13, -0.188)],
		[Vector3(-0.29, 0.0, -0.20), Vector3(-0.268, 0.135, 0.20)], [Vector3(0.268, 0.0, -0.20), Vector3(0.29, 0.135, 0.20)]])
	marks.under(dropped, F, 0.6, 1.15)
	var fork := _stand(b, Home.build("living/things", ["knife"]), Vector3(0.02, 0.012, 0.21), Vector3(10.47, F + 0.022, 11.98), 0.9, &"metal", 0.05, true, "Table knife")
	fork.loud_scale = 0.7
	# What was not worth taking, and what nobody noticed.
	var at := func(x: float, y: float, z: float) -> Vector3: return DRESSER * Vector3(x, y, z)
	_thing(b, &"plate_stack", at.call(-0.38, 1.13, -0.08))
	for c: Array in [[-0.16, 1.13, -0.06, 0.3], [-0.07, 1.13, -0.13, 2.0], [0.44, 1.13, -0.10, 4.0], [0.20, 1.403, -0.10, 1.0]]:
		_thing(b, &"cup", at.call(c[0], c[1], c[2]), c[3])
	for c: Array in [[0.32, 1.403, -0.12], [0.40, 1.403, -0.06], [0.47, 1.403, -0.13]]:
		_thing(b, &"tumbler", at.call(c[0], c[1], c[2]))
	var books := _stand(b, Home.build("living/things", ["books"]), Vector3(0.24, 0.20, 0.13), at.call(-0.38, 1.403, -0.11), PI * 0.5, &"wood", 3.4, true, "Books")
	books.loud_scale = 0.8
	_photo(b, "photo_small", &"wedding", Vector2(0.08, 0.096), at.call(-0.42, 0.909, -0.10), PI * 0.5 + 0.35, 0.16)
	_photo(b, "photo_big", &"", Vector2(0.15, 0.1125), at.call(-0.06, 0.909, -0.02), PI * 0.5 - 0.3, 1.45)      # its picture taken out in a hurry
	_thing(b, &"family_photo", at.call(0.16, 0.909, 0.10), PI * 0.5 + 0.5)                                       # and then put down here, and left
	# It stood up there for years before; since then it has had the room to itself.
	var green := _stand(b, Home.build("living/things", ["pot"]), Vector3(0.138, 0.115, 0.138), at.call(0.20, 2.024, -0.06), 1.0, &"glass", 1.3, true, "Flowerpot", true)
	green.loud_scale = 0.9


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


# ---------------------------------------------------------------- the boxes

static func _packing(b: Building, marks: Home.Marks) -> void:
	var half := Vector3(0.25, 0.33, 0.18)
	var at := Vector3(10.92, F, 11.34)
	var turn := PI - 0.26
	var open := _stand(b, Home.build("cardboard_box/cardboard_box", ["open", "packing"]), Vector3(0.50, 0.33, 0.36), at, turn, &"wood", 3.0, false, "Box, half packed")
	open.material = &"cloth"       # card thuds and slides like cloth, not like a plank
	_hollow(open, [[Vector3(-half.x, 0.0, -half.z), Vector3(half.x, 0.178, half.z)], [Vector3(-half.x, 0.0, half.z - 0.008), Vector3(half.x, half.y, half.z)], [Vector3(-half.x, 0.0, -half.z), Vector3(half.x, half.y, -half.z + 0.008)],
		[Vector3(-half.x, 0.0, -half.z), Vector3(-half.x + 0.008, half.y, half.z)], [Vector3(half.x - 0.008, 0.0, -half.z), Vector3(half.x, half.y, half.z)]])
	marks.under(open, F, 0.72, 1.3)
	var into := Transform3D(Basis(Vector3.UP, turn), at)
	_thing(b, &"plate_stack", into * Vector3(-0.09, 0.180, 0.025), 0.4, Basis(Vector3.BACK, 0.06))
	_photo(b, "photo_big", &"family", Vector2(0.15, 0.1125), into * Vector3(0.135, 0.186, -0.075), turn - 0.12, 0.42)
	_photo(b, "photo_mid", &"children", Vector2(0.105, 0.105), into * Vector3(0.115, 0.192, 0.035), turn + 0.35, 1.05)
	_photo(b, "photo_small", &"house", Vector2(0.080, 0.096), into * Vector3(0.18, 0.190, 0.10), turn - 0.9, 1.25)
	var taped := _stand(b, Home.build("cardboard_box/cardboard_box", ["taped"]), Vector3(0.50, 0.335, 0.37), Vector3(11.55, F, 11.66), PI + 0.38, &"wood", 11.0, false, "Box, taped shut")
	taped.material = &"cloth"
	marks.under(taped, F, 0.75, 1.3)
	# Put ready, on the thing nearest the door, so that it would not be forgotten.
	_thing(b, &"child_scarf", Vector3(11.52, F + 0.326, 11.65), PI + 0.75)
	for wad: Array in [[Vector3(10.58, F, 10.98), 0.4], [Vector3(11.20, F, 10.92), 2.0], [Vector3(10.98, F, 11.86), 4.0]]:
		marks.under(_stand(b, Home.build("cardboard_box/cardboard_box", ["wad"]), Vector3(0.12, 0.09, 0.12), wad[0], wad[1], &"cloth", 0.03, true, "Newspaper"), F, 0.5, 1.2)
	for sheet: Array in [[Vector3(10.52, F + 0.004, 11.50), 0.5, 0.012], [Vector3(11.30, F + 0.004, 11.28), 2.6, 0.018]]:
		var news := Home.print_of(&"news", Vector2(0.29, 0.3625), sheet[2])
		b._deco(news, Transform3D(Basis(Vector3.UP, sheet[1]) * Basis(Vector3.RIGHT, -PI * 0.5), sheet[0]))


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
	_thing(b, &"good_knife", Vector3(15.50, F + 0.90, 8.78), 1.9)
	_thing(b, &"plate", Vector3(15.60, F + 0.90, 8.42), 0.6)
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
	mi.material_override = BedKit.mat(&"webs")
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
			var p := ((h[0] as Vector3) + Vector3(off.x, 0.0, off.y)).clamp(lo, hi)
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
		[Vector3(12.0, F, 13.78), Vector2(2.8, 0.10), 80, 0.06], [Vector3(13.2, F, 8.25), Vector2(2.4, 0.12), 60, 0.05], [Vector3(10.1, F, 9.0), Vector2(0.4, 0.4), 40, 0.06]], Vector3(9.14, F, 8.15), Vector3(15.85, F, 13.85))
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
