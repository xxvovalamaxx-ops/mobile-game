class_name DressFlatBed
extends RefCounted
## The bedroom at the end of the flat, as it was left. Somebody packed here for an hour:
## the wardrobe stands open and half empty, a carton has the one thing in it that was
## asked for, the big bed is as they got out of it. The small bed is made.
##
## Then fifty years. Nobody has been in, except one, and it came back to the door frame.
## Nothing in here says so, and nothing in this file should.
##
## Models: tools/models/bed_*.py through BedKit; walls, ceiling and floor: HeroFlatBed.

const UP := Building.UP
const EAST := 15.9
const TABLE := 0.755                          # heights above the floor
const BED := 0.58
const COT := 0.475
const WINDOW_BOARD := 0.592
const FRONT := -PI * 0.5                      # what stands on the east wall looks west

## The way in, and to the window: nothing settles where it is walked and blown.
const PATH: Array[Vector2] = [Vector2(12.05, 4.6), Vector2(12.2, 3.7), Vector2(12.75, 2.9), Vector2(13.3, 2.1), Vector2(13.6, 1.2), Vector2(13.2, 0.3)]

static func dress(b: Building) -> void:
	b._zone = &"flat_bed"
	HeroFlatBed.build(b)
	_door_frame(b)
	_standing(b)
	_solids(b)
	_opens(b)
	_bedside(b)
	_small_bed(b)
	_dressing_table(b)
	_packing(b)
	HeroWard.ivy(b, &"flat_bed", BedKit.DIR + "ivy.tres", BedKit.DIR + "%s.glb")
	var r := RandomNumberGenerator.new()      # its own dice: the building's others must fall as they always did
	r.seed = 1319
	_blown_in(b, r)
	_fallen(b, r)
	b._zone = &"flat_bed"


static func _at(x: float, y: float, z: float) -> Vector3:
	return Vector3(x, UP + y, z)


# ---------------------------------------------------------------- what does not move

static func _door_frame(b: Building) -> void:
	for side: Array in [["frame_bed", &"flat_bed"], ["frame_hall", &"flat_hall"]]:
		var mi := BedKit.piece(side[0])
		mi.lod_bias = 6.0        # a child's height in pencil does not survive a simpler mesh
		b._zone = side[1]
		b._put(mi)
	b._zone = &"flat_bed"
	# Over the door head, where nobody could reach without steps.
	var cut := MeshInstance3D.new()
	cut.name = "Scar"
	var quad := QuadMesh.new()
	quad.size = Vector2(0.44, 0.22)
	cut.mesh = quad
	cut.material_override = BedKit.mat(&"scar")
	cut.rotation = Vector3(0.0, PI, 0.03)
	cut.position = Vector3(12.36, UP + 2.415, 4.4795)
	cut.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b._put(cut)


## Beds, cupboards, bedding and clothes: three meshes, joined by tools/models/bed_still.py,
## and the shade it throws on the boards and the walls behind it.
static func _standing(b: Building) -> void:
	for id: String in ["still_beds", "still_window", "still_east", "nets", "shade"]:
		var mi := BedKit.piece(id, id.begins_with("still"))
		mi.position.y = UP
		b._put(mi)


## What bodies walk into and things lie on. Rays pass, so a thumb still finds the drawers.
static func _solids(b: Building) -> void:
	for box: Array in [
			[Vector3(10.12, 0, 1.55), Vector3(12.17, BED, 2.99)], [Vector3(10.12, BED, 1.55), Vector3(10.19, 1.0, 2.99)], [Vector3(12.10, BED, 1.55), Vector3(12.17, 0.70, 2.99)],     # the big bed
			[Vector3(10.13, 0, -0.71), Vector3(11.74, COT, 0.03)], [Vector3(10.13, COT, -0.71), Vector3(10.165, 1.0, 0.03)], [Vector3(10.165, COT, -0.62), Vector3(10.42, COT + 0.062, -0.06)],
			[Vector3(10.12, 0, 1.01), Vector3(10.52, 0.622, 1.47)], [Vector3(15.31, 0, 0.30), Vector3(15.90, 0.122, 1.86)], [Vector3(15.80, 0.122, 0.30), Vector3(15.90, 2.1, 1.86)],
			[Vector3(15.31, 0.122, 0.30), Vector3(15.90, 2.0, 0.325)], [Vector3(15.31, 0.122, 1.835), Vector3(15.90, 2.0, 1.86)], [Vector3(15.26, 2.0, 0.26), Vector3(15.90, 2.10, 1.90)],
			[Vector3(15.41, 0.30, 2.58), Vector3(15.90, TABLE, 3.76)], [Vector3(15.76, TABLE, 2.80), Vector3(15.90, 1.62, 3.54)], [Vector3(12.40, 0, -0.80), Vector3(13.66, WINDOW_BOARD, -0.62)]]:
		var a: Vector3 = box[0]
		var z: Vector3 = box[1]
		b._blocker(a + Vector3(0, UP, 0), z + Vector3(0, UP, 0), a.y < 0.01 or z.x > 15.8)


