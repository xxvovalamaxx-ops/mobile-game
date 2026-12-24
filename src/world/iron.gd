class_name Iron
extends RefCounted
## Door ironmongery: hinges, knobs, locks, strike plates, bolts and coat hooks.
## Made in single pieces by tools/models/iron.py and put together here, so that a
## hinge can lose a screw, stand off its wood or grow moss, and no two are alike.
##
## Every maker returns a Node3D whose +Z faces whoever looks at it and whose
## y = 0 is the middle of the piece. `state`: SOUND, RUSTED or FAILING.
## Everything shares one material and one 1024 sheet.

enum { SOUND, RUSTED, FAILING }

const DIR := "res://assets/models/own/iron/"
const SHADER := preload("res://src/shaders/iron.gdshader")
const STAIN := preload("res://src/shaders/iron_stain.gdshader")
const MM := 0.001
const FAR_ERROR := 0.0075          # metres the light copies are off by, as the renderer counts it: they take over at about 2 m

## The hinge, in millimetres; the same numbers as in tools/models/iron_maps.py.
const TALL := 110.0
const OUTER := 40.5
const THICK := 2.6
const SCREWS := {&"a": [Vector2(28.4, 96.0), Vector2(31.2, 55.0), Vector2(28.8, 13.0)], &"b": [Vector2(28.0, 95.4), Vector2(30.6, 53.8), Vector2(28.6, 13.6)]}

static var _pieces: Dictionary = {}          # name -> surface arrays
static var _mats: Dictionary = {}


## Pieces on their way to one mesh: near ones and the light copies for afar.
class Heap:
	var near: Array = []        # [piece, transform in metres, colour]
	var far: Array = []

	func put(piece: String, xf: Transform3D, tone: Color, far_piece: String = "same") -> void:
		if piece != "":
			near.append([piece, xf, tone])
		if far_piece == "same":
			far_piece = piece + "_far"
		if far_piece != "" and Iron._has(far_piece):
			far.append([far_piece, xf, tone])


static func material() -> ShaderMaterial:
	if not _mats.has(&"iron"):
		_mats[&"iron"] = Mats._shader_mat(SHADER, {"albedo_tex": load(DIR + "iron_albedo.png"), "normal_tex": load(DIR + "iron_normal.png"), "orm_tex": load(DIR + "iron_orm.png")})
	return _mats[&"iron"]


static func stain_material() -> ShaderMaterial:
	if not _mats.has(&"stain"):
		_mats[&"stain"] = Mats._shader_mat(STAIN, {})
	return _mats[&"stain"]


# ---------------------------------------------------------------- hinge

## A butt hinge laid on the face of the wood. The pin is the Y axis; the plates
## lie in the plane z = 0 with the barrel standing out of it.
## fold: the angle between the plates, PI when both lie flat. The door's plate
## stays where it is; the frame's turns. door_side: +1 the door is to the right.
## Children: "Leaf" (goes with the door, holds the barrel) and "Frame".
static func hinge(state: int = RUSTED, seed: int = 0, fold: float = PI, door_side: float = 1.0) -> Node3D:
	var root := Node3D.new()
	root.name = "Hinge"
	var parts := hinge_heaps(state, seed, fold, door_side)
	for k in 2:
		root.add_child(_node(["Leaf", "Frame"][k], parts[k]))
	return root


## The half that stays on the frame when a door has been carried off, its plate
## on the `side` (+1 right, -1 left) of the pin.
static func half_hinge(state: int = RUSTED, seed: int = 0, side: float = 1.0) -> Node3D:
	return _lone("HalfHinge", hinge_heaps(state, seed, PI, -side, true)[1])


