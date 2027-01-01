extends RefCounted
## Puts one of the people from lives.gd into the flat: takes the family's things out of it and lays theirs down.
##
## Only what a hand could lift is changed, and what hangs on a hook or a nail. Walls, floors, windows, the big furniture
## and fifty years of dust stay as they are: the family lived here before. So nothing in the light bake is touched, and
## every thing below is made of a model the house already has.
##
## It may be done again and again in the same house (tests/test_lives.gd walks through all twenty).

const F := Building.UP
const MINE := &"lived_in"            ## what this script brought and will take away again
const ROOMS: Array[StringName] = [&"flat_hall", &"flat_living", &"flat_bed"]

## Where things stand: [zone, a point on the surface (height above the flat's floor), which way it is turned]. Stand
## before it and x runs to your right, z towards you.
const PLACES := {
	&"table": [&"flat_living", Vector3(14.52, 0.762, 11.62), 0.035], &"low": [&"flat_living", Vector3(11.10, 0.4365, 10.74), PI * 0.5 + 0.035],
	&"sofa": [&"flat_living", Vector3(9.94, 0.470, 10.68), PI * 0.5], &"dresser": [&"flat_living", Vector3(13.06, 0.910, 8.382), 0.0],
	&"china": [&"flat_living", Vector3(13.06, 1.130, 8.382), 0.0], &"glasses": [&"flat_living", Vector3(13.06, 1.403, 8.382), 0.0],
	&"cup_low_l": [&"flat_living", Vector3(13.06, 0.108, 8.352), 0.0], &"cup_low_r": [&"flat_living", Vector3(13.06, 0.108, 8.352), 0.0], &"cup_high_l": [&"flat_living", Vector3(13.06, 0.395, 8.352), 0.0],
	&"tv": [&"flat_living", Vector3(13.09, 0.480, 13.655), PI], &"side": [&"flat_living", Vector3(9.43, 0.501, 12.46), PI * 0.5],
	&"sill_e": [&"flat_living", Vector3(15.79, 0.604, 10.90), -PI * 0.5], &"sill_w": [&"flat_living", Vector3(10.755, 0.753, 13.775), PI],
	&"shelf": [&"flat_living", Vector3(15.79, 1.446, 8.725), -PI * 0.5], &"counter": [&"flat_living", Vector3(15.60, 0.897, 8.715), -PI * 0.5],
	&"stove": [&"flat_living", Vector3(15.58, 0.905, 9.64), -PI * 0.5], &"fridge": [&"flat_living", Vector3(15.60, 0.736, 13.30), -PI * 0.5],
	&"books_high_1": [&"flat_living", Vector3(9.285, 1.6050, 10.195), PI * 0.5], &"books_mid_1": [&"flat_living", Vector3(9.285, 1.2280, 10.195), PI * 0.5], &"books_low_1": [&"flat_living", Vector3(9.285, 0.8675, 10.195), PI * 0.5],
	&"books_high_2": [&"flat_living", Vector3(9.285, 1.6050, 11.190), PI * 0.5], &"books_mid_2": [&"flat_living", Vector3(9.285, 1.2280, 11.190), PI * 0.5], &"books_low_2": [&"flat_living", Vector3(9.285, 0.8675, 11.190), PI * 0.5],
	&"living": [&"flat_living", Vector3.ZERO, 0.0],
	&"mat": [&"flat_hall", Vector3(12.82, 0.011, 7.665), PI], &"chest": [&"flat_hall", Vector3(10.86, 0.802, 4.930), 0.012], &"hall": [&"flat_hall", Vector3.ZERO, 0.0],
	&"night": [&"flat_bed", Vector3(10.32, 0.622, 1.24), PI * 0.5], &"dressing": [&"flat_bed", Vector3(15.60, 0.756, 0.72), -PI * 0.5], &"commode": [&"flat_bed", Vector3(15.64, 0.921, 2.33), -PI * 0.5],
	&"sewing": [&"flat_bed", Vector3(15.525, 0.645, -0.47), 0.0], &"board": [&"flat_bed", Vector3(13.03, 0.592, -0.71), 0.0], &"cot": [&"flat_bed", Vector3(10.93, 0.476, -0.34), 0.0],
	&"bed": [&"flat_bed", Vector3(11.20, 0.581, 2.27), PI * 0.5], &"wardrobe": [&"flat_bed", Vector3(15.10, 0.123, 4.15), PI], &"wardrobe_top": [&"flat_bed", Vector3(15.10, 2.101, 4.17), PI],
	&"bedroom": [&"flat_bed", Vector3.ZERO, 0.0],
}
## The same for walls: here the third number of a thing is how high it hangs (0: it stands on the floor and leans), and
## the last one of a wall is how far its plaster lies behind the skirting.
const WALLS := {
	&"living_west": [&"flat_living", Vector3(9.108, 0.0, 8.60), PI * 0.5, 0.008], &"living_west_floor": [&"flat_living", Vector3(9.108, 0.0, 8.55), PI * 0.5, 0.008], &"living_north": [&"flat_living", Vector3(10.10, 0.0, 8.118), 0.0, 0.018],
	&"dresser_floor": [&"flat_living", Vector3(14.10, 0.0, 8.118), 0.0, 0.018], &"hall_north_floor": [&"flat_hall", Vector3(13.16, 0.0, 4.728), 0.0, 0.028], &"hall_south_floor": [&"flat_hall", Vector3(10.66, 0.0, 7.872), PI, 0.028],
	&"bed_south_floor": [&"flat_bed", Vector3(13.85, 0.0, 4.470), PI, 0.030], &"bed_west": [&"flat_bed", Vector3(10.143, 0.0, 0.62), PI * 0.5, 0.043],
}
const HOOKS := {&"hook_l": Vector3(-0.195, 0.002, 0.031), &"hook_m": Vector3(0.0, 0.020, 0.088), &"hook_r": Vector3(0.165, 0.002, 0.031)}
## Drawers, by the middle of the foot of their faces when shut: [where, height of the tray inside, what room there is in it].
const DRAWERS := {
	&"in_dresser_l": [Vector3(12.755, 0.705, 8.611), 0.022, Vector2(0.54, 0.38)], &"in_dresser_r": [Vector3(13.365, 0.705, 8.611), 0.022, Vector2(0.54, 0.38)], &"in_hall": [Vector3(10.862, 0.644, 5.129), 0.014, Vector2(0.48, 0.32)],
	&"in_night": [Vector3(10.486, 0.446, 1.24), 0.018, Vector2(0.31, 0.28)], &"in_wide": [Vector3(15.432, 0.606, 0.720), 0.018, Vector2(0.38, 0.36)],
	&"in_side_0": [Vector3(15.432, 0.548, 0.331), 0.018, Vector2(0.25, 0.36)], &"in_side_1": [Vector3(15.432, 0.348, 0.331), 0.018, Vector2(0.25, 0.36)],
	&"in_side_2": [Vector3(15.432, 0.548, 1.109), 0.018, Vector2(0.25, 0.36)], &"in_side_3": [Vector3(15.432, 0.348, 1.109), 0.018, Vector2(0.25, 0.36)],
	&"in_commode_0": [Vector3(15.402, 0.092, 2.33), 0.018, Vector2(0.98, 0.40)], &"in_commode_1": [Vector3(15.402, 0.293, 2.33), 0.018, Vector2(0.98, 0.40)],
	&"in_commode_2": [Vector3(15.402, 0.494, 2.33), 0.018, Vector2(0.98, 0.40)], &"in_commode_3": [Vector3(15.402, 0.695, 2.33), 0.018, Vector2(0.98, 0.40)],
}

