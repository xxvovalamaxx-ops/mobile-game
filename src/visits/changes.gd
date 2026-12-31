class_name Changes
extends RefCounted
## The first visit is always the same building: its opening is directed. Every
## visit after that has a seed of its own, and a few things are not where they
## were: the keys, four in ten of the things worth taking, and one door that has
## rusted into its frame.
##
## Done as soon as the building stands (visits.gd), before anybody has looked. It touches
## no wall (the baked light would no longer fit) and has dice of its own, so the
## decoration stays the place you know, and the same seed is the same visit.

## Where the keys may lie. The first is the directed place, and none is behind a
## lock. tests/test_visits.gd checks that something really holds them up there.
const KEY_SPOTS: Array[Vector3] = [
	Vector3(6.35, 1.04, 9.78),                      # the reception desk
	Vector3(0.57, 0.789, 2.66),                     # the doctor's desk
	Vector3(0.36, Building.UP + 0.708, 3.52),       # on the hoard, beside its nest
]
const SWAPPED := 0.4
const STICKS: Array[StringName] = [&"kitchen", &"flat_living", &"flat_bed"]    # never the way out
const STUCK_PULL := 0.3
const STUCK_LOUD := 58.0


## Everything lying about that could as well lie somewhere else.
static func slots(b: Building) -> Array[Pickup]:
	var out: Array[Pickup] = []
	for n in b.find_children("*", "StaticBody3D", true, false):
		var p := n as Pickup
		if p != null and not p.is_pack and not p.is_queued_for_deletion() \
				and not Items.has_tag(p.item_id, &"pocket") and not Items.has_tag(p.item_id, &"readable"):
			out.append(p)
	return out


## What this visit changes: { key, swaps: [[a, b], ...], door }.
static func plan(b: Building, visit: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(visit)
	var out := {"key": rng.randi() % KEY_SPOTS.size(), "swaps": [], "door": STICKS[rng.randi() % STICKS.size()]}
	var all := slots(b)
	var order: Array[int] = []
	for i in all.size():
		order.append(i)
	for i in range(order.size() - 1, 0, -1):
		var j := rng.randi() % (i + 1)
		var kept := order[i]
		order[i] = order[j]
		order[j] = kept
	var wanted := roundi(all.size() * SWAPPED)
	var done := {}
	for i in order:
		if done.size() + 1 >= wanted:
			break
		if done.has(i):
			continue
		for j in order:
			if j != i and not done.has(j) and all[i].item_id != all[j].item_id \
					and _fits(all[i], all[j].item_id) and _fits(all[j], all[i].item_id):
				done[i] = true
				done[j] = true
				out.swaps.append([i, j])
				break
	return out


## Room enough over that spot for the other thing to stand in it. Shelves, tables
## and the fridge take a bottle; a drawer takes what is flatter than itself.
static func _fits(p: Pickup, id: StringName) -> bool:
	var tray := p.get_parent() as Draggable
	return tray == null or _height(id) < tray.leaf_size.y - 0.03


static var _heights: Dictionary = {}

static func _height(id: StringName) -> float:
	if not _heights.has(id):
		var vis := Items.build_visual(id)
		_heights[id] = Loose.bounds(vis).y
		vis.free()
	return _heights[id]


## `back` undoes it: the same swaps again, the keys on the desk, the door free.
static func apply(b: Building, p: Dictionary, back: bool = false) -> void:
	var all := slots(b)
	for pair: Array in p.swaps:
		var first := all[pair[0]].item_id
		_become(all[pair[0]], all[pair[1]].item_id)
		_become(all[pair[1]], first)
	var keys := key_of(b)
	if keys != null and (int(p.key) != 0 or back):
		keys.global_position = KEY_SPOTS[0 if back else int(p.key)]
	var d: Draggable = b.doors[p.door]
	d.force_closed()
	d.stiction = 0.0 if back else STUCK_PULL
	d.pop_loudness = 0.0 if back else STUCK_LOUD
	d.state = &"intact" if back else &"rusted"
	d._free = back
	d._stick = 0.0
	d._stick_time = 0.0


## The same spot, holding something else.
static func _become(p: Pickup, id: StringName) -> void:
	p.item_id = id
	var was := p.get_child(0)
	p.remove_child(was)
	was.queue_free()
	var visual := Items.build_visual(id)
	p.add_child(visual)
	p.move_child(visual, 0)


static func key_of(b: Building) -> Pickup:
	for n in b.find_children("*", "StaticBody3D", true, false):
		if n is Pickup and Items.has_tag((n as Pickup).item_id, &"key") and not n.is_queued_for_deletion():
			return n as Pickup
	return null