## The same as two heaps, for doors that gather all their iron in one mesh.
## `alone`: the door is gone, and with it two of the five knuckles.
static func hinge_heaps(state: int, seed: int, fold: float, door_side: float, alone: bool = false) -> Array[Heap]:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7919 * (seed + 1)
	var door := Heap.new()
	var frame := Heap.new()
	var kind := "s" if state == SOUND else "r"
	var tone := Color([0.0, 0.10, 0.22][state] + rng.randf() * 0.10, 0.5 + rng.randf_range(-0.07, 0.07), 0.0, rng.randf())
	var flip := rng.randf() < 0.5
	var mid := Transform3D(Basis.IDENTITY, Vector3(0, -TALL * 0.5 * MM, 0))
	for k in 2:
		var side := &"a" if (k == 0) == flip else &"b"
		var heap: Heap = [door, frame][k]
		# Pieces are drawn with the pin on their left; the other side is a mirror image.
		var hand := door_side if k == 0 else -door_side
		var turn := Basis.IDENTITY if k == 0 else Basis(Vector3.UP, -hand * (PI - fold))
		var loose := Transform3D.IDENTITY
		if state == FAILING and k == 1:
			# The frame's half hangs by its last screws: off the wood at the foot, and a little askew.
			loose = Transform3D(Basis(Vector3.UP, -hand * 0.075) * Basis(Vector3.RIGHT, 0.028) * Basis(Vector3.BACK, hand * 0.022), Vector3(hand * 0.4, -1.4, 1.2) * MM)
		var xf := Transform3D(turn, Vector3.ZERO) * loose * mid * Transform3D(Basis.from_scale(Vector3(hand, 1, 1)), Vector3.ZERO)
		heap.put("leaf_%s_%s" % [side, kind], xf, tone)
		for n in 3:
			var at: Vector2 = SCREWS[side][n]
			var pose := Transform3D(Basis(Vector3.BACK, rng.randf() * PI), Vector3(at.x, at.y, rng.randf_range(0.50, 0.95)) * MM)
			if state == FAILING and k == 1 and n == 2:
				heap.put("hole", xf * Transform3D(Basis.IDENTITY, Vector3(at.x, at.y, -0.2) * MM), tone)
				continue
			if state == FAILING and k == 1 and n == 0:
				pose = Transform3D(Basis(Vector3(0.6, 0.8, 0).normalized(), 0.16) * pose.basis, Vector3(at.x, at.y - 0.3, 3.6) * MM)
			if state == FAILING and k == 0 and n == 0:
				pose.origin.z += 1.3 * MM
			var pick := rng.randi() % 3 + (3 if state == SOUND else 0)
			heap.put("screw_%d" % pick, xf * pose, Color(tone.r, tone.g + rng.randf_range(-0.10, 0.10), 0.0, rng.randf()), "screw_0_far")
		if state != SOUND:
			for tuft in 3:
				if rng.randf() < [0.95, 0.9, 0.45][tuft]:
					var grow := Vector3(rng.randf_range(0.8, 1.15), rng.randf_range(0.8, 1.1), rng.randf_range(0.75, 1.1))
					var y := [89.0, 22.0, 59.0][tuft] as float
					var about := Transform3D(Basis.from_scale(grow), Vector3(5.6 * (1.0 - grow.x), y * (1.0 - grow.y) + rng.randf_range(-3, 3), 0) * MM)
					heap.put("moss_%d" % tuft, Transform3D(turn, Vector3.ZERO) * mid * Transform3D(Basis.from_scale(Vector3(hand, 1, 1)), Vector3.ZERO) * about, Color(0, 0.5 + rng.randf_range(-0.12, 0.08), 0, rng.randf()), "")
	if alone:
		frame.put("knuckles_" + kind, mid, tone)
		return [door, frame]
	# The barrel goes with the door. The pin of a failing one has worked its way up.
	var spin := Transform3D(Basis(Vector3.UP, rng.randf_range(-0.25, 0.25)), Vector3.ZERO)
	door.put("barrel_" + kind, spin * mid, tone)
	door.put("tip_foot", spin * mid, tone)
	if state == FAILING:
		door.put("pin", mid, tone, "")
		door.put("tip_top", Transform3D(Basis(Vector3.BACK, 0.05), Vector3(0.6, 8.0, 0) * MM) * mid, tone)
	else:
		door.put("tip_top", spin * mid, tone)
	return [door, frame]


# ---------------------------------------------------------------- knobs and locks