## Dye: what a coat's or a shoe's own colour is multiplied by.
const TINTS := {
	"coat": {"brown": Color(0.66, 0.43, 0.26), "navy": Color(0.26, 0.34, 0.60), "green": Color(0.34, 0.45, 0.24), "black": Color(0.22, 0.22, 0.23)},
	"shoe": {"brown": Color(0.33, 0.24, 0.165), "black": Color(0.085, 0.085, 0.095), "white": Color(0.95, 0.94, 0.88), "navy": Color(0.10, 0.13, 0.22)},
}
const INK := Color(0.035, 0.030, 0.026)
const CARD := Color(0.52, 0.47, 0.35)
const FLOOR_KINDS: Array[StringName] = [&"chair", &"chair_worn", &"school_chair", &"metal_stool", &"stool"]      ## at a table they stand on the floor
const RUG := Rect2(10.17, 9.36, 1.98, 2.88)
## The street board: beside the way in, on the first of the plaster. And the plate at the flat's own door.
const STREET := Vector3(5.965, 1.43, 14.108)
const DOOR := Vector3(10.074, F + 1.40, 5.93)

static var _made: Dictionary = {}        # pieces of our own, dyed cloth, prints cut to their frame
static var _nth := 0                     # so that two photographs of one class are not the same photograph


## `who` is one of LIVES, or empty for the family. `names` are the bells at the street, this flat's first; `friend` is
## the bell of the neighbour this life touches.
static func settle(b: Building, who: Dictionary, names: PackedStringArray, friend: String = "") -> void:
	var zone := b._zone
	for n in b.get_tree().get_nodes_in_group(MINE):
		if is_instance_valid(n) and b.is_ancestor_of(n):
			n.free()
	_bells(b, names)
	if not who.is_empty():
		_nth = 0
		_empty(b)
		Items.own[&"note_list"] = (Items.DB[&"note_list"] as Dictionary).merged({"text": who.list}, true)
		var marks := {}
		for room in ROOMS:
			marks[room] = Home.Marks.new()
		var full := {}                   # surface -> stretches of it that are taken
		var all: Array = (who.things as Array).duplicate()
		for t: Array in all:
			_lay(b, t, marks, friend)
			_note(full, t)
		for t in _usual(who, full):
			_lay(b, t, marks, friend)
		_wardrobe(b, who.get("gone", ""))
		_list(b)
		for room in ROOMS:
			var m := marks[room] as Home.Marks
			if m._list.is_empty():
				m.free()
				continue
			m.build()
			m.custom_aabb = AABB(Vector3(8, 3, -2), Vector3(9, 4, 17))
			m.add_to_group(MINE)
			b._zone = room
			b._put(m)
	b._zone = zone


# ---------------------------------------------------------------- out with the old

## Everything loose in the three rooms, and what is in their drawers. The plant that nobody could move stays on the
## window board (its stalks are part of the house by now), and so does the picture over the big bed.
static func _empty(b: Building) -> void:
	for l: Loose in b.loose.duplicate():
		if not is_instance_valid(l):
			b.loose.erase(l)
		elif ROOMS.has(b.graph.room_at(l.global_position)) and not _stays(l):
			b.loose.erase(l)
			l.free()
	for p: Node in b.get_tree().get_nodes_in_group(SaveGame.GROUP):
		if p is Pickup and b.is_ancestor_of(p) and p.item_id != &"keys" and ROOMS.has(b.graph.room_at((p as Pickup).global_position)):
			p.free()
	for n in (b._zones[&"flat_living"] as Node3D).get_children():
		if n is MeshInstance3D and (n as MeshInstance3D).mesh is CylinderMesh and is_equal_approx(((n as MeshInstance3D).mesh as CylinderMesh).top_radius, 0.0022):
			n.free()                      # wax crayons
	for n in (b._zones[&"flat_hall"] as Node3D).get_children():
		if n.name == &"low_hook":
			n.free()
	var door := _fridge_door(b)
	if door != null and door.has_node(^"Drawing"):
		door.get_node(^"Drawing").free()


static func _stays(l: Loose) -> bool:
	return l.global_position.distance_to(Vector3(11.10, F + 0.81, 13.775)) < 0.12 or l.global_position.distance_to(Vector3(10.15, F + 1.70, 2.30)) < 0.1


static func _fridge_door(b: Building) -> Draggable:
	for d in b.draggables:
		if is_instance_valid(d) and d.name == &"FlatFridgeDoor":
			return d
	return null


## The clothes of the one who never lived here, or no longer did: the hangers are there and nothing is on them.
static func _wardrobe(b: Building, gone: String) -> void:
	var mi := (b._zones[&"flat_bed"] as Node3D).get_node_or_null(^"still_east") as MeshInstance3D
	if mi == null:
		return
	if not mi.has_meta(&"whole"):
		mi.set_meta(&"whole", mi.mesh)
	var whole := mi.get_meta(&"whole") as ArrayMesh
	var key := "rail " + gone
	if gone != "" and not _made.has(key):
		var left := whole.duplicate() as ArrayMesh
		for s in left.get_surface_count():
			var own := left.surface_get_material(s)
			if own != null and own.resource_name == ("m_dress" if gone == "hers" else "m_wool"):
				left.surface_remove(s)
				break
		_made[key] = left
	mi.mesh = _made[key] if gone != "" else whole
	for s in mi.mesh.get_surface_count():
		mi.set_surface_override_material(s, BedKit.mat(StringName(mi.mesh.surface_get_material(s).resource_name.trim_prefix("m_"))))


# ---------------------------------------------------------------- and in with theirs

