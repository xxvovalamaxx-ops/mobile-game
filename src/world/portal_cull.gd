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
const DEEP := 2.2               # metres back from the doorway: what lies behind it is small on screen now, and needs less
## These hang on the far side above the lintel, all but a few shreds: from further back than DEEP only their
## shreds could show, so they count from this high up.
const OVERHEAD := {"corridor_ceiling": 2.95}
const FAR := 4.2                # metres back from it, and of what lies loose behind it two in five are enough
## And these lie on the slab above: from below its edge hides them.
const UNDERFOOT := ["upper_floor"]
## The rail stands in the opening itself: always in sight, never close from below.
const RAIL := "upper_balcony"
const LEEWAY := 0.22            # metres added all round: a moving eye, a torch held low, a leaf that sways
## Openings in the wall at `z`: from x, to x, from y, to y.
const DOOR := {"z": 7.9, "x0": 3.5, "x1": 4.6, "y0": -0.1, "y1": 2.1}
const EXAM := {"z": 4.6, "x0": 3.5, "x1": 4.6, "y0": -0.1, "y1": 2.1}      # behind the first one
const WARD := {"z": 4.6, "x0": 2.35, "x1": 3.65, "y0": 3.2, "y1": 5.4}
const BALCONY := {"z": 8.12, "x0": 0.1, "x1": 8.9, "y0": 3.21, "y1": 6.2}
## What each zone has to be seen through.
const THROUGH := {&"corridor": DOOR, &"exam": DOOR, &"stairs": DOOR, &"kitchen": DOOR, &"store": DOOR, &"upper": BALCONY, &"ward": BALCONY,
	&"flat_hall": BALCONY, &"flat_living": BALCONY, &"flat_bed": BALCONY}

var b: Building
var hidden := 0                 # how many it is holding back (the tests read this)

var _things: Array = []         # [GeometryInstance3D, zone, world box or null if it moves, hidden?, heavy: 0 no, 1 yes, 2 only a shadow, 3 a wall, detail it had, plain now?, thinned now?, the whole it is part of]
var _heavy := {}                # instance id -> that number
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
	var active := b.graph.room_at(eye) == &"lobby" and eye.z > 8.45 and not OS.get_cmdline_user_args().has("--no-cull")
	_turn = (_turn + 1) % EVERY
	for i in range(_turn, _things.size(), EVERY):
		var entry: Array = _things[i]
		if not is_instance_valid(entry[0]):
			continue
		var g: GeometryInstance3D = entry[0]
		var box: AABB = entry[2] if entry[2] != null else _box(g)
		var gap: Dictionary = THROUGH.get(entry[1], DOOR)
		if entry[1] == &"lobby" or (entry[1] == &"hunter" and box.get_center().y > Building.H):
			gap = BALCONY
		var hide: bool = active and (not _reaches(eye, box, gap) or (entry[1] == &"ward" and not _reaches(eye, box, WARD)) or (entry[1] == &"exam" and not _reaches(eye, box, EXAM))
				or (eye.y < Building.UP and UNDERFOOT.has(entry[8])))
		# Seen down a dark passage, or up past the edge of the balcony: coarser, and by the opening's own shadow only.
		var back: bool = eye.z - float(gap.z) > DEEP - (0.4 if entry[6] else 0.0)
		var plain: bool = active and entry[4] > 0 and (back if gap == DOOR else eye.y < 2.6)
		if back and active and OVERHEAD.has(entry[8]):
			var lift: float = OVERHEAD[entry[8]] - box.position.y
			hide = hide or not _reaches(eye, AABB(box.position + Vector3(0, lift, 0), box.size - Vector3(0, lift, 0)), gap)
		hide = hide or (plain and entry[4] == 2)
		if plain != entry[6]:
			entry[6] = plain
			# The room behind the room, and the floor above, are further still than their boxes say.
			g.lod_bias = float(entry[5]) * ((0.2 if entry[1] == &"corridor" or entry[1] == &"lobby" else 0.07) if plain else 1.0)
			if entry[4] == 1:
				RenderingServer.instance_geometry_set_cast_shadows_setting(g.get_instance(), (RenderingServer.SHADOW_CASTING_SETTING_OFF if plain else int(g.cast_shadow)) as RenderingServer.ShadowCastingSetting)
		if entry[4] == 1 and g is MultiMeshInstance3D and gap == DOOR:
			var thin: bool = plain and eye.z - DOOR.z > FAR - (0.4 if entry[7] else 0.0)
			if thin != entry[7]:
				entry[7] = thin
				var many := (g as MultiMeshInstance3D).multimesh
				RenderingServer.multimesh_set_visible_instances(many.get_rid(), roundi(many.instance_count * 0.4) if thin else many.visible_instance_count)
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
			was[entry[0]] = entry
	_things.clear()
	hidden = 0
	var zones: Array = THROUGH.keys()
	zones.append(&"lobby")
	zones.append(&"hunter")          # it walks out there too, unseen, and is as heavy as a room
	for zone: StringName in zones:
		var holder: Node3D = Game.hunter if zone == &"hunter" else b._zones.get(zone)
		if holder == null:
			continue
		for n in holder.find_children("*", "GeometryInstance3D", true, false):
			var g := n as GeometryInstance3D
			var moves := g is CPUParticles3D or zone == &"hunter"
			var up: Node = g
			var piece := ""             # the name of the whole it is a part of
			while up != holder and up != null:
				moves = moves or up is RigidBody3D or up is Draggable
				piece = up.name
				up = up.get_parent()
			if zone == &"lobby" and piece != RAIL:
				continue
			var old: Array = was.get(g, [])
			var held: bool = not old.is_empty() and old[3]
			_things.append([g, zone, null if moves else _box(g), held, 0 if zone == &"hunter" else _weight(g, piece), g.lod_bias if old.is_empty() else old[5], false if old.is_empty() else old[6], false if old.is_empty() else old[7], piece])
			hidden += 1 if held else 0


func _weight(g: GeometryInstance3D, piece: String) -> int:
	var id := g.get_instance_id()
	if not _heavy.has(id):
		var mesh: Mesh = null
		var many := 1
		if g is MeshInstance3D:
			mesh = (g as MeshInstance3D).mesh
		elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh != null:
			mesh = (g as MultiMeshInstance3D).multimesh.mesh
			many = (g as MultiMeshInstance3D).multimesh.instance_count
		var corners := 0
		if mesh is ArrayMesh:
			for s in mesh.get_surface_count():
				corners += maxi((mesh as ArrayMesh).surface_get_array_index_len(s), (mesh as ArrayMesh).surface_get_array_len(s))
		var weight := 1 if corners * many > 2400 else 0
		if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			weight = 2 if weight == 1 else 0
		elif weight == 1 and piece.contains("walls"):
			weight = 3
		_heavy[id] = weight
	return _heavy[id]


static func _box(g: GeometryInstance3D) -> AABB:
	return g.global_transform * (g.custom_aabb if g.custom_aabb.has_volume() else g.get_aabb())


## Could any part of `box` show through the opening? The opening's edges are
## carried on, straight from the eye, to the near and the far end of the box.
static func _reaches(eye: Vector3, box: AABB, gap: Dictionary) -> bool:
	var wall: float = gap.z
	if box.end.z > wall + 0.2:         # it stands in the opening, or on this side of it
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