const KEYPLATE_SCREWS := [Vector2(0, 84), Vector2(0, -84)]
const LOCK_SCREWS := [Vector2(-62, 40), Vector2(62, 40), Vector2(62, -40), Vector2(-62, -40)]
const KNOB_ON := {&"keyplate": Vector2(0, 28), &"lock": Vector2(24, 20)}
const SMALL := 0.72          # screws in the lighter pieces


## A brass knob on its tall plate with a keyhole. The knob's axis is the origin.
## Children: "Fixed" and "Turn"; turn the second about Z.
static func knob(state: int = RUSTED, seed: int = 0) -> Node3D:
	return _pair("Knob", knob_heaps(state, seed, &"keyplate"))


## A rim lock: an iron case screwed on the face of the door, its tongue out at
## the free edge (+X, `hand` -1 mirrors it) and a knob on it. Origin as above.
static func rim_lock(state: int = RUSTED, seed: int = 0, hand: float = 1.0) -> Node3D:
	return _pair("RimLock", knob_heaps(state, seed, &"lock", hand))


static func _pair(label: String, parts: Array[Heap]) -> Node3D:
	var root := Node3D.new()
	root.name = label
	root.add_child(_node("Fixed", parts[0]))
	root.add_child(_node("Turn", parts[1]))
	return root


## `bare`: somebody took the knob, and the square spindle sticks out.
static func knob_heaps(state: int, seed: int, on: StringName, hand: float = 1.0, bare: bool = false) -> Array[Heap]:
	var rng := RandomNumberGenerator.new()
	rng.seed = 104729 * (seed + 1)
	var fixed := Heap.new()
	var turn := Heap.new()
	var tone := _tone(state, rng, [0.0, 0.16, 0.34][state])
	var face := 20.0 if on == &"lock" else 2.2
	var mirror := Transform3D(Basis.from_scale(Vector3(hand, 1, 1)), Vector3.ZERO)
	var at: Vector2 = KNOB_ON[on]
	var plate := Transform3D(Basis.IDENTITY, Vector3(-at.x, -at.y, face) * MM)
	var loose := Transform3D.IDENTITY
	if state == FAILING:
		if on == &"lock":
			# Two screws let go: it leans off the door at the top.
			loose = _about(Vector3(at.x, -40, 0), Basis(Vector3.RIGHT, 0.055) * Basis(Vector3.BACK, -0.03))
		else:
			# Hangs by the upper screw and has swung round it.
			loose = _about(Vector3(0, 84, 0), Basis(Vector3.BACK, 0.05) * Basis(Vector3.RIGHT, -0.022))
	var body := mirror * plate * loose
	fixed.put(on, body, tone)
	var spots: Array = LOCK_SCREWS if on == &"lock" else KEYPLATE_SCREWS
	for n in spots.size():
		if state == FAILING and n == (1 if on == &"keyplate" else 0):
			fixed.put("hole", body * _set_in(spots[n], 0.0, 0.0, -0.1), tone, "")
			continue
		var out := 2.6 if state == FAILING and n == spots.size() - 1 and on == &"lock" else 0.0
		_screw(fixed, body, spots[n], rng, tone, SMALL, out)
	if on == &"lock":
		fixed.put("tongue", body * Transform3D(Basis.IDENTITY, Vector3(70.0 - (0.0 if state == FAILING else 6.0), at.y, -10) * MM), tone)
		# The snib that held the latch back, under the case.
		fixed.put("tongue", body * Transform3D(Basis(Vector3.DOWN, Vector3.RIGHT, Vector3.BACK) * Basis.from_scale(Vector3(0.5, 0.75, 0.7)), Vector3(-34, -47, -10) * MM), Color(0.0, 0.62, 0.0, 0.7), "")
	var shine := Color(0.0, [0.52, 0.45, 0.39][state] + rng.randf_range(-0.05, 0.05), [0.60, 0.38, 0.20][state] + rng.randf_range(-0.05, 0.05), rng.randf())
	var seat := Transform3D(Basis(Vector3.BACK, rng.randf() * TAU), Vector3(0, 0, face) * MM)
	if state == FAILING:
		# The grub screw is gone: it droops on its spindle.
		seat = Transform3D(Basis(Vector3.RIGHT, 0.10) * Basis(Vector3.UP, 0.03), Vector3(0, -0.8, face + 3.0) * MM) * Transform3D(seat.basis, Vector3.ZERO)
	if bare:
		turn.put("tongue", seat * Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT) * Basis.from_scale(Vector3(1.25, 0.44, 0.6)), Vector3.ZERO), tone)
	else:
		turn.put("knob", seat, shine)
	return [fixed, turn]