# ---------------------------------------------------------------- what opens

static func _opens(b: Building) -> void:
	# The wardrobe's doors, one thrown right back, one left halfway.
	_swing(b, "door_a", _at(15.30, 0.103, 0.30), 1, -1.93, -1.72)
	_swing(b, "door_b", _at(15.30, 0.103, 1.86), -1, 1.93, 1.18)
	# The dressing table: turned out, most of it still hanging open.
	for d: Array in [["drawer_side", 2.781, 0.548, 0.10, []], ["drawer_side", 2.781, 0.348, 0.0, [&"child_drawing"]],
			["drawer_wide", 3.170, 0.606, 0.21, []], ["drawer_side", 3.559, 0.548, 0.0, []], ["drawer_side", 3.559, 0.348, 0.27, []]]:
		_pull(b, d[0], _at(15.432, d[2], d[1]), FRONT, 0.38, d[3], d[4])
	_pull(b, "drawer_night", _at(10.486, 0.446, 1.24), PI * 0.5, 0.30, 0.07, [&"torch_battery"])


## A wardrobe door. `side` 1: runs south from its hinge when shut, -1: north.
static func _swing(b: Building, id: String, hinge: Vector3, side: int, furthest: float, now: float) -> void:
	var d := Draggable.new()
	d.name = "Wardrobe_" + id
	d.mode = Draggable.Mode.HINGE
	d.display_name = "Wardrobe door"
	d.position = hinge
	d.base_yaw = -PI * 0.5 * side
	d.leaf_size = Vector3(0.776, 1.915, 0.024)
	d.min_value = minf(furthest, 0.0)
	d.max_value = maxf(furthest, 0.0)
	d.pitch = 1.25
	d.max_loudness = 34.0
	b._prop(d, &"wood", [&"container"], &"intact")
	var leaf := BedKit.piece(id)
	leaf.rotation.y = PI * 0.5 * side
	d.add_child(leaf)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = d.leaf_size
	cs.shape = shape
	cs.position = Vector3(d.leaf_size.x * 0.5, d.leaf_size.y * 0.5, 0.011 * side)
	d.add_child(cs)
	d.value = now
	b._put(d)
	d._apply()
	b.draggables.append(d)


static func _pull(b: Building, id: String, front: Vector3, yaw: float, depth: float, now: float, inside: Array) -> void:
	var size := BedKit.mesh(id).get_aabb().size if BedKit.mesh(id) != null else Vector3(0.3, 0.15, 0.4)
	var d := Draggable.new()
	d.name = "Bed_%s_%d" % [id, b.draggables.size()]      # there are four small ones
	d.mode = Draggable.Mode.SLIDE
	d.display_name = "Drawer"
	d.position = front
	d.base_yaw = yaw
	d.slide_axis = Basis(Vector3.UP, yaw) * Vector3.BACK
	d.leaf_size = Vector3(size.x, size.y, 0.03)
	d.max_value = depth * 0.80
	d.quiet_speed = 0.32
	d.loud_speed = 1.6
	d.min_loudness = 6.0
	d.max_loudness = 34.0
	d.friction = 7.0
	d.loop_clip = &"slide_loop"
	d.solid = false
	b._prop(d, &"wood", [&"container"], &"intact")
	d.add_child(BedKit.piece(id))
	for part: Array in [[Vector3(size.x, size.y, 0.05), Vector3(0, size.y * 0.5, 0.01)], [Vector3(size.x, 0.02, depth), Vector3(0, 0.01, -depth * 0.5)]]:
		var cs := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = part[0]
		cs.shape = shape
		cs.position = part[1]
		d.add_child(cs)
	for i in inside.size():
		b._item(inside[i], Vector3(-0.03 + 0.06 * i, 0.018, -depth * 0.32), 0.4, d)
	d.value = now
	b._put(d)
	d._apply()
	b.draggables.append(d)


# ---------------------------------------------------------------- what a hand can lift

static func _thing(b: Building, id: String, label: String, pos: Vector3, yaw: float, matter: StringName, mass: float, small: bool = true, round: bool = false) -> Loose:
	var vis := BedKit.thing(id)
	var l := b._add_loose(vis, Props.size_of(vis), pos, yaw, matter, mass, small, round)
	l.display_name = label
	return l


## One of the things in items.gd, lying where it was put down.
static func _lying(b: Building, item: StringName, pos: Vector3, yaw: float, piece: String = "") -> Loose:
	var d := Items.def(item)
	return _thing(b, piece if piece != "" else String(d.piece), d.name, pos, yaw, d.material, Loose.item_mass(item)).as_item(item)


static func _bedside(b: Building) -> void:
	_thing(b, "lamp", "Lamp", _at(10.285, 0.622, 1.155), 0.7, &"wood", 1.1, true, false)
	_lying(b, &"bedside_photo", _at(10.25, 0.622, 1.345), PI * 0.5 - 0.42)
	_lying(b, &"alarm_clock", _at(10.425, 0.622, 1.295), PI * 0.5 - 0.15)
	_thing(b, "book_b", "Book", _at(10.32, 0.216, 1.25), 0.2, &"wood", 0.4)
	_thing(b, "book_a", "Picture book", _at(11.86, 0.004, 0.34), 1.05, &"wood", 0.35)
	# They took one picture off the wall and left the other.
	var picture := _thing(b, "wall_picture", "Picture", Vector3.ZERO, 0.0, &"wood", 1.6, false)
	picture.freeze = true
	picture.transform = Transform3D(Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.BACK, -0.05), _at(10.128, 1.62, 0.62))


## A row on the pillow, their backs to the rail. Two, and a gap, and two.
static func _small_bed(b: Building) -> void:
	var y := COT + 0.068
	_lying(b, &"toy_dog", _at(10.262, y, -0.612), PI * 0.5 + 0.12)
	_lying(b, &"toy_rabbit", _at(10.255, y, -0.486), PI * 0.5 - 0.10)
	_lying(b, &"toy_elephant", _at(10.275, y, -0.222), PI * 0.5 + 0.06)
	_lying(b, &"toy_doll", _at(10.262, y, -0.100), PI * 0.5 - 0.16)
	# Side by side, the way one is taught to.
	_lying(b, &"small_shoe", _at(12.36, 0.022, 0.985), PI + 0.10)
	_lying(b, &"small_shoe", _at(12.44, 0.022, 0.980), PI + 0.03, "shoe_r")


static func _dressing_table(b: Building) -> void:
	var y := TABLE + 0.001
	MusicBox.kept = 0
	var box := _lying(b, &"music_box", _at(15.585, y, 2.905), FRONT + 0.20)
	var turns := BedKit.piece("turns")
	turns.name = "turns"
	turns.position = Vector3(0.046, 0.056 - box.size.y * 0.5, -0.010)
	box.add_child(turns)
	MusicBox.fit(box)
	_thing(b, "jewel_box", "Jewellery box", _at(15.655, y, 3.475), FRONT - 0.22, &"wood", 0.85)
	_lying(b, &"silver_locket", _at(15.485, y, 3.235), 0.9)
	_lying(b, &"hairbrush", _at(15.515, y, 3.10), 1.2)
	_lying(b, &"scent", _at(15.655, y, 3.085), FRONT + 0.5)
	_thing(b, "scent_b", "Scent bottle", _at(15.690, y, 3.185), FRONT - 0.7, &"glass", 0.14)
	_thing(b, "powder_pot", "Powder", _at(15.590, y, 3.215), 0.3, &"glass", 0.22, true, true)
	var stool := _thing(b, "stool", "Stool", _at(14.98, 0.0, 3.30), 1.86, &"wood", 4.2, false)
	BedKit.ground(stool)


static func _packing(b: Building) -> void:
	var carton := _thing(b, "carton", "Carton", _at(12.50, 0.010, 1.80), 0.16, &"cloth", 0.9, false)
	_hollow(carton, Vector3(0.46, 0.27, 0.36))
	BedKit.ground(carton, 1.0)
	var deep := _books_under(carton)
	_thing(b, "dolls_house", "Doll's house", _at(12.505, 0.014 + deep, 1.80), 0.24, &"wood", 2.1, false)
	_thing(b, "hat_box", "Hat box", _at(15.60, 2.101, 0.78), 0.4, &"cloth", 0.7, false, true)
	b._item(&"winter_gloves", _at(15.55, 0.124, 1.53), FRONT + 0.4)
	_thing(b, "dead_plant", "Flower pot", _at(13.42, WINDOW_BOARD, -0.70), 1.1, &"glass", 1.3)


## Books went in first, because they are heavy. Gives how high they come.
static func _books_under(carton: Loose) -> float:
	var foot := -carton.size.y * 0.5 + 0.005
	var tall := 0.0
	for column: Array in [[-0.115, 1.52, ["book_b", "book_a", "book_b", "book_b"]], [0.105, -1.60, ["book_a", "book_b", "book_b", "book_a"]]]:
		var y := 0.0
		for id: String in column[2]:
			var mi := BedKit.piece(id)
			mi.visibility_range_end = BedKit.SMALL_SIGHT
			mi.position = Vector3(float(column[0]), foot + y, 0.008 * sin(y * 90.0))
			mi.rotation.y = float(column[1]) + 0.07 * sin(y * 200.0)
			carton.add_child(mi)
			y += mi.mesh.get_aabb().end.y + 0.0008
		tall = maxf(tall, y)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.44, tall, 0.34)
	cs.shape = shape
	cs.position = Vector3(0, foot + tall * 0.5, 0)
	carton.add_child(cs)
	return tall


## A box with an inside: five boards instead of one block, so that things can lie in it.
static func _hollow(l: Loose, inner: Vector3) -> void:
	for c in l.get_children():
		if c is CollisionShape3D:
			l.remove_child(c)
			c.free()
	var foot := -l.size.y * 0.5
	for wall: Array in [[Vector3(inner.x, 0.006, inner.z), Vector3(0, 0.003, 0)],
			[Vector3(inner.x, inner.y, 0.008), Vector3(0, inner.y * 0.5, inner.z * 0.5)], [Vector3(inner.x, inner.y, 0.008), Vector3(0, inner.y * 0.5, -inner.z * 0.5)],
			[Vector3(0.008, inner.y, inner.z), Vector3(inner.x * 0.5, inner.y * 0.5, 0)], [Vector3(0.008, inner.y, inner.z), Vector3(-inner.x * 0.5, inner.y * 0.5, 0)]]:
		var cs := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = wall[0]
		cs.shape = shape
		cs.position = (wall[1] as Vector3) + Vector3(0, foot, 0)
		l.add_child(cs)


# ---------------------------------------------------------------- the long tail

## How far a spot is from where feet and the draught kept the boards bare.
static func _off_path(p: Vector2) -> float:
	var best := 9.0
	for i in PATH.size() - 1:
		best = minf(best, Geometry2D.get_closest_point_to_segment(p, PATH[i], PATH[i + 1]).distance_to(p))
	return best


## Under a bed, a table, or where something stands: nothing falls there.
static func _taken(p: Vector2) -> bool:
	for box: Rect2 in [Rect2(10.1, 1.5, 2.1, 1.52), Rect2(10.1, -0.72, 1.66, 0.76), Rect2(10.1, 0.98, 0.44, 0.5), Rect2(15.28, 0.26, 0.62, 1.64)]:
		if box.has_point(p):
			return true
	return false


## Leaves: through the window and the hole, a few each autumn. They stop at the first thing they meet.
static func _blown_in(b: Building, r: RandomNumberGenerator) -> void:
	var rows: Array = []
	# [middle, along, how long, how deep, how many]
	for d: Array in [[Vector3(12.9, UP, -0.80), Vector3.RIGHT, 1.7, 0.42, 150], [Vector3(14.4, UP, -0.80), Vector3.RIGHT, 1.2, 0.5, 120], [Vector3(12.19, UP, 0.7), Vector3.BACK, 1.6, 0.30, 60],
			[Vector3(15.26, UP, 0.9), Vector3.BACK, 1.4, 0.34, 55], [Vector3(15.88, UP, 2.25), Vector3.BACK, 0.7, 0.4, 40], [Vector3(13.6, UP, 4.48), Vector3.RIGHT, 1.8, 0.35, 45]]:
		var into := Vector3(13.4, UP, 1.7) - (d[0] as Vector3)
		into = (into - (d[1] as Vector3) * into.dot(d[1])).normalized()
		for i in int(d[4]):
			var along := clampf(r.randfn(0.0, 0.36), -1.0, 1.0)
			var off := 0.03 + absf(r.randfn(0.0, 0.42)) * float(d[3]) * (1.0 - 0.5 * absf(along))
			var pile := 0.045 * exp(-off * 6.0) * (1.0 - along * along)
			var p: Vector3 = (d[0] as Vector3) + (d[1] as Vector3) * along * float(d[2]) * 0.55 + into * off + Vector3(0, 0.007 + pile * r.randf(), 0)
			if not _taken(Vector2(p.x, p.z)):
				rows.append(_leaf(r, p, 0.35 + 3.0 * pile))
	for i in 150:
		var q := Vector2(r.randf_range(12.2, 15.8), r.randf_range(-0.7, 4.3))
		if not _taken(q) and _off_path(q) > 0.30:
			rows.append(_leaf(r, Vector3(q.x, UP + r.randf_range(0.006, 0.014), q.y), 0.22))
	HeroWard.leaves(b, rows)


