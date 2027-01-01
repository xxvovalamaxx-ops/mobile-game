class_name Matter
extends RefCounted
## What things are made of, and the few rules that follow from it.
##
## No rule here knows the name of a thing. Each reads four facts: what it is made
## of, what it weighs, how big it is, and how it is lying. The same rules hold
## for the player, for the hunter, for a door closer and for a door left to swing:
## all of them push with so many newtons, and what stands in the way holds so many.

const G := 9.81

## friction, bounce: how it slides and how it springs back.
## low: how far under its middle the weight sits (a share of its height).
## soft: how much of a landing it swallows, 0 stone .. 1 a heap of coats.
## brace: newtons it bears when it is caught between a door and something solid.
## brittle: it breaks instead of bouncing.
## jam: newtons a chair's worth of it bears when it is set against a door on
##   purpose, before it skids, bends or cracks. Smooth stuff slips.
const OF := {
	&"metal": {"friction": 0.42, "bounce": 0.24, "low": 0.04, "soft": 0.0, "brace": 1400.0, "jam": 150.0},
	&"glass": {"friction": 0.36, "bounce": 0.14, "low": 0.12, "soft": 0.0, "brace": 60.0, "jam": 0.0, "brittle": true},      # the base is the heavy end
	&"china": {"friction": 0.4, "bounce": 0.08, "low": 0.08, "soft": 0.0, "brace": 120.0, "jam": 0.0, "brittle": true},
	&"wood": {"friction": 0.6, "bounce": 0.1, "low": 0.06, "soft": 0.1, "brace": 1200.0, "jam": 880.0},
	&"plastic": {"friction": 0.48, "bounce": 0.2, "low": 0.08, "soft": 0.1, "brace": 420.0, "jam": 450.0},
	&"cloth": {"friction": 0.9, "bounce": 0.0, "low": 0.0, "soft": 0.85, "brace": 40.0, "jam": 260.0},
	&"paper": {"friction": 0.55, "bounce": 0.05, "low": 0.0, "soft": 0.4, "brace": 30.0, "jam": 60.0},
	&"card": {"friction": 0.5, "bounce": 0.02, "low": 0.0, "soft": 0.5, "brace": 160.0, "jam": 190.0},
	&"stone": {"friction": 0.7, "bounce": 0.05, "low": 0.0, "soft": 0.0, "brace": 3000.0, "jam": 700.0},
	&"plaster": {"friction": 0.65, "bounce": 0.04, "low": 0.0, "soft": 0.05, "brace": 300.0, "jam": 90.0},
	&"brick": {"friction": 0.7, "bounce": 0.05, "low": 0.0, "soft": 0.0, "brace": 3000.0, "jam": 700.0},
	&"organic": {"friction": 0.7, "bounce": 0.0, "low": 0.0, "soft": 0.6, "brace": 60.0, "jam": 80.0},
}

# Who pushes how hard, in newtons at the handle.
const HAND := 260.0           # the player, leaning into it
const BODY := 380.0           # the player's own weight, stood behind the leaf
const CLOSER := 9.0           # an old spring pulling a door shut
const SWING := 55.0           # a door let go: this much for every rad/s it still has
const DRIFT := 160.0          # the hunter with nothing on its mind
const LOOK := 260.0           # the hunter going to see what that was
const HUNT := 460.0           # and coming for you
const RAGE := 1.3             # times this for a while after a stun
const HEAVE := 1.35           # a shoulder into it, for a moment, over a steady push

const UNDER_HANDLE := 0.95    # m: what is taller than this is leaned until it fits under a handle
const LEAN := 0.32            # rad: as steep as somebody shoves a chair in

const LEAF_SOFT := 0.5        # dead leaves underfoot swallow half a landing
const WATER_SOFT := 0.35

static var _box := BoxShape3D.new()


static func of(mat: StringName) -> Dictionary:
	return OF.get(mat, OF[&"wood"])


# ------------------------------------------------------------ weight

## `l` and everything that rests on it, and on that. `seen` is left out.
static func pile(l: FreeLoose, seen: Array = []) -> Array[FreeLoose]:
	var out: Array[FreeLoose] = [l]
	seen.append(l)
	if l.small or seen.size() > 12:
		return out
	for o in _against(l, Vector3.UP * 0.025, seen):
		if o.global_position.y > l.global_position.y and _foot(o) > _foot(l) + _tall(l) * 0.25 and not seen.has(o):
			out.append_array(pile(o, seen))
	return out


## How high it stands as it is turned now, and where the lowest of it is. Two chests side by side touch as well, and
## one of them is always a hair higher: that one still stands on the floor, and not on the other.
static func _tall(l: FreeLoose) -> float:
	var b := l.global_basis
	return absf(b.x.y) * l.size.x + absf(b.y.y) * l.size.y + absf(b.z.y) * l.size.z


static func _foot(l: FreeLoose) -> float:
	return l.global_position.y - _tall(l) * 0.5


## Kilograms standing on the floor where `l` stands: its own, and whatever is
## piled on top of it.
static func burden(l: FreeLoose, seen: Array = []) -> float:
	var total := 0.0
	for o in pile(l, seen):
		total += o.mass
	return total


## Newtons it takes to slide it over the floor, load and all. `seen` holds what has
## been weighed already, so that nothing in a pile counts twice.
static func drag(l: FreeLoose, seen: Array = []) -> float:
	return burden(l, seen) * G * float(of(l.material).friction)


## What it puts up against being pushed towards `dir`: its weight, the weight of
## whatever it is pushed into, and a great deal more once it has nowhere to go.
static func resist(l: FreeLoose, dir: Vector3, depth: int = 0, seen: Array = []) -> float:
	if seen.has(l):
		return 0.0
	var f := drag(l, seen)
	if depth > 4 or not l.is_inside_tree():
		return f
	var hit := KinematicCollision3D.new()
	# From a finger's breadth up, so the floor it slides on is not in its way.
	var from := l.global_transform.translated(Vector3.UP * 0.012)
	if not l.test_move(from, dir * 0.015, hit) or absf(hit.get_normal().y) > 0.6:
		return f
	var next := hit.get_collider() as FreeLoose
	if next != null:
		return f + resist(next, dir, depth + 1, seen)
	return f + float(of(l.material).brace) * clampf(l.mass / 2.5, 0.04, 1.0)


## True when it has nowhere to go that way: against the building, or against
## something heavier than it is strong.
static func pinned(l: FreeLoose, dir: Vector3) -> bool:
	var hit := KinematicCollision3D.new()
	if not l.test_move(l.global_transform.translated(Vector3.UP * 0.012), dir * 0.015, hit):
		return false
	var next := hit.get_collider() as FreeLoose
	return next == null or drag(next) > float(of(l.material).brace)


## 0..1: how much of its speed is left to something that pushes `load` with `push`.
static func give(load: float, push: float) -> float:
	return clampf(1.0 - load / maxf(push, 0.01), 0.0, 1.0)


## A bigger thing lands with more to say.
static func heft(mass: float) -> float:
	return clampf(pow(maxf(mass, 0.5) / 0.5, 0.14), 1.0, 1.5)


# ------------------------------------------------------------ doors

## Newtons at the handle that hold a hinged leaf back from swinging to `target`.
## Weight far from the hinge counts for more. Glass that is caught between the
## leaf and something solid gives way, loudly. `parts`, if you hand one in, gets
## [the thing, its newtons, how far from the hinge] for each.
static func load_on(d: FreeDoor, target: float, push: float, parts: Array = []) -> float:
	var turn := signf(target - d.value)
	if turn == 0.0 or not d.is_inside_tree():
		return 0.0
	var total := 0.0
	var leaf := _leaf_at(d, target)
	_box.size = d.leaf_size + Vector3(0.0, -0.02, 0.02)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _box
	q.transform = leaf * Transform3D(Basis.IDENTITY, Vector3(d.leaf_size.x * 0.5, d.leaf_size.y * 0.5 + 0.01, -turn * 0.012))
	q.collision_mask = FreeLoose.BIG | FreeLoose.SMALL
	var inv := d.global_transform.affine_inverse()
	var seen: Array = []
	var way := -leaf.basis.z.normalized() * turn
	for hit in d.get_world_3d().direct_space_state.intersect_shape(q, 12):
		var l := hit.collider as FreeLoose
		if l == null or l.carried:
			continue
		var at := inv * l.global_position
		if at.z * turn > 0.0:      # behind the leaf: it is moving away from it
			continue
		if l.brittle() and push > float(of(l.material).brace) and pinned(l, way):
			if d.player_driven():
				l.blame_player(4.0)
			l.crush()
			continue
		parts.append([l, resist(l, way, 0, seen) * _lever(d, at), at.x])
		total += float(parts[-1][1])
	# What was set against it on purpose holds until it has been dragged clear,
	# even while a shove has knocked it a finger's breadth away.
	for l in d.wedges:
		if is_instance_valid(l) and not l.carried:
			var at := inv * l.global_position
			if at.z * turn < 0.0:
				parts.append([l, l.jam_hold * _lever(d, at), at.x])
				total += float(parts[-1][1])
	return total


## The leaf has crept from `was` to where it is now with these still wedged: they
## are dragged along as they stand, scraping, until they have come too far.
static func drag_wedges(d: FreeDoor, was: float) -> void:
	var by := d.value - was
	for l in d.wedges:
		if not is_instance_valid(l) or l.carried:
			continue
		var at := d.global_transform.affine_inverse() * l.global_position
		if at.z * by < 0.0:
			# Round the hinge with the leaf it leans on.
			var hinge := Transform3D(Basis.IDENTITY, d.to_global(d.pivot))
			l.dragged(hinge * Transform3D(Basis(Vector3.UP, by), Vector3.ZERO) * hinge.affine_inverse() * l.global_transform)
		else:
			l.free_jam.call_deferred()      # the door has gone from it


## Weight at the handle counts in full, weight by the hinge for next to nothing.
static func _lever(d: FreeDoor, at: Vector3) -> float:
	return clampf(at.x / (d.leaf_size.x * 0.85), 0.12, 1.15)


static func _leaf_at(d: FreeDoor, v: float) -> Transform3D:
	var holder := d.get_parent() as Node3D
	return (holder.global_transform if holder != null else Transform3D.IDENTITY) * d._transform_for(v)


## How a thing stands when it is set against a door on purpose. Tall enough, it
## is leaned in until its back is under the handle. Flat enough, it is pushed in
## under the leaf. Anything else just stands there and weighs what it weighs.
## Returns { xf, hold, leans }: where its middle goes, and what the setting adds; and for what
## leans, how high it is touched (`up`), how far out its foot stands (`run`), and where (`foot`).
static func set_against(l: FreeLoose, d: FreeDoor, from: Vector3, x: float, lean: float = LEAN) -> Dictionary:
	var side := signf((d.global_transform.affine_inverse() * from).z)
	if side == 0.0:
		side = 1.0
	var out := d.global_basis.z.normalized() * side        # away from the door, towards you
	var tall := l.size.y > 0.62 and l.size.y < 1.25 and not l.small
	var flat := minf(l.size.y, minf(l.size.x, l.size.z)) < 0.16
	# Under the handle, wherever you pointed; a wedge goes where you put it.
	var wide := maxf(l.size.x, l.size.z) * 0.5
	var along := clampf(d.leaf_size.x * 0.85 if tall else x, wide, maxf(wide, d.leaf_size.x - wide - 0.02))
	var b := Basis.looking_at(out, Vector3.UP)             # its front (-Z) faces you, its back the door
	b = b * Basis(Vector3.UP, l.back_turn())
	if tall:
		b = Basis(out.cross(Vector3.UP).normalized(), maxf(lean, acos(minf(1.0, UNDER_HANDLE / l.size.y)))) * b
	elif flat and l.size.y > 0.16:
		b = b * Basis(Vector3.BACK, PI * 0.5)              # laid down, so that it fits under
	# Where its outline ends, below and towards the door.
	var under := INF
	var back := INF
	var foot_out := 0.0        # how far out its foot is, and how high up it touches the door
	var touch := 0.0
	for p in l.outline():
		var w := b * p
		if w.y < under:
			under = w.y
			foot_out = w.dot(out)
		if w.dot(out) < back:
			back = w.dot(out)
			touch = w.y
	var foot := d.global_transform * Vector3(along, 0.0, 0.0)
	var at := foot + out * (d.leaf_size.z * 0.5 + 0.004 - back)
	at.y = foot.y - under + 0.006
	var hold := 0.0
	if tall:
		hold = strut(l, touch - under, foot_out - back, footing(at + out * foot_out))
	elif flat:
		hold = float(of(l.material).jam) * clampf(l.size.length() / 0.4, 0.0, 1.0)
	return {"xf": Transform3D(b, at), "hold": hold, "leans": tall, "up": touch - under, "run": foot_out - back, "foot": at + Vector3.UP * under + out * foot_out}


## Newtons that a thing leaning under a handle holds. The door presses it down as well as away: `up` is how
## high it is touched, `run` how far out its foot stands. Steep and rough, that presses the foot down
## faster than it pushes it off, and it holds until the thing itself gives. Shallow, light or on something
## slippery, the foot goes from under it.
static func strut(l: FreeLoose, up: float, run: float, ground: float) -> float:
	var grip := float(of(l.material).friction) * ground
	var bears := float(of(l.material).jam) * clampf(sqrt(l.mass / 4.0), 0.5, 1.4)
	var slack := 1.0 - grip * up / maxf(run, 0.01)
	return bears if slack <= 0.0 else minf(bears, grip * l.mass * G / slack)