# ---------------------------------------------------------------- strike plate, bolt, hook

## What the tongue of a lock falls into: a plate with a hole, let into the frame.
static func strike(state: int = RUSTED, seed: int = 0) -> Node3D:
	return _lone("Strike", strike_heap(state, seed))


static func strike_heap(state: int, seed: int) -> Heap:
	var rng := RandomNumberGenerator.new()
	rng.seed = 15485863 * (seed + 1)
	var heap := Heap.new()
	var tone := _tone(state, rng, [0.0, 0.10, 0.26][state])
	var body := Transform3D(Basis.IDENTITY, Vector3(0, 0, 2.0) * MM)
	if state == FAILING:
		body = body * _about(Vector3(0, -55, 0), Basis(Vector3.RIGHT, 0.045) * Basis(Vector3.BACK, 0.07))
	heap.put("strike", body, tone)
	for n in 2:
		if state == FAILING and n == 0:
			heap.put("hole", body * _set_in(Vector2(0, 55), 0.0, 0.0, -0.1), tone, "")
		else:
			_screw(heap, body, Vector2(0, 55 - 110 * n), rng, tone, SMALL)
	return heap


## A barrel bolt lying along Y, its bar shot `out` millimetres upwards. The loop
## it runs into sits `gap` millimetres above the plate; none if `gap` is negative.
static func bolt(state: int = RUSTED, seed: int = 0, out: float = 26.0, gap: float = 6.0) -> Node3D:
	return _lone("Bolt", bolt_heap(state, seed, out, gap))


static func bolt_heap(state: int, seed: int, out: float = 26.0, gap: float = 6.0) -> Heap:
	var rng := RandomNumberGenerator.new()
	rng.seed = 32452843 * (seed + 1)
	var heap := Heap.new()
	var tone := _tone(state, rng, [0.0, 0.10, 0.24][state])
	var body := Transform3D(Basis.IDENTITY, Vector3(0, 0, 2.2) * MM)
	if state == FAILING:
		body = body * _about(Vector3(-13, -52, 0), Basis(Vector3.BACK, 0.06) * Basis(Vector3.RIGHT, 0.03))
	heap.put("bolt", body, tone)
	for n in 4:
		var at := Vector2(-13 if n % 2 == 0 else 13, 52 if n < 2 else -52)
		if state == FAILING and n == 1:
			heap.put("hole", body * _set_in(at, 0.0, 0.0, -0.1), tone, "")
		else:
			_screw(heap, body, at, rng, tone, SMALL, 2.2 if state == FAILING and n == 0 else 0.0)
	for y: float in [34.0, -38.0]:
		heap.put("strap", body * Transform3D(Basis.IDENTITY, Vector3(0, y, 0) * MM), tone)
	var turn := 0.5 if state == SOUND else (-0.9 if state == RUSTED else 1.25)
	heap.put("bar", body * Transform3D(Basis(Vector3.UP, turn), Vector3(0, out if state != FAILING else -14.0, 5.4) * MM), tone)
	if gap >= 0.0:
		var keep := Transform3D(Basis.IDENTITY, Vector3(0, 60.0 + gap + 13.0, 2.2) * MM)
		heap.put("keeper", keep, tone)
		heap.put("strap", keep, tone)
		for s: float in [-1.0, 1.0]:
			_screw(heap, keep, Vector2(13.0 * s, 0), rng, tone, SMALL)
	return heap


## A cast double hook for coats.
static func hook(state: int = RUSTED, seed: int = 0) -> Node3D:
	return _lone("Hook", hook_heap(state, seed))


