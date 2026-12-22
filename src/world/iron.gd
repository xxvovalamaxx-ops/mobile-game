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


## The same as two heaps, for doors that gather all their iron in one mesh.
static func hinge_heaps(state: int, seed: int, fold: float, door_side: float) -> Array[Heap]:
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
			var pose := Transform3D(Basis(Vector3.BACK, rng.randf() * PI), Vector3(at.x, at.y, rng.randf_range(-0.35, 0.05)) * MM)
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


static func knob_heaps(state: int, seed: int, on: StringName, hand: float = 1.0) -> Array[Heap]:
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
	var shine := Color(0.0, 0.52 + rng.randf_range(-0.05, 0.05), [0.62, 0.40, 0.22][state] + rng.randf_range(-0.05, 0.05), rng.randf())
	var seat := Transform3D(Basis(Vector3.BACK, rng.randf() * TAU), Vector3(0, 0, face) * MM)
	if state == FAILING:
		# The grub screw is gone: it droops on its spindle.
		seat = Transform3D(Basis(Vector3.RIGHT, 0.10) * Basis(Vector3.UP, 0.03), Vector3(0, -0.8, face + 3.0) * MM) * Transform3D(seat.basis, Vector3.ZERO)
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
	var pose := _set_in(at, rng.randf() * PI, 0.05 * out, rng.randf_range(-0.3, 0.05) + out) * Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3.ZERO)
	heap.put("screw_%d" % (rng.randi() % 6), body * pose, Color(tone.r, tone.g + rng.randf_range(-0.10, 0.10), 0.0, rng.randf()), "screw_0_far")


# ---------------------------------------------------------------- on a door

const HINGES_AT: Array[float] = [0.30, 1.78]
const KNOB_HEIGHT := 1.0
const KNOB_IN := 0.062               # from the free edge
const JAMB := 0.014                  # how far a doorway's lining stands into the opening (Building._frame_x)
const BOLTED: Array[StringName] = [&"Door_flat_front", &"Door_store"]          # somebody wanted to be left alone
const HOOKED: Array[StringName] = [&"Door_flat_bed", &"Door_flat_living"]
const STAIN_LIFT := 0.0009


## How far gone the iron of a door is. Upstairs it stayed dry; down here it did not.
static func state_of(d: Draggable, wear: Array, place: float = 0.0) -> int:
	var damp := (0.02 if d.position.y > 1.0 else 0.42) + 0.40 * float(wear[1]) + place
	return SOUND if damp < 0.34 else (RUSTED if damp < 0.74 else FAILING)


## Everything a hinged door carries, in one mesh, and its two knobs in another
## that turns. The hinges' other halves stay on the frame: see on_frame().
static func on_door(d: Draggable, size: Vector3, wear: Array) -> void:
	var half := size.z * 0.5
	var seed := int(float(wear[0]) * 9973.0)
	var iron := Heap.new()
	var turning := Heap.new()
	var marks: Array = []
	var front := Basis.IDENTITY                       # +Z, the side it closes from
	var back := Basis(Vector3.UP, PI)                 # -Z, the side it opens to: hinges and lock case
	for k in 2:
		var state := state_of(d, wear, [0.0, 0.12][k])
		var pose := _hinge_pose(size, HINGES_AT[k])
		_pour(hinge_heaps(state, seed + k * 7, PI * 0.5, -1.0)[0], iron, pose)
		marks.append([Vector2(-22.5, 0), Vector2(18, TALL * 0.5), [0.3, 0.8, 1.0][state], 1.0, [0.3, 0.75, 0.9][state], pose * Transform3D(Basis.IDENTITY, Vector3(0, 0, -THICK * MM + STAIN_LIFT))])
	var state := state_of(d, wear)
	var x := size.x - KNOB_IN
	for side: Array in [[front, 1.0, &"keyplate"], [back, -1.0, &"lock"]]:
		var pose := Transform3D(side[0], Vector3(x, KNOB_HEIGHT, half * float(side[1])))
		var parts := knob_heaps(state, seed + int(side[1]) + 2, side[2], float(side[1]))
		_pour(parts[0], iron, pose)
		_pour(parts[1], turning, Transform3D(side[0], Vector3(0, 0, half * float(side[1]))))
		var on: Vector2 = KNOB_ON[side[2]]
		var body := Vector2(21, 93) if side[2] == &"keyplate" else Vector2(70, 48)
		marks.append([Vector2(-on.x * float(side[1]), -on.y), body, [0.2, 0.55, 0.8][state], 1.0, [0.15, 0.4, 0.6][state], pose * Transform3D(Basis.IDENTITY, Vector3(0, 0, STAIN_LIFT))])
	if d.name in BOLTED:
		var pose := Transform3D(Basis(Vector3.UP, Vector3.RIGHT, Vector3.FORWARD), Vector3(size.x - 0.086, 1.42, -half))
		_pour(bolt_heap(state, seed + 5, -11.0, -1.0), iron, pose)
		marks.append([Vector2.ZERO, Vector2(60, 18), [0.2, 0.6, 0.8][state], 1.0, [0.1, 0.4, 0.6][state], Transform3D(back, pose.origin + Vector3(0, 0, -STAIN_LIFT))])
	if d.name in HOOKED:
		for k in 2:
			var at := Vector3(size.x * 0.5, 1.72 - k * 0.24, -half)
			_pour(hook_heap(state if k == 0 else mini(state + 1, FAILING), seed + 11 + k), iron, Transform3D(back, at))
			marks.append([Vector2.ZERO, Vector2(12, 37), 0.4, 1.0, 0.25, Transform3D(back, at + Vector3(0, 0, -STAIN_LIFT))])
	var mi := _node("Iron", iron)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # it lies flat on the leaf, which has one
	d.add_child(mi)
	var knobs := _node("Lever", turning)
	knobs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	knobs.position = Vector3(x, KNOB_HEIGHT, 0.0)
	d.add_child(knobs)
	d.levers.append(knobs)
	var under := stains(marks, seed)
	under.visibility_range_end = 9.0
	d.add_child(under)


