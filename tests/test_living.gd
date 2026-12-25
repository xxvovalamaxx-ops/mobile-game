extends RefCounted
## Checks for the apartment's living room and hall (src/world/dress_flat_living.gd): an ordinary
## afternoon, stopped, and all of it matter. Called by run_tests.gd (`t`).

const ROOMS: Array[StringName] = [&"flat_living", &"flat_hall"]

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== the family's living room")
	t.deafen(true)      # a plate is dropped here, and the one in the ward is still asleep
	_told()
	_opens()
	await _at_rest()
	await _breaks()
	_taken()
	t.deafen(false)


func _here() -> Array[Loose]:
	var out: Array[Loose] = []
	for l: Loose in t.b.loose:
		if is_instance_valid(l) and not l.is_queued_for_deletion() and ROOMS.has(t.b.graph.room_at(l.global_position)):
			out.append(l)
	return out


## They only went out to the shop. Nothing is packed, nothing is overturned; the counting tells the rest.
func _told() -> void:
	var got := {}
	for l in _here():
		got[l.label()] = int(got.get(l.label(), 0)) + 1
	t.check(got.get("Chair", 0) == 4 and got.get("Fork", 0) == 4 and got.get("Knife", 0) == 4, "the table is laid for four", "%s chairs, %s forks" % [got.get("Chair", 0), got.get("Fork", 0)])
	t.check(got.get("Spoon", 0) == 0, "and there is not one spoon", "%s spoons" % got.get("Spoon", 0))
	t.check(got.get("Shoe", 0) == 8 and got.get("Bowl of keys", 0) == 1 and got.get("Sunglasses", 0) == 1, "four pairs of shoes on the mat, the keys in their bowl", str(got.get("Shoe", 0)))
	t.check(got.get("Slipper", 0) == 2 and got.get("Book, left open", 0) == 1 and got.get("Stuffed rabbit", 0) == 1, "slippers, an open book, a rabbit by the door")
	var packed := got.keys().filter(func(id: String) -> bool: return id.contains("Box") or id.contains("Suitcase"))
	t.check(packed.is_empty(), "nobody packed", str(packed))
	var over := []
	for l in _here():
		if l.label() == "Chair" and l.global_basis.y.y < 0.98:
			over.append(l.global_position)
	t.check(over.is_empty(), "every chair stands", str(over))
	var worth := 0
	for l in _here():
		worth += int(Items.def(l.item_id).get("value", 0)) if l.item_id != &"" else 0
	t.check(worth >= 40, "and there are things worth carrying out", "value %d" % worth)


func _opens() -> void:
	var doors := 0
	var trays: Array[Draggable] = []
	for d: Draggable in t.b.draggables:
		if ROOMS.has(t.b.graph.room_at(d.global_position)):
			doors += 1 if d.mode == Draggable.Mode.HINGE else 0
			if d.mode == Draggable.Mode.SLIDE:
				trays.append(d)
	t.check(doors >= 5, "dresser and fridge open", "%d hinged" % doors)
	t.check(trays.size() == 3, "three drawers run", str(trays.size()))
	var empty := trays.filter(func(d: Draggable) -> bool: return d.find_children("*", "", true, false).filter(func(n: Node) -> bool: return n is Pickup).is_empty())
	t.check(empty.is_empty(), "and there is something in each", str(empty.size()))


## Wake everything and give it four seconds. What was put down sensibly lies where it was put, to the
## width of a pencil line: a run that is saved and opened again must find it there.
func _at_rest() -> void:
	var all := _here()
	var was := {}
	for l in all:
		if not l.freeze:
			was[l] = l.global_position
			l.wake()
	await t.sim(4.0)
	var moved := []
	var fell := []
	for l: Loose in was:
		if not is_instance_valid(l):
			fell.append("something broke")
			continue
		var gone := l.global_position - (was[l] as Vector3)
		if gone.length() > 0.003:
			moved.append("%s at %.2f %.2f %.2f by %.0f %.0f %.0f mm" % [l.label(), was[l].x, was[l].y - Building.UP, was[l].z, gone.x * 1000.0, gone.y * 1000.0, gone.z * 1000.0])
		if l.global_position.y < Building.UP - 0.02:
			fell.append(l.label())
	t.check(fell.is_empty(), "nothing falls through the floor or breaks when it is all let go", str(fell))
	t.check(moved.is_empty(), "and after four seconds everything lies where it was put", "%d of %d: %s" % [moved.size(), was.size(), "; ".join(moved)])
	var hung := all.filter(func(l: Loose) -> bool: return is_instance_valid(l) and l.freeze)
	t.check(hung.size() == 4, "coats stay on their hooks", str(hung.size()))


func _breaks() -> void:
	var plate := Loose.from_item(&"plate")
	t.b.add_child(plate)
	plate.global_position = Vector3(12.6, Building.UP + 1.5, 9.6)
	plate.linear_velocity = Vector3(0.0, -4.0, 0.0)
	await t.sim(1.2)
	t.check(not is_instance_valid(plate), "a dropped plate is a plate no more")


func _taken() -> void:
	var set_: Loose = null
	for l in _here():
		if l.item_id == &"radio":
			set_ = l
	if set_ == null:
		t.check(false, "the wireless can be carried off", "there is none")
		return
	var before: Array[StringName] = t.player.inventory.duplicate()
	t.player.inventory.clear()
	t.player._collect_loose(set_)
	t.check(t.player.has_item(&"radio") and set_.is_queued_for_deletion(), "the wireless can be carried off")
	t.player.inventory = before