static func hook_heap(state: int, seed: int) -> Heap:
	var rng := RandomNumberGenerator.new()
	rng.seed = 49979687 * (seed + 1)
	var heap := Heap.new()
	var tone := _tone(state, rng, [0.0, 0.22, 0.42][state])
	var body := Transform3D(Basis(Vector3.BACK, rng.randf_range(-0.03, 0.03)), Vector3(0, 0, 4.0) * MM)
	if state == FAILING:
		# One screw left: it has swung down round it and nods forward.
		body = body * _about(Vector3(0, 29, 0), Basis(Vector3.BACK, 0.34) * Basis(Vector3.RIGHT, 0.09))
	heap.put("hook", body, tone)
	heap.put("arms", body, tone)
	_screw(heap, body, Vector2(0, 29), rng, tone, SMALL, 2.4 if state == FAILING else 0.0)
	if state == FAILING:
		heap.put("hole", body * _set_in(Vector2(0, -30), 0.0, 0.0, -0.1), tone, "")
	else:
		_screw(heap, body, Vector2(0, -30), rng, tone, SMALL)
	return heap


static func _lone(label: String, heap: Heap) -> Node3D:
	var root := Node3D.new()
	root.name = label
	root.add_child(_node("Iron", heap))
	return root


static func _tone(state: int, rng: RandomNumberGenerator, gone: float) -> Color:
	return Color(gone + rng.randf() * 0.10 * float(state > 0), 0.5 + rng.randf_range(-0.07, 0.07), 0.0, rng.randf())


## A turn about a point given in millimetres.
static func _about(at: Vector3, turn: Basis) -> Transform3D:
	return Transform3D(Basis.IDENTITY, at * MM) * Transform3D(turn, Vector3.ZERO) * Transform3D(Basis.IDENTITY, -at * MM)


static func _set_in(at: Vector2, turn: float, lean: float, z: float) -> Transform3D:
	return Transform3D(Basis(Vector3(0.6, 0.8, 0.0), lean) * Basis(Vector3.BACK, turn), Vector3(at.x, at.y, z) * MM)


static func _screw(heap: Heap, body: Transform3D, at: Vector2, rng: RandomNumberGenerator, tone: Color, size: float = 1.0, out: float = 0.0) -> void:
	var pose := _set_in(at, rng.randf() * PI, 0.05 * out, rng.randf_range(0.35, 0.65) + out) * Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3.ZERO)
	heap.put("screw_%d" % (rng.randi() % 6), body * pose, Color(tone.r, tone.g + rng.randf_range(-0.10, 0.10), 0.0, rng.randf()), "screw_0_far")


# ---------------------------------------------------------------- on a door

const HINGES_AT: Array[float] = [0.30, 1.78]
const KNOB_HEIGHT := 1.0
const KNOB_IN := 0.062               # from the free edge
const STAIN_LIFT := 0.0009
const BUTT := Vector2(-22.5, 18.0)   # the middle of a hinge's plate and half its width, as its door side sees it
## How far a doorway's lining stands into the opening where the door meets it: 0.014 as Building._frame_x builds it.
## and as corridor_doors.py does. On the free side of the front door the porch has a board of its own.
const JAMBS := {&"Door_kitchen": 0.0035, &"Door_store": 0.0035, &"Door_flat_front": 0.0262}
const CATCHES := {&"Door_kitchen": 0.0035, &"Door_store": 0.0035, &"Door_flat_front": 0.0262, &"Door_entry": 0.0225}
const THIN := {&"Door_entry": 0.046}                                           # its leaf is the street's own (HeroFront)
const NO_CASE: Array[StringName] = [&"Door_entry"]                            # no rail behind the knob to screw a lock case to
const BOLTED: Array[StringName] = [&"Door_flat_front", &"Door_store", &"Door_entry"]          # somebody wanted to be left alone
const HOOKED: Array[StringName] = [&"Door_flat_bed", &"Door_flat_living"]


## How far gone the iron of a door is. Upstairs it stayed dry; down here it did not.
static func state_of(d: Draggable, wear: Array, place: float = 0.0) -> int:
	var damp := (0.02 if d.position.y > 1.0 else 0.42) + 0.40 * float(wear[1]) + place
	return SOUND if damp < 0.34 else (RUSTED if damp < 0.74 else FAILING)


## What the wet did under a piece, by its state: [rust, how far it ran].
static func _wet(state: int, much: float = 1.0) -> Array:
	return [[0.30, 0.80, 1.0][state] * much, [0.20, 0.65, 0.85][state] * much]


static func _mark(at: Vector2, half: Vector2, state: int, much: float, xf: Transform3D, wood := Vector2(-1000, 1000)) -> Array:
	var wet := _wet(state, much)
	return [at, half, wet[0], 1.0, wet[1], xf * Transform3D(Basis.IDENTITY, Vector3(0, 0, STAIN_LIFT)), wood]


## Behind a knob's tall plate, which steps in at both ends.
static func plate_marks(state: int, xf: Transform3D) -> Array:
	return [_mark(Vector2(0, -28), Vector2(19, 74), state, 0.0, xf), _mark(Vector2(0, -28), Vector2(14, 92), state, 0.7, xf)]


## A hinge where it belongs: `pose` as hinge() has it. The door's half goes to one
## heap, the frame's to another, and so do their marks.
static func hang_hinge(door: Heap, frame: Heap, door_marks: Array, frame_marks: Array, pose: Transform3D, state: int, seed: int, fold: float, side: float, wood := Vector2(-1000, 1000)) -> void:
	var parts := hinge_heaps(state, seed, fold, side)
	var down := Transform3D(Basis.IDENTITY, Vector3(0, 0, -THICK * MM))
	if door != null:
		_pour(parts[0], door, pose)
		door_marks.append(_mark(Vector2(-BUTT.x * side, 0), Vector2(BUTT.y, TALL * 0.5), state, 1.0, pose * down, wood))
	if frame != null:
		_pour(parts[1], frame, pose)
		var turn := Transform3D(Basis(Vector3.UP, side * (PI - fold)), Vector3.ZERO)
		frame_marks.append(_mark(Vector2(BUTT.x * side, 0), Vector2(BUTT.y, TALL * 0.5), state, 1.0, pose * turn * down, wood))


## Everything a hinged door carries, in one mesh, and its two knobs in another
## that turns. `swing`: +1 it opens towards its -Z, -1 towards +Z. The hinges'
## other halves stay on the frame: see on_frame(). From here on it turns about their pin.
static func on_door(d: Draggable, size: Vector3, wear: Array, swing: float = 1.0) -> void:
	d.pivot = pin(d, swing)
	var half: float = float(THIN.get(d.name, size.z)) * 0.5
	var seed := int(float(wear[0]) * 9973.0)
	var iron := Heap.new()
	var turning := Heap.new()
	var marks: Array = []
	var inner := Basis(Vector3.UP, PI) if swing > 0.0 else Basis.IDENTITY       # the face it opens towards: hinges and lock case
	var outer := inner * Basis(Vector3.UP, PI)
	for k in 2:
		hang_hinge(iron, null, marks, [], _hinge_pose(d, half, HINGES_AT[k], swing), state_of(d, wear, [0.12, 0.0][k]), seed + k * 7, PI * 0.5, -swing)
	var state := state_of(d, wear)
	var x := size.x - KNOB_IN
	for side: Array in [[outer, -swing, &"keyplate"], [inner, swing, &"keyplate" if d.name in NO_CASE else &"lock"]]:
		var away := Vector3(0, 0, -half * float(side[1]))
		var pose := Transform3D(side[0], Vector3(x, KNOB_HEIGHT, 0) + away)
		var hand := -float(side[1])
		var parts := knob_heaps(state, seed + int(side[1]) + 2, side[2], hand)
		_pour(parts[0], iron, pose)
		_pour(parts[1], turning, Transform3D(side[0], away))
		var on: Vector2 = KNOB_ON[side[2]]
		if side[2] == &"keyplate":
			marks.append_array(plate_marks(state, pose))
		else:
			marks.append(_mark(Vector2(-on.x * hand, -on.y), Vector2(70, 48), state, 0.7, pose))
	if d.name in BOLTED:
		var pose := Transform3D(Basis(Vector3.UP * swing, Vector3.RIGHT, inner.z), Vector3(size.x - 0.086, 1.42, -half * swing))
		_pour(bolt_heap(state, seed + 5, -11.0, -1.0), iron, pose)
		marks.append(_mark(Vector2.ZERO, Vector2(60, 18), state, 0.7, Transform3D(inner, pose.origin)))
	if d.name in HOOKED:
		for k in 2:
			var pose := Transform3D(inner, Vector3(size.x * 0.5, 1.72 - k * 0.24, -half * swing))
			_pour(hook_heap(state if k == 0 else mini(state + 1, FAILING), seed + 11 + k), iron, pose)
			marks.append(_mark(Vector2.ZERO, Vector2(9, 34), state, 0.6, pose))
	d.add_child(_still("Iron", iron))
	var knobs := _still("Lever", turning)
	knobs.position = Vector3(x, KNOB_HEIGHT, 0.0)
	d.add_child(knobs)
	d.levers.append(knobs)
	d.add_child(stains(marks, seed))


