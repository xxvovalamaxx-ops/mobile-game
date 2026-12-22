extends RefCounted
## Checks for the apartment's living room and hall (src/world/dress_flat_living.gd): one hour,
## stopped, and all of it matter. Called by run_tests.gd (`t`).

const ROOMS: Array[StringName] = [&"flat_living", &"flat_hall"]

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== the family's living room")
	_told()
	_opens()
	await _at_rest()
	await _breaks()
	_taken()


func _here() -> Array[Loose]:
	var out: Array[Loose] = []
	for l: Loose in t.b.loose:
		if is_instance_valid(l) and not l.is_queued_for_deletion() and ROOMS.has(t.b.graph.room_at(l.global_position)):
			out.append(l)
	return out


## The story is in the counting: laid for four, one spoon left, no shoes and no coat for the smallest.
func _told() -> void:
	var got := {}
	for l in _here():
		got[l.label()] = int(got.get(l.label(), 0)) + 1
	t.check(got.get("Plate, supper still on it", 0) == 4 and got.get("Chair", 0) == 4, "the table is laid for four", str(got.get("Plate, supper still on it", 0)))
	t.check(got.get("Fork", 0) == 4 and got.get("Spoon", 0) == 1, "and three spoons are gone", "%s forks, %s spoons" % [got.get("Fork", 0), got.get("Spoon", 0)])
	t.check(got.get("Shoe", 0) == 6 and got.get("Stuffed rabbit", 0) == 1, "three pairs of shoes in the row, and a rabbit by the door", str(got.get("Shoe", 0)))
	var worth := 0
	for l in _here():
		worth += int(Items.def(l.item_id).get("value", 0)) if l.item_id != &"" else 0
	t.check(worth >= 40, "and there are things worth carrying out", "value %d" % worth)


func _opens() -> void:
	var doors := 0
	var tray: Draggable = null
	for d: Draggable in t.b.draggables:
		if t.b.graph.room_at(d.global_position) == &"flat_living":
			doors += 1 if d.mode == Draggable.Mode.HINGE else 0
			tray = d if d.mode == Draggable.Mode.SLIDE else tray
	t.check(doors >= 5, "dresser and fridge open", "%d hinged" % doors)
	var kept := tray.find_children("*", "", true, false).filter(func(n: Node) -> bool: return n is Pickup) if tray != null else []
	t.check(kept.size() >= 2, "one drawer is still in, with something in it", "%d things" % kept.size())


## Wake everything. What was put down sensibly stays where it was put.
func _at_rest() -> void:
	var all := _here()
	var was := {}
	for l in all:
		if not l.freeze:
			was[l] = l.global_position
			l.wake()
	await t.sim(2.5)
	var moved := []
	var fell := []
	for l: Loose in was:
		if not is_instance_valid(l):
			fell.append("something broke")
			continue
		var gap := (l.global_position - (was[l] as Vector3)).length()
		if gap > 0.12:
			moved.append("%s %.2f" % [l.label(), gap])
		if l.global_position.y < Building.UP - 0.02:
			fell.append(l.label())
	t.check(fell.is_empty(), "nothing falls through the floor or breaks when it is all let go", str(fell))
	t.check(moved.is_empty(), "and nothing was put down where it could not stay", str(moved))
	var hung := all.filter(func(l: Loose) -> bool: return is_instance_valid(l) and l.freeze)
	t.check(hung.size() == 4, "coats stay on their hooks", str(hung.size()))


func _breaks() -> void:
	var plate := Loose.from_item(&"plate")
	t.b.add_child(plate)
	plate.global_position = Vector3(13.2, Building.UP + 1.5, 10.2)
	plate.linear_velocity = Vector3(0.0, -4.0, 0.0)
	await t.sim(1.2)
	t.check(not is_instance_valid(plate), "a dropped plate is a plate no more")


func _taken() -> void:
	var case_: Loose = null
	for l in _here():
		if l.item_id == &"suitcase":
			case_ = l
	t.check(case_ != null, "the suitcase lies open on the sofa")
	if case_ == null:
		return
	var before: Array[StringName] = t.player.inventory.duplicate()
	t.player.inventory.clear()
	t.player._collect_loose(case_)
	t.check(t.player.has_item(&"suitcase") and case_.is_queued_for_deletion(), "and can be shut and carried off")
	t.player.inventory = before
