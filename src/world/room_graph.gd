class_name RoomGraph
extends RefCounted
## Rooms joined by portals. One small graph answers three questions:
## which room is this point in, how much does a sound lose on its way between
## two points, and how far is it to walk.

const FALLOFF := 2.2       ## loudness lost per metre of open air, close up
const FAR_FALLOFF := 1.0   ## ...and per metre beyond NEAR: loud things carry a long way
const NEAR := 8.0
const WALL_LOSS := 30.0    ## straight through a wall on the same floor
const FLOOR_LOSS := 18.0   ## straight through the old floor slab


class Portal extends RefCounted:
	var id: StringName
	var a: StringName
	var b: StringName
	var pos: Vector3
	var walkable := true
	var open := 1.0          ## 0 closed .. 1 open; doorless openings stay at 1
	var door_muffle := 0.0   ## loudness lost when fully closed
	var base_loss := 0.0

	func loss() -> float:
		return base_loss + door_muffle * (1.0 - clampf(open, 0.0, 1.0))

	func other(room_id: StringName) -> StringName:
		return b if room_id == a else a


class Room extends RefCounted:
	var id: StringName
	var boxes: Array[AABB] = []
	var portals: Array[Portal] = []
	var wander_points := PackedVector3Array()
	var upper := false
	var wanderable := true

	func contains(p: Vector3) -> bool:
		for box in boxes:
			if box.has_point(p):
				return true
		return false

	func distance_to(p: Vector3) -> float:
		var best := INF
		for box in boxes:
			var q := p.clamp(box.position, box.end)
			best = minf(best, q.distance_to(p))
		return best

	func center() -> Vector3:
		if wander_points.size() > 0:
			return wander_points[0]
		return boxes[0].get_center()


var rooms: Dictionary = {}     # StringName -> Room
var portals: Dictionary = {}   # StringName -> Portal
var outside_id: StringName = &"outside"


func add_room(id: StringName, boxes: Array, upper: bool = false) -> Room:
	var room := Room.new()
	room.id = id
	room.upper = upper
	for box: AABB in boxes:
		room.boxes.append(box)
	rooms[id] = room
	return room


func add_portal(id: StringName, a: StringName, b: StringName, pos: Vector3, door_muffle: float = 0.0, walkable: bool = true, base_loss: float = 0.0) -> Portal:
	var portal := Portal.new()
	portal.id = id
	portal.a = a
	portal.b = b
	portal.pos = pos
	portal.door_muffle = door_muffle
	portal.walkable = walkable
	portal.base_loss = base_loss
	portals[id] = portal
	(rooms[a] as Room).portals.append(portal)
	(rooms[b] as Room).portals.append(portal)
	return portal


func room_at(p: Vector3) -> StringName:
	for id: StringName in rooms:
		if (rooms[id] as Room).contains(p):
			return id
	# Not inside any box (inside a wall, on a threshold): take the nearest room.
	var best_id := outside_id
	var best := INF
	for id: StringName in rooms:
		var d := (rooms[id] as Room).distance_to(p)
		if d < best:
			best = d
			best_id = id
	return best_id


func is_inside(p: Vector3) -> bool:
	return room_at(p) != outside_id


func neighbors(room_id: StringName, walkable_only: bool = true) -> Array[StringName]:
	var out: Array[StringName] = []
	if not rooms.has(room_id):
		return out
	for portal: Portal in (rooms[room_id] as Room).portals:
		if walkable_only and not portal.walkable:
			continue
		var other := portal.other(room_id)
		if not out.has(other):
			out.append(other)
	return out


## Loudness lost to distance alone. Steep close up, shallower further out, so
## a footstep dies within a room but a slammed door is heard across the building.
static func distance_loss(d: float) -> float:
	return minf(d, NEAR) * FALLOFF + maxf(0.0, d - NEAR) * FAR_FALLOFF


## Loudness lost between two points.
## Returns { loss, via, structural } - `via` is the last opening the sound
## passed through (or `from` when it travels directly), `structural` is the part
## of the loss caused by doors, walls, floors and corners rather than distance.
func sound_loss(from: Vector3, to: Vector3) -> Dictionary:
	var open_air := distance_loss(from.distance_to(to))
	var ra := room_at(from)
	var rb := room_at(to)
	if ra == rb:
		return {"loss": open_air, "via": from, "structural": 0.0}
	var barrier := _barriers(from, to, ra, rb)
	var direct := open_air + barrier
	var path := _best_path(from, to, ra, rb, true)
	if path.cost < direct:
		return {"loss": path.cost, "via": path.via, "structural": maxf(0.0, path.cost - open_air)}
	return {"loss": direct, "via": from, "structural": barrier}


## What the straight line between two points has to pass through: every wall
## and floor between rooms costs loudness.
func _barriers(from: Vector3, to: Vector3, ra: StringName, rb: StringName) -> float:
	var steps := maxi(2, int(ceil(from.distance_to(to) / 0.3)))
	var loss := 0.0
	var prev := ra
	for i in range(1, steps + 1):
		var r: StringName = rb if i == steps else room_at(from.lerp(to, float(i) / steps))
		if r == prev:
			continue
		var floor_between: bool = (rooms[prev] as Room).upper != (rooms[r] as Room).upper and prev != outside_id and r != outside_id
		loss += FLOOR_LOSS if floor_between else WALL_LOSS
		prev = r
	return loss


## Walking distance in metres through walkable portals (closed doors count as passable).
func walk_distance(from: Vector3, to: Vector3) -> float:
	var ra := room_at(from)
	var rb := room_at(to)
	if ra == rb:
		return from.distance_to(to)
	return _best_path(from, to, ra, rb, false).cost


## Cheapest route through the openings. For sound, `cost` is the loudness lost;
## for walking it is metres.
func _best_path(from: Vector3, to: Vector3, ra: StringName, rb: StringName, sound: bool) -> Dictionary:
	var per_m := FALLOFF if sound else 1.0
	var settled := {}
	var open: Array = []   # [ordering cost, Portal, room entered, metres, portal losses]
	for portal: Portal in (rooms[ra] as Room).portals:
		if not sound and not portal.walkable:
			continue
		var m := from.distance_to(portal.pos)
		var pl := portal.loss() if sound else 0.0
		open.append([m * per_m + pl, portal, portal.other(ra), m, pl])
	var result_cost := INF
	var result_order := INF
	var result_via := from
	while not open.is_empty():
		var bi := 0
		for i in range(1, open.size()):
			if open[i][0] < open[bi][0]:
				bi = i
		var cur: Array = open[bi]
		open.remove_at(bi)
		var order: float = cur[0]
		var portal: Portal = cur[1]
		var room_id: StringName = cur[2]
		var metres: float = cur[3]
		var losses: float = cur[4]
		if order >= result_order:
			break
		var key := String(portal.id) + "|" + String(room_id)
		if settled.has(key):
			continue
		settled[key] = true
		if room_id == rb:
			var m_total := metres + portal.pos.distance_to(to)
			var total_order := m_total * per_m + losses
			if total_order < result_order:
				result_order = total_order
				result_cost = (distance_loss(m_total) + losses) if sound else m_total
				result_via = portal.pos
			continue
		for next: Portal in (rooms[room_id] as Room).portals:
			if next == portal:
				continue
			if not sound and not next.walkable:
				continue
			var m2 := metres + portal.pos.distance_to(next.pos)
			var l2 := losses + (next.loss() if sound else 0.0)
			open.append([m2 * per_m + l2, next, next.other(room_id), m2, l2])
	return {"cost": result_cost, "via": result_via}