## The halves that stay behind on the frame when the door swings: two plates and
## the strike. Give it the door once it stands where it belongs.
static func on_frame(d: Draggable, wear: Array, jamb: float = JAMB) -> Node3D:
	var size := d.leaf_size
	var seed := int(float(wear[0]) * 9973.0)
	var iron := Heap.new()
	var marks: Array = []
	for k in 2:
		var state := state_of(d, wear, [0.0, 0.12][k])
		var pose := _hinge_pose(size, HINGES_AT[k], jamb)
		_pour(hinge_heaps(state, seed + k * 7, PI * 0.5, -1.0)[1], iron, pose)
		marks.append([Vector2(22.5, 0), Vector2(18, TALL * 0.5), [0.3, 0.8, 1.0][state], 1.0, [0.3, 0.75, 0.9][state],
				pose * Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3.ZERO) * Transform3D(Basis.IDENTITY, Vector3(0, 0, -THICK * MM + STAIN_LIFT))])
	var state := state_of(d, wear)
	var at := Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(size.x - jamb, KNOB_HEIGHT, -size.z * 0.5 - 0.010))
	_pour(strike_heap(state, seed + 3), iron, at)
	marks.append([Vector2.ZERO, Vector2(15, 67), [0.2, 0.7, 0.9][state], 1.0, [0.1, 0.5, 0.7][state], at * Transform3D(Basis.IDENTITY, Vector3(0, 0, STAIN_LIFT))])
	var root := Node3D.new()
	root.name = "Frame_" + String(d.name)
	root.transform = Transform3D(Basis(Vector3.UP, d.base_yaw), d.position)
	var mi := _node("Iron", iron)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 12.0
	root.add_child(mi)
	var under := stains(marks, seed + 1)
	under.visibility_range_end = 9.0
	root.add_child(under)
	return root


## The pin stands in the corner between the door's face and the frame.
static func _hinge_pose(size: Vector3, y: float, jamb: float = JAMB) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI), Vector3(jamb + THICK * MM, y, -size.z * 0.5 - THICK * MM))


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
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {} if far.is_empty() else {FAR_ERROR: far})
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
## in the plane z = 0, and may name a transform of its own after that.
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
		for c: Vector2 in [low, Vector2(low.x, high.y), high, low, high, Vector2(high.x, low.y)]:
			st.set_color(col)
			st.set_normal(xf.basis.z)
			st.set_uv(c)
			st.set_uv2(half)
			st.add_vertex(xf * (Vector3(at.x + c.x, at.y + c.y, 0.0) * MM))
	var mi := MeshInstance3D.new()
	mi.name = "Stains"
	mi.mesh = st.commit()
	mi.material_override = stain_material()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi
