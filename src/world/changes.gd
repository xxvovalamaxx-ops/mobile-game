class_name Changes
extends RefCounted
## The first visit is always the same building: its opening is directed. Every
## visit after that has a seed of its own, and a few things are not where they
## were: the key, what lies in four containers out of ten, and one door that has
## rusted into its frame.
##
## Nothing here touches the walls (the baked light would no longer fit) or the
## generator the decoration uses, so the place itself stays the place you know.
## The plan is worked out first and applied after, so that it can be checked.

## Where the keys may lie: [x, z, how high to look down from]. The first is the
## directed one. The others are found by looking down for whatever stands there,
## so a room can be furnished differently without losing them. None of them is
## behind a lock.
const KEY_SPOTS := [
	[6.35, 9.78, 1.6],                    # the reception desk
	[0.75, 3.05, 1.6],                    # the doctor's desk
	[0.5, 3.15, Building.UP + 1.6],     # on the hoard, beside its nest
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


static func plan(b: Building, run_seed: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(run_seed)
	var out := {"seed": run_seed, "key": rng.randi() % KEY_SPOTS.size(), "swaps": [], "door": STICKS[rng.randi() % STICKS.size()]}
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
			if j == i or done.has(j) or all[i].item_id == all[j].item_id:
				continue
			if _fits(all[i], all[j].item_id) and _fits(all[j], all[i].item_id):
				done[i] = true
				done[j] = true
				out.swaps.append([i, j])
				break
	return out


## Room enough over that spot for the other thing to stand in it.
static func _fits(p: Pickup, id: StringName) -> bool:
	var tray := p.get_parent() as Draggable
	if tray == null:
		return true         # shelves, tables, the fridge: all of them take a bottle
	return Loose.bounds(Items.build_visual(id)).y < tray.leaf_size.y - 0.05


## Doing the same plan twice puts the contents back; `back` does it all.
static func apply(b: Building, p: Dictionary, back: bool = false) -> void:
	var all := slots(b)
	for pair: Array in p.swaps:
		var first := all[pair[0]].item_id
		all[pair[0]].become(all[pair[1]].item_id)
		all[pair[1]].become(first)
	var keys := key_of(b)
	if keys != null and (int(p.key) != 0 or back):
		var spot: Array = KEY_SPOTS[0 if back else int(p.key)]
		keys.global_position = resting_place(b, Vector3(spot[0], spot[2], spot[1]))
	var d: Draggable = b.doors[p.door]
	d.force_closed()
	d.stiction = 0.0 if back else STUCK_PULL
	d.pop_loudness = 0.0 if back else STUCK_LOUD
	d.state = &"intact" if back else &"rusted"
	d._free = back
	d._stick = 0.0
	d._stick_time = 0.0


static func key_of(b: Building) -> Pickup:
	for n in b.find_children("*", "StaticBody3D", true, false):
		if n is Pickup and Items.has_tag((n as Pickup).item_id, &"key") and not n.is_queued_for_deletion():
			return n as Pickup
	return null


## Straight down to the first thing that would hold a set of keys up.
static func resting_place(b: Building, from: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 3.0, 1 | Loose.BIG)
	var hit := b.get_world_3d().direct_space_state.intersect_ray(q)
	return from + Vector3.DOWN * 1.6 if hit.is_empty() else (hit.position as Vector3) + Vector3.UP * 0.005