static func _lay(b: Building, t: Array, marks: Dictionary, friend: String) -> void:
	var where: StringName = t[0]
	var what := StringName(t[1])
	var more: Dictionary = t[5] if t.size() > 5 else {}
	match what:           # these come in twos
		&"shoes", &"boots", &"slippers":
			var one := {&"shoes": "shoe", &"boots": "boot", &"slippers": "slipper"}[what] as String
			var side := Vector3(cos(t[4]), 0.0, -sin(t[4])) * (0.052 if one == "shoe" else 0.062)
			var slip := 0.016 * (1.0 if _nth % 2 == 0 else -1.0)
			_nth += 1
			_lay(b, [where, one + "_r", t[2] - side.x, t[3] - side.z + slip, t[4] - 0.05, more], marks, friend)
			_lay(b, [where, one + "_l", t[2] + side.x, t[3] + side.z, t[4] + 0.07, more], marks, friend)
			return
	if HOOKS.has(where):
		_hang(b, what, where, more, friend)
	elif DRAWERS.has(where):
		_put_away(b, t, what)
	elif WALLS.has(where):
		_on_wall(b, t, what, more)
	else:
		_put_down(b, t, what, more, marks, friend)


static func _put_down(b: Building, t: Array, what: StringName, more: Dictionary, marks: Dictionary, friend: String) -> void:
	var place: Array = PLACES[t[0]]
	var room: StringName = place[0]
	var at: Vector3 = (place[1] as Vector3) + Basis(Vector3.UP, place[2]) * Vector3(t[2], 0.0, t[3])
	var on_floor := (place[1] as Vector3) == Vector3.ZERO or FLOOR_KINDS.has(what)
	if on_floor:
		at.y = 0.0085 if room == &"flat_living" and RUG.has_point(Vector2(at.x, at.z)) else 0.0
	at.y += F + float(more.get("y", 0.0))
	var yaw: float = place[2] + float(t[4])
	b._zone = room
	if t[0] == &"fridge" and Items.DB.has(what):
		_mine(b._item(what, at, yaw))
		return
	var l: Loose
	if String(what).begins_with("photo_"):
		var bits := String(what).split(":")
		l = _photograph(b, bits[0], StringName(bits[1]), at, yaw, more.get("lean", 0.12))
	else:
		l = _made_of(what, more)
		var tilt := Basis.IDENTITY
		match String(more.get("lie", "")):
			"back": tilt = Basis(Vector3.RIGHT, -PI * 0.5)
			"side": tilt = Basis(Vector3.BACK, PI * 0.5) if what != &"tyre" else Basis(Vector3.RIGHT, -PI * 0.5)
			"over": tilt = Basis(Vector3.RIGHT, PI)
			"lean": tilt = Basis(Vector3.RIGHT, 1.05)
		var turned := Basis(Vector3.UP, yaw) * tilt
		var half := l.size * 0.5
		var up := absf(turned.x.y) * half.x + absf(turned.y.y) * half.y + absf(turned.z.y) * half.z
		if l.rolls and tilt == Basis.IDENTITY:
			up = half.y
		if more.get("lie", "") == "lean":
			up = 0.2065                   # a cushion against the back of the sofa
			at += Basis(Vector3.UP, place[2]).z * 0.012
		l.transform = Transform3D(turned, at + Vector3.UP * (up + 0.0005))
		b._put(l)
		b.loose.append(l)
	_thrift(l)
	if more.has("tag"):
		_tag(l, _name_on(more.tag, friend), Vector3(0.0, 0.0, maxf(l.size.x, l.size.z) * 0.5 + 0.030) if what != &"house_keys" else Vector3(0.075, 0.0, 0.035))
	if on_floor and l.size.y < 1.2:
		(marks[room] as Home.Marks).under(l, at.y, 0.5, 1.12)


static func _name_on(tag: String, friend: String) -> String:
	return friend if tag == "near" else tag


## Coats, and whatever else hangs from the three hooks.
static func _hang(b: Building, what: StringName, where: StringName, more: Dictionary, friend: String) -> void:
	b._zone = &"flat_hall"
	DressFlatLiving._hang(b, what, DressFlatLiving.HOOKS * Transform3D(Basis.IDENTITY, HOOKS[where]))
	var l := b.loose[-1]
	_dye(l, "coat", more.get("tint", ""))
	if more.has("tag"):        # pinned to it, at the height of a heart
		var mesh := (l.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
		var front := 0.0
		for v: Vector3 in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			if absf(v.x - 0.075) < 0.045 and absf(v.y + 0.36) < 0.03:
				front = maxf(front, v.z)
		_tag(l, _name_on(more.tag, friend), Vector3(0.075, l.size.y - 0.36, front + 0.004), true)


static func _drawer(b: Building, shut: Vector3) -> Draggable:
	for d in b.draggables:
		if is_instance_valid(d) and d.mode == Draggable.Mode.SLIDE and ((d.get_parent() as Node3D).global_transform * d.base_pos).distance_to(shut + Vector3.UP * F) < 0.05:
			return d
	return null


## In a drawer nothing slides about: things are only there to be found and taken. What is too wide for it was folded.
static func _put_away(b: Building, t: Array, what: StringName) -> void:
	var spec: Array = DRAWERS[t[0]]
	var room: Vector2 = spec[2]
	var drawer := _drawer(b, spec[0])
	if drawer == null:
		push_warning("No drawer " + t[0])
		return
	var item := Items.DB.has(what)
	var thing: Node3D = b._item(what, Vector3.ZERO, 0.0, drawer) if item else (_look(what)[0] as Node3D)
	var vis := (thing.get_child(0) if item else thing) as Node3D
	if not item:
		_seat(thing)
		drawer.add_child(thing)
	var size := Loose.bounds(vis)
	var yaw: float = t[4]
	var foot := Vector2(absf(cos(yaw)) * size.x + absf(sin(yaw)) * size.z, absf(sin(yaw)) * size.x + absf(cos(yaw)) * size.z)
	var fold := minf(1.0, minf(room.x / foot.x, room.y / foot.y))
	if fold < 1.0:
		vis.scale = Vector3(fold, 1.0, fold)
		foot *= fold
	var most := (room - foot) * 0.5
	var mid := room.y * 0.5 + 0.012
	thing.transform = Transform3D(Basis(Vector3.UP, yaw) * (Basis.from_scale(vis.scale) if not item else Basis.IDENTITY),
		Vector3(clampf(t[2], -most.x, most.x), spec[1], clampf(float(t[3]) + mid, -most.y, most.y) - mid))
	_save_on(thing)
	_mine(thing)


## Pictures and clocks. The third number is how high; none: it stands on the floor with its head against the wall.
static func _on_wall(b: Building, t: Array, what: StringName, more: Dictionary) -> void:
	var place: Array = WALLS[t[0]]
	var turned := Basis(Vector3.UP, place[2])
	var l := _made_of(what, more)
	var half := l.size * 0.5
	var at: Vector3 = (place[1] as Vector3) + turned.x * float(t[2]) + Vector3.UP * F
	if float(t[3]) > 0.0:
		l.freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
		l.freeze = true
		l.transform = Transform3D(turned * Basis(Vector3.BACK, t[4]), at + Vector3.UP * float(t[3]) + turned.z * (half.z + 0.003))
	else:
		# Its foot stands clear of the skirting, its head touches the plaster behind that: WALLS holds how far back.
		var away := 0.055 + 0.014 * float(_nth % 3)
		var lean := asin(away / l.size.y)
		var plaster: Vector3 = at - turned.z * float(place[3])
		l.transform = Transform3D(turned * Basis(Vector3.UP, t[4]) * Basis(Vector3.RIGHT, -lean), plaster + Vector3.UP * (half.y * cos(lean) + half.z * sin(lean) + 0.0005) + turned.z * (half.y * sin(lean) + half.z * cos(lean) + 0.0005))
	b._zone = place[0]
	b._put(l)
	b.loose.append(l)
	_thrift(l)


# ---------------------------------------------------------------- the things themselves

## One of them with its body, asleep, in no place yet.
static func _made_of(what: StringName, more: Dictionary) -> Loose:
	var l: Loose
	var lies: bool = more.get("lie", "") == "back"
	if what == &"music_box":
		var vis := BedKit.thing("music_box")
		l = Loose.create(vis, Props.size_of(vis), &"wood", Loose.item_mass(what), true).as_item(what)
		var turns := BedKit.piece("turns")
		turns.name = "turns"
		turns.position = Vector3(0.046, 0.056 - l.size.y * 0.5, -0.010)
		l.add_child(turns)
		MusicBox.fit(l)
	elif Items.DB.has(what):
		var worn := what in [&"coat_man", &"coat_woman", &"coat_small", &"scarf"]
		if lies and worn:                 # nobody is in it any more: it lies flatter than it hangs
			var vis := Items.build_visual(what)
			(vis.get_child(0) as Node3D).scale.z = 0.42
			_seat(vis)
			var cloth := Loose.bounds(vis) * Vector3(0.78, 1.0, 1.0)      # and its edges give way to whatever it lies against
			l = Loose.create(vis, cloth, &"cloth", Loose.item_mass(what), true).as_item(what)
		else:
			l = Loose.from_item(what)
		if worn:
			_dye(l, "coat", more.get("tint", ""))
		l.display_name = Items.display_name(what)
	else:
		var look := _look(what, more)
		var vis: Node3D = look[0]
		_seat(vis)
		var size: Vector3 = look[6] if look.size() > 6 else Loose.bounds(vis)
		var kg: float = look[2] if look[2] > 0.0 else size.x * size.y * size.z * 420.0      # books weigh what they measure
		l = Loose.create(vis, size, look[1], kg, look[3], look[4])
		l.display_name = look[5]
		if String(what).left(4) in ["shoe", "boot", "slip"]:
			_dye(l, "shoe", more.get("tint", ""))
	l.sleeping = true
	for g in l.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).layers = Building.MOVING_LAYER
	return l


## What it looks like, what it is made of, kilos (0: as much as books that size), can it be kicked, does it roll, what it
## is called, and how big its body is where that is not simply all of it.
static func _look(what: StringName, more: Dictionary = {}) -> Array:
	match what:
		&"chair":
			_nth += 1
			return [Home.build("living/wood", ["chair_a" if _nth % 2 == 0 else "chair_b"]), &"wood", 4.2, false, false, "Chair"]
		&"chair_worn":
			DressKitchen._materials()
			return [_of("kitchen_chair", DressKitchen._show(DressKitchen.piece("kitchenware/furniture", "chair"), &"kit_furniture")), &"plastic", 4.0, false, false, "Chair"]
		&"school_chair": return [Props.build("SchoolChair_01", "", 0.88), &"plastic", 4.0, false, false, "School chair"]
		&"metal_stool": return [Props.build("metal_stool_02"), &"metal", 3.6, false, false, "Stool"]
		&"stool": return [BedKit.thing("stool"), &"wood", 4.2, false, false, "Stool"]
		&"shoe_l", &"shoe_r": return [Home.build("living/worn", [String(what)]), &"wood", 0.4, true, false, "Shoe", Vector3(0.085, 0.085, 0.25)]
		&"boot_l", &"boot_r": return [Home.build("living/worn", [String(what)]), &"wood", 0.6, true, false, "Boot", Vector3(0.105, 0.17, 0.30)]
		&"slipper_l", &"slipper_r": return [Home.build("living/still", [String(what)]), &"cloth", 0.18, true, false, "Slipper", Vector3(0.10, 0.07, 0.27)]
		&"house_keys": return [Home.build("living/hall", ["keyring"]), &"metal", 0.06, true, false, "House keys", Vector3(0.10, 0.010, 0.075)]
		&"bowl_of_keys": return [Home.build("living/hall", ["bowl"]), &"glass", 0.9, true, true, "Bowl of keys", Vector3(0.235, 0.088, 0.235)]
		&"sunglasses": return [Home.build("living/hall", ["sunglasses"]), &"wood", 0.04, true, false, "Sunglasses", Vector3(0.145, 0.03, 0.055)]
		&"glasses": return [BedKit.thing("spectacles"), &"metal", 0.03, true, false, "Glasses"]
		&"comb": return [BedKit.thing("comb"), &"glass", 0.02, true, false, "Comb"]
		&"hat_box": return [BedKit.thing("hat_box"), &"cloth", 0.7, true, true, "Hat box"]
		&"ironing": return [BedKit.thing("laundry"), &"cloth", 1.3, true, false, "Ironing"]
		&"book": return [BedKit.thing("book_b"), &"wood", 0.4, true, false, "Book"]
		&"open_book": return [Home.build("living/still", ["open_book"]), &"cloth", 0.5, true, false, "Book, left open", Vector3(0.31, 0.030, 0.222)]
		&"stack_a", &"stack_b", &"row_a", &"row_b", &"row_c": return [Home.build("living/still", [String(what)]), &"wood", 0.0, true, false, "Books"]
		&"lamp": return [BedKit.thing("lamp"), &"wood", 1.1, true, false, "Lamp"]
		&"scent_b": return [BedKit.thing("scent_b"), &"glass", 0.14, true, false, "Scent bottle"]
		&"powder": return [BedKit.thing("powder_pot"), &"glass", 0.22, true, true, "Powder"]
		&"jewel_box": return [BedKit.thing("jewel_box"), &"wood", 0.85, true, false, "Jewellery box"]
		&"dolls_house": return [BedKit.thing("dolls_house"), &"wood", 2.1, false, false, "Doll's house"]
		&"dry_plant": return [BedKit.thing("dead_plant"), &"glass", 1.3, true, false, "Flower pot"]
		&"dead_plant": return [Home.build("living/still", ["dead_plant"]), &"glass", 9.0, false, true, "Dead plant", Vector3(0.32, 0.268, 0.32)]
		&"jug": return [Home.build("living/things", ["jug"]), &"metal", 0.7, true, true, "Enamel jug", Vector3(0.15, 0.22, 0.15)]
		&"fork", &"knife": return [Home.build("living/things", [String(what)]), &"metal", 0.05, true, false, String(what).capitalize(), Vector3(0.024, 0.012, 0.21)]
		&"tv": return [Home.build("living/still", ["tv"]), &"glass", 9.5, false, false, "Television", Vector3(0.94, 0.62, 0.20)]
		&"remote": return [Home.build("living/still", ["remote"]), &"wood", 0.12, true, false, "Remote control", Vector3(0.047, 0.019, 0.168)]
		&"horse": return [Home.build("living/still", ["horse"]), &"metal", 3.6, false, false, "Clothes horse, washing on it"]
		&"cushion": return [Home.build("living/sofa", ["cushion"]), &"cloth", 0.5, true, false, "Cushion", Vector3(0.42, 0.17, 0.42)]
		&"box_taped": return [Home.build("cardboard_box/cardboard_box", ["taped"]), &"cloth", 7.0, false, false, "Box, taped shut"]
		&"box_open": return [Home.build("cardboard_box/cardboard_box", ["open", "packing"]), &"cloth", 3.5, false, false, "Box, opened"]
		&"papers": return _ware("papers", &"cloth", 3.4, false, "Papers")
		&"soup_bowl": return _ware("bowl", &"glass", 0.35, true, "Bowl")
		&"kettle": return _ware("kettle", &"metal", 0.9, false, "Kettle")
		&"flowerpot": return _ware("flowerpot", &"glass", 1.1, true, "Flowerpot")
		&"lit_candles": return _ware("candles", &"cloth", 0.4, false, "Candles, burnt down")
		&"salt", &"tea", &"sugar": return _ware("tin_" + String(what), &"metal", 0.5, false, "Tin of " + String(what))
		&"jar_amber", &"jar_dark", &"jar_green": return _ware(String(what), &"glass", 0.6, true, "Jar")
		&"carton_open", &"carton_shut", &"carton_low": return _ware(String(what), &"cloth", 2.5, false, "Carton", false)
		&"pot": return [Props.build("pot_enamel_01"), &"metal", 1.4, true, true, "Saucepan"]
		&"torch": return [DressStore.dead_torch(), &"metal", 0.5, true, false, "Torch, battery dead"]
		&"clipboard": return [Props.build("clipboard"), &"wood", 0.3, true, false, "Clipboard"]
		&"tape": return [Props.build("medical_tape"), &"cloth", 0.05, true, true, "Roll of tape"]
		&"crate": return [Props.build("wooden_crate_01"), &"wood", 6.0, false, false, "Crate"]
		&"oil_tin": return [Props.build("oil_tin"), &"metal", 1.6, true, false, "Oil tin"]
		&"tyre": return [Props.build("old_tyre"), &"plastic", 8.0, false, false, "Tyre"]
		&"bucket": return [Props.build("wooden_bucket_01"), &"wood", 2.4, false, false, "Bucket"]
		&"sack": return [Props.build("trashbag"), &"cloth", 5.0, false, false, "Sack"]
		&"extinguisher": return [Props.build("korean_fire_extinguisher_01"), &"metal", 7.0, false, false, "Fire extinguisher"]
		&"cleaner": return [Props.build("multi_cleaner_bottle"), &"plastic", 0.6, true, false, "Cleaner"]
		&"bleach": return [Props.build("bleach_bottle"), &"plastic", 0.8, true, false, "Bleach"]
		&"gallon": return [Props.build("plastic_bottle_gallon"), &"plastic", 1.2, true, false, "Canister"]
		&"crutches": return [Props.build("vintage_crutches_01"), &"wood", 1.6, true, false, "Crutches"]
		&"wheelchair": return [Props.build("wheelchair_01"), &"metal", 14.0, false, false, "Wheelchair"]
		&"picture": return _picture()
		&"wall_clock": return [_clock(more.get("at", 6.0)), &"metal", 0.9, true, false, "Clock"]
		&"polish":
			var tin := Props.build("cleaner_tin_01")
			for mi: Node3D in tin.get_children():
				mi.transform = Transform3D(Basis.from_scale(Vector3(1.0, 0.24, 1.0)), Vector3.ZERO) * mi.transform
			return [tin, &"metal", 0.12, true, true, "Shoe polish"]
		&"buttons", &"shells":
			var glass := Home.item("tumbler")
			glass.name = String(what)
			glass.add_child(_paint(_filling(what)))
			return [glass, &"glass", 0.35, true, true, "Jar of " + String(what)]
		&"dried_flowers":
			var jar := _of("dried_flowers", DressKitchen._show(DressKitchen.piece("kitchenware/ware", "jar_amber"), &"kit_ware"))
			jar.add_child(_paint(_flowers()))
			return [jar, &"glass", 0.6, true, true, "Dried flowers", Vector3(0.095, 0.17, 0.095)]
	push_warning("Nobody owns a " + what)
	return [BedKit.thing("book_b"), &"wood", 0.4, true, false, String(what)]


static func _of(called: String, mi: MeshInstance3D) -> Node3D:
	var holder := Node3D.new()
	holder.name = called
	holder.add_child(mi)
	return holder


static func _ware(id: String, matter: StringName, kg: float, round: bool, called: String, small: bool = true) -> Array:
	DressKitchen._materials()
	return [_of(id, DressKitchen._show(DressKitchen.piece("kitchenware/ware", id), &"kit_ware")), matter, kg, small, round, called]


## Its foot on nought, and what was modelled hanging or off to one side over its own middle.
static func _seat(vis: Node3D) -> void:
	var box := AABB()
	var first := true
	for n: Node in vis.get_children():
		if n is MeshInstance3D:
			var part := (n as MeshInstance3D).transform * (n as MeshInstance3D).get_aabb()
			box = part if first else box.merge(part)
			first = false
	var by := Vector3(0.0, -box.position.y, 0.0)
	var mid := box.get_center()
	var slack := 0.0 if String(vis.name).left(5) in ["pictu", "frame", "wall_"] else 0.024      # what goes on a wall must touch it
	if maxf(absf(mid.x), absf(mid.z)) > slack and not String(vis.name) in ["dead_plant", "jug", "kettle"]:
		by += Vector3(-mid.x, 0.0, -mid.z)
	for n: Node in vis.get_children():
		if n is Node3D:
			(n as Node3D).position += by


## Never two alike next to each other: they brought home what nobody came for.
static func _picture() -> Array:
	_nth += 1
	var vis: Node3D
	match _nth % 5:
		0: vis = _of("picture_plain", BedKit.piece("wall_picture"))
		1: vis = _framed("frame_gilt", &"landscape", Vector2(0.626, 0.47))
		2: vis = _framed("frame_oval", &"ancestor", Vector2(0.222, 0.28))
		3: vis = _framed("frame_gilt", &"map", Vector2(0.626, 0.47))
		4: vis = _framed("frame_gilt", &"", Vector2(0.626, 0.47))
	return [vis, &"wood", 1.8, false, false, "Picture"]


static func _framed(frame: String, cell: StringName, size: Vector2) -> Node3D:
	var vis := Home.build("living/things", [frame])
	vis.name = frame + String(cell)
	if cell != &"":
		var pic := _print(cell, size, _nth % 2 == 0)
		pic.position.z = 0.0075
		vis.add_child(pic)
	return vis


static func _photograph(b: Building, frame: String, cell: StringName, at: Vector3, yaw: float, lean: float) -> Loose:
	var size: Vector2 = {"photo_big": Vector2(0.15, 0.1125), "photo_mid": Vector2(0.105, 0.105), "photo_small": Vector2(0.080, 0.096)}[frame]
	var l := DressFlatLiving._photo(b, frame, &"", size, at, yaw, lean)
	if lean < 0.5:                     # on its strut: its body has a flat foot at that lean, or it would rock upright when shaken
		var half := l.size * 0.5
		var tip := tan(lean)
		var points := PackedVector3Array()
		for x: float in [-half.x, half.x]:
			points.append_array([Vector3(x, half.y, -half.z), Vector3(x, half.y, half.z), Vector3(x, -half.y, -half.z), Vector3(x, -half.y - half.z * 2.0 * tip, half.z), Vector3(x * 0.2, -half.y + 0.045 * tip, -half.z - 0.045)])
		var shape := ConvexPolygonShape3D.new()
		shape.points = points
		(l.find_children("*", "CollisionShape3D", true, false)[0] as CollisionShape3D).shape = shape
	if cell != &"none":
		_nth += 1
		var pic := _print(cell, size, _nth % 2 == 0, 1.0 - 0.09 * (_nth % 3))
		pic.position = Vector3(0.0, 0.0, 0.0045)
		pic.layers = Building.MOVING_LAYER
		l.add_child(pic)
		l.display_name = "Photograph"
	return l


## A picture off the family's sheet, cut to its frame instead of squeezed into it.
static func _print(cell: StringName, size: Vector2, flipped: bool, part: float = 1.0) -> MeshInstance3D:
	var key := "print %s %v %s %.2f" % [cell, size, flipped, part]
	if not _made.has(key):
		var r: Rect2 = Home.CELLS[cell]
		var fit := minf(r.size.x / size.x, r.size.y / size.y) * part
		var cut := Rect2(r.get_center() - size * fit * 0.5 + Vector2(0.0, (1.0 - part) * r.size.y * 0.2), size * fit).grow(-1.0)
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
			st.set_uv((cut.position + Vector2((1.0 - c.x) if flipped else c.x, 1.0 - c.y) * cut.size) / 1024.0)
			st.add_vertex(Vector3((c.x - 0.5) * size.x, (c.y - 0.5) * size.y, 0.0))
		st.index()
		st.generate_normals()
		st.generate_tangents()
		_made[key] = st.commit()
	var mi := MeshInstance3D.new()
	mi.name = "Print"
	mi.mesh = _made[key]
	mi.material_override = Home.skin("living/prints")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## A clock that stopped at that hour. As modelled its hands stand at ten past ten.
static func _clock(hour: float) -> Node3D:
	var vis := Props.build("wall_clock")
	vis.name = "wall_clock %.1f" % hour
	var parts := Props.parts("wall_clock")
	var minute := fposmod(hour, 1.0)
	for i in parts.size():
		var turn := 0.0
		if (parts[i].name as String).contains("minute"):
			turn = 1.065 - minute * TAU
		elif (parts[i].name as String).contains("hour"):
			turn = 5.27 - hour / 12.0 * TAU
		elif (parts[i].name as String).contains("second"):
			turn = hour * 7.0
		var mi := vis.get_child(i) as MeshInstance3D
		var own: Transform3D = parts[i].xform
		mi.transform = Transform3D(Basis.IDENTITY, mi.transform.origin - own.origin) * Transform3D(Basis(Vector3.BACK, turn), Vector3.ZERO) * own
	return vis


static func _dye(l: Loose, of: String, tint: String) -> void:
	if tint == "" or not (TINTS[of] as Dictionary).has(tint):
		return
	for mi: MeshInstance3D in l.find_children("*", "MeshInstance3D", true, false):
		var skin := mi.material_override as ShaderMaterial
		if skin == null:
			continue
		var key := "%s %s %d" % [of, tint, skin.get_instance_id()]
		if not _made.has(key):
			_made[key] = skin.duplicate()
			(_made[key] as ShaderMaterial).set_shader_parameter(&"tint", (TINTS[of][tint] as Color).linear_to_srgb())
		mi.material_override = _made[key]


## As in the family's rooms: the torch draws again whatever throws a shadow, and a fork's is a smear nobody sees.
static func _thrift(l: Loose) -> void:
	for mi: MeshInstance3D in l.find_children("*", "MeshInstance3D", true, false):
		_save_on_one(mi)


static func _save_on(n: Node3D) -> void:
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		_save_on_one(mi)


static func _save_on_one(mi: MeshInstance3D) -> void:
	if mi.mesh == null:
		return
	var long := mi.mesh.get_aabb().get_longest_axis_size()
	if long < 0.22:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if long < 0.13 and mi.visibility_range_end == 0.0:
		mi.visibility_range_end = 6.0
	mi.lod_bias = minf(mi.lod_bias, 0.35 if mi.name in [&"taped", &"open", &"packing"] else 0.6)


static func _mine(n: Node) -> Node:
	n.add_to_group(MINE)
	return n


# ---------------------------------------------------------------- small things of our own

## Coloured shapes joined into one mesh: [mesh, where, colour].
static func _joined(key: String, bits: Array) -> ArrayMesh:
	if not _made.has(key):
		var at := PackedVector3Array()
		var out := PackedVector3Array()
		var tone := PackedColorArray()
		var index := PackedInt32Array()
		for bit: Array in bits:
			var from := (bit[0] as Mesh).surface_get_arrays(0)
			var xf: Transform3D = bit[1]
			var first := at.size()
			for i in (from[Mesh.ARRAY_VERTEX] as PackedVector3Array).size():
				at.append(xf * (from[Mesh.ARRAY_VERTEX] as PackedVector3Array)[i])
				out.append((xf.basis.inverse().transposed() * (from[Mesh.ARRAY_NORMAL] as PackedVector3Array)[i]).normalized())
				tone.append(bit[2])
			for i in from[Mesh.ARRAY_INDEX] as PackedInt32Array:
				index.append(first + i)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = at
		arrays[Mesh.ARRAY_NORMAL] = out
		arrays[Mesh.ARRAY_COLOR] = tone
		arrays[Mesh.ARRAY_INDEX] = index
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		_made[key] = mesh
	return _made[key]


## In the plain dusty paint the crumbs on the floors have, which knows the light of every room and of the street.
static func _paint(mesh: ArrayMesh) -> MeshInstance3D:
	if not _made.has("paint"):
		_made["paint"] = Mats._shader_mat(HeroFloor.CRUMB, {})
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _made["paint"]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _box(size: Vector3) -> BoxMesh:
	var box := BoxMesh.new()
	box.size = size
	return box


static func _rod(low: float, high: float, tall: float, sides: int = 7) -> CylinderMesh:
	var rod := CylinderMesh.new()
	rod.bottom_radius = low
	rod.top_radius = high
	rod.height = tall
	rod.radial_segments = sides
	rod.rings = 0
	return rod


## A tumbler full of buttons, or of what the sea leaves.
static func _filling(what: StringName) -> ArrayMesh:
	var bits: Array = []
	var r := RandomNumberGenerator.new()
	r.seed = hash(what)
	var colours: Array = [Color(0.42, 0.38, 0.29), Color(0.20, 0.045, 0.03), Color(0.03, 0.05, 0.10), Color(0.05, 0.045, 0.04), Color(0.28, 0.17, 0.06), Color(0.08, 0.13, 0.08)] if what == &"buttons" \
		else [Color(0.50, 0.42, 0.32), Color(0.46, 0.31, 0.24), Color(0.36, 0.33, 0.28), Color(0.52, 0.48, 0.40)]
	var count := 32 if what == &"buttons" else 15
	for i in count:
		var a := r.randf() * TAU
		var away := sqrt(r.randf()) * (0.019 if what == &"buttons" else 0.013)
		var at := Vector3(cos(a) * away, 0.008 + 0.062 * i / count, sin(a) * away)
		var turned := Basis(Vector3(r.randf() - 0.5, 0.0, r.randf() - 0.5).normalized(), r.randfn(0.0, 0.45 if what == &"buttons" else 1.4)) * Basis(Vector3.UP, a)
		var shape: Mesh = _rod(r.randf_range(0.0055, 0.0095), 0.006, 0.0026, 8) if what == &"buttons" else _rod(r.randf_range(0.009, 0.014), 0.002, r.randf_range(0.010, 0.022), 7)
		bits.append([shape, Transform3D(turned, at), _toned(colours[r.randi() % colours.size()], r.randf_range(0.7, 1.0))])
	return _joined("filling " + what, bits)


static func _flowers() -> ArrayMesh:
	var bits: Array = []
	var r := RandomNumberGenerator.new()
	r.seed = 61
	for i in 9:
		var a := i * 2.4
		var top := Vector3(cos(a) * r.randf_range(0.03, 0.10), r.randf_range(0.25, 0.36), sin(a) * r.randf_range(0.03, 0.10))
		var foot := Vector3(cos(a + 2.6) * 0.02, 0.03, sin(a + 2.6) * 0.02)
		var up := (top - foot).normalized()
		var side := up.cross(Vector3.RIGHT).normalized()
		var frame := Basis(side, up, side.cross(up))
		bits.append([_rod(0.0016, 0.0010, foot.distance_to(top), 4), Transform3D(frame, (foot + top) * 0.5), Color(0.16, 0.13, 0.06, 0.9)])
		var head := _rod(0.005, r.randf_range(0.014, 0.022), 0.017, 7)
		bits.append([head, Transform3D(frame, top), _toned([Color(0.24, 0.085, 0.05), Color(0.30, 0.19, 0.07), Color(0.26, 0.15, 0.13)][i % 3], r.randf_range(0.7, 1.0))])
	return _joined("flowers", bits)


static func _toned(c: Color, light: float) -> Color:
	return Color(c.r, c.g, c.b, light)


## Ink on something: as large as fits into so much width and height.
static func _words(text: String, room: Vector2, seen: float = 5.0) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = 44
	l.outline_size = 0
	l.modulate = INK
	l.double_sided = false
	l.shaded = false
	l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var size := ThemeDB.fallback_font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.font_size)
	l.pixel_size = minf(room.x / maxf(size.x, 1.0), room.y / maxf(size.y, 1.0))
	l.visibility_range_end = seen
	l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return l


## A paper label on a thread, with a name on it. `at` from the middle of the thing's foot; `up`: it hangs, else it lies.
static func _tag(l: Loose, text: String, at: Vector3, up: bool = false) -> void:
	var card := _paint(_joined("tag", [[_box(Vector3(0.092, 0.040, 0.0008)), Transform3D.IDENTITY, _toned(CARD, 1.0)], [_box(Vector3(0.0012, 0.034, 0.0008)), Transform3D(Basis.IDENTITY, Vector3(-0.034, 0.036, 0.0)), Color(0.10, 0.07, 0.04, 1.0)]]))
	card.name = "Tag"
	card.position = at + Vector3(0.0, 0.0018 - l.size.y * 0.5, 0.0)
	card.basis = Basis(Vector3.BACK, 0.06) if up else Basis(Vector3.UP, 0.12) * Basis(Vector3.RIGHT, -PI * 0.5)
	card.layers = Building.MOVING_LAYER
	card.visibility_range_end = 5.0
	var words := _words(text, Vector2(0.080, 0.026), 3.0)
	words.position.z = 0.0014
	words.layers = Building.MOVING_LAYER
	card.add_child(words)
	l.add_child(card)


# ---------------------------------------------------------------- names and lists

## The board at the street and the plate at the door upstairs. The family's own name has faded from both.
static func _bells(b: Building, names: PackedStringArray) -> void:
	var rows := names.duplicate()
	rows.sort()
	const STEP := 0.052
	var tall := STEP * rows.size() + 0.022
	var bits: Array = [[_box(Vector3(0.262, tall, 0.010)), Transform3D.IDENTITY, Color(0.085, 0.066, 0.042, 1.0)]]
	for i in rows.size():
		var y := (rows.size() * 0.5 - 0.5 - i) * STEP
		bits.append([_box(Vector3(0.186, 0.040, 0.004)), Transform3D(Basis(Vector3.BACK, 0.012 * (i % 3 - 1)), Vector3(-0.026, y, 0.0055)), _toned(CARD, 0.95 - 0.12 * (i % 3))])
		bits.append([_rod(0.012, 0.010, 0.012, 14), Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0.100, y, 0.010)), Color(0.30, 0.27, 0.21, 1.0)])
	var board := _paint(_joined("board %d" % rows.size(), bits))
	board.name = "Bells"
	board.layers = Building.SUN_LAYERS
	board.position = STREET
	for i in rows.size():
		if rows[i] == "":
			continue
		var words := _words(rows[i], Vector2(0.172, 0.030), 6.0)
		words.position = Vector3(-0.026, (rows.size() * 0.5 - 0.5 - i) * STEP, 0.0085)
		words.rotation.z = 0.012 * (i % 3 - 1)
		words.layers = Building.SUN_LAYERS
		board.add_child(words)
	b._zone = &"outside"
	b._put(_mine(board))
	var plate := _paint(_joined("plate", [[_box(Vector3(0.176, 0.052, 0.006)), Transform3D.IDENTITY, Color(0.085, 0.066, 0.042, 1.0)], [_box(Vector3(0.162, 0.040, 0.004)), Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.0025)), _toned(CARD, 0.95)]]))
	plate.name = "NamePlate"
	plate.transform = Transform3D(Basis(Vector3.UP, -PI * 0.5) * Basis(Vector3.BACK, -0.015), DOOR)
	if names[0] != "":
		var name_ := _words(names[0], Vector2(0.148, 0.030), 6.0)
		name_.position.z = 0.0060
		plate.add_child(name_)
	var push := Home.part("living/hall", "switch")
	push.position = Vector3(0.0, -0.105, -0.002)
	push.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plate.add_child(push)
	b._zone = &"upper"
	b._put(_mine(plate))


## What they wrote for themselves, on the fridge under the magnets where the drawing had been.
static func _list(b: Building) -> void:
	var door := _fridge_door(b)
	if door == null:
		return
	var p := b._item(&"note_list", Vector3(0.27, 1.105, 0.0335), 0.0, door)
	p.basis = Basis(Vector3.BACK, -0.04) * Basis(Vector3.RIGHT, PI * 0.5)
	(p.get_child(0) as Node3D).scale = Vector3(1.28, 1.0, 1.28)
	_mine(p)


# ---------------------------------------------------------------- what everybody has

const WIDE := {"photo_big": 0.20, "photo_mid": 0.15, "photo_small": 0.13, "stack_a": 0.27, "stack_b": 0.26, "row_a": 0.29, "row_b": 0.19, "row_c": 0.29, "alarm_clock": 0.12}


static func _note(full: Dictionary, t: Array) -> void:
	if not full.has(t[0]):
		full[t[0]] = []
	var wide: float = WIDE.get(String(t[1]).get_slice(":", 0), 0.16)
	(full[t[0]] as Array).append(Vector2(float(t[2]) - wide * 0.5, float(t[2]) + wide * 0.5))


static func _free(full: Dictionary, where: StringName, at: float, wide: float) -> bool:
	for taken: Vector2 in full.get(where, []):
		if at + wide * 0.5 > taken.x and at - wide * 0.5 < taken.y:
			return false
	return absf(at) + wide * 0.5 < 0.468


## China for as many as ate here, books for as much as they read, a television: whatever the life did not mention, and
## only where it left room. `bare` says what this one did not have.
static func _usual(who: Dictionary, full: Dictionary) -> Array:
	var out: Array = []
	var bare: Array = who.get("bare", [])
	var people: int = who.people
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(String(who.id))
	if not bare.has("china"):
		out.append([&"china", &"plate_stack" if people > 1 else &"plate", -0.42, -0.08, dice.randf() * TAU])
		out.append([&"china", &"soup_bowl", 0.40, -0.09, 0.0])
		for i in people + 1:
			out.append([&"china", &"cup", -0.18 + 0.17 * i + dice.randf_range(-0.02, 0.02), -0.13 if i == people else -0.05, dice.randf() * TAU])
	if not bare.has("glass"):
		for i in people + 1:
			out.append([&"glasses", &"tumbler", 0.27 + 0.085 * i, -0.13 + 0.05 * (i % 2), 0.0])
	if not full.has("tv"):
		out.append([&"tv", &"tv", dice.randf_range(0.0, 0.08), 0.01, dice.randf_range(0.16, 0.34)])
	if not full.has("sofa"):
		out.append([&"sofa", &"cushion", dice.randf_range(0.54, 0.64), 0.0, dice.randf_range(0.04, 0.18), {"lie": "lean"}])
	if not full.has("side"):
		out.append([[&"side", &"lamp", 0.02, 0.0, 0.8], [&"side", &"dead_plant", 0.0, 0.0, 0.8], [&"side", &"stack_b", -0.03, 0.02, 0.3]][dice.randi() % 3])
	if not full.has("stove"):
		out.append([&"stove", &"pot", -0.12, 0.08, dice.randf() * TAU])
	if not full.has("shelf") and not bare.has("shelf"):
		for tin: Array in [[&"salt", -0.36], [&"tea", -0.22], [&"sugar", -0.09]]:
			if dice.randf() < 0.75:
				out.append([&"shelf", tin[0], tin[1], dice.randf_range(-0.02, 0.02), dice.randf_range(-0.4, 0.4)])
	if not full.has("counter"):
		out.append([&"counter", &"cup", 0.10, 0.10, dice.randf() * TAU, {"lie": "over"}])
	if bare.has("books"):
		return out
	var left: int = [2, 4, 7, 12][who.books]
	for turn in 3:
		for where: StringName in [&"books_high_1", &"books_mid_2", &"books_high_2", &"books_mid_1", &"books_low_1", &"books_low_2"]:
			if left <= 0:
				break
			var kind: StringName = [&"row_a", &"stack_a", &"row_c", &"row_b", &"stack_b"][dice.randi() % 5]
			if who.books == 0:
				kind = [&"stack_b", &"dry_plant"][left % 2]
			var wide: float = WIDE.get(String(kind), 0.24)
			for x: float in ([-0.31, 0.0, 0.31] if turn != 1 else [0.31, 0.02, -0.30]):
				if _free(full, where, x, wide):
					var t := [where, kind, x, -0.02 if String(kind).begins_with("row") else 0.0, 0.0 if String(kind).begins_with("row") else dice.randf_range(-0.2, 0.2)]
					out.append(t)
					_note(full, t)
					left -= 1
					break
	return out