static func _leaf(r: RandomNumberGenerator, p: Vector3, slack: float) -> Array:
	var tilt := Vector3(r.randfn(0.0, slack * 0.5), 1.0, r.randfn(0.0, slack * 0.5))
	var wet := clampf(1.3 - Vector2(p.x - 15.4, p.z + 0.4).length(), 0.0, 0.9)
	return [p, tilt, r.randf() * TAU, r.randf_range(0.044, 0.098), r.randi() % 8, r.randf_range(-0.6, 1.7) * (1.0 - wet), r.randf_range(0.05, 0.7), wet, r.randf_range(0.55, 0.95), r.randf() < 0.4]


## Crumbs: plaster under the hole and at the foot of every wall, flakes of whitewash
## everywhere, scraps of paper where the sheets let go. Thick where things meet, thin where one walks.
static func _fallen(b: Building, r: RandomNumberGenerator) -> void:
	const PLASTER := Color(0.27, 0.245, 0.20)
	const WHITE := Color(0.40, 0.385, 0.335)
	const PAPER := Color(0.33, 0.275, 0.195)
	const SPLINTER := Color(0.13, 0.10, 0.072)
	var bits: Array = []
	for i in 620:      # under the hole
		var a := r.randf() * TAU
		var d := absf(r.randfn(0.0, 0.62))
		var q := Vector2(15.15 + cos(a) * d * 1.25, -0.25 + sin(a) * d)
		if q.x > 15.86 or q.y < -0.77 or _taken(q):
			continue
		var size := 0.006 + 0.030 * pow(r.randf(), 3.0)
		bits.append([Vector3(q.x, UP + size * 0.25 + 0.05 * maxf(0.0, 0.5 - d) * r.randf(), q.y), size, r.randf_range(0.3, 0.9), PLASTER if r.randf() < 0.6 else (WHITE if r.randf() < 0.7 else SPLINTER), r.randf_range(0.7, 1.15)])
	for i in 560:      # along the walls
		var side := r.randi() % 4
		var run := r.randf()
		var off := 0.024 + absf(r.randfn(0.0, 0.09))
		var q: Vector2 = [Vector2(10.1 + 5.8 * run, -0.8 + off), Vector2(10.1 + 5.8 * run, 4.5 - off), Vector2(10.1 + off, -0.8 + 5.3 * run), Vector2(15.9 - off, -0.8 + 5.3 * run)][side]
		if (side == 1 and q.x > 11.3 and q.x < 12.8) or (_taken(q) and side != 2):
			continue
		var size := 0.004 + 0.016 * pow(r.randf(), 2.5)
		bits.append([Vector3(q.x, UP + size * 0.2, q.y), size, 0.22 if r.randf() < 0.5 else 0.6, [PLASTER, WHITE, PAPER][r.randi() % 3], r.randf_range(0.65, 1.1)])
	for i in 420:      # shelled off the ceiling
		var q := Vector2(r.randf_range(10.2, 15.8), r.randf_range(-0.7, 4.4))
		if _taken(q) or r.randf() > 0.25 + 0.75 * clampf((_off_path(q) - 0.15) * 2.5, 0.0, 1.0):
			continue
		var size := 0.006 + 0.034 * pow(r.randf(), 3.0)
		bits.append([Vector3(q.x, UP + 0.004, q.y), size, 0.10, WHITE, r.randf_range(0.6, 1.05)])
	for i in 120:      # and onto what stands under it
		var box: Array = [[Vector3(10.3, BED + 0.045, 1.65), Vector3(11.5, 0.0, 1.2)], [Vector3(10.5, COT + 0.022, -0.62), Vector3(1.1, 0.0, 0.5)], [Vector3(15.44, TABLE + 0.002, 2.62), Vector3(0.3, 0.0, 1.05)], [Vector3(15.3, 2.103, 0.30), Vector3(0.5, 0.0, 1.5)]][i % 4]
		if i % 4 == 0:
			box = [box[0], Vector3(0.9, 0.0, 1.2)]
		var at: Vector3 = box[0]
		var over: Vector3 = box[1]
		bits.append([at + Vector3(over.x * r.randf(), UP, over.z * r.randf()), 0.004 + 0.012 * pow(r.randf(), 2.0), 0.14, WHITE, r.randf_range(0.6, 1.0)])
	HeroWard.crumbs(b, bits, r)