## What a foot has to stand on there: 1 on a dry floor, less on leaves and in water.
static func footing(at: Vector3) -> float:
	var b := Game.building
	if b == null:
		return 1.0
	if b.water != null and b.water.depth_at(at) > 0.3:
		return 0.45
	match b.surface_at(at):
		&"leaves":
			return 0.55
		&"glass":
			return 0.7
		&"plaster":            # crumbs under the foot (the extra `fallen`)
			return 0.8
	return 1.0


# ------------------------------------------------------------ what lies on what

## Whatever `l` would touch if it moved by `by`.
static func _against(l: FreeLoose, by: Vector3, but: Array = []) -> Array[FreeLoose]:
	var out: Array[FreeLoose] = []
	if not l.is_inside_tree() or l.shape_node == null:
		return out
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = l.shape_node.shape
	q.transform = l.shape_node.global_transform.translated(by)
	q.collision_mask = FreeLoose.BIG | FreeLoose.SMALL
	q.exclude = [l.get_rid()]
	for hit in l.get_world_3d().direct_space_state.intersect_shape(q, 12):
		var o := hit.collider as FreeLoose
		if o != null and not o.carried and not but.has(o):
			out.append(o)
	return out


## `l` has begun to move: what stands on it is awake too, and yours if it is yours.
## `taken` when it is really going: then the loot on it gets a weight of its own at
## once. Otherwise that waits until it has moved, for old crates settle by a hair.
static func unsettle(l: FreeLoose, taken: bool = true) -> void:
	if not l.is_inside_tree() or Game.building == null:
		return
	for o in pile(l):
		if o == l:
			continue
		if l.blamed():
			o.blame_player(4.0)
		if o.sleeping and not o.freeze:
			o.wake()
		if taken:
			shed(o, l.blamed())
	if taken:
		shed(l, l.blamed())


## Loot lying on it gets a weight of its own.
static func shed(l: FreeLoose, blamed: bool) -> void:
	if l.small:
		return
	# Loot has no body to feel the floor go: look for it over the whole top.
	var box := l.global_transform * AABB(-l.size * 0.5, l.size)
	_box.size = box.size + Vector3(0.0, 0.12, 0.0)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _box
	q.transform = Transform3D(Basis.IDENTITY, box.get_center() + Vector3.UP * 0.08)
	q.collision_mask = Pickup.LAYER
	q.collide_with_areas = false
	for hit in l.get_world_3d().direct_space_state.intersect_shape(q, 16):
		var p := hit.collider as Pickup
		if p != null and not p.is_pack and not p.get_parent() is Draggable and p.global_position.y > box.get_center().y:
			var fell := loosen(p)
			if blamed:
				fell.blame_player(4.0)


## Loot that has to obey the same rules as everything else from now on.
static func loosen(p: Pickup) -> FreeLoose:
	var l := Loose.from_item(p.item_id) as FreeLoose
	var at := p.global_transform.orthonormalized()
	Game.building.add_child(l)
	Game.building.loose.append(l)
	l.hear()
	l.global_transform = at * Transform3D(Basis.IDENTITY, Vector3.UP * (l.size.y * 0.5 + 0.003))
	p.collision_layer = 0
	p.queue_free()
	return l


# ------------------------------------------------------------ landing

## How much of a landing the thing or the ground struck swallows, 0..1.
static func softness(struck: Node, at: Vector3) -> float:
	if struck is FreeLoose:
		return of((struck as FreeLoose).material).soft
	if struck is Draggable:
		return 0.0
	var soft := float(struck.get_meta(&"soft", 0.0)) if struck != null else 0.0
	var b := Game.building
	if b != null and at.y < 0.6:
		if b.surface_at(at) == &"leaves":
			soft = maxf(soft, LEAF_SOFT)
		if b.water != null and b.water.depth_at(at) > 0.3:
			soft = maxf(soft, WATER_SOFT)
	return soft


## Something fixed that is soft all the same: a mattress, a sack of rags.
static func pad(body: Node, soft: float) -> Node:
	body.set_meta(&"soft", soft)
	return body


## The turn that brings `from` round to `to`, as an axis times an angle.
static func turn_between(from: Basis, to: Basis) -> Vector3:
	var q := (to.get_rotation_quaternion() * from.get_rotation_quaternion().inverse()).normalized()
	if q.w < 0.0:
		q = -q
	var angle := q.get_angle()
	return Vector3.ZERO if angle < 0.001 else q.get_axis() * angle