## The halves that stay behind on the frame when the door swings: two plates and
## the strike. Give it the door once it stands where it belongs.
static func on_frame(d: Draggable, wear: Array, swing: float = 1.0) -> Node3D:
	var half: float = float(THIN.get(d.name, d.leaf_size.z)) * 0.5
	var seed := int(float(wear[0]) * 9973.0)
	var iron := Heap.new()
	var marks: Array = []
	for k in 2:
		hang_hinge(null, iron, [], marks, _hinge_pose(d, half, HINGES_AT[k], swing), state_of(d, wear, [0.12, 0.0][k]), seed + k * 7, PI * 0.5, -swing)
	var state := state_of(d, wear)
	var catch_z := -swing * (0.0 if d.name in NO_CASE else half + 0.010)
	var at := Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(d.leaf_size.x - float(CATCHES.get(d.name, 0.014)), KNOB_HEIGHT, catch_z))
	_pour(strike_heap(state, seed + 3), iron, at)
	marks.append(_mark(Vector2.ZERO, Vector2(15, 67), state, 0.8, at))
	var root := Node3D.new()
	root.name = "Frame_" + String(d.name)
	root.transform = Transform3D(Basis(Vector3.UP, d.base_yaw), d.position)
	var plates := _still("Iron", iron)
	plates.visibility_range_end = 8.0           # two plates and a strike are ten pixels from there
	root.add_child(plates)
	root.add_child(stains(marks, seed + 1))
	return root


## Where the pin of a door's hinges stands: what the leaf must turn about.
static func pin(d: Draggable, swing: float) -> Vector3:
	return _hinge_pose(d, float(THIN.get(d.name, d.leaf_size.z)) * 0.5, 0.0, swing).origin


## The pin stands in the corner between the door's face and the frame.
static func _hinge_pose(d: Draggable, half: float, y: float, swing: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI) if swing > 0.0 else Basis.IDENTITY, Vector3(float(JAMBS.get(d.name, 0.014)) + THICK * MM, y, -swing * (half + THICK * MM)))


## Iron that lies flat on something that already has a shadow.
static func _still(label: String, heap: Heap) -> MeshInstance3D:
	var mi := _node(label, heap)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 12.0
	return mi


static func _pour(from: Heap, to: Heap, xf: Transform3D) -> void:
	for list: Array in [[from.near, to.near], [from.far, to.far]]:
		for e: Array in list[0]:
			(list[1] as Array).append([e[0], xf * (e[1] as Transform3D), e[2]])


# ---------------------------------------------------------------- putting together

static func _load() -> void:
	if not _pieces.is_empty():
		return
	var scene := load(DIR + "iron.glb") as PackedScene
	if scene == null:
		push_warning("Missing model: iron.glb")
		return
	var root := scene.instantiate()
	for n in root.find_children("*", "MeshInstance3D", true, false):
		_pieces[String(n.name)] = (n as MeshInstance3D).mesh.surface_get_arrays(0)
	root.free()


static func _has(piece: String) -> bool:
	_load()
	return _pieces.has(piece)


static func _node(label: String, heap: Heap) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = label
	mi.mesh = commit(heap)
	mi.material_override = material()
	return mi


## One mesh out of everything in the heap, with the light copies as its far version.
static func commit(heap: Heap) -> ArrayMesh:
	_load()
	var out := {"v": PackedVector3Array(), "n": PackedVector3Array(), "t": PackedFloat32Array(), "uv": PackedVector2Array(), "c": PackedColorArray()}
	var near := _append(out, heap.near)
	var far := _append(out, heap.far)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = out.v
	arrays[Mesh.ARRAY_NORMAL] = out.n
	arrays[Mesh.ARRAY_TANGENT] = out.t
	arrays[Mesh.ARRAY_TEX_UV] = out.uv
	arrays[Mesh.ARRAY_COLOR] = out.c
	arrays[Mesh.ARRAY_INDEX] = near
	var mesh := ArrayMesh.new()
	if near.is_empty():
		return mesh
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {FAR_ERROR: far} if not far.is_empty() and far.size() < near.size() else {})
	return mesh


static func _append(out: Dictionary, list: Array) -> PackedInt32Array:
	var index := PackedInt32Array()
	for entry: Array in list:
		if not _pieces.has(entry[0]):
			push_warning("No such piece of iron: " + entry[0])
			continue
		var from: Array = _pieces[entry[0]]
		var xf: Transform3D = entry[1]
		var mirrored := xf.basis.determinant() < 0.0
		var turn := xf.basis.inverse().transposed()
		var first: int = (out.v as PackedVector3Array).size()
		var verts: PackedVector3Array = from[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = from[Mesh.ARRAY_NORMAL]
		var tangents: PackedFloat32Array = from[Mesh.ARRAY_TANGENT]
		out.v.append_array(xf * verts)
		out.uv.append_array(from[Mesh.ARRAY_TEX_UV])
		for i in verts.size():
			out.n.append((turn * normals[i]).normalized())
			var t := (xf.basis * Vector3(tangents[i * 4], tangents[i * 4 + 1], tangents[i * 4 + 2])).normalized()
			out.t.append_array([t.x, t.y, t.z, -tangents[i * 4 + 3] if mirrored else tangents[i * 4 + 3]])
			out.c.append(entry[2])
		var ids: PackedInt32Array = from[Mesh.ARRAY_INDEX]
		for i in range(0, ids.size(), 3):
			index.append(first + ids[i])
			index.append(first + ids[i + (2 if mirrored else 1)])
			index.append(first + ids[i + (1 if mirrored else 2)])
	return index


## The marks irons leave on wood: each is [middle, half its size, rust, shadow, how far it ran] in millimetres
## in the plane z = 0; after that it may name a transform of its own, and how far the wood goes to either side.
static func stains(list: Array, seed: int = 0) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed + 5
	for s: Array in list:
		var at: Vector2 = s[0]
		var half: Vector2 = s[1]
		var col := Color(s[2], s[3], s[4], rng.randf())
		var low := Vector2(-half.x - 11.0, -half.y - 10.0 - 100.0 * float(s[4]))
		var high := Vector2(half.x + 11.0, half.y + 11.0)
		var xf: Transform3D = s[5] if s.size() > 5 else Transform3D.IDENTITY
		if s.size() > 6:
			low.x = maxf(low.x, (s[6] as Vector2).x - at.x)
			high.x = minf(high.x, (s[6] as Vector2).y - at.x)
		for c: Vector2 in [low, Vector2(low.x, high.y), high, low, high, Vector2(high.x, low.y)]:
			st.set_color(col)
			st.set_normal(xf.basis.z)
			st.set_uv(c)
			st.set_uv2(half)
			st.add_vertex(xf * (Vector3(at.x + c.x, at.y + c.y, 0.0) * MM))
	var mi := MeshInstance3D.new()
	mi.name = "Stains"
	mi.visibility_range_end = 6.0
	mi.mesh = st.commit()
	mi.material_override = stain_material()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi
