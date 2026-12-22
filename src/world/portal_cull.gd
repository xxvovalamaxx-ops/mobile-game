class_name PortalCull
extends Node
## From the lobby the rest of the ground floor is only what shows through one
## doorway, and the floor above only what shows over the balcony. The engine
## draws all of it that lies in the camera's view, walls or no walls; this hides
## whatever no straight line from the eye can reach through those openings.
##
## Nodes keep their own `visible`: the renderer is told directly, and only about
## things that would be drawn anyway, so zones and distances work as before.

const EVERY := 4                # frames between two looks at the same thing
const LEEWAY := 0.35            # metres added all round: a moving eye, a torch held low, a leaf that sways
## Openings in the wall at `z`: from x, to x, from y, to y.
const DOOR := {"z": 7.9, "x0": 3.5, "x1": 4.6, "y0": -0.1, "y1": 2.1}
const BALCONY := {"z": 8.0, "x0": 0.1, "x1": 8.9, "y0": 3.2, "y1": 6.2}
## What each zone has to be seen through.
const THROUGH := {&"corridor": DOOR, &"exam": DOOR, &"stairs": DOOR, &"kitchen": DOOR, &"store": DOOR, &"upper": BALCONY, &"ward": BALCONY,
	&"flat_hall": BALCONY, &"flat_living": BALCONY, &"flat_bed": BALCONY}

var b: Building
var hidden := 0                 # how many it is holding back (the tests read this)

var _things: Array = []         # [GeometryInstance3D, opening, world box or null if it moves, hidden?]
var _next_list := 0.0
var _turn := 0


func _init(building: Building) -> void:
	name = "PortalCull"
	b = building


func _process(delta: float) -> void:
	_next_list -= delta
	if _next_list <= 0.0:
		_next_list = 3.0
		_list()
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var eye := cam.global_position
	var active := b.graph.room_at(eye) == &"lobby" and eye.z > 8.45
	_turn = (_turn + 1) % EVERY
	for i in range(_turn, _things.size(), EVERY):
		var entry: Array = _things[i]
		if not is_instance_valid(entry[0]):
			continue
		var g: GeometryInstance3D = entry[0]
		var hide := active and not _reaches(eye, entry[2] if entry[2] != null else _box(g), entry[1])
		if hide or entry[3]:
			# Told every time: showing a zone again resets what the renderer knew.
			RenderingServer.instance_set_visible(g.get_instance(), not hide and g.is_visible_in_tree())
		if hide != entry[3]:
			entry[3] = hide
			hidden += 1 if hide else -1


func _exit_tree() -> void:
	for entry: Array in _things:
		if entry[3] and is_instance_valid(entry[0]):
			RenderingServer.instance_set_visible((entry[0] as GeometryInstance3D).get_instance(), (entry[0] as GeometryInstance3D).is_visible_in_tree())


func _list() -> void:
	var was := {}
	for entry: Array in _things:
		if is_instance_valid(entry[0]):
			was[entry[0]] = entry[3]
	_things.clear()
	hidden = 0
	for zone: StringName in THROUGH:
		var holder: Node3D = b._zones.get(zone)
		if holder == null:
			continue
		for n in holder.find_children("*", "GeometryInstance3D", true, false):
			var g := n as GeometryInstance3D
			var moves := g is CPUParticles3D
			var up := g.get_parent()
			while up != holder and up != null and not moves:
				moves = up is RigidBody3D or up is Draggable
				up = up.get_parent()
			var held: bool = was.get(g, false)
			_things.append([g, THROUGH[zone], null if moves else _box(g), held])
			hidden += 1 if held else 0


static func _box(g: GeometryInstance3D) -> AABB:
	return g.global_transform * (g.custom_aabb if g.custom_aabb.has_volume() else g.get_aabb())


## Could any part of `box` show through the opening? The opening's edges are
## carried on, straight from the eye, to the near and the far end of the box.
static func _reaches(eye: Vector3, box: AABB, gap: Dictionary) -> bool:
	var wall: float = gap.z
	if box.end.z > wall:
		return true
	var to := eye.z - wall
	var x0 := INF
	var x1 := -INF
	var y0 := INF
	var y1 := -INF
	for z: float in [box.position.z, minf(box.end.z, wall)]:
		var far := (eye.z - z) / to
		x0 = minf(x0, eye.x + (float(gap.x0) - eye.x) * far)
		x1 = maxf(x1, eye.x + (float(gap.x1) - eye.x) * far)
		y0 = minf(y0, eye.y + (float(gap.y0) - eye.y) * far)
		y1 = maxf(y1, eye.y + (float(gap.y1) - eye.y) * far)
	return box.end.x > x0 - LEEWAY and box.position.x < x1 + LEEWAY and box.end.y > y0 - LEEWAY and box.position.y < y1 + LEEWAY
